#!/usr/bin/env python3
"""
Coverage tests for src/api/admin.py.

Admin-only actions: user management, system settings, vector-store/re-embed,
auto-deletion. Authorization correctness is the primary focus — every admin
endpoint must reject a non-admin caller with 403.

Pattern follows tests/test_admin_hotwords_and_bugfixes.py and the authz suites:
isolated DB via repo-root conftest, login by session injection, external
effects (LLM/embeddings/storage) mocked at the admin.py import
site. Hermetic and offline.

Run:
  docker run --rm -v $PWD:/app:ro -e UPLOAD_FOLDER=/tmp/up \
    -e ASR_BASE_URL=http://x:9999 speakr-test:cov \
    sh -c "cd /app && python -m pytest tests/test_cov_admin.py -q"
"""

import uuid
from datetime import datetime
from time import time
from unittest.mock import patch, MagicMock

import pytest

from src.app import app, db
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.pools import ClinicStaffPool
from src.models import (
    User, SystemSetting, Recording,
    Group, GroupMembership, TranscriptChunk,
)

app.config['WTF_CSRF_ENABLED'] = False
app.config['TESTING'] = True


# --- helpers ---------------------------------------------------------------

def _mk_user(is_admin=False):
    """Create a uniquely-named user. Returns the persisted User."""
    suffix = uuid.uuid4().hex[:8]
    u = User(
        username=f"u_{suffix}",
        email=f"{suffix}@local.test",
        password="x",  # not used; login is via session injection
        is_admin=is_admin,
    )
    db.session.add(u)
    db.session.commit()
    return u


def _login(client, user):
    with client.session_transaction() as s:
        s['_user_id'] = str(user.id)
        s['_fresh'] = True
        policy = db.session.get(ClinicAccountPolicy, user.id)
        if policy is not None:
            s.update(clinic_provider='local', clinic_security_version=policy.security_version,
                     clinic_reauth_at=time())


def _add_policy(user, *, identity_admin=False):
    policy = ClinicAccountPolicy(user_id=user.id, status='active', is_identity_admin=identity_admin)
    db.session.add(policy)
    db.session.commit()
    return policy


@pytest.fixture
def identity_admin_client(admin_user):
    policy = _add_policy(admin_user, identity_admin=True)
    client = app.test_client()
    _login(client, admin_user)
    client.environ_base['HTTP_X_CSRFTOKEN'] = client.get('/api/csrf-token').json['csrf_token']
    yield client
    _delete_all_policy(policy.user_id)


@pytest.fixture
def managed_user(normal_user):
    policy = _add_policy(normal_user)
    yield normal_user
    _delete_all_policy(policy.user_id)


def _delete_all_policy(user_id):
    ClinicAccountPolicy.query.filter_by(user_id=user_id).delete()
    db.session.commit()


@pytest.fixture
def ctx():
    with app.app_context():
        yield


@pytest.fixture
def admin_user(ctx):
    u = _mk_user(is_admin=True)
    yield u
    db.session.delete(u)
    db.session.commit()


@pytest.fixture
def normal_user(ctx):
    u = _mk_user(is_admin=False)
    yield u
    db.session.delete(u)
    db.session.commit()


@pytest.fixture
def admin_client(admin_user):
    c = app.test_client()
    _login(c, admin_user)
    return c


@pytest.fixture
def normal_client(normal_user):
    c = app.test_client()
    _login(c, normal_user)
    return c


# ---------------------------------------------------------------------------
# AUTHORIZATION: non-admin must be rejected from every admin endpoint.
# ---------------------------------------------------------------------------

# (method, path, json-body-or-None). Representative across the blueprint.
_ADMIN_ENDPOINTS = [
    ('GET', '/admin/users', None),
    ('POST', '/admin/users', {'username': 'x', 'email': 'x@x.x', 'password': 'p'}),
    ('PUT', '/admin/users/1', {'is_admin': True}),
    ('DELETE', '/admin/users/1', None),
    ('POST', '/admin/users/1/toggle-admin', None),
    ('GET', '/admin/stats', None),
    ('GET', '/admin/settings', None),
    ('POST', '/admin/settings', {'key': 'k', 'value': 'v'}),
    ('GET', '/admin/token-stats', None),
    ('GET', '/admin/token-stats/daily', None),
    ('GET', '/admin/token-stats/monthly', None),
    ('GET', '/admin/token-stats/users', None),
    ('GET', '/admin/transcription-stats', None),
    ('GET', '/admin/transcription-stats/daily', None),
    ('GET', '/admin/transcription-stats/monthly', None),
    ('GET', '/admin/transcription-stats/users', None),
    ('POST', '/admin/auto-deletion/run', None),
    ('GET', '/admin/auto-deletion/stats', None),
    ('POST', '/api/admin/migrate_recordings', None),
    ('GET', '/admin/transcription/discover-models', None),
    ('GET', '/admin/transcription/visible-models', None),
    ('POST', '/admin/transcription/visible-models', {'options': []}),
    ('POST', '/admin/inquire/process-recordings', None),
    ('GET', '/admin/inquire/status', None),
]


@pytest.mark.parametrize("method,path,body", _ADMIN_ENDPOINTS)
def test_non_admin_forbidden(normal_client, method, path, body):
    """A logged-in NON-admin gets 403 from every admin endpoint."""
    headers = {}
    if method in ('POST', 'PUT') and path.startswith('/admin/users'):
        headers['X-CSRFToken'] = normal_client.get('/api/csrf-token').json['csrf_token']
    resp = normal_client.open(path, method=method, json=body, headers=headers)
    assert resp.status_code == 403, (
        f"{method} {path} expected 403 for non-admin, got {resp.status_code}"
    )


@pytest.mark.parametrize("method,path,body", _ADMIN_ENDPOINTS)
def test_anonymous_redirected_or_unauthorized(method, path, body):
    """An anonymous caller is bounced by @login_required (302 redirect or 401)."""
    c = app.test_client()
    resp = c.open(path, method=method, json=body)
    assert resp.status_code in (301, 302, 401), (
        f"{method} {path} expected auth bounce, got {resp.status_code}"
    )


def test_admin_html_page_non_admin_is_refused(normal_client):
    resp = normal_client.get('/admin', headers={'Accept': 'text/html'})
    assert resp.status_code == 403
    assert resp.cache_control.no_store


def test_admin_html_page_admin_ok(admin_client):
    resp = admin_client.get('/admin')
    assert resp.status_code == 200


# ---------------------------------------------------------------------------
# SYSTEM SETTINGS
# ---------------------------------------------------------------------------

def test_settings_get_returns_list(admin_client):
    resp = admin_client.get('/admin/settings')
    assert resp.status_code == 200
    assert isinstance(resp.get_json(), list)


def test_settings_post_persists_value(admin_client):
    key = f"cov_setting_{uuid.uuid4().hex[:8]}"
    try:
        resp = admin_client.post('/admin/settings',
                                 json={'key': key, 'value': 'hello',
                                       'setting_type': 'string'})
        assert resp.status_code == 200, resp.data
        body = resp.get_json()
        assert body['key'] == key and body['value'] == 'hello'
        # Assert the DB actually changed.
        assert SystemSetting.get_setting(key) == 'hello'

        # Update the same key to a new value and confirm it changed.
        resp2 = admin_client.post('/admin/settings',
                                  json={'key': key, 'value': 'world',
                                        'setting_type': 'string'})
        assert resp2.status_code == 200
        assert SystemSetting.get_setting(key) == 'world'
    finally:
        s = SystemSetting.query.filter_by(key=key).first()
        if s:
            db.session.delete(s)
            db.session.commit()


def test_settings_post_missing_key_400(admin_client):
    resp = admin_client.post('/admin/settings', json={'value': 'v'})
    assert resp.status_code == 400


def test_settings_post_invalid_type_400(admin_client):
    resp = admin_client.post('/admin/settings',
                             json={'key': 'k', 'value': 'v',
                                   'setting_type': 'bogus'})
    assert resp.status_code == 400


def test_settings_post_bad_integer_400(admin_client):
    resp = admin_client.post('/admin/settings',
                             json={'key': 'k', 'value': 'notint',
                                   'setting_type': 'integer'})
    assert resp.status_code == 400


def test_settings_post_no_body_400(admin_client):
    resp = admin_client.post('/admin/settings', json=None,
                             content_type='application/json')
    assert resp.status_code == 400


def test_settings_post_file_size_recomputes_ceiling(admin_client):
    """Setting max_file_size_mb updates the WSGI MAX_CONTENT_LENGTH ceiling."""
    try:
        resp = admin_client.post('/admin/settings',
                                 json={'key': 'max_file_size_mb', 'value': '300',
                                       'setting_type': 'integer'})
        assert resp.status_code == 200
        assert app.config['MAX_CONTENT_LENGTH'] >= 300 * 1024 * 1024
    finally:
        for k in ('max_file_size_mb',):
            s = SystemSetting.query.filter_by(key=k).first()
            if s:
                db.session.delete(s)
                db.session.commit()


# ---------------------------------------------------------------------------
# USER MANAGEMENT
# ---------------------------------------------------------------------------

def test_list_users_includes_admin(admin_client, admin_user):
    resp = admin_client.get('/admin/users?per_page=100')
    assert resp.status_code == 200
    data = resp.get_json()['users']
    assert any(u['id'] == admin_user.id for u in data)


def test_create_user_persists_pending_account(identity_admin_client, monkeypatch):
    monkeypatch.delenv('CLINIC_MODE', raising=False)
    uname = f"created_{uuid.uuid4().hex[:8]}"
    email = f"{uname}@local.test"
    created_id = None
    try:
        resp = identity_admin_client.post('/admin/users', json={'username': uname, 'email': email})
        assert resp.status_code == 201, resp.data
        row = resp.get_json()
        created_id = row['id']
        assert (row['status'], row['login_policy'], row['is_admin'], row['version']) == (
            'pending_activation', 'local_only', False, 1)
        user = db.session.get(User, created_id)
        assert user is not None
        assert User.query.filter_by(username=uname).first() is not None
        assert user.password is None
        listing = identity_admin_client.get(f'/admin/users?search={uname}')
        assert listing.status_code == 200
        listed = next(item for item in listing.get_json()['users'] if item['id'] == created_id)
        assert (listed['status'], listed['login_policy'], listed['version']) == (
            'pending_activation', 'local_only', 1)
    finally:
        if created_id is not None:
            _delete_all_policy(created_id)
            _delete_all(db.session.get(User, created_id))


def test_create_user_missing_field_400(identity_admin_client):
    resp = identity_admin_client.post('/admin/users', json={'email': 'new@local.test'})
    assert resp.status_code == 400
    assert resp.get_json()['code'] == 'invalid_username'


def test_create_user_duplicate_username_409(identity_admin_client, normal_user):
    resp = identity_admin_client.post('/admin/users', json={'username': normal_user.username,
                                                           'email': f"{uuid.uuid4().hex}@x.x"})
    assert resp.status_code == 409
    assert resp.get_json()['code'] == 'duplicate'


def test_update_user_budget_and_clear(identity_admin_client, managed_user):
    path = f'/admin/users/{managed_user.id}'
    resp = identity_admin_client.put(path, json={'monthly_token_budget': 5000, 'expected_version': 1})
    assert resp.status_code == 200
    assert resp.get_json()['version'] == 2
    db.session.refresh(managed_user)
    assert managed_user.monthly_token_budget == 5000
    # 0 / '' means unlimited -> None.
    resp = identity_admin_client.put(path, json={'monthly_token_budget': 0, 'expected_version': 2})
    assert resp.status_code == 200
    assert resp.get_json()['version'] == 3
    db.session.refresh(managed_user)
    assert managed_user.monthly_token_budget is None


def test_update_user_not_found_404(identity_admin_client):
    resp = identity_admin_client.put('/admin/users/99999999', json={'is_admin': True, 'expected_version': 1})
    assert resp.status_code == 404
    assert resp.get_json()['code'] == 'no_account_policy'


def test_update_user_duplicate_email_409(identity_admin_client, managed_user, admin_user):
    original_email = managed_user.email
    resp = identity_admin_client.put(f'/admin/users/{managed_user.id}',
                                    json={'email': admin_user.email, 'expected_version': 1})
    assert resp.status_code == 409
    assert resp.get_json()['code'] == 'duplicate'
    db.session.refresh(managed_user)
    assert managed_user.email == original_email


def test_toggle_admin_flips_flag(identity_admin_client, managed_user):
    assert managed_user.is_admin is False
    path = f'/admin/users/{managed_user.id}/toggle-admin'
    resp = identity_admin_client.post(path, json={'expected_version': 1})
    assert resp.status_code == 200
    assert resp.get_json()['is_admin'] is True
    assert resp.get_json()['is_identity_admin'] is False
    assert resp.get_json()['version'] == 2
    db.session.refresh(managed_user)
    assert managed_user.is_admin is True
    stale = identity_admin_client.post(path, json={'expected_version': 1})
    assert stale.status_code == 409
    assert stale.get_json()['code'] == 'version_conflict'
    db.session.refresh(managed_user)
    assert managed_user.is_admin is True


def test_toggle_admin_self_blocked(identity_admin_client, admin_user):
    resp = identity_admin_client.post(f'/admin/users/{admin_user.id}/toggle-admin', json={'expected_version': 1})
    assert resp.status_code == 400
    assert resp.get_json()['code'] == 'invalid_role_target'


def test_toggle_admin_unknown_target_is_rejected(identity_admin_client):
    resp = identity_admin_client.post('/admin/users/99999999/toggle-admin', json={'expected_version': 1})
    assert resp.status_code == 400
    assert resp.get_json()['code'] == 'invalid_role_target'


def test_update_user_promote_to_admin(identity_admin_client, managed_user):
    resp = identity_admin_client.put(f'/admin/users/{managed_user.id}',
                                    json={'is_admin': True, 'expected_version': 1})
    assert resp.status_code == 200
    assert resp.get_json()['is_identity_admin'] is False
    db.session.refresh(managed_user)
    assert managed_user.is_admin is True


def test_update_user_cannot_demote_last_admin(identity_admin_client, admin_user):
    others = ClinicAccountPolicy.query.filter(ClinicAccountPolicy.user_id != admin_user.id,
                                              ClinicAccountPolicy.is_identity_admin.is_(True)).all()
    for policy in others:
        policy.is_identity_admin = False
    db.session.commit()
    try:
        resp = identity_admin_client.put(f'/admin/users/{admin_user.id}',
                                        json={'is_admin': False, 'expected_version': 1})
        assert resp.status_code == 409
        assert resp.get_json()['code'] == 'last_local_identity_admin'
        db.session.refresh(admin_user)
        assert admin_user.is_admin is True
        assert db.session.get(ClinicAccountPolicy, admin_user.id).is_identity_admin is True
    finally:
        for policy in others:
            policy.is_identity_admin = True
        db.session.commit()


def test_update_user_can_demote_when_other_admin_exists(identity_admin_client, managed_user):
    managed_user.is_admin = True
    policy = db.session.get(ClinicAccountPolicy, managed_user.id)
    policy.is_identity_admin = True
    db.session.commit()
    resp = identity_admin_client.put(f'/admin/users/{managed_user.id}',
                                    json={'is_admin': False, 'expected_version': 1})
    assert resp.status_code == 200
    db.session.refresh(managed_user)
    assert managed_user.is_admin is False
    assert resp.get_json()['is_identity_admin'] is False


def test_toggle_admin_demote_other_admin_ok(identity_admin_client, managed_user):
    managed_user.is_admin = True
    db.session.commit()
    resp = identity_admin_client.post(f'/admin/users/{managed_user.id}/toggle-admin', json={'expected_version': 1})
    assert resp.status_code == 200
    assert resp.get_json()['is_admin'] is False


@pytest.mark.parametrize('target', ['self', 'missing', 'another'])
def test_delete_user_is_refused(identity_admin_client, admin_user, managed_user, monkeypatch, target):
    monkeypatch.setenv('CLINIC_MODE', '0')
    user_id = {'self': admin_user.id, 'missing': 99999999, 'another': managed_user.id}[target]
    resp = identity_admin_client.delete(f'/admin/users/{user_id}')
    assert resp.status_code == 403
    assert resp.get_json()['code'] == 'disable_instead'
    assert db.session.get(User, admin_user.id) is not None
    assert db.session.get(User, managed_user.id) is not None


# ---------------------------------------------------------------------------
# STATS
# ---------------------------------------------------------------------------

def test_stats_ok(admin_client):
    resp = admin_client.get('/admin/stats')
    assert resp.status_code == 200
    data = resp.get_json()
    assert 'total_users' in data and 'top_users' in data


def test_token_stats_ok(admin_client):
    assert admin_client.get('/admin/token-stats').status_code == 200
    assert admin_client.get('/admin/token-stats/daily').status_code == 200
    assert admin_client.get('/admin/token-stats/monthly').status_code == 200
    assert admin_client.get('/admin/token-stats/users').status_code == 200


def test_transcription_stats_ok(admin_client):
    assert admin_client.get('/admin/transcription-stats').status_code == 200
    assert admin_client.get('/admin/transcription-stats/daily').status_code == 200
    assert admin_client.get('/admin/transcription-stats/monthly').status_code == 200
    assert admin_client.get('/admin/transcription-stats/users').status_code == 200


# ---------------------------------------------------------------------------
# AUTO-DELETION
# ---------------------------------------------------------------------------

def test_auto_deletion_run_dispatches(admin_client):
    """The manual auto-deletion trigger calls process_auto_deletion (mocked)."""
    with patch('src.api.admin.process_auto_deletion',
               return_value={'deleted': 0}) as m:
        resp = admin_client.post('/admin/auto-deletion/run')
    assert resp.status_code == 200
    assert m.called
    assert resp.get_json() == {'deleted': 0}


def test_auto_deletion_stats_ok(admin_client):
    resp = admin_client.get('/admin/auto-deletion/stats')
    assert resp.status_code == 200
    assert 'archived_count' in resp.get_json()


# ---------------------------------------------------------------------------
# VECTOR STORE / RE-EMBED (heavy work mocked)
# ---------------------------------------------------------------------------

def test_migrate_recordings_is_refused(admin_client):
    with patch('src.api.admin.process_recording_chunks') as chunker:
        resp = admin_client.post('/api/admin/migrate_recordings')
    assert resp.status_code == 403
    assert resp.get_json()['code'] == 'clinic_feature_disabled'
    assert resp.get_json()['feature'] == 'generic_admin_content_access'
    assert resp.cache_control.no_store
    chunker.assert_not_called()


def test_inquire_process_recordings_dispatch(admin_client):
    """Re-embed endpoint dispatches to the (mocked) chunker, never real work."""
    # The suite shares one database, and other test files leave finished
    # recordings without chunks in it. The route processes exactly those, so
    # the expected number is counted here instead of assumed to be zero.
    from src.models import Recording, TranscriptChunk
    with app.app_context():
        with_chunks = db.session.query(TranscriptChunk.recording_id).distinct()
        eligible = Recording.query.filter(
            Recording.status == 'COMPLETED', Recording.transcription.isnot(None),
            Recording.transcription != '', ~Recording.id.in_(with_chunks)).count()
    with patch('src.api.admin.process_recording_chunks',
               return_value=True) as m:
        resp = admin_client.post('/admin/inquire/process-recordings',
                                 json={'force': False})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body.get('success') is True
    assert body['processed'] == eligible
    # Only the mock ran, once per recording without chunks (none in an empty database).
    assert m.call_count == eligible


def test_inquire_status_ok(admin_client):
    resp = admin_client.get('/admin/inquire/status')
    assert resp.status_code == 200
    data = resp.get_json()
    assert 'total_chunks' in data and 'embeddings_available' in data


def test_discover_models_is_refused(admin_client):
    with patch('src.services.transcription.get_registry') as registry:
        resp = admin_client.get('/admin/transcription/discover-models')
    assert resp.status_code == 403
    assert resp.get_json()['code'] == 'clinic_feature_disabled'
    assert resp.get_json()['feature'] == 'cloud_provider_selection'
    assert resp.cache_control.no_store
    registry.assert_not_called()


def test_visible_models_get_ok(admin_client):
    resp = admin_client.get('/admin/transcription/visible-models')
    assert resp.status_code == 200
    assert 'options' in resp.get_json()


@pytest.mark.parametrize('options', [[{'value': 'local-model', 'label': 'Lokales Modell'}], 'notalist'])
def test_visible_models_catalog_is_read_only(admin_client, options):
    path = '/admin/transcription/visible-models'
    before = admin_client.get(path).json
    response = admin_client.post(path, json={'options': options, 'default_model': 'local-model'})
    assert response.status_code == 403
    assert response.json['code'] == 'clinic_feature_disabled'
    assert response.json['feature'] == 'cloud_provider_selection'
    assert response.cache_control.no_store
    assert admin_client.get(path).json == before


# ---------------------------------------------------------------------------
# RETIRED AUTO-PROCESS ROUTES
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('command', ['status', 'start', 'stop', 'config', 'trigger'])
def test_auto_process_route_is_not_registered(command: str) -> None:
    path = f'/admin/auto-process/{command}'
    # A denied request would not prove the legacy route was removed.
    assert path not in {rule.rule for rule in app.url_map.iter_rules()}


# ---------------------------------------------------------------------------
# MUTATION-TARGETED TESTS
# Each test below kills a specific surviving mutant in src/api/admin.py.
# ---------------------------------------------------------------------------

def _mk_recording(user, file_size=None, audio_path=None,
                  audio_deleted_at=None, status='COMPLETED'):
    r = Recording(user_id=user.id, title='t', status=status,
                  file_size=file_size, audio_path=audio_path,
                  audio_deleted_at=audio_deleted_at)
    db.session.add(r)
    db.session.commit()
    return r


def _delete_all(*objs):
    for o in objs:
        if o is None:
            continue
        fresh = db.session.get(type(o), o.id)
        if fresh is not None:
            db.session.delete(fresh)
    db.session.commit()


def test_update_user_preserves_storage_used(identity_admin_client, managed_user):
    rec_live = _mk_recording(managed_user, file_size=1000, audio_deleted_at=None)
    rec_dead = _mk_recording(managed_user, file_size=5000, audio_deleted_at=datetime.utcnow())
    try:
        resp = identity_admin_client.put(f'/admin/users/{managed_user.id}',
                                        json={'name': 'Synthetic name', 'expected_version': 1})
        assert resp.status_code == 200, resp.data
        listing = identity_admin_client.get(f'/admin/users?search={managed_user.username}')
        assert listing.status_code == 200
        row = next(u for u in listing.get_json()['users'] if u['id'] == managed_user.id)
        assert row['storage_used'] == 1000
    finally:
        _delete_all(rec_live, rec_dead)


# --- lines 135/142: list_users storage_used aggregation -----------------------

def test_list_users_storage_used_excludes_deleted_audio_and_none_is_zero(admin_client):
    """The user-list grouped aggregation excludes deleted-audio bytes and
    reports a user with no stored audio as 0 (not null).

    Kills `sizes_by_uid.get(user.id) or 0` -> `... and 0` (real storage would
    collapse to 0) and validates the `audio_deleted_at.is_(None)` filter on the
    SQL sum.
    """
    with_storage = _mk_user(is_admin=False)
    rec_live = _mk_recording(with_storage, file_size=1234, audio_deleted_at=None)
    rec_dead = _mk_recording(with_storage, file_size=9999,
                             audio_deleted_at=datetime.utcnow())
    empty = _mk_user(is_admin=False)  # no recordings at all
    sid = with_storage.id
    eid = empty.id
    try:
        resp = admin_client.get('/admin/users?per_page=100')
        assert resp.status_code == 200
        rows = {u['id']: u for u in resp.get_json()['users']}
        # Only the live recording's bytes count.
        assert rows[sid]['storage_used'] == 1234
        # No recordings -> 0, not null (the `or 0` fallback).
        assert rows[eid]['storage_used'] == 0
    finally:
        _delete_all(rec_live, rec_dead)
        _delete_all(db.session.get(User, sid), db.session.get(User, eid))


def test_delete_user_preserves_storage_and_chunks(identity_admin_client, managed_user):
    rec = _mk_recording(managed_user, audio_path=f'{managed_user.username}/clip.wav')
    chunk = TranscriptChunk(recording_id=rec.id, user_id=managed_user.id,
                            chunk_index=0, content='hello')
    db.session.add(chunk)
    db.session.commit()
    storage = MagicMock()
    try:
        with patch('src.services.storage.get_storage_service', return_value=storage):
            resp = identity_admin_client.delete(f'/admin/users/{managed_user.id}')
        assert resp.status_code == 403, resp.data
        assert resp.get_json()['code'] == 'disable_instead'
        storage.delete.assert_not_called()
        db.session.refresh(rec)
        db.session.refresh(chunk)
        assert rec.audio_path == f'{managed_user.username}/clip.wav'
        assert chunk.recording_id == rec.id
        assert chunk.content == 'hello'
    finally:
        _delete_all(chunk, rec)


# --- Admin entry points ----------------------------------------------------

def _mk_team_admin():
    """Create a non-global user who is admin of a fresh group."""
    u = _mk_user(is_admin=False)
    g = Group(name=f"grp_{uuid.uuid4().hex[:8]}")
    db.session.add(g)
    db.session.commit()
    m = GroupMembership(group_id=g.id, user_id=u.id, role='admin')
    db.session.add(m)
    db.session.commit()
    return u, g, m


def test_stock_team_admin_cannot_enter_admin_or_group_management(ctx):
    u, g, m = _mk_team_admin()
    _add_policy(u)
    try:
        c = app.test_client()
        _login(c, u)
        for path in ('/admin', '/group-management'):
            resp = c.get(path, headers={'Accept': 'text/html'})
            assert resp.status_code == 403
            assert resp.cache_control.no_store
    finally:
        _delete_all_policy(u.id)
        _delete_all(m, g, u)


def test_global_admin_who_is_also_team_admin_sees_dashboard(admin_user):
    """A site admin who also administers a group still sees the dashboard."""
    g = Group(name=f"grp_{uuid.uuid4().hex[:8]}")
    db.session.add(g)
    db.session.commit()
    m = GroupMembership(group_id=g.id, user_id=admin_user.id, role='admin')
    db.session.add(m)
    db.session.commit()
    try:
        c = app.test_client()
        _login(c, admin_user)
        resp = c.get('/admin')
        assert resp.status_code == 200
        assert b'<title>Admin dashboard - Ploudrli</title>' in resp.data
        assert b'<title>Groups - Ploudrli</title>' not in resp.data
    finally:
        _delete_all(m, g)


def test_group_management_refuses_plain_user(normal_client):
    resp = normal_client.get('/group-management', headers={'Accept': 'text/html'})
    assert resp.status_code == 403
    assert resp.cache_control.no_store


def test_group_management_clinic_pool_lead_gets_page(ctx):
    u, g, m = _mk_team_admin()
    _add_policy(u)
    pool = ClinicStaffPool(group_id=g.id, created_by=u.id, active=True)
    db.session.add(pool)
    db.session.commit()
    try:
        c = app.test_client()
        _login(c, u)
        resp = c.get('/group-management')
        assert resp.status_code == 200
        assert c.get('/admin', headers={'Accept': 'text/html'}).status_code == 403

        m.role = 'member'
        db.session.commit()
        assert c.get('/group-management', headers={'Accept': 'text/html'}).status_code == 403
    finally:
        _delete_all(pool, m)
        _delete_all_policy(u.id)
        _delete_all(g, u)
