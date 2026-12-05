"""Browser acceptance for T-012, T-013, T-069, X4-011, X4-019 and WB-001.

Synthetic fixtures, one local Flask process and real Chromium. No Philips device,
pedal, Entra, Office or phone is treated as evidence. A physical microphone and a
manufacturer window transfer stay a lab gap; the software path runs here.
"""

from __future__ import annotations

import io
import os
import sqlite3
import subprocess
import sys
import zipfile
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit
from uuid import uuid4

import pytest
from playwright.sync_api import expect, sync_playwright

import v8_browser_support as support

API = "/api/clinic/v1"
STATS = Path(__file__).resolve().parents[3] / "scripts/clinic_statistics_export.py"
DEPUTY = "vertreter-v860@local.test"
WB_TEXT = "WB-001 Korrektur im Browser, ohne lokalen Client."
_OLD = """    db.session.add(workflow.ClinicWorkflowDictation(
        id=dic.id, author_user_id=author.id, pool_id=pool.id, assignee_user_id=typist.id,
        status=workflow.TO_WRITE, audio_seconds=4))
    db.session.commit()
"""
_NEW = r'''    db.session.add(workflow.ClinicWorkflowDictation(
        id=dic.id, author_user_id=author.id, pool_id=pool.id, assignee_user_id=None,
        status=workflow.TO_WRITE, audio_seconds=4))
    db.session.commit()
    pools.allow(author.id, "own", actor_id=admin.id, actions=("edit", "export"))
    pools.allow(lead.id, "pool", actor_id=admin.id, pool_id=pool.id, actions=("view",))
    deputy = user("vertreter-v860", "vertreter-v860@local.test")
    cover = pools.create_staff_pool("Vertretung V860", actor_id=admin.id)
    pools.add_staff_member(cover.id, deputy.id, actor_id=admin.id)
    pools.link_staff_pool(pool.id, cover.id, actor_id=admin.id)
    pools.allow(deputy.id, "pool", actor_id=admin.id, pool_id=pool.id, actions=("play", "edit", "release"))
    from datetime import datetime, timedelta, timezone
    from src.clinic.context_grants import VerifiedContextGrant, bind_context_grant
    from src.clinic.revisions import add_human_revision
    from src.clinic.routes_output import configured_adapter

    def seed(title, assignee, status, asr_text, human_text=None, case=None):
        rec = Recording(user_id=author.id, title=title, status="COMPLETED", original_filename="s.wav")
        db.session.add(rec)
        db.session.flush()
        row = ClinicDictation(recording_id=rec.id, author_user_id=author.id, pool_id=pool.id, version_counter=0)
        db.session.add(row)
        db.session.flush()
        original = ClinicOriginal(dictation_id=row.id, content_hash="ab" * 32, size_bytes=1000,
                                  storage_key="orig/" + uuid.uuid4().hex, receipt="stored", origin_ref="device:synthetic")
        db.session.add(original)
        db.session.flush()
        asr = add_asr_revision(row, original, asr_text, "model:synthetic")
        if human_text:
            add_human_revision(row, asr, human_text, typist.id, original_version=original)
        if case:
            adapter = configured_adapter(app)
            now = datetime.now(timezone.utc)
            evidence = VerifiedContextGrant(
                adapter.name, "speakr", author.id, row.id, adapter.name, "synthetic", "staging", case,
                "opaque", "bind_existing", uuid.uuid4().hex, now + timedelta(seconds=30))
            bind_context_grant(
                evidence.nonce, dictation_id=row.id, actor_user_id=author.id, tenant="staging",
                expected_version=row.version_counter, issuer=adapter.name, audience="speakr", now=now,
                resolve=lambda *_: evidence, adapter=adapter, authorize_binding=lambda *_: True)
        init_audio_revision(row, original, 4000)
        db.session.add(workflow.ClinicWorkflowDictation(
            id=row.id, author_user_id=author.id, pool_id=pool.id, assignee_user_id=assignee,
            status=status, audio_seconds=4))

    seed("SYN-9999", None, workflow.TO_WRITE, "SYN-9999 ohne geprueften Kontext.")
    seed("Fallbindung", None, workflow.TO_WRITE, "Fallbindung bleibt am zuerst verknuepften Fall.")
    seed("Statistik", typist.id, workflow.TO_CORRECT, "Statistik Entwurf vor der Korrektur.",
         "Statistikkorrektur, von der Schreibkraft geprüft.", "SYN-0019")
    db.session.commit()
'''
SERVER = support.SERVER.replace(_OLD, _NEW, 1)
CTX = {"viewport": {"width": 1440, "height": 900}, "permissions": ["clipboard-read", "clipboard-write", "microphone"]}


def response_at(page, path, method="GET"):
    return page.expect_response(lambda r: urlsplit(r.url).path == path and r.request.method == method)


def _token(page, base):
    response = page.request.get(base + "/api/csrf-token")
    assert response.ok, response.text()
    return response.json()["csrf_token"]


def _closed_bounds():
    """A finished window. Collection rejects an end after now."""
    return "2020-01-01", (date.today() - timedelta(days=1)).isoformat()


def _show_table(page):
    """The table toggle is stateful on a reused page. Leave the table view on."""
    toggle = page.get_by_test_id("worklist-table-toggle")
    expect(toggle).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    if toggle.get_attribute("aria-pressed") != "true":
        toggle.click()
    expect(page.locator("table.worktable")).to_be_visible()


def _post(page, base, path, body, **extra):
    token = _token(page, base)
    headers = {"X-CSRFToken": token, "X-CSRF-Token": token, "Idempotency-Key": str(uuid4()), **extra}
    return page.request.post(base + path, data=body, headers=headers)


def _detail(page, base, did):
    response = page.request.get(f"{base}{API}/dictations/{did}/detail")
    assert response.ok, response.text()
    return response.json()


def _context(page, base, did):
    response = page.request.get(f"{base}{API}/dictations/{did}/context")
    assert response.ok, response.text()
    return response.json()["case_display"]


def _edited(db_path, recording_id):
    with sqlite3.connect(db_path) as con:
        return [row[0] or "" for row in con.execute(
            "SELECT details FROM audit_event WHERE event = 'recording.edited' AND recording_id = ?",
            (recording_id,))]


def _uid(db_path, username):
    with sqlite3.connect(db_path) as con:
        return con.execute('SELECT id FROM "user" WHERE username = ?', (username,)).fetchone()[0]


def _assignments(page, base, did):
    response = page.request.get(f"{base}{API}/dictations/{did}/history")
    assert response.ok, response.text()
    return [event for event in response.json()["events"] if event.get("action") == "assignment_changed"]


def _bind(page, base, did, case):
    path = f"{API}/dictations/{did}"
    lease = _post(page, base, path + "/leases", {})
    assert lease.ok, lease.text()
    bound = _post(page, base, path + "/context", {"case_reference": case})
    assert bound.status == 201, bound.text()
    assert bound.json()["case_display"] == case
    proof = {key: lease.json()[key] for key in ("lease_id", "generation")}
    released = _post(page, base, path + "/leases/release", proof)
    assert released.ok, released.text()


def _open_editor(page, base, did):
    page.goto(base + f"/#/diktat/{did}")
    editor = page.get_by_test_id("clinic-correction-view")
    expect(editor).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    expect(editor).to_have_attribute("aria-busy", "false", timeout=support.SHOW_TIMEOUT_MS)
    return editor


def _cut(page, editor, base, did):
    editor.get_by_role("button", name="Diktatdetails und Wiedergabeoptionen", exact=True).click()
    drawer = editor.get_by_test_id("context-drawer")
    expect(drawer).to_have_attribute("data-open", "true")
    drawer.get_by_role("button", name="Audio bearbeiten", exact=True).click()
    panel = drawer.get_by_test_id("audio-edit-panel")
    panel.get_by_label("Start (s)", exact=True).fill("0.1")
    panel.get_by_label("Ende (s)", exact=True).fill("0.4")
    with page.expect_response(lambda r: r.url.startswith(f"{base}{API}/dictations/{did}/audio-edits") and r.request.method == "POST") as cut:
        panel.get_by_role("button", name="Ausschneiden", exact=True).click()
    assert cut.value.ok, cut.value.text()
    drawer.get_by_test_id("drawer-close").click()
    expect(drawer).not_to_have_attribute("data-open", "true")


def _save(page, base, did, value):
    text = page.get_by_test_id("text")
    expect(text).to_be_editable()
    with response_at(page, f"{API}/dictations/{did}/correction/save", "POST") as saved:
        text.fill(value)
        page.get_by_test_id("save").click()
    assert saved.value.ok, saved.value.text()


def _release_ui(page, did):
    path = f"{API}/dictations/{did}"
    review_link = page.get_by_test_id("clinic-dictation-link-review")
    expect(review_link).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    with response_at(page, path + "/review") as reviewed:
        review_link.click()
    assert reviewed.value.ok, reviewed.value.text()
    review = page.get_by_test_id("clinic-review-view")
    with response_at(page, path + "/leases", "POST") as lease:
        review.get_by_test_id("begin-review").click()
    assert lease.value.ok, lease.value.text()
    review.get_by_role("button", name="Fertigstellen", exact=True).click()
    finish = review.get_by_role("dialog", name="Fertigstellen")
    for box in finish.get_by_role("checkbox").all():
        box.check()
    with response_at(page, path + "/releases", "POST") as released:
        finish.get_by_role("button", name="Ohne Ausgabe fertigstellen", exact=True).click()
    assert released.value.status == 201, released.value.text()
    finish.get_by_role("button", name="Schliessen", exact=True).click()


def _env_set(values):
    saved = {key: os.environ.get(key) for key in values}
    os.environ.update(values)
    return saved


def _env_restore(saved):
    for key, value in saved.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


@pytest.fixture(scope="module")
def scene(tmp_path_factory):
    """One staging server and one Chromium. Tests share it and must not release each other's rows."""
    tmp = tmp_path_factory.mktemp("acc10")
    (tmp / "originals").mkdir()
    saved = _env_set({
        "CLINIC_PROFILE": "staging", "SPEAKR_SKIP_BACKGROUND_TASKS": "true",
        "TRANSCRIPTION_BASE_URL": "http://127.0.0.1:9/v1", "CLINIC_ORIGINALS_ROOT": str(tmp / "originals"),
    })
    try:
        with support.serve_app(tmp, SERVER) as base, sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
                args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
            contexts, pages = [], {}
            emails = {**support.ROLES, "deputy": DEPUTY}
            for role, email in emails.items():
                ctx = browser.new_context(storage_state=support.login(browser, base, email), **CTX)
                contexts.append(ctx)
                pages[role] = ctx.new_page()
            items = pages["author"].request.get(base + API + "/recordings").json()["items"]
            rows = {item["own_title"]: item for item in items}
            db_path = tmp / "v860.db"
            users = {name: _uid(db_path, name) for name in
                     ("author-v860", "typist-v860", "lead-v860", "vertreter-v860", "admin-v860")}
            yield SimpleNamespace(
                base=base, tmp=tmp, db=db_path, browser=browser, pages=pages, rows=rows,
                users=users, editors={users["typist-v860"]: pages["typist"], users["vertreter-v860"]: pages["deputy"]})
            for ctx in contexts:
                ctx.close()
            browser.close()
    finally:
        _env_restore(saved)


def test_t_012_rule_changes_keep_the_existing_order_until_explicit_reassignment(scene):
    """T-012: pool validity, recipient override and standard recipient do not reroute stock."""
    author, admin, lead = scene.pages["author"], scene.pages["admin"], scene.pages["lead"]
    stock = scene.rows["Synthetisch"]
    did, recording = stock["dictation_id"], stock["recording_id"]
    before = _detail(author, scene.base, did)
    pool_id = before["author_pool"]["id"]
    staff_id = next(pool["id"] for pool in before["staff_pools"] if pool["name"] == "Schreibdienst V860")
    assert before["takeover"] is None and _assignments(author, scene.base, did) == []
    assert not any("assignee" in details for details in _edited(scene.db, recording))

    admin.goto(scene.base + "/admin#/schreibkraefte-pools")
    expect(admin.get_by_test_id("pool-list")).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    admin.get_by_role("button", name="Sekretariat bearbeiten: Schreibdienst V860", exact=True).click()
    admin.locator("aside").get_by_text("Gültigkeit und Nutzung", exact=True).click()
    admin.locator("#cap-valid-from").fill("2020-01-01T00:00")
    admin.locator("#cap-valid-to").fill("2099-01-01T00:00")
    with response_at(admin, f"{API}/pool-admin/pools/staff/{staff_id}/validity", "PUT") as validity:
        admin.get_by_role("button", name="Gültigkeit speichern", exact=True).click()
    assert validity.value.status == 200, validity.value.text()

    admin.goto(scene.base + "/admin#/benutzer")
    users = admin.get_by_test_id("clinic-users-view")
    expect(users).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    users.get_by_role("button", name="Fachrechte", exact=True).click()
    grants = users.get_by_role("region", name="Fachrechte", exact=True)
    grants.get_by_label("Benutzer", exact=True).select_option(label="author-v860")
    choice = grants.get_by_label("Empfängerwahl beim Versand")
    expect(choice).to_be_enabled()
    choice.select_option("staff_pools_only")
    with response_at(admin, f"{API}/identity/users/{scene.users['author-v860']}/grants", "PUT") as grant:
        grants.get_by_role("button", name="Empfängerwahl übernehmen", exact=True).click()
    assert grant.value.status == 200, grant.value.text()
    assert grant.value.request.post_data_json["recipient_choice"] == "staff_pools_only"

    author.goto(scene.base + "/#/einstellungen")
    author.get_by_test_id("settings-toggle-recipient").click()
    panel = author.get_by_test_id("clinic-preferences")
    panel.get_by_role("button", name="Mehr Möglichkeiten", exact=True).click()
    expect(panel.get_by_test_id("clinic-preferences-recipient-limit")).to_contain_text("Nur an ein anderes Sekretariat")
    panel.get_by_role("button", name="Schliessen", exact=True).click()
    panel.get_by_test_id("clinic-preferences-mode-staff_pool").check()
    panel.get_by_test_id("clinic-preferences-target").select_option(label="Vertretung V860")
    with response_at(author, f"{API}/preferences/recipient-default", "PUT") as default:
        panel.get_by_test_id("clinic-preferences-save").click()
    assert default.value.status == 200, default.value.text()
    expect(panel.get_by_test_id("clinic-preferences-notice")).to_have_text("Gespeichert.")

    held = _detail(author, scene.base, did)
    assert held["author_pool"]["id"] == pool_id and held["takeover"] is None
    assert _assignments(author, scene.base, did) == []
    assert not any("assignee" in details for details in _edited(scene.db, recording))

    lead.goto(scene.base + "/#/arbeitsliste")
    _show_table(lead)
    row = lead.locator(f'tr[data-row][data-id="{did}"]')
    with response_at(lead, f"{API}/dictations/{did}/assignment/candidates"):
        row.get_by_test_id("preview-row").click()
    lead.get_by_role("button", name="Zuweisen", exact=True).click()
    dialog = lead.get_by_role("dialog", name="Diktat zuweisen")
    dialog.get_by_label("Schreibkraft", exact=True).select_option(str(scene.users["vertreter-v860"]))
    with response_at(lead, f"{API}/dictations/{did}/assignment", "POST") as assigned:
        dialog.get_by_role("button", name="Zuweisen", exact=True).click()
    body = assigned.value.json()
    assert assigned.value.ok, assigned.value.text()
    assert body["assignee_user_id"] == scene.users["vertreter-v860"]
    after = _detail(author, scene.base, did)
    assert after["author_pool"]["id"] == pool_id
    assert after["takeover"]["user_id"] == scene.users["vertreter-v860"]
    assert _assignments(author, scene.base, did)
    assert any("assignee" in details and did in details for details in _edited(scene.db, recording))


def test_t_013_unknown_case_stays_unassigned_and_blocks_export(scene):
    """T-013: an unverified case stays on the Klärliste and cannot be exported."""
    author, lead = scene.pages["author"], scene.pages["lead"]
    did = scene.rows["SYN-9999"]["dictation_id"]
    detail = _detail(author, scene.base, did)
    assert detail["case_display"] is None and detail["takeover"] is None and _context(author, scene.base, did) is None
    lead.goto(scene.base + "/#/arbeitsliste")
    _show_table(lead)
    row = lead.locator(f'tr[data-row][data-id="{did}"]')
    expect(row).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    lead.get_by_test_id("view-toggle").click()
    group = lead.locator("#wl-group-by")
    expect(group).to_be_visible()
    group.select_option("assignee_user_id")
    expect(row.locator("xpath=preceding-sibling::tr[contains(@class,'group-row')][1]")).to_contain_text("Klärliste")
    handoff = author.request.get(scene.base + "/?fall_id=SYN-9999", max_redirects=0)
    assert handoff.status == 303 and handoff.headers["location"] == "/fall"
    assert "SYN-9999" not in handoff.text()
    author.goto(scene.base + "/fall")
    marker = author.locator("#app").get_attribute("data-clinic-case-view")
    assert marker and marker != "empty"
    rows = author.request.get(scene.base + API + "/worklist/rows", headers={"X-Clinic-Case-View": marker})
    assert rows.ok, rows.text()
    assert did not in {item["dictation_id"] for item in rows.json()["items"]}
    revision = author.request.get(f"{scene.base}{API}/dictations/{did}/correction").json()["text_revision_id"]
    exported = _post(author, scene.base, f"{API}/dictations/{did}/exports", {"revision_id": revision, "format": "txt"})
    assert exported.status != 201, exported.text()
    assert _context(author, scene.base, did) is None and _detail(author, scene.base, did)["takeover"] is None


def test_t_069_parallel_tabs_do_not_move_the_bound_case(scene):
    """T-069: dictation A stays on SYN-0001 when another tab opens SYN-0002."""
    author = scene.pages["author"]
    did = scene.rows["Fallbindung"]["dictation_id"]
    _bind(author, scene.base, did, "SYN-0001")
    other = author.context.new_page()
    posts = []

    def track(request):
        if request.method == "POST":
            posts.append(urlsplit(request.url).path)

    author.on("request", track)
    other.on("request", track)
    try:
        author.goto(scene.base + "/?fall_id=SYN-0001")
        other.goto(scene.base + "/?fall_id=SYN-0002")
        assert "fall_id" not in author.url and "fall_id" not in other.url
        other.evaluate("""() => {
            window.name = 'SYN-0002';
            document.title = 'SYN-0002';
            document.body.dataset.fallId = 'SYN-0002';
        }""")
        other.evaluate("navigator.clipboard.writeText('SYN-0002')")
        assert _context(author, scene.base, did) == "SYN-0001"
        detail = _detail(author, scene.base, did)
        assert detail["case_display"] == "SYN-0001" and detail["takeover"] is None
        marker = other.locator("#app").get_attribute("data-clinic-case-view")
        rows = other.request.get(scene.base + API + "/worklist/rows", headers={"X-Clinic-Case-View": marker})
        assert rows.ok, rows.text()
        assert did not in {item["dictation_id"] for item in rows.json()["items"]}
        assert _context(author, scene.base, did) == "SYN-0001"
        assert not any(path.endswith("/context") for path in posts)
        assert not any("/kis" in path for path in posts)
    finally:
        author.remove_listener("request", track)
        other.remove_listener("request", track)
        other.close()


def test_x4_011_browser_surface_does_not_bind_a_case(scene):
    """X4-011: title, DOM, clipboard and a forged header do not bind SYN-9999."""
    author = scene.pages["author"]
    did = scene.rows["SYN-9999"]["dictation_id"]
    author.goto(scene.base + f"/#/diktat/{did}")
    expect(author.get_by_test_id("clinic-correction-view")).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    author.evaluate("""() => {
        document.title = 'SYN-9999';
        window.name = 'SYN-9999';
        const node = document.createElement('div');
        node.dataset.fallId = 'SYN-9999';
        node.textContent = 'SYN-9999';
        document.body.append(node);
    }""")
    author.evaluate("navigator.clipboard.writeText('SYN-9999')")
    author.reload()
    spoofed = author.request.get(
        f"{scene.base}{API}/dictations/{did}/context",
        headers={"X-Case-Id": "SYN-9999", "X-Clinic-Case-View": "SYN-9999", "X-Fall-Id": "SYN-9999"})
    assert spoofed.ok, spoofed.text()
    assert spoofed.json()["case_display"] is None
    assert _context(author, scene.base, did) is None
    assert _detail(author, scene.base, did)["case_display"] is None


def test_x4_019_disabled_statistics_keep_the_audit_and_match_the_cli(scene):
    """X4-019: statistics stay off through release and export; UI and CLI both refuse the author."""
    admin, typist, author = scene.pages["admin"], scene.pages["typist"], scene.pages["author"]
    row = scene.rows["Statistik"]
    did = row["dictation_id"]
    admin.goto(scene.base + "/admin#/aktivitaet")
    expect(admin.get_by_text("Nicht erhoben", exact=True).first).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    admin.locator("summary", has_text="Statistikerfassung einstellen").click()
    for label in ("Anwendungsnutzung erfassen", "Diktatverlauf erfassen"):
        expect(admin.get_by_role("checkbox", name=label, exact=True)).not_to_be_checked()
    start, end = _closed_bounds()
    period = admin.request.get(scene.base + API + f"/statistics/history?from={start}&to={end}")
    assert period.ok, period.text()
    assert period.json()["status"] == "nicht erfasst" and period.json()["coverage"] == "uncollected"
    assert period.json()["count"] is None

    detail = _detail(typist, scene.base, did)
    lease = _post(typist, scene.base, f"{API}/dictations/{did}/leases", {})
    assert lease.ok, lease.text()
    detail = _detail(typist, scene.base, did)
    assert "release" in detail["allowed_actions"], detail["allowed_actions"]
    released = _post(typist, scene.base, f"{API}/dictations/{did}/releases", {
        **detail["binding"]["release"], "lease_id": lease.json()["lease_id"],
        "lease_generation": lease.json()["generation"], "confirmed_content": True, "confirmed_context": True,
    }, **{"If-Match": detail["etag"]})
    assert released.status == 201, released.text()
    exported = _post(author, scene.base, f"{API}/dictations/{did}/exports",
                     {"revision_id": released.json()["transcript_revision_id"], "format": "txt"})
    assert exported.status == 201, exported.text()
    assert any("workflow_finalize" in details for details in _edited(scene.db, row["recording_id"]))
    again = admin.request.get(scene.base + API + f"/statistics/history?from={start}&to={end}")
    assert again.json()["status"] == "nicht erfasst" and again.json()["count"] is None
    admin.reload()
    expect(admin.get_by_text("Nicht erhoben", exact=True).first).to_be_visible()

    query = f"from={start}&to={end}&group_by=author"
    denied = author.request.get(scene.base + API + "/statistics/export.csv?" + query)
    assert denied.status == 403, denied.text()
    destination = scene.tmp / "statistics.csv"
    run = subprocess.run(
        [sys.executable, str(STATS), "--actor-id", str(scene.users["author-v860"]), "--role", "statistics",
         "--start", start, "--end", end, "--group-by", "author", "--output", str(destination)],
        cwd=str(STATS.parents[1]), env={"SPEAKR_SKIP_BACKGROUND_TASKS": "true", "CLINIC_MODE": "true",
                                        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{scene.db}",
                                        "PATH": os.environ.get("PATH", "")},
        stdin=subprocess.DEVNULL, capture_output=True, timeout=30, check=False)
    assert run.returncode == 3, run.stderr.decode()


def test_wb_001_fresh_browser_records_cuts_corrects_and_downloads(scene):
    """WB-001: fresh browser, fake microphone, cut, correction, release, DOCX and TXT."""
    fresh = scene.browser.new_context(**CTX)
    page = fresh.new_page()
    try:
        page.goto(scene.base + "/login")
        page.fill("input[name=email]", support.ROLES["author"])
        page.fill("input[name=password]", support.PASSWORD)
        page.locator("form:has(input[name=password]) [type=submit]:visible").first.click()
        page.wait_for_load_state("load")
        assert "/login" not in page.url
        page.goto(scene.base + "/#/neu")
        view = page.get_by_test_id("clinic-recording-view")
        expect(view.get_by_test_id("rec-begin")).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
        view.get_by_role("group", name="Automatisch in Text umwandeln?", exact=True).get_by_role("radio", name="Nein", exact=True).check()
        view.get_by_test_id("rec-begin").click()
        page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 2")
        with page.expect_response(scene.base + "/upload") as uploaded:
            view.get_by_test_id("rec-stop").click()
        assert uploaded.value.status == 202, uploaded.value.text()
        did = uploaded.value.json()["dictation_id"]
        expect(view.get_by_test_id("saved-routing")).to_contain_text("Sekretariat", timeout=support.SHOW_TIMEOUT_MS)
        detail = _detail(page, scene.base, did)
        if detail["status_axes"]["workflow"] == "neu_angelegt":
            view.get_by_test_id("open-created").click()
            editor_page = page
        else:
            holder = None if detail["takeover"] is None else detail["takeover"]["user_id"]
            if holder not in scene.editors:
                assigned = _post(scene.pages["lead"], scene.base, f"{API}/dictations/{did}/assignment",
                                 {"assignee_user_id": scene.users["typist-v860"]}, **{"If-Match": detail["etag"]})
                assert assigned.ok, assigned.text()
                holder = scene.users["typist-v860"]
            editor_page = scene.editors[holder]
        editor = _open_editor(editor_page, scene.base, did)
        _cut(editor_page, editor, scene.base, did)
        _save(editor_page, scene.base, did, WB_TEXT)
        editor_page.get_by_test_id("clinic-dictation-link-detail").click()
        mount = editor_page.get_by_test_id("clinic-dictation-mount")
        expect(mount).to_be_visible()
        take = mount.get_by_role("button", name="Übernehmen und bearbeiten", exact=True)
        expect(take).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
        with response_at(editor_page, f"{API}/dictations/{did}/leases", "POST") as taken:
            take.click()
        assert taken.value.ok, taken.value.text()
        form = mount.get_by_test_id("context-bind")
        field = form.get_by_label("Synthetische Fallnummer")
        expect(field).to_be_enabled()
        field.fill("SYN-0010")
        with response_at(editor_page, f"{API}/dictations/{did}/context", "POST") as bound:
            form.get_by_role("button", name="Fallnummer verknüpfen").click()
        assert bound.value.status == 201, bound.value.text()
        if detail["status_axes"]["workflow"] == "neu_angelegt":
            _open_editor(editor_page, scene.base, did)
            with response_at(editor_page, f"{API}/dictations/{did}/send", "POST") as sent:
                editor_page.get_by_role("button", name="Ans Sekretariat senden", exact=True).click()
            assert sent.value.ok, sent.value.text()
            editor_page = scene.pages["typist"]
        _open_editor(editor_page, scene.base, did)
        _release_ui(editor_page, did)
        author = scene.pages["author"]
        author.goto(scene.base + "/#/aufnahmen")
        author.evaluate("window.showSaveFilePicker = undefined")
        author.locator(f'[data-testid="open-link"][data-id="{did}"]').click()
        with response_at(author, f"{API}/dictations/{did}/output-targets") as targets:
            author.get_by_test_id("clinic-dictation-link-output").click()
        offered = targets.value.json()["targets"]
        output = author.get_by_test_id("output-view")
        for fmt in ("txt", "docx"):
            target = next(item for item in offered if item["id"] == fmt)
            assert target["available"] is True, target
            card = output.locator(f'[data-target="{fmt}"]')
            with response_at(author, f"{API}/dictations/{did}/exports", "POST") as exported:
                card.get_by_role("button", name="Ausgabe starten").click()
            assert exported.value.status == 201, exported.value.text()
            file = scene.tmp / f"wb-001.{fmt}"
            with author.expect_download() as download:
                card.get_by_role("link", name="Herunterladen").click()
            download.value.save_as(file)
            data = file.read_bytes()
            if fmt == "txt":
                assert WB_TEXT in data.decode("utf-8")
            else:
                assert data.startswith(b"PK")
                xml = zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml")
                assert WB_TEXT.encode() in xml
    finally:
        fresh.close()
