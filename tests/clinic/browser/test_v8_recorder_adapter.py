"""Send a synthetic microphone take through the mounted clinic view and the real upload route."""
import io
import os
import re
import uuid
import wave
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

import v8_browser_support as support


_STAGING_GRANT = '''
import os
from time import time
from src.clinic.config import dev_defaults
os.environ['CLINIC_PROFILE'] = 'staging'
os.environ['CLINIC_OFFLINE_TEST_PROXY_SECRET'] = 'synthetic-ingress-fixture-' * 2
with app.app_context():
    author = User.query.filter_by(email=emails['author']).one()
    dev_defaults()['web_client'].update(
        managed_offline_enabled=True,
        managed_offline_test_grant=dict(browser_id='a' * 64, account_version=author.get_id(),
                                        version=1, quota_bytes=1024 * 1024, expires_at=int(time()) + 300))
'''


def _serve_p04_app(tmp_path):
    # P-030 requires explicit grants for each action, including on the author's own draft.
    seed = support.SERVER.replace(
        "server = make_server",
        '    pools.allow(author.id, "own", actor_id=admin.id, actions=("rename", "priority"))\n'
        "server = make_server",
        1,
    )
    return support.serve_app(tmp_path, seed)


@pytest.fixture(scope="module")
def app_base(tmp_path_factory):
    with _serve_p04_app(tmp_path_factory.mktemp("p04")) as base:
        yield base


@pytest.fixture
def private_note_app(tmp_path):
    # Upload cases keep report drafts in the shared app between tests.
    with _serve_p04_app(tmp_path) as base:
        yield base


@pytest.fixture(scope="module")
def browser():
    # Share one sync Playwright instance with the role_states fixture.
    with sync_playwright() as playwright:
        instance = playwright.chromium.launch(
            executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
            args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"],
        )
        try:
            yield instance
        finally:
            instance.close()


@pytest.fixture
def recorder_retry_base(tmp_path):
    # Chromium's synthetic takes can be identical and resolve to a previously submitted draft.
    with _serve_p04_app(tmp_path) as base:
        yield base


@pytest.mark.parametrize("size", support.VIEWPORTS)
@pytest.mark.parametrize("theme", support.THEMES)
def test_recorder_can_retry_and_opens_no_upload_modal(browser, recorder_retry_base, size, theme):
    app_base = recorder_retry_base
    width, height = support.VIEWPORTS[size]
    context = browser.new_context(
        storage_state=support.login(browser, app_base, support.ROLES["author"]),
        viewport={"width": width, "height": height},
        **support.theme_context_options(theme),
    )
    context.add_init_script(support.theme_init_script(theme))
    try:
        page = context.new_page()
        support._open_shell_view(page, app_base, '#/neu')
        view = page.get_by_test_id("clinic-recording-view")

        def capture(state):
            if out := os.environ.get("P04_ARTIFACTS"):
                page.wait_for_function(
                    "dark => document.documentElement.classList.contains('dark') === dark",
                    arg=theme == "dark",
                )
                if state == "review":
                    page.wait_for_function("""() => {
                        const audio = document.querySelector('[data-testid="clinic-recording-view"] audio');
                        return audio?.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA
                            && Number.isFinite(audio.duration) && !audio.seeking && audio.currentTime === 0;
                    }""")
                    page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                stem = Path(out) / f"pb03-p04-{state}-{size}-{theme}"
                page.screenshot(path=stem.with_suffix(".png"), full_page=True, animations="disabled", caret="hide")
                support.save_rendered_dom(page, stem.with_suffix(".html"))

        start = view.get_by_test_id("rec-begin")
        expect(start).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
        expect(view.locator('input[type="file"]')).to_have_count(0)
        purposes = view.get_by_role("group", name="Was möchten Sie aufnehmen?")
        expect(purposes.get_by_role("radio")).to_have_count(4)
        expect(purposes.get_by_role("radio", name="Bericht", exact=True)).to_be_checked()
        for kind in ("sitzung", "patientengespraech", "notiz"):
            expect(purposes.locator(f'[data-recording-type="{kind}"]')).to_be_enabled()
        note = view.locator("#crv-purpose-note")
        purposes.get_by_role("radio", name="Patientengespräch", exact=True).check()
        expect(note).to_contain_text("holen Sie die Einwilligung ein")
        purposes.get_by_role("radio", name="Persönliche Notizen", exact=True).check()
        expect(note).to_contain_text("Nur für Sie sichtbar. Bitte keine Patientendaten.")
        purposes.get_by_role("radio", name="Bericht", exact=True).check()
        expect(view.get_by_test_id("recording-type")).to_have_count(0)
        expect(view.get_by_test_id("rec-stop")).to_have_count(0)
        support._open_shell_view(page, app_base, "#/aufnahme")
        expect(view.get_by_test_id("rec-begin")).to_be_enabled()
        support._open_shell_view(page, app_base, "#/neu")
        expect(view.get_by_test_id("rec-begin")).to_be_enabled()
        capture("empty")
        posts = []
        page.on("request", lambda req: posts.append(req.url)
                if req.method == "POST" and req.url.startswith(app_base + "/upload") else None)
        page.evaluate("""() => {
            const app = document.querySelector('#app').__vue_app__._instance.proxy;
            window.stockUploadUsed = false;
            app.$watch(() => Boolean(app.showUploadModal || app.uploadQueue?.length), used => {
                if (used) window.stockUploadUsed = true;
            }, { flush: 'sync', immediate: true });
        }""")
        view.get_by_test_id("rec-start").click()
        view.get_by_test_id("rec-begin").click()
        page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 5")
        view.get_by_test_id("rec-stop").click()
        expect(view.get_by_test_id("send-destination")).to_have_count(0)
        expect(view.get_by_test_id("local-visibility")).to_have_text(
            "Noch nicht gesendet. Die Aufnahme ist nur auf diesem Gerät.")
        assert not posts
        capture("review")
        page.route("**/upload", lambda route: route.fulfill(status=503), times=1)
        view.get_by_test_id("rec-send").click()
        expect(view.get_by_test_id("status")).to_contain_text("Speichern nicht bestätigt")
        expect(view.get_by_test_id("rec-send")).to_have_text("Erneut sichern")
        expect(view.get_by_test_id("receipt-saved")).to_have_count(0)
        assert page.url.endswith("/#/neu")

        with page.expect_response(app_base + "/upload") as upload:
            view.get_by_test_id("rec-send").click()
        assert upload.value.status == 202, upload.value.text()
        receipt = upload.value.json()
        assert re.fullmatch(r"Diktat \d{2}\.\d{2}\.\d{4} \d{2}:\d{2}", receipt["title"]), receipt
        expect(view.get_by_test_id("created-id")).to_have_text(receipt["dictation_id"])
        expect(view.get_by_test_id("submit-draft")).to_be_disabled()
        expect(view.get_by_test_id("receipt-saved")).to_have_text("Aufnahme gespeichert")
        expect(view.get_by_test_id("receipt-title")).to_have_text(receipt["title"])
        expect(view.get_by_test_id("receipt-arrived")).to_have_count(0)
        expect(view.get_by_test_id("receipt-services")).to_have_count(0)
        expect(view.get_by_test_id("draft-metadata")).to_be_visible()
        expect(view.get_by_test_id("status")).to_contain_text("Gespeichert.")
        expect(view.get_by_test_id("open-created")).to_have_attribute(
            "href", f'#/diktat/{receipt["dictation_id"]}')
        capture("saved")
        view.get_by_test_id("save-draft").click()
        submit = view.get_by_test_id("submit-draft")
        expect(submit).to_be_enabled()
        expect(submit).to_have_attribute("aria-keyshortcuts", "Alt+Shift+Enter")
        send_requests = []
        page.on("request", lambda request: send_requests.append(request.url)
                if request.method == "POST" and request.url.endswith("/send") else None)
        submit.focus()
        page.keyboard.press("Alt+Shift+Enter")
        preview = view.get_by_test_id("send-preview")
        target = "Alle berechtigten Schreibkräfte (lead-v860, typist-v860)"
        expect(preview.get_by_test_id("send-default")).to_have_text(target)
        expect(preview.get_by_test_id("send-default")).to_be_visible()
        page.keyboard.press("Alt+Shift+Enter")
        assert not send_requests
        preview.get_by_role("button", name="Abbrechen", exact=True).click()
        expect(submit).to_be_focused()
        submit.click()
        expect(preview.get_by_test_id("send-default")).to_have_text(target)
        preview.get_by_role("button", name="Jetzt einreichen").click()
        expect(view.get_by_test_id("status")).to_have_text("Eingereicht.")
        expect(view.get_by_test_id("send-receipt")).to_have_text("Ziel: " + target)
        expect(view.get_by_test_id("receipt-arrived")).to_have_count(0)
        expect(view.get_by_test_id("receipt-services")).to_have_text("Für diesen Bericht verfügbar: Schreibdienst V860")
        expect(view.get_by_role("link", name="Diktat öffnen")).to_be_visible()
        assert len(send_requests) == 1
        capture("submitted")
        support.capture_recorder_only(page, "desktop-recorder-sent-1280x720-light")
        assert page.url.endswith("/#/neu")
        assert page.evaluate("window.stockUploadUsed") is False
        assert posts == [app_base + "/upload"] * 2
        page.get_by_test_id("nav-recordings").click()
        row = page.locator(f'[data-row][data-id="{receipt["dictation_id"]}"]')
        expect(row).to_be_visible()
        expect(row).to_contain_text(receipt["title"])

        page.goto(app_base + "/#/neu")
        view.get_by_test_id("rec-start-notiz").click()
        view.get_by_test_id("rec-begin").click()
        page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 5")
        view.get_by_test_id("rec-stop").click()
        expect(view.get_by_test_id("send-destination")).to_have_count(0)
        with page.expect_response(app_base + "/upload") as upload:
            view.get_by_role("button", name="Aufnahme speichern", exact=True).click()
        assert upload.value.status == 202, upload.value.text()
        private = upload.value.json()
        assert private["recording_type"] == "notiz"
        expect(view.get_by_test_id("private-saved")).to_have_text("Gespeichert – nur für Sie sichtbar")
        view.get_by_test_id("open-created").click()
        trash_url = f'{app_base}/api/clinic/v1/recordings/{private["dictation_id"]}/trash'
        with page.expect_response(trash_url) as trashed:
            page.get_by_role("button", name="In den Papierkorb").click()
        assert trashed.value.status == 204
        page.get_by_test_id("nav-recordings").click()
        row = page.locator(f'[data-row][data-id="{private["dictation_id"]}"]')
        expect(row).to_have_count(0)
        page.get_by_role("button", name="Papierkorb", exact=True).click()
        expect(page.get_by_text(re.compile(r"Wird am .+ endgültig gelöscht\."))).to_be_visible()
        page.get_by_role("button", name="Wiederherstellen").click()
        expect(row).to_be_visible()
        _expect_restored_private_note(page, app_base, row, private["dictation_id"])
        expect(page.get_by_test_id("pending-shortcut")).to_have_count(0)
    finally:
        context.close()


@pytest.mark.parametrize('size', support.VIEWPORTS)
@pytest.mark.parametrize('theme', support.THEMES)
def test_desktop_file_confirmation(browser, app_base, recorder_author, size, theme):
    width, height = support.VIEWPORTS[size]
    context = browser.new_context(viewport={'width': width, 'height': height}, storage_state=recorder_author,
                                  **support.theme_context_options(theme))
    context.add_init_script(support.theme_init_script(theme))
    try:
        page = context.new_page()
        errors, transfers, submissions = [], [], []
        page.on('pageerror', lambda error: errors.append(str(error)))

        def track(request):
            if request.method == 'POST' and request.url == app_base + '/upload':
                transfers.append(request)
            if request.method == 'POST' and request.url.endswith('/send'):
                submissions.append(request)

        page.on('request', track)
        support._open_shell_view(page, app_base, '#/neu')
        view = page.get_by_test_id('clinic-recording-view')
        opener = view.get_by_test_id('mode-file')

        def capture(state):
            overflow = support.horizontal_overflow(page)
            assert not (overflow['document'] or overflow['body']), overflow
            out = os.environ.get('LY08_ARTIFACTS')
            if not out:
                return
            stem = Path(out) / f'ly08-{state}-{size}-{theme}'
            page.screenshot(path=stem.with_suffix('.png'), animations='disabled', caret='hide', full_page=True)
            html = page.evaluate('''staticPath => {
                const copy = document.documentElement.cloneNode(true);
                copy.querySelectorAll('script, [name="csrf-token"], [name="csrf_token"]').forEach(node => node.remove());
                for (const attr of ['href', 'src']) {
                    copy.querySelectorAll('[' + attr + '^="/static/"]').forEach(node =>
                        node.setAttribute(attr, staticPath + node.getAttribute(attr).slice(7)));
                }
                return '<!doctype html>\\n' + copy.outerHTML;
            }''', os.path.relpath(support.ROOT / 'static', stem.parent))
            stem.with_suffix('.html').write_text(html, encoding='utf-8')

        if width < 768:
            expect(view.get_by_test_id('rec-start')).to_be_visible()
            expect(opener).to_have_count(0)
            expect(view.locator('#crv-file')).to_have_count(0)
            capture('recording-templates')
            view.get_by_test_id('rec-start').click()
            expect(view.get_by_test_id('rec-begin')).to_be_visible()
            expect(opener).to_have_count(0)
            capture('recording-ready')
        else:
            opener.click()
            view.get_by_test_id('file-type-bericht').click()
            empty = view.get_by_role('button', name='Datei auswählen')
            expect(empty).to_be_enabled()
            expect(view.get_by_test_id('file-upload')).to_have_count(0)
            capture('empty')

            with io.BytesIO() as buffer:
                with wave.open(buffer, 'wb') as wav:
                    wav.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
                    wav.writeframes(b'\x01\x00' * 8000)
                audio = {'name': f'Synthetische Aufnahme {size} {theme}.wav', 'mimeType': 'audio/wav',
                         'buffer': buffer.getvalue()}
            picker = view.locator('#crv-file')
            with page.expect_file_chooser() as dialog:
                empty.click()
            dialog.value.set_files(audio)
            expect(view.get_by_test_id('file-name')).to_have_text(audio['name'])
            expect(view.get_by_test_id('file-destination')).to_have_text(
                'Ziel beim Einreichen: Alle berechtigten Schreibkräfte (lead-v860, typist-v860)')
            expect(view.get_by_role('heading', name='Ausgewählte Datei')).to_be_focused()
            confirm = view.get_by_role('button', name='Jetzt hochladen')
            cancel = view.get_by_role('button', name='Abbrechen', exact=True)
            for button in (confirm, cancel):
                box = button.bounding_box()
                assert box['width'] >= 48 and box['height'] >= 48
            capture('selected')

            cancel.click()
            expect(empty).to_be_focused()
            expect(view.get_by_test_id('file-confirmation')).to_have_count(0)
            assert transfers == []
            picker.set_input_files(audio)
            page.set_viewport_size({'width': 390, 'height': 844})
            expect(view.get_by_test_id('file-confirmation')).to_have_count(0)
            expect(opener).to_have_count(0)
            page.set_viewport_size({'width': width, 'height': height})
            expect(opener).to_be_visible()
            opener.click()
            view.get_by_test_id('file-type-bericht').click()
            picker.set_input_files(audio)
            with page.expect_response(app_base + '/upload') as transfer:
                confirm.click()
            assert transfer.value.status == 202, transfer.value.text()
            receipt = transfer.value.json()
            expect(view.get_by_test_id('created-id')).to_have_text(receipt['dictation_id'])
            expect(view.get_by_test_id('status')).to_contain_text('Noch nicht eingereicht')
            expect(view.get_by_test_id('draft-metadata')).to_be_visible()
            detail = context.request.get(app_base + f"/api/clinic/v1/dictations/{receipt['dictation_id']}/detail")
            assert detail.json()['status_axes']['workflow'] == 'neu_angelegt'
            assert receipt['recording_type'] == 'bericht'
            assert len(transfers) == 1
            view.get_by_test_id('edit-created-audio').scroll_into_view_if_needed()
            capture('saved')
        assert submissions == []
        assert errors == []
    finally:
        context.close()


def test_short_touch_tablet_has_no_file_picker(browser, app_base, recorder_author):
    context = browser.new_context(viewport={'width': 1023, 'height': 500}, has_touch=True, storage_state=recorder_author)
    try:
        page = context.new_page()
        support._open_shell_view(page, app_base, '#/neu')
        assert page.evaluate("matchMedia('(pointer: coarse)').matches && innerWidth === 1023")
        view = page.get_by_test_id('clinic-recording-view')
        view.get_by_test_id('rec-start').tap()
        expect(view.get_by_test_id('rec-begin')).to_be_visible()
        expect(view.get_by_test_id('mode-file')).to_have_count(0)
        expect(view.locator('#crv-file')).to_have_count(0)
        page.set_viewport_size({'width': 1024, 'height': 500})
        expect(view.get_by_test_id('mode-file')).to_be_visible()
    finally:
        context.close()


def test_private_note_can_be_saved_trashed_and_restored(browser, private_note_app):
    app_base = private_note_app
    context = browser.new_context(storage_state=support.login(browser, app_base, support.ROLES['author']))
    try:
        page = context.new_page()
        page.goto(app_base + "/#/neu")
        view = page.get_by_test_id("clinic-recording-view")
        view.get_by_test_id("rec-start-notiz").click()
        view.get_by_test_id("rec-begin").click()
        page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 5")
        sends = []
        page.on("request", lambda request: sends.append(request.url) if request.url.endswith("/send") else None)
        with page.expect_response(app_base + "/upload") as upload:
            view.get_by_test_id("rec-stop").click()
        assert upload.value.status == 202, upload.value.text()
        private = upload.value.json()
        assert private["recording_type"] == "notiz"
        expect(view.get_by_test_id("send-receipt")).to_have_text("Aufnahme gespeichert")
        expect(view.get_by_test_id("saved-routing")).to_have_text("Nur für mich sichtbar · nicht gesendet")
        expect(view.get_by_test_id("send-destination")).to_have_count(0)
        expect(view.get_by_test_id("receipt-saved")).to_have_count(0)
        expect(view.get_by_test_id("submit-draft")).to_have_count(0)
        expect(page).to_have_url(app_base + "/#/diktat/privat")
        private_view = page.get_by_test_id("clinic-private-recording")
        expect(private_view.get_by_text("Nur für mich", exact=True)).to_be_visible()
        expect(private_view.get_by_role("heading", name="Transkript", exact=True)).to_be_visible()
        expect(page.get_by_test_id("clinic-correction-view")).to_have_count(0)
        expect(page.get_by_role("region", name="Versand ans Sekretariat")).to_have_count(0)
        trash_button = private_view.get_by_role("button", name="Aufnahme löschen")
        trash_button.click()
        confirmation = page.get_by_role("alertdialog", name="Aufnahme löschen?")
        confirmation.get_by_role("button", name="Abbrechen").click()
        expect(private_view).to_be_visible()
        trash_button.click()
        with page.expect_response(app_base + f'/api/clinic/v1/recordings/{private["dictation_id"]}/trash') as trash:
            confirmation.get_by_role("button", name="In den Papierkorb").click()
        assert trash.value.status == 204, trash.value.text()
        page.get_by_test_id("nav-recordings").click()
        row = page.locator(f'[data-row][data-id="{private["dictation_id"]}"]')
        expect(row).to_have_count(0)
        page.get_by_role("button", name="Papierkorb", exact=True).click()
        expect(page.get_by_text(re.compile(r"Wird am .+ endgültig gelöscht\."))).to_be_visible()
        page.get_by_role("button", name="Wiederherstellen").click()
        expect(row).to_be_visible()
        _expect_restored_private_note(page, app_base, row, private["dictation_id"])
        expect(page.get_by_test_id("pending-shortcut")).to_have_count(0)
        assert sends == []
    finally:
        context.close()


def _expect_restored_private_note(page, base, row, dictation_id):
    expect(row.get_by_test_id("recording-status")).to_contain_text("Nur für Sie")
    expect(row).to_have_accessible_description(re.compile("Nur für Sie"))
    response = page.request.get(base + "/api/clinic/v1/recordings", params={"recording_type": "notiz"})
    assert response.ok, response.text()
    restored = next(item for item in response.json()["items"] if item["dictation_id"] == dictation_id)
    assert restored["recording_type"] == "notiz"
    assert restored["in_worklist"] is False


@pytest.fixture(scope="module")
def recorder_author(browser, app_base):
    return support.login(browser, app_base, support.ROLES["author"])


@pytest.mark.parametrize("size", support.VIEWPORTS)
@pytest.mark.parametrize("theme", support.THEMES)
def test_ploudrli_recorder_states(browser, app_base, recorder_author, size, theme):
    width, height = support.VIEWPORTS[size]
    context = browser.new_context(
        viewport={"width": width, "height": height},
        storage_state=recorder_author,
        **support.theme_context_options(theme),
    )
    try:
        context.add_init_script(support.theme_init_script(theme))
        context.add_init_script("""(() => {
            const devices = navigator.mediaDevices;
            if (!devices) return;
            const open = devices.getUserMedia.bind(devices);
            const enumerate = devices.enumerateDevices.bind(devices);
            window.microphoneRequests = 0;
            devices.getUserMedia = constraints => {
                window.microphoneRequests++;
                if (window.microphoneError) throw new DOMException('Synthetic microphone error', window.microphoneError);
                return open(constraints);
            };
            devices.enumerateDevices = async () => [
                ...await enumerate(),
                {kind: 'audioinput', deviceId: 'synthetic-desk', label: 'Synthetisches Tischmikrofon '.repeat(5)},
            ];
        })();""")
        page = context.new_page()
        errors = []
        posts = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda request: posts.append(request.url)
                if request.method == "POST" and re.search(r"/(?:upload|send)(?:$|\?)", request.url) else None)
        support.navigation.show_recording(page, app_base)
        view = page.get_by_test_id("clinic-recording-view")
        status = view.get_by_test_id("status")
        start = view.get_by_test_id("rec-begin")
        meter = view.get_by_role("meter", name="Browser-Aufnahmepegel")
        bars = view.get_by_test_id("recorder-meter-bars")
        microphone = view.get_by_label("Mikrofon", exact=True)
        settings = view.locator(".recorder-setup .recorder-settings")
        out = os.environ.get("RD01_ARTIFACTS")

        def capture(state):
            overflow = support.horizontal_overflow(page)
            assert not (overflow["document"] or overflow["body"]), overflow
            for target in view.locator("button:visible, summary:visible, a:visible").all():
                box = target.bounding_box()
                assert box and box["width"] >= 48 and box["height"] >= 48, target.inner_text()
            if not out:
                return
            stem = Path(out) / f"rd01-{state}-{size}-{theme}"
            stem.parent.mkdir(parents=True, exist_ok=True)
            view.evaluate("""el => {
                for (let node = el; node; node = node.parentElement) node.scrollTop = 0;
                window.scrollTo(0, 0);
            }""")
            page.screenshot(path=stem.with_suffix(".png"), animations="disabled", caret="hide")
            html = page.evaluate("""staticPath => {
                const copy = document.documentElement.cloneNode(true);
                copy.querySelectorAll('script, [name="csrf-token"], [name="csrf_token"]').forEach(node => node.remove());
                for (const attr of ['href', 'src']) {
                    copy.querySelectorAll('[' + attr + '^="/static/"]').forEach(node =>
                        node.setAttribute(attr, staticPath + node.getAttribute(attr).slice(7)));
                }
                return '<!doctype html>\\n' + copy.outerHTML;
            }""", os.path.relpath(support.ROOT / "static", stem.parent))
            stem.with_suffix(".html").write_text(html, encoding="utf-8")

        expect(page.locator("html")).to_have_class(re.compile(r"\bdark\b" if theme == "dark" else r"^(?!.*\bdark\b)"))
        capture("vorlagen")
        report = view.get_by_role("radio", name="Bericht", exact=True)
        report.focus()
        page.keyboard.press("Tab")
        expect(start).to_be_focused()
        assert start.evaluate("(el) => getComputedStyle(el).outlineStyle") == "solid"
        assert page.evaluate("window.microphoneRequests") == 0
        expect(status).to_have_text("Bereit zur Aufnahme")
        expect(settings).not_to_have_attribute("open", "")
        expect(meter).to_have_count(0)
        expect(bars.locator(".is-lit")).to_have_count(0)
        capture("bereit")

        if size == "390x844":
            page.set_viewport_size({"width": 320, "height": 640})
            assert not support.horizontal_overflow(page)["document"]
            expect(start).to_be_in_viewport()
            page.set_viewport_size({"width": width, "height": height})

        microphone.focus()
        expect(microphone).to_be_focused()
        expect(microphone.locator('option[value="synthetic-desk"]')).to_contain_text("Synthetisches Tischmikrofon")
        microphone.select_option("synthetic-desk")
        expect(microphone).to_have_value("synthetic-desk")
        capture("geraetewahl")
        microphone.select_option(label="Standardmikrofon")
        expect(microphone).to_have_value("")
        assert page.evaluate("window.microphoneRequests") == 0
        microphone.select_option("synthetic-desk")

        for error in ("NotAllowedError", "NotFoundError"):
            page.evaluate("error => { window.microphoneError = error; }", error)
            start.click()
            expect(view.get_by_role("heading", name="Mikrofon nicht verfügbar")).to_be_visible()
            expect(start).to_have_text("Aufnahme starten")
            expect(view.get_by_test_id("elapsed")).to_have_count(0)
            if width < 768:
                expect(view.get_by_test_id("mode-file")).to_have_count(0)
            else:
                expect(view.get_by_test_id("mode-file")).to_be_visible()
            if error == "NotAllowedError":
                expect(view.get_by_text("Erlauben Sie den Mikrofonzugriff", exact=False)).to_be_visible()
                capture("mikrofon")
            else:
                expect(view.get_by_text("Schliessen Sie es erneut an", exact=False)).to_be_visible()

        page.evaluate("window.microphoneError = null")
        microphone.select_option(label="Standardmikrofon")
        start.click()
        expect(view.get_by_role("heading", name="Aufnahme läuft")).to_be_visible()
        expect(status).to_have_text("Mikrofon zeichnet auf")
        expect(view.get_by_test_id("rec-stop")).to_be_focused()
        expect(meter).to_have_attribute("aria-valuenow", re.compile(r"^[1-9]\d*$"))
        expect(bars.locator(".is-lit").first).to_be_visible()
        expect(view.get_by_test_id("record-level-caption")).to_be_visible()
        elapsed = view.get_by_test_id("elapsed")
        expect(elapsed).not_to_have_text("00:00")
        expect(elapsed).to_have_attribute("aria-live", "off")
        capture("aufnahme")

        pause = view.get_by_test_id("rec-pause")
        pause.focus()
        page.keyboard.press("Enter")
        expect(view.get_by_role("heading", name="Aufnahme pausiert")).to_be_visible()
        expect(meter).to_have_attribute("aria-valuenow", "0")
        expect(meter).to_have_attribute("aria-valuetext", "Inaktiv")
        frozen = elapsed.inner_text()
        resume = view.get_by_test_id("rec-resume")
        expect(resume).to_be_focused()
        page.locator(".toast__body").filter(has_text="Aufnahme pausiert").wait_for(state="hidden")
        expect(elapsed).to_have_text(frozen)
        capture("pause")
        page.keyboard.press("Space")
        expect(pause).to_be_focused()
        expect(elapsed).not_to_have_text(frozen)
        view.get_by_test_id("rec-stop").click()
        expect(view.get_by_test_id("rec-send")).to_be_visible()
        assert posts == []
        assert errors == []
    finally:
        context.close()


def test_only_attested_managed_browser_retains_take_when_network_drops(browser, tmp_path):
    # Reuse the module's sync Playwright instance; a second sync_playwright() in the same process fails.
    source = support.SERVER.replace('server = make_server(', _STAGING_GRANT + '\nserver = make_server(')
    with support.serve_app(tmp_path, source) as base:
        session = support.login(browser, base, support.ROLES['author'])
        for managed in (False, True):
            context = browser.new_context(storage_state=session, service_workers='block')
            try:
                _check_offline_take(context, base, managed)
            finally:
                context.close()


def _check_offline_take(context, base, managed):
    page = context.new_page()
    path = '/api/clinic/v1/offline-web/capability'
    headers = {'x-clinic-channel': 'managed_web_offline'}
    if managed:
        headers.update({'x-clinic-client-cert-sha256': 'a' * 64,
                        'x-clinic-offline-proxy-secret': 'synthetic-ingress-fixture-' * 2})

    def attest(request_page):
        request_page.route('**' + path, lambda route: route.continue_(headers={**route.request.headers, **headers}))

    def unlock(offline_page):
        offline_page.get_by_label('Passphrase').fill('synthetic offline passphrase')
        offline_page.get_by_test_id('unlock').click()
        expect(offline_page.get_by_test_id('lock')).to_be_visible()

    attest(page)
    with page.expect_response(base + path) as checked:
        page.goto(base + '/#/offline')
    assert checked.value.json()['available'] is managed
    if managed:
        unlock(page)
    else:
        expect(page.get_by_test_id('notice')).to_contain_text('nicht freigegeben')

    page.evaluate("location.hash = '#/neu'")
    view = page.get_by_test_id('clinic-recording-view')
    view.get_by_test_id('rec-start').click()
    view.get_by_test_id('rec-begin').click()
    page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 5")
    view.get_by_test_id('rec-stop').click()
    context.set_offline(True)
    view.get_by_test_id('rec-send').click()
    expect(view.get_by_test_id('created-id')).to_have_count(0)
    if not managed:
        expect(view.get_by_test_id('status')).to_contain_text('wird nicht lokal gespeichert')
        assert not page.evaluate("(async () => (await indexedDB.databases()).some(d => d.name === 'clinic-managed-offline'))()")
        return

    expect(view.get_by_test_id('status')).to_contain_text('liegt verschlüsselt')
    assert page.evaluate("""() => new Promise((resolve, reject) => {
        const request = indexedDB.open('clinic-managed-offline');
        request.onerror = () => reject(request.error);
        request.onsuccess = () => {
            const read = request.result.transaction('encrypted').objectStore('encrypted').getAll();
            read.onsuccess = () => {
                request.result.close();
                resolve(read.result.some(record => !!record.ct && !record.audio && !record.title));
            };
            read.onerror = () => reject(read.error);
        };
    })""")
    context.set_offline(False)
    recovery = context.new_page()
    attest(recovery)
    recovery.set_viewport_size({'width': 1440, 'height': 900})
    recovery.goto(base + '/#/offline')
    unlock(recovery)
    row = recovery.get_by_test_id('draft')
    expect(row).to_be_visible()
    assert recovery.locator('.clinic-offline .table-wrap').evaluate(
        '(table) => table.scrollWidth === table.clientWidth'
    )
    for action in ('restore', 'discard'):
        bounds = row.get_by_test_id(action).bounding_box()
        assert bounds['width'] >= 48 and bounds['height'] >= 48 and 0 <= bounds['x'] <= 1440 - bounds['width']
    with recovery.expect_download() as restored:
        recovery.get_by_test_id('restore').click()
    assert restored.value.path().read_bytes().startswith(b'\x1a\x45\xdf\xa3')  # WebM header
    recovery.close()

    for size in support.MOBILE_VIEWPORTS:
        for theme in support.THEMES if os.environ.get('MB01_ARTIFACTS') else ('light',):
            with context.browser.new_context(storage_state=context.storage_state(indexed_db=True),
                                             **support.recorder_context_options(size),
                                             **support.theme_context_options(theme)) as mobile:
                mobile.add_init_script(support.theme_init_script(theme))
                recovery = mobile.new_page()
                if size == "820x1180":
                    recovery.set_viewport_size({"width": 820, "height": 480})
                errors = []
                recovery.on('pageerror', lambda error: errors.append(str(error)))
                attest(recovery)
                recovery.goto(base)
                support._wait_loading_overlay_gone(recovery)
                assert recovery.evaluate("matchMedia('(pointer: coarse)').matches")
                password = recovery.get_by_label('Passwort für gesicherte Aufnahmen')
                expect(password).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
                support.capture_recorder_only(recovery, f'recovery-locked-{size}-{theme}')
                password.fill('synthetic offline passphrase')
                recovery.get_by_role('button', name='Aufnahmen öffnen', exact=True).click()
                expect(recovery.get_by_test_id('clinic-recovery-notice')).to_contain_text('Entsperrt.')
                recover = recovery.get_by_role('listitem').filter(has_text='Aufnahme auf diesem Gerät gesichert')
                resume = recover.get_by_role('button', name='Weiter aufnehmen')
                expect(resume, f'Wiederherstellung bei {size}').to_be_enabled(timeout=10_000)
                assert not errors, errors
                assert resume.bounding_box()['height'] >= 48
                resume.click()
                restored = recovery.get_by_test_id('clinic-recording-view').locator('audio')
                expect(restored).to_be_visible()
                recovery.wait_for_function("""() => {
                    const audio = document.querySelector('[data-testid="clinic-recording-view"] audio');
                    return audio?.currentSrc.startsWith('blob:') && audio.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA
                        && Number.isFinite(audio.duration) && audio.duration > 0 && !audio.error;
                }""")
                continue_capture = recovery.get_by_role('button', name='Weiter aufnehmen', exact=True)
                expect(continue_capture).to_be_visible()
                expect(continue_capture).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
                expect(recovery.get_by_test_id('rec-open-file')).to_have_count(0)
                expect(recovery.get_by_test_id('rec-save-file')).to_have_count(0)
                support.capture_recorder_only(recovery, f'recovery-audio-{size}-{theme}')
                continue_capture.click()
                expect(recovery.get_by_test_id('rec-pause')).to_be_visible()
                recovery.get_by_test_id('rec-stop').click()

    page.route('**/upload', lambda route: route.fulfill(status=503), times=1)
    view.get_by_test_id('rec-send').click()
    expect(view.get_by_test_id('status')).to_contain_text('liegt verschlüsselt')
    expect(view.get_by_test_id('created-id')).to_have_count(0)
    with page.expect_response(base + '/upload') as upload:
        view.get_by_test_id('rec-send').click()
    assert upload.value.status == 202, upload.value.text()
    expect(view.get_by_test_id('created-id')).to_have_text(upload.value.json()['dictation_id'])
    page.evaluate("location.hash = '#/offline'")
    expect(page.get_by_test_id('no-drafts')).to_be_visible()


def test_protected_draft_before_submission(app_base, browser, role_states):
    wav = io.BytesIO()
    with wave.open(wav, 'wb') as audio:
        audio.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
        audio.writeframes(b'\x00\x01' * 16000)
    code = 'synthetic-draft-code'
    out = Path(os.environ['P165_ARTIFACTS']) if 'P165_ARTIFACTS' in os.environ else None
    static_root = os.path.relpath(support.ROOT / 'static', out) if out is not None else None

    def capture(page, state, size, theme):
        assert page.evaluate("document.documentElement.classList.contains('dark')") == (theme == 'dark')
        assert not support.horizontal_overflow(page)['document']
        if out is not None:
            stem = out / f'{state}-{size}-{theme}'
            page.screenshot(path=stem.with_suffix('.png'), animations='disabled', caret='hide')
            stem.with_suffix('.html').write_text(page.evaluate("""staticRoot => {
                const copy = document.documentElement.cloneNode(true);
                copy.querySelectorAll('script, meta[http-equiv], meta[name=csrf-token]').forEach(el => el.remove());
                copy.querySelectorAll('link[rel=stylesheet]').forEach(link => {
                    const url = new URL(link.getAttribute('href'), location.href);
                    if (url.origin !== location.origin) { link.remove(); return; }
                    link.href = staticRoot + url.pathname.split('/static')[1];
                });
                return '<!doctype html>' + copy.outerHTML;
            }""", static_root), encoding='utf-8')

    def open_page(role, size, theme):
        ctx = browser.new_context(storage_state=role_states[role], **support.recorder_context_options(size),
                                  **support.theme_context_options(theme))
        ctx.add_init_script(support.theme_init_script(theme))
        return ctx, ctx.new_page()

    for size in support.RECORDER_VIEWPORTS if out else ('1440x900', *support.MOBILE_VIEWPORTS):
        for theme in support.THEMES if out else ('light',):
            mobile = size in support.MOBILE_VIEWPORTS and size != "820x1180"
            author, page = open_page('author', size, theme)
            page.goto(app_base + '/#/neu')
            view = page.get_by_test_id('clinic-recording-view')
            expect(view.get_by_test_id('rec-begin')).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
            capture(page, 'recording-empty', size, theme)
            if mobile:
                expect(view.get_by_test_id('mode-file')).to_have_count(0)
            payload = wav.getvalue()[:-2] + bytes((list(support.RECORDER_VIEWPORTS).index(size), support.THEMES.index(theme)))
            recording = {'name': f'schutz-{size}-{theme}.wav', 'mimeType': 'audio/wav', 'buffer': payload}
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.on('console', lambda msg: errors.append(msg.text) if msg.type in ('warning', 'error') else None)
            receipt = _prepare_draft(page, app_base, view, recording, mobile)
            if not mobile:
                expect(view.get_by_test_id('status')).to_contain_text('Gespeichert')
            expect(view.get_by_test_id('created-id')).to_have_text(receipt['dictation_id'])
            assert not any('Vue warn' in error for error in errors), errors
            did = receipt['dictation_id']
            path = app_base + f'/api/clinic/v1/dictations/{did}'
            if mobile:
                view.get_by_label('Titel', exact=True).fill('Synthetische geschützte Aufnahme')
            view.get_by_test_id('save-draft').click()
            expect(view.get_by_test_id('submit-draft')).to_be_enabled()
            view.get_by_text('Diktat-Schutz (optional)', exact=True).click()
            enable = view.get_by_role('button', name='Schutz aktivieren')
            expect(enable).to_be_enabled()
            capture(page, 'recording-draft', size, theme)
            view.get_by_label('Schutzcode', exact=True).fill(code)
            view.get_by_role('checkbox').check()
            enable.click()
            expect(view.get_by_text('Der Schutz wurde aktiviert.', exact=True)).to_be_visible()
            view.get_by_test_id('submit-draft').click()
            preview = view.get_by_test_id('send-preview')
            default_target = 'Alle berechtigten Schreibkräfte (lead-v860, typist-v860)'
            expect(preview.get_by_test_id('send-default')).to_have_text(default_target)
            preview.get_by_role('button', name='Jetzt einreichen').click()
            expect(view.get_by_test_id('status')).to_have_text('Eingereicht.')
            expect(view.get_by_test_id('send-receipt')).to_have_text('Ziel: ' + default_target)
            author.close()

            detail_size = '1440x900' if mobile else size
            typist, page = open_page('typist', detail_size, theme)
            assert typist.request.get(path + '/detail').json()['protection_required'] is True
            support._show_recordings(page, app_base)
            page.evaluate("""id => document.querySelector('#app').__vue_app__._instance.proxy
                .openClinicDictation({dictationId: id, mode: 'player'})""", did)
            view = page.get_by_test_id('clinic-detail-view')
            expect(view.get_by_label('Schutzcode', exact=True)).to_be_visible()
            capture(page, f'detail-locked-from-{size}', detail_size, theme)
            view.get_by_label('Schutzcode', exact=True).fill('incorrect')
            view.get_by_role('button', name='Entsperren').click()
            expect(view.get_by_text('Code falsch oder keine Berechtigung.', exact=True)).to_be_visible()
            expect(view.locator('audio')).to_have_count(0)
            for suffix in ('/audio/derived', '/audio-revisions/current', '/correction'):
                assert typist.request.get(path + suffix).status == 404
            view.get_by_label('Schutzcode', exact=True).fill(code)
            view.get_by_role('button', name='Entsperren').click()
            expect(view.locator('audio')).to_be_attached()
            view.get_by_role('button', name='Wiedergabe starten').click()
            page.wait_for_function("document.querySelector('[data-testid=detail-playback] audio').currentTime > 0")
            assert typist.request.get(path + '/audio/derived').body().startswith(b'RIFF')
            assert 'text' in typist.request.get(path + '/correction').json()
            capture(page, f'detail-open-from-{size}', detail_size, theme)
            typist.close()

            outsider, page = open_page('lead', size, theme)
            csrf = outsider.request.get(app_base + '/api/csrf-token').json()['csrf_token']
            denied = outsider.request.post(path + '/unlock', data={'secret': code}, headers={'X-CSRF-Token': csrf})
            assert denied.status == 404
            for suffix in ('/detail', '/audio/derived', '/correction'):
                assert outsider.request.get(path + suffix).status == 404
            outsider.close()


def _prepare_draft(page, base, view, wav, mobile):
    if mobile:
        csrf = page.request.get(base + '/api/csrf-token').json()['csrf_token']
        upload = page.request.post(base + '/upload', headers={'X-CSRFToken': csrf}, multipart={'file': wav})
        assert upload.status == 202, upload.text()
        receipt = upload.json()
        page.get_by_role('button', name='Zu meinen offenen Aufnahmen').click()
        page.locator(f'[data-draft-id="{receipt["dictation_id"]}"]').get_by_role('button', name='Senden').click()
        return receipt
    view.get_by_test_id('mode-file').click()
    tiles = view.get_by_role('group', name='Was enthält die Audiodatei?')
    expect(tiles.get_by_role('button', pressed=False)).to_have_count(4)
    expect(view.locator('#crv-file')).to_be_disabled()
    tiles.get_by_test_id('file-type-bericht').click()
    expect(tiles.get_by_role('button', name=re.compile('Bericht'), pressed=True)).to_be_visible()
    view.locator('#crv-file').set_input_files(wav)
    with page.expect_response(lambda res: res.url == base + '/upload' and res.request.method == 'POST') as upload:
        view.get_by_test_id('file-upload').click()
    assert upload.value.status == 202, upload.value.text()
    return upload.value.json()


@pytest.mark.parametrize('size', support.RECORDER_VIEWPORTS)
@pytest.mark.parametrize('theme', support.THEMES)
def test_saved_draft_round_trip(browser, app_base, role_states, size, theme):
    width, height = support.RECORDER_VIEWPORTS[size]
    mobile = size in support.MOBILE_VIEWPORTS and size != "820x1180"
    author = browser.new_context(**support.recorder_context_options(size),
                                 storage_state=role_states['author'], **support.theme_context_options(theme))
    admin = browser.new_context(storage_state=role_states['admin'])
    try:
        author.add_init_script(support.theme_init_script(theme))
        page = author.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        support.navigation.show_recording(page, app_base, recorder_only=mobile)
        assert page.evaluate("document.documentElement.classList.contains('dark')") == (theme == 'dark')
        view = page.get_by_test_id('clinic-recording-view')
        out = os.environ.get('P04_ARTIFACTS')
        if out:
            page.screenshot(path=Path(out) / f'p04-empty-{size}-{theme}.png', full_page=True, animations='disabled')
        if mobile:
            expect(view.get_by_test_id('mode-file')).to_have_count(0)
        audio = io.BytesIO()
        with wave.open(audio, 'wb') as wav:
            wav.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
            wav.writeframes(bytes([width % 256, height % 256, len(theme), 0]) * 8000)
        recording = dict(name=f'synthetic-{size}-{theme}.wav', mimeType='audio/wav', buffer=audio.getvalue())
        receipt = _prepare_draft(page, app_base, view, recording, mobile)
        expect(view.get_by_test_id('created-id')).to_have_text(receipt['dictation_id'])
        form = view.get_by_test_id('draft-metadata')
        expect(view.get_by_test_id('draft-acceptance')).to_have_text('Abnahme: Nicht erforderlich')
        expect(view.get_by_test_id('submit-draft')).to_be_disabled()
        audio_edit = view.get_by_test_id('edit-created-audio')
        if mobile:
            expect(audio_edit).to_have_count(0)
        else:
            expect(audio_edit).to_be_enabled()
        form.get_by_label('Titel').fill('Synthetischer P04-Entwurf')
        form.get_by_label('Anmerkung').fill('Synthetische Anmerkung für den Versand.')
        form.get_by_label('Priorität').select_option(label='Dringend')
        form.get_by_label('Frist').fill('2026-07-20')
        path = app_base + '/api/clinic/v1/dictations/' + receipt['dictation_id']
        with page.expect_response(path + '/metadata') as save:
            view.get_by_test_id('save-draft').click()
        assert save.value.ok, save.value.text()
        expect(view.get_by_test_id('submit-draft')).to_be_enabled()
        if mobile:
            expect(audio_edit).to_have_count(0)
        else:
            expect(audio_edit).to_be_enabled()
        policy = admin.request.put(path + '/acceptance-policy', headers={
            'X-CSRF-Token': admin.request.get(app_base + '/api/csrf-token').json()['csrf_token'],
            'If-Match': '0', 'Idempotency-Key': str(uuid.uuid4()),
        }, data=dict(acceptance_required=True, approver_ids=[]))
        assert policy.ok, policy.text()
        if mobile:
            expect(view.get_by_test_id('open-created')).to_be_hidden()
            page.get_by_role('button', name='Zu meinen offenen Aufnahmen').click()
            page.locator(f'[data-draft-id="{receipt["dictation_id"]}"]').get_by_role('button', name='Senden').click()
        else:
            view.get_by_test_id('open-created').click()
            expect(page.get_by_role('heading', name='Schreibplatz')).to_be_visible()
            page.go_back()
        expect(form).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        expect(form.get_by_label('Titel')).to_have_value('Synthetischer P04-Entwurf')
        expect(form.get_by_label('Anmerkung')).to_have_value('Synthetische Anmerkung für den Versand.')
        expect(form.get_by_label('Priorität')).to_have_value('128')
        expect(form.get_by_label('Frist')).to_have_value('2026-07-20')
        expect(view.get_by_test_id('draft-acceptance')).to_have_text('Abnahme: Erforderlich')
        assert author.request.get(path + '/detail').json()['deadline_at'] == '2026-07-20T21:59:59Z'
        assert not errors, errors
        overflow = support.horizontal_overflow(page)
        assert not (overflow['document'] or overflow['body']), overflow
        if out:
            page.screenshot(path=Path(out) / f'p04-draft-{size}-{theme}.png', full_page=True, animations='disabled')
    finally:
        author.close()
        admin.close()


@pytest.fixture(scope='module')
def lost_confirmation_base(tmp_path_factory):
    seed = support.SERVER.replace(
        'server = make_server',
        '    from src.clinic import recipient_defaults\n'
        '    recipient_defaults.set_default(author.id, "staff_pool", actor_id=author.id,\n'
        '                                   expected_version=0, target_ids=[staff.id])\n'
        'server = make_server',
        1,
    )
    with support.serve_app(tmp_path_factory.mktemp('lost-confirmation'), seed) as base:
        yield base


@pytest.mark.parametrize('theme', support.THEMES)
@pytest.mark.parametrize('size', support.RECORDER_VIEWPORTS)
def test_lost_confirmations_keep_one_take_and_offer_keyboard_retry(browser, lost_confirmation_base, size, theme):
    app_base = lost_confirmation_base
    mobile = size in support.MOBILE_VIEWPORTS and size != "820x1180"
    context = browser.new_context(storage_state=support.login(browser, app_base, support.ROLES['author']),
                                  **support.recorder_context_options(size), **support.theme_context_options(theme))
    try:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        page.goto(app_base + '/#/neu')
        view = page.get_by_test_id('clinic-recording-view')
        support._wait_loading_overlay_gone(page)
        expect(view.get_by_test_id('rec-begin')).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
        expect(page.locator('html')).to_have_class(re.compile(r'\bdark\b' if theme == 'dark' else r'^(?!.*\bdark\b)'))
        support.OUT_DIR.mkdir(parents=True, exist_ok=True)
        static_path = os.path.relpath(support.ROOT / 'static', support.OUT_DIR)

        def capture(state):
            stem = support.OUT_DIR / f'pb-01-{state}-{size}-{theme}'
            page.screenshot(path=stem.with_suffix('.png'), animations='disabled')
            html = page.evaluate("""staticPath => {
                const copy = document.documentElement.cloneNode(true);
                copy.querySelectorAll('script, [name="csrf-token"], [name="csrf_token"]')
                    .forEach(node => node.remove());
                copy.querySelectorAll('[href^="/static/"], [src^="/static/"]').forEach(node => {
                    for (const name of ['href', 'src']) {
                        const value = node.getAttribute(name);
                        if (value?.startsWith('/static/')) node.setAttribute(name, staticPath + value.slice(7));
                    }
                });
                copy.querySelectorAll('[src^="blob:"]').forEach(node => node.removeAttribute('src'));
                return '<!doctype html>\\n' + copy.outerHTML;
            }""", static_path)
            stem.with_suffix('.html').write_text(html, encoding='utf-8')
            overflow = support.horizontal_overflow(page)
            assert not (overflow['document'] or overflow['body']), overflow

        capture('empty')
        view.get_by_test_id('rec-start').click()
        recognition = view.get_by_role('group', name='Automatisch in Text umwandeln?').get_by_role('radio', name='Nein')
        recognition.check()
        expect(recognition).to_be_checked()
        view.get_by_test_id('rec-begin').click()
        page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 2")
        send = view.get_by_test_id('rec-send')
        uploads = []
        sends = []
        send_keys = []

        def lose_upload(route):
            response = route.fetch()
            assert response.status == 202, response.text()
            uploads.append(response.json())
            route.abort()

        def lose_send(route):
            sends.append(route.request.post_data_json)
            send_keys.append(route.request.headers['idempotency-key'])
            if len(sends) == 1:
                response = route.fetch()
                assert response.status == 200, response.text()
                route.abort()
            else:
                route.fulfill(status=503)

        page.route('**/upload', lose_upload)
        page.route('**/api/clinic/v1/dictations/*/send', lose_send, times=2 if mobile else 1)
        view.get_by_test_id('rec-stop').click()
        expect(view.get_by_test_id('status')).to_contain_text('Speichern nicht bestätigt')
        expect(send).to_have_text('Erneut speichern')
        send.scroll_into_view_if_needed()
        expect(send).to_be_in_viewport(ratio=1)
        capture('unconfirmed-upload')
        detail_path = app_base + f'/api/clinic/v1/dictations/{uploads[0]["dictation_id"]}/detail'
        with page.expect_response(re.compile('/api/clinic/v1/recording-takes/')) as lookup:
            send.click()
        assert lookup.value.json() == uploads[0]
        assert page.request.get(detail_path).json()['use_speech_recognition'] is False
        if mobile:
            expect(view.get_by_test_id('status')).to_have_text('Sie müssen nichts tun – es wird automatisch erneut gesendet.')
            expect(view.get_by_test_id('status')).to_have_text('Aufnahme gespeichert. Einreichung nicht bestätigt.')
            expect(send).to_have_count(0)
            panel = view
        else:
            panel = page.get_by_role('region', name='Versand ans Sekretariat')
            expect(panel.get_by_test_id('send-destination')).to_have_text('Geht an: Schreibdienst V860')
            assert sends == []
            panel.get_by_role('button', name='An Schreibdienst V860 senden').click()
            expect(panel.get_by_role('status').filter(has_text='Einreichung nicht bestätigt')).to_be_visible()
        retry = panel.get_by_role('button', name='Erneut senden', exact=True)
        expect(retry).to_have_count(1)
        expect(retry).to_be_enabled()
        assert retry.bounding_box()['height'] >= 48
        expect(panel.get_by_text('Diktat-Schutz (optional)', exact=True)).not_to_be_visible()
        capture('failure')
        submitted = []
        page.on('request', lambda request: submitted.append(request) if request.url.endswith('/send') else None)

        if mobile:
            page.evaluate('document.activeElement.blur()')
            for _ in range(32):
                page.keyboard.press('Tab')
                if retry.evaluate('node => node === document.activeElement'):
                    break
        expect(retry).to_be_focused()
        page.keyboard.press('Enter')
        expect(panel.get_by_test_id('saved-routing')).to_have_text('Beim Sekretariat eingegangen')
        assert len(uploads) == 1
        assert len(sends) == (2 if mobile else 1)
        assert len(submitted) == 1
        expected = {'expected_version': 1}
        if mobile:
            expected['take_id'] = uploads[0]['take_id']
            assert all(key == expected['take_id'] for key in send_keys)
        assert sends == [expected] * len(sends)
        assert submitted[0].post_data_json == expected
        assert submitted[0].headers['idempotency-key'] == send_keys[0]
        if mobile:
            expect(view.get_by_test_id('open-created')).to_have_count(0)
            page.get_by_role('button', name='Zu meinen offenen Aufnahmen').click()
            recordings = page.get_by_role('region', name='Meine Aufnahmen')
            expect(recordings.get_by_role('heading', name='Meine Aufnahmen')).to_be_visible()
            expect(recordings.get_by_text('Keine offenen Aufnahmen.', exact=True)).to_be_visible()
            expect(recordings.locator(f'[data-draft-id="{uploads[0]["dictation_id"]}"]')).to_have_count(0)
        else:
            panel.get_by_role('button', name='Zur Übersicht', exact=True).click()
            listing = page.get_by_test_id('clinic-recordings-view')
            expect(listing.locator(f'[data-row][data-id="{uploads[0]["dictation_id"]}"]')).to_have_count(1)
    finally:
        context.close()


# PB-02: the clinic upload runs through XMLHttpRequest. This fake holds the /upload request back so the
# test can feed upload events, then lets the real request go to the server.
_HOLD_UPLOADS = '''() => {
    const Real = window.XMLHttpRequest;
    window.__heldUploads = [];
    window.XMLHttpRequest = class extends Real {
        open(method, url, ...rest) { this.__url = url; return super.open(method, url, ...rest); }
        send(body) {
            if (this.__url !== '/upload') return super.send(body);
            window.__heldUploads.push({ xhr: this, release: () => Real.prototype.send.call(this, body) });
        }
    };
}'''
_UPLOAD_EVENT = '''([type, loaded]) => {
    const { xhr } = window.__heldUploads.at(-1);
    xhr.upload['on' + type]({ type, loaded, total: 100, lengthComputable: true });
}'''
_SLOW = 'Die Verbindung ist langsam. Es geht weiter – Sie müssen nichts tun.'


@pytest.mark.parametrize('theme', support.THEMES)
@pytest.mark.parametrize('size', support.VIEWPORTS)
def test_send_shows_real_upload_progress_and_a_calm_slow_note(browser, app_base, size, theme):
    width, height = support.VIEWPORTS[size]
    context = browser.new_context(storage_state=support.login(browser, app_base, support.ROLES['author']),
                                  viewport={'width': width, 'height': height}, **support.theme_context_options(theme))
    try:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        support._open_shell_view(page, app_base, '#/neu')
        view = page.get_by_test_id('clinic-recording-view')
        expect(view.get_by_test_id('rec-begin')).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
        support.OUT_DIR.mkdir(parents=True, exist_ok=True)
        static_path = os.path.relpath(support.ROOT / 'static', support.OUT_DIR)

        def capture(state):
            stem = support.OUT_DIR / f'pb-02-{state}-{size}-{theme}'
            page.screenshot(path=stem.with_suffix('.png'), animations='disabled')
            html = page.evaluate("""staticPath => {
                const copy = document.documentElement.cloneNode(true);
                copy.querySelectorAll('script, [name="csrf-token"], [name="csrf_token"]')
                    .forEach(node => node.remove());
                copy.querySelectorAll('[href^="/static/"], [src^="/static/"]').forEach(node => {
                    for (const name of ['href', 'src']) {
                        const value = node.getAttribute(name);
                        if (value?.startsWith('/static/')) node.setAttribute(name, staticPath + value.slice(7));
                    }
                });
                copy.querySelectorAll('[src^="blob:"]').forEach(node => node.removeAttribute('src'));
                return '<!doctype html>\\n' + copy.outerHTML;
            }""", static_path)
            stem.with_suffix('.html').write_text(html, encoding='utf-8')
            overflow = support.horizontal_overflow(page)
            assert not (overflow['document'] or overflow['body']), overflow

        view.get_by_test_id('rec-start').click()
        view.get_by_test_id('rec-begin').click()
        page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 2")
        view.get_by_test_id('rec-stop').click()
        page.evaluate(_HOLD_UPLOADS)
        page.clock.install()
        # Freeze the page clock so only run_for() moves the 10 s watch.
        page.clock.pause_at(page.evaluate('Date.now()') + 1_000)
        status = view.get_by_test_id('status')
        spinners = page.locator('.fa-spin, .fa-spinner, .fa-circle-notch, .animate-spin, [class*="spinner"]')
        view.get_by_test_id('rec-send').click()
        page.wait_for_function('window.__heldUploads.length === 1')

        page.evaluate(_UPLOAD_EVENT, ['loadstart', 0])
        page.evaluate(_UPLOAD_EVENT, ['progress', 60])
        expect(status).to_have_text('Wird gesendet … 60 %')
        expect(view.get_by_test_id('upload-slow')).to_have_count(0)
        expect(spinners.filter(visible=True)).to_have_count(0)
        capture('progress')

        page.clock.run_for(9_999)
        expect(view.get_by_test_id('upload-slow')).to_have_count(0)
        page.clock.run_for(1)
        expect(view.get_by_test_id('upload-slow')).to_have_text(_SLOW)
        expect(status).to_have_text('Wird gesendet … 60 %' + _SLOW)
        expect(spinners.filter(visible=True)).to_have_count(0)
        capture('slow')

        page.evaluate(_UPLOAD_EVENT, ['progress', 80])
        expect(status).to_have_text('Wird gesendet … 80 %')
        page.evaluate(_UPLOAD_EVENT, ['load', 100])
        expect(status).to_have_text('Empfang wird bestätigt …')
        page.clock.resume()
        with page.expect_response(app_base + '/upload') as upload:
            page.evaluate('window.__heldUploads[0].release()')
        assert upload.value.status == 202, upload.value.text()
        expect(status).to_contain_text('Noch nicht eingereicht')
        view.get_by_test_id('save-draft').click()
        view.get_by_test_id('submit-draft').click()
        target = view.get_by_test_id('send-default')
        expect(target).not_to_be_empty()
        label = target.inner_text()
        view.get_by_role('button', name='Jetzt einreichen').click()
        expect(status).to_have_text('Eingereicht.')
        expect(view.get_by_test_id('send-receipt')).to_have_text(f'Ziel: {label}')
        expect(view.get_by_test_id('upload-slow')).to_have_count(0)
        assert page.evaluate('window.__heldUploads.length') == 1
    finally:
        context.close()
