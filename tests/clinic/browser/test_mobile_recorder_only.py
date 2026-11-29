"""Display policy and synthetic recording flow at phone and touch-tablet widths."""

import os

import pytest
from playwright.sync_api import expect

import v8_browser_support as support


HINT = "Diese Seite ist nur am Computer verfügbar."
HOME = "Meine offenen Aufnahmen"
DESKTOP_ROUTES = (
    "/#/aufnahmen", "/#/arbeitsliste", "/#/ressourcen", "/#/diktat", "/#/diktat/details",
    "/#/diktat/pruefen", "/#/diktat/ausgabe", "/#/diktat/verarbeitung", "/#/diktat/verlauf",
    "/#/live", "/#/archiv", "/#/import", "/#/einstellungen", "/#/offline", "/#/unbekannt",
    "/#/verwaltung/schreibkraefte-pools", "/#/verwaltung/diktierende", "/#/verwaltung/benutzer",
    "/#/verwaltung/wortschatz", "/#/verwaltung/befehle-vorlagen", "/#/verwaltung/sprachprofile",
    "/#/verwaltung/import", "/#/verwaltung/verarbeitung", "/#/verwaltung/aktivitaet",
    "/admin", "/admin#/schreibkraefte-pools", "/admin#/diktierende", "/admin#/benutzer",
    "/admin#/wortschatz", "/admin#/befehle-vorlagen", "/admin#/sprachprofile", "/admin#/vorgaben",
    "/admin#/import", "/admin#/verarbeitung", "/admin#/aktivitaet", "/admin#/verzeichnis",
    "/account",
)
DISABLED_ROUTES = (("/group-management", "internal_sharing"), ("/inquire", "inquire"))


def context_options(size, theme="light"):
    return {**support.recorder_context_options(size), **support.theme_context_options(theme)}


@pytest.mark.parametrize("path", DESKTOP_ROUTES)
@pytest.mark.parametrize("size", ("390x844", "820x1180"))
def test_desktop_only_path(browser, app_base, role_states, path, size):
    with browser.new_context(storage_state=role_states["admin"], **context_options(size)) as context:
        page = context.new_page()
        assert page.goto(app_base + path).ok
        expect(page.get_by_role("heading", name=HINT, exact=True)).to_be_visible()
        back = page.get_by_role("link", name="Zur Aufnahme", exact=True)
        expect(back).to_be_visible()
        assert back.bounding_box()["height"] >= 48
        expect(page.get_by_role("navigation")).to_have_count(0)
        back.click()
        expect(page.get_by_role("heading", name=HOME, exact=True)).to_be_visible()


@pytest.mark.parametrize("path, feature", DISABLED_ROUTES)
@pytest.mark.parametrize("size", support.RECORDER_VIEWPORTS)
@pytest.mark.parametrize("theme", support.THEMES)
def test_disabled_routes_refuse_even_admin(browser, app_base, role_states, path, feature, size, theme):
    mobile = size in support.MOBILE_VIEWPORTS
    options = context_options(size, theme)
    if mobile:
        # Playwright's touch/viewport options alone do not identify a mobile browser to Flask.
        options["user_agent"] = "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
    with browser.new_context(storage_state=role_states["admin"], **options) as context:
        refusal = context.request.get(app_base + path, headers={"Accept": "application/json"})
        assert refusal.status == 403
        assert refusal.json()["code"] == "clinic_feature_disabled"
        assert refusal.json()["feature"] == feature

        page = context.new_page()
        response = page.goto(app_base + path)
        assert response.status == 403
        expect(page.get_by_role("heading", name="Kein Zugriff", exact=True)).to_be_visible()
        expect(page.get_by_test_id("clinic-primary-nav")).to_have_count(0)
        label, href = ("Zur Aufnahme", "/#/neu") if mobile else ("Zur Startseite", "/")
        recovery = page.get_by_role("link", name=label, exact=True)
        expect(recovery).to_be_visible()
        expect(recovery).to_have_attribute("href", href)
        assert recovery.bounding_box()["height"] >= 48
        token = "--brand-dark" if theme == "dark" else "--brand-canvas"
        expected_background = page.locator("body").evaluate("""(body, token) => {
            const sample = body.appendChild(document.createElement('span'));
            sample.style.color = `var(${token})`;
            const color = getComputedStyle(sample).color;
            sample.remove();
            return color;
        }""", token)
        expect(page.locator("body")).to_have_css("background-color", expected_background)
        support.capture_recorder_only(page, f"refused-{path[1:]}-{size}-{theme}")
        recovery.click()
        expect(page).to_have_url(app_base + href)
        if mobile:
            # The synthetic admin has no author-pool route, but can record a private note.
            expect(page.get_by_test_id("rec-start-notiz")).to_be_enabled()
            expect(page.get_by_text("Bericht: Der Schreibdienst ist für Ihr Konto nicht eingerichtet. "
                                    "Bitte wenden Sie sich an die Verwaltung.", exact=True)).to_be_visible()
            expect(page.get_by_test_id("rec-start")).to_be_disabled()
        else:
            expect(page.get_by_test_id("clinic-primary-nav")).to_be_visible()


@pytest.mark.parametrize("role", tuple(support.ROLES))
@pytest.mark.parametrize("size", ("390x844", "820x1180"))
def test_mobile_home_for_all_roles(browser, app_base, role_states, size, role):
    with browser.new_context(storage_state=role_states[role], **context_options(size)) as context:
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
            page.get_by_test_id("rec-begin").click()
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
            preview = page.get_by_test_id("send-preview")
            default = preview.get_by_test_id("send-default")
            expect(default).not_to_be_empty()
            label = default.inner_text()
            with page.expect_response(lambda response: response.url.endswith("/send")) as receipt:
                preview.get_by_role("button", name="Jetzt einreichen").click()
            assert receipt.value.ok, receipt.value.text()
            status = page.get_by_test_id("status")
            expect(status).to_be_visible()
            expect(status).to_have_text(f"Eingereicht. Ziel: {label}")


@pytest.mark.parametrize("size", support.MOBILE_VIEWPORTS)
def test_private_recording_can_resume_without_forwarding(browser, app_base, role_states, size):
    with browser.browser_type.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
                                    args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]) as capture_browser:
        with capture_browser.new_context(storage_state=role_states["author"], **context_options(size)) as context:
            page = context.new_page()
            page.goto(app_base + "/#/neu")
            page.get_by_test_id("rec-start-notiz").click()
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
            page.get_by_test_id("rec-stop").click()
            page.get_by_role("button", name="Aufnahme speichern", exact=True).click()
            saved = page.get_by_test_id("private-saved")
            expect(saved).to_be_visible()
            expect(saved).to_have_text("Gespeichert – nur für Sie sichtbar")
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
            page.goto(app_base + path)
            if mobile:
                expect(page.get_by_role("heading", name=HINT)).to_be_visible()
            else:
                expect(page.locator(desktop_marker)).to_be_visible()
                if name == "admin":
                    expect(page.get_by_text(support.ROLES["author"], exact=True)).to_be_visible()
            assert page.evaluate("document.documentElement.classList.contains('dark')") == (theme == "dark")
            support.capture_recorder_only(page, f'{"hint" if mobile else "desktop"}-{name}-{size}-{theme}')

    if not mobile:
        with browser.new_context(storage_state=role_states["author"], **context_options(size, theme)) as context:
            context.add_init_script(support.theme_init_script(theme))
            page = context.new_page()
            page.goto(app_base + "/#/neu")
            expect(page.get_by_test_id("rec-start")).to_be_enabled()
            support.capture_recorder_only(page, f"desktop-recorder-{size}-{theme}")
