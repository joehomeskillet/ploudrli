"""Account-row actions wrap as whole buttons and stay at least 44 px.

The fixture loads the real admin stylesheets and, after them, the compact
30 px rule from templates/index.html. The row rules in clinic-admin.css have
to win that cascade.
"""

from __future__ import annotations

import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SHOTS = ROOT / ".wp" / "shots"
FIXTURE = "/.wp/account-row-fixture.html"

HTML = """<!DOCTYPE html>
<html lang="de-CH">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="/static/css/tokens.css">
<link rel="stylesheet" href="/static/css/styles.css">
<link rel="stylesheet" href="/static/css/primitives.css">
<link rel="stylesheet" href="/static/css/clinic-v8.css">
<link rel="stylesheet" href="/static/css/clinic-admin.css">
<style>
.v8-ui .v8-admin-page section[aria-labelledby=acc-title] td button{margin-right:6px;min-height:30px;padding:5px 9px;font-size:12px}
button:where(.v8-admin-page *){border:1px solid var(--line);border-radius:8px;background:var(--surface);padding:9px 13px;font-weight:600;display:inline-flex;align-items:center;justify-content:center;min-height:38px}
</style>
</head>
<body class="v8-ui">
<div class="cadm" data-admin-view="clinic-admin-users" style="padding:16px">
  <div class="cadm-layout">
    <nav class="cadm-nav" aria-label="Verwaltung"><p class="cadm-nav__label">Konten</p></nav>
    <div class="cadm-main">
      <div class="clinic-users-view v8-page v8-admin-page">
        <section class="cadm-panel" aria-labelledby="acc-title">
          <h2 id="acc-title" class="cadm-title">Benutzer und Rollen</h2>
          <div class="cadm-tablewrap">
            <table class="cadm-table cadm-account-table" aria-label="Konten">
              <thead><tr>
                <th scope="col">Benutzername</th><th scope="col">E-Mail</th><th scope="col">Rollen</th>
                <th scope="col">Status</th><th scope="col">Anmelderichtlinie</th>
                <th scope="col" class="cadm-col-actions"><span class="sr-only">Bearbeiten</span></th>
              </tr></thead>
              <tbody><tr>
                <th scope="row"><strong class="cadm-account-name">author-v860</strong></th>
                <td data-label="E-Mail">author-v860@local.test</td>
                <td data-label="Rollen"><span class="cadm-muted">Keine Rolle</span></td>
                <td data-label="Status"><span class="pill-status pill-status--success">Aktiv</span></td>
                <td data-label="Anmelderichtlinie">Nur lokal</td>
                <td class="cadm-col-actions">
                  <span class="cadm-actions">
                    <button type="button" class="btn btn--sm btn--ghost">Bearbeiten</button>
                    <button type="button" class="btn btn--sm btn--ghost">Neues Passwort</button>
                    <button type="button" class="btn btn--sm btn--ghost">Deaktivieren</button>
                  </span>
                </td>
              </tr></tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  </div>
</div>
</body></html>
"""

MEASURE = """
() => {
  const buttons = [...document.querySelectorAll('.cadm-actions .btn')];
  const group = document.querySelector('.cadm-actions');
  const gap = parseFloat(getComputedStyle(group).columnGap);
  const boxes = buttons.map((button) => {
    const rect = button.getBoundingClientRect();
    const style = getComputedStyle(button);
    const range = document.createRange();
    range.selectNodeContents(button);
    return {
      text: button.textContent,
      left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom,
      width: rect.width, height: rect.height,
      font: parseFloat(style.fontSize),
      minHeight: parseFloat(style.minHeight),
      whiteSpace: style.whiteSpace,
      borderStyle: style.borderTopStyle,
      borderWidth: parseFloat(style.borderTopWidth),
      textOverflow: button.scrollWidth - button.clientWidth,
      lines: range.getClientRects().length,
    };
  });
  const first = buttons[0];
  first.focus();
  const focus = getComputedStyle(first);
  return {
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    coarse: matchMedia('(pointer: coarse)').matches,
    gap,
    boxes,
    focus: { style: focus.outlineStyle, width: parseFloat(focus.outlineWidth) },
  };
}
"""


class _Quiet(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt: str, *args) -> None:
        return


@pytest.fixture(scope="module")
def row_page():
    from playwright.sync_api import sync_playwright

    fixture = ROOT / FIXTURE.lstrip("/")
    fixture.parent.mkdir(parents=True, exist_ok=True)
    fixture.write_text(HTML, encoding="utf-8")
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Quiet)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    playwright = sync_playwright().start()
    browser = playwright.chromium.launch(args=["--no-sandbox"])
    try:
        yield server.server_address[1], browser
    finally:
        browser.close()
        playwright.stop()
        server.shutdown()
        fixture.unlink(missing_ok=True)


def _open(browser, port: int, width: int, height: int, theme: str, font: str):
    page = browser.new_page(viewport={"width": width, "height": height})
    page.goto(f"http://127.0.0.1:{port}{FIXTURE}")
    if theme == "dark":
        page.evaluate("() => document.documentElement.classList.add('dark')")
    page.evaluate("(size) => { document.documentElement.style.fontSize = size; }", font)
    return page


def _assert_buttons(data: dict, width: int, *, one_row: bool) -> None:
    boxes = data["boxes"]
    assert [box["text"] for box in boxes] == ["Bearbeiten", "Neues Passwort", "Deaktivieren"]
    floor = 48 if data["coarse"] else 44
    assert data["overflow"] <= 0
    assert abs(data["gap"] - 8) < 0.6
    assert data["focus"] == {"style": "solid", "width": 3}
    tops = {round(box["top"]) for box in boxes}
    assert (len(tops) == 1) if one_row else tops
    needed = sum(box["width"] for box in boxes) + data["gap"] * (len(boxes) - 1)
    group_right = max(box["right"] for box in boxes)
    group_left = min(box["left"] for box in boxes)
    if needed > (group_right - group_left) + 1:
        assert len(tops) > 1
    for box in boxes:
        assert box["whiteSpace"] == "nowrap"
        assert box["lines"] == 1
        assert box["textOverflow"] <= 0
        assert box["height"] >= floor
        assert box["minHeight"] >= floor
        assert box["font"] >= 14
        assert box["borderStyle"] == "solid"
        assert box["borderWidth"] >= 1
        assert box["left"] >= 0
        assert box["right"] <= width + 1
    for earlier, later in zip(boxes, boxes[1:]):
        overlaps = not (
            earlier["right"] <= later["left"] + 0.5
            or later["right"] <= earlier["left"] + 0.5
            or earlier["bottom"] <= later["top"] + 0.5
            or later["bottom"] <= earlier["top"] + 0.5
        )
        assert not overlaps


CASES = (
    (1440, 900, "light", "100%", "1440x900-light.png", True),
    (1440, 900, "dark", "100%", "1440x900-dark.png", True),
    (1280, 800, "light", "100%", "1280x800-light.png", False),
    (1280, 800, "dark", "100%", "1280x800-dark.png", False),
    (390, 844, "light", "100%", "390x844-100.png", False),
    (390, 844, "light", "200%", "390x844-200.png", False),
    (320, 640, "light", "100%", "320x640.png", False),
)


@pytest.mark.parametrize(("width", "height", "theme", "font", "shot", "one_row"), CASES)
def test_account_row_buttons_wrap_whole(row_page, width, height, theme, font, shot, one_row):
    port, browser = row_page
    page = _open(browser, port, width, height, theme, font)
    try:
        data = page.evaluate(MEASURE)
        _assert_buttons(data, width, one_row=one_row)
        SHOTS.mkdir(parents=True, exist_ok=True)
        target = SHOTS / shot
        try:
            page.screenshot(path=str(target))
        except Exception:
            page.screenshot(path=str(target))
    finally:
        page.close()
