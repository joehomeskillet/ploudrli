"""Recordings window, scroll and focus across refreshes and editor returns."""

import os
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import Page, expect

import v8_browser_support as support
from v8_browser_support import _wait_loading_overlay_gone


# Own seeded app per module: the session app is shared with other browser files on the same
# xdist worker, and their saved recordings (for example a "Persönliche Notizen" take from
# test_mobile_recorder_only.py) would become the author's first row here.
@pytest.fixture(scope="module")
def app_base(tmp_path_factory):
    with support.serve_app(tmp_path_factory.mktemp("recordings-focus"), support.SERVER) as base:
        yield base


def test_return_to_recordings_keeps_the_users_keyboard_focus(browser, app_base, role_states):
    context = browser.new_context(storage_state=role_states["author"], viewport={"width": 1440, "height": 900})
    try:
        page = context.new_page()
        page.goto(app_base + "/#/aufnahmen")
        row = page.get_by_test_id("clinic-recordings-view").locator("[data-row]").first
        row.click()
        editor = page.get_by_test_id("clinic-correction-view")
        expect(editor).to_be_visible()
        page.get_by_test_id("clinic-correction-back").click()
        row.focus()
        # A physical space press activates a button on keyup, provided focus stays on it.
        page.keyboard.press("Space", delay=150)
        expect(editor).to_be_visible(timeout=2000)
    finally:
        context.close()


def test_refresh_retries_the_loaded_window_and_keeps_the_row_in_place(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states['author'], viewport={'width': 1280, 'height': 720}) as context:
        page = context.new_page()
        requests = []
        attempt = 0
        held = []

        def rows(first, last, day='2026-11-20'):
            return [dict(dictation_id=f'ly13-{n}', own_title=f'Testaufnahme {n}', day=day,
                         workflow_status='zu_schreiben', recording_type='bericht') for n in range(first, last)]

        def respond(route, items, cursor=None):
            route.fulfill(json={'items': items, 'next_cursor': cursor})

        def recordings(route):
            nonlocal attempt
            params = parse_qs(urlsplit(route.request.url).query)
            requests.append(params)
            if 'status' not in params:
                return respond(route, rows(1, 9))
            cursor = params.get('cursor', [None])[0]
            if cursor is None:
                attempt += 1
                if attempt >= 2:
                    held.append(route)
                    return None
                return respond(route, rows(1, 9), 'old')
            if cursor == 'old':
                return respond(route, rows(9, 17), 'more')
            if cursor == 'failed':
                return route.fulfill(status=503, json={})
            return respond(route, rows(10, 12) + rows(12, 14, '2026-11-19') + rows(14, 17))

        page.route('**/api/clinic/v1/recordings?**', recordings)
        page.goto(app_base + '/#/aufnahmen')
        _wait_loading_overlay_gone(page)
        listing = page.get_by_test_id('clinic-recordings-view')
        count = listing.get_by_test_id('total-count')
        expect(count).to_be_visible()
        expect(count).to_have_text('8')
        expect(count).to_have_accessible_name('8 Aufnahmen')
        listing.get_by_test_id('filter-status').select_option('zu_schreiben')
        listing.get_by_test_id('load-more').click()
        search = listing.get_by_test_id('filter-search')
        search.fill('Testaufnahme')
        expect(count).to_have_text('16')
        expect(count).to_have_accessible_name('16 von 16 geladenen Aufnahmen')
        refresh = listing.get_by_role('button', name='Aktualisieren')
        detail = listing.locator('[data-recording-id="ly13-12"]').get_by_test_id('open-link')

        refresh.click()
        detail.scroll_into_view_if_needed()
        detail.focus()
        expect(listing.get_by_text('Aufnahmen werden aktualisiert …')).to_be_visible()
        expect(count).to_have_text('16')
        expect(count).to_have_accessible_name('16 von 16 geladenen Aufnahmen')
        assert len(held) == 1
        respond(held.pop(), rows(1, 10), 'failed')
        retry = listing.get_by_role('button', name='Erneut laden')
        expect(retry).to_be_visible()
        expect(retry).to_be_focused()
        expect(count).to_have_text('16')
        expect(count).to_have_accessible_name('16 von 16 geladenen Aufnahmen')

        retry.click()
        expect(detail).to_be_focused()
        detail.scroll_into_view_if_needed()
        detail.focus()
        y = detail.bounding_box()['y']
        assert len(held) == 1
        respond(held.pop(), rows(1, 10), 'fresh')
        expect(listing.get_by_test_id('load-error')).to_have_count(0)
        expect(count).to_have_text('16')
        expect(count).to_have_accessible_name('16 Aufnahmen')
        expect(detail).to_be_focused()
        assert abs(detail.bounding_box()['y'] - y) <= 1
        expect(search).to_have_value('Testaufnahme')
        expect(listing.get_by_test_id('filter-status')).to_have_value('zu_schreiben')
        assert [request.get('cursor') for request in requests[1:]] == [None, ['old'], None, ['failed'], None, ['fresh']]
        assert all(request['status'] == ['zu_schreiben'] for request in requests[1:])


@pytest.mark.parametrize('scenario', ['app-back', 'browser-back', 'vanished', 'new-input'])
def test_return_restores_the_loaded_recordings_window(browser, app_base, role_states, scenario: str) -> None:
    with browser.new_context(storage_state=role_states['author'], viewport={'width': 1280, 'height': 720}) as context:
        page = context.new_page()
        response = page.request.get(app_base + '/api/clinic/v1/recordings?status=zu_schreiben')
        assert response.ok
        [source] = response.json()['items']
        assert source['own_title']
        dictation_id = str(source['dictation_id'])
        filler = [dict(source, dictation_id=f'ly15-{n}') for n in range(50)]
        requests = []
        held = []
        returning = False

        def recordings(route):
            params = parse_qs(urlsplit(route.request.url).query)
            cursor = params.get('cursor', [None])[0]
            requests.append((params.get('status'), cursor))
            if not params.get('status'):
                return route.continue_()
            if cursor is None:
                items = filler[:25]
                next_cursor = 'return-window' if returning else 'initial-window'
            else:
                items = filler[25:35] + ([] if returning and scenario == 'vanished' else [source]) + filler[35:]
                next_cursor = None
                if returning and scenario == 'new-input':
                    held.append((route, items))
                    return None
            return route.fulfill(json={'items': items, 'next_cursor': next_cursor})

        page.route('**/api/clinic/v1/recordings?**', recordings)
        support._show_recordings(page, app_base)
        listing = page.get_by_test_id('clinic-recordings-view')
        expect(listing.get_by_test_id('open-link')).to_have_count(1)
        status = listing.get_by_test_id('filter-status')
        status.select_option('zu_schreiben')
        listing.get_by_test_id('load-more').click()
        search = listing.get_by_test_id('filter-search')
        search.fill(source['own_title'])
        count = listing.get_by_test_id('total-count')
        expect(count).to_be_visible()
        expect(count).to_have_text('51')
        expect(count).to_have_accessible_name('51 Aufnahmen')
        row = listing.locator(f'[data-recording-id="{dictation_id}"]')
        opener = row.get_by_test_id('open-link')
        opener.scroll_into_view_if_needed()
        expect(opener).to_be_in_viewport(ratio=1)
        y = opener.bounding_box()['y']
        host = page.locator('.content').filter(has=listing)
        scroll_top = host.evaluate('(node) => node.scrollTop')
        assert scroll_top > 0
        opener.press('Enter')
        expect(page.get_by_test_id('clinic-correction-view')).to_be_visible()
        if scenario == 'app-back':
            page.get_by_test_id('clinic-dictation-link-detail').click()
            expect(page.get_by_test_id('clinic-detail-view')).to_be_visible()
            page.get_by_test_id('clinic-dictation-back').click()
            expect(page.get_by_test_id('clinic-correction-view')).to_be_visible()
        returning = True
        requests.clear()
        if scenario == 'browser-back':
            page.go_back()
        elif scenario == 'app-back':
            page.get_by_test_id('clinic-correction-back').click()
        elif scenario == 'new-input':
            with page.expect_request('**/api/clinic/v1/recordings?**cursor=return-window**'):
                page.get_by_test_id('clinic-correction-back').click()
        else:
            page.get_by_test_id('clinic-correction-back').click()

        expect(status).to_have_value('zu_schreiben')
        expect(search).to_have_value(source['own_title'])
        if scenario == 'new-input':
            expect(listing.get_by_text('Aufnahmen werden aktualisiert …')).to_be_visible()
            search.press('End')
            search.press('Space')
            expect(search).to_be_focused()
            assert len(held) == 1
            route, items = held.pop()
            route.fulfill(json={'items': items, 'next_cursor': None})
            expect(listing.get_by_text('Aufnahmen werden aktualisiert …')).to_have_count(0)
            expect(search).to_have_value(source['own_title'] + ' ')
            expect(search).to_be_focused()
        elif scenario == 'vanished':
            expect(row).to_have_count(0)
            title = listing.get_by_role('heading', name='Aufnahmen', exact=True)
            expect(title).to_be_focused()
            expect(title).to_be_in_viewport()
        else:
            expect(opener).to_be_focused()
            assert abs(opener.bounding_box()['y'] - y) <= 1
            assert abs(host.evaluate('(node) => node.scrollTop') - scroll_top) <= 1
        expected_count = '50' if scenario == 'vanished' else '51'
        expect(count).to_be_visible()
        expect(count).to_have_text(expected_count)
        expect(count).to_have_accessible_name(f'{expected_count} Aufnahmen')
        assert requests == [(['zu_schreiben'], None), (['zu_schreiben'], 'return-window')]


@pytest.mark.parametrize('size', [*support.VIEWPORTS, '390x844'])
@pytest.mark.parametrize('theme', support.THEMES)
def test_recordings_return_visual(browser, app_base, role_states, size: str, theme: str) -> None:
    with browser.new_context(
        **support.recorder_context_options(size), **support.theme_context_options(theme),
        storage_state=role_states['author'], service_workers='block',
    ) as context:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        support._open_shell_view(page, app_base, '#/aufnahmen')
        listing = page.get_by_test_id('clinic-recordings-view')
        assert page.evaluate("document.documentElement.classList.contains('dark')") == (theme == 'dark')
        if size == '390x844':
            expect(page.get_by_role('heading', name='Diese Seite ist nur am Computer verfügbar.')).to_be_visible()
            expect(listing).to_have_count(0)
            _capture_visual(page, f'{size}-{theme}-desktop-only')
            return

        opener = listing.get_by_test_id('open-link').first
        expect(opener).to_be_visible()
        opener.press('Enter')
        expect(page.get_by_test_id('clinic-correction-view')).to_be_visible()
        page.get_by_test_id('clinic-correction-back').click()
        expect(opener).to_be_focused()
        _capture_visual(page, f'{size}-{theme}-rows')
        listing.get_by_test_id('filter-search').fill('LY-15 keine Treffer')
        expect(listing.get_by_test_id('empty-state')).to_be_visible()
        _capture_visual(page, f'{size}-{theme}-empty')


def _capture_visual(page: Page, name: str) -> None:
    assert not support.horizontal_overflow(page)['document']
    if not (directory := os.getenv('LY15_ARTIFACTS')):
        return
    output = Path(directory).resolve()
    output.mkdir(parents=True, exist_ok=True)
    stem = output / f'ly15-recordings-{name}'
    page.screenshot(path=stem.with_suffix('.png'), animations='disabled', caret='hide')
    support.save_rendered_dom(page, stem.with_suffix('.html'))
