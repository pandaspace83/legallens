"""One general question to Claude (DT-3.1, DT-3.4). It passes on the typed question and nothing else: the RunContext it
gets holds no history, matter or documents (`services/chat.py`), and `GeneralQuestions.ask` would not take them.

The answer has no citations, no answer state and no retrieval trace, because nothing was searched."""

from collections.abc import AsyncIterator
from contextlib import aclosing

from legallens.config import Settings
from legallens.errors import ApiError
from legallens.models import general
from legallens.models.llm import LLMError, LLMResult
from legallens.orchestrator.base import (
    AnswerTextEvent,
    IntentEvent,
    OrchestratorEvent,
    RunContext,
    StatusEvent,
    TokenEvent,
    UsageEvent,
)
from legallens.orchestrator.errors import log_failure

CUT_OFF = "\n\n(The answer stops here because it reached its length limit.)"


class GeneralOrchestrator:
    name = "general"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.questions = general.GeneralQuestions(settings)

    async def run(self, ctx: RunContext) -> AsyncIterator[OrchestratorEvent]:
        yield IntentEvent("general", 1.0)
        yield StatusEvent("generating")
        result: LLMResult | None = None
        try:
            async with aclosing(self.questions.ask(ctx.content)) as answer:  # closed at once when the lawyer stops it
                async for item in answer:
                    if isinstance(item, LLMResult):
                        result = item
                    else:
                        yield TokenEvent(item)
        except LLMError as exc:
            log_failure(self.settings, exc, stage="general", run_id=ctx.run_id, model=self.settings.claude_model)
            yield AnswerTextEvent("")  # half an answer is not shown as if it were one
            code, message = general.explain(exc)
            raise ApiError(502, code, message) from None

        if result is None or result.stop == "refusal" or not result.text.strip():
            yield AnswerTextEvent("")
            raise ApiError(
                422, "claude_declined", "Claude declined to answer this question. Try wording it differently."
            )
        if result.stop == "max_tokens":
            yield TokenEvent(CUT_OFF)
        yield UsageEvent(result.tokens_in, result.tokens_out, result.model, general.PROMPT_VERSION)
