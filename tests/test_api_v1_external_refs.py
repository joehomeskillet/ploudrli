"""Read coverage for stored external references and their change tracking."""

import json
import os
import secrets
import sys
from datetime import datetime

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app, db
from src.models import APIToken, Folder, Recording, RecordingExternalRef, RecordingTag, Tag, User, Webhook, WebhookDelivery
from src.utils.token_auth import hash_token

EVENT = {"system": "mailr", "kind": "event", "ref": "5f1c@example.com@2026-10-06T15:00:00Z",
         "url": "https://mail.example.com/calendar/event/5f1c", "label": "Weekly sync (6 Oct)"}


@pytest.fixture
def world():
    with app.app_context():
        suffix = secrets.token_hex(4)
        owner = User(username=f"xr_{suffix}", email=f"xr_{suffix}@local.test", password="x")
        db.session.add(owner)
        db.session.flush()
        folder = Folder(name="Meetings", user_id=owner.id)
        tag = Tag(name=f"mine-{suffix}", user_id=owner.id)
        db.session.add_all([folder, tag])
        db.session.flush()
        rec = Recording(user_id=owner.id, title="Weekly sync", participants="Dana, Omar",
                        folder_id=folder.id, meeting_date=datetime(2026, 10, 6, 15),
                        status="COMPLETED", original_filename="s.wav")
        plain = f"tok-{secrets.token_urlsafe(16)}"
        db.session.add_all([rec, APIToken(user_id=owner.id, token_hash=hash_token(plain), name="xr")])
        db.session.flush()
        db.session.add(RecordingTag(recording_id=rec.id, tag_id=tag.id))
        db.session.commit()
        ids = dict(owner=owner.id, rec=rec.id, folder=folder.id, tag=tag.id, token=plain)
    yield ids
    with app.app_context():
        RecordingExternalRef.query.filter_by(recording_id=ids["rec"]).delete()
        RecordingTag.query.filter_by(recording_id=ids["rec"]).delete()
        for hook in Webhook.query.filter_by(user_id=ids["owner"]).all():
            WebhookDelivery.query.filter_by(webhook_id=hook.id).delete()
            db.session.delete(hook)
        db.session.delete(db.session.get(Recording, ids["rec"]))
        db.session.delete(db.session.get(Tag, ids["tag"]))
        db.session.delete(db.session.get(Folder, ids["folder"]))
        APIToken.query.filter_by(user_id=ids["owner"]).delete()
        db.session.delete(db.session.get(User, ids["owner"]))
        db.session.commit()


@pytest.fixture
def stored_ref(world):
    with app.app_context():
        ref = RecordingExternalRef(recording_id=world["rec"], user_id=world["owner"], **EVENT)
        db.session.add(ref)
        db.session.commit()
        return ref.id


def _h(world):
    return {"Authorization": f"Bearer {world['token']}"}


def test_recording_detail_includes_stored_external_ref(world, stored_ref):
    with app.test_client() as c:
        detail = c.get(f"/api/v1/recordings/{world['rec']}", headers=_h(world)).get_json()
    refs = detail["external_refs"]
    assert [r["id"] for r in refs] == [stored_ref]
    assert [r["ref"] for r in refs] == [EVENT["ref"]] and refs[0]["created_at"].endswith("Z")


def test_list_filter_by_ref(world, stored_ref):
    with app.test_client() as c:
        found = c.get(f"/api/v1/recordings?external_system=mailr&external_ref={EVENT['ref']}",
                      headers=_h(world)).get_json()["recordings"]
        kind = c.get(f"/api/v1/recordings?external_system=mailr&external_ref={EVENT['ref']}&external_kind=conversation",
                     headers=_h(world)).get_json()["recordings"]
        lone = c.get("/api/v1/recordings?external_system=mailr", headers=_h(world))
    assert [r["id"] for r in found] == [world["rec"]] and found[0]["external_refs"][0]["ref"] == EVENT["ref"]
    assert kind == [] and lone.status_code == 400


def test_recording_list_serializes_metadata_with_external_refs(world, stored_ref):
    with app.test_client() as c:
        listed = c.get("/api/v1/recordings", headers=_h(world), query_string={
            "external_system": "mailr", "external_ref": EVENT["ref"],
        }).get_json()["recordings"]
    item = next(r for r in listed if r["id"] == world["rec"])
    assert (item["title"], item["participants"], item["folder_id"]) == ("Weekly sync", "Dana, Omar", world["folder"])
    assert item["meeting_date"].startswith("2026-10-06T15:00:00") and [t["id"] for t in item["tags"]] == [world["tag"]]
    assert [r["ref"] for r in item["external_refs"]] == [EVENT["ref"]]


def test_a_ref_change_moves_updated_at_and_fires_a_webhook(world):
    with app.app_context():
        r = db.session.get(Recording, world["rec"])
        r.updated_at = datetime(2020, 1, 1)
        hook = Webhook(user_id=world["owner"], name="m", url="https://example.com/h", secret="s" * 40,
                       events=json.dumps(["recording.updated"]))
        db.session.add(hook)
        db.session.commit()
        hook_id = hook.id
        db.session.add(RecordingExternalRef(recording_id=r.id, user_id=r.user_id, **EVENT))
        db.session.commit()
        assert db.session.get(Recording, world["rec"]).updated_at > datetime(2025, 1, 1)
        payloads = [json.loads(d.payload)["data"] for d in WebhookDelivery.query.filter_by(webhook_id=hook_id)]
    assert [p["fields_changed"] for p in payloads] == [["external_refs"]]
    assert [x["ref"] for x in payloads[0]["external_refs"]] == [EVENT["ref"]]
