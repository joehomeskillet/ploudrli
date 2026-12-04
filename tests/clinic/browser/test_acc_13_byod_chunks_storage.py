"""WP-ACC-13 (T-055, T-064, WB-005, WB-007, WB-010): real Chromium and app, synthetic users, fake microphone."""
import base64
import contextlib
import hashlib
import io
import json
import os
import sqlite3
import subprocess
import uuid
import wave
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import expect, sync_playwright

import v8_browser_support as support

TEXT_SENTINEL, TYPED_SENTINEL = "SENTINELTEXT-ACC13-Anamnese", "SENTINELTYPED-ACC13-Befund"
CONTAINERS = {"webm": "audio/webm", "ogg": "audio/ogg", "wav": "audio/wav"}
DECLARED = {"webm": "audio/webm;codecs=opus", "ogg": "audio/ogg;codecs=opus", "wav": "audio/wav"}  # keeps bytes
SAVED = "Aufnahme gespeichert"
# Copies uploads into the test process (never into browser storage); records global input hooks and recorders.
INIT_SCRIPT = """(() => {
  const send = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.send = function (body) {
    const file = body instanceof FormData ? body.get('file') : null;
    if (!file) return send.call(this, body);
    const reader = new FileReader();
    reader.onload = () => window.__keepUpload(reader.result.split(',')[1]).then(() => send.call(this, body));
    reader.readAsDataURL(file);
  };
  window.__hooks = [], window.__recorders = [];
  if (navigator.keyboard?.lock) navigator.keyboard.lock = async () => { window.__hooks.push('keyboard.lock'); };
  const media = navigator.mediaSession, set = media?.setActionHandler.bind(media);
  if (media) media.setActionHandler = (name, fn) => { if (fn) window.__hooks.push(name); return set(name, fn); };
  window.MediaRecorder = class extends window.MediaRecorder { constructor(...a) { super(...a); window.__recorders.push(this); } };
})();"""
# Every byte the origin keeps, as [area, place, base64]: IndexedDB, Cache Storage and both Web Storages.
DUMP_STORAGE = """async () => {
  const out = [];
  const add = async (area, place, value) => {
    const raw = value instanceof Blob || value instanceof ArrayBuffer || ArrayBuffer.isView(value);
    if (value && typeof value === 'object' && !raw) {
      if (!Object.keys(value).length) out.push([area, place, '']);
      for (const [key, item] of Object.entries(value)) await add(area, place + '/' + key, item);
      return;
    }
    const bytes = new Uint8Array(await new Blob([raw ? value : String(value)]).arrayBuffer());
    let text = '';
    for (let i = 0; i < bytes.length; i += 32768) text += String.fromCharCode(...bytes.subarray(i, i + 32768));
    out.push([area, place, btoa(text)]);
  };
  const done = request => new Promise((ok, fail) => { request.onsuccess = () => ok(request.result); request.onerror = fail; });
  for (const {name} of await indexedDB.databases()) {
    const db = await done(indexedDB.open(name));
    for (const store of db.objectStoreNames) {
      const table = db.transaction(store, 'readonly').objectStore(store);
      const [keys, values] = await Promise.all([done(table.getAllKeys()), done(table.getAll())]);
      for (let i = 0; i < keys.length; i++) await add('indexeddb', `${name}/${store}/${keys[i]}`, values[i]);
    }
    db.close();
  }
  for (const name of await caches.keys()) {
    const cache = await caches.open(name);
    for (const request of await cache.keys()) await add('cache', request.url, await (await cache.match(request)).blob());
  }
  for (const key of Object.keys(localStorage)) await add('local', key, localStorage.getItem(key));
  for (const key of Object.keys(sessionStorage)) await add('session', key, sessionStorage.getItem(key));
  return out;
}"""
# Writes one object into a new IndexedDB store, like an older UI or a faulty page would.
PUT_IDB = """([name, store, note]) => new Promise(resolve => {
  const open = indexedDB.open(name);
  open.onupgradeneeded = () => open.result.createObjectStore(store, {autoIncrement: true});
  open.onsuccess = () => {
    const tx = open.result.transaction(store, 'readwrite'); tx.objectStore(store).put({chunks: [], note});
    tx.oncomplete = () => { open.result.close(); resolve(); };
  };
})"""
SEED = """
    from src.clinic import recipient_defaults
    recipient_defaults.set_default(author.id, 'staff_pool', target_ids=[staff.id], actor_id=author.id, expected_version=0)
"""


def _tone_wav(seconds=1.0):
    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(b"".join((i * 211 % 9000).to_bytes(2, "little") for i in range(int(seconds * 16000))))
    return out.getvalue()


def _encoded(tmp, extension):
    """A synthetic Opus tone in a WebM or Ogg container, or a PCM WAV."""
    if extension == "wav":
        return _tone_wav()
    target = tmp / f"tone-{uuid.uuid4().hex}.{extension}"
    result = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=523:duration=3",
                             "-c:a", "libopus", str(target)], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    return target.read_bytes()


class App:
    def __init__(self, base, tmp):
        self.base, self.tmp = base, tmp

    def rows(self, sql, *args):
        with contextlib.closing(sqlite3.connect(self.tmp / "v860.db", timeout=20)) as db:
            return db.execute(sql, args).fetchall()

    def stored(self):
        """What counts as stored: dictations and immutable originals."""
        return (self.rows("select count(*) from clinic_dictation")[0][0],
                self.rows("select count(*) from clinic_original_version")[0][0])

    def original(self, dictation_id):
        return self.rows("select content_hash, size_bytes from clinic_original_version where dictation_id = ?",
                         dictation_id)


@pytest.fixture(scope="module")
def acc_app(tmp_path_factory):
    source = support.SERVER.replace("server = make_server", SEED + "server = make_server")
    tmp = tmp_path_factory.mktemp("acc13")
    with support.serve_app(tmp, source.replace("Anamnese Husten seit drei Tagen.", TEXT_SENTINEL)) as base:
        yield App(base, tmp)


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as playwright:
        instance = playwright.chromium.launch(
            executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
            args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        try:
            yield instance
        finally:
            instance.close()


class Session:
    """One signed-in browser context with its uploads, downloads and page errors."""

    def __init__(self, browser, app, role="author", size="390x844"):
        self.app = app
        self.context = browser.new_context(
            storage_state=support.login(browser, app.base, support.ROLES[role]), accept_downloads=True,
            **support.recorder_context_options(size), **support.theme_context_options("light"))
        self.uploads, self.downloads, self.errors = [], [], []
        self.context.expose_function("__keepUpload", lambda data: self.uploads.append(base64.b64decode(data)))
        self.context.add_init_script(INIT_SCRIPT)
        self.context.on("page", self._watch)
        self.page = self.context.new_page()

    def _watch(self, page):
        page.on("download", lambda item: self.downloads.append(item.suggested_filename))
        page.on("pageerror", lambda error: self.errors.append(str(error)))

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.context.close()

    def open(self, fragment=""):
        self.page.goto(self.app.base + "/" + fragment)
        support._wait_loading_overlay_gone(self.page)

    def record(self):
        """From the recorder screen: start without recognition, wait until time was really captured."""
        self.page.get_by_role("group", name="Automatisch in Text umwandeln?", exact=True).get_by_role(
            "radio", name="Nein", exact=True).check()
        self.page.get_by_test_id("rec-begin").click()
        expect(self.page.get_by_test_id("rec-pause")).to_be_visible()
        self.page.wait_for_function("document.querySelector('[data-testid=elapsed]').textContent !== '00:00'")

    def stop_and_receive(self):
        with self.page.expect_response(self.app.base + "/upload") as saved, \
                self.page.expect_response(lambda response: response.url.endswith("/send")) as sent:
            self.page.get_by_test_id("rec-stop").click()
        assert saved.value.status == 202, saved.value.text()
        assert sent.value.status == 200, sent.value.text()
        expect(self.page.get_by_role("heading", name=SAVED, exact=True)).to_be_visible()
        return saved.value.json()["dictation_id"]

    def to_home(self):
        self.page.get_by_role("button", name="Zu meinen offenen Aufnahmen").click()
        expect(self.page.get_by_role("heading", name="Meine offenen Aufnahmen", exact=True)).to_be_visible()

    def sign_out(self):
        self.page.get_by_label("Benutzermenü", exact=True).click()
        self.page.get_by_role("button", name="Abmelden", exact=True).click()

    def signed_out(self):
        expect(self.page).to_have_url(self.app.base + "/login", timeout=support.SHOW_TIMEOUT_MS)
        self.page.wait_for_load_state("domcontentloaded", timeout=support.SHOW_TIMEOUT_MS)
        self.page.evaluate("() => window.SpeakrServiceWorker.ready")

    def post(self, path, **options):
        """The real upload and ingest routes, called with this browser's cookies."""
        token = self.context.request.get(self.app.base + "/api/csrf-token").json()["csrf_token"]
        headers = {"X-CSRFToken": token, **options.pop("headers", {})}
        return self.context.request.post(self.app.base + path, headers=headers, **options)

    def chunk_session(self, **body):
        response = self.post("/upload/session", data=body)
        assert response.status == 201, response.text()
        return response.json()["session_id"]

    def chunk(self, sid, number, data):
        return self.post(f"/upload/session/{sid}/chunks/{number}", data=data,
                         headers={"Content-Type": "application/octet-stream"})

    def status(self, sid):
        return self.context.request.get(f"{self.app.base}/upload/session/{sid}").json()

    def finalize_upload(self, sid, name="wav"):
        return self.post(f"/upload/session/{sid}/finalize-upload",
                         multipart={"use_speech_recognition": "false", "audio_mime": DECLARED[name]})

    def sliced(self, name, mime, total, slices):
        sid = self.chunk_session(filename=name, mime_type=mime, total_bytes=total)
        for number, part in enumerate(slices, 1):
            response = self.chunk(sid, number, part)
            assert response.status == 204, response.text()
        return sid

    def take(self, take_id, name, data):
        return self.post("/upload", multipart={
            "file": {"name": f"aufnahme.{name}", "mimeType": CONTAINERS[name], "buffer": data},
            "audio_mime": DECLARED[name], "from_recorder": "true", "clinic_take_id": take_id,
            "use_speech_recognition": "false"})


def _hits(dump, uploads):
    """Places in a storage dump that contain a sentinel text or a slice of an uploaded recording."""
    needles = [TEXT_SENTINEL.encode(), TYPED_SENTINEL.encode()]
    for audio in uploads:
        assert len(audio) > 512, "the fake microphone produced no audio"
        needles += [audio[len(audio) // 2:len(audio) // 2 + 64], audio[-96:-32]]
    found = []
    for area, place, encoded in dump:
        data = base64.b64decode(encoded)
        candidates = [data, place.encode()]
        try:  # a stored data URL or base64 text hides the bytes one level deeper
            candidates.append(base64.b64decode(data.split(b",")[-1], validate=True))
        except ValueError:
            candidates.append(b"")  # not base64: the plain bytes above are what gets searched
        found += [(area, place, needle[:24]) for needle in needles if any(needle in c for c in candidates)]
    return found


def _assert_no_content(page, uploads, where, empty=()):
    dump = page.evaluate(DUMP_STORAGE)
    assert not _hits(dump, uploads), (where, _hits(dump, uploads))
    assert not [place for area, place, _ in dump if area in ("indexeddb", *empty)], (where, dump)
    for area, place, encoded in dump:
        if area == "cache":
            path = urlsplit(place).path
            assert path.startswith("/static/") or path in ("/offline", "/manifest.json", "/sw.js"), (where, place)
        else:  # Web Storage holds interface preferences only, never audio-sized values.
            assert len(encoded) < 2048, (where, area, place)


def test_t_055_scanner_finds_planted_sentinels(browser, acc_app):
    """T-055 control: the scan reports a sentinel in each of the four browser stores."""
    audio = _tone_wav(0.1)
    with Session(browser, acc_app) as session:
        session.open()
        session.page.evaluate("""async ([text, audio]) => {
            localStorage.setItem('planted', text);
            sessionStorage.setItem('planted', audio);
            const bytes = Uint8Array.from(atob(audio), c => c.charCodeAt(0));
            await (await caches.open('planted')).put('/static/planted', new Response(new Blob([bytes])));
        }""", [TEXT_SENTINEL, base64.b64encode(audio).decode()])
        session.page.evaluate(PUT_IDB, ["planted", "s", TEXT_SENTINEL])
        found = {area for area, _, _ in _hits(session.page.evaluate(DUMP_STORAGE), [audio])}
        assert found == {"indexeddb", "local", "session", "cache"}, found


def test_t_055_normal_failed_upload_refresh_and_sign_out_persist_nothing(browser, acc_app):
    """T-055: normal take, offline failed upload, refresh and sign-out leave no content in the browser."""
    with Session(browser, acc_app) as session:
        page = session.page
        session.open()
        page.evaluate("() => navigator.serviceWorker.ready.then(() => true)")
        page.reload()
        page.wait_for_function("() => Boolean(navigator.serviceWorker.controller)")
        session.open("#/neu")
        session.record()
        session.stop_and_receive()
        _assert_no_content(page, session.uploads, "after normal recording")
        session.to_home()
        page.get_by_role("button", name="Neue Aufnahme", exact=True).click()
        session.record()
        before = acc_app.stored()
        session.context.set_offline(True)
        page.get_by_test_id("rec-stop").click()
        expect(page.get_by_test_id("rec-send")).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
        expect(page.get_by_role("heading", name=SAVED, exact=True)).to_have_count(0)
        assert len(session.uploads) == 2
        _assert_no_content(page, session.uploads, "offline after failed upload")
        assert acc_app.stored() == before
        session.context.set_offline(False)
        page.once("dialog", lambda dialog: dialog.accept())
        page.reload()
        support._wait_loading_overlay_gone(page)
        _assert_no_content(page, session.uploads, "after refresh")
        expect(page.get_by_test_id("rec-send")).to_have_count(0)
        assert acc_app.stored() == before
        session.open()
        session.sign_out()
        session.signed_out()
        _assert_no_content(page, session.uploads, "after sign-out", empty=("session",))
        assert session.downloads == [] and session.errors == []


def test_t_055_text_sentinel_is_not_persisted_on_error_paths(browser, acc_app):
    """T-055: server text and typed text survive no offline period, refresh or sign-out in browser storage."""
    with Session(browser, acc_app, role="typist", size="1280x720") as session:
        page = session.page
        support._show_worklist(page, acc_app.base)
        page.get_by_test_id("clinic-worklist-view").locator("[data-row]").filter(has_text="author-v860").last.click()
        text = page.get_by_test_id("text")
        expect(text).to_have_value(TEXT_SENTINEL, timeout=support.SHOW_TIMEOUT_MS)
        page.get_by_role("button", name="Übernehmen und bearbeiten", exact=True).click()
        expect(text).to_be_editable()
        session.context.set_offline(True)
        text.fill(f"{TEXT_SENTINEL} {TYPED_SENTINEL}")
        text.press("Control+s")
        _assert_no_content(page, [], "offline with unsaved text")
        session.context.set_offline(False)
        page.on("dialog", lambda dialog: dialog.accept())
        page.reload()
        support._wait_loading_overlay_gone(page)
        _assert_no_content(page, [], "after refresh")
        page.goto(acc_app.base + "/account")  # session end through a real sign-out form, as on every app page
        token = session.context.request.get(acc_app.base + "/api/csrf-token").json()["csrf_token"]
        page.evaluate("""token => {
            document.body.insertAdjacentHTML('beforeend', `<form id=acc13 method=post action=/logout>
                <input type=hidden name=csrf_token value="${token}"></form>`);
            document.getElementById('acc13').requestSubmit();
        }""", token)
        session.signed_out()
        _assert_no_content(page, [], "after sign-out")


def test_t_055_no_incognito_shortcut_and_no_old_ui_or_worker_bypass(browser, acc_app):
    """T-055: no incognito shortcut exists; old URLs, an old worker scope and old stores keep nothing."""
    manifest = json.loads((support.ROOT / "static/manifest.json").read_text(encoding="utf-8"))
    urls = [item["url"] for item in manifest["shortcuts"]] + ["/?incognito=1#/neu", "/?mode=incognito#upload"]
    with Session(browser, acc_app) as session:
        page = session.page
        session.open()
        page.evaluate("""async () => {
            await navigator.serviceWorker.ready;
            await navigator.serviceWorker.register('/static/sw.js', {scope: '/static/'});
        }""")
        page.reload()
        page.wait_for_function("""async () => (await navigator.serviceWorker.getRegistrations())
            .map(r => new URL(r.scope).pathname).join() === '/'""")
        for url in urls:
            page.goto(acc_app.base + url)
            support._wait_loading_overlay_gone(page)
            expect(page.get_by_text("ncognito")).to_have_count(0)
            expect(page.get_by_text("nkognito")).to_have_count(0)
            _assert_no_content(page, [], url)
        session.open("?incognito=1#/neu")
        session.record()
        session.stop_and_receive()
        _assert_no_content(page, session.uploads, "recording through the old shortcut URL")
        # Copies an older UI would have left behind are removed by sign-out.
        page.evaluate("""async text => {
            sessionStorage.setItem('speakr_incognito_recording', text);
            await (await caches.open('speakr-old-ui')).put('/api/old-transcript', new Response(text));
        }""", TEXT_SENTINEL)
        for name, store in (("SpeakrRecordings", "activeRecording"), ("SpeakrFailedUploads", "failedUploads")):
            page.evaluate(PUT_IDB, [name, store, TEXT_SENTINEL])
        session.to_home()
        session.sign_out()
        switch = page.get_by_role("dialog", name="Benutzer wechseln")  # old copies are announced, then confirmed
        for warning in ("Aufnahmen, die noch nicht gespeichert sind", "gehen verloren"):
            expect(switch).to_contain_text(warning)
            switch.get_by_role("button", name="Verwerfen und abmelden", exact=True).click()
        session.signed_out()
        _assert_no_content(page, session.uploads, "after sign-out with old copies")


def test_wb_007_byod_phone_recording_and_sign_out(browser, acc_app):
    """WB-007: phone viewport, record, sign out: no audio or text cache and no download."""
    with Session(browser, acc_app) as session:
        session.open("#/neu")
        session.record()
        dictation_id = session.stop_and_receive()
        audio = session.uploads[0]
        assert acc_app.original(dictation_id) == [(hashlib.sha256(audio).hexdigest(), len(audio))]
        _assert_no_content(session.page, session.uploads, "after send")
        session.to_home()
        expect(session.page.get_by_text(TEXT_SENTINEL)).to_have_count(0)
        session.sign_out()
        session.signed_out()
        _assert_no_content(session.page, session.uploads, "after sign-out", empty=("session",))
        response = session.context.request.get(  # the signed-out browser cannot read the audio back
            f"{acc_app.base}/api/clinic/v1/dictations/{dictation_id}/audio/derived", max_redirects=0)
        assert response.status in (302, 401, 403)
        assert session.downloads == [] and session.errors == []


def _set_hidden(page, hidden):
    """Headless Chromium keeps every tab visible, so the browser's two focus signals are raised by hand."""
    page.evaluate("""hidden => {
        Object.defineProperty(document, 'visibilityState', {configurable: true, get: () => hidden ? 'hidden' : 'visible'});
        Object.defineProperty(document, 'hidden', {configurable: true, get: () => hidden});
        window.dispatchEvent(new Event(hidden ? 'blur' : 'focus'));
        document.dispatchEvent(new Event('visibilitychange'));
    }""", hidden)


def test_wb_005_hidden_tab_keeps_truthful_state_without_global_hook(browser, acc_app):
    """WB-005 (V4-013): hidden phone tab, keys typed elsewhere: no global hook, state stays truthful."""
    with Session(browser, acc_app) as session:
        page = session.page
        session.open("#/neu")
        session.record()
        before = acc_app.stored()
        for heading, state, button in (("Aufnahme läuft", "recording", "rec-pause"),
                                       ("Aufnahme pausiert", "paused", "rec-resume")):
            if state == "paused":
                page.get_by_test_id("rec-pause").click()
            _set_hidden(page, True)
            other = session.context.new_page()
            other.set_content("<title>Fremdes Programm</title><textarea autofocus></textarea>")
            for key in ("Space", "Escape", "Enter", "F4", "F9", "Control+Enter", "Control+Space", "MediaPlayPause"):
                other.keyboard.press(key)
            other.close()
            page.bring_to_front()
            assert page.evaluate("window.__recorders.at(-1).state") == state
            _set_hidden(page, False)
            expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
            expect(page.get_by_test_id(button)).to_be_visible()
        expect(page.get_by_text("Die Aufnahme ist unterbrochen.", exact=True)).to_be_visible()
        assert page.evaluate("window.__hooks") == []
        assert acc_app.stored() == before
        session.to_home()  # Outside the recorder the page keeps no recording shortcut.
        page.keyboard.press("Space")
        page.keyboard.press("F9")
        assert page.evaluate("window.__recorders.at(-1).state") == "paused"
        assert session.errors == []


def test_wb_005_browser_interruption_is_shown(browser, acc_app):
    """WB-005: when the browser ends the capture, the screen must stop claiming that it records.
    Product finding: static/js/modules/composables/audio.js:1092 ``recorder.onstop`` leaves ``isRecording`` true.
    """
    with Session(browser, acc_app) as session:
        session.open("#/neu")
        session.record()
        session.page.evaluate("window.__recorders.at(-1).stream.getTracks().forEach(track => track.stop())")
        session.page.wait_for_function("window.__recorders.at(-1).state === 'inactive'", timeout=5000)
        expect(session.page.get_by_role("heading", name="Aufnahme läuft", exact=True)).to_have_count(0, timeout=4000)


def test_t_064_two_segments_with_byte_manifest(browser, acc_app):
    """T-064: two ordered segments; wrong order, repeat and missing end store nothing, the full set stores."""
    data = _tone_wav()
    first, second = data[:len(data) // 2], data[len(data) // 2:]
    with Session(browser, acc_app) as session:
        session.open()
        before = acc_app.stored()
        sid = session.chunk_session(filename="zwei.wav", mime_type="audio/wav", total_bytes=len(data))
        early = session.chunk(sid, 2, second)
        assert early.status == 409 and early.json()["expected_chunk_index"] == 1, early.text()
        assert session.chunk(sid, 1, first).status == 204
        again = session.chunk(sid, 1, first)
        assert again.status == 409 and again.json()["expected_chunk_index"] == 2, again.text()
        assert session.status(sid)["bytes_received"] == len(first)
        short = session.finalize_upload(sid)
        assert short.status == 409, short.text()
        assert (short.json()["received_bytes"], short.json()["expected_bytes"]) == (len(first), len(data))
        assert session.status(sid)["status"] == "failed"
        assert session.finalize_upload(sid).status == 409
        # Swapped segments weigh the same; the container check has to refuse them.
        swapped = session.finalize_upload(session.sliced("zwei.wav", "audio/wav", len(data), [second, first]))
        assert swapped.status >= 400, swapped.text()
        assert acc_app.stored() == before
        # Restart with the complete ordered set: one receipt, byte-identical original.
        done = session.finalize_upload(session.sliced("zwei.wav", "audio/wav", len(data), [first, second]))
        assert done.status == 202, done.text()
        digest = hashlib.sha256(data).hexdigest()
        assert acc_app.original(done.json()["dictation_id"]) == [(digest, len(data))]
        assert any(path.stat().st_size == len(data) and hashlib.sha256(path.read_bytes()).hexdigest() == digest
                   for path in acc_app.tmp.rglob("*") if path.is_file())
        assert acc_app.stored() == (before[0] + 1, before[1] + 1)


def test_t_064_changed_digest_never_replaces_a_receipt(browser, acc_app):
    """T-064: a repeat of the same take with other bytes is refused; the receipt keeps the first digest."""
    data = _tone_wav(0.8)
    take_id = str(uuid.uuid4())
    with Session(browser, acc_app) as session:
        session.open()
        saved = session.take(take_id, "wav", data)
        assert saved.status == 202, saved.text()
        did = saved.json()["dictation_id"]
        after = acc_app.stored()
        repeat = session.take(take_id, "wav", data)
        assert repeat.status == 200 and repeat.json()["dictation_id"] == did, repeat.text()
        other = session.take(take_id, "wav", data[:-1] + bytes([data[-1] ^ 0xFF]))
        assert other.status == 409 and other.json()["code"] == "clinic_ingest_conflict", other.text()
        assert acc_app.stored() == after
        assert acc_app.original(did) == [(hashlib.sha256(data).hexdigest(), len(data))]


def test_t_064_no_success_without_server_receipt(browser, acc_app):
    """T-064: BYOD upload answered without receipt is not shown as sent; the visible retry stores once."""
    with Session(browser, acc_app) as session:
        page = session.page
        session.open("#/neu")
        session.record()
        before = acc_app.stored()
        sends = []
        page.on("request", lambda request: sends.append(request.url) if request.url.endswith("/send") else None)
        page.route("**/upload", lambda route: route.fulfill(status=200, json={}))
        page.get_by_test_id("rec-stop").click()
        retry = page.get_by_test_id("rec-send")
        expect(retry).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
        expect(page.get_by_role("heading", name=SAVED, exact=True)).to_have_count(0)
        assert sends == [] and acc_app.stored() == before
        _assert_no_content(page, session.uploads, "after receipt-less answer")
        page.unroute("**/upload")
        with page.expect_response(acc_app.base + "/upload") as saved:
            retry.click()
        assert saved.value.status == 202, saved.value.text()
        expect(page.get_by_role("heading", name=SAVED, exact=True)).to_be_visible()
        assert acc_app.stored() == (before[0] + 1, before[1] + 1)
        digest = hashlib.sha256(session.uploads[-1]).hexdigest()
        assert acc_app.original(saved.value.json()["dictation_id"])[0][0] == digest


@pytest.mark.parametrize("name", CONTAINERS)
def test_wb_010_lost_and_doubled_chunks_never_report_stored(browser, acc_app, name):
    """WB-010: lost, doubled, incomplete chunks: nothing stored, restart works. WebM is Chromium's own take."""
    mime = CONTAINERS[name]
    with Session(browser, acc_app) as session:
        if name == "webm":
            session.open("#/neu")
            session.record()
            session.stop_and_receive()
            data = session.uploads[-1]
            assert data[:4] == b"\x1a\x45\xdf\xa3"
        else:
            data = _encoded(acc_app.tmp, name)
        session.open()
        third = len(data) // 3
        parts = [data[:third], data[third:2 * third], data[2 * third:]]
        before = acc_app.stored()
        sid = session.chunk_session(mime_type=mime)
        assert session.post(f"/upload/session/{sid}/finalize", data={}).status == 409
        assert session.chunk(sid, 1, parts[0]).status == 204
        for number, part in ((3, parts[2]), (1, parts[0])):  # lost middle chunk, doubled first chunk
            refused = session.chunk(sid, number, part)
            assert refused.status == 409 and refused.json()["expected_chunk_index"] == 2, refused.text()
        state = session.status(sid)
        assert (state["status"], state["chunk_count"], state["bytes_received"]) == ("recording", 1, len(parts[0]))
        for slices in (parts[:1], parts[:2]):
            cut = session.finalize_upload(session.sliced(f"stueck.{name}", mime, len(data), slices), name)
            assert cut.status == 409 and cut.json()["received_bytes"] < len(data), cut.text()
        assert acc_app.stored() == before
        done = session.finalize_upload(session.sliced(f"ganz.{name}", mime, len(data), parts), name)
        assert done.status == 202, done.text()
        assert acc_app.original(done.json()["dictation_id"]) == [(hashlib.sha256(data).hexdigest(), len(data))]


@pytest.mark.parametrize("name", CONTAINERS)
def test_t_064_wb_010_chunk_session_with_missing_end_is_refused(browser, acc_app, name):
    """T-064 / WB-010: closing a chunked recording whose manifest names a missing end must be refused.
    Product finding: src/api/recording_sessions.py:555-662 ``finalize_session`` ignores a declared chunk count,
    byte total and sha256. ``ChunkSession.finalize`` (src/clinic/recorder_chunks.py) checks them, unrouted.
    """
    data = _encoded(acc_app.tmp, name)
    with Session(browser, acc_app) as session:
        session.open()
        sid = session.chunk_session(mime_type=CONTAINERS[name])
        assert session.chunk(sid, 1, data[:len(data) // 2]).status == 204
        response = session.post(f"/upload/session/{sid}/finalize", data={
            "total_chunks": 2, "total_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        assert response.status in (400, 409, 422), (response.status, response.text())


@pytest.mark.parametrize("name", CONTAINERS)
def test_wb_010_truncated_single_upload_is_not_stored(browser, acc_app, name):
    """WB-010: a container whose end is missing must not receive a stored receipt on the recorder route."""
    data = _encoded(acc_app.tmp, name)
    with Session(browser, acc_app) as session:
        session.open()
        response = session.take(str(uuid.uuid4()), name, data[:len(data) * 6 // 10])
        assert response.status >= 400, (response.status, response.text())
