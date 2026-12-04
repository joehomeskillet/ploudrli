"""Regression tests for the clinic's browser session policy."""

from threading import Event, Thread
from time import sleep, time
from types import SimpleNamespace

import pytest
from flask import Flask, request

from src.api import auth
from src.app import app, db
from src.clinic import browser_session, identity
from src.services import session_policy
from src.utils.proxy import TrustedProxyMiddleware
from test_wp_identity_login_wire import NEW_PASSWORD, PASSWORD, login, token, user


def test_forwarded_for_requires_a_trusted_peer(monkeypatch):
    probe = Flask(__name__)
    probe.add_url_rule('/', view_func=lambda: request.remote_addr)
    probe.wsgi_app = TrustedProxyMiddleware(probe.wsgi_app)
    monkeypatch.setenv('TRUSTED_PROXY_HOPS', '1')
    monkeypatch.delenv('TRUSTED_PROXIES', raising=False)
    client = probe.test_client()
    peer, forwarded = '192.0.2.10', '198.51.100.10'
    request_args = dict(headers={'X-Forwarded-For': forwarded}, environ_overrides={'REMOTE_ADDR': peer})

    assert client.get('/', **request_args).text == peer
    monkeypatch.setenv('TRUSTED_PROXIES', peer)
    assert client.get('/', **request_args).text == forwarded


def test_activation_and_recovery_responses_are_not_stored(monkeypatch):
    monkeypatch.setitem(app.config, 'WTF_CSRF_ENABLED', True)
    uid = user(status='pending_activation')
    with app.app_context():
        activation = identity.issue_recovery(uid, issued_by=uid, expected_version=1)
    client = app.test_client()
    path = '/login?activate=1'
    page = client.get(path)
    assert page.status_code == 200 and page.headers['Cache-Control'] == 'no-store'
    activated = client.post(path, data={
        'purpose': 'activate_local', 'code': activation.code, 'csrf_token': token(client),
        'new_password': PASSWORD, 'confirmation': PASSWORD,
    })
    assert activated.status_code == 303 and activated.headers['Cache-Control'] == 'no-store'

    with app.app_context():
        reset = identity.issue_recovery(uid, issued_by=uid, expected_version=3)
    response = client.post('/login', json={
        'purpose': 'reset_local', 'code': reset.code,
        'new_password': NEW_PASSWORD, 'confirmation': NEW_PASSWORD,
    }, headers={'X-CSRFToken': token(client)})
    assert response.status_code == 204 and response.headers['Cache-Control'] == 'no-store'


@pytest.fixture
def signed_in(monkeypatch):
    monkeypatch.setitem(app.config, 'WTF_CSRF_ENABLED', True)
    monkeypatch.delenv('SESSION_IDLE_TIMEOUT_MINUTES', raising=False)
    clock = SimpleNamespace(now=int(time()))
    monkeypatch.setattr(session_policy, 'time', SimpleNamespace(time=lambda: clock.now))
    monkeypatch.setattr(auth, 'time', lambda: clock.now)
    uid = user(password_hash=identity.hash_password(PASSWORD))
    client = app.test_client()
    assert login(client).status_code == 302
    return client, clock, uid


@pytest.fixture
def durable_renewal(monkeypatch):
    """Renewals wait for another SQLite writer instead of being dropped.

    These tests move the clock by minutes between two requests, so one renewal
    dropped because a background thread of this process (for example the audit
    writer) held the database would end the session. In the app the next request
    follows soon enough; test_sqlite_busy_idle_renewal covers that drop.
    """
    write = browser_session._write_transaction
    monkeypatch.setattr(browser_session, '_write_transaction', lambda activity_only: write(False))


def test_clock_jumping_renewal_waits_for_another_writer(signed_in, durable_renewal):
    client, clock, _ = signed_in
    headers = {'X-CSRFToken': token(client)}
    locked = Event()

    def hold_writer_lock(engine):
        with engine.connect() as writer:
            writer.exec_driver_sql('BEGIN IMMEDIATE')
            locked.set()
            sleep(0.3)
            writer.rollback()

    with app.app_context():
        if db.engine.dialect.name != 'sqlite':
            pytest.skip('Requires SQLite database-wide writer locking')
        other = Thread(target=hold_writer_lock, args=(db.engine,))
    other.start()
    assert locked.wait(5)
    clock.now += 10 * 60
    response = client.post('/api/user/media-activity', headers=headers)
    other.join()
    assert response.status_code == 204
    with client.session_transaction() as state:
        assert state[session_policy.LAST_ACTIVITY_KEY] == clock.now


@pytest.mark.usefixtures('durable_renewal')
def test_recording_activity_renews_only_a_valid_session(signed_in):
    client, clock, _ = signed_in
    headers = {'X-CSRFToken': token(client)}
    with app.app_context():
        assert session_policy.idle_timeout_minutes() == 15

    clock.now += 14 * 60
    activity = '/api/user/media-activity'
    response = client.post(activity, headers=headers)
    assert response.status_code == 204 and response.mimetype == 'application/json'
    clock.now += 14 * 60
    assert client.get('/api/notifications/count').status_code == 200
    clock.now += 60
    assert client.post(activity, headers=headers).status_code == 401


def test_worklist_badge_poll_does_not_extend_the_session(signed_in):
    client, clock, _ = signed_in
    badge_url = '/api/clinic/v1/worklist/open-count'
    clock.now += 14 * 60
    response = client.get(badge_url)
    assert (response.status_code, response.json) == (200, {'count': 0})
    clock.now += 60
    assert client.get(badge_url).status_code == 401


def test_sqlite_busy_idle_renewal_preserves_request_and_retries(signed_in):
    client, clock, _ = signed_in
    original_activity = clock.now
    path = '/api/v1/capabilities'
    with app.app_context():
        if db.engine.dialect.name != 'sqlite':
            pytest.skip('Requires SQLite database-wide writer locking')
        with db.engine.connect() as writer:
            writer.exec_driver_sql('BEGIN IMMEDIATE')
            clock.now += session_policy.RENEW_AFTER_SECONDS
            assert client.get(path).status_code == 200

    with client.session_transaction() as state:
        assert state[session_policy.LAST_ACTIVITY_KEY] == original_activity
    assert client.get(path).status_code == 200
    with client.session_transaction() as state:
        assert state[session_policy.LAST_ACTIVITY_KEY] == clock.now


@pytest.mark.usefixtures('durable_renewal')
def test_absolute_session_limit_applies_during_activity(signed_in):
    client, clock, _ = signed_in
    headers = {'X-CSRFToken': token(client)}
    for _ in range(47):
        clock.now += 10 * 60
        assert client.post('/api/user/media-activity', headers=headers).status_code == 204
    clock.now += 10 * 60
    assert client.post('/api/user/media-activity', headers=headers).status_code == 401


def test_issuing_recovery_requires_recent_sign_in(signed_in):
    client, clock, _ = signed_in
    headers = {'X-CSRFToken': token(client)}
    with app.app_context():
        target = identity.create_local_user('recovery_target', 'recovery-target@example.invalid')
        uid = target.id
        code = identity.issue_recovery(uid, issued_by=uid, expected_version=1)
        identity.complete_recovery(code.code, NEW_PASSWORD, purpose='activate_local')
        version = db.session.get(identity.ClinicAccountPolicy, uid).version
    payload = {'issue_recovery': True, 'expected_version': version}
    path = f'/admin/users/{uid}'
    clock.now += 301
    response = client.put(path, json=payload, headers=headers)
    assert response.status_code == 403 and response.json['code'] == 'recent_auth_required'
    fresh = app.test_client()
    assert login(fresh).status_code == 302
    assert fresh.put(path, json=payload, headers={'X-CSRFToken': token(fresh)}).status_code == 201


def test_logout_revokes_only_its_browser_session(signed_in):
    client, _, _ = signed_in
    other_sign_in = app.test_client()
    assert login(other_sign_in).status_code == 302
    cookie_name = app.config['SESSION_COOKIE_NAME']
    cookie = client.get_cookie(cookie_name)
    reference = app.session_interface.get_signing_serializer(app).loads(cookie.value)
    assert set(reference) == {'sid'}

    assert client.post('/logout', data={'csrf_token': token(client)}).status_code == 302
    revoked = app.test_client()
    revoked.set_cookie(cookie_name, cookie.value)
    assert revoked.get('/api/recordings').status_code == 401
    assert other_sign_in.get('/api/recordings').status_code == 200
