"""Returning to recordings must not steal focus while the user is activating a row."""

from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect

from v8_browser_support import _wait_loading_overlay_gone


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
        expect(count).to_have_text('8 Aufnahmen')
        listing.get_by_test_id('filter-status').select_option('zu_schreiben')
        listing.get_by_test_id('load-more').click()
        search = listing.get_by_test_id('filter-search')
        search.fill('Testaufnahme')
        expect(count).to_have_text('16 von 16 geladenen Aufnahmen')
        refresh = listing.get_by_role('button', name='Aktualisieren')
        detail = listing.locator('[data-recording-id="ly13-12"] [data-row-action="details"]')

        refresh.click()
        detail.scroll_into_view_if_needed()
        detail.focus()
        expect(listing.get_by_text('Aufnahmen werden aktualisiert …')).to_be_visible()
        expect(count).to_have_text('16 von 16 geladenen Aufnahmen')
        assert len(held) == 1
        respond(held.pop(), rows(1, 10), 'failed')
        retry = listing.get_by_role('button', name='Erneut laden')
        expect(retry).to_be_visible()
        expect(detail).to_be_focused()
        expect(count).to_have_text('16 von 16 geladenen Aufnahmen')

        retry.click()
        detail.scroll_into_view_if_needed()
        detail.focus()
        y = detail.bounding_box()['y']
        assert len(held) == 1
        respond(held.pop(), rows(1, 10), 'fresh')
        expect(listing.get_by_test_id('load-error')).to_have_count(0)
        expect(count).to_have_text('16 Aufnahmen')
        expect(detail).to_be_focused()
        assert abs(detail.bounding_box()['y'] - y) <= 1
        expect(search).to_have_value('Testaufnahme')
        expect(listing.get_by_test_id('filter-status')).to_have_value('zu_schreiben')
        assert [request.get('cursor') for request in requests[1:]] == [None, ['old'], None, ['failed'], None, ['fresh']]
        assert all(request['status'] == ['zu_schreiben'] for request in requests[1:])
