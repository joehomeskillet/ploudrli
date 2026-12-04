"""GRK-T-03: ASR measurement and thresholds fixed in advance (synthetic data).

Runs the command line runner with complete, missing and invalid data sets and
then tries to change a criterion after a result exists. The numbers say nothing
about real recognition quality.
"""

import copy
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from src.clinic.asr_benchmark import normalize_words, word_errors

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "clinic_asr_benchmark.py"


def _case(number: int, **changes) -> dict:
    reference = f"Fall {number}: Patient nimmt kein Testmittel, 2,5 mg am Abend."
    case = {
        "case_id": f"SYN-{number}",
        "language_group": "Standarddeutsch",
        "duration_seconds": 120,
        "reference_text": reference,
        # One of ten words is missing: the negation.
        "raw_text": reference.replace("kein ", ""),
        "corrected_text": reference,
        "final_text": reference,
        "raw_critical_errors": ["negation"],
        "corrected_critical_errors": [],
        "final_critical_errors": [],
        "active_correction_seconds": 60,
        "baseline_active_seconds": 100,
        "queue_seconds": 5 * number,
        "asr_seconds": 10 * number,
        "interruption_seconds": 0,
    }
    case.update(changes)
    return case


def _corpus(*cases) -> dict:
    return {"cases": list(cases) or [_case(1), _case(2)]}


def _ago(**delta) -> str:
    return (datetime.now(timezone.utc) - timedelta(**delta)).isoformat()


def _thresholds(**changes) -> dict:
    thresholds = {
        "version": 1,
        "approved_by": "Synthetische Prüfperson",
        "approved_at": _ago(days=1),
        "required_language_groups": ["Standarddeutsch"],
        "raw_wer_max_by_group": {"Standarddeutsch": 0.2},
        "raw_critical_errors_max": 5,
        "final_critical_errors_max": 0,
        "correction_seconds_per_audio_minute_max": 40,
    }
    thresholds.update(changes)
    return thresholds


def _run(folder: Path, corpus, thresholds, ledger: str = "ledger"):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "corpus.json").write_text(json.dumps(corpus), encoding="utf-8")
    (folder / "thresholds.json").write_text(json.dumps(thresholds), encoding="utf-8")
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--corpus",
            str(folder / "corpus.json"),
            "--thresholds",
            str(folder / "thresholds.json"),
            "--ledger",
            str(folder / ledger),
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )


def _results(folder: Path) -> list[dict]:
    return [
        json.loads(path.read_text(encoding="utf-8"))
        for path in sorted((folder / "ledger").glob("result-*.json"))
    ]


def test_complete_data_set_reports_separate_metrics(tmp_path):
    done = _run(tmp_path, _corpus(), _thresholds())

    assert done.returncode == 0, done.stdout + done.stderr
    [result] = _results(tmp_path)
    metrics = result["metrics"]
    assert result["status"] == "bestanden"
    assert metrics["wer_raw[Standarddeutsch]"]["value"] == pytest.approx(0.1)
    assert metrics["wer_corrected"]["value"] == 0
    assert metrics["wer_final"]["value"] == 0
    assert metrics["critical_errors_raw"]["value"] == 2
    assert metrics["critical_errors_raw"]["by_category"]["negation"] == 2
    assert metrics["critical_errors_final"]["value"] == 0
    assert metrics["correction_seconds_per_audio_minute"]["value"] == 30
    assert metrics["baseline_seconds_per_audio_minute"]["value"] == 50
    assert metrics["queue_seconds"]["value"] == {"median": 7.5, "p95": 10}
    assert metrics["asr_seconds"]["value"] == {"median": 15, "p95": 20}
    assert result["thresholds"]["version"] == 1
    assert len(result["thresholds_sha256"]) == 64
    assert result["created_at"]
    # The stored result carries numbers and hashes, no dictated text.
    assert "Testmittel" not in json.dumps(result, ensure_ascii=False)


@pytest.mark.parametrize(
    ("field", "value", "metric"),
    [
        ("raw_text", None, "wer_raw[Standarddeutsch]"),
        ("raw_text", "   ", "wer_raw[Standarddeutsch]"),
        ("reference_text", 7, "wer_raw[Standarddeutsch]"),
        ("language_group", None, "wer_raw"),
        ("final_text", None, "wer_final"),
        ("final_critical_errors", None, "critical_errors_final"),
        ("raw_critical_errors", ["unbekannt"], "critical_errors_raw"),
        ("active_correction_seconds", None, "correction_seconds_per_audio_minute"),
        ("active_correction_seconds", -1, "correction_seconds_per_audio_minute"),
        ("active_correction_seconds", "60", "correction_seconds_per_audio_minute"),
        ("duration_seconds", 0, "correction_seconds_per_audio_minute"),
        ("baseline_active_seconds", None, "baseline_seconds_per_audio_minute"),
        ("asr_seconds", float("nan"), "asr_seconds"),
        ("queue_seconds", True, "queue_seconds"),
    ],
)
def test_missing_or_invalid_value_is_neither_zero_nor_pass(tmp_path, field, value, metric):
    done = _run(tmp_path, _corpus(_case(1), _case(2, **{field: value})), _thresholds())

    assert done.returncode == 4, done.stdout + done.stderr
    [result] = _results(tmp_path)
    assert result["status"] == "unvollstaendig"
    assert result["metrics"][metric]["status"] == "unvollstaendig"
    assert result["metrics"][metric]["value"] is None
    assert any("SYN-2" in reason for reason in result["metrics"][metric]["reasons"])


@pytest.mark.parametrize(
    "corpus",
    [{"cases": []}, {"cases": ["kaputt"]}, {"cases": [_case(1), _case(1)]}],
)
def test_empty_broken_or_duplicate_cases_do_not_pass(tmp_path, corpus):
    done = _run(tmp_path, corpus, _thresholds())

    assert done.returncode == 4, done.stdout + done.stderr
    assert _results(tmp_path)[0]["metrics"]["wer_final"]["value"] is None


def test_open_real_limits_and_missing_approval_do_not_pass(tmp_path):
    open_values = _thresholds(
        approved_by=None,
        approved_at=None,
        required_language_groups=None,
        raw_wer_max_by_group=None,
        raw_critical_errors_max=None,
        correction_seconds_per_audio_minute_max=None,
    )
    done = _run(tmp_path / "offen", _corpus(), open_values)
    unapproved = _run(tmp_path / "ohne", _corpus(), _thresholds(approved_by=None))

    assert done.returncode == 4, done.stdout + done.stderr
    assert unapproved.returncode == 4, unapproved.stdout + unapproved.stderr
    states = [m["status"] for m in _results(tmp_path / "ohne")[0]["metrics"].values()]
    assert "bestanden" not in states


def test_bad_group_or_known_critical_error_fails_despite_other_gaps(tmp_path):
    thresholds = _thresholds(
        required_language_groups=["Standarddeutsch", "Schweizer Aussprache"],
        raw_wer_max_by_group={"Standarddeutsch": 0.2, "Schweizer Aussprache": 0.2},
    )
    weak = _case(3, language_group="Schweizer Aussprache", raw_text="falsch")
    good = [_case(1), _case(2)]
    done = _run(tmp_path / "gruppe", _corpus(*good, weak), thresholds)
    critical = _run(
        tmp_path / "kritisch",
        _corpus(_case(1, final_critical_errors=["dosis"]), _case(2, final_critical_errors=None)),
        _thresholds(),
    )
    absent = _run(tmp_path / "fehlt", _corpus(*good), thresholds)

    assert done.returncode == 1, done.stdout + done.stderr
    assert critical.returncode == 1, critical.stdout + critical.stderr
    assert absent.returncode == 4, absent.stdout + absent.stderr
    missing = _results(tmp_path / "fehlt")[0]["metrics"]["wer_raw[Schweizer Aussprache]"]
    assert missing["value"] is None


def test_threshold_change_after_a_result_is_refused_and_needs_new_approval(tmp_path):
    strict = _thresholds(correction_seconds_per_audio_minute_max=20)
    first = _run(tmp_path, _corpus(), strict)
    assert first.returncode == 1, first.stdout + first.stderr
    original = (tmp_path / "ledger" / "result-0001.json").read_bytes()

    relaxed = {**strict, "correction_seconds_per_audio_minute_max": 90}
    attempts = {
        "thresholds_changed": relaxed,
        # New version number, but still carrying the old approval.
        "approval_required": {**relaxed, "version": 2},
    }
    for code, thresholds in attempts.items():
        refused = _run(tmp_path, _corpus(), thresholds)
        assert refused.returncode == 3, refused.stdout + refused.stderr
        assert code in refused.stderr
    assert len(_results(tmp_path)) == 1

    approved = {**relaxed, "version": 2, "approved_at": datetime.now(timezone.utc).isoformat()}
    again = _run(tmp_path, _corpus(), approved)
    assert again.returncode == 4, again.stdout + again.stderr
    assert "nicht vorab festgelegt" in again.stdout

    # Renaming the cases does not turn them into new evidence.
    renamed = copy.deepcopy(_corpus())
    for case in renamed["cases"]:
        case["case_id"] += "-neu"
    assert _run(tmp_path, renamed, approved).returncode == 4

    fresh = _run(tmp_path, _corpus(_case(11), _case(12)), approved)
    assert fresh.returncode == 0, fresh.stdout + fresh.stderr

    outdated = _run(tmp_path, _corpus(), strict)
    assert outdated.returncode == 3
    assert "thresholds_outdated" in outdated.stderr

    results = _results(tmp_path)
    assert [r["thresholds"]["version"] for r in results] == [1, 2, 2, 2]
    assert results[0]["thresholds_sha256"] != results[1]["thresholds_sha256"]
    assert results[1]["previous_entry_sha256"] == results[0]["entry_sha256"]
    assert (tmp_path / "ledger" / "result-0001.json").read_bytes() == original


def test_edited_ledger_and_unreadable_input_are_refused(tmp_path):
    assert _run(tmp_path, _corpus(), _thresholds()).returncode == 0
    stored = tmp_path / "ledger" / "result-0001.json"
    entry = json.loads(stored.read_text(encoding="utf-8"))
    entry["thresholds"]["final_critical_errors_max"] = 9
    stored.write_text(json.dumps(entry), encoding="utf-8")

    edited = _run(tmp_path, _corpus(), _thresholds())
    assert edited.returncode == 3
    assert "ledger_damaged" in edited.stderr

    unversioned = _run(tmp_path / "ohne", _corpus(), _thresholds(version=None))
    assert unversioned.returncode == 2


def test_normalization_keeps_numbers_units_and_negations():
    assert normalize_words("Kein  Fieber – 2,5 mg/ml, -3 %!") == [
        "kein",
        "fieber",
        "2,5",
        "mg/ml",
        "-3",
        "%",
    ]
    assert word_errors(["a", "b", "c"], ["a", "x", "c", "d"]) == 2
