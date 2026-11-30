"""Synthetic context adapters. Delivery scripts and reconcile are retired.

Acceptance catalog entries stay not_run. Nothing here is proof of a real KIS.
The old CLINIC_KIS_DELIVERY_ENABLED flag cannot bring a write method back.
"""

import pytest

from src.clinic import config, kis
from src.clinic.kis import DisabledAdapter, MockInProductionError, MockKisAdapter, payload_hash


@pytest.mark.parametrize("value", ["1", "0", None])
def test_old_flag_cannot_reenable_writes(monkeypatch, value):
    monkeypatch.setenv("CLINIC_MODE", "1")
    monkeypatch.setenv("CLINIC_PROFILE", "staging")
    if value is None:
        monkeypatch.delenv("CLINIC_KIS_DELIVERY_ENABLED", raising=False)
    else:
        monkeypatch.setenv("CLINIC_KIS_DELIVERY_ENABLED", value)
    assert not hasattr(config, "kis_delivery_enabled")
    assert not hasattr(kis, "deliver") and not hasattr(kis, "reconcile")
    adapter = MockKisAdapter()
    disabled = DisabledAdapter()
    assert not hasattr(adapter, "deliver") and not hasattr(adapter, "lookup")
    assert not hasattr(disabled, "deliver") and not hasattr(disabled, "lookup")
    assert disabled.enabled is False
    assert disabled.check_context({"case_ref": "x"}).ok is False


def test_mock_refuses_to_exist_in_production_profile(monkeypatch):
    monkeypatch.setenv("CLINIC_PROFILE", "production")
    with pytest.raises(MockInProductionError):
        MockKisAdapter()


def test_mock_context_check_uses_the_known_tuple():
    known = {
        "source_system": "kis", "tenant_scope": "site",
        "case_ref": "case-1", "patient_ref": "patient-1",
    }
    adapter = MockKisAdapter(known_contexts={("kis", "site", "case-1", "patient-1")})
    assert adapter.check_context(known).ok is True
    assert adapter.check_context({**known, "case_ref": "other"}).ok is False
    assert MockKisAdapter().check_context(known).ok is True


def test_payload_hash_is_order_independent():
    assert payload_hash({"b": 1, "a": 2}) == payload_hash({"a": 2, "b": 1})
    assert len(payload_hash({"a": 1})) == 64
