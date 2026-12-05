"""Regression checks for the SQLite clinic fixture's guard lifecycle."""

import pytest
from flask import Flask
from sqlalchemy import Column, Integer, Table, select

from src.app import db
from src.clinic.append_only_guards import APPEND_ONLY_TABLES, install_append_only_guards
from src.clinic.models import ClinicContextRevision, ClinicDictation
from src.clinic.output_db_guards import OUTPUT_GUARDED_TABLES
from src.models import Recording, User

from tests.clinic.conftest import _purge_clinic_rows


@pytest.fixture
def sqlite_clinic_db(tmp_path):
    fixture_app = Flask(__name__)
    fixture_app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{tmp_path / 'isolation.db'}"
    db.init_app(fixture_app)
    with fixture_app.app_context():
        db.create_all()
        yield


def test_empty_cleanup_keeps_guards_and_repairs_schema_changes(sqlite_clinic_db):
    _purge_clinic_rows()
    with db.engine.connect() as conn:
        version = conn.exec_driver_sql("PRAGMA schema_version").scalar_one()

    _purge_clinic_rows()
    with db.engine.begin() as conn:
        assert conn.exec_driver_sql("PRAGMA schema_version").scalar_one() == version
        conn.exec_driver_sql("DROP TRIGGER clinic_original_no_delete")

    _purge_clinic_rows()
    with db.engine.connect() as conn:
        assert conn.exec_driver_sql(
            "SELECT name FROM sqlite_master WHERE type = 'trigger' AND name = ?",
            ("clinic_original_no_delete",),
        ).scalar_one() == "clinic_original_no_delete"


def test_cleanup_respects_output_guards_registered_during_the_run(sqlite_clinic_db, monkeypatch):
    table = ClinicContextRevision.__tablename__
    monkeypatch.setitem(APPEND_ONLY_TABLES, table, OUTPUT_GUARDED_TABLES[table])
    install_append_only_guards(db.engine)
    _purge_clinic_rows()

    author = User(username="test-author", email="author@example.test", password="x")
    db.session.add(author)
    db.session.flush()
    recording = Recording(user_id=author.id, title="Synthetic")
    db.session.add(recording)
    db.session.flush()
    dictation = ClinicDictation(recording_id=recording.id, author_user_id=author.id)
    db.session.add(dictation)
    db.session.flush()
    db.session.add(ClinicContextRevision(dictation_id=dictation.id))
    db.session.commit()

    _purge_clinic_rows()
    assert ClinicContextRevision.query.count() == 0


def test_cleanup_picks_up_tables_created_after_empty_cleanup(sqlite_clinic_db):
    _purge_clinic_rows()
    table = Table("clinic_cleanup_probe", db.metadata, Column("id", Integer, primary_key=True))
    try:
        with db.engine.begin() as conn:
            table.create(conn)
            conn.execute(table.insert().values(id=1))
        _purge_clinic_rows()
        assert db.session.execute(select(table.c.id)).all() == []
    finally:
        db.session.rollback()
        table.drop(db.engine, checkfirst=True)
        db.metadata.remove(table)
