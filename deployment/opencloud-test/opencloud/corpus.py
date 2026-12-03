"""Publish and read back the verified synthetic case corpus in the clinical test space."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET

from fixtures import NS, PROPS, ROOT, STATE, folder, items, only, quote, request, user_session


def validate(directory, manifest_bytes=None):
    manifest = json.loads(manifest_bytes if manifest_bytes is not None else (directory / "manifest.json").read_bytes())
    if manifest.get("synthetic") is not True:
        raise ValueError("A synthetic corpus manifest is required")
    files = {}
    for record in manifest["files"]:
        path = record["path"]
        fid = record["fall_id"]
        if (not re.fullmatch(r"[0-9]{1,20}/[A-Za-z0-9_.-]+", path) or
                path.split("/")[0] != fid or record["zugriff"] != "Klinik" or path in files):
            raise ValueError("Invalid synthetic case manifest")
        disk = (directory / path).resolve()
        if not disk.is_relative_to(directory.resolve()):
            raise ValueError("Case file outside corpus")
        data = disk.read_bytes()
        if len(data) != record["size"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
            raise ValueError("Manifest digest mismatch: " + path)
        files[path] = data
    if not files:
        raise ValueError("Empty corpus")
    return files


def file_id(session, url):
    result = request(session, "PROPFIND", url, (207,), headers={"Depth": "0"}, data=PROPS)
    value = ET.fromstring(result.content).findtext(".//o:fileid", namespaces=NS)
    if not value:
        raise ValueError("Missing OpenCloud resource ID")
    return value


def put_new_file(session, url, data):
    # 9.1.1 ignores If-None-Match on PUT. Its DAV LOCK creates a locked
    # empty resource (201) or locks an existing resource (200).
    body = (b'<d:lockinfo xmlns:d="DAV:"><d:lockscope><d:exclusive/></d:lockscope>'
            b'<d:locktype><d:write/></d:locktype></d:lockinfo>')
    lock = request(session, "LOCK", url, (200, 201), data=body,
                   headers={"Depth": "0", "Timeout": "Second-120", "Content-Type": "application/xml"})
    token = lock.headers["Lock-Token"]
    try:
        if lock.status_code != 201:
            raise ValueError("Existing file in a new test version")
        resource_id = file_id(session, url)
        request(session, "PUT", url, (201, 204), headers={"If": "(" + token + ")"}, data=data)
        return resource_id
    finally:
        request(session, "UNLOCK", url, (204,), headers={"Lock-Token": token})


def test_version(session, drive, files, digest, action):
    dav = drive["root"]["webDavUrl"].rstrip("/")
    name = "Testdaten-" + digest
    root_url = dav + "/" + name
    receipt = STATE.parent / (name + ".json")
    fresh = action == "seed" and not receipt.exists()
    if fresh:
        request(session, "MKCOL", root_url, (201,))
        root_id = file_id(session, root_url)
        recorded = {"manifest_sha256": digest, "drive_id": drive["id"], "root_id": root_id, "files": {}}
        with receipt.open("x") as output:
            json.dump(recorded, output)
    else:
        if not receipt.exists():
            raise ValueError("Test version has no local receipt")
        recorded = json.loads(receipt.read_text())
        if (recorded["manifest_sha256"] != digest or recorded["drive_id"] != drive["id"]
                or set(recorded["files"]) != set(files)):
            raise ValueError("Incomplete or different test version receipt; inspect before continuing")
        root_id = recorded["root_id"]
    if file_id(session, root_url) != root_id:
        raise ValueError("Remote test version root identity changed")
    # Address the root by its server ID for the entire transfer, even if renamed.
    root_dav = dav.rsplit("/", 1)[0] + "/" + quote(root_id, safe="")
    fids = sorted({p.split("/")[0] for p in files})
    if fresh:
        for path in ["Faelle"] + ["Faelle/" + fid for fid in fids]:
            request(session, "MKCOL", root_dav + "/" + path, (201,))
    for path, data in files.items():
        url = root_dav + "/Faelle/" + quote(path)
        if fresh:
            recorded["files"][path] = put_new_file(session, url, data)
        if file_id(session, url) != recorded["files"][path] or request(session, "GET", url).content != data:
            raise ValueError("Remote object identity or bytes differ: " + path)
    if file_id(session, root_url) != root_id:
        raise ValueError("Remote test version root moved during verification")
    if fresh:
        temporary = receipt.with_suffix(".pending")
        with temporary.open("x") as output:
            json.dump(recorded, output, indent=2)
        temporary.replace(receipt)
    return {"version_root": name, "root_id": root_id, "manifest_sha256": digest, "created": fresh}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seed", "verify"))
    parser.add_argument("--directory", type=Path, default=ROOT / "dataset")
    parser.add_argument("--test-version", action="store_true", help="Isolate this synthetic manifest in a new Klinik test folder")
    args = parser.parse_args()
    if args.action == "seed" and args.directory.resolve() == (ROOT / "dataset-v2").resolve() and not args.test_version:
        parser.error("The second test dataset requires --test-version")
    manifest = (args.directory / "manifest.json").read_bytes()
    files = validate(args.directory, manifest)
    state = json.loads(STATE.read_text())
    session = user_session("p-assistenzaerztin")
    drives = items(session, "/graph/v1beta1/me/drives")
    drive = only([d for d in drives if d["id"] == state["drives"]["Klinik"]], "clinical test drive")
    summary = {"synthetic_files": len(files), "verified_remote_bytes": sum(map(len, files.values())),
               "case_folders": sorted({p.split("/")[0] for p in files})}
    if args.test_version:
        result = test_version(session, drive, files, hashlib.sha256(manifest).hexdigest(), args.action)
        print(json.dumps({**summary, **result}))
        return
    dav = drive["root"]["webDavUrl"]
    for fid in sorted({p.split("/")[0] for p in files}):
        folder(session, dav, "Faelle/" + fid, create=args.action == "seed")
    for path, data in files.items():
        url = dav.rstrip("/") + "/Faelle/" + quote(path)
        response = request(session, "GET", url, (200, 404))
        if response.status_code == 404 and args.action == "seed":
            request(session, "PUT", url, (201,), headers={"If-None-Match": "*"}, data=data)
            response = request(session, "GET", url)
        if response.status_code != 200 or response.content != data:
            raise RuntimeError("Remote corpus digest/content mismatch: " + path)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
