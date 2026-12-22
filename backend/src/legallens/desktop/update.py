"""Update the Mac app's database by itself, after a safety copy that has been restore-tested (DT-6.6, DEC-120).

A new version of LegalLens can change the database. The lawyer should not need Terminal for that, and should not be
able to lose data by skipping a backup. So the update is one button: copy first, prove the copy restores, update,
check the result, and put the old database back if anything went wrong. A database that is newer than this app is
never touched, because an older app could damage it.

Nothing here reads a document. Errors are named by type and never quote the database (DEC-68).
"""

import hashlib
import json
import logging
import os
from pathlib import Path
from typing import Literal

from alembic.script import ScriptDirectory

from legallens.backup import MANIFEST, create_backup, verify_backup
from legallens.config import Settings
from legallens.db.crypto import load_key
from legallens.db.engine import Database
from legallens.db.migrate import MIGRATIONS_DIR, current_revision, head_revision, upgrade
from legallens.timeutil import utcnow

log = logging.getLogger("legallens.desktop")

State = Literal["current", "older", "newer_or_unknown"]


class UpdateFailed(Exception):
    """The update did not work. `copy` is the safety copy (None if it could not be made); `restored` says whether
    the database is as it was."""

    def __init__(self, copy: Path | None, *, restored: bool) -> None:
        super().__init__(f"update failed; safety copy at {copy}; old database restored: {restored}")
        self.copy = copy
        self.restored = restored


def state(database: Database) -> State:
    """Whether the database is at this version, behind it (so it can be updated), or something else."""
    now = current_revision(database)
    if now == head_revision():
        return "current"
    known = {script.revision for script in ScriptDirectory(str(MIGRATIONS_DIR)).walk_revisions()}
    return "older" if now in known else "newer_or_unknown"


def _safety_copy(settings: Settings) -> Path:
    """A full backup, then a restore into a throwaway folder: a copy that cannot be restored is not a safety copy."""
    key = load_key(settings.db_path, create=False)
    if key is None:
        raise ValueError("The database is not encrypted.")
    settings.backup_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = settings.backup_dir / f"legallens-before-update-{utcnow():%Y%m%d-%H%M%S}.llbackup"
    try:
        create_backup(settings, target)
    except Exception:
        # A half-written copy is no use, and it may hold the space that ran out.
        target.with_name(target.name + ".partial").unlink(missing_ok=True)
        raise
    # The restore test writes the database key into its folder. The app's own temporary folder is private to this
    # user and emptied at every start, so a crash in the middle leaves nothing behind for long.
    settings.tmp_dir.mkdir(parents=True, exist_ok=True)
    try:
        verify_backup(target, key=key, work_dir=settings.tmp_dir)
    except Exception:
        # Kept, since it may be fine, but under a name that says it was not proven to restore.
        if target.exists():
            target.rename(target.with_name(target.name + ".unverified"))
        raise
    return target


def _put_back(settings: Settings, copy: Path) -> None:
    """Replaces the database file with the one in the safety copy, after checking its hash."""
    import zipfile

    with zipfile.ZipFile(copy) as archive:
        expected = json.loads(archive.read(MANIFEST))["members"]["legallens.db"]
        staging = settings.db_path.with_name(settings.db_path.name + ".restoring")
        digest = hashlib.sha256()
        with archive.open("legallens.db") as source, staging.open("wb") as out:
            for block in iter(lambda: source.read(1 << 20), b""):
                digest.update(block)
                out.write(block)
            out.flush()
            os.fsync(out.fileno())
    if digest.hexdigest() != expected:
        staging.unlink(missing_ok=True)
        raise ValueError("The safety copy does not match its hash.")
    for leftover in ("-wal", "-shm"):
        settings.db_path.with_name(settings.db_path.name + leftover).unlink(missing_ok=True)
    os.replace(staging, settings.db_path)


def update_database(settings: Settings) -> Path:
    """Returns the safety copy. Raises `UpdateFailed` when the copy could not be made, or the update did not work."""
    try:
        copy = _safety_copy(settings)
    except Exception as exc:
        log.error("safety_copy_failed", extra={"error_type": type(exc).__name__})
        # Nothing was changed, so there is nothing to put back.
        raise UpdateFailed(None, restored=True) from exc
    try:
        upgrade(settings.db_path, embed_dim=settings.embed_dim)
        database = Database(settings.db_path)
        try:
            if current_revision(database) != head_revision():
                raise RuntimeError("the database is not at this version after the update")
        finally:
            database.dispose()
    except Exception as exc:
        log.error("update_failed", extra={"error_type": type(exc).__name__})
        try:
            _put_back(settings, copy)
        except Exception as undo:
            log.error("put_back_failed", extra={"error_type": type(undo).__name__})
            raise UpdateFailed(copy, restored=False) from exc
        raise UpdateFailed(copy, restored=True) from exc
    log.info("database_updated")
    return copy
