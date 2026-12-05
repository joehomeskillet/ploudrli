"""Rendered regressions for the CC-06 round 3 correction."""

import re

import pytest
from playwright.sync_api import expect

import v8_browser_support as support


@pytest.mark.parametrize("theme", support.THEMES)
def test_admin_promotes_only_the_current_account_action(browser, app_base, role_states, theme):
    with browser.new_context(storage_state=role_states["admin"], viewport={"width": 1440, "height": 900},
                             **support.theme_context_options(theme)) as context:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        page.goto(app_base + "/admin#/benutzer")
        view = page.get_by_test_id("clinic-users-view")
        create = view.get_by_role("button", name="Konto anlegen", exact=True)
        expect(create).to_be_enabled()
        header = page.get_by_test_id("nav-clinic-new")
        expect(header).to_have_class(re.compile(r"\btop-action--secondary\b"))

        def accented():
            return view.evaluate("""root => {
                const probe = root.appendChild(document.createElement('span'));
                probe.style.backgroundColor = 'var(--brand-accent)';
                const accent = getComputedStyle(probe).backgroundColor;
                probe.remove();
                return [...root.querySelectorAll('button')].filter(button =>
                    button.getClientRects().length && getComputedStyle(button).backgroundColor === accent
                ).map(button => button.textContent.trim());
            }""")

        assert accented() == ["Konto anlegen"]
        view.get_by_role("button", name="Bearbeiten: author-v860", exact=True).click()
        expect(view.get_by_role("button", name="Speichern und schliessen", exact=True)).to_be_visible()
        expect(view.locator("dialog.clinic-dialog[open]")).to_have_count(1)
        expect(create).to_have_css("background-color", "rgba(0, 0, 0, 0)")
        assert accented() == ["Speichern und schliessen"]


def test_list_actions_open_recording_preparation(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["author"], viewport={"width": 1440, "height": 900}) as context:
        page = context.new_page()
        for route in ("aufnahmen", "arbeitsliste"):
            page.goto(f"{app_base}/#/{route}")
            start = page.get_by_test_id("start-recording")
            expect(start).to_have_accessible_name("Neue Aufnahme")
            start.click()
            expect(page.get_by_test_id("rec-begin")).to_have_accessible_name("Aufnahme starten")
            expect(page.get_by_test_id("rec-stop")).not_to_be_visible()


def test_worklist_row_keeps_actions_beside_title_and_short_assignee_on_one_line(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["typist"], viewport={"width": 1440, "height": 900}) as context:
        page = context.new_page()
        page.goto(app_base + "/#/arbeitsliste")
        worklist = page.get_by_test_id("clinic-worklist-view")
        worklist.get_by_test_id("worklist-table-toggle").click()
        row = worklist.locator("tr[data-row]").first
        title = row.get_by_test_id("open-row-title")
        preview = row.get_by_test_id("preview-row")
        identifier = row.locator("summary")
        expect(title).to_be_visible()
        title_box = row.locator(".titletext").bounding_box()
        for control in (preview, identifier):
            box = control.bounding_box()
            assert box["y"] < title_box["y"] + title_box["height"]
            assert box["x"] >= title_box["x"] + title_box["width"]
            assert box["height"] >= 44

        assignee = row.locator('[data-label="Zuständig"]').get_by_text("typist-v860", exact=True)
        assert assignee.evaluate("""el => {
            const range = document.createRange();
            range.selectNodeContents(el);
            return range.getClientRects().length;
        }""") == 1
        row_height = row.bounding_box()["height"]
        assert row_height <= 156, row_height
        assert row.evaluate("""row => {
            const container = row.closest('.table-container');
            return container.scrollWidth <= container.clientWidth + 1
                && document.documentElement.scrollWidth === innerWidth;
        }""")
        identifier.click()
        expect(row.get_by_role("textbox", name="Vollständige Diktatkennung")).to_be_visible()
        identifier.press("Escape")
        expect(identifier).to_be_focused()
        preview.click()
        expect(worklist.get_by_test_id("detail-panel")).to_be_visible()
