"""The clinic shell retains one editor session while the recorder-only rule is active."""

import os
from pathlib import Path

import pytest
from playwright.sync_api import expect

import v8_browser_support as support


BASE_TEXT = "Anamnese Husten seit drei Tagen."
DRAFT = "Synthetischer Entwurf.\n  Zweite Zeile mit Umlaut: ä.\n"
HINT = "Diese Seite ist nur am Computer verfügbar."
OUT = Path(".wp/artifacts")
SEED = """
from datetime import datetime, timezone
from src.clinic.context_grants import ClinicContextGrantUse
from src.clinic.models import ClinicContextRevision

with app.app_context():
    target = ClinicDictation.query.one()
    context = ClinicContextRevision(dictation_id=target.id, source_system="test", tenant_scope="test",
                                    case_ref="SYN-LY-06", patient_ref="synthetic")
    db.session.add(context)
    db.session.flush()
    db.session.add(ClinicContextGrantUse(revision_id=context.id, issuer="kis", audience="speakr",
                   actor_user_id=target.author_user_id, subject_reference="synthetic", purpose="bind_existing",
                   verified_at=datetime.now(timezone.utc), nonce_digest=uuid.uuid4().hex.ljust(64, "0")))
    pools.allow(target.author_user_id, "own", actor_id=User.query.filter_by(is_admin=True).one().id,
                actions=("edit", "release"))
    db.session.commit()
"""
POINTER = """
const nativeMatch = window.matchMedia.bind(window);
const pointer = new EventTarget();
pointer.matches = false;
window.matchMedia = query => query === '(pointer: coarse)' ? pointer : nativeMatch(query);
window.setCoarsePointer = active => {
    pointer.matches = active;
    pointer.dispatchEvent(new Event('change'));
};
localStorage.setItem('clinic.pedal.keyboard.v1', JSON.stringify({mapping: {F9: 'playPause'}}));
"""
WATCH_STORAGE = """
() => {
    window.resizeStorageWrites = [];
    const targets = [[Storage.prototype, ['setItem', 'removeItem', 'clear']],
        [IDBObjectStore.prototype, ['put', 'add', 'delete', 'clear']]];
    for (const [target, methods] of targets) for (const method of methods) {
        const original = target[method];
        target[method] = function (...args) {
            window.resizeStorageWrites.push(method);
            return original.apply(this, args);
        };
    }
}
"""


@pytest.fixture(scope="session")
def app_base(tmp_path_factory):
    source = support.SERVER.replace("server = make_server", SEED + "\nserver = make_server")
    with support.serve_app(tmp_path_factory.mktemp("ly06"), source) as base:
        yield base


@pytest.fixture
def resize_recording_app(tmp_path):
    source = support.SERVER.replace("server = make_server", SEED + "\nserver = make_server")
    with support.serve_app(tmp_path, source) as base:
        yield base


def _open_editor(page, editable=True, expected_text=None, worklist=False):
    row = (page.get_by_test_id("clinic-worklist-view").locator("[data-row]") if worklist
           else page.get_by_test_id("clinic-recordings-view").get_by_test_id("open-link"))
    expect(row).to_have_count(1)
    dictation = row.get_attribute("data-id")
    assert dictation
    row.click()
    text = page.get_by_test_id("text")
    if expected_text is None:
        expect(text).not_to_have_value("")
    else:
        expect(text).to_have_value(expected_text)
    if editable:
        if worklist:
            expect(text).not_to_be_editable()
            page.get_by_role("button", name="Übernehmen und bearbeiten", exact=True).click()
        expect(text).to_be_editable()
    return dictation


def _expect_suspended(page):
    mount = page.get_by_test_id("clinic-correction-mount")
    expect(mount).to_be_hidden()
    expect(mount).to_have_attribute("inert", "")
    expect(page.get_by_test_id("text")).to_have_count(1)
    hint = page.get_by_role("heading", name=HINT)
    expect(hint).to_be_focused()
    page.keyboard.press("Tab")
    expect(page.get_by_role("link", name="Zur Aufnahme")).to_be_focused()
    assert page.locator("dialog:modal").count() == 0
    for key in ({"key": "s", "ctrlKey": True}, {"key": "s", "metaKey": True}, {"key": "F5"}, {"key": "F9", "code": "F9"}):
        assert page.evaluate("""key => document.activeElement.dispatchEvent(
            new KeyboardEvent('keydown', { ...key, bubbles: true, cancelable: true }))""", key)


def test_resize_retains_dirty_text_without_writes_and_guards_departure(browser, app_base):
    viewport = {"width": 767, "height": 900}
    # Sign-out deletes this server session. A private login leaves the shared role state usable.
    author = support.login(browser, app_base, support.ROLES["author"])
    with browser.new_context(storage_state=author, viewport=viewport) as context:
        context.add_init_script(POINTER)
        page = context.new_page()
        support._open_shell_view(page, app_base, "#/arbeitsliste")
        expect(page.get_by_role("heading", name=HINT)).to_be_visible()
        page.set_viewport_size({**viewport, "width": 768})
        dictation = _open_editor(page, expected_text=BASE_TEXT, worklist=True)
        text = page.get_by_test_id("text")

        finish = page.get_by_role("button", name="Fertigstellen", exact=True)
        expect(finish).to_be_enabled()
        text.press("F5")
        modal = page.get_by_role("dialog", name="Fertigstellen")
        expect(modal).to_be_visible()
        modal.get_by_label("Inhalt geprüft").check()
        page.set_viewport_size(viewport)
        _expect_suspended(page)
        page.set_viewport_size({**viewport, "width": 768})
        expect(modal.get_by_label("Inhalt geprüft")).to_be_checked()
        page.keyboard.press("Escape")
        expect(modal).to_be_hidden()

        writes = []
        path = f"**/dictations/{dictation}/correction/save"
        page.on("request", lambda request: writes.append(request.post_data_json)
                if request.method == "POST" and request.url.endswith(f"/{dictation}/correction/save") else None)
        history = page.evaluate("({ state: history.state, length: history.length, url: location.href })")
        assert history["state"]["dictationId"] == dictation
        page.evaluate(WATCH_STORAGE)
        text.fill(DRAFT)
        for width in (767, 768, 767, 768):
            page.set_viewport_size({**viewport, "width": width})
            if width == 767:
                _expect_suspended(page)
            else:
                expect(text).to_be_visible()
                expect(text).to_have_value(DRAFT)
        page.evaluate("setCoarsePointer(true)")
        _expect_suspended(page)
        page.evaluate("history.back()")
        expect(page).to_have_url(f"{app_base}/#/arbeitsliste")
        expect(text).to_be_hidden()
        page.evaluate("history.forward()")
        expect(page).to_have_url(f"{app_base}/#/diktat/{dictation}")
        page.evaluate("setCoarsePointer(false)")
        expect(text).to_be_visible()
        expect(text).to_have_value(DRAFT)
        expect(text).to_be_editable()
        expect(page.get_by_test_id("save-state")).to_have_attribute("data-state", "unsaved")
        expect(page.get_by_test_id("save")).to_be_enabled()
        page.wait_for_timeout(5200)  # exceed the five-second editor debounce after returning
        assert writes == []
        assert page.evaluate("resizeStorageWrites") == []
        assert page.evaluate("({ state: history.state, length: history.length, url: location.href })") == history

        with browser.new_context(storage_state=author, viewport={**viewport, "width": 1280}) as fresh:
            fresh_page = fresh.new_page()
            support._show_recordings(fresh_page, app_base)
            assert _open_editor(fresh_page, editable=False, expected_text=BASE_TEXT) == dictation

        page.route(path, lambda route: route.fulfill(status=422, json={"message": "synthetischer Fehler"}))
        page.locator("[data-user-menu-toggle]").click()
        page.get_by_test_id("nav-clinic-settings").click()
        page.get_by_role("button", name="Speichern und verlassen").click()
        expect(page.get_by_role("alert").filter(has_text="gespeichert").first).to_be_visible()
        expect(text).to_have_value(DRAFT)
        expect(page).to_have_url(f"{app_base}/#/diktat/{dictation}")
        assert len(writes) == 1
        page.unroute(path)
        page.evaluate("history.back()")
        page.get_by_role("button", name="Speichern und verlassen").click()
        expect(page.get_by_test_id("clinic-worklist-view")).to_be_visible()
        expect(text).to_have_count(0)
        review = page.get_by_test_id("session-vocabulary-review")
        expect(review).to_have_count(0)
        assert [body["text"] for body in writes] == [DRAFT, DRAFT]

        _open_editor(page, expected_text=DRAFT, worklist=True)
        page.get_by_role("button", name="Bearbeitung beenden", exact=True).click()
        hint = page.get_by_test_id("vocab-hint")
        expect(hint).to_be_visible()
        expect(review).to_have_count(0)
        open_review = hint.get_by_test_id("vocab-hint-review")
        open_review.click()
        expect(review).to_be_visible()
        page.set_viewport_size(viewport)
        _expect_suspended(page)
        page.set_viewport_size({**viewport, "width": 768})
        expect(review).to_be_visible()
        page.get_by_test_id("session-review-close").click()
        expect(hint).to_be_visible()
        expect(review).to_have_count(0)
        expect(open_review).to_be_focused()
        hint.get_by_test_id("vocab-hint-later").click()
        expect(hint).to_have_count(0)
        expect(text).to_have_value(DRAFT)
        acquire = page.get_by_test_id("lease-bar").locator('[data-action="acquire"]')
        expect(acquire).to_be_focused()
        acquire.click()
        expect(text).to_be_editable()
        text.fill("Dieser Entwurf bleibt in dieser Sitzung.")
        page.set_viewport_size(viewport)
        page.get_by_role("link", name="Zur Aufnahme").click()
        page.get_by_label("Benutzermenü", exact=True).click()
        page.get_by_role("button", name="Abmelden", exact=True).click()
        discard = page.get_by_role("button", name="Verwerfen und abmelden")
        discard.click()
        discard.click()
        expect(page).to_have_url(f"{app_base}/login")
        page.set_viewport_size({**viewport, "width": 1280})
        page.locator("input[name=email]").fill(support.ROLES["author"])
        page.locator("input[name=password]").fill(support.PASSWORD)
        page.locator("form:has(input[name=password]) [type=submit]:visible").first.click()
        page.wait_for_url(f"{app_base}/")
        support._wait_loading_overlay_gone(page)
        expect(page.get_by_test_id("clinic-recordings-view")).to_be_visible()
        _open_editor(page, editable=False, expected_text=DRAFT)


def _capture(page, stem):
    OUT.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(OUT / f"{stem}.png"), animations="disabled")
    html = page.evaluate(r"""() => {
        const snapshot = document.documentElement.cloneNode(true);
        snapshot.querySelectorAll('script, meta[name*=csrf], input[name*=csrf]').forEach(el => el.remove());
        snapshot.querySelectorAll('link[href^="/static/"], [src^="/static/"]').forEach(el => {
            const attr = el.tagName === 'LINK' ? 'href' : 'src';
            el.setAttribute(attr, '../..' + el.getAttribute(attr));
        });
        const textareas = [...document.querySelectorAll('textarea')];
        snapshot.querySelectorAll('textarea').forEach((el, index) => { el.textContent = textareas[index].value; });
        return '<!doctype html>\n' + snapshot.outerHTML;
    }""")
    (OUT / f"{stem}.html").write_text(html, encoding="utf-8")


def _close_clean_editor(page):
    page.get_by_test_id("clinic-correction-back").click()
    recordings = page.get_by_test_id("clinic-recordings-view")
    review_close = page.get_by_test_id("session-review-close")
    expect(recordings.or_(review_close)).to_be_visible()
    if review_close.is_visible():
        review_close.click()
    expect(recordings).to_be_visible()


@pytest.mark.parametrize("size", support.VIEWPORTS)
@pytest.mark.parametrize("theme", support.THEMES)
def test_editor_desktop_visuals(browser, app_base, role_states, size, theme):
    width, height = support.VIEWPORTS[size]
    with browser.new_context(storage_state=role_states["author"], viewport={"width": width, "height": height},
                             **support.theme_context_options(theme)) as context:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        support._show_recordings(page, app_base)
        expect(page.get_by_test_id("open-link")).to_have_count(1)
        _capture(page, f"ly06-recordings-rows-{size}-{theme}")
        page.get_by_test_id("filter-search").fill("Kein passendes synthetisches Diktat")
        expect(page.get_by_test_id("empty-state")).to_be_visible()
        page.get_by_test_id("empty-state").get_by_role("button").scroll_into_view_if_needed()
        _capture(page, f"ly06-recordings-empty-{size}-{theme}")
        page.get_by_test_id("empty-state").get_by_role("button").click()
        _open_editor(page, editable=False)
        page.set_viewport_size({"width": 767, "height": height})
        _expect_suspended(page)
        page.set_viewport_size({"width": width, "height": height})
        expect(page.get_by_test_id("text")).to_be_visible()
        _capture(page, f"ly06-editor-{size}-{theme}")
        _close_clean_editor(page)


@pytest.mark.parametrize("theme", support.THEMES)
def test_running_recording_keeps_its_surface_on_enlargement(browser, resize_recording_app, theme):
    app_base = resize_recording_app
    desktop = {"width": 1440, "height": 900}
    with browser.browser_type.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
                                     args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]) as capture:
        state = support.login(capture, app_base, support.ROLES["author"])
        with capture.new_context(storage_state=state, viewport=desktop,
                                 **support.theme_context_options(theme)) as context:
            context.add_init_script(support.theme_init_script(theme))
            page = context.new_page()
            support._show_recordings(page, app_base)
            dictation = _open_editor(page, editable=False)
            text = page.get_by_test_id("text")
            page.set_viewport_size({"width": 390, "height": 844})
            _expect_suspended(page)
            _capture(page, f"ly06-recorder-hint-390x844-{theme}")
            page.get_by_role("link", name="Zur Aufnahme").click()
            expect(page.get_by_text("Keine offenen Aufnahmen.", exact=True)).to_be_visible()
            _capture(page, f"ly06-recorder-home-empty-390x844-{theme}")
            page.get_by_role("button", name="Neue Aufnahme").click()
            page.get_by_test_id("rec-begin").click()
            pause = page.get_by_test_id("rec-pause")
            expect(pause).to_be_visible()
            page.wait_for_function("document.querySelector('[data-testid=elapsed]').textContent !== '00:00'")
            pause.click()
            page.get_by_role("button", name="Zu meinen offenen Aufnahmen").click()
            row = page.get_by_role("listitem").filter(has_text="Aufnahme auf diesem Gerät")
            expect(row).to_be_visible()
            expect(page.get_by_text("Offene Aufnahmen werden geladen …")).to_have_count(0)
            _capture(page, f"ly06-recorder-home-rows-390x844-{theme}")
            row.get_by_role("button", name="Weiter aufnehmen").click()
            expect(pause).to_be_visible()
            _capture(page, f"ly06-recorder-active-390x844-{theme}")
            page.set_viewport_size(desktop)
            expect(pause).to_be_visible()
            expect(page.get_by_test_id("clinic-primary-nav")).to_have_count(0)
            expect(text).to_be_hidden()
            _capture(page, f"ly06-recorder-active-1440x900-{theme}")
            with page.expect_response(app_base + "/upload") as saved:
                page.get_by_test_id("rec-stop").click()
            assert saved.value.status == 202, saved.value.text()
            saved_id = saved.value.json()["dictation_id"]
            assert saved_id != dictation
            detail = page.request.get(f"{app_base}/api/clinic/v1/dictations/{saved_id}/detail")
            assert detail.ok and detail.json()["status_axes"]["workflow"] == "neu_angelegt"
            expect(text).to_be_visible()
            expect(text).to_have_value(BASE_TEXT)
            assert page.evaluate("history.state.dictationId") == dictation
            _close_clean_editor(page)
