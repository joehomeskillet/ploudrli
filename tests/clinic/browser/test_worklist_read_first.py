"""Opening a worklist row starts with a read-only correction view."""

import pytest
from playwright.sync_api import expect

import v8_browser_support as support


@pytest.fixture(scope="module")
def app_base(tmp_path_factory):
    source = support.SERVER.replace("status=workflow.TO_WRITE", "status=workflow.TO_CORRECT")
    with support.serve_app(tmp_path_factory.mktemp("worklist-read-first"), source) as base:
        yield base


@pytest.mark.parametrize("activation", ["timeline-click", "table-enter", "table-title"])
def test_open_then_explicitly_acquire(browser, app_base, role_states, activation):
    with browser.new_context(storage_state=role_states["typist"], viewport={"width": 1440, "height": 900}) as context:
        page = context.new_page()
        support._show_worklist(page, app_base)
        worklist = page.get_by_test_id("clinic-worklist-view")
        if activation != "timeline-click":
            worklist.get_by_test_id("worklist-table-toggle").click()
        row = worklist.locator("[data-row]")
        expect(row).to_have_count(1)
        path = f"{app_base}/api/clinic/v1/dictations/{row.get_attribute('data-id')}/leases"
        writes = []
        page.on("request", lambda request: writes.append(request.url)
                if request.method == "POST" and request.url == path else None)

        if activation == "table-enter":
            row.press("Enter")
        elif activation == "table-title":
            row.get_by_test_id("open-row-title").click()
        else:
            row.click()

        editor = page.get_by_test_id("clinic-correction-view")
        expect(editor).to_have_attribute("data-open-mode", "correction")
        field = editor.get_by_test_id("text")
        expect(field).to_have_value("Anamnese Husten seit drei Tagen.")
        expect(field).not_to_be_editable()
        take = editor.get_by_role("button", name="Übernehmen und bearbeiten", exact=True)
        expect(take).to_be_enabled()
        if activation == "table-enter":
            page.reload()
            expect(field).to_have_value("Anamnese Husten seit drei Tagen.")
            expect(field).not_to_be_editable()
            expect(take).to_be_enabled()
        assert writes == []
        assert context.request.get(path).json()["held"] is False

        with page.expect_response(lambda response: response.url == path and response.request.method == "POST") as lease:
            take.click()
        assert lease.value.ok
        expect(field).to_be_editable()
        assert writes == [path]

        page.get_by_test_id("clinic-correction-back").click()
        expect(worklist).to_be_visible()
        assert context.request.get(path).json()["held"] is False
