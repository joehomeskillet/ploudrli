"""Exercise saved audio edits through the mounted clinic recorder."""
import hashlib
import io
import os
import wave
from uuid import uuid4

import pytest
from playwright.sync_api import expect, sync_playwright

from v8_browser_support import (
    ROOT,
    ROLES,
    MOBILE_VIEWPORTS,
    RECORDER_VIEWPORTS,
    SERVER,
    THEMES,
    login,
    recorder_context_options,
    serve_app,
    theme_context_options,
    theme_init_script,
)


_CAPTURE = os.environ.get("P087_SCREENSHOTS") == "1"
_MATRIX = ([(size, theme) for size in RECORDER_VIEWPORTS for theme in THEMES] if _CAPTURE
           else [(size, "light") for size in ("1440x900", *MOBILE_VIEWPORTS)])


# Q-PHONE-FALLBACK (owner 2026-11-30): with an author-pool route the phone sends the saved Bericht
# at once. A phone draft that stays open for «Weiter aufnehmen» therefore needs an author without
# any route (persona finding B3). Since C8-M38 (owner Q-PC-AUTOSEND) the PC sends a routed Bericht
# the same way, so the desktop draft that is reopened for audio editing needs the same seed.
_NO_ROUTE_SEED = """
    db.session.query(ClinicPoolRoute).delete()
    db.session.commit()
"""


@pytest.fixture
def recorder_app(tmp_path):
    source = SERVER.replace("server = make_server", _NO_ROUTE_SEED + "server = make_server")
    with serve_app(tmp_path, source) as base:
        yield base


@pytest.mark.parametrize(("size", "theme"), _MATRIX)
def test_recorder_saves_and_reopens_draft_audio(recorder_app, size, theme):
    app_base = recorder_app
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
            args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"],
        )
        try:
            context = browser.new_context(
                storage_state=login(browser, app_base, ROLES["author"]),
                **recorder_context_options(size),
                **theme_context_options(theme),
            )
            context.add_init_script(theme_init_script(theme))
            page = context.new_page()

            def capture(state):
                if not _CAPTURE:
                    return
                page.wait_for_function(
                    "dark => document.documentElement.classList.contains('dark') === dark", arg=theme == "dark"
                )
                path = ROOT / ".wp" / "artifacts" / f"p087-{size}-{theme}-{state}.png"
                path.parent.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=path, animations="disabled", caret="hide")

            recorder_url = app_base + "/#/neu"
            page.goto(recorder_url)
            view = page.get_by_test_id("clinic-recording-view")
            start = view.get_by_test_id("rec-begin")
            edit = view.get_by_test_id("edit-created-audio")
            expect(start).to_be_enabled()
            expect(edit).to_be_hidden()
            recognition = view.get_by_role("group", name="Automatisch in Text umwandeln?", exact=True)
            recognition.get_by_role("radio", name="Nein", exact=True).check()
            capture("empty")

            posts = []

            def track_post(request):
                if request.method == "POST":
                    posts.append(request.url)

            page.on("request", track_post)
            start.click()
            page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 5")
            with page.expect_response(app_base + "/upload") as upload:
                view.get_by_test_id("rec-stop").click()
            assert upload.value.status == 202, upload.value.text()
            dictation_id = upload.value.json()["dictation_id"]
            dictation_url = f"{app_base}/api/clinic/v1/dictations/{dictation_id}"
            detail = page.request.get(dictation_url + "/detail")
            assert detail.ok, detail.text()
            assert detail.json()["status_axes"]["workflow"] == "neu_angelegt"
            if size in MOBILE_VIEWPORTS:
                expect(page).to_have_url(recorder_url)
                expect(view.get_by_role("heading", name="Aufnahme gespeichert", exact=True)).to_be_visible()
                expect(view.get_by_test_id("saved-routing")).to_have_text("Noch nicht gesendet: kein Sekretariat hinterlegt.")
                capture("saved-draft")
                expect(edit).to_be_hidden()
                current = dictation_url + "/audio-revisions/current"
                before = page.request.get(current).json()
                page.get_by_role("button", name="Zu meinen offenen Aufnahmen").click()
                row = page.locator(f'[data-draft-id="{dictation_id}"]')
                row.get_by_role("button", name="Weiter aufnehmen").click()
                expect(start).to_be_enabled()
                start.click()
                expect(view.get_by_test_id("rec-stop")).to_be_visible()
                page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 2")
                with page.expect_response(lambda res: res.url.endswith("/audio-edits")) as added:
                    view.get_by_test_id("rec-stop").click()
                assert added.value.ok, added.value.text()
                assert added.value.url == dictation_url + "/audio-edits"
                expect(view.get_by_role("heading", name="Aufnahme gespeichert", exact=True)).to_be_visible()
                expect(view.get_by_test_id("saved-routing")).to_have_text("Noch nicht gesendet: kein Sekretariat hinterlegt.")
                after = page.request.get(current).json()
                assert before["revision_id"] != after["revision_id"]
                assert len(after["segments"]) > len(before["segments"])
                assert posts.count(app_base + "/upload") == 1
                assert not any(url.endswith("/send") for url in posts)
                capture("continued-draft")
                return

            editor_url = f"{app_base}/#/diktat/{dictation_id}"
            # C8-M38, owner Q-PC-AUTOSEND: without a Sekretariat the desktop keeps the draft on the result
            # view like the phone (was: automatic jump to the editor); «Aufnahme öffnen» leads to the editor.
            expect(page).to_have_url(recorder_url)
            expect(view.get_by_test_id("saved-routing")).to_have_text("Noch nicht gesendet: kein Sekretariat hinterlegt.")
            view.get_by_test_id("open-created").click()
            expect(page).to_have_url(editor_url)
            expect(view).to_be_hidden()
            editor = page.get_by_test_id("clinic-correction-view")
            expect(editor.get_by_role("heading", name="Schreibplatz", exact=True)).to_be_visible()
            expect(editor.get_by_test_id("saved-routing")).to_have_text("Versand ans Sekretariat ausstehend")
            capture("saved-draft")
            row = page.locator(f'[data-row][data-id="{dictation_id}"]')
            for attempt in range(2):
                expect(editor).to_be_visible()
                expect(page).to_have_url(editor_url)
                expect(editor).to_have_attribute("aria-busy", "false")
                expect(editor.get_by_role("button", name="Bearbeitung beenden", exact=True)).to_be_visible()
                lease = page.request.get(dictation_url + "/leases")
                assert lease.ok and lease.json()["held"]
                generation = lease.json()["generation"]
                options = editor.get_by_role("button", name="Diktatdetails und Wiedergabeoptionen", exact=True)
                options.click()
                drawer = editor.get_by_test_id("context-drawer")
                expect(drawer).to_have_attribute("data-open", "true")
                drawer.get_by_role("button", name="Audio bearbeiten", exact=True).click()
                panel = drawer.get_by_test_id("audio-edit-panel")
                expect(panel).to_be_visible()
                start_field = panel.get_by_label("Start (s)", exact=True)
                expect(start_field).to_be_enabled()
                start_field.fill("1")
                panel.get_by_label("Ende (s)", exact=True).fill("2")
                cut = panel.get_by_role("button", name="Ausschneiden", exact=True)
                expect(cut).to_be_enabled()
                expect(panel.get_by_role("button", name="Kürzen", exact=True)).to_be_enabled()
                for action in ("Einfügen", "Überschreiben", "Rückgängig"):
                    expect(panel.get_by_role("button", name=action, exact=True)).to_be_visible()
                if attempt == 0:
                    segment = io.BytesIO()
                    with wave.open(segment, "wb") as wav:
                        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                        wav.writeframes(b"\x01\x00" * 1600)
                    panel.locator('input[type="file"]').set_input_files({
                        "name": "segment.wav", "mimeType": "audio/wav", "buffer": segment.getvalue(),
                    })
                    if _CAPTURE:
                        cut.scroll_into_view_if_needed()
                        capture("audio-drawer")
                    else:
                        def audio_digest():
                            result = page.request.get(dictation_url + "/audio/derived?format=wav")
                            assert result.ok, result.text()
                            return hashlib.sha256(result.body()).hexdigest()

                        def apply(label):
                            with page.expect_response(lambda response: response.url == dictation_url + "/audio-edits") as mutation:
                                panel.get_by_role("button", name=label, exact=True).click()
                            assert mutation.value.ok, mutation.value.text()

                        original = audio_digest()
                        for label in ("Einfügen", "Überschreiben", "Ausschneiden", "Kürzen") + ("Ausschneiden",) * 12:
                            start_field.fill("1" if label == "Kürzen" else "0.1")
                            panel.get_by_label("Ende (s)", exact=True).fill("0.11" if label == "Ausschneiden" else "")
                            apply(label)
                            expect(start_field).to_have_value("")
                        assert audio_digest() != original
                        for _ in range(16):
                            apply("Rückgängig")
                        expect(panel.get_by_role("button", name="Rückgängig", exact=True)).to_be_disabled()
                        assert audio_digest() == original
                    first_generation = generation
                elif not _CAPTURE:
                    assert generation > first_generation
                    current_url = dictation_url + "/audio-revisions/current"
                    before = page.request.get(current_url).json()
                    token = page.request.get(app_base + "/api/csrf-token").json()["csrf_token"]
                    stale = page.request.post(dictation_url + "/audio-edits", headers={
                        "X-CSRFToken": token, "Idempotency-Key": str(uuid4()),
                    }, data={
                        "operation": "trim", "position_ms": 500,
                        "audio_revision_id": before["revision_id"], "lease_generation": first_generation,
                    })
                    assert stale.status in (409, 423), stale.text()
                    assert page.request.get(current_url).json() == before
                drawer.get_by_test_id("drawer-close").click()
                expect(options).to_be_focused()
                with page.expect_response(dictation_url + "/leases/release") as released:
                    page.get_by_test_id("clinic-correction-back").click()
                assert released.value.ok, released.value.text()
                expect(editor).to_be_hidden()
                expect(page.get_by_role("heading", name="Aufnahmen", exact=True)).to_be_visible()
                expect(row).to_be_visible()
                if attempt == 0:
                    row.click()
                else:
                    expect(row).to_be_focused()

            assert posts.count(app_base + "/upload") == 1
            assert not any(url.endswith("/send") for url in posts), posts
        finally:
            browser.close()
