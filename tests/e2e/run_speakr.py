"""Start Ploudrli from source the way the image runs it, for the browser smoke test.

    python tests/e2e/run_speakr.py --port 8899 --workdir /tmp/ploudrli-smoke

Settings come from smoke_env.py (config/env.whisperx.example plus a few
test changes). The launcher creates the database and the job's clinic
account first, then two recordings with transcripts
(seed_recordings.py); gunicorn then runs in the foreground until it is
stopped. Run it in the background and wait for /login to answer.
"""

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

from smoke_env import smoke_settings  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8899)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--workdir", default="/tmp/ploudrli-smoke")
    args = parser.parse_args()

    work = args.workdir
    for d in ("uploads", "exports", "auto-process", "instance"):
        os.makedirs(os.path.join(work, d), exist_ok=True)
    env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR") if k in os.environ}
    env.update(smoke_settings())
    env.update({
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{work}/instance/transcriptions.db", "PLOUDRLI_TEST_SQLITE": "1",
        # All source-smoke browsers and readiness probes share one loopback address.
        "RATELIMIT_ENABLED": "false",
        "UPLOAD_FOLDER": f"{work}/uploads",
        "AUTO_EXPORT_DIR": f"{work}/exports",
        "AUTO_PROCESS_WATCH_DIR": f"{work}/auto-process",
        "PYTHONUNBUFFERED": "1",
    })

    subprocess.run([sys.executable, "-m", "tests.e2e.smoke_account"], cwd=ROOT, check=True,
                   env={**env, "SPEAKR_SKIP_BACKGROUND_TASKS": "true",
                        "SPEAKR_SMOKE_USER": os.environ["SPEAKR_SMOKE_USER"],
                        "SPEAKR_SMOKE_PASSWORD": os.environ["SPEAKR_SMOKE_PASSWORD"]})
    # Recordings for the browser tests (no ASR service runs here)
    subprocess.run([sys.executable, "tests/e2e/seed_recordings.py"], cwd=ROOT, env=env, check=True)
    os.execvpe(sys.executable, [sys.executable, "-m", "gunicorn", "--workers", "2", "--worker-class", "gthread",
                                "--threads", "4", "--bind", f"{args.host}:{args.port}", "--timeout", "600",
                                "--no-control-socket", "--chdir", ROOT, "src.app:app"], env)


if __name__ == "__main__":
    main()
