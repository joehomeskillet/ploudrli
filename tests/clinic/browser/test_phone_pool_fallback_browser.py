"""FX-PHONE-FALLBACK: a phone report without a stored default goes to the author-pool route.

Without any route the phone keeps the report as a draft and the hint stays until the author taps
«Weitere Aufnahme vorbereiten» (persona finding B3).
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
        args=["--no-sandbox", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])


def _record(page):
    page.get_by_role("group", name="Automatisch in Text umwandeln?", exact=True) \
        .get_by_role("radio", name="Nein", exact=True).check()
    page.get_by_test_id("rec-begin").click()
    expect(page.get_by_test_id("rec-pause")).to_be_visible()
    page.wait_for_function("document.querySelector('[data-testid=elapsed]').textContent !== '00:00'")


def _open_recorder(capture, base, size, theme):
    state = support.login(capture, base, support.ROLES["author"])
    options = support.recorder_context_options("320x568" if size == "320x640" else size)
    if size == "320x640":
        options["viewport"]["height"] = 640
    options.update(support.theme_context_options(theme))
    context = capture.new_context(storage_state=state, **options)
    context.add_init_script(support.theme_init_script(theme))
    page = context.new_page()
    context.add_init_script("Object.defineProperty(navigator, 'hid', { value: undefined })")
    page.goto(base + "/#/neu")
    support._wait_loading_overlay_gone(page)
    return context, page


@pytest.mark.parametrize("size,root_px", [("390x844", 16), ("390x844", 32), ("320x640", 16), ("1440x900", 16)])
def test_recorder_settings_dialogs_open_from_secondary_buttons(browser, tmp_path, size, root_px):
    with _serve(tmp_path) as base, _capture_browser(browser) as capture:
        context, page = _open_recorder(capture, base, size, "light")
        with context:
            page.add_style_tag(content=f"html {{ font-size: {root_px}px !important; }}")
            for name in ("Weitere Einstellungen", "Mikrofon wechseln", "Aufnahmeeinstellungen"):
                if name == "Mikrofon wechseln":
                    _record(page)
                toggle = page.locator('button[aria-haspopup="dialog"]').filter(has_text=name)
                toggle.scroll_into_view_if_needed()
                assert toggle.bounding_box()["height"] >= 48
                assert toggle.evaluate("""el => {
                    const s = getComputedStyle(el), r = el.getBoundingClientRect();
                    return parseFloat(s.borderTopWidth) >= 1 && s.borderTopStyle === 'solid'
                        && r.left >= 0 && r.right <= innerWidth && el.scrollWidth <= el.clientWidth;
                }""")
                main = page.get_by_test_id("rec-begin" if name == "Weitere Einstellungen" else "rec-stop")
                before = main.bounding_box()
                toggle.press("Enter")
                modal = page.locator("dialog.clinic-dialog:modal")
                expect(modal).to_have_accessible_name(name)
                expect(modal.get_by_role("button", name="Schliessen")).to_be_focused()
                assert main.bounding_box() == before
                page.keyboard.press("Escape")
                expect(modal).to_have_count(0)
                assert toggle.evaluate("""el => el.matches(':focus-visible')
                    && parseFloat(getComputedStyle(el).outlineWidth) >= 2""")
                if name != "Mikrofon wechseln":
                    phase = "ready" if name == "Weitere Einstellungen" else "active"
                    support.capture_recorder_only(page, f"settings-{phase}-{size}-{root_px}")


@pytest.mark.parametrize("size,root_px", [("390x844", 16), ("390x844", 32), ("320x640", 16), ("320x640", 32), ("1440x900", 16)])
def test_saved_summary_scrolls_before_next_recording(browser, tmp_path, size, root_px):
    last_line = "Letzte Zeile der synthetischen Zusammenfassung."
    paragraphs = "\n\n".join(
        f"Absatz {number}. Die Gruppe besprach den Ablauf der nächsten Sitzung."
        for number in range(1, 11)
    )
    summary = f"### Gespräch\n\n{paragraphs}\n\n{last_line}"
    with _serve(tmp_path) as base, _capture_browser(browser) as capture:
        context, page = _open_recorder(capture, base, size, "light")
        with context:
            page.add_style_tag(content=f"html {{ font-size: {root_px}px !important; }}")
            page.route("**/dictations/*/summary", lambda route: route.fulfill(json={
                "status": "ready", "text": summary, "may_generate": False,
            }))
            _record(page)
            page.get_by_test_id("rec-stop").click()
            card = page.get_by_test_id("saved-summary")
            expect(card.get_by_role("heading", name="Gespräch")).to_be_visible()
            another = page.get_by_test_id("another")
            expect(another).to_have_accessible_name("Weitere Aufnahme vorbereiten")
            expect(another).to_be_enabled()

            first = card.get_by_text("Absatz 1.", exact=False)
            first.scroll_into_view_if_needed()
            expect(first).to_be_in_viewport()
            assert first.evaluate("el => parseFloat(getComputedStyle(el).fontSize)") == root_px * .875
            summary_box = card.bounding_box()
            assert summary_box["y"] + summary_box["height"] <= another.bounding_box()["y"]
            assert card.evaluate("el => el.scrollWidth === el.clientWidth && el.getBoundingClientRect().right <= innerWidth")
            support.capture_recorder_only(page, f"handy-summary-{size}-{root_px}-start")

            final = card.get_by_text(last_line, exact=True)
            final.scroll_into_view_if_needed()
            expect(final).to_be_in_viewport(ratio=1)
            if size == "320x640" and root_px == 32:
                support.capture_recorder_only(page, "handy-summary-320x640-32-last-line")
            another.scroll_into_view_if_needed()
            expect(another).to_be_in_viewport(ratio=1)
            support.capture_recorder_only(page, f"handy-summary-{size}-{root_px}-end")
            assert another.bounding_box()["height"] >= 48
            another.press("Tab")
            another.focus()
            assert another.evaluate("el => getComputedStyle(el).outlineStyle !== 'none'")
            another.click()
            begin = page.get_by_test_id("rec-begin")
            expect(begin).to_be_enabled()
            expect(begin).to_have_accessible_name("Aufnahme starten")


@pytest.mark.parametrize("summary", [None, "### Anlass\n\nSynthetischer Termin."], ids=["empty", "partial"])
def test_saved_screen_with_empty_or_partial_summary(browser, tmp_path, summary):
    with _serve(tmp_path) as base, _capture_browser(browser) as capture:
        context, page = _open_recorder(capture, base, "390x844", "light")
        with context:
            page.add_style_tag(content="html { font-size: 32px !important; }")
            page.route("**/dictations/*/summary", lambda route: route.fulfill(json={
                "status": "ready" if summary else "empty", "text": summary, "may_generate": False,
            }))
            _record(page)
            with page.expect_response(lambda res: res.url.endswith("/summary")):
                page.get_by_test_id("rec-stop").click()
            card = page.get_by_test_id("saved-summary")
            if summary:
                expect(card.get_by_text("Synthetischer Termin.")).to_be_visible()
            else:
                expect(card).to_have_count(0)
            another = page.get_by_test_id("another")
            expect(another).to_be_enabled()
            another.scroll_into_view_if_needed()
            support.capture_recorder_only(page, f"handy-summary-390x844-32-{'partial' if summary else 'empty'}")
            another.click()
            expect(page.get_by_test_id("rec-begin")).to_be_enabled()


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
            expect(page.get_by_test_id("saved-routing")).to_have_text("Noch nicht gesendet: kein Sekretariat hinterlegt.")
            expect(page.get_by_text("Versand ans Sekretariat ausstehend", exact=True)).to_have_count(0)
            page.wait_for_timeout(4500)  # longer than the 3 s auto-return of sent reports
            expect(hint).to_be_visible()
            another = page.get_by_test_id("another")
            expect(another).to_be_enabled()
            assert another.bounding_box()["height"] >= 48
            support.capture_recorder_only(page, f"noroute-held-390x844-{theme}")
            another.click()
            expect(hint).to_have_count(0)
            expect(page.get_by_test_id("rec-begin")).to_be_visible()
            page.get_by_role("button", name="Zu meinen offenen Aufnahmen").click()
            row = page.locator(f'[data-draft-id="{saved.value.json()["dictation_id"]}"]')
            opener = row.get_by_role("button", name="Aufnahme öffnen", exact=True)
            expect(opener).to_be_visible()
            expect(row.get_by_role("button", name="Senden", exact=True)).to_have_count(0)
            support.capture_recorder_only(page, f"noroute-list-390x844-{theme}")
            opener.click()
            expect(page.get_by_role("heading", name="Aufnahme beendet", exact=True)).to_be_visible()
            expect(page.get_by_text("Kein Sekretariat hinterlegt. Die Aufnahme bleibt als Entwurf gespeichert.")).to_be_visible()
            expect(page.get_by_test_id("confirm-send")).to_have_count(0)
            support.capture_recorder_only(page, f"noroute-open-390x844-{theme}")
            assert sends == []


# C8-M38, owner Q-PC-AUTOSEND: on the PC a Bericht behaves like on the phone (was: no destination
# hint on the desktop, sending in the editor). The result stays until «Weitere Aufnahme vorbereiten».
@pytest.mark.parametrize("size", ("1440x900", "1280x720"))
@pytest.mark.parametrize("theme", support.THEMES)
def test_desktop_report_sends_automatically_and_stays(browser, tmp_path, size, theme):
    with _serve(tmp_path) as base, _capture_browser(browser) as capture:
        context, page = _open_recorder(capture, base, size, theme)
        with context:
            expect(page.get_by_test_id("rec-begin")).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
            expect(page.get_by_test_id("handmic-status")).to_contain_text("Verwenden Sie die Tastatur.")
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
