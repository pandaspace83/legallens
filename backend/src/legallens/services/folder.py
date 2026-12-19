"""The desktop app's one document folder (DT-2, DEC-110, DEC-114): what is in it, and opening one file from it.

Nothing outside the folder is reachable from here. Every step of a path is opened relative to the folder that holds it
and without following links, so checking and opening are one act: a file or a subfolder swapped for a link after it was
listed is refused when it is read, not read from somewhere else. The caller copies the open file before anything
checks or scans it (`documents.spool`), so what is scanned is what is kept.
"""

import os
import stat
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import BinaryIO

from legallens.config import Settings
from legallens.errors import ApiError
from legallens.services.dialogs import Dialogs

SUPPORTED = (".pdf", ".docx", ".eml", ".msg", ".txt")
MAX_DEPTH = 8  # subfolders below the folder itself
MAX_FILES = 1000
MAX_ENTRIES = 20_000  # looked at in one listing, so a huge tree can't hang the screen

_DIR = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_DIRECTORY
_FILE = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK  # a named pipe must not hang the open

_SYNCED = ("Desktop", "Documents", "Library/Mobile Documents", "Library/CloudStorage")


# ---------------------------------------------------------------- where the folder may be


def _inside(path: Path, place: Path) -> bool:
    """`path` is `place` or is under it. Names are compared without case, as a Mac's disk does, and existing folders by
    identity, so another spelling of the same folder doesn't pass."""
    ours = [part.casefold() for part in path.parts]
    theirs = [part.casefold() for part in place.parts]
    if ours[: len(theirs)] == theirs:
        return True
    if not place.exists():
        return False
    return any(p.exists() and p.samefile(place) for p in (path, *path.parents))


def location_problem(settings: Settings, chosen: Path) -> str | None:
    """Why this folder can't be used, or None. Says nothing about its contents."""
    if not chosen.is_absolute():
        return "must be a full path."
    if chosen.is_symlink():
        return "must be a folder, not a link to one."
    real, home = Path(os.path.realpath(chosen)), Path(os.path.realpath(Path.home()))
    if _inside(home, real):
        return "must be a folder of its own, not your whole home folder or disk."
    if any(_inside(real, home / place) for place in _SYNCED):
        return "must not be in Desktop, Documents or a cloud folder: those can sync off this Mac."
    for private in (settings.data_dir, settings.spend_ledger_path.parent):
        data = Path(os.path.realpath(private))
        if _inside(real, data) or _inside(data, real):
            return "must be apart from LegalLens's own data folder."
    return None


# ---------------------------------------------------------------- reading it


@dataclass(frozen=True)
class FolderFile:
    path: str  # relative to the folder, "/" between subfolders
    size: int
    modified_at: datetime


@dataclass(frozen=True)
class Listing:
    files: list[FolderFile]
    skipped: int  # visible things that can't be added: links, other file types, unreadable subfolders
    truncated: bool


def _unavailable() -> ApiError:
    return ApiError(
        409, "folder_unavailable", "The documents folder is missing or can't be opened. Choose it again in Settings."
    )


def _not_in_folder() -> ApiError:
    return ApiError(404, "file_not_in_folder", "This file isn't in the documents folder any more.")


@contextmanager
def _opened(name: str | Path, flags: int, dir_fd: int | None = None) -> Iterator[int]:
    fd = os.open(name, flags, dir_fd=dir_fd)
    try:
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _root(settings: Settings) -> Iterator[int]:
    # Checked on every use, not only at start: the folder can be moved or replaced while the app runs.
    chosen = settings.documents_path
    if location_problem(settings, chosen) is not None:
        raise _unavailable()
    try:
        fd = os.open(chosen, _DIR)
    except OSError as exc:
        raise _unavailable() from exc
    try:
        yield fd
    finally:
        os.close(fd)


def show_in_finder(settings: Settings) -> None:
    """Open the folder itself in a Finder window. It takes nothing from the request, so nothing else can be opened."""
    with _root(settings):
        pass
    try:
        # `-a Finder`, so a folder whose name ends like an app is shown, not launched.
        subprocess.run(
            ["/usr/bin/open", "-a", "Finder", str(settings.documents_path)],
            check=True,
            capture_output=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ApiError(409, "finder_unavailable", "Finder couldn't open the documents folder.") from exc


def choose(settings: Settings, dialogs: Dialogs) -> bool:
    """Let the lawyer pick another folder in the Mac's own dialog. False when they cancelled. Documents already in a
    matter are LegalLens's own copies, so they stay."""
    if settings.documents_dir is not None:
        raise ApiError(409, "folder_fixed", "LEGALLENS_DOCUMENTS_DIR sets the folder, so it can't be changed here.")
    current = settings.documents_path
    chosen = dialogs.choose_folder(current if current.is_dir() else Path.home())
    if chosen is None:
        return False
    problem = location_problem(settings, chosen)
    if problem is not None:
        raise ApiError(422, "folder_not_allowed", f"The documents folder {problem}")
    try:
        with _opened(chosen, _DIR) as fd, os.scandir(fd):
            pass
    except OSError as exc:
        raise _unavailable() from exc
    # Written beside and then renamed, so a crash can't leave half a path.
    saved = settings.documents_choice_path
    new = saved.with_suffix(".new")
    new.write_bytes(os.fsencode(chosen))
    new.replace(saved)
    return True


def _ordinary_file(info: os.stat_result, device: int) -> bool:
    """A plain file that lives in this folder only. A second hard link means the same file also sits somewhere else;
    another device means a disk mounted inside the folder."""
    return stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_dev == device


def _supported(name: str) -> bool:
    return name.lower().endswith(SUPPORTED)


def list_files(settings: Settings) -> Listing:
    files: list[FolderFile] = []
    skipped = seen = 0
    truncated = False

    def walk(fd: int, prefix: str, depth: int) -> None:
        nonlocal skipped, seen, truncated
        with os.scandir(fd) as entries:
            for entry in entries:
                seen += 1
                if seen > MAX_ENTRIES or len(files) >= MAX_FILES:
                    truncated = True
                    return
                name = entry.name
                if name.startswith("."):
                    continue
                try:
                    name.encode()
                    if entry.is_dir(follow_symlinks=False):
                        if depth >= MAX_DEPTH:
                            skipped += 1
                            continue
                        with _opened(name, _DIR, fd) as sub:
                            if os.fstat(sub).st_dev != device:
                                skipped += 1
                                continue
                            walk(sub, f"{prefix}{name}/", depth + 1)
                        continue
                    info = entry.stat(follow_symlinks=False)
                except (OSError, UnicodeEncodeError):
                    skipped += 1
                    continue
                if not _ordinary_file(info, device) or not _supported(name):
                    skipped += 1
                    continue
                files.append(FolderFile(f"{prefix}{name}", info.st_size, datetime.fromtimestamp(info.st_mtime, UTC)))

    with _root(settings) as root:
        device = os.fstat(root).st_dev
        try:
            walk(root, "", 0)
        except OSError as exc:
            raise _unavailable() from exc
    files.sort(key=lambda f: f.path.casefold())
    return Listing(files, skipped, truncated)


@contextmanager
def open_file(settings: Settings, path: str) -> Iterator[BinaryIO]:
    """One file from the folder, by the relative path the listing gave. Anything else is refused."""
    parts = path.split("/")
    # A leading dot covers ".", ".." and hidden files; an empty part covers "", "/etc" and "a//b".
    if len(parts) > MAX_DEPTH + 1 or any(not p or p.startswith(".") or "\0" in p for p in parts):
        raise _not_in_folder()
    if not _supported(parts[-1]):
        raise ApiError(
            415, "unsupported_type", "LegalLens accepts PDF, Word (.docx), email (.eml, .msg) and text files."
        )
    with _root(settings) as root:
        device = os.fstat(root).st_dev
        current = os.dup(root)
        try:
            try:
                for part in parts[:-1]:
                    below = os.open(part, _DIR, dir_fd=current)
                    os.close(current)
                    current = below
                fd = os.open(parts[-1], _FILE, dir_fd=current)
            except (OSError, ValueError) as exc:  # missing, a link, unreadable, or a name the disk can't hold
                raise _not_in_folder() from exc
        finally:
            os.close(current)
        if not _ordinary_file(os.fstat(fd), device):
            os.close(fd)
            raise _not_in_folder()
        with os.fdopen(fd, "rb") as stream:
            yield stream
