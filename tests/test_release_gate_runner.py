"""Regression checks for the release decision and the two Python suites' isolation."""

import json
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import run_release_gates as gates


def test_release_commands_match_the_project_gate():
    instructions = (Path(__file__).resolve().parents[1] / "AGENTS.md").read_text()
    section = instructions.split("## Gate\n", 1)[1].split("```")[1]
    assert tuple(section.strip().splitlines()) == gates.GATES


def test_capture_flags_and_isolation(tmp_path, monkeypatch):
    monkeypatch.setenv("P145_ARTIFACTS", "1")
    monkeypatch.setenv("V8_BROWSER_OUT", "/shared/evidence")
    monkeypatch.setenv("P153_ARTIFACTS", "evidence")
    env = gates.environment(tmp_path)
    assert env["P145_ARTIFACTS"] == "1"
    assert env["P153_ARTIFACTS"] == "evidence"
    assert env["V8_BROWSER_OUT"] == str(tmp_path / "artifacts/V8_BROWSER_OUT")


@pytest.fixture
def rtk_path(tmp_path, monkeypatch):
    # CI exercises the scheduler with real children, independently of host RTK.
    bindir = tmp_path / "bin"
    bindir.mkdir()
    git = shutil.which("git")
    assert git is not None, "The release runner tests need Git"
    (bindir / "git").symlink_to(Path(git).resolve())
    wrapper = bindir / "rtk"
    wrapper.write_text('#!/bin/sh\nexec "$@"\n')
    wrapper.chmod(0o700)
    monkeypatch.setenv("PATH", str(bindir))


def test_rtk_shim_preserves_real_git_arguments(rtk_path):
    value = subprocess.check_output(
        ["rtk", "git", "-c", "release.probe=value with spaces", "config", "--get", "release.probe"], text=True
    )
    assert value.strip() == "value with spaces"


@pytest.fixture
def schedule(tmp_path, monkeypatch, rtk_path):
    root = tmp_path / "source"
    root.mkdir()
    out = tmp_path / "release"
    monkeypatch.setattr(gates, "git_head", lambda _: "test-revision")

    def prepare(root, inputs, out, revision):
        contexts = [out / "full", out / "clinic"]
        for cwd in contexts:
            (cwd / "static/css").mkdir(parents=True)
        (contexts[0] / "static/css/tailwind.css").touch()
        return contexts

    monkeypatch.setattr(gates, "prepare", prepare)
    monkeypatch.delenv("TEST_DATABASE_URI", raising=False)
    monkeypatch.delenv("PYTEST_DATABASE_URI", raising=False)
    monkeypatch.delenv("PYTEST_ADDOPTS", raising=False)
    script = tmp_path / "probe.py"
    script.write_text(
        "import os, sys, tempfile, time\n"
        "from pathlib import Path\n"
        "n = sys.argv[1]\n"
        "if os.getenv('WAIT_FOR_PEER') and n in ('3', '4'):\n"
        "    Path('overlap').touch()\n"
        "    peer = Path('..', 'clinic' if n == '3' else 'full', 'overlap')\n"
        "    deadline = time.monotonic() + 5\n"
        "    while not peer.exists() and time.monotonic() < deadline: time.sleep(0.01)\n"
        "    assert peer.exists(), 'suites did not run concurrently'\n"
        "Path('gate-' + n).write_text(tempfile.gettempdir())\n"
        "sys.exit(13 if os.getenv('FAIL_GATE') == n else 0)\n"
    )
    monkeypatch.setattr(gates, "GATES", tuple(shlex.join([sys.executable, str(script), str(n)])
                                              for n in range(1, 7)))
    return root, out


def test_suites_overlap_with_independent_paths_and_complete_receipt(schedule, monkeypatch):
    root, out = schedule
    monkeypatch.setenv("WAIT_FOR_PEER", "1")
    assert gates.run(root, root, out, "test-revision")
    rows = json.loads((out / "receipt.json").read_text())
    assert [r["gate"] for r in rows] == [1, 2, 3, 4, 5, 6]
    assert all(r["revision"] == "test-revision" and r["state"] == "passed" and r["exit"] == 0 for r in rows)
    for n, work in ((3, "full"), (4, "clinic")):
        assert (out / work / f"gate-{n}").read_text() == str(out / f"gate-{n}/tmp")
    assert all((out / f"{n}.log").is_file() for n in range(1, 7))


@pytest.mark.parametrize(("fail", "states"), [
    ("1", ["failed", "blocked", "blocked", "blocked", "blocked", "blocked"]),
    ("4", ["passed", "passed", "passed", "failed", "passed", "passed"]),
])
def test_failed_or_missing_gates_block_release(schedule, monkeypatch, fail, states):
    root, out = schedule
    monkeypatch.setenv("FAIL_GATE", fail)
    assert not gates.run(root, root, out, "test-revision")
    rows = json.loads((out / "receipt.json").read_text())
    assert [row["state"] for row in rows] == states
    assert rows[int(fail) - 1]["exit"] == 13


def test_external_database_serializes_suites(schedule, monkeypatch):
    root, out = schedule
    monkeypatch.setenv("PYTEST_DATABASE_URI", "test-database")
    assert gates.run(root, root, out, "test-revision")
    full, clinic = json.loads((out / "receipt.json").read_text())[2:4]
    assert full["finished"] <= clinic["started"]


def test_wrong_revision_refused_before_running(schedule):
    root, out = schedule
    with pytest.raises(ValueError, match="differs from checkout"):
        gates.run(root, root, out, "different-revision")
    assert not out.exists()


def test_filtered_pytest_options_block_all_gates(schedule, monkeypatch):
    root, out = schedule
    monkeypatch.setenv("PYTEST_ADDOPTS", "-k login")
    with pytest.raises(ValueError, match="PYTEST_ADDOPTS"):
        gates.run(root, root, out, "test-revision")
    assert all(r["state"] == "blocked" for r in json.loads((out / "receipt.json").read_text()))
