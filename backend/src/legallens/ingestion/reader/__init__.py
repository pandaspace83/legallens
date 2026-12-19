"""Reading a file from outside (DT-6.5). The Mac app does it in a sandboxed process of its own, one per file; the
web app does it in the calling process."""

import json
import uuid
from pathlib import Path

from pydantic import TypeAdapter

from legallens.config import Settings
from legallens.ingestion.reader import parsing, sandbox
from legallens.ingestion.reader.parsing import Inspection, Progress, Reading
from legallens.ingestion.reader.sandbox import ReaderFailed, ReaderLimit, ReaderUnavailable

__all__ = ["Inspection", "ReaderFailed", "ReaderLimit", "ReaderUnavailable", "Reading", "inspect", "read"]

INSPECT_PREFIX = "read-"


def _sandboxed(settings: Settings) -> bool:
    return settings.app_mode == "desktop"


def inspect(path: Path, settings: Settings) -> Inspection:
    if not _sandboxed(settings):
        return parsing.inspect_file(path)
    work = settings.tmp_dir / f"{INSPECT_PREFIX}{uuid.uuid4().hex}"
    result = sandbox.run({"op": "inspect"}, path, work, settings, lambda *_: None)
    return TypeAdapter(Inspection).validate_python(result)


def read(path: Path, kind: str, workdir: Path, settings: Settings, progress: Progress) -> Reading:
    if not _sandboxed(settings):
        return parsing.read_file(path, kind, workdir, settings, progress)
    wanted = {
        "converter": settings.converter,
        "docling_artifacts": str(settings.docling_artifacts_path),
        "ocr_lang": settings.ocr_lang,
        "max_pages": settings.max_pages,
    }
    request = {"op": "read", "kind": kind, "settings": wanted}
    result = sandbox.run(request, path, workdir / "reader", settings, progress)
    # From JSON, so that the attachments' base64 becomes bytes again.
    return TypeAdapter(Reading).validate_json(json.dumps(result))
