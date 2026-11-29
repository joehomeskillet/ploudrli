"""Former SSO bearer credentials cannot sign in to the Ploudrli API."""

import time

from joserfc import jwt
from joserfc.jwk import RSAKey

from src.app import app, db
from src.models import User


def test_previously_accepted_sso_access_token_no_longer_authenticates(monkeypatch):
    issuer = "https://issuer.example.invalid"
    client_id = "legacy-client"
    monkeypatch.setenv("ENABLE_SSO", "true")
    monkeypatch.setenv("SSO_DISCOVERY_URL", issuer + "/.well-known/openid-configuration")
    monkeypatch.setenv("SSO_API_TOKENS_ENABLED", "true")
    monkeypatch.setenv("SSO_API_ALLOWED_CLIENTS", client_id)
    key = RSAKey.generate_key(2048, parameters={"kid": "synthetic"}, private=True)
    now = int(time.time())
    bearer = jwt.encode({"alg": "RS256", "kid": "synthetic", "typ": "JWT"}, {
        "iss": issuer, "sub": "legacy-subject", "aud": client_id, "iat": now, "exp": now + 300,
    }, key, algorithms=["RS256"])
    with app.app_context():
        user = User(username="legacy-sso", email="legacy-sso@local.test", password="x",
                    sso_provider="SSO", sso_subject="legacy-subject")
        db.session.add(user)
        db.session.commit()
        user_id = user.id
    try:
        response = app.test_client().get("/api/v1/users/me", headers={"Authorization": f"Bearer {bearer}"})
        assert response.status_code == 401
        assert response.get_json()["code"] == "authentication_required"
        assert "WWW-Authenticate" not in response.headers
    finally:
        with app.app_context():
            db.session.delete(db.session.get(User, user_id))
            db.session.commit()
