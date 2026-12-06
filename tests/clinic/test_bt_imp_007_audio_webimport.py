"""BT-IMP-007 Audio-Teil: Mehrfach-Webimport WAV/DSS/DS2/AMR, Dateinamen, keine Dokumente.

Synthetische Dateiköpfe und WAV-Bytes. Kein Philips-Referenzlabor, kein Dokumentimport
(OSD-Q-13). Defekte und nicht unterstützte Dateien bleiben namentlich zuordenbar.
"""
from __future__ import annotations

import json
import wave
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import pytest

from src.app import app, db
from src.clinic import pools, startup
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.models import ClinicDictation, ClinicOriginal
from src.models import ProcessingJob, User

URL = '/api/clinic/v1/imports/batch'

# Packed AMR-NB sizes include the TOC byte (ffmpeg demuxer contract).
_NB_PACKED = (13, 14, 16, 18, 20, 21, 27, 32, 6, 7, 6, 6, 0, 0, 0, 1)


def _wav(frames: int = 1600) -> bytes:
    buffer = BytesIO()
    with wave.open(buffer, 'wb') as handle:
        handle.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
        handle.writeframes((1).to_bytes(2, 'little', signed=True) * frames)
    return buffer.getvalue()


def _amr_nb(frames: int = 30) -> bytes:
    mode = 7
    packed = _NB_PACKED[mode]
    toc = bytes([(mode << 3) | 0x04])
    speech = bytes((index * 17 + 3) & 0xFF for index in range(packed - 1))
    return b'#!AMR\n' + (toc + speech) * frames


@pytest.fixture
def author_client(monkeypatch):
    monkeypatch.setitem(app.config, 'WTF_CSRF_ENABLED', True)
    with app.app_context():
        suffix = uuid4().hex[:8]
        author = User(username=f'imp7-a{suffix}', email=f'imp7-a{suffix}@example.invalid', password='x')
        admin = User(
            username=f'imp7-adm{suffix}', email=f'imp7-adm{suffix}@example.invalid',
            password='x', is_admin=True,
        )
        db.session.add_all([author, admin])
        db.session.flush()
        db.session.add_all(ClinicAccountPolicy(user_id=user.id, status='active') for user in (author, admin))
        db.session.commit()
        pool = pools.create_author_pool(f'IMP007 {suffix}', actor_id=admin.id)
        pools.add_author_member(pool.id, author.id, actor_id=admin.id)
        db.session.commit()
        client = app.test_client()
        with client.session_transaction() as session:
            session.update(_user_id=str(author.id), _fresh=True)
        yield client, author.id


def _post(client, files, *, key='synthetic-bt-imp-007-001'):
    data = {'files': [(BytesIO(content), name) for name, content in files]}
    headers = {
        'Idempotency-Key': key,
        'X-CSRF-Token': client.get('/api/csrf-token').json['csrf_token'],
    }
    return client.post(URL, data=data, headers=headers)


def test_mixed_audio_batch_keeps_names_and_rejects_documents(author_client):
    client, author_id = author_client
    names = [
        'Erster Bericht.wav',
        'PocketMemo.dss',
        'PocketMemo.ds2',
        'Mobiltelefon.amr',
        'Anhang.pdf',
        'Falsch.wav',
    ]
    payloads = [
        _wav(),
        b'\x02dss' + bytes(508),
        b'\x03ds2' + bytes(508),
        _amr_nb(),
        b'%PDF-1.4\nsynthetic\n',
        b'#!AMR\n',
    ]
    files = list(zip(names, payloads))

    response = _post(client, files)
    assert response.status_code == 200
    assert response.cache_control.no_store
    items = response.json['items']
    assert [item['name'] for item in items] == names

    stored = [item for item in items if item['status'] in ('stored', 'replayed')]
    rejected = [item for item in items if item['status'] == 'rejected']
    assert len(stored) == 4
    assert {item['name'] for item in stored} == set(names[:4])
    assert {item['name'] for item in rejected} == {'Anhang.pdf', 'Falsch.wav'}

    pdf = next(item for item in items if item['name'] == 'Anhang.pdf')
    assert pdf['code'] == 'unsupported'
    assert pdf['message']
    assert pdf['dictation_id'] is None and pdf['original_id'] is None

    mismatch = next(item for item in items if item['name'] == 'Falsch.wav')
    assert mismatch['code'] == 'type_mismatch'
    assert mismatch['message']
    assert mismatch['dictation_id'] is None

    with app.app_context():
        assert ClinicDictation.query.filter_by(author_user_id=author_id).count() == 4
        assert ClinicOriginal.query.count() == 4
        root = Path(startup.originals_root(app))
        for item, (name, content) in zip(items[:4], files[:4]):
            assert item['status'] == 'stored'
            assert item['name'] == name
            original = db.session.get(ClinicOriginal, item['original_id'])
            assert json.loads(original.receipt)['origin_ref'] == name
            assert (root / original.storage_key).read_bytes() == content
            dictation = db.session.get(ClinicDictation, item['dictation_id'])
            assert dictation.author_user_id == author_id
            job = ProcessingJob.query.filter_by(
                recording_id=int(original.origin_ref.split(':')[2]), job_type='transcribe',
            ).one()
            assert (job.recording.title, job.recording.original_filename) == (name, name)
