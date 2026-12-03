"""Synthetic snapshot consistency tests for GET /api/clinic/v1/recordings."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest
from flask import Flask
from flask_login import LoginManager, login_user
from sqlalchemy import event, func, insert, select, update

from src.app import app, db
from src.clinic import policy, revisions, routes_recordings, workflow, worklist_entries
from src.clinic.identity import ClinicAccountPolicy, create_tables as _create_identity_tables
from src.clinic.models import ClinicDictation, ClinicOriginal, ClinicTranscriptRevision
from src.clinic.pools import ClinicAuthorPool
from src.models import AuditEvent, ProcessingJob, Recording, User
from src.services import audit


@pytest.fixture(autouse=True)
def _clinic_env(monkeypatch):
    monkeypatch.setenv("CLINIC_MODE", "1")
    with app.app_context():
        _create_identity_tables()
    audit.flush()
    audit.reset_memory()
    yield
    audit.flush()
    audit.reset_memory()


def _user(name: str, *, is_admin: bool = False, status: str | None = None) -> User:
    tag = uuid.uuid4().hex[:8]
    user = User(
        username=f"snap_{name}_{tag}"[:20],
        email=f"snap_{name}_{tag}@example.invalid",
        password="x",
        is_admin=is_admin,
        name=name,
    )
    db.session.add(user)
    db.session.flush()
    if status is not None:
        db.session.add(ClinicAccountPolicy(user_id=user.id, status=status, login_policy="device_only"))
    db.session.commit()
    return user


def _build_app(loader=None):
    flask = Flask(__name__)
    flask.config.update(
        TESTING=True,
        SECRET_KEY="synthetic-asr-snapshot",
        SQLALCHEMY_DATABASE_URI=app.config["SQLALCHEMY_DATABASE_URI"],
        SQLALCHEMY_ENGINE_OPTIONS=app.config.get("SQLALCHEMY_ENGINE_OPTIONS", {}),
    )
    db.init_app(flask)
    policy.install_pool_policy(flask)
    login = LoginManager(flask)
    login.user_loader(lambda uid: db.session.get(User, int(uid)))
    flask.register_blueprint(routes_recordings.create_blueprint(
        loader or (lambda actor: worklist_entries.load_entries(
            actor, include_own_private=True, include_unassigned_pool=False)),
    ))

    @flask.get("/synthetic-login/<int:uid>")
    def _login(uid: int):
        login_user(db.session.get(User, uid))
        return {}

    return flask


def _login_client(flask: Flask, uid: int):
    client = flask.test_client()
    assert client.get(f"/synthetic-login/{uid}").status_code == 200
    return client


def _prep_dictation(author: User, pool_id: str, *, status: str = workflow.PREP_ONLINE,
                    job_status: str = "processing", rec_status: str = "PENDING",
                    asr_text: str | None = None,
                    receipt_format: str = "upload:recording:{id}:time=upload") -> SimpleNamespace:
    anchor = Recording(user_id=author.id, title="Anker", status=rec_status, original_filename="x.wav")
    source = Recording(user_id=author.id, title="Quelle", status=rec_status, original_filename="x.wav")
    db.session.add_all([anchor, source])
    db.session.flush()
    dictation = ClinicDictation(recording_id=anchor.id, author_user_id=author.id, pool_id=pool_id)
    db.session.add(dictation)
    db.session.flush()
    original = ClinicOriginal(
        dictation_id=dictation.id, content_hash="a" * 64, size_bytes=1,
        storage_key="synthetic", receipt="{}", origin_ref=receipt_format.format(id=source.id),
    )
    flow = workflow.ClinicWorkflowDictation(
        id=dictation.id, author_user_id=author.id, pool_id=pool_id, status=status, audio_seconds=10,
    )
    db.session.add_all([original, flow])
    if job_status is not None:
        db.session.add(ProcessingJob(
            user_id=author.id, recording_id=source.id, job_type="transcribe", status=job_status,
        ))
    db.session.flush()
    if asr_text is not None:
        db.session.add(ClinicTranscriptRevision(
            dictation_id=dictation.id, kind="ASR", body=asr_text,
            normalised_text_hash=revisions.text_hash(asr_text),
            original_version_id=original.id, model_ref="local-test",
        ))
    db.session.commit()
    return SimpleNamespace(
        dictation_id=dictation.id, anchor_id=anchor.id, source_id=source.id, original_id=original.id,
    )


def _commit_terminal_asr(case: SimpleNamespace, text: str = "Fertiger Befund.") -> None:
    """Commit a concurrent ASR completion + workflow settle on an independent connection."""
    with db.engine.begin() as conn:
        conn.execute(insert(ClinicTranscriptRevision).values(
            id=str(uuid.uuid4()),
            dictation_id=case.dictation_id,
            kind="ASR",
            body=text,
            normalised_text_hash=revisions.text_hash(text),
            original_version_id=case.original_id,
            model_ref="local-test",
        ))
        conn.execute(update(ProcessingJob).where(
            ProcessingJob.recording_id == case.source_id,
        ).values(status="completed"))
        conn.execute(update(Recording).where(
            Recording.id.in_((case.anchor_id, case.source_id)),
        ).values(status="COMPLETED"))
        conn.execute(update(workflow.ClinicWorkflowDictation).where(
            workflow.ClinicWorkflowDictation.id == case.dictation_id,
        ).values(status=workflow.TO_CORRECT))


@pytest.mark.parametrize("query, expected_present", [
    ("", True),
    ("?status=vorbereitung_online", True),
    ("?status=zu_korrigieren", False),
])
def test_interleaving_after_load_entries_before_late_asr_is_coherent(query, expected_present):
    with app.app_context():
        author = _user("interleave1")
        pool = ClinicAuthorPool(name="P1", created_by=author.id)
        db.session.add(pool)
        db.session.commit()
        case = _prep_dictation(author, pool.id)
        author_id = author.id

    fired = {"done": False}

    def racing_loader(actor: int):
        entries = worklist_entries.load_entries(
            actor, include_own_private=True, include_unassigned_pool=False,
        )
        if not fired["done"]:
            fired["done"] = True
            _commit_terminal_asr(case)
        return entries

    flask = _build_app(racing_loader)
    response = _login_client(flask, author_id).get(routes_recordings.PREFIX + query)
    assert response.status_code == 200
    items = response.json["items"]
    if not expected_present:
        assert items == []
    else:
        assert len(items) == 1
        row = items[0]
        assert row["dictation_id"] == case.dictation_id
        assert row["workflow_status"] == workflow.PREP_ONLINE
        assert row["processing_status"] == "PROCESSING"
        assert "text_created" not in row


@pytest.mark.parametrize("query, expected_present", [
    ("", True),
    ("?status=zu_korrigieren", True),
    ("?status=vorbereitung_online", False),
])
def test_interleaving_after_premature_workflow_select_before_asr_is_coherent(query, expected_present):
    with app.app_context():
        author = _user("interleave2")
        pool = ClinicAuthorPool(name="P2", created_by=author.id)
        db.session.add(pool)
        db.session.commit()
        case = _prep_dictation(author, pool.id)
        # Second dictation in TO_ACCEPT makes _acceptance_ids inspect clinic_workflow_dictation first.
        _prep_dictation(author, pool.id, status=workflow.TO_ACCEPT, job_status="completed", rec_status="COMPLETED",
                        asr_text="Abzunehmender Befund.")
        author_id = author.id

    flask = _build_app()
    client = _login_client(flask, author_id)
    statements: list[str] = []
    fired = {"done": False}

    def on_sql(conn, cursor, statement, parameters, context, executemany):
        lowered = statement.lower()
        statements.append(lowered)
        # Fire after the premature _acceptance_ids workflow SELECT, before the main snapshot query.
        if (not fired["done"] and "from clinic_workflow_dictation" in lowered
                and "clinic_dictation" not in lowered):
            fired["done"] = True
            _commit_terminal_asr(case)

    with flask.app_context():
        # Pre-populate the identity map with stale pre-commit workflow & recording rows.
        cached_flow = db.session.get(workflow.ClinicWorkflowDictation, case.dictation_id)
        cached_recording = db.session.get(Recording, case.anchor_id)
        assert cached_flow.status == workflow.PREP_ONLINE
        assert cached_recording.status == "PENDING"
        event.listen(db.engine, "before_cursor_execute", on_sql)
        try:
            response = client.get(routes_recordings.PREFIX + query)
        finally:
            event.remove(db.engine, "before_cursor_execute", on_sql)

    assert fired["done"] is True
    assert response.status_code == 200
    rows = {r["dictation_id"]: r for r in response.json["items"]}
    if not expected_present:
        assert case.dictation_id not in rows
    else:
        row = rows[case.dictation_id]
        assert row["workflow_status"] == workflow.TO_CORRECT
        assert row["processing_status"] == "COMPLETED"
        assert row["text_created"] is True

    # Workflow status + ASR job/revision data came from a single SQL statement, not a split late ASR query.
    snapshot_stmts = [s for s in statements if "clinic_workflow_dictation" in s and "clinic_transcript_revision" in s]
    assert len(snapshot_stmts) == 1
    non_snapshot_selects = [s for s in statements if s not in snapshot_stmts and s.lstrip().startswith("select")]
    assert not any("processing_job" in s or "clinic_transcript_revision" in s for s in non_snapshot_selects)


def test_uncommitted_session_change_is_preserved_not_committed_or_rolled_back():
    with app.app_context():
        author = _user("uncommitted")
        other = _user("other_uncommitted")
        pool = ClinicAuthorPool(name="P3", created_by=author.id)
        db.session.add(pool)
        db.session.commit()
        case = _prep_dictation(author, pool.id, status=workflow.TO_WRITE, job_status=None, rec_status="COMPLETED")
        author_id, other_id = author.id, other.id

    flask = _build_app()
    client = _login_client(flask, author_id)
    with flask.app_context():
        foreign_user = db.session.get(User, other_id)
        foreign_user.name = "Uncommitted-Name"
        flow = db.session.get(workflow.ClinicWorkflowDictation, case.dictation_id)
        flow.priority = workflow.PRIORITY_URGENT
        rec = db.session.get(Recording, case.anchor_id)
        rec.title = "Uncommitted-Title"
        response = client.get(routes_recordings.PREFIX)
        assert response.status_code == 200
        assert response.json["items"][0]["own_title"] == "Uncommitted-Title"
        with db.session.no_autoflush:
            rec.title = "Unflushed-Title"
            no_flush_resp = client.get(routes_recordings.PREFIX)
            assert no_flush_resp.status_code == 200
            assert rec.title == "Unflushed-Title"
        assert foreign_user.name == "Uncommitted-Name"
        assert flow.priority == workflow.PRIORITY_URGENT
        with db.engine.connect() as outside:
            persisted_name = outside.execute(
                select(User.name).where(User.id == other_id),
            ).scalar_one()
            assert persisted_name == "other_uncommitted"
        db.session.rollback()


def test_outcome_columns_match_initial_only_and_alternative_source_rules():
    from src.clinic import recognition_state

    with app.app_context():
        author = _user("alt_author")
        stranger = _user("alt_stranger")
        pool = ClinicAuthorPool(name="P6", created_by=author.id)
        db.session.add(pool)
        db.session.commit()
        case = _prep_dictation(
            author, pool.id, status=workflow.TO_WRITE, job_status=None, rec_status="COMPLETED",
            receipt_format="legacy:recording:{id:012d}:historical",
        )
        foreign_rec = Recording(user_id=stranger.id, title="Fremd", status="FAILED")
        db.session.add(foreign_rec)
        db.session.flush()
        db.session.add(ProcessingJob(
            user_id=stranger.id, recording_id=foreign_rec.id, job_type="transcribe", status="processing",
        ))
        db.session.add(ClinicOriginal(
            dictation_id=case.dictation_id, content_hash="b" * 64, size_bytes=1,
            storage_key="foreign", receipt="{}", origin_ref=f"legacy:recording:{foreign_rec.id}:time=upload",
        ))
        db.session.add(ProcessingJob(
            user_id=author.id, recording_id=case.source_id, job_type="reprocess_transcription", status="processing",
        ))
        db.session.commit()

        for initial_only, expected in ((False, "processing"), (True, "none")):
            cols = recognition_state.outcome_columns(db.engine.dialect.name, initial_only=initial_only)
            row = db.session.query(Recording.status, *cols).select_from(ClinicDictation).join(
                Recording, Recording.id == ClinicDictation.recording_id,
            ).filter(ClinicDictation.id == case.dictation_id).one()
            assert recognition_state.outcome_from_columns(*row[1:], row[0]) == expected
            assert recognition_state.asr_outcomes(
                [db.session.get(ClinicDictation, case.dictation_id)], initial_only=initial_only,
            )[case.dictation_id] == expected


def test_real_prep_with_existing_older_asr_text_remains_legal():
    with app.app_context():
        author = _user("prep_alt")
        pool = ClinicAuthorPool(name="P4", created_by=author.id)
        db.session.add(pool)
        db.session.commit()
        online = _prep_dictation(
            author, pool.id, status=workflow.PREP_ONLINE, job_status=None,
            rec_status="PENDING", asr_text="Vorhandener Alttext online.",
        )
        offline = _prep_dictation(
            author, pool.id, status=workflow.PREP_OFFLINE, job_status="queued",
            rec_status="PENDING", asr_text="Vorhandener Alttext offline.",
        )
        author_id = author.id

    client = _login_client(_build_app(), author_id)
    all_rows = {r["dictation_id"]: r for r in client.get(routes_recordings.PREFIX).json["items"]}
    for did, expected_status in ((online.dictation_id, workflow.PREP_ONLINE),
                                 (offline.dictation_id, workflow.PREP_OFFLINE)):
        assert all_rows[did]["workflow_status"] == expected_status
        assert all_rows[did]["processing_status"] == "COMPLETED"
        assert all_rows[did]["text_created"] is True

    only_online = client.get(f"{routes_recordings.PREFIX}?status={workflow.PREP_ONLINE}").json["items"]
    assert [r["dictation_id"] for r in only_online] == [online.dictation_id]
    assert only_online[0]["processing_status"] == "COMPLETED"
    assert only_online[0]["text_created"] is True
    assert client.get(f"{routes_recordings.PREFIX}?status={workflow.TO_CORRECT}").json["items"] == []


def test_status_filter_excludes_mismatches_and_preserves_admin_foreign_audit():
    with app.app_context():
        admin = _user("audit_admin", is_admin=True, status="active")
        author = _user("audit_author")
        pool = ClinicAuthorPool(name="P5", created_by=admin.id)
        db.session.add(pool)
        db.session.commit()
        wanted = _prep_dictation(
            author, pool.id, status=workflow.TO_CORRECT, job_status="completed",
            rec_status="COMPLETED", asr_text="Korrekturbereiter Text.",
        )
        _prep_dictation(author, pool.id, status=workflow.PREP_ONLINE, job_status="processing")
        _prep_dictation(author, pool.id, status=workflow.TO_ARCHIVE, job_status="completed", rec_status="COMPLETED")
        admin_id = admin.id
        baseline = db.session.execute(select(func.max(AuditEvent.id))).scalar_one() or 0

    response = _login_client(_build_app(), admin_id).get(
        f"{routes_recordings.PREFIX}?status={workflow.TO_CORRECT}",
    )
    assert response.status_code == 200
    assert [r["dictation_id"] for r in response.json["items"]] == [wanted.dictation_id]
    audit.flush()
    with app.app_context():
        audited = AuditEvent.query.filter(
            AuditEvent.id > baseline,
            AuditEvent.actor_user_id == admin_id,
            AuditEvent.event == "recording.content.read",
        ).all()
        assert [row.recording_id for row in audited] == [wanted.anchor_id]


@pytest.mark.parametrize("ref,expected", [
    ("upload:recording:00000042:sample", 42),
    ("legacy:recording:09223372036854775807:", 2**63 - 1),
    ("legacy:recording:9223372036854775808:", None),
    ("legacy:recording:10000000000000000000:", None),
    ("UPLOAD:recording:42:tail", None),
    ("upload:recording:42", None),
    ("upload:recording:+42:tail", None),
    ("upload:recording:٤٢:tail", None),
    ("upload:recording:0000:tail", None),
])
def test_technical_source_id_obeys_existing_legacy_receipt_contract(ref, expected):
    from sqlalchemy import literal
    from src.clinic.recognition_state import linked_recording_id

    with app.app_context():
        column = linked_recording_id(literal(ref), db.engine.dialect.name)
        assert db.session.scalar(select(column)) == expected
