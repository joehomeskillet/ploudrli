"""Mount of the clinic administration panels in the existing admin pages (w226).

PAR-ADM-001, PAR-ADM-002, PAR-ADM-004, PAR-CFG-001, PAR-CFG-002; R-051.

The real application is started in a child process (real Flask app, throwaway
SQLite database and synthetic users and pools; no patient data). Headless
Chromium exercises /admin panel navigation, a saved grant, and membership
removal, and opens the production /group-management route as a pool lead to
check panel visibility, the person picker of the lead's own teams and the
denied state for a person outside them. Flask
clients exercise the same routes and scoped pool APIs without a browser.

The browser cases need Playwright and its Chromium (requirements-dev.lock);
without them they error. The render cases use the real templates without a browser.
"""

from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
from playwright.sync_api import expect

ROOT = Path(__file__).resolve().parents[2]
PASSWORD = "Synthetic-pass-226!"
ADMIN_EMAIL = "w226admin@local.test"
LEAD_EMAIL = "w226lead@local.test"
AUTHOR_EMAIL = "w226other@local.test"
TEAM_PAGE = "/group-management"
PANELS = ["Verzeichnisabgleich", "Kategorien", "Regeln", "Spalten", "Vorgaben"]

SEED = r'''
import json, sys
from src.app import app, db
from src.clinic import identity, pools
from src.init_db import initialize_database
from src.models import Group, GroupMembership, User

with app.app_context():
    initialize_database(app)

    def account(name, email, admin=False):
        user = User(username=name, email=email, password=identity.hash_password(sys.argv[2]), is_admin=admin)
        db.session.add(user); db.session.flush()
        db.session.add(identity.ClinicAccountPolicy(user_id=user.id, status="active", login_policy="local_only"))
        return user

    admin = account("w226admin", sys.argv[3], True)
    if "identity_admin" in sys.argv[5:]:
        db.session.get(identity.ClinicAccountPolicy, admin.id).is_identity_admin = True
    lead = account("w226lead", sys.argv[4])
    typist = account("w226typist", "w226typist@local.test")
    other = account("w226other", "w226other@local.test")
    legacy_admin = account("w226legacy", "w226legacy@local.test")
    disabled_lead = account("w226disabled", "w226disabled@local.test")
    if "paged_accounts" in sys.argv[5:]:
        for index in range(16):
            name = f"w226page{index:02d}"
            account(name, f"{name}@local.test")
    group = Group(name="Stock Team 226")
    db.session.add(group); db.session.flush()
    db.session.add(GroupMembership(group_id=group.id, user_id=legacy_admin.id, role="admin"))
    db.session.commit()
    pool = pools.create_author_pool("Pool 226", actor_id=admin.id)
    pools.add_author_member(pool.id, typist.id, actor_id=admin.id)
    pools.add_author_member(pool.id, other.id, actor_id=admin.id)
    if "statistics_grant" in sys.argv[5:]:
        from src.clinic.statistics_access import grant_aggregate
        grant_aggregate(admin.id, "author", author_ids=[typist.id])
    if "lead_statistics_grant" in sys.argv[5:]:
        from src.clinic.statistics_access import grant_aggregate
        grant_aggregate(lead.id, "author", author_ids=[typist.id])
    staff = pools.create_staff_pool("Staff 226", actor_id=admin.id)
    foreign = pools.create_staff_pool("Foreign Staff 226", actor_id=admin.id)
    pools.link_staff_pool(pool.id, staff.id, actor_id=admin.id)
    db.session.add_all([
        GroupMembership(group_id=staff.group_id, user_id=lead.id, role="admin"),
        GroupMembership(group_id=staff.group_id, user_id=disabled_lead.id, role="admin"),
    ])
    db.session.get(identity.ClinicAccountPolicy, disabled_lead.id).status = "disabled"
    db.session.commit()
    ids = dict(admin=admin.id, lead=lead.id, typist=typist.id, other=other.id,
               legacy_admin=legacy_admin.id, disabled_lead=disabled_lead.id,
               pool=pool.id, staff=staff.id, foreign=foreign.id)
'''

SERVER = SEED + r'''
from werkzeug.serving import make_server
server = make_server("127.0.0.1", int(sys.argv[1]), app, threaded=True)
print("READY " + json.dumps(ids), flush=True)
server.serve_forever()
'''

CLIENT = SEED + r'''
def signed_in(role):
    client = app.test_client()
    with client.session_transaction() as session:
        session["_user_id"] = str(ids[role])
        session["_fresh"] = True
    return client

admin, lead, author = (signed_in(role) for role in ("admin", "lead", "other"))
team_path = "/group-management"
pages = {
    "admin": admin.get("/admin"),
    "admin_team": admin.get(team_path),
    "lead": lead.get(team_path),
    "lead_admin": lead.get("/admin"),
    "lead_inventory": lead.get("/admin/users"),
    "author": author.get(team_path),
    "legacy_admin": signed_in("legacy_admin").get(team_path),
    "disabled_lead": signed_in("disabled_lead").get(team_path),
    "anonymous": app.test_client().get(team_path),
}
pool_checks = {}
if "clinic_pool_admin" in app.blueprints:
    prefix = "/api/clinic/v1/pool-admin/pools"
    csrf = lead.get("/api/csrf-token").get_json()["csrf_token"]
    pool_checks = {
        "lead_pools": lead.get("/api/clinic/v1/pools"),
        "staff_usage": lead.get(f"{prefix}/staff/{ids['staff']}/usage"),
        "author_usage": lead.get(f"{prefix}/author/{ids['pool']}/usage"),
        "foreign_usage": lead.get(f"{prefix}/staff/{ids['foreign']}/usage"),
        "inventory": lead.get(prefix),
        "write": lead.put(f"{prefix}/staff/{ids['staff']}/name",
                          headers={"X-CSRF-Token": csrf}, json={"name": "Forbidden rename"}),
        "admin_inventory": admin.get(prefix),
    }
# Last, so no check above runs with the extra role: a lead who is also identity admin.
with app.app_context():
    db.session.get(identity.ClinicAccountPolicy, ids["lead"]).is_identity_admin = True
    db.session.commit()
pages["identity_lead"] = signed_in("lead").get(team_path)
print("BODY:" + json.dumps({
    "ids": ids,
    "pages": {k: [r.status_code, r.location, r.get_data(as_text=True)] for k, r in pages.items()},
    "pools": {k: [r.status_code, r.get_json()] for k, r in pool_checks.items()},
}))
'''


def _env(tmp_path: Path, clinic: bool = True) -> dict:
    env = {**os.environ, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'w226.db'}",
           "PLOUDRLI_TEST_SQLITE": "1",
           "UPLOAD_FOLDER": str(tmp_path / "uploads"), "RATELIMIT_ENABLED": "false",
           "DISABLE_VOICE_EMBEDDING_CHECK": "true", "ENABLE_AUTO_PROCESSING": "false"}
    env.pop("CLINIC_MODE", None)
    if clinic:
        env["CLINIC_MODE"] = "1"
    return env


def _http_results(tmp_path: Path, clinic: bool) -> dict:
    done = subprocess.run([sys.executable, "-c", CLIENT, "0", PASSWORD, ADMIN_EMAIL, LEAD_EMAIL],
                          cwd=ROOT, env=_env(tmp_path, clinic), capture_output=True, text=True, timeout=300)
    assert done.returncode == 0 and "BODY:" in done.stdout, done.stderr[-3000:]
    return json.loads(done.stdout.split("BODY:", 1)[1])


def test_team_page_offers_other_peoples_grants_only_to_an_identity_admin(http_results):
    pages = http_results["pages"]
    for name, reads in (("lead", "false"), ("identity_lead", "true")):
        assert pages[name][0] == 200, name
        assert f'data-reads-team-grants="{reads}"' in pages[name][2], name


def _render(tmp_path: Path, clinic: bool) -> dict:
    pages = _http_results(tmp_path, clinic)["pages"]
    return {"/admin": pages["admin"][2], TEAM_PAGE: pages["lead"][2]}


@pytest.fixture(scope="module")
def http_results(tmp_path_factory):
    return _http_results(tmp_path_factory.mktemp("w226-http"), clinic=False)


@pytest.fixture(scope="module")
def live_server(tmp_path_factory, request):
    tmp = tmp_path_factory.mktemp("w226")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    log = tmp / "server.log"  # a file, not a pipe: nobody drains a pipe while the browser runs
    options = [request.param] if hasattr(request, 'param') else []
    env = _env(tmp)
    # E2E CI uses --noconftest, so the root test environment is not installed.
    env.update(CLINIC_PROFILE="test", TRANSCRIPTION_CONNECTOR="clinic_stub",
               SECRET_KEY="synthetic-account-smoke-only", SESSION_COOKIE_SECURE="false",
               TEXT_MODEL_BASE_URL="http://127.0.0.1:9/v1", EMBEDDING_BASE_URL="",
               JOB_QUEUE_WORKERS="0", SUMMARY_QUEUE_WORKERS="0",
               INDEX_QUEUE_WORKERS="0", CONVERT_QUEUE_WORKERS="0")
    with open(log, "w") as out:
        proc = subprocess.Popen([sys.executable, "-c", SERVER, str(port), PASSWORD, ADMIN_EMAIL, LEAD_EMAIL, *options],
                                cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT, text=True)
        try:
            deadline = time.time() + 120
            while "READY" not in log.read_text():
                assert proc.poll() is None, "server exited before it was ready: " + log.read_text()[-2000:]
                assert time.time() < deadline, "server start timed out"
                time.sleep(0.2)
            line = next(row for row in log.read_text().splitlines() if row.startswith("READY"))
            yield f"http://127.0.0.1:{port}", json.loads(line[len("READY "):])
        finally:
            proc.terminate()
            proc.wait(timeout=20)


@pytest.fixture()
def browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        # PLAYWRIGHT_CHROMIUM_EXECUTABLE: a Chromium build other than the one Playwright expects.
        instance = p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None)
        try:
            yield instance
        finally:
            instance.close()


def _login(browser, base: str, email: str):
    page = browser.new_context(viewport={"width": 1400, "height": 900}).new_page()
    js_errors: list[str] = []
    page.on("pageerror", lambda exc: js_errors.append(str(exc)))
    page.goto(base + "/login")
    page.fill("input[name=email]", email)
    page.fill("input[name=password]", PASSWORD)
    page.locator("form:has(input[name=password]) [type=submit]:visible").first.click()
    page.wait_for_load_state("load")
    assert "/login" not in page.url
    return page, js_errors


def _panel_names(page) -> list[str]:
    return [label.strip() for label in page.locator("[data-testid^=clinic-panel-]").all_text_contents()]


def _open_all_nav_groups(page) -> None:
    """Admin-Shell (AWP-03): die sechs Bereiche sind aufklappbar und bleiben offen, bis man sie schliesst.

    Öffnet jeden geschlossenen Bereich, damit alle Ziele wie bisher direkt anklickbar sind."""
    page.get_by_test_id("clinic-v8-nav").wait_for(state="visible", timeout=20000)
    closed = page.locator("[data-testid=clinic-v8-nav] details:not([open]) > summary")
    for _ in range(10):
        if not closed.count():
            return
        closed.first.click()
    raise AssertionError("Bereiche der Admin-Navigation lassen sich nicht öffnen")


def test_admin_tab_panels_apply_and_membership_removal(live_server, browser):
    base, ids = live_server
    page, js_errors = _login(browser, base, ADMIN_EMAIL)
    page.goto(base + "/admin")
    nav = page.get_by_test_id("clinic-v8-nav")
    users = page.get_by_test_id("clinic-v8-view-users")
    expect(users.locator("#acc-title")).to_be_visible()
    nav.locator("summary", has_text="System & Verarbeitung").click()
    assert _panel_names(page) == PANELS

    # The author pool page exposes the same membership editor and confirmation.
    nav.get_by_role("button", name="Diktierende", exact=True).click()
    view = page.get_by_test_id("clinic-v8-view-authors")
    view.locator("#authors-pools").click()
    remove = view.locator('section[aria-labelledby="pools-author"] article', has_text="Pool 226").get_by_role("button", name="Entfernen")
    remove.first.wait_for(state="visible", timeout=20000)
    assert remove.count() == 2
    remove.first.click()
    view.get_by_role("alertdialog").wait_for(state="visible", timeout=20000)
    view.get_by_role("button", name="Ja, entfernen").click()
    expect(remove).to_have_count(1)
    members = page.evaluate("fetch('/api/clinic/v1/pools').then(r => r.json())"
                            ".then(d => d.author_pools.map(p => p.member_user_ids.length))")
    assert members == [1]

    # Save one permission through the grants panel (Speichern) for the typist; the entry is listed afterwards.
    nav.get_by_role("button", name="Benutzer", exact=True).click()
    users.get_by_role("button", name="Fachrechte", exact=True).click()
    users.get_by_label("Benutzer", exact=True).select_option(str(ids["typist"]))
    view = users.get_by_role("region", name="Fachrechte", exact=True)
    view.locator("#grants-title").wait_for(state="visible", timeout=20000)
    view.get_by_text("Keine Einträge").wait_for(state="visible", timeout=20000)
    view.get_by_label("Ansehen").check()
    view.get_by_role("button", name="Speichern").click()
    view.locator("ul[aria-labelledby=grants-existing] li", has_text="Ansehen").wait_for(state="visible", timeout=20000)
    stored = page.evaluate(f"fetch('/api/clinic/v1/identity/users/{ids['typist']}/grants').then(r => r.json())")
    assert [(i["effect"], i["scope"], i["actions"]) for i in stored["items"]] == [("allow", "own", ["view"])]
    assert not js_errors, js_errors


def test_team_admin_sees_only_authorised_panels_and_denied_state(live_server, browser):
    base, ids = live_server
    page, js_errors = _login(browser, base, LEAD_EMAIL)

    # A team admin who is not a site admin never reaches the full administration (existing clinic policy).
    assert page.goto(base + "/admin").status == 403

    assert page.goto(base + TEAM_PAGE).status == 200
    try:
        page.locator("[data-testid=clinic-admin]").wait_for(state="visible", timeout=20000)
    except Exception as exc:
        raise AssertionError(f"clinic section not shown; page errors {js_errors}; body {page.inner_text('body')[:400]!r}") from exc
    page.locator("[data-testid=clinic-panel-pools]").wait_for(state="visible", timeout=20000)
    names = _panel_names(page)
    assert "Meine Teams" in names and "Fachrechte" in names
    page.get_by_role("button", name="Aktuellen Stand laden").click()
    expect(page.get_by_role("status").filter(has_text="Aktueller Stand geladen.")).to_be_visible()
    assert "Konten" not in names and "Verzeichnisabgleich" not in names
    withheld = page.locator("[data-testid=clinic-admin-withheld]").inner_text()
    assert "Konten" in withheld and "Verzeichnisabgleich" in withheld

    # Own rights are readable (read-only). The person picker (O-ADM-LEAD-PICKER) offers the active people of the
    # lead's own teams by name, never a disabled account or anyone outside them. It opens nobody else's rights.
    page.locator("[data-testid=clinic-panel-grants]").click()
    view = page.locator("[data-testid=clinic-view-grants]")
    view.get_by_text("Nur Lesezugriff").wait_for(state="visible", timeout=20000)
    picker = view.get_by_label("Person", exact=True)
    expect(picker).to_have_value(str(ids["lead"]))
    offered = picker.locator("option").evaluate_all("options => options.map(o => Number(o.value))")
    # The module's server is shared: the admin test may already have removed one member of Pool 226.
    assert ids["lead"] in offered and len(offered) == len(set(offered)) >= 2
    assert set(offered) <= {ids["lead"], ids["typist"], ids["other"]}
    member = next(user_id for user_id in offered if user_id != ids["lead"])
    expect(picker.locator("option", has_text="(Sie)")).to_have_attribute("value", str(ids["lead"]))
    expect(view.get_by_test_id("clinic-grants-shown")).to_contain_text("(Sie)")
    view.get_by_label("Person suchen").fill("keine solche person")
    view.get_by_text("Keine passende Person gefunden.").wait_for(state="visible", timeout=20000)
    expect(view.get_by_role("button", name="Fachrechte laden")).to_be_disabled()
    # Without a chosen person no rights stay on screen that could be read as the search result.
    expect(view.locator("#grants-title")).to_be_hidden()
    view.get_by_label("Person suchen").fill("")
    requested = []
    page.on("request", lambda request: requested.append(request.url))
    picker.select_option(str(member))
    # The synthetic accounts carry no display name; the picker then names them by account number.
    expect(picker.locator("option:checked")).to_contain_text(f"(Nr. {member})")
    expect(view.get_by_test_id("clinic-grants-withheld")).to_contain_text("Ändern macht die Administration.")
    expect(view.get_by_role("button", name="Fachrechte laden")).to_be_disabled()
    expect(view.locator("#grants-title")).to_be_hidden()
    expect(view.get_by_test_id("clinic-grants-shown")).to_have_count(0)
    assert view.get_by_role("button", name="Speichern").count() == 0
    assert not [url for url in requested if url.split("?")[0].endswith("/grants")], requested
    # Back on the own name the own rights load again, read-only.
    picker.select_option(str(ids["lead"]))
    view.get_by_role("button", name="Fachrechte laden").click()
    expect(view.get_by_test_id("clinic-grants-shown")).to_contain_text("(Sie)")
    view.get_by_text("Nur Lesezugriff").wait_for(state="visible", timeout=20000)
    # The server refuses everyone else, inside and outside the lead's teams.
    for other in (member, ids["legacy_admin"], ids["disabled_lead"]):
        status = page.evaluate(f"fetch('/api/clinic/v1/identity/users/{other}/grants').then(r => r.status)")
        assert status == 403, other
    assert not js_errors, js_errors


def test_clinic_pages_carry_the_mount_without_mode_flag(http_results):
    pages = http_results["pages"]
    assert pages["admin"][0] == pages["lead"][0] == 200
    admin, team = pages["admin"][2], pages["lead"][2]
    assert 'data-mode="admin"' in admin
    assert 'data-mode="team"' in team and "admin-tab-clinic" not in team
    shell = (ROOT / "static/js/clinic/admin-shell.js").read_text(encoding="utf-8")
    assert 'd.v8 && d.id === \'users\'" data-testid="admin-tab-clinic"' in shell
    assert "createPoolsComponent(window.Vue, client, { readOnly: true })" in team
    assert "/static/css/clinic-admin.css" in team
    for out in (admin, team):
        assert 'id="clinic-admin-root"' in out
        assert "<admin-shell " in out and "/static/js/clinic/admin-shell.js" in out
        assert 'type="module"' in out and "/static/js/clinic/accounts-ui.js" in out
        assert "/static/js/clinic/regex-ui.js" in out
        assert "data-recorder-only-hint" in out


def test_admin_and_team_route_boundaries(http_results):
    pages = http_results["pages"]
    assert pages["admin_team"][:2] == [302, "/admin"]
    for role in ("lead_admin", "author", "legacy_admin", "disabled_lead"):
        status, _, body = pages[role]
        assert status == 403, role
        assert 'data-error-view="page"' in body and "clinic-admin-root" not in body, role
    status, location, _ = pages["anonymous"]
    assert status == 302 and "/login" in location
    assert pages["lead_inventory"][0] == 403
    assert "users" not in json.loads(pages["lead_inventory"][2])


def test_team_lead_pool_preview_does_not_grant_writes_or_inventory(tmp_path):
    result = _http_results(tmp_path, clinic=True)
    checks, ids = result["pools"], result["ids"]
    status, listing = checks["lead_pools"]
    assert status == 200
    assert listing["author_pools"] == []
    assert listing["staff_pools"] == [{
        "id": ids["staff"], "name": "Staff 226", "member_user_ids": [ids["lead"]],
        "members": [{"user_id": ids["lead"], "role": "lead"}],
    }]
    assert checks["staff_usage"] == [200, {
        "kind": "staff", "pool_id": ids["staff"], "members": 2, "open_dictations": 0, "links": 1,
    }]
    for kind, key in (("staff", "staff"), ("author", "pool")):
        status, preview = checks[f"{kind}_usage"]
        assert status == 200
        assert preview["kind"] == kind and preview["pool_id"] == ids[key]
    for key in ("foreign_usage", "inventory", "write"):
        status, problem = checks[key]
        assert status == 403 and problem["code"] == "forbidden", key
    status, inventory = checks["admin_inventory"]
    assert status == 200
    assert {p["id"]: p["name"] for p in inventory["staff_pools"]} == {
        ids["staff"]: "Staff 226", ids["foreign"]: "Foreign Staff 226",
    }


def test_mount_is_self_contained_in_both_templates():
    for name in ("admin.html", "group-admin.html"):
        src = (ROOT / "templates" / name).read_text(encoding="utf-8")
        assert src.count("createClinicApiClient()") == 1, "one shared api client"
        assert "createApp(Root)" in src
        assert re.search(r"<script type=\"module\">[^<]*import \{ createClinicApiClient \}", src)
        assert "clinic-admin-root" in src and re.search(r"app\.mount\((?:root|document\.getElementById\('clinic-admin-root'\))\)", src)
    # The surviving site administration app has its own inline setup.
    admin = (ROOT / "templates" / "admin.html").read_text(encoding="utf-8")
    assert admin.count("}).mount('#app');") == 1
