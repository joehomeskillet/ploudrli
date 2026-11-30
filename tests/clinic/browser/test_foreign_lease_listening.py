"""A verified listener can open work in progress without taking the writer's lease."""

from contextlib import contextmanager
from uuid import uuid4

import pytest
from playwright.sync_api import expect

import v8_browser_support as support


@pytest.fixture(scope="session")
def app_base(tmp_path_factory):
    # Unassigned work routed to the lead's team is visible to the lead without play permission.
    lead_case = """    unassigned = Recording(user_id=author.id, title="Synthetischer Klärfall", status="COMPLETED")
    db.session.add(unassigned)
    db.session.flush()
    unassigned_case = ClinicDictation(recording_id=unassigned.id, author_user_id=author.id, pool_id=pool.id)
    db.session.add(unassigned_case)
    db.session.flush()
    db.session.add(workflow.ClinicWorkflowDictation(
        id=unassigned_case.id, author_user_id=author.id, pool_id=pool.id, status=workflow.TO_WRITE))
    db.session.commit()
"""
    source = support.SERVER.replace("server = make_server", lead_case + "server = make_server")
    with support.serve_app(tmp_path_factory.mktemp("ly10-leases"), source) as base:
        yield base


def _post(ctx, url, body):
    token = ctx.request.get(url.split("/api/clinic/")[0] + "/api/csrf-token").json()["csrf_token"]
    return ctx.request.post(url, data=body, headers={"X-CSRF-Token": token, "Idempotency-Key": str(uuid4())})


@contextmanager
def _hold_lease(writer, url):
    locked = _post(writer, url, {})
    assert locked.ok
    proof = {key: locked.json()[key] for key in ("lease_id", "generation")}
    try:
        yield proof
    finally:
        assert _post(writer, url + "/release", proof).ok


@pytest.mark.parametrize("width,height", [(1440, 900)])
def test_foreign_lease_allows_listening_without_edits(browser, app_base, role_states, width, height):
    writer = browser.new_context(storage_state=role_states["typist"])
    listener = browser.new_context(storage_state=role_states["admin"], has_touch=width == 390,
                                   viewport={"width": width, "height": height})
    rows = writer.request.get(app_base + "/api/clinic/v1/worklist/rows").json()["items"]
    row = next(row for row in rows if row["title"] == "Synthetisch")
    url = app_base + "/api/clinic/v1/dictations/" + row["dictation_id"] + "/leases"
    try:
        with _hold_lease(writer, url) as proof:
            current = listener.request.get(url).json()
            assert current["held"] and current["may_listen"] and not current["may_acquire"]
            page = listener.new_page()
            writes = []
            page.on("request", lambda req: writes.append(req.url) if req.method == "POST"
                    and any(req.url.startswith(url.removesuffix("leases") + target)
                            for target in ("leases", "alignment", "correction")) else None)
            page.goto(app_base + "/#/arbeitsliste")

            def press(control):
                if width == 390:
                    control.tap()
                else:
                    control.click()

            with page.expect_response(lambda res: res.url == url and res.request.method == "GET") as inspection:
                press(page.get_by_test_id("clinic-worklist-view").locator(f'[data-row][data-id="{row["dictation_id"]}"]'))
            assert inspection.value.json()["may_listen"] is True
            editor = page.get_by_test_id("clinic-correction-view")
            expect(editor).to_have_attribute("data-open-mode", "player")
            expect(page.get_by_test_id("detail-panel")).to_have_count(0)
            expect(editor.get_by_test_id("text")).to_have_value("Anamnese Husten seit drei Tagen.")
            assert editor.get_by_test_id("text").evaluate("(el) => el.readOnly")
            expect(editor.get_by_test_id("play-toggle")).to_be_visible()
            expect(editor.locator('[data-action="acquire"]')).to_have_count(0)
            press(page.get_by_test_id("clinic-correction-back"))
            expect(page.get_by_test_id("clinic-worklist-view")).to_be_visible()
            assert writes == []
            assert _post(listener, url, {}).status == 404
            after = listener.request.get(url).json()
            assert (after["holder_user_id"], after["generation"]) == (current["holder_user_id"], proof["generation"])
        page = listener.new_page()
        page.goto(app_base + "/#/aufnahmen")
        with page.expect_response(lambda res: res.url == url and res.request.method == "GET") as inspection:
            page.locator(f'[data-row][data-id="{row["dictation_id"]}"] .record-title').click()
        assert inspection.value.json()["may_acquire"] is False
        expect(page.get_by_test_id("text")).to_have_value("Anamnese Husten seit drei Tagen.")
        expect(page.locator('[data-action="acquire"]')).to_have_count(0)
        notice = page.locator('#ccv-readonly')
        expect(notice).to_have_text('Sie haben für dieses Diktat Leserechte.')
        expect(notice).to_be_visible()
        expect(notice).to_have_role('status')
        expect(notice).to_have_attribute('role', 'status')
    finally:
        writer.close()
        listener.close()


def test_foreign_lease_without_listening_keeps_lead_actions(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["typist"]) as writer, \
            browser.new_context(storage_state=role_states["lead"], viewport={"width": 1440, "height": 900}) as lead:
        rows = lead.request.get(app_base + "/api/clinic/v1/worklist/rows").json()["items"]
        row = next(row for row in rows if row["title"] == "Synthetischer Klärfall")
        dictation = row["dictation_id"]
        url = f"{app_base}/api/clinic/v1/dictations/{dictation}/leases"
        with _hold_lease(writer, url) as proof:
            current = lead.request.get(url).json()
            assert current["held"] and not current["may_listen"] and current["may_take_over"]
            page = lead.new_page()
            page.goto(app_base + "/#/arbeitsliste")
            page.get_by_test_id("clinic-worklist-view").locator(f'[data-row][data-id="{dictation}"]').click()
            preview = page.get_by_test_id("detail-panel")
            expect(preview).to_be_visible()
            expect(preview.get_by_test_id("open-dictation")).to_be_disabled()
            expect(preview.get_by_role("button", name="Übernehmen", exact=True)).to_be_enabled()
            expect(page.get_by_test_id("clinic-correction-view")).to_have_count(0)
            after = lead.request.get(url).json()
            assert (after["holder_user_id"], after["generation"]) == (current["holder_user_id"], proof["generation"])


def test_protected_row_opens_unlock_before_checking_lease(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["author"]) as owner, \
            browser.new_context(storage_state=role_states["typist"], viewport={"width": 1440, "height": 900}) as typist:
        rows = typist.request.get(app_base + "/api/clinic/v1/worklist/rows").json()["items"]
        row = next(row for row in rows if row["title"] == "Synthetisch")
        dictation = row["dictation_id"]
        path = f"{app_base}/api/clinic/v1/dictations/{dictation}"
        protection = path + "/protection"
        csrf = owner.request.get(app_base + "/api/csrf-token").json()["csrf_token"]
        headers = {"X-CSRF-Token": csrf}
        state = owner.request.get(protection).json()
        secret = "synthetischer-code"
        enabled = owner.request.put(protection, headers=headers, data={"secret": secret, "version": state["version"]})
        assert enabled.ok, enabled.text()
        try:
            assert typist.request.get(protection).json()["access"] is False
            page = typist.new_page()
            leases = []
            page.on("request", lambda request: leases.append((request.method, page.url))
                    if request.url == path + "/leases" else None)
            page.goto(app_base + "/#/arbeitsliste")
            page.get_by_test_id("clinic-worklist-view").locator(f'[data-row][data-id="{dictation}"]').click()
            details = page.get_by_test_id("clinic-detail-view")
            expect(details).to_be_visible()
            expect(page.get_by_test_id("clinic-correction-view")).to_have_count(0)
            expect(page.get_by_test_id("detail-panel")).to_have_count(0)
            assert all(method == "GET" and url == page.url for method, url in leases)

            code = details.get_by_label("Schutzcode")
            unlock = details.get_by_role("button", name="Entsperren", exact=True)
            code.fill("falscher-code")
            with page.expect_response(path + "/unlock") as wrong:
                unlock.click()
            assert wrong.value.status == 403
            expect(details.get_by_text("Code falsch oder keine Berechtigung.")).to_be_visible()
            code.fill(secret)
            with page.expect_response(path + "/unlock") as right:
                unlock.click()
            assert right.value.ok
            details.get_by_role("button", name="Im Schreibplatz öffnen", exact=True).click()
            expect(page.get_by_test_id("text")).to_have_value("Anamnese Husten seit drei Tagen.")
        finally:
            cleared = owner.request.put(protection, headers=headers, data={"secret": None, "version": enabled.json()["version"]})
            assert cleared.ok, cleared.text()
