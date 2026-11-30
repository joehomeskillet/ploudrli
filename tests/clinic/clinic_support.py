"""Helpers shared by the clinic tests."""

import hashlib
import json
from time import time

from flask import g, has_app_context
from src.app import app
from src.models import SystemSetting

SECRET_MARKER = 'CONFIDENTIAL-FINDING-'

# Exercise desktop components at narrow widths without changing CSS media queries.
# The separate recorder-only tests use the real device policy.
ALLOW_NARROW_DESKTOP_COMPONENTS = """
const originalMatchMedia = window.matchMedia.bind(window);
window.matchMedia = query => originalMatchMedia(
    query === '(max-width: 767px)' ? '(width: 0px)' : query
);
"""


def hash_legacy_token(token):
    """Hash a synthetic credential for a historical token row."""
    return hashlib.sha256(token.encode()).hexdigest()


def csrf_header(client):
    """Get a real CSRF token for this client's browser session."""
    if has_app_context():
        g.pop('csrf_token', None)
    return {'X-CSRFToken': client.get('/api/csrf-token').json['csrf_token']}


def browser_session(user_id):
    """Seed the authenticated session for a synthetic user in a route test."""
    return {'_user_id': str(user_id)}


def login(user_id):
    """A test client with a browser session of the user."""
    client = app.test_client()
    with client.session_transaction() as sess:
        sess.update(browser_session(user_id))
    if has_app_context():
        g.pop('_login_user', None)
    return client


def local_session(user, policy):
    """Test client with a fresh local clinic session matching a synthetic account."""
    from src.app import db

    db.session.add(policy)
    db.session.commit()
    client = login(user.get_id())
    with client.session_transaction() as sess:
        sess.update(clinic_provider='local', clinic_security_version=policy.security_version, clinic_reauth_at=time())
    with app.app_context():
        client.environ_base['HTTP_X_CSRFTOKEN'] = csrf_header(client)['X-CSRFToken']
    return client


def join_author_pool(user_id):
    """Put a synthetic user into a new author pool; web uploads need one (clinic intake).

    Call inside an app context. Returns the pool id.
    """
    from uuid import uuid4

    from src.app import db
    from src.clinic.pools import ClinicAuthorPool, ClinicAuthorPoolMember

    pool = ClinicAuthorPool(name=f'test pool {uuid4().hex[:12]}', created_by=user_id)
    db.session.add(pool)
    db.session.flush()
    db.session.add(ClinicAuthorPoolMember(pool_id=pool.id, user_id=user_id, created_by=user_id))
    db.session.commit()
    return pool.id


def not_dictation_anchor():
    """Filter clause for Recording queries: skip the anchor rows the clinic intake adds.

    Each web upload also creates its dictation's anchor recording. Upload tests look at
    the upload's own row, and their cleanup must leave anchors alone: a deleted anchor id
    is reused by SQLite and then collides with ``clinic_dictation.recording_id``.
    """
    from src.app import db
    from src.clinic.models import ClinicDictation
    from src.models import Recording

    return Recording.id.notin_(db.session.query(ClinicDictation.recording_id))


def drop_clinic_intake(user_ids):
    """Teardown for upload tests: the users' dictation anchors and all clinic rows go.

    Same isolation as ``clinic_isolation`` in tests/clinic/conftest.py. Without it an
    anchor of a deleted user shows up for the next user SQLite gives the same id, and a
    dictation row keeps pointing at a recording id that SQLite hands out again.
    """
    from src.app import db
    from src.clinic.models import ClinicDictation
    from src.models import Recording
    from tests.clinic.conftest import _purge_clinic_rows

    db.session.rollback()
    anchors = [rid for (rid,) in db.session.query(ClinicDictation.recording_id)
               .filter(ClinicDictation.author_user_id.in_(list(user_ids)))]
    _purge_clinic_rows()
    if anchors:
        Recording.query.filter(Recording.id.in_(anchors)).delete(synchronize_session=False)
        db.session.commit()


def set_setting(key, value, setting_type='boolean'):
    with app.app_context():
        SystemSetting.set_setting(key, value, None, setting_type)


def dump(response):
    return json.dumps(response.get_json(silent=True)) + response.get_data(as_text=True)
