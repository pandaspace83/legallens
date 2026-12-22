"""A signed-in desktop app for the tests: real sign-in, a fake malware scanner, its own documents folder."""

import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pyotp
import pytest
from fastapi.testclient import TestClient

from legallens.config import Settings
from legallens.db.engine import Database
from legallens.db.models import User
from legallens.ids import new_id
from legallens.ingestion.scanner import ScanResult
from legallens.main import create_app
from legallens.services import auth as auth_service
from tests.conftest import EMBED_DIM

PASSWORD = "correct horse battery staple"
SECRET = "OUTSIDE-THE-FOLDER"


class FakeScanner:
    kind = "clamd"
    answer: Any = ScanResult("clean")

    def scan(self, path: Path) -> ScanResult:
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer  # type: ignore[no-any-return]

    def ping(self) -> bool:
        return True


def desktop(tmp_path: Path, **overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "app_mode": "desktop",
        "data_dir": tmp_path / "data",
        "backup_dir": tmp_path / "backups",
        "documents_dir": tmp_path / "docs",
        "converter": "fast",
        "embedder": "hash",
        "embed_dim": EMBED_DIM,
        "reranker": "none",
        "orchestrator": "stub",
        **overrides,
    }
    return Settings(_env_file=None, **values)  # type: ignore[call-arg]


@dataclass
class Desk:
    client: TestClient
    settings: Settings
    docs: Path
    outside: Path
    scanner: FakeScanner
    matter: str

    def listing(self) -> dict[str, Any]:
        response = self.client.get("/api/v1/document-folder")
        assert response.status_code == 200, response.text
        return response.json()  # type: ignore[no-any-return]

    def names(self) -> list[str]:
        return [f["path"] for f in self.listing()["files"]]

    def add(self, path: str, origin: str = "client") -> Any:
        return self.client.post(
            f"/api/v1/matters/{self.matter}/documents/from-folder", json={"path": path, "origin": origin}
        )

    def documents(self) -> list[dict[str, Any]]:
        return self.client.get(f"/api/v1/matters/{self.matter}/documents").json()["items"]  # type: ignore[no-any-return]

    def leftovers(self) -> list[Path]:
        return list(self.settings.tmp_dir.iterdir())


@contextmanager
def open_desk(
    tmp_path: Path, template_db: Path, monkeypatch: pytest.MonkeyPatch, matter: dict[str, str], **overrides: Any
) -> Iterator[Desk]:
    settings = desktop(tmp_path, **overrides)
    settings.ensure_dirs()
    shutil.copy(template_db, settings.db_path)
    scanner = FakeScanner()
    monkeypatch.setattr("legallens.api.v1.documents.get_scanner", lambda _settings: scanner)
    sealed, seed, _ = auth_service.new_totp(settings, "lawyer@example.com")
    database = Database(settings.db_path)
    with database.write() as db:
        db.add(
            User(
                id=new_id("user"),
                email="lawyer@example.com",
                name="Lawyer",
                password_hash=auth_service.hash_password(PASSWORD),
                totp_secret=sealed,
            )
        )
    database.dispose()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "private.txt").write_text(SECRET)
    headers = {"X-LegalLens-Request": "1"}
    with TestClient(create_app(settings), base_url="http://127.0.0.1", headers=headers) as client:
        assert client.get("/api/v1/document-folder").status_code == 401
        client.post("/api/v1/auth/login", json={"email": "lawyer@example.com", "password": PASSWORD})
        assert client.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(seed).now()}).status_code == 200
        matter_id = client.post("/api/v1/matters", json=matter).json()["id"]
        yield Desk(client, settings, tmp_path / "docs", outside, scanner, matter_id)
