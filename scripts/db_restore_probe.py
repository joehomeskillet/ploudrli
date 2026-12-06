#!/usr/bin/env python3
"""Restore a pg_dump into a throwaway Postgres container and check row counts.

The dump is the only input from staging: this tool never connects to the
staging database, never writes to it, and never prints passwords or other
secrets. The probe container uses ``--network none`` (no IP path to staging)
and is removed afterwards (`docker run --rm`).

Usage:
    venv/bin/python scripts/db_restore_probe.py \\
        --dump /path/to/backup.dump \\
        --expect /path/to/expect.json \\
        [--out /path/to/report.json] \\
        [--image postgres:16.15-alpine]

expect.json::

    {"tables": {"user": 22, "recording": 100, "clinic_dictation": 50}}

Exit 0 when every listed table matches; exit 1 on mismatch or failure.
The JSON report goes to stdout (and to ``--out`` when set).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import secrets
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

DEFAULT_IMAGE = "postgres:16.15-alpine"
DEFAULT_USER = "probe"
DEFAULT_DB = "probe"
PG_CUSTOM_MAGIC = b"PGDMP"
SAFE_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class ProbeError(Exception):
    """Operator-facing failure; message must not contain secrets."""


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    p.add_argument("--dump", required=True, type=Path, help="pg_dump file (custom or plain SQL)")
    p.add_argument("--expect", required=True, type=Path, help="JSON with tables -> expected counts")
    p.add_argument("--out", type=Path, default=None, help="optional report path")
    p.add_argument("--image", default=DEFAULT_IMAGE, help=f"Postgres image (default {DEFAULT_IMAGE})")
    p.add_argument(
        "--timeout",
        type=int,
        default=180,
        help="seconds to wait for container readiness and restore",
    )
    return p.parse_args(argv)


def load_expect(path: Path) -> dict[str, int]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    tables = raw.get("tables") if isinstance(raw, dict) else None
    if not isinstance(tables, dict) or not tables:
        raise ProbeError("expect JSON needs a non-empty 'tables' object")
    out: dict[str, int] = {}
    for name, count in tables.items():
        if not isinstance(name, str) or not SAFE_IDENT.match(name):
            raise ProbeError(f"unsafe or invalid table name: {name!r}")
        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            raise ProbeError(f"expected count for {name} must be a non-negative integer")
        out[name] = count
    return out


def dump_fingerprint(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    return {
        "path": str(path.resolve()),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "format": "custom" if data.startswith(PG_CUSTOM_MAGIC) else "plain",
    }


def _run(cmd: list[str], *, input_bytes: bytes | None = None, timeout: int | None = None) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        cmd,
        input=input_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        check=False,
    )


def _docker_ok() -> None:
    r = _run(["docker", "info"], timeout=30)
    if r.returncode != 0:
        raise ProbeError("docker is not available")


def _unique(prefix: str) -> str:
    return f"{prefix}-{int(time.time())}-{secrets.token_hex(4)}"


class ThrowawayPostgres:
    """Isolated container, removed on exit. No staging connectivity.

    Uses ``--network none`` so the probe has no IP path to the staging DB or
    any other host service. ``docker exec`` still works via the daemon.
    """

    def __init__(self, image: str, timeout: int) -> None:
        self.image = image
        self.timeout = timeout
        self.network = "none"
        self.name = _unique("db-restore-probe")
        self.password = secrets.token_urlsafe(24)
        self._started = False

    def start(self) -> None:
        run = _run(
            [
                "docker", "run", "-d", "--rm",
                "--name", self.name,
                "--network", "none",
                "-e", f"POSTGRES_USER={DEFAULT_USER}",
                "-e", f"POSTGRES_PASSWORD={self.password}",
                "-e", f"POSTGRES_DB={DEFAULT_DB}",
                # No published ports: restore and queries stay inside the container.
                self.image,
            ],
            timeout=120,
        )
        if run.returncode != 0:
            self.cleanup()
            err = (run.stderr or b"").decode("utf-8", "replace")[:200]
            raise ProbeError(f"docker run failed: {err}")
        self._started = True
        self._wait_ready()

    def _wait_ready(self) -> None:
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            ready = _run(
                ["docker", "exec", self.name, "pg_isready", "-U", DEFAULT_USER, "-d", DEFAULT_DB],
                timeout=30,
            )
            if ready.returncode == 0:
                probe = _run(
                    [
                        "docker", "exec", "-e", f"PGPASSWORD={self.password}",
                        self.name, "psql", "-U", DEFAULT_USER, "-d", DEFAULT_DB,
                        "-tAc", "SELECT 1",
                    ],
                    timeout=30,
                )
                if probe.returncode == 0 and (probe.stdout or b"").strip() == b"1":
                    return
            time.sleep(1)
        raise ProbeError("throwaway Postgres did not become ready in time")

    def restore(self, dump: Path, fmt: str) -> None:
        data = dump.read_bytes()
        if fmt == "custom":
            cmd = [
                "docker", "exec", "-i",
                "-e", f"PGPASSWORD={self.password}",
                self.name,
                "pg_restore",
                "-U", DEFAULT_USER,
                "-d", DEFAULT_DB,
                "--no-owner",
                "--no-acl",
                "--exit-on-error",
            ]
        else:
            cmd = [
                "docker", "exec", "-i",
                "-e", f"PGPASSWORD={self.password}",
                self.name,
                "psql",
                "-U", DEFAULT_USER,
                "-d", DEFAULT_DB,
                "-v", "ON_ERROR_STOP=1",
            ]
        r = _run(cmd, input_bytes=data, timeout=self.timeout)
        if r.returncode != 0:
            err = (r.stderr or b"").decode("utf-8", "replace")
            # Strip any accidental password echo from tool noise.
            err = err.replace(self.password, "<redacted>")[:400]
            raise ProbeError(f"restore failed: {err}")

    def count_rows(self, table: str) -> int:
        if not SAFE_IDENT.match(table):
            raise ProbeError(f"unsafe table name: {table!r}")
        # Identifiers cannot be parameterised; SAFE_IDENT already validated.
        sql = f'SELECT COUNT(*)::text FROM "{table}"'
        r = _run(
            [
                "docker", "exec",
                "-e", f"PGPASSWORD={self.password}",
                self.name,
                "psql", "-U", DEFAULT_USER, "-d", DEFAULT_DB,
                "-tAc", sql,
            ],
            timeout=60,
        )
        if r.returncode != 0:
            err = (r.stderr or b"").decode("utf-8", "replace").replace(self.password, "<redacted>")[:200]
            raise ProbeError(f"count failed for {table}: {err}")
        text = (r.stdout or b"").decode("utf-8", "replace").strip()
        try:
            return int(text)
        except ValueError as exc:
            raise ProbeError(f"non-integer count for {table}: {text!r}") from exc

    def cleanup(self) -> None:
        if self._started:
            _run(["docker", "rm", "-f", "-v", self.name], timeout=60)
            self._started = False


def compare_counts(expected: dict[str, int], actual: dict[str, int]) -> list[dict[str, Any]]:
    mismatches: list[dict[str, Any]] = []
    for name, want in expected.items():
        got = actual.get(name)
        if got != want:
            mismatches.append({"table": name, "expected": want, "actual": got})
    return mismatches


def build_report(
    *,
    dump_meta: dict[str, Any],
    image: str,
    container: str,
    network: str,
    expected: dict[str, int],
    actual: dict[str, int] | None,
    error: str | None,
) -> dict[str, Any]:
    tables: dict[str, Any] = {}
    for name, want in expected.items():
        got = None if actual is None else actual.get(name)
        tables[name] = {
            "expected": want,
            "actual": got,
            "ok": got == want,
        }
    mismatches = compare_counts(expected, actual or {})
    ok = error is None and not mismatches
    return {
        "ok": ok,
        "dump": dump_meta,
        "image": image,
        "container": container,
        "network": network,
        "tables": tables,
        "mismatches": mismatches,
        "error": error,
    }


def run_probe(args: argparse.Namespace) -> dict[str, Any]:
    dump: Path = args.dump
    expect_path: Path = args.expect
    if not dump.is_file():
        raise ProbeError(f"dump file missing: {dump}")
    if not expect_path.is_file():
        raise ProbeError(f"expect file missing: {expect_path}")

    expected = load_expect(expect_path)
    dump_meta = dump_fingerprint(dump)
    _docker_ok()

    pg = ThrowawayPostgres(args.image, args.timeout)
    actual: dict[str, int] | None = None
    error: str | None = None
    try:
        pg.start()
        pg.restore(dump, dump_meta["format"])
        actual = {name: pg.count_rows(name) for name in expected}
    except ProbeError as exc:
        error = str(exc)
    finally:
        pg.cleanup()

    report = build_report(
        dump_meta=dump_meta,
        image=args.image,
        container=pg.name,
        network=pg.network,
        expected=expected,
        actual=actual,
        error=error,
    )
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return report


def write_synthetic_plain_dump(path: Path, counts: dict[str, int]) -> None:
    """Write a tiny plain-SQL dump for tests (no Docker required to create)."""
    lines = [
        "-- synthetic mini dump for db_restore_probe tests",
        "SET client_encoding = 'UTF8';",
    ]
    for table, n in counts.items():
        if not SAFE_IDENT.match(table):
            raise ProbeError(f"unsafe table name: {table!r}")
        lines.append(f'CREATE TABLE "{table}" (id integer PRIMARY KEY);')
        for i in range(n):
            lines.append(f'INSERT INTO "{table}" (id) VALUES ({i + 1});')
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        report = run_probe(args)
    except ProbeError as exc:
        report = {
            "ok": False,
            "dump": {"path": str(args.dump)},
            "image": args.image,
            "container": None,
            "network": None,
            "tables": {},
            "mismatches": [],
            "error": str(exc),
        }
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    sys.stdout.write(text)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
