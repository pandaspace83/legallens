"""A stand-in for api.anthropic.com below the Anthropic SDK, so a test sees the exact bytes that would leave.

Every request the SDK (httpx2) makes is recorded whatever its address; only api.anthropic.com gets an answer."""

import json
from dataclasses import dataclass, field
from typing import Any

import httpx2
import pytest


def sse(pieces: list[str], *, stop: str = "end_turn", tokens_in: int = 300, tokens_out: int = 40) -> list[bytes]:
    def event(name: str, **data: Any) -> bytes:
        return f"event: {name}\ndata: {json.dumps({'type': name, **data})}\n\n".encode()

    message = {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": "claude-haiku-5-5",
        "content": [],
        "stop_reason": None,
        "stop_sequence": None,
        "usage": {"input_tokens": tokens_in, "output_tokens": 1},
    }
    return [
        event("message_start", message=message),
        event("content_block_start", index=0, content_block={"type": "text", "text": ""}),
        *[event("content_block_delta", index=0, delta={"type": "text_delta", "text": p}) for p in pieces],
        event("content_block_stop", index=0),
        event(
            "message_delta",
            delta={"stop_reason": stop, "stop_sequence": None},
            usage={"output_tokens": tokens_out},
        ),
        event("message_stop"),
    ]


class _Body(httpx2.AsyncByteStream):
    def __init__(self, chunks: list[bytes], fail: Exception | None) -> None:
        self.chunks, self.fail = chunks, fail

    async def __aiter__(self) -> Any:
        for chunk in self.chunks:
            yield chunk
        if self.fail:
            raise self.fail


@dataclass
class FakeAnthropicApi:
    """`sent` holds each request in full: address, headers and body."""

    sent: list[str] = field(default_factory=list)
    bodies: list[dict[str, Any]] = field(default_factory=list)
    hosts: set[str] = field(default_factory=set)
    chunks: list[bytes] = field(default_factory=lambda: sse(["Generally, ", "thirty days."]))
    status: int = 200
    fail: Exception | None = None  # before any answer
    break_off: Exception | None = None  # after `chunks`
    headers: dict[str, str] = field(default_factory=dict)

    async def handle(self, request: httpx2.Request) -> httpx2.Response:
        body = await request.aread()
        head = "\n".join(f"{k}: {v}" for k, v in request.headers.items())
        self.sent.append(f"{request.method} {request.url}\n{head}\n\n{body.decode()}")
        self.hosts.add(request.url.host)
        if request.url.host != "api.anthropic.com":
            raise httpx2.ConnectError("blocked by test")
        self.bodies.append(json.loads(body))
        if self.fail:
            raise self.fail
        if self.status != 200:
            error = {"type": "error", "error": {"type": "api_error", "message": f"echo {body.decode()}"}}
            return httpx2.Response(self.status, headers=self.headers, json=error, request=request)
        if not self.bodies[-1].get("stream"):
            usage = {"input_tokens": 300, "output_tokens": 40}
            message = {"id": "msg_test", "type": "message", "role": "assistant", "model": "claude-haiku-5-5"}
            content = [{"type": "text", "text": "Thirty days."}]
            whole = {**message, "content": content, "stop_reason": "end_turn", "stop_sequence": None, "usage": usage}
            return httpx2.Response(200, json=whole, request=request)
        kind = {"content-type": "text/event-stream"}
        return httpx2.Response(200, headers=kind, stream=_Body(self.chunks, self.break_off), request=request)


def install(monkeypatch: pytest.MonkeyPatch) -> FakeAnthropicApi:
    fake = FakeAnthropicApi()

    async def handle(_: object, request: httpx2.Request) -> httpx2.Response:
        return await fake.handle(request)

    monkeypatch.setattr(httpx2.AsyncHTTPTransport, "handle_async_request", handle)
    return fake
