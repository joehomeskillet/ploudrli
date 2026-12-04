"""Browser contract proof for primitives.css Q-BUTTONS & primary-action rules."""

from __future__ import annotations

import functools
import http.server
import os
from pathlib import Path
import threading

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]

HTML = """<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="/static/css/tokens.css">
<link rel="stylesheet" href="/static/css/styles.css">
<link rel="stylesheet" href="/static/css/primitives.css">
</head>
<body style="margin:0;padding:16px;background:var(--bg-primary);color:var(--text-primary)">
  <main style="max-width:42rem;display:grid;gap:16px">
    <nav class="tabs" aria-label="Test-Reiter" style="flex-wrap:wrap">
      <button type="button" class="tab is-active">Aktiv</button>
      <button type="button" class="tab">Inaktiv</button>
      <button type="button" class="tab" disabled>Gesperrt</button>
    </nav>
    <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center">
      <button type="button" class="btn btn--primary">Speichern</button>
      <button type="button" class="btn btn--ghost">Abbrechen</button>
      <button type="button" class="btn btn--quiet">Zurücksetzen</button>
      <button type="button" class="btn btn--sm btn--ghost">Klein</button>
      <button type="button" class="btn btn--icon btn--ghost" aria-label="Bearbeiten">+</button>
      <button type="button" class="btn btn--icon btn--sm btn--ghost" aria-label="Entfernen">×</button>
    </div>
    <input type="text" class="field" aria-label="Name" value="Muster">
    <div class="modal-panel modal-panel--sm" style="position:static;max-height:none">
      <div class="modal-header">
        <h2 class="modal-title">Dialog</h2>
        <button type="button" class="modal-close" aria-label="Schliessen">×</button>
      </div>
      <div class="modal-body">Inhalt</div>
      <div class="modal-footer">
        <button type="button" class="btn btn--quiet">Verwerfen</button>
        <button type="button" class="btn btn--primary">Bestätigen</button>
      </div>
    </div>
  </main>
</body>
</html>
"""


def test_primitives_buttons_and_tabs_light_and_dark():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
                args=["--no-sandbox"],
            )
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.route("**/primitives-probe", lambda r: r.fulfill(content_type="text/html", body=HTML))
            page.goto(f"http://127.0.0.1:{server.server_port}/primitives-probe")
            page.evaluate("() => Promise.all(document.getAnimations().map((a) => a.finished))")

            for dark, expected_primary_bg in ((False, "rgb(122, 28, 62)"), (True, "rgb(209, 139, 163)")):
                page.evaluate("(d) => document.documentElement.classList.toggle('dark', d)", dark)
                page.wait_for_timeout(180)  # let CSS color transitions (120ms) settle
                for vw, vh, font_pct in ((1440, 900, "100%"), (390, 844, "100%"), (390, 844, "200%"), (320, 640, "100%")):
                    page.set_viewport_size({"width": vw, "height": vh})
                    page.evaluate("(pct) => { document.documentElement.style.fontSize = pct; }", font_pct)

                    overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
                    assert not overflow, f"horizontal overflow at {vw}x{vh} {font_pct} dark={dark}"

                    boxes = page.evaluate("""() => {
                        const selectors = ['.btn', '.btn--sm', '.btn--icon', '.btn--icon.btn--sm', '.btn--quiet', '.btn--primary', '.modal-close', '.tab', '.field'];
                        return selectors.map((sel) => {
                            const el = document.querySelector(sel);
                            const r = el.getBoundingClientRect();
                            const cs = getComputedStyle(el);
                            return { sel, w: r.width, h: r.height, bg: cs.backgroundColor, bw: cs.borderTopWidth, bc: cs.borderTopColor };
                        });
                    }""")
                    for item in boxes:
                        assert item["w"] >= 44 and item["h"] >= 44, (vw, vh, font_pct, dark, item)
                        if item["sel"] in (".btn--quiet", ".modal-close"):
                            assert item["bw"] != "0px" and item["bc"] not in ("rgba(0, 0, 0, 0)", "transparent"), (dark, item)
                            assert item["bg"] not in ("rgba(0, 0, 0, 0)", "transparent"), (dark, item)
                        if item["sel"] == ".btn--primary":
                            assert item["bg"] == expected_primary_bg, (dark, item)

            for dark, accent in ((False, "rgb(122, 28, 62)"), (True, "rgb(209, 139, 163)")):
                page.set_viewport_size({"width": 1440, "height": 900})
                page.evaluate("() => { document.documentElement.style.fontSize = '100%'; }")
                page.evaluate("(d) => document.documentElement.classList.toggle('dark', d)", dark)
                page.wait_for_timeout(180)
                # V1 (orchestrator release 2026-12-04): the former check demanded a frame and a
                # surface on .tab (rejected box look). Flat tab contract replaces it; 44/48 px stays above.
                tabs = page.evaluate("""() => [...document.querySelectorAll('.tabs .tab')].map((el) => {
                    const cs = getComputedStyle(el);
                    return { text: el.textContent, bg: cs.backgroundColor, bt: cs.borderTopWidth, bl: cs.borderLeftWidth,
                             bb: cs.borderBottomWidth, bbc: cs.borderBottomColor, radius: cs.borderTopLeftRadius,
                             weight: cs.fontWeight, size: parseFloat(cs.fontSize), color: cs.color, shadow: cs.boxShadow };
                })""")
                active, inactive, disabled = tabs
                for tab in tabs:
                    assert tab["bg"] in ("rgba(0, 0, 0, 0)", "transparent"), (dark, tab)
                    assert tab["bt"] == "0px" and tab["bl"] == "0px", (dark, tab)
                    assert tab["radius"] == "0px" and tab["shadow"] == "none", (dark, tab)
                    assert tab["bb"] == "3px" and tab["size"] >= 14, (dark, tab)
                assert active["bbc"] == accent and active["weight"] == "600", (dark, active)
                assert inactive["bbc"] in ("rgba(0, 0, 0, 0)", "transparent") and inactive["weight"] == "400", (dark, inactive)

                page.hover("text=Inaktiv")
                page.wait_for_timeout(180)
                hovered = page.evaluate("""() => { const cs = getComputedStyle([...document.querySelectorAll('.tab')][1]);
                    return { bg: cs.backgroundColor, bbc: cs.borderBottomColor, color: cs.color }; }""")
                assert hovered["bg"] in ("rgba(0, 0, 0, 0)", "transparent"), (dark, hovered)
                assert hovered["bbc"] not in ("rgba(0, 0, 0, 0)", "transparent") and hovered["bbc"] != accent, (dark, hovered)
                page.mouse.move(0, 0)

                assert page.evaluate("document.querySelector('.tab:disabled') !== null")
                assert float(page.evaluate("getComputedStyle(document.querySelector('.tab:disabled')).opacity")) < 1

                weights = page.evaluate("""() => ['.btn', '.tab.is-active', '.modal-title']
                    .map((sel) => getComputedStyle(document.querySelector(sel)).fontWeight)""")
                assert all(w in ("400", "600") for w in weights), (dark, weights)

                # Focus ring: 3px wide, 3px off the edge, on tab, button and field.
                page.keyboard.press("Tab")
                for sel in (".tab.is-active", ".btn--primary", ".field", ".modal-close"):
                    page.evaluate("(s) => document.querySelector(s).focus()", sel)
                    ring = page.evaluate("""(s) => { const cs = getComputedStyle(document.querySelector(s));
                        return { w: cs.outlineWidth, o: cs.outlineOffset, st: cs.outlineStyle }; }""", sel)
                    assert ring == {"w": "3px", "o": "3px", "st": "solid"}, (dark, sel, ring)
                page.evaluate("document.activeElement.blur()")

            touch = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            touch.route("**/primitives-probe", lambda r: r.fulfill(content_type="text/html", body=HTML))
            touch.goto(f"http://127.0.0.1:{server.server_port}/primitives-probe")
            touch.evaluate("() => Promise.all(document.getAnimations().map((a) => a.finished))")
            small = touch.evaluate("""() => [...document.querySelectorAll('.btn, .tab, .modal-close')]
                .map((el) => ({ cls: el.className, w: el.getBoundingClientRect().width, h: el.getBoundingClientRect().height }))
                .filter((box) => box.w < 48 || box.h < 48)""")
            assert not small, small

            browser.close()
    finally:
        server.shutdown()
