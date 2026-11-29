"""Synthetic Q-05 evidence for disabled KIS delivery and readable history."""

import json

import pytest
from flask import current_app

from src.clinic import kis
from src.clinic.models import ClinicDelivery
from src.database import db
from src.models import ProcessingJob, Recording
from src.services import job_queue as jq
from test_wp_v8_clinic_job_handlers import _run, env  # noqa: F401
from test_wp_v8_output_routes import NOW, _base, _body, _key, _release, case, web  # noqa: F401


@pytest.mark.parametrize('legacy_enabled', ['0', '1'])
def test_exports_refuse_kis_and_preserve_history(web, monkeypatch, legacy_enabled):
    monkeypatch.setenv('CLINIC_PROFILE', 'staging')
    monkeypatch.setenv('CLINIC_KIS_DELIVERY_ENABLED', legacy_enabled)
    client, c = web
    release = _release(c)
    adapter = kis.MockKisAdapter()
    monkeypatch.setitem(current_app.extensions, 'clinic_kis_adapter', adapter)
    assert not hasattr(adapter, 'deliver') and not hasattr(adapter, 'lookup')
    assert not hasattr(kis, 'deliver') and not hasattr(kis, 'reconcile')
    receipt = ClinicDelivery(release_id=release.id, target=adapter.name, idempotency_key='historical',
                             payload_hash='d' * 64, state='UNKNOWN', created_at=NOW)
    db.session.add(receipt)
    db.session.commit()
    cl, csrf = client(c['actor'])
    base = _base(c)

    key = _key()
    for request_key in (key, key, _key()):
        refused = cl.post(base + '/exports', headers=request_key | csrf, json=_body(c, 'kis'))
        assert (refused.status_code, refused.json['code']) == (400, 'INVALID_PAYLOAD')
    targets = cl.get(base + '/output-targets')
    assert [t['id'] for t in targets.json['targets']] == ['txt', 'docx', 'clipboard']
    assert cl.post(base + '/exports', headers=key | csrf, json=_body(c)).status_code == 201

    status = cl.get(base + f'/exports/{receipt.id}')
    assert status.status_code == 404
    history = cl.get(base + '/history')
    assert history.status_code == 200
    assert [item for item in history.json['events'] if item['kind'] == 'delivery'] == [{
        'kind': 'delivery', 'id': receipt.id, 'action': 'delivery',
        'at': '2026-11-20T09:00:00+00:00', 'state': 'UNKNOWN',
    }]
    other, _ = client(c['other'])
    assert other.get(base + f'/exports/{receipt.id}').status_code == 404
    assert other.get(base + '/history').status_code == 404
    db.session.refresh(receipt)
    assert (receipt.state, receipt.idempotency_key, receipt.payload_hash, receipt.external_document_id) == (
        'UNKNOWN', 'historical', 'd' * 64, None)
    assert db.session.query(ClinicDelivery).count() == 1


@pytest.mark.parametrize('legacy_enabled', [None, '0', '1'])
def test_default_finalize_completes_and_legacy_output_job_never_sends(env, monkeypatch, legacy_enabled):
    monkeypatch.setenv('CLINIC_PROFILE', 'staging')
    if legacy_enabled is None:
        monkeypatch.delenv('CLINIC_KIS_DELIVERY_ENABLED', raising=False)
    else:
        monkeypatch.setenv('CLINIC_KIS_DELIVERY_ENABLED', legacy_enabled)
    adapter = env.app.extensions['clinic_kis_adapter'] = kis.MockKisAdapter()
    assert not hasattr(adapter, 'deliver')
    monkeypatch.setattr('src.clinic.finalize_gates.trusted_context', lambda *_: True)
    recording = db.session.get(Recording, env.recording)
    recording.transcription = 'keep'
    recording.status = 'COMPLETED'
    db.session.commit()

    with pytest.raises(jq.ClinicJobRefused, match='nothing was sent'):
        jq.job_queue.enqueue(user_id=env.ids['author'], recording_id=env.recording,
                             job_type='clinic_output', params={'clinic_release_id': env.release, 'target': 'kis'})
    finalized = _run(env, 'clinic_finalize', clinic_release_id=env.release, text_hash='h')
    legacy = ProcessingJob(
        user_id=env.ids['author'], recording_id=env.recording, job_type='clinic_output',
        params=json.dumps({'clinic_release_id': env.release, 'target': 'kis'}), status='queued',
    )
    db.session.add(legacy)
    db.session.commit()
    jq.job_queue._process_job(legacy)
    db.session.expire_all()
    legacy = db.session.get(ProcessingJob, legacy.id)
    recording = db.session.get(Recording, env.recording)
    assert finalized.status == 'completed'
    assert legacy.status == 'failed' and 'nothing was sent' in legacy.error_message
    assert jq.CLINIC_DELIVERY_STARTED not in json.loads(legacy.params)
    assert recording.transcription == 'keep' and recording.status == 'COMPLETED'
    assert db.session.query(ClinicDelivery).count() == 0
