"""WP-ACC-08: acceptance T-016, T-017, T-036, X-006 and T-054 in software.

The real Flask app runs in a child process with a throwaway SQLite database, a real
originals directory, real job-queue workers and real Chromium. Crashes are real process
exits (``os._exit``) at named persistence boundaries; the same database and port are
then started again. Audio and accounts are synthetic. The only stand-in is a local HTTP
stub for speech recognition. Nothing here is evidence for a GPU, a device, the import
agent binary, managed browsers or a real KIS.
"""

from __future__ import annotations

import hashlib
import io
import json
import math
import os
import re
import socket
import sqlite3
import struct
import subprocess
import sys
import threading
import time
import wave
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from uuid import uuid4

import pytest
from playwright.sync_api import Error, expect

import v8_browser_support as support

API = "/api/clinic/v1"
CRASH_EXIT = 86
SEED_TEXT = "Anamnese Husten seit drei Tagen."
AGENT_FINGERPRINT = "aa" * 20
PROXY_SECRET = "synthetic-proxy-secret-acc08-0123456789"
MASTER_SECRET = "synthetic-master-secret-acc08-0123456789"
OFFLINE_SECRET = "synthetic-offline-ingress-secret-acc08-01"
BROWSER_ID = "b" * 64

# The child app. Seeding happens once per database; a restart is a plain boot.
SERVER = r'''
import io, json, math, os, struct, sys, wave
from pathlib import Path
from werkzeug.serving import make_server
from src.app import app, db
from src.clinic import agent_channel, agent_channel_ingest, author_aliases, identity, import_centre, pools, web_ingest
from src.clinic import routes_correction, startup, workflow, workflow_finalize
from src.clinic.config import dev_defaults
from src.clinic.ingest import IngestService
from src.clinic.models import ClinicDictation, ClinicOriginal
from src.clinic.pools import ClinicAuthorPool, ClinicPoolRoute, ClinicStaffPool
from src.clinic.revisions import add_asr_revision
from src.config.startup import start_job_queue
from src.init_db import initialize_database
from src.models import Group, GroupMembership, Recording, User
from src.services.job_queue import job_queue

port, password, emails = int(sys.argv[1]), sys.argv[2], json.loads(sys.argv[3])
tmp = Path(os.environ["ACC_TMP"])
FAULT = tmp / "fault"


def crash(point):
    """Die like a killed process when the test armed this persistence boundary."""
    if FAULT.exists() and FAULT.read_text() == point:
        FAULT.unlink()
        print("CRASH " + point, flush=True)
        os._exit(86)


def around(owner, name, before=None, after=None, when=lambda *a, **k: True):
    original = getattr(owner, name)

    def wrapped(*args, **kwargs):
        if before and when(*args, **kwargs):
            crash(before)
        result = original(*args, **kwargs)
        if after and result is not None and when(*args, **kwargs):
            crash(after)
        return result

    setattr(owner, name, wrapped)


def install_faults():
    publish = IngestService._publish

    def published(self, spool, dest, digest):
        publish(self, spool, dest, digest)
        crash("object.written")

    IngestService._publish = published
    around(web_ingest, "register_upload", after="upload.row_committed")
    around(web_ingest, "take_receipt", before="take.committed")
    around(agent_channel_ingest, "_finish_ingest", before="agent.original_committed")
    around(routes_correction.at, "tokens_for", before="save.in_transaction")
    around(workflow_finalize.release, "create_release", after="release.in_transaction")
    around(job_queue, "enqueue", before="release.committed",
           when=lambda *a, **k: "clinic_release_id" in (k.get("params") or {}))
    claim = job_queue._claim_next_job

    def claimed(job_types, queue_name):
        job = claim(job_types, queue_name)
        if job is not None and job.job_type == "transcribe":
            crash("job.claimed")
        return job

    job_queue._claim_next_job = claimed

    @app.after_request
    def lost_answer(response):
        from flask import request
        if request.method == "POST" and response.status_code in (200, 201):
            for suffix, point in (("/correction/save", "save.ack"), ("/releases", "release.ack"),
                                  ("/finalize", "agent.ack")):
                if request.path.endswith(suffix):
                    crash(point)
        return response


def user(name, email, admin=False):
    row = User(username=name, email=email, password=identity.hash_password(password), is_admin=admin)
    db.session.add(row)
    db.session.flush()
    db.session.add(identity.ClinicAccountPolicy(user_id=row.id, status="active", login_policy="local_only"))
    return row


def tone():
    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(b"".join(struct.pack("<h", int(3000 * math.sin(i * 0.17))) for i in range(16000 * 12)))
    return out.getvalue()


def seed():
    import hashlib
    admin = user("admin-v860", emails["admin"], admin=True)
    author, typist = user("author-v860", emails["author"]), user("typist-v860", emails["typist"])
    lead = user("lead-v860", emails["lead"])
    pool = ClinicAuthorPool(name="Autoren Abnahme", created_by=admin.id)
    group = Group(name="Schreibdienst Abnahme", created_by=admin.id)
    db.session.add_all([pool, group])
    db.session.flush()
    staff = ClinicStaffPool(group_id=group.id, created_by=admin.id)
    db.session.add(staff)
    db.session.flush()
    db.session.add(ClinicPoolRoute(author_pool_id=pool.id, staff_pool_id=staff.id, created_by=admin.id))
    db.session.add(GroupMembership(group_id=group.id, user_id=typist.id, role="member"))
    db.session.add(GroupMembership(group_id=group.id, user_id=lead.id, role="admin"))
    db.session.commit()
    pools.add_author_member(pool.id, author.id, actor_id=admin.id)
    pools.allow(typist.id, "pool", actor_id=admin.id, pool_id=pool.id, actions=("play", "edit", "release"))
    pools.allow(lead.id, "pool", actor_id=admin.id, pool_id=pool.id, actions=("view", "play", "edit", "release"))
    pools.allow(author.id, "own", actor_id=admin.id, actions=("edit", "export"))

    data = tone()
    receipt = IngestService(startup.originals_root(app)).store_original(
        io.BytesIO(data), declared_sha256=hashlib.sha256(data).hexdigest(), declared_size=len(data),
        origin="web-upload", origin_ref="device:synthetic:asr=off:", author_user_id=author.id,
        idempotency_key="seed-acc08")
    dictation = db.session.get(ClinicDictation, receipt.dictation_id)
    dictation.pool_id = pool.id
    db.session.get(Recording, dictation.recording_id).title = "Synthetisch"
    original = ClinicOriginal.query.filter_by(dictation_id=dictation.id).one()
    add_asr_revision(dictation, original, "Anamnese Husten seit drei Tagen.", "model:synthetic")
    db.session.add(workflow.ClinicWorkflowDictation(
        id=dictation.id, author_user_id=author.id, pool_id=pool.id, assignee_user_id=typist.id,
        status=workflow.TO_WRITE, audio_seconds=12))
    db.session.commit()

    policy = agent_channel.ChannelPolicy(master_secret=os.environ["CLINIC_AGENT_MASTER_SECRET"].encode(),
                                         authorise=lambda _user, _action: True)
    registered = agent_channel.register_agent(policy, actor_user_id=admin.id, display_name="Synthetischer Agent",
                                              allowed_sources=["USB-1"], credential_fingerprint="aa" * 20)
    author_aliases.add_author_alias(actor_user_id=admin.id, kind="device", code="USB-1", author_user_id=author.id,
                                    provenance="synthetische Abnahme", may_assign_author=lambda _a, _b: True)
    import_centre.create_import_intent(actor_user_id=admin.id, source_kind="device", source_ref="USB-1",
                                       expected_files=["1.wav", "2.wav"], target_author_user_id=author.id,
                                       target_pool_id=pool.id, overrides={}, may_assign_author=lambda _a, _b: True)
    sources = []
    for number in (1, 2):
        payload = data[:-2] + bytes([number, 0])
        item = {"source_id": f"src-{number}", "root_id": "USB-1", "relative_path": f"a/{number}.wav",
                "size": len(payload), "mtime_utc": "2026-11-17T07:00:00+00:00",
                "sha256": hashlib.sha256(payload).hexdigest(), "snapshot_version": "v1"}
        principal = agent_channel.authenticate_agent("aa" * 20)
        agent_channel.report_inventory(principal, policy, {"items": [item]})
        intent = agent_channel.create_intent(policy, actor_user_id=admin.id, agent_id=registered["agent_id"],
                                             source_id=f"src-{number}", snapshot_version="v1")
        path = tmp / f"agent-{number}.wav"
        path.write_bytes(payload)
        sources.append({"path": str(path), "intent_id": intent["intent_id"]})
    (tmp / "seed.json").write_text(json.dumps({"dictation": receipt.dictation_id, "agent": sources}))


if os.environ.get("ACC_OFFLINE_GRANT"):
    # The single staging test approval; only a trusted ingress knows the proxy secret.
    dev_defaults()["web_client"]["managed_offline_enabled"] = True

with app.app_context():
    initialize_database(app)
    db.create_all()
    if not (tmp / "seed.json").exists():
        seed()
    if os.environ.get("ACC_OFFLINE_GRANT"):
        account = User.query.filter_by(email=emails["author"]).one().get_id()
        dev_defaults()["web_client"]["managed_offline_test_grant"] = {
            "account_version": account, "browser_id": "b" * 64, "version": 1, "quota_bytes": 1048576,
            "expires_at": 2147483000}
install_faults()
if os.environ.get("ACC_WORKERS") == "1":
    start_job_queue(app)
server = make_server("127.0.0.1", port, app, threaded=True)
print("READY", flush=True)
server.serve_forever()
'''


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class App:
    """One synthetic installation: fixed port, one database, restartable after a crash."""

    def __init__(self, tmp: Path, **env: str):
        assert (support.ROOT / "static/vendor").is_dir() and (support.ROOT / "static/css/tailwind.css").is_file(), (
            "static/vendor or static/css/tailwind.css missing: see tests/clinic/browser/README.md")
        self.tmp, self.port, self.proc = tmp, _free_port(), None
        self.base = f"http://127.0.0.1:{self.port}"
        self.env = {
            **support.server_env(tmp), "ACC_TMP": str(tmp), "PLOUDRLI_TEST_SQLITE": "1",
            "PLOUDRLI_SKIP_BACKGROUND_TASKS": "true", "SECRET_KEY": "synthetic-acc08",
            "CLINIC_ORIGINALS_ROOT": str(tmp / "originals"), "CLINIC_PROFILE": "staging",
            "CLINIC_KIS_DELIVERY_ENABLED": "", "JOB_QUEUE_WORKERS": "1", "SUMMARY_QUEUE_WORKERS": "1",
            "CONVERT_QUEUE_WORKERS": "1", "TRANSCRIPTION_CONNECTOR": "", "ASR_BASE_URL": "",
            "USE_ASR_ENDPOINT": "false", "CLINIC_GPU_ASR_BASE_URL": "", "TRANSCRIPTION_API_KEY": "synthetic",
            "TRANSCRIPTION_BASE_URL": f"http://127.0.0.1:{_free_port()}/v1",  # nothing listens here
            "CLINIC_AGENT_PROXY_SECRET": PROXY_SECRET, "CLINIC_AGENT_MASTER_SECRET": MASTER_SECRET,
            "CLINIC_OFFLINE_TEST_PROXY_SECRET": OFFLINE_SECRET, **env,
        }

    def start(self, dies_at_boot: bool = False) -> "App":
        log = self.tmp / "server.log"
        offset = log.stat().st_size if log.exists() else 0
        with open(log, "a") as out:
            self.proc = subprocess.Popen(
                [sys.executable, "-c", SERVER, str(self.port), support.PASSWORD, json.dumps(support.ROLES)],
                cwd=support.ROOT, env=self.env, stdout=out, stderr=subprocess.STDOUT, text=True)
        _until(lambda: "READY" in log.read_bytes()[offset:].decode(errors="replace") or self.proc.poll() is not None,
               "server start", 120)
        assert dies_at_boot or self.proc.poll() is None, log.read_text()[-4000:]
        return self

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            self.proc.wait(timeout=20)

    def arm(self, point: str) -> None:
        (self.tmp / "fault").write_text(point)

    def crashed(self, point: str) -> None:
        """The armed boundary was really reached and the process really died there."""
        assert self.proc.wait(timeout=30) == CRASH_EXIT, (self.tmp / "server.log").read_text()[-4000:]
        assert f"CRASH {point}" in (self.tmp / "server.log").read_text()

    def restart(self) -> None:
        self.stop()
        self.start()

    @property
    def seed(self) -> dict:
        return json.loads((self.tmp / "seed.json").read_text())

    def rows(self, sql: str, *args) -> list[tuple]:
        connection = sqlite3.connect(self.tmp / "v860.db", timeout=20)
        try:
            with connection:
                return connection.execute(sql, args).fetchall()
        finally:
            connection.close()

    def originals(self) -> dict[str, str]:
        """Every file in the original store with the hash of its present bytes."""
        root = self.tmp / "originals"
        return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in sorted(root.rglob("*")) if path.is_file()}

    def expire_job_leases(self) -> None:
        """Let the dead process's job lease run out without waiting two minutes."""
        self.rows("UPDATE processing_job SET heartbeat_at = strftime('%Y-%m-%d %H:%M:%S.000000', 'now', '-1 hour') "
                  "WHERE status = 'processing'")


@contextmanager
def installation(tmp: Path, **env: str):
    app = App(tmp, **env)
    try:
        yield app.start()
    finally:
        app.stop()


def _until(check, what: str, seconds: float = 30):
    deadline = time.monotonic() + seconds
    pause = threading.Event()
    while True:
        value = check()
        if value:
            return value
        assert time.monotonic() < deadline, f"timed out waiting for {what}"
        pause.wait(0.05)


@contextmanager
def stub_asr(text: str):
    """Local speech recognition stand-in; counts the requests it answered."""
    calls: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            calls.append(self.path)
            body = json.dumps({"text": text, "language": "de", "duration": 1.0, "segments": []}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/v1", calls
    finally:
        server.shutdown()
        server.server_close()


def _wav(path: Path, seconds: int = 3, step: float = 0.11) -> Path:
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(b"".join(struct.pack("<h", int(2500 * math.sin(i * step))) for i in range(16000 * seconds)))
    return path


@contextmanager
def session(browser, app: App, role: str, **options):
    state = support.login(browser, app.base, support.ROLES[role])
    context = browser.new_context(storage_state=state, locale="de-CH",
                                  viewport={"width": 1440, "height": 900}, **options)
    try:
        page = context.new_page()
        page.js_errors = []
        page.on("pageerror", lambda error, page=page: page.js_errors.append(str(error)))
        yield page
    finally:
        context.close()


@contextmanager
def microphone(browser):
    """A second Chromium with a synthetic capture device, for the real recorder."""
    instance = browser.browser_type.launch(
        executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
        args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
    try:
        yield instance
    finally:
        instance.close()


def _choose_file(page, app: App, path: Path) -> None:
    page.goto(app.base + "/#/aufnahmen")
    page.goto(app.base + "/#/neu")
    page.get_by_test_id("mode-file").click()
    page.get_by_test_id("file-type-bericht").click()
    page.locator("#crv-file").set_input_files(path)
    expect(page.get_by_test_id("file-name")).to_have_text(path.name)


def _upload(page, app: App, path: Path) -> dict:
    _choose_file(page, app, path)
    with page.expect_response(lambda r: r.url == app.base + "/upload" and r.request.method == "POST") as response:
        page.get_by_test_id("file-upload").click()
    assert response.value.status == 202, response.value.text()
    return response.value.json()


def _record(page, app: App) -> None:
    """Record a short take with the real desktop recorder; it is not stopped yet."""
    page.goto(app.base + "/#/neu")
    view = page.get_by_test_id("clinic-recording-view")
    expect(view.get_by_test_id("rec-begin")).to_be_enabled(timeout=30000)
    view.get_by_test_id("rec-start").get_by_role("radio").check()
    view.get_by_test_id("rec-begin").click()
    page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 2")


def _open_dictation(page, app: App, dictation: str) -> None:
    page.goto("about:blank")  # a hash change alone would keep the previous view mounted
    page.goto(f"{app.base}/#/diktat/{dictation}")
    expect(page.get_by_test_id("clinic-correction-view")).to_be_visible(timeout=30000)


def _acquire(page) -> None:
    """Take the write lease; the editor may already be taking it by itself."""
    text = page.get_by_test_id("text")
    button = page.locator('[data-action="acquire"]:enabled')

    def writable() -> bool:
        if text.is_visible() and text.is_editable():
            return True
        if button.count():
            try:
                button.first.click(timeout=1000)
            except Error:
                return False  # the automatic acquire replaced the button meanwhile; look again
        return False

    _until(writable, "the write lease")


def _save(page) -> dict:
    with page.expect_response(lambda r: r.url.endswith("/correction/save") and r.request.method == "POST"
                              and r.status == 200) as response:
        page.get_by_test_id("save").click()
    expect(page.get_by_test_id("save-state")).to_have_attribute("data-state", "saved")
    return response.value.json()


def _revisions(app: App, dictation: str) -> list[tuple]:
    """(id, parent, kind, body) of every text revision, oldest first."""
    return app.rows("SELECT id, parent_revision_id, kind, body FROM clinic_transcript_revision "
                    "WHERE dictation_id = ? ORDER BY created_at", dictation)


def _dictations(app: App) -> list[str]:
    return [row[0] for row in app.rows("SELECT id FROM clinic_dictation ORDER BY created_at, id")]


def _original(app: App, dictation: str) -> tuple[str, str, str]:
    """(content hash, hash of the stored bytes now, receipt) of a dictation's one original."""
    rows = app.rows("SELECT content_hash, storage_key, receipt FROM clinic_original_version WHERE dictation_id = ?", dictation)
    assert len(rows) == 1, rows
    content_hash, key, receipt = rows[0]
    return content_hash, app.originals()[key], receipt


def _jobs(app: App, dictation: str) -> list[tuple]:
    """(job type, status) of the jobs on the upload recording this dictation links to."""
    ref = app.rows("SELECT origin_ref FROM clinic_original_version WHERE dictation_id = ?", dictation)[0][0]
    assert ref.startswith("upload:recording:"), ref
    return app.rows("SELECT job_type, status FROM processing_job WHERE recording_id = ? ORDER BY id",
                    int(ref.split(":")[2]))


def _listed(page, app: App, dictation: str) -> dict:
    items = page.request.get(app.base + API + "/recordings").json()["items"]
    return next(item for item in items if item["dictation_id"] == dictation)


# --- T-016 -------------------------------------------------------------------------------------

def test_t_016_asr_outage_keeps_audio_and_manual_transcription_and_refuses_defective_audio(browser, tmp_path):
    """T-016: unreachable recognition never blocks manual work; defective audio stays an error."""
    good = _wav(tmp_path / "diktat.wav")
    defective = tmp_path / "defekt.wav"
    defective.write_bytes(good.read_bytes()[:30])  # cut inside the WAV header
    digest = hashlib.sha256(good.read_bytes()).hexdigest()

    with installation(tmp_path, ACC_WORKERS="1") as app, \
            session(browser, app, "author") as author, session(browser, app, "typist") as typist:
        did = _upload(author, app, good)["dictation_id"]
        _until(lambda: _listed(author, app, did)["processing_status"] == "FAILED", "recognition to give up")
        assert _jobs(app, did)[-1] == ("transcribe", "failed")
        assert app.rows("SELECT retry_count FROM processing_job WHERE job_type = 'transcribe'")[0][0] == 3
        assert "APIConnectionError" in (app.tmp / "server.log").read_text()  # really unreachable
        before = app.originals(), _dictations(app)

        # Parallel, in the second browser: a defective file is a visible failure, not a dictation.
        with session(browser, app, "author") as second:
            _choose_file(second, app, defective)
            with second.expect_response(lambda r: r.url == app.base + "/upload") as refused:
                second.get_by_test_id("file-upload").click()
            assert (refused.value.status, refused.value.json()["code"]) == (400, "audio_decode_failed")
            view = second.get_by_test_id("clinic-recording-view")
            expect(view.get_by_text("Speichern nicht bestätigt. Das Diktat wurde nicht gesendet.")).to_be_visible()
            expect(second.get_by_role("button", name="Erneut hochladen", exact=True)).to_be_visible()
            expect(second.get_by_test_id("created-id")).to_have_count(0)
        assert _dictations(app) == before[1]
        assert app.originals() == before[0]

        # The author reaches the recording, hears the validated original and writes by hand.
        author.goto(app.base + "/#/aufnahmen")
        row = author.locator(f'[data-testid="open-link"][data-id="{did}"]')
        expect(author.locator(f'[data-row][data-id="{did}"]')).to_contain_text("Text konnte nicht erstellt werden")
        row.click()
        expect(author.get_by_role("note").filter(has_text="Keine automatische Erkennung vorhanden.")).to_be_visible()
        text = author.get_by_test_id("text")
        expect(text).to_have_value("")
        expect(text).to_be_editable()
        text.fill("Manuelle Abschrift trotz Ausfall.")
        first = _save(author)
        with author.expect_response(lambda r: r.url.endswith(f"/dictations/{did}/send")) as sent:
            author.get_by_test_id("confirm-send").click()
        assert sent.value.status == 200, sent.value.text()

        # The typist continues on the sent dictation while recognition is still down.
        _open_dictation(typist, app, did)
        expect(typist.get_by_test_id("text")).to_have_value("Manuelle Abschrift trotz Ausfall.")
        take = typist.get_by_role("button", name="Diktat übernehmen und schreiben", exact=True)
        expect(take.or_(typist.locator('[data-action="acquire"]')).first).to_be_visible()
        (take if take.is_visible() else typist.locator('[data-action="acquire"]')).click()
        expect(typist.get_by_test_id("text")).to_be_editable()
        typist.get_by_test_id("play-toggle").click()
        typist.wait_for_function("[...document.querySelectorAll('audio')].some(a => a.currentTime > 0.1)")
        audio = typist.request.get(f"{app.base}{API}/dictations/{did}/audio/derived")
        assert audio.status == 200 and audio.headers["content-type"] == "audio/wav"
        with wave.open(io.BytesIO(audio.body())) as played, wave.open(str(good)) as source:
            assert played.readframes(played.getnframes()) == source.readframes(source.getnframes())
        typist.get_by_test_id("text").fill("Manuelle Abschrift trotz Ausfall, vom Sekretariat geprüft.")
        second_save = _save(typist)

        history = _revisions(app, did)
        assert [(row[0], row[1], row[2]) for row in history] == [
            (first["text_revision_id"], None, "HUMAN"),
            (second_save["text_revision_id"], first["text_revision_id"], "HUMAN")]
        assert _original(app, did)[:2] == (digest, digest)
        assert not author.js_errors and not typist.js_errors, (author.js_errors, typist.js_errors)


# --- T-017 -------------------------------------------------------------------------------------

def test_t_017_two_writers_conflict_takeover_and_stale_save_never_overwrites(browser, tmp_path):
    """T-017: audio, position, speed, autosave, versions and time-limited takeover with two browsers."""
    with installation(tmp_path) as app, \
            session(browser, app, "typist") as a, session(browser, app, "lead") as b:
        did = app.seed["dictation"]
        path = f"{app.base}{API}/dictations/{did}"
        original = _original(app, did)
        _open_dictation(a, app, did)
        _acquire(a)
        lease = a.request.get(path + "/leases").json()
        until = datetime.fromisoformat(lease["until"].replace("Z", "+00:00"))
        assert 0 < (until - datetime.now(timezone.utc)).total_seconds() <= 300  # time-limited

        # Audio, time position and speed are real media state.
        speed = a.get_by_test_id("tempo-select")
        speed.select_option("1.5")
        a.get_by_test_id("play-toggle").click()
        a.wait_for_function("[...document.querySelectorAll('audio')].some("
                            "x => x.currentTime > 0.3 && x.playbackRate === 1.5 && !x.paused)")
        a.get_by_test_id("play-toggle").click()
        a.get_by_role("slider", name="Position").first.fill("4")
        a.wait_for_function("[...document.querySelectorAll('audio')].some(x => x.paused && x.currentTime >= 3.9)")

        # Autosave: no click on Speichern.
        with a.expect_response(lambda r: r.url.endswith("/correction/save") and r.status == 200,
                               timeout=20000) as automatic:
            a.get_by_test_id("text").fill("Fassung A, automatisch gespeichert.")
        saved_a = automatic.value.request.post_data_json
        assert saved_a["audio_position_ms"] >= 3900
        revision_a = automatic.value.json()["text_revision_id"]
        expect(a.get_by_test_id("save-state")).to_have_attribute("data-state", "saved")
        held_a = a.request.get(path + "/leases").json()

        # B opens the same dictation: read only, the conflict is visible, a plain acquire is refused.
        _open_dictation(b, app, did)
        expect(b.get_by_test_id("text")).to_have_value("Fassung A, automatisch gespeichert.")
        expect(b.get_by_test_id("text")).not_to_be_editable()
        expect(b.get_by_test_id("lease-bar")).to_contain_text("Dieses Diktat wird von einer anderen Person bearbeitet.")
        expect(b.locator('[data-action="acquire"]')).to_have_count(0)
        refused = _command(b, app, path + "/leases", {})
        assert refused.status in (409, 423), refused.text()
        assert a.request.get(path + "/leases").json()["holder_user_id"] == held_a["holder_user_id"]

        # Takeover is an explicit, confirmed action; the question is the app's own dialog
        # (dialog standard, owner 2026-12-04), no longer the browser's confirm().
        question = b.locator("dialog[data-app-dialog]")
        with b.expect_response(lambda r: r.url == path + "/leases/takeover") as taken:
            b.get_by_test_id("lease-bar").get_by_role("button", name="Übernehmen", exact=True).click()
            expect(question.locator(".app-dialog__message")).to_have_text("Die Bearbeitung von der anderen Person übernehmen?")
            question.locator("[data-app-dialog-confirm]").click()
        expect(question).to_have_count(0)
        assert taken.value.json()["generation"] == held_a["generation"] + 1
        expect(b.get_by_test_id("text")).to_be_editable()
        b.get_by_test_id("text").fill("Fassung B nach Übernahme.")
        revision_b = _save(b)["text_revision_id"]

        # A still believes it holds the dictation and saves: refused, A's words stay on A's screen.
        with a.expect_response(lambda r: r.url.endswith("/correction/save")) as stale:
            a.get_by_test_id("text").fill("Veralteter Text von A.")
            a.keyboard.press("Control+s")
        assert (stale.value.status, stale.value.json()["code"]) == (409, "LEASE_STALE")
        expect(a.get_by_test_id("save-state")).to_contain_text("Änderungen sind nicht gespeichert")
        expect(a.get_by_test_id("text")).to_have_value("Veralteter Text von A.")
        expect(a.get_by_test_id("text")).not_to_be_editable()
        renewed = _command(a, app, path + "/leases/renew",
                           {"lease_id": taken.value.json()["lease_id"], "generation": held_a["generation"]})
        assert renewed.status == 409, renewed.text()

        history = _revisions(app, did)
        assert [(row[1], row[3]) for row in history[1:]] == [
            (history[0][0], "Fassung A, automatisch gespeichert."), (revision_a, "Fassung B nach Übernahme.")]
        assert history[-1][0] == revision_b
        # Leaving with the refused words asks first; nothing is dropped silently.
        a.get_by_test_id("clinic-dictation-link-activity").click()
        leaving = a.get_by_role("dialog", name="Schreibplatz verlassen?")
        expect(leaving).to_be_visible()
        leaving.get_by_role("button", name="Änderungen verwerfen", exact=True).click()
        expect(a.get_by_test_id("history-section")).to_be_visible()

        # The grant is time limited: after expiry B's unrefreshed editor cannot write either.
        app.rows("UPDATE clinic_review_lease SET expires_at = datetime('now', '-1 minute') WHERE dictation_id = ?", did)
        with b.expect_response(lambda r: r.url.endswith("/correction/save")) as late:
            b.get_by_test_id("text").fill("Zu spät gespeichert.")
            b.keyboard.press("Control+s")
        assert late.value.status == 409, late.value.text()
        assert _revisions(app, did) == history
        _open_dictation(a, app, did)
        expect(a.get_by_test_id("text")).to_have_value("Fassung B nach Übernahme.")
        _acquire(a)
        assert a.request.get(path + "/leases").json()["generation"] == taken.value.json()["generation"] + 1
        assert _original(app, did) == original and original[0] == original[1]
        assert not a.js_errors and not b.js_errors, (a.js_errors, b.js_errors)


def _command(page, app: App, url: str, body: dict):
    token = page.request.get(app.base + "/api/csrf-token").json()["csrf_token"]
    return page.request.post(url, data=body, headers={"X-CSRF-Token": token, "Idempotency-Key": str(uuid4())})


# --- T-036 -------------------------------------------------------------------------------------

def test_t_036_crash_chain_upload_claim_save_release_loses_and_doubles_nothing(browser, tmp_path):
    """T-036: real process crashes along one order, from upload to release."""
    take = _wav(tmp_path / "kette.wav")
    digest = hashlib.sha256(take.read_bytes()).hexdigest()
    with stub_asr("Synthetisch erkannter Text.") as (asr_url, calls), \
            installation(tmp_path, ACC_WORKERS="1", TRANSCRIPTION_BASE_URL=asr_url) as app, \
            session(browser, app, "author") as author, session(browser, app, "typist") as typist:
        seeded = _dictations(app)

        # 1. Crash after the object write, before the database commit.
        files = set(app.originals())
        _choose_file(author, app, take)
        app.arm("object.written")
        author.get_by_test_id("file-upload").click()
        app.crashed("object.written")
        expect(author.get_by_role("button", name="Erneut hochladen", exact=True)).to_be_visible()
        expect(author.get_by_test_id("created-id")).to_have_count(0)
        orphan, = set(app.originals()) - files
        assert app.originals()[orphan] == digest and _dictations(app) == seeded
        inode = (app.tmp / "originals" / orphan).stat().st_ino
        app.start()

        # 2. The retry reuses that object; the process then dies right after claiming the job.
        app.arm("job.claimed")
        with author.expect_response(lambda r: r.url == app.base + "/upload" and r.status == 202) as response:
            author.get_by_role("button", name="Erneut hochladen", exact=True).click()
        did = response.value.json()["dictation_id"]
        app.crashed("job.claimed")
        assert _dictations(app) == seeded + [did]
        assert (app.tmp / "originals" / orphan).stat().st_ino == inode
        assert set(app.originals()) == files | {orphan}
        assert _jobs(app, did)[-1] == ("transcribe", "processing")
        assert not calls and not _revisions(app, did)
        app.expire_job_leases()
        app.start()
        _until(lambda: ("transcribe", "completed") in _jobs(app, did), "the recovered job", 60)
        assert [kind for kind, _ in _jobs(app, did)].count("transcribe") == 1
        assert len(calls) == 1
        assert [(row[2], row[3]) for row in _revisions(app, did)] == [("ASR", "Synthetisch erkannter Text.")]
        assert _original(app, did)[:2] == (digest, digest)

        # 3. Crash inside the save transaction.
        target = app.seed["dictation"]
        path = f"{app.base}{API}/dictations/{target}"
        _open_dictation(typist, app, target)
        _acquire(typist)
        history = _revisions(app, target)
        app.arm("save.in_transaction")
        typist.get_by_test_id("text").fill("Fassung eins.")
        typist.keyboard.press("Control+s")
        app.crashed("save.in_transaction")
        expect(typist.get_by_test_id("save-state")).not_to_have_attribute("data-state", "saved")
        assert _revisions(app, target) == history
        app.start()
        _settle_save(typist)
        history_one = _revisions(app, target)
        assert [row[3] for row in history_one] == [SEED_TEXT, "Fassung eins."]

        # 4. Crash after the commit, before the browser gets the answer.
        app.arm("save.ack")
        typist.get_by_test_id("text").fill("Fassung zwei.")
        typist.keyboard.press("Control+s")
        app.crashed("save.ack")
        committed = _revisions(app, target)
        assert [row[3] for row in committed] == [SEED_TEXT, "Fassung eins.", "Fassung zwei."]
        expect(typist.get_by_test_id("save-state")).not_to_have_attribute("data-state", "saved")
        expect(typist.get_by_test_id("text")).to_have_value("Fassung zwei.")
        app.start()
        _settle_save(typist)
        assert _revisions(app, target) == committed  # the replayed save adds nothing

        # 5. Release: the author binds the synthetic case, the typist finishes the dictation.
        with typist.expect_response(lambda r: r.url == path + "/leases/release" and r.status == 200):
            typist.get_by_role("button", name="Bearbeitung beenden", exact=True).click()
        typist.goto("about:blank")
        _open_dictation(author, app, target)
        author.get_by_test_id("clinic-dictation-link-detail").click()
        lease_bar = author.get_by_role("region", name="Bearbeitungsstatus").or_(
            author.get_by_role("group", name="Bearbeitungsstatus")).first
        lease_bar.get_by_role("button", name="Übernehmen und bearbeiten", exact=True).click()
        context = author.get_by_test_id("context-bind")
        context.get_by_label("Synthetische Fallnummer").fill("SYN-0808")
        with author.expect_response(lambda r: r.url == path + "/context" and r.request.method == "POST") as bound:
            context.get_by_role("button", name="Fallnummer verknüpfen").click()
        assert bound.value.status == 201, bound.value.text()
        with author.expect_response(lambda r: r.url == path + "/leases/release" and r.status == 200):
            lease_bar.get_by_role("button", name=re.compile("^(Freigeben|Bearbeitung beenden)$")).click()
        _open_dictation(typist, app, target)
        typist.get_by_test_id("clinic-dictation-link-review").click()
        review = typist.get_by_test_id("clinic-review-view")
        with typist.expect_response(lambda r: r.url == path + "/leases" and r.request.method == "POST"):
            review.get_by_test_id("begin-review").click()
        review.get_by_role("button", name="Fertigstellen", exact=True).click()
        finish = review.get_by_role("dialog", name="Fertigstellen")
        for box in finish.get_by_role("checkbox").all():
            box.check()
        confirm = finish.get_by_role("button", name="Ohne Ausgabe fertigstellen", exact=True)
        done = finish.get_by_role("status").filter(has_text="Das Diktat ist fertiggestellt.")
        releases = "SELECT id, transcript_revision_id FROM clinic_release WHERE dictation_id = ?"
        release_jobs = "SELECT status FROM processing_job WHERE job_type = 'clinic_finalize'"

        app.arm("release.in_transaction")
        confirm.click()
        app.crashed("release.in_transaction")
        expect(done).to_have_count(0)
        assert app.rows(releases, target) == [] and app.rows(release_jobs) == []
        app.start()
        assert typist.request.get(path + "/review").json()["status"] != "fertiggestellt"

        app.arm("release.committed")
        confirm.click()
        app.crashed("release.committed")
        expect(done).to_have_count(0)
        stored = app.rows(releases, target)
        assert [row[1] for row in stored] == [committed[-1][0]] and app.rows(release_jobs) == []
        app.start()
        confirm.click()
        expect(done).to_be_visible()
        assert app.rows(releases, target) == stored
        _until(lambda: app.rows(release_jobs) == [("completed",)], "exactly one follow-up job")
        assert typist.request.get(path + "/review").json()["status"] == "fertiggestellt"
        assert not author.js_errors and not typist.js_errors, (author.js_errors, typist.js_errors)


def _settle_save(page) -> None:
    """After the restart the editor delivers its pending save, by itself or through its retry button."""
    state = page.get_by_test_id("save-state")
    retry = page.get_by_role("button", name="Erneut versuchen", exact=True)

    def saved() -> bool:
        if state.get_attribute("data-state") == "saved":
            return True
        if retry.is_visible() and retry.is_enabled():
            retry.click()
        elif page.get_by_test_id("save").is_enabled():
            page.get_by_test_id("save").click()
        return False

    _until(saved, "the pending save", 40)




# --- X-006 -------------------------------------------------------------------------------------

def test_x_006_agent_and_recorder_crashes_never_report_a_false_stored(browser, tmp_path):
    """X-006: crash before and after object write, database commit, job claim and answer, without a false STORED."""
    with stub_asr("Synthetisch erkannter Import.") as (asr_url, calls), \
            installation(tmp_path, ACC_WORKERS="1", TRANSCRIPTION_BASE_URL=asr_url) as app, \
            microphone(browser) as recorder, session(recorder, app, "author") as author, \
            browser.new_context(extra_http_headers={
                "X-Clinic-Proxy-Secret": PROXY_SECRET,
                "X-Clinic-Client-Cert-Sha256": AGENT_FINGERPRINT}) as machine:
        agent = machine.request
        api = app.base + API + "/agent"
        seeded = _dictations(app)

        def listed() -> set[str]:
            return {item["dictation_id"] for item in author.request.get(app.base + API + "/recordings").json()["items"]}

        def prepare(number: int):
            source = app.seed["agent"][number]
            data = Path(source["path"]).read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            begun = agent.post(api + "/ingests", headers={"Idempotency-Key": f"x006-begin-{number}"}, data={
                "intent_id": source["intent_id"], "declared_size": len(data), "declared_sha256": digest})
            assert begun.status == 201, begun.text()
            url = f"{api}/ingests/{begun.json()['ingest_id']}"
            put = agent.put(url + "/chunks/0", data=data, headers={
                "Content-Type": "application/octet-stream", "X-Chunk-SHA256": digest, "X-Chunk-Offset": "0"})
            assert put.status == 200, put.text()
            body = {"chunks": [{"sequence": 0, "bytes": len(data), "sha256": digest}], "total_bytes": len(data),
                    "sha256": digest, "source_finished_reading": True}

            def finalize():
                return agent.post(url + "/finalize", data=body, headers={"Idempotency-Key": f"x006-final-{number}"})

            def receipt() -> dict:
                answer = agent.get(url)
                assert answer.status == 200, answer.text()
                return answer.json()

            return digest, finalize, receipt

        def lose(finalize, point: str) -> None:
            app.arm(point)
            try:
                answer = finalize()
            except Error:
                pass  # the connection died with the process
            else:
                raise AssertionError(f"answered although the process should have died: {answer.status} {answer.text()}")
            app.crashed(point)

        digest, finalize, receipt = prepare(0)
        files = set(app.originals())
        # Object written, no database row: not STORED, nothing released into any list.
        lose(finalize, "object.written")
        stored_file, = set(app.originals()) - files
        assert app.originals()[stored_file] == digest and _dictations(app) == seeded
        app.start()
        assert receipt()["state"] == "UNKNOWN" and not receipt().get("original_id")
        assert listed() == set(seeded)
        # The retry dies after the bytes were reconciled but before the receipt: one transaction, nothing half done.
        lose(finalize, "agent.original_committed")
        assert _dictations(app) == seeded
        app.start()
        assert receipt()["state"] == "UNKNOWN" and listed() == set(seeded)
        # Receipt committed, answer lost: the receipt is STORED and a repeat returns it unchanged.
        lose(finalize, "agent.ack")
        did, = set(_dictations(app)) - set(seeded)
        app.expire_job_leases()
        app.start()
        first = receipt()
        assert (first["state"], first["dictation_id"]) == ("STORED", did)
        again = finalize()
        assert again.status == 200 and again.json()["original_id"] == first["original_id"], again.text()
        assert _dictations(app) == seeded + [did]
        assert set(app.originals()) == files | {stored_file} and _original(app, did)[:2] == (digest, digest)
        _until(lambda: ("transcribe", "completed") in _jobs(app, did), "the imported job", 60)
        assert [kind for kind, _ in _jobs(app, did)].count("transcribe") == 1

        # Second import: the database commit of original and job is done, the channel receipt is not.
        app.env["ACC_WORKERS"] = "0"  # keep the new job waiting so the claim can be hit on purpose
        app.restart()
        digest_two, finalize_two, receipt_two = prepare(1)
        before = set(_dictations(app))
        answered = len(calls)
        lose(finalize_two, "agent.original_committed")
        second, = set(_dictations(app)) - before
        app.start()
        assert receipt_two()["state"] == "UNKNOWN" and not receipt_two().get("original_id")
        healed = finalize_two()
        assert healed.status == 200, healed.text()
        assert (receipt_two()["state"], receipt_two()["dictation_id"]) == ("STORED", second)
        assert set(_dictations(app)) - before == {second}
        assert _jobs(app, second) == [("transcribe", "queued")]

        # Job claim: the worker dies right after claiming that job.
        app.stop()
        app.env["ACC_WORKERS"] = "1"
        app.arm("job.claimed")
        app.start(dies_at_boot=True)
        app.crashed("job.claimed")
        assert _jobs(app, second) == [("transcribe", "processing")] and len(calls) == answered
        app.expire_job_leases()
        app.start()
        _until(lambda: ("transcribe", "completed") in _jobs(app, second), "the claimed job", 60)
        assert [kind for kind, _ in _jobs(app, second)].count("transcribe") == 1
        assert len(calls) == answered + 1
        assert [row[2] for row in _revisions(app, second)] == ["ASR"]
        assert _original(app, second)[:2] == (digest_two, digest_two)

        # Browser recorder: object written but nothing committed, then committed but the answer lost.
        before = set(_dictations(app))
        files = set(app.originals())
        _record(author, app)
        view = author.get_by_test_id("clinic-recording-view")
        app.arm("object.written")
        view.get_by_test_id("rec-stop").click()
        app.crashed("object.written")
        expect(view.get_by_test_id("status")).to_contain_text("Speichern nicht bestätigt.")
        expect(view.get_by_test_id("created")).to_have_count(0)
        assert set(_dictations(app)) == before
        app.start()
        app.arm("take.committed")
        view.get_by_test_id("rec-send").click()
        app.crashed("take.committed")
        expect(view.get_by_test_id("status")).to_contain_text("Speichern nicht bestätigt.")
        expect(view.get_by_test_id("created")).to_have_count(0)
        take, = set(_dictations(app)) - before
        app.expire_job_leases()
        app.start()
        view.get_by_test_id("rec-send").click()
        expect(view.get_by_test_id("created")).to_be_visible(timeout=30000)
        assert set(_dictations(app)) - before == {take}
        assert len(set(app.originals()) - files) == 1
        content, now, _ = _original(app, take)
        assert content == now
        _until(lambda: ("transcribe", "completed") in _jobs(app, take), "the recorded job", 60)
        assert [kind for kind, _ in _jobs(app, take)].count("transcribe") == 1
        assert listed() == set(_dictations(app))
        assert not author.js_errors, author.js_errors


# --- T-054 -------------------------------------------------------------------------------------

STORAGE_DUMP = """async () => {
    const records = [];
    for (const {name} of await indexedDB.databases()) {
        const db = await new Promise((done, fail) => {
            const request = indexedDB.open(name);
            request.onsuccess = () => done(request.result);
            request.onerror = () => fail(request.error);
        });
        for (const store of db.objectStoreNames) {
            const values = await new Promise((done, fail) => {
                const request = db.transaction(store).objectStore(store).getAll();
                request.onsuccess = () => done(request.result);
                request.onerror = () => fail(request.error);
            });
            for (const value of values) records.push(name + "/" + store);
        }
        db.close();
    }
    const cached = [];
    for (const key of await caches.keys()) {
        for (const request of await (await caches.open(key)).keys()) cached.push(new URL(request.url).pathname);
    }
    return {records, cached, local: JSON.stringify({...localStorage}), session: JSON.stringify({...sessionStorage})};
}"""


def test_t_054_queue_abort_keeps_the_original_and_byod_cannot_be_switched_to_offline_storage(browser, tmp_path):
    """T-054: persisted audio and receipt survive a queue abort; client manipulation unlocks no offline storage."""
    take = _wav(tmp_path / "original.wav", step=0.23)
    digest = hashlib.sha256(take.read_bytes()).hexdigest()
    marker = "SYNTHETIK-OFFLINE-T054"
    forged = {"X-Clinic-Channel": "managed_web_offline", "X-Clinic-Client-Cert-Sha256": BROWSER_ID,
              "X-Clinic-Offline-Proxy-Secret": "guessed-secret-guessed-secret-guessed"}

    with installation(tmp_path, ACC_WORKERS="1", ACC_OFFLINE_GRANT="1") as app, \
            microphone(browser) as recorder, session(recorder, app, "author") as author:
        # Queue abort: the worker process dies on the claimed job, later recognition fails for good.
        app.arm("job.claimed")
        did = _upload(author, app, take)["dictation_id"]
        app.crashed("job.claimed")
        content, now, stored_receipt = _original(app, did)
        assert content == now == digest and json.loads(stored_receipt)["sha256"] == digest
        app.expire_job_leases()
        app.start()
        _until(lambda: ("transcribe", "failed") in _jobs(app, did), "the final queue failure", 60)
        assert _original(app, did) == (digest, digest, stored_receipt)
        audio = author.request.get(f"{app.base}{API}/dictations/{did}/audio/derived")
        assert audio.status == 200
        with wave.open(io.BytesIO(audio.body())) as played, wave.open(str(take)) as source:
            assert played.readframes(played.getnframes()) == source.readframes(source.getnframes())
        for statement in ("UPDATE clinic_original_version SET content_hash = 'x' WHERE dictation_id = ?",
                          "DELETE FROM clinic_original_version WHERE dictation_id = ?"):
            with pytest.raises(sqlite3.DatabaseError):
                app.rows(statement, did)
        assert _original(app, did) == (digest, digest, stored_receipt)

        # Positive control: a real approval exists, but only the trusted ingress can prove the browser.
        capability = app.base + API + "/offline-web/capability"
        ingress = {"X-Clinic-Client-Cert-Sha256": BROWSER_ID, "X-Clinic-Offline-Proxy-Secret": OFFLINE_SECRET}
        approved = author.request.get(capability, headers=ingress)
        assert approved.json()["available"] is True, approved.text()

        # Client side manipulation: storage flags, headers, query and a self declared profile.
        author.evaluate("""() => {
            for (const store of [localStorage, sessionStorage]) {
                store.setItem('clinic.profile', 'managed_web_offline');
                store.setItem('managed_offline_enabled', 'true');
            }
        }""")
        author.context.set_extra_http_headers(forged)
        author.goto("about:blank")
        author.goto(app.base + "/#/aufnahmen")
        answer = author.evaluate("""async ([url, headers]) =>
            (await fetch(url + '?profile=managed_web_offline', {headers})).json()""", [capability, forged])
        assert answer["available"] is False, answer
        author.locator("[data-user-menu-toggle]").first.click()
        author.get_by_test_id("nav-clinic-offline").click()
        offline = author.locator(".clinic-offline")
        expect(offline.get_by_test_id("notice")).to_contain_text("Für dieses Gerät sind lokale Entwürfe gesperrt.")
        expect(offline.get_by_test_id("drafts-unavailable")).to_be_visible()
        expect(offline.get_by_test_id("unlock")).to_have_count(0)

        # Offline recording and offline typing in this browser leave nothing behind.
        dictations = _dictations(app)
        _record(author, app)
        view = author.get_by_test_id("clinic-recording-view")
        author.context.set_offline(True)
        view.get_by_test_id("rec-stop").click()
        expect(view.get_by_test_id("status")).to_contain_text("Die Aufnahme wird nicht lokal gespeichert")
        _assert_nothing_persisted(author, marker)
        author.context.set_offline(False)
        author.once("dialog", lambda dialog: dialog.accept())
        author.reload()
        _open_dictation(author, app, did)
        _acquire(author)
        author.context.set_offline(True)
        author.get_by_test_id("text").fill(marker)
        author.keyboard.press("Control+s")
        expect(author.get_by_test_id("save-state")).not_to_have_attribute("data-state", "saved")
        _assert_nothing_persisted(author, marker)
        assert _dictations(app) == dictations and not _revisions(app, did)
        author.context.set_offline(False)
        assert _original(app, did) == (digest, digest, stored_receipt)


def _assert_nothing_persisted(page, marker: str) -> None:
    kept = page.evaluate(STORAGE_DUMP)
    assert kept["records"] == [], kept["records"]
    assert all(path.startswith("/static/") or path in ("/offline", "/manifest.json") for path in kept["cached"]), kept
    for area in (kept["local"], kept["session"]):
        assert marker not in area and "RIFF" not in area and "UklGR" not in area and len(area) < 20000, area[:2000]


# --- T-036 / X-006: upload committed, job not yet queued ---------------------------------------

def test_t_036_x_006_upload_crash_between_commit_and_job_still_gets_recognised(browser, tmp_path):
    """T-036 and X-006: a crash after the upload commit and before the job must not lose the order.

    Known product finding, this test is red: ``register_upload`` commits the dictation
    (src/clinic/web_ingest.py:331-332) before ``enqueue_ingestion_jobs`` runs
    (src/services/recording_ingestion.py:1372-1390). The retry reuses the dictation but queues
    the jobs on a new upload recording the dictation does not link to, so its text never arrives.
    """
    take = _wav(tmp_path / "auftrag.wav", step=0.31)
    with stub_asr("Synthetisch erkannter Auftrag.") as (asr_url, _calls), \
            installation(tmp_path, ACC_WORKERS="1", TRANSCRIPTION_BASE_URL=asr_url) as app, \
            session(browser, app, "author") as author:
        seeded = set(_dictations(app))
        _choose_file(author, app, take)
        app.arm("upload.row_committed")
        author.get_by_test_id("file-upload").click()
        app.crashed("upload.row_committed")
        expect(author.get_by_test_id("created-id")).to_have_count(0)
        did, = set(_dictations(app)) - seeded
        app.start()
        with author.expect_response(lambda r: r.url == app.base + "/upload") as retried:
            author.get_by_role("button", name="Erneut hochladen", exact=True).click()
        assert retried.value.status == 202, retried.value.text()
        assert retried.value.json()["dictation_id"] == did
        assert set(_dictations(app)) - seeded == {did}
        _until(lambda: not app.rows("SELECT 1 FROM processing_job WHERE status IN ('queued', 'processing')"),
               "an idle queue", 60)
        jobs = app.rows("SELECT recording_id, job_type, status FROM processing_job")
        assert [row[2] for row in _revisions(app, did)] == ["ASR"], (
            f"the order is lost: dictation links to {_original(app, did)[2]}, jobs ran on {jobs}")
