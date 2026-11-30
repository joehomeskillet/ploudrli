"""ACC-04: the simplified account page in the browser (owner Q-ACCOUNT-SIMPLE).

The author saves the Standard-Sekretariat with the one save button and sees a
confirmation; the settings switch light/dark and the font size at once, and the
font size stays after a reload. Synthetic seed of the V8 harness only.
ACC04_ARTIFACTS=<dir> also writes screenshots and the rendered DOM.
"""

import os
import re
from pathlib import Path

from playwright.sync_api import expect

import v8_browser_support as support

SHOTS = os.environ.get("ACC04_ARTIFACTS")
SIZES = {**support.VIEWPORTS, "390x844": support.MOBILE_VIEWPORTS["390x844"]}


def _open(page, base, tab=None):
    page.goto(base + "/account")
    support._wait_loading_overlay_gone(page)
    if tab:
        page.locator(f"#tab-{tab}").click()
        expect(page.locator(f"#content-{tab}")).to_be_visible()


def test_author_saves_the_standard_secretariat(browser, app_base, role_states):
    context = browser.new_context(storage_state=role_states["author"], viewport={"width": 1440, "height": 900},
                                  **support.theme_context_options("light"))
    try:
        page = context.new_page()
        _open(page, app_base)
        account = page.locator("#content-account")
        expect(account.get_by_role("heading", name="Mein Konto")).to_be_visible()
        for title in ("Name und Benutzername", "Passwort", "Standard-Sekretariat"):
            expect(account.get_by_role("heading", name=title, exact=True)).to_be_visible()
        select = account.get_by_label("Ihre Berichte gehen an")
        expect(select).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
        select.select_option(label="Schreibdienst V860")
        with page.expect_response(lambda r: "/preferences/recipient-default" in r.url
                                  and r.request.method == "PUT") as put:
            page.get_by_role("button", name="Speichern", exact=True).click()
        assert put.value.ok, put.value.status
        expect(page.locator("#account-save-status")).to_have_text(
            "Gespeichert. Ihre Berichte gehen an Schreibdienst V860.")
        _open(page, app_base)
        expect(page.get_by_label("Ihre Berichte gehen an")).to_have_value(
            page.locator("#account-secretariat-select option", has_text="Schreibdienst V860").get_attribute("value"),
            timeout=support.SHOW_TIMEOUT_MS)
    finally:
        context.close()


def test_settings_switch_dark_and_font_size(browser, app_base, role_states):
    context = browser.new_context(storage_state=role_states["author"], viewport={"width": 1440, "height": 900},
                                  **support.theme_context_options("light"))
    try:
        context.add_init_script(support.theme_init_script("light"))
        page = context.new_page()
        _open(page, app_base, "preferences")
        settings = page.locator("#content-preferences")
        expect(settings.get_by_role("heading", name="Einstellungen")).to_be_visible()
        assert settings.locator("input").count() == 5
        settings.get_by_text("Dunkel", exact=True).click()
        expect(page.locator("html")).to_have_class(re.compile(r"\bdark\b"))
        expect(page.locator("#settings-status")).to_have_text("Gespeichert: Dunkel.")
        assert page.evaluate("localStorage.getItem('darkMode')") == "true"
        settings.get_by_text("Gross", exact=True).click()
        expect(page.locator("#settings-status")).to_have_text("Gespeichert: Schriftgrösse Gross.")
        assert page.evaluate("getComputedStyle(document.documentElement).fontSize") == "18px"
        page.goto(app_base + "/")
        assert page.evaluate("getComputedStyle(document.documentElement).fontSize") == "18px"
    finally:
        context.close()


def test_account_screenshots(browser, app_base, role_states):
    if not SHOTS:
        return
    out = Path(SHOTS)
    out.mkdir(parents=True, exist_ok=True)
    for label, role in (("rows", "author"), ("empty", "admin")):
        for size, (width, height) in SIZES.items():
            for theme in support.THEMES:
                context = browser.new_context(storage_state=role_states[role], viewport={"width": width, "height": height},
                                              **support.theme_context_options(theme))
                try:
                    context.add_init_script(support.theme_init_script(theme))
                    page = context.new_page()
                    # Phones get the desktop-only hint for /account (owner: mobile = recorder only).
                    for tab in ("account", "preferences") if width > 400 else ("phone",):
                        _open(page, app_base, None if tab == "phone" else tab)
                        if label == "rows" and tab == "account":
                            expect(page.get_by_label("Ihre Berichte gehen an")).to_be_enabled(
                                timeout=support.SHOW_TIMEOUT_MS)
                        page.wait_for_timeout(300)
                        stem = f"acc04-{tab}-{label}-{size}-{theme}"
                        page.screenshot(path=str(out / f"{stem}.png"))
                        if size == "1440x900":
                            support.save_rendered_dom(page, out / f"{stem}.html")
                finally:
                    context.close()
