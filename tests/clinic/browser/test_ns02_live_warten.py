"""NS-02: the real live component shows the wait state, the saved confirmation and the empty state.

The page mounts the real LiveView from static/js/clinic/compose-live.js with the real capture module
(live-capture-ui.js). Only the transport is replaced: a synthetic microphone, a synthetic WebSocket
server and a fake HTTP client. The server holds its «server_saved» answer until the test releases it,
so the state «n Sätze werden noch erkannt …» is observable. Synthetic data only.
"""

from __future__ import annotations

import functools
import http.server
import json
import os
import threading

from playwright.sync_api import expect, sync_playwright

import test_audit_live_session_browser as audit

INIT_SCRIPT = '''
    const NativeSocket = window.WebSocket;
    window.WebSocket = class extends NativeSocket {
        constructor(url, protocols) { super(url, protocols); }
        get protocol() { return 'clinic-live-v1'; }
    };
    window.inputs = [];
    navigator.mediaDevices.getUserMedia = async () => {
        const context = new AudioContext();
        const tone = context.createOscillator();
        const gain = context.createGain();
        const output = context.createMediaStreamDestination();
        tone.connect(gain).connect(output);
        gain.gain.value = 0;
        tone.start();
        await context.resume();
        window.inputs.push({ context, gain, track: output.stream.getAudioTracks()[0] });
        return output.stream;
    };
'''


def _html() -> str:
    html = audit.HTML.replace('const client = {', 'const client = { supportsLiveCapture: true,')
    html = html.replace("client, dictationId: 'd-100',", "client, dictationId: 'd-100', currentUser: { id: 42 },")
    html = html.replace("    if (path.endsWith('/resume'))",
                        "    if (path.startsWith('/resources/vocabulary/reviews?')) "
                        "return { outcome: 'ok', data: { items: [], revision: 1 } };\n"
                        "    if (path.endsWith('/resume'))", 1)
    return html.replace('<meta charset="utf-8">', '<meta charset="utf-8"><title>Live-Diktat</title>')


def test_live_view_shows_waiting_saved_and_empty_state() -> None:
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(audit.ROOT))
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    vue = audit.ROOT / 'static/vendor/js/vue.global.js'
    vue_body = (vue if vue.is_file() else audit.VUE_FALLBACK).read_text(encoding='utf-8')
    position = {'session_id': 's1', 'generation': 1}
    held: list = []

    def stream(ws):
        phase = {'begun': False, 'partial': False}

        def receive(message):
            if not phase['begun']:
                phase['sequence'] = json.loads(message)['after_sequence'] + 1
            sequence = phase['sequence']
            event = {**position, 'sequence': sequence}
            if not phase['begun']:
                phase['begun'] = True
                ws.send(json.dumps({**event, 'status': 'ready', 'sample_rate': 24000,
                                    'max_frame_bytes': 4800, 'max_audio_seconds': 30}))
            elif isinstance(message, bytes):
                if any(message) and not phase['partial']:
                    phase['partial'] = True
                    ws.send(json.dumps({**event, 'status': 'partial', 'text': f'Synthetischer Zwischentext {sequence}'}))
            elif message == 'finish':
                # The synthetic server answers only when the test releases the phrase.
                held.append(lambda: ws.send(json.dumps({
                    **event, 'status': 'server_saved', 'text': f'Synthetischer Testsatz {sequence}',
                    'event_id': f'event-{sequence}', 'phrase_id': f'phrase-{sequence}'})))

        ws.on_message(receive)

    def release(number: int) -> None:
        assert len(held) == number, held
        held[number - 1]()

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE') or None)
            page = browser.new_page(viewport={'width': 1440, 'height': 900})
            errors: list = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.add_init_script(INIT_SCRIPT)
            page.route('**/api/csrf-token', lambda route: route.fulfill(json={'csrf_token': 'synthetic'}))
            page.route('**/vue.global.js', lambda route: route.fulfill(content_type='text/javascript', body=vue_body))
            page.route('**/live-wait-proof', lambda route: route.fulfill(content_type='text/html', body=_html()))
            page.route_web_socket('**/api/clinic/v1/live/sessions/s1/stream', stream)
            page.goto(f'http://127.0.0.1:{server.server_port}/live-wait-proof#/live')
            view = page.get_by_test_id('clinic-live-view')
            count = page.get_by_test_id('live-phrase-count')
            status = page.get_by_test_id('live-announcement')
            expect(view).to_have_attribute('data-phase', 'idle')
            expect(count).to_have_text('Noch kein Satz gespeichert')
            expect(page.get_by_text('0 Sätze')).to_have_count(0)

            view.get_by_role('button', name='Starten').click()
            expect(view).to_have_attribute('data-phase', 'live')

            # First phrase: speech, then silence. The server holds the answer.
            page.evaluate('window.inputs.at(-1).gain.gain.value = 0.2')
            expect(view.get_by_text('Synthetischer Zwischentext 1')).to_be_visible()
            page.evaluate('window.inputs.at(-1).gain.gain.value = 0')
            expect(status).to_have_text('1 Satz wird noch erkannt …')
            expect(view.locator('.recorder-caption.is-waiting')).to_have_count(1)
            expect(count).to_have_text('Noch kein Satz gespeichert')
            release(1)
            expect(view.get_by_text('Synthetischer Testsatz 1')).to_be_visible()
            expect(status).not_to_contain_text('erkannt')
            expect(view.locator('.recorder-caption.is-waiting')).to_have_count(0)
            expect(count).to_contain_text('1 Satz')
            page.evaluate('window.seq = 1')

            # Second phrase: «Beenden» while the server still recognises it.
            page.evaluate('window.inputs.at(-1).gain.gain.value = 0.2')
            expect(view.get_by_text('Synthetischer Zwischentext 2')).to_be_visible()
            view.get_by_role('button', name='Beenden').click()
            expect(status).to_have_text('1 Satz wird noch erkannt …')
            expect(view).not_to_have_attribute('data-phase', 'stopped')
            expect(page.get_by_text('Alle Sätze sind gespeichert.')).to_have_count(0)
            release(2)
            expect(view).to_have_attribute('data-phase', 'stopped')
            expect(page.get_by_test_id('live-note')).to_have_text('Alle Sätze sind gespeichert.')
            expect(view.get_by_text('Synthetischer Testsatz 2')).to_be_visible()
            expect(view.locator('.recorder-caption.is-waiting')).to_have_count(0)
            expect(count).to_contain_text('2 Sätze')

            # Reload: the fake server has no session, so the page names the empty state.
            page.reload()
            view = page.get_by_test_id('clinic-live-view')
            expect(view).to_have_attribute('data-phase', 'idle')
            expect(page.get_by_test_id('live-phrase-count')).to_have_text('Noch kein Satz gespeichert')
            expect(page.get_by_text('0 Sätze')).to_have_count(0)
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
