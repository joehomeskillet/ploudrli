"""Recording edits still work and do not generate historical webhook deliveries."""

import json
import secrets
from datetime import datetime
from unittest.mock import patch

import pytest
from flask import g, has_app_context
from flask.testing import FlaskClient

from src.app import app, db
from src.models import (APIToken, Recording, RecordingTag, Speaker, Tag, User, Webhook,
                        WebhookDelivery)
from src.utils.token_auth import hash_token

app.config["WTF_CSRF_ENABLED"] = False
SEGMENTS = [{"speaker": "SPEAKER_00", "sentence": "Launch moves to Q3.", "start_time": 0.0, "end_time": 2.0}]


class _Client(FlaskClient):
    def open(self, *args, **kwargs):
        if has_app_context():
            g.pop('_login_user', None)
        return super().open(*args, **kwargs)


@pytest.fixture
def world():
    with app.app_context():
        s = secrets.token_hex(4)
        me = User(username=f"wh_{s}", email=f"wh_{s}@local.test", password="x")
        db.session.add(me)
        db.session.commit()
        rec = Recording(user_id=me.id, title="Sync", status="COMPLETED", original_filename="s.wav",
                        transcription=json.dumps(SEGMENTS))
        tag = Tag(name=f"t-{s}", user_id=me.id)
        hook = Webhook(user_id=me.id, name="mailr", url="https://example.com/hook", secret="a" * 40,
                       events=json.dumps(["recording.updated", "recording.transcription.completed"]))
        plain = f"tok-{secrets.token_urlsafe(16)}"
        db.session.add_all([rec, tag, hook, APIToken(user_id=me.id, token_hash=hash_token(plain), name="wh")])
        db.session.commit()
        ids = dict(me=me.id, rec=rec.id, tag=tag.id, hook=hook.id, token=plain)
    yield ids
    with app.app_context():
        db.session.rollback()
        WebhookDelivery.query.filter_by(webhook_id=ids["hook"]).delete()
        Webhook.query.filter_by(user_id=ids["me"]).delete()
        RecordingTag.query.filter_by(recording_id=ids["rec"]).delete()
        Recording.query.filter_by(user_id=ids["me"]).delete()
        Tag.query.filter_by(user_id=ids["me"]).delete()
        Speaker.query.filter_by(user_id=ids["me"]).delete()
        APIToken.query.filter_by(user_id=ids["me"]).delete()
        User.query.filter_by(id=ids["me"]).delete()
        db.session.commit()


def _updates(world):
    with app.app_context():
        rows = (WebhookDelivery.query.filter_by(webhook_id=world["hook"], event_type="recording.updated")
                .order_by(WebhookDelivery.id).all())
        return [json.loads(d.payload) for d in rows]


def _session(uid):
    c = _Client(app, app.response_class, use_cookies=True)
    with c.session_transaction() as sess:
        sess["_user_id"] = str(uid)
    return c


def _api(world):
    return {"Authorization": f"Bearer {world['token']}"}


@pytest.mark.parametrize("action", ["save_title", "tag_add", "put_notes", "speaker_rename", "v1_patch"])
def test_edits_succeed_without_recording_updated_delivery(world, action):
    c = _session(world["me"])
    with patch("src.api.recordings.reindex_recording_chunks_async"), \
            patch("src.services.speaker.update_voice_profiles", return_value=(0, 0)):
        if action == "save_title":
            resp = c.post("/save", json={"id": world["rec"], "title": "Saved"})
        elif action == "tag_add":
            resp = c.post(f"/api/recordings/{world['rec']}/tags", json={"tag_id": world["tag"]})
        elif action == "put_notes":
            resp = c.put(f"/api/v1/recordings/{world['rec']}/notes", json={"notes": "n"}, headers=_api(world))
        elif action == "speaker_rename":
            resp = c.post(f"/recording/{world['rec']}/update_speakers",
                          json={"speaker_map": {"SPEAKER_00": {"name": "Jane", "isMe": False}}})
        else:
            resp = c.patch(f"/api/v1/recordings/{world['rec']}", json={"title": "Patched"}, headers=_api(world))
    assert resp.status_code in (200, 201), resp.get_data(as_text=True)[:300]
    assert _updates(world) == []


def test_processing_status_changes_fire_no_update(world):
    with app.app_context():
        r = db.session.get(Recording, world["rec"])
        r.status = "SUMMARIZING"
        db.session.commit()
        r.status = "COMPLETED"
        r.completed_at = datetime.utcnow()
        db.session.commit()
    assert _updates(world) == []


def test_quick_note_saves_create_no_deliveries(world):
    c = app.test_client()
    for text in ("first", "second", "third"):
        assert c.put(f"/api/v1/recordings/{world['rec']}/notes", json={"notes": text},
                     headers=_api(world)).status_code == 200
    with app.app_context():
        assert db.session.get(Recording, world["rec"]).notes == "third"
    assert _updates(world) == []
