"""DT-5.1: the screens are told what they need to say the truth about this Mac."""

from pathlib import Path

import pytest

from tests.security.desk import open_desk

MATTER = {"name": "Smith v. Acme Corp", "client_name": "Smith Logistics LLC", "our_side": "defendant"}


def test_the_mode_is_known_before_sign_in_and_encryption_after(
    tmp_path: Path, template_db: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with open_desk(tmp_path, template_db, monkeypatch, MATTER) as desk:
        assert desk.client.get("/api/v1/health").json()["app_mode"] == "desktop"
        assert desk.client.get("/api/v1/auth/me").json()["app"]["encrypted"] is False
        monkeypatch.setenv("LEGALLENS_DB_ENCRYPTION", "on")
        assert desk.client.get("/api/v1/auth/me").json()["app"]["encrypted"] is True
