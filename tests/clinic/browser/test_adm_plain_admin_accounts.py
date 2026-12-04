"""Owner Q-ACCOUNTS: a plain administrator creates accounts and sees the server's specific reason.

The support server's admin account has no identity-admin flag. Synthetic data only.
"""

import os
from pathlib import Path

from playwright.sync_api import expect

import v8_browser_support as support

SHOTS = os.environ.get("P118_ARTIFACTS")
REASON = "Dieses Recht kann nur eine Identitätsadministration ändern."
SIZES = {**support.VIEWPORTS, "390x844": (390, 844)}


def _open_accounts(page, base):
    page.goto(base + "/admin#/benutzer")
    view = page.get_by_test_id("clinic-users-view")
    expect(view.get_by_role("heading", name="Benutzer und Rollen", exact=True)).to_be_visible(
        timeout=support.SHOW_TIMEOUT_MS
    )
    expect(view.get_by_role("table")).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    return view


def _create(page, view, username):
    view.get_by_role("button", name="Konto anlegen", exact=True).click()
    view.get_by_label("Benutzername", exact=True).fill(username)
    view.get_by_label("E-Mail-Adresse", exact=True).fill(f"{username}@example.invalid")
    with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/admin/users")) as created:
        view.get_by_role("form", name="Neues Konto").get_by_role("button", name="Konto anlegen", exact=True).click()
    return created.value


def _refuse_identity_flag(page, view):
    view.get_by_label("Identitätsadministration", exact=True).check()
    with page.expect_response(lambda r: r.request.method == "PUT" and "/admin/users/" in r.url) as refused:
        view.get_by_role("button", name="Übernehmen", exact=True).click()
    return refused.value


def _shoot(browser, state, base):
    if not SHOTS:
        return
    out = Path(SHOTS)
    out.mkdir(parents=True, exist_ok=True)
    for size, (width, height) in SIZES.items():
        for theme in support.THEMES:
            context = browser.new_context(
                storage_state=state,
                viewport={"width": width, "height": height},
                **support.theme_context_options(theme),
            )
            try:
                context.add_init_script(support.theme_init_script(theme))
                for label in ("rows", "empty"):
                    page = context.new_page()
                    try:
                        page.goto(base + "/admin#/benutzer")
                        view = page.get_by_test_id("clinic-users-view")
                        if size == "390x844":
                            page.wait_for_timeout(1500)
                            page.screenshot(path=str(out / f"plain-admin-{label}-{size}-{theme}.png"), full_page=True)
                            continue
                        view = _open_accounts(page, base)
                        if label == "rows":
                            view.get_by_role("button", name="Bearbeiten: qa_plain_created", exact=True).click()
                            assert _refuse_identity_flag(page, view).status == 403
                            expect(view.get_by_role("alert")).to_have_text(REASON)
                            view.get_by_role("alert").scroll_into_view_if_needed()
                            page.screenshot(path=str(out / f"plain-admin-{label}-{size}-{theme}.png"), full_page=True)
                            view.locator(".cadm-form__actions").scroll_into_view_if_needed()
                            page.screenshot(path=str(out / f"plain-admin-actions-{size}-{theme}.png"))
                            (out / f"plain-admin-{label}-{size}-{theme}.html").write_text(page.content())
                        else:
                            view.get_by_label("Suche", exact=True).fill("Kein Konto vorhanden")
                            expect(view.get_by_text("Keine passenden Konten.", exact=True)).to_be_visible()
                            page.screenshot(path=str(out / f"plain-admin-{label}-{size}-{theme}.png"), full_page=True)
                            (out / f"plain-admin-{label}-{size}-{theme}.html").write_text(page.content())
                    finally:
                        page.close()
            finally:
                context.close()


def test_plain_admin_creates_account_and_sees_specific_refusal(browser, tmp_path):
    with support.serve_app(tmp_path, support.SERVER) as base:
        state = support.login(browser, base, support.ROLES["admin"])
        context = browser.new_context(storage_state=state, viewport={"width": 1440, "height": 900})
        try:
            page = context.new_page()
            view = _open_accounts(page, base)
            created = _create(page, view, "qa_plain_created")
            assert created.status == 201, created.text()
            expect(view.get_by_role("table")).to_contain_text("qa_plain_created", timeout=support.SHOW_TIMEOUT_MS)
            expect(view.get_by_role("status").filter(has_text="Konto «qa_plain_created» angelegt.")).to_be_in_viewport()
            view.get_by_role("button", name="Bearbeiten: qa_plain_created", exact=True).click()
            refused = _refuse_identity_flag(page, view)
            assert refused.status == 403 and refused.json()["code"] == "identity_admin_required"
            alert = view.get_by_role("alert")
            expect(alert).to_have_text(REASON)
            expect(alert).not_to_contain_text("Keine Berechtigung für diese Aktion.")
            expect(view.get_by_label("Identitätsadministration", exact=True)).to_be_checked()
            _shoot(browser, state, base)
        finally:
            context.close()
