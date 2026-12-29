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


def test_recovery_discard_conflict_preserves_local_audio(browser, app_base):
    context = browser.new_context(storage_state=support.login(browser, app_base, support.ROLES['author']))
    try:
        page = context.new_page()
        support._open_shell_view(page, app_base, '#/aufnahmen')
        db_module = '/static/js/modules/db/recording-persistence.js'
        remembered = 'speakr.serverRecordingSession'
        page.evaluate('''async ([modulePath, key]) => {
            const db = await import(modulePath);
            await db.startRecordingSession({ mode: 'microphone', mimeType: 'audio/webm' });
            await db.saveChunk(new Blob(['synthetic local audio']), 0);
            localStorage.setItem(key, JSON.stringify({ session_id: 'resumed', mime_type: 'audio/webm' }));
        }''', [db_module, remembered])

        def handle_session(route):
            if route.request.method == 'DELETE':
                route.fulfill(status=409, json={'code': 'session_finalizing', 'error': 'Die Sitzung wird abgeschlossen'})
            else:
                route.fulfill(json={'status': 'recording', 'chunk_count': 1, 'bytes_received': 21})

        session = app_base + '/upload/session/resumed'
        page.route(session, handle_session)
        page.reload()
        expect(page.get_by_role('heading', name='Aufnahme wiederherstellen')).to_be_visible()
        # Enable the stock IndexedDB cleanup for this synthetic scenario only.
        page.locator('#app').evaluate("app => app.dataset.clinicPersistentAudio = 'True'")
        with page.expect_response(session) as rejected:
            page.get_by_role('button', name='Verwerfen', exact=True).click()
        assert rejected.value.status == 409
        expect(page.get_by_role('heading', name='Aufnahme wiederherstellen')).to_be_hidden()
        assert page.evaluate('''async (path) => {
            const take = await (await import(path)).recoverRecording();
            return take && await take.chunks[0].text();
        }''', db_module) == 'synthetic local audio'
        expect(page.get_by_text('Die Aufnahme wird bereits gespeichert.', exact=True)).to_be_visible()
        expect(page.get_by_text('Aufnahme verworfen', exact=True)).to_have_count(0)
        assert page.evaluate('(key) => JSON.parse(localStorage.getItem(key)).session_id', remembered) == 'resumed'
    finally:
        context.close()


def test_recovery_can_retry_same_finalize_when_reload_cannot_read_status(browser, app_base):
    context = browser.new_context(storage_state=support.login(browser, app_base, support.ROLES['author']))
    try:
        page = context.new_page()
        page.add_init_script('''localStorage.setItem('speakr.serverRecordingSession',
            JSON.stringify({ session_id: 'resumed', mime_type: 'audio/webm' }));''')
        session = app_base + '/upload/session/resumed'
        page.route(session, lambda route: route.abort())
        posts = []

        def finalize(route):
            posts.append(route.request.post_data_json)
            if len(posts) == 1:
                route.abort()
            else:
                route.fulfill(status=202, json={'recording_id': 42, 'status': 'finalized'})

        page.route(session + '/finalize', finalize)
        support._open_shell_view(page, app_base, '#/aufnahmen')
        expect(page.get_by_role('heading', name='Aufnahme wiederherstellen')).to_be_visible(timeout=5000)
        with page.expect_response(session + '/finalize') as confirmed:
            page.get_by_role('button', name='Verarbeitung abschliessen').click()
        assert confirmed.value.json()['recording_id'] == 42
        assert posts == [{}, {}]
        expect(page.get_by_role('heading', name='Aufnahme wiederherstellen')).to_be_hidden()
        assert page.evaluate("localStorage.getItem('speakr.serverRecordingSession')") is None
    finally:
        context.close()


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

        expect(view.get_by_test_id("rec-begin")).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
        expect(view.locator('input:not([type="radio"][name="crv-recording-purpose"], [type="radio"][name="crv-recognition"])')).to_have_count(0)
        expect(view.get_by_role("textbox")).to_have_count(0)
        tiles = view.get_by_role("group", name="Was möchten Sie aufnehmen?")
        expect(tiles.get_by_role("radio")).to_have_count(4)
        expect(tiles.locator('[data-recording-type]')).to_have_count(4)
        expect(tiles.get_by_role("radio", name="Bericht Ans Sekretariat", exact=True)).to_be_checked()
        for kind in ("sitzung", "patientengespraech", "notiz"):
            expect(tiles.get_by_test_id(f"rec-start-{kind}").get_by_role("radio")).to_be_enabled()
        tiles.get_by_role("radio", name="Patientengespräch Nur für mich", exact=True).check()
        expect(view.locator("#crv-purpose-note")).to_have_text(
            "Informieren Sie die Patientin oder den Patienten vor der Aufnahme und holen Sie die Einwilligung ein.")
        tiles.get_by_role("radio", name="Persönliche Notizen Nur für mich", exact=True).check()
        expect(view.locator("#crv-purpose-note")).to_have_text("Für Ihre eigenen Gedanken. Bitte keine Patientendaten.")
        expect(view.get_by_test_id("recording-type")).to_have_count(0)
        expect(view.get_by_test_id("rec-stop")).to_have_count(0)
        capture("empty")
        posts = []
        page.on("request", lambda req: posts.append(req.url)
                if req.method == "POST" and req.url.startswith(app_base + "/upload") else None)
        page.evaluate("""() => {
            const app = document.querySelector('#app').__vue_app__._instance.proxy;
            window.stockUploadUsed = false;
            app.$watch(() => app.showUploadModal || app.uploadQueue.length > 0, used => {
                if (used) window.stockUploadUsed = true;
            }, { flush: 'sync', immediate: true });
        }""")
        view.get_by_test_id("rec-start").get_by_role("radio").check()
        view.get_by_test_id("rec-begin").click()
        page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 5")
        assert not posts
        page.route("**/upload", lambda route: route.fulfill(status=503), times=1)
        view.get_by_test_id("rec-stop").click()
        expect(view.get_by_test_id("send-destination")).to_have_count(0)
        expect(view.get_by_test_id("status")).to_have_text(
            "Speichern nicht bestätigt. Das Diktat wurde nicht gesendet. "
            "Die Aufnahme wird nicht lokal gespeichert und geht beim Schliessen dieses Tabs verloren.")
        capture("review")
        expect(view.get_by_test_id("rec-send")).to_have_text("Erneut speichern")
        expect(view.get_by_test_id("receipt-saved")).to_have_count(0)
        assert page.url.endswith("/#/neu")

        with page.expect_response(app_base + "/upload") as upload:
            view.get_by_test_id("rec-send").click()
        assert upload.value.status == 202, upload.value.text()
        receipt = upload.value.json()
        assert re.fullmatch(r"Diktat \d{2}\.\d{2}\.\d{4} \d{2}:\d{2}", receipt["title"]), receipt
        did = receipt["dictation_id"]
        # C8-M38, owner Q-PC-AUTOSEND: the desktop Bericht is sent after saving and the result view
        # stays on the recorder (was: jump to the editor and send there by hand).
        done = view.get_by_test_id("created")
        expect(done.get_by_test_id("send-receipt")).to_have_text("Aufnahme gespeichert")
        expect(done.get_by_test_id("saved-routing")).to_have_text("Beim Sekretariat eingegangen")
        assert page.request.get(app_base + f"/api/clinic/v1/dictations/{did}/detail").json()["status_axes"]["workflow"] != "neu_angelegt"
        expect(done.get_by_test_id("another")).to_be_enabled()
        capture("submitted")
        expect(page).to_have_url(app_base + "/#/neu")
        assert page.evaluate("window.stockUploadUsed") is False
        assert posts == [app_base + "/upload"] * 2
        page.get_by_test_id("nav-recordings").click()
        row = page.locator(f'[data-row][data-id="{receipt["dictation_id"]}"]')
        expect(row).to_be_visible()
        expect(row).to_contain_text(receipt["title"])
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
            batch_opener = view.get_by_test_id('files-select')
            expect(batch_opener).to_be_visible()
            expect(empty).to_have_class(re.compile(r'\bprimary\b'))
            batch_opener.click()
            expect(view.get_by_test_id('batch-upload')).to_have_class(re.compile(r'\baccent\b'))
            expect(empty).not_to_have_class(re.compile(r'\bprimary\b'))
            view.get_by_test_id('batch-close').click()
            expect(empty).to_have_class(re.compile(r'\bprimary\b'))
            expect(view.get_by_test_id('file-upload')).to_have_count(0)
            capture('empty')

            with io.BytesIO() as buffer:
                with wave.open(buffer, 'wb') as wav:
                    wav.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
                    wav.writeframes(b'\x01\x00' * 8000)
                audio = {'name': f'Synthetische Aufnahme {size} {theme}.wav', 'mimeType': 'audio/wav',
                         'buffer': buffer.getvalue()}
            picker = view.locator('#crv-file')
            empty.focus()
            original_position = view.get_by_test_id('file-type-bericht').bounding_box()
            with page.expect_file_chooser() as dialog:
                empty.click()
            dialog.value.set_files(audio)
            expect(view.get_by_test_id('file-name')).to_have_text(audio['name'])
            expect(view.locator('dialog.clinic-dialog:modal')).to_have_accessible_name('Ausgewählte Datei')
            assert view.get_by_test_id('file-type-bericht').bounding_box() == original_position
            expect(view.get_by_test_id('file-destination')).to_have_text(
                'Ziel beim Einreichen: Alle berechtigten Schreibkräfte (lead-v860, typist-v860)')
            confirm = view.get_by_role('button', name='Jetzt hochladen')
            cancel = view.get_by_role('button', name='Abbrechen', exact=True)
            expect(cancel).to_be_focused()
            for button in (confirm, cancel):
                box = button.bounding_box()
                assert box['width'] >= 48 and box['height'] >= 48
            capture('selected')

            page.keyboard.press('Escape')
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


def test_wide_touch_tablet_has_no_file_picker(browser, app_base, recorder_author):
    context = browser.new_context(viewport={'width': 1024, 'height': 768}, has_touch=True, storage_state=recorder_author)
    try:
        page = context.new_page()
        support._open_shell_view(page, app_base, '#/neu')
        assert page.evaluate("matchMedia('(pointer: coarse)').matches && innerWidth === 1024")
        view = page.get_by_test_id('clinic-recording-view')
        view.get_by_test_id('rec-start').tap()
        expect(view.get_by_test_id('rec-begin')).to_be_visible()
        expect(view.get_by_test_id('mode-file')).to_have_count(0)
        expect(view.locator('#crv-file')).to_have_count(0)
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
        expect(view.get_by_test_id("send-destination")).to_have_count(0)
        with page.expect_response(app_base + "/upload") as upload:
            view.get_by_test_id("rec-stop").click()
        assert upload.value.status == 202, upload.value.text()
        private = upload.value.json()
        assert private["recording_type"] == "notiz"
        expect(page).to_have_url(app_base + '/#/diktat/privat')
        expect(view).to_be_hidden()
        details = page.get_by_test_id("clinic-private-recording")
        expect(details.get_by_role("heading", name=private["title"], exact=True)).to_be_visible()
        expect(details.get_by_text("Nur für mich", exact=True)).to_be_visible()
        expect(details.get_by_test_id("confirm-send")).to_have_count(0)
        assert page.evaluate("history.state.dictationId") == private["dictation_id"]
        details.get_by_role("button", name="Aufnahme löschen", exact=True).click()
        confirmation = page.get_by_role("alertdialog", name="Aufnahme löschen?", exact=True)
        expect(confirmation).to_be_visible()
        with page.expect_response(app_base + f'/api/clinic/v1/recordings/{private["dictation_id"]}/trash') as trash:
            confirmation.get_by_role("button", name="In den Papierkorb", exact=True).click()
        assert trash.value.status == 204, trash.value.text()
        page.get_by_test_id("nav-recordings").click()
        row = page.locator(f'[data-row][data-id="{private["dictation_id"]}"]')
        expect(row).to_have_count(0)
        trash_button = page.get_by_role("button", name="Papierkorb", exact=True)
        trash_button.press("Enter")
        trash_dialog = page.locator("dialog.clinic-dialog:modal")
        expect(trash_dialog).to_have_accessible_name("Papierkorb")
        expect(trash_dialog.get_by_text(re.compile(r"Wird am .+ endgültig gelöscht\."))).to_be_visible()
        page.keyboard.press("Escape")
        expect(trash_button).to_be_focused()
        trash_button.press("Enter")
        trash_dialog.get_by_role("button", name="Wiederherstellen").click()
        expect(row).to_be_visible()
        trash_dialog.get_by_role("button", name="Schliessen").click()
        restored = page.request.get(app_base + '/api/clinic/v1/recordings?recording_type=notiz')
        assert restored.ok
        restored_types = [item['recording_type'] for item in restored.json()['items']
                          if item['dictation_id'] == private['dictation_id']]
        assert restored_types == ['notiz']
        recording_type = row.get_by_test_id("recording-type")
        expect(recording_type).to_be_visible()
        expect(recording_type).to_have_text("Persönliche Notizen")
        expect(row.get_by_test_id("recording-status")).to_have_text("Arbeitsstand: Nur für Sie")
        expect(page.get_by_test_id("pending-shortcut")).to_have_count(0)
    finally:
        context.close()


@pytest.fixture(scope="module")
def recorder_author(browser, app_base):
    return support.login(browser, app_base, support.ROLES["author"])


@pytest.mark.parametrize("size", ("1440x900", "390x844"))
@pytest.mark.parametrize("theme", support.THEMES)
def test_more_settings_summary_has_button_styling(browser, app_base, recorder_author, size, theme):
    width, _ = support.RECORDER_VIEWPORTS[size]
    context = browser.new_context(storage_state=recorder_author, **support.recorder_context_options(size),
                                  **support.theme_context_options(theme))
    try:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        support.navigation.show_recording(page, app_base, recorder_only=size in support.MOBILE_VIEWPORTS)
        view = page.get_by_test_id("clinic-recording-view")
        details = view.locator('dialog.clinic-dialog[aria-labelledby="recorderSetupDialog-title"]')
        summary = view.locator('.recorder-setup-settings button[aria-haspopup="dialog"]')
        expect(summary.locator("span").first).to_have_text("Weitere Einstellungen")
        expect(details).not_to_have_attribute("open", "")
        summary.focus()
        expect(summary).to_be_focused()
        assert summary.evaluate("el => el.matches(':focus-visible')")
        metrics = summary.evaluate("""el => {
            const style = getComputedStyle(el);
            const rect = el.getBoundingClientRect();
            const color = value => {
                const zeroAlpha = value.startsWith("rgba(") && value.endsWith(", 0)");
                return zeroAlpha || value.endsWith(" / 0)") ? "transparent" : value;
            };
            let surface = el.parentElement;
            while (surface.parentElement && color(getComputedStyle(surface).backgroundColor) === "transparent") {
                surface = surface.parentElement;
            }
            return {
                surfaceColor: color(getComputedStyle(surface).backgroundColor),
                width: rect.width,
                height: rect.height,
                borderWidth: style.borderTopWidth,
                borderStyle: style.borderTopStyle,
                borderColor: color(style.borderTopColor),
                backgroundColor: color(style.backgroundColor),
                outlineWidth: style.outlineWidth,
                outlineStyle: style.outlineStyle,
                outlineColor: color(style.outlineColor),
            };
        }""")
        if out := os.environ.get("RD01_ARTIFACTS"):
            stem = Path(out) / f"c8-button-{size}-{theme}-focus"
            stem.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=stem.with_suffix(".png"), full_page=True, animations="disabled", caret="hide")

        summary.press("Enter")
        expect(details).to_have_attribute("open", "")
        expect(view.get_by_test_id("vox-toggle")).to_be_visible()
        page.keyboard.press("Escape")
        expect(details).not_to_have_attribute("open", "")
        expect(summary).to_be_focused()
        expect(view.get_by_test_id("vox-toggle")).to_be_hidden()
        print(f"C8-BUTTON {size} {theme}: {metrics}")

        minimum = 48 if width == 390 else 44
        assert metrics["width"] >= minimum and metrics["height"] >= minimum
        invisible = {"transparent", metrics["surfaceColor"]}
        assert metrics["outlineColor"] not in invisible
        assert metrics["outlineStyle"] not in {"none", "hidden"} and float(metrics["outlineWidth"][:-2]) > 0
        has_border = (
            metrics["borderStyle"] not in {"none", "hidden"}
            and float(metrics["borderWidth"][:-2]) > 0
            and metrics["borderColor"] not in invisible
        )
        has_fill = metrics["backgroundColor"] not in invisible
        assert has_border or has_fill, metrics
    finally:
        context.close()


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
        settings = view.locator('dialog.clinic-dialog[aria-labelledby="recorderSetupDialog-title"]')
        out = os.environ.get("RD01_ARTIFACTS")

        def capture(state):
            overflow = support.horizontal_overflow(page)
            assert not (overflow["document"] or overflow["body"]), overflow
            targets = view.locator("button:visible, summary:visible, a:visible, label.recorder-purpose:visible")
            for target in targets.or_(microphone.filter(visible=True)).all():
                box = target.bounding_box()
                assert box and box["width"] >= 48 and box["height"] >= 48, target.evaluate("el => el.outerHTML")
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
        view.get_by_test_id("rec-start").get_by_role("radio").focus()
        page.keyboard.press("Tab")
        recognition = view.get_by_role("group", name="Automatisch in Text umwandeln?", exact=True)
        default_recognition = recognition.get_by_role("radio", name="Ja", exact=True)
        expect(default_recognition).to_be_checked()
        expect(default_recognition).to_be_focused()
        page.keyboard.press("Tab")
        expect(view.get_by_role("heading", name="Neue Aufnahme", exact=True)).to_be_visible()
        expect(start).to_be_focused()
        assert start.evaluate("(el) => getComputedStyle(el).outlineStyle") == "solid"
        assert page.evaluate("window.microphoneRequests") == 0
        expect(status).to_have_text("Bereit zur Aufnahme")
        expect(settings).not_to_have_attribute("open", "")
        expect(meter).to_have_count(0)
        expect(bars).to_have_count(0)
        capture("bereit")

        if size == "390x844":
            page.set_viewport_size({"width": 320, "height": 640})
            assert not support.horizontal_overflow(page)["document"]
            expect(start).to_be_in_viewport()
            page.set_viewport_size({"width": width, "height": height})

        expect(microphone).to_be_visible()
        expect(microphone.locator('option[value="synthetic-desk"]')).to_contain_text("Synthetisches Tischmikrofon")
        capture("geraetewahl")
        page.keyboard.press("Tab")
        expect(microphone).to_be_focused()
        page.keyboard.press("End")
        expect(microphone).to_have_value("synthetic-desk")
        expect(microphone).to_be_focused()
        page.keyboard.press("Home")
        expect(microphone).to_have_value("")
        expect(microphone.locator("option:checked")).to_have_text("Standardmikrofon")
        expect(microphone).to_be_focused()
        assert page.evaluate("window.microphoneRequests") == 0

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
        expect(bars.locator(".is-lit")).to_have_count(0)
        frozen = elapsed.inner_text()
        resume = view.get_by_test_id("rec-resume")
        expect(resume).to_be_focused()
        page.locator(".toast__body").filter(has_text="Aufnahme pausiert").wait_for(state="hidden")
        expect(elapsed).to_have_text(frozen)
        capture("pause")
        page.keyboard.press("Space")
        expect(pause).to_be_focused()
        expect(elapsed).not_to_have_text(frozen)
        assert posts == []
        with page.expect_response(app_base + "/upload") as saved:
            view.get_by_test_id("rec-stop").click()
        assert saved.value.status == 202, saved.value.text()
        # C8-M38, owner Q-PC-AUTOSEND: the result view stays (was: jump to the editor).
        expect(view.get_by_test_id("send-receipt")).to_have_text("Aufnahme gespeichert")
        expect(page).to_have_url(app_base + "/#/neu")
        assert len(posts) == 1
        assert errors == []
    finally:
        context.close()


def test_ios_wake_lock_warning_belongs_to_the_active_take(browser, recorder_retry_base):
    base = recorder_retry_base
    with browser.new_context(
        storage_state=support.login(browser, base, support.ROLES['author']),
        **support.recorder_context_options('390x844'),
    ) as context:
        context.add_init_script("""(() => {
            Object.defineProperty(navigator, 'userAgent', { value: 'Mozilla/5.0 (iPhone)' });
            window.wakeLockPlays = [];
            const play = HTMLMediaElement.prototype.play;
            HTMLMediaElement.prototype.play = function () {
                if (!this.src.startsWith('data:audio/mp3')) return play.call(this);
                return new Promise((resolve, reject) => window.wakeLockPlays.push({ resolve, reject }));
            };
        })();""")
        page = context.new_page()
        support._open_shell_view(page, base, '#/neu')
        view = page.get_by_test_id('clinic-recording-view')
        warning_text = 'Unter iOS kann sich der Bildschirm sperren.'
        warning = view.get_by_test_id('ios-wake-lock-warning')
        page.evaluate("""text => {
            const selector = '[data-testid="ios-wake-lock-warning"], #toastContainer .toast--warning';
            window.wakeLockWarnings = 0;
            new MutationObserver(records => {
                for (const record of records) {
                    for (const node of record.addedNodes) {
                        if (node.matches?.(selector) && node.textContent.includes(text)) window.wakeLockWarnings++;
                    }
                }
            }).observe(document.body, { childList: true, subtree: true });
        }""", warning_text)

        view.get_by_test_id('rec-begin').click()
        page.wait_for_function('window.wakeLockPlays.length === 1')
        page.wait_for_function("document.querySelector('[data-testid=elapsed]').textContent !== '00:00'")
        with page.expect_response(base + '/upload') as upload:
            view.get_by_test_id('rec-stop').click()
        assert upload.value.status == 202, upload.value.text()
        expect(view.get_by_test_id('send-receipt')).to_have_text('Aufnahme gespeichert')
        page.evaluate("window.wakeLockPlays[0].reject(new DOMException('late failure', 'AbortError'))")
        expect(warning).to_have_count(0)
        assert page.evaluate('window.wakeLockWarnings') == 0

        view.get_by_test_id('another').click()
        view.get_by_test_id('rec-begin').click()
        page.wait_for_function('window.wakeLockPlays.length === 2')
        page.evaluate("window.wakeLockPlays[1].reject(new DOMException('play blocked', 'NotAllowedError'))")
        expect(warning).to_contain_text(warning_text)
        assert page.evaluate('window.wakeLockWarnings') == 1
        page.evaluate("""() => {
            const app = document.querySelector('#app').__vue_app__._instance.proxy;
            void app.acquireWakeLock(true);
            window.wakeLockPlays[2].resolve();
        }""")
        expect(warning).to_have_count(0)

        # The browser updates MediaRecorder.state before dispatching its queued stop event.
        page.evaluate("""() => {
            const app = document.querySelector('#app').__vue_app__._instance.proxy;
            void app.acquireWakeLock(true);
            app.mediaRecorder.stop();
            if (!app.isRecording || app.mediaRecorder.state !== 'inactive') {
                throw new Error('Expected inactive recorder before the stop event');
            }
            window.wakeLockPlays[3].reject(new DOMException('capture ended', 'AbortError'));
        }""")
        expect(view.get_by_test_id('rec-pause')).to_have_count(0)
        expect(warning).to_have_count(0)
        assert page.evaluate('window.wakeLockWarnings') == 1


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
        expect(page.get_by_test_id('notice')).to_contain_text('Für dieses Gerät sind lokale Entwürfe gesperrt.')

    page.evaluate("location.hash = '#/neu'")
    view = page.get_by_test_id('clinic-recording-view')
    view.get_by_test_id('rec-start').click()
    view.get_by_test_id('rec-begin').click()
    page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 5")
    context.set_offline(True)
    view.get_by_test_id('rec-stop').click()
    expect(view.get_by_test_id('created-id')).to_have_count(0)
    if not managed:
        expect(view.get_by_test_id('status')).to_contain_text('wird nicht lokal gespeichert')
        expect(view.get_by_test_id('status')).to_contain_text('geht beim Schliessen dieses Tabs verloren')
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
                errors = []
                recovery.on('pageerror', lambda error: errors.append(str(error)))
                attest(recovery)
                recovery.goto(base)
                support._wait_loading_overlay_gone(recovery)
                assert recovery.evaluate("matchMedia('(pointer: coarse)').matches")
                password = recovery.get_by_label('Passwort für gesicherte Aufnahmen')
                expect(password).to_be_visible()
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
                expect(recovery.get_by_test_id('rec-open-file')).to_have_count(0)
                expect(recovery.get_by_test_id('rec-save-file')).to_have_count(0)
                support.capture_recorder_only(recovery, f'recovery-audio-{size}-{theme}')
                continue_capture.click()
                expect(recovery.get_by_test_id('rec-pause')).to_be_visible()
                recovery.get_by_test_id('rec-stop').click()

    expect(view.get_by_test_id('status')).to_contain_text('liegt verschlüsselt')
    expect(view.get_by_test_id('created-id')).to_have_count(0)
    with page.expect_response(base + '/upload') as upload:
        view.get_by_test_id('rec-send').click()
    assert upload.value.status == 202, upload.value.text()
    # C8-M38, owner Q-PC-AUTOSEND: the result view stays (was: jump to the editor).
    expect(view.get_by_test_id('send-receipt')).to_have_text('Aufnahme gespeichert')
    expect(page).to_have_url(base + '/#/neu')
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
            mobile = size in support.MOBILE_VIEWPORTS
            author, page = open_page('author', size, theme)
            page.goto(app_base + '/#/neu')
            view = page.get_by_test_id('clinic-recording-view')
            expect(view.get_by_test_id('rec-start')).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
            capture(page, 'recording-empty', size, theme)
            payload = wav.getvalue()[:-2] + bytes((list(support.RECORDER_VIEWPORTS).index(size), support.THEMES.index(theme)))
            recording = {'name': f'schutz-{size}-{theme}.wav', 'mimeType': 'audio/wav', 'buffer': payload}
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.on('console', lambda msg: errors.append(msg.text) if msg.type in ('warning', 'error') else None)
            receipt = _prepare_draft(page, app_base, view, recording, mobile)
            did = receipt['dictation_id']
            path = app_base + f'/api/clinic/v1/dictations/{did}'
            if not mobile:
                expect(view.get_by_test_id('status')).to_contain_text('Gespeichert')
                expect(view.get_by_test_id('created-id')).to_have_text(did)
                view.get_by_test_id('save-draft').click()
                expect(view.get_by_test_id('submit-draft')).to_be_enabled()
            else:
                capture(page, 'recording-draft', size, theme)
                author.close()
                author, page = open_page('author', '1440x900', theme)
                view = _open_report_draft(page, app_base, did)
            assert not any('Vue warn' in error for error in errors), errors
            if not mobile:
                view.get_by_role('button', name='Diktat-Schutz (optional)', exact=True).click()
            enable = view.get_by_role('button', name='Schutz aktivieren')
            expect(enable).to_be_enabled()
            if not mobile:
                capture(page, 'recording-draft', size, theme)
            view.get_by_label('Schutzcode', exact=True).fill(code)
            view.get_by_role('checkbox', name='Ich bestätige, dass der Schutz für dieses Diktat gesetzt wird.', exact=True).check()
            enable.click()
            expect(view.get_by_text('Der Schutz wurde aktiviert.', exact=True)).to_be_visible()
            view.locator('dialog.clinic-dialog:modal').get_by_role('button', name='Schliessen').click()
            if mobile:
                expect(view.get_by_test_id('send-destination')).to_have_text('Geht an: Schreibdienst V860')
                view.get_by_role('button', name='Ans Sekretariat senden', exact=True).click()
                expect(view.get_by_test_id('saved-routing')).to_have_text('Beim Sekretariat eingegangen')
            else:
                view.get_by_test_id('submit-draft').click()
                preview = view.get_by_test_id('send-preview')
                default = preview.get_by_test_id('send-default')
                expect(default).not_to_be_empty()
                label = default.inner_text()
                preview.get_by_role('button', name='Jetzt einreichen').click()
                expect(view.get_by_test_id('status')).to_have_text(f'Eingereicht. Ziel: {label}')
                expect(view.get_by_test_id('send-receipt')).to_have_text(f'Ziel: {label}')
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
        row = page.locator(f'[data-draft-id="{receipt["dictation_id"]}"]')
        expect(row.get_by_test_id('recording-type')).to_have_text('Bericht', timeout=support.SHOW_TIMEOUT_MS)
        row.get_by_role('button', name='Aufnahme öffnen', exact=True).click()
        expect(page).to_have_url(base + '/#/neu')
        expect(page.get_by_role('heading', name='Aufnahme beendet', exact=True)).to_be_visible()
        expect(page.get_by_test_id('draft-metadata')).to_have_count(0)
        expect(page.get_by_test_id('edit-created-audio')).to_have_count(0)
        expect(page.get_by_test_id('clinic-correction-view')).to_have_count(0)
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


def _open_report_draft(page, base, did):
    support._show_recordings(page, base)
    page.locator(f'[data-row][data-id="{did}"]').click()
    expect(page).to_have_url(base + f'/#/diktat/{did}')
    expect(page.get_by_role('heading', name='Schreibplatz', exact=True)).to_be_visible()
    report = page.get_by_role('region', name='Versand ans Sekretariat', exact=True)
    report.get_by_role('button', name='Details (optional)', exact=True).click()
    expect(report.get_by_test_id('draft-metadata')).to_be_visible()
    return report


@pytest.mark.parametrize('size', support.RECORDER_VIEWPORTS)
@pytest.mark.parametrize('theme', support.THEMES)
def test_saved_draft_round_trip(browser, app_base, role_states, size, theme):
    width, height = support.RECORDER_VIEWPORTS[size]
    mobile = size in support.MOBILE_VIEWPORTS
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
        did = receipt['dictation_id']
        if mobile:
            author.close()
            author = browser.new_context(viewport={'width': 1440, 'height': 900},
                                         storage_state=role_states['author'], **support.theme_context_options(theme))
            author.add_init_script(support.theme_init_script(theme))
            page = author.new_page()
            page.on('pageerror', lambda error: errors.append(str(error)))
        else:
            expect(view.get_by_test_id('created-id')).to_have_text(did)
            expect(view.get_by_test_id('edit-created-audio')).to_be_enabled()
            expect(view.get_by_test_id('submit-draft')).to_be_disabled()
        report = _open_report_draft(page, app_base, did)
        form = report.get_by_test_id('draft-metadata')
        send = report.get_by_test_id('confirm-send')
        expect(report.get_by_test_id('draft-acceptance')).to_have_text('Abnahme: Nicht erforderlich')
        form.get_by_label('Titel').fill('Synthetischer P04-Entwurf')
        form.get_by_label('Anmerkung').fill('Synthetische Anmerkung für den Versand.')
        form.get_by_label('Priorität').select_option(label='Dringend')
        form.get_by_label('Frist').fill('20.07.2026')
        expect(send).to_be_disabled()
        path = app_base + '/api/clinic/v1/dictations/' + did
        with page.expect_response(path + '/metadata') as save:
            form.get_by_test_id('save-draft').click()
        assert save.value.ok, save.value.text()
        expect(send).to_be_enabled()
        policy = admin.request.put(path + '/acceptance-policy', headers={
            'X-CSRF-Token': admin.request.get(app_base + '/api/csrf-token').json()['csrf_token'],
            'If-Match': '0', 'Idempotency-Key': str(uuid.uuid4()),
        }, data=dict(acceptance_required=True, approver_ids=[]))
        assert policy.ok, policy.text()
        report = _open_report_draft(page, app_base, did)
        expect(form.get_by_label('Titel')).to_have_value('Synthetischer P04-Entwurf')
        expect(form.get_by_label('Anmerkung')).to_have_value('Synthetische Anmerkung für den Versand.')
        expect(form.get_by_label('Priorität')).to_have_value('128')
        expect(form.get_by_label('Frist')).to_have_value('20.07.2026')
        expect(report.get_by_test_id('draft-acceptance')).to_have_text('Abnahme: Erforderlich')
        assert author.request.get(path + '/detail').json()['deadline_at'] == '2026-07-20T21:59:59Z'
        assert not errors, errors
        overflow = support.horizontal_overflow(page)
        assert not (overflow['document'] or overflow['body']), overflow
        if out:
            page.screenshot(path=Path(out) / f'p04-draft-{size}-{theme}.png', full_page=True, animations='disabled')
    finally:
        author.close()
        admin.close()


@pytest.mark.parametrize('theme', support.THEMES)
@pytest.mark.parametrize('size', support.VIEWPORTS)
def test_lost_confirmations_keep_one_take_and_offer_keyboard_retry(browser, app_base, size, theme):
    width, height = support.VIEWPORTS[size]
    context = browser.new_context(storage_state=support.login(browser, app_base, support.ROLES['author']),
                                  viewport={'width': width, 'height': height}, **support.theme_context_options(theme))
    try:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        page.goto(app_base + '/#/neu')
        view = page.get_by_test_id('clinic-recording-view')
        support._wait_loading_overlay_gone(page)
        expect(view.get_by_test_id('rec-start')).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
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
        recognition = view.get_by_role('group', name='Automatisch in Text umwandeln?', exact=True)
        recognition.get_by_role('radio', name='Nein', exact=True).check()
        expect(recognition.get_by_role('radio', name='Nein', exact=True)).to_be_checked()
        view.get_by_test_id('rec-begin').click()
        page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 2")
        send = view.get_by_test_id('rec-send')
        uploads = []
        sends = []

        def lose_upload(route):
            response = route.fetch()
            assert response.status == 202, response.text()
            uploads.append(response.json())
            route.abort()

        def lose_send(route):
            sends.append((route.request.post_data_json, route.request.headers['idempotency-key']))
            response = route.fetch()
            assert response.status == 200, response.text()
            route.abort()

        page.route('**/upload', lose_upload)
        page.route('**/api/clinic/v1/dictations/*/send', lose_send, times=1)
        view.get_by_test_id('rec-stop').click()
        expect(view.get_by_test_id('status')).to_contain_text('Speichern nicht bestätigt')
        expect(send).to_have_text('Erneut speichern')
        send.scroll_into_view_if_needed()
        expect(send).to_be_in_viewport(ratio=1)
        capture('unconfirmed-upload')
        detail_path = app_base + f'/api/clinic/v1/dictations/{uploads[0]["dictation_id"]}/detail'
        with (
            page.expect_response(re.compile('/api/clinic/v1/recording-takes/')) as lookup,
            page.expect_response(detail_path) as draft_detail,
        ):
            send.click()
        assert lookup.value.json() == uploads[0]
        did = uploads[0]['dictation_id']
        # C8-M38, owner Q-PC-AUTOSEND: the desktop Bericht is sent automatically after saving; a lost send
        # receipt is retried once with the same take key (was: jump to the editor and retry by keyboard).
        done = view.get_by_test_id('created')
        expect(done.get_by_test_id('saved-routing')).to_have_text('Beim Sekretariat eingegangen')
        expect(page).to_have_url(app_base + '/#/neu')
        assert draft_detail.value.json()['use_speech_recognition'] is False
        assert len(uploads) == 1
        assert len(sends) == 1
        assert sends[0][0]['expected_version'] == 0
        detail = page.request.get(app_base + f'/api/clinic/v1/dictations/{did}/detail').json()
        assert detail['status_axes']['workflow'] != 'neu_angelegt'
        another = done.get_by_test_id('another')
        expect(another).to_be_enabled()
        assert another.bounding_box()['height'] >= 48
        capture('failure')
        page.get_by_test_id('nav-recordings').click()
        expect(page.locator(f'[data-row][data-id="{did}"]')).to_have_count(1)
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
        expect(view.get_by_test_id('rec-start')).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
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
        page.evaluate(_HOLD_UPLOADS)
        page.clock.install()
        # Freeze the page clock so only run_for() moves the 10 s watch.
        page.clock.pause_at(page.evaluate('Date.now()') + 1_000)
        status = view.get_by_test_id('status')
        spinners = page.locator('.fa-spin, .fa-spinner, .fa-circle-notch, .animate-spin, [class*="spinner"]')
        view.get_by_test_id('rec-stop').click()
        page.wait_for_function('window.__heldUploads.length === 1')

        page.evaluate(_UPLOAD_EVENT, ['loadstart', 0])
        page.evaluate(_UPLOAD_EVENT, ['progress', 60])
        expect(status).to_have_text('Aufnahme wird hochgeladen … 60 %')
        expect(view.get_by_test_id('upload-slow')).to_have_count(0)
        expect(view.locator('.clinic-ki-wait .cl-spin')).to_have_count(1)
        expect(spinners.filter(visible=True)).to_have_count(0)
        capture('progress')

        page.clock.run_for(9_999)
        expect(view.get_by_test_id('upload-slow')).to_have_count(0)
        page.clock.run_for(1)
        expect(view.get_by_test_id('upload-slow')).to_have_text(_SLOW)
        expect(status).to_have_text('Aufnahme wird hochgeladen … 60 %')
        expect(spinners.filter(visible=True)).to_have_count(0)
        capture('slow')

        page.evaluate(_UPLOAD_EVENT, ['progress', 80])
        expect(status).to_have_text('Aufnahme wird hochgeladen … 80 %')
        page.evaluate(_UPLOAD_EVENT, ['load', 100])
        expect(status).to_have_text('Wird gespeichert …')
        page.clock.resume()
        with page.expect_response(app_base + '/upload') as upload:
            page.evaluate('window.__heldUploads[0].release()')
        assert upload.value.status == 202, upload.value.text()
        # C8-M38, owner Q-PC-AUTOSEND: sent automatically, the result view stays (was: send in the editor).
        done = view.get_by_test_id('created')
        expect(done.get_by_test_id('saved-routing')).to_have_text('Beim Sekretariat eingegangen')
        expect(page).to_have_url(app_base + '/#/neu')
        expect(view.get_by_test_id('upload-slow')).to_have_count(0)
        assert page.evaluate('window.__heldUploads.length') == 1
    finally:
        context.close()
