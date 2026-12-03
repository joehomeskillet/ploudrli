"""Provision the two test application groups without reading a password."""
import argparse
import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from seed import RUNTIME, directory_request


def account_rows(accounts):
    if "rows" in accounts:
        return accounts["rows"]
    # A fresh Samba test directory assigns new GUIDs. Use the matrix written
    # by its own seed, then independently verify those GUIDs inside the DC.
    return [{"persona_id": persona, "sAMAccountName": sam,
             "objectGUID": accounts["objects"][sam]["objectGUID"]}
            for persona, sam in accounts["personas"].items()]


def operator_guid(matrix):
    name = "oc-test-admin"
    dn = "CN=oc-test-admin,OU=People,OU=Ploudrli-OpenCloud-Test,DC=int,DC=suedhang,DC=ch"
    record = matrix["objects"][name]
    if record["dn"].casefold() != dn.casefold() or name in matrix["personas"].values():
        raise ValueError("Unexpected technical operator in the AD seed matrix")
    guid = uuid.UUID(record["objectGUID"])
    if any(uuid.UUID(obj["objectGUID"]) == guid for sam, obj in matrix["objects"].items() if sam != name):
        raise ValueError("Technical operator GUID overlaps another seed object")
    return str(guid)


def roster(accounts, categories):
    sections = {}
    active = None
    for line in categories.splitlines():
        if line.startswith("## "):
            active = None
            if line.startswith("## Klinik – Versorgung und Patientendokumentation"):
                active = "clinic"
            elif line.startswith("## Klinik Services"):
                active = "services"
            elif line.startswith("## SAHAG"):
                active = "sahag"
            if active is not None:
                if active in sections:
                    raise ValueError("Duplicate persona section")
                sections[active] = []
        if active is not None and (match := re.match(r"^\| ([a-z_]+) \|", line)):
            sections[active].append(match[1])
    clinic, services = sections["clinic"], sections["services"]
    sahag = sections.get("sahag", [])
    roster_ids = clinic + services + sahag
    rows = account_rows(accounts)
    ids = {row["persona_id"]: str(uuid.UUID(row["objectGUID"])) for row in rows}
    sams = {row["persona_id"]: row["sAMAccountName"] for row in rows}
    if not ((len(clinic), len(services), len(sahag)) in {(15, 12, 0), (17, 13, 1), (17, 15, 1)}
            and len(roster_ids) == len(set(roster_ids)) and set(ids) == set(roster_ids)
            and len(rows) == len(set(ids.values())) == len(set(sams.values())) == len(roster_ids)):
        raise ValueError("Sources disagree on the clinical, services and SAHAG persona roster")
    return {"guids": ids, "sams": sams,
            "targets": {"AP-Ploudrli": sorted(clinic), "AP-OpenCloud": sorted(ids)}}


def execute(mode, request):
    return directory_request({"operation": "app-groups", "mode": mode, **request})


def evidence(cli, report):
    cli.evidence_dir.mkdir(parents=True, exist_ok=True)
    stem = cli.evidence_dir / "Ploudrli-AD-Appgruppen"
    stem.with_suffix(".json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    lines = ["# AD-Appgruppen im Testverzeichnis", "", "Prüfzeitpunkt " + report["checked_utc"],
             "", "Die Mitgliedschaften wurden direkt aus Samba AD gelesen.", ""]
    for name, group in report["groups"].items():
        lines.extend([f"## {name}", "", f"Globale Sicherheitsgruppe, groupType `{group['groupType']}`, "
                      f"objectGUID `{group['objectGUID']}`.", "", f"{len(group['persona_ids'])} direkte Personas, zusätzlich "
                      f"{len(group['technical_sAMAccountNames'])} technische Testkonten.", "",
                      "| Persona-ID | AD-Testkonto |", "| --- | --- |"])
        lines.extend(f"| {persona} | {report['accounts'][persona]} |" for persona in group["persona_ids"])
        if group["technical_sAMAccountNames"]:
            lines.extend(["", "Technisches Testkonto: " + ", ".join(group["technical_sAMAccountNames"])])
        lines.append("")
    svc = report["excluded_bind_account"]
    lines.extend([f"Das bestehende technische Konto `{svc['sAMAccountName']}` (GUID "
                  f"`{svc['objectGUID']}`) gehört keiner der beiden Gruppen an.",
                  "Das Service-Personakonto `p-marketing` gehört ausschliesslich AP-OpenCloud an.",
                  ""])
    if report["mode"] == "apply":
        lines.extend(["Der zweite Apply-Lauf und der anschliessende Dry-Run ergaben je null Änderungen.",
                      "Die GUIDs und Mitgliedsmengen waren in beiden Kontrollläufen identisch."])
    else:
        lines.append("Der lesende Abgleich ergab null ausstehende Änderungen.")
    stem.with_suffix(".md").write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("dry-run", "apply"))
    parser.add_argument("--accounts", type=Path, required=True,
                        help="Current seed matrix or legacy persona receipt (uses the runtime ad-matrix.json)")
    parser.add_argument("--categories", type=Path, required=True, help="Versioned clinical/services/SAHAG persona roster")
    parser.add_argument("--evidence-dir", type=Path, help="New receipt directory; dry-run attests only a converged AD")
    cli = parser.parse_args()
    accounts = json.loads(cli.accounts.read_text())
    matrix_path = RUNTIME / "ad-matrix.json" if "rows" in accounts else cli.accounts
    matrix = json.loads(matrix_path.read_text()) if matrix_path != cli.accounts else accounts
    request = roster(accounts, cli.categories.read_text())
    request["operator_guid"] = operator_guid(matrix)
    plan = execute("dry-run", request)
    verified = plan
    controls = {}
    if cli.mode == "dry-run":
        if not cli.evidence_dir:
            print(json.dumps(plan["changes"], ensure_ascii=False))
            return
        if plan["changes"]:
            raise SystemExit("Cannot attest group membership with pending AD changes")
    else:
        applied = execute("apply", request)
        repeated = execute("apply", request)
        verified = execute("dry-run", request)
        if repeated["changes"] or verified["changes"] or not (
                applied["groups"] == repeated["groups"] == verified["groups"]):
            raise SystemExit("App group control run found drift")
        controls = {"applied": applied["changes"], "second_apply_changes": repeated["changes"],
                    "second_dry_run": verified["changes"]}
    for name, members in request["targets"].items():
        group = verified["groups"][name]
        technical = ["oc-test-admin"]
        expected_sams = [request["sams"][p] for p in members] + technical
        if (group["persona_ids"] != members or group["technical_sAMAccountNames"] != technical
                or group["sAMAccountNames"] != sorted(expected_sams) or group["groupType"] != -2147483646):
            raise SystemExit("App group verification differs from account receipt or target")
    report = {"checked_utc": datetime.now(timezone.utc).isoformat(), "test_dc": "samba-ad-test",
              "sources_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in (cli.accounts, cli.categories, matrix_path)},
              "mode": cli.mode, "dry_run": plan["changes"], **controls,
              "accounts": request["sams"], "groups": verified["groups"],
              "technical_operator": verified["technical_operator"], "excluded_bind_account": verified["excluded_bind_account"]}
    if cli.evidence_dir:
        evidence(cli, report)
    print(json.dumps({name: {"objectGUID": g["objectGUID"], "count": len(g["persona_ids"]),
                             "technical_count": len(g["technical_sAMAccountNames"])}
                      for name, g in report["groups"].items()}))


if __name__ == "__main__":
    main()
