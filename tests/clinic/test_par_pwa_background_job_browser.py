"""PAR-OPS-004, permitted web alternative: a server job keeps running after its tab is closed.

Real app process, real upload, real ``ProcessingJob`` queue workers. Only the speech recognition
is synthetic: a local stand-in that holds the running job until the test releases it. A database
trigger records the status sequence of every job on the server side.

Native tray and OS autostart stay open (WG-OPS-004). Installing the PWA and a managed browser
start policy need a check on a real workstation; nothing here claims them.
"""

from __future__ import annotations

import json
import sqlite3
import struct
import sys
import threading
import time
import wave
from contextlib import closing, contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent / "browser"))
import v8_browser_support as support  # noqa: E402

API = "/api/clinic/v1"
ASR_TEXT = "Synthetisch erkannter Hintergrundauftrag."
STRANGER = "fremd-v860@local.test"
IDLE_MINUTES = 30

# Roles and pools of the shared V8 seed without its dictation: the upload creates the only one.
SERVER = support.SERVER.split("    rec = Recording(", 1)[0] + f'''\
    pools.allow(author.id, "own", actor_id=admin.id, actions=("edit", "export"))
    user("fremd-v860", {STRANGER!r})
    db.session.commit()

import os, time
from pathlib import Path
from types import SimpleNamespace
from src.config.startup import start_job_queue
from src.services import session_policy

# Server clock of the idle check only: the test ages a session without waiting.
SHIFT = Path(os.environ["PWA_CLOCK_SHIFT"])
session_policy.time = SimpleNamespace(
    time=lambda: time.time() + (int(SHIFT.read_text()) if SHIFT.exists() else 0))

start_job_queue(app)
server = make_server("127.0.0.1", port, app, threaded=True)
print("READY", flush=True)
server.serve_forever()
'''

TRAIL = """
CREATE TABLE test_job_trail (seq INTEGER PRIMARY KEY AUTOINCREMENT, job_id INTEGER, job_type TEXT, status TEXT);
CREATE TRIGGER test_job_trail_insert AFTER INSERT ON processing_job BEGIN
    INSERT INTO test_job_trail (job_id, job_type, status) VALUES (NEW.id, NEW.job_type, NEW.status);
END;
CREATE TRIGGER test_job_trail_update AFTER UPDATE OF status ON processing_job WHEN OLD.status IS NOT NEW.status BEGIN
    INSERT INTO test_job_trail (job_id, job_type, status) VALUES (NEW.id, NEW.job_type, NEW.status);
END;
"""


@contextmanager
def gated_asr():
    """Local speech recognition stand-in: ``entered`` says a job is running, ``release`` lets it finish."""
    entered, release, calls = threading.Event(), threading.Event(), []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            calls.append(self.path)
            entered.set()
            if not release.wait(120):
                self.send_error(503)
                return
            body = json.dumps({"text": ASR_TEXT, "language": "de", "duration": 3.0, "segments": []}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/v1", entered, release, calls
    finally:
        release.set()
        server.shutdown()
        server.server_close()


def _rows(database: Path, sql: str, *args) -> list[tuple]:
    with closing(sqlite3.connect(database, timeout=20)) as connection:
        return connection.execute(sql, args).fetchall()


def _rights(database: Path) -> dict[str, list[tuple]]:
    """Every row that could give somebody access: accounts, memberships, pools, grants, leases."""
    names = [name for (name,) in _rows(database, "SELECT name FROM sqlite_master WHERE type = 'table'")
             if name == "user" or any(part in name for part in ("grant", "member", "pool", "lease", "share"))]
    assert any("grant" in name for name in names) and "group_membership" in names, names
    # The account table changes on login (timestamps); only who exists and who is admin matters.
    return {name: sorted(_rows(database, "SELECT id, is_admin FROM user" if name == "user"
                               else f'SELECT * FROM "{name}"'), key=repr) for name in names}


def _health(context, base: str) -> list[dict]:
    response = context.request.get(base + API + "/jobs/health")
    assert response.status == 200, response.text()
    return response.json()["jobs"]


def test_job_keeps_running_after_the_tab_is_closed(tmp_path: Path, monkeypatch) -> None:
    shift = tmp_path / "clock-shift"
    with gated_asr() as (asr_url, entered, release, calls):
        for name, value in {
            "CLINIC_PROFILE": "staging", "CLINIC_KIS_DELIVERY_ENABLED": "",
            "CLINIC_ORIGINALS_ROOT": str(tmp_path / "originals"), "PWA_CLOCK_SHIFT": str(shift),
            "PLOUDRLI_SKIP_BACKGROUND_TASKS": "true", "SESSION_IDLE_TIMEOUT_MINUTES": str(IDLE_MINUTES),
            "JOB_QUEUE_WORKERS": "1", "SUMMARY_QUEUE_WORKERS": "1", "CONVERT_QUEUE_WORKERS": "1",
            "TRANSCRIPTION_BASE_URL": asr_url, "TRANSCRIPTION_API_KEY": "synthetic",
            "TRANSCRIPTION_CONNECTOR": "", "ASR_BASE_URL": "", "USE_ASR_ENDPOINT": "false",
            "CLINIC_GPU_ASR_BASE_URL": "", "TEXT_MODEL_BASE_URL": "http://127.0.0.1:9/v1",
        }.items():
            monkeypatch.setenv(name, value)
        wav = tmp_path / "synthetisch.wav"
        with wave.open(str(wav), "wb") as tone:
            tone.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            tone.writeframes((struct.pack("<h", 2000) * 40 + struct.pack("<h", -2000) * 40) * 600)

        with support.serve_app(tmp_path, SERVER) as base, sync_playwright() as playwright:
            database = tmp_path / "v860.db"
            with closing(sqlite3.connect(database, timeout=20)) as connection:
                connection.executescript(TRAIL)
            browser = playwright.chromium.launch(args=["--no-sandbox"])
            try:
                _journey(browser, base, database, wav, shift, entered, release, calls)
            finally:
                release.set()
                browser.close()


def _journey(browser, base, database, wav, shift, entered, release, calls) -> None:
    def context_for(email):
        return browser.new_context(storage_state=support.login(browser, base, email), locale="de-CH",
                                   viewport={"width": 1440, "height": 900})

    author = context_for(support.ROLES["author"])

    # 1. Start from the app shortcut of the served manifest and trigger the job through the real upload.
    manifest = author.request.get(base + "/static/manifest.json").json()
    start = next(item["url"] for item in manifest["shortcuts"] if item["name"] == "Neue Aufnahme")
    tab = author.new_page()
    tab.goto(base + start)
    tab.get_by_test_id("mode-file").click()
    tab.get_by_test_id("file-type-bericht").click()
    tab.locator("#crv-file").set_input_files(wav)
    with tab.expect_response(lambda r: r.url == base + "/upload" and r.request.method == "POST") as uploaded:
        tab.get_by_test_id("file-upload").click()
    assert uploaded.value.status == 202, uploaded.value.text()
    receipt = uploaded.value.json()
    dictation, recording = receipt["dictation_id"], receipt["id"]

    # 2. The job is running and held by the stand-in; only now the tab goes away.
    assert entered.wait(60), "the queue worker never reached speech recognition"
    jobs = "SELECT id, status FROM processing_job WHERE recording_id = ? AND job_type = 'transcribe'"
    ((job_id, status),) = _rows(database, jobs, recording)
    assert status == "processing"
    tab.close()
    assert author.pages == []

    # 3. Server queue without any tab: claimed, still running, visible to the authorised session.
    ((claimed_by, finished),) = _rows(
        database, "SELECT claimed_by, completed_at FROM processing_job WHERE id = ?", job_id)
    assert claimed_by and finished is None
    mine = [job for job in _health(author, base) if job["id"] == job_id]
    assert [(job["dictation_id"], job["state"]) for job in mine] == [(dictation, "processing")]

    release.set()
    deadline = time.monotonic() + 60
    while _rows(database, jobs, recording) != [(job_id, "completed")]:
        assert time.monotonic() < deadline, _rows(database, jobs, recording)
        time.sleep(0.1)
    assert author.pages == []  # finished with no tab open

    # 4. Exactly one job, one recognition call, one server receipt with the whole status sequence.
    trail = _rows(database, "SELECT status FROM test_job_trail WHERE job_id = ? ORDER BY seq", job_id)
    server_receipt = {"job_id": job_id, "status_sequence": [row[0] for row in trail]}
    print("server receipt:", json.dumps(server_receipt))
    assert server_receipt["status_sequence"] == ["queued", "processing", "completed"]
    # One upload gave one conversion and one recognition job, never a second one of either.
    assert _rows(database, "SELECT job_type, COUNT(DISTINCT job_id) FROM test_job_trail "
                 "WHERE job_type IN ('convert', 'transcribe') GROUP BY job_type ORDER BY job_type") == [
        ("convert", 1), ("transcribe", 1)]
    assert len(calls) == 1, calls
    assert _rows(database, "SELECT body FROM clinic_transcript_revision WHERE dictation_id = ? AND kind = 'ASR'",
                 dictation) == [(ASR_TEXT,)]

    # 5. Reopen under the same authorised session: the status is there, nothing is started again.
    link = f"{base}/#/diktat/{dictation}"
    again = author.new_page()
    again.goto(link)
    expect(again.get_by_test_id("text")).to_have_value(ASR_TEXT, timeout=support.SHOW_TIMEOUT_MS)
    again.get_by_test_id("clinic-dictation-link-jobs").click()
    view = again.get_by_test_id("clinic-jobs-view")
    row = view.get_by_test_id("job-list").locator(f'tr[data-id="{job_id}"]')
    expect(row).to_contain_text("Abgeschlossen")
    assert _rows(database, jobs, recording) == [(job_id, "completed")]
    assert len(calls) == 1, calls
    again.close()

    # 6. A foreign account following the start link gets neither the dictation nor its job.
    stranger = context_for(STRANGER)
    rights = _rights(database)
    foreign = stranger.new_page()
    detail = f"{base}{API}/dictations/{dictation}/detail"
    with foreign.expect_response(lambda r: r.url.startswith(f"{base}{API}/dictations/{dictation}/")) as refused:
        foreign.goto(link)
    assert refused.value.status in (403, 404), (refused.value.url, refused.value.status)
    assert stranger.request.get(detail).status in (403, 404)
    assert all(job["id"] != job_id and job["dictation_id"] != dictation for job in _health(stranger, base))
    expect(foreign.get_by_text(ASR_TEXT)).to_have_count(0)
    assert _rights(database) == rights
    stranger.close()

    # 7. An expired session has to sign in again; the start link restores nothing by itself.
    assert author.request.get(detail).status == 200
    shift.write_text(str((IDLE_MINUTES + 1) * 60))
    expired = author.new_page()
    expired.goto(link)
    assert urlsplit(expired.url).path == "/login", expired.url
    expect(expired.locator("input[name=password]:visible")).to_have_count(1)
    assert author.request.get(detail, max_redirects=0).status in (302, 401)
    assert author.request.get(base + API + "/jobs/health", max_redirects=0).status in (302, 401)
    assert _rights(database) == rights
    assert _rows(database, jobs, recording) == [(job_id, "completed")]
    author.close()
