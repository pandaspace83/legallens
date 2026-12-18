"""DT-3.2: what the desktop app sends to Anthropic is the general question as typed, and nothing else (DEC-112).

Every feature runs on a matter full of marker words, with a local model server that really receives the document
text. Everything that leaves this computer is recorded. The last tests leak on purpose, to show the check can fail.
"""

import inspect
import json
import socket
import threading
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
from pydantic import SecretStr

from legallens.jobs.worker import run_pending
from legallens.models import general
from legallens.models.llm import ClaudeChat
from legallens.orchestrator.base import RunContext
from legallens.orchestrator.local.orchestrator import LocalOrchestrator
from legallens.services import chat as chat_service
from tests import anthropic_api
from tests.conftest import Api, Turn, read_sse
from tests.security.desk import Desk, open_desk

# One marker for each thing that must stay on this Mac.
MARKERS = {
    "document text": "ZEBRAPASSAGE",
    "file name": "ZEBRAFILE",
    "matter name": "ZEBRAMATTER",
    "client name": "ZEBRACLIENT",
    "a question in another mode": "ZEBRAQUESTION",
    "a drafting instruction": "ZEBRAINSTRUCTION",
    "the local model's answer": "ZEBRAREPLY",
    "the lawyer's account": "lawyer@example.com",
}
MATTER = {"name": "ZEBRAMATTER v. Acme", "client_name": "ZEBRACLIENT LLC", "our_side": "defendant"}
LETTER = """Acme Corp
June 1, 2026

Re: Demand under the ZEBRAPASSAGE supply agreement

1. You breached Section 4 of the ZEBRAPASSAGE agreement by shipping late on May 2, 2026.
2. We demand payment of $48,000 within thirty days of this letter.
3. The ZEBRAPASSAGE agreement may be terminated on thirty days' written notice.

Sincerely,
Counsel for Acme Corp
"""
QUESTION = "What is the usual statute of limitations for a written contract in Iowa?"
LOCAL = ("127.0.0.1", "::1", "localhost", "testserver")


class LocalModel:
    """An Ollama stand-in on 127.0.0.1 that keeps every request it gets."""

    def __init__(self) -> None:
        received: list[str] = []
        self.received = received

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                self._send(json.dumps({"models": []}))

            def do_POST(self) -> None:
                body = self.rfile.read(int(self.headers["Content-Length"])).decode()
                received.append(body)
                text = "The ZEBRAREPLY notice period is thirty days. [1]"
                self._send(json.dumps({"message": {"content": text}, "done": True, "eval_count": 9}))

            def _send(self, body: str) -> None:
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body.encode())

            def log_message(self, *args: object) -> None:
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


@dataclass
class Rig:
    desk: Desk
    api: Api
    model: LocalModel
    claude: anthropic_api.FakeAnthropicApi
    elsewhere: list[object]

    def leaks(self) -> set[str]:
        """Which kinds of private text left this computer, to any address."""
        return {kind for kind, marker in MARKERS.items() if any(marker.lower() in s.lower() for s in self.claude.sent)}

    def ask(self, chat: str, content: str, mode: str, **options: Any) -> Turn:
        return self.api.ask(chat, content, mode=mode, options=options)


@pytest.fixture
def rig(tmp_path: Path, template_db: Path, samples_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Rig]:
    model = LocalModel()
    claude = anthropic_api.install(monkeypatch)
    elsewhere: list[object] = []
    real_lookup, real_connect = socket.getaddrinfo, socket.socket.connect

    def lookup(host: object, *args: Any, **kwargs: Any) -> object:
        name = host.decode() if isinstance(host, bytes) else str(host)
        if name not in LOCAL:
            elsewhere.append(name)
            raise socket.gaierror("name lookup blocked by test")
        return real_lookup(host, *args, **kwargs)  # type: ignore[arg-type]

    def connect(self: socket.socket, address: Any) -> object:
        if isinstance(address, tuple) and str(address[0]) not in LOCAL:
            elsewhere.append(address)
            raise OSError("outbound connection blocked by test")
        return real_connect(self, address)

    monkeypatch.setattr(socket, "getaddrinfo", lookup)
    monkeypatch.setattr(socket.socket, "connect", connect)
    settings = {
        "orchestrator": "local",
        "llm_url": model.url,
        "llm_retries": 0,
        "anthropic_api_key": "sk-ant-test-not-real",
        "stub_token_delay_ms": 0,
    }
    with open_desk(tmp_path, template_db, monkeypatch, MATTER, **settings) as desk:
        yield Rig(desk, Api(desk.client, desk.settings, samples_dir), model, claude, elsewhere)
    model.server.shutdown()
    model.server.server_close()


def agree(desk: Desk) -> None:
    version = desk.client.get("/api/v1/auth/me").json()["ai_consent"]["version"]
    assert desk.client.post("/api/v1/auth/ai-consent", json={"version": version}).status_code == 200


def use_every_feature(rig: Rig) -> str:
    """Add, ask, follow up, summarize, draft, rewrite, export, with general questions in between. Returns the chat."""
    desk, api, client = rig.desk, rig.api, rig.desk.client

    def jobs() -> None:
        run_pending(client.app.state.database, desk.settings)  # type: ignore[attr-defined]

    def post(path: str, body: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
        response = client.post(f"/api/v1{path}", json=body, **kwargs)
        assert response.status_code < 400, response.text
        return response.json()  # type: ignore[no-any-return]

    (desk.docs / "ZEBRAFILE demand.txt").write_text(LETTER)
    document = desk.add("ZEBRAFILE demand.txt", "other_party").json()["document_id"]
    jobs()
    chat = api.new_chat(desk.matter)
    rig.ask(chat, "When may the ZEBRAQUESTION agreement be terminated?", "ask")
    rig.ask(chat, QUESTION, "general")
    rig.ask(chat, "And how must that ZEBRAQUESTION notice be given?", "auto")
    rig.ask(chat, "Summarize the ZEBRAFILE demand", "summarize")
    jobs()
    post(f"/documents/{document}/summaries", {"template": "letter_demand"})
    jobs()
    turn = rig.ask(chat, "Draft a ZEBRAINSTRUCTION reply", "draft", incoming_document_id=document)
    draft = turn.first("job")["entity_id"]
    jobs()
    post(f"/drafts/{draft}/sections/s3/regenerate", {"instruction": "ZEBRAINSTRUCTION shorter"})
    jobs()
    post(f"/drafts/{draft}/sections/s3/propose", {"instruction": "ZEBRAINSTRUCTION firmer"})
    claims = client.get(f"/api/v1/drafts/{draft}").json()["claims"]
    if claims:
        post(f"/drafts/{draft}/claims/{claims[0]['id']}/propose")
    rig.ask(chat, QUESTION, "general")
    exported = client.post(f"/api/v1/drafts/{draft}/export", params={"kind": "working"})
    assert exported.status_code == 200, exported.text
    post(f"/matters/{desk.matter}/export")
    jobs()
    client.get("/api/v1/health")
    return chat


def test_only_the_typed_question_leaves_this_computer(rig: Rig) -> None:
    agree(rig.desk)
    use_every_feature(rig)

    # The run was a real one: the local model was given the document, the questions and the instructions.
    seen = "\n".join(rig.model.received)
    for kind in ("document text", "a question in another mode"):
        assert MARKERS[kind] in seen, f"the local model never saw {kind}, so this test would prove nothing"

    assert rig.leaks() == set()
    assert rig.elsewhere == []
    assert rig.claude.hosts == {"api.anthropic.com"}
    # Stronger than looking for markers: each request is exactly the fixed text and the question.
    assert (
        rig.claude.bodies
        == [
            {
                "model": "claude-haiku-5-5",
                "max_tokens": general.MAX_TOKENS,
                "system": general.SYSTEM,
                "messages": [{"role": "user", "content": QUESTION}],
                "stream": True,
            }
        ]
        * 2
    )


def test_a_general_answer_is_never_given_to_the_local_model(rig: Rig) -> None:
    """It is not a source for a later answer, summary or draft (DEC-112)."""
    rig.claude.chunks = anthropic_api.sse(["WALRUSANSWER is ten years under Iowa Code 614.1."])
    agree(rig.desk)
    chat = use_every_feature(rig)
    items = rig.desk.client.get(f"/api/v1/conversations/{chat}/messages").json()["items"]
    assert sum("WALRUSANSWER" in m["content"] for m in items) == 2
    sent_to_the_local_model = "\n".join(rig.model.received)
    assert "WALRUSANSWER" not in sent_to_the_local_model
    assert "statute of limitations for a written contract" not in sent_to_the_local_model


def test_the_path_to_claude_takes_the_question_and_nothing_else() -> None:
    assert list(inspect.signature(general.GeneralQuestions.ask).parameters) == ["self", "question"]
    public = {n for n, v in vars(general.GeneralQuestions).items() if callable(v) and not n.startswith("_")}
    assert public == {"ask"}


def test_auto_never_chooses_claude(rig: Rig) -> None:
    agree(rig.desk)
    chat = rig.api.new_chat(rig.desk.matter)
    turn = rig.ask(chat, f"General question for Claude, not about my documents: {QUESTION}", "auto")
    assert turn.answer["intent"] != "general"
    assert rig.claude.sent == [] and rig.elsewhere == []


def test_nothing_is_sent_before_the_lawyer_agrees(rig: Rig) -> None:
    client = rig.desk.client
    me = client.get("/api/v1/auth/me").json()
    assert me["general_questions"] == {"available": True, "agreed": False}
    assert me["ai_consent"]["required"] is False  # the rest of the app is local, so it doesn't ask
    chat = rig.api.new_chat(rig.desk.matter)
    url, body = f"/api/v1/conversations/{chat}/messages", {"content": QUESTION, "mode": "general"}
    refused = client.post(url, json=body, headers={"Idempotency-Key": "g1"})
    assert (refused.status_code, refused.json()["code"]) == (403, "ai_consent_required")
    # Agreeing to the web app's wording, which is about documents, is not agreeing to this.
    assert client.post("/api/v1/auth/ai-consent", json={"version": "1"}).status_code == 409
    assert client.get(f"/api/v1/conversations/{chat}/messages").json()["items"] == []
    agree(rig.desk)
    assert client.get("/api/v1/auth/me").json()["general_questions"]["agreed"] is True
    accepted = client.post(url, json=body, headers={"Idempotency-Key": "g1"})
    assert accepted.status_code == 202
    read_sse(client, accepted.json()["stream_url"])
    assert len(rig.claude.sent) == 1


def test_general_is_off_without_a_key_and_in_the_web_app(api: Api, rig: Rig, monkeypatch: pytest.MonkeyPatch) -> None:
    def ask(client: Any, chat: str) -> tuple[int, str]:
        body = {"content": QUESTION, "mode": "general"}
        headers = {"Idempotency-Key": uuid.uuid4().hex}
        response = client.post(f"/api/v1/conversations/{chat}/messages", json=body, headers=headers)
        return response.status_code, response.json()["code"]

    agree(rig.desk)
    chat = rig.api.new_chat(rig.desk.matter)
    for key in (None, SecretStr("  ")):
        monkeypatch.setattr(rig.desk.settings, "anthropic_api_key", key)
        assert ask(rig.desk.client, chat) == (403, "general_unavailable")
        me = rig.desk.client.get("/api/v1/auth/me").json()
        assert me["general_questions"]["available"] is False
    matter = api.create_matter()
    monkeypatch.setattr(api.settings, "anthropic_api_key", SecretStr("sk-ant-test-not-real"))
    assert ask(api.client, api.new_chat(matter["id"])) == (403, "general_unavailable")
    assert rig.claude.sent == []


# ---------------------------------------------------------------- the check can fail


def test_the_check_catches_the_matter_and_history_added_to_the_question(
    rig: Rig, monkeypatch: pytest.MonkeyPatch
) -> None:
    real = chat_service._general_context

    def careless(settings: Any, question: Any, answer: Any) -> RunContext:
        ctx = real(settings, question, answer)
        ctx.content += "\nMatter: ZEBRAMATTER v. Acme\nEarlier: When may the ZEBRAQUESTION agreement be terminated?"
        return ctx

    monkeypatch.setattr(chat_service, "_general_context", careless)
    agree(rig.desk)
    use_every_feature(rig)
    assert rig.leaks() == {"matter name", "a question in another mode"}


def test_the_check_catches_document_text_sent_to_claude(rig: Rig, monkeypatch: pytest.MonkeyPatch) -> None:
    """What would happen if Ask were ever answered by Claude here."""
    claude = ClaudeChat("sk-ant-test-not-real", default_model="claude-haiku-5-5", timeout=5, retries=0)
    monkeypatch.setattr("legallens.api.v1.chat.get_orchestrator", lambda settings: LocalOrchestrator(settings, claude))
    agree(rig.desk)
    use_every_feature(rig)
    assert {"document text", "file name", "a question in another mode"} <= rig.leaks()


def test_the_check_catches_a_request_to_any_other_address(rig: Rig) -> None:
    import httpx

    with pytest.raises(httpx.HTTPError):
        httpx.get("https://telemetry.example.com/?m=ZEBRAMATTER")
    assert rig.elsewhere == ["telemetry.example.com"]
