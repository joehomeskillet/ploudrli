"""TPL-01: recording templates and dictation documents (PLAN-templates section 2).

Synthetic users and texts only.
"""
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import DatabaseError

from src.app import app
from src.clinic import dictation_documents as documents
from src.clinic import private_recording_trash as trash
from src.clinic import recording_templates as templates
from src.clinic import registry
from src.clinic.append_only_guards import install_append_only_guards
from src.clinic.models import ClinicDictation, ClinicOriginal, ClinicTranscriptRevision
from src.database import db
from src.models import Recording, User

NEW_TABLES = ("clinic_recording_template", "clinic_dictation_document")
SRC = Path(__file__).resolve().parents[2] / "src" / "clinic"


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _seed_in_app():
    registry.create_clinic_tables(db.engine)
    install_append_only_guards(db.engine)


def _dictation(kind="bericht", purge_at=None):
    tag = secrets.token_hex(4)
    user = User(username=f"tpl_{tag}", email=f"tpl_{tag}@local.test", password="x")
    db.session.add(user)
    db.session.flush()
    recording = Recording(user_id=user.id, title="Synthetic", status="COMPLETED",
                          original_filename="synthetic.wav")
    db.session.add(recording)
    db.session.flush()
    dictation = ClinicDictation(recording_id=recording.id, author_user_id=user.id,
                                configured_recording_type=kind, private_purge_at=purge_at)
    db.session.add(dictation)
    db.session.flush()
    original = ClinicOriginal(dictation_id=dictation.id, content_hash="a" * 64, size_bytes=1,
                              storage_key=f"tpl/{tag}.wav", receipt="{}", origin_ref="synthetic")
    db.session.add(original)
    db.session.flush()
    revision = ClinicTranscriptRevision(dictation_id=dictation.id, kind="HUMAN", body="Synthetischer Text",
                                        normalised_text_hash="b" * 64, original_version_id=original.id,
                                        revision_author_user_id=user.id, created_at=_utcnow())
    db.session.add(revision)
    db.session.commit()
    return user.id, dictation.id, revision.id


def _append(dictation_id, parent, revision_id, user_id, body="## Anlass\nSynthetisch\n", kind="bericht"):
    template = templates.current(kind)
    return documents.append(dictation_id, parent, kind="HUMAN", body_markdown=body,
                            transcript_revision_id=revision_id, template_id=template.id,
                            author_user_id=user_id)


# -- migration ---------------------------------------------------------------

def _seeded(engine):
    with engine.connect() as conn:
        return conn.execute(text(
            "SELECT recording_type, version, created_by_user_id FROM clinic_recording_template "
            "ORDER BY recording_type")).all()


def test_tables_and_seed_on_an_empty_database(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'empty.db'}")
    try:
        registry.create_clinic_tables(engine)
        names = set(inspect(engine).get_table_names())
        assert set(NEW_TABLES) <= names
        rows = _seeded(engine)
        assert sorted(r[0] for r in rows) == sorted(templates.RECORDING_TYPES)
        assert {(r[1], r[2]) for r in rows} == {(1, None)}

        registry.create_clinic_tables(engine)
        assert _seeded(engine) == rows
        assert templates.seed_defaults(engine) == 0
    finally:
        engine.dispose()


def test_tables_and_seed_on_an_existing_database(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'existing.db'}")
    try:
        before = [t for t in db.metadata.tables.values()
                  if t.name.startswith("clinic_") and t.name not in NEW_TABLES]
        db.metadata.create_all(bind=engine, tables=before)
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO clinic_dictation (id, recording_id, author_user_id, "
                              "version_counter) VALUES ('d-keep', 1, 1, 0)"))
        assert not set(NEW_TABLES) & set(inspect(engine).get_table_names())

        registry.create_clinic_tables(engine)
        assert set(NEW_TABLES) <= set(inspect(engine).get_table_names())
        assert len(_seeded(engine)) == len(templates.RECORDING_TYPES)
        with engine.connect() as conn:
            assert conn.execute(text("SELECT id FROM clinic_dictation")).scalars().all() == ["d-keep"]
        registry.create_clinic_tables(engine)
        assert len(_seeded(engine)) == len(templates.RECORDING_TYPES)
    finally:
        engine.dispose()


def test_summary_column_is_added_to_existing_template_versions(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'old-templates.db'}")
    try:
        with engine.begin() as conn:
            # Pre-SUM-02 shape, with two versions of the same type already in use.
            conn.execute(text("""CREATE TABLE clinic_recording_template (
                id VARCHAR(36) PRIMARY KEY, recording_type VARCHAR(32) NOT NULL, version INTEGER NOT NULL,
                body_markdown TEXT NOT NULL, body_hash VARCHAR(64) NOT NULL, letterhead_template_id VARCHAR(36),
                created_by_user_id INTEGER, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
                UNIQUE (recording_type, version))"""))
            conn.execute(text("""INSERT INTO clinic_recording_template
                (id, recording_type, version, body_markdown, body_hash, created_by_user_id)
                VALUES ('old-1', 'bericht', 1, 'Original', 'hash-1', NULL),
                       ('old-2', 'bericht', 2, 'Bearbeitet', 'hash-2', 7)"""))
        for _ in range(2):
            templates.create_tables(engine)
            with engine.connect() as conn:
                rows = conn.execute(text("""SELECT id, version, body_markdown, body_hash,
                    created_by_user_id, summary_markdown FROM clinic_recording_template
                    WHERE recording_type = 'bericht' ORDER BY version""")).all()
            assert rows == [('old-1', 1, 'Original', 'hash-1', None, None),
                            ('old-2', 2, 'Bearbeitet', 'hash-2', 7, None)]
            assert len(_seeded(engine)) == len(templates.RECORDING_TYPES) + 1
    finally:
        engine.dispose()


def test_seed_keeps_an_existing_type_and_fills_only_missing_ones():
    with app.app_context():
        _seed_in_app()
        bericht = templates.current("bericht")
        templates.save("bericht", 1, "## Neu\n", None, actor=None)
        db.session.commit()
        assert templates.seed_defaults(db.engine) == 0
        assert templates.current("bericht").version == 2
        assert templates.get_version("bericht", 1).id == bericht.id
        assert bericht.body_markdown == templates.normalise(templates.DEFAULT_TEMPLATES["bericht"])
        assert "Bitte keine Patientendaten" in templates.current("notiz").body_markdown


# -- templates ---------------------------------------------------------------

def test_save_appends_a_version_and_refuses_a_stale_one():
    with app.app_context():
        _seed_in_app()
        row = templates.save("sitzung", 1, "## Themen\r\nText  \n", None, actor=7)
        db.session.commit()
        assert (row.version, row.created_by_user_id) == (2, 7)
        assert row.body_markdown == "## Themen\nText\n"
        assert row.body_hash == templates.body_hash("## Themen\nText\n")
        with pytest.raises(templates.RecordingTemplateError) as stale:
            templates.save("sitzung", 1, "## Anders\n", None, actor=7)
        assert stale.value.code == "stale_version"
        db.session.rollback()
        assert [v.version for v in templates.versions("sitzung")] == [2, 1]
        with pytest.raises(templates.RecordingTemplateError) as unknown:
            templates.save("unbekannt", 1, "## X\n", None, actor=7)
        assert unknown.value.code == "unknown_recording_type"


# -- documents ---------------------------------------------------------------

def test_append_chain_and_stale_parent():
    with app.app_context():
        _seed_in_app()
        user, dictation, revision = _dictation()
        assert documents.current(dictation) is None
        with pytest.raises(documents.DictationDocumentError) as wrong_first:
            _append(dictation, "not-a-parent", revision, user)
        assert wrong_first.value.code == "stale_parent"
        first = _append(dictation, None, revision, user)
        db.session.commit()
        assert (first.template_version, first.model_ref) == (1, None)
        with pytest.raises(documents.DictationDocumentError) as second_first:
            _append(dictation, None, revision, user)
        assert second_first.value.code == "stale_parent"
        second = _append(dictation, first.id, revision, user, body="## Anlass\nZweite\n")
        db.session.commit()
        with pytest.raises(documents.DictationDocumentError) as old_parent:
            _append(dictation, first.id, revision, user)
        assert old_parent.value.code == "stale_parent"
        db.session.rollback()
        assert documents.current(dictation).id == second.id
        assert [d.id for d in documents.history(dictation)] == [first.id, second.id]
        assert documents.get_for_dictation("other", second.id) is None


def test_append_checks_kind_model_ref_and_revision_binding():
    with app.app_context():
        _seed_in_app()
        user, dictation, revision = _dictation()
        _, _, foreign_revision = _dictation()
        template = templates.current("bericht")
        cases = (
            (dict(kind="AI"), "model_ref_required"),
            (dict(kind="HUMAN", model_ref="m"), "model_ref_not_allowed"),
            (dict(kind="OTHER"), "invalid_kind"),
            (dict(kind="HUMAN", transcript_revision_id=foreign_revision), "unknown_transcript_revision"),
        )
        for overrides, code in cases:
            args = dict(kind="HUMAN", body_markdown="## A\n", transcript_revision_id=revision,
                        template_id=template.id, author_user_id=user)
            args.update(overrides)
            with pytest.raises(documents.DictationDocumentError) as error:
                documents.append(dictation, None, **args)
            assert error.value.code == code
        ai = documents.append(dictation, None, kind="AI", body_markdown="## A\n",
                              transcript_revision_id=revision, template_id=template.id,
                              author_user_id=user, model_ref="local-model")
        db.session.commit()
        assert ai.model_ref == "local-model"


# -- append-only ---------------------------------------------------------------

def _orm_rejected(row, error_type):
    row.body_markdown = "changed"
    with pytest.raises(error_type):
        db.session.flush()
    db.session.rollback()
    db.session.delete(db.session.merge(row))
    with pytest.raises(error_type):
        db.session.flush()
    db.session.rollback()


def test_update_and_delete_are_refused_by_orm_and_raw_sql():
    with app.app_context():
        _seed_in_app()
        user, dictation, revision = _dictation()
        doc = _append(dictation, None, revision, user)
        db.session.commit()
        template = templates.current("bericht")
        _orm_rejected(template, templates.RecordingTemplateError)
        _orm_rejected(db.session.get(documents.ClinicDictationDocument, doc.id),
                      documents.DictationDocumentError)
        for table, key in (("clinic_recording_template", template.id),
                           ("clinic_dictation_document", doc.id)):
            for statement in (f"UPDATE {table} SET body_markdown = 'x' WHERE id = :id",
                              f"DELETE FROM {table} WHERE id = :id"):
                with pytest.raises(DatabaseError, match="append-only"):
                    with db.engine.begin() as conn:
                        conn.execute(text(statement), {"id": key})
        assert db.session.get(documents.ClinicDictationDocument, doc.id).body_markdown.startswith("## Anlass")


# -- private purge -------------------------------------------------------------

def test_private_purge_deletes_documents_only_after_the_deadline():
    with app.app_context():
        _seed_in_app()
        later = _utcnow() + timedelta(days=3)
        user, dictation, revision = _dictation("sitzung", purge_at=later)
        doc = _append(dictation, None, revision, user, body="## Themen\nSynthetisch\n", kind="sitzung")
        db.session.commit()
        doc_id = doc.id

        # Before the deadline the trigger refuses, and the scheduled purge leaves it alone.
        with pytest.raises(DatabaseError, match="append-only"):
            with db.engine.begin() as conn:
                conn.execute(text("DELETE FROM clinic_dictation_document WHERE id = :id"), {"id": doc_id})
        assert trash.purge_expired() == 0
        assert db.session.get(documents.ClinicDictationDocument, doc_id) is not None

        # A report is never purgeable, even with a deadline in the past.
        r_user, report, r_revision = _dictation("bericht", purge_at=_utcnow() - timedelta(days=1))
        report_doc = _append(report, None, r_revision, r_user).id
        db.session.commit()
        with pytest.raises(DatabaseError, match="append-only"):
            with db.engine.begin() as conn:
                conn.execute(text("DELETE FROM clinic_dictation_document WHERE id = :id"),
                             {"id": report_doc})

        with db.engine.begin() as conn:
            conn.execute(text("UPDATE clinic_dictation SET private_purge_at = :t WHERE id = :id"),
                         {"t": _utcnow() - timedelta(minutes=1), "id": dictation})
        db.session.expire_all()
        assert trash.purge_expired() == 1
        db.session.expire_all()
        assert db.session.get(documents.ClinicDictationDocument, doc_id) is None
        assert db.session.get(ClinicDictation, dictation) is None
        assert db.session.get(documents.ClinicDictationDocument, report_doc) is not None


def test_new_modules_stay_small():
    for name in ("recording_templates.py", "dictation_documents.py"):
        assert len((SRC / name).read_text(encoding="utf-8").splitlines()) <= 400
