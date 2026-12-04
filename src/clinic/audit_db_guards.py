"""Database guards for the existing ``audit_event`` rows (R-031).

The w064 proof showed that the application login could UPDATE and DELETE
committed ``audit_event`` rows with raw SQL, because the ORM listeners in
``src/models/audit.py`` do not see raw statements. This module closes that gap
through the same explicit registry the other clinic history tables use: it
registers ``audit_event`` and calls the shared installer. On PostgreSQL it adds
a statement trigger against TRUNCATE, which the row triggers do not cover.

Appends are untouched, so ``audit.record_in_tx`` keeps working. Removing aged
rows stays a task of the separate retention process (w119), which runs under
its own authority.

A trigger alone does not bind the table owner, who may drop it. On PostgreSQL
``scripts/clinic_audit_owner.py`` therefore moves ``audit_event`` to a separate
owner role. ``audit_protection`` reports whether that separation is in place.
Superusers keep every authority and stay an operational risk.
"""
from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.clinic.append_only_guards import (
    APPEND_ONLY_TABLES,
    install_append_only_guards,
    pg_trigger_name,
    trigger_names,
)
from src.models.audit import AuditEvent

AUDIT_TABLE = AuditEvent.__tablename__
_LABEL = "audit event"
_PG_FUNCTION = "clinic_append_only"

# Privileges the application login must not hold on a separated audit table.
_FORBIDDEN = ("UPDATE", "DELETE", "TRUNCATE", "TRIGGER")


def _truncate_trigger(table: str = AUDIT_TABLE) -> str:
    return table + "_no_truncate"


def install_audit_db_guards(engine: Engine) -> None:
    """Reject UPDATE, DELETE (and on PostgreSQL TRUNCATE) on ``audit_event``.

    Idempotent. A missing table is skipped, so the call is safe before
    ``create_all``. Other engines keep the table without the guard. On
    PostgreSQL only the table owner may manage triggers: once the table belongs
    to another role, its triggers are left alone.
    """
    if engine.name not in ("sqlite", "postgresql"):
        return
    if engine.name == "postgresql":
        with engine.connect() as conn:
            owned = conn.execute(
                text(
                    "SELECT tableowner = current_user FROM pg_tables "
                    "WHERE schemaname = current_schema() AND tablename = :t"
                ),
                {"t": AUDIT_TABLE},
            ).scalar()
        if owned is False:
            return
    APPEND_ONLY_TABLES.setdefault(AUDIT_TABLE, _LABEL)
    install_append_only_guards(engine)
    if engine.name != "postgresql":
        return
    with engine.begin() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_tables WHERE schemaname = current_schema() AND tablename = :t"),
            {"t": AUDIT_TABLE},
        ).first()
        if exists is None:
            return
        name = _truncate_trigger()
        conn.execute(text("DROP TRIGGER IF EXISTS " + name + " ON " + AUDIT_TABLE))
        conn.execute(
            text(
                "CREATE TRIGGER " + name + " BEFORE TRUNCATE ON " + AUDIT_TABLE
                + " FOR EACH STATEMENT EXECUTE PROCEDURE " + _PG_FUNCTION
                + "('" + _LABEL + "')"
            )
        )


def missing_audit_guards(engine: Engine) -> list[str]:
    """Names of the expected triggers that are absent. Empty when guarded."""
    if engine.name not in ("sqlite", "postgresql"):
        return []
    expected = (
        list(trigger_names(AUDIT_TABLE))
        if engine.name == "sqlite"
        else [pg_trigger_name(AUDIT_TABLE), _truncate_trigger()]
    )
    query = (
        "SELECT name FROM sqlite_master WHERE type = 'trigger' AND tbl_name = :t"
        if engine.name == "sqlite"
        else "SELECT tgname FROM pg_trigger WHERE tgrelid = to_regclass(:t) AND NOT tgisinternal "
        "AND tgenabled <> 'D'"
    )
    with engine.connect() as conn:
        found = {row[0] for row in conn.execute(text(query), {"t": AUDIT_TABLE})}
    return [name for name in expected if name not in found]


def audit_role_gaps(conn, role: str) -> list[str]:
    """Ways in which PostgreSQL ``role`` could still alter or remove audit rows.

    Empty when the role holds no superuser-like attribute, no write privilege
    beyond appending, and is not (a member of) the owner of the table, its
    schema, the database or the trigger functions.
    """
    params = {"r": role, "t": AUDIT_TABLE}
    gaps = []
    flags = conn.execute(
        text(
            "SELECT rolsuper, rolcreaterole, rolbypassrls, rolreplication, "
            "pg_has_role(oid, 'pg_execute_server_program', 'MEMBER') "
            "OR pg_has_role(oid, 'pg_write_server_files', 'MEMBER') "
            "FROM pg_roles WHERE rolname = :r"
        ),
        params,
    ).one()
    names = ("superuser", "createrole", "bypassrls", "replication", "server files or programs")
    gaps += [f"role attribute: {name}" for name, held in zip(names, flags) if held]
    owners = conn.execute(
        text(
            "WITH t AS (SELECT oid, relowner, relnamespace FROM pg_class WHERE oid = to_regclass(:t)) "
            "SELECT 'table', relowner FROM t "
            "UNION ALL SELECT 'schema', nspowner FROM pg_namespace, t WHERE pg_namespace.oid = relnamespace "
            "UNION ALL SELECT 'database', datdba FROM pg_database WHERE datname = current_database() "
            "UNION ALL SELECT 'trigger function', proowner FROM pg_proc, pg_trigger, t "
            "WHERE tgrelid = t.oid AND NOT tgisinternal AND pg_proc.oid = tgfoid"
        ),
        params,
    ).all()
    for what, owner in owners:
        if conn.execute(text("SELECT pg_has_role(:r, CAST(:o AS oid), 'MEMBER')"), {"r": role, "o": owner}).scalar():
            gap = f"controls the {what} owner"
            if gap not in gaps:
                gaps.append(gap)
    for privilege in _FORBIDDEN:
        check = "has_any_column_privilege" if privilege == "UPDATE" else "has_table_privilege"
        if conn.execute(text(f"SELECT {check}(:r, to_regclass(:t), '{privilege}')"), params).scalar():
            gaps.append(f"privilege: {privilege}")
    if conn.execute(
        text("SELECT has_sequence_privilege(:r, pg_get_serial_sequence(:t, 'id'), 'UPDATE')"), params
    ).scalar():
        gaps.append("privilege: sequence UPDATE")
    return gaps


def audit_protection(engine: Engine) -> str:
    """How well committed audit rows are protected against this application.

    ``locked``: triggers in place and the application login cannot remove them
    (PostgreSQL with a separate audit owner). ``basic``: triggers in place, but
    the application could drop them. ``missing``: no effective triggers.
    """
    if engine.name not in ("sqlite", "postgresql") or missing_audit_guards(engine):
        return "missing"
    if engine.name == "sqlite":
        return "basic"
    with engine.connect() as conn:
        role = conn.execute(text("SELECT current_user")).scalar()
        return "basic" if audit_role_gaps(conn, role) else "locked"


def remove_audit_db_guards(engine: Engine) -> None:
    """Drop the guards. Tests remove them before shared cleanup deletes rows."""
    if engine.name not in ("sqlite", "postgresql"):
        return
    with engine.begin() as conn:
        for name in trigger_names(AUDIT_TABLE) if engine.name == "sqlite" else ():
            conn.execute(text("DROP TRIGGER IF EXISTS " + name))
        if engine.name == "postgresql":
            for name in (pg_trigger_name(AUDIT_TABLE), _truncate_trigger()):
                conn.execute(text("DROP TRIGGER IF EXISTS " + name + " ON " + AUDIT_TABLE))
    APPEND_ONLY_TABLES.pop(AUDIT_TABLE, None)
