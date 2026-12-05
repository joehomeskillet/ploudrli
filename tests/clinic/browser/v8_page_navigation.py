"""Read-only navigation and content proofs for the mounted V8 pages."""

from uuid import UUID

from playwright.sync_api import expect

import v8_browser_support as support


# Only the matrix needs completed and queued jobs, ASR alignment and a persisted live draft.
# Keep other scenarios' seed unchanged.
MATRIX_SEED = '''
with app.app_context():
    from datetime import datetime, timezone
    from src.clinic.alignment_ingest import store_asr_alignment
    from src.clinic.draft_store import DraftStore
    from src.clinic.revisions import current_revision
    from src.models import ProcessingJob
    rec = Recording.query.filter_by(title="Synthetisch").one()
    dictation = ClinicDictation.query.filter_by(recording_id=rec.id).one()
    transcript = current_revision(dictation)
    words = [{"word": word, "start": i * 0.5, "end": (i + 1) * 0.5}
             for i, word in enumerate(transcript.body.split())]
    result = store_asr_alignment(dictation, transcript, [{"words": words}], transcript.model_ref)
    assert result.row is not None and result.row.state == "succeeded"
    db.session.add(ProcessingJob(recording_id=rec.id, user_id=rec.user_id,
                                job_type="transcribe", status="completed"))
    # Opening correction no longer queues word alignment as a side effect.
    db.session.add(ProcessingJob(recording_id=rec.id, user_id=rec.user_id,
                                job_type="clinic_alignment", status="queued"))
    db.session.commit()
    DraftStore().create(rec.user_id, dictation.id, "Synthetischer Live-Entwurf", datetime.now(timezone.utc))
'''


def show_detail(page, base):
    support._show_recordings(page, base)
    row = page.get_by_test_id("clinic-recordings-view").get_by_test_id("open-link")
    expect(row).to_have_count(1, timeout=support.SHOW_TIMEOUT_MS)
    page.v8_dictation_id = str(UUID(row.get_attribute("data-id")))
    support._click_noting(page, row, "synthetic recording")
    editor = page.get_by_test_id("clinic-correction-view")
    expect(editor).to_have_attribute("aria-busy", "false", timeout=support.SHOW_TIMEOUT_MS)
    show_dictation_tab(page, "detail", "detail")
    view = page.get_by_test_id("clinic-detail-view")
    expect(view.get_by_test_id("author")).to_have_text("author-v860", timeout=support.SHOW_TIMEOUT_MS)
    expect(view.get_by_test_id("pool")).to_have_text("Schreibdienst V860")
    expect(view.get_by_test_id("status-axes")).to_be_visible()


def show_dictation_tab(page, tab, endpoint):
    with page.expect_response(lambda r: r.request.method == "GET" and
                             r.url.endswith(f"/dictations/{page.v8_dictation_id}/{endpoint}")) as response:
        support._click_noting(page, page.get_by_test_id("clinic-dictation-link-" + tab), tab)
    assert response.value.status == 200, f"{endpoint}: HTTP {response.value.status}"
    return response.value.url


def show_review(page, base):
    show_detail(page, base)
    review_url = show_dictation_tab(page, "review", "review")
    # The clicked page may navigate while Chromium discards the previous response body.
    # Read the expected revision independently with the same signed-in browser context.
    expected = page.request.get(review_url)
    assert expected.status == 200
    data = expected.json()
    view = page.get_by_test_id("clinic-review-view")
    expect(view.get_by_test_id("dictation-id")).to_contain_text(page.v8_dictation_id)
    expect(view.get_by_test_id("review-text")).to_contain_text("Anamnese Husten seit drei Tagen.")
    revision = data["binding"]["text_revision_id"]
    reviewed = view.get_by_test_id("reviewed")
    expect(reviewed).to_have_text(revision)
    expect(reviewed).not_to_be_visible()


def show_output(page, base):
    show_detail(page, base)
    show_dictation_tab(page, "output", "output-targets?file_formats=all")
    view = page.get_by_test_id("output-view")
    # Owner F2: without export permission show who exports; no locked table.
    expect(view.get_by_test_id("who-exports")).to_have_text("Die Ausgabe macht das Sekretariat.")
    expect(view.locator(".subline")).to_have_text("Dieses Diktat können Sie hier nicht ausgeben.")
    expect(view.get_by_test_id("not-released")).to_have_count(0)
    expect(view.locator("[data-target]")).to_have_count(0)
    expect(view.get_by_role("button")).to_have_count(0)
    expect(view.get_by_role("table")).to_have_count(0)


def show_jobs(page, base):
    show_detail(page, base)
    support._click_noting(page, page.get_by_test_id("clinic-dictation-link-jobs"), "Verarbeitung")
    view = page.get_by_test_id("clinic-jobs-view")
    expect(view.get_by_role("heading", name="Aufträge dieses Diktats", exact=True)).to_be_visible()
    count = view.get_by_test_id("job-count")
    jobs = view.get_by_test_id("job-list")
    state_filter = view.get_by_test_id("state-filter")
    expect(count).to_have_text("2")
    expect(jobs.locator("tbody tr")).to_have_count(2)
    expect(jobs).to_contain_text("Wartend")
    expect(jobs).to_contain_text("Abgeschlossen")
    state_filter.select_option("completed")
    expect(count).to_have_text("1")
    expect(jobs.locator("tbody tr")).to_have_count(1)
    expect(jobs).to_contain_text("Abgeschlossen")
    state_filter.select_option(index=0)
    expect(count).to_have_text("2")


def show_activity(page, base):
    show_detail(page, base)
    show_dictation_tab(page, "activity", "history")
    history = page.get_by_test_id("history-section").locator(".clinic-history")
    expect(history.locator(".clinic-history-item").first).to_be_visible()
    expect(history).to_contain_text("Text automatisch erstellt")


def show_recording(page, base, *, recorder_only=False):
    support._open_shell_view(page, base, "#/neu")
    view = page.get_by_test_id("clinic-recording-view")
    expect(view.get_by_role("heading", name="Neue Aufnahme", exact=True)).to_be_visible()
    expect(view.get_by_test_id("status")).to_have_text("Bereit zur Aufnahme")
    expect(view.get_by_test_id("author")).to_have_count(0)
    upload = view.get_by_role("link", name="Datei hochladen", exact=True)
    if recorder_only:
        expect(upload).to_be_hidden()
    else:
        expect(upload).to_be_visible()
    expect(view.get_by_test_id("rec-begin")).to_be_visible()
    expect(view.get_by_test_id("rec-start").get_by_role("radio")).to_be_checked()
    for kind in ("sitzung", "patientengespraech", "notiz"):
        expect(view.get_by_test_id(f"rec-start-{kind}").get_by_role("radio")).to_be_visible()


def show_live(page, base):
    support._open_shell_view(page, base, "#/live")
    picker = page.get_by_test_id("clinic-live-picker")
    choices = picker.get_by_test_id("live-draft-open")
    expect(choices).to_have_count(1, timeout=support.SHOW_TIMEOUT_MS)
    draft = choices.and_(picker.get_by_role("button", name="Synthetischer Live-Entwurf", exact=True))
    with page.expect_response(lambda response: response.url.endswith("/switch") and
                              response.request.method == "POST") as switched:
        support._click_noting(page, draft, "Synthetischer Live-Entwurf")
    assert switched.value.ok, switched.value.text()
    view = page.get_by_test_id("clinic-live-view")
    expect(page.get_by_role("heading", name="Live-Diktat", exact=True)).to_be_visible()
    expect(view.get_by_test_id("live-draft-text")).to_have_value("Anamnese Husten seit drei Tagen.")
    expect(view.get_by_test_id("live-controls")).to_be_visible()
    expect(view.get_by_test_id("live-announcement")).to_have_text("Live-Diktat pausiert.")
    # The matrix reuses one author for subsequent viewport/theme cases: release the
    # selection without closing the editor that is about to be photographed.
    holder = switched.value.json()
    csrf = page.request.get(base + "/api/csrf-token").json()["csrf_token"]
    released = page.request.post(base + f"/api/clinic/v1/live/sessions/{holder['session_id']}/pause",
                                 headers={"X-CSRF-Token": csrf}, data={
                                     "client_id": switched.value.request.post_data_json["tab_id"],
                                     "generation": holder["generation"], "release": True,
                                 })
    assert released.ok, released.text()


def show_archive(page, base):
    support._open_shell_view(page, base, "#/archiv")
    view = page.get_by_test_id("clinic-archive-view")
    expect(view.get_by_test_id("archive-filters")).to_be_visible()
    expect(view.get_by_test_id("archive-empty")).to_be_visible()


def show_import(page, base):
    support._open_shell_view(page, base, "#/import")
    view = page.get_by_test_id("clinic-import-view")
    expect(view.get_by_role("heading", name="Import", exact=True)).to_be_visible()
    expect(view.get_by_test_id("intents-empty")).to_be_visible()
    expect(view.get_by_test_id("inventory-empty")).to_be_visible()


def show_authors(page, base):
    page.goto(base + "/admin#/diktierende")
    view = page.get_by_test_id("clinic-authors-view")
    expect(view.get_by_test_id("author-pool-cards")).to_contain_text("Autoren V860")
    expect(view.get_by_role("table")).to_contain_text("author-v860")


def show_vocabulary(page, base):
    # Retain the original resources-menu navigation proof for all four existing roles.
    support._show_resources(page, base)
    support._open_shell_view(page, base, "#/verwaltung/wortschatz")
    view = page.get_by_test_id("clinic-vocabulary-view")
    expect(view.get_by_role("heading", name="Wortschatz", exact=True)).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    expect(view.get_by_role("tabpanel").get_by_test_id("empty")).to_be_visible()


def show_commands(page, base):
    support._open_shell_view(page, base, "#/verwaltung/befehle-vorlagen")
    view = page.get_by_test_id("clinic-commands-templates-view")
    expect(view.get_by_role("heading", name="Gespeicherte Befehle", exact=True)).to_be_visible()
    expect(view.get_by_role("status")).to_have_text("Noch keine Sprachbefehle vorhanden.")


def show_asr(page, base):
    page.goto(base + "/admin#/sprachprofile")
    expect(page.get_by_role("heading", name="Sprachprofile", exact=True)).to_be_visible()
    expect(page.get_by_test_id("capabilities")).to_be_visible()
    expect(page.get_by_test_id("training")).to_be_visible()


def show_settings(page, base):
    support._open_shell_view(page, base, "#/einstellungen")
    expect(page.get_by_role("heading", name="Einstellungen", exact=True)).to_be_visible()
    page.get_by_test_id("settings-toggle-display").click()
    expect(page.get_by_test_id("clinic-settings-origins")).to_be_visible()
    # Both sections are modal dialogs (owner 2026-12-04): close one before opening the next.
    _close_settings_dialog(page)
    page.get_by_test_id("settings-toggle-devices").click()
    page.get_by_role("button", name="Pedal wird nicht erkannt?").click()
    expect(page.get_by_test_id("clinic-settings-pedal")).to_be_visible()
    _close_settings_dialog(page)


def _close_settings_dialog(page):
    dialog = page.locator(".clinic-settings-view dialog.clinic-dialog[open]")
    dialog.get_by_role("button", name="Schliessen", exact=True).click()
    expect(dialog).to_have_count(0)


def show_login(page, base):
    page.goto(base + "/login")
    expect(page).to_have_url(base + "/login")
    form = page.locator('form[action="/login"]')
    expect(form.locator("input[name=email]")).to_be_visible()
    expect(form.locator("input[name=password]")).to_be_visible()
    expect(form.locator("[type=submit]")).to_be_visible()
    expect(page.get_by_role("heading", name="Identität und Zugriff", exact=True)).to_be_visible()


def show_offline(page, base):
    support._open_shell_view(page, base, "#/offline")
    expect(page.get_by_role("heading", name="Offline und Wiederherstellung", exact=True)).to_be_visible()
    expect(page.get_by_test_id("connection")).to_contain_text("Online")
    expect(page.get_by_test_id("drafts-unavailable")).to_be_visible()
