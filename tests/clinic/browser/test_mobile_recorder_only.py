"""Display policy and synthetic recording flow at phone and touch-tablet widths."""

import os

import pytest
from playwright.sync_api import expect

import v8_browser_support as support


HINT = "Diese Seite ist nur am Computer verfügbar."
HOME = "Meine offenen Aufnahmen"


def assert_symbol_button(button, name, icon_selector, visible_text=""):
    expect(button).to_have_accessible_name(name)
    icon = button.locator(icon_selector)
    expect(icon).to_be_visible()
    if icon_selector.startswith("i."):
        assert icon.evaluate("""async el => {
            await document.fonts.ready;
            const style = getComputedStyle(el, '::before');
            return style.fontFamily.includes('Font Awesome') && !['', 'none', 'normal'].includes(style.content)
                && document.fonts.check(style.fontWeight + ' ' + style.fontSize + ' ' + style.fontFamily);
        }""")
    expect(button).to_have_text(visible_text, use_inner_text=True)
    bounds = button.bounding_box()
    assert bounds and min(bounds["height"], bounds["width"]) >= 48


def assert_zoom_symbol(button, name, icon, text, expected_font, check_focus=False):
    assert_symbol_button(button, name, icon, text)
    button.scroll_into_view_if_needed()
    box = button.evaluate("""el => {
        const r = el.getBoundingClientRect(), texts = [], w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
        for (let n; (n = w.nextNode());) if (n.nodeValue?.trim()) {
            const range = document.createRange(); range.selectNodeContents(n);
            for (const p of range.getClientRects()) texts.push([p.left, p.right, p.top, p.bottom]);
        }
        return {font: parseFloat(getComputedStyle(el).fontSize), x: r.x, y: r.y, right: r.right, bottom: r.bottom,
                iw: innerWidth, sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth), texts};
    }""")
    assert box["x"] >= -1 and box["right"] <= box["iw"] + 1 and box["sw"] <= box["iw"] + 1, box
    assert abs(box["font"] - expected_font) < 0.75 and all(
        l >= box["x"] - 1 and r <= box["right"] + 1 and t >= box["y"] - 1 and b <= box["bottom"] + 1
        for l, r, t, b in box["texts"]), box
    if check_focus:
        button.evaluate("el => el.focus({focusVisible: true})")
        expect(button).to_be_focused()
        ring = button.evaluate("el => [el.matches(':focus-visible'), getComputedStyle(el).outlineStyle, parseFloat(getComputedStyle(el).outlineWidth) || 0]")
        assert ring[0] and ring[1] not in ("none", "hidden") and ring[2] >= 2, ring


def test_document_symbols_restore_keyboard_focus(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["author"], **context_options("390x844")) as context:
        page = context.new_page()
        page.goto(app_base + "/#/aufnahme")
        opener = page.get_by_role("button", name="Gespeichertes Dokument öffnen")
        opener.press("Enter")
        close = page.get_by_role("button", name="Auswahl schliessen")
        assert_symbol_button(close, "Auswahl schliessen", "i[data-clinic-icon=close][aria-hidden=true]", "Schliessen")
        choice = page.locator("[data-document-for]").first
        choice.press("Enter")
        back = page.get_by_role("button", name="Zurück zur Auswahl")
        assert_symbol_button(back, "Zurück zur Auswahl", "i[data-clinic-icon=back][aria-hidden=true]")
        back.press("Enter")
        expect(choice).to_be_focused()
        close.press("Space")
        expect(opener).to_be_focused()
        assert opener.evaluate("el => getComputedStyle(el).outlineStyle") != "none"


DESKTOP_ROUTES = (
    "/#/aufnahmen", "/#/arbeitsliste", "/#/ressourcen", "/#/diktat", "/#/diktat/details",
    "/#/diktat/00000000-0000-4000-8000-000000000001",
    "/#/diktat/pruefen", "/#/diktat/ausgabe", "/#/diktat/verarbeitung", "/#/diktat/verlauf",
    "/#/live", "/#/archiv", "/#/import", "/#/einstellungen", "/#/offline", "/#/unbekannt",
    "/#/verwaltung/schreibkraefte-pools", "/#/verwaltung/diktierende", "/#/verwaltung/benutzer",
    "/#/verwaltung/wortschatz", "/#/verwaltung/befehle-vorlagen", "/#/verwaltung/sprachprofile",
    "/#/verwaltung/import", "/#/verwaltung/verarbeitung", "/#/verwaltung/aktivitaet",
    "/admin", "/admin#/schreibkraefte-pools", "/admin#/diktierende", "/admin#/benutzer",
    "/admin#/wortschatz", "/admin#/befehle-vorlagen", "/admin#/sprachprofile", "/admin#/vorgaben",
    "/admin#/import", "/admin#/verarbeitung", "/admin#/aktivitaet", "/admin#/verzeichnis",
    "/admin#/system/audit", "/admin#/system/statistik", "/admin#/system/einstellungen", "/admin#/system/modelle",
    "/account", "/group-management",
)


def context_options(size, theme="light"):
    return {**support.recorder_context_options(size), **support.theme_context_options(theme)}


@pytest.fixture
def mobile_send_server(tmp_path):
    seed = """
    from src.clinic import recipient_defaults
    recipient_defaults.set_default(author.id, 'staff_pool', target_ids=[staff.id],
                                   actor_id=author.id, expected_version=0)
"""
    source = support.SERVER.replace("server = make_server", seed + "server = make_server")
    with support.serve_app(tmp_path, source) as base:
        yield base


@pytest.mark.parametrize("path", DESKTOP_ROUTES)
@pytest.mark.parametrize("size", ("390x844", "820x1180"))
def test_desktop_only_path(browser, app_base, role_states, path, size):
    role = "lead" if path == "/group-management" else "admin"
    with browser.new_context(storage_state=role_states[role], **context_options(size)) as context:
        page = context.new_page()
        response = page.goto(app_base + path)
        if path == "/group-management":
            assert response.status == 200 and page.url == app_base + path
        expect(page.get_by_role("heading", name=HINT, exact=True)).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        back = page.get_by_role("link", name="Zur Aufnahme", exact=True)
        expect(back).to_be_visible()
        assert back.bounding_box()["height"] >= 48
        expect(page.get_by_role("navigation")).to_have_count(0)
        back.click()
        expect(page).to_have_url(app_base + "/#/aufnahme", timeout=support.SHOW_TIMEOUT_MS)
        expect(page.get_by_role("heading", name=HOME, exact=True)).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)


@pytest.mark.parametrize("size", support.MOBILE_VIEWPORTS)
@pytest.mark.parametrize("path", ("/admin", "/group-management"))
def test_forbidden_admin_path_keeps_mobile_hint_and_json_denial(browser, app_base, role_states, size, path):
    with browser.new_context(storage_state=role_states["author"], **context_options(size)) as context:
        page = context.new_page()
        assert page.goto(app_base + path).status == 403
        expect(page.get_by_role("heading", name=HINT, exact=True)).to_be_visible()
        expect(page.get_by_role("link", name="Zur Aufnahme", exact=True)).to_be_visible()
        refusal = context.request.get(app_base + path, headers={"Accept": "application/json"})
        assert refusal.status == 403
        assert refusal.json()["code"] == "forbidden"


@pytest.mark.parametrize("role", tuple(support.ROLES))
@pytest.mark.parametrize("size", ("390x844", "820x1180"))
def test_mobile_home_for_all_roles(browser, app_base, size, role):
    # This test signs out. Use its own session so shared role state stays valid.
    state = support.login(browser, app_base, support.ROLES[role])
    with browser.new_context(storage_state=state, **context_options(size)) as context:
        page = context.new_page()
        page.goto(app_base)
        expect(page.get_by_role("heading", name=HOME, exact=True)).to_be_visible()
        expect(page.get_by_role("button", name="Neue Aufnahme", exact=True)).to_be_visible()
        expect(page.get_by_role("navigation")).to_have_count(0)
        expect(page.get_by_text("Anamnese Husten seit drei Tagen.")).to_have_count(0)
        page.get_by_label("Benutzermenü", exact=True).click()
        expect(page.get_by_role("button", name="Abmelden", exact=True)).to_be_visible()
        expect(page.get_by_role("link")).to_have_count(0)
        page.get_by_role("button", name="Abmelden", exact=True).click()
        expect(page).to_have_url(app_base + "/login")


@pytest.mark.parametrize("size", support.MOBILE_VIEWPORTS)
def test_recorder_replaces_open_recordings_panel(browser, app_base, role_states, size):
    with browser.new_context(storage_state=role_states["author"], **context_options(size)) as context:
        page = context.new_page()
        page.goto(app_base)
        new = page.get_by_role("button", name="Neue Aufnahme", exact=True)
        new.click()
        expect(page).to_have_url(app_base + "/#/neu")
        recorder = page.get_by_test_id("clinic-recording-view")
        for reload in (False, True):
            if reload:
                page.reload()
            expect(recorder.get_by_role("button", name="Aufnahme starten", exact=True)).to_be_visible()
            expect(recorder.get_by_test_id("author")).to_have_count(0)
            shell = page.locator("[data-clinic-shell-view]:visible")
            expect(shell).to_have_count(1)
            expect(shell.get_by_test_id("clinic-recording-view")).to_be_visible()
            expect(new).to_have_count(0)
            expect(page.get_by_role("navigation")).to_have_count(0)
            expect(page.get_by_test_id("clinic-recorder-header")).to_be_visible()
        page.get_by_role("button", name="Zu meinen offenen Aufnahmen").click()
        expect(page.get_by_role("heading", name=HOME, exact=True)).to_be_visible()
        expect(new).to_be_visible()


@pytest.mark.parametrize("size", ("390x844", "820x1180"))
@pytest.mark.parametrize("theme", support.THEMES)
def test_pause_leave_resume_and_send(browser, mobile_send_server, size, theme):
    app_base = mobile_send_server
    with browser.browser_type.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
                                    args=["--no-sandbox", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]) as capture_browser:
        state = support.login(capture_browser, app_base, support.ROLES["author"])
        with capture_browser.new_context(storage_state=state, **context_options(size, theme)) as context:
            context.add_init_script(support.theme_init_script(theme))
            context.add_init_script("Object.defineProperty(navigator, 'hid', { value: undefined })")
            page = context.new_page()
            page.goto(app_base)
            support._wait_loading_overlay_gone(page)
            expect(page.get_by_text("Keine offenen Aufnahmen.", exact=True)).to_be_visible()
            support.capture_recorder_only(page, f"home-empty-{size}-{theme}")
            page.get_by_role("button", name="Neue Aufnahme").click()
            expect(page.get_by_test_id("rec-start").get_by_role("radio")).to_be_checked()
            expect(page.get_by_test_id("rec-start")).to_contain_text("geht ans Sekretariat")
            start = page.get_by_test_id("rec-begin")
            expect(start).to_be_enabled()
            expect(page.get_by_test_id("handmic-status")).to_have_count(0)
            home = page.get_by_role("button", name="Aufnahmen – Zu meinen offenen Aufnahmen", exact=True)
            assert_symbol_button(home, "Aufnahmen – Zu meinen offenen Aufnahmen", "i[data-clinic-icon=back][aria-hidden=true]", "Aufnahmen")
            destination = page.get_by_text("Geht nach dem Speichern automatisch an: Schreibdienst V860", exact=True)
            expect(destination).to_be_visible()
            support.capture_recorder_only(page, f"recorder-ready-{size}-{theme}")
            recognition = page.get_by_role("group", name="Automatisch in Text umwandeln?", exact=True)
            recognition.get_by_role("radio", name="Nein", exact=True).check()
            expect(page.get_by_test_id("mode-file")).to_have_count(0)
            expect(page.get_by_test_id("rec-stop")).to_have_count(0)
            start.click()
            pause = page.get_by_test_id("rec-pause")
            expect(pause).to_be_visible()
            expect(page.get_by_role("heading", name="Aufnahme läuft")).to_be_visible()
            expect(page.get_by_test_id("handmic-status")).to_have_count(0)
            expect(page.get_by_text("Aufnahmedauer", exact=True)).to_be_visible()
            assert_symbol_button(pause, "Pause", "svg[aria-hidden=true][focusable=false]", "Pause")
            expect(page.get_by_test_id("rec-stop")).to_have_text("Beenden und senden")
            page.wait_for_function("document.querySelector('[data-testid=elapsed]').textContent !== '00:00'")
            pause.click()
            expect(page.get_by_role("heading", name="Aufnahme pausiert")).to_be_visible()
            expect(page.get_by_test_id("rec-resume")).to_have_text("Fortsetzen")
            page.get_by_role("button", name="Zu meinen offenen Aufnahmen").click()
            row = page.get_by_role("listitem").filter(has_text="Aufnahme auf diesem Gerät")
            expect(row).to_be_visible()
            expect(page.get_by_role("button", name="Neue Aufnahme", exact=True)).to_be_disabled()
            expect(page.get_by_text("Zuerst die offene Aufnahme unten fertigstellen.", exact=True)).to_be_visible()
            expect(page.get_by_test_id("open-take-facts")).to_contain_text("Dauer")
            expect(page.get_by_text("Offene Aufnahmen werden geladen …")).to_have_count(0)
            support.capture_recorder_only(page, f"home-paused-{size}-{theme}")
            row.get_by_role("button", name="Weiter aufnehmen").click()
            expect(pause).to_be_visible()
            support.capture_recorder_only(page, f"recorder-active-{size}-{theme}")
            with (
                page.expect_response(app_base + "/upload") as saved,
                page.expect_response(lambda response: response.url.endswith("/send")) as receipt,
            ):
                page.get_by_test_id("rec-stop").click()
            assert saved.value.status == 202, saved.value.text()
            did = saved.value.json()["dictation_id"]
            assert receipt.value.url.endswith(f"/dictations/{did}/send")
            assert receipt.value.status == 200, receipt.value.text()
            confirmed = receipt.value.json()
            assert confirmed["status"] == "zu_schreiben"
            assert confirmed["routing_target"]["label"] == "Schreibdienst V860"
            expect(page.get_by_role("heading", name="Aufnahme gespeichert", exact=True)).to_be_visible()
            target = page.get_by_test_id("saved-routing")
            expect(target).to_be_visible()
            expect(target).to_have_text("Beim Sekretariat eingegangen")
            expect(page.get_by_test_id("saved-destination")).to_have_text("Versandziel: Schreibdienst V860")
            expect(page.get_by_test_id("rec-send")).to_have_count(0)
            expect(page.get_by_test_id("open-created")).to_have_count(0)
            expect(page.get_by_test_id("clinic-correction-view")).to_have_count(0)
            support.capture_recorder_only(page, f"recorder-sent-{size}-{theme}")


@pytest.mark.parametrize("size", support.MOBILE_VIEWPORTS)
def test_private_recording_can_resume_without_forwarding(browser, tmp_path, size):
    # Saving a private recording persists it in the author's list.
    with support.serve_app(tmp_path, support.SERVER) as app_base, browser.browser_type.launch(
        executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
        args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"],
    ) as capture_browser:
        state = support.login(capture_browser, app_base, support.ROLES["author"])
        with capture_browser.new_context(storage_state=state, **context_options(size)) as context:
            page = context.new_page()
            page.goto(app_base + "/#/neu")
            page.get_by_test_id("rec-start-notiz").click()
            expect(page.get_by_test_id("rec-start-notiz").get_by_role("radio")).to_be_checked()
            page.get_by_test_id("rec-begin").click()
            pause = page.get_by_test_id("rec-pause")
            expect(pause).to_be_visible()
            page.wait_for_function("document.querySelector('[data-testid=elapsed]').textContent !== '00:00'")
            pause.click()
            page.get_by_role("button", name="Zu meinen offenen Aufnahmen").click()
            row = page.get_by_role("listitem").filter(has_text="Aufnahme auf diesem Gerät")
            expect(row.get_by_role("button", name="Senden", exact=True)).to_have_count(0)
            row.get_by_role("button", name="Weiter aufnehmen").click()
            expect(pause).to_be_visible()
            sends = []
            page.on("request", lambda req: sends.append(req.url) if req.url.endswith("/send") else None)
            expect(page.get_by_test_id("rec-stop")).to_have_text("Beenden und speichern")
            with page.expect_response(app_base + "/upload") as saved:
                page.get_by_test_id("rec-stop").click()
            assert saved.value.status == 202, saved.value.text()
            did = saved.value.json()["dictation_id"]
            assert saved.value.json()["recording_type"] == "notiz"
            expect(page.get_by_role("heading", name="Aufnahme gespeichert", exact=True)).to_be_visible()
            private_saved = page.get_by_test_id("saved-routing")
            expect(private_saved).to_be_visible()
            expect(private_saved).to_have_text("Nur für mich sichtbar · nicht gesendet")
            expect(page.get_by_test_id("submit-draft")).to_have_count(0)
            page.get_by_role("button", name="Zu meinen offenen Aufnahmen").click()
            expect(page.get_by_role("heading", name=HOME, exact=True)).to_be_visible()
            expect(row).to_have_count(0)
            saved_row = page.locator(f'[data-draft-id="{did}"]')
            expect(saved_row).to_be_visible()
            expect(page.get_by_role("heading", name="Zuletzt gespeichert", exact=True)).to_be_visible()
            expect(saved_row.get_by_test_id("recording-type")).to_have_text("Persönliche Notizen")
            expect(saved_row.get_by_role("button", name="Senden", exact=True)).to_have_count(0)
            assert sends == []


@pytest.mark.parametrize("size", ("1440x900", "1280x720", "820x1180"))
def test_fine_pointer_keeps_desktop_shell(browser, app_base, role_states, size):
    width, height = support.RECORDER_VIEWPORTS[size]
    with browser.new_context(storage_state=role_states["author"], viewport=dict(width=width, height=height)) as context:
        page = context.new_page()
        support._open_shell_view(page, app_base, "#/arbeitsliste")
        expect(page.get_by_test_id("clinic-primary-nav")).to_be_visible()
        expect(page.get_by_role("heading", name=HINT, exact=True)).to_have_count(0)
        page.set_viewport_size(dict(width=767, height=height))
        expect(page.get_by_role("heading", name=HINT, exact=True)).to_be_visible()
        page.set_viewport_size(dict(width=768, height=height))
        expect(page.get_by_test_id("clinic-primary-nav")).to_be_visible()
        expect(page.get_by_role("heading", name=HINT, exact=True)).to_have_count(0)
        page.set_viewport_size(dict(width=width, height=height))
        expect(page.get_by_test_id("clinic-primary-nav")).to_be_visible()


@pytest.mark.parametrize("size", support.RECORDER_VIEWPORTS)
@pytest.mark.parametrize("theme", support.THEMES)
@pytest.mark.parametrize("role", ("admin", "author"))
def test_shell_and_standalone_visuals(browser, app_base, role_states, size, theme, role):
    mobile = size in support.MOBILE_VIEWPORTS
    with browser.new_context(storage_state=role_states[role], **context_options(size, theme)) as context:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        for path, name, desktop_marker in (
            ("/#/arbeitsliste", "arbeitsliste", '[data-testid="clinic-worklist-view"]'),
            ("/admin#/benutzer", "admin", '[data-testid="clinic-users-view"]'),
            ("/account", "account", '#global-header[data-v-app]'),
            ("/group-management", "group-management", '[data-error-view="page"]'),
        ):
            if (name == "group-management") != (role == "author"):
                continue
            response = page.goto(app_base + path)
            refused = name == "group-management"
            if refused:
                assert response.status == 403
            if mobile:
                expect(page.get_by_role("heading", name=HINT)).to_be_visible()
            else:
                expect(page.locator(desktop_marker)).to_be_visible()
                if refused:
                    expect(page.get_by_role("heading", name="Kein Zugriff")).to_be_visible()
                    expect(page.get_by_role("link", name="Zur Startseite")).to_be_visible()
                elif name == "admin":
                    expect(page.get_by_text(support.ROLES["author"], exact=True)).to_be_visible()
            dark_query = "matchMedia('(prefers-color-scheme: dark)').matches" if refused else (
                "document.documentElement.classList.contains('dark')")
            assert page.evaluate(dark_query) == (theme == "dark")
            support.capture_recorder_only(page, f'{"hint" if mobile else "desktop"}-{name}-{size}-{theme}')

    if not mobile and role == "admin":
        with browser.new_context(storage_state=role_states["author"], **context_options(size, theme)) as context:
            context.add_init_script(support.theme_init_script(theme))
            page = context.new_page()
            page.goto(app_base + "/#/neu")
            expect(page.get_by_test_id("rec-begin")).to_be_enabled()
            support.capture_recorder_only(page, f"desktop-recorder-{size}-{theme}")


@pytest.mark.parametrize("root_px", (16, 18, 32))
def test_symbol_labels_scale_and_stay_inside(browser, app_base, role_states, root_px):
    """390px phone: symbol buttons scale with root font size, stay inside viewport, and keep visible focus."""
    with browser.browser_type.launch(
        executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
        args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"],
    ) as capture_browser, capture_browser.new_context(
        storage_state=role_states["author"], **context_options("390x844")
    ) as context:
        page = context.new_page()
        page.goto(app_base)
        support._wait_loading_overlay_gone(page)
        page.add_style_tag(content=f"html{{font-size:{root_px}px !important}}")
        new_recording = page.get_by_role("button", name="Neue Aufnahme", exact=True)
        assert abs(new_recording.evaluate("el => parseFloat(getComputedStyle(el).fontSize)") - root_px) < 0.75
        new_recording.click()
        home = page.get_by_role("button", name="Aufnahmen – Zu meinen offenen Aufnahmen", exact=True)
        assert_zoom_symbol(home, "Aufnahmen – Zu meinen offenen Aufnahmen", "i[data-clinic-icon=back][aria-hidden=true]", "Aufnahmen", 14 * root_px / 16, True)
        page.get_by_role("group", name="Automatisch in Text umwandeln?", exact=True).get_by_role("radio", name="Nein", exact=True).check()
        page.get_by_test_id("rec-begin").click()
        pause, stop = page.get_by_test_id("rec-pause"), page.get_by_test_id("rec-stop")
        assert_zoom_symbol(pause, "Pause", "svg[aria-hidden=true][focusable=false]", "Pause", root_px, True)
        assert_zoom_symbol(stop, "Beenden und senden", "svg.ui-icon[aria-hidden=true]", "Beenden und senden", root_px)
        pause.click()
        assert_zoom_symbol(page.get_by_test_id("rec-resume"), "Fortsetzen", "svg.ui-icon[aria-hidden=true]", "Fortsetzen", root_px)
        assert_zoom_symbol(stop, "Beenden und senden", "svg.ui-icon[aria-hidden=true]", "Beenden und senden", root_px)
        home.click()
        page.get_by_role("button", name="Gespeichertes Dokument öffnen", exact=True).click()
        choice = page.locator("[data-document-for]").first
        expect(choice).to_be_visible()
        assert_zoom_symbol(page.get_by_role("button", name="Auswahl schliessen"), "Auswahl schliessen", "i[data-clinic-icon=close][aria-hidden=true]", "Schliessen", 14 * root_px / 16, True)
        choice.click()
        assert_zoom_symbol(page.get_by_role("button", name="Zurück zur Auswahl"), "Zurück zur Auswahl", "i[data-clinic-icon=back][aria-hidden=true]", "", 14 * root_px / 16)
