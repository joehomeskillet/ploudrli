"""Provision only missing personal fixture files for the additional synthetic profiles."""
import argparse
import hashlib
import json
import re
from pathlib import Path

from corpus import file_id, put_new_file
from fixtures import ROOT, items, only, quote, request, user_session


def provision(apply):
    matrix = json.loads((ROOT / "ad-matrix.json").read_text())
    profile_dir = Path(__file__).resolve().parents[3] / "clinic-spec/planning/personas"
    profiles = sorted(p.name.removesuffix(".agent.json") for p in profile_dir.glob("*/*.agent.json"))
    if len(set(profiles)) != 21 or len(profiles) != 21 or len(matrix["personas"]) != 33:
        raise ValueError("Expected the 21 additional profiles in the 33-person fixture")
    results = []
    for profile in profiles:
        sam = matrix["personas"][profile]
        if not re.fullmatch(r"p-[a-z0-9-]+", sam):
            raise ValueError("Unexpected synthetic account name")
        session = user_session(sam)
        me = request(session, "GET", "/graph/v1.0/me").json()
        drives = items(session, "/graph/v1beta1/me/drives")
        drive = only([d for d in drives if d["driveType"] == "personal"], sam + " personal drive")
        if drive["owner"]["user"]["id"] != me["id"]:
            raise ValueError("Personal drive owner differs from the current user")
        name = sam + "-00142.md"
        url = drive["root"]["webDavUrl"].rstrip("/") + "/" + quote(name, safe="")
        body = f"# Synthetische Infrastrukturprüfung\n\nBenutzer: {sam}\nFID: 00142\n".encode()
        response = request(session, "GET", url, (200, 404))
        action = "existing"
        identifier = None
        if response.status_code == 404:
            action = "missing"
            if apply:
                identifier = put_new_file(session, url, body)
                response = request(session, "GET", url)
                action = "created"
        if response.status_code == 200:
            if response.content != body:
                raise ValueError("Existing fixture differs: " + name)
            observed = file_id(session, url)
            if identifier and observed != identifier:
                raise ValueError("Personal fixture ID changed")
            identifier = observed
        results.append({"persona": profile, "ad_account": sam, "personal_drive": drive["id"],
                        "file": name, "file_id": identifier, "status": action,
                        "sha256": hashlib.sha256(body).hexdigest()})
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("dry-run", "apply"))
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    rows = provision(args.mode == "apply")
    if args.evidence:
        with args.evidence.open("x") as receipt:
            json.dump(rows, receipt, indent=2)
            receipt.write("\n")
    print(json.dumps({key: sum(row["status"] == key for row in rows)
                      for key in ("missing", "existing", "created")}))
