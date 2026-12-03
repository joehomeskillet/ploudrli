"""Seed and verify synthetic OpenCloud spaces through Graph and DAV with real users."""
import argparse
import fcntl
import json
import os
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit
from uuid import uuid4
from xml.etree import ElementTree as ET

from probe import user_session

ORIGIN = "https://opelcoud.joelduss.xyz"
ROOT = Path(os.environ.get("OC_TEST_ROOT", "/var/lib/ploudrli-oc-test"))
STATE = ROOT / "opencloud/fixtures.json"
SPACE_EDITOR = "58c63c02-1d89-4572-916a-870abc5a1b7d"
SPACE_VIEWER = "a8d5fe5e-96e3-418d-825b-534dbdf22b99"
FOLDER_EDITOR = "fb6c3e19-e378-47e5-b277-9732f9de6e21"
# These names and grants belong only to the isolated test tenant.
SPACES = {
    "Klinik": ("OC-Klinik", SPACE_EDITOR),
    "Team Hauptklinik": ("OC-Hauptklinik", SPACE_EDITOR),
    "Team Ambulanz": ("OC-Ambulanz", SPACE_EDITOR),
    "Lesemappe": ("OC-Lesemappe", SPACE_VIEWER),
}
FOLDERS = ("Allgemein", "Faelle", "Faelle/00142", "Faelle/142", "Faelle/FID-0007",
           "Faelle/00142/Verlauf", "Faelle/00142/Verlauf/Berichte")
SHARED_FOLDER = "Fremdfreigabe Schreibdienst Ambulanz"
SHARED_USER = "p-schreibkraft-ambi"
PROPS = (b'<d:propfind xmlns:d="DAV:" xmlns:o="http://owncloud.org/ns">'
         b'<d:prop><d:resourcetype/><o:fileid/><o:permissions/></d:prop></d:propfind>')
NS = {"d": "DAV:", "o": "http://owncloud.org/ns"}


def request(session, method, url, statuses=(200,), **kwargs):
    target = urljoin(ORIGIN + "/", url)
    if urlsplit(target).scheme != "https" or urlsplit(target).netloc != urlsplit(ORIGIN).netloc:
        raise ValueError("Unexpected cloud origin")
    result = session.request(method, target, timeout=25, allow_redirects=False, **kwargs)
    if result.status_code not in statuses:
        raise RuntimeError(f"{method} {urlsplit(target).path} HTTP {result.status_code}, expected {statuses}")
    return result


def items(session, path):
    seen = set()
    values = []
    while path:
        if path in seen:
            raise ValueError("Graph pagination cycle")
        seen.add(path)
        page = request(session, "GET", path).json()
        # This Graph version omits the value property for empty collections.
        values.extend(page.get("value", []))
        path = page.get("@odata.nextLink")
    return values


def only(values, description):
    if len(values) != 1:
        raise RuntimeError(f"Expected one {description}, found {len(values)}")
    return values[0]


def persist(state):
    temporary = STATE.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n")
    temporary.replace(STATE)


def folder(session, base, path, create=False):
    url = base.rstrip("/") + "/" + quote(path, safe="/")
    response = request(session, "PROPFIND", url, (207, 404), headers={"Depth": "0"}, data=PROPS)
    if create and response.status_code == 404:
        request(session, "MKCOL", url, (201,))
        response = request(session, "PROPFIND", url, (207,), headers={"Depth": "0"}, data=PROPS)
    if response.status_code != 207:
        raise RuntimeError("Missing fixture folder: " + path)
    root = ET.fromstring(response.content)
    if root.find(".//d:resourcetype/d:collection", NS) is None:
        raise ValueError("Expected DAV collection: " + path)
    return {"url": url, "id": root.findtext(".//o:fileid", namespaces=NS),
            "permissions": root.findtext(".//o:permissions", default="", namespaces=NS)}


def grant(session, prefix, kind, recipient_id, role):
    permissions = items(session, prefix + "/permissions")
    for permission in permissions:
        owners = [permission.get("grantedToV2", {})] + permission.get("grantedToIdentitiesV2", [])
        if any(owner.get(kind, {}).get("id") == recipient_id for owner in owners):
            if role not in permission.get("roles", []):
                raise RuntimeError("Existing test grant has a different role")
            return
    body = {"recipients": [{"objectId": recipient_id, "@libre.graph.recipient.type": kind}],
            "roles": [role]}
    request(session, "POST", prefix + "/invite", (200, 201), json=body)


def root_api(drive_id):
    return "/graph/v1beta1/drives/" + quote(drive_id, safe="") + "/root"


def seed(matrix, admin):
    state = json.loads(STATE.read_text()) if STATE.exists() else {"drives": {}}
    projects = items(admin, "/graph/v1.0/drives")
    groups = items(admin, "/graph/v1.0/groups")
    for name, (group, role) in SPACES.items():
        matches = [d for d in projects if d["driveType"] == "project" and d["name"] == name]
        if name in state["drives"]:
            drive = only(matches, name)
            if drive["id"] != state["drives"][name]:
                raise ValueError("Seeded drive identity changed: " + name)
        else:
            if matches:
                raise ValueError("Unmanaged drive name collision: " + name)
            drive = request(admin, "POST", "/graph/v1.0/drives", (201,),
                            json={"name": name, "driveType": "project"}).json()
            state["drives"][name] = drive["id"]
            persist(state)
        group_id = only([g for g in groups if g["displayName"] == group], group)["id"]
        grant(admin, root_api(drive["id"]), "group", group_id, role)
        children = FOLDERS if name == "Klinik" else ("Allgemein", "Allgemein/Unterlagen")
        for path in children:
            folder(admin, drive["root"]["webDavUrl"], path, create=True)
        if name == "Lesemappe":
            archive = folder(admin, drive["root"]["webDavUrl"], "Allgemein/Unterlagen")
            check_test_file(admin, archive["url"], "oc-test-admin", create=True)
    # The directory membership is nested. Check its actual effect before granting
    # the existing subgroup directly to the clinical space on flat LDAP clients.
    nurse = user_session("p-pflege")
    subgroup = only([g for g in groups if g["displayName"] == "OC-Pflege"], "OC-Pflege")
    clinic_root = root_api(state["drives"]["Klinik"])
    if state["drives"]["Klinik"] not in {d["id"] for d in items(nurse, "/graph/v1beta1/me/drives")}:
        grant(admin, clinic_root, "group", subgroup["id"], SPACE_EDITOR)
    state["direct_subgroup_grant"] = any(
        p.get("grantedToV2", {}).get("group", {}).get("id") == subgroup["id"]
        for p in items(admin, clinic_root + "/permissions"))
    persist(state)
    personal = only([d for d in items(admin, "/graph/v1beta1/me/drives") if d["driveType"] == "personal"],
                    "admin personal space")
    shared = folder(admin, personal["root"]["webDavUrl"], SHARED_FOLDER, create=True)
    user = request(user_session(SHARED_USER), "GET", "/graph/v1.0/me").json()
    prefix = ("/graph/v1beta1/drives/" + quote(personal["id"], safe="")
              + "/items/" + quote(shared["id"], safe=""))
    grant(admin, prefix, "user", user["id"], FOLDER_EDITOR)
    state["shared_file_id"] = shared["id"]
    persist(state)


def within(group, sam, groups):
    return sam in groups[group] or any(
        within(child, sam, groups) for child in groups[group] if child in groups)


def check_test_file(session, parent, sam, create):
    body = f"# Synthetische Infrastrukturprüfung\n\nBenutzer: {sam}\nFID: 00142\n".encode()
    url = parent.rstrip("/") + "/" + sam + "-00142.md"
    response = request(session, "GET", url, (200, 404))
    if response.status_code == 404 and create:
        request(session, "PUT", url, (201,), headers={"Content-Type": "text/markdown",
                "If-None-Match": "*"}, data=body)
        response = request(session, "GET", url)
    if response.status_code != 200 or response.content != body:
        raise RuntimeError("Synthetic test content differs: " + sam)


def verify(matrix, create=False):
    state = json.loads(STATE.read_text())
    result = {}
    for sam in sorted(matrix["personas"].values()):
        session = user_session(sam)
        drives = items(session, "/graph/v1beta1/me/drives")
        personal = only([d for d in drives if d["driveType"] == "personal"], sam + " personal space")
        personal_root = folder(session, personal["root"]["webDavUrl"], "")
        check_test_file(session, personal_root["url"], sam, create)
        expected = {name for name, (group, _) in SPACES.items() if within(group, sam, matrix["groups"])}
        visible = {d["name"] for d in drives if d["id"] in state["drives"].values()}
        if visible != expected:
            raise RuntimeError(f"{sam}: expected {sorted(expected)}, found {sorted(visible)}")
        for name in sorted(visible):
            drive = only([d for d in drives if d["id"] == state["drives"][name]], name)
            path = FOLDERS[-1] if name == "Klinik" else "Allgemein/Unterlagen"
            target = folder(session, drive["root"]["webDavUrl"], path)
            editable = "C" in target["permissions"] or "K" in target["permissions"]
            if editable != (SPACES[name][1] == SPACE_EDITOR):
                raise RuntimeError(f"{sam}: DAV permission mismatch for {name}")
            if editable:
                check_test_file(session, target["url"], sam, create)
            if name == "Lesemappe":
                check_test_file(session, target["url"], "oc-test-admin", create=False)
                request(session, "PUT", target["url"] + "/probe-" + str(uuid4()) + ".md",
                        (403,), data=b"Synthetische Rechtepruefung")
        if "Team Ambulanz" not in visible:
            team = quote(state["drives"]["Team Ambulanz"], safe="")
            request(session, "PROPFIND", "/dav/spaces/" + team + "/", (403, 404),
                    headers={"Depth": "0"}, data=PROPS)
        if sam == SHARED_USER:
            shares = items(session, "/graph/v1beta1/me/drive/sharedWithMe")
            entry = only([s for s in shares if s.get("remoteItem", {}).get("id") == state["shared_file_id"]
                          or s.get("id") == state["shared_file_id"]], "explicitly shared folder")
            foreign = folder(session, ORIGIN + "/dav/spaces/" + quote(entry["id"], safe=""), "")
            check_test_file(session, foreign["url"], sam, create)
        result[sam] = {"personal": personal["id"], "projects": sorted(visible)}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seed", "verify"))
    args = parser.parse_args()
    matrix = json.loads((ROOT / "ad-matrix.json").read_text())
    if args.action == "seed":
        with (ROOT / "opencloud/seed.lock").open("a") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            seed(matrix, user_session("oc-test-admin"))
            verify(matrix, create=True)
        print("Managed spaces, folders and grants provisioned.")
    else:
        print(json.dumps(verify(matrix), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
