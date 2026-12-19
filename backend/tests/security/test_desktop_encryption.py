"""DEC-117: the Mac app's database is encrypted from the start, with its key in the Keychain (a stand-in here)."""

import sqlite3
from pathlib import Path

import pytest
from typer.testing import CliRunner

from legallens import cli, secretbox
from legallens.backup import create_backup, restore_backup
from legallens.db import crypto
from legallens.db.convert import is_plain
from legallens.db.engine import Database
from legallens.db.migrate import upgrade
from legallens.db.models import User
from legallens.ids import new_id
from legallens.services import auth
from tests.conftest import EMBED_DIM
from tests.security.desk import desktop

PASSWORD = "correct horse battery staple"


def _create_account(monkeypatch: pytest.MonkeyPatch, settings: object) -> None:
    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    result = CliRunner().invoke(cli.app, ["user", "create", "--email", "lawyer@example.com", "--password", PASSWORD])
    assert result.exit_code == 0, result.output


def test_the_first_account_creates_an_encrypted_database_and_no_key_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, keychain: dict[str, str]
) -> None:
    settings = desktop(tmp_path)
    _create_account(monkeypatch, settings)

    assert not is_plain(settings.db_path)
    with pytest.raises(sqlite3.DatabaseError):
        sqlite3.connect(settings.db_path).execute("SELECT count(*) FROM users").fetchone()
    assert not (settings.data_dir / "db.key").exists()
    (key,) = keychain.values()
    assert all(key.encode() not in p.read_bytes() for p in settings.data_dir.rglob("*") if p.is_file())


def test_a_key_that_is_gone_is_an_error_not_a_new_key(tmp_path: Path, keychain: dict[str, str]) -> None:
    path = tmp_path / "data" / "legallens.db"
    crypto.encrypt_new_database(path)
    upgrade(path, embed_dim=EMBED_DIM)
    keychain.clear()
    crypto._cache.clear()

    with pytest.raises(crypto.KeychainError):
        Database(path)
    assert not keychain


def test_an_existing_plain_database_is_left_to_db_encrypt(
    tmp_path: Path, template_db: Path, monkeypatch: pytest.MonkeyPatch, keychain: dict[str, str]
) -> None:
    settings = desktop(tmp_path)
    settings.ensure_dirs()
    settings.db_path.write_bytes(template_db.read_bytes())
    crypto.encrypt_new_database(settings.db_path)
    assert is_plain(settings.db_path) and not keychain

    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    result = CliRunner().invoke(cli.app, ["db", "encrypt"])

    assert result.exit_code == 0, result.output
    assert not is_plain(settings.db_path) and len(keychain) == 1
    assert not (settings.data_dir / "db.key").exists()


def test_a_restored_backup_opens_and_its_authenticator_seed_unseals(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, keychain: dict[str, str]
) -> None:
    settings = desktop(tmp_path)
    crypto.encrypt_new_database(settings.db_path)
    settings.ensure_dirs()
    upgrade(settings.db_path, embed_dim=EMBED_DIM)
    sealed, seed, _ = auth.new_totp(settings, "lawyer@example.com")
    database = Database(settings.db_path)
    with database.write() as db:
        db.add(User(id=new_id("user"), email="lawyer@example.com", name="L", password_hash="x", totp_secret=sealed))
    database.dispose()
    archive = tmp_path / "copy.llbackup"
    create_backup(settings, archive)
    (key,) = keychain.values()

    restored = desktop(tmp_path, data_dir=tmp_path / "restored")
    restore_backup(archive, restored.data_dir, key=key)

    database = Database(restored.db_path)
    with database.read() as db:
        user = auth.find_user(db, "lawyer@example.com")
        assert user is not None and user.totp_secret is not None
        assert secretbox.unseal(restored, user.totp_secret) == seed
    database.dispose()
