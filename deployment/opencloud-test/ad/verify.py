"""Prove trusted LDAPS, all test logins, GUID byte order and the direct group graph."""
import json
import ssl
import uuid

import ldap3
from ldap3.utils.conv import escape_filter_chars

from seed import RUNTIME, secret_file
from tls import HOST, PUBLIC, checked_tls, verify_net


def main():
    verify_net()
    fp = checked_tls()
    matrix = json.loads((RUNTIME / "ad-matrix.json").read_text())
    objects = matrix["objects"]
    tls = ldap3.Tls(validate=ssl.CERT_REQUIRED, ca_certs_file=str(PUBLIC),
                    valid_names=[HOST], sni=HOST)
    service = ldap3.Server("127.0.0.1", port=1636, use_ssl=True, tls=tls, connect_timeout=5,
                           get_info=ldap3.NONE)
    binds = 0
    readers = {"oc-kc-reader", "oc-ldap-reader"}
    for name in matrix["accounts"]:
        dn = objects[name]["dn"]
        with ldap3.Connection(service, user=dn, password=secret_file(name).read_text().strip(),
                              auto_bind=True, receive_timeout=10, raise_exceptions=True) as conn:
            assert conn.bound
            binds += 1
            if name not in readers:
                continue
            for sam, expected in objects.items():
                conn.search(matrix["base_dn"], "(sAMAccountName=" + escape_filter_chars(sam) + ")",
                            attributes=["objectGUID", "member", "allowedAttributesEffective"])
                if len(conn.entries) != 1:
                    raise RuntimeError("Unexpected lookup result for " + sam)
                row = conn.entries[0]
                guid = bytes(row.entry_raw_attributes["objectGUID"][0])
                if str(uuid.UUID(bytes_le=guid)) != expected["objectGUID"] or guid.hex() != expected["guid_raw_hex"]:
                    raise RuntimeError("GUID mismatch")
                if sam in matrix["groups"]:
                    expected_dns = {objects[k]["dn"].casefold() for k in matrix["groups"][sam]}
                    actual_dns = {v.decode().casefold() for v in row.entry_raw_attributes.get("member", [])}
                    if actual_dns != expected_dns:
                        raise RuntimeError("Membership mismatch")
                if sam not in readers and row.entry_raw_attributes.get("allowedAttributesEffective"):
                    raise RuntimeError("Reader has writable fixture attributes")
            print("Read-only fixture lookups and membership validated:", name)
    print(json.dumps({"trusted_ldaps": HOST, "leaf_sha256": fp, "binds": binds,
                      "personas": len(matrix["personas"]), "groups": len(matrix["groups"]),
                      "guid_objects_per_reader": len(objects)}))


if __name__ == "__main__":
    main()
