"""The token store is bound to user and instance. Renewal and disconnect use compare-and-set."""
from time import time
from types import SimpleNamespace
from uuid import uuid4

import pytest
from cryptography.fernet import Fernet
from joserfc import jwt
from joserfc.jwk import RSAKey
from werkzeug.exceptions import Forbidden, Unauthorized

from src.app import app, db
from src.clinic import opencloud_connection as conn, opencloud_identity as ident, opencloud_identity_oidc as oidc
from src.clinic.identity import ClinicAccountPolicy
from src.models import User


@pytest.fixture
def records(tmp_path, monkeypatch):
    issuer, origin = "https://id.example.test/realms/main", "https://cloud.example.test"
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ISSUER", issuer)
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ENFORCE_ADMISSION", "1")
    key_file = tmp_path / "keys"
    key_file.write_bytes(Fernet.generate_key())
    monkeypatch.setenv("PLOUDRLI_OPENCLOUD_TOKEN_KEY_FILE", str(key_file))
    with app.test_request_context():
        ident.create_tables()
        rows = []
        for name in ("one", "two"):
            user = User(username=name, email=name+"@example.test", password="unused")
            db.session.add(user)
            db.session.flush()
            db.session.add(ClinicAccountPolicy(user_id=user.id, login_policy="local_only", status="active"))
            db.session.commit()
            row = ident.bind_user(user.id, str(uuid4()))
            row.subject = name
            db.session.commit()
            rows.append(row)
        yield rows, origin


def fresh(row, token, refresh, *, expires=None):
    grants = {"access_token": token, "refresh_token": refresh}
    verified = {"sub": row.subject, "uuid": row.object_guid, "exp": int(time())+240 if expires is None else expires}
    return grants, verified


def test_ciphertext_bound_to_user_and_instance_and_lease_refresh(records, monkeypatch):
    rows, origin = records
    first, second = rows
    monkeypatch.setattr(conn, "_context", lambda: (first, origin))
    pending = SimpleNamespace(user_id=first.user_id, grant_generation=first.grant_generation)
    conn.connect(pending, fresh(first, "first-access", "first-refresh", expires=1))
    saved = db.session.get(conn.Grant, (first.user_id, origin))
    assert b"first-access" not in saved.ciphertext and b"first-refresh" not in saved.ciphertext
    for row, cloud in ((second, origin), (first, "https://another.example.test")):
        with pytest.raises(Unauthorized):
            conn._unpack(row, cloud, saved)
    used = []
    def refresh(raw):
        used.append(raw)
        return fresh(first, "second-access", "second-refresh")
    monkeypatch.setattr(oidc, "refresh", refresh)
    assert conn.user_token() == "second-access"
    assert conn.user_token() == "second-access"
    assert used == ["first-refresh"]
    db.session.refresh(saved)
    assert conn._unpack(first, origin, saved) == ("second-access", "second-refresh")
    conn.disconnect()
    with pytest.raises(Unauthorized):
        conn.user_token()


def test_disconnect_during_refresh_wins(records, monkeypatch):
    rows, origin = records
    first = rows[0]
    monkeypatch.setattr(conn, "_context", lambda: (first, origin))
    pending = SimpleNamespace(user_id=first.user_id, grant_generation=first.grant_generation)
    conn.connect(pending, fresh(first, "initial", "refresh", expires=1))
    def disconnect_then_return(raw):
        conn.disconnect()
        return fresh(first, "rotated", "rotated-refresh")
    monkeypatch.setattr(oidc, "refresh", disconnect_then_return)
    with pytest.raises(Unauthorized):
        conn.user_token()
    assert db.session.get(conn.Grant, (first.user_id, origin)) is None


def test_signed_access_requires_both_groups_and_correct_audience(records):
    rows, _ = records
    key = RSAKey.generate_key(2048, {"use": "sig", "kid": "test"})
    keys = {"keys": [key.as_dict(private=False)]}
    now = int(time())
    good = dict(iss=rows[0].issuer, sub="one", uuid=rows[0].object_guid, azp="ploudrli", aud="opencloud",
                scope="openid opencloud-api", groups=["AP-Ploudrli", "AP-OpenCloud"], typ="Bearer", iat=now, exp=now+60)
    def sign(data):
        return jwt.encode({"alg":"RS256", "kid":"test"}, data, key)
    assert oidc.access(sign(good), keys)["sub"] == "one"
    for invalid in ({"groups":["AP-Ploudrli"]}, {"groups":["AP-OpenCloud"]}, {"aud":"ploudrli"}, {"azp":"web"},
                    {"exp":now-1}, {"scope":"openid"}, {"iss":"https://other.example.test"}):
        with pytest.raises(Forbidden):
            oidc.access(sign({**good, **invalid}), keys)
