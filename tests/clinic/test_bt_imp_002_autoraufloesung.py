"""BT-IMP-002 software path: Autorauflösung Geräte-ID / Header (PAR-IMP-002).

Covers exclusive device-id mapping, shared header/alias mapping, refusal of
desktop/windows login fallback, and explicit clarification before handoff when
the author is unknown. Original-BT and Philips lab remain a lab_gap.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from src.clinic import agent_channel as ch
from src.clinic import import_centre as ic
from src.clinic import policy
from src.clinic.agent_channel import AgentChannelError
from src.clinic.author_resolution import normalise_alias
from src.clinic.import_visibility import ClarificationPolicy
from src.clinic.models import ClinicDictation, ClinicOriginal
from src.database import db

from test_import_centre import NOW, _data, _env as _env, _intent, _upload, env as env


@pytest.fixture(autouse=True)
def _import_grants(env, monkeypatch):
    allowed = {env["author"].id, env["other"].id}
    monkeypatch.setattr(policy, "_grant_providers", [
        lambda uid: (policy.Grant("all", frozenset({"import"})),) if uid in allowed else (),
    ])


def _finalize(env, ingest_id, body, *, now=NOW, **evidence):
    return ic.finalize_delivery(
        env["principal"], env["policy"], ingest_id=ingest_id, body=body,
        ingest_service=env["service"], now=now, **evidence,
    )


def test_bt_imp_002_device_id_maps_to_correct_author(env, clinic_on):
    """Bekannte Geräte-ID führt zum richtigen Autor (exklusives Gerät)."""
    other = _intent(env, actor_user_id=env["other"].id, now=NOW - timedelta(minutes=1))
    expected = _intent(env)
    data = _data("bt-imp-002-device")
    ingest_id, body, _ = _upload(env, data)
    receipt = _finalize(env, ingest_id, body, device_map={"USB-1": env["author"].id}, alias_map={})
    assert receipt["state"] == "STORED"
    assert receipt["import"]["intent_id"] == expected["id"]
    assert db.session.get(ic.ClinicImportIntent, other["id"]).status == "OPEN"
    assert db.session.get(ClinicDictation, receipt["dictation_id"]).author_user_id == env["author"].id


def test_bt_imp_002_header_alias_maps_when_device_shared(env, clinic_on):
    """Geteiltes Gerät: Autor-Feld im Header führt zum richtigen Autor."""
    other = _intent(env, actor_user_id=env["other"].id, now=NOW - timedelta(minutes=1))
    expected = _intent(env)
    data = _data("bt-imp-002-header")
    ingest_id, body, _ = _upload(env, data)
    row = db.session.get(ch.ClinicAgentIngest, ingest_id)
    headers = {(env["agent_id"], row.source_id, row.snapshot_version, body["sha256"]): "  A\u0308da   Test  "}
    receipt = _finalize(
        env, ingest_id, body, device_map={},
        alias_map={normalise_alias("Äda Test"): [env["author"].id]},
        embedded_author_for=lambda *key: headers.get(key),
    )
    assert receipt["state"] == "STORED"
    assert receipt["import"]["intent_id"] == expected["id"]
    assert db.session.get(ic.ClinicImportIntent, other["id"]).status == "OPEN"
    assert db.session.get(ClinicDictation, receipt["dictation_id"]).author_user_id == env["author"].id


@pytest.mark.parametrize("case,extra_body", [
    ("unknown-header", {"embedded_author": "Unknown Person"}),
    ("no-id", {}),
    ("login-hint", {
        "windows_login": "desktop-login-user",
        "suggested_author_user_id": 999001,
        "author_user_id": 999002,
        "desktop_login": "desktop-login-user",
    }),
])
def test_bt_imp_002_unknown_never_uses_desktop_login(env, clinic_on, case, extra_body):
    """Unbekannte oder fehlende Kennung wird nicht dem Desktoplogin zugeschlagen."""
    _intent(env)
    data = _data(f"bt-imp-002-{case}")
    ingest_id, body, _ = _upload(env, data)
    row = db.session.get(ch.ClinicAgentIngest, ingest_id)
    body.update(extra_body)
    headers = {}
    if case == "unknown-header":
        headers[(env["agent_id"], row.source_id, row.snapshot_version, body["sha256"])] = "Unknown Person"
    receipt = _finalize(
        env, ingest_id, body, device_map={},
        alias_map={normalise_alias("Known Author"): [env["author"].id]},
        embedded_author_for=lambda *key: headers.get(key),
    )
    assert receipt["state"] == "UNKNOWN"
    assert receipt["import"]["status"] == "UNASSIGNED"
    assert receipt["import"]["intent_id"] is None
    assert receipt["permitted_post_step"] == "none"
    assert receipt["deletion_permitted"] is False
    assert ClinicDictation.query.count() == 0
    original = db.session.get(ic.ClinicImportOriginal, receipt["import"]["delivery_id"])
    assert original is not None
    assert env["service"].file_path(original.storage_key).read_bytes() == data


def test_bt_imp_002_manual_assignment_visible_before_handoff(env, clinic_on):
    """Manuelle Korrektur in der Klärliste vor Übergabe; kein stilles Zuweisen."""
    stale = _intent(env)
    data = _data("bt-imp-002-manual")
    ingest_id, body, _ = _upload(env, data)
    first = _finalize(
        env, ingest_id, body,
        device_map={}, alias_map={},
        embedded_author_for=lambda *_: None,
    )
    assert first["state"] == "UNKNOWN" and first["import"]["status"] == "UNASSIGNED"
    assert ClinicDictation.query.count() == 0
    delivery_id = first["import"]["delivery_id"]
    version = db.session.get(ch.ClinicAgentIngest, ingest_id).snapshot_version
    clarify = ClarificationPolicy(may_access=lambda *_: True, may_target=lambda *_: True)
    late = NOW + timedelta(days=2)
    with pytest.raises(AgentChannelError, match="intent is not open"):
        ic.assign_unassigned(
            actor_user_id=env["author"].id, delivery_id=delivery_id,
            intent_id=stale["id"], policy=clarify,
            expected_snapshot_version=version, now=late,
        )
    confirmed = _intent(env, now=late)
    ic.assign_unassigned(
        actor_user_id=env["author"].id, delivery_id=delivery_id,
        intent_id=confirmed["id"], policy=clarify,
        expected_snapshot_version=version, now=late,
    )
    healed = _finalize(env, ingest_id, body, now=late)
    assert healed["state"] == "STORED"
    assert healed["import"]["intent_id"] == confirmed["id"]
    assert ClinicDictation.query.one().author_user_id == env["author"].id
    original = db.session.get(ic.ClinicImportOriginal, delivery_id)
    assert ClinicOriginal.query.one().storage_key == original.storage_key
