"""Settings for the browser smoke test: config/env.whisperx.example plus the
few changes a page-load test needs.

Used two ways:
- ``python tests/e2e/smoke_env.py --database-uri postgresql://... > smoke.env``
  writes a file for ``docker run --env-file`` (the image's entrypoint then
  creates the schema; the job provisions its own clinic account). The Ploudrli image only
  runs on PostgreSQL, so the candidate image is smoked against the PostgreSQL
  database given here instead of the example's SQLite path;
- ``run_speakr.py`` imports ``smoke_settings()`` to start Ploudrli from source.

Changes to the example, and why:
- DISABLE_VOICE_EMBEDDING_CHECK=true: no ASR service runs in this test, and
  the check would only log a warning about it.
- SECRET_KEY: a fixed test value.
- SQLALCHEMY_DATABASE_URI: the ``--database-uri`` value, when given.
"""

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXAMPLE = os.path.join(ROOT, "config", "env.whisperx.example")

OVERRIDES = {
    "DISABLE_VOICE_EMBEDDING_CHECK": "true",
    "SECRET_KEY": "browser-smoke-test",
}


def read_example(path=EXAMPLE):
    values = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip()] = value.split(" #")[0].strip().strip('"').strip("'")
    return values


def smoke_settings(database_uri=None):
    values = read_example()
    for key in ("ADMIN_USERNAME", "ADMIN_EMAIL", "ADMIN_PASSWORD"):
        values.pop(key, None)
    values.update(OVERRIDES)
    if database_uri:
        values["SQLALCHEMY_DATABASE_URI"] = database_uri
    return values


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--database-uri", help="PostgreSQL URI the image under test uses")
    args = parser.parse_args()
    if args.database_uri and not args.database_uri.startswith("postgresql"):
        parser.error("--database-uri must select PostgreSQL")
    for key, value in smoke_settings(args.database_uri).items():
        sys.stdout.write(f"{key}={value}\n")
