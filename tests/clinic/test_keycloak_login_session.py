"""Clinic login stays up only while the user's own token still passes the issuer."""
from time import time
from uuid import uuid4

import pytest
from cryptography.fernet import Fernet
from joserfc import jwt
from joserfc.jwk import RSAKey
from werkzeug.exceptions import Forbidden, ServiceUnavailable

from src.app import app, db
from src.clinic import keycloak_directory, keycloak_session, opencloud_identity as identity, opencloud_identity_oidc as oidc
from src.clinic.identity import ClinicAccountPolicy
from src.models import User


@pytest.fixture
def enrolled(tmp_path, monkeypatch):
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ISSUER", "https://id.example.test/realms/clinic")
    monkeypatch.setenv("PLOUDRLI_PUBLIC_ORIGIN", "https://app.example.test")
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ENFORCE_ADMISSION", "1")
    key_file = tmp_path / "keys"
    key_file.write_bytes(Fernet.generate_key())
    monkeypatch.setenv("PLOUDRLI_OPENCLOUD_TOKEN_KEY_FILE", str(key_file))
    with app.test_request_context():
        identity.create_tables()
        user = User(username="renewed", email="renewed@example.test", password="unused")
        db.session.add(user)
        db.session.flush()
        db.session.add(ClinicAccountPolicy(user_id=user.id, login_policy="local_only", status="active"))
        db.session.commit()
        row = identity.bind_user(user.id, str(uuid4()))
        row.subject = "person"
        db.session.commit()
        yield user, row


def _admit(user, row, browser, until=None):
    from flask import session
    session.clear()
    session.update(_user_id=user.get_id(), keycloak_admitted_uid=user.get_id(),
                   keycloak_admitted_issuer=row.issuer, keycloak_browser=browser,
                   clinic_security_version=0, clinic_provider="keycloak",
                   keycloak_admitted_until=int(time()) - 5 if until is None else until)


def _claims(row, exp=None):
    return {"refresh_token": "rotated-refresh"}, {
        "sub": row.subject, "uuid": row.object_guid, "iss": row.issuer,
        "exp": int(time()) + 3600 if exp is None else exp,
    }


def test_active_session_is_continued_within_300_seconds(enrolled, monkeypatch):
    from flask import session
    user, row = enrolled
    browser = "browser-one"
    keycloak_session.remember(row, "login-refresh", browser)
    calls = []

    def refresh_user(token):
        calls.append(token)
        return _claims(row)

    monkeypatch.setattr(oidc, "refresh_user", refresh_user)
    monkeypatch.setattr("src.clinic.opencloud_connection.user_token", lambda: (_ for _ in ()).throw(AssertionError("opencloud")))
    monkeypatch.setattr(keycloak_directory, "groups_for_subject", lambda subject: (_ for _ in ()).throw(AssertionError("directory")))
    monkeypatch.setattr("src.clinic.keycloak_mappings.reconcile", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("reconcile")))
    _admit(user, row, browser)
    assert identity.admitted_session() is True
    assert calls == ["login-refresh"]
    assert int(time()) < session["keycloak_admitted_until"] <= int(time()) + 300
    assert "clinic_reauth_at" not in session and "_last_activity" not in session
    assert "login-refresh" not in session.values() and "rotated-refresh" not in session.values()
    db.session.expire_all()
    saved = db.session.get(keycloak_session.ClinicKeycloakLogin, (user.id, identity._digest(browser)))
    assert b"login-refresh" not in saved.ciphertext and b"rotated-refresh" not in saved.ciphertext
    assert identity.admitted_session() is True
    assert calls == ["login-refresh"]


def test_a_long_cookie_is_rechecked_and_other_browsers_stay_distinct(enrolled, monkeypatch):
    user, row = enrolled
    keycloak_session.remember(row, "browser-a-token", "browser-a")
    keycloak_session.remember(row, "browser-b-token", "browser-b")
    seen = []
    monkeypatch.setattr(oidc, "refresh_user", lambda token: seen.append(token) or _claims(row))
    _admit(user, row, "browser-a", until=int(time()) + 9999)
    assert identity.admitted_session() is True
    assert seen == ["browser-a-token"]
    db.session.expire_all()
    other = db.session.get(keycloak_session.ClinicKeycloakLogin, (user.id, identity._digest("browser-b")))
    assert keycloak_session._unpack(row, identity._digest("browser-b"), other) == "browser-b-token"


def test_revoked_disabled_and_replayed_identity_stop_the_session(enrolled, monkeypatch):
    user, row = enrolled
    browser = "browser-one"
    keycloak_session.remember(row, "login-refresh", browser)

    def refuse(token):
        from flask import abort
        abort(403)

    monkeypatch.setattr(oidc, "refresh_user", refuse)
    _admit(user, row, browser)
    assert identity.admitted_session() is False
    db.session.expire_all()
    assert db.session.get(keycloak_session.ClinicKeycloakLogin, (user.id, identity._digest(browser))) is None

    keycloak_session.remember(row, "login-refresh", browser)
    monkeypatch.setattr(oidc, "refresh_user", lambda token: (
        {"refresh_token": "other"}, {"sub": "other", "uuid": str(uuid4()), "iss": row.issuer, "exp": int(time()) + 60}))
    _admit(user, row, browser)
    assert identity.admitted_session() is False

    keycloak_session.remember(row, "login-refresh", browser)
    policy = db.session.get(ClinicAccountPolicy, user.id)
    policy.status = "disabled"
    db.session.commit()
    monkeypatch.setattr(oidc, "refresh_user", lambda token: (_ for _ in ()).throw(AssertionError("refresh")))
    _admit(user, row, browser)
    assert identity.admitted_session() is False
    policy.status = "active"
    policy.security_version = 4
    db.session.commit()
    keycloak_session.remember(row, "login-refresh", browser)
    _admit(user, row, browser)
    assert identity.admitted_session() is False


def test_stale_cookie_local_password_and_offline_do_not_admit(enrolled, monkeypatch):
    from flask import abort, session
    user, row = enrolled
    monkeypatch.setattr(keycloak_directory, "groups_for_subject", lambda subject: {"AP-Ploudrli"})
    monkeypatch.setattr(oidc, "refresh_user", lambda token: (_ for _ in ()).throw(AssertionError("refresh")))
    _admit(user, row, "browser-one")
    assert identity.admitted_session() is False
    session.clear()
    session.update(_user_id=user.get_id(), clinic_provider="local", clinic_security_version=0,
                   clinic_reauth_at=time())
    keycloak_session.remember(row, "login-refresh", "browser-one")
    assert identity.admitted_session() is False

    def offline(token):
        abort(503)

    monkeypatch.setattr(oidc, "refresh_user", offline)
    keycloak_session.remember(row, "login-refresh", "browser-one")
    _admit(user, row, "browser-one")
    assert identity.admitted_session() is False
    db.session.expire_all()
    assert db.session.get(keycloak_session.ClinicKeycloakLogin, (user.id, identity._digest("browser-one"))) is None


def test_simultaneous_refresh_waits_and_abandoned_lease_is_not_replayed(enrolled, monkeypatch):
    user, row = enrolled
    browser = "browser-one"
    keycloak_session.remember(row, "login-refresh", browser)
    grant = db.session.get(keycloak_session.ClinicKeycloakLogin, (user.id, identity._digest(browser)))
    grant.refresh_until = int(time()) + 30
    db.session.commit()
    monkeypatch.setattr(oidc, "refresh_user", lambda token: (_ for _ in ()).throw(AssertionError("refresh")))
    _admit(user, row, browser)
    with pytest.raises(ServiceUnavailable):
        identity.admitted_session()
    grant.refresh_until = int(time()) - 5
    db.session.commit()
    assert identity.admitted_session() is False
    db.session.expire_all()
    assert db.session.get(keycloak_session.ClinicKeycloakLogin, (user.id, identity._digest(browser))) is None


def test_refresh_user_checks_the_user_token_not_an_admin_or_opencloud_token(enrolled, monkeypatch):
    _, row = enrolled
    key = RSAKey.generate_key(2048, {"use": "sig", "kid": "test"})
    keys = {"keys": [key.as_dict(private=False)]}
    now = int(time())
    good = dict(iss=row.issuer, sub=row.subject, uuid=row.object_guid, azp="ploudrli", aud="ploudrli",
                groups=["AP-Ploudrli"], iat=now, exp=now + 60)

    def sign(data):
        return jwt.encode({"alg": "RS256", "kid": "test"}, data, key)

    seen = {}

    def tokens(params):
        seen.update(params)
        return {"id_token": sign(good), "refresh_token": "next-refresh", "access_token": "not-stored"}

    monkeypatch.setattr(oidc, "_tokens", tokens)
    monkeypatch.setattr(oidc, "_request", lambda *args, **kwargs: keys)
    monkeypatch.setattr(keycloak_directory, "groups_for_subject", lambda subject: (_ for _ in ()).throw(AssertionError("directory")))
    issued, claims = oidc.refresh_user("user-refresh")
    assert issued == {"refresh_token": "next-refresh"} and claims["sub"] == row.subject
    assert seen["grant_type"] == "refresh_token" and seen["refresh_token"] == "user-refresh"
    for invalid in ({"groups": ["AP-OpenCloud"]}, {"aud": "opencloud"}, {"azp": "admin-cli"},
                    {"iss": "https://other.example/realms/clinic"}, {"exp": now - 1}):
        monkeypatch.setattr(oidc, "_tokens", lambda params, invalid=invalid: {
            "id_token": sign({**good, **invalid}), "refresh_token": "again"})
        with pytest.raises(Forbidden):
            oidc.refresh_user("again")


def test_logout_drops_the_server_side_token(enrolled):
    from flask import session
    from src.api.auth import _clear_clinic_session
    user, row = enrolled
    keycloak_session.remember(row, "login-refresh", "browser-one")
    _admit(user, row, "browser-one", until=int(time()) + 100)
    _clear_clinic_session()
    db.session.expire_all()
    assert db.session.get(keycloak_session.ClinicKeycloakLogin, (user.id, identity._digest("browser-one"))) is None
    assert "login-refresh" not in session.values()


def test_login_callback_stores_the_refresh_token_outside_the_browser(enrolled, monkeypatch):
    from flask import session
    from src.clinic.routes_keycloak_login import login_callback
    user, row = enrolled
    with app.test_request_context():
        state, _, _ = identity.new_pending("login", user.id)
        saved = dict(session)
    with app.test_request_context(f"/api/clinic/v1/oidc/keycloak/callback?state={state}&code=abc"):
        session.update(saved)
        exp = int(time()) + 900
        monkeypatch.setattr(oidc, "exchange", lambda pending, code: ({
            "iss": row.issuer, "uuid": row.object_guid, "sub": row.subject, "exp": exp,
        }, "callback-refresh"))
        response = login_callback()
        assert response.status_code == 303
        assert "callback-refresh" not in session.values()
        assert session["keycloak_admitted_until"] <= int(time()) + 300
        assert session["keycloak_browser"] == saved["keycloak_browser"]
    db.session.expire_all()
    grant = db.session.get(keycloak_session.ClinicKeycloakLogin, (user.id, identity._digest(saved["keycloak_browser"])))
    assert grant is not None and b"callback-refresh" not in grant.ciphertext
