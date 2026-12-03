#!/usr/bin/env python3
"""Operator console: take over legacy recordings into clinic dictations, once.

Runs inside the app container. Default is a dry run that lists one line per candidate
(recording id, owner id, action, reason); --apply creates the dictations and prints their
ids. A second --apply creates nothing. Source recordings and files are never changed.
Use --init-audio to repair missing audio revisions for existing dictations.
Output carries ids, counts and reasons only.

Exit codes: 0 done, 1 error.
"""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _backfill_app(apply):
    from dotenv import load_dotenv
    from flask import Flask
    from sqlalchemy.engine import make_url

    load_dotenv()

    from src.database import db

    # The full app runs migrations and the original-store sweep on import.
    app = Flask("src.app")
    url = make_url(os.environ.get("SQLALCHEMY_DATABASE_URI", "sqlite:////data/instance/transcriptions.db"))
    engine_options = {}
    backend = url.get_backend_name()
    if backend == "sqlite":
        if not url.database or url.database == ":memory:":
            print("Error: backfill requires an existing database file.", file=sys.stderr)
            return None
        if not url.database.startswith("file:"):
            path = Path(app.instance_path, url.database).resolve()
            url = url.set(database=path.as_uri())
        url = url.update_query_dict({"uri": "true", "mode": "rw" if apply else "ro"})
    elif backend == "postgresql" and not apply:
        engine_options["execution_options"] = {"postgresql_readonly": True}
    app.config.update(
        SQLALCHEMY_DATABASE_URI=url,
        SQLALCHEMY_ENGINE_OPTIONS=engine_options,
        UPLOAD_FOLDER=os.environ.get("UPLOAD_FOLDER", "/data/uploads"),
    )
    db.init_app(app)
    return app


def run(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--init-audio", action="store_true", help="repair missing initial audio revisions")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="list candidates only (default)")
    mode.add_argument("--apply", action="store_true", help="write the planned changes")
    args = parser.parse_args(argv)
    app = _backfill_app(args.apply)
    if app is None:
        return 1

    from src.clinic import legacy_backfill
    from src.services import audit

    with app.app_context():
        if args.init_audio:
            failed = False
            for dictation_id, action, reason in legacy_backfill.init_missing_audio(apply=args.apply):
                print(f"dictation={dictation_id} action={action} reason={reason}")
                failed |= action == "error"
            return int(failed)

        rows = legacy_backfill.apply() if args.apply else legacy_backfill.plan()
        for row in rows:
            print(legacy_backfill.format_row(row))
        created = [row.dictation_id for row in rows if row.dictation_id]
        if args.apply:
            audit.flush()
            print("created dictations: " + (", ".join(created) if created else "none"))
        else:
            planned = sum(1 for row in rows if row.action == legacy_backfill.CREATE)
            print(f"dry run: {planned} to create, {len(rows) - planned} skipped; nothing changed")
    return 0


if __name__ == "__main__":
    sys.exit(run())
