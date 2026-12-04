"""BT-ADM-005 browser slice: the Fachrechte editor and live action guards."""

import os
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import APIResponse, Browser, Locator, expect

import v8_browser_support as support


ACTIONS = {
    "delete": "Löschen",
    "archive": "Archivieren",
    "rename": "Umbenennen",
    "priority": "Priorität ändern",
    "audio_export": "Originalaudio exportieren",
    "reassign": "Neu zuordnen",
    "reopen": "Wieder öffnen",
}
AUDIO = b"RIFF synthetic original audio bytes"
FINISHED_SEED = f'''
from pathlib import Path
from src.clinic.models import ClinicContextRevision
with app.app_context():
    target = ClinicDictation.query.one()
    item = db.session.get(workflow.ClinicWorkflowDictation, target.id)
    item.status = workflow.DONE
    item.priority = workflow.PRIORITY_NORMAL
    recording = db.session.get(Recording, target.recording_id)
    audio = Path(app.config["UPLOAD_FOLDER"]) / "matrix-original.wav"
    audio.parent.mkdir(parents=True, exist_ok=True)
    audio.write_bytes({AUDIO!r})
    recording.audio_path = str(audio)
    recording.mime_type = "audio/wav"
    db.session.add(ClinicContextRevision(dictation_id=target.id, source_system="test",
                                        tenant_scope="test", case_ref="SYN-MATRIX"))
    db.session.commit()
'''


def _check(response: APIResponse, status: int = 200) -> APIResponse:
    assert response.status == status, response.text()
    return response


def _capture(page, state: str) -> None:
    artifact_dir = support.ROOT / ".wp/artifacts"
    if os.environ.get("P047_ARTIFACTS") != "1":
        return
    for size, (width, height) in support.VIEWPORTS.items():
        page.set_viewport_size({"width": width, "height": height})
        for theme in support.THEMES:
            page.emulate_media(color_scheme=theme, reduced_motion="reduce")
            page.evaluate("""dark => {
                document.documentElement.classList.toggle('dark', dark);
                document.documentElement.setAttribute('data-theme', dark ? 'dark' : 'light');
            }""", theme == "dark")
            assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1")
            target = artifact_dir / f"grants-{state}-{size}-{theme}"
            page.get_by_role("group", name="Aktionen", exact=True).scroll_into_view_if_needed()
            page.screenshot(path=target.with_suffix(".png"), animations="disabled")
            target.with_suffix(".html").write_text(page.content(), encoding="utf-8")
    page.set_viewport_size({"width": 1440, "height": 900})


def test_fachrechte_denies_and_allows_each_action_independently(
    browser: Browser, tmp_path: Path,
) -> None:
    server = support.SERVER.replace("server = make_server", FINISHED_SEED + "\nserver = make_server")
    with (
        support.serve_app(tmp_path, server) as base,
        browser.new_context(storage_state=support.login(browser, base, support.ROLES["admin"])) as admin,
        browser.new_context(storage_state=support.login(browser, base, support.ROLES["author"])) as actor,
    ):
        api = base + "/api/clinic/v1"
        page = admin.new_page()
        page.goto(base + "/admin#/benutzer")
        users = page.get_by_test_id("clinic-users-view")
        users.get_by_role("button", name="Fachrechte", exact=True).click()
        rights = users.get_by_role("region", name="Fachrechte", exact=True)
        user_id = int(rights.get_by_label("Benutzer", exact=True).select_option(label="author-v860")[0])
        endpoint = api + f"/identity/users/{user_id}/grants"
        save = rights.get_by_role("button", name="Speichern", exact=True)
        entries = rights.get_by_role("list", name="Bestehende Einträge")
        actions = rights.get_by_role("group", name="Aktionen", exact=True)
        scope = rights.get_by_label("Geltungsbereich", exact=True)
        effect = rights.get_by_label("Wirkung", exact=True)
        scope.select_option("own")
        effect.select_option("deny")

        def grants() -> dict:
            snapshot = _check(admin.request.get(endpoint + "?entries=1")).json()
            assert snapshot["user_id"] == user_id
            return snapshot

        initial = grants()
        assert initial["items"] == []
        expect(entries.get_by_text("Keine Einträge", exact=True)).to_be_visible()
        expect(save).to_be_enabled()
        _capture(page, "empty")
        revision = initial["revision"]
        expected = {}

        def persist(action: str, grant_effect: str, *, keyboard: bool = False) -> str:
            nonlocal revision
            expect(actions.get_by_role("checkbox", checked=True)).to_have_count(1)
            with page.expect_response(lambda r: r.url == endpoint and r.request.method == "POST") as saved:
                if keyboard:
                    save.press("Enter")
                else:
                    save.click()
            assert saved.value.status == 200, saved.value.text()
            sent = saved.value.request.post_data_json
            assert (sent["actions"], sent["effect"], sent["scope"], sent["expected_revision"]) == (
                [action], grant_effect, "own", revision,
            )
            revision += 1
            actual = grants()
            assert actual["revision"] == revision
            new, = [item for item in actual["items"] if item["id"] not in expected]
            expected[new["id"]] = {"id": new["id"], "actions": [action], "effect": grant_effect, "scope": "own"}
            assert {item["id"]: item for item in actual["items"]} == expected
            assert len(actual["items"]) == len(expected)
            expect(entries.get_by_text(ACTIONS[action], exact=True)).to_be_visible()
            expect(save).to_be_enabled()
            return new["id"]

        def revoke(entry_id: str) -> None:
            nonlocal revision
            label = ACTIONS[expected[entry_id]["actions"][0]]
            entry = entries.get_by_role("listitem").filter(has=page.get_by_text(label, exact=True))
            with page.expect_response(lambda r: r.url == f"{endpoint}/{entry_id}" and r.request.method == "DELETE") as removed:
                entry.get_by_role("button", name="Entziehen", exact=True).click()
            assert removed.value.status == 200, removed.value.text()
            revision += 1
            del expected[entry_id]
            actual = grants()
            assert actual["revision"] == revision
            assert {item["id"]: item for item in actual["items"]} == expected
            expect(entry).to_have_count(0)
        deny_ids = {}
        for action, label in ACTIONS.items():
            checkbox = actions.get_by_role("checkbox", name=label, exact=True)
            expect(checkbox).not_to_be_checked()
            checkbox.click()
            expect(checkbox).to_be_checked()
            expect(checkbox).to_be_focused()
            page.keyboard.press("Space")
            expect(checkbox).not_to_be_checked()
            page.keyboard.press("Space")
            expect(checkbox).to_be_checked()
            deny_ids[action] = persist(action, "deny")
            checkbox.click()
            expect(checkbox).not_to_be_checked()

        _capture(page, "rows")

        def recording() -> dict:
            item, = _check(actor.request.get(api + "/recordings")).json()["items"]
            return item

        row = recording()
        did = row["dictation_id"]
        path = api + f"/dictations/{did}"
        csrf = _check(actor.request.get(base + "/api/csrf-token")).json()["csrf_token"]
        parity = api + "/parity/commands"
        audio_url = base + f"/audio/{row['recording_id']}"
        uploads = tmp_path / "uploads"
        original = uploads / "matrix-original.wav"
        files_before = {file.relative_to(uploads) for file in uploads.rglob("*") if file.is_file()}

        def detail() -> dict:
            return _check(actor.request.get(path + "/detail")).json()

        def post(url: str, body: dict, etag: str | None = None) -> APIResponse:
            headers = {"X-CSRF-Token": csrf, "Idempotency-Key": str(uuid4())}
            if etag is not None:
                headers["If-Match"] = etag
            return actor.request.post(url, data=body, headers=headers)

        _check(post(path + "/leases", {}))
        row = recording()
        before = detail()
        assert before["priority"] == 1 and before["status_axes"]["workflow"] == "fertiggestellt"
        assert before["takeover"] is not None
        assert row["own_title"] == "Synthetisch" and row["archived_at"] is None
        etag = before["etag"]

        def unchanged() -> None:
            actual = detail()
            for key in ("etag", "revision", "priority", "takeover", "status_axes"):
                assert actual[key] == before[key], key
            assert recording() == row
            assert original.read_bytes() == AUDIO
            assert {file.relative_to(uploads) for file in uploads.rglob("*") if file.is_file()} == files_before

        def metadata(field: str, value: str | int | None) -> APIResponse:
            return post(path + "/metadata", {"fields": {field: value}}, etag)

        def assert_other_actions_denied() -> None:
            for field, value in (("title", "Nicht speichern"), ("priority", 128), ("assignee_user_id", None)):
                assert _check(metadata(field, value), 403).json()["code"] == "FORBIDDEN", field
                unchanged()
            for action in ("delete", "archive"):
                _check(post(path + "/archive", {"action": action, "confirm": True}, etag), 404)
                unchanged()
            assert _check(actor.request.get(audio_url)).body() == AUDIO
            for url in (audio_url + "?download=true", base + f"/api/v1/recordings/{row['recording_id']}/audio"):
                download = _check(actor.request.get(url), 403)
                assert AUDIO not in download.body() and "content-disposition" not in download.headers
                unchanged()

        assert_other_actions_denied()
        assert _check(post(parity, {
            "command": "reopen_dictation", "request_id": str(uuid4()),
            "expected_revision": before["revision"] + 1,
            "payload": {"dictation_id": did, "reason": "Erneut prüfen"},
        }), 403).json()["code"] == "POLICY_DENIED"
        unchanged()

        actor_page = actor.new_page()

        def dictation_tab(view: str) -> Locator:
            actor_page.goto(base + "/#/aufnahmen")
            actor_page.get_by_test_id("open-link").click()
            return actor_page.get_by_test_id(f"clinic-dictation-link-{view}")

        review = dictation_tab("review")
        with actor_page.expect_event("requestfinished", predicate=lambda req: (
            req.method == "GET" and req.url == path + "/acceptance-policy"
        )) as policy_read:
            review.click()
        response = policy_read.value.response()
        assert response is not None and response.status == 200
        expect(actor_page.get_by_role("region", name="Schritte zur Freigabe", exact=True)).to_be_visible()
        expect(actor_page.get_by_role("button", name=ACTIONS["archive"], exact=True)).to_have_count(0)
        dictation_tab("detail").click()
        expect(actor_page.get_by_test_id("detail-header")).to_be_visible()
        reopen = actor_page.get_by_role("button", name=ACTIONS["reopen"], exact=True)
        expect(reopen).to_have_count(0)

        for action, label in ACTIONS.items():
            revoke(deny_ids[action])
            effect.select_option("allow")
            checkbox = actions.get_by_role("checkbox", name=label, exact=True)
            checkbox.press("Space")
            allowed_id = persist(action, "allow", keyboard=True)
            assert {tuple(item["actions"]) for item in expected.values() if item["effect"] == "allow"} == {(action,)}
            if action == "audio_export":
                download = _check(actor.request.get(audio_url + "?download=true"))
                assert download.body() == AUDIO
                assert download.headers["content-disposition"].startswith("attachment;")
            if action != "reopen":
                revoke(allowed_id)
                effect.select_option("deny")
                deny_ids[action] = persist(action, "deny")
            checkbox.press("Space")
            expect(checkbox).not_to_be_checked()
        _check(post(path + "/leases", {}))
        row = recording()
        assert_other_actions_denied()

        dictation_tab("detail").click()
        expect(reopen).to_be_enabled()
        assert set(detail()["allowed_actions"]) == set(before["allowed_actions"]) | {"reopen"}
        assert _check(post(path + "/leases", {})).json()["holder_user_id"] == user_id
        reopen.press("Enter")
        dialog = actor_page.get_by_role("alertdialog", name="Das freigegebene Diktat wird wieder geöffnet.")
        dialog.get_by_role("textbox", name="Begründung").fill("Erneut prüfen")
        with actor_page.expect_response(lambda r: r.url == parity and r.request.method == "POST") as reopened:
            dialog.get_by_role("button", name="Bestätigen", exact=True).press("Enter")
        assert reopened.value.status == 200, reopened.value.text()
        after = detail()
        assert after["status_axes"]["workflow"] == "zu_korrigieren"
        assert after["revision"] == before["revision"] + 1
        assert after["priority"] == before["priority"] and after["takeover"] == before["takeover"]
        assert recording()["own_title"] == row["own_title"]
        assert recording()["archived_at"] is None and original.read_bytes() == AUDIO
