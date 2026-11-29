"""Characterization of the other ingestion entry points (D556 step 0).

Sliced upload finalization and direct calls that exercise the
options only callers pass (prepare, on_conflict, reuse_duplicate,
enforce_upload_limits, success_status). Each case is a
representative subset of the POST /upload matrix in
test_ingestion_characterization_upload.py, chosen for what the entry point
does on its own. Expected observations are pinned in
tests/fixtures/ingestion_characterization.json.

SHARED-DB: every case uses its own owner and removes what it created.
"""

import io

import pytest
from flask import jsonify
from werkzeug.datastructures import FileStorage, MultiDict

from src.app import app
from src.database import db
from src.models import Recording, RecordingSession
from tests.ingestion_char_support import check, knobs, media, needs_ffmpeg, world  # noqa: F401

pytestmark = needs_ffmpeg

DEFERRED = {"convert_workers": 1}
ONE = {"max_mb": 1, "video_mb": 4}


# --- sliced upload ---------------------------------------------------------------

SLICE = 16 * 1024


def _sliced(world, payload, filename, mime, form=None):
    world.sent(payload)
    opened = world.client.post("/upload/session", json={"filename": filename, "mime_type": mime,
                                                        "total_bytes": len(payload)})
    assert opened.status_code == 201, opened.get_data(as_text=True)
    sid = opened.get_json()["session_id"]
    for index, start in enumerate(range(0, len(payload), SLICE), start=1):
        r = world.client.post(f"/upload/session/{sid}/chunks/{index}", data=payload[start:start + SLICE],
                              content_type="application/octet-stream")
        assert r.status_code == 204, r.get_data(as_text=True)
    resp = world.client.post(f"/upload/session/{sid}/finalize-upload", data=dict(form or {}),
                             content_type="multipart/form-data")
    return sid, resp


def _session_state(world, sid):
    db.session.expire_all()
    s = db.session.get(RecordingSession, sid)
    from src.api.recording_sessions import _session_dir
    import os
    return {"status": s.status, "error": s.error_message,
            "finalized_recording": world.norm(s.finalized_recording_id, "finalized_recording_id"),
            "slices_dir_exists": os.path.isdir(_session_dir(sid))}


@pytest.mark.parametrize("mode", ["inline", "deferred"])
def test_sliced_upload(world, media, mode):
    tag = world.tag("sliced")
    with knobs(**(DEFERRED if mode == "deferred" else {})):
        sid, resp = _sliced(world, media["mp4_av"], "talk.mp4", "video/mp4",
                            {"title": "Sliced talk", "tag_ids[0]": str(tag.id)})
        replay = world.client.post(f"/upload/session/{sid}/finalize-upload", data={},
                                   content_type="multipart/form-data")
    check(f"sliced/{mode}/mp4-with-audio", world.observe(resp, replay, extra={
        "session": _session_state(world, sid)}))


@pytest.mark.parametrize("key, filename, mime", [("random", "junk.mp3", "audio/mpeg"),
                                                 ("big_wav", "big.wav", "audio/wav")])
def test_sliced_upload_refused(world, media, key, filename, mime):
    with knobs(**ONE):
        sid, resp = _sliced(world, media[key], filename, mime)
    check(f"sliced/refused/{key}", world.observe(resp, extra={"session": _session_state(world, sid)}))


# --- direct calls: the options only callers pass ---------------------------------

def _ingest(world, payload, filename, form=None, **kwargs):
    from src.api.recordings import ingest_uploaded_recording
    with app.test_request_context("/upload", method="POST"):
        result = ingest_uploaded_recording(
            owner=world.user,
            uploaded_file=FileStorage(stream=io.BytesIO(world.sent(payload)), filename=filename),
            form=MultiDict(form or {}), **kwargs)
    return result


def test_direct_prepare_runs_before_the_first_commit(world, media):
    seen = []

    def prepare(recording):
        seen.append({"has_id": recording.id is not None, "audio_path": recording.audio_path,
                     "title": recording.title, "status": recording.status,
                     "visible_to_a_session_query": Recording.query.filter_by(id=recording.id).count() == 1})
        recording.participants = "From prepare"
        recording.title = "Prepared title"

    with knobs():
        resp = _ingest(world, media["wav"], "direct.wav", prepare=prepare,
                       original_filename="renamed.wav", processing_source="custom", success_status=201)
    check("direct/prepare", world.observe(resp, extra={"prepare_saw": seen}))


@pytest.mark.parametrize("answer", ["replay", "none"])
def test_direct_on_conflict(world, media, answer):
    """A unique index hit at commit is answered by on_conflict(), or with a 500."""
    with knobs():
        first = _ingest(world, media["wav"], "first.wav",
                        prepare=lambda r: setattr(r, "upload_idempotency_key", "dup"))
        calls = []

        def on_conflict():
            calls.append(Recording.query.filter_by(user_id=world.uid).count())
            return (jsonify({"answered_by": "on_conflict"}), 409) if answer == "replay" else None

        second = _ingest(world, media["mp3"], "second.mp3",
                         prepare=lambda r: setattr(r, "upload_idempotency_key", "dup"),
                         on_conflict=on_conflict)
    check(f"direct/on-conflict/{answer}", world.observe(first, second, extra={
        "on_conflict_saw_recordings": calls}))


@pytest.mark.parametrize("enforce", [True, False])
def test_direct_upload_limits(world, media, enforce):
    """Request ceiling and max_file_size_mb inside ingestion, and enforce_upload_limits=False."""
    with knobs(**ONE, max_content=1024 * 1024):
        over_both = _ingest(world, media["big_wav"], "big.wav", enforce_upload_limits=enforce)
    with knobs(**ONE):
        video = _ingest(world, media["long_audio_mkv"], "long.mkv", enforce_upload_limits=enforce)
    check(f"direct/upload-limits/{'enforced' if enforce else 'not-enforced'}",
          world.observe(over_both, video))


def test_direct_reuse_duplicate_with_meeting_date(world, media):
    form = {"meeting_date": "2024-03-15T09:30:00Z", "notes": "n"}
    with knobs():
        first = _ingest(world, media["wav"], "a.wav", form, reuse_duplicate=True, success_status=200)
        same = _ingest(world, media["wav"], "a.wav", form, reuse_duplicate=True, success_status=200)
        other_date = _ingest(world, media["wav"], "a.wav", {**form, "meeting_date": "2024-03-16T09:30:00Z"},
                             reuse_duplicate=True, success_status=200)
        other_name = _ingest(world, media["wav"], "b.wav", form, reuse_duplicate=True, success_status=200)
    check("direct/reuse-duplicate-meeting-date", world.observe(first, same, other_date, other_name))
