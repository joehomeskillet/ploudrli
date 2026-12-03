"""Reconcile only the marked Ploudrli synthetic test realm through the Keycloak Admin API."""
import argparse
import json
from pathlib import Path

import requests

STATE = Path("/var/lib/ploudrli-oc-test")
SECRETS = STATE / "secrets"
ADMIN_CA = str(STATE / "trust/keycloak-ca.crt")
ADMIN_ORIGIN = "https://192.168.1.216:19443"
ORIGIN = "https://keycloak.joelduss.xyz"
CA = True
REALM = "ploudrli-test"
CLOUD = "https://opelcoud.joelduss.xyz"
APP = "https://speakr.joelduss.xyz"
OU = "OU=Ploudrli-OpenCloud-Test,DC=int,DC=suedhang,DC=ch"
OWNER = "ploudrli-test-basis"
LDAP_COMPONENT = "org.keycloak.storage.UserStorageProvider"
LDAP_MAPPER = "org.keycloak.storage.ldap.mappers.LDAPStorageMapper"


def checked(session, method, url, **kwargs):
    response = session.request(method, url, timeout=25, allow_redirects=False, **kwargs)
    if not response.ok or response.is_redirect:
        raise RuntimeError(f"Keycloak {method} {url.split('?')[0]} returned {response.status_code}")
    return response


def master():
    values = dict(line.split("=", 1) for line in (SECRETS / "identity.env").read_text().splitlines())
    session = requests.Session()
    session.trust_env = False
    session.verify = ADMIN_CA
    token = checked(session, "POST", ADMIN_ORIGIN + "/realms/master/protocol/openid-connect/token",
                    data={"grant_type": "password", "client_id": "admin-cli",
                          "username": "pld-infra-admin", "password": values["PLD_BOOTSTRAP_PASSWORD"]})
    session.headers["Authorization"] = "Bearer " + token.json()["access_token"]
    return session


class Realm:
    def __init__(self, session, *, create=True):
        self.session = session
        self.base = ADMIN_ORIGIN + "/admin/realms/" + REALM
        response = session.get(self.base, timeout=20)
        if response.status_code == 404:
            if not create:
                raise RuntimeError("Managed test realm does not exist")
            checked(session, "POST", ADMIN_ORIGIN + "/admin/realms", json={
                "realm": REALM, "displayName": "Ploudrli Test", "enabled": True,
                "registrationAllowed": False, "loginWithEmailAllowed": False,
                "resetPasswordAllowed": False, "sslRequired": "all",
                "accessTokenLifespan": 300, "ssoSessionIdleTimeout": 1800,
                "attributes": {"infra.owner": OWNER},
            })
        self.info = checked(session, "GET", self.base).json()
        if self.info.get("attributes", {}).get("infra.owner") != OWNER:
            raise RuntimeError("Test realm name occupied by an unmanaged realm")

    def call(self, method, path, **kwargs):
        return checked(self.session, method, self.base + path, **kwargs)

    def item(self, path, key, body, *, query=None, sub_id="id"):
        entries = self.call("GET", path, params=query or {}).json()
        matches = [row for row in entries if row[key] == body[key]]
        if len(matches) > 1:
            raise RuntimeError(f"Ambiguous {body[key]}")
        if matches:
            for field in ("providerId", "protocolMapper"):
                if field in body and matches[0].get(field) != body[field]:
                    raise RuntimeError(f"Unexpected mapper for {body[key]}")
            item_id = matches[0][sub_id]
            self.call("PUT", path + "/" + item_id, json={**body, sub_id: item_id})
        else:
            resp = self.call("POST", path, json=body)
            item_id = resp.headers["Location"].rstrip("/").split("/")[-1]
        return item_id

    def ldap(self):
        options = {
            "enabled": "true", "vendor": "ad", "editMode": "READ_ONLY", "importEnabled": "true",
            "syncRegistrations": "false", "usernameLDAPAttribute": "sAMAccountName",
            "rdnLDAPAttribute": "cn", "uuidLDAPAttribute": "objectGUID",
            "userObjectClasses": "person,organizationalPerson,user", "connectionUrl": "ldaps://dc01.int.suedhang.ch:636",
            "usersDn": "OU=People," + OU, "bindDn": "CN=oc-kc-reader,OU=Services," + OU,
            "bindCredential": (SECRETS / "ldap-keycloak.password").read_text().strip(),
            "authType": "simple", "searchScope": "2", "pagination": "true", "cachePolicy": "NO_CACHE",
            "connectionPooling": "false", "useTruststoreSpi": "always", "startTls": "false",
            "changedSyncPeriod": "-1", "fullSyncPeriod": "-1",
            "customUserSearchFilter": "(&(objectCategory=person)(!(userAccountControl:1.2.840.113556.1.4.803:=2)))",
        }
        def component(parent, name, provider, typ, config):
            return self.item("/components", "name", {
                "parentId": parent, "name": name, "providerId": provider, "providerType": typ,
                "config": {k: [v] for k, v in config.items()},
            }, query={"parent": parent, "type": typ})
        ldap_id = component(self.info["id"], "suedhang-test-ad", "ldap", LDAP_COMPONENT, options)
        config = {
            "groups.dn": "OU=Groups," + OU, "group.name.ldap.attribute": "cn",
            "group.object.classes": "group", "preserve.group.inheritance": "false",
            "membership.ldap.attribute": "member", "membership.attribute.type": "DN",
            "membership.user.ldap.attribute": "sAMAccountName", "memberof.ldap.attribute": "memberOf",
            "user.roles.retrieve.strategy": "LOAD_GROUPS_BY_MEMBER_ATTRIBUTE_RECURSIVELY",
            "mode": "READ_ONLY", "groups.path": "/", "drop.non.existing.groups.during.sync": "false",
        }
        mapper = component(ldap_id, "suedhang-test-groups", "group-ldap-mapper", LDAP_MAPPER, config)
        self.call("POST", f"/user-storage/{ldap_id}/mappers/{mapper}/sync",
                  params={"direction": "fedToKeycloak"})

    def role(self, name):
        resp = self.session.get(self.base + "/roles/" + name, timeout=15)
        if resp.status_code == 404:
            self.call("POST", "/roles", json={"name": name})
        return self.call("GET", "/roles/" + name).json()

    def clients(self):
        regular = self.role("opencloudUser")
        self.role("opencloudAdmin")
        self.call("POST", "/roles/default-roles-" + REALM + "/composites", json=[regular])
        scope = self.item("/client-scopes", "name", {
            "name": "opencloud-api", "protocol": "openid-connect",
            "attributes": {"include.in.token.scope": "true"},
        })
        audience = {"name": "OpenCloud audience", "protocol": "openid-connect",
                    "protocolMapper": "oidc-audience-mapper", "config": {
                        "included.custom.audience": "opencloud", "access.token.claim": "true",
                        "id.token.claim": "false"}}
        self.item(f"/client-scopes/{scope}/protocol-mappers/models", "name", audience)
        for name, urls, origins, public in (
            ("web", [CLOUD + x for x in ("/", "/oidc-callback.html", "/oidc-silent-redirect.html")], [CLOUD], True),
            ("ploudrli", [APP + "/api/clinic/v1/oidc/keycloak/callback",
                         APP + "/api/clinic/v1/opencloud/connection/callback"], [APP], False),
            ("ploudrli-infra-probe", ["http://127.0.0.1:18255/callback"], [], True),
        ):
            existing = self.call("GET", "/clients", params={"clientId": name}).json()
            prior = next((c for c in existing if c["clientId"] == name), {})
            attrs = {**prior.get("attributes", {}), "pkce.code.challenge.method": "S256",
                     "post.logout.redirect.uris": "+"}
            # New clients open only when the AP admission flow is ready.
            client = {"clientId": name, "protocol": "openid-connect", "enabled": prior.get("enabled", False),
                      "publicClient": public, "authenticationFlowBindingOverrides":
                      prior.get("authenticationFlowBindingOverrides", {}),
                      "standardFlowEnabled": True, "implicitFlowEnabled": False, "directAccessGrantsEnabled": False,
                      "serviceAccountsEnabled": False, "redirectUris": urls, "webOrigins": origins, "attributes": attrs}
            if not public:
                client["secret"] = (SECRETS / "ploudrli-client.secret").read_text().strip()
            client_id = self.item("/clients", "clientId", client, query={"clientId": name})
            scope_kind = "optional-client-scopes" if name == "ploudrli" else "default-client-scopes"
            self.call("PUT", f"/clients/{client_id}/{scope_kind}/{scope}")
            # Migrate our initial direct mapper to the managed scope, on this realm only.
            direct = f"/clients/{client_id}/protocol-mappers/models"
            for mapping in self.call("GET", direct).json():
                if mapping["name"] == "OpenCloud audience" and mapping["protocolMapper"] == "oidc-audience-mapper":
                    self.call("DELETE", direct + "/" + mapping["id"])
            mappers = [
                ("AD UUID", "oidc-usermodel-attribute-mapper", {"user.attribute": "LDAP_ID", "claim.name": "uuid"}),
                ("OpenCloud roles", "oidc-usermodel-realm-role-mapper", {"claim.name": "roles", "multivalued": "true"}),
                ("Test groups", "oidc-group-membership-mapper", {"claim.name": "groups", "full.path": "false"}),
            ]
            for title, mapper, extra in mappers:
                flags = {"access.token.claim": "true", "id.token.claim": "true",
                         "userinfo.token.claim": "true", "jsonType.label": "String", **extra}
                self.item(f"/clients/{client_id}/protocol-mappers/models", "name",
                          {"name": title, "protocol": "openid-connect", "protocolMapper": mapper, "config": flags})

    def grant_setup_role(self):
        users = self.call("GET", "/users", params={"username": "oc-test-admin", "exact": "true"}).json()
        if len(users) != 1 or not users[0].get("federationLink"):
            raise RuntimeError("Dedicated federated oc-test-admin absent")
        record = self.call("GET", "/users/" + users[0]["id"]).json()
        expected = json.loads((STATE / "ad-matrix.json").read_text())["objects"]["oc-test-admin"]["objectGUID"]
        if record.get("attributes", {}).get("LDAP_ID") != [expected]:
            raise RuntimeError("Federated administrator GUID differs from the test AD matrix")
        self.call("POST", f"/users/{users[0]['id']}/role-mappings/realm", json=[self.role("opencloudAdmin")])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clients-only", action="store_true")
    args = parser.parse_args()
    realm = Realm(master())
    realm.clients()
    if not args.clients_only:
        realm.ldap()
        realm.grant_setup_role()
    from client_access import install
    install()
    print("Managed realm and clients ready." if args.clients_only else "Realm, LDAP mapper and setup role ready.")


if __name__ == "__main__":
    main()
