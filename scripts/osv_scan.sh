#!/usr/bin/env bash
# Known vulnerabilities in the locked packages, with Google's OSV-Scanner: any known one FAILS (exit 1).
# Accepted issues, each with a reason and an end date, go in osv-scanner.toml.
# What leaves this machine: package names and versions (public in the lock files) go to osv.dev; no code, no data.
# The scanner is an exact release, checked against the checksum written below before it runs.
#   scripts/osv_scan.sh
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION=2.7.1
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT

case "$(uname -s)_$(uname -m)" in
  Darwin_arm64) ASSET=osv-scanner_darwin_arm64 SUM=b22c02877a811c8f78956e8643efa554932b7378f590d13f8e97d4e9448a29f3 ;;
  Linux_x86_64) ASSET=osv-scanner_linux_amd64 SUM=fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8 ;;
  *) echo "No pinned OSV-Scanner for this machine."; exit 2 ;;
esac
OSV="$T/osv-scanner"
curl -fsSL --retry 3 -o "$OSV" "https://github.com/google/osv-scanner/releases/download/v$VERSION/$ASSET"
got=$( (sha256sum "$OSV" 2>/dev/null || shasum -a 256 "$OSV") | cut -d' ' -f1)
[ "$got" = "$SUM" ] || { echo "STOP: the downloaded OSV-Scanner does not match its pinned checksum."; exit 1; }
chmod +x "$OSV"

"$OSV" scan source --config osv-scanner.toml --lockfile backend/uv.lock --lockfile frontend/package-lock.json \
  --format table --verbosity warn && echo "ok: no known vulnerability in the lock files"
