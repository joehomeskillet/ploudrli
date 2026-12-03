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
