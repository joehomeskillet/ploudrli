"""Local ASR quality runner: word error rate, critical errors, correction time.

Plan: clinic-spec/supplements/grok-review/docs/11_ASR_Qualitaetsplan.md
(GRK-C03). Standard library only, no network, no database. The report holds
ids, hashes and numbers, never transcript text.

Two rules carry the whole module:

* A missing or invalid value is never counted as 0 and never passes. The
  metric stays without a value, is "unvollstaendig" and names the reason.
* Limits are fixed before the evaluation. Every run is stored in the ledger
  directory with the hash of its thresholds file and a timestamp. A changed
  thresholds file needs a higher version and, once a result exists, a new
  approval. Cases already evaluated under other thresholds can no longer pass.

The ledger entries are hash-chained, so an edited or removed middle entry is
detected. Removing the newest entries or the whole directory is not: the
operator has to protect and back up the ledger.

Command exit codes: 0 passed, 1 failed, 2 unreadable input or arguments,
3 refused (thresholds or ledger), 4 incomplete, 5 result could not be stored.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import statistics
import sys
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

NORMALIZATION_VERSION = "wer-norm-1"

PASSED = "bestanden"
FAILED = "nicht_bestanden"
INCOMPLETE = "unvollstaendig"
RECORDED = "erfasst"

EXIT_CODES = {PASSED: 0, FAILED: 1, INCOMPLETE: 4}

STAGES = ("raw", "corrected", "final")
CRITICAL_CATEGORIES = (
    "substanz",
    "dosis",
    "einheit",
    "verabreichung",
    "negation",
    "zahl_zeit",
    "auslassung",
    "hinzufuegung",
)
TIMINGS = ("queue_seconds", "asr_seconds", "interruption_seconds")

_PUNCTUATION = ".,;:!?\"'«»()[]{}„“”‚‘’…"
_DASHES = {"-", "–", "—"}


class BenchmarkError(Exception):
    def __init__(self, code: str, message: str, status: int):
        super().__init__(message)
        self.code = code
        self.status = status


def normalize_words(text: str) -> list[str]:
    """Words without case and surrounding punctuation.

    Signs inside or in front of numbers and units stay (2,5 / -3 / mg/ml / %).
    """
    words = []
    for token in unicodedata.normalize("NFC", text).casefold().split():
        token = token.strip(_PUNCTUATION)
        if token and token not in _DASHES:
            words.append(token)
    return words


def word_errors(reference: list[str], hypothesis: list[str]) -> int:
    """Substitutions + deletions + insertions (word edit distance)."""
    previous = list(range(len(hypothesis) + 1))
    for row, expected in enumerate(reference, 1):
        current = [row]
        for column, actual in enumerate(hypothesis, 1):
            current.append(
                min(
                    previous[column] + 1,
                    current[column - 1] + 1,
                    previous[column - 1] + (expected != actual),
                )
            )
        previous = current
    return previous[-1]


def _number(value, *, positive: bool = False) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        return None
    return number


def _text(value) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def _words(value) -> list[str] | None:
    if not isinstance(value, str):
        return None
    return normalize_words(value) or None


def _categories(value) -> list[str] | None:
    # An empty list means "assessed, nothing found"; null means "not assessed".
    if not isinstance(value, list):
        return None
    if not all(isinstance(item, str) and item in CRITICAL_CATEGORIES for item in value):
        return None
    return value


def _problem(case: dict, field: str) -> str:
    return "fehlt" if case.get(field) is None else "ist fehlerhaft"


def _read_cases(corpus: dict) -> list[tuple[str, dict]]:
    rows = corpus.get("cases")
    if not isinstance(rows, list):
        raise BenchmarkError("corpus_invalid", "Der Testsatz enthält keine Liste «cases».", 2)
    cases, seen = [], set()
    for index, row in enumerate(rows, 1):
        row = row if isinstance(row, dict) else {}
        case_id = _text(row.get("case_id"))
        if case_id is None:
            case_id, row = f"Eintrag {index}", {}
        if case_id in seen:
            case_id, row = f"{case_id} (doppelt, Eintrag {index})", {}
        seen.add(case_id)
        cases.append((case_id, row))
    return cases


def _metric(value, status: str, reasons: list[str], **extra) -> dict:
    return {"value": value, "status": status, "reasons": reasons, **extra}


def _judge(value: float | None, limit, reasons: list[str], **extra) -> dict:
    """Compare against an upper limit; without value or limit there is no pass."""
    limit_value = _number(limit)
    if limit_value is None:
        reasons = reasons + ["Grenzwert ist offen oder fehlerhaft"]
    if value is not None and limit_value is not None and value > limit_value:
        status = FAILED
    elif reasons or value is None:
        status = INCOMPLETE
    else:
        status = PASSED
    return _metric(value, status, reasons, limit=limit_value, **extra)


def _informational(value, reasons: list[str], **extra) -> dict:
    return _metric(value, INCOMPLETE if reasons or value is None else RECORDED, reasons, **extra)


def _wer(cases, stage: str) -> tuple[float | None, list[str], int]:
    errors = words = usable = 0
    reasons = []
    for case_id, case in cases:
        reference = _words(case.get("reference_text"))
        hypothesis = _words(case.get(f"{stage}_text"))
        if reference is None:
            reasons.append(f"{case_id}: reference_text {_problem(case, 'reference_text')}")
        if hypothesis is None:
            reasons.append(f"{case_id}: {stage}_text {_problem(case, f'{stage}_text')}")
        if reference is not None and hypothesis is not None:
            errors += word_errors(reference, hypothesis)
            words += len(reference)
            usable += 1
    if not cases:
        reasons.append("keine Fälle vorhanden")
    value = None if reasons else errors / words
    return value, reasons, usable


def _critical(cases, stage: str) -> tuple[dict, int, list[str], int]:
    field = f"{stage}_critical_errors"
    by_category = {name: 0 for name in CRITICAL_CATEGORIES}
    affected = usable = 0
    reasons = []
    for case_id, case in cases:
        found = _categories(case.get(field))
        if found is None:
            reasons.append(f"{case_id}: {field} {_problem(case, field)}")
            continue
        usable += 1
        affected += bool(found)
        for name in found:
            by_category[name] += 1
    if not cases:
        reasons.append("keine Fälle vorhanden")
    return by_category, affected, reasons, usable


def _per_audio_minute(cases, field: str) -> tuple[float | None, list[str], int]:
    seconds = minutes = 0.0
    usable = 0
    reasons = []
    for case_id, case in cases:
        active = _number(case.get(field), positive=field == "baseline_active_seconds")
        duration = _number(case.get("duration_seconds"), positive=True)
        if active is None:
            reasons.append(f"{case_id}: {field} {_problem(case, field)}")
        if duration is None:
            reasons.append(f"{case_id}: duration_seconds {_problem(case, 'duration_seconds')}")
        if active is not None and duration is not None:
            seconds += active
            minutes += duration / 60
            usable += 1
    if not cases:
        reasons.append("keine Fälle vorhanden")
    return (None if reasons else seconds / minutes), reasons, usable


def _timing(cases, field: str) -> dict:
    values, reasons = [], []
    for case_id, case in cases:
        value = _number(case.get(field))
        if value is None:
            reasons.append(f"{case_id}: {field} {_problem(case, field)}")
        else:
            values.append(value)
    if not cases:
        reasons.append("keine Fälle vorhanden")
    value = None
    if not reasons:
        ordered = sorted(values)
        # Nearest-rank P95: always a measured value.
        value = {
            "median": statistics.median(ordered),
            "p95": ordered[math.ceil(0.95 * len(ordered)) - 1],
        }
    return _informational(value, reasons, available_cases=len(values), total_cases=len(cases))


def evaluate(corpus: dict, thresholds: dict) -> dict:
    """All metrics, each with its own value, status and reasons."""
    cases = _read_cases(corpus)
    total = len(cases)
    metrics = {}

    groups: dict[str, list] = {}
    ungrouped = []
    for case_id, case in cases:
        group = _text(case.get("language_group"))
        if group is None:
            ungrouped.append(f"{case_id}: language_group {_problem(case, 'language_group')}")
        else:
            groups.setdefault(group, []).append((case_id, case))
    required = thresholds.get("required_language_groups")
    if not (isinstance(required, list) and required and all(_text(g) for g in required)):
        required = []
    limits = thresholds.get("raw_wer_max_by_group")
    limits = limits if isinstance(limits, dict) else {}

    value, reasons, usable = _wer(cases, "raw")
    reasons += ungrouped
    metric = _informational(
        None if reasons else value, reasons, available_cases=usable, total_cases=total
    )
    if not required:
        metric["status"] = INCOMPLETE
        metric["reasons"] = reasons + ["benötigte Sprachgruppen sind noch nicht festgelegt"]
    metrics["wer_raw"] = metric
    # No good overall number may hide a bad group: the limits apply per group.
    for group in sorted(set(groups) | {g.strip() for g in required}):
        members = groups.get(group, [])
        value, reasons, usable = _wer(members, "raw")
        # A case without a group could belong to any of them.
        reasons += ungrouped
        metrics[f"wer_raw[{group}]"] = _judge(
            None if ungrouped else value,
            limits.get(group),
            reasons,
            available_cases=usable,
            total_cases=len(members),
        )
    for stage in STAGES[1:]:
        value, reasons, usable = _wer(cases, stage)
        metrics[f"wer_{stage}"] = _informational(
            value, reasons, available_cases=usable, total_cases=total
        )

    for stage in STAGES:
        by_category, affected, reasons, usable = _critical(cases, stage)
        count = sum(by_category.values())
        extra = {
            "known_errors": count,
            "by_category": by_category,
            "affected_cases": affected,
            "available_cases": usable,
            "total_cases": total,
        }
        value = None if reasons else count
        if stage == "corrected":
            metrics["critical_errors_corrected"] = _informational(value, reasons, **extra)
            continue
        key = f"{stage}_critical_errors_max"
        metric = _judge(value, thresholds.get(key), reasons, **extra)
        # Known errors above the limit fail even while other cases are open.
        if metric["limit"] is not None and count > metric["limit"]:
            metric["status"] = FAILED
        metrics[f"critical_errors_{stage}"] = metric

    value, reasons, usable = _per_audio_minute(cases, "active_correction_seconds")
    metrics["correction_seconds_per_audio_minute"] = _judge(
        value,
        thresholds.get("correction_seconds_per_audio_minute_max"),
        reasons,
        available_cases=usable,
        total_cases=total,
    )
    value, reasons, usable = _per_audio_minute(cases, "baseline_active_seconds")
    metrics["baseline_seconds_per_audio_minute"] = _informational(
        value, reasons, available_cases=usable, total_cases=total
    )
    for field in TIMINGS:
        metrics[field] = _timing(cases, field)
    return metrics


def _canonical_hash(value) -> str:
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8", "surrogatepass")).hexdigest()


def _case_fingerprints(corpus: dict) -> list[str]:
    """Hashes that recognise a case again, even renamed or in another corpus."""
    found = set()
    for row in corpus.get("cases", []):
        if not isinstance(row, dict):
            continue
        for field in ("case_id", "original_sha256", "reference_text"):
            value = _text(row.get(field))
            if value is not None:
                if field == "reference_text":
                    value = " ".join(normalize_words(value))
                elif field == "original_sha256":
                    value = value.casefold()
                found.add(_canonical_hash([field, value]))
    return sorted(found)


def _timestamp(value) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed.tzinfo else None


def _approval(thresholds: dict, now: datetime) -> datetime | None:
    approved_at = _timestamp(thresholds.get("approved_at"))
    if _text(thresholds.get("approved_by")) is None or approved_at is None or approved_at > now:
        return None
    return approved_at


def read_ledger(directory: Path) -> list[dict]:
    """All stored results in order; any gap or edit refuses the whole ledger."""
    entries: list[dict] = []
    previous = None
    for number, path in enumerate(sorted(directory.glob("result-*.json")), 1):
        try:
            entry = json.loads(path.read_text(encoding="utf-8"))
            body = {key: value for key, value in entry.items() if key != "entry_sha256"}
            intact = (
                path.name == f"result-{number:04d}.json"
                and entry["entry_sha256"] == _canonical_hash(body)
                and entry["previous_entry_sha256"] == previous
            )
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            intact = False
        if not intact:
            raise BenchmarkError(
                "ledger_damaged",
                f"Das Ergebnisprotokoll ist verändert oder unvollständig ({path.name}).",
                3,
            )
        previous = entry["entry_sha256"]
        entries.append(entry)
    return entries


def _check_threshold_change(entries: list[dict], version: int, digest: str, approved_at) -> None:
    if not entries:
        return
    highest = max(entry["thresholds"]["version"] for entry in entries)
    for entry in entries:
        if entry["thresholds"]["version"] == version and entry["thresholds_sha256"] != digest:
            raise BenchmarkError(
                "thresholds_changed",
                f"Die Grenzwerte der Version {version} wurden nach einem Ergebnis geändert. "
                "Eine Änderung braucht eine höhere Version und eine neue Freigabe.",
                3,
            )
    if version < highest:
        raise BenchmarkError(
            "thresholds_outdated",
            f"Die Grenzwerte Version {version} sind veraltet (aktuell: Version {highest}).",
            3,
        )
    if any(entry["thresholds_sha256"] == digest for entry in entries):
        return
    last_result = max(_timestamp(entry["created_at"]) for entry in entries)
    if approved_at is None or approved_at <= last_result:
        raise BenchmarkError(
            "approval_required",
            f"Die neue Version {version} muss nach dem letzten Ergebnis neu freigegeben werden "
            "(approved_by und approved_at).",
            3,
        )


def _store(directory: Path, number: int, entry: dict) -> Path:
    """Write once: an existing result file is never replaced."""
    target = directory / f"result-{number:04d}.json"
    handle, temporary = tempfile.mkstemp(dir=directory, prefix=".result-", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(entry, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, target)
    finally:
        os.unlink(temporary)
    return target


def run(corpus: dict, thresholds: dict, ledger: Path, *, now: datetime | None = None):
    """Evaluate, enforce the threshold lock and append the result to the ledger."""
    now = now or datetime.now(timezone.utc)
    if not isinstance(corpus, dict) or not isinstance(thresholds, dict):
        raise BenchmarkError("input_invalid", "Testsatz und Grenzwerte müssen Objekte sein.", 2)
    version = thresholds.get("version")
    if type(version) is not int or version < 1:
        raise BenchmarkError(
            "version_missing", "Die Grenzwerte brauchen eine ganze Versionsnummer ab 1.", 2
        )
    ledger.mkdir(parents=True, exist_ok=True)
    entries = read_ledger(ledger)
    digest = _canonical_hash(thresholds)
    approved_at = _approval(thresholds, now)
    _check_threshold_change(entries, version, digest, approved_at)

    metrics = evaluate(corpus, thresholds)
    fingerprints = _case_fingerprints(corpus)
    open_points = []
    if approved_at is None:
        open_points.append("Die Grenzwerte sind nicht gültig freigegeben.")
    if any(
        entry["thresholds_sha256"] != digest
        and set(entry["case_fingerprints"]) & set(fingerprints)
        for entry in entries
    ):
        open_points.append(
            "Fälle wurden bereits mit anderen Grenzwerten ausgewertet; "
            "die Grenzen waren dafür nicht vorab festgelegt."
        )
    if open_points:
        for metric in metrics.values():
            if metric["status"] == PASSED:
                metric["status"] = INCOMPLETE
                metric["reasons"] = metric["reasons"] + open_points

    states = {metric["status"] for metric in metrics.values()}
    if FAILED in states:
        status = FAILED
    elif INCOMPLETE in states or open_points:
        status = INCOMPLETE
    else:
        status = PASSED

    entry = {
        "created_at": now.isoformat(),
        "status": status,
        "open_points": open_points,
        "metrics": metrics,
        "normalization_version": NORMALIZATION_VERSION,
        "corpus_sha256": _canonical_hash(corpus),
        "thresholds": thresholds,
        "thresholds_sha256": digest,
        "case_fingerprints": fingerprints,
        "previous_entry_sha256": entries[-1]["entry_sha256"] if entries else None,
        "notice": "Rechenergebnis zu diesem Testsatz; kein klinischer Nachweis und keine Freigabe.",
    }
    entry["entry_sha256"] = _canonical_hash(entry)
    return entry, _store(ledger, len(entries) + 1, entry)


def _load(path: Path, name: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BenchmarkError(
            "input_unreadable", f"{name} ist nicht lesbar ({type(exc).__name__}).", 2
        ) from exc


def main(argv=None, *, out=None, err=None) -> int:
    out, err = out or sys.stdout, err or sys.stderr
    parser = argparse.ArgumentParser(description="ASR-Qualität lokal auswerten.")
    parser.add_argument("--corpus", type=Path, required=True, help="Testsatz (JSON)")
    parser.add_argument("--thresholds", type=Path, required=True, help="Grenzwerte (JSON)")
    parser.add_argument("--ledger", type=Path, required=True, help="Ordner für Ergebnisse")
    args = parser.parse_args(argv)
    try:
        entry, path = run(
            _load(args.corpus, "Der Testsatz"),
            _load(args.thresholds, "Die Grenzwertdatei"),
            args.ledger,
        )
    except BenchmarkError as exc:
        print(f"Abgewiesen ({exc.code}): {exc}", file=err)
        return exc.status
    except OSError as exc:
        print(f"Ergebnis konnte nicht gespeichert werden ({type(exc).__name__}).", file=err)
        return 5
    print(f"Gesamt: {entry['status']}", file=out)
    for point in entry["open_points"]:
        print(f"Offen: {point}", file=out)
    for name, metric in entry["metrics"].items():
        value = "kein Wert" if metric["value"] is None else metric["value"]
        print(f"{name}: {metric['status']} ({value})", file=out)
        for reason in metric["reasons"]:
            print(f"  - {reason}", file=out)
    print(f"Gespeichert: {path}", file=out)
    return EXIT_CODES[entry["status"]]
