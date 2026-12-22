"""What to tell the lawyer before the window opens (DT-4.3): what is missing, and what to do about it."""

import shlex
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import func, select

from legallens.config import Settings
from legallens.db.convert import is_plain
from legallens.db.engine import Database
from legallens.db.models import User
from legallens.desktop.update import state, update_database
from legallens.ingestion import reader
from legallens.ingestion.scanner import get_scanner
from legallens.models import hf
from legallens.models.llm import missing_models
from legallens.startup import desktop_problems

BACKEND = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class Problem:
    title: str
    fix: str
    blocks: bool = False  # LegalLens can't be used at all until this is fixed
    repair: Callable[[], object] | None = None  # what the button does, when LegalLens can fix it by itself
    repair_label: str = ""


def _in_terminal(arguments: str) -> str:
    """The whole line to paste. Without the mode it would act on the web app's data."""
    return f"cd {shlex.quote(str(BACKEND))} && LEGALLENS_APP_MODE=desktop uv run legallens {arguments}"


def _database(settings: Settings) -> Problem | None:
    try:
        if is_plain(settings.db_path):
            return Problem(
                "The database isn't encrypted.",
                f"Run this in Terminal, then check again:\n{_in_terminal('db encrypt')}",
                blocks=True,
            )
        database = Database(settings.db_path)
        try:
            version = state(database)
            if version == "older":
                return Problem(
                    "LegalLens has a new version and needs to update your database.",
                    f"It first makes a safety copy in {settings.backup_dir} and checks that the copy restores. Then it"
                    " updates. This can take a few minutes: don't quit LegalLens until it opens. If anything goes"
                    " wrong it puts everything back. Nothing leaves this Mac.",
                    blocks=True,
                    repair=lambda: update_database(settings),
                    repair_label="Update Now",
                )
            if version == "newer_or_unknown":
                return Problem(
                    "The database is from a newer version of LegalLens.",
                    "Open the newer LegalLens, or restore a backup. Opening it with this older one could damage it.",
                    blocks=True,
                )
            with database.read() as db:
                if not db.execute(select(func.count()).select_from(User)).scalar():
                    return Problem(
                        "There is no account to sign in with yet.",
                        "Make one in Terminal, with your own email address. It asks for a password and shows a code for"
                        f" your authenticator app:\n{_in_terminal('user create --email you@example.com')}",
                        blocks=True,
                    )
        finally:
            database.dispose()
    except Exception as exc:  # a lost key, a damaged file or a full disk; its message could quote the database
        return Problem(
            f"The database can't be opened ({type(exc).__name__}).",
            "Restore a backup, or put back the database key if you keep it apart from this Mac.",
            blocks=True,
        )
    return None


def _models(settings: Settings) -> list[Problem]:
    found: list[Problem] = []
    if settings.orchestrator == "local":
        missing = missing_models(settings)
        if missing is None:
            found.append(
                Problem(
                    "Ollama isn't running, so there are no answers, summaries or drafts.",
                    "Open the Ollama app, or run this in Terminal:\nollama serve",
                )
            )
        elif missing:
            found.append(
                Problem(
                    f"Ollama doesn't have {' or '.join(missing)}, so some answers, summaries or drafts won't work.",
                    "Download it in Terminal (several GB):\n" + "\n".join(f"ollama pull {name}" for name in missing),
                )
            )
    search = [settings.embed_model] if settings.embedder == "bge-m3" else []
    if settings.reranker == "bge":
        search.append(settings.rerank_model)
    reading = settings.converter == "docling" and not settings.docling_artifacts_path.exists()
    if reading or any(not hf.is_downloaded(settings, name) for name in search):
        found.append(
            Problem(
                "The models that read and search documents aren't on this Mac.",
                f"Download them once in Terminal (about 5 GB):\n{_in_terminal('models download')}",
            )
        )
    return found


def unsafe_settings(settings: Settings) -> Problem | None:
    """Asked before anything is opened or created (DT-1.4). Settings are read once, so checking again can't help."""
    unsafe = desktop_problems(settings)
    return Problem("These settings aren't allowed in the desktop app.", "\n".join(unsafe)) if unsafe else None


def _reader(settings: Settings) -> list[Problem]:
    """One tiny file through the sandbox, so a macOS update that breaks it is said at once (DT-6.5)."""
    probe = settings.tmp_dir / "reader-check.txt"
    try:
        settings.tmp_dir.mkdir(parents=True, exist_ok=True)
        probe.write_text("LegalLens checks that it can read a file safely.")
        reader.inspect(probe, settings)
    except Exception as exc:
        return [
            Problem(
                f"LegalLens can't start its safe reader ({type(exc).__name__}), so documents can't be added.",
                "Documents are never read without it. Update LegalLens, or tell the person who set it up.",
            )
        ]
    finally:
        probe.unlink(missing_ok=True)
    return []


def find_problems(settings: Settings) -> list[Problem]:
    found = []
    if settings.frontend_path is None:
        build = f"cd {shlex.quote(str(BACKEND.parent / 'frontend'))} && npm ci && npm run build:app"
        found.append(Problem("The screens haven't been built.", f"Run this in Terminal:\n{build}", blocks=True))
    database = _database(settings)
    if database is not None:
        found.append(database)
    found.extend(_models(settings))
    found.extend(_reader(settings))
    if not get_scanner(settings).ping():
        found.append(
            Problem(
                "The malware scanner (ClamAV) isn't running, so documents can't be added.",
                "Start it in Terminal, then give it a minute:\nbrew services start clamav",
            )
        )
    return found
