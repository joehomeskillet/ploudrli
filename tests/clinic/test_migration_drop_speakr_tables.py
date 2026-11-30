"""SA-DB, DB-01, DB-03: the startup migration drops Speakr-only tables and nothing else."""

import os
import sqlite3

import pytest
from flask import Flask
from sqlalchemy import create_engine, inspect, text

import src.models  # noqa: F401 - registers every model on db.metadata
from src.clinic import migration_drop_speakr_tables as migration
from src.database import db
from src.init_db import initialize_database

SCHEMA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "fixtures", "schemas", "v0.10.10-alpha.sql")


@pytest.fixture
def engine(tmp_path):
    engine = create_engine("sqlite:///" + str(tmp_path / "drop.sqlite"))
    try:
        yield engine
    finally:
        engine.dispose()


def _tables(engine):
    return set(inspect(engine).get_table_names())


def _legacy_schema(engine):
    """Kept tables with rows plus the Speakr-only tables with rows."""
    with engine.begin() as connection:
        connection.execute(text('CREATE TABLE "user" (id INTEGER PRIMARY KEY, username VARCHAR(80))'))
        connection.execute(text(
            "CREATE TABLE recording (id INTEGER PRIMARY KEY, "
            'user_id INTEGER REFERENCES "user"(id), title VARCHAR(200))'))
        connection.execute(text("CREATE INDEX ix_recording_user ON recording (user_id)"))
        connection.execute(text(
            "CREATE TABLE push_subscriptions (id INTEGER PRIMARY KEY, "
            'user_id INTEGER NOT NULL REFERENCES "user"(id), endpoint VARCHAR(500) NOT NULL UNIQUE, '
            "p256dh_key VARCHAR(200) NOT NULL, auth_key VARCHAR(100) NOT NULL)"))
        connection.execute(text("CREATE INDEX ix_push_user ON push_subscriptions (user_id)"))
        connection.execute(text(
            "CREATE TABLE inquire_session (id INTEGER PRIMARY KEY, "
            'user_id INTEGER NOT NULL REFERENCES "user"(id), session_name VARCHAR(200))'))
        connection.execute(text("CREATE INDEX ix_inquire_user ON inquire_session (user_id)"))
        connection.execute(text(
            "CREATE TABLE webhook (id INTEGER PRIMARY KEY, "
            'user_id INTEGER NOT NULL REFERENCES "user"(id) ON DELETE CASCADE, '
            "name VARCHAR(100) NOT NULL, url VARCHAR(500) NOT NULL)"))
        connection.execute(text("CREATE INDEX ix_webhook_user_id ON webhook (user_id)"))
        connection.execute(text(
            "CREATE TABLE webhook_delivery (id INTEGER PRIMARY KEY, "
            "webhook_id INTEGER NOT NULL REFERENCES webhook(id) ON DELETE CASCADE, "
            "status VARCHAR(20) NOT NULL, next_retry_at DATETIME)"))
        connection.execute(text(
            "CREATE INDEX idx_delivery_status_retry ON webhook_delivery (status, next_retry_at)"))
        connection.execute(text(
            "CREATE TABLE api_token (id INTEGER PRIMARY KEY, "
            'user_id INTEGER NOT NULL REFERENCES "user"(id), token_hash VARCHAR(64) NOT NULL, '
            "scopes TEXT, sso_client_id VARCHAR(255))"))
        connection.execute(text("CREATE UNIQUE INDEX ix_api_token_token_hash ON api_token (token_hash)"))
        connection.execute(text("INSERT INTO \"user\" (id, username) VALUES (1, 'synthetic-a'), (2, 'synthetic-b')"))
        connection.execute(text("INSERT INTO recording (id, user_id, title) VALUES (10, 1, 'Diktat A'), (11, 2, 'Diktat B')"))
        connection.execute(text(
            "INSERT INTO push_subscriptions (user_id, endpoint, p256dh_key, auth_key) "
            "VALUES (1, 'https://push.invalid/a', 'k', 'a'), (2, 'https://push.invalid/b', 'k', 'a')"))
        connection.execute(text(
            "INSERT INTO inquire_session (user_id, session_name) VALUES (1, 'Frage A'), (2, 'Frage B')"))
        connection.execute(text(
            "INSERT INTO webhook (id, user_id, name, url) VALUES (5, 1, 'Hook', 'https://hook.invalid/a')"))
        connection.execute(text(
            "INSERT INTO webhook_delivery (webhook_id, status) VALUES (5, 'success'), (5, 'pending')"))
        connection.execute(text(
            "INSERT INTO api_token (user_id, token_hash) VALUES (1, 'synthetic-hash-a'), (2, 'synthetic-hash-b')"))


def _kept_rows(engine):
    with engine.connect() as connection:
        users = connection.execute(text('SELECT id, username FROM "user" ORDER BY id')).fetchall()
        recordings = connection.execute(text("SELECT id, user_id, title FROM recording ORDER BY id")).fetchall()
    return [tuple(row) for row in users], [tuple(row) for row in recordings]


def test_no_model_maps_a_dropped_table():
    assert not set(migration.TABLES) & set(db.metadata.tables)
    assert not hasattr(src.models, "PushSubscription")
    assert not hasattr(src.models, "InquireSession")
    assert not hasattr(src.models, "Webhook")
    assert not hasattr(src.models, "WebhookDelivery")
    assert not hasattr(src.models, "APIToken")


def test_fresh_schema_has_nothing_to_drop(engine):
    db.metadata.create_all(engine)
    before = _tables(engine)

    assert not set(migration.TABLES) & before
    assert migration.upgrade(engine) == []
    assert _tables(engine) == before


DROPS = ["DROP TABLE IF EXISTS push_subscriptions", "DROP TABLE IF EXISTS inquire_session",
         "DROP TABLE IF EXISTS webhook_delivery", "DROP TABLE IF EXISTS webhook",
         "DROP TABLE IF EXISTS api_token"]


def _fk_engine(path):
    """An SQLite engine that enforces foreign keys, as PostgreSQL does."""
    from sqlalchemy import event

    engine = create_engine("sqlite:///" + str(path))

    @event.listens_for(engine, "connect")
    def _on(dbapi_connection, _record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    return engine


@pytest.mark.parametrize("connection_bind", [False, True])
def test_upgrade_drops_tables_and_keeps_the_rest(engine, connection_bind):
    _legacy_schema(engine)
    before = _kept_rows(engine)

    if connection_bind:
        with engine.begin() as connection:
            assert migration.upgrade(connection) == DROPS
            assert migration.upgrade(connection) == []
    else:
        assert migration.upgrade(engine) == DROPS
        assert migration.upgrade(engine) == []

    assert _tables(engine) == {"user", "recording"}
    assert _kept_rows(engine) == before
    indexes = {index["name"] for index in inspect(engine).get_indexes("recording")}
    assert indexes == {"ix_recording_user"}
    with engine.connect() as connection:
        leftovers = connection.execute(text(
            "SELECT name FROM sqlite_master WHERE tbl_name IN "
            "('push_subscriptions', 'inquire_session', 'webhook', 'webhook_delivery', 'api_token')")).fetchall()
    assert leftovers == []


def test_webhook_tables_drop_in_foreign_key_order(tmp_path):
    """webhook_delivery references webhook; with enforced keys the drop still succeeds."""
    engine = _fk_engine(tmp_path / "fk.sqlite")
    try:
        _legacy_schema(engine)
        before = _kept_rows(engine)

        assert migration.upgrade(engine) == DROPS
        assert migration.upgrade(engine) == []

        assert _tables(engine) == {"user", "recording"}
        assert _kept_rows(engine) == before
    finally:
        engine.dispose()


def test_no_kept_model_references_a_dropped_table():
    for table in db.metadata.tables.values():
        for key in table.foreign_keys:
            assert key.column.table.name not in migration.TABLES, (table.name, key.target_fullname)


def test_refuses_to_drop_a_table_a_kept_table_references(engine):
    _legacy_schema(engine)
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE keeper (id INTEGER PRIMARY KEY, "
            "push_id INTEGER REFERENCES push_subscriptions(id))"))

    with pytest.raises(RuntimeError, match="keeper -> push_subscriptions"):
        migration.upgrade(engine)

    assert set(migration.TABLES) <= _tables(engine)
    with engine.connect() as connection:
        assert connection.execute(text("SELECT COUNT(*) FROM push_subscriptions")).scalar() == 2
        assert connection.execute(text("SELECT COUNT(*) FROM inquire_session")).scalar() == 2
        assert connection.execute(text("SELECT COUNT(*) FROM webhook_delivery")).scalar() == 2
        assert connection.execute(text("SELECT COUNT(*) FROM api_token")).scalar() == 2


def test_refuses_to_drop_webhook_while_a_kept_table_references_it(engine):
    _legacy_schema(engine)
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE keeper (id INTEGER PRIMARY KEY, hook_id INTEGER REFERENCES webhook(id))"))

    with pytest.raises(RuntimeError, match="keeper -> webhook"):
        migration.upgrade(engine)

    assert {"webhook", "webhook_delivery"} <= _tables(engine)


def test_postgresql_also_drops_the_owned_sequence(monkeypatch):
    class _Dialect:
        name = "postgresql"

    class _Bind:
        dialect = _Dialect()

        def __init__(self):
            self.ran = []

        def execute(self, statement):
            self.ran.append(str(statement))

    class _Inspector:
        def has_table(self, table):
            return True

        def get_table_names(self):
            return ["user", "push_subscriptions", "inquire_session", "webhook_delivery", "webhook", "api_token"]

        def get_foreign_keys(self, table):
            return []

    bind = _Bind()
    monkeypatch.setattr(migration, "inspect", lambda _bind: _Inspector())
    ran = migration.upgrade(bind)

    assert ran == ["DROP TABLE IF EXISTS push_subscriptions", "DROP SEQUENCE IF EXISTS push_subscriptions_id_seq",
                   "DROP TABLE IF EXISTS inquire_session", "DROP SEQUENCE IF EXISTS inquire_session_id_seq",
                   "DROP TABLE IF EXISTS webhook_delivery", "DROP SEQUENCE IF EXISTS webhook_delivery_id_seq",
                   "DROP TABLE IF EXISTS webhook", "DROP SEQUENCE IF EXISTS webhook_id_seq",
                   "DROP TABLE IF EXISTS api_token", "DROP SEQUENCE IF EXISTS api_token_id_seq"]
    assert bind.ran == ran


def test_app_start_on_an_upgraded_speakr_database_drops_the_tables(tmp_path):
    """initialize_database runs the drop on an old Speakr schema; a restart is a no-op."""
    path = str(tmp_path / "speakr.db")
    con = sqlite3.connect(path)
    with open(SCHEMA) as fh:
        con.executescript(fh.read())
    con.execute('INSERT INTO "user" (id, username, email, password) VALUES (1, \'synthetic\', \'s@example.invalid\', \'hash\')')
    con.execute("INSERT INTO push_subscriptions (user_id, endpoint, p256dh_key, auth_key) "
                "VALUES (1, 'https://push.invalid/a', 'k', 'a')")
    con.execute("INSERT INTO inquire_session (user_id, session_name) VALUES (1, 'Frage')")
    con.execute("INSERT INTO webhook (id, user_id, name, url, allow_http, secret, events, enabled, auto_paused, "
                "consecutive_failures, created_at, updated_at) VALUES (7, 1, 'Hook', 'https://hook.invalid/a', "
                "0, 's', '[]', 1, 0, 0, '2026-01-01', '2026-01-01')")
    con.execute("INSERT INTO webhook_delivery (webhook_id, event_id, event_type, payload, attempt_count, status, "
                "created_at) VALUES (7, 'e1', 'recording.created', '{}', 0, 'pending', '2026-01-01')")
    con.execute("INSERT INTO api_token (id, user_id, token_hash, name, created_at, revoked) "
                "VALUES (77, 1, 'synthetic-hash', 'cli', '2026-01-01', 0)")
    con.commit()
    con.close()

    app = Flask("sa_db_drop_test")
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{path}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
    with app.app_context():
        initialize_database(app)
        assert not set(migration.TABLES) & set(inspect(db.engine).get_table_names())
        initialize_database(app)
        assert migration.upgrade(db.engine) == []

    con = sqlite3.connect(path)
    assert con.execute('SELECT id, username, password FROM "user"').fetchall() == [(1, "synthetic", "hash")]
    con.close()


def test_historical_api_token_audit_rows_stay_readable(tmp_path):
    """DB-03: audit rows written by an API token survive the api_token drop."""
    from src.models import AuditEvent
    from src.services.audit import ACTOR_KINDS

    assert "api_token" in ACTOR_KINDS
    path = str(tmp_path / "audit.db")
    con = sqlite3.connect(path)
    with open(SCHEMA) as fh:
        con.executescript(fh.read())
    con.execute('INSERT INTO "user" (id, username, email, password) VALUES (1, \'synthetic\', \'s@example.invalid\', \'hash\')')
    con.execute("INSERT INTO api_token (id, user_id, token_hash, name, created_at, revoked) "
                "VALUES (77, 1, 'synthetic-hash', 'cli', '2026-01-01', 0)")
    con.execute("CREATE TABLE audit_event (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at DATETIME NOT NULL, "
                "event VARCHAR(48) NOT NULL, event_group VARCHAR(12) NOT NULL, actor_kind VARCHAR(12) NOT NULL, "
                "actor_user_id INTEGER, actor_token_id INTEGER, ip VARCHAR(45), user_agent VARCHAR(160), "
                "recording_id INTEGER, recording_owner_id INTEGER, target_user_id INTEGER, group_id INTEGER, "
                "outcome VARCHAR(8) NOT NULL, details JSON, dedup_key VARCHAR(80))")
    con.execute("INSERT INTO audit_event (id, created_at, event, event_group, actor_kind, actor_user_id, "
                "actor_token_id, recording_id, outcome) VALUES (3, '2026-01-02 08:00:00', 'recording.view', "
                "'access', 'api_token', 1, 77, 10, 'success')")
    con.commit()
    con.close()

    app = Flask("db03_audit_test")
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{path}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
    with app.app_context():
        initialize_database(app)
        assert "api_token" not in inspect(db.engine).get_table_names()
        row = db.session.get(AuditEvent, 3).to_dict()

    assert row["actor_kind"] == "api_token"
    assert row["actor_user_id"] == 1
    assert row["actor_token_id"] == 77
    assert row["event"] == "recording.view"
    assert row["recording_id"] == 10
