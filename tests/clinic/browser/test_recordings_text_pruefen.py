"""UX-31 with the real clinic list, editor, and a synthetic V8 database."""

import os
import re
from pathlib import Path

import pytest
from playwright.sync_api import expect

import v8_browser_support as support


def _serve_recordings(tmp_path):
    seed = '''
    for title, kind, status, resume in (
        ("Persönliche Testnotiz", "notiz", workflow.DRAFT, None),
        ("Text wird geschrieben", "bericht", workflow.IN_PROGRESS, workflow.TO_WRITE),
        ("Text wird geprüft", "bericht", workflow.IN_PROGRESS, workflow.TO_CORRECT),
        ("Text wartet auf Prüfung", "bericht", workflow.TO_CORRECT, None),
    ):
        rec = Recording(user_id=author.id, title=title, status="COMPLETED", original_filename="s.wav")
        db.session.add(rec)
        db.session.flush()
        item = ClinicDictation(recording_id=rec.id, author_user_id=author.id, pool_id=pool.id,
                               configured_recording_type=kind)
        db.session.add(item)
        db.session.flush()
        if workflow.TO_CORRECT in (status, resume):
            original = ClinicOriginal(dictation_id=item.id, content_hash="p" * 64, size_bytes=1000,
                                      storage_key="orig/" + uuid.uuid4().hex, receipt="stored",
                                      origin_ref="device:ux31-synthetic")
            db.session.add(original)
            db.session.flush()
            add_asr_revision(item, original, "Synthetischer Text zur Prüfung.", "model:synthetic")
        db.session.add(workflow.ClinicWorkflowDictation(
            id=item.id, author_user_id=author.id, pool_id=pool.id, status=status, resume_status=resume))
    db.session.commit()
'''
    source = support.SERVER.replace('server = make_server', seed + 'server = make_server')
    return support.serve_app(tmp_path, source)


@pytest.fixture(scope="module")
def app_base(tmp_path_factory):
    with _serve_recordings(tmp_path_factory.mktemp('ux31')) as base:
        yield base


@pytest.mark.parametrize('title', ('Text wird geprüft', 'Text wartet auf Prüfung'))
def test_text_pruefen_keyboard_and_details(browser, app_base, role_states, title):
    context = browser.new_context(storage_state=role_states['author'], viewport={'width': 1440, 'height': 900})
    try:
        page = context.new_page()
        support._show_recordings(page, app_base)
        records = page.get_by_test_id('clinic-recordings-view')
        response = page.request.get(app_base + '/api/clinic/v1/recordings')
        assert response.ok
        assert {item['own_title'] for item in response.json()['items'] if item.get('viewer_can_correct')} == {
            'Text wird geprüft', 'Text wartet auf Prüfung',
        }
        expect(records.get_by_role('button', name='Text prüfen', exact=True)).to_have_count(0)
        expect(records.locator('[data-row-action="correction"], [data-row-action="details"]')).to_have_count(0)
        card = records.locator('.cl-reference-row').filter(has=page.get_by_text(title, exact=True))
        row = card.get_by_role('button', name=re.compile(f'^{re.escape(title)},'))
        expect(row).to_be_visible()
        dictation = row.get_attribute('data-id')
        row.press('Tab')
        page.keyboard.press('Shift+Tab')
        expect(row).to_be_focused()
        assert row.evaluate(
            "button => button.matches(':focus-visible') && getComputedStyle(button).outlineStyle !== 'none'"
        )
        assert row.evaluate('(button) => button.getBoundingClientRect().height') >= 48
        page.keyboard.press('Enter')
        expect(page).to_have_url(app_base + f'/#/diktat/{dictation}')
        editor = page.get_by_test_id('clinic-correction-view')
        expect(editor).to_have_attribute('data-open-mode', 'correction')
        text = editor.get_by_test_id('text')
        expect(text).to_be_visible()
        expect(text).to_have_value('Synthetischer Text zur Prüfung.')
        assert page.evaluate('history.state.dictationId') == dictation
        correction = page.request.get(app_base + f'/api/clinic/v1/dictations/{dictation}/correction')
        assert correction.ok and correction.json()['text'] == 'Synthetischer Text zur Prüfung.'
        page.get_by_test_id('clinic-dictation-link-detail').click()
        expect(page).to_have_url(app_base + '/#/diktat/details')
        expect(page.get_by_test_id('clinic-detail-view')).to_be_visible()
        assert page.evaluate('history.state.dictationId') == dictation
        expect(page.get_by_test_id('full-dictation-id')).to_have_count(0)
        page.get_by_test_id('clinic-dictation-back').click()
        page.get_by_test_id('clinic-correction-back').click()
        expect(records).to_be_visible()
        # The technical identifier remains covered in a real administrator context.
        with browser.new_context(storage_state=role_states['admin'], viewport={'width': 1440, 'height': 900}) as admin:
            page = admin.new_page()
            records = page.get_by_test_id('clinic-recordings-view')
            support._show_recordings(page, app_base)
            page.locator(f'[data-testid="open-link"][data-id="{dictation}"]').click()
            page.get_by_test_id('clinic-dictation-link-detail').click()
            expect(page).to_have_url(app_base + '/#/diktat/details')
            expect(page.get_by_test_id('clinic-detail-view')).to_be_visible()
            assert page.evaluate('history.state.dictationId') == dictation
            expect(page.get_by_test_id('full-dictation-id')).to_have_text(dictation)
            page.get_by_test_id('clinic-dictation-back').click()
            page.get_by_test_id('clinic-correction-back').click()
            expect(records).to_be_visible()
    finally:
        context.close()


def test_view_only_user_has_no_correction_button(browser, tmp_path):
    # An editor opening the same seed changes its workflow status.
    with _serve_recordings(tmp_path) as app_base:
        _check_view_only_correction(browser, app_base)


def _check_view_only_correction(browser, app_base):
    recordings = app_base + '/api/clinic/v1/recordings'
    with browser.new_context(storage_state=support.login(browser, app_base, support.ROLES['author'])) as author:
        authored = author.request.get(recordings)
        assert authored.ok
        [dictation] = [row['dictation_id'] for row in authored.json()['items']
                       if row['own_title'] == 'Text wartet auf Prüfung']
    context = browser.new_context(storage_state=support.login(browser, app_base, support.ROLES['admin']))
    try:
        page = context.new_page()
        support._show_recordings(page, app_base)
        response = page.request.get(recordings + '?status=zu_korrigieren')
        assert response.ok
        [item] = response.json()['items']
        assert item['dictation_id'] == dictation
        assert item.get('viewer_can_correct') is not True
        row = page.locator(f'[data-id="{item["dictation_id"]}"]')
        expect(row).to_be_visible()
        card = page.locator('.cl-reference-row').filter(has=row)
        expect(card.get_by_role('button', name='Text prüfen', exact=True)).to_have_count(0)
        assert item.get('viewer_can_correct', False) is False
        opener = card.get_by_test_id('open-link')
        expect(card.get_by_role('button')).to_have_count(1)
        expect(opener).to_be_visible()
        opener.press('Enter')
        editor = page.get_by_test_id('clinic-correction-view')
        expect(editor).to_have_attribute('aria-busy', 'false')
        text = editor.get_by_test_id('text')
        expect(text).to_be_visible()
        expect(text).not_to_be_editable()
        expect(page.locator('[data-action="acquire"]')).to_have_count(0)
        details_button = page.get_by_role('navigation', name='Diktat', exact=True).get_by_role(
            'button', name='Diktatdetails', exact=True)
        expect(details_button).to_be_visible()
        details_button.click()
        expect(page).to_have_url(app_base + '/#/diktat/details')
        details = page.get_by_test_id('clinic-detail-view')
        expect(details).to_be_visible()
        identifier = details.get_by_test_id('full-dictation-id')
        expect(identifier).to_be_visible()
        expect(identifier).to_have_text(dictation)
    finally:
        context.close()


@pytest.mark.parametrize('size', (*support.VIEWPORTS, '390x844'))
@pytest.mark.parametrize('theme', support.THEMES)
def test_render_recordings_rows_and_empty(browser, app_base, role_states, size, theme):
    width, height = support.RECORDER_VIEWPORTS[size]
    context = browser.new_context(
        **support.recorder_context_options(size), storage_state=role_states['author'],
        service_workers='block', **support.theme_context_options(theme),
    )
    page = None
    try:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        records = page.get_by_test_id('clinic-recordings-view')
        if width < 768:
            for route, view in (('aufnahmen', 'Aufnahmen'), ('diktat/details', 'Details')):
                support._open_shell_view(page, app_base, '#/' + route)
                expect(page.get_by_role('heading', name='Diese Seite ist nur am Computer verfügbar.')).to_be_visible()
                expect(records).to_have_count(0)
                assert page.get_by_role('link', name='Zur Aufnahme').bounding_box()['height'] >= 48
                assert page.evaluate("document.documentElement.classList.contains('dark')") == (theme == 'dark')
                assert not support.horizontal_overflow(page)['document']
                _capture(page, f'{view.lower()}-{size}-{theme}-hint')
            return

        def mixed_states(route):
            response = route.fetch()
            payload = response.json()
            for item in payload['items']:
                if item.get('own_title') == 'Synthetisch':
                    item.update(own_title='Langer synthetischer Aufnahmetitel zur Kontrolle der Zeilenumbrüche',
                                case_display='F-42', workflow_status='future_status', processing_status='FAILED',
                                text_created=False, original_stored=True,
                                shared_with_staff_pools=[{'name': 'V860'}])
                elif item.get('own_title') == 'Text wird geschrieben':
                    item.update(staff_pools=[], processing_status='RUNNING')
            route.fulfill(response=response, json=payload)

        page.route('**/api/clinic/v1/recordings?**', mixed_states)
        support._show_recordings(page, app_base)
        expect(records.get_by_test_id('open-link')).to_have_count(5)
        assert page.evaluate("document.documentElement.classList.contains('dark')") == (theme == 'dark')
        long_row = records.get_by_test_id('open-link').filter(has_text='Langer synthetischer Aufnahmetitel')
        title = long_row.get_by_test_id('own-title')
        expect(title).to_have_count(1)
        expect(long_row).to_have_accessible_name(re.compile(
            '^Langer synthetischer Aufnahmetitel'))
        expect(long_row).not_to_contain_text('Aufnahmenummer')
        expect(long_row).not_to_contain_text('Fallnummer F-42')
        expect(long_row).to_contain_text('Status unbekannt')
        expect(long_row).not_to_contain_text('Fertiggestellt')
        expect(long_row).not_to_contain_text(long_row.get_attribute('data-id'))
        expect(long_row.get_by_test_id('recording-text-state')).to_have_text('Text konnte nicht erstellt werden')
        expect(long_row.get_by_test_id('original-stored')).to_have_count(0)
        expect(long_row.get_by_test_id('recording-audience')).to_have_count(0)
        expect(long_row).to_have_accessible_description(re.compile('Status unbekannt.*Text konnte nicht erstellt werden'))
        no_team = records.get_by_test_id('open-link').filter(has_text='Text wird geschrieben')
        expect(no_team.locator('[data-cell=pool]')).to_have_text('Kein Sekretariat zugeordnet')
        expect(no_team.get_by_test_id('recording-audience')).to_have_count(0)
        expect(no_team.get_by_test_id('original-stored')).to_have_count(0)
        card = records.locator('.cl-reference-row').filter(has_text='Text wartet auf Prüfung')
        action = card.get_by_test_id('open-link')
        expect(action).to_be_visible()
        action.scroll_into_view_if_needed()
        expect(action).to_be_in_viewport(ratio=1)
        expect(action).to_have_css('transition-duration', '0s')
        for desktop_width in (768, 939, 940, 1199, 1200, 1799, 1800, width):
            page.set_viewport_size({'width': desktop_width, 'height': height})
            layout = long_row.evaluate('(row) => getComputedStyle(row).gridTemplateColumns.split(" ").length')
            assert layout == (5 if desktop_width < 940 else 6), desktop_width
            assert not support.horizontal_overflow(page)['document']
        page.evaluate('window.scrollTo(0, 0)')
        _capture(page, f'aufnahmen-{size}-{theme}-rows')
        long_row.scroll_into_view_if_needed()
        _capture(page, f'aufnahmen-{size}-{theme}-status')

        # The details check needs a seeded dictation without an original: since FX-AUDIO-02 a
        # stored original without audio reads "Audio wird noch vorbereitet", not "keine Wiedergabe".
        no_team.click()
        page.get_by_test_id('clinic-dictation-link-detail').click()
        expect(page.get_by_test_id('full-dictation-id')).to_have_count(0)
        expect(page.get_by_test_id('detail-playback')).to_contain_text('keine Wiedergabe verfügbar')
        expect(page.get_by_text('Stand wird geladen …', exact=True)).to_have_count(0)
        _capture(page, f'details-{size}-{theme}')
        page.get_by_test_id('clinic-dictation-back').click()
        page.get_by_test_id('clinic-correction-back').click()

        records.get_by_test_id('filter-status').select_option('abgenommen')
        expect(records.get_by_test_id('empty-state')).to_be_visible()
        expect(records.get_by_test_id('reset')).to_be_visible()
        _capture(page, f'aufnahmen-{size}-{theme}-empty')
    finally:
        # A mixed_states handler still fetching when the context closes fails with "Request context
        # disposed"; Playwright re-raises that in the next test's first call (FX-FLAKY-RP).
        if page is not None:
            page.unroute_all(behavior='ignoreErrors')
        context.close()


def _capture(page, stem):
    if not (directory := os.getenv('UX31_ARTIFACTS')):
        return
    out = Path(directory).resolve()
    out.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=out / f'{stem}.png', animations='disabled', caret='hide')
    support.save_rendered_dom(page, out / f'{stem}.html')


@pytest.fixture(scope='module')
def sent_app(tmp_path_factory):
    seed = '''
    flow = db.session.get(workflow.ClinicWorkflowDictation, dic.id)
    flow.routing_target_json = json.dumps(dict(mode='staff_pool', target_ids=[staff.id],
                                         recipient_user_ids=[typist.id], default_version=1))
    empty_rec = Recording(user_id=author.id, title='Synthetisch ohne Text', status='COMPLETED', original_filename='leer.wav')
    db.session.add(empty_rec)
    db.session.flush()
    empty = ClinicDictation(recording_id=empty_rec.id, author_user_id=author.id, pool_id=pool.id, version_counter=0)
    db.session.add(empty)
    db.session.flush()
    db.session.add(workflow.ClinicWorkflowDictation(
        id=empty.id, author_user_id=author.id, pool_id=pool.id, status=workflow.TO_WRITE,
        assignee_user_id=typist.id, routing_target_json=flow.routing_target_json))
    db.session.commit()
'''
    with support.serve_app(tmp_path_factory.mktemp('sent_report'),
                           support.SERVER.replace('server = make_server', seed + 'server = make_server')) as base:
        yield base, support.ROLES['author']


def test_sent_report_cards_without_taking_lease(browser, sent_app):
    base, author = sent_app
    state = support.login(browser, base, author)
    for size in (*support.VIEWPORTS, '390x844'):
        for theme in support.THEMES:
            with browser.new_context(**support.recorder_context_options(size), storage_state=state,
                                     service_workers='block', **support.theme_context_options(theme)) as context:
                context.add_init_script(support.theme_init_script(theme))
                page = context.new_page()
                if size == '390x844':
                    for name, route in (('aufnahmen', 'aufnahmen'), ('details', 'diktat/details'),
                                        ('schreibplatz', 'diktat/00000000-0000-4000-8000-000000000001')):
                        support._open_shell_view(page, base, '#/' + route)
                        expect(page.get_by_role('heading', name='Diese Seite ist nur am Computer verfügbar.')).to_be_visible()
                        assert not support.horizontal_overflow(page)['document']
                        _capture(page, f'c8-{name}-{size}-{theme}-hint')
                    continue

                writes = []
                page.on('request', lambda req: writes.append(req.url) if '/leases' in req.url and req.method != 'GET' else None)
                support._show_recordings(page, base)
                row = page.get_by_test_id('open-link').filter(has=page.get_by_text('Synthetisch', exact=True))
                expect(row).to_be_visible()
                dictation = row.get_attribute('data-id')
                path = base + f'/api/clinic/v1/dictations/{dictation}'
                lease = page.request.get(path + '/leases').json()
                assert lease['held'] is False
                _capture(page, f'c8-aufnahmen-{size}-{theme}-rows')
                row.click()

                details = page.get_by_test_id('clinic-detail-view')
                expect(page).to_have_url(base + '/#/diktat/details')
                expect(page.get_by_test_id('clinic-correction-view')).to_have_count(0)
                # FX-DETAIL-VIEW: a sent report keeps the same dictation tabs as every other report.
                expect(page.get_by_test_id('clinic-dictation-nav')).to_be_visible()
                expect(details.get_by_test_id('actions')).to_have_count(0)
                expect(details.get_by_test_id('full-dictation-id')).to_have_count(0)
                expect(details.get_by_test_id('routing-target')).to_have_text('Schreibdienst V860')
                expect(details).not_to_contain_text(dictation)
                text = details.get_by_test_id('detail-report-text')
                expect(text).to_contain_text('Anamnese Husten seit drei Tagen.')
                cards = details.locator('.record-detail-grid .panel').evaluate_all(
                    "panels => panels.slice(0, 3).map(panel => panel.firstElementChild.textContent.trim())")
                assert cards == ['Text', 'Zusammenfassung', 'Word-Dokument «Bericht»']
                expect(details.get_by_text('Stand wird geladen …', exact=True)).to_have_count(0)
                expect(details.get_by_test_id('dictation-document')).to_contain_text('noch kein Word-Dokument')
                download_button = text.get_by_role('button', name='Text herunterladen')
                assert download_button.bounding_box()['height'] >= 48
                assert not support.horizontal_overflow(page)['document']
                _capture(page, f'c8-details-{size}-{theme}-text')
                with page.expect_download() as event:
                    download_button.click()
                assert event.value.path().read_text() == 'Anamnese Husten seit drei Tagen.'
                expect(text.get_by_role('status')).to_have_text('Der Text wurde als Datei bereitgestellt.')
                # FX-DETAIL-VIEW: the tab «Diktatdetails» replaces the second button of the same name.
                expect(page.get_by_test_id('clinic-dictation-link-detail')).to_have_attribute('aria-current', 'page')
                # Persona f1-03: no second «Diktatdetails» button that only scrolled to the metadata.
                expect(details.get_by_role('button', name='Diktatdetails', exact=True)).to_have_count(0)
                expect(details.get_by_test_id('metadata').get_by_role('heading', name='Metadaten')).to_be_visible()
                expect(page).to_have_url(base + '/#/diktat/details')
                assert page.request.get(path + '/leases').json() == lease
                assert not writes

                page.get_by_test_id('clinic-dictation-back').click()
                expect(row).to_be_focused()
                page.get_by_test_id('open-link').filter(has_text='Synthetisch ohne Text').click()
                expect(details.get_by_test_id('detail-report-text')).to_contain_text('Für diesen Bericht liegt noch kein Text vor.')
                expect(details.get_by_test_id('detail-playback')).to_contain_text('keine Wiedergabe verfügbar')
                expect(details.get_by_test_id('dictation-document')).to_contain_text('noch kein Word-Dokument')
                expect(details.get_by_text('Stand wird geladen …', exact=True)).to_have_count(0)
                expect(details.get_by_role('button', name='Text herunterladen')).to_have_count(0)
                _capture(page, f'c8-details-{size}-{theme}-empty')
                page.get_by_test_id('clinic-dictation-back').click()
                assert not writes
                page.get_by_test_id('filter-status').select_option('abgenommen')
                expect(page.get_by_test_id('empty-state')).to_be_visible()
                _capture(page, f'c8-aufnahmen-{size}-{theme}-empty')
