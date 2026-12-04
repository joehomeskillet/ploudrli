"""Regression tests for the clinic's browser session policy."""

from flask import Flask, request

from src.app import app
from src.clinic import identity
from src.utils.proxy import TrustedProxyMiddleware
from test_wp_identity_login_wire import NEW_PASSWORD, PASSWORD, token, user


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
