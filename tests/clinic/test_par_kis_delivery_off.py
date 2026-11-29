"""Synthetic Q-05 evidence for disabled KIS delivery and readable history."""

import json
from unittest.mock import Mock

import pytest
from flask import current_app

from src.clinic import kis
from src.clinic.models import ClinicDelivery
from src.database import db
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
    send = Mock(wraps=adapter.deliver)
    lookup = Mock(wraps=adapter.lookup)
    monkeypatch.setattr(adapter, 'deliver', send)
    monkeypatch.setattr(adapter, 'lookup', lookup)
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
    send.assert_not_called()
    targets = cl.get(base + '/output-targets')
    assert [t['id'] for t in targets.json['targets']] == ['txt', 'docx', 'clipboard']
    assert cl.post(base + '/exports', headers=key | csrf, json=_body(c)).status_code == 201
    if legacy_enabled == '0':
        assert kis.deliver(release, c['context'], adapter, 'new-send', NOW).outcome == kis.REFUSED
        assert kis.reconcile(receipt, adapter, NOW).outcome == kis.REFUSED
    send.assert_not_called()
    lookup.assert_not_called()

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


def test_default_finalize_completes_and_legacy_output_job_never_sends(env, monkeypatch):
    monkeypatch.setenv('CLINIC_PROFILE', 'staging')
    monkeypatch.delenv('CLINIC_KIS_DELIVERY_ENABLED', raising=False)
    adapter = env.app.extensions['clinic_kis_adapter'] = kis.MockKisAdapter()
    send = Mock(wraps=adapter.deliver)
    monkeypatch.setattr(adapter, 'deliver', send)
    monkeypatch.setattr('src.clinic.finalize_gates.trusted_context', lambda *_: True)

    finalized = _run(env, 'clinic_finalize', clinic_release_id=env.release, text_hash='h')
    legacy = _run(env, 'clinic_output', clinic_release_id=env.release, target='kis')
    send.assert_not_called()
    assert finalized.status == 'completed'
    assert legacy.status == 'failed' and 'KIS delivery is disabled' in legacy.error_message
    assert jq.CLINIC_DELIVERY_STARTED not in json.loads(legacy.params)
    assert db.session.query(ClinicDelivery).count() == 0
