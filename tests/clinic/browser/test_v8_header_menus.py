"""Exercise the shared clinic menus in the recordings shell and standalone headers."""

import pytest
from playwright.sync_api import expect

import v8_browser_support as support


def test_upstream_header_has_no_v8_markup(clinic_off, world):
    from src.app import app

    client = app.test_client()
    with client.session_transaction() as session:
        session["_user_id"] = str(world["user_admin"])
        session["_fresh"] = True
    for path in ("/", "/account", "/admin"):
        response = client.get(path)
        assert response.status_code == 200
        html = response.get_data(as_text=True)
        assert "clinic-v8.css" not in html
        assert "v8-ui" not in html
        assert 'data-testid="clinic-pages-menu"' not in html


def _contrast(text, background):
    def luminance(color):
        channels = map(int, color.removeprefix("rgb(").removesuffix(")").split(","))
        srgb = [channel / 255 for channel in channels]
        red, green, blue = [
            c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb
        ]
        return 0.2126 * red + 0.7152 * green + 0.0722 * blue

    low, high = sorted((luminance(text.evaluate("(el) => getComputedStyle(el).color")),
                        luminance(background.evaluate("(el) => getComputedStyle(el).backgroundColor"))))
    ratio = (high + 0.05) / (low + 0.05)
    assert ratio >= 4.5, f"{text.inner_text()!r}: {ratio:.2f}:1"


@pytest.mark.parametrize("path,role", [
    ("/", "admin"), ("/account", "admin"), ("/admin", "admin"), ("/", "author"),
])
@pytest.mark.parametrize("size", list(support.HEADER_VIEWPORTS))
@pytest.mark.parametrize("theme", support.THEMES)
def test_header_menus(browser, app_base, role_states, commit, path, role, size, theme):
    width, height = support.HEADER_VIEWPORTS[size]
    context = browser.new_context(viewport={"width": width, "height": height},
                                  storage_state=role_states[role], has_touch=width <= 390, **support.theme_context_options(theme))
    try:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        assert page.goto(app_base + path).ok
        root = page.locator("#app" if path == "/" else "#global-header")
        expect(root).to_have_attribute("data-v-app", "")
        if path == "/":
            support._wait_loading_overlay_gone(page)
        elif width == 320:
            assert root.locator(".page-header__brand h1").evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        if path == "/account" and width <= 390:
            tabs = page.locator("#tabs-container > .tab:visible")
            assert tabs.evaluate_all("els => els.every(el => el.scrollWidth <= el.clientWidth + 1)")
        assert page.evaluate("document.documentElement.classList.contains('dark')") == (theme == "dark")

        stem = f"{commit}__header_{path.strip('/') or 'recordings'}_{role}_{size}_{theme}"
        support.OUT_DIR.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(support.OUT_DIR / f"{stem}.png"), animations="disabled")
        (support.OUT_DIR / f"{stem}.html").write_text(page.content(), encoding="utf-8")

        # Pages live in the profile menu. The old header trigger and the Wi-Fi indicator stay gone.
        expect(root.get_by_test_id("clinic-pages-menu").locator("summary")).to_have_count(0)
        assert page.locator("[data-clinic-connection], .fa-wifi").count() == 0
        if path == "/" and width < 768:
            expect(page.locator("[data-testid='clinic-recorder-header'] details.v6-admin summary")).to_be_visible()
            overflow = support.horizontal_overflow(page)
            assert not (overflow["document"] or overflow["body"]), overflow
            assert not errors, errors
            return
        if width < 768:
            # Account and admin are desktop pages. A phone shows the recorder hint, not the profile menu.
            expect(page.get_by_role("heading", name="Diese Seite ist nur am Computer verfügbar.")).to_be_visible()
            overflow = support.horizontal_overflow(page)
            assert not (overflow["document"] or overflow["body"]), overflow
            assert not errors, errors
            return
        assert page.locator("header.topbar details.v6-admin").count() == 0
        if path == "/":
            header = page.locator("header.topbar").first
            _contrast(header.locator(".topnav button").first, header)
        if width <= 768:
            overflow = support.horizontal_overflow(page)
            assert not (overflow["document"] or overflow["body"]), overflow

        avatar = root.locator("[data-user-menu-toggle]")
        account = root.locator("[data-user-menu-dropdown]")
        pages = account.get_by_test_id("clinic-pages-menu")
        status = account.get_by_role("menuitem", name="Verbindungsstatus / Entwürfe")
        # Keyboard: Enter opens the profile, Tab reaches the first entry, Escape closes and returns focus.
        avatar.focus()
        avatar.press("Enter")
        expect(account).to_be_visible()
        page.keyboard.press("Tab")
        expect(account.locator("[data-notifications-toggle]")).to_be_focused()
        expect(status).to_be_visible()
        expect(status).to_have_attribute("href", "/#/offline")
        link = pages.get_by_role("menuitem", name="Neue Aufnahme")
        _contrast(status.locator("span"), account)
        _contrast(account.locator(".v8-group").first, account)
        link.hover()
        _contrast(link, link)
        if role == "admin":
            assert pages.locator("a[data-clinic-admin-link]").count() == 8
        page.screenshot(path=str(support.OUT_DIR / f"{stem}_profile.png"), animations="disabled")
        page.keyboard.press("Escape")
        expect(account).to_be_hidden()
        expect(avatar).to_be_focused()

        avatar.click()
        expect(account).to_be_visible()
        page.mouse.click(5, height // 2)
        expect(account).to_be_hidden()

        avatar.click()
        expect(account).to_be_visible()
        bounds = avatar.bounding_box()
        menu_bounds = account.bounding_box()
        menu_right = menu_bounds["x"] + menu_bounds["width"]
        if width >= 1024:
            assert menu_right == pytest.approx(bounds["x"] + bounds["width"], abs=1)
        else:
            # Below 1024px the bar wraps and the menu is pinned 12px from the header edge.
            assert menu_right == pytest.approx(width - 12, abs=2)
            assert menu_bounds["x"] >= 0
        for item in (account.locator("[data-notifications-toggle]"), account.locator('a[href="/account"]')):
            item.hover()
            _contrast(item.locator("span").first, item)
        page.screenshot(path=str(support.OUT_DIR / f"{stem}_account.png"), animations="disabled")
        (support.OUT_DIR / f"{stem}_account.html").write_text(page.content(), encoding="utf-8")

        support.assert_label_floor(page, stem + "_account")
        if width <= 390:
            support.assert_phone_control_floor(page, stem)
            for target in account.locator(":is(a,button):visible").all():
                support.assert_touch_target(target)
        if path == "/":
            if width <= 390:
                link.tap()
            else:
                link.click()
            expect(page).to_have_url(f"{app_base}/#/neu")
            expect(account).to_be_hidden()
        assert not errors, errors
    finally:
        context.close()
