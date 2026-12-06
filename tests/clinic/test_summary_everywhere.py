"""SUM-01 (Q-SUMMARY): the local summary for every recording type, author-only for private types,
and the phone saved screen that waits for it."""

import json
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from src.clinic import pools, revisions
from src.clinic.recording_type import PRIVATE_TYPES, REPORT, SPEAKER_RANGES
from src.database import db
from src.models import ProcessingJob
from src.services.job_queue import DICTATION_SUMMARY_JOB, job_queue

import test_wp_mount_correction as mount
from test_dictation_summary import first_asr_event, scene  # noqa: F401  (fixture)
from test_wp_mount_correction import live_server  # noqa: F401  (fixture)


def _grant_all(user_id, admin_id):
    db.session.add(pools.ClinicVisibilityGrant(user_id=user_id, effect='allow', scope='all',
                                               actions='view,edit', created_by=admin_id))
    db.session.commit()


@pytest.mark.parametrize('kind', PRIVATE_TYPES)
def test_private_summary_is_only_for_its_author(scene, kind):
    client, url, signin, calls, row, owner, other, admin, _ = scene
    row.configured_recording_type = kind
    db.session.commit()
    _grant_all(other, admin)
    hdr = signin(owner)
    own = client.get(url)
    assert own.status_code == 200 and own.json['may_generate'] is True
    assert client.post(url, json={}, headers=hdr).status_code == 202
    for foreign in (other, admin):
        hdr = signin(foreign)
        assert client.get(url).status_code == 404
        assert client.post(url, json={}, headers=hdr).status_code == 404
    assert ProcessingJob.query.filter_by(job_type=DICTATION_SUMMARY_JOB).one().user_id == owner
    assert not calls


def test_report_summary_follows_the_same_grant(scene):
    # Control for the private case: the identical grant opens a Bericht.
    client, url, signin, _, row, owner, other, admin, _ = scene
    assert row.recording_type == REPORT
    _grant_all(other, admin)
    signin(other)
    assert client.get(url).status_code == 200


@pytest.mark.parametrize('scene', ['fresh'], indirect=True)
@pytest.mark.parametrize('kind', tuple(SPEAKER_RANGES))
def test_summary_runs_once_after_first_recognition_for_every_type(scene, kind):
    client, url, signin, calls, row, owner, other, _, source = scene
    row.configured_recording_type = kind
    db.session.commit()
    deliver = first_asr_event(row, source)
    deliver('Erste synthetische Erkennung für diese Aufnahme.')
    db.session.commit()
    head = revisions.current_revision(row)
    queued = ProcessingJob.query.filter_by(job_type=DICTATION_SUMMARY_JOB).one()
    assert queued.user_id == owner and queued.recording_id == row.recording_id
    assert json.loads(queued.params) == {'dictation_id': row.id, 'revision_id': head.id, 'automatic': True}
    signin(owner)
    assert client.get(url).json['status'] == 'queued'
    job_queue._process_job(job_queue._claim_next_job([DICTATION_SUMMARY_JOB], 'summary'))
    db.session.expire_all()
    assert client.get(url).json == {'text': 'Synthetisches Ergebnis.', 'status': 'ready', 'may_generate': True}
    assert revisions.current_revision(row).body == 'Erste synthetische Erkennung für diese Aufnahme.'
    # A later delivery of the same recognition does not queue a second automatic summary.
    deliver('Erste synthetische Erkennung für diese Aufnahme.')
    db.session.commit()
    assert ProcessingJob.query.filter_by(job_type=DICTATION_SUMMARY_JOB).count() == 1
    assert len(calls) == 1 and source.summary == 'Historisches Ergebnis.'
    if kind != REPORT:
        signin(other)
        assert client.get(url).status_code == 404


MOUNT_SAVED = """async (responses) => {
    const { SavedSummary } = await import('/static/js/clinic/dictation-summary-ui.js');
    const { createApp, defineComponent } = window.Vue;
    const calls = [];
    const client = { request: async (path) => {
        calls.push(path);
        const next = responses.length > 1 ? responses.shift() : responses[0];
        return next;
    } };
    // A fixed layer above the signed-in shell, which keeps running underneath.
    const host = document.createElement('main');
    host.id = 'saved-summary-test';
    host.className = 'v8-ui';
    host.style.cssText = 'position:fixed;inset:0;z-index:2147483000;display:flex;flex-direction:column;overflow:hidden;'
        + 'background:var(--brand-canvas);color:var(--ui-text)';
    document.body.append(host);
    const app = createApp(defineComponent({ components: { SavedSummary }, setup: () => ({ client }),
        template: `<section class="clinic-recording-view ploudrli-recorder v8-page"><div class="recorder-complete"><h1>Aufnahme gespeichert</h1>
                   <SavedSummary :client="client" dictation-id="dict-1" />
                   <div class="recorder-complete-actions">
                     <button type="button" class="button recorder-primary">Weitere Aufnahme vorbereiten</button>
                   </div></div></section>` }));
    app.mount(host);
    window.savedFixture = { calls, unmount: () => app.unmount() };
}"""

WAITING = {'outcome': 'ok', 'data': {'status': 'waiting_for_transcription', 'text': None, 'may_generate': False}}
QUEUED = {'outcome': 'ok', 'data': {'status': 'queued', 'text': None, 'may_generate': False}}
READY = {'outcome': 'ok', 'data': {'status': 'ready', 'may_generate': False,
                                   'text': '### Anlass\n\n- **Synthetischer** Termin\n\n<em>Nur Text</em>\n\n'
                                           + '\n\n'.join(
                                               f'Absatz {number}. Der Text bleibt lesbar und liegt vor der nächsten Aktion.'
                                               for number in range(1, 41))}}

SHOTS = Path(__file__).resolve().parents[2] / '.wp' / 'shots'

# The follow-up stays in the reading order: no line of the summary intersects the button,
# the button follows the text, and the shell can scroll it into view.
SAVED_LAYOUT = """() => {
    const host = document.getElementById('saved-summary-test');
    const section = host.querySelector('.ploudrli-recorder');
    const scroller = [section, host].find((el) => el && el.scrollHeight > el.clientHeight + 2) || section || host;
    const button = host.querySelector('.recorder-complete-actions button');
    const actions = host.querySelector('.recorder-complete-actions');
    const summary = host.querySelector('[data-testid=saved-summary]');
    const texts = [...summary.querySelectorAll('h2, p, li')];
    const hits = [];
    const max = Math.max(0, scroller.scrollHeight - scroller.clientHeight);
    const overlaps = (a, b) => a.bottom > b.top + 1 && a.top < b.bottom - 1 && a.right > b.left + 1 && a.left < b.right - 1;
    for (const fraction of [0, 0.25, 0.5, 0.75, 1]) {
        scroller.scrollTop = fraction * max;
        const box = button.getBoundingClientRect();
        for (const node of texts) {
            const rect = node.getBoundingClientRect();
            if (rect.width < 1 || rect.height < 1) continue;
            if (overlaps(rect, box)) hits.push((node.textContent || '').slice(0, 48));
        }
    }
    button.scrollIntoView({ block: 'nearest' });
    const box = button.getBoundingClientRect();
    const frame = scroller.getBoundingClientRect();
    button.focus({ focusVisible: true });
    const focus = getComputedStyle(button);
    return {
        hits,
        height: box.height,
        position: getComputedStyle(actions).position,
        overflow: host.scrollWidth <= host.clientWidth + 1 && scroller.scrollWidth <= scroller.clientWidth + 1,
        buttonAfter: Boolean(summary.compareDocumentPosition(button) & Node.DOCUMENT_POSITION_FOLLOWING),
        reachable: box.height >= 48 && box.top >= frame.top - 1 && box.bottom <= frame.bottom + 1,
        outline: focus.outlineStyle,
        outlineWidth: parseFloat(focus.outlineWidth) || 0,
    };
}"""


def _phone(browser, base):
    page = mount._login(browser, base, mount.TYPIST)
    page.set_viewport_size({'width': 390, 'height': 844})
    page.clock.install(time=1_700_000_000_000)
    return page


def test_phone_saved_screen_waits_for_summary_then_shows_it(live_server):
    base, _ = live_server
    with sync_playwright() as playwright:
        browser = mount._launch(playwright)
        try:
            page = _phone(browser, base)
            page.evaluate(MOUNT_SAVED, [WAITING, QUEUED, READY])
            card = page.get_by_test_id('saved-summary')
            expect(card.get_by_role('status')).to_have_text(
                'Zusammenfassung wird erstellt – das kann 1 bis 3 Minuten dauern.')
            expect(page.get_by_role('button', name='Weitere Aufnahme vorbereiten')).to_be_visible()
            page.clock.run_for(4100)
            expect(card.get_by_role('status')).to_have_text(
                'Zusammenfassung wird erstellt – das kann 1 bis 3 Minuten dauern.')
            page.clock.run_for(4100)
            expect(card.get_by_role('heading', name='Anlass')).to_be_visible()
            expect(card.locator('strong')).to_have_text('Synthetischer')
            expect(card.get_by_text('<em>Nur Text</em>', exact=True)).to_be_visible()
            expect(card.locator('em, a, img')).to_have_count(0)
            expect(card).to_contain_text('Ihr Diktattext bleibt unverändert.')
            expect(card.get_by_role('status')).to_have_count(0)
            page.clock.run_for(20_000)
            assert page.evaluate('window.savedFixture.calls') == ['/dictations/dict-1/summary'] * 3
            assert card.evaluate('e => e.getBoundingClientRect().right <= innerWidth && e.scrollWidth <= e.clientWidth')
            assert page.get_by_role('button', name='Weitere Aufnahme vorbereiten').evaluate(
                'e => e.getBoundingClientRect().height >= 48')
            SHOTS.mkdir(parents=True, exist_ok=True)
            for width, height, font, name in (
                (390, 844, '100%', 'saved-390x844-100.png'),
                (390, 844, '200%', 'saved-390x844-200.png'),
                (320, 640, '100%', 'saved-320x640-100.png'),
                (320, 640, '200%', 'saved-320x640-200.png'),
                (1440, 900, '100%', 'saved-1440x900-100.png'),
            ):
                page.set_viewport_size({'width': width, 'height': height})
                page.evaluate('(font) => { document.documentElement.style.fontSize = font; }', font)
                layout = page.evaluate(SAVED_LAYOUT)
                page.screenshot(path=str(SHOTS / name))
                assert layout['hits'] == [], (name, layout)
                assert layout['height'] >= 48, (name, layout)
                assert layout['position'] not in ('sticky', 'fixed'), (name, layout)
                assert layout['overflow'], (name, layout)
                assert layout['buttonAfter'], (name, layout)
                assert layout['reachable'], (name, layout)
                assert layout['outline'] != 'none' and layout['outlineWidth'] >= 3, (name, layout)
            page.evaluate('window.savedFixture.unmount()')
            page.clock.run_for(20_000)
            assert len(page.evaluate('window.savedFixture.calls')) == 3
            assert not page.js_errors
        finally:
            browser.close()


@pytest.mark.parametrize('response,shown', [
    ({'outcome': 'ok', 'data': {'status': 'failed', 'text': None, 'may_generate': False}}, 'failed'),
    ({'outcome': 'permission', 'status': 404, 'data': None}, None),
    ({'outcome': 'ok', 'data': {'status': 'empty', 'text': None, 'may_generate': True}}, None),
])
def test_phone_saved_screen_without_summary_stays_calm(live_server, response, shown):
    base, _ = live_server
    with sync_playwright() as playwright:
        browser = mount._launch(playwright)
        try:
            page = _phone(browser, base)
            page.evaluate(MOUNT_SAVED, [response])
            expect(page.get_by_role('button', name='Weitere Aufnahme vorbereiten')).to_be_visible()
            page.clock.run_for(60_000)
            card = page.get_by_test_id('saved-summary')
            if shown == 'failed':
                expect(card.get_by_role('status')).to_have_text(
                    'Die Zusammenfassung konnte nicht erstellt werden. Die Aufnahme ist gespeichert.')
                assert len(page.evaluate('window.savedFixture.calls')) == 1
            else:
                # No running summary: the phone shows nothing and stops asking after a short grace period.
                expect(card).to_have_count(0)
                calls = len(page.evaluate('window.savedFixture.calls'))
                assert calls == (1 if response['outcome'] != 'ok' else 8)
            assert not page.js_errors
        finally:
            browser.close()
