"""Everything that opens a file from outside. No database, no settings secrets, no network: in the Mac app this
runs inside the reader's sandbox (child.py), and in the web app in the calling process."""

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf

from legallens.config import Settings
from legallens.ingestion import email, hidden
from legallens.ingestion.convert import Converted, get_converter
from legallens.ingestion.email import EmailParts
from legallens.ingestion.hidden import HiddenReport
from legallens.ingestion.sniff import sniff

Progress = Callable[[int, str], None]


@dataclass(frozen=True)
class Inspection:
    """What has to be known about a file before it is accepted."""

    kind: str | None  # None: not a type LegalLens reads
    pages: int | None = None  # PDF only
    problem: str | None = None  # "password" or "damaged"


@dataclass
class Reading:
    converted: Converted | None = None  # PDF and Word
    hidden: HiddenReport = field(default_factory=HiddenReport)
    email: EmailParts | None = None


def inspect_file(path: Path) -> Inspection:
    file_type = sniff(path)
    if file_type is None:
        return Inspection(None)
    if file_type.kind != "pdf":
        return Inspection(file_type.kind)
    try:
        with pymupdf.open(path) as pdf:
            if pdf.needs_pass:
                return Inspection("pdf", problem="password")
            return Inspection("pdf", pages=pdf.page_count)
    except Exception:
        return Inspection("pdf", problem="damaged")


def read_file(path: Path, kind: str, workdir: Path, settings: Settings, progress: Progress) -> Reading:
    if kind in ("eml", "msg"):
        progress(10, "Reading the email")
        return Reading(email=email.parse(path, kind))
    progress(10, "Checking for hidden content")
    sanitized, report = hidden.sanitize(path, kind, workdir)
    progress(20, "Reading pages")
    return Reading(converted=get_converter(settings).convert(sanitized, kind, progress), hidden=report)
