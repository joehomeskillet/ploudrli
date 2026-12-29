"""scripts/clinic_acceptance_evidence.py on a throwaway repository with a copy of the spec package."""

import json
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "scripts" / "clinic_acceptance_evidence.py"
# IDs without an open web parity gap.
IDS = ("T-001", "T-002", "T-003")

# The real refresh script lives on the build host only; this stand-in follows the validator's manifest rules.
REFRESH = """
import hashlib, json, sys
from pathlib import Path
root = Path(sys.argv[1]) / "clinic-spec"
path = root / "evidence" / "build-manifest.json"
manifest = json.loads(path.read_text(encoding="utf-8"))
names = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
manifest["files"] = [{"path": n, "bytes": (root / n).stat().st_size,
                      "sha256": hashlib.sha256((root / n).read_bytes()).hexdigest()}
                     for n in names if n not in manifest["excluded"]]
path.write_text(json.dumps(manifest), encoding="utf-8")
"""

NODES = """
def test_green():
    pass

def test_red():
    assert False, "synthetic failure"
"""


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def assert_catalog_acceptance_evidence(spec: Path, row: dict) -> None:
    test_id, status = row["id"], row["status"]
    assert status in ("not_run", "passed"), test_id
    links = row["evidence"]
    if status == "not_run" and links in ([], None):
        return

    # The tool puts the evidence for the current status after any earlier runs.
    assert isinstance(links, list) and links, test_id
    path = (spec / links[-1]).resolve()
    evidence_dir = spec.resolve() / "evidence" / "acceptance"
    assert path.is_relative_to(evidence_dir) and path.is_file(), (test_id, path)
    evidence = _read(path)
    assert evidence["test_id"] == test_id
    assert evidence["status"] == status, test_id
    if status == "passed":
        cases = evidence["observations"]["testcases"]
        assert cases and all(case["outcome"] == "passed" for case in cases), test_id


@pytest.fixture
def repo(tmp_path):
    repo = tmp_path / "repo"
    spec = repo / "clinic-spec"
    shutil.copytree(ROOT / "clinic-spec", spec, ignore=shutil.ignore_patterns("__pycache__"))
    acceptance = _read(spec / "tests" / "acceptance.json")
    for test in acceptance["tests"]:
        if test["id"] in IDS:
            test["status"], test["evidence"] = "not_run", []
    (spec / "tests" / "acceptance.json").write_text(
        json.dumps(acceptance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (repo / "test_synthetic.py").write_text(NODES, encoding="utf-8")
    (repo / "venv" / "bin").mkdir(parents=True)
    wrapper = repo / "venv" / "bin" / "python"
    wrapper.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n', encoding="utf-8")
    wrapper.chmod(0o755)
    (repo / ".gitignore").write_text("venv/\n__pycache__/\n", encoding="utf-8")
    (tmp_path / "refresh.py").write_text(REFRESH, encoding="utf-8")
    for args in (["init", "-q"], ["add", "-A"],
                 ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                  "-c", "core.hooksPath=/dev/null", "commit", "-qm", "synthetic"]):
        subprocess.run(["git", *args], cwd=repo, check=True)
    return repo


def _manifest(tmp_path, *rows):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps([
        {"id": test_id, "nodes": [f"test_synthetic.py::{node}" for node in nodes], "lab_gap": gap, "result": "passed"}
        for test_id, nodes, gap in rows]), encoding="utf-8")
    return path


def _tool(repo, manifest, *extra):
    return subprocess.run(
        [sys.executable, str(TOOL), str(manifest), "--repo", str(repo),
         "--refresh-script", str(manifest.parent / "refresh.py"), *extra],
        capture_output=True, text=True, timeout=240)


def test_statuses_evidence_and_only_listed_fields_change(repo, tmp_path):
    real = (ROOT / "clinic-spec" / "tests" / "acceptance.json").read_bytes()
    acceptance_path = repo / "clinic-spec" / "tests" / "acceptance.json"
    evidence_dir = repo / "clinic-spec" / "evidence" / "acceptance"

    def evidence_snapshot():
        if not evidence_dir.exists():
            return None
        return {
            path.relative_to(evidence_dir): path.read_bytes() if path.is_file() else None
            for path in evidence_dir.rglob("*")
        }

    acceptance_before = acceptance_path.read_bytes()
    before = json.loads(acceptance_before)
    evidence_before = evidence_snapshot()
    manifest = _manifest(tmp_path,
                         ("T-001", ["test_green"], None),
                         ("T-002", ["test_green", "test_red"], None),
                         ("T-003", ["test_green"], "Kein Philips-Gerät."))

    dry = _tool(repo, manifest, "--dry-run")
    assert dry.returncode == 0, dry.stderr
    assert "T-001: status not_run -> passed" in dry.stdout
    assert acceptance_path.read_bytes() == acceptance_before
    assert evidence_snapshot() == evidence_before

    done = _tool(repo, manifest)
    assert done.returncode == 0, done.stdout + done.stderr
    after = _read(acceptance_path)
    rows = {t["id"]: t for t in after["tests"]}
    assert [rows[i]["status"] for i in IDS] == ["passed", "failed", "not_run"]
    for old, new in zip(before["tests"], after["tests"], strict=True):
        changed = {key for key in old.keys() | new.keys() if old.get(key) != new.get(key)}
        assert changed <= ({"status", "evidence"} if old["id"] in IDS else set())

    evidence = {i: _read(repo / "clinic-spec" / rows[i]["evidence"][-1]) for i in IDS}
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
    assert all(e["git_commit"] == head and e["status"] == rows[i]["status"] for i, e in evidence.items())
    assert evidence["T-001"]["exit_code"] == 0 and list(evidence["T-001"]["fixture_sha256"]) == ["test_synthetic.py"]
    assert evidence["T-002"]["exit_code"] == 1 and "test_red" in evidence["T-002"]["actual"]
    assert evidence["T-003"]["actual"] == "Softwareteil bestanden, Laborlücke: Kein Philips-Gerät."
    assert (ROOT / "clinic-spec" / "tests" / "acceptance.json").read_bytes() == real


@pytest.mark.parametrize("outcome, output", [("xfail", "1 xfailed"), ("passed", "1 passed, 1 xpassed in 0.1s")])
def test_expected_failure_is_never_passed(outcome, output):
    judge = runpy.run_path(str(TOOL))["judge"]
    status, reason = judge([{"test": "t", "outcome": outcome, "message": "synthetic"}], 0, output, None, [])
    assert status == "not_run" and "Nicht belegt" in reason


def test_open_parity_gap_never_passes_and_unknown_node_is_not_run(repo, tmp_path):
    tool = runpy.run_path(str(TOOL))
    spec = repo / "clinic-spec"
    tests = {t["id"]: t for t in _read(spec / "tests" / "acceptance.json")["tests"]}
    covered, gaps = next(iter(tool["open_gap_tests"](spec, tests).items()))

    done = _tool(repo, _manifest(tmp_path, (covered, ["test_green"], None), ("T-001", ["test_missing"], None)))
    assert done.returncode == 0, done.stdout + done.stderr
    rows = {t["id"]: t for t in _read(spec / "tests" / "acceptance.json")["tests"]}
    assert rows[covered]["status"] == "not_run" and rows["T-001"]["status"] == "not_run"
    assert gaps[0] in _read(spec / rows[covered]["evidence"][-1])["actual"]


def test_bad_input_and_dirty_tree_write_nothing(repo, tmp_path):
    acceptance_path = repo / "clinic-spec" / "tests" / "acceptance.json"
    before = acceptance_path.read_bytes()
    assert _tool(repo, _manifest(tmp_path, ("T-001", [], None))).returncode == 2
    assert _tool(repo, _manifest(tmp_path, ("T-999", ["test_green"], None))).returncode == 2
    (repo / "test_synthetic.py").write_text(NODES + "\n# uncommitted\n", encoding="utf-8")
    dirty = _tool(repo, _manifest(tmp_path, ("T-001", ["test_green"], None)))
    assert dirty.returncode == 2 and "not clean" in dirty.stderr
    assert acceptance_path.read_bytes() == before


ORIGINAL_ID = "BT-ADM-001"


def test_resolve_lab_gap_forces_referenzlabor_for_original_bt():
    tool = runpy.run_path(str(TOOL))
    original = {"id": ORIGINAL_ID, "original_oracle_not_replaced": True}
    baseline = {"id": "T-001"}
    assert tool["resolve_lab_gap"](original, {"lab_gap": None}, False) == "Referenzlabor"
    assert tool["resolve_lab_gap"](original, {"lab_gap": "Pedal fehlt."}, False) == "Pedal fehlt."
    assert tool["resolve_lab_gap"](original, {"lab_gap": None}, True) is None
    assert tool["resolve_lab_gap"](baseline, {"lab_gap": None}, False) is None


def test_original_bt_stays_not_run_without_reference_lab(repo, tmp_path):
    done = _tool(repo, _manifest(tmp_path, (ORIGINAL_ID, ["test_green"], None)))
    assert done.returncode == 0, done.stdout + done.stderr
    rows = {t["id"]: t for t in _read(repo / "clinic-spec" / "tests" / "acceptance.json")["tests"]}
    assert rows[ORIGINAL_ID]["status"] == "not_run"
    evidence = _read(repo / "clinic-spec" / rows[ORIGINAL_ID]["evidence"][-1])
    assert evidence["status"] == "not_run"
    assert evidence["lab_gap"] == "Referenzlabor"
    assert "Referenzlabor" in evidence["actual"]
    assert evidence.get("reference_lab_run") is not True


def test_original_bt_passes_only_with_reference_lab_protocol(repo, tmp_path):
    protocol = repo / "lab-protocol-synthetic.md"
    protocol.write_text("# Synthetic Referenzlabor\n", encoding="utf-8")
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
         "add", "lab-protocol-synthetic.md"],
        cwd=repo, check=True)
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
         "commit", "-qm", "protocol"],
        cwd=repo, check=True)

    missing = _tool(repo, _manifest(tmp_path, (ORIGINAL_ID, ["test_green"], None)),
                    "--reference-lab-run", str(tmp_path / "missing-protocol.md"))
    assert missing.returncode == 2
    assert "Reference-lab protocol file not found" in missing.stderr

    done = _tool(repo, _manifest(tmp_path, (ORIGINAL_ID, ["test_green"], None)),
                 "--reference-lab-run", str(protocol))
    assert done.returncode == 0, done.stdout + done.stderr
    rows = {t["id"]: t for t in _read(repo / "clinic-spec" / "tests" / "acceptance.json")["tests"]}
    assert rows[ORIGINAL_ID]["status"] == "passed"
    evidence = _read(repo / "clinic-spec" / rows[ORIGINAL_ID]["evidence"][-1])
    assert evidence["status"] == "passed"
    assert evidence["reference_lab_run"] is True
    assert evidence["reference_lab_protocol"] == "lab-protocol-synthetic.md"
    assert evidence["reference_lab_protocol_sha256"]
    assert evidence["lab_gap"] is None
