"""Repeatable visual smoke check after a staging deploy.

Logs in as a synthetic account, opens the clinic views at desktop and phone
sizes, and writes one JSON summary. Credentials are read from a local file
and are never printed or written into the report or screenshots.

Usage:
    venv/bin/python scripts/staging_smoke.py --out .wp/smoke
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

DEFAULT_CREDENTIALS = Path("/root/.config/speakr-staging/qa-visual.txt")
DEFAULT_BASE_URL = "https://speakr.joelduss.xyz"
LOCAL_ASSET_ORIGIN = "http://127.0.0.1:8899"
ASSET_PATH = "/static/js/clinic/compose-recording.js"
LOGIN_BUTTON = "Anmelden"
CLINIC_LOGIN_BUTTON = "Mit Klinikkonto anmelden"

DESKTOP = (1440, 900)
PHONE = (390, 844)
DESKTOP_ROUTES = ("#/aufnahmen", "#/arbeitsliste", "#/neu")
PHONE_ROUTES = ("#/neu", "#/aufnahmen")

VIEWS = {
    "#/aufnahmen": "clinic-recordings-view",
    "#/arbeitsliste": "clinic-worklist-view",
    "#/neu": "clinic-recording-view",
}
PHONE_DESKTOP_HINT = {
    "#/aufnahmen": "clinic-desktop-only-header",
}
DESKTOP_HINT_TEXT = "Diese Seite ist nur am Computer verfügbar."
PRIMARY = {
    "#/aufnahmen": "Aufnahme starten",
    "#/arbeitsliste": "Aufnahme starten",
    "#/neu": "Aufnahme starten",
}
# In-view hints that appear after the app overlay is gone. A screenshot taken
# while any of them, or a busy region, is showing is not a settled view.
# Every clinic loading line under static/js/clinic (… geladen … / … wird geprüft …)
# plus the shared «Wird geladen …». «Wird gespeichert …» is an action, not a load.
LOADING_HINTS = (
    "Angaben zum Einreichen werden geladen …",
    "Audio wird geladen …",
    "Aufnahme wird geladen …",
    "Aufnahmen werden geladen …",
    "Aussprachehinweise werden geladen …",
    "Berechtigung wird geprüft …",
    "Berechtigungen werden geprüft …",
    "Das vorgesehene Ziel wird geladen …",
    "Das Ziel wird geprüft …",
    "Der aktuelle Stand wird geladen …",
    "Diktate werden geladen …",
    "Diktatvorlagen werden geladen …",
    "Diktat wird geladen …",
    "Dokument wird geladen …",
    "Einwilligung wird geladen …",
    "Entwürfe werden geladen …",
    "Entwurfsdaten werden geladen …",
    "Erfassung wird geprüft …",
    "Freigabe wird geprüft …",
    "Gespeicherte Regeln werden geladen …",
    "Gespeicherter Text wird geladen …",
    "Konten werden geladen …",
    "Lokale Stimme wird geprüft …",
    "Marken werden geladen …",
    "Mikrofon wird geprüft …",
    "Modellwahl wird geladen …",
    "Möglichkeiten werden geladen …",
    "Offene Aufnahmen werden geladen …",
    "Ordner werden geladen …",
    "Pflichtkategorien werden geladen …",
    "Sprachbefehle werden geladen …",
    "Sprachprofile werden geladen …",
    "Stand wird geladen …",
    "Statistik wird geladen …",
    "Statistikfreigaben werden geladen …",
    "Tastenkürzel werden geladen …",
    "Teams werden geladen …",
    "Text wird geladen …",
    "Verbindung wird geprüft …",
    "Verlauf wird geladen …",
    "Vorgabe wird geladen …",
    "Vorlagen werden geladen …",
    "Vorlagendetails werden geladen …",
    "Vorschau wird geladen …",
    "Vorschläge werden geladen …",
    "Wellenform wird geladen …",
    "Wird geladen …",
    "Wortschatz wird geladen …",
    "Zentrale Vorgaben werden geladen …",
    "Zuordnung wird geladen …",
)
_LOADING_GONE = """(hints) => {
    const wanted = new Set(hints);
    const shown = (el) => {
        const style = getComputedStyle(el);
        if (style.display === 'none' || style.visibility === 'hidden' || Number(style.opacity) === 0) return false;
        const box = el.getBoundingClientRect();
        return box.width > 0 && box.height > 0;
    };
    for (const el of document.querySelectorAll('[aria-busy="true"]')) {
        if (shown(el)) return false;
    }
    for (const el of document.querySelectorAll('h1, h2, h3, p, [role="status"]')) {
        const text = (el.innerText || '').trim();
        if (wanted.has(text) && shown(el)) return false;
    }
    return true;
}"""

# Browser defaults we treat as "stylesheets did not apply".
_DEFAULT_FONTS = {"times new roman", "times", ""}
_DEFAULT_COLORS = {"rgb(0, 0, 0)", "rgba(0, 0, 0, 1)", ""}


class SmokeError(Exception):
    """A failure that must not be reported as ok."""


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Sichtprüfung nach einem Staging-Deploy.")
    parser.add_argument(
        "credentials",
        nargs="?",
        default=str(DEFAULT_CREDENTIALS),
        help="Pfad zur Zugangsdatei (Standard: %(default)s)",
    )
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="Basisadresse (Standard: %(default)s)")
    parser.add_argument("--out", required=True, help="Ausgabeordner für Bildschirmfotos und Zusammenfassung")
    parser.add_argument(
        "--compare-asset",
        action="store_true",
        help="Grösse von compose-recording.js öffentlich und auf 127.0.0.1:8899 vergleichen",
    )
    parser.add_argument("--timeout", type=float, default=20.0, help="Wartezeit je Seite in Sekunden")
    return parser.parse_args(argv)


def read_credentials(path: Path) -> dict[str, str]:
    """Read username/email/password. Raises SmokeError without echoing values."""
    if not path.is_file():
        raise SmokeError(f"Zugangsdatei fehlt: {path}")
    values: dict[str, str] = {}
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SmokeError(f"Zugangsdatei nicht lesbar: {type(exc).__name__}") from None
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, value = line.split("=", 1)
        elif ":" in line:
            key, value = line.split(":", 1)
        else:
            continue
        values[key.strip().lower()] = value.strip()
    username = values.get("username") or values.get("email") or ""
    password = values.get("password") or ""
    if not username or not password:
        raise SmokeError("Zugangsdatei enthält keinen Benutzernamen oder kein Passwort")
    return {"username": username, "email": values.get("email") or username, "password": password}


def _origin(base_url: str) -> str:
    parsed = urlsplit(base_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise SmokeError("Basisadresse ist keine http(s)-Adresse")
    return f"{parsed.scheme}://{parsed.netloc}"


def summarize(checks: list[dict], *, credentials_ok: bool, login_ok: bool, browser_ok: bool) -> dict:
    """Overall status is ok only when every gate and every page check passed."""
    pages_ok = bool(checks) and all(item.get("status") == "ok" for item in checks)
    ok = credentials_ok and login_ok and browser_ok and pages_ok
    return {
        "status": "ok" if ok else "failed",
        "credentials": "ok" if credentials_ok else "failed",
        "login": "ok" if login_ok else "failed",
        "browser": "ok" if browser_ok else "failed",
        "checks": checks,
    }


def _stylesheet_applied(page) -> bool:
    sample = page.evaluate(
        """() => {
            const body = document.body;
            if (!body) return { font: '', color: '', sheets: 0 };
            const style = getComputedStyle(body);
            const sheets = [...document.styleSheets].filter(sheet => {
                try { return sheet.cssRules && sheet.cssRules.length > 0; }
                catch (error) { return true; }
            }).length;
            return { font: (style.fontFamily || '').toLowerCase(), color: style.color || '', sheets };
        }"""
    )
    font = (sample.get("font") or "").split(",")[0].strip().strip("\"'")
    color = (sample.get("color") or "").strip().lower()
    return sample.get("sheets", 0) > 0 and font not in _DEFAULT_FONTS and color not in _DEFAULT_COLORS


def _horizontal_overflow(page) -> bool:
    return bool(page.evaluate(
        """() => {
            const root = document.documentElement;
            return root.scrollWidth > root.clientWidth + 1;
        }"""
    ))


def _big_enough(locator, *, phone: bool) -> bool:
    if locator.count() == 0 or not locator.first.is_visible():
        return False
    box = locator.first.bounding_box()
    minimum = 48 if phone else 44
    return bool(box and box["width"] >= minimum and box["height"] >= minimum)


def _primary_visible(page, route: str, *, phone: bool) -> bool:
    if phone and route in PHONE_DESKTOP_HINT:
        link = page.get_by_role("link", name="Zur Aufnahme", exact=True)
        return _big_enough(link, phone=True)
    label = PRIMARY[route]
    button = page.get_by_role("button", name=label, exact=True)
    link = page.get_by_role("link", name=label, exact=True)
    if _big_enough(button, phone=phone) or _big_enough(link, phone=phone):
        return True
    # Schreibdienst sieht auf der Arbeitsliste keine Aufnahme. «Aufnahmen» in der Navigation ist dann der Knopf.
    if route == "#/arbeitsliste":
        recordings = page.get_by_role("button", name="Aufnahmen", exact=True)
        return _big_enough(recordings, phone=phone)
    return False


def _view_ready(page, route: str, *, phone: bool) -> bool:
    if phone and route in PHONE_DESKTOP_HINT:
        heading = page.get_by_role("heading", name=DESKTOP_HINT_TEXT, exact=True)
        header = page.locator(f"[data-testid={PHONE_DESKTOP_HINT[route]}]")
        return heading.count() > 0 and heading.first.is_visible() and header.count() > 0 and header.first.is_visible()
    view = page.locator(f"[data-testid={VIEWS[route]}]")
    return view.count() > 0 and view.first.is_visible()


def _collect_errors(responses: list, console: list) -> tuple[list[str], list[str]]:
    http = []
    for response in responses:
        status = getattr(response, "status", 0) or 0
        if status >= 400:
            url = urlsplit(getattr(response, "url", "") or "")
            http.append(f"{status} {url.path or '/'}")
    messages = []
    for item in console:
        text = getattr(item, "text", "") or ""
        if text:
            messages.append(text[:240])
    return http, messages


def _loading_settled(page, timeout_ms: float) -> bool:
    """True once every clinic loading hint and every visible busy region is gone.

    False when either outlasts the limit. A timeout is a finding, never «ok».

    ``arg`` is keyword-only on Playwright's Page.wait_for_function. A positional
    list raises TypeError before any wait, which must not look like a stuck hint.
    """
    try:
        page.wait_for_function(_LOADING_GONE, arg=list(LOADING_HINTS), timeout=timeout_ms)
    except Exception as exc:
        if type(exc).__name__ != "TimeoutError":
            raise
        return False
    return True


def inspect_page(page, route: str, *, phone: bool, shot: Path, responses: list, console: list, timeout_ms: float) -> dict:
    http_errors, console_errors = _collect_errors(responses, console)
    styled = _stylesheet_applied(page)
    overflow = _horizontal_overflow(page)
    primary = _primary_visible(page, route, phone=phone)
    ready = _view_ready(page, route, phone=phone)
    loading_stuck = not _loading_settled(page, timeout_ms)
    page.screenshot(path=str(shot), animations="disabled", full_page=False)
    problems = []
    if loading_stuck:
        problems.append("Ladehinweis bleibt sichtbar")
    if not ready:
        problems.append("Ansicht nicht sichtbar")
    if http_errors:
        problems.append("HTTP-Fehler")
    if console_errors:
        problems.append("Konsolenfehler")
    if not styled:
        problems.append("Stylesheets nicht angewendet")
    if not primary:
        problems.append("Hauptaktion nicht sichtbar")
    if overflow:
        problems.append("horizontale Überlänge")
    return {
        "route": route,
        "viewport": "phone" if phone else "desktop",
        "status": "ok" if not problems else "failed",
        "problems": problems,
        "http_errors": http_errors,
        "console_errors": console_errors,
        "stylesheets": "ok" if styled else "failed",
        "primary_action": "ok" if primary else "failed",
        "horizontal_overflow": overflow,
        "screenshot": shot.name,
    }


def _login(page, base_url: str, credentials: dict) -> None:
    login_url = base_url.rstrip("/") + "/login"
    response = page.goto(login_url, wait_until="domcontentloaded")
    if response is not None and response.status >= 400:
        raise SmokeError(f"Anmeldeseite antwortet mit Status {response.status}")
    # «Mit Klinikkonto anmelden» darf vorhanden sein, wird aber nie gedrückt.
    page.get_by_role("button", name=CLINIC_LOGIN_BUTTON, exact=True)
    button = page.get_by_role("button", name=LOGIN_BUTTON, exact=True)
    try:
        found = button.count()
    except Exception as exc:
        raise SmokeError(f"Knopf «Anmelden» nicht prüfbar: {type(exc).__name__}") from None
    if found != 1:
        raise SmokeError("Knopf «Anmelden» nicht eindeutig")
    page.get_by_label("Benutzername oder E-Mail", exact=True).fill(credentials["username"])
    page.locator("#password").fill(credentials["password"])
    button.click()
    page.wait_for_function(
        """() => !location.pathname.endsWith('/login')""",
        timeout=20000,
    )
    if "/login" in (urlsplit(page.url).path or ""):
        raise SmokeError("Anmeldung fehlgeschlagen")


def _watch(page) -> tuple[list, list]:
    responses: list = []
    console: list = []

    def on_response(response) -> None:
        if getattr(response, "status", 0) >= 400:
            responses.append(response)

    def on_console(message) -> None:
        if getattr(message, "type", "") in {"error", "assert"}:
            console.append(message)

    def on_pageerror(error) -> None:
        console.append(type("Msg", (), {"text": str(error)})())

    page.on("response", on_response)
    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    return responses, console


def _open(page, base_url: str, route: str, width: int, height: int, timeout_ms: float) -> None:
    page.set_viewport_size({"width": width, "height": height})
    target = base_url.rstrip("/") + "/" + route
    page.goto(target, wait_until="domcontentloaded", timeout=timeout_ms)
    page.locator('.app-loading-overlay:visible, html.app-loading, body.app-loading').first.wait_for(
        state="hidden", timeout=timeout_ms,
    )
    expected = urlsplit(target)
    actual = urlsplit(page.url)
    if actual.path.rstrip("/") == "/login" or actual.fragment != expected.fragment:
        raise SmokeError(f"Seite {route} nicht erreicht")


def compare_asset(base_url: str, opener) -> dict:
    public = opener(_origin(base_url) + ASSET_PATH)
    local = opener(LOCAL_ASSET_ORIGIN + ASSET_PATH)
    same = public == local and public > 0
    return {
        "name": "compare-asset",
        "status": "ok" if same else "failed",
        "public_bytes": public,
        "local_bytes": local,
        "problems": [] if same else ["Dateigrösse stimmt nicht überein"],
    }


def _byte_size(url: str) -> int:
    import urllib.request

    request = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310 — operator-supplied staging URL
        length = response.headers.get("Content-Length")
        if length and length.isdigit():
            return int(length)
        return len(response.read())


def run(args: argparse.Namespace, *, browser_factory=None, asset_opener=None) -> dict:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    credentials_ok = False
    login_ok = False
    browser_ok = False
    checks: list[dict] = []
    try:
        credentials = read_credentials(Path(args.credentials))
        credentials_ok = True
    except SmokeError as exc:
        summary = summarize(checks, credentials_ok=False, login_ok=False, browser_ok=False)
        summary["error"] = str(exc)
        return summary
    try:
        base = _origin(args.base_url)
    except SmokeError as exc:
        summary = summarize(checks, credentials_ok=True, login_ok=False, browser_ok=False)
        summary["error"] = str(exc)
        return summary

    factory = browser_factory or _launch
    try:
        browser = factory()
    except Exception as exc:  # browser missing or refused to start
        summary = summarize(checks, credentials_ok=True, login_ok=False, browser_ok=False)
        summary["error"] = f"Browser nicht gestartet: {type(exc).__name__}"
        return summary

    timeout_ms = int(args.timeout * 1000)
    try:
        browser_ok = True
        context = browser.new_context(viewport={"width": DESKTOP[0], "height": DESKTOP[1]})
        page = context.new_page()
        try:
            _login(page, base, credentials)
            login_ok = True
        except Exception as exc:
            summary = summarize(checks, credentials_ok=True, login_ok=False, browser_ok=True)
            summary["error"] = str(exc) if isinstance(exc, SmokeError) else f"Anmeldung fehlgeschlagen: {type(exc).__name__}"
            return summary

        plan = [(route, DESKTOP, False) for route in DESKTOP_ROUTES]
        plan += [(route, PHONE, True) for route in PHONE_ROUTES]
        for route, (width, height), phone in plan:
            responses, console = _watch(page)
            label = f"{'phone' if phone else 'desktop'}-{route[2:]}"
            shot = out / f"{label}.png"
            try:
                _open(page, base, route, width, height, timeout_ms)
                checks.append(inspect_page(
                    page, route, phone=phone, shot=shot, responses=responses, console=console, timeout_ms=timeout_ms,
                ))
            except Exception as exc:
                checks.append({
                    "route": route,
                    "viewport": "phone" if phone else "desktop",
                    "status": "failed",
                    "problems": [str(exc) if isinstance(exc, SmokeError) else type(exc).__name__],
                    "http_errors": [],
                    "console_errors": [],
                    "stylesheets": "failed",
                    "primary_action": "failed",
                    "horizontal_overflow": False,
                    "screenshot": shot.name,
                })
        if args.compare_asset:
            opener = asset_opener or _byte_size
            try:
                checks.append(compare_asset(base, opener))
            except Exception as exc:
                checks.append({
                    "name": "compare-asset",
                    "status": "failed",
                    "problems": [type(exc).__name__],
                })
    finally:
        browser.close()

    return summarize(checks, credentials_ok=credentials_ok, login_ok=login_ok, browser_ok=browser_ok)


def _launch():
    from playwright.sync_api import sync_playwright

    playwright = sync_playwright().start()
    try:
        browser = playwright.chromium.launch(args=["--no-sandbox"])
    except Exception:
        playwright.stop()
        raise
    browser._smoke_playwright = playwright  # type: ignore[attr-defined]

    original_close = browser.close

    def close() -> None:
        try:
            original_close()
        finally:
            playwright.stop()

    browser.close = close  # type: ignore[method-assign]
    return browser


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    summary = run(args)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    report_path = out / "summary.json"
    report_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("status", "credentials", "login", "browser")}, ensure_ascii=False))
    return 0 if summary["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
