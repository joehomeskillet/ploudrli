"""Real P03/P07 release workflow using only synthetic accounts and the local MockKIS profile."""
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import re
from urllib.parse import urljoin
from uuid import UUID, uuid4
import wave

import pytest
from playwright.sync_api import expect, sync_playwright
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import test_wp_mount_correction as mount
from test_wp_mount_correction import live_server  # noqa: F401


KIS_PROBE = r'''
import os
from pathlib import Path
from src.clinic.kis import MockKisAdapter

def unexpected_kis_delivery(*args):
    (Path(os.environ['CLINIC_ORIGINALS_ROOT']).parent / 'kis-delivery-attempted').touch()
    raise AssertionError('KIS delivery attempted during default read-only workflow')

MockKisAdapter.deliver = unexpected_kis_delivery
'''


@pytest.fixture
def review_scene(request, monkeypatch):
    """Capture the existing synthetic server's database for seed and final persistence checks."""
    from src.clinic import workflow
    from src.clinic.models import ClinicContextRevision, ClinicDictation, ClinicOriginal
    from src.models import Recording

    audio_bytes = BytesIO()
    with wave.open(audio_bytes, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(b"\x01\x00" * 16000 * 4)
    audio = audio_bytes.getvalue()
    # The shared correction harness normally seeds an intentionally unavailable original.
    receipt = 'content_hash="o" * 64, size_bytes=1000'
    assert receipt in mount.SERVER
    server = mount.SERVER.replace(receipt, f"content_hash={sha256(audio).hexdigest()!r}, size_bytes={len(audio)}")
    server = server.replace('    rec = Recording(',
                            "    pools.allow(author.id, 'own', actor_id=admin.id, actions=('export',))\n"
                            '    rec = Recording(')
    server = server.replace('server = make_server', KIS_PROBE + '\nserver = make_server')
    monkeypatch.setattr(mount, "SERVER", server)
    database = {}
    original_env = mount._env

    def local_profile(path, clinic):
        env = original_env(path, clinic)
        database["url"] = env["SQLALCHEMY_DATABASE_URI"]
        database["originals"] = path / "review-audio"
        env["CLINIC_ORIGINALS_ROOT"] = str(database["originals"])
        env.pop('CLINIC_KIS_DELIVERY_ENABLED', None)
        return {**env, "CLINIC_PROFILE": "staging", "SPEAKR_SKIP_BACKGROUND_TASKS": "true",
                "TRANSCRIPTION_BASE_URL": "http://127.0.0.1:9/v1"}

    monkeypatch.setattr(mount, "_env", local_profile)
    base, did = request.getfixturevalue("live_server")
    engine = create_engine(database["url"])
    with Session(engine) as session:
        row = session.get(ClinicDictation, did)
        original = session.query(ClinicOriginal).filter_by(dictation_id=did).one()
        media = Path(database["originals"]) / original.storage_key
        media.parent.mkdir(parents=True, exist_ok=True)
        media.write_bytes(audio)
        # An imported case reference without a consumed KIS grant is untrusted.
        session.add(ClinicContextRevision(dictation_id=did, source_system="synthetic",
                                          tenant_scope="test", case_ref="SYN-0000", patient_ref="opaque"))
        rec = Recording(user_id=row.author_user_id, title="Separate synthetic rule")
        session.add(rec)
        session.flush()
        other = ClinicDictation(recording_id=rec.id, author_user_id=row.author_user_id, pool_id=row.pool_id)
        session.add(other)
        session.flush()
        session.add(workflow.ClinicWorkflowDictation(id=other.id, author_user_id=row.author_user_id,
                                                     pool_id=row.pool_id, status=workflow.DRAFT))
        other_id = other.id
        session.commit()
    try:
        yield base, did, other_id, engine
        assert not (database['originals'].parent / 'kis-delivery-attempted').exists()
    finally:
        engine.dispose()


def _get(page, path):
    reply = page.request.get(path)
    assert reply.status == 200, reply.text()
    return reply.json()


def _headers(page, base):
    return {"X-CSRF-Token": _get(page, base + "/api/csrf-token")["csrf_token"],
            "Idempotency-Key": str(uuid4())}


def _publish(admin, base, path, approvers):
    policy = path + "/acceptance-policy"
    old = _get(admin, policy)["version"]
    reply = admin.request.put(policy, headers=_headers(admin, base) | {"If-Match": f'"{old}"'},
                              data={"acceptance_required": True, "approver_ids": approvers})
    assert reply.status == 200, reply.text()


def _command(page, base, did, review, name, fields):
    return page.request.post(base + "/api/clinic/v1/parity/commands", headers=_headers(page, base),
                             data={"command": name, "request_id": str(uuid4()),
                                   "expected_revision": review["revision"] + 1,
                                   "payload": {"dictation_id": did, **fields}})


def _capture(page, focus, dest, state, *, modal=False):
    original_dark = page.locator('html').evaluate("node => node.classList.contains('dark')")
    for theme in ('light', 'dark'):
        page.set_viewport_size({'width': 1440, 'height': 900})
        if page.locator('html').evaluate("node => node.classList.contains('dark')") != (theme == 'dark'):
            if modal:
                page.locator('html').evaluate("(node, dark) => node.classList.toggle('dark', dark)", theme == 'dark')
            else:
                avatar = page.locator('button[data-user-menu-toggle]')
                avatar.click()
                page.locator('button.v8-theme').click()
                avatar.click()
        expect(page.locator('html.dark')).to_have_count(int(theme == 'dark'))
        for width, height in ((1440, 900), (1280, 720)):
            page.set_viewport_size({'width': width, 'height': height})
            focus.evaluate("node => node.scrollIntoView({block: 'center', behavior: 'instant'})")
            if dest is not None:
                page.screenshot(path=dest / f'{state}-{width}x{height}-{theme}.png', animations='disabled')
    if modal:
        page.locator('html').evaluate("(node, dark) => node.classList.toggle('dark', dark)", original_dark)


def _check_review_step(page, review, state, expected, *, focus_step=None):
    # In a dialog the main action is the filled .accent button of the dialog standard (owner 2026-12-04)
    primary = review.locator('button:is(.primary, .accent):visible:enabled')
    if expected:
        expect(primary).to_have_count(1)
        expect(primary).to_have_text(expected)
    else:
        expect(primary).to_have_count(0)
    if focus_step:
        expect(review.locator('[aria-current=step]')).to_contain_text(focus_step)

    dest = os.environ.get('P07_STEPS_OUT')
    if not dest:
        return
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    html = page.locator('html')
    was_dark, old_font = html.evaluate("node => [node.classList.contains('dark'), node.style.fontSize]")
    old_viewport = page.viewport_size
    try:
        page.set_viewport_size({'width': 1440, 'height': 900})
        page.evaluate("window.scrollTo(0, 0)")
        for theme in ('light', 'dark'):
            html.evaluate("(node, dark) => node.classList.toggle('dark', dark)", theme == 'dark')
            assert html.evaluate('node => node.scrollWidth <= node.clientWidth')
            if expected:
                assert primary.evaluate('node => node.getBoundingClientRect().height') >= 44
                assert primary.evaluate('''node => {
                    const headerAction = document.querySelector('[data-testid=nav-clinic-new]');
                    const background = getComputedStyle(node).backgroundColor;
                    const header = getComputedStyle(headerAction);
                    return background !== getComputedStyle(node.closest('.panel')).backgroundColor
                        && background !== header.backgroundColor
                        && header.color === getComputedStyle(document.querySelector('.review-steps h3')).color;
                }''')
            page.screenshot(path=dest / f'{state}-1440x900-100-{theme}.png', animations='disabled')
    finally:
        html.evaluate("(node, [dark, font]) => { node.classList.toggle('dark', dark); node.style.fontSize = font; }", [was_dark, old_font])
        page.set_viewport_size(old_viewport)

    # The phone route intentionally never mounts P07. Reuse its rendered desktop DOM and linked CSS
    # in a separate page to test narrow reflow without changing the application's route guard.
    narrow = page.context.new_page()
    try:
        markup = _output_dom(page, '[data-testid="clinic-review-view"]').replace(
            '<head>', f'<head><base href="{urljoin(page.url, "/")}">', 1)
        assert 'data-testid="clinic-review-view"' in markup
        narrow.set_content(markup, wait_until='domcontentloaded')
        root = narrow.get_by_test_id('clinic-review-view')
        modal = root.locator('dialog[open]')
        if modal.count():
            modal.evaluate('dialog => { dialog.close(); dialog.showModal(); }')
            expect(modal.get_by_role('checkbox', checked=True)).to_have_count(2)
        capture_target = modal if modal.count() else root.get_by_test_id('actions')
        for width, height, scale in ((390, 844, 100), (390, 844, 200), (320, 640, 100)):
            narrow.set_viewport_size({'width': width, 'height': height})
            narrow.evaluate("scale => { document.documentElement.classList.remove('dark'); document.documentElement.style.fontSize = scale + '%'; }", scale)
            primary = root.locator('button.primary:visible:enabled')
            focus = primary if scale == 200 and expected and not modal.count() else capture_target
            focus.evaluate("node => node.scrollIntoView({block: 'center', behavior: 'instant'})")
            assert narrow.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
            assert root.evaluate('node => node.scrollWidth <= node.clientWidth')
            if expected:
                assert primary.evaluate('node => node.getBoundingClientRect().height') >= 48
            narrow.screenshot(path=dest / f'{state}-{width}x{height}-{scale}-light.png', animations='disabled')
    finally:
        narrow.close()


def _output_dom(page, selector=None):
    return page.evaluate('''selector => {
        const html = document.documentElement.cloneNode(true);
        if (selector) {
            const boxes = html.querySelectorAll('input[type=checkbox]');
            document.querySelectorAll('input[type=checkbox]').forEach((input, i) => boxes[i].toggleAttribute('checked', input.checked));
            const view = html.querySelector(selector);
            const mount = view.closest('[data-testid=clinic-dictation-mount]').cloneNode(false);
            mount.append(view);
            html.querySelector('#app').replaceChildren(mount);
        }
        html.querySelectorAll('script').forEach(node => node.remove());
        for (const link of html.querySelectorAll('link[rel=stylesheet]')) {
            const sheet = Array.from(document.styleSheets).find(sheet => sheet.href === link.href);
            try {
                const style = document.createElement('style');
                style.textContent = Array.from(sheet.cssRules, rule => rule.cssText).join('\\n');
                link.replaceWith(style);
            } catch {
                link.remove();
            }
        }
        return '<!doctype html>\\n' + html.outerHTML;
    }''', selector)


def _open_output(page, dictation_id):
    if not page.url.endswith('#/aufnahmen'):
        page.goto(page.url.split('#', 1)[0] + '#/aufnahmen', wait_until='commit')
    expect(page.get_by_test_id('clinic-recordings-view')).to_be_visible(timeout=30000)
    page.locator(f'[data-testid=open-link][data-id="{dictation_id}"]').click()
    page.get_by_test_id('clinic-dictation-link-output').click()
    output = page.get_by_test_id('output-view')
    close = page.get_by_test_id('session-review-close')
    expect(output.or_(close)).to_be_visible(timeout=30000)
    if close.is_visible():
        close.click()
    expect(output).to_be_visible(timeout=30000)
    return output


def _copy_p16(page, output, binding):
    with page.expect_response(lambda r: '/clipboard/' in r.url and r.request.method == 'GET') as prepared:
        with page.expect_response(lambda r: r.url.endswith('/outcome') and '/clipboard/' in r.url) as outcome:
            output.get_by_role('button', name='Als Text kopieren').click()
    assert prepared.value.ok and outcome.value.ok
    assert f'binding={binding}' in prepared.value.url
    assert prepared.value.headers.get('x-clipboard-label') == ('Arbeitskopie' if binding == 'working_copy' else None)
    assert page.evaluate('navigator.clipboard.readText()') == 'Synthetischer und fachlich geprüfter Testtext.'


def _download_report(page, output, fmt, job, dest):
    target = output.locator(f'[data-target={fmt}]')
    with page.expect_download() as downloaded:
        target.get_by_role('link', name='Herunterladen', exact=True).click()
    assert downloaded.value.suggested_filename.endswith(f'.{fmt}')
    path = dest / f'released-report.{fmt}'
    downloaded.value.save_as(path)
    assert sha256(path.read_bytes()).hexdigest() == job['sha256']


def test_review_and_release_current_bound_versions(review_scene, tmp_path):
    from src.clinic.models import ClinicDelivery, ClinicDictation, ClinicRelease
    from src.clinic.output import ClinicOutputReceipt
    from src.models import AuditEvent, ProcessingJob

    base, did, other, engine = review_scene
    path = f"{base}/api/clinic/v1/dictations/{did}"
    evidence = os.environ.get('V8_BROWSER_OUT')
    artifacts = Path(evidence) / 'v8-130' if evidence else None
    if artifacts is not None:
        artifacts.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=['--no-sandbox'], executable_path=os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE') or None)
        try:
            page = mount._login(browser, base, mount.TYPIST)
            admin = mount._login(browser, base, "admin213@local.test")
            output_page = mount._login(browser, base, 'author213@local.test')
            output_page.context.grant_permissions(['clipboard-read', 'clipboard-write'], origin=base)
            output = _open_output(output_page, did)
            expect(output.get_by_test_id('not-released')).to_be_visible()
            expect(output.get_by_role('button', name='Als Text kopieren')).to_have_count(0)
            expect(output.locator('[data-target=kis]')).to_have_count(0)
            _capture(output_page, output, artifacts, 'p16-unreleased')
            detail = _get(page, path + "/detail")
            typist, author = detail["takeover"]["user_id"], detail["author"]["user_id"]
            initial = _get(page, path + "/review")
            # The caller is allowed to release but has not acquired any lease yet.
            body = initial["binding"]["release"] | {"lease_id": str(uuid4()), "lease_generation": 1,
                                                     "confirmed_content": True, "confirmed_context": True}
            refused = page.request.post(path + "/releases", data=body,
                                        headers=_headers(page, base) | {"If-Match": initial["etag"]})
            assert (refused.status, refused.json()["code"]) == (409, "LEASE_CONFLICT")

            page.locator(f'[data-testid=open-link][data-id="{did}"]').click()
            text = page.get_by_test_id("text")
            page.locator("[data-action=acquire]").click()
            expect(text).to_be_editable()
            text.fill("Synthetischer und fachlich geprüfter Testtext.")
            page.get_by_test_id("save").click()
            expect(page.get_by_test_id("save-state")).to_have_attribute("data-state", "saved")

            current = _get(page, path + "/review")
            held = _get(page, path + "/leases")
            release = current["binding"]["release"] | {"original_version_id": current["binding"]["audio_revision_id"],
                                                        "confirmed_content": True, "confirmed_context": True,
                                                        "lease_id": held["lease_id"], "lease_generation": held["generation"]}
            denied = page.request.post(path + "/releases", data=release,
                                       headers=_headers(page, base) | {"If-Match": current["etag"]})
            assert (denied.status, denied.json()["code"]) == (422, "UNTRUSTED_CONTEXT")
            trusted = page.request.post(path + "/context", headers=_headers(page, base),
                                        data={"case_reference": "SYN-0130"})
            assert trusted.status == 201, trusted.text()
            output_page.get_by_test_id('clinic-dictation-back').click()
            output = _open_output(output_page, did)
            expect(output.get_by_text('Arbeitskopie · Ohne Freigabe')).to_be_visible()
            _copy_p16(output_page, output, 'working_copy')
            with Session(engine) as session:
                assert session.query(ClinicRelease).filter_by(dictation_id=did).count() == 0
                receipt = session.query(ClinicOutputReceipt).filter_by(dictation_id=did).one()
                assert (receipt.actor_user_id, receipt.transcript_revision_id) == (
                    author, current['binding']['text_revision_id'])

            _publish(admin, base, path, [author])
            stale = _get(page, path + "/review")["binding"]["acceptance_rule_id"]
            other_path = f"{base}/api/clinic/v1/dictations/{other}"
            _publish(admin, base, other_path, [typist])
            foreign = _get(page, other_path + "/detail")["binding"]["acceptanceRuleId"]
            _publish(admin, base, path, [typist])
            ready = _get(page, path + "/review")
            binding = ready["binding"]
            rule = binding["acceptance_rule_id"]
            assert len({rule, stale, foreign}) == 3 and all(UUID(i).version == 5 for i in (rule, stale, foreign))
            fields = {k: binding[k] for k in ("text_revision_id", "context_revision_id", "acceptance_rule_id")}
            for invalid in (stale, foreign):
                refused = _command(page, base, did, ready, "request_acceptance", fields | {"acceptance_rule_id": invalid})
                assert (refused.status, refused.json()["code"]) == (409, "REVISION_CONFLICT"), refused.text()
                assert _get(page, path + "/review")["revision"] == ready["revision"]

            page.get_by_test_id("clinic-dictation-link-detail").click()
            session_review = page.get_by_role("dialog", name="Wörter und Sprachbefehle prüfen")
            edit = page.get_by_test_id("clinic-detail-view").locator(".clinic-lease").get_by_role(
                "button", name="Übernehmen und bearbeiten", exact=True
            )
            expect(edit).to_be_visible()
            expect(edit).to_be_enabled()
            expect(page.get_by_test_id("session-vocabulary-review")).to_have_count(0)
            expect(session_review).not_to_be_visible()
            # Acquiring the lease refreshes P03. Publish only after that read bound the old rule.
            with page.expect_response(lambda r: r.url == path + "/detail" and r.request.method == "GET") as loaded:
                with page.expect_response(lambda r: r.url == path + "/leases" and r.request.method == "POST") as acquired:
                    edit.click()
            assert acquired.value.ok, acquired.value.text()
            assert loaded.value.json()["binding"]["acceptanceRuleId"] == rule
            expect(page.get_by_test_id("clinic-detail-view")).to_have_attribute("aria-busy", "false")
            submit = page.get_by_role("button", name="Zur Abnahme einreichen", exact=True)
            expect(submit).to_be_enabled()
            def publish_before_submit(route):
                _publish(admin, base, path, [author, typist])
                route.continue_()

            page.route("**/parity/commands", publish_before_submit, times=1)
            with page.expect_response(lambda r: r.url.endswith("/parity/commands") and r.request.method == "POST") as outdated:
                submit.click()
            assert outdated.value.request.post_data_json["payload"]["acceptance_rule_id"] == rule
            assert (outdated.value.status, outdated.value.json()["code"]) == (409, "REVISION_CONFLICT")
            rule = _get(page, path + "/review")["binding"]["acceptance_rule_id"]
            assert rule != binding["acceptance_rule_id"]
            with page.expect_response(lambda r: r.url.endswith("/detail") and r.request.method == "GET"):
                page.get_by_role("button", name="Aktuellen Stand laden", exact=True).click(timeout=4000)
            with page.expect_response(lambda r: r.url.endswith("/parity/commands") and r.request.method == "POST") as sent:
                page.get_by_role("button", name="Zur Abnahme einreichen", exact=True).click()
            assert sent.value.status == 200, sent.value.text()
            assert sent.value.request.post_data_json["payload"]["acceptance_rule_id"] == rule
            waiting = _get(page, path + "/review")
            assert waiting["status"] == "abzunehmen"
            outsider = mount._login(browser, base, mount.STRANGER)
            denied = _command(outsider, base, did, waiting, "decide_acceptance",
                              {"text_revision_id": binding["text_revision_id"], "decision": "accept"})
            assert (denied.status, denied.json()["code"]) == (403, "POLICY_DENIED")

            page.get_by_test_id("clinic-dictation-link-review").click()
            review = page.get_by_test_id("clinic-review-view")
            player = review.get_by_test_id("player")
            expect(player).to_be_visible(timeout=30000)
            expect(player).to_have_role("group")
            expect(review.get_by_role("group", name="Wiedergabe")).to_be_visible()
            details = review.get_by_text('Fassungen und bisherige Entscheidungen', exact=True)
            reviewed = review.get_by_test_id('reviewed')
            expect(reviewed).not_to_be_visible()
            details.click()
            expect(reviewed).to_have_text(binding['text_revision_id'])
            expect(review.get_by_role("group", name="Abnahme", exact=True)).to_be_visible()
            details.click()
            expect(review.get_by_role("group", name="Bearbeitungssperre").get_by_role("status")).to_be_attached(
                timeout=30000
            )
            review_text = review.get_by_test_id("review-text")
            assert not review_text.get_attribute("aria-label")
            expect(review_text.get_by_role("group", name="Prüftext")).to_be_visible()
            audio = review.locator("audio")
            expect(audio).to_have_attribute("src", re.compile(binding["audio_revision_id"]))
            # The native controls are gone (shared clinic player): the keyboard path is its play button.
            expect(audio).to_be_hidden()
            play = player.get_by_role("button", name="Wiedergabe starten")
            play.focus()
            expect(play).to_be_focused()
            play.press("Space")
            page.wait_for_function("document.querySelector('[data-testid=clinic-review-view] audio').currentTime > 0.2")
            player.get_by_role("button", name="Wiedergabe pausieren").press("Space")
            expect(audio).to_have_js_property("paused", True)
            acceptance = review.locator("[data-action=accept]")
            expect(acceptance).to_be_disabled()
            expect(review.locator("#crv-why-accept")).to_be_visible()
            expect(acceptance).to_have_accessible_description(re.compile("Prüfung beginnen"))
            steps = review.get_by_role('list', name='Schritte zur Freigabe')
            expect(steps.get_by_role('listitem')).to_have_count(3)
            expect(steps.get_by_text('Die Fassung muss zuerst abgenommen werden.')).to_be_visible()
            _check_review_step(page, review, '01-pruefung', 'Prüfung beginnen', focus_step='Prüfung beginnen')
            with page.expect_response(lambda r: r.url.endswith("/leases") and r.request.method == "POST") as review_lease:
                review.get_by_test_id("begin-review").click()
            assert review_lease.value.ok, review_lease.value.text()
            expect(acceptance).to_be_enabled()
            expect(acceptance).to_be_focused()
            expect(steps.get_by_text('Die Prüfung wurde begonnen.')).to_be_visible()
            _check_review_step(page, review, '02-abnahme', 'Freigeben', focus_step='Fassung abnehmen')
            # A trusted new case also invalidates the already rendered P07 decision.
            context_update = page.request.post(path + "/context", headers=_headers(page, base),
                                               data={"case_reference": "SYN-0131"})
            assert context_update.status == 201, context_update.text()
            review.locator("[data-action=accept]").click()
            with page.expect_response(lambda r: r.url.endswith("/parity/commands") and r.request.method == "POST") as stale_decision:
                review.get_by_test_id("confirm").click()
            assert (stale_decision.value.status, stale_decision.value.json()["code"]) == (409, "REVISION_CONFLICT")
            review.get_by_test_id("cancel").click()
            expect(review.get_by_test_id("reload")).to_be_focused()
            with page.expect_response(lambda r: r.url.endswith("/review") and r.request.method == "GET") as refreshed:
                review.get_by_test_id("reload").click()
            refreshed_binding = refreshed.value.json()["binding"]
            assert refreshed_binding["context_revision_id"] != binding["context_revision_id"]
            binding = refreshed_binding
            review.locator("[data-action=accept]").click()
            expect(review.locator('#crv-confirm')).to_be_visible()
            expect(review.get_by_test_id('cancel')).to_be_focused()
            _check_review_step(page, review, '02-abnahme-bestaetigen', 'Bestätigen', focus_step='Fassung abnehmen')
            review.get_by_test_id('cancel').click()
            expect(acceptance).to_be_focused()
            acceptance.click()
            with page.expect_response(lambda r: r.url.endswith("/parity/commands") and r.request.method == "POST") as accepted:
                review.get_by_test_id("confirm").click()
            assert accepted.value.status == 200, accepted.value.text()
            assert _get(page, path + "/review")["status"] == "abgenommen"
            expect(steps.get_by_text('Diese Fassung wurde abgenommen.')).to_be_visible()
            _check_review_step(page, review, '03-fertigstellen', 'Fertigstellen', focus_step='Diktat fertigstellen')
            review.locator("[data-action=release]").click()
            expect(review.get_by_role("checkbox")).to_have_count(2)
            for checkbox in review.get_by_role("checkbox").all():
                checkbox.check()
            dialog = review.get_by_role('dialog', name='Fertigstellen')
            expect(dialog.get_by_text(re.compile(r'\bKIS\b'))).to_have_count(0)
            _check_review_step(page, review, '03-fertigstellen-bestaetigen', 'Ohne Ausgabe fertigstellen')
            _capture(page, dialog, artifacts, 'p07-confirm', modal=True)
            page.set_viewport_size({"width": 1440, "height": 900})
            if artifacts is not None:
                page.screenshot(path=artifacts / "p07-confirm-1440.png")
            with Session(engine) as session:
                recording_id = session.get(ClinicDictation, did).recording_id
                prior_audit = {item.id: item.to_dict() for item in
                               session.query(AuditEvent).filter_by(recording_id=recording_id)}
                assert prior_audit
            with page.expect_response(lambda r: r.url.endswith("/releases") and r.request.method == "POST") as released:
                dialog.get_by_role("button", name="Ohne Ausgabe fertigstellen").click()
            assert released.value.status == 201, released.value.text()
            expect(dialog.get_by_role("status").filter(has_text="Das Diktat ist fertiggestellt.")).to_be_visible()
            dialog.get_by_role("button", name="Schliessen", exact=True).click()
            expect(review).to_have_count(0)
            finished_row = page.locator(f'[data-testid=open-link][data-id="{did}"]')
            expect(finished_row.get_by_test_id("recording-status")).to_have_text("Arbeitsstand: Fertiggestellt")
            assert _get(page, path + "/review")["status"] == "fertiggestellt"
            with Session(engine) as session:
                row = session.query(ClinicRelease).filter_by(dictation_id=did).one()
                assert (row.audio_revision_id, row.transcript_revision_id, row.context_revision_id, row.actor_user_id) == (
                    binding["audio_revision_id"], binding["text_revision_id"], binding["context_revision_id"], typist)
                assert session.get(ProcessingJob, released.value.json()['job_id']).job_type == 'clinic_finalize'
                assert session.query(ProcessingJob).filter_by(recording_id=recording_id, job_type='clinic_output').count() == 0
                assert session.query(ClinicDelivery).count() == 0
                assert all(session.get(AuditEvent, key).to_dict() == value for key, value in prior_audit.items())
            page.locator(f'[data-testid=open-link][data-id="{did}"]').click()
            page.get_by_test_id("clinic-dictation-link-review").click()
            expect(review).to_be_visible()
            decision = review.get_by_role('heading', name='Schritte zur Freigabe', exact=True)
            expect(decision).to_be_visible()
            expect(steps.get_by_text('Das Diktat ist fertiggestellt.')).to_be_visible()
            _check_review_step(page, review, '04-abgeschlossen', None)
            expect(page.get_by_test_id("session-vocabulary-review")).to_have_count(0)
            expect(session_review).not_to_be_visible()
            _capture(page, decision, artifacts, 'p07-finished')
            output_page.evaluate('window.showSaveFilePicker = undefined')
            output_page.add_init_script('window.showSaveFilePicker = undefined')
            output_page.get_by_test_id('clinic-dictation-back').click()
            output = _open_output(output_page, did)
            expect(output.get_by_test_id('revision')).to_be_visible(timeout=30_000)
            expect(output.get_by_text('Arbeitskopie · Ohne Freigabe')).to_have_count(0)
            _copy_p16(output_page, output, row.id)
            with Session(engine) as session:
                receipts = session.query(ClinicOutputReceipt).filter_by(dictation_id=did).all()
                assert [(receipt.actor_user_id, receipt.transcript_revision_id) for receipt in receipts] == [
                    (author, row.transcript_revision_id)] * 2
            expect(output.locator('[data-target]')).to_have_count(5)
            for target in ('txt', 'docx', 'rtf', 'odt', 'mht'):
                expect(output.locator(f'[data-target={target}]')).to_have_count(1)
            expect(output.locator('[data-target=kis]')).to_have_count(0)
            _capture(output_page, output, artifacts, 'p16-released')
            with output_page.expect_response(lambda r: r.url.endswith('/exports') and r.request.method == 'POST') as exported:
                output.locator('[data-target=txt]').get_by_role('button', name='Ausgabe starten').click()
            assert (exported.value.status, exported.value.json()['status']) == (201, 'ready')
            _download_report(output_page, output, 'txt', exported.value.json(), tmp_path)
            for fmt in ('docx', 'odt'):
                with output_page.expect_response(
                    lambda r: r.url.endswith('/exports') and r.request.method == 'POST'
                ) as file_export:
                    output.locator(f'[data-target={fmt}]').get_by_role('button', name='Ausgabe starten').click()
                job = file_export.value.json()
                assert (file_export.value.status, job['status']) == (201, 'ready')
                _download_report(output_page, output, fmt, job, tmp_path)

            rtf = output.get_by_role('checkbox', name='Rich-Text-Dokument (RTF)')
            # OSD-Q-05 (clinic-spec/planning/owner-scope-deviations.json, 2026-11-27): no KIS delivery,
            # so the output view offers no KIS checkbox at all and nothing is persisted for it.
            kis = output.get_by_role('checkbox', name='KIS', exact=True)
            expect(kis).to_have_count(0)
            rtf.check()
            with output_page.expect_response(lambda r: r.url.endswith('/preferences/output') and r.request.method == 'PUT') as saved:
                output.get_by_role('button', name='Standardziele speichern').click()
            assert saved.value.status == 200, saved.value.text()
            expect(output.get_by_text('Standardziele gespeichert.')).to_be_visible()
            output_page.reload(wait_until='commit')
            output = _open_output(output_page, did)
            expect(rtf).to_be_checked()
            expect(kis).to_have_count(0)
            with output_page.expect_response(lambda r: r.url.endswith('/exports') and r.request.method == 'POST') as rendered:
                output.get_by_role('button', name='Ausgewählte ausgeben').click()
            assert rendered.value.request.post_data_json['format'] == 'rtf'
            assert (rendered.value.status, rendered.value.json()['status']) == (201, 'ready')
            expect(output.locator('[data-target=rtf] [role=status]')).to_have_text('Datei erzeugt')
            expect(output.locator('[data-phase=unavailable]')).to_have_count(0)
            with Session(engine) as session:
                assert session.query(ProcessingJob).filter_by(recording_id=recording_id, job_type='clinic_output').count() == 0
                assert session.query(ClinicDelivery).count() == 0
            _capture(output_page, output, artifacts, 'p091-rows')
            if artifacts is not None:
                (artifacts / 'p091-rows.html').write_text(_output_dom(output_page), encoding='utf-8')
            _download_report(output_page, output, 'rtf', rendered.value.json(), tmp_path)

            targets_pattern = '**/output-targets?file_formats=all'

            def empty_targets(route):
                reply = route.fetch()
                route.fulfill(response=reply, json={**reply.json(), 'targets': []})

            output_page.route(targets_pattern, empty_targets)
            output_page.get_by_test_id('clinic-dictation-back').click()
            output = _open_output(output_page, did)
            expect(output.get_by_text('Keine Ausgabeziele verfügbar.')).to_be_visible()
            _capture(output_page, output, artifacts, 'p091-empty')
            if artifacts is not None:
                (artifacts / 'p091-empty.html').write_text(_output_dom(output_page), encoding='utf-8')
            assert not output_page.js_errors
            assert not page.js_errors
        finally:
            browser.close()
