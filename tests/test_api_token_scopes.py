"""Retained API capabilities and endpoint rate limiting use browser sessions."""

import os

import pytest

from src.app import app, db
from src.models import User
from tests.clinic.clinic_support import login


@pytest.fixture
def browser_client():
    with app.app_context():
        user = User(username="capability-session", email="capability-session@local.test", password="x")
        db.session.add(user)
        db.session.commit()
        user_id = user.id
    try:
        yield login(user_id)
    finally:
        with app.app_context():
            db.session.delete(db.session.get(User, user_id))
            db.session.commit()


def test_session_capabilities_do_not_advertise_retired_tokens(browser_client):
    response = browser_client.get("/api/v1/capabilities")
    assert response.status_code == 200
    features = response.get_json()["features"]
    assert features["changes_feed"] is True
    assert {"token_scopes", "token_self_revoke", "sso_token_exchange"}.isdisjoint(features)


def test_openapi_uses_the_authenticated_session(browser_client):
    first = app.test_client().get("/api/v1/openapi.json")
    assert first.status_code == 401
    response = browser_client.get("/api/v1/openapi.json")
    assert response.status_code == 200
    spec = response.get_json()
    assert spec["components"]["securitySchemes"] == {
        "sessionCookie": {"type": "apiKey", "in": "cookie", "name": app.config["SESSION_COOKIE_NAME"]}
    }
    assert spec["security"] == [{"sessionCookie": []}]
    assert spec["paths"]["/recordings/changes"]["get"]["responses"]["401"]
    assert {"/tokens/current", "/tokens/exchange", "/sso/status"}.isdisjoint(spec["paths"])
    assert "x-required-scopes" not in response.get_data(as_text=True)


def test_the_search_limit_counts_each_request_once(browser_client, monkeypatch):
    from flask import Flask
    from flask_limiter import Limiter
    from flask_limiter.util import get_remote_address
    from src.api import api_v1

    live = Limiter(get_remote_address, app=Flask("limiter-host"), storage_uri="memory://", enabled=True)
    monkeypatch.setattr(api_v1, "limiter", live)
    limit = int(os.environ.get("API_SEARCH_RATE_LIMIT", "30 per minute").split()[0])
    for _ in range(limit):
        assert browser_client.get("/api/v1/search?q=synthetic").status_code == 200
    response = browser_client.get("/api/v1/search?q=synthetic")
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0
