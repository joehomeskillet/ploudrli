"""Search and lists honour the dictation lock (BE-01, BE-10, BE-09, BE-11). Synthetic rows only."""

from __future__ import annotations

import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta

import pytest
from sqlalchemy import event

from src.app import app, db
from src.clinic import dictation_lock, workflow
from src.clinic.app_wiring import ClinicDictationProtection
from src.clinic.models import ClinicDictation
from src.models import Recording, User
from tests.clinic.clinic_support import csrf_header, login

SECRET = "synthetic-code"


@pytest.fixture
def author():
    with app.app_context():
        tag = uuid.uuid4().hex[:10]
        user = User(username=f"sl_{tag}", email=f"sl_{tag}@example.invalid", password="x")
        db.session.add(user)
        db.session.commit()
        return user.id


def _rows(author_id, count=1, *, protected=False, **fields):
    """(recording id, dictation id) of `count` own reports, oldest first."""
    record = dictation_lock.record_to_json(dictation_lock.set_protection(SECRET)) if protected else None
    made = []
    with app.app_context():
        start = datetime(2020, 1, 1)
        for index in range(count):
            values = dict(title="Synthetic", status="COMPLETED", original_filename="x.wav",
                          created_at=start + timedelta(minutes=index))
            values.update(fields)
            rec = Recording(user_id=author_id, **values)
            db.session.add(rec)
            db.session.flush()
            pool = str(uuid.uuid4())
            dictation = ClinicDictation(recording_id=rec.id, author_user_id=author_id, pool_id=pool)
            db.session.add(dictation)
            db.session.flush()
            db.session.add(workflow.ClinicWorkflowDictation(
                id=dictation.id, author_user_id=author_id, pool_id=pool,
                status=workflow.TO_WRITE, audio_seconds=1))
            if record:
                db.session.add(ClinicDictationProtection(dictation_id=dictation.id, record_json=record))
            made.append((rec.id, dictation.id))
        db.session.commit()
    return made


def _search(client, q, **params):
    response = client.get("/api/v1/search", query_string={"q": q, **params})
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def test_search_hides_locked_text_until_unlocked(author):
    marker = f"zz{uuid.uuid4().hex[:8]}"
    [(rec, dictation)] = _rows(author, protected=True, notes=f"{marker} notes",
                               summary=f"{marker} summary", transcription=f"{marker} transcript")
    [(open_rec, _)] = _rows(author, notes=f"{marker} open notes")
    client = login(author)

    assert {h["recording_id"] for h in _search(client, marker)["results"]} == {open_rec}

    response = client.post(f"/api/clinic/v1/dictations/{dictation}/unlock",
                           json={"secret": SECRET},
                           headers={"X-CSRF-Token": csrf_header(client)["X-CSRFToken"]})
    assert response.status_code == 200, response.get_json()
    hits = [h for h in _search(client, marker)["results"] if h["recording_id"] == rec]
    assert {h["field"] for h in hits} == {"notes", "summary", "transcript"}


def test_search_keeps_the_title_of_a_locked_dictation_but_no_text(author):
    marker = f"zz{uuid.uuid4().hex[:8]}"
    [(rec, _)] = _rows(author, protected=True, title=f"{marker} title", notes=f"{marker} notes")

    hits = _search(login(author), marker)["results"]

    assert [(h["recording_id"], h["field"]) for h in hits] == [(rec, "title")]


def test_search_reaches_matches_beyond_the_first_block(author):
    marker = f"zz{uuid.uuid4().hex[:8]}"
    made = _rows(author, 201, notes=f"{marker} notes")
    client = login(author)

    first = _search(client, marker, limit=50)
    assert first["has_more"] is True
    last = _search(client, marker, limit=50, page=5)

    assert [h["recording_id"] for h in last["results"]] == [made[0][0]]
    assert last["has_more"] is False


@contextmanager
def _statements():
    seen = []

    def record(conn, cursor, statement, parameters, context, executemany):
        seen.append(statement)

    with app.app_context():
        engine = db.engine
    event.listen(engine, "before_cursor_execute", record)
    try:
        yield seen
    finally:
        event.remove(engine, "before_cursor_execute", record)


@pytest.mark.parametrize("count", [20, 200])
def test_worklist_reads_protection_in_blocks(author, count):
    made = _rows(author, count, protected=True, notes="synthetic notes")
    client = login(author)
    with _statements() as seen:
        response = client.get("/api/clinic/v1/worklist/rows?page_size=20")
    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert body["total"] == len(made)
    assert [row["notes"] for row in body["items"]] == [""] * 20
    reads = [s for s in seen if "FROM clinic_dictation_protection" in s]
    print(f"candidates={count} protection_reads={len(reads)} all_statements={len(seen)}")
    assert len(reads) == 1
