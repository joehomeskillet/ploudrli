"""Empty session rubrics stay in the stored summary and in the document download.

The screen may collapse exact placeholders. This test checks that the collapse
does not rewrite the summary, the transcript revision, the audio or the download.
"""

import zipfile
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock

from src.clinic import dictation_documents, recording_templates, revisions
from src.clinic.models import ClinicAudioRevision, ClinicDictationSummary, ClinicOriginal
from src.clinic.prompts import SUMMARY_TEMPLATES
from src.clinic.routes_dictation_documents import saved_word
from src.database import db
from src.models import Recording
from src.services import llm
from src.services.job_queue import DICTATION_SUMMARY_JOB, job_queue

from test_dictation_summary import scene  # noqa: F401  (fixture)

HEADINGS = (
    'Teilnehmende', 'Themen', 'Besprochenes', 'Beschlüsse',
    'Aufgaben (wer, was, bis wann)', 'Offene Punkte', 'Nächster Termin',
)
BODIES = (
    'Nicht genannt', 'Keine Angaben.', '—', 'nicht genannt!',
    'KEINE ANGABEN', '–', '«Nicht genannt»',
)
STORED = '\n\n'.join(f'### {title}\n{body}' for title, body in zip(HEADINGS, BODIES))
TRANSCRIPT = 'Korrigierter neutraler Beispielsatz.'
CENTRAL = (
    'Fasse die Sitzung knapp auf Deutsch zusammen. Verwende diese Markdown-Überschriften. '
    'Steht zu einer Überschrift nichts im Transkript, schreibe darunter genau «Nicht genannt».\n\n'
    + '\n'.join(f'### {title}' for title in HEADINGS)
)
UI_SENTENCE = 'In der Aufnahme wurden zu diesen Rubriken keine Angaben erkannt.'


def _prompt_text(completion):
    content = completion.call_args.args[0][-1]['content']
    return content if isinstance(content, str) else '\n'.join(block['text'] for block in content)


def test_placeholder_summary_stays_stored_and_download_keeps_it(scene, monkeypatch):
    client, url, signin, calls, row, owner, *_ = scene
    # The shipped session template already omits empty sections. A central template may not.
    assert 'Lasse einen Abschnitt vollständig weg' in SUMMARY_TEMPLATES['sitzung']
    assert 'Nicht genannt' not in SUMMARY_TEMPLATES['sitzung']
    row.configured_recording_type = 'sitzung'
    template = recording_templates.save(
        'sitzung', 0, '## Teilnehmende\n## Themen\n', None, actor=owner, summary_markdown=CENTRAL)
    db.session.commit()
    head = revisions.current_revision(row)
    anchor = db.session.get(Recording, row.recording_id)
    original = ClinicOriginal.query.filter_by(dictation_id=row.id).one()
    before = (head.id, head.body, anchor.transcription, original.content_hash, original.size_bytes,
              ClinicAudioRevision.query.count())
    assert head.body == TRANSCRIPT

    completion = Mock(return_value=SimpleNamespace(choices=[SimpleNamespace(
        message=SimpleNamespace(content=STORED), finish_reason='stop')]))
    monkeypatch.setattr(llm, 'call_llm_completion', completion)
    assert client.post(url, json={}, headers=signin(owner)).status_code == 202
    job_queue._process_job(job_queue._claim_next_job([DICTATION_SUMMARY_JOB], 'summary'))
    db.session.expire_all()

    prompt = _prompt_text(completion)
    saved = db.session.get(ClinicDictationSummary, row.id)
    loaded = client.get(url).json
    head = revisions.current_revision(row)
    anchor = db.session.get(Recording, row.recording_id)
    original = ClinicOriginal.query.filter_by(dictation_id=row.id).one()
    # Effective template, stored transcript and stored summary are three different texts.
    assert CENTRAL in prompt and TRANSCRIPT in prompt
    assert saved.body == STORED and loaded['text'] == STORED and loaded['status'] == 'ready'
    assert UI_SENTENCE not in saved.body and UI_SENTENCE not in prompt
    assert (head.id, head.body, anchor.transcription, original.content_hash, original.size_bytes,
            ClinicAudioRevision.query.count()) == before
    assert calls == []

    doc = dictation_documents.append(
        row.id, None, kind='HUMAN', body_markdown=saved.body, transcript_revision_id=head.id,
        template_id=template.id, author_user_id=owner)
    db.session.commit()
    content, _name = saved_word(row, doc)
    xml = zipfile.ZipFile(BytesIO(content)).read('word/document.xml')
    assert doc.body_markdown == STORED
    assert 'Nicht genannt'.encode() in xml and 'Keine Angaben'.encode() in xml
    assert UI_SENTENCE.encode() not in xml
    assert 'Nicht erwähnt'.encode() not in xml
