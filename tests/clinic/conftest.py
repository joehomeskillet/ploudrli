"""Fixtures for the clinic tests.

SHARED-DB: the app uses one throwaway database for the whole pytest session and
the clinic services commit, so a per-test rollback is not enough. Every fixture
removes the rows it made, and ``clinic_isolation`` runs around every test: it
removes all clinic_* rows and the users and recordings the test created. The
immutability triggers on clinic_original_version are switched off only for this
clean-up and put back right after.
"""

import secrets

import pytest
from sqlalchemy import delete, inspect, select, text

from sqlalchemy.sql.ddl import sort_tables

from src.app import app, db
from src.clinic import policy
from src.clinic.models import install_clinic_guards
from src.services import audit
from src.clinic import registry as _clinic_registry  # noqa: F401  (all clinic tables on the metadata)
from src.clinic.audit_db_guards import remove_audit_db_guards
from src.clinic.append_only_guards import (
    APPEND_ONLY_TABLES,
    install_append_only_guards,
    trigger_names,
)
from src.clinic.audio_db_guards import (
    AUDIO_IMMUTABLE_TABLES,
    install_audio_db_guards,
    trigger_names as audio_trigger_names,
)
from src.clinic.output_db_guards import install_output_db_guards
from src.clinic.correction_db_guards import install_correction_db_guards
from src.models import (
    AuditEvent, Group, GroupMembership, ProcessingJob, Recording, RecordingTag, SystemSetting,
    Tag, User,
)
from tests.clinic.clinic_support import SECRET_MARKER

# Claim takes a queued row and the orphan sweep requeues a processing row.
# Each pytest process has its own database (root conftest), so a file lock
# cannot hide rows an earlier module in this process left behind. Park those
# rows before the test creates its own, and leave them parked.
_QUEUE_DB_MODULES = (
    'test_job_lease', 'test_job_queue_owner', 'test_llm_decoupling',
    'test_job_failed_on_recording_failed',
)


@pytest.fixture(autouse=True)
def _dispose_test_app_engines():
    """Close pools of per-test Flask apps without depending on garbage collection.

    Patches ``db.init_app`` by hand instead of through ``monkeypatch``: an autouse fixture that
    requests ``monkeypatch`` makes its undo run after every other fixture's teardown, so a test that
    monkeypatches ``db.session.commit`` would still see its patch while ``clinic_db`` cleans up.
    """
    test_apps = []
    init_app = db.init_app

    def track_app(test_app):
        init_app(test_app)
        test_apps.append(test_app)

    db.init_app = track_app
    try:
        yield
    finally:
        db.init_app = init_app
    for test_app in reversed(test_apps):
        with test_app.app_context():
            db.session.remove()
            for engine in db.engines.values():
                engine.dispose()


def _retire_foreign_jobs():
    with app.app_context():
        ProcessingJob.query.filter(
            ProcessingJob.status.in_(('queued', 'processing'))
        ).update({'status': 'failed'}, synchronize_session=False)
        db.session.commit()


@pytest.fixture(autouse=True)
def _queue_table_quiet(request):
    """No claimable or sweepable ProcessingJob rows from an earlier module."""
    name = request.module.__name__.rsplit('.', 1)[-1]
    if name in _QUEUE_DB_MODULES:
        _retire_foreign_jobs()
    yield


@pytest.fixture
def clinic_on(monkeypatch):
    """CSRF off (the tests post JSON without a token). The clinic policy always applies."""
    monkeypatch.setitem(app.config, 'WTF_CSRF_ENABLED', False)


@pytest.fixture
def clinic_off(monkeypatch):
    """Retired CLINIC_MODE removed from the environment: the product stays the same."""
    monkeypatch.delenv('CLINIC_MODE', raising=False)
    monkeypatch.setitem(app.config, 'WTF_CSRF_ENABLED', False)


@pytest.fixture
def legacy_kis_delivery(monkeypatch):
    """Set the retired flag. It cannot enable a KIS write."""
    monkeypatch.setenv('CLINIC_PROFILE', 'staging')
    monkeypatch.setenv('CLINIC_KIS_DELIVERY_ENABLED', '1')


@pytest.fixture(autouse=True)
def _no_policy_providers():
    policy.clear_providers()
    yield
    policy.clear_providers()


@pytest.fixture
def world(_queue_table_quiet):
    """Authors a and b (same routing pool in a later work package), one admin.

    Each author owns one recording. The clinic policy must close every remaining
    upstream path to the other author's recording.
    """
    w = {}
    with app.app_context():
        tag = secrets.token_hex(4)
        users = {}
        for name, admin in (('a', False), ('b', False), ('admin', True)):
            user = User(username=f'cl_{name}_{tag}', email=f'cl_{name}_{tag}@local.test',
                        password='x', is_admin=admin)
            db.session.add(user)
            users[name] = user
        db.session.flush()
        w.update({f'user_{k}': v.id for k, v in users.items()})
        rec_a = Recording(user_id=users['a'].id, title='A own dictation', status='COMPLETED',
                          original_filename='a.wav', transcription=f'{SECRET_MARKER}A')
        rec_b = Recording(user_id=users['b'].id, title='B dictation', status='COMPLETED',
                          original_filename='b.wav', transcription=f'{SECRET_MARKER}B',
                          summary=f'{SECRET_MARKER}B-summary')
        db.session.add_all([rec_a, rec_b])
        db.session.flush()
        # Any bearer string: the app accepts no API token, so no token row exists.
        plain = f'tok-{secrets.token_urlsafe(16)}'
        job_a = ProcessingJob(user_id=users['a'].id, recording_id=rec_a.id, job_type='transcribe', status='queued')
        job_b = ProcessingJob(user_id=users['b'].id, recording_id=rec_b.id, job_type='transcribe', status='queued')
        # a failed new upload: DELETE on it removes its recording as well
        job_a_new = ProcessingJob(user_id=users['a'].id, recording_id=rec_a.id, job_type='summarize',
                                  status='failed', is_new_upload=True)
        db.session.add_all([job_a, job_b, job_a_new])
        db.session.commit()
        w.update(job_a=job_a.id, job_b=job_b.id, job_a_new=job_a_new.id)
        w.update(rec_a=rec_a.id, rec_b=rec_b.id, token=plain)
    yield w
    with app.app_context():
        db.session.rollback()
        if db.engine.dialect.name == "postgresql":
            _purge_clinic_rows()  # foreign keys are enforced: clinic rows first
        ProcessingJob.query.filter(ProcessingJob.recording_id.in_([w['rec_a'], w['rec_b']])).delete(
            synchronize_session=False)
        for key in ('rec_a', 'rec_b'):
            obj = db.session.get(Recording, w[key])
            if obj is not None:
                db.session.delete(obj)
        SystemSetting.query.filter(SystemSetting.key.in_(
            ['enable_internal_sharing'])).delete(synchronize_session=False)
        # clinic_isolation removes these accounts after the test's other recordings and tags.
        db.session.commit()


_ORIGINAL_TABLE = "clinic_original_version"
_ORIGINAL_TRIGGERS = ("clinic_original_immutable", "clinic_original_no_delete")
_TRANSCRIPT_TABLE = "clinic_transcript_revision"
_TRANSCRIPT_TRIGGERS = ("clinic_transcript_immutable", "clinic_transcript_no_delete")
_FIXED_GUARDED_TABLES = (_ORIGINAL_TABLE, _TRANSCRIPT_TABLE, "clinic_archive_event")


def _guarded_tables():
    present = set(inspect(db.engine).get_table_names())
    return [
        name
        for name in (*_FIXED_GUARDED_TABLES, *APPEND_ONLY_TABLES, *AUDIO_IMMUTABLE_TABLES)
        if name in present
    ]


def _clinic_tables_children_first(conn):
    present = set(inspect(conn).get_table_names())
    own = [
        table
        for table in db.metadata.tables.values()
        if table.name.startswith("clinic_") and table.name in present
    ]
    return list(reversed(sort_tables(own)))


def _sqlite_cleanup_key(conn):
    return (
        conn.exec_driver_sql("PRAGMA main.schema_version").scalar_one(),
        tuple(db.metadata.tables.values()),
    )


def _purge_sqlite_without_rebuilding_guards(conn):
    # An unchanged schema version means the guards installed by the last purge
    # still apply. If the test changed any DDL, use the full reset to restore them.
    # The cached table plan still checks which tables contain rows each time.
    plan = conn.info.get("clinic_cleanup_plan")
    if plan is None or plan[0] != _sqlite_cleanup_key(conn):
        return False
    _, tables, query, names = plan
    occupied = set(conn.exec_driver_sql(query, names).scalars()) if tables else set()
    # Some fixtures register more guards in APPEND_ONLY_TABLES during the run.
    if not occupied.isdisjoint((
        *_FIXED_GUARDED_TABLES, *APPEND_ONLY_TABLES, *AUDIO_IMMUTABLE_TABLES,
    )):
        return False
    for table in tables:
        if table.name in occupied:
            conn.execute(table.delete())
    return True


def _reinstall_product_db_guards(engine):
    """Restore the same product guards initialize_database installs."""
    install_clinic_guards(engine)
    install_append_only_guards(engine)
    install_audio_db_guards(engine)
    install_output_db_guards(engine)
    install_correction_db_guards(engine)


def _purge_clinic_rows():
    db.session.rollback()
    engine = db.engine
    dialect = engine.dialect.name
    with engine.begin() as conn:
        if dialect == "sqlite" and _purge_sqlite_without_rebuilding_guards(conn):
            return
        tables = _clinic_tables_children_first(conn)
        if dialect == "sqlite":
            for trigger in (
                *_ORIGINAL_TRIGGERS,
                *_TRANSCRIPT_TRIGGERS,
                "clinic_archive_no_update",
                "clinic_archive_no_delete",
                "clinic_lease_generation_monotone",
                *(name for table in APPEND_ONLY_TABLES for name in trigger_names(table)),
                *(name for table in AUDIO_IMMUTABLE_TABLES for name in audio_trigger_names(table)),
            ):
                conn.execute(text("DROP TRIGGER IF EXISTS " + trigger))
        elif dialect == "postgresql":
            for table_name in _guarded_tables():
                conn.execute(text("ALTER TABLE " + table_name + " DISABLE TRIGGER USER"))
        for table in tables:
            conn.execute(table.delete())
        if dialect == "postgresql":
            for table_name in _guarded_tables():
                conn.execute(text("ALTER TABLE " + table_name + " ENABLE TRIGGER USER"))
    if dialect == "sqlite":
        _reinstall_product_db_guards(engine)
        with engine.connect() as conn:
            format_table = conn.dialect.identifier_preparer.format_table
            query = " UNION ALL ".join(
                f"SELECT ? WHERE EXISTS (SELECT 1 FROM {format_table(table)})" for table in tables
            )
            conn.info["clinic_cleanup_plan"] = (
                _sqlite_cleanup_key(conn), tables, query, tuple(table.name for table in tables),
            )


def _purge_upstream_dependents(user_ids, recording_ids):
    """PostgreSQL enforces foreign keys that SQLite ignores: remove the upstream
    rows (usage, shares, tags and so on) that point at accounts or recordings
    this test created, children first, before those parents are deleted."""
    own = {"user": user_ids or [0], "recording": recording_ids or [0]}
    skip = {"user", "recording"}
    tables = [t for t in db.metadata.tables.values()
              if not t.name.startswith("clinic_") and t.name not in skip]
    with db.engine.begin() as conn:
        for table in reversed(sort_tables(tables)):
            for fk in table.foreign_keys:
                parent = fk.column.table.name
                if parent in own and fk.column.name == "id":
                    conn.execute(table.delete().where(fk.parent.notin_(own[parent])))


def _purge_audit_rows():
    """Audit rows outlive their test while SQLite reuses the ids of deleted users and
    recordings, so a later test that filters by actor or recording id sees the rows (and
    dedup keys) of an earlier one. Drain the writer queue first so that no row of this
    process arrives after the purge; reset the in-memory dedup map as well."""
    audit.flush()
    db.session.rollback()
    remove_audit_db_guards(db.engine)  # the test may have re-run initialize_database()
    AuditEvent.query.delete(synchronize_session=False)
    db.session.commit()
    audit.reset_memory()


_ORPHAN_DELETES = (
    delete(ProcessingJob).where(ProcessingJob.recording_id.notin_(select(Recording.id))),
    delete(RecordingTag).where(RecordingTag.recording_id.notin_(select(Recording.id))),
    delete(RecordingTag).where(RecordingTag.tag_id.in_(
        select(Tag.id).where(Tag.user_id.notin_(select(User.id)))
    )),
    delete(Tag).where(Tag.user_id.notin_(select(User.id))),
    # Bulk deletes skip the ORM cascade: memberships of deleted accounts would attach to
    # the next account that reuses the id (PAR-ADM-001 admin saw foreign memberships).
    delete(GroupMembership).where(
        GroupMembership.user_id.notin_(select(User.id))
        | GroupMembership.group_id.notin_(select(Group.id))
    ),
)


def _purge_orphan_jobs():
    """SQLite does not enforce foreign keys: a job left behind for a deleted recording
    would collide on (recording_id, job_type) when a later test reuses that recording id.
    Tags of deleted accounts and their recording links leak into later tests the same way."""
    db.session.rollback()
    for statement in _ORPHAN_DELETES:
        db.session.execute(statement, execution_options={"synchronize_session": False})
    db.session.commit()


def _purge_new_accounts(user_ids, recording_ids):
    db.session.rollback()
    if db.engine.dialect.name == "postgresql":
        _purge_upstream_dependents(user_ids, recording_ids)
    Recording.query.filter(~Recording.id.in_(recording_ids or [0])).delete(
        synchronize_session=False
    )
    db.session.commit()
    User.query.filter(~User.id.in_(user_ids or [0])).delete(synchronize_session=False)
    db.session.commit()
    _purge_orphan_jobs()


@pytest.fixture(scope="session", autouse=True)
def _clinic_tables_exist():
    """Every clinic table exists before the first test of the process. Several test
    modules create their tables lazily (db.create_all in their own fixture), so a module
    that needs one it does not create passed or failed with the order xdist chose."""
    with app.app_context():
        db.create_all()
    yield


@pytest.fixture(autouse=True)
def clinic_isolation():
    with app.app_context():
        _purge_clinic_rows()
        _purge_audit_rows()
        _purge_orphan_jobs()
        users = [row[0] for row in db.session.query(User.id).all()]
        recordings = [row[0] for row in db.session.query(Recording.id).all()]
    yield
    with app.app_context():
        _purge_clinic_rows()
        _purge_audit_rows()
        _purge_new_accounts(users, recordings)
