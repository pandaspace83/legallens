"""DT-4.1, DT-4.3: starting, stopping and a second launch, with the real server and no display."""

import shutil
import subprocess
import sys
import threading
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from typer.testing import CliRunner

from legallens.cli import app as cli
from legallens.config import Settings, get_settings
from legallens.db.engine import Database
from legallens.desktop import checks, keychain
from legallens.desktop import run as run_module
from legallens.desktop.checks import Problem
from legallens.desktop.instance import Instance
from legallens.desktop.run import Answer, run
from legallens.samples.seed import ensure_user
from tests.security.desk import desktop


class FakeScreen:
    """Answers the dialogs from a list, and runs `use` while the window is open."""

    def __init__(self, *answers: Answer, use: Callable[["FakeScreen"], None] = lambda _: None) -> None:
        self.answers = list(answers)
        self.use = use
        self.told: list[Problem] = []
        self.asked: list[list[str]] = []
        self.origin = ""
        self.came_forward = threading.Event()

    def tell(self, problem: Problem) -> None:
        self.told.append(problem)

    def ask(self, problems: list[Problem]) -> Answer:
        self.asked.append([p.title for p in problems])
        return self.answers.pop(0)

    def window(self, origin: str, on_close: Callable[[], None]) -> "FakeScreen":
        self.origin = origin
        return self

    def show(self) -> None:
        self.use(self)

    def come_forward(self) -> None:
        self.came_forward.set()

    def save_as(self, name: str) -> Path | None:
        return None

    def choose_folder(self, start: Path) -> Path | None:
        return None


@pytest.fixture
def settings(tmp_path: Path, template_db: Path) -> Settings:
    s = desktop(tmp_path)
    s.ensure_dirs()
    shutil.copy(template_db, s.db_path)
    database = Database(s.db_path)
    ensure_user(database, s)
    database.dispose()
    return s


@pytest.fixture(autouse=True)
def all_well(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """A Mac with everything in place: the screens built and ClamAV answering."""
    page = tmp_path / "dist"
    page.mkdir()
    (page / "index.html").write_text("<title>LegalLens</title>")
    monkeypatch.setattr(Settings, "frontend_path", property(lambda _: page))
    monkeypatch.setattr("legallens.ingestion.scanner.ClamdScanner.ping", lambda _: True)


def test_the_window_shows_the_app_and_closing_it_stops_the_server(settings: Settings) -> None:
    def use(screen: FakeScreen) -> None:
        assert screen.origin.startswith("http://127.0.0.1:")
        assert "<title>LegalLens</title>" in httpx.get(f"{screen.origin}/").text
        health = httpx.get(f"{screen.origin}/api/v1/health").json()
        assert health["worker"]["ok"] and health["db"]["ok"]

    screen = FakeScreen(use=use)
    assert run(settings, screen) == 0
    assert not screen.asked and not screen.told
    with pytest.raises(httpx.ConnectError):
        httpx.get(f"{screen.origin}/api/v1/health")
    assert not [t for t in threading.enumerate() if t.name in ("legallens-server", "legallens-worker")]


def test_only_this_mac_can_reach_it_and_only_under_its_own_name(settings: Settings) -> None:
    def use(screen: FakeScreen) -> None:
        refused = httpx.get(f"{screen.origin}/api/v1/health", headers={"host": "legallens.evil.example"})
        assert refused.status_code == 400

    assert run(settings, FakeScreen(use=use)) == 0


def test_a_second_launch_brings_the_first_window_forward(settings: Settings) -> None:
    second = FakeScreen()

    def use(first: FakeScreen) -> None:
        for _ in range(2):  # every launch, not only the first
            first.came_forward.clear()
            assert run(settings, second) == 0
            assert first.came_forward.wait(5)

    assert run(settings, FakeScreen(use=use)) == 0
    assert second.origin == ""  # it opened no window of its own
    assert run(settings, third := FakeScreen()) == 0
    assert third.origin  # the first one gave the lock back


def test_a_crash_does_not_lock_the_lawyer_out(tmp_path: Path) -> None:
    code = (
        "import sys, pathlib, os, signal; from legallens.desktop.instance import Instance;"
        "i = Instance(pathlib.Path(sys.argv[1])); assert i.acquire(); i.listen(print);"
        "print('held', flush=True); signal.pause()"
    )
    holder = subprocess.Popen([sys.executable, "-c", code, str(tmp_path)], stdout=subprocess.PIPE, text=True)
    try:
        assert holder.stdout is not None and holder.stdout.readline() == "held\n"
        assert not Instance(tmp_path).acquire()
    finally:
        holder.kill()
        holder.wait()
    after = Instance(tmp_path)
    assert not after.ring()  # the pipe is still there, with nobody listening
    assert after.acquire()
    after.release()


def test_the_first_start_makes_the_database(tmp_path: Path) -> None:
    settings = desktop(tmp_path)
    screen = FakeScreen("quit")
    assert run(settings, screen) == 0
    assert settings.db_path.exists()
    assert screen.asked == [["There is no account to sign in with yet."]]
    assert screen.origin == ""


def test_unsafe_settings_are_told_and_nothing_is_created(tmp_path: Path) -> None:
    settings = desktop(tmp_path, llm_provider="claude")
    screen = FakeScreen()
    assert run(settings, screen) == 1
    assert "LEGALLENS_LLM_PROVIDER must be local" in screen.told[0].fix
    assert not settings.data_dir.exists()


def test_a_warning_can_be_checked_again_or_passed(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("legallens.ingestion.scanner.ClamdScanner.ping", lambda _: False)
    screen = FakeScreen("again", "open")
    assert run(settings, screen) == 0
    assert len(screen.asked) == 2 and "ClamAV" in screen.asked[0][0]
    assert screen.origin


def test_what_blocks_cannot_be_passed(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_module, "find_problems", lambda _: [Problem("a", "b", blocks=True), Problem("c", "d")])
    screen = FakeScreen("open")
    assert run(settings, screen) == 0
    assert screen.origin == ""


def test_a_failed_start_is_told_by_type_only(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(_: Settings) -> None:
        raise ValueError("a line from a client's letter")

    monkeypatch.setattr(run_module, "LocalServer", fail)
    screen = FakeScreen()
    assert run(settings, screen) == 1
    assert "ValueError" in screen.told[0].title
    assert "client" not in f"{screen.told}"
    assert Instance(settings.data_dir).acquire()


# ---------------------------------------------------------------- what is checked


def titles(settings: Settings) -> str:
    return " ".join(p.title for p in checks.find_problems(settings))


def test_nothing_is_said_when_all_is_well(settings: Settings) -> None:
    assert checks.find_problems(settings) == []


def test_ollama_stopped_or_missing_a_model(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    settings.orchestrator = "local"
    monkeypatch.setattr(checks, "missing_models", lambda _: None)
    assert "Ollama isn't running" in titles(settings)
    monkeypatch.setattr(checks, "missing_models", lambda _: ["llama3.2:3b"])
    [problem] = checks.find_problems(settings)
    assert "llama3.2:3b" in problem.title and "ollama pull llama3.2:3b" in problem.fix
    assert not problem.blocks


def test_search_and_reading_models(settings: Settings, tmp_path: Path) -> None:
    settings.embedder, settings.models_dir = "bge-m3", tmp_path / "none"
    assert "read and search documents" in titles(settings)
    settings.embedder, settings.converter, settings.docling_artifacts = "hash", "docling", tmp_path / "none"
    assert "read and search documents" in titles(settings)


def test_a_database_that_is_not_one_of_ours_is_not_updated(settings: Settings) -> None:
    import sqlite3

    with sqlite3.connect(settings.db_path) as db:
        db.execute("UPDATE alembic_version SET version_num = 'from-another-version'")
    [problem] = checks.find_problems(settings)
    assert problem.blocks and "newer version" in problem.title
    assert problem.repair is None  # the button is only for a database that is behind (test_update.py)


def test_a_damaged_database_is_named_by_type(settings: Settings) -> None:
    for extra in settings.data_dir.glob("legallens.db-*"):
        extra.unlink()
    settings.db_path.write_bytes(b"not a database, but words from a client's letter" * 100)
    [problem] = checks.find_problems(settings)
    assert problem.blocks and "can't be opened" in problem.title
    assert "letter" not in f"{problem}"


def test_the_screens_are_not_built(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(Settings, "frontend_path", property(lambda _: None))
    [problem] = checks.find_problems(settings)
    assert problem.blocks and "npm run build:app" in problem.fix


# ---------------------------------------------------------------- the key, and the command


def security(monkeypatch: pytest.MonkeyPatch, code: int, out: str) -> list[list[str]]:
    calls: list[list[str]] = []

    def fake(args: list[str], **_: Any) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        return subprocess.CompletedProcess(args, code, out, "")

    monkeypatch.setattr(keychain.subprocess, "run", fake)
    return calls


def test_the_key_comes_from_the_keychain_and_stays_in_this_process(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import os

    settings = desktop(tmp_path, anthropic_api_key=None)
    calls = security(monkeypatch, 0, "sk-ant-test\n")
    keychain.use_saved_key(settings)
    assert settings.anthropic_api_key is not None
    assert settings.anthropic_api_key.get_secret_value() == "sk-ant-test"
    assert "sk-ant-test" not in f"{settings!r} {dict(os.environ)}"
    keychain.use_saved_key(settings)
    assert len(calls) == 1  # a key that is already set is kept


def test_no_saved_key_leaves_general_mode_off(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = desktop(tmp_path, anthropic_api_key=None)
    security(monkeypatch, 44, "")
    keychain.use_saved_key(settings)
    assert settings.anthropic_api_key is None


@pytest.fixture
def clean_cache() -> Iterator[None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_the_command_is_for_a_mac(monkeypatch: pytest.MonkeyPatch, clean_cache: None) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    result = CliRunner().invoke(cli, ["desktop"])
    assert result.exit_code == 2 and "Mac only" in result.output
