"""Run the six local release gates on isolated copies of one committed revision."""

import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import time
from datetime import datetime, timezone


GATES = (
    "uv pip install --python venv/bin/python --require-hashes --no-deps -r requirements.lock -r requirements-dev.lock",
    "scripts/build_css.sh",
    "venv/bin/python -m pytest tests/ -q -n 4 --dist loadfile -p no:cacheprovider --timeout=120",
    "venv/bin/python -m pytest tests/clinic -q -p no:cacheprovider",
    "venv/bin/python -I clinic-spec/scripts/Verify-SuedhangPackage.py --root clinic-spec",
    "npm test",
)


def git_head(repo):
    return subprocess.check_output(["rtk", "git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()


def write_receipt(out, rows):
    path = out / "receipt.tmp"
    path.write_text(json.dumps(rows, indent=2) + "\n")
    path.replace(out / "receipt.json")


def environment(directory):
    env = os.environ.copy()
    scratch = directory / "tmp"
    scratch.mkdir()
    env.update(TMPDIR=str(scratch), TMP=str(scratch), TEMP=str(scratch))
    if "PYTEST_DEBUG_TEMPROOT" in env:
        env["PYTEST_DEBUG_TEMPROOT"] = str(scratch)
    for key, value in list(env.items()):
        # Relative paths are already in private checkouts. Some of these flags use "1" to enable tests.
        if (key.endswith(("_ARTIFACTS", "_ARTIFACTS_DIR", "_ARTIFACT_DIR", "_BROWSER_OUT",
                          "_SHOT_DIR", "_PROOFS", "_PROOF_DIR"))
                and (os.path.isabs(value) or ".." in Path(value).parts)):
            path = directory / "artifacts" / key
            path.mkdir(parents=True)
            env[key] = str(path)
    return env


def prepare(root, inputs, out, revision):
    """Clone tracked files only. Both suites get the same prepared browser assets and toolchain."""
    for required in ("static/vendor/js/vue.global.js", "node_modules/.bin/vitest", "venv/bin/python"):
        if not (inputs / required).is_file():
            raise FileNotFoundError(f"missing prepared release input: {required}")
    work = [out / "full", out / "clinic"]
    for path in work:
        subprocess.run(["rtk", "git", "clone", "--quiet", "--no-checkout",
                        str(root), str(path)], check=True)
        subprocess.run(["rtk", "git", "checkout", "--quiet", "--detach", revision], cwd=path, check=True)
        if git_head(path) != revision:
            raise RuntimeError(f"checkout mismatch in {path}")
    python = inputs / "venv/bin/python"
    subprocess.run(["rtk", "uv", "venv", "--python", str(python), str(out / "venv")], check=True)
    for path in work:
        (path / "venv").symlink_to(out / "venv", target_is_directory=True)
        shutil.copytree(inputs / "static/vendor", path / "static/vendor", dirs_exist_ok=True)
        shutil.copytree(inputs / "node_modules", path / "node_modules", symlinks=True)
    cached_cli = inputs / ".cache/tailwindcss"
    if cached_cli.is_dir():
        shutil.copytree(cached_cli, work[0] / ".cache/tailwindcss")
    return work


def stop_groups(processes):
    for proc, _ in processes.values():
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    for proc, _ in processes.values():
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()


def run_batch(numbers, work, rows, out):
    running = {}
    try:
        for number in numbers:
            row = rows[number - 1]
            checkout = work[1 if number == 4 else 0]
            folder = out / f"gate-{number}"
            folder.mkdir()
            env = environment(folder)
            row.update(state="running", started=datetime.now(timezone.utc).isoformat())
            write_receipt(out, rows)
            print(f"Gate {number} started", flush=True)
            start = time.monotonic()
            with (out / f"{number}.log").open("wb") as log:
                proc = subprocess.Popen(shlex.split(row["command"]), cwd=checkout, env=env,
                                        stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            running[number] = (proc, start)
        while running:
            for number, (proc, start) in list(running.items()):
                code = proc.poll()
                if code is None:
                    continue
                checkout = work[1 if number == 4 else 0]
                revision_matches = git_head(checkout) == rows[number - 1]["revision"]
                passed = code == 0 and revision_matches
                rows[number - 1].update(state="passed" if passed else "failed", exit=code,
                                        seconds=round(time.monotonic() - start, 3),
                                        finished=datetime.now(timezone.utc).isoformat())
                del running[number]
                write_receipt(out, rows)
                print(f"Gate {number}: {rows[number - 1]['state']} (exit {code})", flush=True)
            if running:
                time.sleep(0.1)
    finally:
        stop_groups(running)


def run(root, inputs, out, expected, serial=False):
    revision = git_head(root)
    if revision != expected:
        raise ValueError(f"requested revision {expected} differs from checkout {revision}")
    if out.is_relative_to(root) or out.is_relative_to(inputs):
        raise ValueError("choose an output directory outside the source and prepared checkout")
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    rows = [dict(gate=n, command="rtk " + command, revision=revision, state="pending", exit=None)
            for n, command in enumerate(GATES, 1)]
    write_receipt(out, rows)
    try:
        if os.environ.get("PYTEST_ADDOPTS", "").strip():
            raise ValueError("unset PYTEST_ADDOPTS to run the exact release gates")
        work = prepare(root, inputs, out, revision)
        for number in (1, 2):
            run_batch([number], work, rows, out)
            if rows[number - 1]["state"] != "passed":
                return False
        stylesheet = Path("static/css/tailwind.css")
        shutil.copy2(work[0] / stylesheet, work[1] / stylesheet)
        # A caller-provided database can be shared by both processes. Preserve sequential access.
        shared_db = any(os.environ.get(key) for key in ("PYTEST_DATABASE_URI", "TEST_DATABASE_URI"))
        if serial or shared_db:
            if shared_db:
                print("Shared test database configured: running the Python suites sequentially.", flush=True)
            run_batch([3], work, rows, out)
            run_batch([4], work, rows, out)
        else:
            run_batch([3, 4], work, rows, out)
        for number in (5, 6):
            run_batch([number], work, rows, out)
        return all(row["state"] == "passed" and row["exit"] == 0 for row in rows)
    finally:
        for row in rows:
            if row["state"] in ("pending", "running"):
                row["state"] = "blocked" if row["state"] == "pending" else "interrupted"
        write_receipt(out, rows)


def interrupt(signum, frame):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected", required=True, help="Full commit SHA of the release candidate")
    parser.add_argument("output", type=Path, help="New private directory for receipts, logs and checkouts")
    parser.add_argument("--inputs", type=Path, default=Path.cwd(),
                        help="Prepared checkout providing venv, node_modules and static/vendor")
    parser.add_argument("--serial", action="store_true", help="Measure the same checks without overlap")
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, interrupt)
    return 0 if run(Path.cwd(), args.inputs.resolve(), args.output.resolve(), args.expected, args.serial) else 1


if __name__ == "__main__":
    raise SystemExit(main())
