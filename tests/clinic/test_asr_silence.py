"""Synthetic audio through upload, the local ASR response parser and the job queue."""

from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock
from uuid import uuid4
import subprocess
import wave

import numpy as np
import pytest

from src.app import app, db
from src.clinic import revisions
from src.clinic.asr_silence import discard_non_speech, is_silence_artifact
from src.clinic.models import ClinicDictation, ClinicDictationSummary
from src.models import ProcessingJob, Recording
from src.services.job_queue import DICTATION_SUMMARY_JOB
from src.services.transcription.base import TranscriptionSegment
from src.services.transcription.connectors.asr_endpoint import ASREndpointConnector
from src.tasks import processing
from test_wp_v8_asr_link_and_receipt import _run
from test_wp_v8_web_ingest import _post, author, originals  # noqa: F401


FAREWELL = 'Bis zum nächsten Mal.'
SPEECH = 'This is a Speakr self test recording.'
RATE = 16000


def chromium_beep(seconds, rate=48000):
    # BeepingSource, the microphone behind --use-fake-device-for-media-stream
    # when no file is given: 20 ms of a 400 Hz square wave, then silence, every
    # 500 ms. Unsigned 8-bit with the midpoint at 128.
    count = int(seconds * rate)
    buffer = np.full(count, 128, dtype=np.uint8)
    half = rate // 400 // 2
    start = int(0.500 * rate)
    while start < count:
        end = min(count, start + int(0.020 * rate))
        position = start
        while position < end:
            buffer[position:position + half] = 255
            position += half * 2
        start += int(0.500 * rate)
    return ((buffer.astype(np.int32) - 128) * 256).astype('<i2')


def webm_opus(wav):
    encoded = subprocess.run(
        ['ffmpeg', '-v', 'error', '-f', 'wav', '-i', 'pipe:0', '-c:a', 'libopus',
         '-b:a', '32k', '-f', 'webm', 'pipe:1'],
        input=wav, capture_output=True, check=True,
    )
    return encoded.stdout


def audio_sample(kind):
    if kind in ('speech', 'delayed_speech'):
        # Existing synthetic spoken fixture, copied in memory and reduced by 40 dB.
        source = Path(app.root_path) / 'assets' / 'voice_canary_v1.wav'
        with wave.open(str(source), 'rb') as wav:
            samples = np.frombuffer(wav.readframes(4 * RATE), dtype='<i2') * 0.01
        if kind == 'delayed_speech':
            samples = np.concatenate((np.zeros(16 * RATE), samples))
    elif kind == 'noise':
        samples = np.random.default_rng(427).uniform(-1200, 1200, 2 * RATE)
    elif kind == 'tone':
        beep = 1200 * np.sin(2 * np.pi * 440 * np.arange(RATE) / RATE)
        samples = np.concatenate((np.zeros(RATE // 2), beep, np.zeros(RATE // 2)))
    else:
        samples = np.zeros((17 if kind == 'long_silence' else 2) * RATE)
    out = BytesIO()
    with wave.open(out, 'wb') as wav:
        wav.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        wav.writeframes(samples.astype('<i2').tobytes())
    return out.getvalue()


def _response(text, segments):
    return MagicMock(provider='openai_whisper', text=text, segments=segments)


@pytest.mark.parametrize(('seconds', 'container'), [(8, 'wav'), (8, 'webm'), (25, 'wav'), (25, 'webm')])
def test_chromium_test_tone_is_not_a_dictation(tmp_path, seconds, container):
    samples = chromium_beep(seconds)
    out = BytesIO()
    with wave.open(out, 'wb') as wav:
        wav.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
        wav.writeframes(samples.tobytes())
    payload = webm_opus(out.getvalue()) if container == 'webm' else out.getvalue()
    path = tmp_path / f'testtone.{container}'
    path.write_bytes(payload)
    response = _response(FAREWELL, [])

    discard_non_speech(response, path)

    assert response.no_speech is True
    assert response.text == ''


def test_chromium_test_tone_keeps_other_text_and_real_speech(tmp_path):
    tone = BytesIO()
    with wave.open(tone, 'wb') as wav:
        wav.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
        wav.writeframes(chromium_beep(8).tobytes())
    tone_path = tmp_path / 'tone.wav'
    tone_path.write_bytes(tone.getvalue())
    other = _response('Der Patient schläft ruhig.', [])
    discard_non_speech(other, tone_path)
    assert other.text == 'Der Patient schläft ruhig.'
    assert getattr(other, 'no_speech', False) is not True

    speech_path = tmp_path / 'speech.wav'
    speech_path.write_bytes(audio_sample('speech'))
    spoken = _response(FAREWELL, [])
    discard_non_speech(spoken, speech_path)
    assert spoken.text == FAREWELL


@pytest.mark.parametrize(('kind', 'expected'), [('noise', SPEECH), ('silence', '')])
def test_non_list_segments_leave_the_decision_to_pcm(tmp_path, kind, expected):
    path = tmp_path / 'sample.wav'
    path.write_bytes(audio_sample(kind))
    segments = MagicMock(spec=list)
    segments.__iter__.return_value = [TranscriptionSegment(SPEECH, no_speech_prob=0.95, avg_logprob=-1.5)]
    segments.__len__.return_value = 1
    response = MagicMock(provider='openai_whisper', text=SPEECH, segments=segments)

    discard_non_speech(response, path)

    assert response.text == expected
    assert (response.no_speech is True) == (kind == 'silence')


@pytest.mark.parametrize(('kind', 'segments', 'expected'), [
    ('silence', [{'text': 'Ein erfundener Bericht.'}], None),
    ('long_silence', [{'text': FAREWELL}], None),
    ('noise', [{'text': 'Ein erfundener Bericht.', 'no_speech_prob': 0.92, 'avg_logprob': -1.2}], None),
    ('noise', [{'text': SPEECH, 'no_speech_prob': '0.92', 'avg_logprob': -1.2}], SPEECH),
    ('noise', [{'text': FAREWELL}], None),
    ('tone', [], None),
    ('speech', [{'text': FAREWELL}], FAREWELL),
    ('delayed_speech', [{'text': SPEECH}], SPEECH),
    ('speech', [{'text': SPEECH, 'no_speech_prob': 0.85, 'avg_logprob': -0.4}], SPEECH),
    ('speech', [{'text': SPEECH}, {'text': FAREWELL, 'no_speech_prob': 0.95, 'avg_logprob': -1.5}], SPEECH),
])
def test_asr_silence_from_upload(clinic_on, originals, author, monkeypatch, kind, segments, expected):
    wav = audio_sample(kind)
    connector = ASREndpointConnector({'base_url': 'http://127.0.0.1:1'})

    def transcribe(request):
        assert request.audio_file.read() == wav
        return connector._parse_response({
            'text': ' '.join(segment['text'] for segment in segments) if segments else FAREWELL,
            'segments': [dict(segment, start=i, end=i + 1) for i, segment in enumerate(segments)],
        })

    monkeypatch.setattr(connector, 'transcribe', transcribe)
    monkeypatch.setattr('src.services.transcription.get_connector', lambda: connector)
    monkeypatch.setattr('src.utils.audio_conversion.AUDIO_COMPRESS_UPLOADS', False)
    monkeypatch.setattr('src.services.recording_ingestion.CONVERT_WORKERS', 0)
    monkeypatch.setattr('src.clinic.dictation_summary.local_model_ready', lambda: True)
    response = _post(author['id'], content=wav, filename='sample.wav', client_upload_id=str(uuid4()))
    assert response.status_code == 202, response.json
    dictation = db.session.get(ClinicDictation, response.json['dictation_id'])
    job = ProcessingJob.query.filter_by(recording_id=response.json['id'], job_type='transcribe').one()
    _run(job)

    head = revisions.current_revision(dictation)
    summary_jobs = ProcessingJob.query.filter_by(job_type=DICTATION_SUMMARY_JOB, recording_id=dictation.recording_id)
    if expected:
        assert head is not None and head.body == expected
        # Pure silence floskels are not summary input, even when speech audio kept the words.
        assert summary_jobs.count() == (0 if is_silence_artifact(expected) else 1)
    else:
        assert not revisions.history(dictation)
        assert (job.status, job.error_message, job.retry_count) == ('failed', 'no_speech', 0)
        assert not job.recording.transcription and not job.recording.summary
        assert not db.session.get(Recording, dictation.recording_id).transcription
        assert summary_jobs.count() == 0
        assert ProcessingJob.query.filter_by(job_type='summarize', recording_id=job.recording_id).count() == 0
        assert db.session.get(ClinicDictationSummary, dictation.id) is None
        client = app.test_client()
        with client.session_transaction() as session:
            session['_user_id'] = str(author['id'])
            session['_fresh'] = True
        detail = client.get(f'/api/clinic/v1/dictations/{dictation.id}/detail')
        assert detail.status_code == 200, detail.json
        assert detail.json['asr_no_speech'] is True


@pytest.mark.parametrize('second_kind', ['silence', 'speech'])
def test_chunk_merge_keeps_only_speech(second_kind, tmp_path, monkeypatch):
    connector = ASREndpointConnector({'base_url': 'http://127.0.0.1:1'})
    chunks = []
    for index, kind in enumerate(('silence', second_kind)):
        path = tmp_path / f'{index}.wav'
        path.write_bytes(audio_sample(kind))
        chunks.append({'path': str(path), 'filename': path.name, 'index': index,
                       'start_time': index * 2, 'end_time': index * 2 + 2, 'duration': 2, 'size_mb': 0.1})

    monkeypatch.setattr(processing.chunking_service, 'create_chunks', lambda *args: chunks)
    monkeypatch.setattr(processing.chunking_service, 'log_processing_statistics', lambda results: None)
    monkeypatch.setattr(connector, 'transcribe', lambda request: connector._parse_response({
        'text': SPEECH if request.filename == '1.wav' and second_kind == 'speech' else FAREWELL,
    }))
    with app.app_context():
        result = processing.transcribe_chunks_with_connector(connector, chunks[0]['path'], 'full.wav', 'audio/wav', 'de')
    if second_kind == 'silence':
        assert result.no_speech and result.text == ''
    else:
        assert result == SPEECH
