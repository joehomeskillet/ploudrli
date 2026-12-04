"""Acceptance T-088, T-089, T-090, T-091, T-095, T-097, X4-017, X4-018.

Synthetic loopback transport, a local OIDC signer and a synthetic-v1 directory
file exercise the real routes. None of that is an Entra tenant, a Windows
domain or a local SAM (WG-ADM-009).
"""

import hashlib
import json
import re
import socket
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit

import pytest
from flask import g
from joserfc import jwt
from joserfc.jwk import RSAKey

from src.app import app, db
from src.clinic import agent_channel as channel
from src.clinic import agent_channel_ingest as ingest
from src.clinic import directory_provider, entra, entra_link_intent as intents, identity, iwa_identity
from src.clinic import import_centre, import_source_config, pools
from src.clinic.directory_provider import PROVIDER_EXTENSION
from src.clinic.entra_transport import EntraTransport
from src.clinic.import_visibility import ClarificationPolicy
from src.clinic.ingest import IngestService, storage_key_for
from src.clinic.models import ClinicDictation
from src.clinic.routes_directory import PREFIX as DIRECTORY
from src.clinic.routes_identity_providers import BASE, IdentityProvidersApi
from src.clinic.routes_pool_admin import PREFIX as POOL_ADMIN
from src.clinic.routes_pools import PREFIX as POOLS
from src.models import Recording, User

PASSWORD = "synthetic local passphrase 16"
TENANT = "11111111-2222-3333-4444-555555555555"
OID = "aaaaaaaa-0000-0000-0000-000000000001"
ISSUER = f"https://login.microsoftonline.com/{TENANT}/v2.0"
REDIRECT = "https://clinic.example.invalid/callback"
NOW = datetime(2026, 11, 18, 8, 0, tzinfo=timezone.utc)
_MISSING = object()


@pytest.fixture(scope="module")
def password_hash():
    return identity.hash_password(PASSWORD)


@pytest.fixture(scope="module")
def signing_key():
    return RSAKey.generate_key(2048, {"kid": "acc16-key"})


def _stamp():
    return uuid.uuid4().hex[:10]


def add_user(stored_hash, policy, *, admin=False, ident=False, name="Person", password=_MISSING, status="active"):
    stamp = _stamp()
    username = f"acc16{stamp}"
    row = User(
        username=username, email=f"{username}@example.invalid", name=name, is_admin=admin,
        password=stored_hash if password is _MISSING else password,
    )
    db.session.add(row)
    db.session.flush()
    db.session.add(identity.ClinicAccountPolicy(
        user_id=row.id, status=status, login_policy=policy, is_identity_admin=ident,
    ))
    db.session.commit()
    return {"id": row.id, "username": username, "hash": row.password}


def form_token(client):
    page = client.get("/login")
    found = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.get_data(as_text=True))
    if found:
        return found[1]
    return client.get("/api/csrf-token").json["csrf_token"]


def sign_in(client, username):
    return client.post("/login", data={"login_id": username, "password": PASSWORD, "csrf_token": form_token(client)})


def headers(client):
    token = client.get("/api/csrf-token").json["csrf_token"]
    return {"X-CSRFToken": token, "X-CSRF-Token": token}


def session_id(client):
    with client.session_transaction() as bag:
        return bag.get("_user_id")


def policy_of(user_id):
    db.session.expire_all()
    row = db.session.get(identity.ClinicAccountPolicy, user_id)
    user = db.session.get(User, user_id)
    return row.login_policy, row.status, row.version, user.password, bool(user.is_admin), bool(row.is_identity_admin)


def hybrid_profile(secret_file, omit=()):
    entra_fields = {
        "tenant_id": TENANT, "client_id": "synthetic-client", "secret_file": str(secret_file),
        "allowed_issuer": ISSUER,
        "discovery_url": ISSUER + "/.well-known/openid-configuration",
        "redirect_uri": REDIRECT, "scopes": ["openid"], "pkce": True,
    }
    for key in omit:
        entra_fields.pop(key, None)
    return {
        "mode": "hybrid", "entra_enabled": True,
        "activation": {"real_provider_approved": True}, "entra": entra_fields,
    }


@contextmanager
def microsoft_host_refused():
    """Resolve the locked Entra host to a bound, unlistened loopback port."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    real = socket.getaddrinfo
    seen = []

    def patched(host, port_arg, *args, **kwargs):
        if host == "login.microsoftonline.com":
            seen.append(port_arg)
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port))]
        return real(host, port_arg, *args, **kwargs)

    socket.getaddrinfo = patched
    try:
        yield seen
    finally:
        socket.getaddrinfo = real
        sock.close()


def _reset_g():
    """The suite holds one app context, so g would reuse the previous login and CSRF token."""
    g.pop("csrf_token", None)
    g.pop("_login_user", None)


class _Browser:
    """Test client that drops the leaked g cache before every request."""

    def __init__(self):
        self._client = app.test_client()

    def __getattr__(self, name):
        attr = getattr(self._client, name)
        if name not in {"get", "post", "put", "delete", "patch", "open"}:
            return attr

        def wrapped(*args, **kwargs):
            _reset_g()
            return attr(*args, **kwargs)

        return wrapped


def browser():
    return _Browser()


def _no_exchange(*_args):
    raise AssertionError("exchange")


def identity_client(config, exchange):
    """The running app has already served requests, so identity routes get their own app."""
    from flask import Flask, jsonify
    from flask_login import LoginManager, login_user
    from flask_wtf.csrf import CSRFProtect, generate_csrf

    side = Flask("acc16-identity")
    side.config.update(TESTING=True, SECRET_KEY="acc16-synthetic-key",
                       SQLALCHEMY_DATABASE_URI=app.config["SQLALCHEMY_DATABASE_URI"])
    db.init_app(side)
    CSRFProtect(side)

    def load(uid):
        base, _, version = str(uid).partition(":")
        user = db.session.get(User, int(base))
        return user if user and (user.session_version or 0) == int(version or 0) else None

    LoginManager(side).user_loader(load)

    @side.get("/adopt/<int:user_id>")
    def adopt(user_id):
        login_user(db.session.get(User, user_id))
        return jsonify(csrf=generate_csrf())

    @side.get("/csrf")
    def issue_csrf():
        return jsonify(csrf=generate_csrf())

    side.register_blueprint(IdentityProvidersApi(config, exchange).blueprint)
    return side.test_client()


def carry_session(source, dest):
    with source.session_transaction() as bag:
        saved = dict(bag)
    with dest.session_transaction() as bag:
        bag.clear()
        bag.update(saved)


class Idp:
    """Local RS256 signer. Claims are whatever the test puts in overrides."""

    def __init__(self, config, key):
        self.config, self.key, self.overrides, self.calls = config, key, {}, 0

    def __call__(self, pending, code):
        self.calls += 1
        claims = {
            "iss": self.config.allowed_issuer, "aud": self.config.client_id, "tid": self.config.tenant_id,
            "sub": "synthetic-sub", "oid": OID, "nonce": pending.nonce,
            "exp": int(datetime.now(timezone.utc).timestamp()) + 120,
        }
        claims.update(self.overrides)
        return jwt.encode({"alg": "RS256", "kid": "acc16-key"}, claims, self.key), {"keys": [self.key.as_dict(private=False)]}


def test_t088_unreachable_loopback_idp_allows_only_local_policies(password_hash, tmp_path):
    """T-088: IdP outage keeps local_only and dual login; entra_only gains no password bypass."""
    secret = tmp_path / "secret.txt"
    secret.write_text("synthetic-transport-secret\n", encoding="utf-8")
    with app.app_context():
        identity.create_tables()
        before_users = User.query.count()
        local = add_user(password_hash, "local_only", admin=True, ident=True, name="Lokal")
        dual = add_user(password_hash, "local_and_entra", name="Dual")
        entra_user = add_user(password_hash, "entra_only", name="Entra")
        entra_hash = entra_user["hash"]
        with microsoft_host_refused() as seen:
            transport = EntraTransport(hybrid_profile(secret))
            pending = entra.begin_authorization(transport.config).pending
            with pytest.raises(entra.EntraTokenError) as caught:
                transport.exchange_code(
                    pending, code="synthetic-code", returned_state=pending.state, redirect_uri=REDIRECT,
                )
            assert caught.value.code == "provider_unreachable"
            assert seen, "token exchange never resolved the IdP host"
            local_client, dual_client, entra_client = browser(), browser(), browser()
            assert sign_in(local_client, local["username"]).status_code == 302
            assert session_id(local_client) == str(local["id"])
            assert sign_in(dual_client, dual["username"]).status_code == 302
            assert session_id(dual_client) == str(dual["id"])
            refused = sign_in(entra_client, entra_user["username"])
            assert refused.status_code == 200 and session_id(entra_client) is None
            admin_headers = headers(local_client)
            password = local_client.put(
                f"/admin/users/{entra_user['id']}", headers=admin_headers,
                json={"password": "brand new passphrase 16", "expected_version": 1},
            )
            recovery = local_client.put(
                f"/admin/users/{entra_user['id']}", headers=admin_headers,
                json={"issue_recovery": True, "expected_version": 1},
            )
            assert (password.status_code, password.json["code"]) == (400, "use_recovery_code")
            assert (recovery.status_code, recovery.json["code"]) == (403, "recovery_not_permitted")
            still_client = browser()
            still = sign_in(still_client, entra_user["username"])
            assert still.status_code == 200 and session_id(still_client) is None
        assert User.query.count() == before_users + 3
        assert policy_of(entra_user["id"])[:4] == ("entra_only", "active", 1, entra_hash)
        assert policy_of(local["id"])[0] == "local_only"
        assert policy_of(dual["id"])[0] == "local_and_entra"


def test_t089_entra_only_refused_on_every_login_reset_admin_unlink_path(password_hash):
    """T-089: entra_only is refused on login, reset, password, admin and unlink, not only in the UI."""
    with app.app_context():
        identity.create_tables()
        entra.create_tables()
        intents.create_tables()
        admin = add_user(password_hash, "local_only", admin=True, ident=True, name="Admin")
        target = add_user(password_hash, "entra_only", name="Nur Entra")
        original = policy_of(target["id"])
        link = entra.ClinicExternalIdentity(
            user_id=target["id"], issuer=ISSUER, tenant_id=TENANT, subject="synthetic-sub",
            object_id=OID, created_by=admin["id"],
        )
        db.session.add(link)
        db.session.commit()
        link_id, link_version = link.id, link.version
        anonymous = browser()
        login = sign_in(anonymous, target["username"])
        assert login.status_code == 200 and session_id(anonymous) is None
        token = form_token(anonymous)
        for purpose in ("reset_local", "activate_local"):
            redeemed = anonymous.post("/login", headers={"X-CSRFToken": token, "X-CSRF-Token": token}, json={
                "purpose": purpose, "code": "synthetic-not-a-real-code",
                "new_password": PASSWORD, "confirmation": PASSWORD,
            })
            assert redeemed.status_code == 400 and redeemed.json["code"] == "invalid_recovery_code"
        change = anonymous.post("/change_password", data={
            "current_password": PASSWORD, "new_password": PASSWORD, "confirm_password": PASSWORD,
        })
        assert change.status_code == 401 and session_id(anonymous) is None
        admin_client = browser()
        assert sign_in(admin_client, admin["username"]).status_code == 302
        admin_headers = headers(admin_client)
        url = f"/admin/users/{target['id']}"
        password = admin_client.put(url, headers=admin_headers, json={"password": "other passphrase 99", "expected_version": 1})
        recovery = admin_client.put(url, headers=admin_headers, json={"issue_recovery": True, "expected_version": 1})
        converted = admin_client.put(url, headers=admin_headers, json={"login_policy": "local_only", "expected_version": 1})
        assert (password.status_code, password.json["code"]) == (400, "use_recovery_code")
        assert (recovery.status_code, recovery.json["code"]) == (403, "recovery_not_permitted")
        assert (converted.status_code, converted.json["code"]) == (409, "login_policy_not_permitted")
        side = identity_client(entra.EntraConfig(), _no_exchange)
        adopted = side.get(f"/adopt/{admin['id']}")
        assert adopted.status_code == 200
        unlink = side.post(
            f"/api/clinic/v1/identity/users/{target['id']}/entra-links/{link_id}/unlink",
            headers={"X-CSRF-Token": adopted.json["csrf"], "X-CSRFToken": adopted.json["csrf"]},
            json={"expected_version": link_version},
        )
        assert (unlink.status_code, unlink.json["code"]) == (409, "REVISION_CONFLICT")
        for path in ("/auth/sso/login", "/auth/sso/callback", "/auth/sso/link", "/auth/sso/unlink"):
            assert anonymous.get(path).status_code == 404
            assert anonymous.post(path).status_code == 404
        stored = db.session.get(entra.ClinicExternalIdentity, link_id)
        assert stored.status == "active" and stored.version == link_version
        assert policy_of(target["id"]) == original
        assert session_id(anonymous) is None


def test_t090_sso_claims_do_not_grant_pool_admin_or_release(password_hash, signing_key):
    """T-090: a linked restricted user stays restricted when the token claims admin and pool roles."""
    config = entra.EntraConfig(True, TENANT, "synthetic-client", allowed_issuer=ISSUER, redirect_uri=REDIRECT)
    idp = Idp(config, signing_key)
    idp.overrides = {
        "roles": ["Global Administrator"], "groups": ["pool-admins"],
        "wids": ["62e90394-69f5-4237-9190-012177145e10"], "email": "forged-admin@example.invalid",
    }
    with app.app_context():
        identity.create_tables()
        entra.create_tables()
        intents.create_tables()
        pools.create_tables()
        owner = add_user(password_hash, "local_only", admin=True, ident=True, name="Owner")
        restricted = add_user(password_hash, "local_and_entra", name="Eingeschraenkt")
        db.session.add(entra.ClinicExternalIdentity(
            user_id=restricted["id"], issuer=ISSUER, tenant_id=TENANT, subject="synthetic-sub",
            object_id=OID, created_by=owner["id"],
        ))
        pool = pools.create_author_pool(f"Pool-{_stamp()}", actor_id=owner["id"])
        recording = Recording(user_id=owner["id"], title="Fremdes Diktat")
        db.session.add(recording)
        db.session.flush()
        dictation = ClinicDictation(recording_id=recording.id, author_user_id=owner["id"])
        db.session.add(dictation)
        db.session.commit()
        pool_id, dictation_id = pool.id, dictation.id
        version = dictation.version_counter
        side = identity_client(config, idp)
        csrf = side.get("/csrf").json["csrf"]
        started = side.post(BASE + "/entra/login", headers={"X-CSRF-Token": csrf, "X-CSRFToken": csrf})
        assert started.status_code == 200, started.get_data(as_text=True)[:400]
        state = parse_qs(urlsplit(started.json["authorization_url"]).query)["state"][0]
        done = side.get(BASE + "/entra/callback", query_string={"state": state, "code": "synthetic-code"})
        assert done.status_code == 200 and done.json.get("signed_in") is True, done.get_data(as_text=True)[:400]
        assert idp.calls == 1
        assert policy_of(restricted["id"])[4:] == (False, False)
        assert session_id(side) == str(restricted["id"])
        client = browser()
        carry_session(side, client)
        fresh = headers(client)
        admin_page = client.get("/admin")
        pool_admin = client.get(POOL_ADMIN + "/pools")
        refused_name = f"Neu-{_stamp()}"
        created = client.post(POOL_ADMIN + "/pools", headers=fresh, json={"kind": "author", "name": refused_name})
        edited = client.put(f"{POOLS}/author/{pool_id}", headers=fresh, json={
            "expected_revision": 0, "name": "Uebernommen", "member_user_ids": [restricted["id"]],
        })
        release = client.post(f"/api/clinic/v1/dictations/{dictation_id}/releases", headers=fresh, json={
            "lease_id": "00000000-0000-0000-0000-000000000001", "lease_generation": 1,
            "original_version_id": "00000000-0000-0000-0000-000000000002",
            "transcript_revision_id": "00000000-0000-0000-0000-000000000003",
            "context_revision_id": "00000000-0000-0000-0000-000000000004",
            "document_type": "progress_note", "mode": "PLATFORM_REVIEWED_KIS_DRAFT",
            "text_sha256": "ab" * 32, "confirmed_content": True, "confirmed_context": True,
        })
        assert admin_page.status_code == 403
        assert (pool_admin.status_code, pool_admin.json["code"]) == (403, "forbidden")
        assert (created.status_code, created.json["code"]) == (403, "forbidden")
        assert (edited.status_code, edited.json["code"]) == (403, "forbidden")
        assert release.status_code == 404
        db.session.expire_all()
        kept = db.session.get(ClinicDictation, dictation_id)
        assert kept.author_user_id == owner["id"] and kept.version_counter == version
        assert pools.ClinicAuthorPool.query.filter_by(name=refused_name).count() == 0
        assert policy_of(restricted["id"])[4:] == (False, False)


def _legacy_engine(path):
    from sqlalchemy import create_engine, text

    engine = create_engine("sqlite:///" + str(path))
    with engine.begin() as conn:
        conn.execute(text(
            'CREATE TABLE "user" (id INTEGER PRIMARY KEY, username VARCHAR(80), password VARCHAR(60), email VARCHAR(120))'
        ))
        conn.execute(text("CREATE TABLE recording (id INTEGER PRIMARY KEY, user_id INTEGER, title VARCHAR(200))"))
        conn.execute(text(
            "CREATE TABLE clinic_account_policy (user_id INTEGER PRIMARY KEY, status VARCHAR(24) NOT NULL, "
            "login_policy VARCHAR(24) NOT NULL, version INTEGER NOT NULL)"
        ))
        conn.execute(text(
            "CREATE TABLE push_subscriptions (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, endpoint VARCHAR(80))"
        ))
        conn.execute(text("CREATE TABLE inquire_session (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL)"))
        conn.execute(text("CREATE TABLE webhook (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL)"))
        conn.execute(text("CREATE TABLE webhook_delivery (id INTEGER PRIMARY KEY, webhook_id INTEGER NOT NULL)"))
        conn.execute(text("CREATE TABLE api_token (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, token_hash VARCHAR(64))"))
        conn.execute(text(
            'INSERT INTO "user" (id, username, password, email) VALUES '
            "(1, 'local-person', 'bcrypt-synthetic-hash', 'local@example.invalid'), "
            "(2, 'sso-person', 'entra-hash-must-stay', 'sso@example.invalid')"
        ))
        conn.execute(text("INSERT INTO recording (id, user_id, title) VALUES (10, 2, 'Diktat bleibt')"))
        conn.execute(text(
            "INSERT INTO clinic_account_policy (user_id, status, login_policy, version) VALUES "
            "('1', 'active', 'local_only', 4), (2, 'active', 'entra_only', 7)"
        ))
        conn.execute(text("INSERT INTO push_subscriptions (user_id, endpoint) VALUES (1, 'https://push.invalid/a')"))
        conn.execute(text("INSERT INTO inquire_session (user_id) VALUES (1)"))
        conn.execute(text("INSERT INTO webhook (id, user_id) VALUES (5, 1)"))
        conn.execute(text("INSERT INTO webhook_delivery (webhook_id) VALUES (5)"))
        conn.execute(text("INSERT INTO api_token (user_id, token_hash) VALUES (2, 'synthetic-hash')"))
    return engine


def _kept(engine):
    from sqlalchemy import text

    with engine.connect() as conn:
        users = list(conn.execute(text('SELECT id, username, password, email FROM "user" ORDER BY id')))
        recordings = list(conn.execute(text("SELECT id, user_id, title FROM recording ORDER BY id")))
        policies = list(conn.execute(text(
            "SELECT user_id, status, login_policy, version FROM clinic_account_policy ORDER BY user_id"
        )))
    return users, recordings, policies


def test_t091_migration_restore_keeps_policies_and_blocks_user_delete(password_hash, tmp_path):
    """T-091: migration and restore keep local and SSO-only policies; user delete stays blocked."""
    from sqlalchemy import create_engine, inspect, text

    from src.clinic import migration_drop_speakr_tables as migration
    from src.init_db import widen_user_password_column

    source = _legacy_engine(tmp_path / "before.sqlite")
    kept = _kept(source)
    dropped = migration.upgrade(source)
    assert any("api_token" in statement for statement in dropped)
    assert widen_user_password_column(source) is True
    assert _kept(source) == kept
    assert "entra_only" in {row[2] for row in kept[2]}
    names = set(inspect(source).get_table_names())
    assert "clinic_account_policy" in names and "api_token" not in names
    source.dispose()

    restored = create_engine("sqlite:///" + str(tmp_path / "restored.sqlite"))
    with restored.begin() as conn:
        conn.execute(text(
            'CREATE TABLE "user" (id INTEGER PRIMARY KEY, username VARCHAR(80), password TEXT, email VARCHAR(120))'
        ))
        conn.execute(text("CREATE TABLE recording (id INTEGER PRIMARY KEY, user_id INTEGER, title VARCHAR(200))"))
        conn.execute(text(
            "CREATE TABLE clinic_account_policy (user_id INTEGER PRIMARY KEY, status VARCHAR(24) NOT NULL, "
            "login_policy VARCHAR(24) NOT NULL, version INTEGER NOT NULL)"
        ))
        conn.execute(text('INSERT INTO "user" (id, username, password, email) VALUES (:id, :username, :password, :email)'), [
            {"id": row[0], "username": row[1], "password": row[2], "email": row[3]} for row in kept[0]
        ])
        conn.execute(text("INSERT INTO recording (id, user_id, title) VALUES (:id, :user_id, :title)"), [
            {"id": row[0], "user_id": row[1], "title": row[2]} for row in kept[1]
        ])
        conn.execute(text(
            "INSERT INTO clinic_account_policy (user_id, status, login_policy, version) "
            "VALUES (:user_id, :status, :login_policy, :version)"
        ), [{"user_id": row[0], "status": row[1], "login_policy": row[2], "version": row[3]} for row in kept[2]])
    assert migration.upgrade(restored) == []
    assert widen_user_password_column(restored) is False
    assert _kept(restored) == kept
    restored.dispose()

    with app.app_context():
        identity.create_tables()
        admin = add_user(password_hash, "local_only", admin=True, ident=True, name="Admin")
        target = add_user(password_hash, "entra_only", name="SSO")
        recording = Recording(user_id=target["id"], title="Klinik bleibt")
        db.session.add(recording)
        db.session.flush()
        dictation = ClinicDictation(recording_id=recording.id, author_user_id=target["id"])
        db.session.add(dictation)
        db.session.commit()
        recording_id, dictation_id = recording.id, dictation.id
        client = browser()
        assert sign_in(client, admin["username"]).status_code == 302
        deleted = client.delete(f"/admin/users/{target['id']}", headers=headers(client))
        assert deleted.status_code == 403 and deleted.json["code"] == "clinic_feature_disabled"
        assert deleted.json["feature"] == "clinical_user_hard_delete"
        assert db.session.get(User, target["id"]) is not None
        disabled = client.put(
            f"/admin/users/{target['id']}", headers=headers(client),
            json={"status": "disabled", "expected_version": 1},
        )
        assert disabled.status_code == 200, disabled.get_data(as_text=True)[:400]
        db.session.expire_all()
        assert db.session.get(User, target["id"]) is not None
        assert db.session.get(Recording, recording_id).title == "Klinik bleibt"
        kept_dictation = db.session.get(ClinicDictation, dictation_id)
        assert kept_dictation.author_user_id == target["id"] and kept_dictation.version_counter == 0
        login_policy, status, _version, stored_hash, _admin, _ident = policy_of(target["id"])
        assert (login_policy, status, stored_hash) == ("entra_only", "disabled", target["hash"])
        refused_client = browser()
        refused = sign_in(refused_client, target["username"])
        assert refused.status_code == 200 and session_id(refused_client) is None


def test_t095_incomplete_hybrid_overlay_changes_nothing(password_hash, tmp_path):
    """T-095: omitting secret, issuer or redirect refuses hybrid activation and leaves the local account."""
    local_file = tmp_path / "local.json"
    local_file.write_text(json.dumps({"mode": "local"}), encoding="utf-8")
    raw = local_file.read_bytes()
    secret = tmp_path / "secret.txt"
    secret.write_text("synthetic-transport-secret\n", encoding="utf-8")
    with app.app_context():
        identity.create_tables()
        user = add_user(password_hash, "local_only", name="Lokal")
        before_users = User.query.count()
        before = policy_of(user["id"])
        complete = hybrid_profile(secret)
        assert entra.EntraConfig.from_dict(complete).enabled is True
        for omitted in ("secret_file", "allowed_issuer", "redirect_uri"):
            with pytest.raises(entra.EntraConfigError):
                entra.EntraConfig.from_dict(hybrid_profile(secret, omit=(omitted,)))
        assert entra.EntraConfig.from_dict({**complete, "activation": {}}).enabled is False
        assert local_file.read_bytes() == raw
        assert User.query.count() == before_users
        assert policy_of(user["id"]) == before


def test_t097_device_only_login_refused_and_disabled_author_goes_to_clarification(password_hash, tmp_path, monkeypatch):
    """T-097: device_only has no web login; a disabled author's snapshot stays on the clarification list."""
    monkeypatch.setenv("CLINIC_IMPORT_ROOT_ALLOWLIST", "/synthetic-imports")
    data = b"synthetic dictation acc16 " * 20
    digest = hashlib.sha256(data).hexdigest()
    with app.app_context():
        identity.create_tables()
        channel.create_tables()
        import_centre.create_tables()
        import_source_config.create_tables()
        admin = add_user(password_hash, "local_only", admin=True, ident=True, name="Admin")
        author = add_user(password_hash, "local_only", name="Geraeteautor")
        replacement = add_user(password_hash, "local_only", name="Ersatz")
        device = add_user(None, "device_only", name="Geraet", password=None)
        device_client = browser()
        refused = sign_in(device_client, device["username"])
        assert refused.status_code == 200 and session_id(device_client) is None
        assert policy_of(device["id"])[3] is None
        channel_policy = channel.ChannelPolicy(master_secret=b"s" * 32, authorise=lambda _user, _action: True)
        registered = channel.register_agent(
            channel_policy, actor_user_id=admin["id"], display_name="Agent",
            allowed_sources=["usb-1"], credential_fingerprint="aa" * 20,
        )
        principal = channel.authenticate_agent("aa" * 20)
        import_source_config.create_source_config(
            actor_user_id=admin["id"], source_kind="device", source_ref="usb-1",
            approved_root="/synthetic-imports", target_author_user_id=author["id"],
            may_assign_author=lambda _actor, _target: True, now=NOW,
        )
        source_id, snapshot = f"src-{_stamp()}", "v-acc16"
        channel.report_inventory(principal, channel_policy, {"items": [{
            "source_id": source_id, "root_id": "usb-1", "relative_path": "Inbox/note.ds2",
            "size": len(data), "mtime_utc": "2026-11-18T07:00:00+00:00", "sha256": digest,
            "snapshot_version": snapshot,
        }]}, now=NOW)
        agent_intent = channel.create_intent(
            channel_policy, actor_user_id=admin["id"], agent_id=registered["agent_id"],
            source_id=source_id, snapshot_version=snapshot, now=NOW,
        )["intent_id"]
        db.session.add(import_centre.ClinicImportIntent(
            id=agent_intent, created_by_user_id=admin["id"], source_kind="device", source_ref=source_id,
            expected_files=json.dumps(["note.ds2"]), target_author_user_id=author["id"],
            target_pool_id=None, language_id=1031, status="OPEN", created_at=NOW,
            expires_at=NOW + timedelta(hours=24),
        ))
        db.session.commit()
        colleague = import_centre.create_import_intent(
            actor_user_id=admin["id"], source_kind="device", source_ref=source_id,
            expected_files=["note.ds2"], target_author_user_id=replacement["id"],
            may_assign_author=lambda _actor, _target: True, now=NOW,
        )
        service = IngestService(tmp_path / "store")
        idem = f"idem-{_stamp()}"
        receipt = ingest.begin_ingest(
            principal, channel_policy, intent_id=agent_intent, declared_size=len(data),
            declared_sha256=digest, idempotency_key=idem, now=NOW,
        )
        ingest.put_chunk(
            principal, channel_policy, ingest_id=receipt["ingest_id"], sequence=0, offset=0,
            data=data, chunk_sha256=digest, now=NOW,
        )
        identity.set_status(author["id"], "disabled", actor_id=admin["id"], expected_version=1, now=NOW)
        assert policy_of(author["id"])[1] == "disabled"
        body = {"chunks": [{"sequence": 0, "bytes": len(data), "sha256": digest}],
                "total_bytes": len(data), "sha256": digest, "source_finished_reading": True}
        finished = import_centre.finalize_delivery(
            principal, channel_policy, ingest_id=receipt["ingest_id"], body=body, ingest_service=service,
            now=NOW, device_map={"USB-1": author["id"]},
        )
        assert finished["state"] == "UNKNOWN"
        assert finished["import"]["status"] == "UNASSIGNED" and finished["import"]["intent_id"] is None
        stored = service.file_path(storage_key_for(f"agent-ingest:{registered['agent_id']}:{idem}"))
        assert stored.read_bytes() == data
        visible = import_centre.list_unassigned(
            actor_user_id=admin["id"],
            policy=ClarificationPolicy(may_access=lambda actor, _action, scope: actor == admin["id"] and scope.agent_id == registered["agent_id"]),
        )
        assert [row["ingest_id"] for row in visible] == [receipt["ingest_id"]]
        assert visible[0]["sha256"] == digest
        db.session.expire_all()
        assert db.session.get(import_centre.ClinicImportIntent, agent_intent).status == "OPEN"
        assert db.session.get(import_centre.ClinicImportIntent, colleague["id"]).status == "OPEN"
        assert ClinicDictation.query.filter(ClinicDictation.author_user_id.in_([author["id"], replacement["id"]])).count() == 0


def test_x4_017_directory_preview_cancel_then_selective_apply(password_hash, tmp_path):
    """X4-017: preview, cancel, then only the confirmed display-name change. User ids and dictation stay."""
    kept_oid, new_oid = f"oid-kept-{_stamp()}", f"oid-new-{_stamp()}"
    snapshot = tmp_path / "directory.json"
    snapshot.write_text(json.dumps({
        "version": "v-acc16",
        "entries": [
            {"object_id": kept_oid, "account": "kept", "display_name": "Neuer Name", "enabled": True},
            {"object_id": new_oid, "account": "neu", "display_name": "Neue Person", "enabled": True},
        ],
        "memberships": [],
    }), encoding="utf-8")
    previous = app.extensions.get(PROVIDER_EXTENSION, _MISSING)
    with app.app_context():
        identity.create_tables()
        entra.create_tables()
        pools.create_tables()
        admin = add_user(password_hash, "local_only", admin=True, ident=True, name="Admin")
        linked = add_user(password_hash, "local_only", name="Alter Name")
        db.session.add(entra.ClinicExternalIdentity(
            user_id=linked["id"], issuer=identity.DIRECTORY_ISSUER, tenant_id=identity.DIRECTORY_SOURCE,
            subject=kept_oid, object_id=kept_oid, created_by=admin["id"],
        ))
        pool = pools.create_author_pool(f"Dir-{_stamp()}", actor_id=admin["id"])
        pools.add_author_member(pool.id, linked["id"], actor_id=admin["id"])
        recording = Recording(user_id=linked["id"], title="Diktat bleibt")
        db.session.add(recording)
        db.session.flush()
        dictation = ClinicDictation(recording_id=recording.id, author_user_id=linked["id"])
        db.session.add(dictation)
        db.session.commit()
        dictation_id, recording_id = dictation.id, recording.id
        ids_before = [row[0] for row in db.session.query(User.id).order_by(User.id)]
        app.extensions[PROVIDER_EXTENSION] = directory_provider.select_provider("synthetic-v1", str(snapshot))
        try:
            client = browser()
            assert sign_in(client, admin["username"]).status_code == 302
            fresh = headers(client)
            capability = client.get(DIRECTORY + "/capability")
            assert capability.json["local_windows_accounts"] == "unavailable"
            assert capability.json["gap"] == "WG-ADM-009"
            managed = [{"kind": "author", "id": pool.id}]
            preview = client.post(DIRECTORY + "/preview", headers=fresh, json={"managed_pools": managed})
            assert preview.status_code == 200, preview.get_data(as_text=True)[:500]
            body = preview.json
            assert any(row["kind"] == "create_pending_user" and row["object_id"] == new_oid for row in body["actions"])
            rename = [row for row in body["actions"] if row["kind"] == "update_display_name" and row["object_id"] == kept_oid]
            assert len(rename) == 1 and rename[0]["before"] == "Alter Name" and rename[0]["after"] == "Neuer Name"
            assert any(row["kind"] == "remove" and row["user_id"] == linked["id"] for row in body["membership_changes"])
            db.session.expire_all()
            assert db.session.get(User, linked["id"]).name == "Alter Name"
            assert pools.ClinicAuthorPoolMember.query.filter_by(pool_id=pool.id, user_id=linked["id"]).count() == 1
            assert User.query.filter_by(name="Neue Person").count() == 0
            applied = client.post(DIRECTORY + "/apply", headers=fresh, json={
                "version": body["version"], "hash": body["hash"], "managed_pools": managed,
                "actions": [{"kind": "update_display_name", "object_id": kept_oid}], "memberships": [],
            })
            assert applied.status_code == 200, applied.get_data(as_text=True)[:500]
            assert (applied.json["applied_actions"], applied.json["applied_memberships"]) == (1, 0)
            db.session.expire_all()
            assert db.session.get(User, linked["id"]).name == "Neuer Name"
            assert pools.ClinicAuthorPoolMember.query.filter_by(pool_id=pool.id, user_id=linked["id"]).count() == 1
            assert User.query.filter_by(name="Neue Person").count() == 0
            assert [row[0] for row in db.session.query(User.id).order_by(User.id)] == ids_before
            kept = db.session.get(ClinicDictation, dictation_id)
            assert kept.author_user_id == linked["id"] and kept.version_counter == 0
            assert db.session.get(Recording, recording_id).title == "Diktat bleibt"
        finally:
            if previous is _MISSING:
                app.extensions.pop(PROVIDER_EXTENSION, None)
            else:
                app.extensions[PROVIDER_EXTENSION] = previous


def test_x4_018_iwa_hints_never_sign_in_or_bind():
    """X4-018: unknown or forged Windows login hints do not sign in and do not bind a SID."""
    forged_sid = "S-1-5-21-9-9-9-9999"
    hints = {
        "Authorization": "Negotiate c3ludGhldGlj", "X-Remote-User": "CORP\\not-a-user",
        "X-Iwa-Sid": forged_sid, "X-Forwarded-User": "CORP\\forged",
    }
    with app.app_context():
        identity.create_tables()
        entra.create_tables()
        users_before = User.query.count()
        links_before = entra.ClinicExternalIdentity.query.count()
        with pytest.raises(ValueError, match="retired"):
            iwa_identity.IwaConfig(enabled=True)
        with pytest.raises(identity.AuthenticationFailed):
            iwa_identity.resolve_identity(
                iwa_identity.IwaConfig(), {"REMOTE_USER": forged_sid},
                claim_once=lambda *_args: (_ for _ in ()).throw(AssertionError("replay store")),
            )
        anonymous = browser()
        missing = anonymous.post(
            BASE + "/iwa/login", headers=hints, json={"username": "CORP\\not-a-user", "sid": forged_sid},
            environ_overrides={"REMOTE_USER": forged_sid, "clinic.iwa.assertion": forged_sid},
        )
        assert missing.status_code == 404
        assert "WWW-Authenticate" not in missing.headers
        assert session_id(anonymous) is None
        prepared = identity_client(entra.EntraConfig(), _no_exchange)
        token = prepared.get("/csrf").json["csrf"]
        mounted = prepared.post(
            BASE + "/iwa/login",
            headers={**hints, "X-CSRF-Token": token, "X-CSRFToken": token},
            json={"username": "CORP\\not-a-user", "sid": forged_sid},
            environ_overrides={"REMOTE_USER": forged_sid, "clinic.iwa.assertion": forged_sid},
        )
        assert (mounted.status_code, mounted.json["code"]) == (422, "CAPABILITY_UNAVAILABLE")
        assert "WWW-Authenticate" not in mounted.headers
        assert session_id(prepared) is None
        assert anonymous.post(BASE + "/iwa/login").status_code == 404
        assert User.query.count() == users_before
        assert entra.ClinicExternalIdentity.query.filter(
            (entra.ClinicExternalIdentity.subject == forged_sid) | (entra.ClinicExternalIdentity.object_id == forged_sid)
        ).count() == 0
        assert entra.ClinicExternalIdentity.query.count() == links_before
