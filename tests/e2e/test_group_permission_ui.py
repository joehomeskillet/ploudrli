"""Account-menu and administration boundaries on the isolated clinic test server.

Enable with SPEAKR_BROWSER_SMOKE=1. Uses the same synthetic accounts and
production routes as the clinic administration mount tests.
"""

import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "clinic"))

pytestmark = pytest.mark.skipif(os.environ.get("SPEAKR_BROWSER_SMOKE") != "1",
                                reason="browser test; set SPEAKR_BROWSER_SMOKE=1")

playwright_api = pytest.importorskip("playwright.sync_api") if os.environ.get("SPEAKR_BROWSER_SMOKE") == "1" else None

from browser_checks import PageProblems, check_common, login, open_page  # noqa: E402
if playwright_api is not None:
    from test_wp_mount_admin import (  # noqa: F401
        ADMIN_EMAIL, AUTHOR_EMAIL, LEAD_EMAIL, PASSWORD, TEAM_PAGE, browser, live_server,
    )

SHOTS = os.environ.get("SPEAKR_E2E_SHOTS")


@pytest.fixture
def clinic_page(live_server, browser, role):
    base, _ = live_server
    emails = {"admin": ADMIN_EMAIL, "lead": LEAD_EMAIL, "author": AUTHOR_EMAIL}
    with browser.new_context(viewport={"width": 1400, "height": 900}) as context:
        page = context.new_page()
        login(page, base, emails[role], PASSWORD)
        yield base, page


def shot(page, name: str) -> None:
    if SHOTS:
        folder = Path(SHOTS)
        folder.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=folder / f"{name}.png", full_page=True)


@pytest.mark.parametrize("live_server", ["statistics_grant"], indirect=True, scope="module")
@pytest.mark.parametrize("role,admin_links", [
    ("admin", (1, 0)), ("lead", (0, 1)), ("author", (0, 0)),
])
def test_administration_links_match_clinic_role(clinic_page, role, admin_links):
    base, page = clinic_page
    problems = PageProblems(page, base)
    assert open_page(page, problems, base, "/").ok
    page.locator("[data-user-menu-toggle]:visible").first.click()
    menu = page.locator("[data-user-menu-dropdown]:visible").first
    menu.wait_for(state="visible")
    for path, count in zip(("/admin", TEAM_PAGE), admin_links):
        link = menu.locator(f'a[href="{path}"]')
        playwright_api.expect(link).to_have_count(count)
        if count and path == TEAM_PAGE:
            playwright_api.expect(link).to_have_text("Team verwalten")
        elif count:
            assert link.inner_text().strip()
    shot(page, f"clinic-{role}-menu")
    check_common(page, problems, "/")
    if role == "lead":
        menu.locator(f'a[href="{TEAM_PAGE}"]').click()
        playwright_api.expect(page.get_by_test_id("clinic-panel-pools")).to_be_visible()


@pytest.mark.parametrize("live_server", ["statistics_grant"], indirect=True, scope="module")
@pytest.mark.parametrize("role", ["admin", "lead", "author"])
def test_team_page_matches_clinic_role(clinic_page, role):
    base, page = clinic_page
    problems = PageProblems(page, base)
    if role == "admin":
        # Collection is a staging-only statistics endpoint.
        problems.expect(404, "/api/clinic/v1/statistics/collection")
    elif role == "lead":
        # Account inventory isn't mounted under the clinic API; other probes are denied.
        problems.expect(404, "/api/clinic/v1/admin/users")
        for path in ("directory/capability", "templates", "categories", "metadata-fields",
                     "preferences/recipient-default"):
            problems.expect(403, f"/api/clinic/v1/{path}")
    elif role == "author":
        problems.expect(403, TEAM_PAGE)
    response = page.goto(f"{base}{TEAM_PAGE}")
    if role == "admin":
        assert response.status == 200 and page.url == f"{base}/admin"
        playwright_api.expect(page.get_by_test_id("clinic-v8-nav")).to_be_visible()
    elif role == "lead":
        assert response.status == 200 and page.url == f"{base}{TEAM_PAGE}"
        playwright_api.expect(page.get_by_test_id("clinic-panel-pools")).to_be_visible()
        playwright_api.expect(page.get_by_test_id("clinic-panel-grants")).to_be_visible()
        playwright_api.expect(page.get_by_test_id("clinic-panel-accounts")).to_have_count(0)
    else:
        assert response.status == 403 and page.url == f"{base}{TEAM_PAGE}"
        playwright_api.expect(page.locator('[data-error-view="page"]')).to_be_visible()
        assert (403, TEAM_PAGE) in problems.seen
    shot(page, f"clinic-{role}-team-route")
    check_common(page, problems, TEAM_PAGE)
    if role != "admin":
        assert page.request.get(f"{base}/api/admin/groups").status == 403
