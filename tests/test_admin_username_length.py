"""Account commands enforce the database username length boundary."""

import uuid
from time import time

import pytest

from src.app import app, db
from src.clinic.identity import ClinicAccountPolicy
from src.models import User
from src.models.user import USERNAME_MAX_LENGTH

app.config["WTF_CSRF_ENABLED"] = False


@pytest.fixture
def admin_client():
    with app.app_context():
        s = uuid.uuid4().hex[:8]
        admin = User(username=f"ulen_{s}", email=f"ulen_{s}@local.test", password="x", is_admin=True)
        db.session.add(admin)
        db.session.flush()
        db.session.add(ClinicAccountPolicy(user_id=admin.id, status='active', is_identity_admin=True))
        db.session.commit()
        admin_id = admin.id
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["_user_id"] = str(admin_id)
        sess["_fresh"] = True
        sess.update(clinic_provider='local', clinic_security_version=0, clinic_reauth_at=time())
    client.environ_base['HTTP_X_CSRFTOKEN'] = client.get('/api/csrf-token').json['csrf_token']
    yield client, admin_id
    _cleanup(admin_id)


def _cleanup(*ids):
    with app.app_context():
        for uid in ids:
            ClinicAccountPolicy.query.filter_by(user_id=uid).delete()
            u = db.session.get(User, uid)
            if u:
                db.session.delete(u)
        db.session.commit()


def test_create_refuses_a_long_username(admin_client):
    client, _ = admin_client
    username = 'u' * (USERNAME_MAX_LENGTH + 1)
    resp = client.post('/admin/users', json={'username': username, 'email': f'{uuid.uuid4().hex[:8]}@local.test'})
    try:
        assert resp.status_code == 400
        assert resp.get_json()['code'] == 'invalid_username'
    finally:
        if resp.status_code == 201:
            _cleanup(resp.get_json()['id'])


def test_update_refuses_a_long_username(admin_client):
    client, admin_id = admin_client
    resp = client.put(f'/admin/users/{admin_id}',
                      json={'username': 'u' * (USERNAME_MAX_LENGTH + 1), 'expected_version': 1})
    assert resp.status_code == 400
    assert resp.get_json()['code'] == 'invalid_username'
    with app.app_context():
        assert db.session.get(User, admin_id).username.startswith('ulen_')
        assert db.session.get(ClinicAccountPolicy, admin_id).version == 1


@pytest.mark.parametrize('length', [20, USERNAME_MAX_LENGTH])
def test_valid_username_length_is_accepted(admin_client, length):
    client, _ = admin_client
    name = uuid.uuid4().hex[:length].ljust(length, 'u')
    resp = client.post("/admin/users", json={"username": name, "email": f"{name[:8]}@local.test"})
    assert resp.status_code == 201, resp.data
    created = resp.get_json()['id']
    try:
        with app.app_context():
            assert User.query.filter_by(username=name).one().id == created
    finally:
        _cleanup(created)
