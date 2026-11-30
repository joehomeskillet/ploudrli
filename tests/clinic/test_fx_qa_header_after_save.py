"""Schreibplatz header without a list row (FX-QA-HEADER, QA-01 finding 2).

Right after a «Bericht» is saved, the recorder opens the Schreibplatz without a row of Aufnahmen or
Arbeitsliste, so the shell has no row context for «Diktiert von» and «Schreibdienst». The header then
showed «Nicht angegeben» although the dictation has both. A direct link to the editor takes the same
path (no row context). The editor now reads both names from the dictation detail.

Real Flask app in a child process, throwaway SQLite database and the synthetic users of the w213
mount test (no patient data); headless Chromium. Needs Playwright with its Chromium, the gitignored
static/vendor and a built static/css/tailwind.css.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

_spec = importlib.util.spec_from_file_location("clinic_mount_correction_fixtures_fx_qa_header",
                                               ROOT / "tests/clinic/test_wp_mount_correction.py")
_mc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mc)
live_server = _mc.live_server


@pytest.mark.parametrize("width,height", [(1440, 900), (1280, 720)])
def test_header_names_come_from_the_detail_without_a_list_row(live_server, width, height):
    from playwright.sync_api import expect, sync_playwright

    base, dictation = live_server
    with sync_playwright() as p:
        browser = _mc._launch(p)
        try:
            page = _mc._login(browser, base, _mc.TYPIST)
            page.set_viewport_size({"width": width, "height": height})
            page.goto(base + "/#/diktat/" + dictation)
            view = page.get_by_test_id("clinic-correction-view")
            view.wait_for(state="visible", timeout=30000)
            expect(view.locator("dd[data-dictator-name]")).to_have_text("u213")
            expect(view.locator("dd[data-pool-name]")).to_have_text("Schreibdienst 213")
            assert "Nicht angegeben" not in view.inner_text()
            assert not page.js_errors, page.js_errors
        finally:
            browser.close()
