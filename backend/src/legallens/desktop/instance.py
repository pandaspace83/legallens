"""One LegalLens window at a time. A second launch brings the first window forward and ends."""

import contextlib
import fcntl
import os
import threading
from collections.abc import Callable
from pathlib import Path


class Instance:
    """A lock the system releases when the process ends, however it ends, so a crash never locks the lawyer out. The
    "bell" is a named pipe beside it, in the data folder only this Mac user can open. It carries no data."""

    def __init__(self, data_dir: Path) -> None:
        self._lock = data_dir / "window.lock"
        self._bell = data_dir / "window.bell"
        self._held: int | None = None

    def acquire(self) -> bool:
        fd = os.open(self._lock, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(fd)
            return False
        self._held = fd
        return True

    def listen(self, come_forward: Callable[[], None]) -> None:
        """Only the holder of the lock calls this."""
        self._bell.unlink(missing_ok=True)
        os.mkfifo(self._bell, 0o600)
        # Open for writing too: otherwise every read would end as soon as a ringing process closed its side.
        fd = os.open(self._bell, os.O_RDWR)

        def wait() -> None:
            while os.read(fd, 64):
                come_forward()

        threading.Thread(target=wait, name="legallens-bell", daemon=True).start()

    def ring(self) -> bool:
        """Ask the running app to come forward. False when nobody is listening yet."""
        try:
            fd = os.open(self._bell, os.O_WRONLY | os.O_NONBLOCK)
        except OSError:
            return False
        try:
            os.write(fd, b"!")
            return True
        except OSError:
            return False
        finally:
            os.close(fd)

    def release(self) -> None:
        if self._held is not None:
            with contextlib.suppress(OSError):
                self._bell.unlink(missing_ok=True)
            os.close(self._held)
            self._held = None
