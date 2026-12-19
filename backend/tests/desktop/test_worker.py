"""DT-4.1: the worker in its own process reads documents, and never stays behind when the window goes."""

import os
import signal
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import update

from legallens.config import Settings
from legallens.db.engine import Database
from legallens.db.models import Job
from legallens.db.scope import unscoped
from legallens.desktop import worker as worker_module
from legallens.desktop.worker import Worker
from tests.security.desk import Desk, desktop, open_desk

MATTER = {"name": "Smith v. Acme Corp", "client_name": "Smith Logistics LLC", "our_side": "defendant"}


def until(met: Callable[[], bool], seconds: float = 30) -> None:
    deadline = time.monotonic() + seconds
    while not met():
        assert time.monotonic() < deadline, "It didn't happen in time."
        time.sleep(0.05)


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def pid(worker: Worker) -> int:
    until(lambda: worker._child is not None)
    assert worker._child is not None
    return worker._child.pid


@pytest.fixture
def desk(tmp_path: Path, template_db: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Desk]:
    with open_desk(tmp_path, template_db, monkeypatch, MATTER) as opened:
        yield opened


@pytest.fixture
def worker(desk: Desk) -> Iterator[Worker]:
    started = Worker(desk.settings)
    started.start()
    yield started
    started.stop()


def read_one(desk: Desk, name: str) -> None:
    (desk.docs / name).write_text(f"Either party may end this agreement ({name}) by written notice of thirty days.\n")
    assert desk.add(name).status_code == 202

    def ready() -> bool:
        status = {d["filename"]: d["status"] for d in desk.documents()}[name]
        assert status != "failed"
        return status == "ready"  # type: ignore[no-any-return]

    until(ready)


def test_quitting_in_the_middle_of_a_document(desk: Desk, worker: Worker) -> None:
    read_one(desk, "notice.txt")
    child = pid(worker)
    assert child != os.getpid()

    # As if it were still reading: a claimed job, on its second try, with the readable copy it works on.
    database = Database(desk.settings.db_path)
    with database.write() as db, unscoped(db):
        db.execute(update(Job).values(status="running", attempts=2))
    copy = desk.settings.tmp_dir / "ingest-job_1" / "copy.txt"
    copy.parent.mkdir()
    copy.write_text("client text")

    started = time.monotonic()
    worker.stop()
    assert time.monotonic() - started < worker_module.STOP_SECONDS
    assert not alive(child)
    with database.read() as db, unscoped(db):
        [job] = db.query(Job).all()
        assert (job.status, job.attempts) == ("queued", 1)
    assert not copy.parent.exists()
    worker.stop()  # twice is fine

    again = Worker(desk.settings)  # the next launch takes it up at once
    again.start()
    try:

        def done() -> bool:
            with database.read() as db, unscoped(db):
                return db.query(Job).one().status == "done"

        until(done)
    finally:
        again.stop()
        database.dispose()


def test_another_one_starts_when_it_dies(desk: Desk, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(worker_module, "RESTART_SECONDS", 0)
    worker = Worker(desk.settings)
    worker.start()
    try:
        read_one(desk, "before.txt")
        first = pid(worker)
        os.kill(first, signal.SIGKILL)
        until(lambda: pid(worker) != first)
        read_one(desk, "after.txt")
    finally:
        worker.stop()


def test_an_idle_one_gives_its_memory_back(desk: Desk) -> None:
    worker = Worker(desk.settings, idle_seconds=0)
    worker.start()
    try:
        first = pid(worker)
        read_one(desk, "before.txt")
        until(lambda: pid(worker) != first)
        second = pid(worker)
        read_one(desk, "after.txt")
        assert not alive(first) and second != first
    finally:
        worker.stop()


def test_it_goes_when_the_window_is_killed(tmp_path: Path, template_db: Path) -> None:
    settings = desktop(tmp_path)
    settings.ensure_dirs()
    settings.db_path.write_bytes(template_db.read_bytes())
    code = (
        "import sys, signal; from legallens.config import Settings; from legallens.desktop.worker import Worker;"
        "w = Worker(Settings(_env_file=None, **__import__('json').loads(sys.argv[1]))); w.start();"
        "exec('while w._child is None: pass'); print(w._child.pid, flush=True); signal.pause()"
    )
    window = subprocess.Popen(
        [sys.executable, "-c", code, settings.model_dump_json()], stdout=subprocess.PIPE, text=True
    )
    try:
        assert window.stdout is not None
        child = int(window.stdout.readline())
        assert alive(child)
    finally:
        window.kill()
        window.wait()
    until(lambda: not alive(child))


def test_it_never_gets_the_claude_key(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LEGALLENS_ANTHROPIC_API_KEY", "sk-ant-test")
    settings: Settings = desktop(tmp_path)
    assert settings.anthropic_api_key is not None
    settings.ensure_dirs()
    given = tmp_path / "given"
    real = subprocess.Popen

    def spy(_: Any, env: dict[str, str], **options: Any) -> Any:
        return real(["/bin/sh", "-c", 'env > "$0"; cat >> "$0"', str(given)], env=env, **options)

    monkeypatch.setattr(worker_module.subprocess, "Popen", spy)
    worker = Worker(settings)
    worker.start()
    until(lambda: given.exists() and str(settings.data_dir) in given.read_text())
    worker.stop()
    assert "sk-ant-test" not in given.read_text()
