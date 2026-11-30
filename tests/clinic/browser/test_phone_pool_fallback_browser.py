"""FX-PHONE-FALLBACK: a phone report without a stored default goes to the author-pool route.

Without any route the phone keeps the report as a draft and the hint stays until the author taps
«Weitere Aufnahme starten» (persona finding B3).
"""

import os

import pytest
from playwright.sync_api import expect

import v8_browser_support as support

NO_ROUTE_SEED = """
    db.session.query(ClinicPoolRoute).delete()
    db.session.commit()
"""


def _serve(tmp_path, seed=""):
    return support.serve_app(tmp_path, support.SERVER.replace("server = make_server", seed + "server = make_server"))


def _capture_browser(browser):
    return browser.browser_type.launch(
        executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
        args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])


def _record(page):
    page.get_by_role("group", name="Automatisch in Text umwandeln?", exact=True) \
        .get_by_role("radio", name="Nein", exact=True).check()
    page.get_by_test_id("rec-begin").click()
    expect(page.get_by_test_id("rec-pause")).to_be_visible()
    page.wait_for_function("document.querySelector('[data-testid=elapsed]').textContent !== '00:00'")


def _open_recorder(capture, base, size, theme):
    state = support.login(capture, base, support.ROLES["author"])
    options = {**support.recorder_context_options(size), **support.theme_context_options(theme)}
    context = capture.new_context(storage_state=state, **options)
    context.add_init_script(support.theme_init_script(theme))
    page = context.new_page()
    page.goto(base + "/#/neu")
    support._wait_loading_overlay_gone(page)
    return context, page


@pytest.mark.parametrize("theme", support.THEMES)
def test_phone_without_default_sends_to_pool_route(browser, tmp_path, theme):
    with _serve(tmp_path) as base, _capture_browser(browser) as capture:
        context, page = _open_recorder(capture, base, "390x844", theme)
        with context:
            expect(page.get_by_text("Geht nach dem Speichern automatisch an: Schreibdienst V860", exact=True)) \
                .to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
            support.capture_recorder_only(page, f"pool-ready-390x844-{theme}")
            _record(page)
            with (
                page.expect_response(base + "/upload") as saved,
                page.expect_response(lambda response: response.url.endswith("/send")) as receipt,
            ):
                page.get_by_test_id("rec-stop").click()
            assert saved.value.status == 202, saved.value.text()
            assert receipt.value.status == 200, receipt.value.text()
            assert receipt.value.json()["status"] == "zu_schreiben"
            expect(page.get_by_test_id("saved-routing")).to_have_text("Beim Sekretariat eingegangen")
            support.capture_recorder_only(page, f"pool-sent-390x844-{theme}")


@pytest.mark.parametrize("theme", support.THEMES)
def test_phone_without_route_keeps_draft_hint_until_tapped(browser, tmp_path, theme):
    with _serve(tmp_path, NO_ROUTE_SEED) as base, _capture_browser(browser) as capture:
        context, page = _open_recorder(capture, base, "390x844", theme)
        with context:
            expect(page.get_by_text(
                "Kein Sekretariat hinterlegt – wird nur als Entwurf gespeichert. Nichts wird gesendet.", exact=True,
            )).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
            support.capture_recorder_only(page, f"noroute-ready-390x844-{theme}")
            sends = []
            page.on("request", lambda req: sends.append(req.url) if req.url.endswith("/send") else None)
            _record(page)
            with page.expect_response(base + "/upload") as saved:
                page.get_by_test_id("rec-stop").click()
            assert saved.value.status == 202, saved.value.text()
            hint = page.get_by_text("Noch nicht gesendet: kein Sekretariat hinterlegt.", exact=True)
            expect(hint).to_be_visible()
            page.wait_for_timeout(4500)  # longer than the 3 s auto-return of sent reports
            expect(hint).to_be_visible()
            another = page.get_by_test_id("another")
            expect(another).to_be_enabled()
            assert another.bounding_box()["height"] >= 48
            support.capture_recorder_only(page, f"noroute-held-390x844-{theme}")
            another.click()
            expect(hint).to_have_count(0)
            expect(page.get_by_test_id("rec-begin")).to_be_visible()
            assert sends == []


# C8-M38, owner Q-PC-AUTOSEND: on the PC a Bericht behaves like on the phone (was: no destination
# hint on the desktop, sending in the editor). The result stays until «Weitere Aufnahme starten».
@pytest.mark.parametrize("size", ("1440x900", "1280x720"))
@pytest.mark.parametrize("theme", support.THEMES)
def test_desktop_report_sends_automatically_and_stays(browser, tmp_path, size, theme):
    with _serve(tmp_path) as base, _capture_browser(browser) as capture:
        context, page = _open_recorder(capture, base, size, theme)
        with context:
            expect(page.get_by_test_id("rec-begin")).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
            expect(page.get_by_text("Geht nach dem Speichern automatisch an: Schreibdienst V860", exact=True)) \
                .to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
            support.capture_recorder_only(page, f"desktop-ready-{size}-{theme}")
            _record(page)
            with (
                page.expect_response(base + "/upload") as saved,
                page.expect_response(lambda response: response.url.endswith("/send")) as receipt,
            ):
                page.get_by_test_id("rec-stop").click()
            assert saved.value.status == 202, saved.value.text()
            assert receipt.value.status == 200, receipt.value.text()
            assert receipt.value.json()["status"] == "zu_schreiben"
            routing = page.get_by_test_id("saved-routing")
            expect(routing).to_have_text("Beim Sekretariat eingegangen")
            page.wait_for_timeout(4500)  # longer than the former 3 s auto-return and 1.5 s editor jump
            expect(routing).to_have_text("Beim Sekretariat eingegangen")
            another = page.get_by_test_id("another")
            expect(another).to_be_enabled()
            assert another.bounding_box()["height"] >= 48
            support.capture_recorder_only(page, f"desktop-sent-{size}-{theme}")
            another.click()
            expect(page.get_by_test_id("rec-begin")).to_be_visible()
