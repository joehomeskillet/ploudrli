"""Acceptance T-053 and T-082 through T-087.

Synthetic signer and a loopback OIDC stub only. Lab gap: echter Entra-Tenant.
"""

import json
import logging
import os
import re
import socket
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Barrier
from time import time
from urllib.parse import parse_qs, urlsplit

import pytest
from flask import Flask, jsonify
from flask_login import LoginManager, current_user, login_user
from flask_wtf.csrf import CSRFProtect, generate_csrf
from joserfc import jwt
from joserfc.jwk import RSAKey
from werkzeug.serving import make_server

from src.app import app as main_app
from src.app import db
from src.clinic import entra, entra_link_intent as intents, identity
from src.clinic import models as clinic_models
from src.clinic import workflow as clinic_workflow
from src.clinic.entra_transport import EntraTransport
from src.clinic.import_source_config import ClinicImportSourceConfig
from src.clinic.import_source_config import create_tables as import_tables
from src.clinic.models import (
    ClinicAudioRevision, ClinicContextRevision, ClinicDictation, ClinicOriginal,
    ClinicRelease, ClinicTranscriptRevision,
)
from src.clinic.routes_identity_providers import BASE, IdentityProvidersApi
from src.models import Recording, User

PASSWORD = "synthetic local passphrase 16"
REPLACEMENT = "synthetic replacement phrase 94"
TENANT = "11111111-2222-3333-4444-555555555555"
CLIENT = "cccccccc-0000-1111-2222-333333333333"
ISSUER = f"https://login.microsoftonline.com/{TENANT}/v2.0"
OID = "aaaaaaaa-0000-0000-0000-000000000001"
OTHER_OID = "aaaaaaaa-0000-0000-0000-000000000002"
ACCESS = "synthetic-access-token-t084"
SECRET = "client-secret-value-9f3a"
CHROMIUM = Path(
    "/root/.cache/ms-playwright/chromium_headless_shell-1248/"
    "chrome-headless-shell-linux64/chrome-headless-shell"
)
STORAGE_JS = """async () => {
  const dump = (store) => { const out = {}; for (let i = 0; i < store.length; i += 1)
    out[store.key(i)] = store.getItem(store.key(i)); return out; };
  const databases = indexedDB.databases ? (await indexedDB.databases()).map((row) => row.name) : [];
  const cacheNames = window.caches ? await window.caches.keys() : [];
  return {local: dump(localStorage), session: dump(sessionStorage), cookie: document.cookie,
          href: location.href, databases, cacheNames, text: document.body.innerText};
}"""
LOGIN_JS = """async () => {
  const csrf = await (await fetch('/test-csrf', {credentials: 'same-origin'})).json();
  const response = await fetch('/api/clinic/v1/identity/providers/entra/login', {
    method: 'POST', credentials: 'same-origin',
    headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf.csrf}, body: '{}'
  });
  return {status: response.status, body: await response.json()};
}"""


@pytest.fixture(scope="module")
def key():
    return RSAKey.generate_key(2048, {"kid": "k1", "use": "sig"})


@pytest.fixture(scope="module")
def password_hash():
    return identity.hash_password(PASSWORD)


@pytest.fixture(autouse=True)
def tables():
    with main_app.app_context():
        identity.create_tables()
        entra.create_tables()
        intents.create_tables()
    yield


def _tag():
    return uuid.uuid4().hex[:8]


def _config():
    return entra.EntraConfig(
        True, TENANT, CLIENT, allowed_issuer=ISSUER,
        redirect_uri="https://clinic.example.invalid/callback",
    )


def _user(password_hash, *, policy="local_only", admin=False, ident=False, email=None):
    with main_app.app_context():
        suffix = _tag()
        row = User(
            username=f"acc15{suffix}", email=email or f"{suffix}@example.invalid",
            password=password_hash, is_admin=admin,
        )
        db.session.add(row)
        db.session.flush()
        db.session.add(identity.ClinicAccountPolicy(
            user_id=row.id, status="active", login_policy=policy, is_identity_admin=ident,
        ))
        db.session.commit()
        return row.id, row.username, row.email


def _counts():
    with main_app.app_context():
        return User.query.count(), entra.ClinicExternalIdentity.query.count()


def _csrf(client):
    page = client.get("/login")
    if page.status_code == 200:
        return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.get_data(as_text=True))[1]
    return client.get("/api/csrf-token").json["csrf_token"]


def _api(config, exchange):
    application = Flask("acc15-" + _tag())
    application.config.update(
        TESTING=True, SECRET_KEY="synthetic-test-key", WTF_CSRF_ENABLED=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SQLALCHEMY_DATABASE_URI=main_app.config["SQLALCHEMY_DATABASE_URI"],
    )
    db.init_app(application)
    CSRFProtect(application)

    def load(uid):
        base, _, version = str(uid).partition(":")
        user = db.session.get(User, int(base))
        return user if user and (user.session_version or 0) == int(version or 0) else None

    LoginManager(application).user_loader(load)

    @application.get("/test-session/<int:uid>")
    def browser_session(uid):
        login_user(db.session.get(User, uid))
        return jsonify(csrf=generate_csrf())

    @application.get("/test-csrf")
    def anonymous_csrf():
        return jsonify(csrf=generate_csrf())

    @application.get("/test-whoami")
    def whoami():
        return jsonify(user_id=current_user.id if current_user.is_authenticated else None)

    application.register_blueprint(IdentityProvidersApi(config, exchange).blueprint)
    return application


class Idp:
    """In-process synthetic signer. A repeated code after a committed login is refused."""

    def __init__(self, config, key):
        self.config, self.key, self.signer = config, key, key
        self.sub, self.oid, self.overrides, self.calls = "synthetic-sub", OID, {}, 0
        self.used, self.consume = set(), False

    def __call__(self, pending, code):
        if self.consume and (not code or code in self.used):
            raise entra.EntraStateError("code_replayed")
        self.calls += 1
        if self.consume:
            self.used.add(code)
        claims = dict(
            iss=self.config.allowed_issuer, aud=self.config.client_id, tid=self.config.tenant_id,
            sub=self.sub, oid=self.oid, nonce=pending.nonce, exp=int(time()) + 120,
            email="person@example.invalid",
        )
        claims.update(self.overrides)
        if self.overrides.get("nonce") is None and "nonce" in self.overrides:
            claims.pop("nonce", None)
        return jwt.encode({"alg": "RS256", "kid": "k1"}, claims, self.signer), {"keys": [self.key.as_dict(private=False)]}


def _session(application, uid=None):
    client = application.test_client()
    path = f"/test-session/{uid}" if uid else "/test-csrf"
    return client, {"X-CSRF-Token": client.get(path).json["csrf"]}


def _state(response):
    return parse_qs(urlsplit(response.json["authorization_url"]).query)["state"][0]


def _exchange(config, key, subject, oid, email="person@example.invalid"):
    def exchange(pending):
        claims = dict(
            iss=config.allowed_issuer, aud=config.client_id, tid=config.tenant_id,
            sub=subject, oid=oid, nonce=pending.nonce, exp=int(time()) + 120, email=email,
        )
        token = jwt.encode({"alg": "RS256", "kid": "k1"}, claims, key)
        return token, {"keys": [key.as_dict(private=False)]}
    return exchange


def _absent(blob, secrets):
    for label, secret in secrets:
        assert secret and secret not in blob, label


class _Grab(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.lines = []

    def emit(self, record):
        self.lines.append(self.format(record))


class Loopback(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        path = urlsplit(self.path).path
        self.server.hits.append(("GET", path))
        if path.endswith("/.well-known/openid-configuration"):
            return self._send(self.server.metadata)
        if path.endswith("/discovery/v2.0/keys"):
            return self._send(self.server.jwks)
        if path.endswith("/oauth2/v2.0/authorize"):
            query = parse_qs(urlsplit(self.path).query)
            self.server.nonce = query["nonce"][0]
            location = f"{query['redirect_uri'][0]}?code={self.server.code}&state={query['state'][0]}"
            self.send_response(302)
            self.send_header("Location", location)
            self.end_headers()
            return
        self._send({"error": "unexpected"}, 404)

    def do_POST(self):
        path = urlsplit(self.path).path
        self.server.hits.append(("POST", path))
        form = parse_qs(self.rfile.read(int(self.headers.get("Content-Length", "0"))).decode())
        if not path.endswith("/oauth2/v2.0/token"):
            return self._send({"error": "unexpected"}, 404)
        code = form.get("code", [""])[0]
        if code in self.server.used_codes:
            return self._send({"error": "invalid_grant"}, 400)
        self.server.used_codes.add(code)
        self.server.posted_secret = form.get("client_secret", [""])[0]
        self.server.posted_verifier = form.get("code_verifier", [""])[0]
        claims = dict(
            iss=self.server.issuer, aud=self.server.client_id, tid=self.server.tenant,
            sub=self.server.sub, oid=self.server.oid, nonce=self.server.nonce,
            exp=int(time()) + 300, email="linked@example.invalid",
        )
        token = jwt.encode({"alg": "RS256", "kid": "k1"}, claims, self.server.key)
        self.server.last_token = token
        self._send({"id_token": token, "access_token": self.server.access_token})

    def _send(self, payload, status=200):
        raw = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def _serve(httpd):
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def _stop(*servers):
    for server in servers:
        server.shutdown()
        server.server_close()


def test_t053_email_match_does_not_link_and_entra_only_password_fallback_is_blocked(password_hash, key, monkeypatch):
    """T-053: no e-mail takeover; entra_only password and hidden admin reset stay closed."""
    monkeypatch.setitem(main_app.config, "WTF_CSRF_ENABLED", True)
    config, idp = _config(), Idp(_config(), key)
    application = _api(config, idp)
    admin, _, _ = _user(password_hash, admin=True, ident=True)
    linked, _, shared = _user(password_hash, policy="local_and_entra", email=f"shared-{_tag()}@example.invalid")
    entra_only, entra_name, _ = _user(password_hash, policy="entra_only", admin=True)
    plain, _, _ = _user(password_hash, policy="entra_only")
    local_id, local_name, _ = _user(password_hash, policy="local_only")
    with main_app.app_context():
        entra.create_link(config, linked, subject="sub-a", created_by=admin, object_id=OID)
        before = _counts()
        entra_hash = db.session.get(User, entra_only).password
        plain_hash = db.session.get(User, plain).password
    idp.sub, idp.overrides = "sub-b", {"email": shared, "preferred_username": shared}
    stranger, headers = _session(application)
    started = stranger.post(BASE + "/entra/login", headers=headers)
    denied = stranger.get(BASE + "/entra/callback", query_string={"state": _state(started), "code": "c-b"})
    assert denied.status_code == 403
    assert stranger.get("/test-whoami").json == {"user_id": None}
    owner, owner_headers = _session(application, linked)
    unapproved = owner.post(BASE + "/entra/link/start", headers=owner_headers, json={"request_id": 1, "password": PASSWORD})
    assert unapproved.status_code in (400, 403)
    assert _counts() == before
    entra_client = main_app.test_client()
    posted = entra_client.post("/login", data={"login_id": entra_name, "password": PASSWORD, "csrf_token": _csrf(entra_client)})
    assert posted.status_code == 200
    with entra_client.session_transaction() as state:
        assert state.get("_user_id") is None
    sneak = main_app.test_client()
    token = _csrf(sneak)
    with sneak.session_transaction() as state:
        state["_user_id"] = str(entra_only)
        state["clinic_provider"] = "local"
        state["clinic_security_version"] = 0
        state["clinic_reauth_at"] = time()
    changed = sneak.post("/change_password", json={
        "current_password": PASSWORD, "new_password": REPLACEMENT, "confirm_password": REPLACEMENT,
    }, headers={"X-CSRFToken": token, "Accept": "application/json"})
    assert changed.status_code == 403 and changed.json["code"] == "local_password_not_permitted"
    with main_app.app_context():
        admin_name = db.session.get(User, admin).username
    admin_client = main_app.test_client()
    assert admin_client.post("/login", data={
        "login_id": admin_name, "password": PASSWORD, "csrf_token": _csrf(admin_client),
    }).status_code == 302
    token = admin_client.get("/api/csrf-token").json["csrf_token"]
    for target in (entra_only, plain):
        hidden = admin_client.put(
            f"/admin/users/{target}", json={"password": REPLACEMENT, "expected_version": 1},
            headers={"X-CSRFToken": token, "Accept": "application/json"},
        )
        assert hidden.status_code == 400 and hidden.json["code"] == "use_recovery_code"
    form_reset = admin_client.put(
        f"/admin/users/{plain}", data={"password": PASSWORD, "expected_version": "1"},
        headers={"X-CSRFToken": token},
    )
    assert form_reset.status_code == 400
    for target, allowed in ((entra_only, "admin_recovery_forbidden"), (plain, "recovery_not_permitted")):
        issued = admin_client.put(
            f"/admin/users/{target}", json={"issue_recovery": True, "expected_version": 1},
            headers={"X-CSRFToken": token, "Accept": "application/json"},
        )
        assert issued.status_code == 403 and issued.json["code"] == allowed
    with main_app.app_context():
        assert db.session.get(User, entra_only).password == entra_hash
        assert db.session.get(User, plain).password == plain_hash
        assert identity.ClinicLocalRecovery.query.filter(identity.ClinicLocalRecovery.user_id.in_((entra_only, plain))).count() == 0
        assert _counts() == before
    local_client = main_app.test_client()
    assert local_client.post("/login", data={
        "login_id": local_name, "password": PASSWORD, "csrf_token": _csrf(local_client),
    }).status_code == 302
    assert local_client.get("/account").status_code == 200
    with local_client.session_transaction() as state:
        assert state.get("_user_id") == str(local_id)


def test_t082_disabled_entra_fails_closed_and_local_login_still_works(password_hash, key, monkeypatch):
    """T-082: no SSO control, no redirect, no network, no side effect; local login works."""
    monkeypatch.setitem(main_app.config, "WTF_CSRF_ENABLED", True)
    monkeypatch.setenv("ENABLE_SSO", "true")
    monkeypatch.setenv("SSO_DISCOVERY_URL", "https://auth.example.invalid/discovery")
    local_id, local_name, _ = _user(password_hash)
    before = _counts()
    page = main_app.test_client().get("/login")
    text = page.get_data(as_text=True)
    assert page.status_code == 200
    for needle in ("login.microsoftonline.com", "/auth/sso", "/identity/providers/entra", "Mit Klinikkonto"):
        assert needle not in text
    assert 'name="password"' in text
    for method, path in (("GET", "/auth/sso/login"), ("GET", "/auth/sso/callback"), ("POST", "/auth/sso/link"), ("POST", "/auth/sso/unlink")):
        assert all(rule.rule != path for rule in main_app.url_map.iter_rules())
        assert main_app.test_client().open(path, method=method).status_code == 404

    def boom(*_args, **_kwargs):
        raise AssertionError("network access")

    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)
    client, headers = _session(_api(entra.EntraConfig(), lambda *_args: boom()))
    calls = [
        client.post(BASE + "/entra/login", headers=headers),
        client.get(BASE + "/entra/callback", query_string={"state": "forged", "code": "forged"}),
        client.post(BASE + "/entra/link/start", headers=headers, json={"request_id": 1, "password": PASSWORD}),
    ]
    assert [(item.status_code, item.json["code"]) for item in calls] == [(422, "CAPABILITY_UNAVAILABLE")] * 3
    pending = entra.PendingLogin("s" * 43, "n" * 43, "v" * 43, int(time()))
    with pytest.raises(entra.EntraDisabled):
        entra.complete_login(entra.EntraConfig(), pending, returned_state=pending.state, id_token="x", jwks={"keys": []})
    with pytest.raises(entra.EntraDisabled):
        entra.begin_authorization(entra.EntraConfig())
    assert _counts() == before
    local_client = main_app.test_client()
    assert local_client.post("/login", data={
        "login_id": local_name, "password": PASSWORD, "csrf_token": _csrf(local_client),
    }).status_code == 302
    assert local_client.get("/account").status_code == 200
    with local_client.session_transaction() as state:
        assert state.get("_user_id") == str(local_id)


def test_t083_each_forged_claim_state_and_replay_is_blocked(password_hash, key):
    """T-083: issuer, audience, tenant, signature, nonce, state, expiry and code replay."""
    config, idp = _config(), Idp(_config(), key)
    application = _api(config, idp)
    user, _, _ = _user(password_hash, policy="local_and_entra")
    with main_app.app_context():
        db.session.add(entra.ClinicExternalIdentity(
            user_id=user, issuer=config.allowed_issuer, tenant_id=TENANT,
            subject="synthetic-sub", object_id=OID, created_by=user,
        ))
        db.session.commit()
        before = _counts()
    forgeries = [
        ("issuer", {"iss": "https://login.microsoftonline.com/other/v2.0"}),
        ("audience", {"aud": "another-client"}),
        ("tenant", {"tid": "99999999-2222-3333-4444-555555555555"}),
        ("nonce", {"nonce": "forged-nonce"}),
        ("expiry", {"exp": 1}),
        ("signature", "signature"),
        ("state", "state"),
        ("code", "code"),
    ]
    for name, forgery in forgeries:
        idp.signer, idp.overrides = key, {}
        client, headers = _session(application)
        state = _state(client.post(BASE + "/entra/login", headers=headers))
        query = {"state": "forged-state" if forgery == "state" else state, "code": "" if forgery == "code" else "c"}
        if forgery == "signature":
            idp.signer = RSAKey.generate_key(2048, {"kid": "k1"})
        elif isinstance(forgery, dict):
            idp.overrides = forgery
        blocked = client.get(BASE + "/entra/callback", query_string=query)
        assert blocked.status_code == 403, name
        assert client.get("/test-whoami").json == {"user_id": None}
        assert _counts() == before
    idp.signer, idp.overrides, idp.consume = key, {}, True
    client, headers = _session(application)
    valid = {"state": _state(client.post(BASE + "/entra/login", headers=headers)), "code": "once"}
    assert client.get(BASE + "/entra/callback", query_string=valid).json == {"signed_in": True}
    assert client.get("/test-whoami").json == {"user_id": user}
    calls = idp.calls
    replay = client.get(BASE + "/entra/callback", query_string=valid)
    assert replay.status_code == 403 and idp.calls == calls
    assert _counts() == before


def test_t084_loopback_login_reaches_only_the_idp_and_stores_no_token(password_hash, key, tmp_path, caplog):
    """T-084: hybrid profile, loopback discovery/token/jwks only, tokens absent from storage and logs."""
    caplog.set_level(logging.DEBUG, logger="src.clinic")
    secret = tmp_path / "entra.secret"
    secret.write_text(SECRET + "\n", encoding="utf-8")
    profile = {
        "mode": "hybrid", "entra_enabled": True, "activation": {"real_provider_approved": True},
        "entra": {
            "tenant_id": TENANT, "client_id": CLIENT, "secret_file": str(secret),
            "allowed_issuer": ISSUER, "discovery_url": ISSUER + "/.well-known/openid-configuration",
            "redirect_uri": "https://clinic.example.invalid/callback",
            "scopes": ["openid", "profile", "email"], "pkce": True,
        },
    }
    transport = EntraTransport(profile)
    assert transport.config.enabled is True
    assert transport.config.scopes == ("openid", "profile", "email")
    assert "offline_access" not in json.dumps(profile) and "graph.microsoft" not in json.dumps(profile)
    public = entra.begin_authorization(transport.config)
    public_query = parse_qs(urlsplit(public.url).query)
    assert public_query["scope"] == ["openid profile email"]
    assert "graph" not in public.url and "offline_access" not in public.url
    idp = ThreadingHTTPServer(("127.0.0.1", 0), Loopback)
    idp.hits, idp.used_codes, idp.code, idp.access_token = [], set(), "synthetic-code-t084", ACCESS
    idp.key, idp.jwks = key, {"keys": [key.as_dict(private=False)]}
    idp.sub, idp.oid, idp.tenant, idp.client_id = "linked-sub", OID, TENANT, CLIENT
    idp.nonce = idp.last_token = idp.posted_secret = idp.posted_verifier = None
    _serve(idp)
    box = {}

    def exchange(pending, code):
        box["transport"].exchange_code(pending, code=code, returned_state=pending.state, redirect_uri=box["redirect"])
        return idp.last_token, idp.jwks

    application = _api(_config(), exchange)
    flask_server = _serve(make_server("127.0.0.1", 0, application, threaded=True))
    main_server = _serve(make_server("127.0.0.1", 0, main_app, threaded=True))
    issuer = f"http://127.0.0.1:{idp.server_address[1]}/{TENANT}/v2.0"
    redirect = f"http://127.0.0.1:{flask_server.server_address[1]}{BASE}/entra/callback"
    loop = entra.EntraConfig(
        True, TENANT, CLIENT, str(secret), issuer, issuer + "/.well-known/openid-configuration",
        redirect, ("openid", "profile", "email"),
    )
    # Hybrid from_dict stays on the Microsoft issuer. The same transport then uses loopback
    # HTTP: verify=True cannot trust a stand-in certificate for login.microsoftonline.com.
    transport._config = loop
    box["transport"], box["redirect"] = transport, redirect
    idp.issuer = issuer
    idp.metadata = {
        "issuer": issuer, "authorization_endpoint": loop.authorization_endpoint,
        "token_endpoint": loop.token_endpoint, "jwks_uri": f"{loop.issuer_authority}/discovery/v2.0/keys",
    }
    application.view_functions["clinic_identity_providers.entra_login"].__self__._entra = loop
    admin, _, _ = _user(password_hash, admin=True, ident=True, policy="local_only")
    user, _, _ = _user(password_hash, policy="local_and_entra")
    with main_app.app_context():
        entra.create_link(loop, user, subject="linked-sub", created_by=admin, object_id=OID)
        before = _counts()
        db.session.remove()
    grab = _Grab()
    logging.getLogger("src.clinic").addHandler(grab)
    from playwright.sync_api import sync_playwright
    executable = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or (str(CHROMIUM) if CHROMIUM.is_file() else None)
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                args=["--no-sandbox", "--disable-dev-shm-usage"],
                **({"executable_path": executable} if executable else {}),
            )
            page = browser.new_page()
            page.set_default_timeout(15000)
            origin = f"http://127.0.0.1:{flask_server.server_address[1]}"
            page.goto(origin + "/test-csrf", wait_until="domcontentloaded")
            started = page.evaluate(LOGIN_JS)
            assert started["status"] == 200, started
            first = page.goto(started["body"]["authorization_url"], wait_until="domcontentloaded")
            assert first.ok
            assert page.locator("body").inner_text().strip() == '{"signed_in":true}'
            who = page.evaluate("async () => await (await fetch('/test-whoami', {credentials: 'same-origin'})).json()")
            assert who == {"user_id": user}
            dump = page.evaluate(STORAGE_JS)
            cookies = json.dumps(page.context.cookies())
            replay = page.goto(page.url, wait_until="domcontentloaded")
            assert replay.status == 403
            login = page.goto(f"http://127.0.0.1:{main_server.server_address[1]}/login", wait_until="domcontentloaded")
            assert login.ok
            login_dump = page.evaluate(STORAGE_JS)
            browser.close()
    finally:
        logging.getLogger("src.clinic").removeHandler(grab)
        _stop(flask_server, main_server, idp)
    relevant = [hit for hit in idp.hits if not hit[1].endswith("/favicon.ico")]
    assert relevant == [
        ("GET", f"/{TENANT}/oauth2/v2.0/authorize"),
        ("GET", f"/{TENANT}/v2.0/.well-known/openid-configuration"),
        ("POST", f"/{TENANT}/oauth2/v2.0/token"),
        ("GET", f"/{TENANT}/discovery/v2.0/keys"),
    ]
    assert idp.posted_secret == SECRET and _counts() == before
    secrets = (
        ("id_token", idp.last_token), ("access_token", ACCESS), ("client_secret", SECRET),
        ("code_verifier", idp.posted_verifier), ("auth_code", idp.code),
    )
    # The authorization code stays in the callback URL. Storage and clinic logs must not.
    kept = ("local", "session", "cookie", "databases", "cacheNames", "text")
    stored = json.dumps({
        "oidc": {name: dump[name] for name in kept}, "cookies": cookies,
        "login": {name: login_dump[name] for name in kept},
    })
    _absent(stored, secrets)
    _absent(json.dumps({"href": dump["href"], "login_href": login_dump["href"]}), secrets[:4])
    clinic = "\n".join(row.getMessage() for row in caplog.records if row.name.startswith("src.clinic"))
    _absent(clinic + "\n" + "\n".join(grab.lines), secrets)


def test_t085_explicit_link_binds_only_the_approved_identity(password_hash, key):
    """T-085: matching tenant and object only; same e-mail without an order does not link."""
    config, idp = _config(), Idp(_config(), key)
    application = _api(config, idp)
    admin, _, _ = _user(password_hash, admin=True, ident=True)
    user, _, email = _user(password_hash)
    before = _counts()[0]
    admin_client, admin_headers = _session(application, admin)
    with main_app.app_context():
        version = identity._policy(user).version
    created = admin_client.post(
        f"/api/clinic/v1/identity/users/{user}/entra-link-requests", headers=admin_headers,
        json={"object_id": OID, "expected_version": version, "password": PASSWORD},
    )
    assert created.status_code == 201
    owner, headers = _session(application, user)
    started = owner.post(
        BASE + "/entra/link/start", headers=headers,
        json={"request_id": created.json["request_id"], "password": PASSWORD},
    )
    assert started.status_code == 200
    state = _state(started)
    idp.oid = OTHER_OID
    refused = owner.get(BASE + "/entra/callback", query_string={"state": state, "code": "other"})
    assert (refused.status_code, refused.json["code"]) == (403, "FORBIDDEN")
    assert _counts()[1] == 0
    idp.oid = OID
    assert owner.get(BASE + "/entra/callback", query_string={"state": state, "code": "match"}).json == {"linked": True}
    assert owner.get(BASE + "/entra/callback", query_string={"state": state, "code": "match"}).status_code in (401, 403)
    with main_app.app_context():
        link = entra.ClinicExternalIdentity.query.filter_by(user_id=user).one()
        policy = identity._policy(user)
        assert (link.subject, link.object_id, policy.login_policy, db.session.get(User, user).id) == (
            "synthetic-sub", OID, "entra_only", user,
        )
        assert db.session.get(User, user).password is None
    idp.sub, idp.overrides = "other-sub", {"email": email}
    stranger, stranger_headers = _session(application)
    begun = stranger.post(BASE + "/entra/login", headers=stranger_headers)
    denied = stranger.get(BASE + "/entra/callback", query_string={"state": _state(begun), "code": "mail"})
    assert denied.status_code == 403 and stranger.get("/test-whoami").json == {"user_id": None}
    assert _counts()[0] == before
    idp.sub, idp.overrides = "synthetic-sub", {}
    begun = stranger.post(BASE + "/entra/login", headers=stranger_headers)
    assert stranger.get(BASE + "/entra/callback", query_string={"state": _state(begun), "code": "in"}).json == {"signed_in": True}
    assert stranger.get("/test-whoami").json == {"user_id": user}


def _clinical(author, admin):
    clinic_models.create_tables()
    clinic_workflow.create_tables()
    import_tables()
    recording = Recording(user_id=author, title="synthetic dictation", status="PENDING")
    db.session.add(recording)
    db.session.flush()
    dictation = ClinicDictation(recording_id=recording.id, author_user_id=author)
    db.session.add(dictation)
    db.session.flush()
    original = ClinicOriginal(
        dictation_id=dictation.id, content_hash="o" * 64, size_bytes=32,
        storage_key="originals/" + _tag(), receipt="stored", origin_ref="device:synthetic",
    )
    audio = ClinicAudioRevision(dictation_id=dictation.id, content_hash="a" * 64)
    db.session.add_all([original, audio])
    db.session.flush()
    text = ClinicTranscriptRevision(
        dictation_id=dictation.id, original_version_id=original.id, kind="ASR", model_ref="stub-asr:1",
        body="synthetic text", normalised_text_hash="t" * 64, revision_author_user_id=author,
    )
    context = ClinicContextRevision(dictation_id=dictation.id, source_system="synthetic", case_ref="case")
    db.session.add_all([text, context])
    db.session.flush()
    release = ClinicRelease(
        dictation_id=dictation.id, audio_revision_id=audio.id, transcript_revision_id=text.id,
        context_revision_id=context.id, text_hash=text.normalised_text_hash, actor_user_id=author,
        document_type="report", release_type="clinical", authorization_decision="{}",
    )
    flow = clinic_workflow.start(db.session, "create", author_user_id=author, pool_id=str(uuid.uuid4()))
    flow.routing_target_json = json.dumps(
        {"mode": "person", "target_ids": [], "recipient_user_ids": [author], "default_version": 1},
        separators=(",", ":"),
    )
    device = ClinicImportSourceConfig(
        source_kind="device", source_ref="dev-" + _tag(), approved_root="/synthetic/device",
        target_author_user_id=author, created_by_user_id=admin,
    )
    db.session.add_all([release, device])
    db.session.commit()
    return {
        "dictation": dictation.id, "recording": recording.id, "flow": flow.id,
        "device": device.id, "release": release.id, "text": text.id,
    }


def _snapshot(author_id, ids):
    dictation = db.session.get(ClinicDictation, ids["dictation"])
    recording = db.session.get(Recording, ids["recording"])
    flow = db.session.get(clinic_workflow.ClinicWorkflowDictation, ids["flow"])
    device = db.session.get(ClinicImportSourceConfig, ids["device"])
    release = db.session.get(ClinicRelease, ids["release"])
    text = db.session.get(ClinicTranscriptRevision, ids["text"])
    return (
        author_id, dictation.id, dictation.author_user_id, dictation.recording_id, recording.user_id,
        flow.id, flow.author_user_id, flow.routing_target_json, device.id, device.source_kind,
        device.source_ref, device.target_author_user_id, release.id, release.actor_user_id,
        release.dictation_id, text.id, text.dictation_id, text.revision_author_user_id,
    )


def test_t086_link_keeps_clinical_references_and_revokes_the_old_session(password_hash, key, monkeypatch):
    """T-086: user.id, dictation, routing, device and release stay; entra_only, hash gone, session dead."""
    monkeypatch.setitem(main_app.config, "WTF_CSRF_ENABLED", True)
    config = _config()
    admin, _, _ = _user(password_hash, admin=True, ident=True)
    author, author_name, _ = _user(password_hash, policy="local_only")
    client = main_app.test_client()
    assert client.post("/login", data={
        "login_id": author_name, "password": PASSWORD, "csrf_token": _csrf(client),
    }).status_code == 302
    with main_app.app_context():
        ids = _clinical(author, admin)
        before = _snapshot(author, ids)
        fresh = identity.authenticate_local(author_name, PASSWORD)
        request_id = intents.approve_link(config, user_id=author, requested_by=admin, object_id=OID, expected_version=1)
        url = intents.begin(
            config, purpose="link", browser_session="browser-a", current_user_id=author,
            request_id=request_id, fresh_local_auth=fresh,
        )
        state = parse_qs(urlsplit(url).query)["state"][0]
        result = intents.complete(
            config, purpose="link", browser_session="browser-a", current_user_id=author,
            returned_state=state, redirect_uri=config.redirect_uri,
            exchange=_exchange(config, key, "author-sub", OID),
        )
        db.session.remove()
        assert result.user_id == author and _snapshot(author, ids) == before
        account, policy = db.session.get(User, author), identity._policy(author)
        assert account.password is None and policy.login_policy == "entra_only"
        assert account.get_id() == f"{author}:1"
        assert entra.ClinicExternalIdentity.query.filter_by(user_id=author, subject="author-sub").count() == 1
    assert client.get("/account").status_code == 302


@pytest.mark.parametrize("race", ["same_state", "same_subject", "same_object"])
def test_t087_parallel_binding_keeps_one_identity(password_hash, key, race):
    """T-087: one binding for the same issuer/sub or tid/oid; replay does not move it."""
    config = _config()
    admin, _, _ = _user(password_hash, admin=True, ident=True)
    first, first_name, _ = _user(password_hash, policy="local_only")
    other, other_name, _ = _user(password_hash, policy="local_only")

    def begin(user_id, name, browser, oid):
        with main_app.app_context():
            fresh = identity.authenticate_local(name, PASSWORD)
            policy = identity._policy(user_id)
            request_id = intents.approve_link(
                config, user_id=user_id, requested_by=admin, object_id=oid, expected_version=policy.version,
            )
            url = intents.begin(
                config, purpose="link", browser_session=browser, current_user_id=user_id,
                request_id=request_id, fresh_local_auth=fresh,
            )
            return parse_qs(urlsplit(url).query)["state"][0]

    first_case = (begin(first, first_name, "browser-a", OID), first, "browser-a", "synthetic-sub", OID)
    if race == "same_state":
        second_case = first_case
    else:
        subject = "synthetic-sub" if race == "same_subject" else "another-sub"
        oid = OTHER_OID if race == "same_subject" else OID
        second_case = (begin(other, other_name, "browser-b", oid), other, "browser-b", subject, oid)
    barrier = Barrier(2, timeout=10)

    def attempt(case):
        state, owner, browser, subject, oid = case
        with main_app.app_context():
            barrier.wait()
            try:
                return intents.complete(
                    config, purpose="link", browser_session=browser, current_user_id=owner,
                    returned_state=state, redirect_uri=config.redirect_uri,
                    exchange=_exchange(config, key, subject, oid),
                )
            except entra.EntraError as exc:
                return exc.code

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(attempt, (first_case, second_case)))
    successes = [item for item in results if isinstance(item, entra.EntraLogin)]
    assert len(successes) == 1
    assert ("intent_invalid" if race == "same_state" else "link_conflict") in results
    winner = successes[0]
    with main_app.app_context():
        link = entra.ClinicExternalIdentity.query.one()
        assert (link.user_id, link.subject, link.tenant_id) == (winner.user_id, winner.subject, TENANT)
        assert entra.ClinicExternalIdentity.query.count() == 1
        loser = other if winner.user_id == first else first
        assert entra.ClinicExternalIdentity.query.filter_by(user_id=loser).count() == 0
        assert db.session.get(User, loser).password == password_hash
        assert identity._policy(loser).login_policy == "local_only"
        assert db.session.get(User, winner.user_id).password is None
        assert identity._policy(winner.user_id).login_policy == "entra_only"
        case = first_case if winner.user_id == first else second_case
        with pytest.raises(entra.EntraStateError, match="intent_invalid"):
            intents.complete(
                config, purpose="link", browser_session=case[2], current_user_id=winner.user_id,
                returned_state=case[0], redirect_uri=config.redirect_uri,
                exchange=_exchange(config, key, case[3], case[4]),
            )
        assert entra.ClinicExternalIdentity.query.count() == 1
        assert link.user_id == winner.user_id
