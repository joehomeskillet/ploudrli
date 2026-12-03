"""Exercise the save boundary using real files, a Ploudrli user token and the test cloud."""
import argparse
import hashlib
import io
import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
from uuid import UUID
from xml.etree import ElementTree as ET

from corpus import validate
from fixtures import NS, ORIGIN, ROOT, STATE, folder, items, only, request
from probe import user_session

USER = "p-assistenzaerztin"
FID = "00142"
DEEP = f"Faelle/{FID}/Verlauf/Berichte"
PROPERTIES = (b'<d:propfind xmlns:d="DAV:" xmlns:o="http://owncloud.org/ns">'
              b'<d:prop><o:fileid/><o:privatelink/></d:prop></d:propfind>')


def confirm_format(ext, content):
    if ext == "docx":
        with zipfile.ZipFile(io.BytesIO(content)) as document:
            xml = ET.fromstring(document.read("word/document.xml"))
            text = " ".join(xml.itertext())
    else:
        text = content.decode("utf-8")
    if not re.search(r"(?<![A-Za-z0-9])00142(?![A-Za-z0-9])", text):
        raise ValueError("Corpus document lacks exact FID")


def verify_saved(session, drive, url, filename, body):
    remote = request(session, "GET", url)
    if remote.content != body:
        raise RuntimeError("Readback differs from manifest: " + filename)
    props = request(session, "PROPFIND", url, (207,), headers={"Depth": "0"}, data=PROPERTIES)
    response = ET.fromstring(props.content)
    file_id = response.findtext(".//o:fileid", namespaces=NS)
    link = response.findtext(".//o:privatelink", namespaces=NS)
    if not file_id or not link:
        raise RuntimeError("Missing file ID or private link")
    item_path = "/graph/v1.0/drives/" + quote(drive["id"], safe="") + "/items/" + quote(file_id, safe="")
    item = request(session, "GET", item_path).json()
    location = urlsplit(link)
    if (item.get("id") != file_id or item.get("name") != filename or item.get("size") != len(body)
            or item.get("webUrl") != link or location.scheme != "https" or location.netloc != urlsplit(ORIGIN).netloc
            or unquote(location.path) != "/f/" + file_id or location.query or location.fragment):
        raise RuntimeError("Unexpected Graph item or private link")
    opened = request(session, "GET", link)
    if "text/html" not in opened.headers.get("Content-Type", ""):
        raise RuntimeError("Private link did not return the OpenCloud web page")
    return {"file_id": file_id, "opencloud_url": link, "web_link_status": opened.status_code,
            "graph_name": item["name"], "sha256": hashlib.sha256(remote.content).hexdigest(),
            "readback_bytes": len(remote.content), "etag": remote.headers.get("ETag")}


def probe_move(session, personal, corpus, run_id):
    """Measure MOVE semantics on an isolated collection created for this invocation."""
    directory = personal["root"]["webDavUrl"].rstrip("/") + "/Ploudrli-MOVE-" + str(run_id)
    request(session, "MKCOL", directory, (201,))
    destination = directory + "/ziel.md"
    first, second = directory + "/quelle-a.md", directory + "/quelle-b.md"
    original, other = corpus[FID + "/notiz.md"], corpus["142/notiz.md"]
    if original == other:
        raise ValueError("Distinct test bytes are required for this probe")
    for url, body in ((first, original), (second, other)):
        request(session, "PUT", url, (201,), headers={"Content-Type": "text/markdown"}, data=body)
    headers = {"Destination": destination, "Overwrite": "F"}
    created = request(session, "MOVE", first, (201,), headers=headers)
    if request(session, "GET", destination).content != original:
        raise RuntimeError("MOVE to new target changed the bytes")
    request(session, "GET", first, (404,))
    conflict = request(session, "MOVE", second, (201, 204, 409, 412), headers=headers)
    remote, retained = request(session, "GET", destination), request(session, "GET", second, (200, 404))
    original_intact = remote.content == original
    source_retained = retained.status_code == 200 and retained.content == other
    return {"new_target_status": created.status_code, "existing_target_status": conflict.status_code,
            "destination_unchanged": original_intact, "conflicting_source_retained": source_retained,
            "destination_sha256": hashlib.sha256(remote.content).hexdigest(),
            "concurrent_move_verified": False,
            "move_no_overwrite_observed": conflict.status_code in (409, 412) and original_intact and source_retained}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", type=UUID, required=True, help="A fresh UUID per pair of files")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--save", action="store_true", help="Transfer the two synthetic documents")
    mode.add_argument("--probe-move", action="store_true", help="Run an isolated MOVE conflict test")
    args = parser.parse_args()
    corpus = validate(ROOT / "dataset")
    session = user_session(USER, app_access=True)
    claims = session.test_claims
    drives = items(session, "/graph/v1beta1/me/drives")
    personal = only([d for d in drives if d["driveType"] == "personal"], "personal drive")
    if args.probe_move:
        result = probe_move(session, personal, corpus, args.run_id)
        print(json.dumps({"run_id": str(args.run_id), "client": claims["azp"], "user": USER,
                          "utc": datetime.now(timezone.utc).isoformat(), "move": result}, indent=2))
        return 0 if result["move_no_overwrite_observed"] else 2
    clinic_id = json.loads(STATE.read_text())["drives"]["Klinik"]
    clinic = only([d for d in drives if d["id"] == clinic_id], "seeded clinic drive")
    cases = [
        ("md", "notiz.md", personal, "", "text/markdown; charset=utf-8"),
        ("docx", "bericht.docx", clinic, DEEP,
         "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    ]
    evidence = {"utc": datetime.now(timezone.utc).isoformat(), "run_id": str(args.run_id),
                "user": USER, "client": claims["azp"], "manifest_sha256": hashlib.sha256(
                    (ROOT / "dataset/manifest.json").read_bytes()).hexdigest(),
                "explicit_save": args.save, "targets": []}
    planned = []
    for ext, source, drive, path, mime in cases:
        body = corpus[FID + "/" + source]
        confirm_format(ext, body)
        parent = folder(session, drive["root"]["webDavUrl"], path)
        filename = f"Ploudrli-Vertrag-{args.run_id}-{FID}.{ext}"
        url = parent["url"].rstrip("/") + "/" + quote(filename)
        before = request(session, "PROPFIND", url, (207, 404), headers={"Depth": "0"}, data=PROPERTIES)
        if before.status_code != 404:
            raise RuntimeError("Existing target; no document submitted. Use a new run ID.")
        target = {"format": ext, "drive": drive["name"], "directory": path or "/",
                  "filename": filename, "fid": FID, "before_status": before.status_code}
        evidence["targets"].append(target)
        planned.append((drive, url, filename, mime, body, target))
    if args.save:
        for drive, url, filename, mime, body, target in planned:
            headers = {"Content-Type": mime, "If-None-Match": "*"}
            put = request(session, "PUT", url, (201,), data=body, headers=headers)
            before_repeat = verify_saved(session, drive, url, filename, body)
            # A repeat uses the same bytes and only the resource created in this invocation.
            repeat = request(session, "PUT", url, (200, 201, 204, 409, 412), data=body, headers=headers)
            after_repeat = verify_saved(session, drive, url, filename, body)
            if after_repeat["file_id"] != before_repeat["file_id"]:
                raise RuntimeError("Resource identity changed after the repeat")
            target.update(after_repeat, first_put_status=put.status_code, repeat_put_status=repeat.status_code,
                          repeat_rejected=repeat.status_code in (409, 412),
                          etag_before_repeat=before_repeat["etag"])
        evidence["create_only_supported"] = all(t["repeat_rejected"] for t in evidence["targets"])
    print(json.dumps(evidence, indent=2))
    if args.save and not evidence["create_only_supported"]:
        print("Conditional PUT did not reject an existing test file.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
