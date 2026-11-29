"""Submitted legacy token values cannot change or bypass CSRF enforcement."""

import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.clinic.clinic_support import csrf_header
from src.app import app, db, csrf
from src.models import User, APIToken
from tests.clinic.clinic_support import hash_legacy_token


def _make_user(prefix, **overrides):
    suffix = uuid.uuid4().hex[:8]
    user = User(
        username=f"{prefix[:11]}_{suffix}",
        email=f"{prefix}_{suffix}@local.test",
        password=overrides.pop('password', 'placeholder-bcrypt-hash'),
        **overrides,
    )
    db.session.add(user)
    db.session.commit()
    return user


def _make_token(user, value=None):
    plaintext = value or uuid.uuid4().hex
    api_token = APIToken(
        user_id=user.id,
        token_hash=hash_legacy_token(plaintext),
        name='test',
    )
    db.session.add(api_token)
    db.session.commit()
    return plaintext, api_token


def _login_session(client, user):
    """Plant a session cookie matching `user` and clear Flask-Login's
    per-app-context user cache."""
    from flask import g
    with client.session_transaction() as sess:
        sess.clear()
        sess['_user_id'] = str(user.id)
        sess['_fresh'] = True
    try:
        g.pop('_login_user', None)
    except RuntimeError:
        pass


def _exempt_views_snapshot():
    return set(csrf._exempt_views)


def test_query_string_fake_token_does_not_bypass_csrf():
    """Attack 2 from the advisory: an attacker's cross-origin GET sends
    ?token=any-value to silently disable CSRF for the endpoint. Must
    fail under the fix."""
    # Don't disable CSRF; we want to exercise the production path
    saved = app.config.get('WTF_CSRF_ENABLED', True)
    app.config['WTF_CSRF_ENABLED'] = True
    try:
        with app.app_context():
            user = _make_user('csrf_qstr')
            client = app.test_client()
            _login_session(client, user)

            # 1. The "disable CSRF" GET request the attacker would send.
            #    This used to mutate csrf._exempt_views permanently.
            before = _exempt_views_snapshot()
            client.get('/account?token=any-bogus-value')
            after = _exempt_views_snapshot()

            # The exempt set must be unchanged.
            assert before == after, (
                'csrf._exempt_views was mutated by a request with a bogus '
                'query-string token; the fix did not stick.'
            )

            # 2. A follow-up POST without CSRF token must STILL be rejected.
            resp = client.post(
                '/account',
                data={'summary_prompt': 'EXPLOIT_PROOF'},
                follow_redirects=False,
            )
            assert resp.status_code == 400, (
                f'Expected 400 (CSRF rejected), got {resp.status_code}'
            )

            db.session.delete(user)
            db.session.commit()
    finally:
        app.config['WTF_CSRF_ENABLED'] = saved


def test_header_with_fake_token_does_not_bypass_csrf():
    """Attack 1 variant: a bogus value in X-API-Token must not exempt."""
    saved = app.config.get('WTF_CSRF_ENABLED', True)
    app.config['WTF_CSRF_ENABLED'] = True
    try:
        with app.app_context():
            user = _make_user('csrf_hdr')
            client = app.test_client()
            _login_session(client, user)

            before = _exempt_views_snapshot()
            resp = client.post(
                '/account',
                data={'summary_prompt': 'EXPLOIT_PROOF'},
                headers={'X-API-Token': 'totally-bogus'},
                follow_redirects=False,
            )
            after = _exempt_views_snapshot()
            assert before == after, 'exempt set mutated by bogus header token'
            assert resp.status_code == 400

            db.session.delete(user)
            db.session.commit()
    finally:
        app.config['WTF_CSRF_ENABLED'] = saved


def test_valid_query_string_token_does_not_bypass_csrf_post():
    """The query-string token is fine for read-only data access (the
    historical use case) but must never be honoured as a CSRF-bypass
    signal because Simple Cross-Origin Requests can carry one without
    preflight. Even when the token is genuinely valid."""
    saved = app.config.get('WTF_CSRF_ENABLED', True)
    app.config['WTF_CSRF_ENABLED'] = True
    try:
        with app.app_context():
            user = _make_user('csrf_qvalid')
            plaintext, _ = _make_token(user)
            client = app.test_client()
            _login_session(client, user)

            resp = client.post(
                f'/account?token={plaintext}',
                data={'summary_prompt': 'EXPLOIT_PROOF'},
                follow_redirects=False,
            )
            assert resp.status_code == 400, (
                'A valid query-string token must NOT be honoured for '
                'CSRF bypass; that was the exact attack vector in '
                'GHSA-x4q4-3ww4-h329.'
            )

            for t in APIToken.query.filter_by(user_id=user.id).all():
                db.session.delete(t)
            db.session.delete(user)
            db.session.commit()
    finally:
        app.config['WTF_CSRF_ENABLED'] = saved


def test_change_password_refuses_sso_only_account():
    """The chained takeover finding: SSO-only users had no local
    password, so the change_password route used to skip the
    current-password check and silently set a new one. After the fix
    the endpoint must refuse outright and point users to the safe
    email-gated path instead."""
    saved = app.config.get('WTF_CSRF_ENABLED', True)
    app.config['WTF_CSRF_ENABLED'] = False  # focus on logic, not CSRF
    try:
        with app.app_context():
            user = _make_user('sso_only', password=None, sso_provider='Drift', sso_subject=f'subj-{uuid.uuid4().hex[:6]}')
            assert user.password is None
            client = app.test_client()
            _login_session(client, user)

            resp = client.post(
                '/change_password',
                headers=csrf_header(client),
                data={
                    'new_password': 'A_Strong_New_Password!1',
                    'confirm_password': 'A_Strong_New_Password!1',
                },
                follow_redirects=False,
            )
            # The route redirects on the refusal path (with a flash).
            assert resp.status_code == 302

            # The user must still have no password.
            db.session.refresh(user)
            assert user.password is None, (
                'change_password set a password on an SSO-only account; '
                'the chained-takeover finding from GHSA-x4q4-3ww4-h329 '
                'is not fixed.'
            )

            db.session.delete(user)
            db.session.commit()
    finally:
        app.config['WTF_CSRF_ENABLED'] = saved


def test_browser_session_post_with_valid_csrf_token_succeeds():
    """Backwards-compat positive: the regular web-UI flow (logged-in
    user POSTs with a CSRF token from the form) must still succeed
    after the CSRF refactor. The Attack 2 test already covers the
    NEGATIVE path (no token → 400); this pins the POSITIVE path."""
    saved = app.config.get('WTF_CSRF_ENABLED', True)
    app.config['WTF_CSRF_ENABLED'] = True
    try:
        with app.app_context():
            user = _make_user('csrf_browser_ok')
            client = app.test_client()
            _login_session(client, user)

            # Fetch the page to obtain a fresh CSRF token from the form.
            page = client.get('/account')
            import re
            m = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)
            assert m, 'Could not find csrf_token in /account page'
            csrf_token = m.group(1).decode()

            resp = client.post(
                '/account',
                data={'user_name': 'Renamed User', 'csrf_token': csrf_token},
                follow_redirects=False,
            )
            # 302 redirect on success (account form pattern)
            assert resp.status_code in (200, 302), (
                f'Browser POST with valid CSRF token regressed: {resp.status_code}'
            )

            db.session.refresh(user)
            assert user.name == 'Renamed User', (
                'Field did not persist; CSRF accepted but view did not run.'
            )

            db.session.delete(user)
            db.session.commit()
    finally:
        app.config['WTF_CSRF_ENABLED'] = saved


def test_change_password_happy_path_for_user_with_existing_password():
    """Backwards-compat positive: the change_password fix only refuses
    accounts where ``current_user.password`` is None. Regular users
    with an existing password must still be able to change theirs.
    The fix did not touch that flow, but the test pins it so we know
    if anyone breaks it later."""
    from flask_bcrypt import Bcrypt
    from src.clinic import identity
    bcrypt = Bcrypt(app)
    saved = app.config.get('WTF_CSRF_ENABLED', True)
    app.config['WTF_CSRF_ENABLED'] = False
    try:
        with app.app_context():
            current_password = 'Existing_Password!1'
            hashed = bcrypt.generate_password_hash(current_password).decode()
            user = _make_user('csrf_chpw_happy', password=hashed)
            client = app.test_client()
            db.session.add(identity.ClinicAccountPolicy(user_id=user.id, status='active', login_policy='local_only'))
            db.session.commit()
            _login_session(client, user)
            with client.session_transaction() as state:
                state.update(clinic_provider='local', clinic_security_version=0)

            new_password = 'A_New_Password!1'
            resp = client.post(
                '/change_password',
                headers=csrf_header(client),
                data={
                    'current_password': current_password,
                    'new_password': new_password,
                    'confirm_password': new_password,
                },
                follow_redirects=False,
            )
            assert resp.status_code == 302

            db.session.refresh(user)
            assert identity.verify_password(user.password, new_password)[0], (
                'change_password did not update the password on a happy-path '
                'user; the SSO refusal fix was over-broad.'
            )
            identity.ClinicAccountPolicy.query.filter_by(user_id=user.id).delete()
            db.session.delete(user)
            db.session.commit()
    finally:
        app.config['WTF_CSRF_ENABLED'] = saved


def teardown_module(module):
    with app.app_context():
        for u in User.query.filter(User.username.like('csrf_%')).all():
            for t in APIToken.query.filter_by(user_id=u.id).all():
                db.session.delete(t)
            db.session.delete(u)
        for u in User.query.filter(User.username.like('sso_only_%')).all():
            db.session.delete(u)
        db.session.commit()
