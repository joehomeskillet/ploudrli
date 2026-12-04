#!/usr/bin/env python3
"""Gerenderte Design-Prüfung (CC-04): Geometrie 44/48 px, Kontrast, sichtbarer Fokus, Textgrösse >= 14 px.

Geprüft werden nur inventarisierte Ansichten aus der Konfiguration (--config). Jedes Prüfziel gehört zu
einer Rolle: operation (operative Aktion), navigation, brand (Marke), account (Konto) oder field (Feld).
Füllung oder Rahmen wird nur für operative Aktionen (Darstellung button oder menu-item) verlangt; Navigation,
Marke und Konto müssen flach sein. Reiter: nur der aktive Reiter trägt eine Unterlinie, und zwar in
--brand-accent; graue oder sonstige Unterlinien (aktiv wie inaktiv) scheitern. Zeilentitel (record-link):
Zeilenfläche nur ohne erkennbaren Kontrast zur Elternfläche (<= 1,05) und ein Zeilentrenner unten sind erlaubt;
Rahmen an den übrigen Seiten, Schatten oder Radius mit Fläche/Trenner (Minibutton) scheitern. Jedes sichtbare interaktive Element im Prüfbereich muss
klassifiziert sein, sonst scheitert die Ansicht. Ein Hintergrundbild macht den Kontrast unbestimmbar,
ausser es ist der Pfeil eines Formularfelds (Select, Eingabe, Textarea) und das Feld hat eine deckende
background-color: dann zählt diese Farbe. Ohne gesetzte Farbe bleibt der Kontrast unbestimmbar.

Zustandsansichten: "steps" (click, fill+value, abort, wait) führen nach dem Öffnen echte Bedienschritte aus
(z. B. Tabellenansicht, Suche ohne Treffer, abgebrochene Abfrage für den Ladefehler).

Ausschlüsse ("excluded": Selektor plus Begründung) stehen nur in der geprüften Konfiguration, nie im Quellcode,
und erscheinen im Bericht. Ansichten vom Typ "app" laufen über den vorhandenen Browser-Test-Server
(tests/clinic/browser/v8_browser_support.py, synthetische Daten), Typ "static" über eine HTML-Datei.

Exit: 0 alle Kombinationen bestanden, 1 mindestens eine gescheitert, 2 blocked (unbekannte Ansicht,
leere Auswahl, fehlende/ungültige Konfiguration, Browser oder Server nicht gestartet, Navigation
fehlgeschlagen). Nur Exit 0 ist ein PASS.

    venv/bin/python scripts/design/design_audit.py --config=scripts/design/audit.config.json --views=login
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BROWSER_SUPPORT = ROOT / "tests" / "clinic" / "browser"
DEFAULT_CONFIG = ROOT / "scripts" / "design" / "audit.config.json"
DESKTOP_TARGET = 44
TOUCH_TARGET = 48
MIN_TEXT = 14
# menu-item (Eintrag eines Menüs) ist eine operative Aktion und wird wie ein Button geprüft.
KINDS = {"operation": ("button", "menu-item"), "navigation": ("tab", "plain", "record-link"),
         "brand": ("brand",), "account": ("avatar", "plain"), "field": ("field",)}
INTERACTIVE = ("a[href], button, input:not([type=hidden]), select, textarea, summary, "
               "[role=tab], [role=button], [role=menuitem], [role=link], [tabindex]:not([tabindex='-1'])")


# Wie conftest.py: Wegwerf-SQLite (nur mit PLOUDRLI_TEST_SQLITE erlaubt), keine echten externen Dienste.
TEST_SERVER_ENV = {
    "PLOUDRLI_TEST_SQLITE": "1",
    "CLINIC_UPSTREAM_LOCK": str(ROOT / "tests" / "clinic" / "data" / "upstream-lock.synthetic-resolved.json"),
    **{name: "" for name in ("TEXT_MODEL_BASE_URL", "TEXT_MODEL_NAME", "ASR_BASE_URL", "TRANSCRIPTION_MODEL",
                             "TRANSCRIPTION_CONNECTOR", "CLINIC_GPU_ASR_BASE_URL", "CLINIC_LIVE_ASR_BASE_URL",
                             "CLINIC_ASR_PROMPTS_ENABLED", "SSO_CLIENT_SECRET", "SSO_DISCOVERY_URL")},
    "USE_ASR_ENDPOINT": "false", "TEXT_MODEL_API_KEY": "test-key", "TRANSCRIPTION_API_KEY": "test-key",
    "TRANSCRIPTION_BASE_URL": "http://127.0.0.1:9/v1", "SECRET_KEY": "design-audit-secret-key",
    "JOB_QUEUE_WORKERS": "0", "SUMMARY_QUEUE_WORKERS": "0", "CONVERT_QUEUE_WORKERS": "0",
}


class Blocked(Exception):
    """Prüfung nicht durchführbar. Nie ein PASS."""


def need(ok: bool, message: str) -> None:
    if not ok:
        raise Blocked(message)


# --- Konfiguration und Auswahl ----------------------------------------------------------------------

def parse_args(argv: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in argv:
        m = re.fullmatch(r"--([a-z-]+)=(.*)", item)
        if not m:
            raise Blocked(f"Unbekanntes Argument: {item}")
        if m.group(1) in out:
            raise Blocked(f"Option mehrfach angegeben: {m.group(1)}")
        out[m.group(1)] = m.group(2)
    unknown = set(out) - {"config", "views", "viewports", "themes", "out"}
    if unknown:
        raise Blocked(f"Unbekannte Optionen: {sorted(unknown)}")
    return out


def load_config(path: Path) -> dict:
    if not path.is_file():
        raise Blocked(f"Konfiguration fehlt: {path}")
    try:
        cfg = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise Blocked(f"Konfiguration ungültig: {exc}") from exc
    need(cfg.get("version") == 1 and cfg.get("readyForExecution") is True, "Konfiguration nicht bereit (version 1, readyForExecution).")
    need(cfg.get("dataMode") == "synthetic", "Nur synthetische Daten (dataMode=synthetic).")
    need(isinstance(cfg.get("inventoryEvidence"), str) and cfg["inventoryEvidence"].strip(), "Inventarnachweis fehlt.")
    need(isinstance(cfg.get("viewports"), dict) and cfg["viewports"], "Viewport-Inventar fehlt.")
    for name, vp in cfg["viewports"].items():
        need(vp.get("width", 0) > 0 and vp.get("height", 0) > 0 and isinstance(vp.get("touch"), bool), f"Viewport unvollständig: {name}")
    fallback = cfg.get("accentFallback", {})
    need(isinstance(fallback, dict) and all(k in ("light", "dark") and isinstance(v, str) for k, v in fallback.items()),
         "accentFallback ungültig (nur light/dark mit Farbwert).")
    need(isinstance(cfg.get("themes"), list) and cfg["themes"] and set(cfg["themes"]) <= {"light", "dark"}, "themes ungültig.")
    need(isinstance(cfg.get("views"), dict) and cfg["views"], "Keine inventarisierten Ansichten.")
    for vid, view in cfg["views"].items():
        need(view.get("type") in ("app", "static"), f"Ansichtstyp fehlt: {vid}")
        need(bool(view.get("readySelector") and view.get("scope")), f"readySelector/scope fehlt: {vid}")
        if view["type"] == "app":
            need(bool(view.get("page") and view.get("role")), f"page/role fehlt: {vid}")
        else:
            need(bool(view.get("file")), f"file fehlt: {vid}")
        need(set(view.get("viewports", cfg["viewports"])) <= set(cfg["viewports"]), f"Unbekannter Viewport in {vid}")
        for ex in view.get("excluded", []):
            need(bool(ex.get("selector")) and bool(str(ex.get("reason", "")).strip()), f"Ausschluss ohne Selektor oder Begründung: {vid}")
        for step in view.get("steps", []):
            need(isinstance(step, dict) and len(set(step) - {"value"}) == 1 and set(step) - {"value"} <= {"click", "fill", "abort", "wait"}
                 and (("fill" in step) == ("value" in step)) and all(isinstance(v, str) and v for v in step.values()),
                 f"Schritt ungültig (genau eines von click, fill+value, abort, wait): {vid}")
        inventory = view.get("inventory")
        need(isinstance(inventory, list) and bool(inventory), f"Rolleninventar fehlt: {vid}")
        for entry in inventory:
            need(bool(entry.get("selector")) and entry.get("kind") in KINDS and bool(entry.get("evidence")),
                 f"Selektor, Rolle oder Nachweis fehlt: {vid}")
            need(entry.get("appearance") in KINDS[entry["kind"]], f"Darstellung widerspricht der Rolle: {vid} {entry['selector']}")
    return cfg


def select(cfg: dict, args: dict[str, str]) -> list[tuple[str, str, str]]:
    def pick(option: str, known) -> list[str] | None:
        if option not in args:
            return None
        values = [v.strip() for v in args[option].split(",")]
        if not all(values):
            raise Blocked(f"Leere Auswahl: --{option}")
        unknown = [v for v in values if v not in known]
        if unknown:
            raise Blocked(f"Unbekannte Auswahl: --{option}={','.join(unknown)} (bekannt: {', '.join(sorted(known))})")
        return values

    if "views" not in args:
        raise Blocked("--views ist Pflicht (Ansichtsnamen oder 'all'); es gibt keine stille Standardauswahl.")
    views = list(cfg["views"]) if args["views"] == "all" else pick("views", cfg["views"])
    viewports = pick("viewports", cfg["viewports"])
    themes = pick("themes", cfg["themes"])
    combos = [(v, vp, th) for v in views for vp in cfg["views"][v].get("viewports", list(cfg["viewports"]))
              if viewports is None or vp in viewports for th in cfg["themes"] if themes is None or th in themes]
    if not combos:
        raise Blocked("Keine Prüfkombination ausgewählt; PASS ist unzulässig.")
    return combos


# --- Messung im Browser -----------------------------------------------------------------------------

MEASURE_JS = r"""
({scope, inventory, excluded, touch, minText, interactive, minTarget, accentFallback}) => {
  const issues = [];
  const add = (type, extra = {}) => issues.push({level: 'error', type, ...extra});
  const roots = document.querySelectorAll(scope);
  if (roots.length !== 1) return {issues: [{level: 'error', type: 'SCOPE_COUNT', scope, count: roots.length}], targets: [], interactiveCount: 0, excludedCount: 0};
  const root = roots[0];
  const ctx = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
  const parse = css => { ctx.clearRect(0, 0, 1, 1); ctx.fillStyle = '#000'; ctx.fillStyle = css; ctx.fillRect(0, 0, 1, 1);
    const d = ctx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const visible = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden'
      && (el.checkVisibility ? el.checkVisibility({checkVisibilityCSS: true}) : true); };
  const name = el => (el.id ? '#' + el.id : el.getAttribute('data-testid') ? '[data-testid=' + el.getAttribute('data-testid') + ']'
    : el.tagName.toLowerCase() + (typeof el.className === 'string' && el.className.trim() ? '.' + el.className.trim().split(/\s+/)[0] : ''));
  const painted = c => parse(c)[3] > 0.01;
  const mix = (top, bottom) => { const a = top[3] + bottom[3] * (1 - top[3]);
    return [0, 1, 2].map(i => (top[i] * top[3] + bottom[i] * bottom[3] * (1 - top[3])) / (a || 1)).concat([a]); };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  // Effektiver Hintergrund; null, wenn ein Bild/Verlauf ihn bestimmt (Kontrast dann nicht ermittelbar).
  // Ausnahme: ein Select-Pfeil (url-Bild auf einem Formularfeld mit gesetzter, deckender
  // background-color) bestimmt den Texthintergrund nicht. Ohne gesetzte Farbe bleibt der Kontrast unbestimmt.
  const backdrop = el => { const layers = []; let undetermined = false;
    for (let n = el; n; n = n.parentElement) { const s = getComputedStyle(n);
      const image = s.backgroundImage;
      const c = parse(s.backgroundColor);
      const selectArrow = n === el && ['SELECT', 'INPUT', 'TEXTAREA'].includes(el.tagName)
        && /^url\(/i.test(image.trim()) && c[3] >= 0.999;
      if (image !== 'none' && !selectArrow) { undetermined = true; break; }
      if (c[3] > 0) layers.push(c); if (c[3] >= 0.999) break; }
    if (undetermined) return null;
    return layers.reverse().reduce((acc, c) => mix(c, acc), [255, 255, 255, 1]); };
  const parseShadows = v => v === 'none' ? [] : v.split(/,(?![^(]*\))/).map(x => x.trim());
  const underlineOnly = v => parseShadows(v).every(x => /\binset\b/.test(x)
    && (m => m && Number(m[1]) === 0 && Number(m[3]) === 0 && Number(m[2]) !== 0)(x.match(/(-?[\d.]+)px\s+(-?[\d.]+)px\s+([\d.]+)px/)));
  const side = (s, w) => parseFloat(s['border' + w + 'Width']) > 0 && s['border' + w + 'Style'] !== 'none' && painted(s['border' + w + 'Color']);

  const matched = new Map();
  for (const entry of inventory) {
    const els = [...root.querySelectorAll(entry.selector)].filter(visible);
    if (!els.length && !entry.optional) add('INVENTORY_NO_MATCH', {selector: entry.selector});
    for (const el of els) { if (matched.has(el)) add('AMBIGUOUS_TARGET_CLASSIFICATION', {selector: name(el)}); else matched.set(el, entry); }
  }
  const skipped = new Set();
  for (const ex of excluded) root.querySelectorAll(ex.selector).forEach(el => skipped.add(el));
  const all = [...root.querySelectorAll(interactive)].filter(visible).filter(el => !skipped.has(el));
  for (const el of all) if (!matched.has(el))
    add('UNCLASSIFIED_TARGET', {selector: name(el), text: (el.innerText || el.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim().slice(0, 40)});

  const page = document.documentElement;
  if (page.scrollWidth > page.clientWidth + 1) add('PAGE_OVERFLOW', {scrollWidth: page.scrollWidth, clientWidth: page.clientWidth});

  const targets = []; let n = 0;
  for (const [el, entry] of matched) {
    const id = String(++n); el.setAttribute('data-design-audit-id', id);
    const r = el.getBoundingClientRect(), s = getComputedStyle(el), nm = name(el);
    const isInteractive = entry.interactive !== false;
    const rec = {id, selector: nm, matchedBy: entry.selector, kind: entry.kind, appearance: entry.appearance, interactive: isInteractive,
      width: Math.round(r.width * 10) / 10, height: Math.round(r.height * 10) / 10, disabled: !!el.disabled};
    targets.push(rec);
    if (isInteractive && !entry.sizeExempt && (r.height + 0.25 < minTarget || r.width + 0.25 < minTarget))
      add('TARGET_SIZE', {selector: nm, minimum: minTarget, width: rec.width, height: rec.height});
    if (entry.sizeExempt) rec.sizeExempt = entry.sizeExempt;

    // Text: Grösse und Kontrast
    const owners = new Set();
    if (['INPUT', 'SELECT', 'TEXTAREA'].includes(el.tagName)) owners.add(el);
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) { const t = walker.currentNode; const p = t.parentElement;
      if (!t.textContent.trim() || !p || p.closest('[aria-hidden=true]') || !visible(p)) continue; owners.add(p); }
    let minFont = null, worst = null;
    for (const o of owners) { const os = getComputedStyle(o), size = parseFloat(os.fontSize);
      minFont = minFont === null ? size : Math.min(minFont, size);
      const bg = backdrop(o);
      if (!bg) { add('CONTRAST_UNDETERMINED', {selector: nm, detail: 'Hintergrundbild oder Verlauf'}); continue; }
      const fg = mix(parse(os.color), bg);
      const large = size >= 24 || (size >= 18.66 && parseInt(os.fontWeight, 10) >= 700);
      const req = large ? 3 : 4.5, cr = ratio(fg, bg);
      if (!worst || cr < worst.ratio) worst = {ratio: Math.round(cr * 100) / 100, required: req};
      if (cr + 0.005 < req) add('CONTRAST', {selector: nm, ratio: Math.round(cr * 100) / 100, required: req, text: (o.textContent || '').trim().slice(0, 30)}); }
    rec.minFontPx = minFont; rec.contrast = worst;
    if (minFont !== null && minFont + 0.01 < minText) add('TEXT_TOO_SMALL', {selector: nm, fontPx: minFont, minimum: minText});

    // Erscheinungsbild je Rolle
    const parentBg = el.parentElement ? backdrop(el.parentElement) : [255, 255, 255, 1];
    const flat = (allowUnderline, code) => {
      const sides = allowUnderline ? ['Top', 'Right', 'Left'] : ['Top', 'Right', 'Bottom', 'Left'];
      const shadowOk = allowUnderline ? underlineOnly(s.boxShadow) : s.boxShadow === 'none';
      if (painted(s.backgroundColor) || s.backgroundImage !== 'none' || !shadowOk || sides.some(w => side(s, w)))
        add(code, {selector: nm, background: s.backgroundColor, boxShadow: s.boxShadow});
    };
    if (entry.kind === 'operation') {
      const fill = painted(s.backgroundColor) && (!parentBg || ratio(mix(parse(s.backgroundColor), parentBg), parentBg) > 1.05);
      const border = ['Top', 'Right', 'Bottom', 'Left'].some(w => side(s, w));
      if (!fill && !border) add('ACTION_WITHOUT_VISIBLE_BUTTON', {selector: nm});
    } else if (entry.kind === 'navigation' && entry.appearance === 'tab') {
      flat(true, 'NAVIGATION_WITH_BUTTON_CHROME');
      const token = s.getPropertyValue('--brand-accent').trim() || accentFallback || '';
      const accent = token ? parse(token) : null;
      const cur = el.getAttribute('aria-current');
      const active = (cur !== null && cur !== 'false') || el.getAttribute('aria-selected') === 'true'
        || (typeof el.className === 'string' && /(^|\s)(active|is-active|selected)(\s|$)/.test(el.className));
      const lines = [];
      if (side(s, 'Bottom')) lines.push(parse(s.borderBottomColor));
      for (const sh of parseShadows(s.boxShadow)) if (/\binset\b/.test(sh)) { const m = sh.match(/rgba?\([^)]*\)|#[0-9a-f]{3,8}/i); if (m && painted(m[0])) lines.push(parse(m[0])); }
      for (const ps of ['::after', '::before']) { const q = getComputedStyle(el, ps);
        if (q.content !== 'none' && q.content !== 'normal' && parseFloat(q.height) > 0 && parseFloat(q.height) <= 6
            && parseFloat(q.width) >= r.width / 2 && painted(q.backgroundColor)) lines.push(parse(q.backgroundColor)); }
      rec.active = active;
      if (!accent) add('ACCENT_UNDETERMINED', {selector: nm, detail: '--brand-accent nicht auflösbar'});
      else if (active && !lines.some(c => [0, 1, 2].every(i => Math.abs(c[i] - accent[i]) <= 1)))
        add('ACTIVE_TAB_WITHOUT_ACCENT_UNDERLINE', {selector: nm, underlines: lines.length});
      else if (!active && lines.length) add('INACTIVE_TAB_WITH_UNDERLINE', {selector: nm, underlines: lines.length});
    } else if (entry.kind === 'navigation' && entry.appearance === 'record-link') {
      // Zeilentitel: Zeilenfläche ohne Kontrast (<= 1,05) und Trenner unten erlaubt; Minibutton (Rahmen/Radius) nicht.
      const bg = painted(s.backgroundColor);
      const fill = bg && (!parentBg || ratio(mix(parse(s.backgroundColor), parentBg), parentBg) > 1.05);
      const radius = ['TopLeft', 'TopRight', 'BottomLeft', 'BottomRight'].some(c => parseFloat(s['border' + c + 'Radius']) > 0);
      if (fill || s.backgroundImage !== 'none' || s.boxShadow !== 'none' || ['Top', 'Right', 'Left'].some(w => side(s, w))
          || (radius && (bg || side(s, 'Bottom'))))
        add('NAVIGATION_WITH_BUTTON_CHROME', {selector: nm, background: s.backgroundColor, boxShadow: s.boxShadow});
    } else if (entry.kind === 'navigation') flat(false, 'NAVIGATION_WITH_BUTTON_CHROME');
    else if (entry.kind === 'brand') flat(false, 'BRAND_WITH_BOX');
    else if (entry.kind === 'account') {
      const av = entry.avatarSelector ? [...el.querySelectorAll(entry.avatarSelector), ...(el.matches(entry.avatarSelector) ? [el] : [])].filter(visible) : [];
      if (entry.avatarSelector && av.length !== 1) add('AVATAR_COUNT', {selector: nm, count: av.length});
      if (!av.length || av[0] !== el) flat(false, 'ACCOUNT_WITH_EXTRA_BOX');
      if (av.length === 1) { const ar = av[0].getBoundingClientRect(), as = getComputedStyle(av[0]);
        const round = ['TopLeft', 'TopRight', 'BottomLeft', 'BottomRight'].every(c => { const v = as['border' + c + 'Radius'].trim();
          return v.endsWith('%') ? parseFloat(v) >= 50 : parseFloat(v) >= Math.min(ar.width, ar.height) / 2 - 0.25; });
        if (!round || Math.abs(ar.width - ar.height) > 1) add('AVATAR_APPEARANCE_MISMATCH', {selector: name(av[0])}); }
    }
  }
  return {issues, targets, interactiveCount: all.length, excludedCount: skipped.size};
}
"""

SNAPSHOT_JS = r"""el => { const s = getComputedStyle(el);
  return {outlineStyle: s.outlineStyle, outlineWidth: parseFloat(s.outlineWidth), outlineColor: s.outlineColor,
    boxShadow: s.boxShadow, borderColor: [s.borderTopColor, s.borderRightColor, s.borderBottomColor, s.borderLeftColor].join('|'),
    textDecoration: s.textDecorationLine, focusVisible: el.matches(':focus-visible')}; }"""


def run_steps(page, steps: list[dict]) -> None:
    """Bringt die Ansicht in den inventarisierten Zustand (Tabellenansicht, Nulltreffer, Ladefehler) mit echten Bedienschritten."""
    for step in steps:
        if "abort" in step:
            page.route(step["abort"], lambda route: route.abort())
        elif "click" in step:
            page.locator(step["click"]).first.click(timeout=10000)
        elif "fill" in step:
            page.locator(step["fill"]).first.fill(step["value"], timeout=10000)
        else:
            page.locator(step["wait"]).first.wait_for(state="visible", timeout=10000)


def focus_issues(page, target: dict) -> list[dict]:
    """Echter Fokuspfad: Tastaturereignis, dann focus(); verglichen wird der berechnete Stil vorher/nachher."""
    loc = page.locator(f'[data-design-audit-id="{target["id"]}"]')
    if loc.count() != 1:
        return [{"level": "error", "type": "FOCUS_TARGET_LOST", "selector": target["selector"]}]
    before = loc.evaluate(SNAPSHOT_JS)
    page.keyboard.press("Shift")  # setzt den Tastaturmodus, damit :focus-visible greift
    try:
        loc.focus(timeout=5000)
    except Exception as exc:  # nicht fokussierbar
        return [{"level": "error", "type": "FOCUS_NOT_REACHABLE", "selector": target["selector"], "detail": str(exc).splitlines()[0][:120]}]
    after = loc.evaluate(SNAPSHOT_JS)
    page.evaluate("() => document.activeElement && document.activeElement.blur()")
    transparent = re.compile(r"rgba\([^)]*,\s*0(?:\.0+)?\)$|^transparent$")
    ring = after["outlineStyle"] not in ("none", "hidden") and after["outlineWidth"] > 0 and not transparent.search(after["outlineColor"])
    changed = (after["boxShadow"] != before["boxShadow"] and after["boxShadow"] != "none") \
        or after["borderColor"] != before["borderColor"] or after["textDecoration"] != before["textDecoration"]
    if not after["focusVisible"]:
        return [{"level": "error", "type": "FOCUS_NOT_KEYBOARD_VISIBLE", "selector": target["selector"],
                 "detail": ":focus-visible trifft nach Tastaturereignis nicht zu"}]
    if not (ring or changed):
        return [{"level": "error", "type": "FOCUS_NOT_VISIBLE", "selector": target["selector"],
                 "outlineStyle": after["outlineStyle"], "outlineWidth": after["outlineWidth"], "boxShadow": after["boxShadow"]}]
    return []


# --- Lauf -------------------------------------------------------------------------------------------

def audit_combo(browser, cfg, view_id, vp_name, theme, base_url, states, support, out_dir: Path) -> dict:
    view, vp = cfg["views"][view_id], cfg["viewports"][vp_name]
    result = {"id": f"{view_id}@{vp_name}/{theme}", "view": view_id, "viewport": vp_name, "theme": theme,
              "status": "blocked", "issues": [], "targets": []}
    options = {"viewport": {"width": vp["width"], "height": vp["height"]}, "has_touch": vp["touch"], "is_mobile": vp["touch"],
               "color_scheme": theme, "locale": "de-CH", "timezone_id": "Europe/Zurich", "reduced_motion": "reduce"}
    if view["type"] == "app" and view["role"] != "anonymous":
        options["storage_state"] = states[view["role"]]
    context = browser.new_context(**options)
    try:
        if support:
            context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        page.v8_notes = []
        try:
            if view["type"] == "app":
                entry = {p.page_id: p for p in support.PAGES}[view["page"]]
                entry.show(page, base_url)
            else:
                page.goto((ROOT / view["file"]).as_uri())
            page.locator(view["readySelector"]).first.wait_for(state="visible", timeout=30000)
            run_steps(page, view.get("steps", []))
            page.evaluate("() => document.fonts.ready")
        except Exception as exc:
            result["issues"].append({"level": "error", "type": "NAVIGATION_FAILED", "detail": str(exc).splitlines()[0][:200]})
            return result
        measured = page.evaluate(MEASURE_JS, {"scope": view["scope"], "inventory": view["inventory"], "excluded": view.get("excluded", []), "touch": vp["touch"],
                                              "minText": MIN_TEXT, "interactive": INTERACTIVE,
                                              "accentFallback": cfg.get("accentFallback", {}).get(theme),
                                              "minTarget": TOUCH_TARGET if vp["touch"] else DESKTOP_TARGET})
        result["issues"] += measured["issues"]
        result["targets"] = measured["targets"]
        result["interactiveCount"] = measured["interactiveCount"]
        result["excluded"] = {"count": measured["excludedCount"], "entries": view.get("excluded", [])}
        for target in measured["targets"]:
            if target["interactive"] and not target["disabled"]:
                result["issues"] += focus_issues(page, target)
        if not measured["targets"]:
            result["issues"].append({"level": "error", "type": "NO_TARGETS_MEASURED"})
        result["status"] = "failed" if any(i["level"] == "error" for i in result["issues"]) else "passed"
        shot = out_dir / (re.sub(r"[^A-Za-z0-9_-]", "_", result["id"]) + ".png")
        try:  # Beleg, kein Prüfkriterium: ein sporadischer Screenshot-Fehler ändert das Ergebnis nicht
            page.screenshot(path=str(shot))
            result["screenshot"] = str(shot)
        except Exception as exc:
            result["screenshotError"] = str(exc).splitlines()[0][:160]
    except Exception as exc:
        result["issues"].append({"level": "error", "type": "AUDIT_ERROR", "detail": str(exc).splitlines()[0][:200]})
    finally:
        context.close()
    return result


def run(argv: list[str]) -> int:
    args = parse_args(argv)
    cfg = load_config(Path(args["config"]) if "config" in args else DEFAULT_CONFIG)
    combos = select(cfg, args)
    out_dir = Path(args.get("out") or cfg.get("outDir") or ROOT / "scripts" / "design" / "out" / "audit")
    out_dir.mkdir(parents=True, exist_ok=True)
    app_views = {v for v, _, _ in combos if cfg["views"][v]["type"] == "app"}

    support = None
    if app_views:
        # The script directory is sys.path[0], so the app package is not importable otherwise.
        sys.path.insert(0, str(ROOT))
        sys.path.insert(0, str(BROWSER_SUPPORT))
        try:
            import v8_browser_support as support  # noqa: PLC0415
        except Exception as exc:
            raise Blocked(f"Browser-Test-Server nicht ladbar: {exc}") from exc
        original_env = support.server_env

        def server_env(tmp):  # dieselbe Testumgebung, die die Wurzel-conftest.py für die Browser-Tests setzt
            return {**original_env(tmp), **TEST_SERVER_ENV}

        support.server_env = server_env
        pages = {p.page_id: p for p in support.PAGES}
        for v in app_views:
            view = cfg["views"][v]
            if view["page"] not in pages:
                raise Blocked(f"Unbekannte Ansicht {view['page']} in {v}.")
            entry = pages[view["page"]]
            if not entry.mounted or view["role"] not in entry.roles:
                raise Blocked(f"{view['page']} ist nicht eingehängt oder für Rolle {view['role']} nicht vorgesehen.")
            if view["role"] != "anonymous" and view["role"] not in support.ROLES:
                raise Blocked(f"Unbekannte Rolle {view['role']} in {v}.")

    try:
        from playwright.sync_api import sync_playwright  # noqa: PLC0415
    except Exception as exc:
        raise Blocked(f"Playwright nicht importierbar: {exc}") from exc

    results: list[dict] = []
    with ExitStack() as stack:
        try:
            p = stack.enter_context(sync_playwright())
            browser = p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None)
            stack.callback(browser.close)
        except Exception as exc:
            raise Blocked(f"Browser nicht gestartet: {str(exc).splitlines()[0][:200]}") from exc
        base_url, states = None, {}
        if app_views:
            try:
                tmp = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="design-audit-")))
                base_url = stack.enter_context(support.serve_app(tmp, support.SERVER))
                for role in {cfg["views"][v]["role"] for v in app_views} - {"anonymous"}:
                    states[role] = support.login(browser, base_url, support.ROLES[role])
            except BaseException as exc:  # pytest.skip.Exception ist keine Exception-Unterklasse
                if isinstance(exc, (KeyboardInterrupt, SystemExit)):
                    raise
                lines = [x for x in str(exc).splitlines() if x.strip()]
                detail = (lines[0][:120] + " ... " + lines[-1][:240]) if len(lines) > 1 else (lines[0][:300] if lines else type(exc).__name__)
                raise Blocked(f"Test-Server nicht gestartet: {detail}") from exc
        for view_id, vp_name, theme in combos:
            results.append(audit_combo(browser, cfg, view_id, vp_name, theme, base_url, states, support, out_dir))

    counts = {s: sum(r["status"] == s for r in results) for s in ("passed", "failed", "blocked")}
    status = "failed" if counts["failed"] else "blocked" if counts["blocked"] or len(results) != len(combos) else "passed"
    report = {"status": status,
              "scope": "deterministische Teilprüfung (Geometrie, Kontrast, Fokus, Textgrösse, Rollen-Erscheinungsbild); keine Gesamt-Designfreigabe",
              "inventoryEvidence": cfg["inventoryEvidence"], "expectedCombinations": len(combos),
              "executedCombinations": len(results), "counts": counts, "results": results}
    (out_dir / "audit-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    for r in results:
        print(f"{r['status'].upper():7} {r['id']} targets={len(r['targets'])} issues={sum(i['level'] == 'error' for i in r['issues'])}")
        for i in r["issues"]:
            extra = " ".join(f"{k}={v}" for k, v in i.items() if k not in ("level", "type", "selector"))
            print(f"          {i['type']} {i.get('selector', '')} {extra}".rstrip())
    print(json.dumps({"status": status, "expected": len(combos), "executed": len(results), **counts,
                      "report": str(out_dir / "audit-report.json")}, ensure_ascii=False))
    return {"passed": 0, "failed": 1, "blocked": 2}[status]


def main() -> int:
    try:
        return run(sys.argv[1:])
    except Blocked as exc:
        print(json.dumps({"status": "blocked", "passed": False, "detail": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    except Exception as exc:  # unerwartet ist nie ein PASS
        print(json.dumps({"status": "blocked", "passed": False, "detail": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
