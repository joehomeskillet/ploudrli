"""PAR-COR-004: tempo 0.5×–2×, Normaltempo, seek by buttons and keyboard in Chromium.

The audio is a real HTMLAudioElement with a generated WAV. Seek and rate use media
time (HTMLMediaElement.currentTime / playbackRate), not wall-clock arithmetic.
A keyboard event is not evidence for a foot pedal: BT-COR-004 stays not_run until a
supported pedal is tried with audible marks against the reference.
"""
import base64
import io
import os
import threading
import wave
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]


def _wav_url(seconds=20):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        wav.writeframes(b"\x00\x00" * 8000 * seconds)
    return "data:audio/wav;base64," + base64.b64encode(buf.getvalue()).decode()


# Same default chords as key-bindings-ui.js / compose-correction.js for rewind, forward, speed.
PAGE = """<!doctype html><html lang="de"><head>
<link rel="stylesheet" href="/static/css/tokens.css"><link rel="stylesheet" href="/static/css/clinic-v8.css"></head>
<body><div class="v8-ui"><div class="v8-page"><div class="compact-player" id="host" tabindex="-1"></div></div></div>
<script src="/static/vendor/js/vue.global.js"></script>
<script type="module">
import { PlaybackTempo } from '/static/js/clinic/playback-tempo-ui.js';
import { dispatchBinding } from '/static/js/clinic/key-bindings-ui.js';
const audio = new Audio(AUDIO_URL);
window.testAudio = audio;
const root = document.getElementById('host');
const bindings = {
  rewind: 'Alt+Shift+ArrowLeft',
  forward: 'Alt+Shift+ArrowRight',
  speed_up: 'Alt+Shift+ArrowUp',
  speed_down: 'Alt+Shift+ArrowDown',
};
Vue.createApp({
  components: { PlaybackTempo },
  setup() {
    const player = Vue.ref(null);
    Vue.onMounted(() => {
      document.addEventListener('keydown', (event) => {
        const tempo = player.value && player.value.tempo;
        if (!tempo) return;
        dispatchBinding(event, root, bindings, {
          rewind: () => tempo.rewind(5),
          forward: () => tempo.skip(5),
          speed_up: () => tempo.faster(),
          speed_down: () => tempo.slower(),
        });
      }, true);
      window.mounted = true;
    });
    return { audio, player };
  },
  template: '<playback-tempo ref="player" :audio="audio" :step-seconds="5" />',
}).mount('#host');
</script></body></html>""".replace("AUDIO_URL", repr(_wav_url()))


@pytest.fixture
def base():
    class Handler(SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/proof":
                body = PAGE.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                super().do_GET()

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(ROOT)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


def _open(browser, base, width=1440, height=900):
    page = browser.new_page(viewport={"width": width, "height": height})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base + "/proof")
    page.wait_for_function("window.mounted === true")
    page.wait_for_function("window.testAudio.duration > 0")
    page.locator("#host").focus()
    return page, errors


def _rate(page):
    return page.evaluate("window.testAudio.playbackRate")


def _time(page):
    return page.evaluate("window.testAudio.currentTime")


@pytest.mark.parametrize("rate", ["0.5", "2"])
@pytest.mark.parametrize("trigger", ["contextmenu", "Delete", "Backspace"])
def test_reset_returns_audio_and_selection_to_normal_speed(base, rate, trigger):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None)
        try:
            page, errors = _open(browser, base)
            select = page.get_by_test_id("tempo-select")
            select.select_option(rate)
            assert _rate(page) == float(rate)
            if trigger == "contextmenu":
                select.click(button="right")
            else:
                select.focus()
                page.keyboard.press(trigger)
            assert _rate(page) == 1.0
            expect(select).to_have_value("1")
            assert select.evaluate("e => e.selectedOptions[0].textContent.trim()") == "1.0×"
            assert not errors
        finally:
            browser.close()


def test_seek_changes_audio_time_not_wall_time_at_any_tempo(base):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None)
        try:
            page, errors = _open(browser, base)
            page.get_by_test_id("tempo-select").select_option("2")
            page.evaluate("window.testAudio.currentTime = 10")
            page.get_by_role("button", name="Vorspulen").click()
            assert _time(page) == pytest.approx(15, abs=0.01)
            page.get_by_role("button", name="Zurückspulen").click()
            page.get_by_role("button", name="Zurückspulen").click()
            assert _time(page) == pytest.approx(5, abs=0.01)
            assert _rate(page) == 2.0
            assert not errors
        finally:
            browser.close()


def test_keyboard_seek_and_speed_use_media_time(base):
    """Alt+Shift+ArrowLeft/Right seek by step seconds; ArrowUp/Down change tempo (PAR-COR-004)."""
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None)
        try:
            page, errors = _open(browser, base)
            page.evaluate("window.testAudio.currentTime = 10")
            page.locator("#host").focus()
            page.keyboard.press("Alt+Shift+ArrowRight")
            assert _time(page) == pytest.approx(15, abs=0.01)
            page.keyboard.press("Alt+Shift+ArrowLeft")
            page.keyboard.press("Alt+Shift+ArrowLeft")
            assert _time(page) == pytest.approx(5, abs=0.01)
            page.keyboard.press("Alt+Shift+ArrowUp")
            assert _rate(page) == pytest.approx(1.1, abs=0.001)
            expect(page.get_by_test_id("tempo-select")).to_have_value("1.1")
            page.keyboard.press("Alt+Shift+ArrowDown")
            assert _rate(page) == pytest.approx(1.0, abs=0.001)
            assert not errors
        finally:
            browser.close()


def test_playback_rate_advances_media_faster_than_wall(base):
    """At 2× the media clock advances about twice as fast as wall time (audio time, not wall mix)."""
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None)
        try:
            page, errors = _open(browser, base)
            page.get_by_test_id("tempo-select").select_option("2")
            page.evaluate("window.testAudio.currentTime = 1")
            # play() may reject without a user gesture in some Chromium builds; click the control.
            page.get_by_test_id("play-toggle").click()
            page.wait_for_function("() => !window.testAudio.paused && window.testAudio.currentTime > 1.05")
            started = page.evaluate("""() => {
              const t0 = performance.now();
              const m0 = window.testAudio.currentTime;
              return new Promise((resolve) => {
                const tick = () => {
                  const wall = (performance.now() - t0) / 1000;
                  if (wall >= 0.4) {
                    resolve({ wall, media: window.testAudio.currentTime - m0, rate: window.testAudio.playbackRate });
                    return;
                  }
                  requestAnimationFrame(tick);
                };
                requestAnimationFrame(tick);
              });
            }""")
            assert started["rate"] == 2.0
            # Media delta ≈ wall * rate; allow slack for rAF and decode.
            assert started["media"] == pytest.approx(started["wall"] * 2.0, abs=0.25)
            assert started["media"] > started["wall"] * 1.3
            assert not errors
        finally:
            browser.close()


def test_time_label_shows_media_position(base):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None)
        try:
            page, errors = _open(browser, base)
            page.evaluate("window.testAudio.currentTime = 5")
            page.evaluate("window.testAudio.dispatchEvent(new Event('timeupdate'))")
            label = page.locator("[data-player-time]")
            expect(label).to_have_text("00:05 / 00:20")
            assert not errors
        finally:
            browser.close()


def test_reset_control_visuals(base, tmp_path):
    out = Path(os.environ.get("COR004_ARTIFACTS", str(tmp_path)))
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None)
        try:
            for width, height in [(1440, 900), (1280, 720), (390, 844)]:
                page, errors = _open(browser, base, width, height)
                for theme in ("light", "dark"):
                    page.evaluate("t => document.documentElement.classList.toggle('dark', t === 'dark')", theme)
                    page.get_by_test_id("tempo-select").select_option("0.5")
                    page.screenshot(path=str(out / f"cor004-{width}-{theme}.png"))
                assert not errors
                page.close()
        finally:
            browser.close()
