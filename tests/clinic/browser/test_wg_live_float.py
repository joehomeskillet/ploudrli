"""Webalternative zu WG-LIVE-007, WG-LIVE-002, WG-EXP-007: floating Document PiP control window.

Verifies:
1. Supported desktop Chromium (native Document Picture-in-Picture when present,
   with an Ersatzobjekt fallback if a headless build omits the API): button
   «Schwebendes Fenster öffnen» opens one floating window on click, shows the
   bound draft and recording status without clinical text, offers one primary
   action (DM-06) plus «Text kopieren» via the existing clipboard path, and
   closes with the view/tab.
2. Unsupported browser (Firefox/Safari): the open button is absent and the note
   «Dieser Browser kann kein schwebendes Fenster öffnen.» is shown.
3. Explicit Ersatzobjekt + error path when requestWindow rejects.
4. Clicking the single primary action inside the floating window drives
   start -> continue -> pause live state transitions across both windows.
"""

from __future__ import annotations

import functools
import http.server
import threading

import pytest
from playwright.sync_api import Page, expect

import v8_browser_support as support

PIP_SPY_OR_MOCK = r"""
(() => {
    window.__pipWindows = [];
    const native = window.documentPictureInPicture
        && typeof window.documentPictureInPicture.requestWindow === 'function';
    if (native) {
        window.__pipMode = 'native';
        const orig = window.documentPictureInPicture.requestWindow.bind(window.documentPictureInPicture);
        window.documentPictureInPicture.requestWindow = async (opts) => {
            const w = await orig(opts);
            window.__pipWindows.push(w);
            return w;
        };
        return;
    }
    window.__pipMode = 'mock';
    Object.defineProperty(window, 'documentPictureInPicture', {
        configurable: true,
        value: {
            async requestWindow() {
                const doc = document.implementation.createHTMLDocument('Live-Diktat');
                const listeners = new Map();
                const pipWin = {
                    closed: false,
                    document: doc,
                    navigator: window.navigator,
                    focus() {},
                    addEventListener(type, fn) {
                        if (!listeners.has(type)) listeners.set(type, new Set());
                        listeners.get(type).add(fn);
                    },
                    removeEventListener(type, fn) {
                        listeners.get(type)?.delete(fn);
                    },
                    close() {
                        if (pipWin.closed) return;
                        pipWin.closed = true;
                        for (const fn of listeners.get('pagehide') || []) fn({ type: 'pagehide' });
                    },
                };
                window.__pipWindows.push(pipWin);
                return pipWin;
            },
        },
    });
})();
"""

FORCE_MOCK_PIP = r"""
(() => {
    window.__pipWindows = [];
    window.__pipMode = 'forced-mock';
    Object.defineProperty(window, 'documentPictureInPicture', {
        configurable: true,
        value: {
            async requestWindow() {
                if (window.__rejectPipOpen) throw new DOMException('NotAllowedError');
                const doc = document.implementation.createHTMLDocument('Live-Diktat');
                const listeners = new Map();
                const pipWin = {
                    closed: false,
                    document: doc,
                    navigator: window.navigator,
                    focus() {},
                    addEventListener(type, fn) {
                        if (!listeners.has(type)) listeners.set(type, new Set());
                        listeners.get(type).add(fn);
                    },
                    removeEventListener(type, fn) {
                        listeners.get(type)?.delete(fn);
                    },
                    close() {
                        if (pipWin.closed) return;
                        pipWin.closed = true;
                        for (const fn of listeners.get('pagehide') || []) fn({ type: 'pagehide' });
                    },
                };
                window.__pipWindows.push(pipWin);
                return pipWin;
            },
        },
    });
})();
"""

UNSUPPORTED_PIP = r"""
(() => {
    try { delete window.documentPictureInPicture; } catch {}
    Object.defineProperty(window, 'documentPictureInPicture', {
        value: undefined,
        configurable: true,
    });
})();
"""


@pytest.fixture(scope='module')
def float_app(browser, tmp_path_factory):
    seed = """
    for idx in range(1, 4):
        rec_extra = Recording(user_id=author.id, title=f"Synthetisch Float {idx}", status="COMPLETED", original_filename=f"f{idx}.wav")
        db.session.add(rec_extra)
        db.session.flush()
        dic_extra = ClinicDictation(recording_id=rec_extra.id, author_user_id=author.id, pool_id=pool.id, version_counter=0)
        db.session.add(dic_extra)
        db.session.flush()
        orig_extra = ClinicOriginal(dictation_id=dic_extra.id, content_hash=f"{idx}" * 64, size_bytes=1000,
                                    storage_key="orig/" + uuid.uuid4().hex, receipt="stored", origin_ref="device:synthetic")
        db.session.add(orig_extra)
        db.session.flush()
        add_asr_revision(dic_extra, orig_extra, f"Synthetischer Ausgang {idx}.", "model:synthetic")
        init_audio_revision(dic_extra, orig_extra, 4000)
        db.session.add(workflow.ClinicWorkflowDictation(
            id=dic_extra.id, author_user_id=author.id, pool_id=pool.id, status=workflow.DRAFT, audio_seconds=4))
    db.session.commit()
"""
    source = support.SERVER.replace('server = make_server', seed + '\nserver = make_server')
    assert source != support.SERVER
    with support.serve_app(tmp_path_factory.mktemp('wg_live_float'), source) as base:
        yield base, support.login(browser, base, support.ROLES['author'])


def _open_live_draft(page: Page, base: str, title: str = 'Entwurf Schwebefenster') -> None:
    support._show_recordings(page, base)
    page.get_by_test_id('menu-live').first.click()
    picker = page.get_by_test_id('clinic-live-picker')
    expect(picker).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    page.wait_for_function('() => document.querySelectorAll("#clinic-live-choices option").length > 0', timeout=15000)
    choice = page.evaluate('document.querySelector("#clinic-live-choices option").value')
    picker.get_by_test_id('clinic-live-id').fill(choice)
    picker.get_by_test_id('clinic-live-title').fill(title)
    open_btn = picker.get_by_test_id('clinic-live-open')
    expect(open_btn).to_be_enabled()
    open_btn.click()
    view = page.get_by_test_id('clinic-live-view')
    expect(view).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    expect(view).to_have_attribute('data-phase', 'paused', timeout=support.SHOW_TIMEOUT_MS)


def _release_if_bound(page: Page) -> None:
    release_btn = page.get_by_role('button', name='Bindung lösen', exact=True)
    if release_btn.count() > 0 and release_btn.is_visible() and release_btn.is_enabled():
        release_btn.click()
        expect(page.get_by_test_id('live-binding-status')).to_contain_text('Kein Entwurf gebunden', timeout=10000)


def test_floating_window_opens_controls_recording_and_hides_clinical_text(browser, float_app) -> None:
    base, author_state = float_app
    with browser.new_context(**support.recorder_context_options('1440x900'), storage_state=author_state,
                             service_workers='block', permissions=['clipboard-read', 'clipboard-write']) as context:
        context.add_init_script(PIP_SPY_OR_MOCK)
        page = context.new_page()
        js_errors = []
        page.on('pageerror', lambda err: js_errors.append(str(err)))

        _open_live_draft(page, base)
        try:
            new_recording = page.get_by_role('link', name='Neue Aufnahme', exact=True)
            resume = page.get_by_role('button', name='Fortsetzen', exact=True)
            expect(new_recording).to_be_visible()
            expect(resume).to_be_visible()
            accent = resume.evaluate('(button) => getComputedStyle(button).backgroundColor')
            expect(new_recording).not_to_have_css('background-color', accent, timeout=1000)

            toggle = page.get_by_test_id('live-float-toggle')
            expect(toggle).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
            expect(toggle).to_have_text('Schwebendes Fenster öffnen')
            expect(toggle).to_have_attribute('aria-pressed', 'false')

            box = toggle.bounding_box()
            assert box is not None and box['width'] >= 48 and box['height'] >= 48
            assert 'primary' not in (toggle.get_attribute('class') or '').split()

            # Enter sensitive clinical draft text in the main editor — must never leak into the floating window.
            draft_editor = page.get_by_test_id('live-draft-text')
            draft_editor.fill('Synthetischer Befund darf nicht im Schwebefenster erscheinen.')

            released = {'enabled': False}

            def route_output(route):
                url = route.request.url
                if '/output-targets' in url:
                    avail = released['enabled']
                    dic_id = url.split('/dictations/', 1)[1].split('/', 1)[0]
                    route.fulfill(json={
                        'dictation_id': dic_id,
                        'release_id': 'rel-1' if avail else None,
                        'released_revision_id': 'r1' if avail else None,
                        'targets': [{
                            'id': 'clipboard', 'channel': 'clipboard', 'available': avail,
                            'reason': None if avail else 'not_released',
                        }],
                    })
                elif '/clipboard/r1?' in url:
                    route.fulfill(json={
                        'revision_id': 'r1',
                        'text/plain': 'Freigegebener Text fuer Zwischenablage.',
                        'status': 'UNKNOWN',
                        'generation': 1,
                    })
                elif '/clipboard/r1/outcome?' in url:
                    body = route.request.post_data_json or {}
                    route.fulfill(json={
                        'status': 'succeeded' if body.get('outcome') == 'copied' else 'failed',
                        'generation': body.get('generation', 1),
                    })
                else:
                    route.continue_()

            page.route('**/api/clinic/v1/dictations/**', route_output)

            toggle.click()
            page.wait_for_function('() => window.__pipWindows.length === 1')
            expect(toggle).to_have_text('Schwebendes Fenster schliessen')
            expect(toggle).to_have_attribute('aria-pressed', 'true')

            page.wait_for_function(
                '() => window.__pipWindows[0]?.document.querySelector("[data-testid=live-float-copy-status]")?.textContent.includes("freigegebene Fassung")'
            )
            pip_info = page.evaluate('''() => {
                const doc = window.__pipWindows[0].document;
                const shell = doc.querySelector('[data-testid="live-float-window"]');
                const primary = doc.querySelector('[data-testid="live-float-primary"]');
                const copy = doc.querySelector('[data-testid="live-float-copy"]');
                const close = doc.querySelector('[data-testid="live-float-close"]');
                const status = doc.querySelector('[data-testid="live-float-status"]');
                const draft = doc.querySelector('[data-testid="live-float-draft"]');
                const copyMsg = doc.querySelector('[data-testid="live-float-copy-status"]');
                const pBox = primary.getBoundingClientRect();
                const cBox = copy.getBoundingClientRect();
                return {
                    mode: window.__pipMode,
                    text: shell.textContent,
                    draftText: draft.textContent,
                    statusText: status.textContent,
                    primaryLabel: primary.textContent,
                    primaryCount: doc.querySelectorAll('.live-float-btn-primary').length,
                    copyDisabled: copy.disabled,
                    copyMsg: copyMsg.textContent,
                    primarySize: [pBox.width, pBox.height],
                    copySize: [cBox.width, cBox.height],
                    closeLabel: close.textContent,
                };
            }''')
            assert pip_info['draftText'] == 'Gebunden: Entwurf Schwebefenster'
            assert 'Live-Diktat pausiert.' in pip_info['statusText']
            assert pip_info['primaryLabel'] == 'Aufnahme fortsetzen'
            assert pip_info['primaryCount'] == 1
            assert pip_info['copyDisabled'] is True
            assert 'freigegebene Fassung' in pip_info['copyMsg']
            assert 'Synthetischer Befund' not in pip_info['text']
            if pip_info['mode'] == 'native':
                assert pip_info['primarySize'][1] >= 48 and pip_info['copySize'][1] >= 48

            # Close via button inside floating window, then re-open with a released target and copy.
            page.evaluate('window.__pipWindows[0].document.querySelector("[data-testid=live-float-close]").click()')
            expect(toggle).to_have_text('Schwebendes Fenster öffnen')
            assert page.evaluate('window.__pipWindows[0].closed') is True

            released['enabled'] = True
            toggle.click()
            page.wait_for_function('() => window.__pipWindows.length === 2')
            page.wait_for_function(
                '() => window.__pipWindows[1]?.document.querySelector("[data-testid=live-float-copy]")?.disabled === false'
            )
            page.evaluate('window.__pipWindows[1].document.querySelector("[data-testid=live-float-copy]").click()')
            page.wait_for_function(
                '() => window.__pipWindows[1]?.document.querySelector("[data-testid=live-float-copy-status]")?.textContent === "In die Zwischenablage kopiert."'
            )
            copied_pip_text = page.evaluate('window.__pipWindows[1].document.querySelector("[data-testid=live-float-window]").textContent')
            assert 'Freigegebener Text fuer Zwischenablage.' not in copied_pip_text
            assert page.evaluate('navigator.clipboard.readText()') == 'Freigegebener Text fuer Zwischenablage.'

            # Leaving the view closes the floating window.
            page.get_by_test_id('live-draft-save').click()
            expect(page.get_by_role('status').filter(has_text='gespeichert.')).to_be_visible()
            page.get_by_test_id('live-draft-close').click()
            expect(page.get_by_test_id('clinic-live-view')).to_have_count(0)
            page.wait_for_function('() => window.__pipWindows[1].closed === true')
            assert not js_errors, js_errors
        finally:
            _release_if_bound(page)


def test_unsupported_browser_hides_button_and_explains_cleanly(browser, float_app) -> None:
    base, author_state = float_app
    with browser.new_context(**support.recorder_context_options('1440x900'), storage_state=author_state,
                             service_workers='block') as context:
        context.add_init_script(UNSUPPORTED_PIP)
        page = context.new_page()
        js_errors = []
        page.on('pageerror', lambda err: js_errors.append(str(err)))

        _open_live_draft(page, base, title='Entwurf Ohne PiP')
        try:
            expect(page.get_by_test_id('live-float-control')).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
            expect(page.get_by_test_id('live-float-toggle')).to_have_count(0)
            note = page.get_by_test_id('live-float-unsupported')
            expect(note).to_be_visible()
            expect(note).to_have_text('Dieser Browser kann kein schwebendes Fenster öffnen.')
            assert not js_errors, js_errors
        finally:
            _release_if_bound(page)


def test_mock_pip_rejection_shows_error_without_opening(browser, float_app) -> None:
    base, author_state = float_app
    with browser.new_context(**support.recorder_context_options('1440x900'), storage_state=author_state,
                             service_workers='block') as context:
        context.add_init_script(FORCE_MOCK_PIP)
        page = context.new_page()
        _open_live_draft(page, base, title='Entwurf Fehler')
        try:
            toggle = page.get_by_test_id('live-float-toggle')
            expect(toggle).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)

            page.evaluate('window.__rejectPipOpen = true')
            toggle.click()
            err = page.get_by_test_id('live-float-error')
            expect(err).to_be_visible()
            expect(err).to_have_text('Das schwebende Fenster konnte nicht geöffnet werden.')
            expect(toggle).to_have_attribute('aria-pressed', 'false')
        finally:
            _release_if_bound(page)


def test_floating_primary_button_drives_live_recording_cycle(browser) -> None:
    html = """<!doctype html><html lang="de"><head><meta charset="utf-8">
<link rel="stylesheet" href="/static/css/tokens.css">
<link rel="stylesheet" href="/static/css/styles.css">
<link rel="stylesheet" href="/static/css/primitives.css">
<link rel="stylesheet" href="/static/css/clinic-v8.css">
<script src="/static/vendor/js/vue.global.js"></script></head>
<body class="v8-ui"><main id="app"></main>
<script type="module">
import { LiveView } from '/static/js/clinic/compose-live.js';
let started = false;
const pos = (state) => ({ session_id: 's1', dictation_id: 'd-200', state, generation: 1, sequence: 0, audio_offset_ms: 0, events: [] });
const client = {
    switchContext() {},
    async request(path) {
        if (path.endsWith('/resume')) return { outcome: 'ok', status: 200, data: started ? pos('PAUSED') : { session_id: null } };
        if (path.endsWith('/pause')) return { outcome: 'ok', status: 200, data: pos('PAUSED') };
        if (path.endsWith('/continue')) return { outcome: 'ok', status: 200, data: pos('RECORDING') };
        if (path.includes('/output-targets')) return { outcome: 'ok', status: 200, data: { dictation_id: 'd-200', release_id: null, released_revision_id: null, targets: [{ id: 'clipboard', channel: 'clipboard', available: false, reason: 'not_released' }] } };
        return { outcome: 'ok', status: 200, data: {} };
    },
    async command(body) {
        if (body.command === 'start_live_session') started = true;
        return { outcome: 'ok', status: 200, data: { status: 'committed', revision: 1 } };
    },
};
Vue.createApp(LiveView, {
    client, dictationId: 'd-200', vue: Vue,
    onReady(c) { window.live = c; },
}).mount('#app');
</script></body></html>"""
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(support.ROOT))
    with http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        with browser.new_context(**support.recorder_context_options('1440x900')) as context:
            context.add_init_script(PIP_SPY_OR_MOCK)
            page = context.new_page()
            page.route('**/live-float-fixture', lambda route: route.fulfill(content_type='text/html', body=html))
            page.goto(f'http://127.0.0.1:{server.server_port}/live-float-fixture')

            view = page.get_by_test_id('clinic-live-view')
            expect(view).to_have_attribute('data-phase', 'idle')
            page.get_by_test_id('live-float-toggle').click()
            page.wait_for_function('() => window.__pipWindows.length === 1')

            page.wait_for_function('() => window.__pipWindows[0]?.document.querySelector("[data-testid=live-float-primary]")?.textContent === "Aufnahme starten"')
            page.evaluate('window.__pipWindows[0].document.querySelector("[data-testid=live-float-primary]").click()')
            expect(view).to_have_attribute('data-phase', 'paused')
            page.wait_for_function('() => window.__pipWindows[0]?.document.querySelector("[data-testid=live-float-primary]")?.textContent === "Aufnahme fortsetzen"')

            page.evaluate('window.__pipWindows[0].document.querySelector("[data-testid=live-float-primary]").click()')
            expect(view).to_have_attribute('data-phase', 'live')
            page.wait_for_function('() => window.__pipWindows[0]?.document.querySelector("[data-testid=live-float-primary]")?.textContent === "Aufnahme pausieren"')

            page.evaluate('window.__pipWindows[0].document.querySelector("[data-testid=live-float-primary]").click()')
            expect(view).to_have_attribute('data-phase', 'paused')
            page.wait_for_function('() => window.__pipWindows[0]?.document.querySelector("[data-testid=live-float-status]")?.textContent.includes("Live-Diktat pausiert.")')
