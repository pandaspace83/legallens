"""`legallens desktop`: check, start the server and the worker, show the window, and stop everything when it closes."""

import logging
import os
import shutil
import sys
import time
from collections.abc import Callable
from typing import Literal, Protocol

from legallens.config import Settings
from legallens.db.crypto import encrypt_new_database
from legallens.db.migrate import upgrade
from legallens.desktop.checks import Problem, find_problems, unsafe_settings
from legallens.desktop.instance import Instance
from legallens.desktop.server import LocalServer
from legallens.desktop.update import UpdateFailed
from legallens.logging import configure_logging, log_crashes_by_type
from legallens.services.dialogs import Dialogs

log = logging.getLogger("legallens.desktop")

Answer = Literal["again", "open", "quit", "fix"]


class Window(Dialogs, Protocol):
    def show(self) -> None: ...
    def come_forward(self) -> None: ...


class Screen(Protocol):
    """What needs a display. `MacScreen` is the real one; the tests have their own."""

    def tell(self, problem: Problem) -> None: ...
    def ask(self, problems: list[Problem]) -> Answer: ...
    def window(self, origin: str, on_close: Callable[[], None]) -> Window: ...


def _log_to_file(settings: Settings) -> None:
    """An app opened from Finder has no terminal. One run is kept, under the same rule as every log: no client text
    (DEC-68)."""
    folder = settings.data_dir / "logs"
    folder.mkdir(mode=0o700, exist_ok=True)
    fd = os.open(folder / "desktop.log", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    sys.stdout.flush()
    sys.stderr.flush()
    os.dup2(fd, 1)
    os.dup2(fd, 2)
    os.close(fd)
    configure_logging()
    log_crashes_by_type()


def _ready(settings: Settings, screen: Screen) -> bool:
    """Shows what is missing until it is fixed, or the lawyer opens LegalLens without it or quits."""
    while problems := find_problems(settings):
        answer = screen.ask(problems)
        if answer == "fix":
            _repair(problems, screen)
        elif answer != "again":
            return answer == "open" and not any(p.blocks for p in problems)
    return True


def _repair(problems: list[Problem], screen: Screen) -> None:
    """Does what the lawyer agreed to with the button. A failure is told plainly; the checks then run again."""
    for problem in problems:
        if problem.repair is None:
            continue
        try:
            problem.repair()
        except UpdateFailed as failure:
            screen.tell(_failed(failure))
        except Exception as exc:
            log.error("repair_failed", extra={"error_type": type(exc).__name__})
            screen.tell(
                Problem(f"That didn't work ({type(exc).__name__}).", "Try again, or tell the person who set it up.")
            )


def _failed(failure: UpdateFailed) -> Problem:
    if failure.copy is None:
        return Problem(
            "LegalLens couldn't make the safety copy, so it didn't update.",
            "Nothing was changed. Check that there is room on this Mac and that LegalLens can write to its backup"
            " folder, then try again.",
        )
    if failure.restored:
        return Problem(
            "The update didn't work, and everything is back as it was.",
            f"A safety copy is in {failure.copy}. Try again, or tell the person who set it up.",
        )
    return Problem(
        "The update didn't work, and LegalLens couldn't put the database back by itself.",
        f"Your data is safe in the copy {failure.copy}. Don't open LegalLens again until it has been restored.",
    )


def _start(settings: Settings, screen: Screen) -> LocalServer | None:
    # A crash can leave a readable copy of a document behind. Nothing else is running yet (one instance).
    shutil.rmtree(settings.tmp_dir, ignore_errors=True)
    settings.ensure_dirs()
    if not settings.db_path.exists():
        encrypt_new_database(settings.db_path)
        upgrade(settings.db_path, embed_dim=settings.embed_dim)
    if not _ready(settings, screen):
        return None
    started = time.monotonic()
    server = LocalServer(settings)
    server.start()
    log.info("server_started", extra={"duration_ms": round((time.monotonic() - started) * 1000)})
    return server


def run(settings: Settings, screen: Screen, *, log_to_file: bool = False) -> int:
    """Returns the exit code."""
    unsafe = unsafe_settings(settings)
    if unsafe is not None:
        screen.tell(unsafe)
        return 1
    settings.ensure_dirs()
    instance = Instance(settings.data_dir)
    if not instance.acquire():
        instance.ring()
        return 0
    try:
        if log_to_file:
            _log_to_file(settings)
        try:
            server = _start(settings, screen)
        except Exception as exc:
            kind = type(exc).__name__
            log.error("start_failed", extra={"error_type": kind})
            screen.tell(Problem(f"LegalLens couldn't start ({kind}).", "Open it again. Your documents are unchanged."))
            return 1
        if server is None:
            return 0
        try:
            window = screen.window(server.url, server.stop)
            server.app.state.dialogs = window
            instance.listen(window.come_forward)
            window.show()
        finally:
            server.stop()
    finally:
        instance.release()
    return 0
