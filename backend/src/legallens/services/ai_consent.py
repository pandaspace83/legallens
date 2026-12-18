"""The signed-in lawyer's permission to send text to Anthropic (AS-3.5, App Store guideline 5.1.2).

Separate from the client's consent record on a matter (DEC-60): this is the user's own agreement, once per account,
to the "Where your data goes" wording. It matters only while `llm_provider` is "claude"; with the local model nothing
leaves the machine and nothing is asked. Bump CURRENT_VERSION when the wording changes materially, and everyone is
asked again.

The desktop app never sends document text (DEC-112), so it has wording of its own and asks later: before the lawyer's
first general question, not before using the app. `ensure_general_question` enforces it.
"""

from legallens.config import Settings
from legallens.db.models import User
from legallens.errors import ApiError
from legallens.models import general

CURRENT_VERSION = "1"
DESKTOP_VERSION = "desktop-1"


def version_for(settings: Settings) -> str:
    return DESKTOP_VERSION if settings.app_mode == "desktop" else CURRENT_VERSION


def agreed(settings: Settings, user: User) -> bool:
    return user.ai_consent_version == version_for(settings)


def required(settings: Settings, user: User) -> bool:
    return settings.llm_provider == "claude" and not agreed(settings, user)


def ensure(settings: Settings, user: User) -> None:
    """Called before anything that would send text to the AI. Refuses with 403 until the lawyer has agreed."""
    if required(settings, user):
        raise ApiError(
            403,
            "ai_consent_required",
            "Read where your data goes and agree before LegalLens sends anything to Anthropic's Claude.",
        )


def ensure_general_question(settings: Settings, user: User) -> None:
    """Called before a general question is saved or sent (DT-3.1)."""
    if not general.available(settings):
        raise ApiError(
            403,
            "general_unavailable",
            "General questions need the LegalLens desktop app with an Anthropic API key set.",
        )
    if not agreed(settings, user):
        raise ApiError(
            403,
            "ai_consent_required",
            "Read what is sent to Anthropic and agree before asking Claude a general question.",
        )
