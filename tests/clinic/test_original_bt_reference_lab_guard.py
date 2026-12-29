"""Original-BT may become passed only with reference-lab evidence."""

from __future__ import annotations

import json
import runpy
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "clinic-spec"
VALIDATOR = SPEC / "scripts" / "Verify-SuedhangPackage.py"
ORIGINAL_ID = "BT-ADM-001"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


@pytest.fixture
def validate():
    return runpy.run_path(str(VALIDATOR))["validate"]


@pytest.fixture
def package(tmp_path):
    target = tmp_path / "clinic-spec"
    shutil.copytree(SPEC, target, ignore=shutil.ignore_patterns("__pycache__"))
    return target


def _set_original_passed(package: Path, *, evidence_payload: dict | None):
    acceptance_path = package / "tests" / "acceptance.json"
    acceptance = _load(acceptance_path)
    test = next(row for row in acceptance["tests"] if row["id"] == ORIGINAL_ID)
    relative = f"evidence/acceptance/{ORIGINAL_ID}-synthetic.json"
    if evidence_payload is None:
        test["status"] = "passed"
        test["evidence"] = []
    else:
        evidence_path = package / relative
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        evidence_path.write_text(json.dumps(evidence_payload, ensure_ascii=False), encoding="utf-8")
        test["status"] = "passed"
        test["evidence"] = [relative]
    acceptance_path.write_text(json.dumps(acceptance, ensure_ascii=False), encoding="utf-8")
    return test


def test_current_package_has_no_passed_original_bt(validate):
    result = validate(SPEC, verify_integrity=False)
    assert result["status"] == "passed", result["errors"]
    acceptance = _load(SPEC / "tests" / "acceptance.json")
    passed_originals = [
        row["id"]
        for row in acceptance["tests"]
        if row.get("original_oracle_not_replaced") is True and row.get("status") == "passed"
    ]
    assert passed_originals == []


def test_validator_rejects_original_bt_passed_without_reference_lab(package, validate):
    _set_original_passed(
        package,
        evidence_payload={
            "test_id": ORIGINAL_ID,
            "status": "passed",
            "lab_gap": None,
            "reference_or_target": "local running target (pytest)",
        },
    )
    result = validate(package, verify_integrity=False)
    assert result["status"] == "failed"
    assert f"Original BT passed only with reference-lab evidence {ORIGINAL_ID}" in result["errors"]


def test_validator_rejects_original_bt_passed_without_evidence_links(package, validate):
    _set_original_passed(package, evidence_payload=None)
    result = validate(package, verify_integrity=False)
    assert result["status"] == "failed"
    assert f"Evidence for passed test {ORIGINAL_ID}" in result["errors"]


def test_validator_accepts_original_bt_with_reference_lab_evidence(package, validate):
    _set_original_passed(
        package,
        evidence_payload={
            "test_id": ORIGINAL_ID,
            "status": "passed",
            "lab_gap": None,
            "reference_lab_run": True,
            "reference_lab_protocol": "lab/synthetic-protocol.md",
            "reference_lab_protocol_sha256": "a" * 64,
            "reference_or_target": "reference lab dual-run",
        },
    )
    result = validate(package, verify_integrity=False)
    assert result["status"] == "passed", result["errors"]
