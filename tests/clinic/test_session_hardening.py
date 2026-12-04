"""Regression tests for the clinic's browser session policy."""

from flask import Flask, request

from src.utils.proxy import TrustedProxyMiddleware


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
