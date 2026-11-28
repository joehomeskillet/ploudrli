"""Display policy and synthetic recording flow at phone and touch-tablet widths."""

import os

import pytest
from playwright.sync_api import expect

import v8_browser_support as support


HINT = "Diese Seite ist nur am Computer verfügbar."
HOME = "Meine offenen Aufnahmen"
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
    "/account",
)
LOCKED_ROUTES = {"/group-management": "internal_sharing", "/inquire": "inquire"}


def context_options(size, theme="light"):
    return {**support.recorder_context_options(size), **support.theme_context_options(theme)}


@pytest.mark.parametrize("path", DESKTOP_ROUTES)
@pytest.mark.parametrize("size", ("390x844", "820x1180"))
def test_desktop_only_path(browser, app_base, role_states, path, size):
    with browser.new_context(storage_state=role_states["admin"], **context_options(size)) as context:
        page = context.new_page()
        assert page.goto(app_base + path).status == 200
        expect(page.get_by_role("heading", name=HINT, exact=True)).to_be_visible()
        back = page.get_by_role("link", name="Zur Aufnahme", exact=True)
        expect(back).to_be_visible()
        assert back.bounding_box()["height"] >= 48
        expect(page.get_by_role("navigation")).to_have_count(0)
        back.click()
        support._wait_loading_overlay_gone(page)
        expect(page.get_by_role("heading", name=HOME, exact=True)).to_be_visible()


def expect_access_denied(page):
    expect(page.get_by_role("heading", name="Kein Zugriff", exact=True)).to_be_visible()
    expect(page.get_by_text("Fehler 403", exact=True)).to_be_visible()
    expect(page.get_by_role("heading", name=HINT, exact=True)).to_have_count(0)
    expect(page.locator("pre")).to_have_count(0)
    expect(page.get_by_test_id("clinic-primary-nav")).to_have_count(0)


@pytest.mark.parametrize("path", LOCKED_ROUTES)
@pytest.mark.parametrize("size", support.MOBILE_VIEWPORTS)
def test_locked_path_on_mobile(browser, app_base, role_states, path, size):
    # Touch emulation alone does not send a mobile UA to the error handler.
    with browser.new_context(storage_state=role_states["admin"], user_agent="Mobile",
                             **context_options(size)) as context:
        page = context.new_page()
        assert page.goto(app_base + path).status == 403
        expect_access_denied(page)
        refusal = context.request.get(app_base + path, headers={"Accept": "application/json"})
        assert refusal.status == 403
        assert refusal.json()["code"] == "clinic_feature_disabled"
        assert refusal.json()["feature"] == LOCKED_ROUTES[path]
        back = page.get_by_role("navigation", name="Weiter").get_by_role("link", name="Zur Aufnahme", exact=True)
        expect(back).to_have_attribute("href", "/#/neu")
        expect(back).to_be_visible()
        assert back.bounding_box()["height"] >= 48
        back.click()
        expect(page.get_by_test_id("clinic-recording-view")).to_be_visible()
        page.get_by_role("button", name="Zu meinen offenen Aufnahmen").click()
        expect(page.get_by_role("heading", name=HOME, exact=True)).to_be_visible()


@pytest.mark.parametrize("role", tuple(support.ROLES))
@pytest.mark.parametrize("size", ("390x844", "820x1180"))
def test_mobile_home_for_all_roles(browser, app_base, role_states, size, role):
    with browser.new_context(storage_state=role_states[role], **context_options(size)) as context:
        page = context.new_page()
        page.goto(app_base)
        support._wait_loading_overlay_gone(page)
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
            support._wait_loading_overlay_gone(page)
            expect(recorder.get_by_role("button", name="Bericht Sie diktieren allein", exact=True)).to_be_visible()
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
def test_pause_leave_resume_and_send(browser, app_base, role_states, size, theme):
    with browser.browser_type.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
                                    args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]) as capture_browser:
        with capture_browser.new_context(storage_state=role_states["author"], **context_options(size, theme)) as context:
            context.add_init_script(support.theme_init_script(theme))
            page = context.new_page()
            page.goto(app_base)
            support._wait_loading_overlay_gone(page)
            expect(page.get_by_text("Keine offenen Aufnahmen.", exact=True)).to_be_visible()
            support.capture_recorder_only(page, f"home-empty-{size}-{theme}")
            page.get_by_role("button", name="Neue Aufnahme").click()
            start = page.get_by_test_id("rec-start")
            expect(start).to_be_enabled()
            support.capture_recorder_only(page, f"recorder-ready-{size}-{theme}")
            start.click()
            pause = page.get_by_test_id("rec-pause")
            expect(pause).to_be_visible()
            page.wait_for_function("document.querySelector('[data-testid=elapsed]').textContent !== '00:00'")
            pause.click()
            page.get_by_role("button", name="Zu meinen offenen Aufnahmen").click()
            row = page.get_by_role("listitem").filter(has_text="Aufnahme auf diesem Gerät")
            expect(row).to_be_visible()
            expect(page.get_by_text("Offene Aufnahmen werden geladen …")).to_have_count(0)
            support.capture_recorder_only(page, f"home-paused-{size}-{theme}")
            row.get_by_role("button", name="Weiter aufnehmen").click()
            expect(pause).to_be_visible()
            support.capture_recorder_only(page, f"recorder-active-{size}-{theme}")
            page.get_by_test_id("rec-stop").click()
            page.get_by_role("button", name="Entwurf sichern").click()
            expect(page.get_by_test_id("draft-metadata")).to_be_visible()
            send = page.get_by_role("button", name="Senden", exact=True)
            if page.get_by_test_id("save-draft").count():
                page.get_by_test_id("save-draft").click()
            expect(send).to_be_enabled()
            support.capture_recorder_only(page, f"recorder-draft-{size}-{theme}")
            send.click()
            expect(page.get_by_test_id("send-default")).to_be_visible()
            with page.expect_response(lambda response: response.url.endswith("/send")) as receipt:
                page.get_by_role("button", name="Jetzt einreichen").click()
            assert receipt.value.ok, receipt.value.text()
            expect(page.get_by_text("Eingereicht.", exact=True)).to_be_visible()
            expect(page.get_by_test_id("receipt-saved")).to_be_visible()
            expect(page.get_by_test_id("open-created")).to_have_count(0)


@pytest.mark.parametrize("size", support.MOBILE_VIEWPORTS)
def test_private_recording_can_resume_without_forwarding(browser, app_base, role_states, size):
    with browser.browser_type.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
                                    args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]) as capture_browser:
        with capture_browser.new_context(storage_state=role_states["author"], **context_options(size)) as context:
            page = context.new_page()
            page.goto(app_base + "/#/neu")
            page.get_by_test_id("rec-start-notiz").click()
            pause = page.get_by_test_id("rec-pause")
            expect(pause).to_be_visible()
            page.wait_for_function("document.querySelector('[data-testid=elapsed]').textContent !== '00:00'")
            pause.click()
            page.get_by_role("button", name="Zu meinen offenen Aufnahmen").click()
            row = page.get_by_role("listitem").filter(has_text="Aufnahme auf diesem Gerät")
            expect(row.get_by_role("button", name="Senden", exact=True)).to_have_count(0)
            row.get_by_role("button", name="Weiter aufnehmen").click()
            expect(pause).to_be_visible()
            page.get_by_test_id("rec-stop").click()
            page.get_by_role("button", name="Aufnahme speichern", exact=True).click()
            expect(page.get_by_text("Aufnahme gespeichert.", exact=True)).to_be_visible()
            expect(page.get_by_test_id("submit-draft")).to_have_count(0)
            page.get_by_role("button", name="Zu meinen offenen Aufnahmen").click()
            expect(page.get_by_text("Keine offenen Aufnahmen.", exact=True)).to_be_visible()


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
def test_shell_and_standalone_visuals(browser, app_base, role_states, size, theme):
    mobile = size in support.MOBILE_VIEWPORTS
    with browser.new_context(storage_state=role_states["admin"], **context_options(size, theme)) as context:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        for path, name, desktop_marker in (
            ("/#/arbeitsliste", "arbeitsliste", '[data-testid="clinic-worklist-view"]'),
            ("/admin#/benutzer", "admin", '[data-testid="clinic-users-view"]'),
            ("/account", "account", '#global-header[data-v-app]'),
        ):
            assert page.goto(app_base + path).status == 200
            if mobile:
                expect(page.get_by_role("heading", name=HINT)).to_be_visible()
            else:
                expect(page.locator(desktop_marker)).to_be_visible()
                if name == "admin":
                    expect(page.get_by_text(support.ROLES["author"], exact=True)).to_be_visible()
            assert page.evaluate("document.documentElement.classList.contains('dark')") == (theme == "dark")
            support.capture_recorder_only(page, f'{"hint" if mobile else "desktop"}-{name}-{size}-{theme}')

        for path in LOCKED_ROUTES:
            assert page.goto(app_base + path).status == 403
            expect_access_denied(page)
            # Script-free error pages theme the canvas from the browser preference.
            expect(page.locator("body")).to_have_css(
                "background-color", "rgb(16, 28, 31)" if theme == "dark" else "rgb(247, 246, 242)"
            )
            support.capture_recorder_only(page, f"denied-{path[1:]}-{size}-{theme}")

    if not mobile:
        with browser.new_context(storage_state=role_states["author"], **context_options(size, theme)) as context:
            context.add_init_script(support.theme_init_script(theme))
            page = context.new_page()
            page.goto(app_base + "/#/neu")
            expect(page.get_by_test_id("rec-start")).to_be_enabled()
            support.capture_recorder_only(page, f"desktop-recorder-{size}-{theme}")
