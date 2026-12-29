"""Product startup installs audio, output and correction DB guards."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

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
        query = "SELECT name FROM sqlite_master WHERE type = 'trigger'"
    else:
        query = (
            "SELECT t.tgname FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid "
            "JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = current_schema() "
            "AND NOT t.tgisinternal AND t.tgenabled IN ('O', 'A')"
        )
    with db.engine.connect() as conn:
        return set(conn.execute(text(query)).scalars())


def _expected_append_only(table: str) -> tuple[str, ...]:
    if db.engine.dialect.name == "sqlite":
        return trigger_names(table)
    return (pg_trigger_name(table),)


def _expected_audio(table: str) -> tuple[str, ...]:
    if db.engine.dialect.name == "sqlite":
        return audio_trigger_names(table)
    return (audio_pg_trigger_name(table),)


def test_initialize_database_installs_audio_output_and_correction_guards(caplog):
    with app.app_context():
        decision = ClinicVocabularyReviewDecision.__tablename__
        assert decision in HISTORY_TABLES
        expected = {table: _expected_audio(table) for table in AUDIO_IMMUTABLE_TABLES}
        expected.update({table: _expected_append_only(table) for table in (*OUTPUT_GUARDED_TABLES, decision)})
        with db.engine.begin() as conn:
            for table, names in expected.items():
                for name in names:
                    relation = f" ON {table}" if conn.dialect.name == "postgresql" else ""
                    conn.execute(text(f"DROP TRIGGER IF EXISTS {name}{relation}"))

        # Isolation and importing src.app can both have installed the guards already.
        names = {name for triggers in expected.values() for name in triggers}
        assert names.isdisjoint(_trigger_names_present())

    def boot():
        with app.app_context():
            initialize_database(app)
            assert not (names - _trigger_names_present())

    with ThreadPoolExecutor(max_workers=3) as workers:
        starts = [workers.submit(boot) for _ in range(3)]
        for start in starts:
            start.result()
    assert "Migration section" not in caplog.text
