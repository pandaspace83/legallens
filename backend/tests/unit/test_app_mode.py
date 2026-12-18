"""DT-1: the web/desktop switch (DEC-108). Web is the default and keeps today's folders."""

from pathlib import Path

import pytest

from legallens.config import Settings, default_data_dir


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("APP_MODE", "DATA_DIR", "MODELS_DIR", "DOCLING_ARTIFACTS"):
        monkeypatch.delenv(f"LEGALLENS_{name}", raising=False)


def settings(**values: object) -> Settings:
    return Settings(_env_file=None, **values)  # type: ignore[call-arg, arg-type]


def test_web_is_the_default_and_keeps_its_folders() -> None:
    s = settings()
    assert s.app_mode == "web"
    assert s.data_dir == default_data_dir()
    assert s.spend_ledger_path == default_data_dir() / "claude_spend.db"


def test_desktop_has_its_own_data_and_shares_models_and_spend_ledger() -> None:
    web = settings()
    desktop = settings(app_mode="desktop")
    assert desktop.data_dir != web.data_dir
    assert desktop.db_path != web.db_path
    assert desktop.files_dir != web.files_dir
    assert desktop.models_path == web.models_path
    assert desktop.docling_artifacts_path == web.docling_artifacts_path
    assert desktop.spend_ledger_path == web.spend_ledger_path  # DEC-96: one cap, not one per app


def test_an_explicit_data_folder_is_used_as_given(tmp_path: Path) -> None:
    s = settings(app_mode="desktop", data_dir=tmp_path)
    assert s.data_dir == tmp_path
    assert s.models_path == tmp_path / "models" / "hf"
    assert s.spend_ledger_path == tmp_path / "claude_spend.db"


def test_the_environment_variable_switches_the_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LEGALLENS_APP_MODE", "desktop")
    assert settings().app_mode == "desktop"
