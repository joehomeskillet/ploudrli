"""Product startup installs audio, output and correction DB guards."""
from __future__ import annotations

from sqlalchemy import text

from src.app import app, db
from src.clinic.append_only_guards import pg_trigger_name, trigger_names
from src.clinic.audio_db_guards import (
    AUDIO_IMMUTABLE_TABLES,
    pg_trigger_name as audio_pg_trigger_name,
    trigger_names as audio_trigger_names,
)
from src.clinic.correction_db_guards import HISTORY_TABLES
from src.clinic.output_db_guards import OUTPUT_GUARDED_TABLES
from src.clinic.vocabulary import ClinicVocabularyReviewDecision
from src.init_db import initialize_database


def _trigger_names_present() -> set[str]:
    if db.engine.dialect.name == "sqlite":
        rows = db.session.execute(text("SELECT name FROM sqlite_master WHERE type = 'trigger'"))
    else:
        rows = db.session.execute(text("SELECT tgname FROM pg_trigger WHERE NOT tgisinternal"))
    return {row[0] for row in rows}


def _expected_append_only(table: str) -> tuple[str, ...]:
    if db.engine.dialect.name == "sqlite":
        return trigger_names(table)
    return (pg_trigger_name(table),)


def _expected_audio(table: str) -> tuple[str, ...]:
    if db.engine.dialect.name == "sqlite":
        return audio_trigger_names(table)
    return (audio_pg_trigger_name(table),)


def test_initialize_database_installs_audio_output_and_correction_guards():
    with app.app_context():
        initialize_database(app)
        present = _trigger_names_present()
        for table in AUDIO_IMMUTABLE_TABLES:
            for name in _expected_audio(table):
                assert name in present, f"missing audio guard {name}"
        for table in OUTPUT_GUARDED_TABLES:
            for name in _expected_append_only(table):
                assert name in present, f"missing output guard {name}"
        decision = ClinicVocabularyReviewDecision.__tablename__
        assert decision in HISTORY_TABLES
        for name in _expected_append_only(decision):
            assert name in present, f"missing correction guard {name}"
