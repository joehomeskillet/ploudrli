"""Playback highlights the first word on each line in the mounted correction editor."""
import re

import pytest
from playwright.sync_api import expect, sync_playwright

import test_wp_mount_correction as mount
from test_wp_mount_correction import live_server  # noqa: F401
from test_wp_v8_130_release_browser import review_scene  # noqa: F401


@pytest.fixture
def firstword_scene(request, monkeypatch):
    seed = r"""
    from src.clinic.correction import ingest_asr_result
    from src.services.transcription.base import TranscriptionSegment, TranscriptionResponse
    from src.services.transcription.connectors.openai_whisper import OpenAIWhisperConnector
    from src.tasks.processing import _plain_transcript_text
    segments = [TranscriptionSegment(text="Anamnese beginnt", start_time=.2, end_time=2),
                TranscriptionSegment(text="Therapie folgt", start_time=2.2, end_time=4)]
    words = ["Anamnese", "beginnt", "Therapie", "folgt"]
    timings = [dict(word=word, start=i + .1, end=i + .9) for i, word in enumerate(words)]
    OpenAIWhisperConnector._attach_top_level_words(segments, timings)
    stored = TranscriptionResponse(text=" ".join(words), segments=segments).to_storage_format()
    ingest_asr_result(dic, _plain_transcript_text(stored), stored, "synthetic")
    """
    original = '    add_asr_revision(dic, original, "Anamnese Husten seit drei Tagen.", "model:synthetic")\n'
    assert original in mount.SERVER
    server = mount.SERVER.replace(original, "")
    server = server.replace("status=workflow.TO_WRITE, audio_seconds=4", "status=workflow.TO_CORRECT, audio_seconds=4")
    at = "    init_audio_revision(dic, original, 4000)"
    monkeypatch.setattr(mount, "SERVER", server.replace(at, at + "\n" + seed))
    return request.getfixturevalue("review_scene")


def open_editor(page, did):
    page.get_by_test_id("nav-clinic-worklist").click()
    worklist = page.get_by_test_id("clinic-worklist-view")
    worklist.locator(f'[data-row][data-id="{did}"]').click()
    expect(page).to_have_url(re.compile(rf"#/diktat/{re.escape(did)}$"))
    view = page.get_by_test_id("clinic-correction-view")
    expect(view).to_have_attribute("data-open-mode", "correction")
    return view


def test_playback_highlights_both_lines(firstword_scene):
    base, did, _, _engine = firstword_scene
    with sync_playwright() as playwright:
        browser = mount._launch(playwright)
        try:
            page = mount._login(browser, base, mount.TYPIST)
            page.set_viewport_size({"width": 1280, "height": 720})
            view = open_editor(page, did)
            field = view.get_by_test_id("text")
            expect(field).to_have_value("Anamnese beginnt\nTherapie folgt")
            expect(field).not_to_be_editable()
            view.get_by_role("button", name="Übernehmen und bearbeiten", exact=True).click()
            expect(field).to_be_editable()
            expect(view.get_by_test_id("correction-document")).to_have_count(0)
            alignment = view.get_by_test_id("alignment")
            expect(alignment.get_by_role("button", name="Wort abspielen: folgt")).to_be_visible()
            current = alignment.locator('[aria-current="true"]')
            mark = page.locator(".writing-surface mark[data-active-word]")
            audio = page.get_by_test_id("clinic-correction-view").locator("audio")
            player = page.get_by_test_id("play-toggle")
            audio.evaluate("(el) => { el.currentTime = 2; }")
            player.click()
            expect(current).to_have_text("Therapie", timeout=1500)
            expect(mark).to_have_text("Therapie", timeout=1500)
            audio.evaluate("(el) => { el.currentTime = 0; }")
            for word in ["Anamnese", "beginnt", "Therapie", "folgt"]:
                expect(current).to_have_text(word, timeout=1500)
                expect(mark).to_have_text(word, timeout=1500)
            player.click()
        finally:
            browser.close()
