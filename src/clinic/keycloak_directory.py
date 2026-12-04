"""Read-only Keycloak directory of AD-federated groups.

The realm is fixed by ``PLOUDRLI_KEYCLOAK_ISSUER``. A separate service account
(``PLOUDRLI_KEYCLOAK_DIRECTORY_CLIENT_ID`` and
``PLOUDRLI_KEYCLOAK_DIRECTORY_CLIENT_SECRET_FILE``) obtains a client-credentials
token from that realm. Group identity is the Keycloak group UUID returned by
the Admin API: ``GET /admin/realms/{realm}/groups``,
``GET /admin/realms/{realm}/groups/{id}/children``,
``GET /admin/realms/{realm}/users/{id}/groups`` (brief representation, paged)
and ``GET /admin/realms/{realm}/groups/{id}/members`` (full representation,
paged). The stable person id is the AD objectGUID in the ``LDAP_ID`` attribute.
A user without that id is omitted. Names and e-mail are not lookup keys.
Provider failures raise ``KeycloakDirectoryError`` and carry no response body.

https://www.keycloak.org/docs-api/latest/rest-api/index.html
"""

from __future__ import annotations

import json
import os
from contextlib import contextmanager
from pathlib import Path
from typing import TypedDict
from urllib.parse import urlencode, urlsplit, urlunsplit
from uuid import UUID

import requests

# Children default to 10 when ``max`` is omitted; ask for a full page and stop
# only on an empty page so a server cap cannot truncate the list silently.
_PAGE = 100
_MAX_PAGES = 21
_MAX_DEPTH = 8
_MAX_REQUESTS = 128
_MAX_BODY = 256 * 1024
_TIMEOUT = (3, 8)
_MISSING = object()
# A brief member row has none of these. Stopping there avoids treating a stripped page as "nobody".
_FULL_MARKERS = ("attributes", "requiredActions", "disableableCredentialTypes", "notBefore", "federationLink")


class KeycloakDirectoryError(Exception):
    """The directory could not be read. The message is the public code only."""

    def __init__(self) -> None:
        super().__init__("directory_unavailable")


class DirectoryPerson(TypedDict):
    """One AD-federated person. ``id`` is the objectGUID, never the e-mail."""

    id: str
    account: str
    display_name: str
    email: str | None
    enabled: bool


class _QuietSession(requests.Session):
    def get_redirect_target(self, response: requests.Response) -> None:
        # requests reads a redirect body even when allow_redirects is false.
        return None


class _Budget:
    def __init__(self) -> None:
        self.left = _MAX_REQUESTS

    def take(self) -> None:
        if self.left <= 0:
            raise KeycloakDirectoryError()
        self.left -= 1


class _Conn:
    def __init__(self, http: requests.Session, budget: _Budget, admin: str,
                 headers: dict[str, str], verify: str | bool) -> None:
        self.http = http
        self.budget = budget
        self.admin = admin
        self.headers = headers
        self.verify = verify


def list_groups() -> list[dict[str, str]]:
    """Return each visible group as ``{id, name, path}`` with the Keycloak UUID."""
    with _connection() as conn:
        seen: set[str] = set()
        found: list[dict[str, str]] = []

        def walk(url: str, depth: int) -> None:
            pending: list[str] = []
            for group, count in _paginate(conn, url, counts=True):
                if group["id"] in seen:
                    raise KeycloakDirectoryError()
                seen.add(group["id"])
                found.append(group)
                if _has_children(count):
                    if depth >= _MAX_DEPTH:
                        raise KeycloakDirectoryError()
                    pending.append(group["id"])
            for group_id in pending:
                walk(f"{conn.admin}/groups/{group_id}/children", depth + 1)

        walk(f"{conn.admin}/groups", 0)
        return found


def groups_for_subject(subject: str) -> set[str]:
    """Return Keycloak group UUIDs for one user id. The subject is not a name or e-mail."""
    user_id = _uuid(subject)
    if user_id is None:
        raise KeycloakDirectoryError()
    with _connection() as conn:
        found: set[str] = set()
        url = f"{conn.admin}/users/{user_id}/groups"
        for group, _count in _paginate(conn, url, counts=False):
            if group["id"] in found:
                raise KeycloakDirectoryError()
            found.add(group["id"])
        return found


def group_members(group_id: str) -> list[DirectoryPerson]:
    """Return federated members of one group id. Users without an AD objectGUID are omitted."""
    stable = _uuid(group_id)
    if stable is None:
        raise KeycloakDirectoryError()
    with _connection() as conn:
        url = f"{conn.admin}/groups/{stable}/members"
        rows: list[DirectoryPerson] = []
        seen: set[str] = set()
        offset = 0
        for _page in range(_MAX_PAGES):
            # Full representation: brief rows omit LDAP_ID and would look like an empty group.
            query = urlencode({"briefRepresentation": "false", "first": str(offset), "max": str(_PAGE)})
            batch = _json(conn.http, conn.budget, "GET", f"{url}?{query}", conn.verify, conn.headers, None, list)
            if not batch:
                return rows
            if len(batch) > _PAGE:
                raise KeycloakDirectoryError()
            for row in batch:
                member = _member(row)
                if member is None:
                    continue
                if member["id"] in seen:
                    raise KeycloakDirectoryError()
                seen.add(member["id"])
                rows.append(member)
            offset += len(batch)
        raise KeycloakDirectoryError()


@contextmanager
def _connection():
    token_url, admin, verify, client_id, secret = _settings()
    budget = _Budget()
    plain = {"Accept": "application/json", "Accept-Encoding": "identity"}
    with _QuietSession() as http:
        http.trust_env = False
        http.max_redirects = 0
        issued = _json(http, budget, "POST", token_url, verify, plain, {
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": secret,
        }, dict)
        token = _access_token(issued)
        yield _Conn(http, budget, admin, {**plain, "Authorization": "Bearer " + token}, verify)


def _settings() -> tuple[str, str, str | bool, str, str]:
    issuer = _env("PLOUDRLI_KEYCLOAK_ISSUER")
    client_id = _env("PLOUDRLI_KEYCLOAK_DIRECTORY_CLIENT_ID")
    secret_file = _env("PLOUDRLI_KEYCLOAK_DIRECTORY_CLIENT_SECRET_FILE")
    if client_id is None or not client_id.isascii() or any(char in client_id for char in "/?#& \r\n"):
        raise KeycloakDirectoryError()
    if not 1 <= len(client_id) <= 255:
        raise KeycloakDirectoryError()
    token_url, admin = _endpoints(issuer)
    return token_url, admin, _verify(), client_id, _secret(secret_file)


def _env(name: str) -> str | None:
    value = os.environ.get(name)
    if not isinstance(value, str) or not value or value != value.strip() or "\x00" in value:
        return None
    return value


def _verify() -> str | bool:
    ca_file = os.environ.get("PLOUDRLI_KEYCLOAK_CA_FILE")
    if ca_file is None or ca_file == "":
        return True
    if ca_file != ca_file.strip() or "\x00" in ca_file or len(ca_file) > 4096:
        raise KeycloakDirectoryError()
    try:
        usable = Path(ca_file).is_file()
    except OSError:
        usable = False
    if not usable:
        raise KeycloakDirectoryError()
    return ca_file


def _secret(path: str | None) -> str:
    raw = b""
    if path is not None and len(path) <= 4096:
        try:
            file = Path(path)
            size = file.stat().st_size
            if file.is_file() and 0 < size <= 4096:
                raw = file.read_bytes()
        except OSError:
            raw = b""
    secret = ""
    if 0 < len(raw) <= 4096:
        try:
            secret = raw.decode("ascii").strip()
        except UnicodeError:
            secret = ""
    if not secret or any(char in secret for char in "\r\n\x00"):
        raise KeycloakDirectoryError()
    return secret


def _label(value: str, *, limit: int) -> bool:
    cleaned = value.replace("-", "").replace("_", "").replace(".", "")
    return value.isascii() and 1 <= len(value) <= limit and cleaned.isalnum() and ".." not in value


def _endpoints(issuer: str | None) -> tuple[str, str]:
    parsed = None
    if issuer is not None and len(issuer) <= 512 and "\\" not in issuer:
        try:
            parsed = urlsplit(issuer)
            host = parsed.hostname
            port = parsed.port
        except ValueError:
            parsed = None
            host = None
            port = None
    else:
        host = None
        port = None
    loopback = host in {"localhost", "127.0.0.1"}
    if (parsed is None or host is None or parsed.scheme not in {"https", "http"} or parsed.query
            or parsed.fragment or parsed.username or parsed.password or not _label(host, limit=253)
            or (parsed.scheme == "http" and not loopback) or port == 0):
        raise KeycloakDirectoryError()
    path = parsed.path[:-1] if parsed.path.endswith("/") else parsed.path
    pieces = path.split("/")
    if (len(pieces) < 3 or pieces[0] != "" or pieces[-2] != "realms"
            or any(not _label(piece, limit=64) or piece in {".", ".."} for piece in pieces[1:])):
        raise KeycloakDirectoryError()
    realm = pieces[-1]
    prefix = "/".join(pieces[1:-2])
    head = f"/{prefix}" if prefix else ""
    netloc = host if port is None else f"{host}:{port}"
    token_path = f"{head}/realms/{realm}/protocol/openid-connect/token"
    token = urlunsplit((parsed.scheme, netloc, token_path, "", ""))
    admin = urlunsplit((parsed.scheme, netloc, f"{head}/admin/realms/{realm}", "", ""))
    return token, admin


def _json(http, budget, method, url, verify, headers, data, expect):
    budget.take()
    failed = False
    value = None
    try:
        with http.request(method, url, data=data, headers=headers, timeout=_TIMEOUT, verify=verify,
                          allow_redirects=False, stream=True) as response:
            encoding = response.headers.get("Content-Encoding", "identity").lower()
            media = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            redirected = response.status_code != 200 or response.history or response.is_redirect
            if redirected or encoding != "identity" or media != "application/json":
                failed = True
            else:
                body = bytearray()
                for chunk in response.iter_content(8192):
                    if not chunk:
                        continue
                    body.extend(chunk)
                    if len(body) > _MAX_BODY:
                        failed = True
                        break
                if not failed:
                    try:
                        value = json.loads(body)
                    except ValueError:
                        failed = True
    except requests.RequestException:
        failed = True
    if failed or not isinstance(value, expect):
        raise KeycloakDirectoryError()
    return value


def _access_token(payload: dict) -> str:
    token = payload.get("access_token")
    kind = payload.get("token_type")
    if (not isinstance(token, str) or not isinstance(kind, str) or kind.lower() != "bearer"
            or not 1 <= len(token) <= 8192 or not token.isascii() or any(char in token for char in "\r\n \x00")):
        raise KeycloakDirectoryError()
    return token


def _paginate(conn: _Conn, url: str, *, counts: bool) -> list[tuple[dict[str, str], object]]:
    rows: list[tuple[dict[str, str], object]] = []
    offset = 0
    for _page in range(_MAX_PAGES):
        fields = {"briefRepresentation": "true", "first": str(offset), "max": str(_PAGE)}
        if counts:
            fields["subGroupsCount"] = "true"
        query = urlencode(fields)
        batch = _json(conn.http, conn.budget, "GET", f"{url}?{query}", conn.verify, conn.headers, None, list)
        if not batch:
            return rows
        if len(batch) > _PAGE:
            raise KeycloakDirectoryError()
        for row in batch:
            rows.append((_group(row), row.get("subGroupCount", _MISSING) if isinstance(row, dict) else _MISSING))
        offset += len(batch)
    raise KeycloakDirectoryError()


def _has_children(count: object) -> bool:
    if count is _MISSING:
        return True
    if type(count) is not int or count < 0:
        raise KeycloakDirectoryError()
    return count > 0


def _group(row: object) -> dict[str, str]:
    if not isinstance(row, dict):
        raise KeycloakDirectoryError()
    group_id = _uuid(row.get("id"))
    name = row.get("name")
    path = row.get("path")
    if (group_id is None or not isinstance(name, str) or not isinstance(path, str)
            or not 1 <= len(name) <= 255 or not 2 <= len(path) <= 2048 or "/" in name
            or name in {".", ".."} or any(ord(char) < 32 for char in name + path)
            or not path.startswith("/") or path.split("/")[-1] != name):
        raise KeycloakDirectoryError()
    return {"id": group_id, "name": name, "path": path}


def _member(row: object) -> DirectoryPerson | None:
    if not isinstance(row, dict) or not any(key in row for key in _FULL_MARKERS):
        raise KeycloakDirectoryError()
    ldap_id = _ldap_id(row.get("attributes"))
    if ldap_id is None:
        return None
    username = row.get("username")
    enabled = row.get("enabled")
    if (not isinstance(username, str) or not 1 <= len(username) <= 255
            or any(ord(char) < 32 for char in username) or type(enabled) is not bool):
        raise KeycloakDirectoryError()
    return {"id": ldap_id, "account": username, "display_name": _display_name(row, username),
            "email": _mail(row.get("email")), "enabled": enabled}


def _ldap_id(attributes: object) -> str | None:
    if attributes is None:
        return None
    if not isinstance(attributes, dict):
        raise KeycloakDirectoryError()
    raw = attributes.get("LDAP_ID")
    if raw is None:
        return None
    if not isinstance(raw, list) or len(raw) != 1:
        raise KeycloakDirectoryError()
    return _uuid(raw[0])


def _display_name(row: dict, username: str) -> str:
    parts: list[str] = []
    for key in ("firstName", "lastName"):
        value = row.get(key)
        if value is None or value == "":
            continue
        if not isinstance(value, str) or any(ord(char) < 32 for char in value):
            raise KeycloakDirectoryError()
        parts.append(value)
    name = " ".join(parts) if parts else username
    if not 1 <= len(name) <= 255 or any(ord(char) < 32 for char in name):
        raise KeycloakDirectoryError()
    return name


def _mail(value: object) -> str | None:
    """Keep a plain address for a later explicit confirmation. It is never the person id."""
    if (not isinstance(value, str) or not 1 <= len(value) <= 320
            or any(ord(char) < 32 or char.isspace() for char in value)):
        return None
    return value


def _uuid(value: object) -> str | None:
    if not isinstance(value, str) or len(value) != 36:
        return None
    try:
        parsed = UUID(value)
    except ValueError:
        return None
    canonical = str(parsed)
    if value.lower() != canonical:
        return None
    return canonical
