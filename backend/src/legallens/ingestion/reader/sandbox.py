"""Starts the reader under macOS's sandbox and watches it. It fails closed: no sandbox, no reading.

What comes back is treated as untrusted too: it is size-limited, and validated by the caller.
"""

import json
import logging
import os
import queue
import shutil
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from typing import IO, Any

import legallens
from legallens.config import Settings

log = logging.getLogger("legallens.reader")

SANDBOX = Path("/usr/bin/sandbox-exec")
PROFILE = Path(__file__).with_name("profile.sb")
MAX_SECONDS = 1800
MAX_MEMORY_BYTES = 6 * 1024**3  # macOS doesn't enforce a memory limit, so the parent watches
MAX_REPLY_BYTES = 200 * 1024**2


class ReaderUnavailable(RuntimeError):
    """The sandbox can't be set up, so nothing was read."""


class ReaderLimit(RuntimeError):
    """The reader used too much time, memory or output, and was ended."""


class ReaderFailed(RuntimeError):
    """The reader stopped without an answer, or answered with an error."""


def command(work: Path, models: Path) -> list[str]:
    """The sandbox and the interpreter. The tests add their own probes to this, so they test what is really used."""
    if sys.platform != "darwin" or not SANDBOX.exists():
        raise ReaderUnavailable("There is no sandbox to read documents in.")
    work = work.resolve()
    paths = {
        "PYTHON": Path(sys.prefix),
        "BASE": Path(sys.base_prefix),
        "CODE": Path(legallens.__file__).parent,
        "SRC": Path(legallens.__file__).parents[1],
        "MODELS": models if models.exists() else work,
        "WORK": work,
    }
    params = [arg for name, path in paths.items() for arg in ("-D", f"{name}={path.resolve()}")]
    return [str(SANDBOX), *params, "-f", str(PROFILE), str(Path(sys.prefix, "bin", "python")), "-I", "-X", "utf8"]


def _environment(work: Path) -> dict[str, str]:
    """Nothing from the app's environment: no keys, no settings."""
    return {
        "PATH": "/opt/homebrew/bin:/usr/bin",
        "HOME": str(work),
        "TMPDIR": str(work),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "HF_HUB_DISABLE_TELEMETRY": "1",
    }


def _memory_bytes(group: int) -> int:
    listing = subprocess.run(["/bin/ps", "-A", "-o", "pgid=,rss="], capture_output=True, text=True, timeout=10)
    rows = (line.split() for line in listing.stdout.splitlines())
    return 1024 * sum(int(rss) for pgid, rss in rows if int(pgid) == group)


def _collect(stream: IO[bytes], lines: "queue.Queue[bytes | None]") -> None:
    total = 0
    while line := stream.readline(MAX_REPLY_BYTES + 1):
        total += len(line)
        lines.put(line)
        if total > MAX_REPLY_BYTES:
            break
    lines.put(None)


def run(
    request: dict[str, Any], source: Path, work: Path, settings: Settings, progress: Callable[[int, str], None]
) -> Any:
    """Copies `source` into the empty folder `work`, reads it there, and removes the folder."""
    work.mkdir(mode=0o700, parents=True, exist_ok=False)
    try:
        work = work.resolve()
        copy = work / f"source{source.suffix}"
        shutil.copyfile(source, copy)
        argv = [*command(work, settings.docling_artifacts_path), "-m", "legallens.ingestion.reader.child"]
        return _talk(argv, {**request, "path": str(copy)}, work, progress)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _talk(argv: list[str], request: dict[str, Any], work: Path, progress: Callable[[int, str], None]) -> Any:
    try:
        child = subprocess.Popen(
            argv,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=_environment(work),
            cwd=work,
            start_new_session=True,  # its own group, so it ends together with anything it started
        )
    except OSError as exc:
        raise ReaderUnavailable("The reader could not be started.") from exc
    assert child.stdin is not None and child.stdout is not None
    lines: queue.Queue[bytes | None] = queue.Queue()
    reader = threading.Thread(target=_collect, args=(child.stdout, lines), daemon=True)
    try:
        reader.start()
        with suppress(BrokenPipeError):  # it ended at once, which is reported below
            child.stdin.write(json.dumps(request).encode() + b"\n")
            child.stdin.flush()
        deadline, received = time.monotonic() + MAX_SECONDS, 0
        while True:
            if time.monotonic() > deadline:
                raise ReaderLimit("time")
            if _memory_bytes(child.pid) > MAX_MEMORY_BYTES:
                raise ReaderLimit("memory")
            try:
                line = lines.get(timeout=0.2)
            except queue.Empty:
                continue
            if line is None:
                raise ReaderFailed("no answer")
            received += len(line)
            if received > MAX_REPLY_BYTES:
                raise ReaderLimit("output")
            try:
                message = json.loads(line)
                if "result" in message:
                    return message["result"]
                if "error" in message:
                    kind = str(message["error"])
                    log.warning("reader_error", extra={"error_type": kind if kind.isidentifier() else "unknown"})
                    raise ReaderFailed("error")
                pct, step = int(message["pct"]), str(message["step"])[:80]
            except (ValueError, KeyError, TypeError) as exc:
                raise ReaderFailed("unreadable answer") from exc
            progress(pct, step)
    finally:
        with suppress(ProcessLookupError, PermissionError):
            os.killpg(child.pid, signal.SIGKILL)
        child.wait()
        with suppress(BrokenPipeError):
            child.stdin.close()
        reader.join(timeout=5)
        child.stdout.close()
