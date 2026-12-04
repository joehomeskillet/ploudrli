"""Local-first acceptance with real Flask, Chromium, SQLite and a synthetic dictation."""

import os
import select
import subprocess
import sys
import wave
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from json import dumps
from pathlib import Path
from struct import pack
from threading import Thread
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import expect, sync_playwright

from v8_browser_support import ROOT


API = "/api/clinic/v1"
ROWS = API + "/worklist/rows"
AUTHOR = "acc-author"
NEW_AUTHOR = "acc-pending"
ADMIN = "acc-admin"
TYPIST = "acc-typist"
LEAD = "acc-lead"
PASSWORD = "Synthetic local acceptance phrase 01!"
CASE = "SYN-0101"
ASR_TEXT = "Synthetischer Entwurf für die lokale Abnahme."
FINAL_TEXT = "Synthetischer, lokal korrigierter Prüftext."

SERVER = r'''
import json, os, socket, sys
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path

ready_fd, directory, fixture = sys.argv[1:]
tmp = Path(directory)
admin_name, author_name, new_name, typist_name, lead_name, password, asr_text = json.loads(fixture)

def guard(event, args):
    # Werkzeug resolves the numeric listening address. Flask needs no outbound socket.
    if event in {"socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr"}:
        blocked = args[0] not in {None, "127.0.0.1", "::1"}
    else:
        blocked = event in {"socket.connect", "socket.sendto", "socket.sendmsg", "socket.getnameinfo"}
    if blocked:
        with (tmp / "blocked-sockets.log").open("a", encoding="utf-8") as log:
            print(event, args[0] if event.startswith("socket.get") else args[1], file=log)
        raise PermissionError("Outbound socket blocked by local acceptance test")

sys.addaudithook(guard)
with socket.socket() as probe:
    try:
        probe.connect(("127.0.0.1", 9))
    except PermissionError:
        assert (tmp / "blocked-sockets.log").read_text().startswith("socket.connect ")
        (tmp / "blocked-sockets.log").unlink()
    else:
        raise AssertionError("Socket guard failed its loopback probe")

from flask import request
from werkzeug.serving import make_server
from scripts.clinic_bootstrap_admin import run
from src.app import app, db
from src.clinic import identity, pools
from src.clinic.models import ClinicDictation, ClinicOriginal
from src.clinic.revisions import add_asr_revision
from src.models import Group, GroupMembership, ProcessingJob, Recording, User

assert run(["--username", admin_name, "--email", admin_name + "@example.invalid", "--password-stdin"],
           stdin=StringIO(password + "\n")) == 0

with app.app_context():
    admin = User.query.filter_by(username=admin_name).one()
    assert db.session.get(identity.ClinicBootstrapMarker, 1).user_id == admin.id
    password_hash = identity.hash_password(password)

    def local_user(username, status="active"):
        user = User(username=username, email=username + "@example.invalid",
                    password=password_hash if status == "active" else None)
        db.session.add(user)
        db.session.flush()
        db.session.add(identity.ClinicAccountPolicy(user_id=user.id, status=status, login_policy="local_only"))
        return user

    author = local_user(author_name)
    pending = local_user(new_name, "pending_activation")
    typist = local_user(typist_name)
    lead = local_user(lead_name)
    pool = pools.ClinicAuthorPool(name="Autoren ACC", created_by=admin.id)
    group = Group(name="Schreibdienst ACC", created_by=admin.id)
    db.session.add_all([pool, group])
    db.session.flush()
    staff = pools.ClinicStaffPool(group_id=group.id, created_by=admin.id)
    db.session.add(staff)
    db.session.flush()
    db.session.add_all([
        pools.ClinicPoolRoute(author_pool_id=pool.id, staff_pool_id=staff.id, created_by=admin.id),
        GroupMembership(group_id=group.id, user_id=typist.id, role="member"),
        GroupMembership(group_id=group.id, user_id=lead.id, role="admin"),
    ])
    db.session.commit()
    for member in (author, pending):
        pools.add_author_member(pool.id, member.id, actor_id=admin.id)
        pools.allow(member.id, "own", actor_id=admin.id, actions=("edit", "export"))
    pools.allow(lead.id, "pool", actor_id=admin.id, pool_id=pool.id, actions=("view",))
    pools.allow(typist.id, "pool", actor_id=admin.id, pool_id=pool.id, actions=("play", "edit", "release"))

@app.after_request
def supply_synthetic_asr(response):
    if request.method == "POST" and request.path == "/upload" and response.status_code == 202:
        receipt = response.get_json()
        dictation = db.session.get(ClinicDictation, receipt["dictation_id"])
        original = ClinicOriginal.query.filter_by(dictation_id=dictation.id).one()
        recording = db.session.get(Recording, receipt["id"])
        job = ProcessingJob.query.filter_by(recording_id=recording.id, job_type="transcribe").one()
        add_asr_revision(dictation, original, asr_text, "model:synthetic-acc-01")
        job.status = "completed"
        job.completed_at = datetime.now(timezone.utc)
        recording.status = "COMPLETED"
        db.session.commit()
    return response

server = make_server("127.0.0.1", 0, app, threaded=True)
with os.fdopen(int(ready_fd), "w") as ready:
    ready.write(f"http://127.0.0.1:{server.server_port}\n")
server.serve_forever()
'''


class RejectProxy(BaseHTTPRequestHandler):
    def parse_request(self):
        if super().parse_request():
            self.server.attempts.append((self.command, self.path))
            self.send_error(403, "Outbound browser request blocked")
        return False

    def log_message(self, format, *args):
        pass


@pytest.fixture
def local_app(tmp_path):
    # Do not load the developer's environment, .env, provider credentials or database.
    env = dict(
        PATH=os.environ["PATH"], PYTHON_DOTENV_DISABLED="true", CLINIC_PROFILE="staging",
        PLOUDRLI_TEST_SQLITE="1",
        SQLALCHEMY_DATABASE_URI=f"sqlite:///{tmp_path / 'clinic.db'}",
        UPLOAD_FOLDER=str(tmp_path / "uploads"), CLINIC_ORIGINALS_ROOT=str(tmp_path / "originals"),
        TRANSCRIPTION_BASE_URL="http://127.0.0.1:9/v1", TRANSCRIPTION_API_KEY="test-key",
        SPEAKR_SKIP_BACKGROUND_TASKS="true", RATELIMIT_ENABLED="false",
        DISABLE_VOICE_EMBEDDING_CHECK="true", ENABLE_AUTO_PROCESSING="false",
        JOB_QUEUE_WORKERS="0", SUMMARY_QUEUE_WORKERS="0", CONVERT_QUEUE_WORKERS="0",
    )
    read_fd, write_fd = os.pipe()
    fixture = dumps((ADMIN, AUTHOR, NEW_AUTHOR, TYPIST, LEAD, PASSWORD, ASR_TEXT))
    log = tmp_path / "flask.log"
    blocked = tmp_path / "blocked-sockets.log"
    with os.fdopen(read_fd) as ready, os.fdopen(write_fd, "w") as ready_writer, log.open("w") as out:
        with subprocess.Popen(
            [sys.executable, "-c", SERVER, str(write_fd), str(tmp_path), fixture],
            pass_fds=(write_fd,), cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT,
        ) as process:
            ready_writer.close()
            try:
                readable, _, _ = select.select([ready], [], [], 25)
                base = ready.readline().strip() if readable else ""
                assert base, "Flask failed to start:\n" + log.read_text()[-5000:]
                yield base
            finally:
                process.terminate()
                process.wait(timeout=10)
                assert not blocked.exists(), blocked.read_text() if blocked.exists() else ""


@pytest.fixture
def offline_browser(local_app):
    with ThreadingHTTPServer(("127.0.0.1", 0), RejectProxy) as proxy:
        proxy.attempts = []
        thread = Thread(target=proxy.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as playwright, playwright.chromium.launch(
                executable_path=os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
                args=[
                    f"--proxy-server=http://127.0.0.1:{proxy.server_port}",
                    f"--proxy-bypass-list=<-loopback>;{urlsplit(local_app).netloc}",
                    "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
                    "--disable-quic",
                    "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
                ],
            ) as browser:
                with browser.new_page() as probe:
                    assert probe.goto("http://acc-offline-probe.invalid/").status == 403
                assert proxy.attempts == [("GET", "http://acc-offline-probe.invalid/")]
                proxy.attempts.clear()
                yield browser
        finally:
            proxy.shutdown()
            thread.join()
            assert not proxy.attempts, f"Unexpected browser egress: {proxy.attempts}"


def response_at(page, path, method="GET"):
    return page.expect_response(lambda r: urlsplit(r.url).path == path and r.request.method == method, timeout=15000)


def json_response(response, status=200):
    assert response.status == status, f"{response.request.method} {response.url}: {response.status} {response.text()}"
    return response.json()


def fill_login(page, username):
    page.get_by_label("Benutzername oder E-Mail").fill(username)
    page.locator('input[name="password"]').fill(PASSWORD)
    return page.locator('form:has(input[name="password"]) [type="submit"]')


def login(page, base, username):
    page.goto(base + "/login")
    expect(page.get_by_role("button", name="Mit Klinikkonto anmelden")).to_have_count(0)
    with response_at(page, "/login", "POST") as submitted:
        fill_login(page, username).click()
    assert submitted.value.status == 302
    expect(page.get_by_test_id("clinic-recordings-view")).to_be_visible()


def logout(page, base):
    page.locator("[data-user-menu-toggle]:visible").click()
    page.get_by_role("menuitem", name="Abmelden", exact=True).click()
    with response_at(page, "/logout", "POST") as signed_out:
        page.get_by_role("dialog", name="Benutzer wechseln").get_by_role("button", name="Abmelden", exact=True).click()
    assert signed_out.value.status == 302
    expect(page.get_by_label("Benutzername oder E-Mail")).to_be_visible()
    page.goto(base + "/#/aufnahmen")
    expect(page.get_by_label("Benutzername oder E-Mail")).to_be_visible()


def account_row(page, base, username):
    page.goto(base + "/admin")
    page.get_by_role("navigation", name="Verwaltung", exact=True).get_by_role(
        "button", name="Benutzer", exact=True).click()
    return page.get_by_test_id("clinic-users-view").get_by_role("row").filter(
        has=page.get_by_role("rowheader", name=username, exact=True),
    )


def submit_dictation(page, base, tmp_path):
    wav = tmp_path / "synthetic-acc.wav"
    with wave.open(str(wav), "wb") as tone:
        tone.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        tone.writeframes((pack("<h", 2000) * 40 + pack("<h", -2000) * 40) * 600)
    page.goto(base + "/#/neu")
    page.get_by_test_id("mode-file").click()
    page.get_by_test_id("file-type-bericht").click()
    page.locator("#crv-file").set_input_files(wav)
    with response_at(page, "/upload", "POST") as uploaded:
        page.get_by_test_id("file-upload").click()
    did = json_response(uploaded.value, 202)["dictation_id"]
    expect(page.get_by_test_id("created-id")).to_have_text(did)
    path = f"{API}/dictations/{did}"
    page.get_by_test_id("nav-recordings").click()
    row = page.get_by_test_id("open-link").and_(page.locator(f'[data-id="{did}"]'))
    row.click()
    expect(page.get_by_test_id("text")).to_have_value(ASR_TEXT)
    page.get_by_test_id("clinic-dictation-link-detail").click()

    page.get_by_role("region", name="Bearbeitungsstatus").get_by_role(
        "button", name="Übernehmen und bearbeiten", exact=True).click()
    context = page.get_by_test_id("context-bind")
    context.get_by_label("Synthetische Fallnummer").fill(CASE)
    with response_at(page, path + "/context", "POST") as bound:
        context.get_by_role("button", name="Fallnummer verknüpfen").click()
    assert json_response(bound.value, 201)["case_display"] == CASE
    expect(page.get_by_test_id("case-id")).to_have_text(CASE)

    with response_at(page, path + "/leases/release", "POST") as relinquished:
        page.get_by_test_id("clinic-dictation-back").click()
    assert relinquished.value.status == 200
    row.click()
    with response_at(page, path + "/send", "POST") as sent:
        page.get_by_role("region", name="Versand ans Sekretariat").get_by_test_id("confirm-send").click()
    receipt = json_response(sent.value)
    assert (receipt["dictation_id"], receipt["status"]) == (did, "zu_korrigieren")
    expect(page.get_by_test_id("saved-routing")).to_have_text("Beim Sekretariat eingegangen")
    page.get_by_test_id("report-sent").get_by_role("button", name="Zur Übersicht", exact=True).click()
    expect(row).to_contain_text("Zu korrigieren", ignore_case=True)
    return did


def pool_row(page, did):
    page.get_by_test_id("nav-clinic-worklist").click()
    worklist = page.get_by_test_id("clinic-worklist-view")
    worklist.get_by_test_id("worklist-table-toggle").click()
    row = worklist.locator(f'[data-row][data-id="{did}"]')
    expect(row).to_be_visible()
    return row


def assign_dictation(lead, did):
    path = f"{API}/dictations/{did}"
    row = pool_row(lead, did)
    with response_at(lead, path + "/assignment/candidates") as candidates, \
            response_at(lead, path + "/leases") as rights:
        row.get_by_test_id("preview-row").click()
    permissions = json_response(rights.value)
    assert permissions["may_acquire"] is False and permissions["may_listen"] is False
    typist_id = next(user["id"] for user in json_response(candidates.value) if user["display_name"] == TYPIST)
    lead.get_by_role("button", name="Zuweisen", exact=True).click()
    dialog = lead.get_by_role("dialog", name="Diktat zuweisen")
    dialog.get_by_label("Schreibkraft", exact=True).select_option(str(typist_id))
    with response_at(lead, path + "/assignment", "POST") as assigned:
        dialog.get_by_role("button", name="Zuweisen", exact=True).click()
    receipt = json_response(assigned.value)
    assert (receipt["dictation_id"], receipt["assignee_user_id"]) == (did, typist_id)
    return typist_id


def open_pool_task(typist, base, did, typist_id):
    path = f"{API}/dictations/{did}"
    row = pool_row(typist, did)
    rows = json_response(typist.request.get(base + ROWS, max_redirects=0))["items"]
    assigned = next(item for item in rows if item["dictation_id"] == did)
    assert (assigned["case_display"], assigned["assignee_user_id"]) == (CASE, typist_id)
    row.get_by_test_id("preview-row").click()
    with response_at(typist, path + "/correction") as opened:
        typist.get_by_test_id("open-dictation").click()
    assert json_response(opened.value)["dictation_id"] == did
    expect(typist.get_by_test_id("text")).to_have_value(ASR_TEXT)


def test_t_009_activate_log_in_send_sign_out_and_disable(local_app, offline_browser, tmp_path):
    base = local_app
    with offline_browser.new_page() as admin, offline_browser.new_page() as author:
        login(admin, base, ADMIN)
        row = account_row(admin, base, NEW_AUTHOR)
        expect(row.get_by_role("cell", name="Aktivierung ausstehend", exact=True)).to_be_visible()
        row.get_by_role("button", name=f"Neues Passwort: {NEW_AUTHOR}").click()
        admin.get_by_role("dialog", name="Neues Passwort").get_by_role(
            "button", name="Einmalcode ausstellen", exact=True).click()
        code = admin.locator(".cadm-code output").inner_text(timeout=5000)
        assert code.strip()

        author.goto(base + "/login")
        author.get_by_role("button", name="Konto aktivieren", exact=True).click()
        author.get_by_label("Einmalcode").fill(code)
        author.get_by_label("Neues Passwort").fill(PASSWORD)
        author.get_by_label("Passwort wiederholen").fill(PASSWORD)
        with response_at(author, "/login", "POST") as activated:
            author.get_by_role("button", name="Konto aktivieren", exact=True).click()
        assert activated.value.status == 303
        expect(author.get_by_role("status").filter(has_text="Ihr Konto ist aktiviert.")).to_be_visible()
        anonymous = author.request.get(base + "/", max_redirects=0)
        assert anonymous.status == 302 and urlsplit(anonymous.headers["location"]).path == "/login"

        login(author, base, NEW_AUTHOR)
        submit_dictation(author, base, tmp_path)
        logout(author, base)
        row = account_row(admin, base, NEW_AUTHOR)
        expect(row.get_by_role("cell", name="Aktiv", exact=True)).to_be_visible()
        row.get_by_role("button", name=f"Deaktivieren: {NEW_AUTHOR}").click()
        admin.get_by_role("alertdialog", name="Konto deaktivieren").get_by_role(
            "button", name="Deaktivieren", exact=True).click()
        expect(row.get_by_role("cell", name="Deaktiviert", exact=True)).to_be_visible()
        with response_at(author, "/login", "POST") as denied:
            fill_login(author, NEW_AUTHOR).click()
        assert denied.value.status == 200
        expect(author.get_by_role("alert")).to_contain_text("Anmeldung fehlgeschlagen.")
        assert urlsplit(author.url).path == "/login"


def test_t_071_local_pool_release_and_txt_export(local_app, offline_browser, tmp_path):
    base = local_app
    with offline_browser.new_page() as author, offline_browser.new_page() as lead, offline_browser.new_page() as typist:
        login(author, base, AUTHOR)
        did = submit_dictation(author, base, tmp_path)
        path = f"{API}/dictations/{did}"

        login(lead, base, LEAD)
        typist_id = assign_dictation(lead, did)
        login(typist, base, TYPIST)
        open_pool_task(typist, base, did, typist_id)

        with response_at(typist, path + "/correction/save", "POST") as saved:
            typist.get_by_test_id("text").fill(FINAL_TEXT)
            typist.get_by_test_id("save").click()
        revision = json_response(saved.value)["text_revision_id"]
        expect(typist.get_by_test_id("save-state")).to_have_attribute("data-state", "saved")
        with response_at(typist, path + "/review") as loaded:
            typist.get_by_test_id("clinic-dictation-link-review").click()
        snapshot = json_response(loaded.value)
        assert snapshot["dictation_id"] == did and "release" in snapshot["allowed_actions"]
        author_review = author.request.get(base + path + "/review", max_redirects=0)
        assert "release" not in json_response(author_review)["allowed_actions"]
        review = typist.get_by_test_id("clinic-review-view")
        expect(review.get_by_role("group", name="Prüftext")).to_have_text(FINAL_TEXT)
        review.get_by_test_id("begin-review").click()
        review.get_by_role("button", name="Fertigstellen", exact=True).click()
        finish = review.get_by_role("dialog", name="Fertigstellen")
        boxes = finish.get_by_role("checkbox")
        expect(boxes).to_have_count(2)
        for box in boxes.all():
            box.check()
        with response_at(typist, path + "/releases", "POST") as released:
            finish.get_by_role("button", name="Ohne Ausgabe fertigstellen", exact=True).click()
        release = json_response(released.value, 201)
        binding = snapshot["binding"]
        assert release["dictation_id"] == did and release["transcript_revision_id"] == revision
        assert release["original_version_id"] == binding["audio_revision_id"]
        assert release["context_revision_id"] == binding["context_revision_id"]
        assert release["payload_sha256"] == sha256(FINAL_TEXT.encode()).hexdigest()
        expect(finish.get_by_role("status").filter(has_text="Das Diktat ist fertiggestellt.")).to_be_visible()

        author.evaluate("window.showSaveFilePicker = undefined")
        author.get_by_test_id("open-link").and_(author.locator(f'[data-id="{did}"]')).click()
        author.get_by_test_id("clinic-dictation-link-output").click()
        txt = author.get_by_test_id("output-view").locator('[data-target="txt"]')
        with response_at(author, path + "/exports", "POST") as exported:
            txt.get_by_role("button", name="Ausgabe starten").click()
        output = json_response(exported.value, 201)
        assert (output["dictation_id"], output["format"], output["status"]) == (did, "txt", "ready")
        assert (output["release_id"], output["revision_id"]) == (release["release_id"], revision)
        with author.expect_download() as downloaded:
            txt.get_by_role("link", name="Herunterladen").click()
        file = downloaded.value
        download_url = base + path + f'/exports/{output["id"]}/download'
        assert file.url == download_url
        assert file.suggested_filename == output["filename"]
        content = Path(file.path()).read_bytes()
        header, body = content.decode("utf-8").split("\n\n", 1)
        assert f"Freigabe-ID: {release['release_id']}" in header and body == FINAL_TEXT
        assert sha256(content).hexdigest() == output["sha256"]
        assert typist.request.get(download_url, max_redirects=0).status == 404


def test_wb_006_bootstrap_local_pool_task_and_sign_out(local_app, offline_browser, tmp_path):
    """WB-006: the first CLI administrator and the pool roles work without an IdP."""
    base = local_app
    with offline_browser.new_page() as admin, offline_browser.new_page() as author, \
            offline_browser.new_page() as lead, offline_browser.new_page() as typist:
        login(admin, base, ADMIN)
        row = account_row(admin, base, ADMIN)
        expect(row).to_contain_text("Identitätsadministration")
        expect(row).to_contain_text("Nur lokal")
        admin.goto(base + "/")
        logout(admin, base)

        login(author, base, AUTHOR)
        did = submit_dictation(author, base, tmp_path)
        login(lead, base, LEAD)
        typist_id = assign_dictation(lead, did)
        login(typist, base, TYPIST)
        open_pool_task(typist, base, did, typist_id)
        logout(typist, base)
