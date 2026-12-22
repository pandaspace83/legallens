"""What must be true before the desktop app starts (DT-1.4), and what counts as "this computer".

Desktop mode promises that document text stays on the Mac (DEC-112) and that only this Mac can reach the app
(DEC-109). A setting that breaks either promise stops the app, with the setting named, instead of being ignored.
"""

from typing import TYPE_CHECKING
from urllib.parse import urlsplit

if TYPE_CHECKING:
    from legallens.config import Settings

LOCAL_HOSTS = ("127.0.0.1", "localhost")


class UnsafeSettings(RuntimeError):
    """Desktop mode was asked to start with settings that break its promises. Names settings, never their values."""


def is_this_computer(url: str) -> bool:
    """The whole host name is compared: a prefix check would accept http://127.0.0.1.evil.example."""
    try:
        parts = urlsplit(url)
        return parts.scheme == "http" and parts.hostname in LOCAL_HOSTS and parts.username is None
    except ValueError:
        return False


def is_cloud_model(name: str) -> bool:
    """Ollama runs a model tagged "cloud" on its own servers, through the same local address."""
    tag = name.rpartition(":")[2].lower()
    return tag == "cloud" or tag.endswith("-cloud")


def desktop_problems(settings: "Settings") -> list[str]:
    checks = [
        (settings.host == "127.0.0.1", "LEGALLENS_HOST must be 127.0.0.1: only this Mac may reach the app."),
        (
            settings.llm_provider == "local",
            "LEGALLENS_LLM_PROVIDER must be local: Claude would be sent passages from your documents.",
        ),
        (not settings.cors_origins, "LEGALLENS_CORS_ORIGINS must be empty: no other app or site may call this one."),
        (settings.auth_mode == "real", "LEGALLENS_AUTH_MODE must be real: dev sign-in accepts any password."),
        (settings.scanner == "clamd", "LEGALLENS_SCANNER must be clamd: every document is scanned for malware."),
        (is_this_computer(settings.llm_url), "LEGALLENS_LLM_URL must be an address on this Mac."),
        (is_this_computer(settings.ollama_url), "LEGALLENS_OLLAMA_URL must be an address on this Mac."),
    ]
    local_models = [
        (name, getattr(settings, name))
        for name in type(settings).model_fields
        if name.startswith(("llm_", "ollama_")) and name.endswith("_model")
    ]
    checks += [
        (not is_cloud_model(value), f"LEGALLENS_{name.upper()} is a cloud model: it would get your documents' text.")
        for name, value in local_models
    ]
    from legallens.services.folder import location_problem  # imports Settings, which imports nothing from here

    problems = [message for ok, message in checks if not ok]
    # A folder chosen in Settings doesn't stop the app, or it couldn't be changed there. It is checked on every use.
    chosen_in_app = settings.documents_dir is None and settings.documents_choice is not None
    folder = None if chosen_in_app else location_problem(settings, settings.documents_path)
    problems = [*problems, f"LEGALLENS_DOCUMENTS_DIR {folder}"] if folder else problems
    # The safety copy made before a database update holds everything, so it follows the same rule (DEC-120).
    backups = location_problem(settings, settings.backup_dir)
    return [*problems, f"LEGALLENS_BACKUP_DIR {backups}"] if backups else problems


def check_startup(settings: "Settings") -> None:
    if settings.app_mode != "desktop":
        return
    problems = desktop_problems(settings)
    if problems:
        raise UnsafeSettings("LegalLens desktop mode did not start.\n" + "\n".join(f"- {p}" for p in problems))
