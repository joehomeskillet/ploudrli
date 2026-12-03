"""Run only inside the named Samba test container, using its local management API."""
import json
import sys
import uuid

import ldb
from samba.auth import system_session
from samba.param import LoadParm
from samba.samdb import SamDB

BASE = "DC=int,DC=suedhang,DC=ch"
OU = "OU=Ploudrli-OpenCloud-Test," + BASE
TAG = "Managed by Ploudrli OpenCloud synthetic test fixture"
PEOPLE = "OU=People," + OU
SERVICES = "OU=Services," + OU
GROUP_BASE = "OU=Groups," + OU

PERSONAS = {
    "assistenzaerztin": "p-assistenzaerztin", "chefarzt": "p-chefarzt",
    "psychologe": "p-psychologin", "pflege": "p-pflege",
    "sozialarbeit": "p-sozialarbeit", "schreibkraft": "p-schreibkraft",
    "leitung_schreibdienst": "p-leitung-sd", "klinik_it": "p-klinik-it",
    "datenschutz": "p-datenschutz", "psychologe_ambulant": "p-psychologin-biel",
    "arzt_ambulant": "p-arzt-ambi", "schreibkraft_ambulant": "p-schreibkraft-ambi",
}
ADDITIONAL_PEOPLE = {
    "fachstelle_anmeldung_beratung": ("p-anmeldung-beratung", "Lea", "Guggisberg"),
    "tagesklinik": ("p-tagesklinik", "Elena", "Marti"),
    "klinikapotheke": ("p-klinikapotheke", "Florian", "Egger"),
    "marketing_ci_ux": ("p-marketing", "Vera", "Aeschlimann"),
    "technischer_dienst": ("p-techn-dienst", "Silvan", "Zbinden"),
    "sicherheitsbeauftragter": ("p-sicherheit", "Adrian", "Moser"),
    "leitung_technischer_dienst_hausdienst": ("p-leitung-td-hd", "Martin", "Künzi"),
    "hausdienst": ("p-hausdienst", "Selina", "Widmer"),
    "ceo": ("p-ceo", "Andreas", "Ammann"),
    "gl_mitglied": ("p-gl-mitglied", "Corinne", "Loosli"),
    "hr": ("p-hr", "Joëlle", "Aebi"),
    "controlling": ("p-controlling", "Nils", "Bärtschi"),
    "leitung_hotellerie": ("p-ltg-hotellerie", "Nathalie", "Lüthi"),
    "qualitaetsmanagement": ("p-qm", "Eva", "Stettler"),
    "empfang": ("p-empfang", "Fabian", "Bühler"),
    "sporttherapie": ("p-sporttherapie", "Lars", "Blaser"),
    "kunsttherapie": ("p-kunsttherapie", "Mirjam", "Wenger"),
    "buchhaltung": ("p-buchhaltung", "Yvonne", "Maurer"),
    "sahag_arbeitsintegration": ("p-sahag-arbeit", "Pascal", "Imhof"),
    "patientenadministration": ("p-patientenadmin", "Ramona", "Jakob"),
    "kueche": ("p-kueche", "Tobias", "Gasser"),
}
# Only these five additions join the original clinical group. The application
# group command also checks the independently versioned persona roster.
CLINICAL_PERSONAS = set(PERSONAS) | {
    "fachstelle_anmeldung_beratung", "tagesklinik", "klinikapotheke", "sporttherapie", "kunsttherapie",
}
PERSONAS.update({role: sam for role, (sam, _, _) in ADDITIONAL_PEOPLE.items()})
PERSON_NAMES = {sam: (given, family) for sam, given, family in ADDITIONAL_PEOPLE.values()}
READERS = ["oc-kc-reader", "oc-ldap-reader"]
ADMIN = "oc-test-admin"
MAIN = ["p-chefarzt", "p-assistenzaerztin", "p-psychologin", "p-sozialarbeit",
        "p-schreibkraft", "p-leitung-sd"]
GROUPS = {
    "OC-Pflege": ["p-pflege"],
    "OC-Klinik": MAIN + ["OC-Pflege"],
    "OC-Hauptklinik": MAIN + ["p-pflege"],
    "OC-Ambulanz": ["p-leitung-sd", "p-chefarzt", "p-arzt-ambi",
                    "p-psychologin-biel", "p-schreibkraft-ambi"],
    "OC-Lesemappe": ["p-datenschutz"],
}


def checked_directory():
    lp = LoadParm()
    lp.load_default()
    db = SamDB(session_info=system_session(), lp=lp)
    if str(db.domain_dn()).lower() != BASE.lower() or lp.get("netbios name").upper() != "DC01":
        raise ValueError("Unexpected directory")
    return db


def app_groups(req):
    """Manage just the two direct global security groups of the test personas."""
    from samba.dsdb import GTYPE_SECURITY_GLOBAL_GROUP
    db = checked_directory()
    apply = req["mode"] == "apply"
    identifiers = req["guids"]
    desired = req["targets"]
    if (req["sams"] != PERSONAS or set(identifiers) != set(PERSONAS)
            or set(desired) != {"AP-OpenCloud", "AP-Ploudrli"}
            or set(desired["AP-OpenCloud"]) != set(PERSONAS)
            or set(desired["AP-Ploudrli"]) != CLINICAL_PERSONAS):
        raise ValueError("Unexpected persona roster")

    def read(dn, object_class):
        row = db.search(base=dn, scope=ldb.SCOPE_BASE,
                        attrs=["description", "objectClass", "objectGUID", "sAMAccountName",
                               "groupType", "member", "userAccountControl", "primaryGroupID"])[0]
        if (str(row.dn).casefold() != dn.casefold() or object_class.encode() not in row["objectClass"]
                or list(row.get("description", [])) != [TAG.encode()]):
            raise ValueError("Unmanaged test record")
        return row

    def guid(row):
        return str(uuid.UUID(bytes_le=bytes(row["objectGUID"][0])))

    def user(sam, parent):
        row = read(f"CN={sam},{parent}", "user")
        if (str(row["sAMAccountName"][0]) != sam or int(row["userAccountControl"][0]) & 2
                or int(row["primaryGroupID"][0]) != 513):
            raise ValueError("Unexpected test identity")
        return row

    groups, changes, live_people = {}, [], {}
    account_names = {**PERSONAS, ADMIN: ADMIN}
    db.transaction_start()
    try:
        for dn in (OU, PEOPLE, SERVICES, GROUP_BASE):
            read(dn, "organizationalUnit")
        for persona, sam in PERSONAS.items():
            row = user(sam, PEOPLE)
            if guid(row) != identifiers[persona]:
                raise ValueError("Test user GUID mismatch")
            live_people[str(row.dn).casefold()] = persona
        operator = user(ADMIN, PEOPLE)
        if guid(operator) != req["operator_guid"]:
            raise ValueError("Technical operator GUID differs from the current AD seed")
        live_people[str(operator.dn).casefold()] = ADMIN
        service = user("oc-ldap-reader", SERVICES)
        for name, members in sorted(desired.items()):
            expected = set(members) | ({ADMIN} if name == "AP-Ploudrli" else set())
            dn = f"CN={name},{GROUP_BASE}"
            matches = db.search(base=BASE, expression="(sAMAccountName=%s)" % ldb.binary_encode(name),
                                attrs=["distinguishedName"])
            if matches and (len(matches) != 1 or str(matches[0].dn).casefold() != dn.casefold()):
                raise ValueError("Existing group outside managed OU")
            if not matches:
                changes.append({"create": name})
                if apply:
                    db.newgroup(name, groupou=GROUP_BASE[:-len(BASE)-1], description=TAG,
                                grouptype=GTYPE_SECURITY_GLOBAL_GROUP)
            group = read(dn, "group") if matches or apply else None
            if group is not None and (int(group["groupType"][0]) & 0xffffffff) != GTYPE_SECURITY_GLOBAL_GROUP:
                raise ValueError("Not a global security group")
            def observed(row):
                if row is None:
                    return set()
                current = {str(m).casefold() for m in row.get("member", [])}
                if not current <= live_people.keys():
                    raise ValueError("Foreign members in test group")
                return {live_people[m] for m in current}
            actual = observed(group)
            if actual - expected:
                raise ValueError("Unexpected members in test group")
            missing = sorted(expected - actual)
            if missing:
                changes.append({"add_to": name, "persona_ids": [p for p in missing if p != ADMIN],
                                "technical_sAMAccountNames": [ADMIN] if ADMIN in missing else []})
                if apply:
                    db.add_remove_group_members(name, [account_names[p] for p in missing],
                                                member_types=["user"], member_base_dn=PEOPLE)
                    actual = observed(read(dn, "group"))
            if apply and actual != expected:
                raise ValueError("Membership readback differs from target")
            groups[name] = {"dn": dn, "objectGUID": guid(group) if group is not None else None,
                            "groupType": int(group["groupType"][0]) if group is not None else None,
                            "persona_ids": sorted(actual - {ADMIN}),
                            "technical_sAMAccountNames": [ADMIN] if ADMIN in actual else [],
                            "sAMAccountNames": sorted(account_names[p] for p in actual)}
        result = {"groups": groups, "changes": changes,
                  "technical_operator": {"sAMAccountName": ADMIN, "objectGUID": guid(operator), "dn": str(operator.dn)},
                  "excluded_bind_account": {"sAMAccountName": "oc-ldap-reader", "objectGUID": guid(service),
                                            "dn": str(service.dn), "member_of_either_app_group": False}}
        if apply:
            db.transaction_commit()
        else:
            db.transaction_cancel()
        return result
    except Exception:
        db.transaction_cancel()
        raise


def process(req):
    if "operation" in req:
        if req["operation"] != "app-groups" or req["mode"] not in {"apply", "dry-run"}:
            raise ValueError("Unknown directory operation")
        return app_groups(req)
    db = checked_directory()
    accounts = list(PERSONAS.values()) + [ADMIN] + READERS
    records = {}
    changes = []
    apply = req["mode"] == "apply"
    db.transaction_start()
    try:
        for dn in (OU, PEOPLE, SERVICES, GROUP_BASE):
            matches = db.search(base=BASE, expression="(distinguishedName=%s)" % ldb.binary_encode(dn), attrs=["description"])
            if matches:
                if str(matches[0].get("description", [""])[0]) != TAG:
                    raise ValueError("Unmanaged OU")
            else:
                changes.append("create " + dn.split(",", 1)[0])
                if apply:
                    db.create_ou(ldb.Dn(db, dn), description=TAG)

        for sam in accounts + list(GROUPS):
            group = sam in GROUPS
            parent = GROUP_BASE if group else SERVICES if sam in READERS else PEOPLE
            dn = "CN=" + sam + "," + parent
            rows = db.search(base=BASE, expression="(sAMAccountName=%s)" % ldb.binary_encode(sam),
                             attrs=["objectGUID", "description", "objectClass", "member"])
            if rows:
                if len(rows) != 1 or str(rows[0].dn).casefold() != dn.casefold() or str(rows[0]["description"][0]) != TAG:
                    raise ValueError("Foreign account or group collision: " + sam)
                if (b"group" if group else b"user") not in rows[0]["objectClass"]:
                    raise ValueError("Unexpected object type")
            else:
                changes.append("create " + sam)
                if apply:
                    rel = parent[:-len(BASE)-1]
                    if group:
                        db.newgroup(sam, groupou=rel, description=TAG)
                    else:
                        given, family = PERSON_NAMES.get(sam, ("Test", sam))
                        db.newuser(sam, req["passwords"][sam], useusernameascn=True, userou=rel,
                                   givenname=given, surname=family, description=TAG,
                                   mailaddress=sam + "@ploudrli.invalid")
                    rows = db.search(base=dn, scope=ldb.SCOPE_BASE, attrs=["objectGUID", "member"])
            info = {"dn": dn}
            if rows:
                raw = bytes(rows[0]["objectGUID"][0])
                info.update(objectGUID=str(uuid.UUID(bytes_le=raw)), guid_raw_hex=raw.hex())
                if group:
                    info["members"] = [str(x) for x in rows[0].get("member", [])]
            records[sam] = info

        for name, expected in GROUPS.items():
            current = {x.casefold() for x in records[name].get("members", [])}
            desired = {records[s]["dn"].casefold() for s in expected}
            if current - desired:
                raise ValueError("Unexpected existing member in " + name)
            missing = [s for s in expected if records[s]["dn"].casefold() not in current]
            if missing:
                changes.append("members " + name)
                if apply:
                    db.add_remove_group_members(name, missing)
            if apply:
                records[name]["members"] = expected
        if apply:
            db.transaction_commit()
        else:
            db.transaction_cancel()
    except Exception:
        db.transaction_cancel()
        raise
    return {"changes": changes, "accounts": accounts, "base_dn": OU, "personas": PERSONAS,
            "groups": GROUPS, "objects": records}


if __name__ == "__main__":
    try:
        print(json.dumps(process(json.load(sys.stdin)), ensure_ascii=False))
    except Exception as error:
        print("Fixture rejected: " + type(error).__name__, file=sys.stderr)
        sys.exit(1)
