"""OpenCloud admin switch (OC-11).

The blueprint stays off the shared app: the integrator mounts it and adds the
ADMIN policy rows. These checks use a private Flask app plus the setting
helpers. Nothing here opens a socket.
"""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from flask import Flask, jsonify
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect, generate_csrf
from sqlalchemy.exc import SQLAlchemyError

from src.app import app as suite_app, db
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.opencloud_settings import (
    SETTING_KEY,
    admin_view,
    base_url,
    ca_bundle,
    enabled,
    persist_enabled,
    stored_enabled,
)
from src.clinic.routes_opencloud_admin import ENDPOINTS, PREFIX, blueprint
from src.models import SystemSetting, User

_CONFIG_KEYS = (
    "OPENCLOUD_BASE_URL", "OPENCLOUD_CA_FILE", "PLOUDRLI_KEYCLOAK_ISSUER",
    "PLOUDRLI_KEYCLOAK_CLIENT_ID", "PLOUDRLI_KEYCLOAK_CLIENT_SECRET",
)
_SECRET = "OC11-SYNTHETIC-SECRET"
_ORIGIN = "https://oc11.invalid"


@pytest.fixture
def endpoint_app(monkeypatch, tmp_path):
    test_app = Flask("oc11-opencloud")
    test_app.config.update(
        TESTING=True, SECRET_KEY="oc11-synthetic-secret", WTF_CSRF_ENABLED=True,
        WTF_CSRF_CHECK_DEFAULT=False, SQLALCHEMY_DATABASE_URI="sqlite:///" + str(tmp_path / "oc11.db"),
    )
    for key in _CONFIG_KEYS:
        monkeypatch.delenv(key, raising=False)
    db.init_app(test_app)
    with test_app.app_context():
        db.create_all()
    login_manager = LoginManager(test_app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    CSRFProtect(test_app)
    test_app.register_blueprint(blueprint)

    @test_app.get("/_csrf")
    def issue_csrf():
        return jsonify(csrf_token=generate_csrf())

    return test_app


def test_http_fixture_owns_its_database(endpoint_app):
    with suite_app.app_context():
        suite_database = db.engine.url
    with endpoint_app.app_context():
        assert db.engine.url != suite_database


def _user(*, admin, status="active"):
    tag = uuid.uuid4().hex[:10]
    user = User(username="oc11" + tag, email=tag + "@example.invalid", password="x", is_admin=admin)
    db.session.add(user)
    db.session.flush()
    db.session.add(ClinicAccountPolicy(user_id=user.id, status=status, is_identity_admin=False))
    db.session.commit()
    return user


def _client(test_app, user_id=None):
    client = test_app.test_client()
    if user_id is not None:
        with client.session_transaction() as sess:
            sess["_user_id"] = str(user_id)
            sess["_fresh"] = True
    token = client.get("/_csrf").get_json()["csrf_token"]
    return client, {"X-CSRFToken": token}


@pytest.mark.parametrize("raw,expected", [
    ("https://oc11.invalid", "https://oc11.invalid"),
    ("https://oc11.invalid/", "https://oc11.invalid"),
    ("https://OC11.INVALID:443", "https://oc11.invalid"),
    ("https://oc11.invalid:8443", "https://oc11.invalid:8443"),
    ("https://[2001:db8::11]", "https://[2001:db8::11]"),
    ("http://oc11.invalid", ""),
    ("https://oc11.invalid/remote.php", ""),
    ("https://oc11.invalid?x=1", ""),
    ("https://oc11.invalid#frag", ""),
    ("https://user:pw@oc11.invalid", ""),
    ("https://oc11.invalid/.", ""),
    ("", ""),
])
def test_base_url_is_a_bare_https_origin_or_empty(endpoint_app, monkeypatch, raw, expected):
    monkeypatch.setitem(endpoint_app.config, "OPENCLOUD_BASE_URL", raw)
    with endpoint_app.app_context():
        assert base_url() == expected


def test_config_wins_over_environment_and_env_is_the_fallback(endpoint_app, monkeypatch):
    monkeypatch.setenv("OPENCLOUD_BASE_URL", "https://from-env.invalid")
    with endpoint_app.app_context():
        assert base_url() == "https://from-env.invalid"
    monkeypatch.setitem(endpoint_app.config, "OPENCLOUD_BASE_URL", "https://from-config.invalid")
    with endpoint_app.app_context():
        assert base_url() == "https://from-config.invalid"


def test_ca_bundle_is_a_file_or_true_and_never_false(endpoint_app, tmp_path, monkeypatch):
    ca = tmp_path / "ca.pem"
    ca.write_text("synthetic\n", encoding="utf-8")
    monkeypatch.setitem(endpoint_app.config, "OPENCLOUD_CA_FILE", str(ca))
    with endpoint_app.app_context():
        assert ca_bundle() == str(ca)
        assert ca_bundle() is not False
    monkeypatch.setitem(endpoint_app.config, "OPENCLOUD_CA_FILE", str(tmp_path / "missing.pem"))
    with endpoint_app.app_context():
        assert ca_bundle() is True
    monkeypatch.setitem(endpoint_app.config, "OPENCLOUD_CA_FILE", "false")
    with endpoint_app.app_context():
        assert ca_bundle() is True


def test_enabled_is_off_until_the_flag_and_a_usable_origin_exist(endpoint_app, monkeypatch, tmp_path):
    with endpoint_app.app_context():
        assert stored_enabled() is False
        assert enabled() is False
        assert admin_view()["status"] == "origin_missing"
    monkeypatch.setitem(endpoint_app.config, "OPENCLOUD_BASE_URL", _ORIGIN)
    with endpoint_app.app_context():
        persist_enabled(True)
        assert SystemSetting.get_setting(SETTING_KEY, False) is True
        assert enabled() is True
        assert admin_view()["status"] == "ready"
    monkeypatch.setitem(endpoint_app.config, "OPENCLOUD_CA_FILE", str(tmp_path / "missing.pem"))
    with endpoint_app.app_context():
        assert enabled() is False
        assert admin_view()["status"] == "ca_missing"
        assert ca_bundle() is True


def test_endpoints_are_named_for_the_admin_policy():
    assert ENDPOINTS == (
        "clinic_opencloud_admin.read_settings",
        "clinic_opencloud_admin.update_settings",
    )
    assert blueprint.name == "clinic_opencloud_admin"


def test_get_is_admin_only_and_does_not_write_or_dial(endpoint_app, monkeypatch):
    import urllib.request

    def refuse_network(*_args, **_kwargs):
        raise AssertionError("network")

    monkeypatch.setattr(urllib.request, "urlopen", refuse_network)
    with endpoint_app.app_context():
        admin = _user(admin=True)
        author = _user(admin=False)
        revoked = _user(admin=True, status="disabled")
        admin_id, author_id, revoked_id = admin.id, author.id, revoked.id
    anonymous = endpoint_app.test_client()
    assert anonymous.get(PREFIX).status_code == 401
    author_client, _headers = _client(endpoint_app, author_id)
    revoked_client, _revoked_headers = _client(endpoint_app, revoked_id)
    assert author_client.get(PREFIX).status_code == 403
    assert revoked_client.get(PREFIX).status_code == 403
    monkeypatch.setitem(endpoint_app.config, "OPENCLOUD_BASE_URL", f"https://user:{_SECRET}@oc11.invalid/dav?x=1")
    monkeypatch.setitem(endpoint_app.config, "PLOUDRLI_KEYCLOAK_ISSUER", f"https://admin:{_SECRET}@kc.invalid/realms/a")
    monkeypatch.setitem(endpoint_app.config, "PLOUDRLI_KEYCLOAK_CLIENT_ID", "ploudrli-web")
    monkeypatch.setitem(endpoint_app.config, "PLOUDRLI_KEYCLOAK_CLIENT_SECRET", _SECRET)
    client, _headers = _client(endpoint_app, admin_id)
    response = client.get(PREFIX)
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    body = response.get_json()
    assert set(body) == {"enabled", "origin", "issuer", "client_id", "status", "ca"}
    assert body["enabled"] is False
    assert body["origin"] is None
    assert body["issuer"] is None
    assert body["client_id"] == "ploudrli-web"
    assert body["status"] == "origin_invalid"
    raw = response.get_data(as_text=True)
    assert _SECRET not in raw
    with endpoint_app.app_context():
        assert SystemSetting.query.filter_by(key=SETTING_KEY).count() == 0


@pytest.mark.parametrize("payload", [
    {"enabled": "true"},
    {"enabled": 1},
    {"enabled": 0},
    {"enabled": "on"},
    {"enabled": None},
    {"on": True},
    {"enabled": True, "token": "x"},
    {},
])
def test_patch_rejects_anything_except_a_strict_boolean(endpoint_app, payload):
    with endpoint_app.app_context():
        admin_id = _user(admin=True).id
    client, headers = _client(endpoint_app, admin_id)
    response = client.patch(PREFIX, json=payload, headers=headers)
    assert response.status_code == 400
    assert response.get_json()["code"] == "invalid"
    with endpoint_app.app_context():
        assert stored_enabled() is False


def test_patch_requires_csrf_and_a_usable_origin(endpoint_app, monkeypatch, tmp_path: Path):
    with endpoint_app.app_context():
        admin_id = _user(admin=True).id
    client, headers = _client(endpoint_app, admin_id)
    missing = client.patch(PREFIX, json={"enabled": True})
    assert missing.status_code == 403
    assert missing.get_json()["code"] == "csrf_failed"
    refused = client.patch(PREFIX, json={"enabled": True}, headers=headers)
    assert refused.status_code == 409
    assert refused.get_json()["code"] == "origin_required"
    monkeypatch.setitem(endpoint_app.config, "OPENCLOUD_BASE_URL", "https://oc11.invalid/remote.php/dav")
    invalid = client.patch(PREFIX, json={"enabled": True}, headers=headers)
    assert invalid.status_code == 409
    assert _SECRET not in invalid.get_data(as_text=True)
    monkeypatch.setitem(endpoint_app.config, "OPENCLOUD_BASE_URL", _ORIGIN)
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ISSUER", "https://kc.invalid/realms/suedhang")
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_CLIENT_ID", "ploudrli-web")
    monkeypatch.setitem(endpoint_app.config, "OPENCLOUD_CA_FILE", str(tmp_path / "missing.pem"))
    ca_missing = client.patch(PREFIX, json={"enabled": True}, headers=headers)
    assert ca_missing.status_code == 409
    assert ca_missing.get_json()["code"] == "ca_missing"
    ca = tmp_path / "ca.pem"
    ca.write_text("synthetic\n", encoding="utf-8")
    monkeypatch.setitem(endpoint_app.config, "OPENCLOUD_CA_FILE", str(ca))
    turned_on = client.patch(PREFIX, json={"enabled": True}, headers=headers)
    assert turned_on.status_code == 200
    assert turned_on.get_json()["enabled"] is True
    assert turned_on.get_json()["origin"] == _ORIGIN
    assert turned_on.get_json()["issuer"] == "https://kc.invalid/realms/suedhang"
    assert turned_on.get_json()["status"] == "ready"
    assert str(ca) not in turned_on.get_data(as_text=True)
    with endpoint_app.app_context():
        assert enabled() is True
        with db.engine.connect() as connection:
            value = connection.execute(db.select(SystemSetting.value).where(SystemSetting.key == SETTING_KEY)).scalar_one()
        assert value == "true"
    turned_off = client.patch(PREFIX, json={"enabled": False}, headers=headers)
    assert turned_off.status_code == 200
    assert turned_off.get_json()["enabled"] is False
    assert turned_off.get_json()["status"] == "off"
    with endpoint_app.app_context():
        assert enabled() is False


def test_failed_commit_does_not_keep_the_flag(endpoint_app, monkeypatch):
    with endpoint_app.app_context():
        admin_id = _user(admin=True).id
    monkeypatch.setitem(endpoint_app.config, "OPENCLOUD_BASE_URL", _ORIGIN)

    def boom():
        raise SQLAlchemyError("database refused")

    monkeypatch.setattr(db.session, "commit", boom)
    client, headers = _client(endpoint_app, admin_id)
    response = client.patch(PREFIX, json={"enabled": True}, headers=headers)
    assert response.status_code == 503
    assert response.get_json()["code"] == "dependency_unavailable"
    assert "database refused" not in response.get_data(as_text=True)
    monkeypatch.undo()
    with endpoint_app.app_context():
        assert stored_enabled() is False
