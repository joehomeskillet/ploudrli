"""Tests for scripts/db_restore_probe.py.

Unit tests cover expect parsing and count comparison without Docker.
One integration test restores a synthetic mini dump into a throwaway
postgres:16.15-alpine container (skipped when Docker is unavailable).
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts import db_restore_probe as probe


ROOT = Path(__file__).resolve().parents[1]


def _docker_ready() -> bool:
    if shutil.which("docker") is None:
        return False
    r = subprocess.run(
        ["docker", "info"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=30,
        check=False,
    )
    return r.returncode == 0


def test_load_expect_accepts_central_tables(tmp_path: Path) -> None:
    path = tmp_path / "expect.json"
    path.write_text(
        json.dumps({"tables": {"user": 2, "recording": 3, "clinic_dictation": 1}}),
        encoding="utf-8",
    )
    assert probe.load_expect(path) == {
        "user": 2,
        "recording": 3,
        "clinic_dictation": 1,
    }


def test_load_expect_rejects_unsafe_table_name(tmp_path: Path) -> None:
    path = tmp_path / "expect.json"
    path.write_text(json.dumps({"tables": {"user;drop": 1}}), encoding="utf-8")
    with pytest.raises(probe.ProbeError, match="unsafe"):
        probe.load_expect(path)


def test_load_expect_rejects_negative_count(tmp_path: Path) -> None:
    path = tmp_path / "expect.json"
    path.write_text(json.dumps({"tables": {"user": -1}}), encoding="utf-8")
    with pytest.raises(probe.ProbeError, match="non-negative"):
        probe.load_expect(path)


def test_compare_counts_reports_mismatches() -> None:
    mismatches = probe.compare_counts(
        {"user": 2, "recording": 3},
        {"user": 2, "recording": 9},
    )
    assert mismatches == [{"table": "recording", "expected": 3, "actual": 9}]


def test_dump_fingerprint_detects_plain_sql(tmp_path: Path) -> None:
    dump = tmp_path / "mini.sql"
    probe.write_synthetic_plain_dump(dump, {"user": 1})
    meta = probe.dump_fingerprint(dump)
    assert meta["format"] == "plain"
    assert meta["bytes"] > 0
    assert len(meta["sha256"]) == 64


def test_build_report_ok_without_secrets() -> None:
    report = probe.build_report(
        dump_meta={"path": "/tmp/x.dump", "bytes": 10, "sha256": "a" * 64, "format": "plain"},
        image=probe.DEFAULT_IMAGE,
        container="db-restore-probe-test",
        network="db-restore-probe-net-test",
        expected={"user": 1},
        actual={"user": 1},
        error=None,
    )
    assert report["ok"] is True
    blob = json.dumps(report)
    assert "password" not in blob.lower()
    assert "POSTGRES" not in blob


def test_missing_dump_fails_before_docker(tmp_path: Path) -> None:
    expect = tmp_path / "expect.json"
    expect.write_text(json.dumps({"tables": {"user": 1}}), encoding="utf-8")
    args = probe.parse_args(
        ["--dump", str(tmp_path / "missing.dump"), "--expect", str(expect)]
    )
    with pytest.raises(probe.ProbeError, match="missing"):
        probe.run_probe(args)


@pytest.mark.skipif(not _docker_ready(), reason="docker daemon not available")
def test_synthetic_mini_dump_restore_probe(tmp_path: Path) -> None:
    """End-to-end: restore a synthetic plain dump and match row counts."""
    counts = {"user": 2, "recording": 3, "clinic_dictation": 1}
    dump = tmp_path / "mini.sql"
    expect = tmp_path / "expect.json"
    out = tmp_path / "report.json"
    probe.write_synthetic_plain_dump(dump, counts)
    expect.write_text(json.dumps({"tables": counts}), encoding="utf-8")

    args = probe.parse_args(
        [
            "--dump", str(dump),
            "--expect", str(expect),
            "--out", str(out),
            "--image", probe.DEFAULT_IMAGE,
            "--timeout", "120",
        ]
    )
    report = probe.run_probe(args)
    assert report["error"] is None, report
    assert report["ok"] is True
    assert report["tables"]["user"]["actual"] == 2
    assert report["tables"]["recording"]["actual"] == 3
    assert report["tables"]["clinic_dictation"]["actual"] == 1
    assert out.is_file()
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["ok"] is True
    assert "password" not in out.read_text(encoding="utf-8").lower()


@pytest.mark.skipif(not _docker_ready(), reason="docker daemon not available")
def test_synthetic_mini_dump_mismatch_fails(tmp_path: Path) -> None:
    dump = tmp_path / "mini.sql"
    expect = tmp_path / "expect.json"
    probe.write_synthetic_plain_dump(dump, {"user": 1})
    expect.write_text(json.dumps({"tables": {"user": 99}}), encoding="utf-8")
    args = probe.parse_args(["--dump", str(dump), "--expect", str(expect), "--timeout", "120"])
    report = probe.run_probe(args)
    assert report["ok"] is False
    assert report["mismatches"] == [{"table": "user", "expected": 99, "actual": 1}]


def test_cli_main_writes_report(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """CLI exit path without Docker: missing dump -> exit 1 and JSON error."""
    expect = tmp_path / "expect.json"
    expect.write_text(json.dumps({"tables": {"user": 1}}), encoding="utf-8")
    out = tmp_path / "out.json"
    code = probe.main(
        ["--dump", str(tmp_path / "nope.dump"), "--expect", str(expect), "--out", str(out)]
    )
    assert code == 1
    body = json.loads(out.read_text(encoding="utf-8"))
    assert body["ok"] is False
    assert "missing" in body["error"]
