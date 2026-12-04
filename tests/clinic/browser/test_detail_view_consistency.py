"""FX-DETAIL-VIEW: two own reports in the same workflow state get the same detail view with tabs.

Persona run 2026-12-04 (b6, f1-02/f1-07): a report sent with a stored Versandziel opened a shorter view
without tabs and without a way to create the document; a report in the same state without a stored
Versandziel (older data or device import) opened the full view. Synthetic accounts and data only.
"""

import os
from pathlib import Path

import pytest
from playwright.sync_api import expect

import v8_browser_support as support

TABS = ['Diktatdetails', 'Prüfen und Freigeben', 'Ausgabe', 'Verarbeitung', 'Verlauf']


@pytest.fixture(scope='module')
def same_state_app(browser, tmp_path_factory):
    seed = '''
    def report(title, routed):
        rec = Recording(user_id=author.id, title=title, status="COMPLETED", original_filename="s.wav")
        db.session.add(rec)
        db.session.flush()
        item = ClinicDictation(recording_id=rec.id, author_user_id=author.id, pool_id=pool.id, version_counter=0,
                               configured_recording_type="bericht")
        db.session.add(item)
        db.session.flush()
        source = ClinicOriginal(dictation_id=item.id, content_hash="d" * 64, size_bytes=1000,
                                storage_key="orig/" + uuid.uuid4().hex, receipt="stored", origin_ref="device:synthetic")
        db.session.add(source)
        db.session.flush()
        add_asr_revision(item, source, "Synthetischer Bericht zur Detailansicht.", "model:synthetic")
        init_audio_revision(item, source, 4000)
        target = json.dumps(dict(mode="staff_pool", target_ids=[staff.id], recipient_user_ids=[typist.id],
                                 default_version=1)) if routed else None
        db.session.add(workflow.ClinicWorkflowDictation(
            id=item.id, author_user_id=author.id, pool_id=pool.id, status=workflow.TO_CORRECT,
            audio_seconds=4, routing_target_json=target))

    report("Synthetisch gesendet", True)
    report("Synthetisch ohne Versandziel", False)
    db.session.commit()
'''
    with support.serve_app(tmp_path_factory.mktemp('detail_view'),
                           support.SERVER.replace('server = make_server', seed + 'server = make_server')) as base:
        yield base, support.login(browser, base, support.ROLES['author'])


def _capture(page, stem):
    if not (directory := os.getenv('FX_DETAIL_SHOTS')):
        return
    out = Path(directory).resolve()
    out.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=out / f'{stem}.png', animations='disabled', caret='hide', full_page=True)


def _row(page, title):
    return page.get_by_test_id('open-link').filter(has=page.get_by_text(title, exact=True))


def _tab_labels(page):
    return page.get_by_test_id('clinic-dictation-nav').get_by_role('button').all_inner_texts()


@pytest.mark.parametrize('theme', support.THEMES)
def test_same_state_reports_share_the_tabbed_detail_view(browser, same_state_app, theme):
    base, state = same_state_app
    with browser.new_context(**support.recorder_context_options('1440x900'), storage_state=state,
                             service_workers='block', **support.theme_context_options(theme)) as context:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        writes = []
        page.on('request', lambda req: writes.append(req.url) if '/leases' in req.url and req.method != 'GET' else None)

        # Sent with a stored Versandziel: reading view, tabs, a reason and a visible way to the full view.
        support._show_recordings(page, base)
        sent = _row(page, 'Synthetisch gesendet')
        dictation = sent.get_attribute('data-id')
        lease_path = base + f'/api/clinic/v1/dictations/{dictation}/leases'
        assert page.request.get(lease_path).json()['held'] is False
        sent.click()
        details = page.get_by_test_id('clinic-detail-view')
        expect(page).to_have_url(base + '/#/diktat/details')
        expect(details.get_by_test_id('detail-report-text')).to_contain_text('Synthetischer Bericht zur Detailansicht.')
        expect(page.get_by_test_id('clinic-dictation-nav')).to_be_visible()
        assert _tab_labels(page) == TABS
        expect(page.get_by_test_id('clinic-dictation-link-detail')).to_have_attribute('aria-current', 'page')
        note = details.get_by_test_id('sent-report-note')
        expect(note).to_have_text('Bereits gesendet: Das Dokument erstellt das Sekretariat.')
        full = details.get_by_role('button', name='Selbst bearbeiten', exact=True)
        expect(full).to_be_visible()
        expect(full).to_have_attribute('aria-describedby', 'cdv-sent-note')
        assert full.bounding_box()['height'] >= 44
        expect(details.get_by_role('button', name='Diktatdetails', exact=True)).to_have_count(0)
        expect(details.get_by_test_id('open-editor')).to_have_count(0)
        assert not support.horizontal_overflow(page)['document']
        _capture(page, f'fx-sent-reading-1440x900-{theme}')

        full.click()
        expect(note).to_have_count(0)
        expect(details.get_by_test_id('detail-report-text')).to_have_count(0)
        editor_button = details.get_by_test_id('open-editor')
        expect(editor_button).to_be_enabled()
        expect(editor_button).to_be_focused()
        expect(details.get_by_test_id('actions')).to_be_visible()
        expect(details.get_by_test_id('document-fill')).to_be_visible()
        assert _tab_labels(page) == TABS
        assert not support.horizontal_overflow(page)['document']
        assert page.request.get(lease_path).json()['held'] is False
        assert not writes
        _capture(page, f'fx-sent-full-1440x900-{theme}')
        page.get_by_test_id('clinic-dictation-back').click()

        # Same state without a stored Versandziel: the same tabs and the same full view of the dictation.
        other = _row(page, 'Synthetisch ohne Versandziel')
        expect(other).to_be_visible()
        other.click()
        expect(page.get_by_test_id('clinic-correction-view')).to_be_visible()
        page.get_by_test_id('clinic-dictation-link-detail').click()
        expect(page).to_have_url(base + '/#/diktat/details')
        expect(details.get_by_test_id('actions')).to_be_visible()
        expect(details.get_by_test_id('sent-report-note')).to_have_count(0)
        expect(details.get_by_test_id('document-fill')).to_be_visible()
        assert _tab_labels(page) == TABS
        assert not support.horizontal_overflow(page)['document']
        _capture(page, f'fx-unrouted-full-1440x900-{theme}')
        page.get_by_test_id('clinic-dictation-back').click()
        page.get_by_test_id('clinic-correction-back').click()
        expect(page.get_by_test_id('clinic-recordings-view')).to_be_visible()


@pytest.mark.parametrize('size,font', (('390x844', 100), ('390x844', 200), ('320x640', 100)))
def test_detail_route_on_a_phone_shows_the_desktop_hint(browser, same_state_app, size, font):
    base, state = same_state_app
    width, height = (int(part) for part in size.split('x'))
    for theme in support.THEMES:
        with browser.new_context(viewport={'width': width, 'height': height}, has_touch=True, is_mobile=True,
                                 storage_state=state, service_workers='block',
                                 **support.theme_context_options(theme)) as context:
            context.add_init_script(support.theme_init_script(theme))
            page = context.new_page()
            support._open_shell_view(page, base, '#/diktat/details')
            if font != 100:
                page.add_style_tag(content=f'html {{ font-size: {font}% !important; }}')
            expect(page.get_by_role('heading', name='Diese Seite ist nur am Computer verfügbar.')).to_be_visible()
            expect(page.get_by_test_id('clinic-dictation-nav')).to_have_count(0)
            assert not support.horizontal_overflow(page)['document']
            _capture(page, f'fx-details-{size}-{font}pct-{theme}')


def test_sent_report_full_view_opens_the_editor(browser, same_state_app):
    base, state = same_state_app
    with browser.new_context(**support.recorder_context_options('1440x900'), storage_state=state,
                             service_workers='block') as context:
        page = context.new_page()
        support._show_recordings(page, base)
        _row(page, 'Synthetisch gesendet').click()
        details = page.get_by_test_id('clinic-detail-view')
        details.get_by_role('button', name='Selbst bearbeiten', exact=True).click()
        details.get_by_test_id('open-editor').click()
        editor = page.get_by_test_id('clinic-correction-view')
        expect(editor).to_be_visible()
        expect(editor.get_by_test_id('text')).to_have_value('Synthetischer Bericht zur Detailansicht.')
        page.get_by_test_id('clinic-correction-back').click()
        expect(page.get_by_test_id('clinic-recordings-view')).to_be_visible()
