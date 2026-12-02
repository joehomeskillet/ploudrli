"""A synthetic account redeems an administrator-issued code from the login page."""

import os
import re
from pathlib import Path

from playwright.sync_api import Page, expect

import v8_browser_support as support

USERNAME = "qa_c8_activation"
WRONG_CODE = "synthetic-invalid-activation-code"


def _issue_code(browser, base: str) -> str:
    state = support.login(browser, base, support.ROLES["admin"])
    context = browser.new_context(storage_state=state)
    try:
        client = context.request
        headers = {"X-CSRFToken": client.get(base + "/api/csrf-token").json()["csrf_token"]}
        created = client.post(base + "/admin/users", headers=headers, data={
            "username": USERNAME, "email": "qa-c8-activation@example.invalid",
        })
        assert created.status == 201
        row = created.json()
        assert row["status"] == "pending_activation"
        issued = client.put(f"{base}/admin/users/{row['id']}", headers=headers, data={
            "expected_version": row["version"], "issue_recovery": True,
        })
        assert issued.status == 201
        assert issued.json()["purpose"] == "activate_local"
        return issued.json()["code"]
    finally:
        context.close()


def _capture(page: Page, state: str) -> None:
    if not (target := os.environ.get("C8_M9_ARTIFACTS")):
        return
    output = Path(target)
    output.mkdir(parents=True, exist_ok=True)
    page.locator(".app-loading-overlay").first.wait_for(state="detached")
    for size in (*support.VIEWPORTS, "390x844"):
        width, height = (support.VIEWPORTS | support.MOBILE_VIEWPORTS)[size]
        page.set_viewport_size({"width": width, "height": height})
        for theme in support.THEMES:
            page.emulate_media(color_scheme=theme)
            page.evaluate("dark => document.documentElement.classList.toggle('dark', dark)", theme == "dark")
            assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
            for control in page.locator(".login-wrap :is(button, input:not([type=hidden])):visible").all():
                assert control.evaluate("el => el.offsetHeight >= 48 && el.offsetWidth >= 48")
            stem = output / f"{state}-{size}-{theme}"
            page.screenshot(path=stem.with_suffix(".png"), full_page=True, animations="disabled")
            # The body is the scroll container, so a full-page shot stops at
            # the viewport; capture the scrolled end of taller views as well.
            if page.evaluate("document.body.scrollHeight > document.body.clientHeight"):
                page.evaluate("document.body.scrollTo(0, document.body.scrollHeight)")
                page.screenshot(path=output / f"{stem.name}-end.png", animations="disabled")
                page.evaluate("document.body.scrollTo(0, 0)")
            dom = page.evaluate('''async () => {
                const root = document.documentElement.cloneNode(true);
                root.querySelectorAll('script, input[type=hidden], meta[name="csrf-token"]').forEach(el => el.remove());
                for (const link of root.querySelectorAll('link[rel=stylesheet]')) {
                    const css = await fetch(new URL(link.getAttribute('href'), document.baseURI));
                    if (!css.ok) throw new Error(`Missing stylesheet: ${css.url}`);
                    const style = document.createElement('style');
                    const text = await css.text();
                    style.textContent = text.replace("@import './tokens.css';", '');
                    link.replaceWith(style);
                }
                return '<!DOCTYPE html>' + root.outerHTML;
            }''')
            stem.with_suffix(".html").write_text(dom, encoding="utf-8")


def _follow_keyboard_path(page, base):
    for width in (390, 1440):
        page.set_viewport_size({"width": width, "height": 844})
        page.goto(base + "/login?next=/account")
        expect(page.locator("h1")).to_have_text("Anmelden")
        page.wait_for_function("!document.querySelector('html.app-loading, body.app-loading, .app-loading-overlay')")
        controls = [page.get_by_role("link", name="Ploudrli", exact=True),
                    page.get_by_label("Benutzername oder E-Mail", exact=True), page.locator("#password"),
                    page.get_by_role("button", name="Passwort anzeigen"),
                    page.get_by_role("button", name="Anmelden", exact=True),
                    page.get_by_role("button", name="Konto aktivieren", exact=True)]
        for control in controls:
            page.keyboard.press("Tab")
            expect(control).to_be_focused()
            assert control.evaluate("""el => el.matches(':focus-visible') &&
                getComputedStyle(el).outlineStyle !== 'none' &&
                parseFloat(getComputedStyle(el).outlineWidth) >= 2 &&
                el.offsetWidth >= 48 && el.offsetHeight >= 48""")
        assert controls[-1].evaluate("el => getComputedStyle(el).backgroundColor") != controls[-2].evaluate(
            "el => getComputedStyle(el).backgroundColor")
        page.keyboard.press("Enter")
        expect(page.locator("h1")).to_have_text("Konto aktivieren")
        page.wait_for_function("!document.querySelector('html.app-loading, body.app-loading, .app-loading-overlay')")
        for control in (page.get_by_label("Einmalcode"),
                        page.get_by_label("Neues Passwort", exact=True), page.get_by_label("Passwort wiederholen"),
                        page.get_by_role("button", name="Konto aktivieren", exact=True),
                        page.get_by_role("button", name="Zurück zur Anmeldung")):
            page.keyboard.press("Tab")
            expect(control).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.locator("h1")).to_have_text("Anmelden")


def test_login_redeems_an_activation_code(browser, tmp_path: Path) -> None:
    with support.serve_app(tmp_path, support.SERVER) as base:
        code = _issue_code(browser, base)
        page = browser.new_page(**(support.theme_context_options("light") | {"locale": "en-US"}))
        try:
            _follow_keyboard_path(page, base)
            login_url = re.compile(r"/login\?next=(?:%2F|/)account$")
            page.goto(base + "/login?next=/account")
            expect(page).to_have_title("Anmelden - Ploudrli")
            activate = page.get_by_role("button", name="Konto aktivieren", exact=True)
            _capture(page, "login")
            activate.focus()
            activate.press("Enter")
            expect(page.get_by_role("heading", name="Konto aktivieren", exact=True)).to_be_visible()
            page.get_by_role("button", name="Zurück zur Anmeldung", exact=True).click()
            expect(page).to_have_url(login_url)
            activate.click()

            code_field = page.get_by_label("Einmalcode", exact=True)
            password = page.get_by_label("Neues Passwort", exact=True)
            confirmation = page.get_by_label("Passwort wiederholen", exact=True)
            _capture(page, "activation-empty")
            code_field.fill(WRONG_CODE)
            password.fill(support.PASSWORD)
            confirmation.fill(support.PASSWORD)
            _capture(page, "activation-filled")
            activate.click()
            alert = page.get_by_role("alert")
            expect(alert).to_have_text("Der Einmalcode ist ungültig, abgelaufen oder wurde bereits verwendet.")
            expect(code_field).to_have_value("")
            expect(password).to_have_value("")
            expect(confirmation).to_have_value("")

            assert page.request.post(page.url, form={
                "purpose": "activate_local", "code": code,
                "new_password": support.PASSWORD, "confirmation": support.PASSWORD,
            }, max_redirects=0).status == 400

            code_field.fill(code)
            password.fill(support.PASSWORD)
            confirmation.fill(support.PASSWORD + "!")
            activate.click()
            expect(alert).to_have_text("Die Passwörter stimmen nicht überein. Geben Sie dasselbe Passwort zweimal ein.")

            code_field.fill(code)
            password.fill(support.PASSWORD)
            confirmation.fill(support.PASSWORD)
            activate.click()
            expect(page).to_have_url(login_url)
            expect(page.get_by_role("status").get_by_text("Ihr Konto ist aktiviert.", exact=False)).to_be_visible()
            account_url = base + "/account"
            assert page.request.get(account_url, max_redirects=0).status == 302
            page.get_by_label("Benutzername oder E-Mail", exact=True).fill(USERNAME)
            page.locator("#password").fill(support.PASSWORD)
            _capture(page, "login-filled")
            page.get_by_role("button", name="Anmelden", exact=True).click()
            expect(page).to_have_url(account_url)
        finally:
            page.close()

        page = browser.new_page(**support.theme_context_options("light"))
        try:
            page.goto(base + "/login?next=/account")
            page.get_by_label("Benutzername oder E-Mail", exact=True).fill(USERNAME)
            page.locator("#password").fill(support.PASSWORD)
            page.locator("#password").press("Enter")
            expect(page).to_have_url(account_url)
        finally:
            page.close()
