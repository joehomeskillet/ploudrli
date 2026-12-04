"""Web upload and recorder bridge to a clinic dictation (V8 P04/P09).

Synthetic rows and a synthetic dictation header only. Runs through the real /upload route.
SHARED-DB: assertions are scoped to the rows the test created.
"""
from __future__ import annotations

import hashlib
import io
import subprocess
import uuid
import wave
from pathlib import Path
from unittest.mock import patch

import pytest

from src.app import app, db
from src.clinic import policy, recordings_list, worklist_entries, workflow
from src.clinic.models import ClinicDictation, ClinicOriginal
from src.clinic.pools import ClinicAuthorPool, ClinicAuthorPoolMember
from src.models import AuditEvent, ClientUpload, ProcessingJob, Recording, User
from src.services.storage import get_storage_service

DS2 = b'\x03ds2' + b'\x00' * 2048
OTHER = b'\x03ds2' + b'\x01' * 2048


@pytest.fixture
def originals(tmp_path, monkeypatch):
    monkeypatch.setenv('CLINIC_ORIGINALS_ROOT', str(tmp_path))
    return tmp_path


@pytest.fixture
def author():
    """Author A in one author pool, plus a user in no pool."""
    with app.app_context():
        tag = uuid.uuid4().hex[:8]
        a = User(username=f'wi_a_{tag}', email=f'wi_a_{tag}@local.test', password='x')
        nopool = User(username=f'wi_n_{tag}', email=f'wi_n_{tag}@local.test', password='x')
        db.session.add_all([a, nopool])
        db.session.flush()
        pool = ClinicAuthorPool(name=f'wi pool {tag}', created_by=a.id)
        db.session.add(pool)
        db.session.flush()
        db.session.add(ClinicAuthorPoolMember(pool_id=pool.id, user_id=a.id, created_by=a.id))
        db.session.commit()
        yield {'id': a.id, 'pool': pool.id, 'nopool': nopool.id}
        db.session.rollback()
        for uid in (a.id, nopool.id):
            ProcessingJob.query.filter_by(user_id=uid).delete(synchronize_session=False)
            ClientUpload.query.filter_by(user_id=uid).delete(synchronize_session=False)
        db.session.commit()


def _post(uid, content=DS2, filename='diktat.ds2', **fields):
    from flask import g, has_app_context
    if has_app_context():
        g.pop('_login_user', None)
    client = app.test_client()
    with client.session_transaction() as s:
        s['_user_id'] = str(uid)
        s['_fresh'] = True
    with patch('src.services.recording_ingestion.get_duration', return_value=None), \
         patch('src.services.recording_ingestion.get_creation_date', return_value=None):
        return client.post('/upload', data={'file': (io.BytesIO(content), filename), **fields},
                           content_type='multipart/form-data')


def _dictations(uid):
    with app.app_context():
        return ClinicDictation.query.filter_by(author_user_id=uid).all()


def _wav():
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wav:
        wav.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
        wav.writeframes(b'\x01\x00' * 16000)
    return buf.getvalue()


def test_recorder_upload_checks_manifest_before_issuing_or_replaying_receipt(clinic_on, originals, author):
    data = _wav()
    digest = hashlib.sha256(data).hexdigest()
    fields = dict(from_recorder='true', clinic_take_id=str(uuid.uuid4()), use_speech_recognition='false')

    def upload(**manifest):
        return _post(author['id'], content=data, filename='take.wav', **fields, **manifest)

    for manifest, status in [
        ({'total_bytes': len(data)}, 400),
        ({'total_bytes': [len(data), len(data)], 'sha256': digest}, 400),
        ({'total_bytes': len(data) + 1, 'sha256': digest}, 409),
        ({'total_bytes': len(data), 'sha256': '0' * 64}, 409),
    ]:
        refused = upload(**manifest)
        assert refused.status_code == status and 'dictation_id' not in refused.json, refused.json
    assert _dictations(author['id']) == []
    saved = upload(total_bytes=len(data), sha256=digest)
    assert saved.status_code == 202, saved.json
    original = ClinicOriginal.query.filter_by(dictation_id=saved.json['dictation_id']).one()
    assert (original.size_bytes, original.content_hash) == (len(data), digest)
    assert upload(total_bytes=len(data) + 1, sha256=digest).status_code == 409
    assert upload(total_bytes=len(data), sha256='0' * 64).status_code == 409
    replayed = upload(total_bytes=len(data), sha256=digest)
    assert replayed.status_code == 200, replayed.json
    assert replayed.json == saved.json
    assert (originals / original.storage_key).read_bytes() == data

    fields['clinic_take_id'] = str(uuid.uuid4())
    legacy = upload()
    assert legacy.status_code == 202, legacy.json
    assert AuditEvent.query.filter_by(event='recording.upload_without_manifest',
                                      recording_id=legacy.json['id']).count() == 1


@pytest.mark.parametrize('suffix, codec_options', [
    ('webm', ['-c:a', 'libopus']),
    ('mp3', ['-c:a', 'libmp3lame', '-write_xing', '0']),
])
def test_legacy_recorder_upload_keeps_original(clinic_on, originals, author, tmp_path, monkeypatch,
                                               suffix, codec_options):
    source = tmp_path / f'take.{suffix}'
    subprocess.run(
        ['ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono',
         '-t', '1', *codec_options, str(source)],
        check=True, capture_output=True,
    )
    payload = source.read_bytes()
    needs_webm_repair = suffix == 'webm'
    prefix = b'LOST-LEADING-BYTES'.ljust(64, b'\x00') if needs_webm_repair else b''
    original = prefix + payload
    monkeypatch.setitem(app.config, 'UPLOAD_FOLDER', str(tmp_path / 'uploads'))
    monkeypatch.setattr('src.services.recording_ingestion.CONVERT_WORKERS', 1 if needs_webm_repair else 0)
    fields = dict(from_recorder='true', clinic_take_id=str(uuid.uuid4()), use_speech_recognition='false')

    response = _post(author['id'], content=original, filename=source.name, **fields)

    assert response.status_code == 202, response.json
    stored = ClinicOriginal.query.filter_by(dictation_id=response.json['dictation_id']).one()
    assert (originals / stored.storage_key).read_bytes() == original
    assert stored.size_bytes == len(original)
    assert stored.content_hash == hashlib.sha256(original).hexdigest()
    recording = db.session.get(Recording, response.json['id'])
    with get_storage_service().materialize(recording.audio_path) as repaired:
        derivative = Path(repaired.local_path).read_bytes()
    assert derivative != original
    if needs_webm_repair:
        assert derivative == payload


def test_sliced_upload_keeps_original_when_converted_without_audio_mime(
        clinic_on, originals, author, tmp_path, monkeypatch):
    from tests.test_recording_sessions import _login

    monkeypatch.setitem(app.config, 'UPLOAD_FOLDER', str(tmp_path / 'uploads'))
    monkeypatch.setattr('src.services.recording_ingestion.CONVERT_WORKERS', 0)
    monkeypatch.setattr('src.utils.audio_conversion.AUDIO_COMPRESS_UPLOADS', True)
    data = _wav()
    client = app.test_client()
    _login(client, db.session.get(User, author['id']))
    opened = client.post('/upload/session', json={
        'filename': 'sample.wav', 'mime_type': 'audio/wav', 'total_bytes': len(data),
    })
    assert opened.status_code == 201, opened.json
    session_url = '/upload/session/' + opened.json['session_id']
    for index, piece in enumerate((data[:500], data[500:]), 1):
        assert client.post(f'{session_url}/chunks/{index}', data=piece).status_code == 204
    done = client.post(f'{session_url}/finalize-upload', data={'use_speech_recognition': 'false'})
    assert done.status_code == 202, done.json
    assert db.session.get(Recording, done.json['id']).mime_type != 'audio/wav'
    original = ClinicOriginal.query.filter_by(dictation_id=done.json['dictation_id']).one()
    assert (original.size_bytes, original.content_hash) == (len(data), hashlib.sha256(data).hexdigest())
    assert any(path.is_file() and path.read_bytes() == data for path in originals.rglob('*'))


def test_upload_creates_one_dictation_for_author_and_pool(clinic_on, originals, author):
    response = _post(author['id'], client_upload_id='cu-' + uuid.uuid4().hex[:8])
    assert response.status_code == 202, response.get_data(as_text=True)
    rows = _dictations(author['id'])
    assert len(rows) == 1
    assert rows[0].author_user_id == author['id'] and rows[0].pool_id == author['pool']
    with app.app_context():
        entries = worklist_entries.load_entries(author['id'])
        assert [e.row['dictation_id'] for e in entries] == [rows[0].id]
        assert entries[0].row['status'] == workflow.DRAFT and entries[0].pool_id == author['pool']
        original = ClinicOriginal.query.filter_by(dictation_id=rows[0].id).one()
        assert original.origin_ref.startswith('upload:recording:%d:' % response.get_json()['id'])


@pytest.mark.parametrize(('kind', 'asr'), [('sitzung', True), ('patientengespraech', True), ('notiz', False)])
def test_private_upload_without_author_pool_preserves_type_and_asr(clinic_on, originals, author, kind, asr):
    client_upload_id = str(uuid.uuid4())
    response = _post(author['nopool'], from_recorder='true', recording_type=kind,
                     use_speech_recognition='false', client_upload_id=client_upload_id)
    assert response.status_code == 202, response.get_data(as_text=True)
    assert response.json['recording_type'] == kind
    assert response.json['use_speech_recognition'] is asr
    [row] = _dictations(author['nopool'])
    assert row.recording_type == kind and row.pool_id is None
    with app.app_context():
        assert worklist_entries.load_entries(author['nopool']) == []
        entries = worklist_entries.load_entries(author['nopool'], include_own_private=True)
        listing = recordings_list.list_recordings(entries, policy.build_subject(author['nopool']))
        assert [entry['dictation_id'] for entry in listing['items']] == [row.id]
    other = 'sitzung' if kind == 'notiz' else 'notiz'
    conflict = _post(author['nopool'], from_recorder='true', recording_type=other, client_upload_id=client_upload_id)
    assert conflict.status_code == 409
    assert _dictations(author['nopool'])[0].recording_type == kind


def test_same_import_key_creates_no_second_dictation(clinic_on, originals, author):
    cid = 'cu-' + uuid.uuid4().hex[:8]
    assert _post(author['id'], client_upload_id=cid).status_code == 202
    assert _post(author['id'], client_upload_id=cid).status_code == 202
    rows = _dictations(author['id'])
    assert len(rows) == 1
    with app.app_context():
        assert ClinicOriginal.query.filter_by(dictation_id=rows[0].id).count() == 1
        assert len(worklist_entries.load_entries(author['id'])) == 1


@pytest.mark.parametrize('named_upload', [True, False])
def test_upload_retry_recovers_the_original_job_once(clinic_on, originals, author, named_upload):
    fields = {'client_upload_id': 'cu-' + uuid.uuid4().hex[:8]} if named_upload else {}
    uid = author['id']
    with patch('src.api.recordings.job_queue.enqueue', side_effect=RuntimeError('queue unavailable')):
        assert _post(uid, **fields).status_code == 500

    [dictation] = _dictations(uid)
    with app.app_context():
        original = ClinicOriginal.query.filter_by(dictation_id=dictation.id).one()
        source_id = int(original.origin_ref.split(':')[2])
        assert ProcessingJob.query.filter_by(user_id=uid).count() == 0

    for _ in range(2):
        response = _post(uid, **fields)
        assert response.status_code == 202
        assert (response.json['id'], response.json['dictation_id']) == (source_id, dictation.id)
    with app.app_context():
        assert Recording.query.filter_by(user_id=uid, is_archived=False).count() == 1
        job = ProcessingJob.query.filter_by(user_id=uid).one()
        assert (job.recording_id, job.job_type) == (source_id, 'transcribe')


def test_microphone_title_reaches_the_recordings_list_without_exposing_renames(clinic_on, originals, author):
    label = 'Diktat 27.11.2026 09:03'
    response = _post(author['id'], title=label, from_recorder='true')
    assert response.status_code == 202, response.get_data(as_text=True)
    dictation_id = response.json['dictation_id']
    with app.app_context():
        def list_own() -> dict:
            projection = recordings_list.list_recordings(worklist_entries.load_entries(author['id']),
                                                         policy.build_subject(author['id']))
            [row] = [item for item in projection['items'] if item['dictation_id'] == dictation_id]
            return row

        assert list_own()['capture_label'] == label
        dictation = db.session.get(ClinicDictation, dictation_id)
        anchor = db.session.get(Recording, dictation.recording_id)
        assert anchor.title == label
        anchor.title = 'Private Freitextbezeichnung'
        db.session.commit()
        listed = list_own()
        assert 'capture_label' not in listed
        # Q-01: the renamed title is projected only as the viewer's own ``own_title``, nowhere else.
        assert [key for key, value in listed.items() if value == 'Private Freitextbezeichnung'] == ['own_title']


def test_same_bytes_without_client_id_reuse_the_dictation(clinic_on, originals, author):
    assert _post(author['id']).status_code == 202
    assert _post(author['id']).status_code == 202
    assert len(_dictations(author['id'])) == 1


def test_same_key_with_other_bytes_is_a_visible_conflict_without_stray_recording(
        clinic_on, originals, author):
    cid = 'cu-' + uuid.uuid4().hex[:8]
    assert _post(author['id'], client_upload_id=cid).status_code == 202
    response = _post(author['id'], content=OTHER, client_upload_id=cid)
    assert response.status_code == 409
    assert response.get_json()['code'] == 'clinic_ingest_conflict'
    assert 'Diktat' in response.get_json()['error']
    assert len(_dictations(author['id'])) == 1
    with app.app_context():
        assert Recording.query.filter_by(user_id=author['id'], is_archived=False).count() == 1


def test_user_without_author_pool_is_refused_and_leaves_nothing(clinic_on, originals, author):
    response = _post(author['nopool'])
    assert response.status_code == 403
    assert response.get_json()['code'] == 'clinic_no_author_pool'
    assert _dictations(author['nopool']) == []
    with app.app_context():
        assert Recording.query.filter_by(user_id=author['nopool']).count() == 0


@pytest.mark.parametrize('failing_lookup', [
    'src.clinic.web_ingest.IngestService.store_original',
    'src.clinic.web_ingest.app_wiring.active_author_pool',
])
def test_database_failure_is_visible_and_rolls_back(clinic_on, originals, author, failing_lookup):
    with patch(failing_lookup, side_effect=RuntimeError('db down')):
        response = _post(author['id'])
    assert response.status_code == 500
    assert response.get_json()['code'] == 'clinic_ingest_failed'
    assert _dictations(author['id']) == []
    with app.app_context():
        assert Recording.query.filter_by(user_id=author['id']).count() == 0


def test_time_source_recording_time_leads_and_fallback_is_marked(clinic_on, originals, author):
    _post(author['id'], client_upload_id='cu-t1', meeting_date='2026-03-02T08:15:00Z')
    _post(author['id'], content=OTHER, client_upload_id='cu-t2')
    with app.app_context():
        by_ref = {o.origin_ref.rsplit('time=', 1)[1]: o for o in ClinicOriginal.query.all()
                  if o.dictation_id in {d.id for d in _dictations(author['id'])}}
        assert set(by_ref) == {'recording', 'upload'}
        assert by_ref['recording'].created_at.replace(tzinfo=None).isoformat() == '2026-03-02T08:15:00'
        entry = {e.row['dictation_id']: e for e in worklist_entries.load_entries(author['id'])}
        assert entry[by_ref['recording'].dictation_id].row['created_at'].startswith('2026-03-02T08:15:00')


def test_file_last_modified_alone_is_marked_as_file_time(clinic_on, originals, author):
    # 2026-03-02T08:15:00Z in milliseconds
    _post(author['id'], client_upload_id='cu-f1', file_last_modified='1772439300000')
    with app.app_context():
        refs = [o.origin_ref for o in ClinicOriginal.query.all()
                if o.dictation_id in {d.id for d in _dictations(author['id'])}]
        assert len(refs) == 1 and refs[0].endswith(':time=file')


def test_cancel_during_request_leaves_no_dictation(clinic_on, originals, author):
    with patch('src.services.upload_cancel.register_recording', return_value=True):
        response = _post(author['id'], client_upload_id='cu-cancel-1')
    assert response.status_code == 409
    assert _dictations(author['id']) == []


def test_upload_creates_dictation_without_legacy_mode_flag(clinic_off, originals, author):
    response = _post(author['id'])
    assert response.status_code == 202, response.get_data(as_text=True)
    assert len(_dictations(author['id'])) == 1
