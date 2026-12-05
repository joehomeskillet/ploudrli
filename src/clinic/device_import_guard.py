"""Serialize the start of an import and a device write for the same import root."""

from src.database import db

# The ingest's source and version are already bound to an inventory item by the import channel.
_ROOT = """SELECT root_id FROM clinic_agent_inventory
    WHERE agent_id = NEW.agent_id AND source_id = NEW.source_id AND snapshot_version = NEW.snapshot_version"""
# A reservation past its time limit no longer holds the source (N1), even while no station or administrator
# calls in; the next such call clears the row and writes the audit entry. A row without a limit holds.
_NOW = {"postgresql": "clock_timestamp()", "sqlite": "strftime('%Y-%m-%d %H:%M:%f', 'now')"}


def _reserved(dialect):
    return f"""SELECT 1 FROM clinic_device_job WHERE import_guard_root_id IN ({_ROOT})
        AND (import_guard_until IS NULL OR import_guard_until > {_NOW[dialect]})"""


def lock_import_root(root):
    # SQLite already holds the writer lock from the device no-op UPDATE.
    if db.session.get_bind().dialect.name == "postgresql":
        db.session.execute(db.text("SELECT pg_advisory_xact_lock(hashtext('clinic_device_import:' || :root))"),
                           {"root": root})


def install(conn):
    # A permit persists its reservation across HTTP requests and while the adapter is writing.
    # Check at ingest insertion, so the original import agent participates without a protocol change.
    if conn.dialect.name == "postgresql":
        conn.exec_driver_sql(f"""
            CREATE OR REPLACE FUNCTION clinic_device_import_guard() RETURNS trigger LANGUAGE plpgsql AS $$
            DECLARE import_root text;
            BEGIN
                SELECT ({_ROOT}) INTO import_root;
                IF NEW.state = 'RECEIVING' AND import_root IS NOT NULL THEN
                    PERFORM pg_advisory_xact_lock(hashtext('clinic_device_import:' || import_root));
                    IF EXISTS ({_reserved('postgresql')}) THEN
                        RAISE EXCEPTION 'device write holds the import source' USING ERRCODE = '23514';
                    END IF;
                END IF;
                RETURN NEW;
            END; $$
        """)
        conn.exec_driver_sql("DROP TRIGGER IF EXISTS clinic_device_import_guard ON clinic_agent_ingest")
        conn.exec_driver_sql("CREATE TRIGGER clinic_device_import_guard BEFORE INSERT ON clinic_agent_ingest "
                             "FOR EACH ROW EXECUTE FUNCTION clinic_device_import_guard()")
    elif conn.dialect.name == "sqlite":
        # Recreated, so that an existing database gets the current condition.
        conn.exec_driver_sql("DROP TRIGGER IF EXISTS clinic_device_import_guard")
        conn.exec_driver_sql(f"""
            CREATE TRIGGER clinic_device_import_guard BEFORE INSERT ON clinic_agent_ingest
            WHEN NEW.state = 'RECEIVING' AND EXISTS ({_reserved('sqlite')})
            BEGIN SELECT RAISE(ABORT, 'device write holds the import source'); END
        """)
