"""Audit log: access to a recording, changes and deletion, on the web routes
and on API v1.

Each action writes its event once, a repeated read is written once per time
bucket, a refused read of an existing recording is written as denied, and no
title, file name, transcript, note or summary reaches a row.
"""

import json
import os
import struct
import uuid
import wave
from contextlib import contextmanager
from unittest import mock

import pytest

from tests.audit_log_support import (  # noqa: E402
    anonymous_client, app, audit, client_for, db, make_recording, make_user,
    max_id, names, remove_users, reset_audit_settings, rows_after, set_setting,
)
from src.models import AuditEvent, ProcessingJob, Recording, SystemSetting  # noqa: E402

app.config['WTF_CSRF_ENABLED'] = False
app.config['TESTING'] = True

SENTINEL = 'SENTINELCONTENT'


@pytest.fixture(autouse=True)
def created():
    with app.app_context():
        reset_audit_settings()
        audit.flush()
        audit.reset_memory()
        users = []
        yield users
        audit.flush()
        db.session.rollback()
        remove_users(users)


def _wav(tmp_path):
    path = tmp_path / f'{uuid.uuid4().hex}.wav'
    with wave.open(str(path), 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(8000)
        out.writeframes(struct.pack('<h', 0) * 8000)
    return str(path)


def _dump(rows):
    return json.dumps([r.to_dict() for r in rows])


@contextmanager
def own_grant(*actions):
    """Clinic setup: grant the caller these actions on their own recordings."""
    from src.clinic import policy

    def provider(_user_id):
        return [policy.Grant('own', frozenset(actions))]

    policy.register_grant_provider(provider)
    try:
        yield
    finally:
        policy._grant_providers.remove(provider)


def _locked(resp, feature):
    """The clinic feature-lock refusal, answered before the handler runs."""
    return resp.status_code == 403 and resp.get_json() == {
        'code': 'clinic_feature_disabled', 'error': 'clinic feature disabled', 'feature': feature}


# --- Views --------------------------------------------------------------------

def test_web_view_is_written_once_for_the_eight_refetches(created):
    owner = make_user(created)
    recording = make_recording(owner, title=SENTINEL, original_filename=f'{SENTINEL}.mp3',
                               notes=SENTINEL, summary=SENTINEL)
    client = client_for(owner)
    start = max_id()
    for _ in range(8):
        assert client.get(f'/api/recordings/{recording.id}').status_code == 200
    rows = rows_after(start)
    assert names(rows) == ['recording.viewed']
    row = rows[0]
    assert (row.recording_id, row.recording_owner_id, row.actor_user_id) == (recording.id, owner.id, owner.id)
    assert row.actor_kind == 'session' and row.outcome == 'success' and row.details is None
    assert row.event_group == 'access'
    assert SENTINEL not in _dump(rows)


def test_a_refused_view_of_an_existing_recording_matches_a_missing_one(created):
    # Clinic answer: the guard refuses a foreign recording before the handler,
    # with the same body as a missing one, and nothing is recorded as a view.
    owner = make_user(created)
    other = make_user(created, prefix='oth')
    recording = make_recording(owner)
    client = client_for(other)
    start = max_id()
    for _ in range(3):
        foreign = client.get(f'/api/recordings/{recording.id}')
        assert foreign.status_code == 404
    missing = client.get('/api/recordings/99999999')
    assert missing.status_code == 404
    assert foreign.get_json() == missing.get_json() == {'code': 'not_found', 'error': 'not found'}
    rows = rows_after(start)
    assert [r for r in rows if r.outcome == 'success'] == []


def test_views_off_drops_the_view_and_keeps_the_download(created, tmp_path):
    # The stock summary download is locked (stock_unversioned_export); the
    # download that stays is the original-file download with an audio_export grant.
    owner = make_user(created)
    recording = make_recording(owner, audio_path=_wav(tmp_path), mime_type='audio/wav')
    set_setting('audit_log_record_views', 'false')
    client = client_for(owner)
    start = max_id()
    assert client.get(f'/api/recordings/{recording.id}').status_code == 200
    with own_grant('audio_export'):
        resp = client.get(f'/audio/{recording.id}?download=true')
        assert resp.status_code == 200
        resp.close()
    assert names(rows_after(start)) == ['recording.media.downloaded']


# --- Media ----------------------------------------------------------------------

def test_fifty_range_requests_are_one_play_and_a_download_is_its_own_event(created, tmp_path):
    owner = make_user(created)
    recording = make_recording(owner, audio_path=_wav(tmp_path), mime_type='audio/wav',
                               original_filename=f'{SENTINEL}.wav', title=SENTINEL)
    client = client_for(owner)
    start = max_id()
    for i in range(50):
        resp = client.get(f'/audio/{recording.id}', headers={'Range': f'bytes={i * 10}-{i * 10 + 9}'})
        assert resp.status_code == 206, resp.status_code
        resp.close()
    # Clinic setup: original-file downloads need an explicit audio_export grant.
    with own_grant('audio_export'):
        for _ in range(2):
            resp = client.get(f'/audio/{recording.id}?download=true')
            assert resp.status_code == 200
            resp.close()
        resp = client.get(f'/api/v1/recordings/{recording.id}/audio')
        assert resp.status_code == 200
        resp.close()
    rows = rows_after(start)
    by_event = sorted((r.event, r.actor_kind) for r in rows if r.event.startswith('recording.'))
    assert by_event == [('recording.media.downloaded', 'session'), ('recording.media.played', 'session')]
    assert all(r.details is None for r in rows if r.event.startswith('recording.'))
    assert SENTINEL not in _dump(rows)


def test_a_refused_play_serves_nothing(created, tmp_path):
    # Clinic answer: the guard refuses before the media handler runs.
    owner = make_user(created)
    other = make_user(created, prefix='oth')
    recording = make_recording(owner, audio_path=_wav(tmp_path), mime_type='audio/wav')
    start = max_id()
    resp = client_for(other).get(f'/audio/{recording.id}')
    assert resp.status_code == 404
    assert resp.get_json() == {'code': 'not_found', 'error': 'not found'}
    rows = rows_after(start)
    assert [r for r in rows if r.outcome == 'success'] == []


# --- Downloads --------------------------------------------------------------------

def test_stock_downloads_are_locked_and_write_no_download_row(created):
    # Clinic answer: the stock unversioned downloads are locked
    # (stock_unversioned_export) before the handler runs, for the owner and for
    # everyone else, so no recording.downloaded row is written.
    owner = make_user(created)
    recording = make_recording(owner, title=SENTINEL)
    client = client_for(owner)
    lock = 'stock_unversioned_export'
    start = max_id()
    assert _locked(client.get(f'/recording/{recording.id}/download/transcript?format={SENTINEL}'), lock)
    assert _locked(client.get(f'/recording/{recording.id}/download/transcript?format=md'), lock)
    assert _locked(client.get(f'/recording/{recording.id}/download/summary'), lock)
    assert _locked(client.get(f'/recording/{recording.id}/download/summary?format=md'), lock)
    assert _locked(client.get(f'/recording/{recording.id}/download/notes'), lock)
    rows = rows_after(start, 'recording.downloaded')
    assert rows == []
    assert SENTINEL not in _dump(rows_after(start))
    other = make_user(created, prefix='oth')
    start = max_id()
    assert _locked(client_for(other).get(f'/recording/{recording.id}/download/summary'), lock)
    rows = rows_after(start)
    assert [(r.event, r.outcome) for r in rows if r.event == 'recording.downloaded'] == []


# --- API v1 reads -------------------------------------------------------------------

def test_api_reads_record_the_session_and_the_part(created):
    owner = make_user(created)
    recording = make_recording(owner, title=SENTINEL, notes=SENTINEL)
    client = client_for(owner)
    start = max_id()
    paths = ['', '/transcript', '/transcript?format=text', '/summary', '/notes', '/speakers']
    for path in paths + paths:
        resp = client.get(f'/api/v1/recordings/{recording.id}{path}')
        assert resp.status_code == 200, (path, resp.status_code, resp.data[:200])
    rows = rows_after(start)
    assert sorted((r.event, (r.details or {}).get('part')) for r in rows) == [
        ('recording.content.read', 'notes'),
        ('recording.content.read', 'speakers'), ('recording.content.read', 'summary'),
        ('recording.content.read', 'transcript'), ('recording.viewed', None)]
    assert all(r.actor_kind == 'session' and r.actor_token_id is None for r in rows)
    assert all(r.actor_user_id == owner.id and r.recording_owner_id == owner.id for r in rows)
    assert SENTINEL not in _dump(rows)


def test_an_api_read_of_another_users_recording_is_refused(created):
    # Clinic answer: the guard refuses before the API handler runs.
    owner = make_user(created)
    other = make_user(created, prefix='oth')
    recording = make_recording(owner)
    start = max_id()
    resp = client_for(other).get(f'/api/v1/recordings/{recording.id}/transcript')
    assert resp.status_code == 404
    assert resp.get_json() == {'code': 'not_found', 'error': 'not found'}
    rows = rows_after(start)
    assert [r for r in rows if r.outcome == 'success'] == []


# --- Changes ------------------------------------------------------------------------

def test_web_edits_record_the_field_names_only(created):
    owner = make_user(created)
    recording = make_recording(owner)
    client = client_for(owner)
    start = max_id()
    resp = client.post('/save', json={'id': recording.id, 'title': SENTINEL, 'notes': SENTINEL,
                                      'summary': SENTINEL, 'is_inbox': False})
    assert resp.status_code == 200, resp.data[:200]
    # A change of the personal state only is not an edit.
    assert client.post('/save', json={'id': recording.id, 'is_inbox': True}).status_code == 200
    resp = client.post(f'/recording/{recording.id}/update_transcription', json={'transcription': SENTINEL})
    assert resp.status_code == 200
    resp = client.post(f'/api/recordings/{recording.id}/toggle_deletion_exempt')
    assert resp.status_code == 200
    rows = rows_after(start)
    assert names(rows) == ['recording.edited'] * 3
    assert [r.details for r in rows] == [{'fields': ['notes', 'summary', 'title']}, {'fields': ['transcript']},
                                         {'fields': ['deletion_exempt']}]
    assert all(r.event_group == 'change' and r.recording_owner_id == owner.id for r in rows)
    assert SENTINEL not in _dump(rows)


def test_api_edits(created):
    owner = make_user(created)
    recording = make_recording(owner)
    client = client_for(owner)
    start = max_id()
    base = f'/api/v1/recordings/{recording.id}'
    assert client.patch(base, json={'title': SENTINEL, 'participants': SENTINEL}).status_code == 200
    assert client.put(base + '/notes', json={'notes': SENTINEL}).status_code == 200
    assert client.put(base + '/summary', json={'summary': SENTINEL}).status_code == 200
    rows = rows_after(start, 'recording.edited')
    assert [r.details for r in rows] == [{'fields': ['participants', 'title']}, {'fields': ['notes']},
                                         {'fields': ['summary']}]
    assert all(r.actor_user_id == owner.id and r.actor_token_id is None for r in rows)
    assert SENTINEL not in _dump(rows_after(start))


def test_an_edit_that_is_rolled_back_leaves_no_row(created):
    owner = make_user(created)
    recording = make_recording(owner)
    client = client_for(owner)
    start = max_id()
    real_commit = db.session.commit
    calls = {'n': 0}

    def failing_commit():
        calls['n'] += 1
        raise RuntimeError('database went away')

    with mock.patch.object(db.session, 'commit', side_effect=failing_commit):
        resp = client.post(f'/recording/{recording.id}/update_transcription', json={'transcription': 'x'})
    assert resp.status_code == 500 and calls['n'] >= 1
    db.session.commit = real_commit
    assert rows_after(start, 'recording.edited') == []


# --- Deletion -------------------------------------------------------------------------

def test_api_deletion_is_refused_and_the_rows_survive(created):
    # Clinic answer: a user hard delete is locked (clinical_user_hard_delete).
    owner = make_user(created)
    recording = make_recording(owner, title=SENTINEL)
    recording_id = recording.id
    client = client_for(owner)
    assert client.get(f'/api/recordings/{recording_id}').status_code == 200
    start = max_id()
    assert _locked(client.delete(f'/api/v1/recordings/{recording_id}'), 'clinical_user_hard_delete')
    rows = rows_after(start, 'recording.deleted')
    assert rows == []
    assert db.session.get(Recording, recording_id) is not None
    # The view before the refused deletion is still there.
    assert AuditEvent.query.filter_by(event='recording.viewed', recording_id=recording_id).count() >= 1
    assert SENTINEL not in _dump(rows)


def test_account_deletion_refusal_preserves_content_and_audit_rows(created):
    admin = make_user(created, prefix='adm', is_admin=True)
    user = make_user(created)
    recording = make_recording(user)
    user_id, recording_id = user.id, recording.id
    assert client_for(user).get(f'/api/recordings/{recording_id}').status_code == 200
    start = max_id()
    viewed = rows_after(0, 'recording.viewed', recording_id=recording_id, actor_user_id=user_id)
    assert viewed
    resp = client_for(admin).delete(f'/admin/users/{user_id}')
    assert resp.status_code == 403, resp.data[:300]
    # The guard's lock answers before the handler's disable_instead refusal.
    assert resp.json['code'] == 'clinic_feature_disabled'
    assert resp.json['feature'] == 'clinical_user_hard_delete'
    assert rows_after(start, 'recording.deleted') == []
    assert db.session.get(Recording, recording_id).user_id == user_id
    assert db.session.get(AuditEvent, viewed[-1].id) is not None


def test_retention_deletion_is_a_system_event(created):
    from src.services.recording_deletion import delete_recording_completely
    owner = make_user(created)
    recording = make_recording(owner)
    recording_id = recording.id
    start = max_id()
    delete_recording_completely(recording, reason='retention')
    rows = rows_after(start, 'recording.deleted')
    assert [(r.recording_id, r.actor_kind, r.actor_user_id, r.details, r.ip) for r in rows] == [
        (recording_id, 'system', None, {'reason': 'retention'}, None)]


def test_audio_deletion(created, tmp_path):
    from src.services.retention import remove_recording_audio
    owner = make_user(created)
    recording = make_recording(owner, audio_path=_wav(tmp_path))
    kept = make_recording(owner, audio_path=_wav(tmp_path))
    client = client_for(owner)
    start = max_id()
    # Clinic answer: a user's audio deletion is locked (clinical_user_hard_delete);
    # the retention path still removes audio and records a system event.
    assert _locked(client.post(f'/api/v1/recordings/{recording.id}/delete-audio'), 'clinical_user_hard_delete')
    remove_recording_audio(db.session.get(Recording, kept.id), reason='retention')
    rows = rows_after(start, 'recording.audio.deleted')
    assert [(r.recording_id, r.details, r.actor_kind) for r in rows] == [
        (kept.id, {'reason': 'retention'}, 'system')]


# --- Reprocessing and job cancel ------------------------------------------------------

def test_reprocessing_and_cancel(created, tmp_path):
    from src.services import reprocessing
    from src.services.job_cancel import cancel_job
    owner = make_user(created)
    recording = make_recording(owner, audio_path=_wav(tmp_path))
    start = max_id()
    with app.test_request_context('/x'):
        from flask_login import login_user
        login_user(owner)
        job_id = reprocessing.queue_summary_reprocess(recording, owner)
        assert cancel_job(job_id) == 'removed'
        reprocessing.queue_transcription_reprocess(db.session.get(Recording, recording.id), owner)
    rows = rows_after(start)
    wanted = [r for r in rows if r.event in ('recording.reprocessed', 'recording.job.canceled')]
    assert [(r.event, r.details) for r in wanted] == [
        ('recording.reprocessed', {'kind': 'summary'}),
        ('recording.job.canceled', {'kind': 'reprocess_summary'}),
        ('recording.reprocessed', {'kind': 'transcription'})]
    assert all(r.recording_id == recording.id and r.recording_owner_id == owner.id for r in wanted)
    assert all(r.actor_user_id == owner.id for r in wanted)
    ProcessingJob.query.filter_by(recording_id=recording.id).delete()
    db.session.commit()
