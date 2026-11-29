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
    "/account", "/group-management", "/inquire",
)


RECORDER_ONLY_SIZES = ("390x844", "320x568", "820x480")


def context_options(size, theme="light"):
    if size == "820x480":
        recorder = {"viewport": {"width": 820, "height": 480}, "has_touch": True, "is_mobile": True}
    else:
        recorder = support.recorder_context_options(size)
    return {**recorder, **support.theme_context_options(theme)}


@pytest.mark.parametrize("path", DESKTOP_ROUTES)
@pytest.mark.parametrize("size", ("390x844", "820x480"))
def test_desktop_only_path(browser, app_base, role_states, path, size):
    with browser.new_context(storage_state=role_states["admin"], **context_options(size)) as context:
        page = context.new_page()
        response = page.goto(app_base + path)
        if path in ("/group-management", "/inquire"):
            assert response.status == 403
            refusal = context.request.get(app_base + path, headers={"Accept": "application/json"})
            assert refusal.status == 403
            assert refusal.json()["code"] == "clinic_feature_disabled"
        expect(page.get_by_role("heading", name=HINT, exact=True)).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        back = page.get_by_role("link", name="Zur Aufnahme", exact=True)
        expect(back).to_be_visible()
        assert back.bounding_box()["height"] >= 48
        expect(page.get_by_role("navigation")).to_have_count(0)
        back.click()
        expect(page.get_by_role("heading", name=HOME, exact=True)).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)


@pytest.mark.parametrize("size", RECORDER_ONLY_SIZES)
def test_forbidden_admin_path_keeps_mobile_hint_and_json_denial(browser, app_base, role_states, size):
    with browser.new_context(storage_state=role_states["author"], **context_options(size)) as context:
        page = context.new_page()
        assert page.goto(app_base + "/admin").status == 403
        expect(page.get_by_role("heading", name=HINT, exact=True)).to_be_visible()
        expect(page.get_by_role("link", name="Zur Aufnahme", exact=True)).to_be_visible()
        refusal = context.request.get(app_base + "/admin", headers={"Accept": "application/json"})
        assert refusal.status == 403
        assert refusal.json()["code"] == "forbidden"


@pytest.mark.parametrize("role", tuple(support.ROLES))
@pytest.mark.parametrize("size", ("390x844", "820x480"))
def test_mobile_home_for_all_roles(browser, app_base, role_states, size, role):
    with browser.new_context(storage_state=role_states[role], **context_options(size)) as context:
        page = context.new_page()
        page.goto(app_base)
        expect(page.get_by_role("heading", name=HOME, exact=True)).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        expect(page.get_by_role("button", name="Neue Aufnahme", exact=True)).to_be_visible()
        expect(page.get_by_role("navigation")).to_have_count(0)
        expect(page.get_by_text("Anamnese Husten seit drei Tagen.")).to_have_count(0)
        page.get_by_label("Benutzermenü", exact=True).click()
        expect(page.get_by_role("button", name="Abmelden", exact=True)).to_be_visible()
        expect(page.get_by_role("link")).to_have_count(0)
        page.get_by_role("button", name="Abmelden", exact=True).click()
        expect(page).to_have_url(app_base + "/login")


@pytest.mark.parametrize("size", RECORDER_ONLY_SIZES)
def test_recorder_replaces_open_recordings_panel(browser, app_base, role_states, size):
    with browser.new_context(storage_state=role_states["author"], **context_options(size)) as context:
        page = context.new_page()
        page.goto(app_base)
        new = page.get_by_role("button", name="Neue Aufnahme", exact=True)
        expect(new).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        new.click()
        expect(page).to_have_url(app_base + "/#/neu")
        recorder = page.get_by_test_id("clinic-recording-view")
        for reload in (False, True):
            if reload:
                page.reload()
            expect(recorder.get_by_test_id("rec-start")).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
            expect(recorder.get_by_test_id("author")).to_have_count(0)
            expect(recorder.get_by_test_id("mode-file")).to_have_count(0)
            shell = page.locator("[data-clinic-shell-view]:visible")
            expect(shell).to_have_count(1)
            expect(shell.get_by_test_id("clinic-recording-view")).to_be_visible()
            expect(new).to_have_count(0)
            expect(page.get_by_role("navigation")).to_have_count(0)
            expect(page.get_by_test_id("clinic-recorder-header")).to_be_visible()
        page.get_by_role("button", name="Zu meinen offenen Aufnahmen").click()
        expect(page.get_by_role("heading", name=HOME, exact=True)).to_be_visible()
        expect(new).to_be_visible()


@pytest.fixture(scope="module")
def mobile_delivery_base(tmp_path_factory):
    seed = support.SERVER.replace(
        "server = make_server",
        "    from src.clinic import recipient_defaults\n"
        "    recipient_defaults.set_default(author.id, 'staff_pool', actor_id=author.id,\n"
        "                                   expected_version=0, target_ids=[staff.id])\n"
        "server = make_server",
        1,
    )
    with support.serve_app(tmp_path_factory.mktemp("mobile-delivery"), seed) as base:
        yield base


@pytest.fixture(scope="module")
def mobile_delivery_author(browser, mobile_delivery_base):
    return support.login(browser, mobile_delivery_base, support.ROLES["author"])


@pytest.mark.parametrize("size", ("390x844", "820x480"))
@pytest.mark.parametrize("theme", support.THEMES)
def test_pause_leave_resume_and_send(browser, mobile_delivery_base, mobile_delivery_author, size, theme):
    with browser.browser_type.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
                                    args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]) as capture_browser:
        with capture_browser.new_context(storage_state=mobile_delivery_author, **context_options(size, theme)) as context:
            context.add_init_script(support.theme_init_script(theme))
            page = context.new_page()
            page.goto(mobile_delivery_base)
            support._wait_loading_overlay_gone(page)
            expect(page.get_by_text("Keine offenen Aufnahmen.", exact=True)).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
            support.capture_recorder_only(page, f"home-empty-{size}-{theme}")
            page.get_by_role("button", name="Neue Aufnahme").click()
            start = page.get_by_test_id("rec-begin")
            expect(start).to_be_enabled()
            support.capture_recorder_only(page, f"recorder-ready-{size}-{theme}")
            expect(page.get_by_role("radio", name="Bericht", exact=True)).to_be_checked()
            expect(page.get_by_test_id("mode-file")).to_have_count(0)
            expect(page.get_by_test_id("rec-stop")).to_have_count(0)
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
            with (
                page.expect_response(mobile_delivery_base + "/upload") as upload,
                page.expect_response(lambda response: response.url.endswith("/send")) as receipt,
            ):
                page.get_by_test_id("rec-stop").click()
            assert upload.value.status == 202, upload.value.text()
            saved = upload.value.json()
            assert saved["recording_type"] == "bericht"
            assert receipt.value.ok, receipt.value.text()
            sent = receipt.value.json()
            assert sent["dictation_id"] == saved["dictation_id"]
            assert sent["staff_service_names"] == ["Schreibdienst V860"]
            assert sent["routing_target"]["label"] == "Schreibdienst V860"
            assert receipt.value.request.post_data_json["expected_version"] == 1
            assert receipt.value.request.post_data_json["take_id"] == saved["take_id"]
            expect(page.get_by_test_id("send-receipt")).to_have_text("Aufnahme gespeichert")
            expect(page.get_by_test_id("saved-routing")).to_have_text("Beim Sekretariat eingegangen")
            expect(page.get_by_test_id("receipt-arrived")).to_have_count(0)
            expect(page.get_by_test_id("open-created")).to_have_count(0)
            support.capture_recorder_only(page, f"recorder-sent-{size}-{theme}")
            expect(start).to_be_enabled()
            expect(page.get_by_test_id("rec-stop")).to_have_count(0)


@pytest.mark.parametrize("size", RECORDER_ONLY_SIZES)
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
            sends = []
            page.on("request", lambda request: sends.append(request.url) if request.url.endswith("/send") else None)
            with page.expect_response(lambda response: response.url == app_base + "/upload"
                                      and response.request.method == "POST") as saved:
                page.get_by_test_id("rec-stop").click()
            assert saved.value.status == 202, saved.value.text()
            assert saved.value.json()["recording_type"] == "notiz"
            expect(page.get_by_test_id("send-receipt")).to_have_text("Aufnahme gespeichert")
            expect(page.get_by_test_id("saved-routing")).to_have_text("Nur für mich sichtbar · nicht gesendet")
            expect(page.get_by_test_id("submit-draft")).to_have_count(0)
            expect(page.get_by_test_id("open-created")).to_have_count(0)
            expect(page.get_by_test_id("rec-begin")).to_be_enabled()
            page.get_by_role("button", name="Zu meinen offenen Aufnahmen").click()
            recordings = page.get_by_role("region", name="Meine Aufnahmen")
            note = recordings.locator(f'[data-draft-id="{saved.value.json()["dictation_id"]}"]')
            expect(note).to_contain_text("Persönliche Notizen Nur für mich")
            expect(note.get_by_role("button", name="Aufnahme öffnen")).to_be_visible()
            expect(recordings.get_by_role("button", name="Senden", exact=True)).to_have_count(0)
            expect(recordings.get_by_text("Aufnahme auf diesem Gerät", exact=True)).to_have_count(0)
            assert sends == []


@pytest.mark.parametrize("size", ("1440x900", "1280x720", "820x1180"))
def test_desktop_shell_at_tall_viewports(browser, app_base, role_states, size):
    width, height = support.RECORDER_VIEWPORTS[size]
    with browser.new_context(storage_state=role_states["author"], **context_options(size)) as context:
        page = context.new_page()
        support._open_shell_view(page, app_base, "#/arbeitsliste")
        expect(page.get_by_test_id("clinic-primary-nav")).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        expect(page.get_by_role("heading", name=HINT, exact=True)).to_have_count(0)
        page.set_viewport_size(dict(width=767, height=height))
        expect(page.get_by_role("heading", name=HINT, exact=True)).to_be_visible()
        page.set_viewport_size(dict(width=768, height=height))
        expect(page.get_by_test_id("clinic-primary-nav")).to_be_visible()
        expect(page.get_by_role("heading", name=HINT, exact=True)).to_have_count(0)
        page.set_viewport_size(dict(width=width, height=height))
        expect(page.get_by_test_id("clinic-primary-nav")).to_be_visible()


@pytest.mark.parametrize("size", (*support.VIEWPORTS, "820x1180", *RECORDER_ONLY_SIZES))
@pytest.mark.parametrize("theme", support.THEMES)
def test_shell_and_standalone_visuals(browser, app_base, role_states, size, theme):
    mobile = size in RECORDER_ONLY_SIZES
    with browser.new_context(storage_state=role_states["admin"], **context_options(size, theme)) as context:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        for path, name, desktop_marker in (
            ("/#/arbeitsliste", "arbeitsliste", '[data-testid="clinic-worklist-view"]'),
            ("/admin#/benutzer", "admin", '[data-testid="clinic-users-view"]'),
            ("/account", "account", '#global-header[data-v-app]'),
            ("/group-management", "group-management", '[data-error-view="page"]'),
            ("/inquire", "inquire", '[data-error-view="page"]'),
        ):
            response = page.goto(app_base + path)
            denied = name in ("group-management", "inquire")
            if denied:
                assert response.status == 403
            if mobile:
                expect(page.get_by_role("heading", name=HINT)).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
            else:
                expect(page.locator(desktop_marker)).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
                if denied:
                    expect(page.get_by_role("heading", name="Kein Zugriff", exact=True)).to_be_visible()
                    expect(page.get_by_text("Fehler 403", exact=True)).to_be_visible()
                    expect(page.get_by_role("link", name="Zur Startseite", exact=True)).to_be_visible()
                elif name == "admin":
                    expect(page.get_by_text(support.ROLES["author"], exact=True)).to_be_visible()
            dark = ("getComputedStyle(document.documentElement).colorScheme === 'dark'" if denied
                    else "document.documentElement.classList.contains('dark')")
            assert page.evaluate(dark) == (theme == "dark")
            support.capture_recorder_only(page, f'{"hint" if mobile else "desktop"}-{name}-{size}-{theme}')

    if not mobile:
        with browser.new_context(storage_state=role_states["author"], **context_options(size, theme)) as context:
            context.add_init_script(support.theme_init_script(theme))
            page = context.new_page()
            page.goto(app_base + "/#/neu")
            expect(page.get_by_test_id("rec-begin")).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
            support.capture_recorder_only(page, f"desktop-recorder-{size}-{theme}")
