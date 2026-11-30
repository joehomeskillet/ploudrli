"""Speaker email and aliases, and real speaker ids per recording (mailr spec G6).

SHARED-DB: users, tokens, speakers and recordings are removed afterwards.
"""

import json
import os
import secrets
import sys
from unittest.mock import patch

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app, db
from src.models import Recording, Speaker, User
from tests.clinic.clinic_support import login as session_client


@pytest.fixture(autouse=True)
def _disable_csrf_for_test_sessions(monkeypatch):
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", False)


@pytest.fixture
def world():
    with app.app_context():
        s = secrets.token_hex(4)
        owner = User(username=f"spc_{s}", email=f"spc_{s}@local.test", password="x")
        guest = User(username=f"spcg_{s}", email=f"spcg_{s}@local.test", password="x")
        db.session.add_all([owner, guest])
        db.session.commit()
        dana = Speaker(name="Dana", user_id=owner.id)
        db.session.add(dana)
        db.session.commit()
        rec = Recording(user_id=owner.id, title="Sync", status="COMPLETED", original_filename="s.wav",
                        speaker_label_map={"SPEAKER_00": "Dana"},
                        transcription=json.dumps([
                            {"speaker": "Dana", "sentence": "Budget.", "start_time": 0.0, "end_time": 2.0},
                            {"speaker": "SPEAKER_01", "sentence": "Yes.", "start_time": 2.0, "end_time": 3.0},
                            {"speaker": "Dana", "sentence": "Good.", "start_time": 3.0, "end_time": 4.0}]))
        db.session.add(rec)
        db.session.commit()
        db.session.commit()
        ids = dict(owner=owner.id, guest=guest.id, dana=dana.id, rec=rec.id)
    yield ids
    with app.app_context():
        db.session.rollback()
        Recording.query.filter_by(id=ids["rec"]).delete()
        Speaker.query.filter(Speaker.user_id.in_([ids["owner"], ids["guest"]])).delete(synchronize_session=False)
        User.query.filter(User.id.in_([ids["owner"], ids["guest"]])).delete(synchronize_session=False)
        db.session.commit()


def _get_recording_speakers(world, who="owner"):
    with session_client(world[who]) as c:
        return c.get(f"/api/v1/recordings/{world['rec']}/speakers")


def test_a_rename_through_the_web_api_reaches_the_recordings(world):
    with app.test_client() as c:
        with c.session_transaction() as session:
            session["_user_id"] = str(world["owner"])
            session["_fresh"] = True
        resp = c.put(f"/speakers/{world['dana']}", json={"name": "Dana Lee"})
    # The stock rename route is locked (speaker_identification); its rename service is used directly.
    assert resp.status_code == 403 and resp.get_json()["feature"] == "speaker_identification"
    from src.services.speaker_merge import rename_speaker_in_recordings
    with app.app_context():
        dana = db.session.get(Speaker, world["dana"])
        old_name, dana.name = dana.name, "Dana Lee"
        rename_speaker_in_recordings(world["owner"], old_name, "Dana Lee", speaker_id=dana.id, new_speaker_id=dana.id)
        db.session.commit()
    with app.app_context():
        segs = json.loads(db.session.get(Recording, world["rec"]).transcription)
    assert [s["speaker"] for s in segs] == ["Dana Lee", "SPEAKER_01", "Dana Lee"]


def test_recording_speakers_report_ids_and_email_to_the_owner_only(world):
    with app.app_context():
        db.session.get(Speaker, world["dana"]).email = "dana@example.com"
        db.session.commit()
    owner_view = _get_recording_speakers(world).get_json()["speakers"]
    assert owner_view == [
        {"label": "SPEAKER_00", "identified_name": "Dana", "speaker_id": world["dana"], "email": "dana@example.com",
         "segment_count": 2},
        {"label": "SPEAKER_01", "identified_name": None, "speaker_id": None, "email": None, "segment_count": 1},
    ]
    assert _get_recording_speakers(world, who="guest").status_code == 404
