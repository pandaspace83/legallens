"""The Claude key for general questions, from the macOS Keychain. An app opened from Finder has no shell to export it
from."""

import getpass
import subprocess

from pydantic import SecretStr

from legallens.config import Settings

ITEM = "legallens-anthropic"  # the name the README saves it under


def use_saved_key(settings: Settings) -> None:
    """Kept in this process only, not in the environment, which other programs it starts would inherit. Having a key
    sends nothing: the lawyer still agrees first, and then asks in General mode (DEC-105, DEC-115)."""
    if settings.anthropic_api_key is not None:
        return
    try:
        found = subprocess.run(
            ["/usr/bin/security", "find-generic-password", "-a", getpass.getuser(), "-s", ITEM, "-w"],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return
    key = found.stdout.strip()
    if found.returncode == 0 and key:
        settings.anthropic_api_key = SecretStr(key)
