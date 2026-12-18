"""General questions to Claude from the desktop app (DT-3.1, DEC-112, DEC-115).

In desktop mode this is the only code that talks to Anthropic. `ask` takes the question the lawyer typed and nothing
else, so there is no argument through which a passage, a file name, a matter's details or an earlier chat could
travel. Everything else that is sent is the fixed text below.

The question goes straight to api.anthropic.com. The SDK would otherwise follow a proxy or another address set on this
computer (HTTPS_PROXY, ANTHROPIC_BASE_URL) or a redirect, and whoever runs that would read the question.
"""

from collections.abc import AsyncGenerator
from contextlib import aclosing

import anthropic
import httpx2

from legallens.config import Settings
from legallens.models.llm import ClaudeChat, LLMError, LLMResult
from legallens.models.spend import GuardedChat, SpendCapReached, guard_for

API_URL = "https://api.anthropic.com"
PROMPT_VERSION = "general-1"
# Claude thinks before it answers, and the thinking counts toward this limit. At Haiku's price it is at most $0.004.
MAX_TOKENS = 8000

SYSTEM = """You answer a general question from a lawyer in the United States.

You see only the question. You have no access to the lawyer's documents, client or matter, and no earlier messages.
If the question cannot be answered without them, say so in one sentence and suggest asking it in Ask mode, which reads
the documents.

Rules:
1. Give the direct answer first, then only what is needed to use it. Be brief and plain.
2. Say which jurisdiction you are describing, and say so when the rule differs from state to state.
3. Name a case, statute or rule only when you are confident it exists and says what you claim. Never invent one. If
   you are not sure, describe the rule without a citation and say it needs to be looked up.
4. Your knowledge ends at a past date. Say so when the point is one that may have changed.
5. Write short paragraphs, with lists starting "- " or "1. " where they help. No headings, tables or links, and no
   bracketed numbers such as [1]."""


def _api_key(settings: Settings) -> str | None:
    return (settings.anthropic_api_key.get_secret_value().strip() or None) if settings.anthropic_api_key else None


def available(settings: Settings) -> bool:
    """General questions exist in the desktop app only, and are off until an API key is set."""
    return settings.app_mode == "desktop" and _api_key(settings) is not None


def _client(key: str, settings: Settings) -> anthropic.AsyncAnthropic:
    # The SDK reads proxies from the environment even with trust_env=False, so each kind is mounted as "none".
    direct = anthropic.DefaultAsyncHttpxClient(
        trust_env=False, follow_redirects=False, mounts={"all://": None, "http://": None, "https://": None}
    )
    return anthropic.AsyncAnthropic(
        api_key=key,
        base_url=API_URL,
        timeout=settings.llm_timeout_seconds,
        max_retries=settings.llm_retries,
        http_client=direct,
        open_telemetry=False,
    )


class GeneralQuestions:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def ask(self, question: str) -> AsyncGenerator[str | LLMResult]:
        """Text pieces as they arrive, then one LLMResult. The spend cap is checked before anything is sent."""
        settings = self._settings
        key = _api_key(settings)
        if key is None or not available(settings):
            raise LLMError("general questions are not available")
        async with _client(key, settings) as client:
            claude = ClaudeChat(
                key,
                default_model=settings.claude_model,
                timeout=settings.llm_timeout_seconds,
                retries=settings.llm_retries,
                client=client,
            )
            guarded = GuardedChat(claude, guard_for(settings))
            stream = guarded.stream_full(settings.claude_model, SYSTEM, question, max_tokens=MAX_TOKENS)
            async with aclosing(stream) as pieces:
                async for item in pieces:
                    yield item


def explain(error: LLMError) -> tuple[str, str]:
    """(code, what to tell the lawyer). The API's own message is never shown: it can echo part of the question."""
    cause = error.__cause__
    if isinstance(error, SpendCapReached):
        return "claude_cap_reached", "LegalLens has reached its spending limit for Claude, so nothing was sent."
    if isinstance(cause, anthropic.AuthenticationError | anthropic.PermissionDeniedError):
        return "claude_key_refused", "Anthropic refused the API key. Check the key, then try again."
    if isinstance(cause, anthropic.RateLimitError):
        return "claude_busy", "Claude is busy, or your Anthropic account has reached its limit. Try again in a minute."
    if isinstance(cause, anthropic.APIConnectionError | httpx2.HTTPError):
        return "claude_unreachable", "LegalLens couldn't reach Claude. Check the internet connection, then try again."
    return "claude_failed", "Claude couldn't answer this question. Try again."
