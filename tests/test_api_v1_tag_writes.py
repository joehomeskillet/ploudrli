"""Retained web tag assignment enforces access and notifies recording clients."""

import json
import os
import secrets
import sys
from datetime import datetime

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app, db
from src.models import Recording, RecordingTag, Tag, User, Webhook, WebhookDelivery
from tests.clinic.clinic_support import browser_session

app.config["WTF_CSRF_ENABLED"] = False


@pytest.fixture
def world():
    with app.app_context():
        s = secrets.token_hex(4)
        owner = User(username=f"tw_{s}", email=f"tw_{s}@local.test", password="x")
        viewer = User(username=f"twv_{s}", email=f"twv_{s}@local.test", password="x")
        db.session.add_all([owner, viewer])
        db.session.commit()
        rec = Recording(user_id=owner.id, title="Sync", status="COMPLETED", original_filename="s.wav")
        a = Tag(name=f"Followed up {s}", user_id=owner.id)
        b = Tag(name=f"b-{s}", user_id=owner.id)
        foreign = Tag(name=f"f-{s}", user_id=viewer.id)
        db.session.add_all([rec, a, b, foreign])
        db.session.commit()
        db.session.add(RecordingTag(recording_id=rec.id, tag_id=a.id, order=1))
        db.session.commit()
        ids = dict(owner=owner.id, viewer=viewer.id, rec=rec.id, a=a.id, b=b.id, foreign=foreign.id)
    yield ids
    with app.app_context():
        db.session.rollback()
        users = [ids["owner"], ids["viewer"]]
        hooks = [w.id for w in Webhook.query.filter(Webhook.user_id.in_(users))]
        WebhookDelivery.query.filter(WebhookDelivery.webhook_id.in_(hooks)).delete(synchronize_session=False)
        Webhook.query.filter(Webhook.id.in_(hooks)).delete(synchronize_session=False)
        RecordingTag.query.filter_by(recording_id=ids["rec"]).delete()
        Recording.query.filter_by(id=ids["rec"]).delete()
        Tag.query.filter(Tag.user_id.in_(users)).delete(synchronize_session=False)
        User.query.filter(User.id.in_(users)).delete(synchronize_session=False)
        db.session.commit()


def _session(client, user_id):
    with client.session_transaction() as sess:
        sess.update(browser_session(user_id))


def _tags(world):
    with app.app_context():
        return [rt.tag_id for rt in RecordingTag.query.filter_by(recording_id=world["rec"]).order_by(RecordingTag.order)]


def test_another_user_cannot_add_tags(world):
    with app.test_client() as c:
        _session(c, world["viewer"])
        resp = c.post(f"/api/recordings/{world['rec']}/tags", json={"tag_id": world["foreign"]})
    assert resp.status_code == 404 and _tags(world) == [world["a"]]


def test_adding_a_foreign_tag_changes_nothing(world):
    with app.test_client() as c:
        _session(c, world["owner"])
        resp = c.post(f"/api/recordings/{world['rec']}/tags", json={"tag_id": world["foreign"]})
    assert resp.status_code == 403 and resp.get_json()["code"] == "personal_tag_apply_own_only"
    assert _tags(world) == [world["a"]]


@pytest.mark.parametrize("call", ["post", "put", "delete"])
def test_each_route_moves_updated_at_and_fires_a_webhook(world, call):
    with app.app_context():
        if call == "put":
            db.session.add(RecordingTag(recording_id=world["rec"], tag_id=world["b"], order=2))
            db.session.commit()
        r = db.session.get(Recording, world["rec"])
        r.updated_at = datetime(2020, 1, 1)
        hook = Webhook(user_id=world["owner"], name="m", url="https://example.com/h", secret="s" * 40,
                       events=json.dumps(["recording.updated"]))
        db.session.add(hook)
        db.session.commit()
        hook_id = hook.id
    with app.test_client() as c:
        _session(c, world["owner"])
        url = f"/api/recordings/{world['rec']}/tags"
        if call == "post":
            resp = c.post(url, json={"tag_id": world["b"]})
        elif call == "put":
            resp = c.put(f"{url}/reorder", json={"tag_ids": [world["b"], world["a"]]})
        else:
            resp = c.delete(f"{url}/{world['a']}")
    assert resp.status_code == 200
    if call == "put":
        assert _tags(world) == [world["b"], world["a"]]
    with app.app_context():
        assert db.session.get(Recording, world["rec"]).updated_at > datetime(2025, 1, 1)
        fields = [json.loads(d.payload)["data"]["fields_changed"] for d in WebhookDelivery.query.filter_by(webhook_id=hook_id)]
    assert fields == [["tags"]]
