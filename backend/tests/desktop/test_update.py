"""DT-6.6: the Mac app updates its own database after a restore-tested safety copy, and puts everything back if the
update fails. A database from a newer version is never touched."""

from pathlib import Path

import pytest
from sqlalchemy import func, select, text

from legallens.backup import verify_backup
from legallens.config import Settings
from legallens.db import crypto
from legallens.db.engine import Database
from legallens.db.migrate import current_revision, head_revision, upgrade
from legallens.db.models import User
from legallens.desktop import checks, update
from legallens.desktop import run as run_module
from legallens.desktop.run import _ready
from legallens.samples.seed import ensure_user
from tests.conftest import EMBED_DIM
from tests.desktop.test_run import FakeScreen
from tests.security.desk import desktop

PREVIOUS = "0005"


@pytest.fixture
def old_install(tmp_path: Path) -> Settings:
    """An encrypted Mac-app database one version behind this code, with an account in it."""
    settings = desktop(tmp_path)
    settings.ensure_dirs()
    crypto.encrypt_new_database(settings.db_path)
    upgrade(settings.db_path, revision=PREVIOUS, embed_dim=EMBED_DIM)
    database = Database(settings.db_path)
    ensure_user(database, settings)
    database.dispose()
    return settings


def _version(settings: Settings) -> str | None:
    database = Database(settings.db_path)
    try:
        return current_revision(database)
    finally:
        database.dispose()


def _users(settings: Settings) -> int:
    database = Database(settings.db_path)
    try:
        with database.read() as db:
            return int(db.execute(select(func.count()).select_from(User)).scalar_one())
    finally:
        database.dispose()


def _problem(settings: Settings) -> checks.Problem | None:
    return checks._database(settings)


def test_an_older_database_is_offered_an_update_button(old_install: Settings) -> None:
    problem = _problem(old_install)
    assert problem is not None and problem.blocks
    assert problem.repair is not None and problem.repair_label == "Update Now"
    assert str(old_install.backup_dir) in problem.fix
    assert _version(old_install) == PREVIOUS  # asking changes nothing


def test_the_update_makes_a_safety_copy_that_restores_then_updates(old_install: Settings) -> None:
    problem = _problem(old_install)
    assert problem is not None and problem.repair is not None
    problem.repair()

    assert _version(old_install) == head_revision() and _users(old_install) == 1
    assert _problem(old_install) is None
    [copy] = list(old_install.backup_dir.glob("legallens-before-update-*.llbackup"))
    assert oct(copy.stat().st_mode & 0o777) == "0o600" and oct(old_install.backup_dir.stat().st_mode & 0o777) == "0o700"
    key = crypto.load_key(old_install.db_path, create=False)
    # The copy is of the old database, and it restores: its manifest names the version it really was.
    assert "Restore test passed." in verify_backup(copy, key=key)


def test_a_database_from_a_newer_version_is_left_alone(old_install: Settings) -> None:
    database = Database(old_install.db_path)
    with database.write() as db:
        db.execute(text("UPDATE alembic_version SET version_num = '9999'"))
    database.dispose()

    problem = _problem(old_install)
    assert problem is not None and problem.blocks and problem.repair is None
    assert "newer version" in problem.title
    assert not old_install.backup_dir.exists()
    assert _version(old_install) == "9999"


def test_a_failed_update_puts_the_old_database_back(old_install: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    def break_after_changing(*args: object, **kwargs: object) -> None:
        upgrade(*args, **kwargs)  # type: ignore[arg-type]
        raise RuntimeError("the disk filled up")

    monkeypatch.setattr(update, "upgrade", break_after_changing)
    with pytest.raises(update.UpdateFailed) as failure:
        update.update_database(old_install)

    assert failure.value.restored and failure.value.copy is not None and failure.value.copy.exists()
    assert _version(old_install) == PREVIOUS and _users(old_install) == 1
    assert not list(old_install.data_dir.glob("*.restoring"))


def test_a_database_that_stays_behind_counts_as_a_failure(
    old_install: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(update, "upgrade", lambda *args, **kwargs: None)
    with pytest.raises(update.UpdateFailed) as failure:
        update.update_database(old_install)
    assert failure.value.restored and _version(old_install) == PREVIOUS


def test_no_safety_copy_means_no_update(old_install: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    def no_room(settings: Settings) -> Path:
        raise OSError("no space left on device")

    monkeypatch.setattr(update, "_safety_copy", no_room)
    with pytest.raises(update.UpdateFailed) as failure:
        update.update_database(old_install)
    assert failure.value.copy is None and failure.value.restored
    assert _version(old_install) == PREVIOUS


def test_a_damaged_safety_copy_is_not_trusted(old_install: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    def damaged(path: Path, *, key: str | None = None) -> list[str]:
        raise ValueError("legallens.db does not match its hash: the backup is damaged.")

    monkeypatch.setattr(update, "verify_backup", damaged)
    with pytest.raises(update.UpdateFailed) as failure:
        update.update_database(old_install)
    assert failure.value.copy is None
    assert _version(old_install) == PREVIOUS  # the update never started
    assert not list(old_install.backup_dir.glob("*.llbackup"))  # nothing looks like a good copy
    assert len(list(old_install.backup_dir.glob("*.llbackup.unverified"))) == 1


def test_a_failure_that_cannot_be_undone_says_so(old_install: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(update, "upgrade", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("x")))

    def cannot(settings: Settings, copy: Path) -> None:
        raise OSError("read-only")

    monkeypatch.setattr(update, "_put_back", cannot)
    with pytest.raises(update.UpdateFailed) as failure:
        update.update_database(old_install)
    assert not failure.value.restored and failure.value.copy is not None and failure.value.copy.exists()
    assert "Don't open LegalLens again" in run_module._failed(failure.value).fix


def test_errors_are_named_by_type_and_never_quote_the_database(
    old_install: Settings, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(update, "upgrade", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("a client's letter")))
    with caplog.at_level("DEBUG"), pytest.raises(update.UpdateFailed):
        update.update_database(old_install)
    assert "letter" not in caplog.text and all("letter" not in str(r.__dict__) for r in caplog.records)
    assert any(getattr(r, "error_type", None) == "RuntimeError" for r in caplog.records)


def test_the_button_updates_and_the_check_then_passes(old_install: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_module, "find_problems", lambda s: [p] if (p := _problem(s)) else [])
    screen = FakeScreen("fix")
    assert _ready(old_install, screen)
    assert screen.asked == [["LegalLens has a new version and needs to update your database."]]
    assert _version(old_install) == head_revision() and not screen.told


def test_a_failed_button_is_told_plainly_and_asks_again(old_install: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_module, "find_problems", lambda s: [p] if (p := _problem(s)) else [])
    monkeypatch.setattr(update, "_safety_copy", lambda s: (_ for _ in ()).throw(OSError("no space")))
    screen = FakeScreen("fix", "quit")
    assert not _ready(old_install, screen)
    [told] = screen.told
    assert "couldn't make the safety copy" in told.title and "Nothing was changed" in told.fix
    assert len(screen.asked) == 2 and _version(old_install) == PREVIOUS


def test_a_half_written_copy_is_removed(old_install: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    def disk_full(settings: Settings, target: Path) -> dict[str, object]:
        target.with_name(target.name + ".partial").write_bytes(b"\0" * 1024)
        raise OSError("no space left on device")

    monkeypatch.setattr(update, "create_backup", disk_full)
    with pytest.raises(update.UpdateFailed) as failure:
        update.update_database(old_install)
    assert failure.value.copy is None and not list(old_install.backup_dir.iterdir())
    assert _version(old_install) == PREVIOUS


def test_the_restore_test_runs_in_the_apps_own_temporary_folder(
    old_install: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """It writes the database key into its folder; that folder is emptied at every start, so a crash leaves no key."""
    seen: list[Path | None] = []

    def spy(path: Path, *, key: str | None = None, work_dir: Path | None = None) -> list[str]:
        seen.append(work_dir)
        return verify_backup(path, key=key, work_dir=work_dir)

    monkeypatch.setattr(update, "verify_backup", spy)
    update.update_database(old_install)
    assert seen == [old_install.tmp_dir]
    assert not list(old_install.tmp_dir.iterdir())  # and it cleaned up after itself
