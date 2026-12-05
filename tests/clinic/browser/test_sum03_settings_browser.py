"""Synthetic V8 browser proof for personal summary templates against the real preferences API."""

import os
from pathlib import Path

import pytest
from playwright.sync_api import expect

from v8_browser_support import ROLES, SERVER, login, serve_app, theme_context_options, theme_init_script


@pytest.fixture(scope='module')
def summary_app(tmp_path_factory, browser):
    with serve_app(tmp_path_factory.mktemp('sum03'), SERVER) as base:
        yield base, login(browser, base, ROLES['author'])


@pytest.mark.parametrize('theme', ('light', 'dark'))
@pytest.mark.parametrize('width,height', ((1440, 900), (1280, 720), (390, 844)))
def test_summary_template_settings(browser, summary_app, tmp_path, theme, width, height):
    base, state = summary_app
    mobile = width == 390
    artifacts = Path(os.environ.get('SUM03_ARTIFACTS', str(tmp_path)))
    artifacts.mkdir(parents=True, exist_ok=True)
    context = browser.new_context(storage_state=state, viewport={'width': width, 'height': height}, has_touch=mobile,
                                  **theme_context_options(theme))
    context.add_init_script(theme_init_script(theme))
    try:
        page = context.new_page()
        url = base + '/#/einstellungen'
        if mobile:
            page.goto(url)
            expect(page.get_by_role('heading', name='Diese Seite ist nur am Computer verfügbar.')).to_be_visible()
            # Keep the product's recorder-only policy; render the settings component at touch width for visual QA.
            page.add_init_script('''
                const matchMedia = window.matchMedia.bind(window);
                window.matchMedia = (query) => matchMedia(
                    ['(width < 768px)', '(pointer: coarse)'].includes(query) ? '(width < 0px)' : query);
            ''')
            page.reload()
        else:
            page.goto(url)
        card = page.get_by_role('region', name='Meine Zusammenfassungen')
        toggle = page.get_by_test_id('settings-toggle-summaries')
        panel = card.get_by_test_id('summary-template-settings')
        save = panel.get_by_role('button', name='Speichern', exact=True)
        reset = panel.get_by_role('button', name='Klinik-Vorlage verwenden')
        picker = panel.get_by_label('Art der Aufnahme')

        def capture(name):
            stem = artifacts / f'sum03-{name}-{width}x{height}-{theme}'
            assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1')
            assert page.locator('html').evaluate("root => root.classList.contains('dark')") == (theme == 'dark')
            card.scroll_into_view_if_needed()
            page.screenshot(path=stem.with_suffix('.png'), animations='disabled')
            html = card.evaluate('''card => {
                const root = document.documentElement.cloneNode(true);
                root.querySelectorAll('script, meta, link:not([rel="stylesheet"])').forEach(node => node.remove());
                root.querySelectorAll('link[href^="/static/"]').forEach(link => {
                    link.href = '../..' + link.getAttribute('href');
                });
                const view = card.closest('.clinic-settings-view').cloneNode(false);
                view.classList.add('v8-ui');
                const copy = card.cloneNode(true);
                const select = card.querySelector('select');
                copy.querySelectorAll('option').forEach((option, index) => {
                    option.toggleAttribute('selected', index === select.selectedIndex);
                });
                copy.querySelector('textarea').textContent = card.querySelector('textarea').value;
                view.append(copy);
                root.querySelector('body').replaceChildren(view);
                return '<!doctype html>' + root.outerHTML;
            }''')
            stem.with_suffix('.html').write_text(html, encoding='utf-8')

        expect(card).to_contain_text('Sie verwenden die Klinik-Vorlagen.')
        expect(panel).to_be_hidden()
        toggle.focus()
        page.keyboard.press('Enter')
        picker.select_option('notiz')
        note = panel.get_by_label('Vorlage für Eigene Notizen')
        expect(note).to_be_visible()
        global_note = note.input_value()
        assert 'Gedanken' in global_note
        assert all(button.bounding_box()['height'] >= 48 for button in (toggle, save, reset))
        expect(reset).to_be_disabled()
        capture('empty')

        note.fill('### Synthetische Merkliste\n### Nächster Schritt')
        save.click()
        expect(panel.get_by_role('status')).to_have_text('Eigene Vorlage gespeichert.')
        expect(card).to_contain_text('Eigene Vorlage für: Eigene Notizen')
        page.reload()
        expect(card).to_contain_text('Eigene Vorlage für: Eigene Notizen')
        toggle.click()
        picker.select_option('notiz')
        expect(note).to_have_value('### Synthetische Merkliste\n### Nächster Schritt')
        capture('rows')
        picker.select_option('bericht')
        expect(panel.get_by_text('Berichte, die ans Sekretariat gehen, verwenden immer die Klinik-Vorlage.')).to_be_visible()
        picker.select_option('notiz')
        # The question is the app's own dialog (dialog standard, owner 2026-12-04), no longer the browser's confirm()
        question = page.locator('dialog[data-app-dialog]')
        reset.click()
        question.locator('[data-app-dialog-cancel]').click()
        expect(question).to_have_count(0)
        expect(reset).to_be_enabled()
        reset.click()
        question.locator('[data-app-dialog-confirm]').click()
        expect(question).to_have_count(0)
        expect(note).to_have_value(global_note)
        expect(panel.get_by_role('status')).to_have_text('Sie verwenden wieder die Klinik-Vorlage.')
        expect(card).to_contain_text('Sie verwenden die Klinik-Vorlagen.')
        # The section is a modal dialog (owner 2026-12-04): close it before opening the next one.
        card.get_by_role('button', name='Schliessen', exact=True).click()
        expect(panel).to_be_hidden()
        page.get_by_test_id('settings-toggle-shortcuts').click()
        expect(panel).to_be_hidden()
    finally:
        context.close()
