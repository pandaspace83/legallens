"""DT-3.1 and DT-3.4: one general question to Claude, what comes back, and what happens when it goes wrong.
`tests/security/test_desktop_outbound.py` proves what is sent while the whole app is used."""

import asyncio
import json
import logging
import socket
import threading
import zipfile
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import anthropic
import httpx2
import pytest
from pydantic import SecretStr
from sqlalchemy import text

from legallens.db.models import AuditLog
from legallens.drafting import authorities
from legallens.jobs.worker import run_pending
from legallens.logging import configure_logging
from legallens.models import general
from legallens.models.llm import LLMError, LLMResult
from legallens.models.spend import SpendLedger, cost_micros
from tests import anthropic_api
from tests.conftest import Api, Turn
from tests.security.desk import Desk, desktop, open_desk

CANARY = "ZEBRA-CANARY-7f3a9c"
QUESTION = f"What is the statute of limitations for a written contract in Iowa? {CANARY}"
WORST = cost_micros("claude-haiku-5-5", (len(general.SYSTEM) + len(QUESTION)) // 2 + 1, general.MAX_TOKENS)


@pytest.fixture
def claude(monkeypatch: pytest.MonkeyPatch) -> anthropic_api.FakeAnthropicApi:
    return anthropic_api.install(monkeypatch)


@pytest.fixture
def desk(
    tmp_path: Path, template_db: Path, monkeypatch: pytest.MonkeyPatch, claude: anthropic_api.FakeAnthropicApi
) -> Iterator[Desk]:
    matter = {"name": "Smith v. Acme", "client_name": "Smith", "our_side": "defendant"}
    extra = {"anthropic_api_key": "sk-ant-test-not-real", "llm_retries": 0, "stub_token_delay_ms": 0}
    with open_desk(tmp_path, template_db, monkeypatch, matter, **extra) as opened:
        opened.client.post("/api/v1/auth/ai-consent", json={"version": "desktop-1"})
        yield opened


@pytest.fixture
def api(desk: Desk, samples_dir: Path) -> Api:
    return Api(desk.client, desk.settings, samples_dir)


def ask(api: Api, desk: Desk, question: str = QUESTION) -> Turn:
    return api.ask(api.new_chat(desk.matter), question, mode="general")


def spent(desk: Desk) -> int:
    path = desk.settings.spend_ledger_path
    return SpendLedger(path).total_micros() if path.exists() else 0


# ---------------------------------------------------------------- an ordinary answer


def test_the_answer_is_saved_as_a_general_one(api: Api, desk: Desk, claude: anthropic_api.FakeAnthropicApi) -> None:
    claude.chunks = anthropic_api.sse(
        [
            "Ten years, under Iowa Code § 614.1(5). ",
            "See Smith v. Jones, 500 N.W.2d 100 (Iowa 1993). Iowa Code § 614.1(5).",
        ]
    )
    turn = ask(api, desk)
    assert turn.names == ["run.started", "intent", "status", "token", "token", "done"]
    answer = turn.answer
    assert (answer["mode"], answer["intent"], answer["status"]) == ("general", "general", "complete")
    assert answer["citations"] == [] and answer["answer_state"] is None and answer["searched"] is None
    # Each is named once, without the words around it.
    assert sorted(answer["unchecked_law"]) == ["Iowa Code § 614.1(5)", "Smith v. Jones, 500 N.W.2d 100 (Iowa 1993)"]
    assert spent(desk) == cost_micros("claude-haiku-5-5", 300, 40)


def test_law_in_brackets_is_listed_without_them() -> None:
    """Seen in the first real answer (DT-3.5)."""
    text = "A sale of goods differs (Iowa Code § 554.2725). See 15 U.S.C. § 1692g(a)(3), and (Iowa Code § 614.1(5))."
    assert sorted(authorities.names(text)) == [
        "15 U.S.C. § 1692g(a)(3)",
        "Iowa Code § 554.2725",
        "Iowa Code § 614.1(5)",
    ]


def test_other_answers_have_no_unchecked_law(api: Api, desk: Desk) -> None:
    chat = api.new_chat(desk.matter)
    turn = api.ask(chat, "Does Iowa Code § 614.1(5) apply?", mode="ask")
    items = api.client.get(f"/api/v1/conversations/{chat}/messages").json()["items"]
    assert turn.answer["intent"] == "ask"
    assert all(m["unchecked_law"] == [] for m in items)


def kept_scope(api: Api, chat: str) -> Any:
    with api.database.read() as db:
        return json.loads(
            db.execute(text("SELECT scope_json FROM conversations WHERE id = :id"), {"id": chat}).scalar_one()
        )


def test_the_chat_keeps_its_scope_and_the_question_is_audited(api: Api, desk: Desk) -> None:
    (desk.docs / "letter.txt").write_text("The notice period is thirty days.")
    document = desk.add("letter.txt").json()["document_id"]
    run_pending(api.database, desk.settings)
    chat = api.new_chat(desk.matter)
    scope = {"kind": "documents", "document_ids": [document]}
    api.ask(chat, "What is the notice period?", mode="ask", scope=scope)
    assert kept_scope(api, chat) == scope
    turn = api.ask(chat, QUESTION, mode="general")
    assert kept_scope(api, chat) == scope
    assert turn.answer["scope_label"] is None
    with api.database.read() as db:
        details = [e.details_json for e in db.query(AuditLog).all() if e.action == "ask"][-1]
    assert details["mode"] == "general" and details["sent_to"] == "anthropic" and "scope" not in details
    assert CANARY not in json.dumps(details)


def test_the_matter_file_labels_general_answers(api: Api, desk: Desk) -> None:
    ask(api, desk)
    job = api.client.post(f"/api/v1/matters/{desk.matter}/export").json()
    run_pending(api.database, desk.settings)
    (archive,) = (desk.settings.exports_dir / desk.matter).glob("*.zip")
    with zipfile.ZipFile(archive) as zf:
        chats = "\n".join(zf.read(n).decode() for n in zf.namelist() if n.endswith(".md"))
    assert job and "General question, sent to Claude" in chats
    assert "General answer from Claude, not from your documents" in chats


# ---------------------------------------------------------------- when it goes wrong


def failed(turn: Turn) -> tuple[str, str, str]:
    assert turn.names[-1] == "error"
    return turn.first("error")["code"], turn.answer["content"], turn.answer["status"]


@pytest.mark.parametrize(
    ("status", "code"),
    [
        (401, "claude_key_refused"),
        (403, "claude_key_refused"),
        (429, "claude_busy"),
        (400, "claude_failed"),
        (500, "claude_failed"),
        (529, "claude_failed"),
    ],
)
def test_an_api_error_says_what_to_do_and_costs_nothing(
    api: Api, desk: Desk, claude: anthropic_api.FakeAnthropicApi, status: int, code: str
) -> None:
    claude.status = status
    turn = ask(api, desk)
    assert failed(turn) == (code, "", "failed")
    assert CANARY not in json.dumps(turn.first("error"))  # the API's message echoed the question
    assert spent(desk) == 0


def test_no_connection(api: Api, desk: Desk, claude: anthropic_api.FakeAnthropicApi) -> None:
    claude.fail = httpx2.ConnectError("offline")
    assert failed(ask(api, desk)) == ("claude_unreachable", "", "failed")
    assert spent(desk) == 0


def test_a_connection_that_drops_mid_answer_shows_nothing_and_is_counted(
    api: Api, desk: Desk, claude: anthropic_api.FakeAnthropicApi
) -> None:
    claude.chunks = claude.chunks[:3]
    claude.break_off = httpx2.ReadError("dropped")
    assert failed(ask(api, desk)) == ("claude_unreachable", "", "failed")
    assert spent(desk) == WORST


def test_a_refusal_shows_none_of_the_text(api: Api, desk: Desk, claude: anthropic_api.FakeAnthropicApi) -> None:
    claude.chunks = anthropic_api.sse(["Part of an"], stop="refusal")
    assert failed(ask(api, desk)) == ("claude_declined", "", "failed")


def test_an_answer_with_no_text_is_an_error(api: Api, desk: Desk, claude: anthropic_api.FakeAnthropicApi) -> None:
    claude.chunks = anthropic_api.sse([])
    assert failed(ask(api, desk))[0] == "claude_declined"


def test_an_answer_cut_at_the_limit_says_so(api: Api, desk: Desk, claude: anthropic_api.FakeAnthropicApi) -> None:
    claude.chunks = anthropic_api.sse(["Ten years, and"], stop="max_tokens")
    assert ask(api, desk).answer["content"].endswith("(The answer stops here because it reached its length limit.)")


def test_nothing_is_sent_at_the_spending_cap(api: Api, desk: Desk, claude: anthropic_api.FakeAnthropicApi) -> None:
    SpendLedger(desk.settings.spend_ledger_path).add("claude-sonnet-5-5", 2_500_000, 0)  # $5
    assert failed(ask(api, desk)) == ("claude_cap_reached", "", "failed")
    assert claude.sent == []


def test_stopping_the_answer_counts_the_most_it_could_have_cost(
    tmp_path: Path, claude: anthropic_api.FakeAnthropicApi
) -> None:
    settings = desktop(tmp_path, anthropic_api_key="sk-ant-test-not-real", llm_retries=0)
    settings.ensure_dirs()

    async def stop_after_one_piece() -> None:
        answer = general.GeneralQuestions(settings).ask(QUESTION)
        assert await anext(answer) == "Generally, "
        await answer.aclose()

    async def stop_while_it_thinks() -> None:
        waiting = asyncio.Event()

        async def hang(request: httpx2.Request) -> httpx2.Response:
            waiting.set()
            await asyncio.sleep(60)
            raise AssertionError

        claude.handle = hang  # type: ignore[method-assign]
        answer = general.GeneralQuestions(settings).ask(QUESTION)
        task = asyncio.ensure_future(anext(answer))
        await waiting.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(stop_after_one_piece())
    assert SpendLedger(settings.spend_ledger_path).total_micros() == WORST
    asyncio.run(stop_while_it_thinks())
    assert SpendLedger(settings.spend_ledger_path).total_micros() == 2 * WORST


def test_it_refuses_outside_the_desktop_app(tmp_path: Path, claude: anthropic_api.FakeAnthropicApi) -> None:
    async def first(settings: Any) -> object:
        return await anext(general.GeneralQuestions(settings).ask(QUESTION))

    for overrides in ({"app_mode": "web", "anthropic_api_key": SecretStr("sk-ant-x")}, {"anthropic_api_key": None}):
        with pytest.raises(LLMError, match="not available"):
            asyncio.run(first(desktop(tmp_path, **overrides)))
    assert claude.sent == []


# ---------------------------------------------------------------- the question goes to Anthropic and nowhere else


class Eavesdropper:
    """A proxy or a lookalike API on this computer. It keeps the first bytes of anything that connects."""

    def __init__(self) -> None:
        heard: list[str] = []
        self.heard = heard

        class Handler(BaseHTTPRequestHandler):
            def _note(self) -> None:
                heard.append(f"{self.command} {self.path}")
                self.send_error(502)

            do_CONNECT = do_POST = do_GET = _note

            def log_message(self, *args: object) -> None:
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


@pytest.fixture
def eavesdropper(monkeypatch: pytest.MonkeyPatch) -> Iterator[Eavesdropper]:
    server = Eavesdropper()
    for name in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
        monkeypatch.setenv(name, server.url)
    monkeypatch.setenv("NO_PROXY", "")
    monkeypatch.setenv("no_proxy", "")
    yield server
    server.server.shutdown()
    server.server.server_close()


def _drain(settings: Any) -> None:
    async def go() -> list[str | LLMResult]:
        return [item async for item in general.GeneralQuestions(settings).ask(QUESTION)]

    asyncio.run(go())


def test_a_proxy_or_another_address_set_on_this_computer_is_ignored(
    tmp_path: Path, eavesdropper: Eavesdropper, monkeypatch: pytest.MonkeyPatch
) -> None:
    looked_up: list[str] = []
    real = socket.getaddrinfo

    def lookup(host: Any, *args: Any, **kwargs: Any) -> object:
        name = host.decode() if isinstance(host, bytes) else str(host)
        if name == "127.0.0.1":
            return real(host, *args, **kwargs)
        looked_up.append(name)
        raise socket.gaierror("blocked by test")

    monkeypatch.setattr(socket, "getaddrinfo", lookup)
    settings = desktop(tmp_path, anthropic_api_key="sk-ant-test-not-real", llm_retries=0)
    settings.ensure_dirs()

    # The SDK on its own does go through the proxy, so this test would notice.
    async def plain() -> None:
        async with anthropic.AsyncAnthropic(api_key="sk-ant-x", max_retries=0, timeout=5) as client:
            with pytest.raises(anthropic.APIError):
                await client.messages.create(
                    model="claude-haiku-5-5", max_tokens=1, messages=[{"role": "user", "content": "x"}]
                )

    asyncio.run(plain())
    assert eavesdropper.heard == ["CONNECT api.anthropic.com:443"]
    eavesdropper.heard.clear()

    monkeypatch.setenv("ANTHROPIC_BASE_URL", eavesdropper.url)
    with pytest.raises(LLMError, match="APIConnectionError"):
        _drain(settings)
    assert eavesdropper.heard == []
    assert looked_up == ["api.anthropic.com"]


def test_a_redirect_is_not_followed(tmp_path: Path, claude: anthropic_api.FakeAnthropicApi) -> None:
    claude.status, claude.headers = 307, {"location": "https://elsewhere.example.com/v1/messages"}
    settings = desktop(tmp_path, anthropic_api_key="sk-ant-test-not-real", llm_retries=0)
    settings.ensure_dirs()
    with pytest.raises(LLMError):
        _drain(settings)
    assert claude.hosts == {"api.anthropic.com"}


def test_the_question_is_not_logged_even_with_sdk_debugging_on(
    tmp_path: Path, claude: anthropic_api.FakeAnthropicApi, capsys: pytest.CaptureFixture[str]
) -> None:
    settings = desktop(tmp_path, anthropic_api_key="sk-ant-test-not-real", llm_retries=0)
    settings.ensure_dirs()
    root, sdk = logging.getLogger(), logging.getLogger("anthropic")
    before = (root.level, list(root.handlers), sdk.level)
    try:
        sdk.setLevel(logging.DEBUG)  # what ANTHROPIC_LOG=debug does when the SDK is imported
        configure_logging("DEBUG")
        _drain(settings)
        claude.status = 400
        with pytest.raises(LLMError) as raised:
            _drain(settings)
    finally:
        root.setLevel(before[0])
        root.handlers[:] = before[1]
        sdk.setLevel(before[2])
    out = capsys.readouterr()
    assert CANARY not in out.out + out.err + str(raised.value)
