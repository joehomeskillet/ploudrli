"""Admin list and detail for dictation devices (DM-05, DM-07).

The test answers /api/admin/clinic/devices with synthetic devices. Screenshots
land in .wp/shots/ and stay untracked.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

import v8_browser_support as support

pytestmark = pytest.mark.usefixtures("app_base")

SHOTS = Path(__file__).resolve().parents[3] / ".wp" / "shots"
KNOWN = "22222222-2222-4222-8222-222222222222"
FRESH = "11111111-1111-4111-8111-111111111111"
SHARED = "33333333-3333-4333-8333-333333333333"
SOUTH = "44444444-4444-4444-8444-444444444444"
LONG_NAME = "Denise-Maria von der Beispielstrasse"


def _item(**extra) -> dict:
    base = {
        "device_id": FRESH, "device_type": "SpeechMike", "serial": "SM-100", "label": None,
        "status": "active", "profile_id": None, "import_root_id": None,
        "first_seen_at": "2026-12-01T08:00:00Z", "last_seen_at": "2026-12-04T09:00:00Z",
        "last_station_id": None, "last_station_name": "Station Nord", "newly_detected": True,
        "assignment_kind": None, "assignments": [], "desired": None, "latest_state": None,
        "secret_set": False, "secret_revision": 0, "secret_set_at": None, "sync_status": "not_read",
        "unsupported_capabilities": [], "firmware_status": "unknown", "firmware_target_version": None,
        "active_jobs": [], "read_only": False,
    }
    base.update(extra)
    return base


def _devices() -> list[dict]:
    return [
        _item(),
        _item(
            device_id=KNOWN, serial="SM-200", label="Sprechzimmer Nord", newly_detected=False,
            assignment_kind="personal", sync_status="in_sync", firmware_status="equal",
            firmware_target_version="1.2.0", secret_set=True,
            assignments=[{"user_id": 7, "display_name": "Anna Beispiel", "kind": "personal", "valid_from": "2026-12-01T08:00:00Z"}],
            profile_id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            desired={
                "profile_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "name": "Station", "device_type": "SpeechMike",
                "revision": 2, "settings": {
                    "author_list": {"authors": ["AB"], "default": "AB"},
                    "recording_encryption": {"enabled": True},
                    "power_saving": {"standby_after_minutes": 15},
                },
            },
            latest_state={
                "reported_at": "2026-12-04T09:30:00Z", "firmware_version": "1.2.0",
                "settings": {
                    "author_list": {"authors": ["AB"], "default": "AB"},
                    "recording_encryption": {"enabled": True, "password_set": True},
                    "power_saving": {"standby_after_minutes": 15},
                },
                "capabilities": {"author_list": True, "recording_encryption": True, "power_saving": True},
            },
        ),
        _item(
            device_id=SHARED, serial="SM-300", label="Gruppenraum", newly_detected=False,
            assignment_kind="shared", sync_status="drifted",
            assignments=[
                {"user_id": 8, "display_name": "Benno Beispiel", "kind": "shared", "valid_from": "2026-12-01T08:00:00Z"},
                {"user_id": 9, "display_name": "Carla Beispiel", "kind": "shared", "valid_from": "2026-12-01T08:00:00Z"},
            ],
        ),
        _item(
            device_id=SOUTH, serial="SM-400", label="Sprechzimmer Süd", newly_detected=False,
            assignment_kind="personal", sync_status="in_sync",
            assignments=[{"user_id": 7, "display_name": "Anna Beispiel", "kind": "personal", "valid_from": "2026-12-01T08:00:00Z"}],
            reported_author="CD", assigned_author="AB", author_mismatch=True,
        ),
    ]


def _detail(device_id: str) -> dict:
    row = next(item for item in _devices() if item["device_id"] == device_id)
    row = dict(row)
    row["jobs"] = [{
        "job_id": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "device_id": device_id,
        "kind": "apply_settings", "status": "FAILED" if device_id == SHARED else "DONE",
        "created_at": "2026-12-04T09:40:00Z", "finished_at": "2026-12-04T09:41:00Z",
        "result": {"outcome": "failed" if device_id == SHARED else "applied"},
    }]
    row["state_history"] = []
    row["assignment_history"] = row["assignments"]
    return row


def _install(page, captured: list) -> None:
    accounts = [
        {"id": 7, "username": "anna", "name": "Anna Beispiel", "status": "active"},
        {"id": 8, "username": "bn", "name": "Benno Beispiel", "status": "active"},
        {"id": 10, "username": "weg", "name": "Gesperrt Beispiel", "status": "disabled"},
        {"id": 11, "username": "dm", "name": LONG_NAME, "status": "active"},
    ]
    changes = {}

    def users(route):
        route.fulfill(status=200, content_type="application/json", body=json.dumps({
            "users": accounts, "pagination": {"page": 1, "per_page": 15, "total": len(accounts), "total_pages": 1},
        }))

    def devices(route):
        path = route.request.url.split("?", 1)[0]
        method = route.request.method
        if path.endswith("/admin/clinic/devices"):
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "items": [item | changes.get(item["device_id"], {}) for item in _devices()],
                "count": 4, "read_only": False,
            }))
            return
        if path.endswith("/assignments") and method == "PUT":
            device_id = path.split("/")[-2]
            payload = json.loads(route.request.post_data or "{}")
            captured.append(payload)
            rows = [
                {"user_id": user_id, "display_name": next(row["name"] for row in accounts if row["id"] == user_id),
                 "kind": payload["kind"], "valid_from": "2026-12-04T09:45:00Z"}
                for user_id in payload["user_ids"]
            ]
            changes[device_id] = {"assignment_kind": payload["kind"], "assignments": rows}
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "device_id": device_id, "kind": payload["kind"], "assignments": rows,
            }))
            return
        if "/admin/clinic/devices/" in path and method == "GET":
            device_id = path.rstrip("/").rsplit("/", 1)[-1]
            route.fulfill(status=200, content_type="application/json", body=json.dumps(
                _detail(device_id) | changes.get(device_id, {}),
            ))
            return
        route.fulfill(status=404, content_type="application/json", body=json.dumps({"error": "not_found", "code": "not_found"}))

    page.route("**/admin/users**", users)
    page.route("**/api/admin/clinic/devices**", devices)


def _shot(page, name: str) -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SHOTS / name), full_page=True, animations="disabled")


def _detail_shots(browser, storage, app_base):
    context = browser.new_context(
        storage_state=storage, viewport={"width": 390, "height": 844}, has_touch=True, locale="de-CH",
    )
    # Keep the desktop form mounted in this layout fixture. CSS still sees the real viewport and touch.
    context.add_init_script("""(() => {
        localStorage.setItem('darkMode', 'false');
        const matchMedia = window.matchMedia.bind(window);
        window.matchMedia = (query) => matchMedia(
            ['(width < 768px)', '(pointer: coarse)'].includes(query) ? '(width: 0px)' : query
        );
    })();""")
    try:
        page = context.new_page()
        _install(page, [])
        page.goto(app_base + "/admin#/diktiergeraete")
        page.get_by_role("button", name="Sprechzimmer Nord").click()
        page.get_by_test_id("device-kind").select_option("shared")
        page.get_by_role("searchbox", name="Person suchen").fill("denise")
        page.get_by_role("combobox", name="Person", exact=True).select_option(label=LONG_NAME)
        add = page.get_by_role("button", name="Hinzufügen", exact=True)
        assert add.bounding_box()["height"] >= 48
        add.click()
        for width, height, font in [(390, 844, 100), (390, 844, 200), (320, 640, 100)]:
            page.set_viewport_size({"width": width, "height": height})
            page.evaluate("(font) => { document.documentElement.style.fontSize = font + '%'; }", font)
            suffix = f"{width}x{height}-font{font}"
            for tab, label in [("assign", "zuordnung"), ("settings", "einstellungen")]:
                page.get_by_test_id(f"device-tab-{tab}").click()
                page.get_by_role("region", name=label.capitalize(), exact=True).evaluate(
                    "(el) => el.scrollIntoView({block: 'start'})",
                )
                overflow = support.horizontal_overflow(page)
                assert not (overflow["document"] or overflow["body"]), overflow
                _shot(page, f"devices-{label}-{suffix}.png")
                if width == 320:
                    save = page.get_by_test_id("device-assign-save" if tab == "assign" else "device-profile-save")
                    save.scroll_into_view_if_needed()
                    assert save.bounding_box()["height"] >= 48
                    _shot(page, f"devices-{label}-{suffix}-speichern.png")
    finally:
        context.close()


def test_devices_admin_lists_filters_and_confirms_assignment(app_base):
    from playwright.sync_api import expect, sync_playwright

    captured: list = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            args=["--no-sandbox"],
            executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
        )
        try:
            storage = support.login(browser, app_base, support.ROLES["admin"])
            context = browser.new_context(storage_state=storage, viewport={"width": 1440, "height": 900}, locale="de-CH")
            context.add_init_script("localStorage.setItem('darkMode', 'false')")
            page = context.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            _install(page, captured)
            page.goto(app_base + "/admin#/diktiergeraete")
            expect(page.get_by_role("heading", name="Diktiergeräte")).to_be_visible(timeout=30000)
            expect(page.get_by_text("Neu erkannt")).to_be_visible()
            expect(page.get_by_text("Noch niemand zugeordnet")).to_be_visible()
            expect(page.get_by_text("Geteilt (2 Personen)")).to_be_visible()
            expect(page.get_by_text("Stimmt überein").first).to_be_visible()
            expect(page.get_by_text("PIN")).to_have_count(0)
            page.get_by_test_id("device-deviations").click()
            expect(page.get_by_text("Gruppenraum")).to_be_visible()
            expect(page.get_by_text("Sprechzimmer Nord")).to_have_count(0)
            page.get_by_test_id("device-search").fill("kein-treffer")
            expect(page.get_by_test_id("device-filter-empty")).to_be_visible()
            page.get_by_test_id("device-reset").click()
            expect(page.get_by_text("Sprechzimmer Nord")).to_be_visible()
            page.get_by_role("button", name="Sprechzimmer Süd").click()
            expect(page.get_by_test_id("device-author-mismatch")).to_contain_text("Das Gerät meldet «CD»")
            expect(page.get_by_test_id("device-author-mismatch")).to_contain_text("Zugeordnet ist «AB»")
            _shot(page, "devices-assign-1440.png")
            page.get_by_test_id("device-back").click()
            page.get_by_role("button", name="Sprechzimmer Nord").click()
            expect(page.get_by_text("Die Zuordnung gibt keine zusätzlichen Rechte.")).to_be_visible()
            selected = page.get_by_role("list", name="Ausgewählt")
            expect(selected.get_by_text("Anna Beispiel")).to_be_visible()
            search = page.get_by_role("searchbox", name="Person suchen")
            choice = page.get_by_role("combobox", name="Person", exact=True)
            search.fill("bn")
            expect(page.get_by_text("Keine passende Person gefunden.")).to_be_visible()
            expect(selected.get_by_text("Anna Beispiel")).to_be_visible()
            search.fill("  BENNO ")
            expect(choice.get_by_role("option", name="Benno Beispiel")).to_have_count(1)
            expect(choice.get_by_role("option", name="Gesperrt Beispiel")).to_have_count(0)
            choice.select_option(label="Benno Beispiel")
            select_button = page.get_by_role("button", name="Auswählen", exact=True)
            assert select_button.bounding_box()["height"] >= 44
            select_button.press("Enter")
            expect(search).to_be_focused()
            expect(selected.get_by_text("Benno Beispiel")).to_be_visible()
            expect(selected.get_by_text("Anna Beispiel")).to_have_count(0)
            _shot(page, "devices-personenwahl-1440-hell.png")
            page.get_by_test_id("device-assign-save").click()
            dialog = page.get_by_test_id("device-dialog")
            expect(dialog).to_be_visible()
            expect(dialog).to_contain_text("keine zusätzlichen Rechte")
            expect(dialog).to_contain_text("Benno Beispiel")
            # No field in this harmless save dialog: the focus starts on its main action
            expect(dialog.get_by_test_id("device-dialog-confirm")).to_be_focused()
            _shot(page, "devices-zuordnung-dialog-1440.png")
            dialog.get_by_test_id("device-dialog-cancel").click()
            expect(dialog).to_be_hidden()
            assert captured == []
            page.get_by_test_id("device-rename").click()
            expect(dialog.get_by_test_id("device-label")).to_be_focused()
            _shot(page, "devices-bezeichnung-dialog-1440.png")
            page.keyboard.press("Escape")
            expect(dialog).to_be_hidden()
            page.get_by_test_id("device-tab-history").click()
            expect(page.get_by_test_id("device-job")).to_contain_text("übertragen")
            page.get_by_test_id("device-tab-settings").click()
            expect(page.get_by_text("Gerätesoftware")).to_be_visible()
            expect(page.get_by_role("button", name="Einstellungen übertragen")).to_have_count(0)
            _shot(page, "devices-detail-1440.png")
            expect(page.get_by_text("Verschlüsselung: aus", exact=True)).to_be_visible()
            expect(page.get_by_text("Gerät: Ein", exact=True)).to_be_visible()
            expect(page.get_by_text("Gespeicherte Vorgabe: Ein", exact=True)).to_be_visible()
            expect(page.get_by_role("button", name="Verschlüsselung", exact=False)).to_have_count(0)
            expect(page.get_by_text("Noch kein Kennwort hinterlegt.", exact=False)).to_have_count(0)
            expect(page.get_by_test_id("device-minutes")).to_be_visible()
            page.get_by_test_id("device-profile-save").scroll_into_view_if_needed()
            _shot(page, "devices-detail-settings-1440.png")

            page.get_by_test_id("device-tab-assign").click()
            page.get_by_test_id("device-kind").select_option("shared")
            search.fill("denise")
            choice.select_option(label=LONG_NAME)
            page.get_by_role("button", name="Hinzufügen", exact=True).click()
            expect(selected.get_by_text("Benno Beispiel")).to_be_visible()
            expect(selected.get_by_text(LONG_NAME)).to_be_visible()
            selected.get_by_role("button", name="Benno Beispiel entfernen").click()
            expect(search).to_be_focused()
            expect(selected.get_by_text("Benno Beispiel")).to_have_count(0)
            search.fill("anna")
            choice.select_option(label="Anna Beispiel")
            page.get_by_role("button", name="Hinzufügen", exact=True).click()
            expect(selected.get_by_text(LONG_NAME)).to_be_visible()
            expect(selected.get_by_text("Anna Beispiel")).to_be_visible()
            page.get_by_test_id("device-assign-save").click()
            expect(dialog).to_contain_text("diese 2 Personen")
            dialog.get_by_test_id("device-dialog-confirm").click()
            expect(page.get_by_text("Die Zuordnung ist gespeichert.")).to_be_visible()
            expect(selected.get_by_text(LONG_NAME)).to_be_visible()
            expect(selected.get_by_text("Anna Beispiel")).to_be_visible()
            assert captured == [{"kind": "shared", "user_ids": [11, 7]}]

            page.get_by_test_id("device-back").click()
            expect(page.get_by_test_id("device-search")).to_have_value("")
            overflow = support.horizontal_overflow(page)
            assert not (overflow["document"] or overflow["body"]), overflow
            _shot(page, "devices-1440.png")

            page.set_viewport_size({"width": 320, "height": 640})
            expect(page.get_by_text("Diese Seite ist nur am Computer verfügbar.")).to_be_visible()
            overflow = support.horizontal_overflow(page)
            assert not (overflow["document"] or overflow["body"]), overflow
            _shot(page, "devices-320.png")

            page.set_viewport_size({"width": 390, "height": 844})
            page.evaluate("() => { document.documentElement.style.fontSize = '200%'; }")
            overflow = support.horizontal_overflow(page)
            assert not (overflow["document"] or overflow["body"]), overflow
            page.get_by_role("link", name="Zur Aufnahme").scroll_into_view_if_needed()
            expect(page.get_by_role("link", name="Zur Aufnahme")).to_be_visible()
            _shot(page, "devices-390-font200.png")
            page.evaluate("() => { document.documentElement.style.fontSize = ''; }")
            _shot(page, "devices-390.png")
            assert not errors, errors
            context.close()

            phone = browser.new_context(
                storage_state=storage, viewport={"width": 390, "height": 844},
                has_touch=True, is_mobile=True, locale="de-CH",
            )
            hint = phone.new_page()
            _install(hint, [])
            hint.goto(app_base + "/admin#/diktiergeraete")
            expect(hint.get_by_text("Diese Seite ist nur am Computer verfügbar.")).to_be_visible(timeout=30000)
            overflow = support.horizontal_overflow(hint)
            assert not (overflow["document"] or overflow["body"]), overflow
            _shot(hint, "devices-390-touch-hint.png")
            phone.close()

            dark = browser.new_context(
                storage_state=storage, viewport={"width": 1440, "height": 900},
                locale="de-CH", color_scheme="dark",
            )
            dark.add_init_script("localStorage.setItem('darkMode', 'true')")
            night = dark.new_page()
            _install(night, [])
            night.goto(app_base + "/admin#/diktiergeraete")
            expect(night.get_by_role("heading", name="Diktiergeräte")).to_be_visible(timeout=30000)
            _shot(night, "devices-1440-dark.png")
            night.get_by_role("button", name="Sprechzimmer Süd").click()
            expect(night.get_by_test_id("device-author-mismatch")).to_be_visible()
            night.get_by_role("searchbox", name="Person suchen").fill("benno")
            night.get_by_role("combobox", name="Person", exact=True).select_option(label="Benno Beispiel")
            night.get_by_role("button", name="Auswählen", exact=True).click()
            expect(night.get_by_role("list", name="Ausgewählt").get_by_text("Benno Beispiel")).to_be_visible()
            _shot(night, "devices-assign-1440-dark.png")
            night.get_by_test_id("device-back").click()
            night.get_by_role("button", name="Sprechzimmer Nord").click()
            night.get_by_test_id("device-tab-settings").click()
            expect(night.get_by_text("Gerätesoftware")).to_be_visible()
            expect(night.get_by_text("Verschlüsselung: aus", exact=True)).to_be_visible()
            _shot(night, "devices-detail-1440-dark.png")
            dark.close()

            _detail_shots(browser, storage, app_base)
        finally:
            browser.close()
