"""Helpers shared by the clinic tests."""

import json

from src.app import app, db
from src.clinic.config import clinic_mode_enabled
from src.clinic.identity import ClinicAccountPolicy
from src.models import SystemSetting, User

SECRET_MARKER = 'CONFIDENTIAL-FINDING-'


def browser_session(user_id):
    """Seed the authenticated session for a synthetic user in a route test.

    The user id is enough for the stock session. When the loaded app also
    checks clinic session claims, add those claims for the same user.
    """
    with app.app_context():
        state = {'_user_id': db.session.get(User, user_id).get_id()}
        if clinic_mode_enabled() and _clinic_session_claims_required():
            policy = db.session.get(ClinicAccountPolicy, user_id)
            if policy is None:
                policy = ClinicAccountPolicy(user_id=user_id, status='active', login_policy='local_only')
                db.session.add(policy)
                db.session.commit()
            state.update(clinic_provider='local', clinic_security_version=policy.security_version)
    return state


def _clinic_session_claims_required():
    import src.clinic.guard as guard
    return getattr(guard, 'enforce_clinic_session', None) is not None


def login(user_id):
    """A test client with a browser session of the user."""
    client = app.test_client()
    with client.session_transaction() as sess:
        sess.update(browser_session(user_id))
    return client


def set_setting(key, value, setting_type='boolean'):
    with app.app_context():
        SystemSetting.set_setting(key, value, None, setting_type)


def dump(response):
    return json.dumps(response.get_json(silent=True)) + response.get_data(as_text=True)
