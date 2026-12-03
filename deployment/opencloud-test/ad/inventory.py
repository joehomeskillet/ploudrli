"""Read-only retirement inventory. Never modifies LDAP or the GUID matrix."""
import argparse
import json
import re
import ssl
import uuid

import ldap3
from ldap3.utils.conv import escape_bytes, escape_filter_chars

from seed import RUNTIME, secret_file
from tls import HOST, PUBLIC, checked_tls

BASE = "OU=Ploudrli-OpenCloud-Test,DC=int,DC=suedhang,DC=ch"
MARKER = "Managed by Ploudrli OpenCloud synthetic test fixture"
READER = "oc-ldap-reader"


def selector(name, record, is_group):
    if not re.fullmatch(r"[a-zA-Z0-9-]{1,20}", name):
        return None
    parent = "Groups" if is_group else "Services" if name in {"oc-kc-reader", READER} else "People"
    dn = f"CN={name},OU={parent},{BASE}"
    if record.get("dn", "").casefold() != dn.casefold():
        return None
    try:
        raw = bytes.fromhex(record["guid_raw_hex"])
        guid = str(uuid.UUID(bytes_le=raw))
    except (KeyError, TypeError, ValueError):
        return None
    if record.get("objectGUID") != guid:
        return None
    group_or_user = "group" if is_group else "user"
    query = (f"(&(objectClass={group_or_user})(description={escape_filter_chars(MARKER)})"
             f"(sAMAccountName={escape_filter_chars(name)})(objectGUID={escape_bytes(raw)}))")
    return dn, query


def preview(conn, matrix):
    if matrix.get("base_dn") != BASE:
        raise ValueError("Unexpected matrix base DN")
    matches = []
    omitted = 0
    for name, record in sorted(matrix["objects"].items()):
        selection = selector(name, record, name in matrix["groups"])
        if selection:
            dn, query = selection
            # An exact base-scope read never enumerates unowned children.
            conn.search(dn, query, ldap3.BASE, attributes=["objectGUID"])
            if conn.result["result"] not in (0, 32):
                raise RuntimeError("Inventory lookup failed, LDAP code " + str(conn.result["result"]))
            if (len(conn.entries) == 1 and conn.entries[0].entry_dn.casefold() == dn.casefold()
                    and conn.entries[0].entry_raw_attributes["objectGUID"][0].hex() == record["guid_raw_hex"]):
                matches.append({"dn": dn, "objectGUID": record["objectGUID"]})
                continue
        omitted += 1
    return {"dry_run": True, "matched": len(matches), "omitted": omitted, "objects": matches}


def read_inventory(matrix):
    checked_tls()
    tls = ldap3.Tls(validate=ssl.CERT_REQUIRED, valid_names=[HOST], sni=HOST, ca_certs_file=str(PUBLIC))
    server = ldap3.Server("127.0.0.1", port=1636, use_ssl=True, tls=tls, get_info=ldap3.NONE,
                          connect_timeout=5)
    with ldap3.Connection(server, user=f"CN={READER},OU=Services,{BASE}",
                          password=secret_file(READER).read_text().strip(), read_only=True,
                          auto_bind=True, receive_timeout=10) as conn:
        return preview(conn, matrix)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", required=True)
    parser.parse_args()
    result = read_inventory(json.loads((RUNTIME / "ad-matrix.json").read_text()))
    print(json.dumps(result, indent=2))
    raise SystemExit(2 if result["omitted"] else 0)
