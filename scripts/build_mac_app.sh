#!/usr/bin/env bash
# Builds LegalLens.app for this Mac (DT-4.4): a small program that starts LegalLens from this project folder. It copies
# no code, so run it again only after moving the folder or updating Python. Needs Xcode's command line tools, uv and npm.
#
#   scripts/build_mac_app.sh [folder]      default: ~/Applications
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
into="${1:-$HOME/Applications}"
app="$into/LegalLens.app"
id="com.newpandaworld.legallens.desktop"
picture="$root/frontend/ios/App/App/Assets.xcassets/AppIcon.appiconset/AppIcon-512@2x.png"

[[ "$(uname)" == "Darwin" ]] || { echo "The desktop app runs on a Mac only." >&2; exit 1; }
if [[ -e "$app" ]] && [[ "$(defaults read "$app/Contents/Info" CFBundleIdentifier 2>/dev/null)" != "$id" ]]; then
  echo "$app is another app; nothing was changed." >&2
  exit 1
fi

(cd "$root/backend" && env -u VIRTUAL_ENV uv sync --frozen --quiet)
(cd "$root/frontend" && { [[ -d node_modules ]] || npm ci; } && npm run --silent build:app)

python="$root/backend/.venv/bin/python"
library="$("$python" -Ic 'import sysconfig as s; print(s.get_config_var("LIBDIR") + "/" + s.get_config_var("LDLIBRARY"))')"
[[ -f "$library" ]] || library="$("$python" -Ic 'import sys; print(f"{sys.base_prefix}/lib/libpython3.13.dylib")')"

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
new="$work/LegalLens.app"
mkdir -p "$new/Contents/MacOS" "$new/Contents/Resources" "$work/AppIcon.iconset"

clang -O2 -Wall -Werror -framework CoreFoundation \
  -DPYTHON="\"$python\"" -DLIBPYTHON="\"$library\"" -DBACKEND="\"$root/backend\"" \
  "$root/scripts/mac_app/launcher.c" -o "$new/Contents/MacOS/LegalLens"

for size in 16 32 128 256 512; do
  sips -z $size $size "$picture" --out "$work/AppIcon.iconset/icon_${size}x${size}.png" >/dev/null
  sips -z $((size * 2)) $((size * 2)) "$picture" --out "$work/AppIcon.iconset/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil -c icns "$work/AppIcon.iconset" -o "$new/Contents/Resources/AppIcon.icns"

cat > "$new/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>LegalLens</string>
  <key>CFBundleIdentifier</key><string>$id</string>
  <key>CFBundleExecutable</key><string>LegalLens</string>
  <key>CFBundleIconFile</key><string>AppIcon</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>0.1.0</string>
  <key>CFBundleVersion</key><string>1</string>
  <key>LSMinimumSystemVersion</key><string>14.0</string>
  <key>NSHighResolutionCapable</key><true/>
  <key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/></dict>
</dict>
</plist>
PLIST
plutil -lint -s "$new/Contents/Info.plist"
codesign --force --sign - "$new"

mkdir -p "$into"
rm -rf "$app"
mv "$new" "$app"
echo "Built $app"
