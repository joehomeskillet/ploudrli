"""Remember-me cookie and sign-ins after a password change (#437).

The remember-me cookie had Flask-Login's defaults (365 days, no Secure flag,
no SameSite), and neither it nor the session was ended when the password
changed. A password change or the issue of a local recovery code by an
identity administrator signs the account out of every other browser. Sign-ins made
before the change keep working until the password is next set.
"""

import uuid
from datetime import timedelta

import pytest

from tests.clinic.clinic_support import csrf_header, local_session
from src.app import app, bcrypt, db, load_user
from src.models import User
from src.clinic.identity import ClinicAccountPolicy, ClinicLocalRecovery

app.config["WTF_CSRF_ENABLED"] = False

OLD = "Old-passw0rd!x"
NEW = "Synthetic-new-passw0rd!y"


@pytest.fixture
def user_id():
    with app.app_context():
        suffix = uuid.uuid4().hex[:8]
        u = User(username=f"rev_{suffix}", email=f"rev_{suffix}@local.test",
                 password=bcrypt.generate_password_hash(OLD).decode("utf-8"))
        db.session.add(u)
        db.session.commit()
        uid = u.id
    yield uid
    with app.app_context():
        u = db.session.get(User, uid)
        if u:
            ClinicAccountPolicy.query.filter_by(user_id=u.id).delete()
            db.session.delete(u)
            db.session.commit()


def _client(login_id):
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["_user_id"] = login_id
        sess["_fresh"] = True
    return client


def _signed_in(client):
    return client.get("/account").status_code == 200


def test_cookie_settings():
    assert app.config["REMEMBER_COOKIE_SAMESITE"] == "Lax"
    assert app.config["REMEMBER_COOKIE_HTTPONLY"] is True
    assert app.config["REMEMBER_COOKIE_SECURE"] == app.config["SESSION_COOKIE_SECURE"]
    assert app.config["REMEMBER_COOKIE_DURATION"] == timedelta(days=30)
    assert not app.config.get("REMEMBER_COOKIE_REFRESH_EACH_REQUEST")


def test_no_remember_cookie_without_remember_me(user_id):
    """A signed-in browser that did not ask to be remembered gets no remember-me cookie."""
    resp = _client(str(user_id)).get("/account")
    name = app.config.get("REMEMBER_COOKIE_NAME", "remember_token")
    assert not [c for c in resp.headers.getlist("Set-Cookie") if c.startswith(name + "=")]


def test_existing_plain_id_sign_in_stays_valid(user_id):
    with app.app_context():
        assert db.session.get(User, user_id).get_id() == str(user_id)
        assert load_user(str(user_id)).id == user_id
    assert _signed_in(_client(str(user_id)))


def test_password_change_signs_out_other_browsers(user_id):
    with app.app_context():
        user = db.session.get(User, user_id)
        email = user.email
        db.session.add(ClinicAccountPolicy(user_id=user.id, status='active', login_policy='local_only'))
        db.session.commit()
    this, other = app.test_client(), app.test_client()
    for client in (this, other):
        assert client.post('/login', headers=csrf_header(client), data={'email': email, 'password': OLD}).status_code == 302
    resp = this.post("/change_password", headers=csrf_header(this), data={
        "current_password": OLD, "new_password": NEW, "confirm_password": NEW})
    assert resp.status_code == 302
    with app.app_context():
        assert db.session.get(User, user_id).session_version == 1
    assert _signed_in(this)
    assert not _signed_in(other)


def test_admin_issuing_recovery_signs_the_user_out(user_id):
    with app.app_context():
        suffix = uuid.uuid4().hex[:8]
        admin = User(username=f"reva_{suffix}", email=f"reva_{suffix}@local.test",
                     password="x", is_admin=True)
        db.session.add(admin)
        db.session.flush()
        admin_id = admin.id
        account = db.session.get(User, user_id)
        victim = local_session(account, ClinicAccountPolicy(user_id=user_id, status="active"))
        client = local_session(admin, ClinicAccountPolicy(user_id=admin_id, status="active", is_identity_admin=True))
    try:
        assert _signed_in(victim)
        resp = client.put(f"/admin/users/{user_id}", json={"issue_recovery": True, "expected_version": 1})
        assert resp.status_code == 201, resp.data
        assert resp.json["purpose"] == "reset_local"
        assert not _signed_in(victim)
    finally:
        with app.app_context():
            ClinicLocalRecovery.query.filter_by(user_id=user_id, issued_by=admin_id).delete()
            ClinicAccountPolicy.query.filter_by(user_id=admin_id).delete()
            db.session.delete(db.session.get(User, admin_id))
            db.session.commit()


@pytest.mark.parametrize("login_id", ["abc", "1:x", ""])
def test_malformed_login_ids_are_refused(login_id):
    with app.app_context():
        assert load_user(login_id) is None


def test_older_version_is_refused(user_id):
    with app.app_context():
        u = db.session.get(User, user_id)
        u.end_all_sessions()
        u.end_all_sessions()
        db.session.commit()
        assert load_user(f"{user_id}:1") is None
        assert load_user(str(user_id)) is None
        assert load_user(f"{user_id}:2").id == user_id
