"""DT-2: the desktop app reads documents from its one folder and nowhere else (DEC-110)."""

import os
import shutil
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pyotp
import pytest
from fastapi.testclient import TestClient

from legallens.config import Settings
from legallens.db.engine import Database
from legallens.db.models import User
from legallens.errors import ApiError
from legallens.ids import new_id
from legallens.ingestion.scanner import ScannerUnavailable, ScanResult
from legallens.jobs.worker import run_pending
from legallens.main import create_app
from legallens.services import auth as auth_service
from legallens.services import folder
from legallens.startup import UnsafeSettings, check_startup
from tests.conftest import EMBED_DIM, Api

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


@pytest.fixture
def desk(tmp_path: Path, template_db: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Desk]:
    settings = desktop(tmp_path)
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
        body = {"name": "Smith v. Acme", "client_name": "Smith", "our_side": "defendant"}
        matter = client.post("/api/v1/matters", json=body).json()["id"]
        yield Desk(client, settings, tmp_path / "docs", outside, scanner, matter)


# ---------------------------------------------------------------- the ordinary path


def test_the_folder_is_made_at_start_and_listed(desk: Desk) -> None:
    assert desk.docs.is_dir()
    assert desk.listing() == {"folder": str(desk.docs), "files": [], "skipped": 0, "truncated": False}
    (desk.docs / "b.txt").write_text("hello")
    (desk.docs / "Smith").mkdir()
    (desk.docs / "Smith" / "Müller letter.TXT").write_text("hello")
    (desk.docs / ".hidden.txt").write_text("x")
    (desk.docs / "photo.png").write_text("x")
    listing = desk.listing()
    assert [f["path"] for f in listing["files"]] == ["b.txt", "Smith/Müller letter.TXT"]
    assert listing["files"][0]["size_bytes"] == 5
    assert listing["skipped"] == 1  # the picture; hidden files aren't mentioned


def test_a_file_is_added_read_and_the_original_is_untouched(desk: Desk, samples_dir: Path) -> None:
    original = desk.docs / "Smith" / "smith_msa_v3.pdf"
    original.parent.mkdir()
    shutil.copy(samples_dir / "smith_msa_v3.pdf", original)
    before = original.read_bytes()
    accepted = desk.add("Smith/smith_msa_v3.pdf", "other_party")
    assert accepted.status_code == 202, accepted.text
    run_pending(desk.client.app.state.database, desk.settings)  # type: ignore[attr-defined]
    (document,) = desk.documents()
    assert (document["filename"], document["origin"], document["status"]) == (
        "smith_msa_v3.pdf",
        "other_party",
        "ready",
    )
    assert original.read_bytes() == before
    again = desk.add("Smith/smith_msa_v3.pdf")
    assert (again.status_code, again.json()["code"]) == (409, "duplicate_document")
    assert desk.leftovers() == []


def test_the_upload_checks_still_apply(desk: Desk) -> None:
    (desk.docs / "letter.txt").write_text("A letter.")
    (desk.docs / "empty.txt").write_text("")
    (desk.docs / "fake.pdf").write_bytes(b"\x7fELF\x00\x01\x02")
    assert desk.add("empty.txt").status_code in (415, 422)
    assert desk.add("fake.pdf").json()["code"] == "unsupported_type"
    desk.scanner.answer = ScannerUnavailable("down")
    assert desk.add("letter.txt").json()["code"] == "scanner_unavailable"
    assert desk.documents() == []
    desk.scanner.answer = ScanResult("infected", "Eicar")
    assert desk.add("letter.txt").json()["code"] == "malware_detected"
    with (desk.docs / "big.txt").open("wb") as big:
        big.truncate(desk.settings.max_upload_bytes + 1)
    assert desk.add("big.txt").status_code == 413
    assert desk.leftovers() == []


def test_a_closed_matter_takes_no_files(desk: Desk) -> None:
    (desk.docs / "letter.txt").write_text("A letter.")
    closed = desk.client.post(f"/api/v1/matters/{desk.matter}/close")
    assert closed.status_code == 200, closed.text
    assert desk.add("letter.txt").json()["code"] == "matter_closed"


# ---------------------------------------------------------------- nothing outside the folder


def test_paths_that_leave_the_folder_are_refused(desk: Desk) -> None:
    (desk.docs / "Smith").mkdir()
    (desk.docs / "letter.txt").write_text("A letter.")
    (desk.docs / ".secret.txt").write_text("x")
    absolute = str(desk.outside / "private.txt")
    for path in (
        "../outside/private.txt",
        "Smith/../../outside/private.txt",
        "Smith/../letter.txt",
        absolute,
        "/" + absolute,
        "./letter.txt",
        "Smith//letter.txt",
        "letter.txt/",
        ".secret.txt",
        "~/private.txt",
        "letter.txt\0.txt",
        "\ud800.txt",
        "missing.txt",
        "a/" * 12 + "letter.txt",
        "x" * 300 + ".txt",
    ):
        with pytest.raises(ApiError) as caught, folder.open_file(desk.settings, path):
            pass
        assert caught.value.code in ("file_not_in_folder", "unsupported_type"), path
        assert SECRET not in caught.value.detail
    assert desk.add("../outside/private.txt").json()["code"] == "file_not_in_folder"
    assert desk.add(absolute).json()["code"] == "file_not_in_folder"
    assert desk.documents() == []


def test_links_are_neither_listed_nor_read(desk: Desk) -> None:
    (desk.docs / "link.txt").symlink_to(desk.outside / "private.txt")
    (desk.docs / "linked").symlink_to(desk.outside, target_is_directory=True)
    os.link(desk.outside / "private.txt", desk.docs / "hard.txt")
    os.mkfifo(desk.docs / "pipe.txt")
    (desk.docs / "folder.txt").mkdir()
    listing = desk.listing()
    assert listing["files"] == []
    assert listing["skipped"] == 4
    for path in ("link.txt", "linked/private.txt", "hard.txt", "pipe.txt", "folder.txt"):
        assert desk.add(path).json()["code"] == "file_not_in_folder", path
    assert desk.documents() == []
    assert desk.leftovers() == []


def test_a_file_or_subfolder_swapped_for_a_link_after_listing_is_refused(desk: Desk) -> None:
    (desk.docs / "letter.txt").write_text("A letter.")
    (desk.docs / "Smith").mkdir()
    (desk.docs / "Smith" / "private.txt").write_text("harmless")
    assert desk.names() == ["letter.txt", "Smith/private.txt"]
    (desk.docs / "letter.txt").unlink()
    (desk.docs / "letter.txt").symlink_to(desk.outside / "private.txt")
    shutil.rmtree(desk.docs / "Smith")
    (desk.docs / "Smith").symlink_to(desk.outside, target_is_directory=True)
    for path in ("letter.txt", "Smith/private.txt"):
        assert desk.add(path).json()["code"] == "file_not_in_folder", path


def test_the_folder_itself_swapped_for_a_link_or_removed(desk: Desk) -> None:
    desk.docs.rmdir()
    assert desk.client.get("/api/v1/document-folder").json()["code"] == "folder_unavailable"
    desk.docs.symlink_to(desk.outside, target_is_directory=True)
    assert desk.client.get("/api/v1/document-folder").json()["code"] == "folder_unavailable"
    assert desk.add("private.txt").json()["code"] == "folder_unavailable"


def test_the_upload_route_is_off_in_desktop_mode(desk: Desk) -> None:
    response = desk.client.post(
        f"/api/v1/matters/{desk.matter}/documents",
        files={"file": ("letter.txt", b"A letter.")},
        data={"origin": "client"},
    )
    assert (response.status_code, response.json()["code"]) == (403, "upload_disabled")
    assert desk.documents() == []


def test_show_in_finder_opens_the_folder_and_nothing_else(desk: Desk, monkeypatch: pytest.MonkeyPatch) -> None:
    ran: list[list[str]] = []
    monkeypatch.setattr("legallens.services.folder.subprocess.run", lambda args, **_: ran.append(args))
    # Whatever the request says, the command is the same.
    response = desk.client.post("/api/v1/document-folder/show?path=/etc", json={"path": str(desk.outside)})
    assert response.status_code == 204, response.text
    assert ran == [["/usr/bin/open", "-a", "Finder", str(desk.docs)]]


def test_show_in_finder_says_so_when_it_cannot(desk: Desk, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(args: list[str], **_: object) -> None:
        raise FileNotFoundError(args[0])

    monkeypatch.setattr("legallens.services.folder.subprocess.run", fail)
    response = desk.client.post("/api/v1/document-folder/show")
    assert (response.status_code, response.json()["code"]) == (409, "finder_unavailable")

    shutil.rmtree(desk.docs)
    response = desk.client.post("/api/v1/document-folder/show")
    assert (response.status_code, response.json()["code"]) == (409, "folder_unavailable")


def test_show_in_finder_needs_the_app_header(desk: Desk, monkeypatch: pytest.MonkeyPatch) -> None:
    ran: list[list[str]] = []
    monkeypatch.setattr("legallens.services.folder.subprocess.run", lambda args, **_: ran.append(args))
    del desk.client.headers["X-LegalLens-Request"]
    assert desk.client.post("/api/v1/document-folder/show").status_code == 403
    assert ran == []


def test_the_folder_routes_are_off_in_web_mode(api: Api) -> None:
    matter = api.create_matter()["id"]
    assert api.client.get("/api/v1/document-folder").json()["code"] == "desktop_only"
    added = api.client.post(
        f"/api/v1/matters/{matter}/documents/from-folder", json={"path": "a.txt", "origin": "client"}
    )
    assert added.json()["code"] == "desktop_only"
    assert api.client.post("/api/v1/document-folder/show").json()["code"] == "desktop_only"


def test_a_long_listing_is_cut_and_says_so(desk: Desk, monkeypatch: pytest.MonkeyPatch) -> None:
    for n in range(5):
        (desk.docs / f"{n}.txt").write_text("x")
    monkeypatch.setattr(folder, "MAX_FILES", 3)
    listing = desk.listing()
    assert (len(listing["files"]), listing["truncated"]) == (3, True)


# ---------------------------------------------------------------- where the folder may be


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "home"
    for place in ("Desktop", "Documents", "Library/Mobile Documents", "Library/CloudStorage"):
        (path / place).mkdir(parents=True)
    monkeypatch.setenv("HOME", str(path))
    return path


def test_the_default_folder_is_allowed(tmp_path: Path, home: Path) -> None:
    settings = desktop(tmp_path, documents_dir=None)
    assert settings.documents_path == home / "LegalLens Documents"
    check_startup(settings)
    check_startup(desktop(tmp_path, documents_dir=Path("~/Cases")))


@pytest.mark.parametrize(
    "place",
    [
        "Desktop",
        "Desktop/Cases",
        "Documents/LegalLens",
        "documents/legallens",
        "Library/Mobile Documents/com~apple~CloudDocs/Cases",
        "Library/CloudStorage/Dropbox/Cases",
        "Cases/../Documents",
        "",
        "..",
        "../data",
        "../data/files",
    ],
)
def test_synced_shared_or_private_places_stop_the_start(tmp_path: Path, home: Path, place: str) -> None:
    with pytest.raises(UnsafeSettings, match="LEGALLENS_DOCUMENTS_DIR"):
        check_startup(desktop(tmp_path, documents_dir=home / place))


def test_a_link_or_a_relative_path_stops_the_start(tmp_path: Path, home: Path) -> None:
    (home / "sneaky").symlink_to(home / "Documents", target_is_directory=True)
    for place in (home / "sneaky", home / "sneaky" / "Cases", Path("Cases")):
        with pytest.raises(UnsafeSettings, match="LEGALLENS_DOCUMENTS_DIR"):
            check_startup(desktop(tmp_path, documents_dir=place))


@pytest.mark.skipif(sys.platform != "darwin", reason="needs a disk that ignores case")
def test_another_spelling_of_a_synced_folder_is_the_same_folder(tmp_path: Path, home: Path) -> None:
    assert (home / "DESKTOP").samefile(home / "Desktop")
    with pytest.raises(UnsafeSettings):
        check_startup(desktop(tmp_path, documents_dir=home / "DESKTOP" / "Cases"))
