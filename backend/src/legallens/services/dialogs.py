"""The Mac's own dialogs, opened for a signed-in request (DT-4.2, DT-4.5). The page names no path: the lawyer picks the
place in the dialog, and only that place is used."""

import shutil
import unicodedata
from pathlib import Path
from typing import BinaryIO, Protocol

from legallens.errors import ApiError

EXPORT_TYPES = (".docx", ".zip")  # what LegalLens makes: letters, memos and summaries, and a matter's whole file
MAX_NAME = 120


class Dialogs(Protocol):
    """What the desktop window offers. Each waits for the lawyer, and gives None when they press Cancel."""

    def save_as(self, name: str) -> Path | None: ...
    def choose_folder(self, start: Path) -> Path | None: ...


def suggested_name(name: str) -> str:
    """A plain file name of a type LegalLens makes, whatever the request said."""
    plain = name.replace("\\", "/").rsplit("/", 1)[-1].replace(":", "-")
    plain = "".join(c for c in plain if unicodedata.category(c)[0] != "C").strip().lstrip(".")
    suffix = Path(plain).suffix.lower()
    if suffix not in EXPORT_TYPES:
        raise ApiError(415, "unsupported_type", "Only LegalLens's own Word and zip exports can be saved.")
    return plain[: -len(suffix)][:MAX_NAME].rstrip() + suffix


def save_export(dialogs: Dialogs, stream: BinaryIO, name: str) -> bool:
    """False when the lawyer cancelled. An existing file is replaced only after the dialog has asked about it."""
    chosen = dialogs.save_as(suggested_name(name))
    if chosen is None:
        return False
    replacing = chosen.exists()
    try:
        # Written straight to the chosen place: macOS gives the app that one file, not the folder around it.
        with chosen.open("wb") as out:
            shutil.copyfileobj(stream, out)
    except OSError as exc:
        if not replacing:
            chosen.unlink(missing_ok=True)
        raise ApiError(409, "file_not_saved", "The file couldn't be saved there. Try another place.") from exc
    return True
