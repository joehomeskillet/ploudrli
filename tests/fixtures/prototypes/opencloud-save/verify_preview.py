#!/usr/bin/env python3
"""Run with python verify_preview.py path/to/index.html --output evidence.

Requires Python Playwright and a local Chromium browser. Use --chromium to
select an installed executable. All UI actions use the local HTML fixture.
"""
import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import expect, sync_playwright

from save_cases import CASES


MONITOR = """
(() => {
    const log = [];
    Object.defineProperty(window, '__qaEvents', {value: log});
    for (const key of ['localStorage', 'sessionStorage', 'indexedDB', 'caches']) {
        const prop = Object.getOwnPropertyDescriptor(window, key);
        if (prop && prop.get && prop.configurable) {
            Object.defineProperty(window, key, {...prop, get() {
                log.push(key);
                return prop.get.call(this);
            }});
        }
    }
    let cookieOwner = Document.prototype;
    const cookie = Object.getOwnPropertyDescriptor(cookieOwner, 'cookie');
    if (cookie && cookie.configurable) {
        Object.defineProperty(cookieOwner, 'cookie', {...cookie,
            get() { log.push('cookie.read'); return cookie.get.call(this); },
            set(x) { log.push('cookie.write'); return cookie.set.call(this,x); }
        });
    }
    if (navigator.storage && navigator.storage.getDirectory) {
        const proto = Object.getPrototypeOf(navigator.storage);
        const original = proto.getDirectory;
        proto.getDirectory = function(...args) {
            log.push('filesystem.getDirectory');
            return original.apply(this, args);
        };
    }
})();
"""


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Dependencies(HTMLParser):
    """Resolve portable relative references in both the worktree and the ZIP."""
    def __init__(self, index):
        super().__init__()
        self.index = index
        self.paths = {index}
        self.feed(index.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "link" and values.get("rel") == "stylesheet":
            value = values["href"]
        elif tag in ("img", "script") and "src" in values:
            value = values["src"]
            if tag == "img" and value.startswith("data:image/"):
                return
        else:
            return
        parts = urlsplit(value)
        assert not parts.scheme and not parts.netloc and not parts.path.startswith("/"), value
        self.paths.add((self.index.parent / unquote(parts.path)).resolve(strict=True))


class UI:
    def __init__(self, page, root, output, name, events):
        self.page, self.root, self.output, self.name = page, root, output, name
        self.events = events

    def testid(self, value):
        return self.page.get_by_test_id(value)

    def button(self, label):
        return self.testid("save-dialog").get_by_role("button", name=label, exact=True)

    def select(self, profile="leitung_schreibdienst", scenario="normal"):
        self.events.extend(self.page.evaluate("window.__qaEvents || []"))
        self.page.goto(self.root.as_uri())
        self.page.get_by_label("Testprofil", exact=True).select_option(profile)
        self.page.get_by_label("Testsituation", exact=True).select_option(scenario)

    def open(self):
        self.testid("opencloud-save").click()
        expect(self.testid("save-dialog")).to_be_visible()

    def start(self, profile="leitung_schreibdienst", scenario="normal"):
        self.select(profile, scenario)
        self.open()

    def location(self, label):
        self.testid("locations").get_by_role("button", name=label, exact=True).click()

    def path(self, *segments):
        expect(self.testid("destination-path")).to_have_text(" / ".join(segments))

    def allowed(self, label):
        expect(self.testid("submit-save")).to_be_enabled()
        self.path(label)

    def screenshot(self, suffix):
        path = self.output / f"{self.name}-{suffix}.png"
        self.page.screenshot(path=path, animations="disabled")

    def cancel(self):
        self.testid("cancel-save").click()
        expect(self.testid("save-dialog")).not_to_be_visible()
        expect(self.testid("opencloud-save")).to_be_focused()


def connection(ui):
    ui.page.goto(ui.root.as_uri())
    btn = lambda name: ui.page.get_by_role("button", name=name, exact=True)
    status = ui.page.locator("#personal-status")
    expect(status).to_have_text("Nicht verbunden")
    launch = btn("Mit Testkonto verbinden")
    launch.click()
    ui.page.keyboard.press("Escape")
    expect(launch).to_be_focused()
    launch.click()
    btn("Abbrechen").click()
    expect(status).to_have_text("Nicht verbunden")
    launch.click()
    btn("Testanmeldung bestätigen").click()
    expect(status).to_have_text("Verbunden")
    btn("Administrationsansicht").click()
    btn("Status prüfen").click()
    expect(ui.page.locator("#admin-message")).to_contain_text("Simulierter Status")
    ui.page.get_by_role("checkbox").uncheck()
    btn("Einstellung übernehmen").click()
    btn("Persönliche Ansicht").click()
    expect(status).to_have_text("Dienst deaktiviert")
    btn("Verbindung trennen").click()
    btn("Administrationsansicht").click()
    ui.page.get_by_role("checkbox").check()
    btn("Einstellung übernehmen").click()
    btn("Persönliche Ansicht").click()
    expect(status).to_have_text("Nicht verbunden")
    assert ui.page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def run(index, output, executable, kind):
    output.mkdir(parents=True, exist_ok=True)
    allowed_paths = Dependencies(index).paths
    report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "input_sha256": {f.name: file_hash(f) for f in sorted(allowed_paths)},
        "method": "local file, synthetic profiles, deterministic Playwright DOM interactions",
        "viewports": {}, "results": [], "pass": False,
    }
    with sync_playwright() as driver:
        browser = driver.chromium.launch(headless=True, executable_path=executable)
        report["chromium"] = browser.version
        for name, size in (("desktop", (1440, 900)), ("mobil", (390, 844))):
            context = browser.new_context(viewport=dict(zip(("width", "height"), size)),
                                          has_touch=name == "mobil",
                                          is_mobile=name == "mobil", locale="de-CH")
            context.add_init_script(MONITOR)
            events, files = [], Counter()
            allowed = {f.name for f in allowed_paths}
            def route_request(route):
                url = urlsplit(route.request.url)
                if url.scheme == "file":
                    origin = Path(unquote(url.path)).resolve()
                    if origin in allowed_paths:
                        files[origin.name] += 1
                        route.continue_()
                        return
                events.append("request:" + url.scheme)
                route.abort()
            context.route("**/*", route_request)
            context.route_web_socket("**/*", lambda ws: (events.append("websocket"), ws.close()))
            page = context.new_page()
            page.on("pageerror", lambda err: events.append("javascript_error:" + str(err)))
            page.on("websocket", lambda _: events.append("websocket"))
            page.on("download", lambda _: events.append("download"))
            page.on("popup", lambda _: events.append("popup"))
            page.set_default_timeout(2500)
            expect.set_options(timeout=2500)
            ui = UI(page, index, output, name, events)
            report["viewports"][name] = {"viewport": list(size)}
            for case in (CASES if kind == "save" else [connection]):
                entry = {"viewport": name, "case": case.__name__, "pass": False}
                try:
                    details = case(ui)
                    if details is not None:
                        entry["observed"] = details
                    entry["pass"] = True
                except Exception as err:
                    entry["error"] = str(err)[:1300]
                report["results"].append(entry)
            events.extend(page.evaluate("window.__qaEvents || []"))
            cookies = context.cookies()
            offline = {
                "viewport": name, "case": "no_network_download_storage_or_javascript_errors",
                "observed": {"events": events, "cookie_count": len(cookies),
                             "allowed_files": dict(files)},
                "pass": not events and not cookies and set(files) == allowed,
            }
            report["results"].append(offline)
            context.close()
        browser.close()
    report["pass"] = all(r["pass"] for r in report["results"])
    report["screenshots"] = {n: file_hash(output / n) for n in (
        "desktop-zielordner.png", "desktop-vaults.png", "mobil-zielordner.png")
        if kind == "save" and (output / n).is_file()}
    (output / "browser-checks.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for entry in report["results"]:
        print(f"{'PASS' if entry['pass'] else 'FAIL'} {entry['viewport']} {entry['case']}"
              + (" " + entry["error"].splitlines()[0] if "error" in entry else ""))
    return report["pass"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("--output", type=Path, default=Path("evidence"))
    parser.add_argument("--chromium", help="Existing Chromium executable; defaults to Playwright Chromium")
    parser.add_argument("--kind", choices=("save", "connection"), default="save")
    args = parser.parse_args()
    raise SystemExit(0 if run(args.html.resolve(strict=True), args.output, args.chromium, args.kind) else 1)
