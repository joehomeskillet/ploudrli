"""Stable local identity and single-use authorization, without an email lookup."""
from time import time
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import Forbidden

from src.app import app, db
from src.clinic import opencloud_identity as identity
from src.models import User
from src.clinic.identity import ClinicAccountPolicy


@pytest.fixture
def configured(monkeypatch):
    # Real form path: other tests set WTF_CSRF_ENABLED=False at import, so
    # login.html never gets form.csrf_token. Restore it for this module.
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", True)
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ISSUER", "https://id.example.test/realms/clinic")
    monkeypatch.setenv("PLOUDRLI_PUBLIC_ORIGIN", "https://app.example.test")
    with app.app_context():
        identity.create_tables()
        yield


def account(name):
    user = User(username=name, email=name+"@example.test", password="unused")
    db.session.add(user)
    db.session.flush()
    db.session.add(ClinicAccountPolicy(user_id=user.id, login_policy="local_only", status="active"))
    db.session.commit()
    return user


def test_operator_binding_pins_verified_subject_even_if_email_matches(configured):
    one, two = account("first"), account("other")
    guid = str(uuid4())
    binding = identity.bind_user(one.id, guid)
    assert identity.bind_user(one.id, guid).user_id == one.id
    with pytest.raises((ValueError, IntegrityError)):
        identity.bind_user(two.id, guid)
    claims = {"iss": binding.issuer, "uuid": guid, "sub": "stable-sub", "email": two.email}
    assert identity.resolve_binding(claims).user_id == one.id
    with pytest.raises(Forbidden):
        identity.resolve_binding({**claims, "uuid": str(uuid4())})
    with pytest.raises(Forbidden):
        identity.resolve_binding({**claims, "sub": "replacement"})
    with pytest.raises(Forbidden):
        identity.resolve_binding({**claims, "iss": "https://other.example"})


def test_pending_callback_is_single_use_and_bound_to_the_browser(configured):
    with app.test_request_context():
        state, nonce, verifier = identity.new_pending("login")
        assert len(verifier) >= 43 and nonce
        from flask import session
        original = dict(session)
        session.clear()
        with pytest.raises(Forbidden):
            identity.consume(state, "login")
        session.update(original)
        assert identity.consume(state, "login").nonce == nonce
        with pytest.raises(Forbidden):
            identity.consume(state, "login")


def test_enforcement_closes_prior_sessions_and_does_not_require_export(configured, monkeypatch):
    from flask import session
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ENFORCE_ADMISSION", "1")
    with app.test_request_context():
        session["_user_id"] = "123"
        assert not identity.admitted_session()
        session["keycloak_admitted_until"] = time() - 1
        assert not identity.admitted_session()


def test_expired_callback_and_disabled_local_account_are_refused(configured):
    row = account("disabled-after-enrollment")
    guid = str(uuid4())
    binding = identity.bind_user(row.id, guid)
    with app.test_request_context():
        state, _, _ = identity.new_pending("login", row.id)
        pending = db.session.get(identity.ClinicOpenCloudPending, identity._digest(state))
        pending.expires = int(time()) - 1
        db.session.commit()
        with pytest.raises(Forbidden):
            identity.consume(state, "login")
    policy = db.session.get(ClinicAccountPolicy, row.id)
    policy.status = "disabled"
    db.session.commit()
    with pytest.raises(Forbidden):
        identity.resolve_binding({"iss": binding.issuer, "uuid": guid, "sub": "account"})


def test_login_post_finishes_locally_under_self_only_form_policy(configured):
    from lxml import html
    from src.clinic.routes_keycloak_login import login_continuation
    from urllib.parse import parse_qs, urlsplit
    with app.test_request_context(method="POST"):
        response = login_continuation()
        assert response.status_code == 200 and "Location" not in response.headers
        assert response.headers["Referrer-Policy"] == "no-referrer"
        dom = html.fromstring(response.data)
        link = urlsplit(dom.get_element_by_id("keycloak-continue").get("href"))
        assert (link.scheme, link.netloc) == ("https", "id.example.test")
        query = parse_qs(link.query)
        assert query["code_challenge_method"] == ["S256"] and "code_verifier" not in query
        assert "opencloud-api" not in query["scope"][0]
        assert [urlsplit(src).path for src in dom.xpath("//script/@src")] == ["/static/js/clinic/keycloak-login.js"]


@pytest.mark.parametrize(("issuer", "flag", "expected"), [
    ("https://id.example.test/realm", None, True),
    ("https://id.example.test/realm", "0", True),
    ("", None, False),
    ("", "1", True),
])
def test_issuer_and_required_admission_cannot_silently_fall_back(monkeypatch, issuer, flag, expected):
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ISSUER", issuer)
    monkeypatch.delenv("PLOUDRLI_KEYCLOAK_ENFORCE_ADMISSION", raising=False)
    if flag is not None:
        monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ENFORCE_ADMISSION", flag)
    with app.test_request_context():
        assert identity.enforce_admission() is expected
        assert identity.admitted_session() is not expected


def _local_password_account(name, password, *, login_policy="local_only", status="active"):
    from src.clinic.identity import hash_password
    user = User(username=name, email=f"{name}@example.test", password=hash_password(password))
    db.session.add(user)
    db.session.flush()
    db.session.add(ClinicAccountPolicy(user_id=user.id, login_policy=login_policy, status=status))
    db.session.commit()
    return user


def _post_login(client, login_id, password):
    import re
    page = client.get("/login")
    assert page.status_code == 200
    match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.get_data(as_text=True))
    assert match and match.group(1)
    return client.post("/login", data={
        "login_id": login_id,
        "password": password,
        "csrf_token": match.group(1),
    })


def test_unbound_local_login_requires_explicit_opt_in_and_has_no_opencloud_grant(configured, monkeypatch):
    from src.clinic import opencloud_connection
    from werkzeug.exceptions import Forbidden as WerkzeugForbidden

    secret = "synthetic-local-passphrase-22"
    user = _local_password_account("local22", secret)
    monkeypatch.setattr("src.clinic.opencloud_settings.enabled", lambda: True)
    monkeypatch.setattr("src.clinic.opencloud_settings.base_url", lambda: "https://oc.example.test")

    # Strict default: opt-in is off -> unbound local account cannot sign in locally.
    monkeypatch.delenv("PLOUDRLI_KEYCLOAK_ALLOW_LOCAL_LOGIN", raising=False)
    client = app.test_client()
    denied = _post_login(client, user.username, secret)
    assert denied.status_code == 403
    with client.session_transaction() as sess:
        assert "_user_id" not in sess

    # Explicit opt-in enabled: wrong password is still rejected.
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ALLOW_LOCAL_LOGIN", "1")
    wrong = _post_login(client, user.username, "wrong-password")
    assert wrong.status_code == 200
    with client.session_transaction() as sess:
        assert "_user_id" not in sess

    # Correct password for active unbound local account succeeds and stays admitted.
    ok = _post_login(client, user.username, secret)
    assert ok.status_code == 302
    with client.session_transaction() as sess:
        assert sess.get("_user_id") == user.get_id()
        assert sess.get("clinic_provider") == "local"
        assert "keycloak_admitted_until" not in sess

    # Subsequent authenticated request works, but OpenCloud authorization is absent.
    conn_status = client.get("/api/clinic/v1/opencloud/connection")
    assert conn_status.status_code == 200
    assert conn_status.get_json() == {"enabled": True, "connected": False, "needs_reauth": False}
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", False)
    conn_start = client.post("/api/clinic/v1/opencloud/connection", json={})
    assert conn_start.status_code == 403
    with app.test_request_context():
        from flask import session
        from flask_login import login_user
        login_user(db.session.get(User, user.id))
        session["_user_id"] = user.get_id()
        with pytest.raises(WerkzeugForbidden):
            opencloud_connection.user_token()

    # Turning opt-in off invalidates the local session on the next request.
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ALLOW_LOCAL_LOGIN", "0")
    after_disable = client.get("/api/clinic/v1/opencloud/connection")
    assert after_disable.status_code == 401


def test_bound_account_cannot_bypass_ad_admission_or_revocation_via_local_password(configured, monkeypatch):
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ALLOW_LOCAL_LOGIN", "1")
    secret = "synthetic-bound-passphrase-99"
    user = _local_password_account("bound-ad-user", secret, login_policy="local_and_entra")
    identity.bind_user(user.id, str(uuid4()))

    # Federated-bound account must still go through Keycloak continuation, never direct local sign-in.
    client = app.test_client()
    response = _post_login(client, user.username, secret)
    assert response.status_code == 200
    assert b"keycloak-continue" in response.data
    with client.session_transaction() as sess:
        assert "_user_id" not in sess

    # Expired AD session or missing/revoked group (renewal returns None) expires the session even with opt-in on.
    monkeypatch.setattr("src.clinic.keycloak_session.renew_admission", lambda: False)
    with client.session_transaction() as sess:
        sess["_user_id"] = user.get_id()
        sess["clinic_provider"] = "local"
        sess["clinic_security_version"] = 1
        sess["clinic_reauth_at"] = time()
        sess["keycloak_admitted_uid"] = user.get_id()
        sess["keycloak_admitted_issuer"] = identity.issuer()
        sess["keycloak_admitted_until"] = time() - 5
    expired = client.get("/api/clinic/v1/opencloud/connection")
    assert expired.status_code == 401

    # Even without keycloak_admitted_* keys, a bound user cannot be admitted as a local-only session.
    with client.session_transaction() as sess:
        sess.clear()
        sess["_user_id"] = user.get_id()
        sess["clinic_provider"] = "local"
        sess["clinic_security_version"] = 1
        sess["clinic_reauth_at"] = time()
    forged_local = client.get("/api/clinic/v1/opencloud/connection")
    assert forged_local.status_code == 401
