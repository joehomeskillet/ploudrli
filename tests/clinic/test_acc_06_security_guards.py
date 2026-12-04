"""T-039, T-058, T-060, X4-012: attack boundaries and PIN versus ACL.

Each test performs the acceptance action over HTTP (or the real bundle reader
on the same bytes the HTTP route refuses). A forged channel, host or user
agent never selects a profile. Backend network isolation is an infrastructure
check and is not claimed here.
"""
import hashlib
import io
import json
import logging
import uuid
import wave
import zipfile
from time import time
from unittest.mock import patch

import pytest
from flask import Flask, g, has_app_context

from clinic_support import SECRET_MARKER, csrf_header, join_author_pool, login, set_setting
from src.app import app, db
from src.clinic import agent_channel as channel
from src.clinic import config, dictation_lock, dictation_upload, routes_agent
from src.clinic.agent_channel import ChannelPolicy, ClinicAgent
from src.clinic.app_wiring import ClinicDictationProtection
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.ingest import IngestService
from src.clinic.models import ClinicDictation
from src.clinic.pools import ClinicAuthorPool, ClinicAuthorPoolMember
from src.clinic.sdict_bundle import BundleError, read_bundle
from src.models import Recording, SystemSetting, User

_PIN = 'Zx9-distinct-Geheimnis-Q7'
_CHANNELS = ('managed', *config.client_capabilities()['profiles'])
_HOSTILE_URLS = (
    'https://asr.example.invalid/v1',
    'http://evil.example.com\\@localhost/v1',
    'http://localhost:abc/',
)
# src/clinic/config.py:34 SETTING_CEILINGS only maps the two token keys.
# POST /admin/settings returned 200 and stored the enabled value. Expected
# 403 clinic_policy_ceiling, an unchanged row, and a find_setting_conflicts()
# entry whose effective value is not the enabled one.
_CEILING_GAP = (
    'src/clinic/config.py:34 SETTING_CEILINGS only maps api_query_tokens_enabled '
    'and sso_api_tokens_enabled. POST /admin/settings returned 200 and stored the '
    'enabled value. Expected 403 clinic_policy_ceiling, an unchanged row, and a '
    'find_setting_conflicts() entry whose effective value is not the enabled one.'
)
_CEILING_MISS = pytest.mark.xfail(strict=True, reason=_CEILING_GAP)
# Sharing, cloud, retention and export keys the admin UI already stores.
# Token query is the ceiling the product already enforces.
_SETTINGS = (
    pytest.param('user_search_scope', 'everyone', 'string', marks=_CEILING_MISS),
    pytest.param('opencloud_enabled', 'true', 'boolean', marks=_CEILING_MISS),
    pytest.param('enable_auto_deletion', 'true', 'boolean', marks=_CEILING_MISS),
    pytest.param('global_retention_days', '30', 'integer', marks=_CEILING_MISS),
    pytest.param('auto_export_delete_with_recording', 'true', 'boolean', marks=_CEILING_MISS),
    ('api_query_tokens_enabled', 'true', 'boolean'),
)
_TRAVERSAL = ('../x.dss', '/abs/x.dss', 'C:\\x.dss', 'a/../../x')
_CHUNK = 64
_PROXY = 'p' * 40
_DENIED = (403, 404)


def _wav_pcm():
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(b'\x00\x10' * 800)
    return buf.getvalue()


def _zip(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_STORED) as archive:
        for name, data in members:
            archive.writestr(name, data)
    return buf.getvalue()


def _enabled(value, setting_type):
    if setting_type == 'boolean':
        return str(value).lower() in ('true', '1', 'yes')
    if setting_type == 'integer':
        return int(value)
    return value


def _no_secret(secret, *parts):
    return all(secret not in part for part in parts)


class _Grab(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.lines = []

    def emit(self, record):
        self.lines.append(record.getMessage())


def _watch_logs():
    bag = _Grab()
    targets = [app.logger, logging.getLogger('src'), logging.getLogger('src.clinic')]
    previous = [(logger, logger.level) for logger in targets]
    for logger in targets:
        logger.setLevel(logging.DEBUG)
        logger.addHandler(bag)
    return bag, targets, previous


def _restore_logs(bag, targets, previous):
    for logger, level in previous:
        logger.setLevel(level)
        logger.removeHandler(bag)


@pytest.fixture
def author(tmp_path, monkeypatch):
    """Author in a pool, with originals stored under tmp. Upload needs both."""
    monkeypatch.setenv('CLINIC_ORIGINALS_ROOT', str(tmp_path))
    with app.app_context():
        suffix = uuid.uuid4().hex[:10]
        user = User(username=f'acc06_{suffix}', email=f'acc06_{suffix}@local.test', password='x')
        db.session.add(user)
        db.session.flush()
        user_id = user.id
        pool_id = join_author_pool(user_id)
    yield user_id
    with app.app_context():
        db.session.rollback()
        ClinicAuthorPoolMember.query.filter_by(pool_id=pool_id).delete(synchronize_session=False)
        ClinicAuthorPool.query.filter_by(id=pool_id).delete(synchronize_session=False)
        user = db.session.get(User, user_id)
        if user is not None:
            db.session.delete(user)
        db.session.commit()


@pytest.fixture
def agent_http(tmp_path):
    """Real agent blueprint on a second Flask with a known proxy secret.

    The app process picks a random proxy secret when the env is unset, so the
    limit checks cannot be addressed on that blueprint. Chunk limit is 64 bytes
    so the refusal does not send a multi-megabyte body.
    """
    policy = ChannelPolicy(master_secret=b's' * 32, authorise=lambda _user, _action: True,
                           max_chunk_bytes=_CHUNK)
    fingerprint = uuid.uuid4().hex
    with app.app_context():
        channel.create_tables()
        suffix = uuid.uuid4().hex[:8]
        user = User(username=f'ag06_{suffix}', email=f'ag06_{suffix}@local.test', password='x')
        db.session.add(user)
        db.session.commit()
        user_id = user.id
        registered = channel.register_agent(
            policy, actor_user_id=user_id, display_name='Acc06',
            allowed_sources=['usb-1'], credential_fingerprint=fingerprint)
        agent_id = registered['agent_id']
    flask = Flask(__name__)
    flask.config.update(
        TESTING=True, SECRET_KEY='acc06-agent',
        SQLALCHEMY_DATABASE_URI=app.config['SQLALCHEMY_DATABASE_URI'],
        SQLALCHEMY_ENGINE_OPTIONS=app.config.get('SQLALCHEMY_ENGINE_OPTIONS', {}))
    db.init_app(flask)
    flask.register_blueprint(routes_agent.create_agent_blueprint(
        policy, IngestService(tmp_path / 'store'), _PROXY))
    yield {'client': flask.test_client(), 'agent_id': agent_id, 'fingerprint': fingerprint}
    with app.app_context():
        db.session.rollback()
        row = db.session.get(ClinicAgent, agent_id)
        if row is not None:
            db.session.delete(row)
        user = db.session.get(User, user_id)
        if user is not None:
            db.session.delete(user)
        db.session.commit()


@pytest.fixture
def protected(world):
    """User A's dictation, protected with _PIN. User B has no ACL grant."""
    with app.app_context():
        row = ClinicDictation(recording_id=world['rec_a'], author_user_id=world['user_a'])
        db.session.add(row)
        db.session.flush()
        record = dictation_lock.set_protection(_PIN)
        db.session.add(ClinicDictationProtection(
            dictation_id=row.id, record_json=dictation_lock.record_to_json(record), version=2))
        db.session.commit()
        dictation_id = row.id
    yield dictation_id
    with app.app_context():
        db.session.rollback()
        ClinicDictationProtection.query.filter_by(dictation_id=dictation_id).delete(synchronize_session=False)
        ClinicDictation.query.filter_by(id=dictation_id).delete(synchronize_session=False)
        db.session.commit()


def _agent_headers(env, **extra):
    headers = {
        routes_agent.PROXY_SECRET_HEADER: _PROXY,
        routes_agent.FINGERPRINT_HEADER: env['fingerprint'],
    }
    headers.update(extra)
    return headers


def _signed_in(user_id, base):
    """Session cookie for the forged Host. A mismatched Host would drop the cookie."""
    client = app.test_client()
    with client.session_transaction(base_url=base) as sess:
        sess['_user_id'] = str(user_id)
    if has_app_context():
        g.pop('_login_user', None)
    return client


def _forged_channel_grants_nothing(world, channel_name):
    """T-039 and T-058: one forged profile must not widen the signed-in author."""
    base = 'http://managed.klinik.invalid'
    headers = {
        'X-Clinic-Channel': channel_name,
        'User-Agent': 'ManagedClinicClient/1.0',
        'Host': 'managed.klinik.invalid',
    }
    with app.test_request_context('/', base_url=base, headers=headers):
        assert config.client_profile() == config.default_client_profile()
    client = _signed_in(world['user_a'], base)

    def call(method, path, **kwargs):
        return getattr(client, method)(path, base_url=base, headers=headers, **kwargs)

    foreign = call('get', f'/api/v1/recordings/{world["rec_b"]}')
    assert foreign.status_code == 404, foreign.get_data(as_text=True)
    assert SECRET_MARKER not in foreign.get_data(as_text=True)
    own_audio = call('get', f'/api/v1/recordings/{world["rec_a"]}/audio')
    assert own_audio.status_code == 403
    export = call('get', f'/api/clinic/v1/bundles/{uuid.uuid4()}/export')
    # byod_internal would answer 403 if the forged channel were honoured.
    assert export.status_code == 404, export.get_data(as_text=True)
    opened = call('post', '/upload/session?managed=true',
                  json={'mime_type': 'audio/webm', 'offline_capability': True})
    assert opened.status_code == 201, opened.get_data(as_text=True)
    assert opened.get_json()['kind'] == 'recorder'


def test_t_039_manipulated_upload_bytes_are_refused(clinic_on, author):
    """T-039: WAV bytes declared as Opus are refused and stored as no recording."""
    if has_app_context():
        g.pop('_login_user', None)
    client = app.test_client()
    with client.session_transaction() as sess:
        sess['_user_id'] = str(author)
        sess['_fresh'] = True
    payload = _wav_pcm()
    with patch('src.services.recording_ingestion.get_duration', return_value=0.25), \
         patch('src.services.recording_ingestion.get_creation_date', return_value=None):
        response = client.post(
            '/upload',
            data={'file': (io.BytesIO(payload), 'renamed.ogg'), 'audio_mime': 'audio/ogg;codecs=opus'},
            content_type='multipart/form-data')
    assert response.status_code == 400
    assert response.get_json()['code'] == dictation_upload.FORMAT_MISMATCH
    with app.app_context():
        assert Recording.query.filter_by(user_id=author).count() == 0


def test_t_039_inventory_path_traversal_is_refused(agent_http):
    """T-039: inventory relative_path outside the source is 400 and stores nothing."""
    for relative in _TRAVERSAL:
        response = agent_http['client'].put(
            routes_agent.PREFIX + '/inventory',
            json={'items': [{'relative_path': relative}]},
            headers=_agent_headers(agent_http))
        assert response.status_code == 400, relative
        assert response.get_json()['code'] == 'invalid', relative
    with app.app_context():
        from src.clinic.agent_channel import ClinicAgentInventory
        assert ClinicAgentInventory.query.filter_by(agent_id=agent_http['agent_id']).count() == 0


def test_t_039_zip_path_and_entry_limit_are_refused(clinic_on, world, monkeypatch):
    """T-039: ZIP import hits read_bundle; unsafe names and 201 entries never persist."""
    called = []

    def boom(*_args, **_kwargs):
        called.append(True)
        raise AssertionError('bundle persist ran')

    monkeypatch.setattr('src.clinic.bundle_store.persist', boom)
    with app.app_context():
        row = ClinicDictation(recording_id=world['rec_a'], author_user_id=world['user_a'])
        db.session.add(row)
        db.session.commit()
        dictation_id = row.id
    attacks = (
        ('../x', _zip([('../x', b'x')]), 'unsafe_path'),
        ('too-many', _zip([(f'e{i}.bin', b'x') for i in range(201)]), 'too_many_entries'),
    )
    client = login(world['user_a'])
    token = csrf_header(client)['X-CSRFToken']
    try:
        for name, payload, code in attacks:
            with pytest.raises(BundleError) as info:
                read_bundle(payload)
            assert info.value.code == code
            response = client.post(
                f'/api/clinic/v1/bundles/{dictation_id}/import?format=sdict',
                data=payload,
                headers={'If-Match': '0', 'Idempotency-Key': f'acc06-{name}',
                         'Content-Type': 'application/zip', 'X-CSRFToken': token})
            assert response.status_code == 400, response.get_data(as_text=True)
            assert response.get_json()['code'] == 'INVALID_PAYLOAD'
        assert called == []
    finally:
        with app.app_context():
            db.session.rollback()
            ClinicDictation.query.filter_by(id=dictation_id).delete(synchronize_session=False)
            db.session.commit()


def test_t_039_chunk_limit_is_refused(agent_http):
    """T-039: a chunk over the policy limit is 413; a wrong type is 415."""
    path = routes_agent.PREFIX + '/ingests/11111111-2222-3333-4444-555555555555/chunks/0'
    big = b'x' * (_CHUNK + 1)
    over = agent_http['client'].put(
        path, data=big, content_type='application/octet-stream',
        headers=_agent_headers(agent_http, **{
            'X-Chunk-SHA256': hashlib.sha256(big).hexdigest(),
            'X-Chunk-Offset': '0',
        }))
    assert over.status_code == 413
    assert over.get_json()['code'] == 'payload_too_large'
    small = b'x' * 8
    wrong = agent_http['client'].put(
        path, data=small, content_type='application/json',
        headers=_agent_headers(agent_http, **{
            'X-Chunk-SHA256': hashlib.sha256(small).hexdigest(),
            'X-Chunk-Offset': '0',
        }))
    assert wrong.status_code == 415
    assert wrong.get_json()['code'] == 'unsupported_media_type'


def test_t_039_header_spoof_grants_nothing(clinic_on, world):
    """T-039: X-Clinic-Channel, Host and User-Agent do not grant the managed channel."""
    _forged_channel_grants_nothing(world, 'managed')


@pytest.mark.parametrize('hostile_url', _HOSTILE_URLS)
def test_t_039_non_local_asr_url_is_refused(clinic_on, world, monkeypatch, hostile_url):
    """T-039: a non-local ASR or text URL stays inactive and summary stays locked."""
    from src.clinic.task_models import asr_is_local

    assert asr_is_local(hostile_url) is False
    assert config.is_local_model_url(hostile_url) is False
    monkeypatch.setenv('TEXT_MODEL_BASE_URL', hostile_url)
    monkeypatch.delenv('CLINIC_LOCAL_MODEL_HOSTS', raising=False)

    class _Connector:
        PROVIDER_NAME = 'asr_endpoint'
        model = 'whisper-1'
        config = {'base_url': hostile_url}

    monkeypatch.setattr('src.services.transcription.get_connector', lambda: _Connector())
    monkeypatch.setattr('src.clinic.asr_fallback.gpu_base_url', lambda: hostile_url)
    with app.app_context():
        db.session.add(ClinicAccountPolicy(
            user_id=world['user_admin'], status='active', login_policy='local_only'))
        db.session.commit()
    try:
        catalog = login(world['user_admin']).get('/api/clinic/v1/admin/task-models')
        assert catalog.status_code == 200, catalog.get_data(as_text=True)
        models = catalog.get_json()['models']
        assert models['asr_cpu']['active'] is False
        assert models['asr_gpu']['active'] is False
        assert models['summary']['active'] is False
        summary = login(world['user_a']).post(
            f'/recording/{world["rec_a"]}/generate_summary', json={})
        assert summary.status_code == 403
        assert summary.get_json()['code'] == 'clinic_feature_disabled'
    finally:
        with app.app_context():
            db.session.rollback()
            ClinicAccountPolicy.query.filter_by(user_id=world['user_admin']).delete(synchronize_session=False)
            db.session.commit()


@pytest.mark.parametrize('channel_name', _CHANNELS)
def test_t_058_forged_channel_host_and_user_agent_grant_nothing(clinic_on, world, channel_name):
    """T-058: every forged profile, plus Host and User-Agent, leaves rights unchanged.

    Direct reachability of a backend port is an infrastructure check (lab gap).
    """
    _forged_channel_grants_nothing(world, channel_name)


@pytest.mark.parametrize('key,value,setting_type', _SETTINGS)
def test_t_060_hot_setting_cannot_lift_clinic_policy(clinic_on, world, key, value, setting_type):
    """T-060: admin API cannot enable sharing, cloud, token, retention or export.

    The stored row stays unchanged, and a conflicting stored value stays visible
    with an effective value that is not the enabled one.
    """
    from src.clinic.config import find_setting_conflicts

    def stored():
        with app.app_context():
            row = SystemSetting.query.filter_by(key=key).first()
            return None if row is None else row.value

    before = stored()
    try:
        response = login(world['user_admin']).post(
            '/admin/settings', json={'key': key, 'value': value, 'setting_type': setting_type})
        assert response.status_code == 403
        assert response.get_json()['code'] == 'clinic_policy_ceiling'
        assert stored() == before
        set_setting(key, value, setting_type)
        with app.app_context():
            effective = SystemSetting.get_setting(key, None)
            conflicts = find_setting_conflicts()
        assert effective != _enabled(value, setting_type)
        assert any(item['key'] == key for item in conflicts)
    finally:
        with app.app_context():
            db.session.rollback()
            SystemSetting.query.filter_by(key=key).delete(synchronize_session=False)
            db.session.commit()


def test_x4_012_valid_pin_without_acl_is_denied(clinic_on, world, protected):
    """X4-012: a correct PIN and even a forged unlock grant do not open audio, text, export, training or statistics."""
    did = protected
    bag, targets, previous = _watch_logs()
    try:
        stranger = login(world['user_b'])
        token = csrf_header(stranger)['X-CSRFToken']
        unlock = stranger.post(
            f'/api/clinic/v1/dictations/{did}/unlock',
            json={'secret': _PIN}, headers={'X-CSRF-Token': token})
        assert unlock.status_code == 404
        assert 'no-store' in unlock.headers.get('Cache-Control', '')
        with stranger.session_transaction() as sess:
            grants = sess.get('clinic_dictation_unlocks', {})
            session_text = json.dumps({k: v for k, v in sess.items()})
        assert did not in grants
        forged = login(world['user_b'])
        with forged.session_transaction() as sess:
            sess['clinic_dictation_unlocks'] = {did: [world['user_b'], 2, time() + 600]}
        forged_token = csrf_header(forged)['X-CSRFToken']
        write_headers = {'X-CSRF-Token': forged_token, 'X-CSRFToken': forged_token}
        requests = (
            ('get', f'/audio/{world["rec_a"]}', None),
            ('get', f'/api/v1/recordings/{world["rec_a"]}/audio', None),
            ('get', f'/api/clinic/v1/dictations/{did}/audio/original', None),
            ('get', f'/api/v1/recordings/{world["rec_a"]}/transcript', None),
            ('post', f'/api/clinic/v1/dictations/{did}/exports', {'revision_id': 'x', 'secret': _PIN}),
            ('get', f'/api/clinic/v1/bundles/{did}/export', None),
            ('post', '/api/admin/clinic/training/runs', {'expected_profile_version': 1, 'secret': _PIN}),
            ('get', '/api/clinic/v1/statistics/aggregates', None),
            ('get', '/api/clinic/v1/statistics/history', None),
        )
        blobs = [unlock.get_data(as_text=True), str(unlock.headers), session_text]
        for method, url, body in requests:
            response = forged.open(method, url, json=body, headers=write_headers if body else None)
            assert response.status_code in _DENIED, url
            assert response.status_code != 401, url
            blobs.append(response.get_data(as_text=True))
            blobs.append(str(response.headers))
            assert SECRET_MARKER not in blobs[-2], url
        with app.app_context():
            row = db.session.get(ClinicDictationProtection, did)
            blobs.append(row.record_json or '')
        assert _no_secret(_PIN, *blobs, '\n'.join(bag.lines)) is True
    finally:
        _restore_logs(bag, targets, previous)
