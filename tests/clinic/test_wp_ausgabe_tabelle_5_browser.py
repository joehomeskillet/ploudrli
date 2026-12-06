"""Ausgabe format table: all five targets visible without an inner table scroll."""

from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

import test_wp_mount_correction as mount
from src.clinic.models import ClinicDictation
from src.clinic.revisions import current_revision
from src.database import db
from test_wp_v8_130_release_browser import _open_output
from test_wp_v8_output_browser import AUTHOR, FORMATS, _release_dictation, output_scene

SHOTS = Path(__file__).resolve().parents[2] / '.wp' / 'shots'
VIEWPORTS = (
    ('1440x900', {'width': 1440, 'height': 900}),
    ('1280x720', {'width': 1280, 'height': 720}),
)


def _table_metrics(wrap):
    return wrap.evaluate('''el => ({
        scrollHeight: el.scrollHeight,
        clientHeight: el.clientHeight,
        overflowY: getComputedStyle(el).overflowY,
        maxHeight: getComputedStyle(el).maxHeight,
    })''')


def _shot(page, name: str) -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SHOTS / name), full_page=False, animations='disabled')


@pytest.mark.parametrize('label,size', VIEWPORTS, ids=[v[0] for v in VIEWPORTS])
def test_output_format_table_has_no_inner_scroll(output_scene, label, size):
    base, did, inspector = output_scene
    with inspector.app_context():
        dic = db.session.get(ClinicDictation, did)
        assert dic is not None
        _release_dictation(dic, current_revision(dic))

    with sync_playwright() as playwright:
        browser = mount._launch(playwright)
        try:
            page = mount._login(browser, base, AUTHOR)
            page.set_viewport_size(size)
            page.evaluate('window.showSaveFilePicker = undefined')
            output = _open_output(page, did)
            expect(output.locator('[data-target]')).to_have_count(len(FORMATS))
            wrap = output.get_by_test_id('output-targets-table')
            expect(wrap).to_be_visible()
            last = output.locator('[data-target=mht]')
            expect(last.get_by_role('button', name='Ausgabe starten')).to_be_visible()

            # Product rule: no inner table scroll (page may scroll as a whole).
            product = _table_metrics(wrap)
            assert product['overflowY'] == 'visible', product
            assert product['scrollHeight'] <= product['clientHeight'] + 1, product

            # Document the failure mode from the package screenshots: overflow:auto
            # plus a height cap clips the last row behind an inner scrollbar.
            page.add_style_tag(content=(
                '.v8-ui .clinic-output-view .table-wrap{'
                'overflow:auto!important;max-height:12rem!important}'
            ))
            before = _table_metrics(wrap)
            assert before['scrollHeight'] > before['clientHeight'] + 1, before
            _shot(page, f'ausgabe-before-{label}.png')

            # Restore the product rule and capture the fixed state.
            page.add_style_tag(content=(
                '.v8-ui .clinic-output-view .table-wrap{'
                'overflow:visible!important;max-height:none!important}'
            ))
            after = _table_metrics(wrap)
            assert after['overflowY'] == 'visible', after
            assert after['scrollHeight'] <= after['clientHeight'] + 1, after
            last.scroll_into_view_if_needed()
            expect(last.get_by_role('button', name='Ausgabe starten')).to_be_visible()
            _shot(page, f'ausgabe-after-{label}.png')
            assert not page.js_errors, page.js_errors
        finally:
            browser.close()
