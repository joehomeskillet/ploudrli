"""Password change and remembered-session regressions using synthetic accounts."""

import re

import pytest
from flask_login.utils import encode_cookie
from flask_wtf.csrf import validate_csrf

from clinic_support import login as fixture_login
from src.app import app, db
from src.clinic import identity
from src.models import AuditEvent, User

PASSWORD = 'synthetic current phrase 61'
NEW_PASSWORD = 'synthetic replacement phrase 92'
LOGIN_ID = 'synthetic-pwchange'
REAUTH = 'Bitte melde dich erneut an.'
WRONG = 'Das aktuelle Passwort ist nicht richtig.'
LOCKED = 'Zu viele Versuche. Bitte später erneut versuchen.'
CHANGED = 'Das Passwort wurde geändert.'
FORM = {'current_password': PASSWORD, 'new_password': NEW_PASSWORD, 'confirm_password': NEW_PASSWORD}


@pytest.fixture
def account(monkeypatch):
    monkeypatch.setenv('CLINIC_MODE', '1')
    monkeypatch.setitem(app.config, 'WTF_CSRF_ENABLED', True)
    monkeypatch.setattr(identity.login_lock, 'lock_settings', lambda: (0, 15))
    with app.app_context():
        user = User(username=LOGIN_ID, email=f'{LOGIN_ID}@example.invalid',
                    password=identity.hash_password(PASSWORD))
        db.session.add(user)
        db.session.flush()
        db.session.add(identity.ClinicAccountPolicy(user_id=user.id, status='active', login_policy='local_only'))
        identity.login_lock.clear_failures(user.id)
        db.session.commit()
        uid = user.id
    yield uid
    with app.app_context():
        identity.login_lock.clear_failures(uid)
        db.session.commit()


def sign_in(client, password=PASSWORD):
    login_page = client.get('/login').get_data(as_text=True)
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', login_page)[1]
    assert client.post('/login', data={
        'login_id': LOGIN_ID, 'password': password, 'csrf_token': token,
    }).status_code == 302


def post_change(client, data=FORM, *, headers=None, as_json=False):
    token = client.get('/api/csrf-token').json['csrf_token']
    body = {'json' if as_json else 'data': data}
    return client.post('/change_password', headers={'X-CSRFToken': token, **(headers or {})}, **body)


def assert_flash(client, response, path, message):
    assert response.status_code == 302 and response.location == path
    page = client.get(path)
    assert page.status_code == 200 and page.mimetype == 'text/html'
    assert message in page.get_data(as_text=True)


def remember_cookie(client, uid):
    name = app.config.get('REMEMBER_COOKIE_NAME', 'remember_token')
    with app.app_context():
        client.set_cookie(name, encode_cookie(str(uid)))
    return name


def assert_csrf_survives_refresh(client, previous_token):
    with client:
        refreshed = client.get('/api/csrf-token')
        assert refreshed.status_code == 200
        # Both signatures must still match the current session across signing timestamps.
        validate_csrf(previous_token)
        validate_csrf(refreshed.json['csrf_token'])


@pytest.mark.parametrize('already_restored', [False, True])
def test_remembered_session_requires_login_and_old_cookie_cannot_return(account, already_restored):
    client = app.test_client()
    cookie = remember_cookie(client, account)
    if already_restored:
        with client.session_transaction() as state:
            state.update(_user_id=str(account), _fresh=False, csrf_token='old-csrf')
    response = client.post('/change_password', data=FORM)
    assert client.get_cookie(cookie) is None
    with client.session_transaction() as state:
        assert '_user_id' not in state and 'csrf_token' not in state
    assert_flash(client, response, '/login', REAUTH)
    sign_in(client)
    assert_flash(client, post_change(client), '/account', CHANGED)

    replay = app.test_client()
    remember_cookie(replay, account)
    denied = replay.get('/api/csrf-token')
    assert denied.status_code == 401 and denied.json['code'] == 'authentication_required'
    assert replay.get_cookie(cookie) is None
    sign_in(replay, NEW_PASSWORD)


@pytest.mark.parametrize('path,headers', [('/api/csrf-token', {}), ('/account', {'Accept': 'application/json'})])
def test_stale_marked_session_gets_json_401(account, path, headers):
    client = app.test_client()
    sign_in(client)
    with app.app_context():
        db.session.get(identity.ClinicAccountPolicy, account).security_version += 1
        db.session.commit()
    response = client.get(path, headers=headers)
    assert response.status_code == 401 and response.json['code'] == 'authentication_required'
    with client.session_transaction() as state:
        assert '_user_id' not in state


def test_normal_session_keeps_csrf_even_with_old_remember_cookie(account):
    client = fixture_login(account)
    token = client.get('/api/csrf-token').json['csrf_token']
    assert_csrf_survives_refresh(client, token)
    with client.session_transaction() as state:
        csrf = state['csrf_token']
        state['_id'] = 'normal-login-fingerprint'
    cookie = remember_cookie(client, account)
    assert client.get('/api/csrf-token').status_code == 200
    assert client.get_cookie(cookie) is None
    with client.session_transaction() as state:
        assert state['csrf_token'] == csrf and state['_user_id'] == str(account)


def test_direct_session_with_clinic_fields_and_no_policy_keeps_csrf(world, monkeypatch):
    monkeypatch.setitem(app.config, 'WTF_CSRF_ENABLED', True)
    client = fixture_login(world['user_a'])
    with client.session_transaction() as state:
        state.update(_fresh=True, clinic_provider='local', clinic_security_version=0)
    first = client.get('/api/csrf-token')
    assert first.status_code == 200
    token = first.json['csrf_token']
    assert_csrf_survives_refresh(client, token)
    assert client.post('/logout', json={}).status_code == 400
    assert client.post('/logout', json={}, headers={'X-CSRFToken': token}).status_code == 302


def test_clinic_sign_in_without_its_account_policy_expires(account):
    client = app.test_client()
    sign_in(client)
    with app.app_context():
        db.session.delete(db.session.get(identity.ClinicAccountPolicy, account))
        db.session.commit()
    response = client.get('/api/csrf-token')
    assert response.status_code == 401 and response.json['code'] == 'authentication_required'


def test_wrong_password_and_lock_keep_audit_and_show_distinct_messages(account, monkeypatch):
    monkeypatch.setattr(identity.login_lock, 'lock_settings', lambda: (1, 15))
    client = app.test_client()
    sign_in(client)
    assert_flash(client, post_change(client, {**FORM, 'current_password': 'wrong'}), '/account', WRONG)
    assert_flash(client, post_change(client), '/account', LOCKED)
    with app.app_context():
        entries = AuditEvent.query.filter_by(event='auth.login.failed', target_user_id=account).all()
        assert [row.details['reason'] for row in entries] == ['bad_current_password']


def test_account_without_password_gets_plain_notice(account):
    with app.app_context():
        db.session.get(identity.ClinicAccountPolicy, account).login_policy = 'entra_only'
        db.session.get(User, account).password = None
        db.session.commit()
    client = fixture_login(account)
    assert_flash(client, post_change(client), '/account', 'Dieses Konto meldet sich nicht mit Passwort an.')


@pytest.mark.parametrize('password,confirmation,message', [
    (NEW_PASSWORD, 'mismatch', 'Bitte das neue Passwort eingeben und bestätigen.'),
    ('too short', 'too short', 'Das Passwort muss 15–128 Zeichen lang sein und darf nicht auf der Sperrliste stehen.'),
])
def test_form_validation_is_shown_on_account(account, password, confirmation, message):
    client = app.test_client()
    sign_in(client)
    assert_flash(client, post_change(client, {**FORM, 'new_password': password, 'confirm_password': confirmation}),
                 '/account', message)


def test_hash_busy_is_shown_on_account(account, monkeypatch):
    client = app.test_client()
    sign_in(client)

    def hash_busy(_password):
        raise identity.HashBusy()

    monkeypatch.setattr(identity, 'hash_password', hash_busy)
    assert_flash(client, post_change(client), '/account', 'Bitte später erneut versuchen.')


@pytest.mark.parametrize('headers,as_json', [
    ({'Accept': 'application/json'}, False), ({'X-Requested-With': 'XMLHttpRequest'}, False), ({}, True),
])
def test_json_password_change_preserves_error_contract_and_does_not_redirect(account, headers, as_json):
    client = app.test_client()
    sign_in(client)
    response = post_change(client, {**FORM, 'current_password': 'wrong'}, headers=headers, as_json=as_json)
    assert response.status_code == 403
    assert response.json == {'code': 'local_password_not_permitted', 'error': 'Kein lokaler Passwortwechsel möglich.'}
    response = post_change(client, {**FORM, 'confirm_password': 'mismatch'}, headers=headers, as_json=as_json)
    assert response.status_code == 400 and response.json['code'] == 'password_mismatch'
    assert post_change(client, headers=headers, as_json=as_json).status_code == 204
