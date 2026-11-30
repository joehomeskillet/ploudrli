"""Session and retired credentials cannot bypass the API v1 CSRF check."""

import os
import re
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from src.app import app, db
from src.models import User, APIToken, Recording, Webhook
from tests.clinic.clinic_support import hash_legacy_token


@pytest.fixture
def csrf_on():
    saved = app.config.get('WTF_CSRF_ENABLED', True)
    app.config['WTF_CSRF_ENABLED'] = True
    try:
        with app.app_context():
            yield
    finally:
        app.config['WTF_CSRF_ENABLED'] = saved


def _make_user():
    suffix = uuid.uuid4().hex[:8]
    user = User(username=f"csrfv1_{suffix}", email=f"csrfv1_{suffix}@local.test",
                password='placeholder-bcrypt-hash')
    db.session.add(user)
    db.session.commit()
    return user


def _make_token(user):
    plaintext = uuid.uuid4().hex
    db.session.add(APIToken(user_id=user.id, token_hash=hash_legacy_token(plaintext), name='test'))
    db.session.commit()
    return plaintext


def _session_client(user):
    from flask import g
    client = app.test_client()
    with client.session_transaction() as sess:
        sess['_user_id'] = user.get_id()
        sess['_fresh'] = True
    g.pop('_login_user', None)
    return client


def _csrf_token(client):
    page = client.get('/account')
    m = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)
    assert m, 'Could not find csrf_token in /account page'
    return m.group(1).decode()


def _recording(user):
    rec = Recording(user_id=user.id, title='original', status='COMPLETED')
    db.session.add(rec)
    db.session.commit()
    return rec


def _is_csrf_rejection(resp):
    return resp.status_code == 400 and b'csrf_reason' in resp.data


def _is_hard_delete_lock(resp):
    """The clinic guard refuses the locked hard delete before any CSRF check."""
    body = resp.get_json(silent=True) or {}
    return (resp.status_code == 403 and body.get('code') == 'clinic_feature_disabled'
            and body.get('feature') == 'clinical_user_hard_delete')


def test_session_patch_without_csrf_token_is_rejected(csrf_on):
    user = _make_user()
    rec = _recording(user)
    client = _session_client(user)
    resp = client.patch(f'/api/v1/recordings/{rec.id}', json={'title': 'changed'},
                        headers={'Origin': 'https://attacker.example'})
    assert _is_csrf_rejection(resp), (resp.status_code, resp.data)
    db.session.refresh(rec)
    assert rec.title == 'original'


def test_session_delete_without_csrf_token_is_refused(csrf_on):
    user = _make_user()
    rec = _recording(user)
    client = _session_client(user)
    resp = client.delete(f'/api/v1/recordings/{rec.id}')
    assert _is_hard_delete_lock(resp), (resp.status_code, resp.data)
    assert db.session.get(Recording, rec.id) is not None


def test_session_post_to_removed_webhooks_is_json_not_found(csrf_on):
    user = _make_user()
    client = _session_client(user)
    resp = client.post('/api/v1/webhooks', json={
        'name': 'x', 'url': 'https://example.invalid/hook', 'events': ['recording.created']})
    assert resp.status_code == 404, (resp.status_code, resp.data)
    assert b'csrf_reason' not in resp.data


def test_remember_cookie_without_csrf_token_is_refused(csrf_on):
    """A remember-me cookie alone deletes no audio: the hard delete is locked."""
    user = _make_user()
    client = app.test_client()
    client.set_cookie(app.config.get('REMEMBER_COOKIE_NAME', 'remember_token'), 'anything')
    rec = _recording(user)
    resp = client.post(f'/api/v1/recordings/{rec.id}/delete-audio')
    assert _is_hard_delete_lock(resp), (resp.status_code, resp.data)
    db.session.refresh(rec)
    assert rec.audio_deleted_at is None


def test_session_patch_with_csrf_token_succeeds(csrf_on):
    user = _make_user()
    rec = _recording(user)
    client = _session_client(user)
    token = _csrf_token(client)
    resp = client.patch(f'/api/v1/recordings/{rec.id}', json={'title': 'renamed'},
                        headers={'X-CSRFToken': token})
    assert resp.status_code == 200, (resp.status_code, resp.data)
    db.session.refresh(rec)
    assert rec.title == 'renamed'


def test_session_get_needs_no_csrf_token(csrf_on):
    user = _make_user()
    client = _session_client(user)
    assert client.get('/api/v1/stats').status_code == 200


@pytest.mark.parametrize('signed_in', [False, True])
@pytest.mark.parametrize('value', [None, 'invalid'])
def test_legacy_bearer_cannot_bypass_csrf(csrf_on, signed_in, value):
    user = _make_user()
    plaintext = _make_token(user)
    client = _session_client(user) if signed_in else app.test_client()
    rec = _recording(user)
    headers = {'Authorization': f'Bearer {plaintext}'}
    if value is not None:
        headers['X-CSRFToken'] = value
    response = client.patch(f'/api/v1/recordings/{rec.id}', json={'title': 'changed'}, headers=headers)
    if signed_in:
        assert _is_csrf_rejection(response), (response.status_code, response.data)
    else:
        # No session: the clinic guard asks for a sign-in before any CSRF check.
        assert response.status_code == 401, (response.status_code, response.data)
        assert response.get_json()['code'] == 'authentication_required'
    db.session.refresh(rec)
    assert rec.title == 'original'


def teardown_module(module):
    with app.app_context():
        for u in User.query.filter(User.username.like('csrfv1_%')).all():
            Webhook.query.filter_by(user_id=u.id).delete()
            Recording.query.filter_by(user_id=u.id).delete()
            APIToken.query.filter_by(user_id=u.id).delete()
            db.session.delete(u)
        db.session.commit()
