"""Install the two AP admission checks on the three managed OIDC test clients."""
import argparse
import json
import time
from urllib.parse import quote

from configure_realm import LDAP_COMPONENT, LDAP_MAPPER, OWNER, STATE, Realm, master

GROUPS = {"AP-Ploudrli": ("ploudrli",), "AP-OpenCloud": ("web", "ploudrli-infra-probe")}
MARK = OWNER + ":app-admission:v1"
DENIED = "Dieses Konto hat keine Freigabe für diese Testanwendung."
FLOWS = "/authentication/flows"
ADMIN = "oc-test-admin"
MAX_SESSION = 900


def one(items, **fields):
    hits = [x for x in items if all(x.get(k) == v for k, v in fields.items())]
    if len(hits) != 1:
        raise RuntimeError(f"Expected exactly one managed object with {fields}")
    return hits[0]


def children(realm, alias):
    url = FLOWS + "/" + quote(alias, safe="") + "/executions"
    return url, [x for x in realm.call("GET", url).json() if x["level"] == 0]


def execution(realm, parent, *, provider=None, alias=None, order, requirement, config=None):
    path, rows = children(realm, parent)
    field, value = ("providerId", provider) if provider else ("displayName", alias)
    hits = [x for x in rows if x.get(field) == value]
    if not hits:
        if alias:
            realm.call("POST", path + "/flow", json={"alias": alias, "type": "basic-flow",
                       "description": MARK, "priority": order})
        else:
            realm.call("POST", path + "/execution", json={"provider": provider, "priority": order})
        _, rows = children(realm, parent)
    row = one(rows, **{field: value})
    if row["priority"] != order:
        raise RuntimeError(f"Flow order drift at {parent}/{value}")
    if row["requirement"] != requirement:
        realm.call("PUT", path, json={**row, "requirement": requirement})
    config_id = row.get("authenticationConfig")
    if config is None and config_id:
        raise RuntimeError(f"Unexpected authenticator config in {parent}/{value}")
    if config is not None:
        wanted = {"alias": parent + "-" + value, "config": config}
        if config_id:
            current = realm.call("GET", "/authentication/config/" + config_id).json()
            if current["config"] != config:
                raise RuntimeError(f"Authenticator config drift in {parent}/{value}")
        else:
            realm.call("POST", "/authentication/executions/" + row["id"] + "/config", json=wanted)


def assert_order(realm, parent, expected):
    _, rows = children(realm, parent)
    observed = [r.get("providerId") or r["displayName"] for r in rows]
    if observed != expected:
        raise RuntimeError(f"Unmanaged, missing or misordered executions in {parent}")


def copy_browser(realm, src, dest):
    """Preserve stock cookie, forms, OTP and the stock authenticator settings."""
    _, rows = children(realm, src)
    names = []
    for index, row in enumerate(rows):
        slot = {"order": row["priority"], "requirement": row["requirement"]}
        if row.get("authenticationFlow"):
            child = dest + "-s" + str(index)
            execution(realm, dest, alias=child, **slot)
            copy_browser(realm, row["displayName"], child)
            names.append(child)
        else:
            cfg = row.get("authenticationConfig")
            options = realm.call("GET", "/authentication/config/" + cfg).json()["config"] if cfg else None
            execution(realm, dest, provider=row["providerId"], config=options, **slot)
            names.append(row["providerId"])
    assert_order(realm, dest, names)


def make_flow(realm, group, role):
    alias = "managed-" + group.lower()
    roots = realm.call("GET", FLOWS).json()
    if not any(r["alias"] == alias for r in roots):
        realm.call("POST", FLOWS, json={"alias": alias, "description": MARK,
                   "providerId": "basic-flow", "topLevel": True, "builtIn": False})
    root = one(realm.call("GET", FLOWS).json(), alias=alias, description=MARK, topLevel=True, builtIn=False)
    auth, policy = alias + "-login", alias + "-check"
    execution(realm, alias, alias=auth, order=10, requirement="REQUIRED")
    copy_browser(realm, "browser", auth)
    execution(realm, alias, alias=policy, order=20, requirement="CONDITIONAL")
    execution(realm, policy, provider="conditional-user-role", order=10, requirement="REQUIRED",
              config={"condUserRole": role, "negate": "true"})
    execution(realm, policy, provider="deny-access-authenticator", order=20, requirement="REQUIRED",
              config={"denyErrorMessage": DENIED})
    assert_order(realm, policy, ["conditional-user-role", "deny-access-authenticator"])
    assert_order(realm, alias, [auth, policy])
    return root["id"]


def install():
    realm = Realm(master(), create=False)
    if realm.info["browserFlow"] != "browser":
        raise RuntimeError("Default realm browser flow differs from reviewed baseline")
    matrix = json.loads((STATE / "ad-matrix.json").read_text())
    # The two groups are materialised by the existing read-only LDAP mapper.
    ldap = one(realm.call("GET", "/components", params={"parent": realm.info["id"], "type": LDAP_COMPONENT}).json(),
               name="suedhang-test-ad", providerId="ldap")
    mapper = one(realm.call("GET", "/components", params={"parent": ldap["id"], "type": LDAP_MAPPER}).json(),
                 name="suedhang-test-groups", providerId="group-ldap-mapper")
    realm.call("POST", f"/user-storage/{ldap['id']}/mappers/{mapper['id']}/sync", params={"direction": "fedToKeycloak"})
    groups = {g: one(realm.call("GET", "/groups", params={"search": g, "exact": "true"}).json(), path="/" + g)
              for g in GROUPS}
    admin = one(realm.call("GET", "/users", params={"username": ADMIN, "exact": "true"}).json(), username=ADMIN)
    admin = realm.call("GET", "/users/" + admin["id"]).json()
    if (admin.get("federationLink") != ldap["id"] or
            admin.get("attributes", {}).get("LDAP_ID") != [matrix["objects"][ADMIN]["objectGUID"]]):
        raise RuntimeError("Unexpected technical administrator identity")
    assigned = realm.call("GET", f"/users/{admin['id']}/role-mappings/realm").json()
    one(assigned, name="opencloudAdmin")
    offline = one(realm.call("GET", "/client-scopes").json(), name="offline_access")
    applied = {}
    for group, names in GROUPS.items():
        role_name = "admit-" + group.lower()
        roles = realm.call("GET", "/roles", params={"search": role_name}).json()
        if not any(r["name"] == role_name for r in roles):
            realm.call("POST", "/roles", json={"name": role_name, "description": MARK})
        role = one([realm.call("GET", "/roles/" + role_name).json()], name=role_name, description=MARK)
        realm.call("POST", f"/groups/{groups[group]['id']}/role-mappings/realm", json=[role])
        if group == "AP-OpenCloud":
            realm.call("POST", f"/users/{admin['id']}/role-mappings/realm", json=[role])
        direct_users = realm.call("GET", "/roles/" + role_name + "/users", params={"max": 2}).json()
        direct_groups = realm.call("GET", "/roles/" + role_name + "/groups", params={"max": 2}).json()
        if ({u["id"] for u in direct_users} != ({admin["id"]} if group == "AP-OpenCloud" else set())
                or [g["id"] for g in direct_groups] != [groups[group]["id"]]):
            raise RuntimeError(f"Unexpected additional grant of the managed admission role {role_name}")
        flow = make_flow(realm, group, role_name)
        for name in names:
            client = one(realm.call("GET", "/clients", params={"clientId": name}).json(), clientId=name)
            path = "/clients/" + client["id"]
            overrides = client.get("authenticationFlowBindingOverrides", {})
            if overrides not in ({}, {"browser": flow}):
                raise RuntimeError(f"Unmanaged flow already bound to {name}")
            if (not client["standardFlowEnabled"] or any(client.get(k) for k in
                ("implicitFlowEnabled", "serviceAccountsEnabled", "directAccessGrantsEnabled"))):
                raise RuntimeError(f"Unexpected authentication grants for {name}")
            if "offline_access" in client.get("defaultClientScopes", []):
                raise RuntimeError(f"Unexpected default offline grant for {name}")
            if "offline_access" in client.get("optionalClientScopes", []):
                realm.call("DELETE", path + "/optional-client-scopes/" + offline["id"])
            if realm.call("GET", path + "/offline-session-count").json()["count"]:
                raise RuntimeError(f"Resolve existing offline sessions for {name} before binding")
            attrs = client.get("attributes", {})
            first = not overrides
            desired = {**attrs, "use.refresh.tokens": "true", "client.session.max.lifespan": str(MAX_SESSION)}
            if first or attrs != desired:
                realm.call("PUT", path, json={"clientId": name, "enabled": True, "authenticationFlowBindingOverrides":
                           {"browser": flow}, "attributes": desired,
                           "notBefore": max(client.get("notBefore", 0), int(time.time()) + 1)})
            check = realm.call("GET", path).json()
            if (check["authenticationFlowBindingOverrides"] != {"browser": flow}
                    or check["attributes"].get("use.refresh.tokens") != "true"
                    or check["attributes"].get("client.session.max.lifespan") != str(MAX_SESSION)
                    or "offline_access" in check.get("optionalClientScopes", [])):
                raise RuntimeError(f"Admission binding failed for {name}")
            applied[name] = {"group": group, "flow": "managed-" + group.lower(), "max_client_session": MAX_SESSION,
                             "legacy_not_before": check["notBefore"], "technical_admin": group == "AP-OpenCloud"}
    return applied


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", required=True, action="store_true", help="Configure only this test realm")
    parser.parse_args()
    print(json.dumps(install(), indent=2))
