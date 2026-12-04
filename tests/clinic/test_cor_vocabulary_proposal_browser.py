"""PAR-COR-009: vocabulary proposals through the mounted Schreibplatz and Ressourcen."""

import os
import re
from itertools import product
from typing import Any
from unicodedata import normalize

import pytest
from playwright.sync_api import Locator, Page, Request, Route, expect, sync_playwright

import test_wp_mount_correction as mount

FIRST_PARAGRAPH = '🩺 Synthetischer Befund.'
BEFORE_PHRASE = 'Heute wurde '
PHRASE = 'Übung zur Aussprache'
SECOND_PARAGRAPH = f'{BEFORE_PHRASE}{PHRASE} besprochen.'
POOL_WORD = 'Synthetisches Poolwort'
LABEL = 'Vokabular vormerken'
UNSAVED_HINT = 'Speichern Sie zuerst den Text. Markieren Sie dann die gewünschte Stelle.'
SELECTION_HINT = 'Markieren Sie zuerst die gewünschte Stelle im Text.'
SUCCESS = 'Für die Vokabelprüfung vorgemerkt.'
API = '/api/clinic/v1'


@pytest.fixture
def scene(tmp_path_factory, monkeypatch, request):
    empty = getattr(request, 'param', False)
    text = '' if empty else f'{FIRST_PARAGRAPH}\nZweiter Absatz.'
    seed = mount.SERVER.replace('status=workflow.TO_WRITE', 'status=workflow.TO_CORRECT')
    seed = seed.replace('"Anamnese Husten seit drei Tagen."', repr(text))
    seed = seed.replace('    dictation_id = dic.id', f'''
    from src.clinic.vocabulary import add_vocabulary_entry
    db.session.add(pools.ClinicAuthorPoolMember(pool_id=pool.id, user_id=author.id, created_by=admin.id))
    add_vocabulary_entry('pool', {POOL_WORD!r}, pool_id=pool.id)
    db.session.commit()
    dictation_id = dic.id
''')
    monkeypatch.setattr(mount, 'SERVER', seed)
    yield from mount.live_server.__wrapped__(tmp_path_factory)


@pytest.fixture
def mounted(scene):
    base, _ = scene
    with sync_playwright() as playwright:
        browser = mount._launch(playwright)
        try:
            page = mount._login(browser, base, mount.TYPIST)
            yield browser, page
            assert not page.js_errors, page.js_errors
        finally:
            browser.close()


def _open_editor(page: Page, base: str) -> Locator:
    mount._open_from_worklist(page, base)
    editor = page.get_by_test_id('clinic-correction-view')
    expect(editor).to_have_attribute('data-open-mode', 'correction')
    expect(editor.get_by_test_id('text')).not_to_be_editable()
    editor.get_by_role('button', name='Übernehmen und bearbeiten', exact=True).click()
    expect(editor.get_by_test_id('text')).to_be_editable()
    return editor


def _proposal_button(editor: Locator) -> Locator:
    button = editor.get_by_test_id('propose-vocabulary')
    expect(button).to_have_accessible_name(LABEL)
    assert button.evaluate('el => el.tagName') == 'BUTTON'
    assert button.evaluate('el => el.offsetWidth >= 48 && el.offsetHeight >= 48')
    return button


def _feedback(editor: Locator) -> Locator:
    feedback = editor.get_by_test_id('vocabulary-feedback')
    expect(feedback).to_be_visible()
    assert feedback.get_attribute('role') in ('status', 'alert')
    return feedback


def _utf16(text: str) -> int:
    return len(text.encode('utf-16-le')) // 2


def _select(field: Locator, start: int, end: int) -> None:
    field.focus()
    field.evaluate('(el, [start, end]) => el.setSelectionRange(start, end, "backward")', [start, end])


def _json(page: Page, url: str, **params: str) -> Any:
    response = page.request.get(url, params=params)
    assert response.ok, response.text()
    return response.json()


def _review(page: Page) -> Locator:
    page.locator('button[data-user-menu-toggle]').click()
    page.get_by_test_id('nav-clinic-resources').click()
    page.locator('.clinic-resources-view').get_by_role('tab', name='Vokabelprüfung', exact=True).click()
    return page.get_by_role('region', name='Wortschatz prüfen', exact=True)


def _capture(page: Page, editor: Locator, anchor: Locator, state: str) -> None:
    if os.environ.get('SPEAKR_P213_PROOF') != '1':
        return
    dest = mount.ROOT / '.wp' / 'artifacts'
    dest.mkdir(parents=True, exist_ok=True)
    original_viewport = page.viewport_size
    original_dark = page.evaluate("document.documentElement.classList.contains('dark')")
    page.mouse.move(0, 0)
    for (width, height), theme in product(((1440, 900), (1280, 720), (390, 844)), ('light', 'dark')):
        page.set_viewport_size({'width': width, 'height': height})
        page.emulate_media(color_scheme=theme, reduced_motion='reduce')
        page.evaluate("dark => document.documentElement.classList.toggle('dark', dark)", theme == 'dark')
        anchor.evaluate("el => el.scrollIntoView({block: 'center', behavior: 'instant'})")
        expect(anchor).to_be_in_viewport(ratio=1)
        expect(_feedback(editor)).to_be_in_viewport(ratio=1)
        stem = dest / f'p213-schreibplatz-{state}-{width}x{height}-{theme}'
        page.screenshot(path=stem.with_suffix('.png'), animations='disabled')
        # Retain the rendered editor and its styles, not the app shell, scripts or CSRF metadata.
        html = editor.evaluate('''view => {
            const copy = document.implementation.createHTMLDocument('Schreibplatz');
            copy.documentElement.lang = document.documentElement.lang;
            copy.documentElement.className = document.documentElement.className;
            const viewport = document.querySelector('meta[name="viewport"]');
            if (viewport) copy.head.append(copy.importNode(viewport, true));
            for (const node of document.querySelectorAll('link[rel="stylesheet"], style')) {
                const style = copy.importNode(node, true);
                if (node.tagName === 'LINK') {
                    const url = new URL(node.href);
                    if (url.origin !== location.origin || !url.pathname.startsWith('/static/')) continue;
                    style.setAttribute('href', '../..' + url.pathname);
                }
                copy.head.append(style);
            }
            copy.body.className = document.body.className;
            copy.body.append(copy.importNode(view, true));
            const fields = view.querySelectorAll('textarea');
            copy.body.querySelectorAll('textarea').forEach((field, i) => {
                field.defaultValue = fields[i].value;
            });
            return '<!doctype html>\\n' + copy.documentElement.outerHTML;
        }''')
        stem.with_suffix('.html').write_text(html, encoding='utf-8')
    if original_viewport is not None:
        page.set_viewport_size(original_viewport)
    page.evaluate("dark => document.documentElement.classList.toggle('dark', dark)", original_dark)
    page.emulate_media(color_scheme='null', reduced_motion='null')


def test_saved_selection_retries_and_appears_once_without_publishing(scene, mounted):
    base, dictation = scene
    browser, page = mounted
    author = mount._login(browser, base, 'author213@local.test')
    search = f'{base}{API}/vocabulary/search'
    pools = _json(author, f'{base}{API}/vocabulary/caution-words', scope='global')['pools']
    pool_id = next(pool['id'] for pool in pools if pool['name'] == 'Autoren 213')
    pool_before = _json(author, search, scope='pool', pool_id=pool_id, status='all')['entries']
    assert [entry['written'] for entry in pool_before] == [POOL_WORD]
    personal_before = _json(page, search, scope='user', status='all')['entries']
    expect(_review(page).get_by_text('Keine Vorschläge zu prüfen.', exact=True)).to_be_visible()

    correction_url = f'{base}{API}/dictations/{dictation}/correction'
    proposal_url = correction_url + '/vocabulary-proposal'
    posts: list[Request] = []
    page.on('request', lambda req: posts.append(req) if req.method == 'POST' and req.url == proposal_url else None)
    editor = _open_editor(page, base)
    button = _proposal_button(editor)
    # Dev's Schreibplatz edits the whole transcript in one field.
    field = editor.get_by_test_id('text')
    prefix = FIRST_PARAGRAPH + '\n'
    expect(field).to_have_value(prefix + 'Zweiter Absatz.')
    original_revision = _json(page, correction_url)['text_revision_id']
    draft = prefix + normalize('NFD', SECOND_PARAGRAPH)
    field.fill(draft)
    expect(field).to_have_value(draft)
    local_start = _utf16(prefix + BEFORE_PHRASE)
    local_end = _utf16(prefix + BEFORE_PHRASE + normalize('NFD', PHRASE))
    _select(field, local_start, local_end)
    save_state = editor.get_by_test_id('save-state')
    expect(save_state).to_have_attribute('data-state', 'unsaved')
    button.click()
    expect(_feedback(editor)).to_have_text(UNSAVED_HINT)
    assert not posts

    with page.expect_response(lambda res: res.url == correction_url + '/save' and res.request.method == 'POST') as save:
        editor.get_by_test_id('save').click()
    assert save.value.ok, save.value.text()
    expect(save_state).to_have_attribute('data-state', 'saved')
    expect(save_state).to_contain_text('Gespeichert')
    saved = _json(page, correction_url)
    assert saved['text_revision_id'] == save.value.json()['text_revision_id'] != original_revision
    assert saved['text'] == f'{FIRST_PARAGRAPH}\n{SECOND_PARAGRAPH}'

    _select(field, local_start, local_start)
    button.press('Enter')
    expect(_feedback(editor)).to_have_text(SELECTION_HINT)
    assert not posts

    committed = []

    def lose_ack(route: Route) -> None:
        # Commit normally, but give the browser an unreadable acknowledgement just once.
        response = route.fetch()
        assert response.ok, response.text()
        committed.append(response.json())
        route.fulfill(status=200, content_type='application/json', body='{')

    page.route(proposal_url, lose_ack, times=1)
    _select(field, local_start, local_end)
    assert normalize('NFC', field.evaluate('el => el.value.slice(el.selectionStart, el.selectionEnd)')) == PHRASE
    with page.expect_response(lambda res: res.url == proposal_url and res.request.method == 'POST') as failed:
        button.press('Enter')
    assert failed.value.text() == '{'
    expect(_feedback(editor)).to_have_text(re.compile(r'fehl|nicht|unbekannt|versuchen', re.I))
    assert len(committed) == 1

    _select(field, local_start, local_end)
    with page.expect_response(lambda res: res.url == proposal_url and res.request.method == 'POST') as retry:
        button.press('Enter')
    assert retry.value.ok, retry.value.text()
    assert retry.value.json() == committed[0]
    assert {k: committed[0][k] for k in ('written', 'status', 'published', 'text_revision_id')} == {
        'written': PHRASE, 'status': 'PENDING', 'published': False, 'text_revision_id': saved['text_revision_id'],
    }
    expect(_feedback(editor)).to_have_text(SUCCESS)
    assert len(posts) == 2
    first, second = posts
    key = first.headers['idempotency-key']
    assert key and second.headers['idempotency-key'] == key
    assert first.post_data_json == second.post_data_json == {
        'expected_text_revision_id': saved['text_revision_id'],
        'selection_start': local_start,
        'selection_end': _utf16(prefix + BEFORE_PHRASE + PHRASE),
        'lease_generation': save.value.request.post_data_json['lease_generation'],
    }
    assert _json(page, correction_url)['markers'] == []

    _select(field, local_start, local_end)
    with page.expect_response(lambda res: res.url == proposal_url and res.request.method == 'POST') as repeat:
        button.press('Enter')
    assert repeat.value.ok, repeat.value.text()
    assert repeat.value.json()['id'] == committed[0]['id']
    assert len(posts) == 3
    assert posts[2].headers['idempotency-key'] != key
    expect(_feedback(editor)).to_have_text(SUCCESS)
    _capture(page, editor, button, 'populated')

    editor.get_by_test_id('clinic-correction-back').click()
    expect(editor).to_have_count(0)
    review = _review(page)
    row = review.get_by_role('listitem').filter(has=page.get_by_text(PHRASE, exact=True))
    expect(row).to_have_count(1)
    expect(row).to_have_attribute('data-id', committed[0]['id'])
    expect(row.get_by_text('Ausstehend', exact=True)).to_be_visible()
    assert _json(author, search, scope='pool', pool_id=pool_id, status='all')['entries'] == pool_before
    assert _json(page, search, scope='user', status='all')['entries'] == personal_before


def test_audio_index_does_not_submit_vocabulary(scene, mounted):
    base, dictation = scene
    _, page = mounted
    editor = _open_editor(page, base)
    correction_url = f'{base}{API}/dictations/{dictation}/correction'
    proposals = []
    page.on('request', lambda req: proposals.append(req) if req.url == correction_url + '/vocabulary-proposal' else None)
    editor.locator('[data-context-toggle=marks]').click()
    marks = editor.get_by_test_id('context-drawer').get_by_role('region', name='Marken im Audio', exact=True)
    expect(marks.get_by_text('Keine Marken vorhanden.', exact=True)).to_be_visible()
    name = 'Synthetischer Audioindex'
    marks.get_by_label('Name des Index', exact=True).fill(name)
    with page.expect_response(lambda res: res.url == correction_url + '/markers' and res.request.method == 'POST') as marker:
        marks.get_by_role('button', name='Indexmarke setzen', exact=True).click()
    assert marker.value.ok, marker.value.text()
    expect(marks.get_by_role('listitem').get_by_text(name, exact=True)).to_be_visible()
    stored, = _json(page, correction_url)['markers']
    assert (stored['marker_type'], stored['label'], stored['anchor_offset']) == ('INDEX', name, None)
    assert not proposals


@pytest.mark.parametrize('scene', [True], indirect=True, ids=['empty'])
def test_empty_schreibplatz_explains_selection(scene, mounted):
    base, _ = scene
    _, page = mounted
    editor = _open_editor(page, base)
    field = editor.get_by_test_id('text')
    expect(field).to_have_value('')
    button = _proposal_button(editor)
    button.press('Enter')
    expect(_feedback(editor)).to_have_text(SELECTION_HINT)
    _capture(page, editor, button, 'empty')
