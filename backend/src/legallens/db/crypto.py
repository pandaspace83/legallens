"""Encryption of the database file (DEC-57, CL-3.2): SQLCipher 4, AES-256, a random 256-bit key.

Which file is encrypted is decided by the folder it sits in, so every place that opens the database agrees:
- `LEGALLENS_DB_ENCRYPTION=on` forces it (a new database is created encrypted), `off` forces plain files;
- otherwise (auto) it is on when `db.key` exists beside the database. `legallens db encrypt` creates that key and
  converts an existing database.
The key is `LEGALLENS_DB_KEY` (64 hex characters, for a key held in the OS keychain) or the owner-only `db.key`.
A key file beside the database protects a copied .db file and a lost backup; it does not protect against someone
who can read the whole data folder, which is why the key may come from the environment instead.

The Mac app keeps the key out of the data folder (DEC-117): a new desktop database is encrypted from the start, the
key is in the login Keychain, and `db.keychain` beside the database names the Keychain entry. A key that can't be
read is an error, never a reason to make a new one.
"""

import os
import secrets
import subprocess
from pathlib import Path

SERVICE = "legallens-desktop-db"
_SECURITY = "/usr/bin/security"
_NOT_FOUND = 44  # errSecItemNotFound, as the `security` tool exits
_cache: dict[str, str] = {}


class KeychainError(RuntimeError):
    pass


def keychain_marker(db_path: Path) -> Path:
    return db_path.parent / "db.keychain"


def _read_item(account: str) -> str | None:
    found = subprocess.run(
        [_SECURITY, "find-generic-password", "-a", account, "-s", SERVICE, "-w"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if found.returncode == _NOT_FOUND:
        return None
    if found.returncode != 0:
        raise KeychainError("The Keychain did not give the database key.")
    return found.stdout.strip()


def _store_item(account: str, key: str) -> None:
    if any(c in account for c in '"\\\n'):
        raise KeychainError("The data folder's path can't be used as a Keychain account.")
    # Through stdin: an argument would show the key in the process list.
    command = f'add-generic-password -a "{account}" -s {SERVICE} -w {key}\n'
    subprocess.run([_SECURITY, "-i"], input=command, capture_output=True, text=True, timeout=60, check=True)


def use_keychain(db_path: Path, key: str | None = None) -> None:
    """Keep this database's key in the Keychain: `key`, or the one already there, or a new one."""
    account = str(db_path.parent.resolve())
    held = _read_item(account)
    if held is None:
        held = key or secrets.token_hex(32)
        _store_item(account, held)
        if _read_item(account) != held:
            raise KeychainError("The database key was not saved in the Keychain.")
    elif key is not None and key.lower() != held.lower():
        raise KeychainError("The Keychain already holds a different key for this folder.")
    db_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    keychain_marker(db_path).write_text(account)


def encrypt_new_database(db_path: Path) -> None:
    """For the Mac app, before the database is first created. An existing one is left to `db encrypt`."""
    chosen = os.environ.get("LEGALLENS_DB_ENCRYPTION", "auto").lower() != "auto" or "LEGALLENS_DB_KEY" in os.environ
    if chosen or db_path.exists() or key_file(db_path).exists():
        return
    use_keychain(db_path)


def key_file(db_path: Path) -> Path:
    return db_path.parent / "db.key"


def encryption_enabled(db_path: Path) -> bool:
    mode = os.environ.get("LEGALLENS_DB_ENCRYPTION", "auto").lower()
    if mode == "on":
        return True
    if mode == "off":
        return False
    if "LEGALLENS_DB_KEY" in os.environ:
        return True
    return key_file(db_path).exists() or keychain_marker(db_path).exists()


def load_key(db_path: Path, *, create: bool = True) -> str | None:
    """The key as 64 hex characters, or None when encryption is off."""
    if not encryption_enabled(db_path):
        return None
    from_env = os.environ.get("LEGALLENS_DB_KEY")
    if from_env:
        if len(from_env) != 64 or any(c not in "0123456789abcdefABCDEF" for c in from_env):
            raise ValueError("LEGALLENS_DB_KEY must be 64 hex characters.")
        return from_env.lower()
    marker = keychain_marker(db_path)
    if marker.exists():
        account = marker.read_text().strip()
        if account not in _cache:
            held = _read_item(account)
            if held is None:
                raise KeychainError("The database key is missing from the Keychain.")
            _cache[account] = held
        return _cache[account]
    path = key_file(db_path)
    if path.exists():
        return path.read_text().strip()
    if not create:
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    key = secrets.token_hex(32)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write(key)
    return key


def pragma_key(key: str) -> str:
    return f"PRAGMA key = \"x'{key}'\""
