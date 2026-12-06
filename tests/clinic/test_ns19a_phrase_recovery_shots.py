"""NS-19a screenshot helper for phrase recovery (not an acceptance oracle).

Run via `.wp/shots_ns19a.py` (sets NS19A_SHOTS=1). Skipped in normal pytest.
"""

from __future__ import annotations

import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

import pytest
from flask import jsonify
from flask_login import login_required
from flask_wtf.csrf import generate_csrf
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from src.clinic import live_session
from src.database import db
from test_audit_live_recovery_api import NOW, _save, recovery  # noqa: F401
from test_audit_live_recovery_browser import MOUNT, _confirmed  # noqa: F401
from test_audit_live_session_browser import ROOT, _theme
from test_wp_mount_correction import _launch

SHOTS = ROOT / ".wp" / "shots"

pytestmark = pytest.mark.skipif(
    os.environ.get("NS19A_SHOTS") != "1",
    reason="NS-19a shot helper; run via .wp/shots_ns19a.py",
)


def test_ns19a_phrase_recovery_shots(recovery) -> None:  # noqa: F811
    flask, store, _grants, dictation, _foreign, owner, _viewer, _client = recovery
    flask.static_folder = str(ROOT / "static")
    flask.add_url_rule("/live-proof", "live_proof", login_required(lambda: MOUNT))
    flask.add_url_rule("/api/csrf-token", "csrf_token", login_required(
        lambda: jsonify(csrf_token=generate_csrf())))
    server = make_server("127.0.0.1", 0, flask, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    SHOTS.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    try:
        with sync_playwright() as playwright:
            browser = _launch(playwright)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            assert context.request.get(f"{base}/login/{owner}").ok
            with page.expect_response(
                lambda response: urlsplit(response.url).path.endswith("/resume"), timeout=5000,
            ):
                navigation = page.goto(f"{base}/live-proof?dictation={dictation}")
                assert navigation is not None and navigation.ok
            expect(page.get_by_test_id("clinic-live-view")).to_have_attribute("data-phase", "idle")
            page.locator("link[rel=stylesheet]").evaluate_all(
                'links => { if (!links.every(link => link.sheet?.cssRules.length)) throw Error("Missing CSS"); }'
            )
            _theme(page, "light")
            page.evaluate("scrollTo(0, 0)")
            empty = SHOTS / "ns19a-phrase-recovery-empty-1440-light.png"
            page.screenshot(path=empty, full_page=True, animations="disabled", caret="hide")
            written.append(empty)

            with flask.app_context():
                sid = live_session.start(dictation, owner, NOW).id
                db.session.commit()
                receipt = None
                for sequence in range(1, 4):
                    receipt = _save(store, dictation, sid, owner, sequence, receipt)
                live_session.end(sid, owner, NOW)
                live_session.start(dictation, owner, NOW)
                db.session.commit()

            page.reload()
            expect(page.get_by_test_id("clinic-live-view")).to_have_attribute("data-phase", "paused")
            rows = _confirmed(page, 3)
            expect(rows.nth(0).locator("audio[controls]")).to_be_visible()
            for theme in ("light", "dark"):
                _theme(page, theme)
                page.evaluate("scrollTo(0, 0)")
                path = SHOTS / f"ns19a-phrase-recovery-rows-1440-{theme}.png"
                page.screenshot(path=path, full_page=True, animations="disabled", caret="hide")
                written.append(path)
            browser.close()
    finally:
        server.shutdown()
        thread.join()
        server.server_close()

    assert len(written) == 3
    assert all(path.is_file() and path.stat().st_size > 0 for path in written)
    print("shots:", ", ".join(path.name for path in written))
