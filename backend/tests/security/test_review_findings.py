"""What the DT-6.3 review found, kept fixed."""

import io
import zipfile
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from legallens.desktop import checks
from legallens.main import create_app
from legallens.samples.generate import write_sample
from legallens.startup import desktop_problems
from legallens.storage.files import MAGIC
from tests.conftest import Api, make_settings, signed_in_client
from tests.security.desk import desktop


@pytest.fixture
def encrypted(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("LEGALLENS_DB_ENCRYPTION", "on")
    yield


def test_the_matter_export_is_sealed_on_disk_and_readable_when_downloaded(tmp_path: Path, encrypted: None) -> None:
    from legallens.db.migrate import upgrade

    settings = make_settings(tmp_path / "data")
    settings.ensure_dirs()
    upgrade(settings.db_path, embed_dim=settings.embed_dim)
    samples = tmp_path / "samples"
    samples.mkdir()
    write_sample("smith_msa_v3.pdf", samples)
    client = signed_in_client(settings)
    try:
        api = Api(client, settings, samples)
        matter = api.create_matter()
        api.ingest(matter["id"], "smith_msa_v3.pdf")
        job = client.post(f"/api/v1/matters/{matter['id']}/export").json()
        api.run_jobs()
        download = client.get(f"/api/v1/jobs/{job['job_id']}/file")
    finally:
        client.__exit__(None, None, None)

    assert download.status_code == 200
    assert any(n.startswith("documents/") for n in zipfile.ZipFile(io.BytesIO(download.content)).namelist())
    (stored,) = [p for p in settings.exports_dir.rglob("*") if p.is_file()]
    assert stored.read_bytes().startswith(MAGIC)


def test_desktop_mode_refuses_a_cloud_model(tmp_path: Path) -> None:
    for name in ("gpt-oss:120b-cloud", "kimi-k2:cloud"):
        problems = desktop_problems(desktop(tmp_path, llm_answer_model=name))
        assert any("LLM_ANSWER_MODEL" in p for p in problems), name
    assert not [p for p in desktop_problems(desktop(tmp_path)) if "cloud model" in p]


def test_the_mac_app_does_not_open_an_unencrypted_database(
    tmp_path: Path, template_db: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from legallens.db.convert import is_plain

    monkeypatch.setattr(checks, "is_plain", is_plain)  # tests/desktop switches it off; this is the real one
    settings = desktop(tmp_path)
    settings.ensure_dirs()
    settings.db_path.write_bytes(template_db.read_bytes())
    problem = checks._database(settings)
    assert problem is not None and problem.blocks and "db encrypt" in problem.fix


def test_the_web_app_on_this_computer_refuses_another_host_name(tmp_path: Path, template_db: Path) -> None:
    settings = make_settings(tmp_path / "data", env="dev")
    settings.ensure_dirs()
    settings.db_path.write_bytes(template_db.read_bytes())
    with TestClient(create_app(settings), base_url="http://127.0.0.1:8000") as client:
        assert client.get("/api/v1/health").status_code == 200
        assert client.get("/api/v1/health", headers={"Host": "attacker.example"}).status_code == 400
