"""NS-02: Live wait feedback screenshots and empty-count copy (synthetic fixture)."""

from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[3]
FIXTURE = ROOT / 'tests' / 'clinic' / 'fixtures' / 'ns02-live-warten.html'
SHOTS = ROOT / '.wp' / 'shots'

STATES = (
    ('reload-empty', 'state-reload-empty'),
    ('recovering', 'state-recovering'),
    ('recognizing', 'state-recognizing'),
    ('done', 'state-done'),
)


@pytest.mark.skipif(not FIXTURE.is_file(), reason='NS-02 fixture missing')
def test_ns02_live_warten_fixture_copy_and_shots():
    assert FIXTURE.is_file()
    SHOTS.mkdir(parents=True, exist_ok=True)
    url = FIXTURE.resolve().as_uri()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        for width, height in ((1440, 900), (390, 844)):
            page = browser.new_page(viewport={'width': width, 'height': height})
            page.goto(url)
            expect(page.locator('[data-state="reload-empty"] [data-testid="live-phrase-count"]')).to_have_text(
                'Noch kein Satz gespeichert'
            )
            expect(page.locator('[data-state="recovering"] [data-testid="live-phrase-count"]')).to_have_text(
                'Sätze werden geladen …'
            )
            expect(page.locator('[data-state="recognizing"] [data-testid="live-announcement"]')).to_have_text(
                '2 Sätze werden noch erkannt …'
            )
            expect(page.locator('[data-state="done"] [data-testid="live-note"]')).to_have_text(
                'Alle Sätze sind gespeichert.'
            )
            expect(page.locator('text=0 Sätze')).to_have_count(0)
            for name, element_id in STATES:
                target = page.locator(f'#{element_id}')
                expect(target).to_be_visible()
                path = SHOTS / f'ns02-{name}-{width}.png'
                target.screenshot(path=str(path), animations='disabled')
                assert path.is_file() and path.stat().st_size > 0
            page.close()
        browser.close()
