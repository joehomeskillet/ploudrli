#!/usr/bin/env python3
"""Start or combine the two original synthetic TinyTroupe text panels."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys

GROUPS = {
    "gruppe-a": ("assistenzaerztin", "psychologe_ambulant", "schreibkraft", "pflege", "datenschutz", "chefarzt"),
    "gruppe-b": ("arzt_ambulant", "psychologe", "schreibkraft_ambulant", "sozialarbeit", "klinik_it", "leitung_schreibdienst"),
}
SUBJECT = "HTML-Entwurf OpenCloud-Speicherdialog in Ploudrli – zwölf Rollen wählen ihren eigenen Ablageort"
CAP = 60000


def command(repo, batch, context, group):
    ids = ",".join(GROUPS[group])
    return ["rtk", "env", "PYTHONUNBUFFERED=1", f"PERSONA_PANEL_RUNS={batch / group}",
            "python3", str(repo / "scripts/persona_panel/persona_panel.py"), "brainstorm", SUBJECT,
            "--personas", ids, "--cap-tokens", str(CAP), "--context", f"@{context}"]


def launch(repo, batch, context):
    batch.mkdir(parents=True, exist_ok=False)
    context_bytes = context.read_bytes()
    snapshot = batch / "interviewkontext.txt"
    snapshot.write_bytes(context_bytes)
    (batch / "context.sha256").write_text(hashlib.sha256(context_bytes).hexdigest() + "\n")
    workers = {}
    try:
        for group in GROUPS:
            path = batch / group
            path.mkdir()
            with (path / "runner.log").open("x") as log:
                workers[group] = subprocess.Popen(command(repo, batch, snapshot, group), cwd=repo,
                                                  stdout=log, stderr=subprocess.STDOUT,
                                                  start_new_session=True)
        for group, process in workers.items():
            (batch / group / "exit-code").write_text(str(process.wait()) + "\n")
    finally:
        for group, worker in workers.items():
            if worker.poll() is None:
                os.killpg(worker.pid, signal.SIGTERM)
                try:
                    worker.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    os.killpg(worker.pid, signal.SIGKILL)
                    worker.wait()
                (batch / group / "exit-code").write_text(str(worker.returncode) + "\n")


def read_group(batch, group):
    folder = batch / group
    runs = list(folder.glob("*-brainstorm-*"))
    if len(runs) > 1:
        raise ValueError(f"Mehrdeutige Originalläufe in {folder}")
    run = runs[0] if runs else folder
    raw, report = run / "raw.json", run / "report.md"
    data = json.loads(raw.read_text()) if raw.is_file() else {}
    expected = GROUPS[group]
    results = data.get("results", {})
    if raw.is_file() and (data.get("subject") != SUBJECT or not isinstance(results, dict) or set(results) - set(expected)):
        raise ValueError(f"Fremdes Thema oder unerwartete Persona-IDs in {raw}")
    body = report.read_text() if report.is_file() else ""
    if report.is_file() and f"- personas: {', '.join(expected)}" not in body.splitlines():
        raise ValueError(f"Falsche Persona-Gruppe in {report}")
    raw_source = str(raw.relative_to(batch)) if raw.is_file() else None
    report_source = str(report.relative_to(batch)) if report.is_file() else None
    console = folder / "runner.log"
    receipts = {}
    if console.is_file():
        for role, observation in re.findall(r"(?m)^\[([a-z0-9_]+)\] (ok \d+ chars|FAILED \w+)\s*$", console.read_text(errors="replace")):
            if role in expected:
                receipts[role] = observation
    records = {}
    for role in expected:
        item = results.get(role)
        if item is not None and not isinstance(item, dict):
            raise ValueError(f"Ungültige Antwort für {role} in {raw}")
        text = (item or {}).get("text", "")
        if not isinstance(text, str):
            raise ValueError(f"Ungültiger Text für {role} in {raw}")
        status = ("fehlt" if item is None else "fehler" if item.get("error")
                  else "antwort" if text.strip() else "leer")
        records[role] = dict(gruppe=group, status=status, antwort=text or None,
                             fehler=(item or {}).get("error"), laufmeldung=receipts.get(role),
                             original_raw=raw_source, original_report=report_source)
    exit_file = folder / "exit-code"
    code = int(exit_file.read_text()) if exit_file.is_file() else None
    model = next((line.removeprefix("- model: ") for line in body.splitlines() if line.startswith("- model: ")), None)
    meta = dict(report=report_source, raw=raw_source, model=model, exit_code=code,
                tokens=data.get("stats", {}).get("total_tokens"), cap=CAP,
                complete=bool(body and model and raw_source and code == 0 and "- ABORTED:" not in body
                              and "_No synthesis available._" not in body
                              and all(r["status"] == "antwort" for r in records.values())))
    return records, meta


def merge(batch):
    if not batch.is_dir():
        raise ValueError(f"Laufverzeichnis fehlt: {batch}")
    groups, by_id = {}, {}
    for group in GROUPS:
        records, groups[group] = read_group(batch, group)
        by_id.update(records)
    if len({g["model"] for g in groups.values() if g["model"]}) > 1:
        raise ValueError("Die Gruppen melden unterschiedliche Modellrouten")
    complete = all(group["complete"] for group in groups.values())
    partial = [role for role, r in by_id.items() if r["status"] != "antwort"]
    usage = [group["tokens"] for group in groups.values()]
    total = sum(usage) if all(isinstance(u, int) for u in usage) else None
    fingerprint = batch / "context.sha256"
    summary = dict(complete=complete, budget=CAP*2, observed_tokens=total, fehlende_antworten=partial,
                   context_sha256=fingerprint.read_text().strip() if fingerprint.is_file() else None,
                   gruppen=groups, personas=by_id)
    lines = ["# Simuliertes OpenCloud-Panel", "", f"Stand: {'vollständig' if complete else 'unvollständig'}. "
             f"{12-len(partial)} von 12 Rollen mit verwertbarem Originaltext.", ""]
    for group, meta in groups.items():
        sources = [f"[{key}]({meta[key]})" for key in ("report", "raw") if meta[key]]
        lines.append(f"- {group}: " + (", ".join(sources) or "keine Ergebnisdatei") + f"; Exit {meta['exit_code']}.")
    for role, r in by_id.items():
        lines.extend(["", f"## {role}", "", f"{r['gruppe']} · {r['status']}", ""])
        if r["antwort"]: lines.append(r["antwort"])
        if r["fehler"]: lines.append(f"Runner-Fehler: {r['fehler']}")
        if r["laufmeldung"] and r["status"] == "fehlt":
            lines.append(f"Nur im Prozessprotokoll: {r['laufmeldung']}. Antworttext fehlt.")
    for name, body in (("merged.json", json.dumps(summary, indent=2, ensure_ascii=False)), ("merged.md", "\n".join(lines).rstrip())):
        destination = batch / name
        tmp = batch / (name + f".{os.getpid()}.tmp")
        with tmp.open("x") as target:
            target.write(body + "\n")
        os.replace(tmp, destination)
    print(f"{12-len(partial)}/12 Antworten; {'vollständig' if complete else 'unvollständig'}; {batch / 'merged.json'}")
    return 0 if complete else 2


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["plan", "start", "merge"])
    p.add_argument("batch", type=Path, help="Gemeinsamer, für start neuer Laufordner ausserhalb des Checkouts")
    p.add_argument("--repo", type=Path, default=Path.cwd())
    p.add_argument("--context", type=Path, default=None)
    args = p.parse_args()
    repo, batch = args.repo.resolve(), args.batch.resolve()
    context = (args.context or repo / "clinic-spec/evidence/opencloud/gestaltung/interviewkontext.txt").resolve()
    if args.action == "merge":
        return merge(batch)
    canonical = {p.name.removesuffix(".agent.json") for p in (repo / "scripts/persona_panel/personas").glob("*.agent.json")}
    ids = [pid for group in GROUPS.values() for pid in group]
    if len(ids) != 12 or len(set(ids)) != 12 or set(ids) != canonical or batch.is_relative_to(repo) or not context.is_file():
        raise ValueError("Originalrollen, Kontext oder Laufverzeichnis prüfen")
    if args.action == "plan":
        for group in GROUPS:
            print(shlex.join(command(repo, batch, batch / "interviewkontext.txt", group)))
        return 0
    launch(repo, batch, context)
    return merge(batch)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as err:
        sys.exit(str(err))
