"""The reader process: one file, then it ends. Started by sandbox.py, already inside the sandbox.

One request on stdin; progress lines and one reply on stdout, as JSON. stdin then stays open: when it closes, the
parent is gone, and so is this process and anything it started.
"""

import json
import os
import resource
import signal
import sys
import threading
from pathlib import Path

from pydantic import TypeAdapter

from legallens.config import Settings
from legallens.ingestion.reader import parsing

CPU_SECONDS = 1800
FILE_BYTES = 1024**3


def _leave_with_the_parent() -> None:
    while os.read(0, 4096):
        pass
    os.killpg(0, signal.SIGKILL)


def main() -> None:
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))  # a crash must not leave the document on disk
    resource.setrlimit(resource.RLIMIT_CPU, (CPU_SECONDS, CPU_SECONDS))
    resource.setrlimit(resource.RLIMIT_FSIZE, (FILE_BYTES, FILE_BYTES))
    request = json.loads(sys.stdin.buffer.readline())
    threading.Thread(target=_leave_with_the_parent, daemon=True).start()

    # Libraries print to stdout; only the replies may go there.
    replies = os.fdopen(os.dup(1), "w", encoding="utf-8")
    null = os.open(os.devnull, os.O_WRONLY)
    os.dup2(null, 1)

    def say(message: dict[str, object]) -> None:
        replies.write(json.dumps(message) + "\n")
        replies.flush()

    path = Path(request["path"])
    try:
        if request["op"] == "inspect":
            result = TypeAdapter(parsing.Inspection).dump_python(parsing.inspect_file(path), mode="json")
        else:
            settings = Settings(_env_file=None, **request["settings"])  # type: ignore[call-arg]
            reading = parsing.read_file(
                path, request["kind"], path.parent, settings, lambda pct, step: say({"pct": pct, "step": step})
            )
            result = TypeAdapter(parsing.Reading).dump_python(reading, mode="json")
        say({"result": result})
    except Exception as exc:  # the type only: a parser's message can quote the document (DEC-68)
        say({"error": type(exc).__name__})


if __name__ == "__main__":
    main()
    os._exit(0)
