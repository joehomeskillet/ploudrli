"""Read-only synthetic KIS handoffs through the real Flask and V8 browser paths."""

from itertools import product
import sqlite3
from urllib.parse import urlencode, urlsplit
from uuid import uuid4

from itsdangerous import TimestampSigner, URLSafeTimedSerializer
from playwright.sync_api import expect, sync_playwright
import pytest

import test_wp_mount_correction as mount
from test_wp_mount_correction import live_server  # noqa: F401

FALL = 'SYN-0001'
MARKER = 'data-clinic-case-view'
HANDOFF = '/?fall_id=' + FALL
ROWS = '/api/clinic/v1/worklist/rows'
SIGNING_KEY = 'local-synthetic-case-view-test-key'
SIZES = ((1440, 900), (1280, 720), (768, 844))

SEED = r'''
from datetime import datetime, timedelta, timezone
from src.clinic.context_grants import VerifiedContextGrant, bind_context_grant
from src.clinic.models import ClinicContextRevision
from src.clinic.routes_output import configured_adapter

def bind_case(target, case, trusted=True):
    adapter = configured_adapter(app)
    if not trusted:
        db.session.add(ClinicContextRevision(dictation_id=target.id, source_system=adapter.name,
                                            tenant_scope="staging", case_ref=case, patient_ref="opaque"))
        return
    now = datetime.now(timezone.utc)
    evidence = VerifiedContextGrant(adapter.name, "speakr", target.author_user_id, target.id, adapter.name,
                                    "synthetic", "staging", case, "opaque", "bind_existing",
                                    uuid.uuid4().hex, now + timedelta(seconds=30))
    bind_context_grant(evidence.nonce, dictation_id=target.id, actor_user_id=target.author_user_id,
                       tenant="staging", expected_version=target.version_counter, issuer=adapter.name,
                       audience="speakr", now=now, resolve=lambda *_: evidence, adapter=adapter,
                       authorize_binding=lambda *_: True)

def add_case(owner, title, case, trusted=True, status=workflow.DRAFT):
    rec = Recording(user_id=owner.id, title=title, original_filename="sample.wav")
    db.session.add(rec)
    db.session.flush()
    target = ClinicDictation(recording_id=rec.id, author_user_id=owner.id, pool_id=dic.pool_id)
    db.session.add(target)
    db.session.flush()
    db.session.add(workflow.ClinicWorkflowDictation(id=target.id, author_user_id=owner.id, pool_id=dic.pool_id,
                                                    status=status))
    bind_case(target, case, trusted)

with app.app_context():
    dic = db.session.get(ClinicDictation, dictation_id)
    author, admin, stranger = (User.query.filter_by(username=name).one() for name in ("u213", "a213", "s213"))
    bind_case(dic, "SYN-0001")
    add_case(author, "Zweites Falldiktat", "SYN-0001", status=workflow.TO_ARCHIVE)
    add_case(author, "Anderer Fall", "SYN-0002")
    add_case(author, "Ungeprüfter Verweis", "SYN-0001", trusted=False)
    add_case(admin, "Fremdes Falldiktat", "SYN-0001")
    add_case(stranger, "Eigener anderer Fall", "SYN-0002")
    db.session.commit()
'''


@pytest.fixture(scope='module')
def case_scene(request):
    paths = {}
    original_env = mount._env

    def environment(tmp, clinic):
        paths.update(db=tmp / 'w213.db', log=tmp / 'server.log')
        return {**original_env(tmp, clinic), 'CLINIC_PROFILE': 'staging',
                'SPEAKR_SKIP_BACKGROUND_TASKS': 'true', 'SECRET_KEY': SIGNING_KEY,
                'TRANSCRIPTION_BASE_URL': 'http://127.0.0.1:9/v1'}

    source = mount.SERVER.replace('    dictation_id = dic.id\n', '    dictation_id = dic.id\n' + SEED)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(mount, 'SERVER', source)
        patch.setattr(mount, '_env', environment)
        base, did = request.getfixturevalue('live_server')
        yield base, did, paths


def _scoped_rows(page, base, marker=None, query=''):
    marker = marker if marker is not None else page.locator('#app').get_attribute(MARKER)
    response = page.request.get(base + ROWS + query, headers={'X-Clinic-Case-View': marker})
    assert response.ok, response.status
    return response.json()


def _handoff(page, base, path=HANDOFF):
    response = page.request.get(base + path, max_redirects=0)
    assert response.status == 303
    assert response.headers['location'] == '/fall'
    assert response.headers['referrer-policy'] == 'no-referrer'
    assert response.headers['cache-control'] == 'private, no-store'
    assert FALL not in response.text()
    page.goto(base + response.headers['location'])


def _submitted(page, email):
    page.fill('input[name=email]', email)
    page.fill('input[name=password]', mount.PASSWORD)
    page.locator('form:has(input[name=password]) [type=submit]:visible').first.click()
    page.wait_for_url('**/fall*')


def _audit_rows(paths):
    with sqlite3.connect(paths['db']) as connection:
        return connection.execute(
            "SELECT actor_kind, outcome, details FROM audit_event "
            "WHERE event = 'clinic.kis.case_handoff' ORDER BY id"
        ).fetchall()


def test_case_handoff_access_login_privacy_and_audit(case_scene):
    base, did, paths = case_scene
    malformed = 'invalid-case-canary'
    before = len(_audit_rows(paths))
    with sync_playwright() as playwright:
        browser = mount._launch(playwright)
        try:
            owner = mount._login(browser, base, 'author213@local.test')
            _handoff(owner, base)
            case = _scoped_rows(owner, base)
            assert case['total'] == 2
            assert {row['title'] for row in case['items']} == {'Synthetisch', 'Zweites Falldiktat'}
            assert did in {row['dictation_id'] for row in case['items']}
            assert _scoped_rows(owner, base, query='?page_size=1')['total'] == 2
            assert _scoped_rows(owner, base, query='?search=Zweites')['total'] == 1
            # Use case-number fragments so the access-log canary below stays meaningful.
            by_number = _scoped_rows(owner, base, query='?search=0001&page_size=1')
            assert (len(by_number['items']), by_number['total']) == (1, 2)
            by_number_and_title = _scoped_rows(owner, base, query='?search=0001+Zweites')
            assert (by_number_and_title['total'], [row['title'] for row in by_number_and_title['items']]) == (
                1, ['Zweites Falldiktat'],
            )
            for query in ('0002', '0001+Ungepr%C3%BCfter', '0001+Fremdes', 'opaque'):
                excluded = _scoped_rows(owner, base, query='?search=' + query)
                assert (excluded['items'], excluded['total']) == ([], 0), query
            owner_old_marker = owner.locator('#app').get_attribute(MARKER)
            regular = owner.request.get(base + ROWS).json()
            assert {row['title'] for row in regular['items']} >= {'Anderer Fall', 'Ungeprüfter Verweis'}
            owner.reload()
            assert _scoped_rows(owner, base)['total'] == 2

            outsider = mount._login(browser, base, mount.STRANGER)
            _handoff(outsider, base)
            assert _scoped_rows(outsider, base)['items'] == []
            assert _scoped_rows(outsider, base, owner_old_marker)['items'] == []
            foreign_search = _scoped_rows(outsider, base, owner_old_marker, query='?search=0002')
            assert (foreign_search['items'], foreign_search['total']) == ([], 0)
            assert outsider.request.get(base + ROWS).json()['total'] == 1
            regular_search = outsider.request.get(base + ROWS + '?search=0002').json()
            assert (regular_search['total'], [row['title'] for row in regular_search['items']]) == (
                1, ['Eigener anderer Fall'],
            )

            _handoff(owner, base, '/?fall_id=SYN-9876')
            assert _scoped_rows(owner, base)['items'] == []
            assert _scoped_rows(owner, base, owner_old_marker)['items'] == []
            stale_search = _scoped_rows(owner, base, owner_old_marker, query='?search=0001')
            assert (stale_search['items'], stale_search['total']) == ([], 0)
            _handoff(owner, base, '/?%66all_id=' + malformed)
            assert _scoped_rows(owner, base)['items'] == []
            _handoff(owner, base, HANDOFF + '&fall_id=' + FALL)
            assert _scoped_rows(owner, base)['items'] == []

            anonymous = browser.new_page()
            requests = []
            anonymous.on('request', lambda req: requests.append(req.all_headers().get('referer', '')))
            redirection = anonymous.request.get(base + HANDOFF, max_redirects=0)
            assert redirection.status == 303
            assert redirection.headers['location'] == '/login?next=/fall'
            cookies = anonymous.context.cookies(base + '/fall')
            pending = next(cookie for cookie in cookies if cookie['name'] == 'clinic_case_pending')
            assert pending['httpOnly'] and pending['path'] == '/fall'
            # Use an actual browser navigation to verify the redirect referrers too.
            anonymous.goto(base + HANDOFF)
            assert urlsplit(anonymous.url).path == '/login' and FALL not in anonymous.url
            _submitted(anonymous, 'author213@local.test')
            expect(anonymous.locator('[data-row]')).to_have_count(2)
            history = anonymous.context.new_cdp_session(anonymous).send('Page.getNavigationHistory')
            assert all(FALL not in entry['url'] for entry in history['entries'])
            assert all(FALL not in referer for referer in requests)
            assert not anonymous.locator(f'a[href*="{FALL}"]').count()
            assert FALL not in anonymous.evaluate('JSON.stringify([localStorage, sessionStorage])')
            assert all(FALL not in cookie['value'] for cookie in anonymous.context.cookies())
            assert not any(cookie['name'] == 'clinic_case_pending' for cookie in anonymous.context.cookies())
            anonymous.reload()
            expect(anonymous.locator('[data-row]')).to_have_count(2)
            anonymous.get_by_role('link', name='Alle Diktate').click()
            expect(anonymous.locator('[data-row]')).to_have_count(3)
        finally:
            browser.close()
    recorded = _audit_rows(paths)[before:]
    assert [(actor, outcome) for actor, outcome, _ in recorded] == [
        ('session', 'success'), ('session', 'success'), ('session', 'success'),
        ('session', 'denied'), ('session', 'denied'), ('anonymous', 'success'), ('anonymous', 'success'),
    ]
    assert all(FALL not in str(details) and malformed not in str(details) for _, _, details in recorded)
    access_log = paths['log'].read_text()
    assert access_log.count('KIS handoff request (query redacted)') >= len(recorded)
    assert all(value not in access_log for value in (FALL, 'SYN-9876', malformed))


def test_exact_worklist_row_respects_trusted_case(case_scene):
    base, did, _ = case_scene

    def expect_hidden(page, marker, dictation_id):
        response = page.request.get(base + ROWS, params={'dictation_id': dictation_id},
                                    headers={'X-Clinic-Case-View': marker})
        assert (response.status, response.json()['code']) == (404, 'NOT_FOUND')
        assert set(response.json()) == {'type', 'status', 'code', 'title', 'correlation_id'}
        assert dictation_id not in response.text()

    with sync_playwright() as playwright:
        browser = mount._launch(playwright)
        try:
            owner = mount._login(browser, base, 'author213@local.test')
            _handoff(owner, base)
            marker = owner.locator('#app').get_attribute(MARKER)
            scoped = {row['dictation_id']: row for row in _scoped_rows(owner, base)['items']}
            assert did in scoped and {row['title'] for row in scoped.values()} == {'Synthetisch', 'Zweites Falldiktat'}
            for row_id, row in scoped.items():
                assert _scoped_rows(owner, base, query='?dictation_id=' + row_id) == {
                    'items': [row], 'total': 1, 'page': 1, 'page_size': 1,
                }
            regular = owner.request.get(base + ROWS).json()['items']
            excluded = {row['title']: row['dictation_id'] for row in regular if row['dictation_id'] not in scoped}
            for title in ('Anderer Fall', 'Ungeprüfter Verweis'):
                expect_hidden(owner, marker, excluded[title])

            outsider = mount._login(browser, base, mount.STRANGER)
            own, = outsider.request.get(base + ROWS).json()['items']
            expect_hidden(outsider, marker, own['dictation_id'])
            _handoff(owner, base, '/?fall_id=SYN-0002')
            expect_hidden(owner, marker, did)
        finally:
            browser.close()


def test_signed_mock_handoff_is_bound_to_case_and_single_use(case_scene):
    base, _, paths = case_scene
    signer = URLSafeTimedSerializer(SIGNING_KEY, salt='speakr-mock-kis-case-view-v1')
    signature = signer.dumps([FALL, uuid4().hex])
    path = '/?' + urlencode({'fall_id': FALL, 'case_signature': signature})

    class ExpiredSigner(TimestampSigner):
        def get_timestamp(self):
            return super().get_timestamp() - 61

    expired = URLSafeTimedSerializer(SIGNING_KEY, salt='speakr-mock-kis-case-view-v1', signer=ExpiredSigner)
    expired_path = '/?' + urlencode({'fall_id': FALL, 'case_signature': expired.dumps([FALL, uuid4().hex])})
    before = len(_audit_rows(paths))
    with sync_playwright() as playwright:
        browser = mount._launch(playwright)
        try:
            owner = mount._login(browser, base, 'author213@local.test')
            _handoff(owner, base, path.replace(FALL, 'SYN-0002', 1))
            assert _scoped_rows(owner, base)['total'] == 0
            _handoff(owner, base, path + 'tampered')
            assert _scoped_rows(owner, base)['total'] == 0
            _handoff(owner, base, expired_path)
            assert _scoped_rows(owner, base)['total'] == 0
            _handoff(owner, base, path)
            assert _scoped_rows(owner, base)['total'] == 2
            _handoff(owner, base, path)
            assert _scoped_rows(owner, base)['total'] == 0
        finally:
            browser.close()
    assert [outcome for _, outcome, _ in _audit_rows(paths)[before:]] == [
        'denied', 'denied', 'denied', 'success', 'denied',
    ]
    assert signature not in paths['log'].read_text()


@pytest.mark.parametrize('profile', ['production', 'staging'])
def test_disabled_adapter_refuses_case_input(profile, monkeypatch):
    from src.app import app
    from src.clinic.case_handoff import _verified_case
    from src.clinic.kis import DisabledAdapter

    monkeypatch.setenv('CLINIC_PROFILE', profile)
    monkeypatch.setitem(app.extensions, 'clinic_kis_adapter', DisabledAdapter())
    with app.app_context():
        assert _verified_case([FALL], []) == (None, None)


def test_case_worklist_visual_matrix(case_scene, tmp_path):
    base, _, _ = case_scene
    with sync_playwright() as playwright:
        browser = mount._launch(playwright)
        try:
            for (email, state), (width, height), theme in product(
                [('author213@local.test', 'rows'), (mount.STRANGER, 'empty')], SIZES, ('light', 'dark')
            ):
                page = mount._login(browser, base, email) if state == 'rows' else browser.new_page()
                try:
                    js_errors = []
                    page.on('pageerror', lambda error: js_errors.append(str(error)))
                    page.set_viewport_size({'width': width, 'height': height})
                    page.emulate_media(color_scheme=theme, reduced_motion='reduce')
                    page.add_init_script(f"localStorage.setItem('darkMode', '{str(theme == 'dark').lower()}')")
                    if state == 'rows':
                        _handoff(page, base)
                    else:
                        login_width = 390 if width == 768 else width
                        page.set_viewport_size({'width': login_width, 'height': height})
                        page.goto(base + HANDOFF)
                        assert urlsplit(page.url).query == 'next=/fall'
                        expect(page.locator('input[name=password]')).to_be_visible()
                        page.locator('.app-loading-overlay').first.wait_for(state='detached')
                        assert page.evaluate("document.documentElement.classList.contains('dark')") == (theme == 'dark')
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
                        page.screenshot(path=tmp_path / f'kis-login-{login_width}x{height}-{theme}.png',
                                        animations='disabled')
                        page.set_viewport_size({'width': width, 'height': height})
                        _submitted(page, email)
                    page.locator('.app-loading-overlay').first.wait_for(state='detached')
                    expect(page.get_by_role('heading', name='Diktate zum Fall')).to_be_visible()
                    if state == 'rows':
                        expect(page.locator('[data-row]')).to_have_count(2)
                        result = page.locator('[data-row]').last
                    else:
                        result = page.get_by_test_id('empty-state')
                        expect(result).to_have_text('Keine Diktate vorhanden.')
                    if height <= 844:
                        result.scroll_into_view_if_needed()
                    expect(result).to_be_in_viewport()
                    assert page.evaluate("document.documentElement.classList.contains('dark')") == (theme == 'dark')
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
                    assert not js_errors, js_errors
                    page.screenshot(path=tmp_path / f'kis-case-{state}-{width}x{height}-{theme}.png',
                                    animations='disabled')
                    if width == 768:
                        page.set_viewport_size({'width': 390, 'height': height})
                        expect(page.get_by_role('heading', name='Diese Seite ist nur am Computer verfügbar.')).to_be_visible()
                        expect(page.locator('[data-row]')).to_have_count(0)
                finally:
                    page.context.close()
        finally:
            browser.close()


@pytest.mark.parametrize("width,height", [(390, 844), (820, 1180)])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_mobile_case_handoff_keeps_login_and_shows_recorder_hint(case_scene, width, height, theme, tmp_path):
    base, _, _ = case_scene
    with sync_playwright() as playwright, mount._launch(playwright) as browser:
        with browser.new_context(viewport={"width": width, "height": height}, is_mobile=True,
                                 has_touch=True, color_scheme=theme, reduced_motion="reduce") as context:
            page = context.new_page()
            js_errors = []
            page.on("pageerror", lambda error: js_errors.append(str(error)))
            page.add_init_script(f"localStorage.setItem('darkMode', '{str(theme == 'dark').lower()}')")
            page.goto(base + HANDOFF)
            assert urlsplit(page.url).query == "next=/fall"
            expect(page.locator("input[name=password]")).to_be_visible()
            page.locator(".app-loading-overlay").first.wait_for(state="detached")
            assert page.evaluate("document.documentElement.classList.contains('dark')") == (theme == "dark")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            page.screenshot(path=tmp_path / f"kis-login-{width}x{height}-{theme}.png", animations="disabled")
            _submitted(page, mount.STRANGER)
            expect(page).to_have_url(base + "/fall")
            expect(page.get_by_role("heading", name="Diese Seite ist nur am Computer verfügbar.")).to_be_visible()
            expect(page.get_by_role("heading", name="Diktate zum Fall")).to_have_count(0)
            back = page.get_by_role("link", name="Zur Aufnahme", exact=True)
            expect(back).to_be_visible()
            back.click()
            expect(page.get_by_role("heading", name="Meine offenen Aufnahmen", exact=True)).to_be_visible()
            assert not js_errors, js_errors
