"""Keycloak group directory: paged Admin reads, fail closed, redacted errors."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import pytest

from src.clinic import keycloak_directory as directory
from src.clinic.keycloak_directory import KeycloakDirectoryError, group_members, groups_for_subject, list_groups

PARENT = "11111111-1111-4111-8111-111111111111"
OTHER = "55555555-5555-4555-8555-555555555555"
FLAT = "66666666-6666-4666-8666-666666666666"
CHILD_A = "22222222-2222-4222-8222-222222222222"
CHILD_B = "33333333-3333-4333-8333-333333333333"
CHILD_C = "44444444-4444-4444-8444-444444444444"
USER = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
GUID_A = "99999999-9999-4999-8999-999999999999"
GUID_B = "88888888-8888-4888-8888-888888888888"
KC_A = "abababab-abab-4bab-8bab-abababababab"
KC_B = "cdcdcdcd-cdcd-4dcd-8dcd-cdcdcdcdcdcd"
KC_LOCAL = "efefefef-efef-4fef-8fef-efefefefefef"
KC_BAD = "12121212-1212-4121-8121-121212121212"
SECRET = "directory-client-secret"
LOGIN_SECRET = "login-secret-must-stay-unused"
TOKEN = "directory-access-token"
LEAK = "LEAKED-BODY-SECRET"


def _group(group_id, name, children):
    return {
        "id": group_id,
        "name": name,
        "path": f"/{name}" if "/" not in name else name,
        "subGroupCount": children,
        "attributes": {"mail": ["LEAKED-MAIL"]},
    }


TOP = (
    _group(PARENT, "AP Ploudrli", 3),
    _group(OTHER, "Sekretariat", 0),
    _group(FLAT, "Aerzte", 0),
)
CHILDREN = (
    {**_group(CHILD_A, "Tag", 0), "path": "/AP Ploudrli/Tag"},
    {**_group(CHILD_B, "Nacht", 0), "path": "/AP Ploudrli/Nacht"},
    {**_group(CHILD_C, "Pool", 0), "path": "/AP Ploudrli/Pool"},
)
MEMBERSHIP = (CHILDREN[0], CHILDREN[2], TOP[1])


def _person(kc_id, username, ldap_id, *, email=None, enabled=True, first="Ada", last="Beispiel"):
    row = {
        "id": kc_id, "username": username, "enabled": enabled, "requiredActions": [],
        "disableableCredentialTypes": [], "notBefore": 0, "credentials": [{"value": LEAK}],
        "attributes": {},
    }
    if first != "":
        row["firstName"] = first
    if last != "":
        row["lastName"] = last
    if email is not None:
        row["email"] = email
    if ldap_id is not None:
        row["attributes"]["LDAP_ID"] = [ldap_id]
    return row


MEMBERS = (
    _person(KC_LOCAL, "local-only", None, email="local@example.invalid"),
    _person(KC_BAD, "bad-id", "not-a-guid", email="bad@example.invalid"),
    _person(KC_A, "a-account", GUID_A, email="person@example.invalid"),
    _person(KC_B, "b-account", GUID_B, email=None, enabled=False, first="", last=""),
)


def _slice(rows, query):
    first = int(query.get("first", ["0"])[0])
    size = int(query.get("max", ["100"])[0])
    return list(rows[first:first + size])


class _Realm:
    def __init__(self):
        self.requests = []
        self.mode = "ok"
        self.loop_n = 0
        self.missing_user = False
        self.missing_group = False


@pytest.fixture
def realm(monkeypatch, tmp_path):
    state = _Realm()
    secret = tmp_path / "directory-secret"
    secret.write_text(SECRET + "\n")
    login_secret = tmp_path / "login-secret"
    login_secret.write_text(LOGIN_SECRET + "\n")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def _record(self):
            length = int(self.headers.get("Content-Length", "0") or 0)
            body = self.rfile.read(length) if length else b""
            state.requests.append((self.command, self.path, body, self.headers.get("Authorization")))

        def _send(self, status, payload, location=None):
            raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
            self.send_response(status)
            if location:
                self.send_header("Location", location)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_POST(self):
            self._record()
            if state.mode == "redirect":
                self._send(302, LEAK.encode(), f"http://127.0.0.1:{server.server_address[1]}/steal?leak={LEAK}")
                return
            if state.mode == "down":
                self._send(503, {"error_description": LEAK})
                return
            self._send(200, {"access_token": TOKEN, "token_type": "Bearer", "expires_in": 60})

        def do_GET(self):
            self._record()
            if state.mode == "redirect":
                self._send(302, LEAK.encode(), f"http://127.0.0.1:{server.server_address[1]}/steal?leak={LEAK}")
                return
            if state.mode == "admin-down":
                self._send(500, {"error": LEAK, "access_token": "LEAKED-TOKEN"})
                return
            if state.mode == "loop":
                size = int(parse_qs(urlsplit(self.path).query).get("max", ["1"])[0])
                batch = []
                for _item in range(size):
                    state.loop_n += 1
                    group_id = f"{state.loop_n:08x}-0000-4000-8000-000000000000"
                    batch.append(_group(group_id, f"G{state.loop_n}", 0))
                self._send(200, batch)
                return
            path = urlsplit(self.path).path
            query = parse_qs(urlsplit(self.path).query)
            if path == "/admin/realms/klinik/groups":
                self._send(200, _slice(TOP, query))
            elif path == f"/admin/realms/klinik/groups/{PARENT}/children":
                self._send(200, _slice(CHILDREN, query))
            elif path == f"/admin/realms/klinik/users/{USER}/groups":
                if state.missing_user:
                    self._send(404, {"error": LEAK})
                else:
                    self._send(200, _slice(MEMBERSHIP, query))
            elif path.startswith("/admin/realms/klinik/groups/") and path.endswith("/members"):
                self._members(query)
            else:
                self._send(404, {"error": LEAK})

        def _members(self, query):
            if state.mode == "brief-members":
                self._send(200, [{"id": KC_A, "username": "a-account", "enabled": True,
                                  "email": "person@example.invalid"}])
                return
            if state.mode == "duplicate-member":
                self._send(200, [
                    _person(KC_A, "a-account", GUID_A, email="person@example.invalid"),
                    _person(KC_B, "a-again", GUID_A, email="person@example.invalid"),
                ])
                return
            if state.mode == "members-loop":
                size = int(query.get("max", ["1"])[0])
                batch = []
                for _item in range(size):
                    state.loop_n += 1
                    batch.append(_person(
                        f"{state.loop_n:08x}-0000-4000-8000-000000000000",
                        f"u{state.loop_n}",
                        f"{state.loop_n:08x}-1111-4111-8111-111111111111",
                    ))
                self._send(200, batch)
                return
            if state.missing_group:
                self._send(404, {"error": LEAK})
                return
            self._send(200, _slice(MEMBERS, query))

        def do_PUT(self):
            self._record()
            self._send(403, {"error": LEAK})

        def do_DELETE(self):
            self._record()
            self._send(403, {"error": LEAK})

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ISSUER", f"http://127.0.0.1:{port}/realms/klinik")
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_DIRECTORY_CLIENT_ID", "ploudrli-directory")
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_DIRECTORY_CLIENT_SECRET_FILE", str(secret))
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_CLIENT_ID", "ploudrli-login")
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_CLIENT_SECRET_FILE", str(login_secret))
    monkeypatch.delenv("PLOUDRLI_KEYCLOAK_CA_FILE", raising=False)
    monkeypatch.setattr(directory, "_PAGE", 2)
    yield state
    server.shutdown()
    server.server_close()


def _queries(state, suffix):
    return [parse_qs(urlsplit(path).query) for method, path, _body, _auth in state.requests
            if method == "GET" and urlsplit(path).path.endswith(suffix)]


def test_list_groups_pages_hierarchy_without_user_list_or_login_secret(realm):
    found = list_groups()
    assert found == [
        {"id": PARENT, "name": "AP Ploudrli", "path": "/AP Ploudrli"},
        {"id": OTHER, "name": "Sekretariat", "path": "/Sekretariat"},
        {"id": FLAT, "name": "Aerzte", "path": "/Aerzte"},
        {"id": CHILD_A, "name": "Tag", "path": "/AP Ploudrli/Tag"},
        {"id": CHILD_B, "name": "Nacht", "path": "/AP Ploudrli/Nacht"},
        {"id": CHILD_C, "name": "Pool", "path": "/AP Ploudrli/Pool"},
    ]
    assert all(set(row) == {"id", "name", "path"} for row in found)
    assert "LEAKED-MAIL" not in json.dumps(found)
    group_pages = _queries(realm, "/groups")
    assert [item["first"] for item in group_pages] == [["0"], ["2"], ["3"]]
    assert all(item["max"] == ["2"] and item["briefRepresentation"] == ["true"] for item in group_pages)
    assert all(item["subGroupsCount"] == ["true"] for item in group_pages)
    child_pages = _queries(realm, "/children")
    assert [item["first"] for item in child_pages] == [["0"], ["2"], ["3"]]
    methods = [method for method, path, _body, _auth in realm.requests]
    paths = [path for _method, path, _body, _auth in realm.requests]
    assert methods == ["POST", "GET", "GET", "GET", "GET", "GET", "GET"]
    assert not any(path.rstrip("/").endswith("/users") or "/members" in path or "search=" in path for path in paths)
    post = realm.requests[0]
    assert post[1] == "/realms/klinik/protocol/openid-connect/token"
    assert SECRET.encode() in post[2] and b"client_id=ploudrli-directory" in post[2]
    assert LOGIN_SECRET.encode() not in post[2] and b"ploudrli-login" not in post[2]
    assert all(auth == f"Bearer {TOKEN}" for method, _path, _body, auth in realm.requests if method == "GET")
    assert all(SECRET not in path and LOGIN_SECRET not in path for _method, path, _body, _auth in realm.requests)


def test_groups_for_subject_pages_stable_ids(realm):
    assert groups_for_subject(USER) == {CHILD_A, CHILD_C, OTHER}
    pages = _queries(realm, f"/users/{USER}/groups")
    assert [item["first"] for item in pages] == [["0"], ["2"], ["3"]]
    assert all("search" not in item and "email" not in item and "username" not in item
               and "subGroupsCount" not in item for item in pages)
    assert all(not path.rstrip("/").endswith("/users") and "/members" not in path
               for _method, path, _body, _auth in realm.requests)


def test_unknown_subject_and_names_make_no_request(realm):
    before = len(realm.requests)
    for subject in ("person@klinik.example", "anna", "../users", "", USER + "/groups"):
        with pytest.raises(KeycloakDirectoryError, match="^directory_unavailable$"):
            groups_for_subject(subject)
    assert realm.requests[before:] == []


def test_missing_user_is_not_an_empty_membership(realm):
    realm.missing_user = True
    with pytest.raises(KeycloakDirectoryError, match="^directory_unavailable$") as caught:
        groups_for_subject(USER)
    assert caught.value.__cause__ is None and caught.value.__context__ is None
    assert LEAK not in f"{caught.value} {caught.value!r}"
    assert [method for method, _path, _body, _auth in realm.requests] == ["POST", "GET"]


def test_service_outage_fails_closed(monkeypatch, tmp_path):
    secret = tmp_path / "directory-secret"
    secret.write_text(SECRET)
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ISSUER", "http://127.0.0.1:9/realms/klinik")
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_DIRECTORY_CLIENT_ID", "ploudrli-directory")
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_DIRECTORY_CLIENT_SECRET_FILE", str(secret))
    with pytest.raises(KeycloakDirectoryError, match="^directory_unavailable$") as caught:
        list_groups()
    assert caught.value.__cause__ is None and caught.value.__context__ is None
    assert "127.0.0.1" not in str(caught.value) and SECRET not in str(caught.value)


def test_http_failure_is_redacted_and_not_retried(realm):
    realm.mode = "admin-down"
    with pytest.raises(KeycloakDirectoryError, match="^directory_unavailable$") as caught:
        list_groups()
    text = f"{caught.value} {caught.value!r} {caught.value.args}"
    assert LEAK not in text and "LEAKED-TOKEN" not in text and SECRET not in text
    assert caught.value.__cause__ is None and caught.value.__context__ is None
    assert [method for method, _path, _body, _auth in realm.requests] == ["POST", "GET"]


def test_redirect_is_not_followed_and_location_is_redacted(realm):
    realm.mode = "redirect"
    with pytest.raises(KeycloakDirectoryError, match="^directory_unavailable$") as caught:
        list_groups()
    assert LEAK not in f"{caught.value} {caught.value!r}"
    assert caught.value.__context__ is None
    assert [path for _method, path, _body, _auth in realm.requests] == ["/realms/klinik/protocol/openid-connect/token"]


def test_full_pages_stop_at_the_request_cap(realm, monkeypatch):
    monkeypatch.setattr(directory, "_MAX_PAGES", 3)
    realm.mode = "loop"
    with pytest.raises(KeycloakDirectoryError):
        list_groups()
    gets = [path for method, path, _body, _auth in realm.requests if method == "GET"]
    assert len(gets) == 3
    assert realm.loop_n == 6


def test_incomplete_configuration_fails_closed(monkeypatch, tmp_path):
    monkeypatch.delenv("PLOUDRLI_KEYCLOAK_ISSUER", raising=False)
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_DIRECTORY_CLIENT_ID", "ploudrli-directory")
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_DIRECTORY_CLIENT_SECRET_FILE", str(tmp_path / "missing"))
    with pytest.raises(KeycloakDirectoryError, match="^directory_unavailable$"):
        list_groups()
    secret = tmp_path / "directory-secret"
    secret.write_text(SECRET)
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ISSUER", "http://keycloak.example/realms/klinik")
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_DIRECTORY_CLIENT_SECRET_FILE", str(secret))
    with pytest.raises(KeycloakDirectoryError, match="^directory_unavailable$"):
        list_groups()
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ISSUER", "https://keycloak.example/realms/klinik")
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_CA_FILE", str(tmp_path / "missing.pem"))
    with pytest.raises(KeycloakDirectoryError, match="^directory_unavailable$"):
        list_groups()


def test_group_members_pages_stable_ad_ids_and_drops_the_rest(realm):
    found = group_members(CHILD_A)
    assert found == [
        {"id": GUID_A, "account": "a-account", "display_name": "Ada Beispiel",
         "email": "person@example.invalid", "enabled": True},
        {"id": GUID_B, "account": "b-account", "display_name": "b-account", "email": None, "enabled": False},
    ]
    text = json.dumps(found)
    assert LEAK not in text and KC_A not in text and "local-only" not in text and "not-a-guid" not in text
    assert "person@example.invalid" not in {row["id"] for row in found}
    pages = _queries(realm, "/members")
    assert [item["first"] for item in pages] == [["0"], ["2"], ["4"]]
    assert all(item["max"] == ["2"] and item["briefRepresentation"] == ["false"] for item in pages)
    assert all("subGroupsCount" not in item and "search" not in item and "email" not in item for item in pages)
    methods = [method for method, _path, _body, _auth in realm.requests]
    assert methods == ["POST", "GET", "GET", "GET"]
    assert all(urlsplit(path).path.endswith(f"/groups/{CHILD_A}/members")
               for method, path, _body, _auth in realm.requests if method == "GET")
    post = realm.requests[0]
    assert SECRET.encode() in post[2] and LOGIN_SECRET.encode() not in post[2]
    assert all(auth == f"Bearer {TOKEN}" for method, _path, _body, auth in realm.requests if method == "GET")


def test_group_members_rejects_a_brief_page_a_duplicate_and_a_missing_group(realm):
    realm.mode = "brief-members"
    with pytest.raises(KeycloakDirectoryError, match="^directory_unavailable$") as caught:
        group_members(CHILD_A)
    assert LEAK not in f"{caught.value} {caught.value!r}" and caught.value.__cause__ is None
    realm.mode = "duplicate-member"
    realm.requests.clear()
    with pytest.raises(KeycloakDirectoryError, match="^directory_unavailable$"):
        group_members(CHILD_A)
    realm.mode = "ok"
    realm.missing_group = True
    realm.requests.clear()
    with pytest.raises(KeycloakDirectoryError, match="^directory_unavailable$") as missing:
        group_members(CHILD_A)
    assert LEAK not in f"{missing.value} {missing.value!r}"
    before = len(realm.requests)
    for group_id in ("person@klinik.example", "AP-Ploudrli", "", CHILD_A + "/members"):
        with pytest.raises(KeycloakDirectoryError, match="^directory_unavailable$"):
            group_members(group_id)
    assert realm.requests[before:] == []


def test_group_members_stops_at_the_page_cap(realm, monkeypatch):
    monkeypatch.setattr(directory, "_MAX_PAGES", 3)
    realm.mode = "members-loop"
    with pytest.raises(KeycloakDirectoryError):
        group_members(CHILD_A)
    gets = [path for method, path, _body, _auth in realm.requests if method == "GET"]
    assert len(gets) == 3
    assert realm.loop_n == 6
    assert all("briefRepresentation=false" in path for path in gets)
