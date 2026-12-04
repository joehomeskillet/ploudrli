"""Regression checks for the SQLite clinic fixture's guard lifecycle."""

from flask import Flask

from tests.clinic.conftest import _purge_clinic_rows, db


def test_empty_cleanup_keeps_guards_and_repairs_schema_changes(tmp_path):
    fixture_app = Flask(__name__)
    fixture_app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{tmp_path / 'isolation.db'}"
    db.init_app(fixture_app)

    with fixture_app.app_context():
        db.create_all()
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
