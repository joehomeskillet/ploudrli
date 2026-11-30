"""Owner Q-ACCOUNTS (2026-11-30): every administrator manages accounts, without a 5-minute step-up.

Synthetic accounts only. The identity-admin flag still guards itself, clinical rights stay a
separate explicit step and the last local identity administrator stays protected.
"""

import re
import time

import pytest

from src.app import app, db
from src.clinic import identity
from src.models import AuditEvent, User
from src.services import audit

PASSWORD = 'synthetic administration phrase 37'


def csrf(client):
    page = client.get('/login')
    if page.status_code == 200:
        return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.get_data(as_text=True))[1]
    return client.get('/api/csrf-token').json['csrf_token']


def command(client, method, path, **data):
    return client.open(path, method=method, json=data, headers={'X-CSRFToken': csrf(client)})


def sign_in(login_id):
    client = app.test_client()
    assert client.post('/login', data={'login_id': login_id, 'password': PASSWORD,
                                      'csrf_token': csrf(client)}).status_code == 302
    return client


def add_local_user(username, *, is_admin):
    first = User.find_by_email('qa-identity@example.invalid')
    user = User(username=username, email=f'{username}@example.invalid', password=first.password, is_admin=is_admin)
    db.session.add(user)
    db.session.flush()
    db.session.add(identity.ClinicAccountPolicy(user_id=user.id, status='active', login_policy='local_only'))
    db.session.commit()
    return user.id


@pytest.fixture
def accounts(monkeypatch):
    monkeypatch.setitem(app.config, 'WTF_CSRF_ENABLED', True)
    with app.app_context():
        audit.flush()  # queued rows of earlier tests must land before they are cleared
        AuditEvent.query.delete()
        db.session.commit()
        assert identity.bootstrap_first_admin('qa_identity', 'qa-identity@example.invalid', PASSWORD)
        identity_admin = User.find_by_email('qa-identity@example.invalid').id
        plain_admin = add_local_user('qa_plain_admin', is_admin=True)
        member = add_local_user('qa_member', is_admin=False)
        assert db.session.get(identity.ClinicAccountPolicy, plain_admin).is_identity_admin is False
    return {'identity_admin': identity_admin, 'plain_admin': plain_admin, 'member': member}


def test_plain_admin_creates_edits_disables_and_issues_codes(accounts):
    client = sign_in('qa_plain_admin')
    created = command(client, 'POST', '/admin/users', username='qa_new_typist', email='qa-new-typist@example.invalid',
                      name='Synthetische Schreibkraft')
    assert created.status_code == 201, created.json
    row = created.json
    assert (row['status'], row['is_admin'], row['is_identity_admin']) == ('pending_activation', False, False)
    path = f"/admin/users/{row['id']}"
    edited = command(client, 'PUT', path, expected_version=row['version'], name='Neu benannt')
    assert edited.status_code == 200 and edited.json['name'] == 'Neu benannt'
    code = command(client, 'PUT', path, expected_version=edited.json['version'], issue_recovery=True)
    assert code.status_code == 201 and code.json['purpose'] == 'activate_local'
    disabled = command(client, 'PUT', path, expected_version=code.json['version'], status='disabled')
    assert disabled.status_code == 200 and disabled.json['status'] == 'disabled'
    with app.app_context():
        event = AuditEvent.query.filter_by(event='admin.user.changed', target_user_id=row['id']).first()
        assert event.actor_user_id == accounts['plain_admin']


def test_creation_works_more_than_five_minutes_after_sign_in(accounts):
    client = sign_in('qa_plain_admin')
    with client.session_transaction() as session:
        session['clinic_reauth_at'] = time.time() - 3600
    created = command(client, 'POST', '/admin/users', username='qa_late', email='qa-late@example.invalid')
    assert created.status_code == 201, created.json
    edited = command(client, 'PUT', f"/admin/users/{created.json['id']}", expected_version=created.json['version'],
                     name='Später')
    assert edited.status_code == 200


def test_non_admin_is_refused(accounts):
    client = sign_in('qa_member')
    response = command(client, 'POST', '/admin/users', username='qa_refused', email='qa-refused@example.invalid')
    assert response.status_code == 403 and response.json['code'] in ('forbidden', 'unauthorized')
    with app.app_context():
        assert User.query.filter_by(username='qa_refused').first() is None


@pytest.mark.parametrize('field', ['roles', 'pools', 'clinical_roles', 'clinical_grants'])
def test_clinical_rights_in_account_payload_are_still_refused(accounts, field):
    client = sign_in('qa_plain_admin')
    response = command(client, 'POST', '/admin/users', username='qa_grant', email='qa-grant@example.invalid',
                       **{field: ['typist']})
    assert response.status_code == 403 and response.json['code'] == 'explicit_grant_required'
    with app.app_context():
        assert User.query.filter_by(username='qa_grant').first() is None


def test_plain_admin_cannot_grant_the_identity_admin_flag(accounts):
    client = sign_in('qa_plain_admin')
    for target in (accounts['plain_admin'], accounts['member']):
        response = command(client, 'PUT', f'/admin/users/{target}', expected_version=1, is_identity_admin=True)
        assert response.status_code == 403 and response.json['code'] == 'identity_admin_required'
    with app.app_context():
        assert not db.session.get(identity.ClinicAccountPolicy, accounts['plain_admin']).is_identity_admin
        assert not db.session.get(identity.ClinicAccountPolicy, accounts['member']).is_identity_admin


@pytest.mark.parametrize('mutation', [{'status': 'disabled'}, {'is_admin': False}, {'email': 'qa-x@example.invalid'},
                                      {'issue_recovery': True}])
def test_plain_admin_cannot_change_an_identity_admin_account(accounts, mutation):
    client = sign_in('qa_plain_admin')
    target = accounts['identity_admin']
    refused = command(client, 'PUT', f'/admin/users/{target}', expected_version=1, **mutation)
    assert refused.status_code == 403 and refused.json['code'] == 'identity_admin_required'
    with app.app_context():
        policy = db.session.get(identity.ClinicAccountPolicy, target)
        user = db.session.get(User, target)
        assert (policy.status, policy.is_identity_admin, user.is_admin) == ('active', True, True)
        assert user.email == 'qa-identity@example.invalid'


@pytest.mark.parametrize('mutation', [{'status': 'disabled'}, {'is_admin': False}])
def test_last_local_identity_admin_stays_protected(accounts, mutation):
    client = sign_in('qa_identity')
    target = accounts['identity_admin']
    refused = command(client, 'PUT', f'/admin/users/{target}', expected_version=1, **mutation)
    assert refused.status_code == 409 and refused.json['code'] == 'last_local_identity_admin'
    assert refused.json['error']
    with app.app_context():
        policy = db.session.get(identity.ClinicAccountPolicy, target)
        assert (policy.status, policy.is_identity_admin, db.session.get(User, target).is_admin) == ('active', True, True)
