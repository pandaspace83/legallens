"""DT-4.2, DT-4.5: the Mac's Save and folder dialogs. The page never names a path; only the lawyer's choice is used."""

import io
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from legallens.config import Settings
from legallens.services.dialogs import suggested_name
from tests.conftest import Api
from tests.security.desk import Desk, desktop, open_desk

MATTER = {"name": "Smith v. Acme", "client_name": "Smith LLC", "our_side": "defendant"}
SAVE = "/api/v1/exports/save"
CHOOSE = "/api/v1/document-folder/choose"


class FakeDialogs:
    def __init__(self) -> None:
        self.answer: Path | None = None
        self.asked: list[Any] = []

    def save_as(self, name: str) -> Path | None:
        self.asked.append(name)
        return self.answer

    def choose_folder(self, start: Path) -> Path | None:
        self.asked.append(start)
        return self.answer


@pytest.fixture
def desk(tmp_path: Path, template_db: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Desk]:
    with open_desk(tmp_path, template_db, monkeypatch, MATTER) as d:
        yield d


@pytest.fixture
def dialogs(desk: Desk) -> FakeDialogs:
    fake = FakeDialogs()
    desk.client.app.state.dialogs = fake  # type: ignore[attr-defined]
    return fake


def save(desk: Desk, name: str = "Letter.docx", content: bytes = b"PK-letter") -> Any:
    return desk.client.post(SAVE, files={"file": (name, io.BytesIO(content))})


# ---------------------------------------------------------------- saving an export


def test_the_export_goes_where_the_lawyer_chose(desk: Desk, dialogs: FakeDialogs, tmp_path: Path) -> None:
    dialogs.answer = tmp_path / "Reply to Acme.docx"
    assert save(desk).json() == {"saved": True}
    assert dialogs.asked == ["Letter.docx"]
    assert dialogs.answer.read_bytes() == b"PK-letter"


def test_replacing_a_file_leaves_nothing_of_the_old_one(desk: Desk, dialogs: FakeDialogs, tmp_path: Path) -> None:
    dialogs.answer = tmp_path / "old.docx"
    dialogs.answer.write_bytes(b"x" * 5000)
    assert save(desk).json() == {"saved": True}
    assert dialogs.answer.read_bytes() == b"PK-letter"


def test_cancel_saves_nothing_and_says_so(desk: Desk, dialogs: FakeDialogs, tmp_path: Path) -> None:
    before = sorted(tmp_path.rglob("*.docx"))
    assert save(desk).json() == {"saved": False}
    assert sorted(tmp_path.rglob("*.docx")) == before


def test_a_place_that_cannot_be_written_is_reported(desk: Desk, dialogs: FakeDialogs, tmp_path: Path) -> None:
    dialogs.answer = tmp_path / "gone" / "Letter.docx"
    response = save(desk)
    assert (response.status_code, response.json()["code"]) == (409, "file_not_saved")
    assert "gone" not in response.text


@pytest.mark.parametrize("name", ["run.command", "x.app", "letter", ".zshrc", "", "letter.docx.sh"])
def test_only_our_own_kinds_of_file(desk: Desk, dialogs: FakeDialogs, tmp_path: Path, name: str) -> None:
    dialogs.answer = tmp_path / "never"
    assert save(desk, name or "x").status_code == 415
    assert not dialogs.asked and not dialogs.answer.exists()


@pytest.mark.parametrize(
    ("given", "shown"),
    [
        ("../../.ssh/Letter.docx", "Letter.docx"),
        ("C:\\temp\\Letter.docx", "Letter.docx"),
        (".hidden.DOCX", "hidden.docx"),
        ("a:b\u202e\n.zip", "a-b.zip"),
        ("é" * 300 + ".docx", "é" * 120 + ".docx"),
    ],
)
def test_the_suggested_name_is_a_plain_one(given: str, shown: str) -> None:
    assert suggested_name(given) == shown


# ---------------------------------------------------------------- choosing the folder


def test_another_folder_is_used_and_remembered(desk: Desk, dialogs: FakeDialogs, tmp_path: Path) -> None:
    desk.settings.documents_dir = None
    other = tmp_path / "Other é folder"
    other.mkdir()
    (other / "Notice.txt").write_text("x")
    dialogs.answer = other
    response = desk.client.post(CHOOSE)
    assert response.status_code == 200, response.text
    assert response.json()["folder"] == str(other)
    assert desk.names() == ["Notice.txt"]
    assert desk.add("Notice.txt").status_code == 202
    again = Settings(_env_file=None, app_mode="desktop", data_dir=desk.settings.data_dir)  # type: ignore[call-arg]
    assert again.documents_path == other


def test_cancel_keeps_the_folder(desk: Desk, dialogs: FakeDialogs, tmp_path: Path, monkeypatch: Any) -> None:
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    desk.settings.documents_dir = None
    (tmp_path / "LegalLens Documents").mkdir()
    assert desk.client.post(CHOOSE).json()["folder"] == str(tmp_path / "LegalLens Documents")
    assert dialogs.asked == [tmp_path / "LegalLens Documents"]
    assert not desk.settings.documents_choice_path.exists()


@pytest.mark.parametrize("place", ["Desktop/Client files", "Documents", "Library/Mobile Documents/x", "", "data"])
def test_the_same_places_are_refused(
    desk: Desk, dialogs: FakeDialogs, tmp_path: Path, monkeypatch: Any, place: str
) -> None:
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    desk.settings.documents_dir = None
    dialogs.answer = tmp_path / place
    dialogs.answer.mkdir(parents=True, exist_ok=True)
    response = desk.client.post(CHOOSE)
    assert (response.status_code, response.json()["code"]) == (422, "folder_not_allowed")
    assert not desk.settings.documents_choice_path.exists()


def test_a_link_to_a_folder_is_refused(desk: Desk, dialogs: FakeDialogs, tmp_path: Path) -> None:
    desk.settings.documents_dir = None
    dialogs.answer = tmp_path / "link"
    dialogs.answer.symlink_to(desk.outside)
    assert desk.client.post(CHOOSE).status_code == 422


def test_a_folder_set_by_hand_is_not_changed(desk: Desk, dialogs: FakeDialogs) -> None:
    response = desk.client.post(CHOOSE)
    assert (response.status_code, response.json()["code"]) == (409, "folder_fixed")
    assert not dialogs.asked


def test_a_chosen_folder_that_went_bad_does_not_stop_the_app(desk: Desk, tmp_path: Path, monkeypatch: Any) -> None:
    """It can be changed only inside the app, so the app must open. The folder itself stays closed."""
    from legallens.main import create_app
    from legallens.startup import desktop_problems

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    desk.settings.documents_dir = None
    for bad in (tmp_path / "Desktop" / "x", tmp_path / "unplugged disk"):
        desk.settings.documents_choice_path.write_text(str(bad))
        assert desktop_problems(desk.settings) == []
        response = desk.client.get("/api/v1/document-folder")
        assert (response.status_code, response.json()["code"]) == (409, "folder_unavailable")
    from fastapi.testclient import TestClient

    with TestClient(create_app(desk.settings), base_url="http://127.0.0.1"):
        pass
    assert not bad.exists()  # a missing disk's folder is never made up


# ---------------------------------------------------------------- who may ask


@pytest.mark.parametrize("path", [SAVE, CHOOSE])
def test_it_needs_the_window_and_a_signed_in_lawyer(desk: Desk, path: str) -> None:
    files = {"file": ("a.docx", b"x")} if path == SAVE else None
    assert desk.client.post(path, files=files).json()["code"] == "no_window"
    desk.client.app.state.dialogs = dialogs = FakeDialogs()  # type: ignore[attr-defined]
    del desk.client.headers["X-LegalLens-Request"]
    assert desk.client.post(path, files=files).json()["code"] == "csrf_header_missing"
    desk.client.headers["X-LegalLens-Request"] = "1"
    desk.client.cookies.clear()
    assert desk.client.post(path, files=files).status_code == 401
    assert not dialogs.asked


@pytest.mark.parametrize("path", [SAVE, CHOOSE])
def test_the_web_app_has_neither(api: Api, path: str) -> None:
    files = {"file": ("a.docx", b"x")} if path == SAVE else None
    assert api.client.post(path, files=files).json()["code"] == "desktop_only"


def test_settings_made_by_hand_still_win(tmp_path: Path) -> None:
    settings = desktop(tmp_path)
    settings.ensure_dirs()
    settings.documents_choice_path.write_text("/somewhere/else")
    assert settings.documents_path == tmp_path / "docs"
