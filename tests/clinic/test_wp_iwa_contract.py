"""Q-15: the Windows SSO (IWA/Negotiate) entry is retired; synthetic inputs only."""

import pytest
from flask import Flask
from flask_login import LoginManager

from src.clinic import entra, identity, iwa_identity as iwa
from src.clinic.routes_identity_providers import IdentityProvidersApi

BASE = "/api/clinic/v1/identity/providers"
SID = "S-1-5-21-111-222-333-1001"
IDENTITY_HINTS = {"Authorization": "Negotiate c3ludGhldGlj", "X-Remote-User": SID, "X-Iwa-Sid": SID,
                  "X-Forwarded-User": "synthetic_iwa_1"}


def never_claim(*_args):
    pytest.fail("Retired IWA must not call a replay store")


@pytest.mark.parametrize("profile", [
    {"enabled": True}, {"enabled": 1}, {"enabled": "true"},
])
def test_enabled_iwa_profile_is_refused(profile):
    with pytest.raises(ValueError, match="retired"):
        iwa.IwaConfig(**profile)
    assert iwa.IwaConfig().enabled is False


@pytest.mark.parametrize("environ", [
    {},
    {"clinic.iwa.assertion": object(), "REMOTE_USER": SID},
    {f"HTTP_{name.upper().replace('-', '_')}": value for name, value in IDENTITY_HINTS.items()},
])
def test_resolve_identity_always_denies_without_side_effects(environ):
    with pytest.raises(identity.AuthenticationFailed, match="^authentication_failed$"):
        iwa.resolve_identity(iwa.IwaConfig(), environ, claim_once=never_claim)


def test_sign_in_lists_iwa_unavailable_and_negotiate_never_signs_in(clinic_on):
    def disabled_exchange(_pending, _code):
        raise entra.EntraDisabled()

    flask_app = Flask(__name__)
    flask_app.secret_key = "synthetic-iwa-contract"
    LoginManager(flask_app)
    # Same wiring as register_clinic_identity in src/app.py: default (disabled) providers only.
    flask_app.register_blueprint(IdentityProvidersApi(entra.EntraConfig(), disabled_exchange).blueprint)
    client = flask_app.test_client()
    discovery = client.get(BASE)
    assert discovery.status_code == 200, (discovery.status_code, discovery.headers)
    providers = discovery.json["providers"]
    assert {"provider": "iwa", "enabled": False} in providers
    assert {"provider": "entra", "enabled": False} in providers  # prepared, disabled until activation
    response = client.post(BASE + "/iwa/login", headers=IDENTITY_HINTS,
                           environ_overrides={"REMOTE_USER": SID})
    assert (response.status_code, response.json["code"]) == (422, "CAPABILITY_UNAVAILABLE")
    assert "WWW-Authenticate" not in response.headers
    with client.session_transaction() as sess:
        assert "_user_id" not in sess
