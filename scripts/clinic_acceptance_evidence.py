#!/usr/bin/env python3
"""Run the pytest nodes behind acceptance tests and write the evidence for tests/acceptance.json.

Manifest: JSON list of {"id", "nodes", "lab_gap"}. lab_gap is null or says what only a lab run can show; any other
manifest key (such as an earlier "result") is ignored, only the run made here counts.

A test becomes "passed" only if every node passed, lab_gap is null and no open web parity gap covers it. A failure
or error gives "failed". A skip, xfail, xpass, incomplete run, lab gap or open parity gap gives "not_run" with the
reason. Original BT rows (original_oracle_not_replaced) stay "not_run" with lab_gap "Referenzlabor" unless
--reference-lab-run names an existing labor protocol file. Evidence goes to
clinic-spec/evidence/acceptance/<ID>-<date>.json; in acceptance.json only "status" and "evidence" of the listed IDs
change. The working tree outside clinic-spec/ must be clean, so that the recorded commit is the code that ran.

Exit 0: the run was recorded, whatever the test results. 1: manifest refresh or package validator failed (the
files are already written). 2: bad input or dirty working tree, nothing written.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shlex
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

REFRESH_SCRIPT = "/root/work/wp-backlog/par-impl/refresh_build_manifest.py"
ORIGINAL_REFERENCE_LAB_GAP = "Referenzlabor"


class InputError(Exception):
    pass


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def is_original_bt(test: dict) -> bool:
    return test.get("original_oracle_not_replaced") is True


def resolve_lab_gap(test: dict, entry: dict, reference_lab: bool) -> str | None:
    """Original BT without a reference-lab run always keep a labor gap."""
    gap = entry.get("lab_gap")
    if is_original_bt(test) and not reference_lab:
        return gap if isinstance(gap, str) and gap.strip() else ORIGINAL_REFERENCE_LAB_GAP
    return gap


def load_manifest(path: Path, repo: Path, tests: dict) -> list[dict]:
    entries = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(entries, list) or not entries:
        raise InputError("Manifest must be a non-empty JSON list")
    seen = set()
    for entry in entries:
        test_id = entry.get("id") if isinstance(entry, dict) else None
        if test_id not in tests or test_id in seen:
            raise InputError(f"Unknown or repeated acceptance ID: {test_id!r}")
        seen.add(test_id)
        nodes = entry.get("nodes")
        # An empty list or an option instead of a node would make pytest run something else.
        if not isinstance(nodes, list) or not nodes or not all(
                isinstance(n, str) and not n.startswith("-") and (repo / n.split("::")[0]).is_file() for n in nodes):
            raise InputError(f"{test_id}: nodes must be a non-empty list of pytest node IDs in existing files")
        gap = entry.get("lab_gap", "")
        if gap is not None and not (isinstance(gap, str) and gap.strip()):
            raise InputError(f"{test_id}: lab_gap must be null or a non-empty text")
    return entries


def open_gap_tests(spec: Path, tests: dict) -> dict[str, list[str]]:
    """Acceptance IDs that an open web parity gap forbids to pass, with the gap IDs."""
    gaps = json.loads((spec / "planning" / "web-parity-gaps.json").read_text(encoding="utf-8-sig"))["gaps"]
    matrix = json.loads((spec / "planning" / "parity-matrix.json").read_text(encoding="utf-8-sig"))["features"]
    mapped = {f["id"]: f.get("tests", []) for f in matrix}
    blocked: dict[str, list[str]] = {}
    for gap in gaps:
        if gap.get("status") != "open":
            continue
        requirement = gap["requirement_id"]
        covered = {i for i, t in tests.items() if requirement in t.get("requirements", [])}
        for test_id in covered | set(mapped.get(requirement, [])):
            blocked.setdefault(test_id, []).append(gap["id"])
    return blocked


def read_junit(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    cases = []
    for case in ET.parse(path).getroot().iter("testcase"):
        outcome, message = "passed", ""
        for child in case:
            if child.tag in ("failure", "error"):
                outcome, message = "failed", child.get("message", "")
                break
            if child.tag == "skipped":
                outcome = "xfail" if child.get("type") == "pytest.xfail" else "skipped"
                message = child.get("message", "")
        cases.append({"test": f"{case.get('classname')}::{case.get('name')}", "outcome": outcome,
                      "message": message[:500]})
    return cases


def judge(cases: list[dict], exit_code: int, output: str, lab_gap: str | None, gap_ids: list[str]) -> tuple[str, str]:
    """Status for acceptance.json and the sentence that explains it."""
    bad = [c for c in cases if c["outcome"] == "failed"]
    if bad:
        return "failed", f"{len(bad)} von {len(cases)} Testfällen fehlgeschlagen: " + ", ".join(c["test"] for c in bad)
    if exit_code != 0 or not cases:
        return "not_run", f"Lauf unvollständig: pytest exit {exit_code}, {len(cases)} Testfälle im JUnit-Ergebnis."
    unproven = [c for c in cases if c["outcome"] != "passed"]
    if unproven:
        return "not_run", "Nicht belegt: " + "; ".join(f"{c['outcome']} {c['test']}: {c['message']}" for c in unproven)
    # JUnit reports a non-strict xpass as an ordinary pass; only the summary line shows it.
    if re.search(r"\b\d+ xpassed\b", output):
        return "not_run", "Nicht belegt: Lauf enthält xpassed (als xfail markierter Test)."
    reasons = []
    if lab_gap:
        reasons.append(f"Softwareteil bestanden, Laborlücke: {lab_gap}")
    if gap_ids:
        reasons.append(f"Softwareteil bestanden, offene Web-Paritätslücke: {', '.join(sorted(gap_ids))}")
    if reasons:
        return "not_run", " ".join(reasons)
    return "passed", f"Alle {len(cases)} Testfälle bestanden."


def run_entry(
    repo: Path,
    entry: dict,
    test: dict,
    gap_ids: list[str],
    commit: str,
    tree: str,
    *,
    lab_gap: str | None,
    reference_lab: dict | None,
) -> dict:
    with tempfile.TemporaryDirectory(prefix="acceptance-") as tmp:
        junit = Path(tmp) / "junit.xml"
        command = ["venv/bin/python", "-m", "pytest", *entry["nodes"], "-p", "no:cacheprovider", "-q",
                   f"--junitxml={junit}"]
        started = datetime.now(timezone.utc)
        done = subprocess.run(command, cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, errors="replace")
        finished = datetime.now(timezone.utc)
        cases = read_junit(junit)
        junit_hash = sha256(junit) if junit.is_file() else None
    lines = done.stdout.strip().splitlines()
    status, reason = judge(cases, done.returncode, lines[-1] if lines else "", lab_gap, gap_ids)
    build = {"git_tree": tree}
    stylesheet = repo / "static" / "css" / "tailwind.css"
    if stylesheet.is_file():
        build["stylesheet_sha256"] = sha256(stylesheet)
    result = {
        "run_id": f"ACC-{entry['id']}-{started:%Y%m%dT%H%M%SZ}",
        "test_id": entry["id"],
        "requirement_ids": test.get("requirements", []),
        "status": status,
        "reference_or_target": (
            "reference lab dual-run" if reference_lab and is_original_bt(test) else "local running target (pytest)"
        ),
        "git_commit": commit,
        "build_hash": build,
        "environment": {
            "os": platform.platform(),
            "database": "PYTEST_DATABASE_URI" if os.environ.get("PYTEST_DATABASE_URI") else "isolated SQLite",
            "device_firmware_model": (
                "Recorded with --reference-lab-run labor protocol."
                if reference_lab and is_original_bt(test)
                else "Not recorded; automated run, no lab evidence."
            ),
        },
        "actor_role": "synthetic test accounts, automated pytest run",
        "policy_revision": "clinic-spec/CLAUDE.md and tests/acceptance.json from the recorded git_commit",
        "fixture_sha256": {name: sha256(repo / name) for name in sorted({n.split("::")[0] for n in entry["nodes"]})},
        "expected": test.get("expected") or test.get("then"),
        "actual": reason,
        "lab_gap": lab_gap,
        "command": shlex.join(command[:-1] + ["--junitxml=junit.xml"]),
        "exit_code": done.returncode,
        "observations": {"summary": lines[-1] if lines else "", "testcases": cases},
        "artifacts": {
            "runtime_log_sha256": hashlib.sha256(done.stdout.encode("utf-8")).hexdigest(),
            "junit_sha256": junit_hash,
        },
        "started_utc": started.isoformat(),
        "finished_utc": finished.isoformat(),
        "scope": f"{entry['id']} only, as far as the listed pytest nodes exercise it.",
    }
    if reference_lab and is_original_bt(test):
        result["reference_lab_run"] = True
        result["reference_lab_protocol"] = reference_lab["path"]
        result["reference_lab_protocol_sha256"] = reference_lab["sha256"]
    return result


def load_reference_lab(repo: Path, path: Path | None) -> dict | None:
    if path is None:
        return None
    protocol = path.expanduser()
    if not protocol.is_file():
        raise InputError(f"Reference-lab protocol file not found: {protocol}")
    try:
        relative = protocol.resolve().relative_to(repo.resolve()).as_posix()
    except ValueError:
        relative = protocol.name
    return {"path": relative, "sha256": sha256(protocol)}


def run(args: argparse.Namespace) -> int:
    repo = args.repo.resolve()
    spec = repo / "clinic-spec"
    acceptance_path = spec / "tests" / "acceptance.json"
    acceptance = json.loads(acceptance_path.read_text(encoding="utf-8"))
    tests = {t["id"]: t for t in acceptance["tests"]}
    entries = load_manifest(args.manifest, repo, tests)
    dirty = git(repo, "status", "--porcelain", "--untracked-files=all", "--", ".", ":(exclude)clinic-spec")
    if dirty:
        raise InputError("Working tree outside clinic-spec/ is not clean:\n" + dirty)
    commit, tree = git(repo, "rev-parse", "HEAD"), git(repo, "rev-parse", "HEAD^{tree}")
    blocked = open_gap_tests(spec, tests)
    date = datetime.now(timezone.utc).date().isoformat()
    reference_lab = load_reference_lab(repo, args.reference_lab_run)

    results = []
    for entry in entries:
        test = tests[entry["id"]]
        lab_gap = resolve_lab_gap(test, entry, reference_lab is not None)
        results.append(
            run_entry(
                repo,
                entry,
                test,
                blocked.get(entry["id"], []),
                commit,
                tree,
                lab_gap=lab_gap,
                reference_lab=reference_lab,
            )
        )

    for result in results:
        test = tests[result["test_id"]]
        relative = f"evidence/acceptance/{result['test_id']}-{date}.json"
        evidence = [e for e in test.get("evidence", []) if e != relative] + [relative]
        print(f"{result['test_id']}: status {test.get('status')} -> {result['status']}; evidence + {relative}")
        print(f"  {result['actual']}")
        test["status"], test["evidence"] = result["status"], evidence
        if not args.dry_run:
            target = spec / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.dry_run:
        print("Dry run: nothing written.")
        return 0
    acceptance_path.write_text(json.dumps(acceptance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    for command in (["python3", str(args.refresh_script), str(repo)],
                    ["python3", "-I", "clinic-spec/scripts/Verify-SuedhangPackage.py", "--root", "clinic-spec"]):
        done = subprocess.run(command, cwd=repo)
        if done.returncode != 0:
            print(f"FAILED (exit {done.returncode}): {shlex.join(command)}", file=sys.stderr)
            return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("manifest", type=Path, help="JSON list of {id, nodes, lab_gap}")
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--refresh-script", type=Path, default=Path(REFRESH_SCRIPT),
                        help="recomputes clinic-spec/evidence/build-manifest.json")
    parser.add_argument(
        "--reference-lab-run",
        type=Path,
        default=None,
        help="Laborprotokoll-Datei; only with this file may an Original-BT become passed",
    )
    parser.add_argument("--dry-run", action="store_true", help="run the tests, show the changes, write nothing")
    args = parser.parse_args(argv)
    if not args.dry_run and not args.refresh_script.is_file():
        print(f"Refresh script not found: {args.refresh_script}", file=sys.stderr)
        return 2
    try:
        return run(args)
    except (InputError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
