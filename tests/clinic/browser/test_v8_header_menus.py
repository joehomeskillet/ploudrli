"""Exercise the shared clinic menus in the recordings shell and standalone headers."""

import pytest
from playwright.sync_api import expect

import v8_browser_support as support


@pytest.mark.parametrize(("name", "username", "initials"), [
    ("-Éva 2Zürcher (synthetisch)", "user", "ÉZ"),
    ("Dora (Persona)", "user", "DO"),
    ("Sara (Persona) Quell", "user", "SQ"),
    (None, "9-q!u_1", "QU"),
    ("123…", "user", "?"),
])
def test_avatar_initials_use_only_letters(name, username, initials):
    from src.models import User

    assert User(name=name, username=username).avatar_initials == initials


def test_standalone_headers_mount_without_mode_flag(clinic_off, world):
    from src.app import app

    client = app.test_client()
    with client.session_transaction() as session:
        session["_user_id"] = str(world["user_admin"])
        session["_fresh"] = True
    for path in ("/", "/account", "/admin"):
        response = client.get(path)
        assert response.status_code == 200
        html = response.get_data(as_text=True)
        assert "clinic-v8.css" in html
        assert "v8-ui" in html
        assert 'data-testid="clinic-pages-menu"' in html

def _contrast(text, background, *, property_name="color", minimum=4.5):
    def luminance(color):
        channels = map(int, color.removeprefix("rgb(").removesuffix(")").split(","))
        srgb = [channel / 255 for channel in channels]
        red, green, blue = [
            c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb
        ]
        return 0.2126 * red + 0.7152 * green + 0.0722 * blue

    low, high = sorted((luminance(text.evaluate("(el, prop) => getComputedStyle(el)[prop]", property_name)),
                        luminance(background.evaluate("(el) => getComputedStyle(el).backgroundColor"))))
    ratio = (high + 0.05) / (low + 0.05)
    assert ratio >= minimum, f"{text.inner_text()!r} {property_name}: {ratio:.2f}:1"


@pytest.mark.parametrize("path,role", [
    ("/", "admin"), ("/account", "admin"), ("/admin", "admin"), ("/", "author"),
])
@pytest.mark.parametrize("size", ["1440x900", "1280x720"])
@pytest.mark.parametrize("theme", support.THEMES)
def test_header_menus(browser, app_base, role_states, commit, path, role, size, theme):
    width, height = support.VIEWPORTS[size]
    context = browser.new_context(viewport={"width": width, "height": height},
                                  storage_state=role_states[role], **support.theme_context_options(theme))
    try:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(error.stack or str(error)))
        assert page.goto(app_base + path).ok
        root = page.locator("#app" if path == "/" else "#global-header")
        expect(root).to_have_attribute("data-v-app", "", timeout=support.SHOW_TIMEOUT_MS)
        if path == "/":
            support._wait_loading_overlay_gone(page)
        assert page.evaluate("document.documentElement.classList.contains('dark')") == (theme == "dark")

        stem = f"{commit}__header_{path.strip('/') or 'recordings'}_{role}_{size}_{theme}"
        support.OUT_DIR.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(support.OUT_DIR / f"{stem}.png"), animations="disabled")
        (support.OUT_DIR / f"{stem}.html").write_text(page.content(), encoding="utf-8")

        # LY-01: no management trigger and no Wi-Fi indicator in the header; flat light header.
        expect(root.get_by_test_id("clinic-pages-menu").locator("summary")).to_have_count(0)
        assert page.locator("details.v6-admin").count() == 0
        assert page.locator("[data-clinic-connection], .fa-wifi").count() == 0
        header = page.get_by_test_id("clinic-header")
        nav = header.get_by_test_id("clinic-primary-nav")
        expect(nav).to_be_visible()
        _contrast(nav.get_by_test_id("nav-recordings"), header)
        # Freigabe V1 (owner correction 2026-12-04): the logo is free standing, no fill, border or shadow.
        assert header.locator(".brand-link").evaluate(
            "el => { const s = getComputedStyle(el); return s.backgroundColor === 'rgba(0, 0, 0, 0)' && s.borderTopWidth === '0px' && s.boxShadow === 'none'; }")
        assert header.locator("[data-user-menu-toggle]").evaluate(
            "el => { const s = getComputedStyle(el); return s.borderTopWidth === '0px' && s.borderRadius === '50%' || parseFloat(s.borderTopLeftRadius) >= 22; }")
        if path != "/":
            current = nav.locator("[aria-current]")
            if path == "/admin":
                expect(current).to_have_count(1)
                expect(current).to_have_attribute("aria-current", "page")
                expect(current).to_have_accessible_name("Administration")
            else:
                expect(current).to_have_count(0)
            expect(nav.get_by_role("link", name="Aufnahmen")).to_have_attribute("href", "/#/aufnahmen")
            expect(nav.get_by_role("link", name="Arbeitsliste")).to_have_attribute("href", "/#/arbeitsliste")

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
        expect(pages.get_by_role("menuitem", name="Neue Aufnahme")).to_have_count(0)
        link = pages.get_by_role("menuitem", name="Live-Diktat")
        _contrast(status.locator("span"), account)
        _contrast(account.locator(".v8-group").first, account)
        link.hover()
        _contrast(link, link)
        expect(account.locator('a[href^="/admin"]')).to_have_count(1 if role == "admin" else 0)
        if role == "admin":
            expect(account.get_by_role("menuitem", name="Administration", exact=True)).to_have_attribute("href", "/admin")
        page.screenshot(path=str(support.OUT_DIR / f"{stem}_profile.png"), animations="disabled")
        if path != "/":
            support.capture_recorder_only(page, f"ly01-{path.strip('/')}-{size}-{theme}")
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
        if width < 1024:
            assert menu_bounds["x"] >= 0
            assert menu_bounds["x"] + menu_bounds["width"] == pytest.approx(width - 12, abs=1)
        else:
            assert menu_bounds["x"] + menu_bounds["width"] == pytest.approx(bounds["x"] + bounds["width"], abs=1)
        for item in (account.locator("[data-notifications-toggle]"), account.locator('a[href="/account"]')):
            item.hover()
            _contrast(item.locator("span").first, item)
        page.screenshot(path=str(support.OUT_DIR / f"{stem}_account.png"), animations="disabled")
        (support.OUT_DIR / f"{stem}_account.html").write_text(page.content(), encoding="utf-8")

        support.assert_label_floor(page, stem + "_account")
        if path == "/":
            avatar.click()
            start = page.get_by_test_id("start-recording")
            expect(start).to_be_visible()
            start.click()
            expect(page).to_have_url(f"{app_base}/#/neu")
            expect(account).to_be_hidden()
        assert not errors, errors
    finally:
        context.close()


@pytest.mark.parametrize("role", ["author", "admin"])
@pytest.mark.parametrize("theme", support.THEMES)
def test_header_at_desktop_breakpoint(browser, app_base, role_states, role, theme):
    with browser.new_context(viewport={"width": 768, "height": 900}, storage_state=role_states[role],
                             **support.theme_context_options(theme)) as context:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        support._show_recordings(page, app_base)
        assert page.evaluate("matchMedia('(pointer: fine)').matches")
        header = page.get_by_test_id("clinic-header")
        nav = header.get_by_test_id("clinic-primary-nav")
        recordings = nav.get_by_role("button", name="Aufnahmen")
        worklist = nav.get_by_role("button", name="Arbeitsliste")
        expect(recordings).to_have_attribute("aria-current", "page")
        assert recordings.evaluate("el => getComputedStyle(el).boxShadow") != worklist.evaluate(
            "el => getComputedStyle(el).boxShadow"
        )
        assert header.locator(".brand-link").bounding_box()["width"] > 48
        avatar = header.locator("[data-user-menu-toggle]")
        assert avatar.bounding_box()["x"] + avatar.bounding_box()["width"] <= 768
        recordings.focus()
        page.keyboard.press("Tab")
        expect(worklist).to_be_focused()
        assert worklist.evaluate("el => getComputedStyle(el).outlineStyle") != "none"
        _contrast(worklist, header, property_name="outlineColor", minimum=3)
        page.keyboard.press("Enter")
        expect(page).to_have_url(f"{app_base}/#/arbeitsliste")
        expect(worklist).to_have_attribute("aria-current", "page")
        avatar.focus()
        page.keyboard.press("Enter")
        menu = header.locator("[data-user-menu-dropdown]")
        expect(menu).to_be_visible()
        expect(menu.locator(".v8-theme")).to_be_visible()
        expect(menu.locator('a[href^="/admin"]')).to_have_count(1 if role == "admin" else 0)
        for _ in range(3):
            page.keyboard.press("Tab")
        status = menu.get_by_role("menuitem", name="Verbindungsstatus / Entwürfe")
        expect(status).to_be_focused()
        _contrast(status, menu, property_name="outlineColor", minimum=3)
        page.keyboard.press("Enter")
        expect(page).to_have_url(f"{app_base}/#/offline")
        expect(menu).to_be_hidden()


@pytest.mark.parametrize("path", ["/", "/account"])
def test_header_appearance_controls_are_independent_keyboard_actions(browser, app_base, role_states, path):
    with browser.new_context(storage_state=role_states["admin"], **support.theme_context_options("light")) as context:
        context.add_init_script(support.theme_init_script("light"))
        page = context.new_page()
        page.goto(app_base + path)
        support._wait_loading_overlay_gone(page)
        page.locator("[data-user-menu-toggle]").click()
        menu = page.locator("[data-user-menu-dropdown]")
        scheme = menu.get_by_role("menuitem", name="Farbschema", exact=True)
        toggle = menu.locator("button.v8-theme")
        modal_title = page.locator(".modal-title").get_by_text("Farbschema", exact=True)

        expect(scheme).to_have_attribute("type", "button")
        expect(scheme.locator("button")).to_have_count(0)
        scheme.focus()
        page.keyboard.press("Tab")
        expect(toggle).to_be_focused()
        page.keyboard.press("Space")
        expect(toggle).to_have_attribute("aria-label", "Heller Modus")
        assert page.evaluate("document.documentElement.classList.contains('dark')")
        expect(menu).to_be_visible()
        expect(modal_title).to_be_hidden()

        page.keyboard.press("Shift+Tab")
        expect(scheme).to_be_focused()
        page.keyboard.press("Space")
        expect(modal_title).to_be_visible()


@pytest.fixture(scope="module", params=("rows", "empty"))
def header_state(request, tmp_path_factory, browser, app_base, role_states):
    if request.param == "rows":
        yield request.param, app_base, role_states
        return
    start = support.SERVER.index('    rec = Recording(')
    end = support.SERVER.index('server = make_server', start)
    source = support.SERVER[:start] + support.SERVER[end:]
    with support.serve_app(tmp_path_factory.mktemp("ly01-empty"), source) as base:
        states = {role: support.login(browser, base, support.ROLES[role]) for role in ("author", "typist")}
        yield request.param, base, states


@pytest.mark.parametrize("size", (*support.VIEWPORTS, "390x844"))
@pytest.mark.parametrize("theme", support.THEMES)
def test_shell_header_visuals(browser, header_state, size, theme):
    state, base, role_states = header_state
    for fragment, role in (("aufnahmen", "author"), ("arbeitsliste", "typist")):
        with browser.new_context(storage_state=role_states[role], **support.recorder_context_options(size),
                                 **support.theme_context_options(theme)) as context:
            context.add_init_script(support.theme_init_script(theme))
            page = context.new_page()
            header = page.get_by_test_id("clinic-header")
            support._open_shell_view(page, base, f"#/{fragment}")
            if size == "390x844":
                expect(page.get_by_role("heading", name="Diese Seite ist nur am Computer verfügbar.")).to_be_visible()
                expect(header).to_have_count(0)
            else:
                expect(header.get_by_role("button", name=fragment, exact=False)).to_have_attribute("aria-current", "page")
                view = page.get_by_test_id("clinic-recordings-view" if fragment == "aufnahmen" else "clinic-worklist-view")
                marker = view.locator("[data-row]").first if state == "rows" else view.get_by_test_id("empty-state")
                expect(marker).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
                header.locator("[data-user-menu-toggle]").click()
                expect(header.locator("[data-user-menu-dropdown]")).to_be_visible()
            support.capture_recorder_only(page, f"ly01-{fragment}-{state}-{size}-{theme}")
