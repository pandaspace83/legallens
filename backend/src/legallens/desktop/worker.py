"""The desktop app's worker, in a process of its own. Reading a document keeps Python busy for seconds at a time; on a
thread of the window's process, every screen would freeze with it."""

import json
import logging
import os
import shutil
import subprocess
import sys
import threading
from contextlib import suppress
from pathlib import Path

from legallens.config import Settings
from legallens.db.engine import Database
from legallens.jobs.queue import hand_back
from legallens.jobs.worker import run_worker
from legallens.logging import configure_logging, log_crashes_by_type

log = logging.getLogger("legallens.desktop")

RESTART_SECONDS = 5
STOP_SECONDS = 5
IDLE_SECONDS = 60


class Worker:
    """Keeps one worker running until `stop`. If it dies (a file that crashes a parser, or no memory left), the window
    stays open and another one starts; the job's own limit on tries ends a crash that repeats.

    The models that read documents take over 3 GB, so a worker that has had nothing to do for a while is also replaced,
    by one that hasn't loaded them."""

    def __init__(self, settings: Settings, idle_seconds: float = IDLE_SECONDS) -> None:
        self._settings = settings
        self._idle_seconds = idle_seconds
        self._stopping = threading.Event()
        self._lock = threading.Lock()
        self._child: subprocess.Popen[bytes] | None = None
        self._thread = threading.Thread(target=self._keep, name="legallens-worker", daemon=True)

    def start(self) -> None:
        # It takes a second or two to load. Until then the screens shouldn't say that background work has stopped.
        self._settings.worker_heartbeat_path.touch()
        self._thread.start()

    def stop(self) -> None:
        """Safe to call twice. A job still running goes back in the queue for the next start."""
        self._stopping.set()
        with self._lock:
            child = self._child
            if child is None:
                return
            assert child.stdin is not None
            with suppress(BrokenPipeError):
                child.stdin.close()
        self._thread.join(STOP_SECONDS)
        if self._thread.is_alive():
            child.kill()
            self._thread.join()

    def _keep(self) -> None:
        while (child := self._launch()) is not None:
            code = child.wait()
            if code != 0 and not self._stopping.is_set():
                log.error("worker_died", extra={"exit_code": code})
                self._stopping.wait(RESTART_SECONDS)

    def _launch(self) -> subprocess.Popen[bytes] | None:
        with self._lock:
            if self._stopping.is_set():
                return None
            self._child = subprocess.Popen(
                # Not sys.executable: inside LegalLens.app that can be the app itself.
                [Path(sys.prefix, "bin", "python"), "-I", "-m", "legallens.desktop.worker", str(self._idle_seconds)],
                stdin=subprocess.PIPE,
                # It never calls Claude, so it doesn't get the key.
                env={k: v for k, v in os.environ.items() if k != "LEGALLENS_ANTHROPIC_API_KEY"},
                start_new_session=True,  # Ctrl-C in Terminal is for the window, which then stops this
            )
            assert self._child.stdin is not None
            with suppress(BrokenPipeError):  # it died at once, which `_keep` reports
                self._child.stdin.write(self._settings.model_dump_json(exclude={"anthropic_api_key"}).encode() + b"\n")
                self._child.stdin.flush()
            return self._child


def _clear_work(settings: Settings) -> None:
    """An interrupted ingestion leaves a readable copy of its document behind."""
    for folder in settings.tmp_dir.glob("ingest-*"):
        shutil.rmtree(folder, ignore_errors=True)


def _leave_with_the_window(database: Database, settings: Settings, stop: threading.Event) -> None:
    """The window's side of the pipe closes when it quits, and also when it crashes or is killed. So this process never
    stays behind, and doesn't finish a long job first."""
    while os.read(0, 4096):
        pass
    stop.set()
    try:
        hand_back(database)
        _clear_work(settings)
    finally:
        os._exit(0)


def main() -> None:
    configure_logging()
    log_crashes_by_type()
    settings = Settings(_env_file=None, **json.loads(sys.stdin.buffer.readline()))  # type: ignore[call-arg]
    _clear_work(settings)
    database = Database(settings.db_path)
    stop = threading.Event()
    leaving = threading.Thread(target=_leave_with_the_window, args=(database, settings, stop), daemon=True)
    leaving.start()
    run_worker(database, settings, stop, leave_when_idle=float(sys.argv[1]))
    if stop.is_set():
        leaving.join()  # it ends the process, once the job is back in the queue
    os._exit(0)


if __name__ == "__main__":
    main()
