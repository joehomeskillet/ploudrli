"""Browser tests of the toast cards that still apply on the clinic recordings view.

The four cases check type, colour, badge, role and time; hold on hover and
focus with Escape; a repeated message counted with its time started again;
and an old call whose type is read from its icon. The organizer queue panel
(sidebar, docked groups, phone sheet, upload rows) is in
tests/e2e/historical/toast_queue_ui.py.reference and is not collected.
Clinic processing and queue behaviour is covered by the clinic browser suites
named in tests/e2e/README.md.

It runs only with SPEAKR_BROWSER_SMOKE=1 against a running Ploudrli at
SPEAKR_BASE_URL. With SPEAKR_E2E_SHOTS set, screenshots are saved in that directory.
"""

import datetime
import json
import os
import re
import sys
import tempfile

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

pytestmark = pytest.mark.skipif(os.environ.get("SPEAKR_BROWSER_SMOKE") != "1",
                                reason="browser test; set SPEAKR_BROWSER_SMOKE=1 with Speakr running")

playwright_api = pytest.importorskip("playwright.sync_api") if os.environ.get("SPEAKR_BROWSER_SMOKE") == "1" else None

from browser_checks import PageProblems, check_common, en, login  # noqa: E402
from seed_recordings import TITLES, write_tone  # noqa: E402
from smoke_env import read_example  # noqa: E402

BASE = os.environ.get("SPEAKR_BASE_URL", "http://127.0.0.1:8899").rstrip("/")
_example = read_example()
ADMIN_EMAIL = os.environ.get("SPEAKR_SMOKE_USER", _example.get("ADMIN_EMAIL", "admin@example.com"))
ADMIN_PASSWORD = os.environ.get("SPEAKR_SMOKE_PASSWORD", _example.get("ADMIN_PASSWORD", "changeme"))
SHOTS = os.environ.get("SPEAKR_E2E_SHOTS")

LONG_TITLE, MEETING_TITLE = TITLES
THEMES = ("default", "cards", "classic", "desk", "focus", "workspace")
DESKTOP = {"width": 1280, "height": 800}
PHONE = {"width": 390, "height": 844}
# Loose limits: a slow machine must not fail the test
WAIT = 30000
# The page asks for the queue every 5 seconds while something is in progress
POLL = 20000

TOAST = "#toastContainer .toast-message"
PANEL = "[data-queue-panel]"
ROW = "[data-queue-row]"
TYPE_COLORS = {"info": [37, 99, 235], "success": [21, 128, 61], "warning": [245, 158, 11], "error": [220, 38, 38]}
TYPE_GLYPHS = {"info": "fa-info", "success": "fa-check", "warning": "fa-exclamation", "error": "fa-xmark"}

SHOW = """async (args) => {
    const m = await import('/static/js/modules/utils/toast.js');
    m.showToast(...args);
}"""

# Colors as the browser paints them (a canvas resolves color-mix and oklab),
# and the contrast of a text or an icon against what lies behind it.
COLORS = """
const cv = document.createElement('canvas'); cv.width = cv.height = 1;
const cx = cv.getContext('2d', { willReadFrequently: true });
const parse = (c) => { if (!c || c === 'transparent') return null; cx.clearRect(0, 0, 1, 1); cx.fillStyle = '#000'; cx.fillStyle = c;
    cx.fillRect(0, 0, 1, 1); const d = cx.getImageData(0, 0, 1, 1).data; return { r: d[0], g: d[1], b: d[2], a: d[3] / 255 }; };
const over = (top, under) => ({ r: Math.round(top.r * top.a + under.r * (1 - top.a)), g: Math.round(top.g * top.a + under.g * (1 - top.a)),
    b: Math.round(top.b * top.a + under.b * (1 - top.a)), a: 1 });
const backdrop = (el) => { const layers = []; for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor);
        if (c && c.a > 0) { layers.push(c); if (c.a >= 0.999) break; } }
    let color = { r: 255, g: 255, b: 255, a: 1 }; for (const layer of layers.reverse()) color = over(layer, color); return color; };
const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
const ratio = (a, b) => { const x = lum(a), y = lum(b); return Math.round(100 * (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)) / 100; };
const contrast = (el) => { const bg = backdrop(el); return ratio(over(parse(getComputedStyle(el).color), bg), bg); };
const rgb = (c) => [c.r, c.g, c.b];
"""

TOAST_LOOK = "() => {" + COLORS + """
    const pages = ['body', 'aside.sidebar', 'main', '#app > header', '.ph-detail', '#mainContentColumns']
        .map((s) => document.querySelector(s)).filter((el) => el && el.getClientRects().length)
        .map((el) => parse(getComputedStyle(el).backgroundColor)).filter((c) => c && c.a > 0.5).map(rgb);
    return [...document.querySelectorAll('#toastContainer .toast-message')].map((toast) => {
        const badge = toast.querySelector('.toast__badge');
        const action = toast.querySelector('.toast__action');
        const style = getComputedStyle(toast);
        return {
            type: toast.dataset.toastType,
            role: toast.getAttribute('role'),
            glyph: badge.querySelector('i').className,
            badge: rgb(parse(getComputedStyle(badge).backgroundColor)),
            surface: rgb(backdrop(toast)),
            pages,
            border: parseFloat(style.borderTopWidth),
            borderColor: rgb(over(parse(style.borderTopColor), backdrop(toast))),
            shadow: style.boxShadow !== 'none',
            text: contrast(toast.querySelector('.toast__body')),
            glyphContrast: contrast(badge.querySelector('i')),
            close: contrast(toast.querySelector('.toast__close')),
            action: action ? contrast(action) : null,
            count: toast.querySelector('.toast__count').hidden ? null : contrast(toast.querySelector('.toast__count')),
        };
    });
}"""

QUEUE_LOOK = "() => {" + COLORS + """
    const panel = document.querySelector('[data-queue-panel]');
    const indicator = document.querySelector('[data-queue-indicator]');
    const host = panel || indicator;
    const around = host.closest('aside, .ph-sheet, header, footer') || document.body;
    const texts = [...host.querySelectorAll('.queue-row__title, .queue-row__stage, .queue-row__detail, .queue-row__num, .queue-row__error, ' +
        '.queue-row__reason, .queue-group__name, .queue-group__count, .queue-tbtn, .queue-panel__title strong, .queue-panel__title small, ' +
        '.queue-ind__part, .queue-sheet__summary')].filter((el) => el.getClientRects().length && el.textContent.trim());
    const icons = [...host.querySelectorAll('.queue-row__mark i, .queue-ibtn i, .queue-ind__chevron')].filter((el) => el.getClientRects().length);
    const worst = (els) => els.map((el) => [contrast(el), el.className + ' ' + el.textContent.trim().slice(0, 24)]).sort((a, b) => a[0] - b[0])[0];
    return {
        surface: rgb(backdrop(host)),
        around: rgb(backdrop(around)),
        border: parseFloat(getComputedStyle(host).borderTopWidth),
        text: worst(texts), icon: worst(icons), texts: texts.length, icons: icons.length,
    };
}"""

RECTS = """(selectors) => selectors.map((s) => { const el = [...document.querySelectorAll(s)].find((e) => e.getClientRects().length);
    if (!el) return null; const r = el.getBoundingClientRect();
    return { top: r.top, bottom: r.bottom, left: r.left, right: r.right, width: r.width, height: r.height }; })"""

# Timers of one second that are running (the clock of the queue is one)
COUNT_TIMERS = """() => {
    if (window.__timers) return;
    const live = new Map(); window.__timers = live;
    const set = window.setInterval, clear = window.clearInterval;
    window.setInterval = (fn, ms, ...rest) => { const id = set(fn, ms, ...rest); live.set(id, ms); return id; };
    window.clearInterval = (id) => { live.delete(id); return clear(id); };
    window.__secondTimers = () => [...live.values()].filter((ms) => ms === 1000).length;
}"""


def iso(seconds_ago=0):
    moment = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=seconds_ago)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def job(job_id, recording_id, title, status, job_type="transcribe", queue="transcription", **fields):
    """One row of the queue status answer (docs/advanced/job-queue-system.md)."""
    row = {
        "id": job_id, "recording_id": recording_id, "recording_title": title, "job_status": status,
        "job_type": job_type, "queue_type": queue, "is_new_upload": True, "error_message": None,
        "stage": {"queued": "queued", "completed": "completed", "failed": "failed"}.get(status), "stage_detail": None,
        "progress": None, "progress_kind": None, "progress_done": None, "progress_total": None,
        "position": None, "queue_position": None, "queue": None,
        "cancel_requested": False, "can_cancel": status in ("queued", "processing"),
        "created_at": iso(900), "started_at": None, "completed_at": None, "finished_at": None,
    }
    if status in ("completed", "failed"):
        row["completed_at"] = row["finished_at"] = iso(fields.pop("ago", 120))
    row.update(fields)
    return row


class App:
    """The signed-in admin on the main page, with the queue's answers given by the test."""

    signed_in = None

    def __init__(self, browser, viewport=None, dark=False, stub=True):
        viewport = viewport or DESKTOP
        phone = viewport["width"] < 768
        self.phone = phone
        # The page is rewritten on its way to the browser (the player position below), which a
        # route can only do while no service worker answers the navigation
        self.context = browser.new_context(viewport=viewport, locale="en-US", timezone_id="UTC", is_mobile=phone, has_touch=phone,
                                           color_scheme="dark" if dark else "light", storage_state=App.signed_in,
                                           service_workers="block")
        self.context.add_init_script("try { localStorage.setItem('darkMode', '%s'); } catch (e) {}" % ("true" if dark else "false"))
        self.context.add_init_script(f"({COUNT_TIMERS})()")
        self.page = self.context.new_page()
        self.problems = PageProblems(self.page, BASE)
        self.dialogs = []
        self.page.on("dialog", self._dialog)
        self.jobs = []
        self.calls = []
        self.answers = {}
        self.patches = {}
        self.fake = None
        # 'top' or 'bottom' puts the desktop player there, whatever the account says
        self.player = None
        self.page.route(re.compile(r"/(recordings/\d+)?$"), self._document)
        if App.signed_in is None:
            login(self.page, BASE, ADMIN_EMAIL, ADMIN_PASSWORD)
            App.signed_in = self.context.storage_state()
        listing = self.page.request.get(f"{BASE}/api/recordings?per_page=50")
        items = listing.json().get("recordings", []) if listing.ok else []
        self.ids = {r["title"]: r["id"] for r in items if r.get("title") in TITLES}
        if stub:
            self.page.route(re.compile(r"/api/recordings/job-queue-status$"), self._status)
            self.page.route(re.compile(r"/api/recordings/jobs/(\d+)(/retry)?$"), self._job)
            self.page.route(re.compile(r"/api/recordings/jobs/clear-(failed|completed)$"), self._clear)
        self.page.route(re.compile(r"/api/recordings/\d+$"), self._recording)

    def _dialog(self, dialog):
        self.dialogs.append(dialog.message)
        dialog.dismiss()

    # ---- what the page is told ------------------------------------------

    def _status(self, route):
        route.fulfill(status=200, content_type="application/json", body=json.dumps({"server_time": iso(), "jobs": self.jobs}))

    def _job(self, route):
        request = route.request
        match = re.search(r"/jobs/(\d+)(/retry)?$", request.url)
        job_id, retry = int(match.group(1)), bool(match.group(2))
        self.calls.append((request.method, "retry" if retry else "job", job_id))
        found = next((j for j in self.jobs if j["id"] == job_id), None)
        if retry and found:
            found.update(job_status="queued", stage="queued", error_message=None, completed_at=None, finished_at=None,
                         can_cancel=True, queue="transcription", position=1, queue_position=1)
            return route.fulfill(status=200, content_type="application/json", body='{"success": true}')
        status, body = self.answers.get(job_id, (200, {"success": True, "canceled": True}))
        if status == 202 and found:
            found.update(cancel_requested=True, can_cancel=False)
        elif status == 200:
            self.jobs = [j for j in self.jobs if j["id"] != job_id]
        route.fulfill(status=status, content_type="application/json", body=json.dumps(body))

    def _clear(self, route):
        kind = "failed" if route.request.url.endswith("clear-failed") else "completed"
        self.calls.append((route.request.method, f"clear-{kind}", None))
        before = len(self.jobs)
        self.jobs = [j for j in self.jobs if j["job_status"] != kind]
        route.fulfill(status=200, content_type="application/json", body=json.dumps({"success": True, "deleted": before - len(self.jobs)}))

    def _document(self, route):
        if not self.player or route.request.resource_type != "document":
            return route.continue_()
        response = route.fetch()
        body = re.sub(r'data-audio-player-position="\w+"', f'data-audio-player-position="{self.player}"', response.text())
        route.fulfill(response=response, body=body)

    def _recording(self, route):
        """A recording the queue names but the instance does not have is
        answered with a copy of a seeded one; a seeded one may be changed."""
        recording_id = int(route.request.url.rsplit("/", 1)[1])
        if route.request.method != "GET":
            return route.continue_()
        real = recording_id in self.ids.values()
        patch = self.patches.get(recording_id)
        if real and not patch:
            return route.continue_()
        if real:
            response = route.fetch()
            body = response.json()
            body.update(patch)
            return route.fulfill(response=response, body=json.dumps(body), headers={**response.headers, "content-type": "application/json"})
        if recording_id < 9000:
            return route.continue_()
        if self.fake is None:
            self.fake = self.page.request.get(f"{BASE}/api/recordings/{self.ids[MEETING_TITLE]}").json()
        body = dict(self.fake, id=recording_id, title=f"Queue test {recording_id}")
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    # ---- the page ----------------------------------------------------------

    def close(self):
        self.context.close()

    def csrf(self):
        return self.page.locator('meta[name="csrf-token"]').first.get_attribute("content")

    def set_prefs(self, **prefs):
        response = self.page.request.post(f"{BASE}/api/user/preferences", headers={"X-CSRFToken": self.csrf(), "Content-Type": "application/json"},
                                          data=json.dumps(prefs))
        assert response.ok, f"could not save {prefs}: HTTP {response.status}"

    def leave(self):
        self.page.goto("about:blank")
        self.page.wait_for_timeout(300)
        self.problems.reset()
        self.calls.clear()

    def open_recordings(self):
        """Open the clinic recordings list for global toast checks."""
        self.leave()
        self.page.goto(f"{BASE}/#/aufnahmen")
        self.page.get_by_test_id("clinic-recordings-view").wait_for(state="visible", timeout=60000)
        self.rendered()

    def open(self, recording=MEETING_TITLE):
        """Open the app on a recording (or on the list with None)."""
        self.leave()
        if recording is None:
            self.page.goto(f"{BASE}/")
            self.page.evaluate("() => localStorage.removeItem('lastSelectedRecordingId')")
            self.page.goto(f"{BASE}/")
        else:
            self.page.goto(f"{BASE}/recordings/{self.ids[recording]}")
        try:
            self.page.locator("aside.sidebar").wait_for(state="attached", timeout=60000)
        except Exception as error:
            raise AssertionError(f"the app did not load: {self.page.url} shows {self.page.inner_text('body')[:60]!r}; "
                                 f"failed responses {self.problems.failed}, errors {self.problems.errors}, unanswered {self.problems.unanswered[-12:]}; DIAG "
                                 + str(self.page.evaluate("""() => ({ready: document.readyState, vue: typeof Vue, len: document.documentElement.outerHTML.length,
                                     tail: document.documentElement.outerHTML.slice(-300),
                                     scripts: [...document.scripts].map((x) => x.src.split('/').pop() || 'inline').slice(-8),
                                     res: performance.getEntriesByType('resource').filter((r) => r.responseEnd === 0 || r.transferSize === 0 && r.decodedBodySize === 0).map((r) => r.name.split('/').pop()).slice(0, 12)})"""))) from error
        if recording is not None and self.phone:
            self.page.locator('[data-phone-bar="recording"]').wait_for(state="visible", timeout=60000)
            self.wait("() => { const el = document.querySelector('[data-phone-detail]'); return !!el && el.dataset.phoneRecord === 'full'; }", timeout=120000)
        elif recording is not None:
            self.page.locator("#mainContentColumns").wait_for(state="visible", timeout=60000)
        else:
            self.page.locator("aside.sidebar .recording-group > *").first.wait_for(state="visible", timeout=60000)
        self.rendered()

    def rendered(self):
        """Two frames later: what the app was told is on the page."""
        self.page.evaluate("() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(done, 50))))")

    def wait(self, script, arg=None, timeout=WAIT):
        self.page.wait_for_function(script, arg=arg, timeout=timeout)

    def rects(self, *selectors):
        return self.page.evaluate(RECTS, list(selectors))

    def toast(self, message, icon="fa-info-circle", duration=3000, kind="info", action=False):
        args = [message, icon, duration, kind]
        if action:
            self.page.evaluate("""async (args) => {
                const m = await import('/static/js/modules/utils/toast.js');
                window.__toastActions = window.__toastActions || 0;
                m.showToast(...args, () => { window.__toastActions += 1; });
            }""", args)
        else:
            self.page.evaluate(SHOW, args)
        return self.page.locator(TOAST).filter(has_text=re.sub(r"<[^>]+>.*", "", message).strip())

    def toasts_settled(self):
        """The toasts have finished moving in."""
        self.wait("() => [...document.querySelectorAll('#toastContainer .toast-message')].every((t) => t.classList.contains('toast-show') "
                  "&& t.getAnimations().filter((a) => a.constructor.name === 'CSSTransition').every((a) => a.playState === 'finished'))")

    def clear_toasts(self):
        self.page.evaluate("() => document.querySelectorAll('#toastContainer .toast__close').forEach((b) => b.click())")
        self.page.locator(TOAST).first.wait_for(state="detached", timeout=WAIT)

    def indicator(self, variant=None):
        return self.page.locator(f'[data-queue-indicator="{variant}"]' if variant else "[data-queue-indicator]")

    def indicator_text(self, text, variant=None):
        """Wait until the indicator reads `text` (without a variant: the
        indicator or, while the panel is open in its place, the line in the panel)."""
        selector = f'[data-queue-indicator="{variant}"] [data-queue-summary]' if variant else "[data-queue-summary]"
        self.wait("([selector, text]) => [...document.querySelectorAll(selector)].some((el) => el.getClientRects().length "
                  "&& el.innerText.replace(/\\s+/g, ' ').trim() === text)", [selector, text], timeout=POLL + WAIT)

    def open_panel(self):
        """Open the panel from the indicator unless it is open."""
        if self.page.locator(f"{PANEL}:visible").count() == 0:
            self.page.locator("[data-queue-indicator]:visible").first.click()
        self.page.locator(PANEL).first.wait_for(state="visible", timeout=WAIT)
        self.wait("() => document.querySelector('[data-queue-panel]').getAnimations().every((a) => a.playState === 'finished')")
        if self.phone:
            self.wait("() => document.querySelector('[data-phone-sheet] .ph-sheet').getAnimations().every((a) => a.playState === 'finished')")
        return self.page.locator(PANEL).first

    def row(self, title):
        return self.page.locator(f"{PANEL} {ROW}").filter(has_text=title)

    def wait_row(self, title, selector, text, timeout=POLL + WAIT):
        """Wait until the row with this title shows `text` in the element `selector`."""
        self.wait("([title, selector, text]) => [...document.querySelectorAll('[data-queue-panel] [data-queue-row]')].some((row) => "
                  "row.querySelector('.queue-row__title').textContent.trim() === title && "
                  "[...row.querySelectorAll(selector)].some((el) => el.innerText.replace(/\\s+/g, ' ').trim() === text))",
                  [title, selector, text], timeout=timeout)

    def groups(self):
        return self.page.evaluate("""() => [...document.querySelectorAll('[data-queue-panel] [data-queue-group]')].map((g) => ({
            name: g.dataset.queueGroup,
            title: g.querySelector('.queue-group__name').innerText.trim(),
            count: Number(g.querySelector('.queue-group__count').innerText),
            rows: [...g.querySelectorAll('[data-queue-row]')].map((r) => r.querySelector('.queue-row__title').textContent.trim()),
        }))""")

    def check(self, label, utilities=True):
        assert not self.dialogs, f"{label}: a dialog of the browser was shown: {self.dialogs}"
        if utilities:
            return check_common(self.page, self.problems, label)
        body = self.page.inner_text("body")
        leftovers = [m for m in ("${", "{{") if m in body]
        assert not leftovers, f"{label}: template text left in the page: {leftovers}"
        assert not self.problems.failed, f"{label}: failed requests: {self.problems.failed}"
        assert not self.problems.errors, f"{label}: JavaScript errors: {self.problems.errors}"

    def shot(self, name):
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True)
            self.page.wait_for_timeout(300)
            self.page.screenshot(path=os.path.join(SHOTS, f"{name}.png"))


def mixed(app):
    """Three in progress, two waiting, one failed, two finished (one of them a recording of the instance)."""
    return [
        job(1, 9001, "Kickoff call", "processing", stage="transcribing", progress={"done": 3, "total": 8}, progress_kind="chunks",
            progress_done=3, progress_total=8, started_at=iso(134)),
        job(2, 9002, "One on one", "processing", stage="transcribing", stage_detail="aligning", started_at=iso(47)),
        job(3, 9003, "Design critique", "processing", job_type="summarize", queue="summary", is_new_upload=False,
            stage="summarizing", started_at=iso(12)),
        job(4, 9004, "Lecture on queues", "queued", position=2, queue_position=2, queue="transcription"),
        job(5, 9005, "Customer debrief", "queued", job_type="summarize", queue_type="summary", is_new_upload=False,
            position=1, queue_position=1, queue="summary"),
        job(6, 9006, "Pipeline review", "failed", can_cancel=False, ago=300,
            error_message="Connection error: could not reach the transcription service at the configured address"),
        job(7, app.ids[MEETING_TITLE], MEETING_TITLE, "completed", ago=120),
        job(8, 9008, "Contract walkthrough", "completed", ago=840),
    ]


@pytest.fixture(scope="module")
def browser():
    with playwright_api.sync_playwright() as p:
        instance = p.chromium.launch()
        yield instance
        instance.close()


@pytest.fixture(scope="module")
def desk(browser):
    """The desktop session of the module (the default theme, light)."""
    App.signed_in = None
    session = App(browser)
    if set(session.ids) != set(TITLES):
        session.close()
        pytest.skip("no seeded recordings on this instance (tests/e2e/seed_recordings.py)")
    session.open_recordings()
    saved = session.page.evaluate("() => [document.documentElement.dataset.uiTheme || 'default', document.documentElement.classList.contains('dark')]")
    session.set_prefs(ui_theme="default", dark_mode=False)
    yield session
    if session.page.url.startswith(BASE):
        session.set_prefs(ui_theme=saved[0], dark_mode=saved[1])
    session.close()


@pytest.fixture(autouse=True)
def plain_state(request):
    """Each test starts with an empty queue, no changed recording and no toasts."""
    session = request.getfixturevalue("desk") if "desk" in request.fixturenames else None
    if session:
        session.jobs = []
        session.player = None
        session.answers.clear()
        session.patches.clear()
        session.dialogs.clear()
    yield


# ---- toasts ----------------------------------------------------------------------

def test_each_toast_type_has_its_color_badge_role_and_time(desk):
    desk.open_recordings()
    page = desk.page
    desk.toast("Summary reprocessing started", "fa-info-circle", 3000, "info")
    desk.toast("Transcript saved", "fa-check-circle", 3000, "success")
    desk.toast("The screen may lock. Keep it on while you record.", "fa-exclamation-triangle", 3000, "warning")
    desk.toast('Transcription failed <span class="toast__action">Retry</span>', "fa-exclamation-circle", 3000, "error", action=True)
    page.locator(TOAST).nth(3).wait_for(state="visible", timeout=WAIT)
    desk.toasts_settled()
    look = page.evaluate(TOAST_LOOK)
    assert [t["type"] for t in look] == ["info", "success", "warning", "error"]
    assert [t["role"] for t in look] == ["status", "status", "status", "alert"]
    for toast in look:
        kind = toast["type"]
        assert toast["badge"] == TYPE_COLORS[kind], f"{kind}: the badge is {toast['badge']}"
        assert TYPE_GLYPHS[kind] in toast["glyph"].split(), f"{kind}: {toast['glyph']}"
        assert toast["border"] >= 1 and toast["shadow"], f"{kind}: no border or no shadow"
        assert toast["surface"] not in toast["pages"], f"{kind}: the toast has a page color: {toast}"
        assert toast["text"] >= 4.5 and toast["close"] >= 4.5 and toast["glyphContrast"] >= 4.5, f"{kind}: contrast {toast}"
    assert look[3]["action"] >= 4.5
    # How long each stays: three seconds, eight for a warning, an error until it is closed
    lives = page.evaluate("""() => [...document.querySelectorAll('#toastContainer .toast-message')].map((t) => {
        const line = t.querySelector('.toast__countdown'); return line ? line.style.getPropertyValue('--toast-life') : null; })""")
    assert lives == ["3000ms", "3000ms", "8000ms", None]
    lines = page.evaluate("""() => [...document.querySelectorAll('#toastContainer .toast__countdown > i')].map((i) =>
        i.getAnimations().map((a) => [a.animationName, a.playState, a.effect.getTiming().duration]))""")
    assert lines == [[["toast-countdown", "running", 3000]], [["toast-countdown", "running", 3000]], [["toast-countdown", "running", 8000]]]
    desk.shot("toast-queue-test-toast-types")
    # The action is a button with a border; a click runs the action and closes the toast
    error = page.locator(TOAST).filter(has_text="Transcription failed")
    button = error.locator("button.toast__action")
    assert button.inner_text().strip() == "Retry"
    assert error.locator(".toast__body").inner_text().strip() == "Transcription failed"
    assert button.evaluate("(el) => parseFloat(getComputedStyle(el).borderTopWidth)") >= 1
    # The two that close in three seconds go; the warning and the error are still there then
    page.locator(TOAST).filter(has_text="Transcript saved").wait_for(state="detached", timeout=WAIT)
    page.locator(TOAST).filter(has_text="Summary reprocessing started").wait_for(state="detached", timeout=WAIT)
    assert page.locator(TOAST).filter(has_text="The screen may lock").is_visible()
    assert error.is_visible()
    # The warning goes after its eight seconds; the error stays
    page.locator(TOAST).filter(has_text="The screen may lock").wait_for(state="detached", timeout=WAIT)
    assert error.is_visible()
    button.click()
    error.wait_for(state="detached", timeout=WAIT)
    assert page.evaluate("() => window.__toastActions") == 1
    desk.check("toast types")


def test_hover_and_focus_hold_a_toast_and_escape_closes_it(desk):
    desk.open_recordings()
    page = desk.page
    toast = desk.toast("Held while the pointer is on it", "fa-check-circle", 3000, "success")
    toast.wait_for(state="visible", timeout=WAIT)
    toast.hover()
    desk.wait("() => document.querySelector('#toastContainer .toast-message').classList.contains('toast-paused')")
    # Well past its three seconds
    page.wait_for_timeout(4500)
    assert toast.is_visible()
    state = toast.locator(".toast__countdown > i").evaluate("(el) => el.getAnimations().map((a) => a.playState)")
    assert state == ["paused"], "the countdown line does not stop with the timer"
    page.mouse.move(5, 5)
    desk.wait("() => { const t = document.querySelector('#toastContainer .toast-message'); return !t || !t.classList.contains('toast-paused'); }")
    toast.wait_for(state="detached", timeout=WAIT)

    # Keyboard focus holds it too, and Escape closes it
    second = desk.toast("Held while it has the focus", "fa-check-circle", 3000, "success")
    second.wait_for(state="visible", timeout=WAIT)
    close = second.locator(".toast__close")
    assert close.get_attribute("aria-label") == "Benachrichtigung schliessen"
    close.focus()
    desk.wait("() => document.querySelector('#toastContainer .toast-message').classList.contains('toast-paused')")
    page.wait_for_timeout(4000)
    assert second.is_visible()
    page.keyboard.press("Escape")
    second.wait_for(state="detached", timeout=WAIT)
    desk.check("toast hold")


def test_the_same_message_is_counted_and_gets_its_time_again(desk):
    desk.open_recordings()
    page = desk.page
    toast = desk.toast("Transcript saved", "fa-check-circle", 600000, "success")
    toast.wait_for(state="visible", timeout=WAIT)
    assert toast.locator(".toast__count").is_hidden()
    toast.locator(".toast__countdown").evaluate("(el) => { el.dataset.first = '1'; }")
    desk.toast("Transcript saved", "fa-check-circle", 600000, "success")
    desk.wait("() => document.querySelector('#toastContainer .toast__count').textContent === '×2'")
    desk.toast("Transcript saved", "fa-check-circle", 600000, "success")
    desk.wait("() => document.querySelector('#toastContainer .toast__count').textContent === '×3'")
    assert page.locator(TOAST).count() == 1
    # A new countdown line: the time starts again
    assert toast.locator(".toast__countdown").count() == 1
    assert toast.locator(".toast__countdown").get_attribute("data-first") is None
    # The same words as another type are another toast
    desk.toast("Transcript saved", "fa-info-circle", 600000, "info")
    desk.wait("() => document.querySelectorAll('#toastContainer .toast-message').length === 2")
    desk.shot("toast-queue-test-toast-count")
    desk.clear_toasts()
    desk.check("toast count")




def test_an_old_call_gets_its_type_from_its_icon(desk):
    """Most callers pass only an icon, some the name of a type in its place."""
    desk.open_recordings()
    page = desk.page
    page.evaluate("""async () => {
        const m = await import('/static/js/modules/utils/toast.js');
        m.showToast('Could not save the tag', 'fa-exclamation-circle');
        m.showToast('Tag saved', 'fa-check-circle');
        m.showToast('Job queued for retry', 'success');
        m.showToast('Color scheme applied', 'fa-palette');
    }""")
    page.locator(TOAST).nth(3).wait_for(state="visible", timeout=WAIT)
    kinds = page.evaluate("() => [...document.querySelectorAll('#toastContainer .toast-message')].map((t) => [t.dataset.toastType, "
                          "t.getAttribute('role'), (t.querySelector('.toast__countdown') || { style: { getPropertyValue: () => null } }).style.getPropertyValue('--toast-life')])")
    # An error stays until it is closed, also when its type was read from the icon: it has no countdown
    assert kinds == [["error", "alert", None], ["success", "status", "3000ms"], ["success", "status", "3000ms"], ["info", "status", "3000ms"]]
    desk.clear_toasts()
    desk.check("toast types from icons")




# ---- the queue: indicator and panel ------------------------------------------------

























# ---- every theme -------------------------------------------------------------------







# ---- with the instance itself --------------------------------------------------------

def _wav(seconds=3):
    path = os.path.join(tempfile.mkdtemp(prefix="speakr-queue-test-"), "queue-test-upload.wav")
    write_tone(path, seconds=seconds)
    return path


def _choose_file(session, path):
    """Put a file in the upload dialog and start the upload."""
    page = session.page
    page.locator("#app > header").get_by_role("button", name=en("nav.newRecording")).first.click()
    page.locator('input[type="file"]').first.set_input_files(path)
    start = page.locator(".modal-footer .btn--primary").filter(has_text=re.compile("1")).first
    start.wait_for(state="visible", timeout=WAIT)
    session.wait("() => [...document.querySelectorAll('.modal-footer .btn--primary')].some((b) => b.getClientRects().length && !b.disabled)")
    start.click()


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("dark", (False, True), ids=("light", "dark"))
def test_toasts_in_every_theme(browser, desk, theme, dark):
    session = App(browser, dark=dark)
    try:
        session.open_recordings()
        session.set_prefs(ui_theme=theme, dark_mode=dark)
        session.open_recordings()
        page = session.page
        assert page.locator("html").get_attribute("data-ui-theme") == theme
        assert page.evaluate("() => document.documentElement.classList.contains('dark')") == dark
        session.toast("Summary reprocessing started", "fa-info-circle", 600000, "info")
        session.toast("Transcript saved", "fa-check-circle", 600000, "success")
        session.toast("Transcript saved", "fa-check-circle", 600000, "success")
        session.toast("The screen may lock. Keep it on while you record.", "fa-exclamation-triangle", 600000, "warning")
        session.toast('Transcription failed <span class="toast__action">Retry</span>', "fa-exclamation-circle", 3000, "error", action=True)
        page.locator(TOAST).nth(3).wait_for(state="visible", timeout=WAIT)
        session.toasts_settled()
        look = page.evaluate(TOAST_LOOK)
        where = f"{theme} {'dark' if dark else 'light'}"
        assert [t["type"] for t in look] == ["info", "success", "warning", "error"], where
        for toast in look:
            kind = toast["type"]
            assert toast["badge"] == TYPE_COLORS[kind], f"{where} {kind}: the badge is {toast['badge']}"
            assert toast["surface"] not in toast["pages"], f"{where} {kind}: the toast has a page color: {toast}"
            assert toast["border"] >= 1 and toast["shadow"], f"{where} {kind}: no border or no shadow"
            # The border is the color of the type, not the theme's
            assert toast["borderColor"] != toast["surface"], f"{where} {kind}: {toast}"
            for part in ("text", "glyphContrast", "close"):
                assert toast[part] >= 4.5, f"{where} {kind}: {part} has a contrast of {toast[part]}"
        assert look[1]["count"] >= 4.5 and look[3]["action"] >= 4.5, f"{where}: {look}"
        boxes = page.locator(TOAST).evaluate_all("""nodes => nodes.map(node => {
            const r = node.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom];
        })""")
        assert all(0 <= left < right <= DESKTOP["width"] for left, top, right, bottom in boxes), where
        assert all(a[3] <= b[1] for a, b in zip(boxes, boxes[1:])), where
        assert boxes[-1][3] <= DESKTOP["height"] - 8, where
        session.shot(f"toast-queue-test-toasts-{theme}-{'dark' if dark else 'light'}")
        session.check(where, utilities=False)
    finally:
        if session.page.url.startswith(BASE):
            session.set_prefs(ui_theme="default", dark_mode=False)
        session.close()
