#!/usr/bin/env python3
"""Separate the owner of ``audit_event`` from the application login (PostgreSQL).

After this change the application login may only add and read audit rows. The
table, its triggers and the schema belong to a role that cannot sign in.

    AUDIT_ADMIN_DATABASE_URL=postgresql://<superuser>@<host>/<database> \\
        python scripts/clinic_audit_owner.py --app-role <login of the app>

Without ``--apply`` this is a dry run: every statement runs in one transaction,
is printed and then rolled back. ``--rollback`` gives ownership back. Both
directions can be repeated. Back up the database first and stop the app.

The app login must not be a superuser. When the app still signs in as the
bootstrap superuser (the ``POSTGRES_USER`` of the official image), name a new
role in ``--app-role``: it is created, receives the application's objects, and
the app's database URL has to be changed to it. Its password is read from
``AUDIT_APP_PASSWORD``; without it set one afterwards with ``\\password``.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine, text  # noqa: E402

from src.clinic.append_only_guards import pg_trigger_name  # noqa: E402
from src.clinic.audit_db_guards import AUDIT_TABLE, audit_role_gaps  # noqa: E402

LOCKED_FUNCTION = "audit_event_locked"


class Refused(RuntimeError):
    """A precondition is not met. Nothing was committed."""


class _Session:
    """One transaction that prints every statement it executes."""

    def __init__(self, conn, out):
        self.conn, self.out = conn, out
        self.quote = conn.dialect.identifier_preparer.quote_identifier

    def value(self, sql, **params):
        return self.conn.execute(text(sql), params).scalar()

    def rows(self, sql, **params):
        return self.conn.execute(text(sql), params).all()

    def run(self, sql, shown=None):
        self.out((shown or sql) + ";")
        self.conn.exec_driver_sql(sql)

    def literal(self, value: str) -> str:
        return "'" + value.replace("'", "''") + "'"

    def role(self, name):
        found = self.rows(
            "SELECT rolsuper, rolcanlogin, rolcreaterole, rolbypassrls, rolreplication "
            "FROM pg_roles WHERE rolname = :n", n=name)
        return found[0] if found else None


def _owners(db: _Session, schema: str) -> dict[str, str]:
    return {
        "table_owner": db.value(
            "SELECT tableowner FROM pg_tables WHERE schemaname = :s AND tablename = :t",
            s=schema, t=AUDIT_TABLE),
        "schema_owner": db.value("SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname = :s", s=schema),
        "database_owner": db.value("SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname = current_database()"),
    }


def _saved_state(db: _Session, schema: str) -> dict[str, str] | None:
    comment = db.value(
        "SELECT obj_description(p.oid, 'pg_proc') FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace "
        "WHERE n.nspname = :s AND p.proname = :f", s=schema, f=LOCKED_FUNCTION)
    return json.loads(comment) if comment else None


def _move_objects(db: _Session, schema: str, source: str, target: str) -> None:
    """Hand every application object in ``schema`` except the audit table to ``target``.

    ``REASSIGN OWNED`` is refused for the bootstrap superuser, hence one by one.
    Indexes and sequences that belong to a column follow their table.
    """
    new = db.quote(target)
    not_extension = "NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.classid = '{0}'::regclass " \
                    "AND d.objid = {1}.oid AND d.deptype = 'e')"
    kinds = {"r": "TABLE", "p": "TABLE", "f": "FOREIGN TABLE", "v": "VIEW", "m": "MATERIALIZED VIEW",
             "S": "SEQUENCE"}
    relations = db.rows(
        "SELECT format('%I.%I', n.nspname, c.relname), CAST(c.relkind AS text) FROM pg_class c "
        "JOIN pg_namespace n ON n.oid = c.relnamespace "
        "WHERE n.nspname = :s AND pg_get_userbyid(c.relowner) = :o AND c.relname <> :t "
        "AND c.relkind IN ('r', 'p', 'f', 'v', 'm', 'S') AND " + not_extension.format("pg_class", "c") +
        " AND NOT (c.relkind = 'S' AND EXISTS (SELECT 1 FROM pg_depend d WHERE d.classid = 'pg_class'::regclass "
        "AND d.objid = c.oid AND d.deptype IN ('a', 'i'))) "
        "ORDER BY c.relkind = 'S', 1", s=schema, o=source, t=AUDIT_TABLE)
    for name, kind in relations:
        db.run(f"ALTER {kinds[kind]} {name} OWNER TO {new}")
    for (name,) in db.rows(
            "SELECT CAST(CAST(p.oid AS regprocedure) AS text) FROM pg_proc p "
            "JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = :s "
            "AND pg_get_userbyid(p.proowner) = :o AND p.proname <> :f AND " + not_extension.format("pg_proc", "p") +
            " ORDER BY 1", s=schema, o=source, f=LOCKED_FUNCTION):
        db.run(f"ALTER ROUTINE {name} OWNER TO {new}")
    for (name,) in db.rows(
            "SELECT format('%I.%I', n.nspname, t.typname) FROM pg_type t JOIN pg_namespace n ON n.oid = t.typnamespace "
            "WHERE n.nspname = :s AND pg_get_userbyid(t.typowner) = :o AND t.typtype IN ('e', 'd') AND "
            + not_extension.format("pg_type", "t") + " ORDER BY 1", s=schema, o=source):
        db.run(f"ALTER TYPE {name} OWNER TO {new}")


def _apply(db: _Session, schema: str, app: str, owner: str, password: str | None) -> None:
    q = db.quote
    table = f"{q(schema)}.{q(AUDIT_TABLE)}"
    function = f"{q(schema)}.{q(LOCKED_FUNCTION)}"
    state = _saved_state(db, schema) or _owners(db, schema)
    if app in (owner, "pg_database_owner"):
        raise Refused("the app role and the audit owner must be different roles")

    attributes = db.role(app)
    if attributes is None:
        statement = f"CREATE ROLE {q(app)} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS"
        if password:
            db.run(statement + " PASSWORD " + db.literal(password), statement + " PASSWORD '<hidden>'")
        else:
            db.run(statement)
    elif attributes.rolsuper or attributes.rolcreaterole or attributes.rolbypassrls or attributes.rolreplication:
        raise Refused(f"role {app} is a superuser or may manage roles; give the app a new, plain login "
                      "(--app-role <new name>) and change its database URL")
    existing = db.role(owner)
    if existing is None:
        db.run(f"CREATE ROLE {q(owner)} NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS")
    elif existing.rolsuper or existing.rolcanlogin:
        raise Refused(f"role {owner} exists and can sign in or is a superuser; choose another --owner-role")

    db.run(f"CREATE OR REPLACE FUNCTION {function}() RETURNS trigger LANGUAGE plpgsql AS $$ "
           "BEGIN RAISE EXCEPTION 'audit event is append-only' USING ERRCODE = 'check_violation'; END; $$")
    db.run(f"COMMENT ON FUNCTION {function}() IS {db.literal(json.dumps(state, sort_keys=True))}")
    db.run(f"ALTER FUNCTION {function}() OWNER TO {q(owner)}")
    for name, event, level in (
            (pg_trigger_name(AUDIT_TABLE), "UPDATE OR DELETE", "ROW"),
            (AUDIT_TABLE + "_no_truncate", "TRUNCATE", "STATEMENT")):
        db.run(f"DROP TRIGGER IF EXISTS {q(name)} ON {table}")
        db.run(f"CREATE TRIGGER {q(name)} BEFORE {event} ON {table} FOR EACH {level} "
               f"EXECUTE PROCEDURE {function}()")

    if state["table_owner"] not in (app, owner):
        _move_objects(db, schema, state["table_owner"], app)
    db.run(f"ALTER TABLE {table} OWNER TO {q(owner)}")
    sequence = db.value("SELECT pg_get_serial_sequence(:t, 'id')", t=table)
    db.run(f"REVOKE ALL ON TABLE {table} FROM PUBLIC, {q(app)}")
    db.run(f"GRANT SELECT, INSERT ON TABLE {table} TO {q(app)}")
    db.run(f"REVOKE ALL ON SEQUENCE {sequence} FROM PUBLIC, {q(app)}")
    db.run(f"GRANT USAGE, SELECT ON SEQUENCE {sequence} TO {q(app)}")
    # Whoever owns the schema may drop every table in it.
    db.run(f"ALTER SCHEMA {q(schema)} OWNER TO {q(owner)}")
    db.run(f"GRANT USAGE, CREATE ON SCHEMA {q(schema)} TO {q(app)}")
    database = db.value("SELECT current_database()")
    if db.value("SELECT pg_has_role(:a, datdba, 'MEMBER') FROM pg_database WHERE datname = current_database()", a=app):
        db.run(f"ALTER DATABASE {q(database)} OWNER TO {q(owner)}")
    db.run(f"GRANT CONNECT, CREATE, TEMPORARY ON DATABASE {q(database)} TO {q(app)}")

    gaps = audit_role_gaps(db.conn, app)
    if gaps:
        raise Refused(f"role {app} could still change audit rows: " + "; ".join(gaps))


def _rollback(db: _Session, schema: str, app: str) -> None:
    q = db.quote
    table = f"{q(schema)}.{q(AUDIT_TABLE)}"
    state = _saved_state(db, schema)
    if state is None:
        db.out("-- nothing to roll back")
        return
    previous = state["table_owner"]
    # The triggers stay; at its next start the app, as owner again, replaces them with its own.
    db.run(f"ALTER SCHEMA {q(schema)} OWNER TO {q(state['schema_owner'])}")
    db.run(f"ALTER TABLE {table} OWNER TO {q(previous)}")
    sequence = db.value("SELECT pg_get_serial_sequence(:t, 'id')", t=table)
    db.run(f"GRANT ALL ON TABLE {table} TO {q(previous)}")
    db.run(f"GRANT ALL ON SEQUENCE {sequence} TO {q(previous)}")
    if previous != app:
        _move_objects(db, schema, app, previous)
    database = db.value("SELECT current_database()")
    db.run(f"ALTER DATABASE {q(database)} OWNER TO {q(state['database_owner'])}")
    db.run(f"COMMENT ON FUNCTION {q(schema)}.{q(LOCKED_FUNCTION)}() IS NULL")


def main(argv=None, out=print) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--app-role", required=True, help="database login of the application")
    parser.add_argument("--owner-role", default="audit_owner", help="owner of the audit table (no login)")
    parser.add_argument("--schema", default="public")
    parser.add_argument("--apply", action="store_true", help="commit; without it this is a dry run")
    parser.add_argument("--rollback", action="store_true", help="give ownership back")
    args = parser.parse_args(argv)
    url = os.environ.get("AUDIT_ADMIN_DATABASE_URL", "")
    if not url.startswith("postgresql"):
        out("Set AUDIT_ADMIN_DATABASE_URL to a PostgreSQL superuser connection of the application database.")
        return 2
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            transaction = conn.begin()
            db = _Session(conn, out)
            if not db.value("SELECT rolsuper FROM pg_roles WHERE rolname = current_user"):
                raise Refused("AUDIT_ADMIN_DATABASE_URL must sign in as a superuser")
            if not db.value("SELECT 1 FROM pg_tables WHERE schemaname = :s AND tablename = :t",
                            s=args.schema, t=AUDIT_TABLE):
                raise Refused(f"table {args.schema}.{AUDIT_TABLE} does not exist; start the app once first")
            conn.exec_driver_sql("SET LOCAL lock_timeout = '10s'")
            if args.rollback:
                _rollback(db, args.schema, args.app_role)
            else:
                _apply(db, args.schema, args.app_role, args.owner_role, os.environ.get("AUDIT_APP_PASSWORD"))
            if args.apply:
                transaction.commit()
                out("-- APPLIED")
            else:
                transaction.rollback()
                out("-- DRY RUN: rolled back, nothing changed. Add --apply to commit.")
    except Refused as exc:
        out(f"-- REFUSED: {exc}")
        return 1
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
