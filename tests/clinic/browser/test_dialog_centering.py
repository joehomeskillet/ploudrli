"""Dialog centering and size (owner 2026-12-06): popups stay mittig, head/foot visible.

Opens a narrow confirm, a wide editor and a tall body in the dialog-standard
harness. Checks left/right (±2 px), vertical mittig when short, and that head
and foot stay in the viewport while only the body scrolls when content is tall.
No horizontal overflow.
"""
from __future__ import annotations

import functools
import json
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from playwright.sync_api import expect

import v8_browser_support as support
from test_dialog_standard_browser import DEPARTURE, HARNESS, HARNESS_JS, USER_SWITCH
from test_tpl_document_tab import PRIVATE_ID, SEED

ROOT = Path(__file__).resolve().parents[3]

SAMPLES = ("departure", "opencloud", "filter")
VIEWPORTS = ((1440, 900), (1280, 720), (390, 844))

LAYOUT = """(dialog) => {
  const box = dialog.getBoundingClientRect();
  const head = dialog.querySelector('.clinic-dialog__head');
  const body = dialog.querySelector('.clinic-dialog__body');
  const foot = dialog.querySelector('.clinic-dialog__foot');
  const visible = (node) => {
    if (!node) return false;
    const r = node.getBoundingClientRect();
    return r.top >= -2 && r.bottom <= innerHeight + 2 && r.height > 0;
  };
  const cs = getComputedStyle(dialog);
  const bodyCs = body ? getComputedStyle(body) : null;
  return {
    left: box.left, right: innerWidth - box.right,
    top: box.top, bottom: innerHeight - box.bottom,
    width: box.width, height: box.height, vw: innerWidth, vh: innerHeight,
    sideways: Math.max(0, dialog.scrollWidth - dialog.clientWidth),
    bodySideways: body ? Math.max(0, body.scrollWidth - body.clientWidth) : 0,
    headVisible: visible(head), footVisible: visible(foot),
    dialogOverflowY: cs.overflowY, bodyOverflowY: bodyCs && bodyCs.overflowY,
    bodyScrolls: body ? body.scrollHeight > body.clientHeight + 1 : false,
  };
}"""

TALL_FILL = """(dialog) => {
  const body = dialog.querySelector('.clinic-dialog__body');
  const filler = document.createElement('div');
  filler.setAttribute('data-tall-probe', '');
  filler.style.minHeight = Math.ceil(innerHeight * 1.6) + 'px';
  filler.textContent = 'Synthetischer Langer Inhalt für die Scroll-Prüfung.';
  body.appendChild(filler);
}"""


@pytest.fixture(scope="module")
def harness_base():
    files = {"/harness.html": HARNESS.encode(), "/harness.js": HARNESS_JS.encode()}

    class Handler(SimpleHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path in files:
                body = files[path]
                self.send_response(200)
                self.send_header(
                    "Content-Type",
                    "text/javascript" if path.endswith(".js") else "text/html; charset=utf-8",
                )
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if not path.startswith("/static/"):
                self.send_error(404)
                return
            super().do_GET()

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(ROOT)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def page(browser, harness_base):
    context = browser.new_context(viewport={"width": 1440, "height": 900}, locale="de-CH")
    page = context.new_page()
    page.add_init_script(
        f"window.USER_SWITCH = {json.dumps(USER_SWITCH)}; window.DEPARTURE = {json.dumps(DEPARTURE)};"
    )
    page.goto(harness_base + "/harness.html")
    page.wait_for_function("window.harnessReady === true")
    yield page
    context.close()


def _open(page, name: str):
    page.evaluate("name => window.harness.show(name)", name)
    dialog = page.locator("#stage dialog[open]")
    expect(dialog).to_have_count(1)
    return dialog


def _assert_centered(seen: dict, name: str, viewport: tuple[int, int]) -> None:
    assert abs(seen["left"] - seen["right"]) <= 2, (name, viewport, seen)
    assert seen["left"] >= -2 and seen["right"] >= -2, (name, viewport, seen)
    assert seen["top"] >= -2 and seen["bottom"] >= -2, (name, viewport, seen)
    assert seen["sideways"] == 0 and seen["bodySideways"] == 0, (name, viewport, seen)
    tall = seen["height"] >= seen["vh"] - 8
    if tall:
        assert seen["headVisible"] and seen["footVisible"], (name, viewport, seen)
    else:
        assert abs(seen["top"] - seen["bottom"]) <= 2, (name, viewport, seen)


@pytest.mark.parametrize("name", SAMPLES)
@pytest.mark.parametrize("viewport", VIEWPORTS, ids=["1440x900", "1280x720", "390x844"])
def test_sample_dialogs_are_centered(page, name, viewport):
    width, height = viewport
    page.set_viewport_size({"width": width, "height": height})
    dialog = _open(page, name)
    seen = dialog.evaluate(LAYOUT)
    _assert_centered(seen, name, viewport)
    page.evaluate("window.harness.hide()")


def test_tall_body_keeps_head_and_foot_visible(page):
    page.set_viewport_size({"width": 1280, "height": 720})
    dialog = _open(page, "departure")
    dialog.evaluate(TALL_FILL)
    page.wait_for_timeout(50)
    seen = dialog.evaluate(LAYOUT)
    assert seen["dialogOverflowY"] in ("hidden", "clip"), seen
    assert seen["bodyOverflowY"] in ("auto", "scroll"), seen
    assert seen["bodyScrolls"], seen
    assert seen["headVisible"] and seen["footVisible"], seen
    assert abs(seen["left"] - seen["right"]) <= 2, seen
    assert seen["sideways"] == 0 and seen["bodySideways"] == 0, seen
    page.evaluate("window.harness.hide()")


def test_change_password_markup_is_clinic_dialog():
    """account.html uses the dialog standard (no modal-overlay panel)."""
    html = (ROOT / "templates" / "account.html").read_text(encoding="utf-8")
    assert 'id="changePasswordModal" class="clinic-dialog"' in html
    assert 'id="change-password-title" class="clinic-dialog__title"' in html
    assert 'id="cancelBtn" class="button"' in html
    assert "modal-panel--sm" not in html.split("changePasswordModal", 1)[-1].split("{% endif %}", 1)[0]


# --- Real app: seeded server, real login, all page stylesheets -------------------------------------

@pytest.fixture(scope="module")
def real_base(tmp_path_factory):
    source = support.SERVER.replace("server = make_server", SEED + "    db.session.commit()\nserver = make_server")
    assert source != support.SERVER
    with support.serve_app(tmp_path_factory.mktemp("dialog-centering"), source) as base:
        yield base


@pytest.fixture(scope="module")
def author_state(browser, real_base):
    return support.login(browser, real_base, support.ROLES["author"])


@pytest.fixture
def real_page(browser, author_state):
    context = browser.new_context(storage_state=author_state, viewport={"width": 1440, "height": 900}, locale="de-CH")
    page = context.new_page()
    yield page
    context.close()


REAL_VIEWPORTS = ((1440, 900), (1280, 720))


@pytest.mark.parametrize("viewport", REAL_VIEWPORTS, ids=["1440x900", "1280x720"])
def test_real_password_dialog_is_narrow_and_centered(real_page, real_base, viewport):
    """/account: short form dialog, standard width, equal left/right and top/bottom space."""
    real_page.set_viewport_size({"width": viewport[0], "height": viewport[1]})
    real_page.goto(real_base + "/account")
    real_page.get_by_role("button", name="Passwort ändern").click()
    dialog = real_page.locator("dialog#changePasswordModal[open]")
    expect(dialog).to_have_count(1)
    seen = dialog.evaluate(LAYOUT)
    _assert_centered(seen, "changePasswordModal", viewport)
    assert seen["width"] <= 640 + 1, seen
    assert dialog.evaluate("el => el.matches(':modal')")


@pytest.mark.parametrize("viewport", REAL_VIEWPORTS, ids=["1440x900", "1280x720"])
def test_real_document_editor_is_fullscreen_and_tooltips_are_not_clipped(real_page, real_base, viewport):
    """Owner 06.12.2026: Dokumenteditor Vollbild. «Dokument bearbeiten» is no centred popup any more:
    the editor covers the window (±2 px); the other dialogs in this file stay centred popups.
    The toolbar tooltips must still stay inside the dialog body (not clipped)."""
    real_page.set_viewport_size({"width": viewport[0], "height": viewport[1]})
    real_page.goto(real_base + "/#/aufnahmen")
    support._wait_loading_overlay_gone(real_page)
    row = real_page.locator(f'[data-testid=open-link][data-id="{PRIVATE_ID}"]')
    expect(row).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    row.click()
    doc = real_page.get_by_test_id("dictation-document")
    fill = doc.get_by_test_id("document-fill")
    change = doc.get_by_role("button", name="Dokument bearbeiten", exact=True)
    expect(fill.or_(change)).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    (fill if fill.is_visible() else change).click()
    dialog = real_page.locator("dialog.clinic-dialog--fullscreen[open]")
    expect(dialog.get_by_test_id("document-toolbar")).to_be_visible()
    real_page.wait_for_timeout(100)
    seen = dialog.evaluate(LAYOUT)
    assert abs(seen["width"] - seen["vw"]) <= 2 and abs(seen["height"] - seen["vh"]) <= 2, seen
    assert seen["left"] <= 2 and seen["right"] <= 2 and seen["top"] <= 2 and seen["bottom"] <= 2, seen
    assert seen["sideways"] == 0, seen
    assert seen["headVisible"], seen
    for kind in ("h1", "bold", "redo"):
        dialog.get_by_test_id("document-format-" + kind).hover()
        real_page.wait_for_timeout(150)
        tip = dialog.evaluate(
            """(dlg) => {
              const tip = [...dlg.querySelectorAll('.tooltip')].find(
                (t) => getComputedStyle(t).visibility === 'visible' && getComputedStyle(t).opacity !== '0');
              if (!tip) return null;
              const t = tip.getBoundingClientRect(), b = dlg.querySelector('.clinic-dialog__body').getBoundingClientRect();
              return {top: t.top - b.top, left: t.left - b.left, right: b.right - t.right, bottom: b.bottom - t.bottom};
            }"""
        )
        assert tip is not None, kind
        assert min(tip.values()) >= -1, (kind, tip)
