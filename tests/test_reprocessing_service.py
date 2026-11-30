"""One way to reprocess, whichever route asks (#412 audit P8, P9).

API v1 transcribe and summarize, the v1 batch and the web bulk action now use
the same service as the web reprocess buttons: the same checks (audio present,
not already processing, a usable transcript, an LLM client), the same clearing
of old transcript and summary, and the same job parameters.

SHARED-DB: users, recordings and tokens are removed afterwards.
"""

import os
import secrets
import sys
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app, db
from src.models import Recording, User
from src.services.job_queue import job_queue
from tests.clinic.clinic_support import csrf_header, login as session_client

TRANSCRIPT = "Speaker 1: We agreed to move the launch to next quarter."


@pytest.fixture(autouse=True)
def _local_text_model(monkeypatch):
    # Ploudrli offers summaries (generative_summary) only against a local text
    # model (src/clinic/config.py LOCAL_MODEL_FEATURES).
    monkeypatch.setenv("TEXT_MODEL_BASE_URL", "http://127.0.0.1:1/v1")
    monkeypatch.delenv("TRANSLATION_MODEL_BASE_URL", raising=False)


@pytest.fixture
def world():
    with app.app_context():
        n = f"reproc_{secrets.token_hex(4)}"
        u = User(username=n, email=f"{n}@local.test", password="x")
        db.session.add(u)
        db.session.commit()
        r = Recording(user_id=u.id, title="Sync", status="COMPLETED", original_filename="s.wav",
                      audio_path="local://s.wav", transcription=TRANSCRIPT, summary="Old summary")
        db.session.add(r)
        db.session.commit()
        ids = dict(user=u.id, rec=r.id)
    yield ids
    with app.app_context():
        for model, key in ((Recording, "rec"), (User, "user")):
            obj = db.session.get(model, ids[key])
            if obj is not None:
                db.session.delete(obj)
        db.session.commit()


def _storage(exists=True):
    s = MagicMock()
    s.exists.return_value = exists
    return patch("src.services.storage.get_storage_service", return_value=s)


def _post(uid, path, body=None):
    with session_client(uid) as c:
        return c.post(path, json=body or {}, headers=csrf_header(c))


def test_v1_transcribe_clears_old_results_like_the_web_route(world):
    ids = world
    with _storage(), patch.object(job_queue, "enqueue", return_value=7) as enq:
        resp = _post(ids["user"], f"/api/v1/recordings/{ids['rec']}/transcribe", {"language": "de"})
    assert resp.status_code == 200, resp.get_data(as_text=True)[:300]
    assert enq.call_args.kwargs["job_type"] == "reprocess_transcription"
    assert enq.call_args.kwargs["params"]["language"] == "de"
    with app.app_context():
        r = db.session.get(Recording, ids["rec"])
        assert (r.transcription, r.summary, r.status) == (None, None, "QUEUED")


def test_v1_transcribe_refuses_a_recording_already_processing(world):
    ids = world
    with app.app_context():
        db.session.get(Recording, ids["rec"]).status = "PROCESSING"
        db.session.commit()
    with _storage(), patch.object(job_queue, "enqueue") as enq:
        resp = _post(ids["user"], f"/api/v1/recordings/{ids['rec']}/transcribe")
    assert resp.status_code == 400
    enq.assert_not_called()


def test_v1_transcribe_refuses_missing_audio(world):
    ids = world
    with _storage(exists=False), patch.object(job_queue, "enqueue") as enq:
        resp = _post(ids["user"], f"/api/v1/recordings/{ids['rec']}/transcribe")
    assert resp.status_code == 404
    enq.assert_not_called()


def test_v1_summarize_supports_append_mode_and_clears_old_results(world):
    ids = world
    with patch("src.services.llm.client", object()), patch.object(job_queue, "enqueue", return_value=8) as enq:
        resp = _post(ids["user"], f"/api/v1/recordings/{ids['rec']}/summarize",
                     {"custom_prompt": "Focus on dates", "prompt_mode": "append"})
    assert resp.status_code == 200, resp.get_data(as_text=True)[:300]
    params = enq.call_args.kwargs["params"]
    assert params["custom_prompt"] == "Focus on dates" and params["custom_prompt_append"] is True
    with app.app_context():
        assert db.session.get(Recording, ids["rec"]).summary is None


def test_v1_summarize_refuses_a_failed_transcription(world):
    ids = world
    with app.app_context():
        db.session.get(Recording, ids["rec"]).transcription = "Transcription failed: ASR service unreachable"
        db.session.commit()
    with patch("src.services.llm.client", object()), patch.object(job_queue, "enqueue") as enq:
        resp = _post(ids["user"], f"/api/v1/recordings/{ids['rec']}/summarize")
    assert resp.status_code == 400
    enq.assert_not_called()


def test_v1_batch_uses_the_same_checks(world):
    ids = world
    with app.app_context():
        db.session.get(Recording, ids["rec"]).status = "SUMMARIZING"
        db.session.commit()
    with _storage(), patch.object(job_queue, "enqueue") as enq:
        resp = _post(ids["user"], "/api/v1/recordings/batch/transcribe", {"recording_ids": [ids["rec"]]})
    assert resp.status_code == 200
    assert resp.get_json()["results"][0] == {"id": ids["rec"], "success": False,
                                             "error": "Die Aufnahme wird bereits verarbeitet"}
    enq.assert_not_called()


# --- Nothing is cleared until the job can be queued ---
# A reprocess that raised after wiping the transcript (settings lookup, a
# busy database on enqueue) left the recording QUEUED with no job: the UI
# blocked every way out as "already being processed".

def _call(ids, overrides=None):
    from src.services.reprocessing import queue_transcription_reprocess
    r = db.session.get(Recording, ids["rec"])
    u = db.session.get(User, ids["user"])
    return queue_transcription_reprocess(r, u, overrides or {})


def test_transcription_reprocess_keeps_results_when_settings_lookup_fails(world):
    ids = world
    with app.app_context(), _storage(), \
            patch("src.services.transcription_defaults.resolve_transcription_params",
                  side_effect=RuntimeError("settings unavailable")), \
            patch.object(job_queue, "enqueue") as enq:
        with pytest.raises(RuntimeError):
            _call(ids)
        enq.assert_not_called()
    with app.app_context():
        r = db.session.get(Recording, ids["rec"])
        assert (r.transcription, r.summary, r.status) == (TRANSCRIPT, "Old summary", "COMPLETED")


def test_transcription_reprocess_is_not_left_queued_when_enqueue_fails(world):
    from src.services.reprocessing import ReprocessError
    ids = world
    with app.app_context(), _storage(), \
            patch.object(job_queue, "enqueue", side_effect=RuntimeError("database is locked")):
        with pytest.raises(ReprocessError) as exc:
            _call(ids)
        assert exc.value.status == 503
    with app.app_context():
        r = db.session.get(Recording, ids["rec"])
        assert r.status == "FAILED"
        assert "database is locked" in (r.error_message or "")
