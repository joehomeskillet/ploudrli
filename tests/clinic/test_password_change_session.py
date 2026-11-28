"""Password changes and stale browser sessions at the authentication boundary."""

from urllib.parse import urlsplit

import pytest

from src.app import app, bcrypt, db
from src.clinic import identity
from src.models import LoginFailure, User
from src.services import login_lock
from test_wp_identity_login_wire import NEW_PASSWORD, PASSWORD, login, token, user


@pytest.fixture(autouse=True)
def clinic_mode(monkeypatch, clean_login_failures):
    monkeypatch.setenv('CLINIC_MODE', '1')
    monkeypatch.setitem(app.config, 'WTF_CSRF_ENABLED', True)


@pytest.fixture
def legacy_client(monkeypatch):
    with app.app_context():
        password_hash = bcrypt.generate_password_hash(PASSWORD).decode('utf-8')
    user(password_hash=password_hash)
    client = app.test_client()
    with monkeypatch.context() as upstream:
        upstream.setenv('CLINIC_MODE', '0')
        response = client.post('/login', data={
            'email': 'local_only@example.invalid', 'password': PASSWORD,
            'remember': '1', 'csrf_token': token(client),
        })
        assert response.status_code == 302
    assert client.get_cookie('remember_token') is not None
    return client


def change_password(client, *, csrf_token, current=PASSWORD, new=NEW_PASSWORD, headers=None):
    return client.post('/change_password', headers=headers, data={
        'csrf_token': csrf_token, 'current_password': current,
        'new_password': new, 'confirm_password': new,
    })


def test_remember_cookie_requires_new_login_before_password_change(legacy_client):
    client = app.test_client()
    csrf_token = token(client)
    client.set_cookie('remember_token', legacy_client.get_cookie('remember_token').value)

    response = change_password(client, csrf_token=csrf_token)

    assert response.status_code == 302, response.get_json()
    assert urlsplit(response.location).path == '/login'
    assert client.get_cookie('remember_token') is None
    with client.session_transaction() as state:
        assert '_user_id' not in state
    assert 'Bitte melde dich erneut an.' in client.get(response.location).get_data(as_text=True)
    assert login(client).status_code == 302
    response = change_password(client, csrf_token=token(client))
    assert response.location == '/account'
    page = client.get(response.location)
    assert page.status_code == 200
    assert 'Das Passwort wurde geändert.' in page.get_data(as_text=True)


def test_old_remember_cookie_cannot_sign_in_after_password_change(legacy_client, monkeypatch):
    current, old_browser = app.test_client(), app.test_client()
    old_browser.set_cookie('remember_token', legacy_client.get_cookie('remember_token').value)
    assert login(current).status_code == 302
    assert change_password(current, csrf_token=token(current)).location == '/account'
    assert current.get('/account').status_code == 200
    with monkeypatch.context() as upstream:
        upstream.setenv('CLINIC_MODE', '0')
        assert old_browser.get('/api/csrf-token').status_code == 200
        assert old_browser.get('/account', headers={'Accept': 'text/html'}).status_code == 302
    response = old_browser.get('/api/recordings')
    assert response.status_code == 401
    assert response.json['code'] == 'authentication_required'
    assert old_browser.get_cookie('remember_token') is None


def test_disabling_an_account_ends_its_browser_session():
    uid = user(password_hash=identity.hash_password(PASSWORD))
    client = app.test_client()
    assert login(client).status_code == 302
    with app.app_context():
        identity.set_status(uid, 'disabled')

    response = client.get('/account')
    assert response.location == '/login'
    assert 'Bitte melde dich erneut an.' in client.get(response.location).get_data(as_text=True)
    with client.session_transaction() as state:
        assert '_user_id' not in state


@pytest.mark.parametrize('method,path,headers,status', [
    ('GET', '/account', {'Accept': 'text/html'}, 302),
    ('GET', '/api/recordings', {}, 403),
    ('GET', '/recordings', {'Accept': 'text/html'}, 403),
    ('GET', '/account', {'Accept': 'application/json'}, 403),
    ('GET', '/account', {'X-Requested-With': 'XMLHttpRequest'}, 403),
    ('GET', '/account', {'Accept': '*/*'}, 403),
    ('POST', '/change_password', {'Accept': 'text/html'}, 403),
])
def test_only_explicit_password_change_flag_blocks_valid_session(method, path, headers, status):
    uid = user(password_hash=identity.hash_password(PASSWORD))
    client = app.test_client()
    assert login(client).status_code == 302
    assert client.get(path if method == 'GET' else '/account', headers=headers).status_code == 200
    with app.app_context():
        db.session.get(identity.ClinicAccountPolicy, uid).must_change_password = True
        db.session.commit()

    response = client.open(path, method=method, headers=headers)
    assert response.status_code == status
    if status == 302:
        assert response.location == '/login'
        assert 'Bitte melde dich erneut an.' in client.get(response.location).get_data(as_text=True)
    elif path in ('/api/recordings', '/recordings') or headers.get('Accept') == 'application/json' or 'X-Requested-With' in headers:
        assert response.json['code'] == 'password_change_required'
    else:
        assert not response.is_json
        assert response.location is None
    with client.session_transaction() as state:
        assert '_user_id' not in state


@pytest.mark.parametrize('field,value', [
    ('clinic_provider', None), ('clinic_security_version', None),
    ('clinic_provider', 'unknown'), ('clinic_security_version', -1),
])
@pytest.mark.parametrize('headers', [{'Accept': 'text/html'}, {'Accept': 'application/json'},
                                     {'X-Requested-With': 'XMLHttpRequest'}])
def test_invalid_session_is_cleared(field, value, headers):
    user(password_hash=identity.hash_password(PASSWORD))
    client = app.test_client()
    assert login(client).status_code == 302
    csrf_token = token(client)
    with client.session_transaction() as state:
        if value is None:
            del state[field]
        else:
            state[field] = value
        state['account_local_view'] = 'stale'
    response = change_password(client, csrf_token=csrf_token, headers=headers)
    if headers == {'Accept': 'text/html'}:
        assert response.status_code == 302
        assert urlsplit(response.location).path == '/login'
        assert 'Bitte melde dich erneut an.' in client.get(response.location).get_data(as_text=True)
    else:
        assert response.status_code == 401
        assert response.json['code'] == 'authentication_required'
    with client.session_transaction() as state:
        assert '_user_id' not in state
        assert 'account_local_view' not in state


@pytest.mark.parametrize('headers', [{'Accept': 'text/html'}, {'Accept': 'application/json'},
                                     {'X-Requested-With': 'XMLHttpRequest'}])
@pytest.mark.parametrize('outcome,message,code,status', [
    ('wrong', 'Das aktuelle Passwort ist nicht richtig.', 'local_password_not_permitted', 403),
    ('locked', 'Zu viele Versuche. Bitte später erneut versuchen.', 'local_password_not_permitted', 403),
    ('no_local', 'Dieses Konto meldet sich nicht mit Passwort an.', 'local_password_not_permitted', 403),
    ('policy', 'Das Passwort muss 15–128 Zeichen lang sein und darf nicht auf der Sperrliste stehen.', 'too_short', 400),
    ('busy', 'Bitte später erneut versuchen.', 'hash_busy', 503),
])
def test_password_change_failures(monkeypatch, headers, outcome, message, code, status):
    uid = user(password_hash=identity.hash_password(PASSWORD))
    monkeypatch.setattr(login_lock, 'lock_settings', lambda: (1, 15))
    client = app.test_client()
    assert login(client).status_code == 302
    if outcome == 'locked':
        with app.test_request_context(environ_base={'REMOTE_ADDR': '127.0.0.1'}):
            identity.record_account_failure(uid)
    if outcome == 'no_local':
        with app.app_context():
            db.session.get(User, uid).password = None
            db.session.commit()
    if outcome == 'busy':
        def busy(_password):
            raise identity.HashBusy()
        monkeypatch.setattr(identity, 'hash_password', busy)

    response = change_password(client, csrf_token=token(client), headers=headers,
                               current='wrong password' if outcome == 'wrong' else PASSWORD,
                               new='too short' if outcome == 'policy' else NEW_PASSWORD)

    if headers == {'Accept': 'text/html'}:
        assert response.status_code == 302
        assert response.location == '/account'
        page = client.get(response.location)
        assert page.status_code == 200
        assert message in page.get_data(as_text=True)
    else:
        assert response.status_code == status
        assert response.json['code'] == code
        if status == 403:
            assert response.json['error'] == 'Kein lokaler Passwortwechsel möglich.'


@pytest.fixture
def clean_login_failures():
    def clear():
        with app.app_context():
            LoginFailure.query.delete()
            db.session.commit()

    clear()
    yield
    clear()
