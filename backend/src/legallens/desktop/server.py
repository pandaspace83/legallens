"""The API on a thread of the desktop app's process, and the worker in a process next to it."""

import socket
import threading

import uvicorn

from legallens.config import Settings
from legallens.desktop.worker import Worker
from legallens.main import create_app

START_SECONDS = 60
STOP_SECONDS = 10  # more than the server's own limit of 1 s for open requests


class StartFailed(RuntimeError):
    pass


class LocalServer:
    """Listens on 127.0.0.1 only, on a port the system picks. The socket is opened here and handed over, so no other
    program can take the port in between."""

    def __init__(self, settings: Settings) -> None:
        self.app = create_app(settings)
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.bind(("127.0.0.1", 0))
        self.url = f"http://127.0.0.1:{self._socket.getsockname()[1]}"
        self._server = uvicorn.Server(
            uvicorn.Config(
                self.app,
                lifespan="on",
                access_log=False,
                log_config=None,
                server_header=False,
                timeout_graceful_shutdown=1,
            )
        )
        self._worker = Worker(settings)
        self._thread = threading.Thread(
            target=self._server.run, kwargs={"sockets": [self._socket]}, name="legallens-server", daemon=True
        )

    def start(self) -> None:
        self._thread.start()
        waited = 0.0
        while not self._server.started:
            self._thread.join(timeout=0.02)
            waited += 0.02
            if not self._thread.is_alive() or waited > START_SECONDS:
                self.stop()
                raise StartFailed("The server did not start.")
        self._worker.start()

    def stop(self) -> None:
        """Safe to call twice."""
        self._worker.stop()
        self._server.should_exit = True
        self._thread.join(timeout=STOP_SECONDS)
