"""The commit guard keeps documents, data and keys out of the public repository (DEC-95)."""

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "check_no_real_docs.py"
spec = importlib.util.spec_from_file_location("check_no_real_docs", SCRIPT)
assert spec and spec.loader
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


@pytest.mark.parametrize(
    "path",
    [
        "client.pdf",
        "backend/tests/slow/data/other.pdf",
        "notes/letter.DOCX",
        "mail/reply.eml",
        "legallens.db",
        "backend/.env",
        "backend/env.docker",
        "tls/server.key",
    ],
)
def test_refused(path: str) -> None:
    assert guard.blocked(path)
    assert guard.main([path]) == 1


@pytest.mark.parametrize(
    "path",
    [
        "backend/tests/slow/data/in_re_es_iowa_2026.pdf",
        "backend/.env.example",
        "backend/env.docker.example",
        "IDEAS.md",
        "frontend/src/main.tsx",
    ],
)
def test_allowed(path: str) -> None:
    assert not guard.blocked(path)
