"""Browser tests of the clinic keyboard behaviour that still applies.

``test_g_then_a_letter_opens_a_page_and_its_help`` opens the recordings view,
then g+s and g+d, and checks that page's help. ``test_focus_typing_and_stored_shortcut_preference``
checks that a focused account field keeps the keys as text, that Enter activates
the focused preferences control, and that the saved shortcut setting turns the
keys off and on again. ``test_the_phone_layout_has_no_shortcuts`` checks that at
phone width (390x844) ``/account`` is desktop-only with no account menu offered
and ``?`` does nothing. The organizer-shell list, player and sidebar cases are in
tests/e2e/historical/keyboard_shortcuts_ui.py.reference and are not collected.

It runs only with SPEAKR_BROWSER_SMOKE=1 against a running Ploudrli at
SPEAKR_BASE_URL. With SPEAKR_E2E_SHOTS set, screenshots are saved in that directory.
"""

import datetime
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

pytestmark = pytest.mark.skipif(os.environ.get("SPEAKR_BROWSER_SMOKE") != "1",
                                reason="browser test; set SPEAKR_BROWSER_SMOKE=1 with Speakr running")

playwright_api = pytest.importorskip("playwright.sync_api") if os.environ.get("SPEAKR_BROWSER_SMOKE") == "1" else None

from browser_checks import PageProblems, check_common, en, login  # noqa: E402
from seed_recordings import TITLES  # noqa: E402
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

HELP = "[data-shortcut-help]"
DIALOG = "[data-app-dialog]"
CURSOR = ".recording-row[data-kbd-cursor]"
MODAL = ".modal-overlay:not(.app-dialog):visible"
PANEL = '[data-queue-panel="dock"]'
FIND = "[data-transcript-find]"

# The help as the reader sees it: its groups, and per row the label and the keys
HELP_ROWS = """() => [...document.querySelectorAll('[data-shortcut-help] [data-shortcut-group]')].map((group) => ({
    group: group.dataset.shortcutGroup,
    heading: group.querySelector('.shortcut-help__heading').textContent.trim(),
    rows: [...group.querySelectorAll('.shortcut-help__row')].map((row) => ({
        label: row.querySelector('dd').textContent.trim(),
        keys: [...row.querySelectorAll('.shortcut-help__combo')].map((combo) => [...combo.querySelectorAll('kbd')].map((k) => k.textContent.trim()).join(' ')),
    })),
}))"""

# Colors as the browser paints them, and the contrast of the help's text and keys
HELP_LOOK = """() => {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 1;
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    const rgba = (color) => { ctx.clearRect(0, 0, 1, 1); ctx.fillStyle = color; ctx.fillRect(0, 0, 1, 1); return [...ctx.getImageData(0, 0, 1, 1).data]; };
    const over = (top, under) => { const a = top[3] / 255; return [0, 1, 2].map((i) => top[i] * a + under[i] * (1 - a)).concat(255); };
    const lum = (c) => { const [r, g, b] = c.slice(0, 3).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
    const contrast = (a, b) => { const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x); return (hi + 0.05) / (lo + 0.05); };
    const style = (el) => getComputedStyle(el);
    const panel = document.querySelector('dialog[data-app-dialog]');
    const surface = over(rgba(style(panel).backgroundColor), [255, 255, 255, 255]);
    const help = document.querySelector('[data-shortcut-help]');
    const key = help.querySelector('kbd');
    const keySurface = over(rgba(style(key).backgroundColor), surface);
    const box = panel.getBoundingClientRect();
    const text = (el, under) => contrast(over(rgba(style(el).color), under), under);
    return {
        label: text(help.querySelector('dd'), surface),
        heading: text(help.querySelector('.shortcut-help__heading'), surface),
        then: text(help.querySelector('.shortcut-help__then'), surface),
        key: text(key, keySurface),
        keyBorder: parseFloat(style(key).borderTopWidth),
        panel: { left: box.left, top: box.top, right: box.right, bottom: box.bottom },
        columns: new Set([...help.querySelectorAll('[data-shortcut-group]')].map((g) => Math.round(g.getBoundingClientRect().left))).size,
        sideways: help.closest('.clinic-dialog__body').scrollWidth - help.closest('.clinic-dialog__body').clientWidth,
    };
}"""

AUDIO = """() => {
    const a = [...document.querySelectorAll('audio, video')].find((el) => el.currentSrc || el.src);
    return a ? { paused: a.paused, time: a.currentTime, rate: a.playbackRate, ready: a.readyState, duration: a.duration } : null;
}"""


def iso(seconds_ago=0):
    moment = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=seconds_ago)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def queued_job(recording_id, title):
    """One waiting row of the queue status answer (docs/advanced/job-queue-system.md)."""
    return {
        "id": 1, "recording_id": recording_id, "recording_title": title, "job_status": "queued", "job_type": "summarize",
        "queue_type": "summary", "is_new_upload": False, "error_message": None, "stage": "queued", "stage_detail": None,
        "progress": None, "progress_kind": None, "progress_done": None, "progress_total": None,
        "position": 1, "queue_position": 1, "queue": "summary", "cancel_requested": False, "can_cancel": True,
        "created_at": iso(900), "started_at": None, "completed_at": None, "finished_at": None,
    }


def many_segments(count=400):
    """More segments than the page renders whole, so the transcript has its own find bar."""
    return [{"speaker": f"SPEAKER_0{i % 2}", "sentence": f"Segment {i}: budget and hiring.", "start_time": i * 0.2, "end_time": i * 0.2 + 0.2}
            for i in range(count)]


class App:
    """The signed-in admin, with the queue's answer given by the test."""

    signed_in = None

    def __init__(self, browser, viewport=None, dark=False):
        viewport = viewport or DESKTOP
        phone = viewport["width"] < 768
        self.phone = phone
        # Answers are changed on their way to the browser, which a route can
        # only do while no service worker answers the request
        self.context = browser.new_context(viewport=viewport, locale="en-US", timezone_id="UTC", is_mobile=phone, has_touch=phone,
                                           color_scheme="dark" if dark else "light", storage_state=App.signed_in,
                                           service_workers="block")
        self.context.add_init_script("try { localStorage.setItem('darkMode', '%s'); } catch (e) {}" % ("true" if dark else "false"))
        self.page = self.context.new_page()
        self.problems = PageProblems(self.page, BASE)
        self.dialogs = []
        self.page.on("dialog", self._dialog)
        self.jobs = []
        self.patches = {}
        if App.signed_in is None:
            login(self.page, BASE, ADMIN_EMAIL, ADMIN_PASSWORD)
            App.signed_in = self.context.storage_state()
        listing = self.page.request.get(f"{BASE}/api/recordings?per_page=50")
        items = listing.json().get("recordings", []) if listing.ok else []
        self.ids = {r["title"]: r["id"] for r in items if r.get("title") in TITLES}
        self.page.route(re.compile(r"/api/recordings/job-queue-status$"), self._status)
        self.page.route(re.compile(r"/api/recordings/\d+$"), self._recording)

    def _dialog(self, dialog):
        self.dialogs.append(dialog.message)
        dialog.dismiss()

    def _status(self, route):
        route.fulfill(status=200, content_type="application/json", body=json.dumps({"server_time": iso(), "jobs": self.jobs}))

    def _recording(self, route):
        """A seeded recording may be changed on its way to the page."""
        recording_id = int(route.request.url.rsplit("/", 1)[1])
        patch = self.patches.get(recording_id)
        if route.request.method != "GET" or not patch:
            return route.continue_()
        response = route.fetch()
        body = response.json()
        body.update(patch)
        route.fulfill(response=response, body=json.dumps(body), headers={**response.headers, "content-type": "application/json"})

    # ---- the page ----------------------------------------------------------

    def close(self):
        self.context.close()

    def csrf(self):
        return self.page.locator('meta[name="csrf-token"]').first.get_attribute("content")

    def set_prefs(self, **prefs):
        response = self.page.request.post(f"{BASE}/api/user/preferences", headers={"X-CSRFToken": self.csrf(), "Content-Type": "application/json"},
                                          data=json.dumps(prefs))
        assert response.ok, f"could not save {prefs}: HTTP {response.status}"

    def record(self, title):
        """The recording as the instance has it."""
        return self.page.request.get(f"{BASE}/api/recordings/{self.ids[title]}").json()

    def leave(self):
        self.page.goto("about:blank")
        self.page.wait_for_timeout(300)
        self.problems.reset()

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
            raise AssertionError(f"the app did not load: {self.page.url} shows {self.page.inner_text('body')[:300]!r}") from error
        if recording is not None and self.phone:
            self.page.locator('[data-phone-bar="recording"]').wait_for(state="visible", timeout=60000)
            self.wait("() => { const el = document.querySelector('[data-phone-detail]'); return !!el && el.dataset.phoneRecord === 'full'; }", timeout=120000)
        elif recording is not None:
            self.page.locator("#mainContentColumns").wait_for(state="visible", timeout=60000)
            # The full record has arrived: its transcript is on the page
            self.page.locator("[data-tv-list]").first.wait_for(state="attached", timeout=60000)
        else:
            self.page.locator("aside.sidebar .recording-group > *").first.wait_for(state="visible", timeout=60000)
        self.rendered()

    def open_page(self, path):
        """Open a page outside the main app and wait for its header."""
        self.leave()
        self.page.goto(f"{BASE}{path}")
        self.page.locator("[data-user-menu-toggle]").wait_for(state="visible", timeout=60000)
        self.rendered()

    def rendered(self):
        """Two frames later: what the app was told is on the page."""
        self.page.evaluate("() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(done, 50))))")

    def wait(self, script, arg=None, timeout=WAIT):
        self.page.wait_for_function(script, arg=arg, timeout=timeout)

    def press(self, *keys):
        """Press keys one after the other, with the page rendered after each."""
        for key in keys:
            self.page.keyboard.press(key)
            try:
                self.rendered()
            except playwright_api.Error:
                # The key opened another page
                self.page.wait_for_load_state("load")

    def blur(self):
        """Take the focus out of any field, as a click on an empty part of the page does."""
        self.page.evaluate("() => { if (document.activeElement && document.activeElement !== document.body) document.activeElement.blur(); }")

    def cursor(self):
        """The id of the framed row of the list, or None."""
        return self.page.evaluate("""() => {
            const row = [...document.querySelectorAll('.recording-row[data-kbd-cursor]')].find((el) => el.getClientRects().length);
            return row ? Number(row.dataset.recordingId) : null;
        }""")

    def row_ids(self):
        return self.page.evaluate("() => [...document.querySelectorAll('aside.sidebar .recording-row')].filter((el) => el.getClientRects().length).map((el) => Number(el.dataset.recordingId))")

    def open_id(self):
        """The id of the open recording, from the address."""
        match = re.search(r"/recordings/(\d+)", self.page.url)
        return int(match.group(1)) if match else None

    def audio(self):
        return self.page.evaluate(AUDIO)

    def help_open(self):
        return self.page.locator(HELP).count() == 1 and self.page.locator(HELP).is_visible()

    def nothing_opened(self, label):
        assert self.page.locator(DIALOG).count() == 0, f"{label}: a dialog was opened"
        assert self.page.locator(MODAL).count() == 0, f"{label}: a modal was opened"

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

    def set_shortcuts(self, on):
        """Turn the account's keyboard shortcuts on or off.

        The account page no longer shows the checkbox (owner Q-ACCOUNT-SIMPLE,
        2026-11-30); the saved setting stays, so it is posted to the account
        form endpoint the checkbox used."""
        self.open_page("/account")
        form = {"csrf_token": self.csrf(), "preferences_form": "1", "keyboard_shortcuts_shown": "1"}
        if on:
            form["keyboard_shortcuts"] = "on"
        saved = self.page.request.post(f"{BASE}/account", form=form,
                                       headers={"X-CSRFToken": self.csrf(), "X-Requested-With": "XMLHttpRequest"})
        assert saved.ok, f"the preferences were not saved: HTTP {saved.status}"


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
    session.open_page("/account")
    saved = session.page.evaluate("() => [document.documentElement.dataset.uiTheme || 'default', document.documentElement.classList.contains('dark')]")
    session.set_prefs(ui_theme="default", dark_mode=False)
    yield session
    if not session.page.url.startswith(BASE):
        session.page.goto(f"{BASE}/")
    session.set_prefs(ui_theme=saved[0], dark_mode=saved[1])
    session.close()


@pytest.fixture(autouse=True)
def plain_state(request):
    """Each test starts with an empty queue, no changed recording and no dialog of the browser."""
    session = request.getfixturevalue("desk") if "desk" in request.fixturenames else None
    if session:
        session.jobs = []
        session.patches.clear()
        session.dialogs.clear()
    yield


# ---- the help --------------------------------------------------------------------





# ---- the recording list ----------------------------------------------------------







# ---- the open recording and the player -------------------------------------------











# ---- typing ----------------------------------------------------------------------







# ---- Escape ----------------------------------------------------------------------







# ---- other pages -----------------------------------------------------------------

def test_g_then_a_letter_opens_a_page_and_its_help(desk):
    page = desk.page
    desk.open_page("/#/aufnahmen")
    page.get_by_test_id("clinic-recordings-view").wait_for(state="visible", timeout=WAIT)
    desk.press("g", "s")
    page.wait_for_url(re.compile(r"/account$"), timeout=WAIT)
    page.locator("[data-user-menu-toggle]").wait_for(state="visible", timeout=60000)
    page.wait_for_timeout(500)
    desk.problems.reset()  # requests of the page that was left

    desk.press("?")
    page.locator(HELP).wait_for(state="visible", timeout=WAIT)
    groups = page.evaluate(HELP_ROWS)
    assert [g["group"] for g in groups] == ["general", "navigation"], "the account page lists the keys of the main app"
    labels = {row["label"] for group in groups for row in group["rows"]}
    assert labels.isdisjoint({en("shortcuts.moveInList"), "Nächste oder vorherige Aufnahme"})
    desk.shot("keyboard-shortcuts-help-account")
    desk.press("Escape")
    page.locator(HELP).wait_for(state="detached", timeout=WAIT)

    # Light and dark have no key
    dark = "() => document.documentElement.classList.contains('dark')"
    desk.press("Shift+D", "d")
    assert page.evaluate(dark) is False
    desk.check("account", utilities=False)

    desk.press("g", "d")
    page.wait_for_url(re.compile(r"/admin$"), timeout=WAIT)
    page.locator("[data-user-menu-toggle]").wait_for(state="visible", timeout=60000)


def test_focus_typing_and_stored_shortcut_preference(desk):
    """Real account controls retain native keys and honor the saved shortcut choice."""
    page = desk.page
    desk.open_page("/account")
    name = page.locator("#user_name")
    name.fill("")
    name.focus()
    desk.press("g", "d", "?")
    assert name.input_value() == "gd?" and page.url == f"{BASE}/account"
    assert page.locator(HELP).count() == 0

    preferences = page.locator("#tab-preferences")
    preferences.focus()
    page.keyboard.press("Enter")
    playwright_api.expect(preferences).to_have_attribute("aria-pressed", "true")
    assert page.locator("#content-preferences").is_visible()

    assert page.evaluate("window.speakrShortcuts.enabled") is True
    try:
        desk.set_shortcuts(False)
        desk.open_page("/account")
        assert page.evaluate("window.speakrShortcuts.enabled") is False
        desk.blur()
        desk.press("?", "g", "d")
        assert page.url == f"{BASE}/account" and page.locator(HELP).count() == 0
    finally:
        desk.set_shortcuts(True)
    desk.open_page("/account")
    desk.blur()
    desk.press("?")
    playwright_api.expect(page.locator(HELP)).to_be_visible()
    desk.press("Escape")
    playwright_api.expect(page.locator(HELP)).to_have_count(0)


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("dark", (False, True), ids=("light", "dark"))
def test_the_help_in_every_theme(browser, desk, theme, dark):
    session = App(browser, dark=dark)
    try:
        session.open_page("/account")
        session.set_prefs(ui_theme=theme, dark_mode=dark)
        session.open_page("/account")
        page = session.page
        where = f"{theme} {'dark' if dark else 'light'}"
        assert page.locator("html").get_attribute("data-ui-theme") == theme
        assert page.evaluate("() => document.documentElement.classList.contains('dark')") == dark
        session.press("?")
        page.locator(HELP).wait_for(state="visible", timeout=WAIT)
        page.wait_for_timeout(300)  # the panel's opening animation
        look = page.evaluate(HELP_LOOK)
        for part in ("label", "heading", "then", "key"):
            assert look[part] >= 4.5, f"{where}: {part} has a contrast of {look[part]:.2f}"
        assert look["keyBorder"] >= 1, f"{where}: a key has no border"
        box = look["panel"]
        assert box["left"] >= 0 and box["top"] >= 0 and box["right"] <= DESKTOP["width"] and box["bottom"] <= DESKTOP["height"], f"{where}: {box}"
        assert look["columns"] == 2, f"{where}: the groups are in {look['columns']} columns"
        assert look["sideways"] <= 0, f"{where}: the help scrolls sideways by {look['sideways']}px"
        assert [group["group"] for group in page.evaluate(HELP_ROWS)] == ["general", "navigation"], where
        session.shot(f"keyboard-shortcuts-help-{theme}-{'dark' if dark else 'light'}")
        session.press("Escape")
        page.locator(HELP).wait_for(state="detached", timeout=WAIT)
        session.check(where, utilities=False)
    finally:
        if session.page.url.startswith(BASE):
            session.set_prefs(ui_theme="default", dark_mode=False)
        session.close()


def test_the_phone_layout_has_no_shortcuts(browser, desk):
    """At phone width (390x844), /account is desktop-only with no account menu and ? does nothing."""
    session = App(browser, PHONE)
    try:
        page = session.page
        page.goto(f"{BASE}/account")
        heading = page.get_by_role("heading", name="Diese Seite ist nur am Computer verfügbar.", exact=True)
        heading.wait_for(state="visible", timeout=WAIT)
        back = page.get_by_role("link", name="Zur Aufnahme", exact=True)
        playwright_api.expect(back).to_be_visible(timeout=WAIT)
        playwright_api.expect(page.locator("[data-user-menu-toggle]")).not_to_be_visible()
        playwright_api.expect(page.locator("[data-shortcuts-help]")).not_to_be_visible()

        session.blur()
        session.press("?")
        assert page.url == f"{BASE}/account"
        playwright_api.expect(heading).to_be_visible()
        playwright_api.expect(back).to_be_visible()
        assert page.locator(HELP).count() == 0
        session.nothing_opened("phone account")
        session.check("phone account", utilities=False)
    finally:
        session.close()
