"""A recording the caller cannot see answers like an id that does not exist (#504).

API v1 used to answer 403 for another account's recording and 404 for a
missing id, so a caller could tell which ids belong to other accounts.
403 now means the caller can see the recording and the request needs more
(ownership). Permissions themselves are unchanged.

SHARED-DB: users, tokens and recordings are removed afterwards.
"""

import os
import secrets
import sys
from unittest.mock import patch

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app, db
from src.models import Recording, User
from tests.clinic.clinic_support import csrf_header, login as session_client

MISSING_ID = 2_000_000_000


@pytest.fixture
def world():
    with app.app_context():
        s = secrets.token_hex(4)
        me = User(username=f"or_{s}", email=f"or_{s}@local.test", password="x")
        evan = User(username=f"orev_{s}", email=f"orev_{s}@local.test", password="x")
        admin = User(username=f"orad_{s}", email=f"orad_{s}@local.test", password="x", is_admin=True)
        db.session.add_all([me, evan, admin])
        db.session.commit()
        mine = Recording(user_id=me.id, title="Mine", status="COMPLETED", original_filename="a.wav",
                         transcription="Hello.")
        foreign = Recording(user_id=evan.id, title="Evan only", status="COMPLETED", original_filename="b.wav",
                            transcription="Private words.")
        db.session.add_all([mine, foreign])
        db.session.commit()
        db.session.commit()
        ids = dict(me=me.id, evan=evan.id, admin=admin.id, mine=mine.id, foreign=foreign.id)
    yield ids
    with app.app_context():
        db.session.rollback()
        users = [ids["me"], ids["evan"], ids["admin"]]
        recs = [r.id for r in Recording.query.filter(Recording.user_id.in_(users))]
        Recording.query.filter(Recording.id.in_(recs)).delete(synchronize_session=False)
        User.query.filter(User.id.in_(users)).delete(synchronize_session=False)
        db.session.commit()


def _call(world, method, path, user="me", **kw):
    client = session_client(world[user])
    headers = csrf_header(client) if method in {"POST", "PUT", "PATCH", "DELETE"} else None
    return client.open(path, method=method, headers=headers, **kw)


def _exists(rec_id):
    with app.app_context():
        return db.session.get(Recording, rec_id) is not None


READS = ["", "/transcript", "/summary", "/notes", "/status", "/audio", "/speakers"]


@pytest.mark.parametrize("suffix", READS)
def test_foreign_and_missing_reads_match(world, suffix):
    foreign = _call(world, "GET", f"/api/v1/recordings/{world['foreign']}{suffix}")
    missing = _call(world, "GET", f"/api/v1/recordings/{MISSING_ID}{suffix}")
    assert foreign.status_code == missing.status_code == 404
    assert foreign.get_json()["code"] == missing.get_json()["code"]
    assert "Evan only" not in foreign.get_data(as_text=True)


def test_own_recordings_still_read(world):
    assert _call(world, "GET", f"/api/v1/recordings/{world['mine']}").status_code == 200


@pytest.mark.parametrize("method,suffix,body", [
    ("PATCH", "", {"title": "taken"}),
    ("PUT", "/summary", {"summary": "taken"}),
    ("PUT", "/notes", {"notes": "taken"}),
    ("POST", "/tags", {"tag_ids": [1]}),
    ("PUT", "/speakers/assign", {"speaker_map": {"SPEAKER_00": "Alice"}}),
])
def test_foreign_and_missing_writes_match(world, method, suffix, body):
    kw = {"json": body} if body is not None else {}
    foreign = _call(world, method, f"/api/v1/recordings/{world['foreign']}{suffix}", **kw)
    missing = _call(world, method, f"/api/v1/recordings/{MISSING_ID}{suffix}", **kw)
    assert foreign.status_code == missing.status_code == 404
    if suffix == "/tags":
        assert foreign.mimetype == missing.mimetype
        assert foreign.get_data() == missing.get_data()
    else:
        assert foreign.get_json()["code"] == missing.get_json()["code"]
    assert _exists(world["foreign"])
    with app.app_context():
        assert db.session.get(Recording, world["foreign"]).title == "Evan only"


LOCKED = {"code": "clinic_feature_disabled", "error": "clinic feature disabled"}


@pytest.mark.parametrize("method,suffix", [("DELETE", ""), ("POST", "/delete-audio")])
def test_locked_deletes_answer_foreign_and_missing_alike(world, method, suffix):
    # Clinic answer: a user hard delete is locked (clinical_user_hard_delete)
    # before any recording lookup, so a foreign and a missing id get the same 403.
    foreign = _call(world, method, f"/api/v1/recordings/{world['foreign']}{suffix}")
    missing = _call(world, method, f"/api/v1/recordings/{MISSING_ID}{suffix}")
    assert foreign.status_code == missing.status_code == 403
    assert foreign.get_json() == missing.get_json() == {**LOCKED, "feature": "clinical_user_hard_delete"}
    assert _exists(world["foreign"])
    with app.app_context():
        assert db.session.get(Recording, world["foreign"]).title == "Evan only"


def test_batch_update_uses_one_code_for_hidden_and_missing(world):
    # Clinic answer: the guard refuses a batch that names a hidden or missing
    # id as a whole, with one 404 body for both.
    bodies = []
    for ids in ([world["foreign"], MISSING_ID], [world["foreign"]], [MISSING_ID]):
        r = _call(world, "PATCH", "/api/v1/recordings/batch",
                  json={"recording_ids": ids, "updates": {"is_highlighted": True}})
        assert r.status_code == 404
        bodies.append(r.get_json())
    assert bodies[0] == bodies[1] == bodies[2] == {"code": "not_found", "error": "not found"}


def test_batch_transcribe_uses_one_code_for_hidden_and_missing(world):
    bodies = []
    for ids in ([world["foreign"], MISSING_ID], [world["foreign"]], [MISSING_ID]):
        r = _call(world, "POST", "/api/v1/recordings/batch/transcribe", json={"recording_ids": ids})
        assert r.status_code == 404
        bodies.append(r.get_json())
    assert bodies[0] == bodies[1] == bodies[2] == {"code": "not_found", "error": "not found"}


def test_batch_delete_is_locked_for_users_and_admins(world):
    # Clinic answer: batch hard delete is locked (clinical_user_hard_delete) for
    # everyone; the stock admin right to delete another account's recording is gone.
    r = _call(world, "DELETE", "/api/v1/recordings/batch",
              json={"recording_ids": [world["foreign"], MISSING_ID]})
    assert r.status_code == 403
    assert r.get_json() == {**LOCKED, "feature": "clinical_user_hard_delete"}
    assert _exists(world["foreign"])

    with patch("src.services.recording_deletion.cleanup_orphaned_speakers_quietly"):
        r = _call(world, "DELETE", "/api/v1/recordings/batch", user="admin",
                  json={"recording_ids": [world["foreign"]]})
    assert r.status_code == 403
    assert r.get_json() == {**LOCKED, "feature": "clinical_user_hard_delete"}
    assert _exists(world["foreign"])


@pytest.mark.parametrize("path", ["/api/recordings/{id}", "/recording/{id}/status",
                                  "/recording/{id}/download/transcript", "/audio/{id}"])
def test_web_routes_answer_the_same_way(world, path):
    """The web app's routes accept a full token too, so they follow the same rule."""
    foreign = _call(world, "GET", path.format(id=world["foreign"]))
    missing = _call(world, "GET", path.format(id=MISSING_ID))
    # The stock transcript download is locked (stock_unversioned_export) before
    # any lookup: the same 403 for both ids.
    expected = 403 if "download" in path else 404
    assert foreign.status_code == missing.status_code == expected
    assert foreign.get_json()["code"] == missing.get_json()["code"]
