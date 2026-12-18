"""DT-1.4: desktop mode refuses to start with a setting that breaks its promises (DEC-109, DEC-112)."""

import shutil
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from legallens.cli import app as cli
from legallens.config import Settings, get_settings
from legallens.main import create_app
from legallens.models.embedder import OllamaEmbedder
from legallens.models.llm import LLMError, OllamaChat, get_llm, run_sync
from legallens.startup import UnsafeSettings, is_this_computer


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    for name in Settings.model_fields:
        monkeypatch.delenv(f"LEGALLENS_{name.upper()}", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def desktop(tmp_path: Path, **overrides: Any) -> Settings:
    overrides.setdefault("documents_dir", tmp_path / "docs")  # never the real one in the home folder
    return Settings(_env_file=None, app_mode="desktop", data_dir=tmp_path / "data", **overrides)  # type: ignore[call-arg]


UNSAFE = [
    ("host", "0.0.0.0"),
    ("host", "::"),
    ("llm_provider", "claude"),
    ("cors_origins", ["capacitor://localhost"]),
    ("cors_origins", ["*"]),
    ("auth_mode", "dev"),
    ("scanner", "none"),
    ("llm_url", "http://192.168.1.20:11434"),
    ("llm_url", "http://127.0.0.1.evil.example"),
    ("ollama_url", "http://localhost.evil.example"),
]


@pytest.mark.parametrize(("name", "value"), UNSAFE)
def test_each_unsafe_setting_stops_the_start_and_is_named(tmp_path: Path, name: str, value: Any) -> None:
    with pytest.raises(UnsafeSettings, match=f"LEGALLENS_{name.upper()}") as caught:
        create_app(desktop(tmp_path, **{name: value}))
    assert str(caught.value).count("\n- ") == 1  # only the setting that is wrong


def test_the_defaults_are_safe_and_start(tmp_path: Path) -> None:
    settings = desktop(tmp_path)
    assert (settings.auth_mode, settings.cors_origins) == ("real", [])
    create_app(settings)


def test_web_mode_is_not_affected() -> None:
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert (settings.auth_mode, settings.cors_origins) == ("dev", ["capacitor://localhost"])
    create_app(Settings(_env_file=None, host="0.0.0.0", llm_provider="claude"))  # type: ignore[call-arg]


@pytest.mark.parametrize("command", [["serve"], ["worker"]])
def test_the_commands_refuse_in_plain_words(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: list[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LEGALLENS_APP_MODE", "desktop")
    monkeypatch.setenv("LEGALLENS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("LEGALLENS_LLM_PROVIDER", "claude")
    result = CliRunner().invoke(cli, command)
    assert result.exit_code == 1
    assert "LEGALLENS_LLM_PROVIDER must be local" in result.output
    assert not (tmp_path / "data").exists()


def test_the_model_gateway_refuses_claude_even_without_the_app(tmp_path: Path) -> None:
    with pytest.raises(UnsafeSettings):
        get_llm(desktop(tmp_path, llm_provider="claude", anthropic_api_key="sk-ant-test-not-real"))


# ---------------------------------------------------------------- who may call the running app


@pytest.fixture
def running(tmp_path: Path, template_db: Path) -> Iterator[TestClient]:
    settings = desktop(tmp_path, converter="fast", embedder="hash", embed_dim=64, reranker="none")
    settings.ensure_dirs()
    shutil.copy(template_db, settings.db_path)
    with TestClient(create_app(settings), base_url="http://127.0.0.1:8000") as client:
        yield client


def test_only_this_computers_names_are_answered(running: TestClient) -> None:
    for host in ("127.0.0.1:8000", "localhost:51234"):
        assert running.get("/api/v1/health", headers={"Host": host}).status_code == 200, host
    for host in ("evil.example", "evil.example:8000", "127.0.0.1.evil.example", "192.168.1.20:8000", ""):
        for path in ("/api/v1/health", "/openapi.json", "/"):
            assert running.get(path, headers={"Host": host}).status_code == 400, (host, path)


def test_no_other_origin_and_no_dev_sign_in(running: TestClient) -> None:
    preflight = {"Origin": "capacitor://localhost", "Access-Control-Request-Method": "POST"}
    response = running.options("/api/v1/auth/login", headers=preflight)
    assert "access-control-allow-origin" not in response.headers
    login = running.post(
        "/api/v1/auth/login",
        json={"email": "lawyer@legallens.local", "password": "anything"},
        headers={"X-LegalLens-Request": "1"},
    )
    assert login.status_code == 401


# ---------------------------------------------------------------- "this computer" means this computer, in every mode


@pytest.mark.parametrize(
    ("url", "ok"),
    [
        ("http://127.0.0.1:11434", True),
        ("http://localhost:11434/", True),
        ("http://127.0.0.1.evil.example", False),
        ("http://localhost.evil.example", False),
        ("http://127.0.0.1@evil.example", False),
        ("http://evil.example/?http://127.0.0.1", False),
        ("https://api.example", False),
        ("", False),
    ],
)
def test_lookalike_addresses_are_not_this_computer(url: str, ok: bool) -> None:
    assert is_this_computer(url) is ok
    if not ok:
        with pytest.raises(ValueError):
            OllamaChat(url, context_tokens=1, timeout=1, retries=0)
        with pytest.raises(ValueError):
            OllamaEmbedder(url, "m", 4)


def test_a_configured_proxy_never_receives_document_text(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str] = []

    class Proxy(BaseHTTPRequestHandler):
        def answer(self) -> None:
            seen.append(self.path)
            self.send_response(502)
            self.end_headers()

        do_GET = do_POST = do_CONNECT = answer

        def log_message(self, *args: Any) -> None: ...

    server = HTTPServer(("127.0.0.1", 0), Proxy)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    for name in ("HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
        monkeypatch.setenv(name, f"http://127.0.0.1:{server.server_port}")
    try:
        closed = "http://127.0.0.1:9"  # nothing listens there: a direct call fails, a proxied one is recorded
        chat = OllamaChat(closed, context_tokens=1, timeout=3, retries=0)

        async def stream(method: Any) -> None:
            async for _ in method("m", "s", "document text"):
                pass

        for call in (chat.complete("m", "s", "document text"), stream(chat.stream), stream(chat.stream_full)):
            with pytest.raises(LLMError):
                run_sync(call)
        assert run_sync(chat.ping()) is False
        embedder = OllamaEmbedder(closed, "m", 4)
        with pytest.raises(Exception, match="refused"):
            embedder.embed(["document text"])
        assert embedder.ping() is False
    finally:
        server.shutdown()
        server.server_close()
    assert seen == []
