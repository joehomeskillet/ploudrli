"""WP-ACC-14: managed web offline, live fencing and Unicode anchors (X4-005/008/024, WB-008/009/015).

Real Flask app, throwaway SQLite, synthetic users, real Chromium. Seeds and helpers live in the
``acc14_*_support`` modules next to this file.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import unicodedata
import zipfile

import pytest
from playwright.sync_api import expect, sync_playwright

import acc14_live_support as live
import acc14_offline_support as offline
import acc14_unicode_support as uni
import test_audit_live_draft_picker_browser as picker
import test_wp_mount_correction as mount
import v8_browser_support as support
from acc14_browser_support import api, control
from test_audit_live_stream_api import _MODEL

draft_app = picker.draft_app


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as playwright:
        instance = playwright.chromium.launch(
            executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
            args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        try:
            yield instance
        finally:
            instance.close()


@pytest.fixture(scope="module")
def offline_app(tmp_path_factory):
    """One server for the three offline cases; each sets its own grant, the account revocation runs last."""
    with offline.serve(tmp_path_factory.mktemp("acc14-offline")) as base:
        yield base


@pytest.fixture
def live_app(tmp_path, monkeypatch, request):
    peer, egress = live.LoopbackSpeaches(), tmp_path / "egress.log"
    egress.write_text("")
    for key, value in (("CLINIC_LIVE_ASR_BASE_URL", peer.base_url), ("CLINIC_LIVE_ASR_MODEL", _MODEL),
                       ("CLINIC_LIVE_ASR_API_KEY", ""), ("ACC_EGRESS_LOG", str(egress))):
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(picker, "SEED", live.seed())
    try:
        base, originals = request.getfixturevalue("draft_app")
        yield base, list(originals), peer, egress
    finally:
        peer.close()


@pytest.fixture
def unicode_app(tmp_path, monkeypatch):
    monkeypatch.setenv("CLINIC_ORIGINALS_ROOT", str(tmp_path / "originals"))
    monkeypatch.setenv("SPEAKR_SKIP_BACKGROUND_TASKS", "true")
    with mount._live_correction_server(tmp_path, uni.source()) as server:
        yield server


# --- managed offline profile ------------------------------------------------------------------

def test_x4_005_forged_managed_profile_grants_no_offline_or_export_rights(browser, offline_app):
    """X4-005: BYOD session; manipulated managed=true, headers and UI profile."""
    base = offline_app
    control(browser, base, "grant?profile=byod_internal")  # BYOD, no approved managed profile
    did = control(browser, base, "facts")["dictation_id"]
    export = f"/api/clinic/v1/bundles/{did}/export?format=sdict"
    original = f"/api/clinic/v1/dictations/{did}/audio/original"
    forged = {**offline.ATTESTED, "x-clinic-offline-proxy-secret": "forged-by-the-browser" * 3,
              "x-clinic-channel": "managed_web_offline", "x-clinic-profile": "managed_web_offline",
              "x-clinic-managed": "true"}
    context = offline.context_for(browser, base, "author")
    try:
        page, checked = offline.open_offline(context, base, forged)
        assert checked.json()["available"] is False
        expect(page.get_by_test_id("notice")).to_contain_text("lokale Entwürfe gesperrt")
        expect(page.get_by_test_id("drafts-unavailable")).to_be_visible()
        query = "?profile=managed_web_offline&managed=true"
        answer = api(page, offline.CAPABILITY + query, headers=forged)
        assert answer["status"] == 200 and set(answer["json"]) == {"available", "message"}
        assert answer["json"]["available"] is False and "x-offline-grant-expires-at" not in answer["headers"]
        online = {**forged, "x-clinic-channel": "managed_web_online", "x-clinic-profile": "managed_web_online"}
        paths = (export + "&managed=true&profile=managed_web_online", original + query)
        for path in paths:
            assert api(page, path, headers=online)["status"] == 403, path
        # Control: the same person and rights succeed once the server itself says managed online.
        control(browser, base, "grant?profile=managed_web_online")
        assert [context.request.get(base + path).status for path in (export, original)] == [200, 200]
        control(browser, base, "grant?profile=byod_internal")

        # Manipulated UI: the browser lies to itself that the profile is approved.
        liar = context.new_page()
        liar.add_init_script("localStorage.setItem('clinicProfile', 'managed_web_offline'); window.managed = true;")
        liar.route(base + offline.CAPABILITY, lambda route: route.fulfill(
            status=200, content_type="application/json", headers={"X-Offline-Grant-Expires-At": "2147483000"},
            body=json.dumps(dict(available=True, version=1, account_version="forged", browser_id="a" * 64,
                                 quota_bytes=999999, key_policy="encrypted_user_unlock"))))
        liar.goto(base + "/?managed=true#/offline")
        expect(liar.get_by_test_id("unlock")).to_be_visible()  # the local UI can be fooled ...
        assert api(liar, export)["status"] == 403  # ... new data access is still decided by the server
        assert api(liar, original)["status"] == 403
        assert context.request.get(base + offline.CAPABILITY).json()["available"] is False
    finally:
        context.close()
    anonymous = browser.new_context()
    try:
        assert anonymous.request.get(base + offline.CAPABILITY, headers=offline.ATTESTED).status == 401
    finally:
        anonymous.close()


def test_wb_008_offline_storage_is_ciphertext_and_foreign_person_cannot_decrypt(browser, offline_app):
    """WB-008: copy cache/storage without the unlock secret; restart and key change."""
    base, author = offline_app, support.ROLES["author"]
    control(browser, base, "grant?email=" + author)
    context = offline.context_for(browser, base, "author")
    try:
        page, checked = offline.open_offline(context, base)
        assert checked.json()["available"] is True
        offline.unlock(page)
        expect(page.get_by_test_id("lock")).to_be_visible()
        offline.record_offline_take(context, page)
        dump = page.evaluate(offline.DUMP)
        context.set_offline(False)
        saved_state = context.storage_state(indexed_db=True)
    finally:
        context.close()

    wrapped, drafts = offline.records(dump)
    assert len(wrapped) == 1 and len(drafts) == 1
    assert set(drafts[0]["value"]) == {"format", "version", "iv", "ct"}
    assert set(wrapped[0]["value"]) == {"format", "iterations", "salt", "iv", "key",
                                        "version", "accountVersion", "browserId"}
    assert wrapped[0]["value"]["iterations"] >= 600000
    assert len(base64.b64decode(wrapped[0]["value"]["key"])) == 48  # 32 byte key sealed with a GCM tag
    assert "[object CryptoKey]" not in dump["types"]
    sealed = base64.b64decode(drafts[0]["value"]["ct"])
    for clear in (b"\x1a\x45\xdf\xa3", b'"audio"', b'"title"', b"GkXfo", b"audio/webm"):
        assert clear not in sealed, clear

    copy = dict(wrapped=wrapped[0]["value"], record=drafts[0]["value"], key=drafts[0]["key"],
                passphrase=offline.PASSPHRASE, asUser=None, forge=False)
    wrong = {**copy, "passphrase": "wrong synthetic passphrase"}
    # Restart: a new browser context with the copied storage stays locked until the secret is entered.
    restarted = offline.context_for(browser, base, "author", saved_state)
    try:
        page, _ = offline.open_offline(restarted, base)
        expect(page.get_by_test_id("draft")).to_be_visible()
        expect(page.get_by_test_id("restore")).to_be_disabled()
        offline.unlock(page, wrong["passphrase"])
        expect(page.get_by_test_id("notice")).to_contain_text("Entsperren fehlgeschlagen.")
        expect(page.get_by_test_id("restore")).to_be_disabled()
        assert page.evaluate(offline.DECRYPT, wrong) == {"error": "UNLOCK_FAILED"}
        offline.unlock(page)
        expect(page.get_by_test_id("restore")).to_be_enabled()
        with page.expect_download() as restored:
            page.get_by_test_id("restore").click()
        assert restored.value.path().read_bytes().startswith(b"\x1a\x45\xdf\xa3")
        opened = page.evaluate(offline.DECRYPT, copy)  # control: the owner with the secret can read the copy
        assert opened["audio"] == "GkXfo", opened
        # No clear audio, title or secret anywhere in the browser storage.
        everything = json.dumps(dump, ensure_ascii=False)
        for secret in filter(None, (offline.PASSPHRASE, opened["title"], "GkXfo", "audio/webm")):
            assert secret not in everything, secret
        # Key change: the server replaces the approval version; the old key opens nothing.
        control(browser, base, f"grant?email={author}&version=2")
        page.get_by_test_id("refresh").click()
        expect(page.get_by_test_id("unlock")).to_be_visible()
        offline.unlock(page)  # a new key for the new approval
        expect(page.get_by_test_id("lock")).to_be_visible()
        page.get_by_test_id("restore").click()
        expect(page.get_by_test_id("notice")).to_contain_text("Dieser Schlüssel passt nicht mehr")
        assert page.evaluate(offline.DECRYPT, copy) == {"error": "STALE_VERSION"}
        assert page.evaluate(offline.DECRYPT, {**copy, "forge": True}) == {"error": "UNLOCK_FAILED"}
    finally:
        restarted.close()

    # A second approved person with the copied records and even the right passphrase cannot open them.
    other = support.ROLES["typist"]
    control(browser, base, "grant?email=" + other)
    other_id = control(browser, base, "facts")["ids"][other]
    stranger = offline.context_for(browser, base, "typist")
    try:
        page, checked = offline.open_offline(stranger, base)
        assert checked.json()["available"] is True
        expect(page.get_by_test_id("no-drafts")).to_be_visible()
        assert page.evaluate(offline.DECRYPT, {**copy, "asUser": other_id}) == {"error": "STALE_VERSION"}
        forged = {**copy, "asUser": other_id, "forge": True}
        assert page.evaluate(offline.DECRYPT, forged) == {"error": "UNLOCK_FAILED"}
    finally:
        stranger.close()


def test_wb_009_revoked_while_offline_requires_reauthorisation_without_author_change(browser, offline_app):
    """WB-009: the server revokes while the browser is offline; offline draft, reconnect, upload."""
    base, author, typist = offline_app, support.ROLES["author"], support.ROLES["typist"]
    control(browser, base, "grant?email=" + author)
    context = offline.context_for(browser, base, "author")
    try:
        page, _ = offline.open_offline(context, base)
        offline.unlock(page)
        expect(page.get_by_test_id("lock")).to_be_visible()
        before = control(browser, base, "facts")["recordings"]
        view = offline.record_offline_take(context, page)
        control(browser, base, "revoke?email=" + author)  # the browser under test is still offline
        assert page.evaluate("fetch('/api/clinic/v1/recordings').then(() => 'reached', () => 'offline')") == "offline"
        stored = offline.records(page.evaluate(offline.DUMP))[1]
        assert len(stored) == 1

        context.set_offline(False)
        assert context.request.get(base + offline.CAPABILITY, headers=offline.ATTESTED).status == 401
        posted = []
        page.on("response", lambda r: posted.append((r.url, r.status)) if r.request.method == "POST" else None)
        with page.expect_response(lambda r: r.status in (400, 401, 403) or "/login" in r.url):
            view.get_by_test_id("rec-send").click()
        expect(view.get_by_test_id("send-receipt")).to_have_count(0)
        assert not any(url.endswith("/upload") and status < 300 for url, status in posted), posted
        assert control(browser, base, "facts")["recordings"] == before
        assert offline.records(page.evaluate(offline.DUMP))[1] == stored  # neither uploaded nor silently dropped

        # Another person signs in on the same browser: no sight of the draft, no upload under their name.
        session = support.login(browser, base, typist)
        context.clear_cookies()
        context.add_cookies(session["cookies"])
        second, checked = offline.open_offline(context, base)
        assert checked.json()["available"] is False
        expect(second.get_by_test_id("drafts-unavailable")).to_be_visible()
        expect(second.get_by_test_id("draft")).to_have_count(0)
        control(browser, base, "grant?email=" + typist)
        with second.expect_response(base + offline.CAPABILITY) as approved:
            second.reload()
        assert approved.value.json()["available"] is True
        expect(second.get_by_test_id("no-drafts")).to_be_visible()
        author_id = control(browser, base, "facts")["ids"][author]
        kept = offline.records(second.evaluate(offline.DUMP))[1]
        assert kept == stored and kept[0]["key"].split("/")[1] == author_id
        assert control(browser, base, "facts")["recordings"] == before
    finally:
        context.close()


# --- live drafts, stream generations, loopback recogniser -------------------------------------

def test_x4_008_duplicate_late_and_out_of_order_events_stay_in_their_draft(browser, live_app):
    """X4-008: two drafts, two stream generations, duplicate, late and out-of-order events on the live routes."""
    base, (a, b), peer, _ = live_app
    page = live.login_with_drafts(browser, base, (a, b))
    try:
        first = live.bind(page, a, "tab-eins")
        peer.script.append(("Alpha eins", False))
        received = live.turn(page, "a1", first, 0)
        assert live.statuses(received) == ["ready", "partial", "server_saved"], received
        assert received[-1]["text"] == "Alpha eins" and received[-1]["sequence"] == 1
        saved = control(browser, base, "state")
        assert saved[a] == ["Alpha eins"] and saved[b] == []  # duplicate and late peer events left no trace
        live.refused(live.turn(page, "replay", first, 0), "REVISION_CONFLICT")
        live.refused(live.turn(page, "future", first, 7), "REVISION_CONFLICT")

        peer.script.append(("Zu frueh", True))  # recogniser out of order: final before the commit
        assert live.start(page, "early", first, 1) == "ready"
        page.evaluate(live.SPEAK, "early")
        received = live.events(page, "early")
        assert received[-1]["status"] == "error" and "server_saved" not in live.statuses(received), received

        # Late: a turn of draft A is still open while the tab moves to draft B.
        peer.script.append(("Alpha verspaetet", False))
        live.open_turn(page, "late", first, 1)
        second = live.bind(page, b, "tab-eins", first)
        assert second["fence"]["generation"] > first["fence"]["generation"]
        page.evaluate(live.FINISH, "late")
        assert "server_saved" not in live.statuses(live.events(page, "late"))

        peer.script.append(("Beta eins", False))
        received = live.turn(page, "b1", second, 0)
        assert received[-1]["status"] == "server_saved" and received[-1]["text"] == "Beta eins", received
        live.refused(live.turn(page, "old-on-b", {**second, "fence": first["fence"]}, 1), "POLICY_DENIED")
        live.refused(live.turn(page, "b-on-a", {**first, "fence": second["fence"]}, 1), "POLICY_DENIED")

        third = live.bind(page, a, "tab-zwei", second)  # back on A with a newer generation
        assert third["session"] == first["session"]
        assert third["fence"]["generation"] > second["fence"]["generation"]
        peer.script.append(("Alpha zwei", False))
        received = live.turn(page, "a2", third, 1)
        assert received[-1]["status"] == "server_saved" and received[-1]["sequence"] == 2, received
        stable = control(browser, base, "state")
        live.refused(live.turn(page, "stale-1", first, 1), "POLICY_DENIED")
        live.refused(live.turn(page, "stale-2", first, 2), "POLICY_DENIED")
        phrase = dict(first["fence"], sequence=3, event_id="stale", audio_start_ms=0, audio_end_ms=100,
                      audio_b64="AAAA", audio_revision_id="x", transcript_revision_id="x", text_hash="x")
        for path, body in (("continue", first["fence"]), ("pause", {**first["fence"], "release": True}),
                           ("phrases", phrase)):
            answer = api(page, f"{live.LIVE}/sessions/{first['session']}/{path}", method="POST", body=body)
            assert answer["status"] == 403, (path, answer)
        assert control(browser, base, "state") == stable
        assert stable[a] == ["Alpha eins", "Alpha eins\nAlpha zwei"] and stable[b] == ["Beta eins"]
        assert live.history(page, a, first) == [(1, "Alpha eins"), (2, "Alpha zwei")]
        assert live.history(page, b, second) == [(1, "Beta eins")]
        assert not peer.script
    finally:
        page.context.close()


def test_wb_015_own_live_session_on_loopback_with_egress_blocked(browser, live_app):
    """WB-015: local recogniser, two drafts, out-of-order phrases and old generation, egress blocked."""
    base, (a, b), peer, egress = live_app
    assert "egress blocked" in control(browser, base, "canary")["result"]  # the server block really bites
    assert "192.0.2.1" in egress.read_text()
    egress.write_text("")
    page = live.login_with_drafts(browser, base, (a, b))
    outside, sockets = [], []

    def local_only(route):
        if route.request.url.startswith(base):
            route.continue_()
        else:
            outside.append(route.request.url)
            route.abort()

    try:
        page.context.route("**/*", local_only)
        page.on("websocket", lambda ws: sockets.append(ws.url))
        page.reload()
        first = live.bind(page, a, "eigener-tab")
        peer.script.append(("Lokal A", False))
        assert live.turn(page, "a", first, 0)[-1]["text"] == "Lokal A"
        second = live.bind(page, b, "eigener-tab", first)
        live.refused(live.turn(page, "old", first, 1), "POLICY_DENIED")
        live.refused(live.turn(page, "order", second, 3), "REVISION_CONFLICT")
        peer.script.append(("Lokal B", False))
        assert live.turn(page, "b", second, 0)[-1]["text"] == "Lokal B"

        other = mount._login(browser, base, live.STRANGER)
        try:  # another person cannot stream into this session, even with the exact fence
            assert live.turn(other, "foreign", second, 1) == []
        finally:
            other.context.close()

        before = control(browser, base, "state")
        control(browser, base, "asr?url=https://api.openai.com/v1")  # a cloud address is refused
        received = live.turn(page, "cloud", second, 1)
        assert received[-1]["status"] == "error" and received[-1]["code"] == "CAPABILITY_UNAVAILABLE", received
        assert not {"partial", "server_saved"} & set(live.statuses(received))
        after = control(browser, base, "state")
        assert after == before and after[a] == ["Lokal A"] and after[b] == ["Lokal B"]
        assert live.history(page, a, first) == [(1, "Lokal A")]
        assert live.history(page, b, second) == [(1, "Lokal B")]
        assert len(peer.targets) == 2 and all("intent=transcription" in t for t in peer.targets), peer.targets
        assert egress.read_text() == "" and outside == []
        assert sockets and all(url.startswith(base.replace("http", "ws")) for url in sockets), sockets
    finally:
        page.context.close()


def test_live_capture_recovers_from_unconfigured_recognition(browser, live_app):
    """An unavailable recognizer pauses the draft and allows a later retry with the same microphone."""
    base, (draft, _), peer, egress = live_app
    page = mount._login(browser, base, picker.AUTHOR)
    frames = []
    page.on("websocket", lambda socket: socket.on("framereceived", lambda data: frames.append(json.loads(data))))
    try:
        picker._picker(page, base)
        picker._create(page, draft, picker.A)
        control(browser, base, "asr?url=")
        view = page.get_by_test_id("clinic-live-view")
        resume = view.get_by_role("button", name="Fortsetzen", exact=True)
        with page.expect_response(lambda response: response.url.endswith("/continue")) as continued:
            resume.click()
        assert continued.value.json()["state"] == "RECORDING"
        expect(view.get_by_test_id("live-note")).to_contain_text("Spracherkennung ist momentan nicht verfügbar")
        expect(view).to_have_attribute("data-phase", "paused")
        expect(view.get_by_role("button", name="Verbindung wiederherstellen")).to_have_count(0)
        assert any(frame.get("code") == "CAPABILITY_UNAVAILABLE" for frame in frames), frames

        control(browser, base, "asr?url=" + peer.base_url)
        peer.script.extend([("Synthetischer Testsatz", False)] * 6)
        resume.click()
        expect(view).to_have_attribute("data-phase", "live")
        page.evaluate("""() => {
            const view = document.querySelector('[data-testid=clinic-live-view]');
            window.liveStayedActive = new Promise((resolve) => {
                const observer = new MutationObserver(() => {
                    observer.disconnect();
                    resolve(false);
                });
                observer.observe(view, {attributes: true, attributeFilter: ['data-phase']});
                setTimeout(() => { observer.disconnect(); resolve(true); }, 5000);
            });
        }""")
        assert page.evaluate("window.liveStayedActive")
        expect(view.get_by_test_id("live-announcement")).to_have_text("Live-Diktat läuft.")
        assert any(frame.get("status") == "ready" for frame in frames), frames
        assert egress.read_text() == ""
        view.get_by_role("button", name="Pausieren", exact=True).click()
        # Pending microphone frames must drain through the local peer before the pause is acknowledged.
        expect(view).to_have_attribute("data-phase", "paused", timeout=15000)
    finally:
        page.context.close()


@pytest.mark.parametrize(("error", "message"), [
    ("NotFoundError", "Kein Mikrofon gefunden."),
    ("NotAllowedError", "Bitte erlauben Sie den Mikrofonzugriff im Browser."),
])
def test_live_capture_explains_microphone_failure(browser, live_app, error, message):
    base, (draft, _), _, _ = live_app
    page = mount._login(browser, base, picker.AUTHOR)
    try:
        picker._picker(page, base)
        picker._create(page, draft, picker.A)
        page.evaluate("error => { navigator.mediaDevices.getUserMedia = async () => { throw new DOMException('', error); }; }", error)
        view = page.get_by_test_id("clinic-live-view")
        view.get_by_role("button", name="Fortsetzen", exact=True).click()
        expect(view.get_by_test_id("live-note")).to_contain_text(message)
        expect(view).to_have_attribute("data-phase", "paused")
        expect(view.get_by_role("button", name="Verbindung wiederherstellen")).to_have_count(0)
    finally:
        page.context.close()


# --- Unicode rich text, move, audio insert, .sdict round trip ---------------------------------

def _expect_unaligned_text_marked(page, order, aligned):
    """Each paragraph is either linked to audio or visibly marked as text without audio."""
    panel = page.get_by_test_id("alignment")
    expect(panel).to_have_attribute("data-status", "ready")
    for attribute, wanted in (("[data-link]", [t for t in order if t in aligned]),
                              ("[data-unaligned=true]", [t for t in order if t not in aligned])):
        shown = "".join("".join(panel.locator(".alignment-text " + attribute).all_text_contents()).split())
        assert shown == "".join("".join(wanted).split()), (attribute, shown, wanted)


def _save(page):
    save = page.get_by_test_id("save")
    expect(save).to_be_enabled()
    save.click()
    expect(page.get_by_test_id("save-state")).to_have_attribute("data-state", "saved")


def test_x4_024_move_insert_and_sdict_round_trip_keep_utf16_anchors(browser, unicode_app, tmp_path):
    """X4-024: rich text with emoji and umlauts: move, insert audio, save a .sdict file, load it again."""
    base, did = unicode_app
    lines = tuple(line.replace("Ä", "Ä") for line in uni.LINES)
    audio_of = dict(zip(lines, uni.LEVELS))
    page = mount._login(browser, base, uni.AUTHOR)
    try:
        page.goto(f"{base}/#/diktat/{did}")
        editor = page.get_by_test_id("text")
        expect(editor).to_be_editable()
        expect(editor).to_have_value("\n".join(lines))
        _, links = uni.anchors(page, base, did, audio_of)
        assert links == {lines[0]: (0, 2000), lines[1]: (2000, 4000), lines[2]: (4000, 6000)}

        # Move the last paragraph to the top through the rich text save contract (the mounted editor is plain text).
        uni.move_last_paragraph_first(page, did)
        order = (lines[2], lines[0], lines[1])
        data, moved = uni.anchors(page, base, did, audio_of)
        assert data["text"] == "\n".join(order)
        assert moved == links, (moved, data)
        starts = sorted(link["text_start"] for link in data["links"])
        assert starts == [0, uni.u16len(order[0]) + 1, uni.u16len(order[0] + order[1]) + 2]
        assert starts[1] != len(order[0]) + 1  # UTF-16 and code point offsets really differ here
        page.reload()
        expect(editor).to_have_value("\n".join(order))

        # Insert one second of new audio after the first two seconds.
        page.locator("[data-context-toggle=options]").click()
        page.get_by_test_id("audio-edit-open").click()
        panel = page.get_by_test_id("audio-edit-panel")
        expect(panel.get_by_label("Start (s)", exact=True)).to_be_enabled()
        panel.locator("input[type=file]").set_input_files(
            {"name": "Nachtrag.wav", "mimeType": "audio/wav", "buffer": uni.tone(uni.INSERTED)})
        panel.get_by_label("Start (s)", exact=True).fill("2")
        with page.expect_response(lambda r: r.url.endswith("/audio-edits") and r.request.method == "POST") as edited:
            panel.get_by_role("button", name="Einfügen", exact=True).click()
        assert edited.value.status == 200, edited.value.text()
        head = edited.value.json()["revision_id"]
        page.wait_for_function("rev => document.querySelector('.clinic-correction-view audio').currentSrc.includes(rev)",
                               arg=head)
        page.get_by_test_id("drawer-close").click()
        data, inserted = uni.anchors(page, base, did, audio_of)  # no link may point at shifted audio
        assert data["audio_revision_id"] == head and data["text"] == "\n".join(order)
        assert inserted.get(lines[0]) == (0, 2000), inserted  # audio before the insertion keeps its anchor
        assert uni.level(uni.derived(page, base, did), 2000, 3000) == {uni.INSERTED}
        page.reload()
        expect(editor).to_have_value("\n".join(order))
        _expect_unaligned_text_marked(page, order, inserted)

        # Save the dictation file through the page and check the offsets inside it.
        files = page.get_by_test_id("session-files")
        files.locator("summary").click()
        with page.expect_download() as download:
            files.get_by_role("button", name="Diktatdatei (.sdict)").first.click()
        target = tmp_path / "diktat.sdict"
        download.value.save_as(target)
        with zipfile.ZipFile(target) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            raw_body = archive.read("text/body.txt").decode()
            document = json.loads(archive.read("text/document.json"))
            bundled = archive.read("audio/a.wav")
        body = unicodedata.normalize("NFC", raw_body)  # anchors count over the NFC transcript, as the API does
        # Since the .sdict anchor fix, body.txt is stored in NFC, so the manifest offsets apply to it directly.
        assert body == "\n".join(order) and raw_body == body
        assert hashlib.sha256(bundled).hexdigest() == manifest["audio_sources"][0]["sha256"]
        assert uni.level(bundled, 0, 2000) == {uni.LEVELS[0]} and uni.level(bundled, 2000, 3000) == {uni.INSERTED}
        run_texts = {run["id"]: unicodedata.normalize("NFC", run["text"])
                     for node in document["nodes"] for run in node["runs"]}
        assert {a["id"]: uni.utf16(body, a["start"], a["end"]) for a in manifest["anchors"]} == run_texts

        # Change the open text, then load the file again.
        editor.fill("Zwischenstand 🧪")
        _save(page)
        # The question is the app's own dialog (dialog standard, owner 2026-12-04), no longer the browser's confirm()
        question = page.locator("dialog[data-app-dialog]")
        with page.expect_response(lambda r: "/bundles/" in r.url and r.request.method == "POST") as imported:
            page.get_by_test_id("session-file-input").set_input_files(str(target))
            question.locator("[data-app-dialog-confirm]").click()
        expect(question).to_have_count(0)
        assert imported.value.status == 200, imported.value.text()
        expect(page.get_by_test_id("session-file-status")).to_contain_text("Diktatdatei mit Text und Ton geöffnet.")
        page.reload()
        expect(editor).to_have_value(body)
        data, reloaded = uni.anchors(page, base, did, audio_of)
        assert data["text"] == body and data["audio_synced"] is True
        again = uni.derived(page, base, did)
        assert uni.level(again, 0, 2000) == {uni.LEVELS[0]} and uni.level(again, 2000, 3000) == {uni.INSERTED}
        _expect_unaligned_text_marked(page, order, reloaded)
        assert not page.js_errors, page.js_errors
    finally:
        page.context.close()
