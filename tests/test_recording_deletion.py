"""Retired web deletion, API deletion, and preserving retention archival.

API v1 used to join UPLOAD_FOLDER with the storage locator, which never
matches a locator such as local://recordings/..., so the media stayed on
disk; it also left processing jobs behind. Manual deletion uses
delete_recording_completely(). Retention preserves the recording, media,
speaker snippets and processing jobs with mandatory archival evidence.
"""

import json
import os
import sys
import uuid
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app, db
from src.models import User, Recording, Speaker
from src.models.processing_job import ProcessingJob
from src.models.speaker_snippet import SpeakerSnippet
from tests.clinic.clinic_support import csrf_header, login as session_client

app.config["WTF_CSRF_ENABLED"] = False


@pytest.fixture
def ctx():
    with app.app_context():
        yield


def _user():
    suffix = uuid.uuid4().hex[:8]
    u = User(username=f"del_{suffix}", email=f"del_{suffix}@local.test", password="x")
    db.session.add(u)
    db.session.commit()
    return u


def _rec_with_children(user, created_days_ago=0):
    rec = Recording(user_id=user.id, title="t", status="COMPLETED",
                    audio_path="local://recordings/2026/09/x.webm", original_filename="x.webm",
                    transcription=json.dumps([{"speaker": "Ana", "sentence": "hello there", "start_time": 0, "end_time": 1}]),
                    created_at=datetime.utcnow() - timedelta(days=created_days_ago))
    db.session.add(rec)
    db.session.commit()
    spk = Speaker(name=f"Ana_{uuid.uuid4().hex[:4]}", user_id=user.id)
    db.session.add(spk)
    db.session.commit()
    db.session.add(SpeakerSnippet(speaker_id=spk.id, recording_id=rec.id, segment_index=0, text_snippet="hello there"))
    db.session.add(ProcessingJob(user_id=user.id, recording_id=rec.id, job_type="summarize", status="completed"))
    db.session.commit()
    return rec


def _gone(rec_id):
    db.session.expire_all()
    return (db.session.get(Recording, rec_id) is None
            and SpeakerSnippet.query.filter_by(recording_id=rec_id).count() == 0
            and ProcessingJob.query.filter_by(recording_id=rec_id).count() == 0)


def _storage():
    storage = MagicMock()
    storage.exists.return_value = True
    return storage


def test_api_v1_delete_is_refused_and_keeps_media_and_children(ctx):
    """The hard delete is locked (clinical_user_hard_delete): nothing is removed."""
    user = _user()
    rec = _rec_with_children(user)
    storage = _storage()
    with patch("src.services.storage.get_storage_service", return_value=storage):
        r = session_client(user.id).delete(f'/api/v1/recordings/{rec.id}')
    assert r.status_code == 403, r.get_data(as_text=True)
    assert r.get_json()['code'] == 'clinic_feature_disabled'
    assert r.get_json()['feature'] == 'clinical_user_hard_delete'
    storage.delete.assert_not_called()
    db.session.expire_all()
    assert db.session.get(Recording, rec.id) is not None
    assert SpeakerSnippet.query.filter_by(recording_id=rec.id).count() > 0
    assert ProcessingJob.query.filter_by(recording_id=rec.id).count() > 0


@pytest.mark.parametrize(('endpoint', 'method', 'path'), [
    ('delete_recording', 'DELETE', '/recording/{id}'),
    ('delete_recording_audio', 'POST', '/recording/{id}/delete_audio'),
    ('bulk_delete_recordings', 'DELETE', '/api/recordings/bulk'),
])
def test_web_destructive_routes_are_absent(ctx, monkeypatch, endpoint, method, path):
    monkeypatch.setitem(app.config, 'WTF_CSRF_ENABLED', True)
    user = _user()
    rec = _rec_with_children(user)
    rec_id = rec.id
    client = session_client(user.id)
    headers = csrf_header(client)
    storage = _storage()
    with patch('src.api.recordings.get_storage_service', return_value=storage), \
         patch('src.services.retention.get_storage_service', return_value=storage):
        response = client.open(path.format(id=rec_id), method=method, headers=headers,
                               json={'recording_ids': [rec_id]})
    assert response.status_code == 404
    assert f'recordings.{endpoint}' not in app.view_functions
    storage.delete.assert_not_called()
    db.session.refresh(rec)
    assert rec.audio_path == 'local://recordings/2026/09/x.webm'
    assert rec.audio_deleted_at is None
    assert SpeakerSnippet.query.filter_by(recording_id=rec_id).count() == 1
    assert ProcessingJob.query.filter_by(recording_id=rec_id).count() == 1


def test_retention_preserves_recordings_with_snippets_without_clinical_release(ctx):
    # SA-26: retention counts from the clinical release (src/clinic/retention_eligibility.py)
    # and fails closed without one. Archival of released dictations is covered in
    # tests/clinic/test_wfb_finished_retention.py and tests/clinic/test_archive.py.
    from src.services import retention
    user = _user()
    rec = _rec_with_children(user, created_days_ago=400)
    storage = _storage()
    with patch.object(retention, "ENABLE_AUTO_DELETION", True), \
         patch.object(retention, "GLOBAL_RETENTION_DAYS", 30), \
         patch.object(retention, "DELETION_MODE", "full_recording"), \
         patch("src.services.storage.get_storage_service", return_value=storage):
        stats = retention.process_auto_deletion()
    assert stats['errors'] == 0, stats
    from src.clinic.models import ClinicArchiveEvent
    db.session.refresh(rec)
    assert rec.retention_archived_at is None
    assert rec.audio_deleted_at is None
    assert SpeakerSnippet.query.filter_by(recording_id=rec.id).count() == 1
    assert ProcessingJob.query.filter_by(recording_id=rec.id).count() == 1
    assert ClinicArchiveEvent.query.filter_by(recording_id=rec.id).count() == 0
    storage.delete.assert_not_called()
