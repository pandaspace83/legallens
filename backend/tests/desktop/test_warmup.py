"""DT-4.6: signing in to the desktop app loads the search models, without waiting for them."""

import threading
from pathlib import Path
from typing import Any

import pytest

from legallens.models import warmup
from tests.security.desk import desktop, open_desk

MATTER = {"name": "Smith v. Acme Corp", "client_name": "Smith Logistics LLC", "our_side": "defendant"}


class Model:
    def __init__(self) -> None:
        self.used = threading.Event()
        self.hold = threading.Event()
        self.calls = 0

    def embed(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        assert self.hold.wait(10)
        return [[0.0]]

    def score(self, query: str, passages: list[str]) -> list[float]:
        self.used.set()
        return [0.0]


@pytest.fixture
def model(monkeypatch: pytest.MonkeyPatch) -> Model:
    fake = Model()
    monkeypatch.setattr(warmup, "get_embedder", lambda _: fake)
    monkeypatch.setattr(warmup, "get_reranker", lambda _: fake)
    return fake


def test_it_loads_once_in_the_background(tmp_path: Path, model: Model) -> None:
    settings = desktop(tmp_path, embedder="bge-m3")
    warmup.start(settings)  # returns although the model is still loading
    warmup.start(settings)
    model.hold.set()
    assert model.used.wait(10)
    assert model.calls == 1


def test_only_the_desktop_app_does_it(tmp_path: Path, model: Model) -> None:
    warmup.start(desktop(tmp_path, embedder="bge-m3", app_mode="web"))
    assert not [t for t in threading.enumerate() if t.name == "legallens-warmup"]
    assert model.calls == 0


def test_signing_in_starts_it(tmp_path: Path, template_db: Path, monkeypatch: pytest.MonkeyPatch, model: Model) -> None:
    started: list[Any] = []
    monkeypatch.setattr(warmup, "start", started.append)
    with open_desk(tmp_path, template_db, monkeypatch, MATTER) as desk:
        assert started == [desk.settings]
