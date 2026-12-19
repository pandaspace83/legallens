"""DT-6.5: files are read in a sandboxed process. The probes run under the very profile the app uses."""

import socket
import subprocess
import sys
from pathlib import Path

import pytest

from legallens.ingestion import reader
from legallens.ingestion.reader import parsing, sandbox
from legallens.samples.generate import write_sample
from tests.conftest import make_settings
from tests.security.desk import desktop

mac = pytest.mark.skipif(sys.platform != "darwin", reason="the sandbox is macOS's")

PROBE = """
import ctypes, os, socket, subprocess, sys
port, secret, outside = int(sys.argv[1]), sys.argv[2], sys.argv[3]
def refused(label, action):
    try:
        action()
    except OSError:
        print(label, "refused")
    else:
        print(label, "ALLOWED")
refused("network", lambda: socket.create_connection(("127.0.0.1", port), 2))
refused("name-lookup", lambda: socket.getaddrinfo("api.anthropic.com", 443))
refused("read", lambda: open(secret).read())
refused("list", lambda: os.listdir(os.path.dirname(secret)))
refused("write", lambda: open(outside, "w"))
refused("keychain-tool", lambda: subprocess.run(["/usr/bin/security", "list-keychains"], check=True))
refused("shell", lambda: subprocess.run(["/bin/sh", "-c", "true"], check=True))
refused("work", lambda: open("own-file", "w").write("x"))
"""


@mac
def test_the_reader_reaches_nothing_but_its_own_work(tmp_path: Path) -> None:
    secret = tmp_path / "private" / "legallens.db"
    secret.parent.mkdir()
    secret.write_text("client text")
    work = tmp_path / "work"
    work.mkdir()
    with socket.create_server(("127.0.0.1", 0)) as server:
        port = server.getsockname()[1]
        argv = [*sandbox.command(work, tmp_path / "no-models"), "-c", PROBE, str(port), str(secret)]
        done = subprocess.run([*argv, str(tmp_path / "written")], cwd=work, capture_output=True, text=True, timeout=60)
    lines = done.stdout.split("\n")[:-1]
    assert [line.split()[1] for line in lines] == ["refused"] * 7 + ["ALLOWED"], done.stdout + done.stderr
    assert not (tmp_path / "written").exists()


@mac
def test_the_sandboxed_reader_reads_the_same_as_reading_directly(tmp_path: Path) -> None:
    settings = desktop(tmp_path)
    settings.ensure_dirs()
    samples = tmp_path / "samples"
    samples.mkdir()
    for name, kind in (
        ("smith_msa_v3.pdf", "pdf"),
        ("acme_demand_letter_scanned.pdf", "pdf"),
        ("acme_redline_other_side.docx", "docx"),
        ("email_from_acme_counsel.eml", "eml"),
    ):
        write_sample(name, samples)
        work = tmp_path / f"direct-{name}"
        work.mkdir()
        direct = parsing.read_file(samples / name, kind, work, settings, lambda *_: None)
        sandboxed = reader.read(samples / name, kind, tmp_path / f"job-{name}", settings, lambda *_: None)
        assert sandboxed == direct, name
        assert reader.inspect(samples / name, settings) == parsing.inspect_file(samples / name), name


def test_no_sandbox_means_no_reading(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.undo()  # the real command, even off a Mac
    monkeypatch.setattr(sandbox, "SANDBOX", tmp_path / "missing")
    settings = desktop(tmp_path)
    settings.ensure_dirs()
    source = tmp_path / "a.txt"
    source.write_text("hello")

    with pytest.raises(reader.ReaderUnavailable):
        reader.inspect(source, settings)
    assert not list(settings.tmp_dir.iterdir()), "the copy is removed"


@pytest.mark.parametrize(
    ("code", "limit", "value"),
    [
        ("while True: pass", "MAX_SECONDS", 1),
        ("import time; held = bytearray(300 * 1024**2); time.sleep(30)", "MAX_MEMORY_BYTES", 100 * 1024**2),
        ("while True: print('x' * 1000)", "MAX_REPLY_BYTES", 10_000),
    ],
    ids=["time", "memory", "output"],
)
def test_a_reader_that_runs_away_is_ended(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: str, limit: str, value: int
) -> None:
    monkeypatch.setattr(sandbox, limit, value)
    with pytest.raises((sandbox.ReaderLimit, sandbox.ReaderFailed)) as raised:
        sandbox._talk([sys.executable, "-I", "-c", code], {}, tmp_path, lambda *_: None)
    if limit != "MAX_REPLY_BYTES":
        assert isinstance(raised.value, sandbox.ReaderLimit)


def test_the_web_app_reads_in_its_own_process(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sandbox, "run", lambda *_: pytest.fail("the web app started a reader"))
    source = tmp_path / "a.txt"
    source.write_text("hello")
    assert reader.inspect(source, make_settings(tmp_path / "data")).kind == "txt"


def test_the_mac_app_never_parses_in_its_own_process(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*_: object) -> None:
        raise AssertionError("parsed in the app's process")

    monkeypatch.setattr(parsing, "inspect_file", forbidden)
    monkeypatch.setattr(parsing, "read_file", forbidden)
    settings = desktop(tmp_path)
    settings.ensure_dirs()
    write_sample("smith_msa_v3.pdf", tmp_path)

    assert reader.inspect(tmp_path / "smith_msa_v3.pdf", settings).pages == 2
    read = reader.read(tmp_path / "smith_msa_v3.pdf", "pdf", tmp_path / "job", settings, lambda *_: None)
    assert read.converted is not None and read.converted.blocks
