"""Drop database tables that only removed Speakr features used.

Owner decision 2026-11-28: Ploudrli runs standalone, without Speakr ballast.
A table is listed in ``TABLES`` only after a search over ``src/``, ``scripts/``,
``templates/`` and ``static/`` found no model, query, view, trigger, code path
or foreign key from a kept table that still uses it.

Dropped:

- ``push_subscriptions``: Speakr web push. The model had no route, service or
  script left; the service worker sends no push (see ``static/js/sw.test.js``).
- ``inquire_session``: Speakr Inquire chat. Its blueprint, model and the
  speaker-cleanup query are gone; no kept table references it.
- ``webhook_delivery`` and ``webhook``: Speakr outbound webhooks (DB-01). The
  dispatcher was retired earlier; the models and their column and index
  migrations are gone. Only ``webhook_delivery`` references ``webhook``, so
  ``webhook_delivery`` is dropped first.
- ``api_token``: Speakr personal API tokens (DB-03). The app accepts no API
  token; the model and its column migrations are gone. No kept table
  references it. Audit rows keep ``actor_kind='api_token'`` and
  ``actor_token_id`` as plain values (no foreign key), so history stays
  readable.

Still used, therefore kept (evidence in the SA-DB work-package report):
``export_template``
(``src/api/export_templates.py``, foreign keys from ``tag`` and ``folder``),
``recording_external_ref`` (``src/api/api_v1.py``, ``src/services/external_refs.py``)
and ``clinic_delivery`` (read-only history in ``src/clinic/routes_history.py``).

``upgrade`` drops what is still there in one transaction and returns the
statements that ran, so a second run is a no-op and returns ``[]``. It refuses
to drop a table that a kept table still references by foreign key. Indexes and
the owned id sequence go with each table; on PostgreSQL a leftover sequence of
the same name is dropped as well. There is no downgrade: restore from the
pg_dump taken before deployment.
"""

from __future__ import annotations

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

TABLES = ("push_subscriptions", "inquire_session", "webhook_delivery", "webhook", "api_token")


def _blocking_references(inspector, present: list[str]) -> list[str]:
    """Foreign keys from a kept table to a table that would be dropped."""
    blocked = []
    for table in inspector.get_table_names():
        if table in TABLES:
            continue
        for key in inspector.get_foreign_keys(table):
            if key.get("referred_table") in present:
                blocked.append(f"{table} -> {key['referred_table']}")
    return blocked


def upgrade(bind) -> list[str]:
    """Drop the listed tables that still exist; return the statements that ran."""
    inspector = inspect(bind)
    present = [table for table in TABLES if inspector.has_table(table)]
    if not present:
        return []
    blocked = _blocking_references(inspector, present)
    if blocked:
        raise RuntimeError(f"kept tables still reference a table to drop: {', '.join(blocked)}")
    statements = []
    for table in present:
        statements.append(f"DROP TABLE IF EXISTS {table}")
        if bind.dialect.name == "postgresql":
            statements.append(f"DROP SEQUENCE IF EXISTS {table}_id_seq")
    if isinstance(bind, Engine):
        with bind.begin() as connection:
            for statement in statements:
                connection.execute(text(statement))
    else:
        for statement in statements:
            bind.execute(text(statement))
    return statements
