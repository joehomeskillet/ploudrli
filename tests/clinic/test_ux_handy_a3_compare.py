"""UX-HANDY-A3: compare effective template, transcript revision and summary.

Synthetic dictations only. Display folding stays display-only: stored summary,
transcript revision, audio and downloads must stay unchanged. Evidence:
clinic-spec/evidence/ux-handy-a3/.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

from src.clinic import dictation_summary, recording_templates, revisions
from src.clinic.models import ClinicAudioRevision, ClinicDictationSummary, ClinicOriginal
from src.clinic.prompts import SUMMARY_TEMPLATES
from src.database import db
from src.models import Recording
from src.services import llm
from src.services.job_queue import DICTATION_SUMMARY_JOB, job_queue

from test_dictation_summary import scene  # noqa: F401  (fixture)

HEADINGS = (
    'Teilnehmende', 'Themen', 'Besprochenes', 'Beschlüsse',
    'Aufgaben (wer, was, bis wann)', 'Offene Punkte', 'Nächster Termin',
)
ALL_EMPTY_UI = 'In der Quelle wurden zu diesen Rubriken keine Angaben genannt.'

# Three synthetic dictations: empty, partial (negation + uncertainty), long.
CASES = {
    'empty': {
        'transcript': (
            'Synthetische Sitzung ohne inhaltliche Angaben. '
            'Es wurde nichts zu Teilnehmenden, Themen oder Beschlüssen gesagt.'
        ),
        'summary': '\n\n'.join(f'### {title}\nNicht genannt' for title in HEADINGS),
        'kept_phrases': (),
        'absent_phrases': ('Suizidgedanken', 'unklar', 'Alkoholentzug'),
    },
    'partial': {
        'transcript': (
            'Synthetische Teilsitzung. Thema Alkoholentzug. '
            'Der Patient verneint Suizidgedanken. Nächster Termin unklar.'
        ),
        'summary': '\n\n'.join([
            '### Teilnehmende\nNicht genannt',
            '### Themen\nAlkoholentzug',
            '### Besprochenes\nkeine Suizidgedanken',
            '### Beschlüsse\nKeine Angaben.',
            '### Aufgaben (wer, was, bis wann)\n—',
            '### Offene Punkte\nunklar',
            '### Nächster Termin\nfraglich',
        ]),
        'kept_phrases': ('Alkoholentzug', 'keine Suizidgedanken', 'unklar', 'fraglich'),
        'absent_phrases': (),
    },
    'long': {
        'transcript': (
            'Synthetische lange Sitzung. Ausführlicher Verlauf zum Alkoholentzug, '
            'letzter Konsum und weitere Schritte. ' * 12
        ),
        'summary': '\n\n'.join([
            '### Teilnehmende\n' + ('Der Verlauf wurde ausführlich besprochen. ' * 40),
            '### Themen\nNicht genannt',
            '### Besprochenes\nKeine Angaben.',
            '### Beschlüsse\n—',
            '### Aufgaben (wer, was, bis wann)\nnicht genannt',
            '### Offene Punkte\nkeine angaben',
            '### Nächster Termin\n–',
        ]),
        'kept_phrases': ('Der Verlauf wurde ausführlich besprochen.',),
        'absent_phrases': (),
    },
}


def _prompt_text(completion) -> str:
    content = completion.call_args.args[0][-1]['content']
    return content if isinstance(content, str) else '\n'.join(block['text'] for block in content)


def test_synthetic_dictations_compare_template_transcript_summary(scene, monkeypatch):
    client, url, signin, calls, row, owner, *_ = scene
    row.configured_recording_type = 'sitzung'
    db.session.commit()

    shipped = SUMMARY_TEMPLATES['sitzung']
    assert 'Lasse einen Abschnitt vollständig weg' in shipped
    assert 'Nicht genannt' not in shipped
    assert dictation_summary.global_template('sitzung') == shipped

    for _name, case in CASES.items():
        head = revisions.current_revision(row)
        revisions.add_human_revision(row, head, case['transcript'], owner)
        db.session.commit()
        head = revisions.current_revision(row)
        assert head.body == case['transcript']

        original = ClinicOriginal.query.filter_by(dictation_id=row.id).one()
        anchor = db.session.get(Recording, row.recording_id)
        before = (
            head.id, head.body, anchor.transcription, original.content_hash,
            original.size_bytes, ClinicAudioRevision.query.count(),
        )

        effective = dictation_summary.global_template('sitzung')
        completion = Mock(return_value=SimpleNamespace(choices=[SimpleNamespace(
            message=SimpleNamespace(content=case['summary']), finish_reason='stop')]))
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

        # Three distinct artefacts: effective template, transcript revision, stored summary.
        assert effective in prompt
        assert case['transcript'] in prompt
        assert saved.body == case['summary']
        assert loaded['text'] == case['summary']
        assert loaded['status'] == 'ready'
        assert effective != case['transcript'] != case['summary']
        assert effective != case['summary']
        assert ALL_EMPTY_UI not in saved.body
        assert ALL_EMPTY_UI not in prompt
        assert 'In der Quelle nicht genannt' not in saved.body
        for phrase in case['kept_phrases']:
            assert phrase in saved.body
        for phrase in case['absent_phrases']:
            assert phrase not in saved.body
        # Display folding must not rewrite storage, transcript, audio or the recording anchor.
        assert (
            head.id, head.body, anchor.transcription, original.content_hash,
            original.size_bytes, ClinicAudioRevision.query.count(),
        ) == before
        assert calls == []

    # Central template that writes «Nicht genannt» still leaves storage and display apart.
    central = (
        'Fasse die Sitzung knapp auf Deutsch zusammen. Verwende diese Markdown-Überschriften. '
        'Steht zu einer Überschrift nichts im Transkript, schreibe darunter genau «Nicht genannt».\n\n'
        + '\n'.join(f'### {title}' for title in HEADINGS)
    )
    recording_templates.save(
        'sitzung', 0, '## Teilnehmende\n## Themen\n', None, actor=owner, summary_markdown=central)
    db.session.commit()
    assert dictation_summary.global_template('sitzung') == central
    empty = CASES['empty']
    head = revisions.current_revision(row)
    revisions.add_human_revision(row, head, empty['transcript'], owner)
    db.session.commit()
    head = revisions.current_revision(row)
    before_central = (head.id, head.body, ClinicAudioRevision.query.count())
    completion = Mock(return_value=SimpleNamespace(choices=[SimpleNamespace(
        message=SimpleNamespace(content=empty['summary']), finish_reason='stop')]))
    monkeypatch.setattr(llm, 'call_llm_completion', completion)
    assert client.post(url, json={}, headers=signin(owner)).status_code == 202
    job_queue._process_job(job_queue._claim_next_job([DICTATION_SUMMARY_JOB], 'summary'))
    db.session.expire_all()
    prompt = _prompt_text(completion)
    saved = db.session.get(ClinicDictationSummary, row.id)
    head = revisions.current_revision(row)
    assert central in prompt and empty['transcript'] in prompt
    assert saved.body == empty['summary']
    assert ALL_EMPTY_UI not in saved.body
    assert (head.id, head.body, ClinicAudioRevision.query.count()) == before_central
