"""FX-RELEASE-MISSING: a blocked review names the missing case context and leads to the existing capture."""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Browser, Page, expect

import v8_browser_support as support

SHOTS = os.environ.get("FX_SHOTS")
BLOCKED = "Fertigstellen ist gesperrt. Es fehlt: der Fall-Kontext (bestätigte Fallnummer)."
SEED = """
from src.clinic import revisions

with app.app_context():
    target = ClinicDictation.query.one()
    head = revisions.current_revision(target)
    revisions.add_human_revision(target, head, "Geprüfter synthetischer Testtext.", target.author_user_id)
    pools.allow(target.author_user_id, "own", actor_id=User.query.filter_by(is_admin=True).one().id,
                actions=("edit", "release", "export"))
    db.session.commit()
"""


@pytest.fixture
def staging(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    monkeypatch.setenv("CLINIC_PROFILE", "staging")
    with support.serve_app(tmp_path, support.SERVER.replace("server = make_server", SEED + "\nserver = make_server")) as base:
        yield base


def _review(page: Page, base: str):
    support._show_recordings(page, base)
    page.get_by_test_id("clinic-recordings-view").get_by_test_id("open-link").click()
    page.get_by_test_id("clinic-dictation-link-review").click()
    view = page.get_by_test_id("clinic-review-view")
    close = page.get_by_test_id("session-review-close")
    expect(view.or_(close).filter(visible=True).first).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    if close.is_visible():
        close.click()
    expect(view).to_have_attribute("aria-busy", "false", timeout=support.SHOW_TIMEOUT_MS)
    return view


def _shot(page: Page, name: str) -> None:
    """Optional visual evidence at the required sizes; the desktop size is restored afterwards."""
    if not SHOTS:
        return
    before = page.viewport_size
    dialog = page.get_by_test_id("context-dialog")
    target = dialog if dialog.is_visible() else page.get_by_test_id("capture-context").or_(
        page.locator('[data-action="release"]')).first
    # Desktop sizes only: below 768 px the app switches to recorder-only and gives up the review lease.
    for width, height, scale in [(1440, 900, 100), (1440, 900, 200), (768, 900, 100)]:
        page.set_viewport_size({"width": width, "height": height})
        page.evaluate("(s) => document.documentElement.style.fontSize = s + '%'", scale)
        if target.count() and target.is_visible():
            target.scroll_into_view_if_needed()
        overflow = page.evaluate("document.documentElement.scrollWidth - innerWidth")
        print(f"SHOT {name} {width}x{height} {scale}% overflow={overflow} visible={target.count() and target.is_visible()}")
        page.screenshot(path=str(Path(SHOTS) / f"{name}-{width}x{height}-{scale}.png"))
    page.evaluate("document.documentElement.style.fontSize = ''")
    page.set_viewport_size(before)


def test_missing_case_context_is_named_captured_and_unlocks_finishing(browser: Browser, staging: str) -> None:
    state = support.login(browser, staging, support.ROLES["author"])
    with browser.new_context(storage_state=state, viewport={"width": 1440, "height": 900}) as ctx:
        page = ctx.new_page()
        view = _review(page, staging)
        why = view.locator("#crv-why-release")
        expect(why).to_have_text(BLOCKED)
        capture = view.get_by_test_id("capture-context")
        finish = view.get_by_role("button", name="Fertigstellen", exact=True)
        expect(capture).to_be_disabled()
        expect(finish).to_be_disabled()
        view.get_by_test_id("begin-review").click()
        expect(capture).to_be_enabled()
        assert capture.bounding_box()["height"] >= 44
        _shot(page, "blocked")
        capture.click()
        dialog = page.get_by_role("dialog", name="Fall-Kontext erfassen", exact=True)
        expect(dialog).to_be_visible()
        page.keyboard.press("Escape")
        expect(dialog).not_to_be_visible()
        expect(capture).to_be_focused()
        capture.click()
        dialog.get_by_label("Synthetische Fallnummer").fill("SYN-0107")
        _shot(page, "dialog")
        dialog.get_by_role("button", name="Fallnummer verknüpfen").click()
        expect(dialog).not_to_be_visible()
        expect(finish).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
        expect(view.get_by_test_id("capture-context")).to_have_count(0)
        _shot(page, "unlocked")
        finish.click()
        confirm = page.get_by_role("dialog", name="Fertigstellen", exact=True)
        confirm.get_by_role("checkbox", name="Inhalt geprüft").check()
        confirm.get_by_role("checkbox", name="Fallkontext geprüft").check()
        confirm.get_by_role("button", name="Ohne Ausgabe fertigstellen").click()
        expect(confirm.get_by_role("status").filter(has_text="Das Diktat ist fertiggestellt.")).to_be_visible()
        if SHOTS:
            review_url = page.url
            for width, height, scale in [(390, 844, 100), (390, 844, 200), (320, 640, 100)]:
                phone = ctx.new_page()
                phone.set_viewport_size({"width": width, "height": height})
                phone.goto(review_url)
                phone.wait_for_load_state("networkidle")
                phone.evaluate("(s) => document.documentElement.style.fontSize = s + '%'", scale)
                overflow = phone.evaluate("document.documentElement.scrollWidth - innerWidth")
                print(f"SHOT phone {width}x{height} {scale}% overflow={overflow}")
                phone.screenshot(path=str(Path(SHOTS) / f"phone-{width}x{height}-{scale}.png"))
                phone.close()
