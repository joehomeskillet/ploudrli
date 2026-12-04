"""Exact worklist lookup through desktop dictation details with synthetic data."""

import os
from pathlib import Path
import sqlite3
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import expect

import v8_browser_support as support


ROWS = "/api/clinic/v1/worklist/rows"
RECORDINGS = "/api/clinic/v1/recordings"
FILTERS = "/api/clinic/v1/worklist/filters"
FILTER_ID = "37cd67ec-73fc-4f06-af27-07301de134be"
FILTER = {"id": FILTER_ID, "name": "Stimmproben", "version": 1,
          "spec": {"all": [{"field": "title", "op": "contains", "value": "Stimmprobe"}], "any": []}}
SEED = """
    for number in range(1, 22):
        sample = Recording(user_id=author.id, title=f"Stimmprobe {number:02d}", status="COMPLETED")
        db.session.add(sample)
        db.session.flush()
        sample_id = f"00000000-0000-4000-8000-{number:012d}"
        db.session.add(ClinicDictation(id=sample_id, recording_id=sample.id,
                                       author_user_id=author.id, pool_id=pool.id))
        db.session.flush()
        db.session.add(workflow.ClinicWorkflowDictation(
            id=sample_id, author_user_id=author.id, pool_id=pool.id, status=workflow.TO_WRITE))
    private = Recording(user_id=author.id, title="Synthetische Notiz", status="COMPLETED")
    db.session.add(private)
    db.session.flush()
    db.session.add(ClinicDictation(recording_id=private.id, author_user_id=author.id,
                                   configured_recording_type="notiz"))
"""


@pytest.fixture(scope="module")
def lookup_scene(tmp_path_factory):
    root = tmp_path_factory.mktemp("ly16")
    source = support.SERVER.replace("    db.session.commit()\nserver =", SEED + "    db.session.commit()\nserver =")
    # This contract covers a directly assigned non-member: clearing the assignment must hide the row.
    source = source.replace('    db.session.add(GroupMembership(group_id=group.id, user_id=typist.id, role="member"))\n', '')
    source = source.replace('actions=("play", "edit", "release")', 'actions=("view", "play", "edit", "release")')
    with support.serve_app(root, source) as base:
        yield base, root / "v860.db"


def card(view, dictation_id):
    return view.locator(f'[data-recording-id="{dictation_id}"]')


def locate(details):
    return details.get_by_role("link", name="In Arbeitsliste anzeigen", exact=True)


def open_lookup(page, row):
    row.get_by_test_id("open-link").press("Enter")
    nav = page.get_by_test_id("clinic-dictation-nav").filter(visible=True)
    nav.get_by_test_id("clinic-dictation-link-detail").press("Enter")
    details = page.get_by_test_id("clinic-dictation-mount")
    expect(details.get_by_test_id("clinic-detail-view")).to_have_attribute("aria-busy", "false")
    return locate(details)


def target_id(page, base):
    response = page.request.get(base + RECORDINGS)
    assert response.ok
    return next(row["dictation_id"] for row in response.json()["items"] if row.get("own_title") == "Synthetisch")


def test_keyboard_lookup_and_return_preserve_worklist_context(browser, lookup_scene):
    base, _ = lookup_scene
    state = support.login(browser, base, support.ROLES["author"])
    with browser.new_context(storage_state=state, viewport={"width": 1440, "height": 900}) as context:
        page = context.new_page()
        errors, requests = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda request: requests.append((request.method, request.url)))
        target = target_id(page, base)
        first = page.request.get(base + ROWS).json()
        assert target not in {row["dictation_id"] for row in first["items"]}
        later = page.request.get(base + ROWS, params={"page": 2}).json()
        assert target in {row["dictation_id"] for row in later["items"]}

        first["items"][0]["title"] = "Synthetisch"  # A decoy must not affect exact selection.
        decoys = first["items"] + [row for row in later["items"] if row["dictation_id"] != target]

        def filtered_rows(route):
            query = parse_qs(urlsplit(route.request.url).query)
            if query.get("filter_id") != [FILTER_ID]:
                return route.fallback()
            number = int(query["page"][0])
            return route.fulfill(json={"items": decoys[20 * (number - 1):20 * number],
                                       "total": len(decoys), "page": number, "page_size": 20})

        page.route("**" + FILTERS, lambda route: route.fulfill(json={"items": [FILTER]}))
        page.route(f"**{FILTERS}/{FILTER_ID}", lambda route: route.fulfill(json=FILTER))
        page.route("**" + ROWS + "?**", filtered_rows)
        support._open_shell_view(page, base, "#/arbeitsliste")
        worklist = page.get_by_test_id("clinic-worklist-view")
        worklist.get_by_test_id("worklist-table-toggle").click()
        selection = worklist.locator("#wf-select")
        query = worklist.get_by_role("searchbox", name="Suche", exact=True)
        status = worklist.get_by_test_id("worklist-status-filter")
        selection.select_option(FILTER_ID)
        query.fill("Stimmprobe")
        query.press("Enter")
        status.select_option("open")
        next_page = worklist.get_by_role("button", name="Nächste Seite")
        expect(next_page).to_be_enabled()
        next_page.click()
        pager = worklist.get_by_role("navigation", name="Seiten")
        expect(pager).to_contain_text("Seite 2 von 2")
        expect(worklist.locator("[data-row]")).to_have_count(len(decoys) - 20)
        checkbox = worklist.locator("[data-row]").get_by_role("checkbox")
        checkbox.check()

        page.get_by_test_id("nav-recordings").click()
        recordings = page.get_by_test_id("clinic-recordings-view")
        source = card(recordings, target)
        note = recordings.locator("[data-recording-id]").filter(has_text="Synthetische Notiz")
        expect(note.get_by_test_id("recording-routing")).to_have_text("Nur für mich")
        expect(locate(note)).to_have_count(0)
        note.get_by_test_id("open-link").press("Enter")
        private = page.get_by_test_id("clinic-private-recording")
        expect(private).to_be_visible()
        expect(locate(private)).to_have_count(0)
        access = private.get_by_role("button", name="Wer hat Zugriff?", exact=True)
        text_panel = private.get_by_role("region", name="Text", exact=True)
        access.focus()
        expect(text_panel).to_be_visible()
        position = text_panel.bounding_box()
        access.press("Enter")
        dialog = private.locator("dialog.clinic-dialog:modal")
        expect(dialog).to_have_accessible_name("Wer hat Zugriff?")
        expect(dialog.get_by_text("Die Aufnahme erscheint nicht in der Arbeitsliste.", exact=False)).to_be_visible()
        expect(dialog.get_by_role("button", name="Schliessen")).to_be_focused()
        assert text_panel.bounding_box() == position
        page.keyboard.press("Escape")
        expect(dialog).to_have_count(0)
        expect(access).to_be_focused()
        private.get_by_role("button", name="Zurück zu Aufnahmen").press("Enter")
        expect(locate(source)).to_have_count(0)
        link = open_lookup(page, source)
        expect(link).to_be_visible()
        activity_tab = page.get_by_test_id("clinic-dictation-link-activity").filter(visible=True)
        activity_tab.focus()
        page.keyboard.press("Tab")
        expect(link).to_be_focused()
        assert link.bounding_box()["height"] >= 48
        requests.clear()
        page.keyboard.press("Enter")
        row = worklist.locator("[data-row]")
        expect(row).to_have_attribute("data-id", target)
        expect(row).to_be_focused()
        expect(row).to_have_role("button")
        expect(worklist.get_by_test_id("detail-panel")).to_have_count(0)
        expect(worklist.get_by_role("checkbox")).to_have_count(0)
        expect(worklist.get_by_test_id("bulk-bar")).to_have_count(0)
        expect(page.get_by_test_id("clinic-correction-view")).to_have_count(0)
        lease_or_protection = [(method, url) for method, url in requests if "/leases" in url or "/protection" in url]
        release = base + f"/api/clinic/v1/dictations/{target}/leases/release"
        assert lease_or_protection in ([], [("POST", release)])
        assert any(url.endswith(f"{ROWS}?dictation_id={target}") for _, url in requests)

        page.go_back()
        expect(link).to_be_focused()
        page.keyboard.press("Shift+Tab")
        expect(activity_tab).to_be_focused()
        page.keyboard.press("Tab")
        expect(link).to_be_focused()
        page.go_forward()
        expect(row).to_have_attribute("data-id", target)
        expect(row).to_be_focused()
        worklist.get_by_role("button", name="Alle Einträge anzeigen").click()
        expect(pager).to_contain_text("Seite 2 von 2")
        expect(selection).to_have_value(FILTER_ID)
        expect(query).to_have_value("Stimmprobe")
        expect(status).to_have_value("open")
        expect(checkbox).to_be_checked()
        expect(worklist.get_by_test_id("bulk-bar")).to_contain_text("1")
        assert not errors, errors


def test_revoked_assignment_uses_current_scope_and_network_errors_are_distinct(browser, lookup_scene):
    base, database = lookup_scene
    author = support.login(browser, base, support.ROLES["author"])
    typist = support.login(browser, base, support.ROLES["typist"])
    with browser.new_context(storage_state=typist, viewport={"width": 1280, "height": 720}) as context:
        page = context.new_page()
        [item] = page.request.get(base + RECORDINGS).json()["items"]
        target = item["dictation_id"]
        assert item["in_worklist"] is True
        support._show_recordings(page, base)
        recordings = page.get_by_test_id("clinic-recordings-view")
        link = open_lookup(page, card(recordings, target))
        expect(link).to_be_visible()
        exact_url = base + ROWS + "?dictation_id=" + target
        page.route(exact_url, lambda route: route.abort())
        link.press("Enter")
        worklist = page.get_by_test_id("clinic-worklist-view")
        expect(worklist.get_by_test_id("load-error")).to_be_visible()
        expect(worklist.get_by_text("Dieses Diktat ist in Ihrer Arbeitsliste nicht verfügbar.")).to_have_count(0)
        page.unroute(exact_url)
        page.go_back()
        expect(link).to_be_focused()

        # A later answer from the server cannot pull focus back after leaving the view.
        held = []
        page.route(exact_url, lambda route: held.append(route))
        with page.expect_request(exact_url):
            link.press("Enter")
        expect(worklist.get_by_test_id("loading-state")).to_be_visible()
        page.go_back()
        expect(link).to_be_focused()
        held.pop().fulfill(response=page.request.get(exact_url))
        expect(worklist).to_have_count(0)
        expect(link).to_be_focused()
        page.unroute(exact_url)

        # Change the assignment in the isolated fixture between the render and click.
        with sqlite3.connect(database) as conn:
            changed = conn.execute("UPDATE clinic_workflow_dictation SET assignee_user_id = NULL WHERE id = ?", (target,))
            assert changed.rowcount == 1
        with page.expect_response(exact_url) as fetched:
            link.press("Enter")
        assert fetched.value.status == 404
        expect(worklist.get_by_role("status").filter(has_text="Dieses Diktat ist in Ihrer Arbeitsliste nicht verfügbar.")).to_be_visible()
        expect(worklist.locator("[data-row]")).to_have_count(0)
        expect(page.get_by_test_id("clinic-correction-view")).to_have_count(0)
        with browser.new_context(storage_state=author) as owner:
            assert owner.request.get(exact_url).ok


def capture(page, stem):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    if directory := os.environ.get("LY16_ARTIFACTS"):
        out = Path(directory)
        out.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=out / f"{stem}.png", animations="disabled")
        static = os.path.relpath(support.ROOT / "static", out)
        html = page.evaluate("""staticPath => {
            const root = document.documentElement.cloneNode(true);
            root.querySelectorAll('script, [name*=csrf]').forEach(node => node.remove());
            for (const node of root.querySelectorAll('link[href], img[src]')) {
                const attribute = node.tagName === 'LINK' ? 'href' : 'src';
                const url = new URL(node.getAttribute(attribute), location.href);
                if (url.origin === location.origin && url.pathname.startsWith('/static/')) {
                    node.setAttribute(attribute, staticPath + url.pathname.slice(7));
                }
            }
            return '<!doctype html>' + root.outerHTML;
        }""", static)
        (out / f"{stem}.html").write_text(html, encoding="utf-8")


@pytest.mark.parametrize("size", ("1440x900", "1280x720", "390x844", "820x1180"))
@pytest.mark.parametrize("theme", support.THEMES)
def test_recordings_worklist_layout(browser, app_base, role_states, size, theme):
    with browser.new_context(storage_state=role_states["author"], **support.recorder_context_options(size),
                             **support.theme_context_options(theme)) as context:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        stem = f"{size}-{theme}"
        if size in support.MOBILE_VIEWPORTS:
            for fragment in ("aufnahmen", "arbeitsliste"):
                support._open_shell_view(page, app_base, "#/" + fragment)
                expect(page.get_by_role("heading", name="Diese Seite ist nur am Computer verfügbar.")).to_be_visible()
                expect(locate(page)).to_have_count(0)
                capture(page, f"{fragment}-recorder-only-{stem}")
            assert not errors, errors
            return

        target = target_id(page, app_base)
        exact_url = app_base + ROWS + "?dictation_id=" + target
        support._show_recordings(page, app_base)
        expect(page.locator("html.dark")).to_have_count(int(theme == "dark"))
        recordings = page.get_by_test_id("clinic-recordings-view")
        source = card(recordings, target)
        row = source.get_by_test_id("open-link")
        row.focus()
        expect(row).to_be_focused()
        capture(page, f"aufnahmen-rows-{stem}")
        link = open_lookup(page, source)
        link.focus()
        page.keyboard.press("Shift+Tab")
        page.keyboard.press("Tab")
        expect(link).to_be_focused()
        expect(link).to_be_in_viewport(ratio=1)
        assert link.evaluate("(el) => getComputedStyle(el).outlineStyle !== 'none'")
        assert link.evaluate("(el) => getComputedStyle(el).whiteSpace === 'nowrap' && el.scrollWidth <= el.clientWidth")
        capture(page, f"diktatdetails-{stem}")
        link.press("Enter")
        worklist = page.get_by_test_id("clinic-worklist-view")
        expect(worklist.locator("[data-row]")).to_be_focused()
        capture(page, f"arbeitsliste-rows-{stem}")
        page.route(exact_url, lambda route: route.fulfill(status=404, json={"code": "NOT_FOUND"}))
        worklist.get_by_test_id("refresh-button").click()
        expect(worklist.get_by_test_id("empty-state")).to_be_visible()
        expect(worklist.locator("[data-row]")).to_have_count(0)
        capture(page, f"arbeitsliste-empty-{stem}")
        page.route("**" + RECORDINGS + "?**", lambda route: route.fulfill(json={"items": []}))
        worklist.get_by_role("button", name="Zurück zu Aufnahmen").click()
        expect(recordings.get_by_test_id("empty-state")).to_be_visible()
        capture(page, f"aufnahmen-empty-{stem}")
        assert not errors, errors
