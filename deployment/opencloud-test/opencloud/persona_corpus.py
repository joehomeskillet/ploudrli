"""Check the second synthetic corpus with real persona sessions. Only --seed creates copies."""
import argparse
import hashlib
import json
from datetime import datetime, timezone

from corpus import file_id, put_new_file, validate
from fixtures import ROOT, STATE, folder, items, only, quote, request, user_session

# source, provider of test copy, reader, role area
COPIES = [
    ("142/bericht.docx", "arzt_ambulant", "arzt_ambulant", "Persönlich"),
    ("00142/tabelle.xlsx", "psychologe_ambulant", "arzt_ambulant", "Team Ambulanz"),
    ("142/film.mp4", "arzt_ambulant", "psychologe_ambulant", "Team Ambulanz"),
    ("00142/scan.pdf", "admin", "datenschutz", "Lesemappe"),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", action="store_true", help="Create up to four identified fixture copies")
    args = parser.parse_args()
    directory = ROOT / "dataset-v2"
    manifest = (directory / "manifest.json").read_bytes()
    digest = hashlib.sha256(manifest).hexdigest()
    data = validate(directory, manifest)
    records = {e["path"]: e for e in json.loads(manifest)["files"]}
    accounts = json.loads((ROOT / "ad-matrix.json").read_text())["personas"]
    drive_ids = json.loads(STATE.read_text())["drives"]
    version = "Testdaten-" + digest
    clinic = json.loads((STATE.parent / (version + ".json")).read_text())
    if clinic["drive_id"] != drive_ids["Klinik"] or clinic["manifest_sha256"] != digest:
        raise ValueError("Wrong clinical fixture receipt")
    sessions = {}
    drives = {}
    cases = []
    created = []

    def login(persona):
        if persona not in sessions:
            sam = "oc-test-admin" if persona == "admin" else accounts[persona]
            sessions[persona] = user_session(sam)
            drives[persona] = items(sessions[persona], "/graph/v1beta1/me/drives")
        return sessions[persona]

    def target_drive(persona, area):
        login(persona)
        candidates = drives[persona]
        if area == "Persönlich":
            return only([d for d in candidates if d["driveType"] == "personal"], "own personal space")
        return only([d for d in candidates if d["id"] == drive_ids[area]], area)

    def observe(persona, area, path, source, url, expected, known_id, writable=None):
        session = login(persona)
        response = request(session, "GET", url, (403, 404) if expected == "denied" else (200,))
        entry = records[source]
        result = {"persona_id": persona, "ad_account": accounts[persona], "fid": entry["fall_id"],
                  "area": area, "path": path, "format": entry["format"], "source_persona_id": entry["persona_id"],
                  "expected": expected, "http_status": response.status_code}
        if expected == "denied":
            if any(d["id"] == drive_ids[area] for d in drives[persona]):
                raise RuntimeError("Unexpected visible restricted test space")
            if response.content == data[source]:
                raise RuntimeError("Restricted file content returned with error status")
            result.update(observed="denied", visible_in_drive_list=False, file_bytes_received=False)
        else:
            if response.content != data[source] or file_id(session, url) != known_id:
                raise RuntimeError("Remote bytes or ID differ: " + path)
            result.update(observed=expected, verified_sha256=hashlib.sha256(response.content).hexdigest(),
                          verified_bytes=len(response.content), verified_file_id=known_id)
            if writable is not None:
                result["dav_parent_writable"] = writable
        cases.append(result)

    clinical = target_drive("sozialarbeit", "Klinik")["root"]["webDavUrl"].rstrip("/")
    prefix = version + "/Faelle/"
    for source in sorted(p for p in data if p.startswith("00004201/")):
        observe("sozialarbeit", "Klinik", prefix + source, source, clinical + "/" + quote(prefix + source),
                "read", clinic["files"][source])
    for persona, source, expected in (("pflege", "00004201/bericht.docx", "read"),
                                      ("klinik_it", "00142/bericht.docx", "denied"),
                                      ("psychologe_ambulant", "00142/notiz.md", "denied")):
        observe(persona, "Klinik", prefix + source, source, clinical + "/" + quote(prefix + source),
                expected, clinic["files"][source])

    for source, writer, reader, area in COPIES:
        drive = target_drive(writer, area)
        if target_drive(reader, area)["id"] != drive["id"]:
            raise RuntimeError("Unexpected reader drive")
        dav = drive["root"]["webDavUrl"].rstrip("/")
        parent = "" if area == "Persönlich" else "Allgemein/Unterlagen"
        destination = folder(login(reader), dav, parent)
        writable = "C" in destination["permissions"] or "K" in destination["permissions"]
        if writable != (area != "Lesemappe"):
            raise RuntimeError("Unexpected DAV parent permissions: " + area)
        name = "Persona-" + digest[:12] + "-" + source.replace("/", "-")
        path = "/".join(filter(None, [parent, name]))
        url = dav + "/" + quote(path)
        receipt = STATE.parent / (name + ".json")
        if args.seed and not receipt.exists():
            saved_id = put_new_file(login(writer), url, data[source])
            with receipt.open("x") as out:
                json.dump({"manifest": digest, "drive": drive["id"], "id": saved_id, "path": path}, out)
            created.append(path)
        if not receipt.exists():
            raise ValueError("Missing managed persona copy: " + path)
        saved = json.loads(receipt.read_text())
        if (saved["manifest"], saved["drive"], saved["path"]) != (digest, drive["id"], path):
            raise ValueError("Foreign persona copy receipt")
        observe(reader, area, path, source, url, "read-only" if not writable else "read",
                saved["id"], writable)

    print(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "manifest_sha256": digest,
                      "created_files": created, "cases": cases}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
