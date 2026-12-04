"""WP-ACC-07 acceptance against the Flask API, job queue and test database."""

import hashlib
import io
import os
import wave
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from src.app import app, db
from src.clinic import audio_revisions, job_lease, lease, pools, release, revisions, workflow
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.kis import MockKisAdapter
from src.clinic.models import ClinicContextRevision, ClinicDictation, ClinicOriginal, ClinicRelease
from src.models import Group, GroupMembership, ProcessingJob, Recording, User
from src.services.job_queue import job_queue
from src.services.transcription.connectors.clinic_stub import (
    SYNTHETIC_SENTENCES,
    ClinicStubTranscriptionConnector,
)
from tests.clinic.clinic_support import csrf_header, login

BASE = "/api/clinic/v1/dictations"
TEXT = "Fachlich geprüfter Befund."


def _make_wav_bytes(duration_ms: int, rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    nframes = rate * duration_ms // 1000
    with wave.open(buf, "wb") as writer:
        writer.setparams((1, 2, rate, nframes, "NONE", "not compressed"))
        writer.writeframes(b"".join((i % 32767).to_bytes(2, "little") for i in range(nframes)))
    return buf.getvalue()


def _pcm(data: bytes) -> bytes:
    with wave.open(io.BytesIO(data), "rb") as reader:
        return reader.readframes(reader.getnframes())


@pytest.fixture
def scene(monkeypatch, tmp_path):
    monkeypatch.setenv("CLINIC_PROFILE", "staging")
    monkeypatch.setenv("CLINIC_ORIGINALS_ROOT", str(tmp_path))
    monkeypatch.setitem(app.config, "UPLOAD_FOLDER", str(tmp_path))
    # Only synthetic context grants are resolved. No KIS delivery is configured.
    monkeypatch.setitem(app.extensions, "clinic_kis_adapter", MockKisAdapter())

    with app.app_context():
        tag = uuid4().hex[:8]
        actors = {
            role: User(username=f"acc_{role}_{tag}", email=f"{role}_{tag}@local.test",
                       password="synthetic", is_admin=role == "admin")
            for role in ("admin", "author", "typist", "lead")
        }
        db.session.add_all(actors.values())
        db.session.flush()
        ids = {role: user.id for role, user in actors.items()}
        db.session.add_all(ClinicAccountPolicy(user_id=uid, status="active", login_policy="local_only")
                           for uid in ids.values())
        admin, author = ids["admin"], ids["author"]
        pool = pools.ClinicAuthorPool(name=f"acc-authors-{tag}", created_by=admin)
        group = Group(name=f"acc-typists-{tag}", created_by=admin)
        db.session.add_all([pool, group])
        db.session.flush()
        staff_pool = pools.ClinicStaffPool(group_id=group.id, created_by=admin)
        db.session.add(staff_pool)
        db.session.flush()
        db.session.add_all([
            pools.ClinicAuthorPoolMember(pool_id=pool.id, user_id=author, created_by=admin),
            pools.ClinicPoolRoute(author_pool_id=pool.id, staff_pool_id=staff_pool.id, created_by=admin),
        ])
        pools.allow(author, "own", actor_id=admin, actions=("release", "export", "reopen"))
        for role, membership in (("typist", "member"), ("lead", "admin")):
            db.session.add(GroupMembership(group_id=group.id, user_id=ids[role], role=membership))
            pools.allow(ids[role], "pool", actor_id=admin, pool_id=pool.id,
                        actions=("view", "play", "edit", "release", "export"))
        pool_id = pool.id
        db.session.commit()
    return ids, pool_id


@pytest.fixture
def audio_dir():
    # The derived-audio loader captures the root conftest's upload path at app startup.
    with TemporaryDirectory(prefix="acc07-", dir=os.environ["UPLOAD_FOLDER"]) as directory:
        yield Path(directory)


def _dictation(scene, audio_dir, *, text=TEXT, length_ms=4000):
    ids, pool_id = scene
    wav = _make_wav_bytes(length_ms)
    path = audio_dir / f"{uuid4()}.wav"
    key = path.relative_to(os.environ["UPLOAD_FOLDER"]).as_posix()
    path.write_bytes(wav)
    with app.app_context():
        author = ids["author"]
        recording = Recording(user_id=author, title="Synthetisches Diktat",
                              status="COMPLETED", original_filename=path.name)
        db.session.add(recording)
        db.session.flush()
        row = ClinicDictation(recording_id=recording.id, author_user_id=author, pool_id=pool_id)
        db.session.add(row)
        db.session.flush()
        original = ClinicOriginal(dictation_id=row.id, content_hash=hashlib.sha256(wav).hexdigest(),
                                  size_bytes=len(wav), storage_key=key, receipt="stored",
                                  origin_ref="device:synthetic")
        db.session.add_all([original, workflow.ClinicWorkflowDictation(
            id=row.id, author_user_id=author, pool_id=pool_id, status=workflow.TO_CORRECT,
            acceptance_required=False, audio_seconds=length_ms // 1000,
        )])
        db.session.flush()
        audio_revisions.init_audio_revision(row, original, length_ms)
        asr = revisions.add_asr_revision(row, original, "Synthetischer Entwurf.", "clinic-stub-v1")
        revisions.add_human_revision(row, asr, text, author)
        did = row.id
        db.session.commit()
    return did, path


def _client(user_id):
    client = login(user_id)
    client.environ_base["HTTP_X_CSRF_TOKEN"] = csrf_header(client)["X-CSRFToken"]
    return client


def _expect(response, status):
    assert response.status_code == status, response.get_data(as_text=True)
    return response


def _get(client, did, endpoint):
    return _expect(client.get(f"{BASE}/{did}/{endpoint}"), 200).json


def _post(client, did, endpoint, payload=None, *, etag=None):
    headers = {"Idempotency-Key": str(uuid4())}
    if etag is not None:
        headers["If-Match"] = etag
    return client.post(f"{BASE}/{did}/{endpoint}", json=payload, headers=headers)


def _bind(client, did, case):
    bound = _expect(_post(client, did, "context", {"case_reference": case}), 201)
    assert bound.json["case_display"] == case


def _acquire(client, did):
    return _expect(_post(client, did, "leases"), 200).json


def _release_lease(client, did, held):
    _expect(_post(client, did, "leases/release", {
        "lease_id": held["lease_id"], "generation": held["generation"],
    }), 200)


def _save(client, did, held, snapshot, text):
    return _post(client, did, "correction/save", {
        "text": text, "audio_position_ms": 0, "lease_generation": held["generation"],
        "expected_text_revision_id": snapshot["text_revision_id"],
    }, etag=snapshot["etag"])


def _post_release(client, did, held, review, **overrides):
    binding = review["binding"]
    return _post(client, did, "releases", {
        **binding["release"], "original_version_id": binding["audio_revision_id"],
        "lease_id": held["lease_id"], "lease_generation": held["generation"],
        "confirmed_content": True, "confirmed_context": True, "document_type": "report",
        **overrides,
    }, etag=review["etag"])


def _export(client, did, text_id, fmt, release_id):
    return _post(client, did, "exports", {"revision_id": text_id, "format": fmt, "release_id": release_id})


def _accepted(client, did):
    return _get(client, did, "output-targets?mode=accepted")


def _assert_foreign_text_fk(did, actor, binding, foreign_text, foreign_hash, *, count):
    """Issue the insert directly and confirm the database rejected the ownership FK."""
    table = ClinicRelease.__table__
    values = dict(
        dictation_id=did, audio_revision_id=binding["audio_revision_id"],
        context_revision_id=binding["context_revision_id"], actor_user_id=actor,
        transcript_revision_id=foreign_text, text_hash=foreign_hash,
        document_type="report", release_type="clinical_final", authorization_decision="{}",
    )
    with app.app_context(), db.engine.connect() as conn:
        sqlite = conn.dialect.name == "sqlite"
        if sqlite:
            previous = conn.exec_driver_sql("PRAGMA foreign_keys").scalar_one()
            conn.exec_driver_sql("PRAGMA foreign_keys=ON")
            assert conn.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
        try:
            with pytest.raises(IntegrityError) as error, conn.begin_nested():
                conn.execute(table.insert().values(**values))
            if sqlite:
                assert error.value.orig.sqlite_errorname == "SQLITE_CONSTRAINT_FOREIGNKEY"
            else:
                assert error.value.orig.diag.constraint_name == "fk_clinic_release_transcript_same_dictation"
            assert conn.scalar(select(func.count()).select_from(table).where(table.c.dictation_id == did)) == count
        finally:
            conn.rollback()
            if sqlite:
                conn.exec_driver_sql(f"PRAGMA foreign_keys={previous}")


@pytest.mark.parametrize("changed", ["context", "text"])
def test_t_020_release_binds_exact_versions_then_invalidates_over_http(scene, audio_dir, changed):
    """T-020: Both changes start with an independently verified active release."""
    actor = scene[0]["author"]
    client = _client(actor)
    did, _ = _dictation(scene, audio_dir)
    held = _acquire(client, did)
    _bind(client, did, "SYN-0020")
    review = _get(client, did, "review")
    binding = review["binding"]
    text_id, context_id = binding["text_revision_id"], binding["context_revision_id"]
    release_id = _expect(_post_release(client, did, held, review), 201).json["release_id"]

    with app.app_context():
        stored = db.session.get(ClinicRelease, release_id)
        dictation = db.session.get(ClinicDictation, did)
        assert (stored.dictation_id, stored.audio_revision_id, stored.transcript_revision_id,
                stored.context_revision_id, stored.text_hash, stored.document_type, stored.actor_user_id) == (
                    did, binding["audio_revision_id"], text_id, context_id, revisions.text_hash(TEXT), "report", actor,
                )
        assert audio_revisions.current_audio_revision(dictation).id == stored.audio_revision_id
        assert revisions.current_revision(dictation).id == stored.transcript_revision_id
        assert db.session.get(ClinicContextRevision, context_id).case_ref == "SYN-0020"
        assert release.active_release(dictation).id == release_id
    assert _accepted(client, did)["release_id"] == release_id

    if changed == "context":
        _bind(client, did, "SYN-0021")
        current = _get(client, did, "review")["binding"]
        assert current["context_revision_id"] != context_id
        assert current["text_revision_id"] == text_id
        with app.app_context():
            supersession = db.session.query(release.ClinicReleaseSupersession).filter_by(release_id=release_id).one()
            assert supersession.reason == "context_changed"
    else:
        snapshot = _get(client, did, "correction")
        new_text = "Geänderter Befund."
        saved = _expect(_save(client, did, held, snapshot, new_text), 200).json
        assert saved["text_revision_id"] != text_id
        current = _get(client, did, "correction")
        assert (current["text_revision_id"], current["text"]) == (saved["text_revision_id"], new_text)

    assert _get(client, did, "detail")["status_axes"]["output"] == "NOT_RELEASED"
    assert _accepted(client, did)["release_id"] is None
    assert _expect(_export(client, did, text_id, "txt", release_id), 409).json["code"] == "NOT_RELEASED"
    with app.app_context():
        assert release.active_release(db.session.get(ClinicDictation, did)) is None
        assert db.session.get(ClinicRelease, release_id).transcript_revision_id == text_id


@pytest.mark.parametrize("role", ["author", "typist", "lead"])
def test_x_002_foreign_current_and_historical_text_refused_at_release_and_export(scene, audio_dir, role):
    """X-002: The same actor can release and export A using A's own binding."""
    actor = scene[0][role]
    author = _client(scene[0]["author"])
    client = _client(actor)
    did_a, _ = _dictation(scene, audio_dir)
    did_b, _ = _dictation(scene, audio_dir, text="Fremder Befund B.")
    for did, case in ((did_a, "SYN-0101"), (did_b, "SYN-0102")):
        bound_lease = _acquire(author, did)
        _bind(author, did, case)
        _release_lease(author, did, bound_lease)

    with app.app_context():
        foreign = [(row.id, row.normalised_text_hash)
                   for row in revisions.history(db.session.get(ClinicDictation, did_b))]
        assert len(foreign) == 2

    held_a = _acquire(client, did_a)
    review_a = _get(client, did_a, "review")
    binding = review_a["binding"]
    for foreign_id, foreign_hash in foreign:
        denied = _post_release(client, did_a, held_a, review_a,
                               transcript_revision_id=foreign_id, text_sha256=foreign_hash)
        assert _expect(denied, 409).json["code"] == "STALE_REVISION"
        _assert_foreign_text_fk(did_a, actor, binding, foreign_id, foreign_hash, count=0)

    a_release = _expect(_post_release(client, did_a, held_a, review_a), 201).json["release_id"]
    held_b = _acquire(client, did_b)
    review_b = _get(client, did_b, "review")
    b_release = _expect(_post_release(client, did_b, held_b, review_b), 201).json["release_id"]
    text_a = binding["text_revision_id"]
    for fmt in ("docx", "txt"):
        for foreign_id, _ in foreign:
            _expect(_export(client, did_a, foreign_id, fmt, a_release), 404)
        assert _expect(_export(client, did_a, text_a, fmt, b_release), 409).json["code"] == "NOT_RELEASED"
        result = _expect(_export(client, did_a, text_a, fmt, a_release), 201).json
        assert (result["release_id"], result["revision_id"]) == (a_release, text_a)
        output = _expect(client.get(f"{BASE}/{did_a}/exports/{result['id']}/download"), 200)
        assert output.data


def test_x_009_expired_lease_old_save_and_late_asr_leave_correction_current(scene, monkeypatch):
    """X-009: Process the same queued upload job only after the new holder saves."""
    ids, _ = scene
    monkeypatch.setattr("src.utils.audio_conversion.AUDIO_COMPRESS_UPLOADS", False)
    monkeypatch.setattr("src.services.recording_ingestion.CONVERT_WORKERS", 0)
    stub = ClinicStubTranscriptionConnector({})
    monkeypatch.setattr("src.services.transcription.get_connector", lambda: stub)

    author = _client(ids["author"])
    upload = _expect(author.post("/upload", data={
        "file": (io.BytesIO(_make_wav_bytes(2000)), "late_asr.wav"),
        "from_recorder": "true", "clinic_take_id": str(uuid4()), "title": "Synthetisches Diktat X-009",
    }, content_type="multipart/form-data"), 202).json
    did, source_id = upload["dictation_id"], upload["id"]
    with app.app_context():
        job = db.session.query(ProcessingJob).filter_by(recording_id=source_id, job_type="transcribe").one()
        assert job.status == "queued"
        job_id = job.id
        # Advance the ASR wait without a sleep. The job remains queued.
        job.created_at -= timedelta(minutes=10)
        db.session.commit()
    sent = _expect(_post(author, did, "send", {}, etag=_get(author, did, "detail")["etag"]), 200).json
    _expect(_post(author, did, "asr/skip", {}, etag=sent["etag"]), 200)

    old_client = _client(ids["typist"])
    new_client = _client(ids["lead"])
    old_lease = _acquire(old_client, did)
    old_snapshot = _get(old_client, did, "correction")
    with app.app_context():
        lease.current(did).expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.session.commit()
    assert _get(old_client, did, "leases")["held"] is False
    new_lease = _expect(_post(new_client, did, "leases/takeover", {"confirm": True}), 200).json
    assert new_lease["generation"] == old_lease["generation"] + 1
    assert new_lease["holder_user_id"] == ids["lead"]
    saved = _expect(_save(new_client, did, new_lease, _get(new_client, did, "correction"), TEXT), 200).json
    text_id = saved["text_revision_id"]
    denied = _save(old_client, did, old_lease, old_snapshot, "Veralteter Schreibzugriff.")
    assert _expect(denied, 409).json["code"] == "LEASE_STALE"
    assert _get(new_client, did, "correction")["text_revision_id"] == text_id

    with app.app_context():
        # Claim this upload's job without running any unrelated test's queued work.
        job = db.session.get(ProcessingJob, job_id)
        assert job.status == "queued"
        for key, value in job_lease.claim_values(datetime.utcnow()).items():
            setattr(job, key, value)
        job.status = "processing"
        db.session.commit()
        job_queue._process_job(job)
        db.session.expire_all()
        assert db.session.get(ProcessingJob, job_id).status == "completed"
        row = db.session.get(ClinicDictation, did)
        human, side = revisions.history(row)
        assert (human.id, human.kind, human.body) == (text_id, revisions.KIND_HUMAN, TEXT)
        assert (side.kind, side.body, side.parent_revision_id) == (
            revisions.KIND_ASR, "\n".join(SYNTHETIC_SENTENCES), text_id,
        )
        assert revisions.is_flagged(row, side)
        assert revisions.current_revision(row).id == text_id
        for recording_id in (row.recording_id, source_id):
            assert db.session.get(Recording, recording_id).transcription == TEXT

    current = _get(new_client, did, "correction")
    assert (current["text_revision_id"], current["text"]) == (text_id, TEXT)


def test_t_061_t_020_foreign_transcript_insert_violates_composite_fk(scene, audio_dir):
    """T-061 and T-020: A new release of A cannot bind an existing revision of B."""
    actor = scene[0]["author"]
    client = _client(actor)
    did_a, _ = _dictation(scene, audio_dir)
    did_b, _ = _dictation(scene, audio_dir, text="Fremder Befund B.")
    held = _acquire(client, did_a)
    _bind(client, did_a, "SYN-0061")
    review = _get(client, did_a, "review")
    with app.app_context():
        row = revisions.current_revision(db.session.get(ClinicDictation, did_b))
        foreign, digest = row.id, row.normalised_text_hash
    _assert_foreign_text_fk(did_a, actor, review["binding"], foreign, digest, count=0)
    # The corresponding release with the local transcript succeeds.
    own = _expect(_post_release(client, did_a, held, review), 201).json["release_id"]
    assert _accepted(client, did_a)["release_id"] == own


def test_t_062_post_release_autosave_with_old_generation_and_etag_is_refused(scene, audio_dir):
    """T-062: Both the release binding and transcript history survive a stale save."""
    ids, _ = scene
    did, _ = _dictation(scene, audio_dir)
    author, typist, lead = (_client(ids[role]) for role in ("author", "typist", "lead"))
    author_lease = _acquire(author, did)
    _bind(author, did, "SYN-0062")
    _release_lease(author, did, author_lease)
    # Simulate a typist's tab retaining a lease and ETag while another holder releases.
    old_lease = _acquire(typist, did)
    old = _get(typist, did, "correction")
    new_lease = _expect(_post(lead, did, "leases/takeover", {"confirm": True}), 200).json
    assert new_lease["generation"] == old_lease["generation"] + 1
    released = _expect(_save(lead, did, new_lease, _get(lead, did, "correction"), "Freigegebener Befund."), 200).json
    review = _get(lead, did, "review")
    release_id = _expect(_post_release(lead, did, new_lease, review), 201).json["release_id"]
    assert released["etag"] != old["etag"]
    assert released["text_revision_id"] != old["text_revision_id"]

    denied = _save(typist, did, old_lease, old, "Verspäteter Autosave.")
    assert _expect(denied, 409).json["code"] == "LEASE_STALE"
    output = _accepted(author, did)
    assert (output["release_id"], output["released_revision_id"]) == (release_id, released["text_revision_id"])
    with app.app_context():
        row = db.session.get(ClinicDictation, did)
        stored = release.active_release(row)
        assert stored.id == release_id
        assert stored.audio_revision_id == review["binding"]["audio_revision_id"]
        assert stored.context_revision_id == review["binding"]["context_revision_id"]
        assert stored.transcript_revision_id == released["text_revision_id"]
        assert stored.text_hash == revisions.text_hash("Freigegebener Befund.")
        head = revisions.current_revision(row)
        assert (head.id, head.body) == (stored.transcript_revision_id, "Freigegebener Befund.")
        assert len(revisions.history(row)) == 3


def test_x4_007_sixteen_edl_undos_keep_original_and_old_release_invalid(scene, audio_dir):
    """X4-007: Every undo restores its preceding revision, through the 16th edit."""
    client = _client(scene[0]["author"])
    did, path = _dictation(scene, audio_dir, length_ms=10000)
    original = path.read_bytes()
    original_hash = hashlib.sha256(original).hexdigest()
    held = _acquire(client, did)
    _bind(client, did, "SYN-4007")
    review = _get(client, did, "review")
    binding = review["binding"]
    base_audio_id, text_id = binding["audio_revision_id"], binding["text_revision_id"]
    release_id = _expect(_post_release(client, did, held, review), 201).json["release_id"]
    initial = _expect(_export(client, did, text_id, "docx", release_id), 201).json
    download = f"{BASE}/{did}/exports/{initial['id']}/download"
    _expect(client.get(download), 200)

    # Finalized dictations must be reopened before audio edits can begin.
    finished = _get(client, did, "review")
    reopened = client.post("/api/clinic/v1/parity/commands", headers={"Idempotency-Key": str(uuid4())}, json={
        "command": "reopen_dictation", "request_id": str(uuid4()),
        "expected_revision": finished["revision"] + 1, "payload": {"dictation_id": did, "reason": "Audio kürzen"},
    })
    _expect(reopened, 200)
    working = _get(client, did, "correction")
    assert working["text_revision_id"] != text_id
    assert (working["audio_revision_id"], working["text"]) == (base_audio_id, TEXT)
    assert _accepted(client, did)["release_id"] is None

    def audio_edit(operation, audio_id, **fields):
        return _post(client, did, "audio-edits", {
            "operation": operation, "audio_revision_id": audio_id,
            "lease_generation": held["generation"], **fields,
        })

    ids = [base_audio_id]
    for _ in range(16):
        cut = _expect(audio_edit("cut", ids[-1], start_ms=100, end_ms=200), 200).json
        assert cut["previous_revision_id"] == ids[-1]
        assert cut["revision_id"] not in ids
        ids.append(cut["revision_id"])

    edited = _get(client, did, "audio-revisions/current")
    assert (edited["revision_id"], edited["undo_depth"], edited["redo_depth"]) == (ids[-1], 16, 0)
    original_pcm = _pcm(original)
    edited_pcm = _pcm(_expect(client.get(f"{BASE}/{did}/audio/derived"), 200).data)
    assert edited_pcm == original_pcm[:100 * 32] + original_pcm[1700 * 32:]

    for index in range(16, 0, -1):
        undone = _expect(audio_edit("undo", ids[index]), 200).json
        assert (undone["previous_revision_id"], undone["revision_id"]) == (ids[index], ids[index - 1])
    assert _expect(audio_edit("undo", base_audio_id), 409).json["code"] == "REVISION_CONFLICT"
    state = _get(client, did, "audio-revisions/current")
    assert (state["revision_id"], state["undo_depth"], state["redo_depth"]) == (base_audio_id, 0, 16)
    assert _pcm(_expect(client.get(f"{BASE}/{did}/audio/derived"), 200).data) == original_pcm

    assert path.read_bytes() == original
    with app.app_context():
        stored = db.session.query(ClinicOriginal).filter_by(dictation_id=did).one()
        assert stored.content_hash == original_hash
        assert release.active_release(db.session.get(ClinicDictation, did)) is None
    current = _get(client, did, "correction")
    assert (current["audio_revision_id"], current["text_revision_id"], current["text"]) == (
        base_audio_id, working["text_revision_id"], TEXT,
    )
    for fmt in ("docx", "txt"):
        assert _expect(_export(client, did, text_id, fmt, release_id), 409).json["code"] == "NOT_RELEASED"
        assert _expect(_export(
            client, did, working["text_revision_id"], fmt, release_id,
        ), 409).json["code"] == "NOT_RELEASED"
    _expect(client.get(download), 404)
