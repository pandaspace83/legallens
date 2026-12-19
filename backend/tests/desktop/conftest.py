import pytest

from legallens.desktop import checks


@pytest.fixture(autouse=True)
def plain_test_databases(monkeypatch: pytest.MonkeyPatch) -> None:
    """These tests use a plain database, which the Mac app itself refuses (test_desktop_encryption.py)."""
    monkeypatch.setattr(checks, "is_plain", lambda _: False)
