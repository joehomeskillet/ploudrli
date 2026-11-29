"""Shared ingestion regressions through web uploads and direct replay."""

import io
import json
import os
import uuid
from contextlib import contextmanager
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
from flask import make_response
from werkzeug.datastructures import FileStorage, MultiDict

from src.api.recordings import ingest_uploaded_recording
from src.app import app, db
from src.models import ProcessingJob, Recording, User, WebhookDelivery
from src.utils.ffprobe import FFProbeError
from tests.clinic.clinic_support import drop_clinic_intake, join_author_pool, not_dictation_anchor


@pytest.fixture(autouse=True)
def _disable_csrf_for_test_sessions(monkeypatch):
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", False)


class _StoredObject:
    def __init__(self, locator):
        self.locator = locator


class _Storage:
    def __init__(self, staging_dir):
        self.staging_dir = staging_dir
        self.uploaded = []

    def get_staging_dir(self):
        os.makedirs(self.staging_dir, exist_ok=True)
        return self.staging_dir

    def build_recording_key(self, original_filename, recording_id=None, *, now=None):
        return f"recordings/test/{recording_id}/{original_filename}"

    def upload_local_file(self, local_path, key, *, content_type=None, delete_source=False):
        self.uploaded.append((local_path, key))
        return _StoredObject(f"local://{key}")

    @contextmanager
    def materialize(self, locator):
        """The clinic intake hashes the stored file; serve it from the unmoved staging path."""
        path = next(p for p, key in reversed(self.uploaded) if f"local://{key}" == locator)
        yield MagicMock(local_path=path)


def _user(prefix):
    suffix = uuid.uuid4().hex[:8]
    user = User(
        username=f"{prefix[:11]}_{suffix}",
        email=f"{prefix}_{suffix}@local.test",
        password="x",
    )
    db.session.add(user)
    db.session.commit()
    join_author_pool(user.id)  # clinic intake (SA-31): web uploads need an author pool
    return user


def _login(client, user):
    with client.session_transaction() as session:
        session["_user_id"] = str(user.id)
        session["_fresh"] = True


def _cleanup_user(user):
    drop_clinic_intake([user.id])
    ProcessingJob.query.filter_by(user_id=user.id).delete(synchronize_session=False)
    Recording.query.filter_by(user_id=user.id).delete(synchronize_session=False)
    db.session.delete(user)
    db.session.commit()


@contextmanager
def _upload_mocks(staging_dir):
    storage = _Storage(staging_dir)

    def convert(filepath, **kwargs):
        result = MagicMock()
        result.output_path = filepath
        result.was_converted = False
        result.was_compressed = False
        result.original_codec = "aac"
        result.final_codec = "aac"
        result.size_reduction_percent = 0
        return result

    def enqueue(**kwargs):
        job = ProcessingJob(
            user_id=kwargs["user_id"],
            recording_id=kwargs["recording_id"],
            job_type=kwargs["job_type"],
            status="completed",
            params=json.dumps(kwargs.get("params") or {}),
            is_new_upload=kwargs.get("is_new_upload", False),
        )
        db.session.add(job)
        db.session.commit()
        return job.id

    before = {row.id for row in WebhookDelivery.query.all()}
    try:
        with patch("src.api.recordings.get_storage_service", return_value=storage), \
             patch("src.services.recording_ingestion.get_codec_info", return_value={"has_video": False, "audio_codec": "aac", "format_name": "mp4"}), \
             patch("src.services.recording_ingestion.convert_if_needed", side_effect=convert), \
             patch("src.services.recording_ingestion.get_duration", return_value=12.5), \
             patch("src.services.recording_ingestion.get_creation_date", return_value=None), \
             patch("src.services.job_queue.job_queue.enqueue", side_effect=enqueue) as enqueue_mock:
            yield storage, enqueue_mock
    finally:
        assert {row.id for row in WebhookDelivery.query.all()} == before


def _post(client, payload=b"audio-bytes", filename="voice.m4a", **fields):
    return client.post("/upload", data={"file": (io.BytesIO(payload), filename), **fields},
                       content_type="multipart/form-data")


def _replay_ingest(user, payload, filename="voice.m4a", **fields):
    with app.test_request_context("/upload", method="POST"):
        return make_response(ingest_uploaded_recording(
            owner=user, uploaded_file=FileStorage(stream=io.BytesIO(payload), filename=filename),
            form=MultiDict(fields), reuse_duplicate=True, success_status=200,
        ))


def test_identical_retry_reuses_recording_without_new_job_or_event(tmp_path):
    with app.app_context():
        user = _user("ingest_retry")
        try:
            with _upload_mocks(str(tmp_path)) as (storage, enqueue):
                first = _replay_ingest(user, payload=b"same-recording")
                second = _replay_ingest(user, payload=b"same-recording")

            assert first.status_code == 200
            assert second.status_code == 200
            first_payload = first.get_json()
            second_payload = second.get_json()
            assert first_payload["id"] == second_payload["id"]
            assert first_payload["idempotent_replay"] is False
            assert second_payload["idempotent_replay"] is True
            assert Recording.query.filter_by(user_id=user.id).filter(not_dictation_anchor()).count() == 1
            assert len(storage.uploaded) == 1
            assert enqueue.call_count == 1
        finally:
            _cleanup_user(user)


def test_failed_replay_job_recovery_cleans_retry_staging_file(tmp_path):
    with app.app_context():
        user = _user("ingest_recovery_cleanup")
        try:
            with _upload_mocks(str(tmp_path)) as (_, enqueue):
                first = _replay_ingest(user, payload=b"recovery-audio")
                recording = db.session.get(Recording, first.get_json()["id"])
                ProcessingJob.query.filter_by(recording_id=recording.id).delete()
                recording.status = "PENDING"
                db.session.commit()

                for name in os.listdir(tmp_path):
                    os.remove(os.path.join(tmp_path, name))

                enqueue.side_effect = RuntimeError("queue unavailable")
                replay = _replay_ingest(user, payload=b"recovery-audio")

            assert replay.status_code == 500
            assert os.listdir(tmp_path) == []
        finally:
            _cleanup_user(user)


def test_same_bytes_with_different_metadata_are_distinct_recordings(tmp_path):
    with app.app_context():
        user = _user("ingest_distinct")
        try:
            with _upload_mocks(str(tmp_path)):
                first = _replay_ingest(
                    user,
                    payload=b"same-audio",
                    filename="first.m4a",
                    notes="First occurrence",
                    meeting_date="2023-11-14T22:13:20Z",
                )
                second = _replay_ingest(
                    user,
                    payload=b"same-audio",
                    filename="second.m4a",
                    notes="Second occurrence",
                    meeting_date="2023-11-14T23:13:20Z",
                )
            assert first.get_json()["id"] != second.get_json()["id"]
            assert Recording.query.filter_by(user_id=user.id).filter(not_dictation_anchor()).count() == 2
        finally:
            _cleanup_user(user)


def test_same_bytes_are_independent_between_users(tmp_path):
    with app.app_context():
        first_user = _user("ingest_first")
        second_user = _user("ingest_second")
        try:
            with _upload_mocks(str(tmp_path)):
                first = _replay_ingest(first_user, payload=b"shared-bytes")
                second = _replay_ingest(second_user, payload=b"shared-bytes")
            assert first.get_json()["id"] != second.get_json()["id"]
            assert Recording.query.filter_by(user_id=first_user.id).filter(not_dictation_anchor()).count() == 1
            assert Recording.query.filter_by(user_id=second_user.id).filter(not_dictation_anchor()).count() == 1
        finally:
            _cleanup_user(first_user)
            _cleanup_user(second_user)


def test_unprobeable_video_named_upload_uses_audio_limit_and_cleans_staging(tmp_path):
    with app.app_context():
        user = _user("ingest_unprobeable")
        client = app.test_client()
        _login(client, user)
        storage = _Storage(str(tmp_path))

        def setting(name, default=None):
            if name == "max_file_size_mb":
                return 1
            if name == "max_audio_only_video_size_mb":
                return 4
            return default

        try:
            with patch("src.api.recordings.get_storage_service", return_value=storage), \
                 patch("src.api.recordings.SystemSetting.get_setting", side_effect=setting), \
                 patch("src.services.recording_ingestion.get_codec_info", side_effect=FFProbeError("unprobeable")), \
                 patch("src.api.recordings.chunking_service", None):
                response = _post(
                    client,
                    payload=b"x" * (2 * 1024 * 1024),
                    filename="not-really-video.mp4",
                )

            assert response.status_code == 413
            assert list(tmp_path.iterdir()) == []
            assert Recording.query.filter_by(user_id=user.id).filter(not_dictation_anchor()).count() == 0
        finally:
            _cleanup_user(user)


def test_normal_web_upload_still_returns_202(tmp_path):
    with app.app_context():
        user = _user("ingest_web")
        client = app.test_client()
        _login(client, user)
        try:
            with _upload_mocks(str(tmp_path)) as (storage, enqueue):
                response = _post(client, payload=b"normal-upload", filename="Interview_One.m4a",
                                 notes="Recorded through the receiver", file_last_modified="1700000000000",
                                 duration="999999")
            assert response.status_code == 202
            payload = response.get_json()
            assert "idempotent_replay" not in payload
            recording = db.session.get(Recording, payload["id"])
            assert recording.user_id == user.id
            assert recording.original_filename == "Interview_One.m4a"
            assert recording.notes == "Recorded through the receiver"
            assert recording.meeting_date == datetime(2023, 11, 14, 22, 13, 20)
            assert recording.audio_duration_seconds == 12.5
            assert recording.processing_source == "upload"
            assert len(storage.uploaded) == 1
            assert enqueue.call_count == 1
        finally:
            _cleanup_user(user)


_FFMPEG_FAILURE = (
    "Compression of x_voice.m4a to mp3 failed: ffmpeg version n8.1.3 configuration: --enable-gpl\n"
    "Error opening input file /data/uploads/_staging/x_voice.m4a.\n"
    "Error opening input files: Invalid data found when processing input"
)


def test_undecodable_upload_returns_400_without_ffmpeg_details(tmp_path):
    from src.utils.ffmpeg_utils import FFmpegError
    with app.app_context():
        user = _user("ingest_undecodable")
        client = app.test_client()
        _login(client, user)
        try:
            with _upload_mocks(str(tmp_path)) as (_, enqueue), \
                 patch("src.services.recording_ingestion.get_codec_info", side_effect=FFProbeError("unprobeable")), \
                 patch("src.services.recording_ingestion.convert_if_needed", side_effect=FFmpegError(_FFMPEG_FAILURE)):
                response = _post(client, payload=b"This is not audio.\n")

            assert response.status_code == 400
            assert response.get_json()["code"] == "audio_decode_failed"
            text = response.get_data(as_text=True).lower()
            assert "ffmpeg" not in text and "_staging" not in text and str(tmp_path).lower() not in text
            assert list(tmp_path.iterdir()) == []
            assert enqueue.call_count == 0
            assert Recording.query.filter_by(user_id=user.id).filter(not_dictation_anchor()).count() == 0
        finally:
            _cleanup_user(user)


def test_empty_upload_returns_400_before_conversion(tmp_path):
    with app.app_context():
        user = _user("ingest_empty")
        client = app.test_client()
        _login(client, user)
        try:
            with _upload_mocks(str(tmp_path)), \
                 patch("src.services.recording_ingestion.convert_if_needed") as convert:
                response = _post(client, payload=b"")

            assert response.status_code == 400
            assert response.get_json()["code"] == "empty_file"
            assert convert.call_count == 0
            assert list(tmp_path.iterdir()) == []
            assert Recording.query.filter_by(user_id=user.id).filter(not_dictation_anchor()).count() == 0
        finally:
            _cleanup_user(user)
