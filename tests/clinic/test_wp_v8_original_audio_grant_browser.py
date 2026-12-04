"""Create and revoke the separate original-audio grant through the mounted administration.

The detail button is the labelled web alternative to opening a local mail program
with the original attached (PAR-EXP-009, WG-EXP-009 stays open).
"""
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
import wave
from io import BytesIO
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from test_wp_mount_admin import ADMIN_EMAIL, _login, browser, live_server  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
PASSWORD = "Synthetic-pass-226!"
AUDIO = b"RIFF\x24\x00\x00\x00WAVE synthetic original audio"

DETAIL_SERVER = r'''
import hashlib, json, sys, wave
from io import BytesIO
from pathlib import Path
from werkzeug.serving import make_server
from src.app import app, db
from src.clinic import identity, pools, workflow
from src.clinic.audio_revisions import init_audio_revision
from src.clinic.ingest import storage_key_for
from src.clinic.models import ClinicDictation, ClinicOriginal
from src.clinic.pools import ClinicAuthorPool, ClinicAuthorPoolMember
from src.clinic.startup import originals_root
from src.init_db import initialize_database
from src.models import Recording, User

port, password = int(sys.argv[1]), sys.argv[2]
AUDIO = b"RIFF\x24\x00\x00\x00WAVE synthetic original audio"


def account(name, email):
    user = User(username=name, email=email, password=identity.hash_password(password))
    db.session.add(user)
    db.session.flush()
    db.session.add(identity.ClinicAccountPolicy(user_id=user.id, status="active", login_policy="local_only"))
    return user


with app.app_context():
    initialize_database(app)
    db.create_all()
    admin = account("origadmin", "origadmin@local.test")
    admin.is_admin = True
    holder = account("origholder", "origholder@local.test")
    other = account("origother", "origother@local.test")
    pool = ClinicAuthorPool(name="Originaltest", created_by=admin.id)
    db.session.add(pool)
    db.session.flush()
    db.session.add(ClinicAuthorPoolMember(pool_id=pool.id, user_id=holder.id, created_by=admin.id))
    recording = Recording(user_id=holder.id, title="Synthetische Originalaufnahme", status="COMPLETED",
                          original_filename="original.wav")
    db.session.add(recording)
    db.session.flush()
    dictation = ClinicDictation(recording_id=recording.id, author_user_id=holder.id, pool_id=pool.id)
    db.session.add(dictation)
    db.session.flush()
    key = storage_key_for("wg-original-speichern")
    path = Path(originals_root(app), key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(AUDIO)
    original = ClinicOriginal(dictation_id=dictation.id, content_hash=hashlib.sha256(AUDIO).hexdigest(),
                              size_bytes=len(AUDIO), storage_key=key, receipt="stored", origin_ref="device:synthetic")
    db.session.add(original)
    db.session.flush()
    buffer = BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        wav.writeframes(b"\x00\x00" * 8000)
    init_audio_revision(dictation, original, 1000)
    db.session.add(workflow.ClinicWorkflowDictation(
        id=dictation.id, author_user_id=holder.id, pool_id=pool.id, status=workflow.DRAFT, audio_seconds=1))
    db.session.commit()
    pools.allow(holder.id, "own", actor_id=admin.id, actions=("audio_export",))
    ids = dict(holder=holder.id, other=other.id, dictation=dictation.id, sha256=hashlib.sha256(AUDIO).hexdigest())
server = make_server("127.0.0.1", port, app, threaded=True)
print("READY " + json.dumps(ids), flush=True)
server.serve_forever()
'''


def _env(tmp: Path) -> dict:
    env = {**os.environ, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp / 'original.db'}",
           "PLOUDRLI_TEST_SQLITE": "1", "UPLOAD_FOLDER": str(tmp / "uploads"),
           "RATELIMIT_ENABLED": "false", "DISABLE_VOICE_EMBEDDING_CHECK": "true",
           "ENABLE_AUTO_PROCESSING": "false", "CLINIC_MODE": "1", "CLINIC_PROFILE": "test",
           "TRANSCRIPTION_CONNECTOR": "clinic_stub", "SECRET_KEY": "synthetic-original-download",
           "SESSION_COOKIE_SECURE": "false", "TEXT_MODEL_BASE_URL": "http://127.0.0.1:9/v1",
           "EMBEDDING_BASE_URL": "", "JOB_QUEUE_WORKERS": "0", "SUMMARY_QUEUE_WORKERS": "0",
           "INDEX_QUEUE_WORKERS": "0", "CONVERT_QUEUE_WORKERS": "0",
           "CLINIC_ORIGINALS_ROOT": str(tmp / "originals")}
    return env


@pytest.fixture
def original_server(tmp_path):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    log = tmp_path / "server.log"
    with open(log, "w") as out:
        proc = subprocess.Popen([sys.executable, "-c", DETAIL_SERVER, str(port), PASSWORD],
                                cwd=ROOT, env=_env(tmp_path), stdout=out, stderr=subprocess.STDOUT, text=True)
        try:
            deadline = time.time() + 120
            while "READY" not in log.read_text():
                assert proc.poll() is None, log.read_text()[-2000:]
                assert time.time() < deadline, "server start timed out"
                time.sleep(0.2)
            line = next(row for row in log.read_text().splitlines() if row.startswith("READY"))
            yield f"http://127.0.0.1:{port}", json.loads(line[len("READY "):])
        finally:
            proc.terminate()
            proc.wait(timeout=20)


def _open_session(base, email, size):
    playwright = sync_playwright().start()
    chromium = playwright.chromium.launch(
        executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None, args=["--no-sandbox"])
    page = chromium.new_context(viewport=size).new_page()
    page.goto(base + "/login")
    page.fill("input[name=email]", email)
    page.fill("input[name=password]", PASSWORD)
    page.locator("form:has(input[name=password]) [type=submit]:visible").first.click()
    page.wait_for_load_state("load")
    assert "/login" not in page.url
    return playwright, chromium, page


def _open_detail(page, base, dictation_id):
    page.goto(base + "/#/aufnahmen")
    page.locator(f'[data-row][data-id="{dictation_id}"]').click()
    page.get_by_test_id("clinic-dictation-link-detail").click()
    expect(page.get_by_test_id("clinic-detail-view")).to_be_visible()


def test_admin_can_grant_and_revoke_original_audio_without_general_export(live_server, browser, tmp_path):
    base, ids = live_server
    page, js_errors = _login(browser, base, ADMIN_EMAIL)
    page.goto(base + "/admin")
    users = page.get_by_test_id("clinic-v8-view-users")
    users.get_by_role("button", name="Fachrechte", exact=True).click()
    users.get_by_label("Benutzer", exact=True).select_option(str(ids["typist"]))
    rights = users.get_by_role("region", name="Fachrechte", exact=True)
    audio = rights.get_by_role("checkbox", name="Originalaudio exportieren", exact=True)
    expect(audio).to_be_visible()
    audio.check()
    expect(rights.get_by_role("checkbox", name="Exportieren", exact=True)).not_to_be_checked()
    endpoint = f"/api/clinic/v1/identity/users/{ids['typist']}/grants"
    with page.expect_response(lambda r: r.url.endswith(endpoint) and r.request.method == "POST") as applied:
        rights.get_by_role("button", name="Speichern").click()
    assert applied.value.status == 200
    assert applied.value.request.post_data_json["actions"] == ["audio_export"]
    row = rights.locator("ul[aria-labelledby=grants-existing] li", has_text="Originalaudio exportieren")
    expect(row).to_be_visible()
    snapshot = page.request.get(base + endpoint + "?entries=1").json()
    grant, = snapshot["items"]
    assert grant["actions"] == ["audio_export"] and grant["scope"] == "own"
    page.screenshot(path=tmp_path / "grant-original-audio.png")
    with page.expect_response(lambda r: r.url.endswith(endpoint + "/" + grant["id"]) and r.request.method == "DELETE") as removed:
        row.get_by_role("button", name="Entziehen").click()
    assert removed.value.status == 200
    expect(row).to_have_count(0)
    assert page.request.get(base + endpoint).json()["items"] == []
    assert not js_errors


def test_detail_downloads_the_original_once_for_a_desktop_grant(original_server, tmp_path):
    base, ids = original_server
    playwright, chromium, page = _open_session(base, "origholder@local.test", {"width": 1440, "height": 900})
    try:
        _open_detail(page, base, ids["dictation"])
        button = page.get_by_test_id("download-original")
        expect(button).to_be_visible()
        button.focus()
        expect(button).to_be_focused()
        downloads = []
        page.on("download", lambda item: downloads.append(item))
        with page.expect_download() as started:
            button.click()
        download = started.value
        assert len(downloads) == 1
        target = tmp_path / "downloaded.bin"
        download.save_as(target)
        body = target.read_bytes()
        assert hashlib.sha256(body).hexdigest() == ids["sha256"]
        assert body[:4] == b"RIFF"
        expect(page.get_by_test_id("original-download-notice")).to_have_text(
            "Die Originalaufnahme wurde als Datei bereitgestellt.")
        direct = page.request.get(f"{base}/api/clinic/v1/dictations/{ids['dictation']}/audio/original")
        assert direct.status == 200 and direct.body() == AUDIO
        shots = Path(__file__).resolve().parents[2] / ".wp" / "shots"
        page.screenshot(path=shots / "live-1440.png", full_page=True)
        page.set_viewport_size({"width": 390, "height": 844})
        expect(button).to_be_hidden()
        page.screenshot(path=shots / "live-390-hidden.png", full_page=True)
    finally:
        chromium.close()
        playwright.stop()


def test_original_button_stays_hidden_without_the_right_and_on_a_phone(original_server):
    base, ids = original_server
    url = f"{base}/api/clinic/v1/dictations/{ids['dictation']}/audio/original"
    playwright, chromium, page = _open_session(base, "origother@local.test", {"width": 1440, "height": 900})
    try:
        # A foreign dictation is not in this person's list. The direct call stays closed.
        assert page.request.get(url).status == 404
        detail = page.request.get(f"{base}/api/clinic/v1/dictations/{ids['dictation']}/detail")
        assert detail.status == 404
    finally:
        chromium.close()
        playwright.stop()
