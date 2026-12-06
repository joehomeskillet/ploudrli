"""BT-IMP-003 software path: Mehrfachversand with tri-state metadata (PAR-IMP-003).

Covers package acceptance on the web device-send route: per-file outcomes, no
atomic batch success field, title keep, shared recipient, unselected inventory
untouched, and partial OPEN/REJECTED in one request. ASR keep/enable/disable and
file-level title/priority preservation after ingest stay in
``test_wp_device_send_metadata.py``. Philips/reference lab remains a lab_gap.
"""

from __future__ import annotations

import pytest

from src.app import app, db
from src.clinic import agent_channel, import_centre, import_source_config, pools
from src.clinic.identity import ClinicAccountPolicy
from src.models import GroupMembership

from test_import_centre import _env as _env, _sha, env as env
from test_stub_asr import FIXTURE
from test_wp_device_send_route import _call
from test_wp_v8_import_routes import _client


@pytest.fixture(autouse=True)
def _csrf_enabled(monkeypatch):
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", True)


@pytest.fixture
def scene(env, monkeypatch):
    admin, author, typist = (env[key] for key in ("admin", "author", "other"))
    admin.is_admin = True
    typist.name = "Synthetischer Schreibdienst"
    db.session.add_all(ClinicAccountPolicy(user_id=user.id, status="active") for user in (admin, author, typist))
    db.session.commit()
    author_pool = pools.create_author_pool("BT-IMP-003 Autoren", actor_id=admin.id)
    pools.add_author_member(author_pool.id, author.id, actor_id=admin.id)
    staff_pool = pools.create_staff_pool(f"BT-IMP-003 Schreibdienst {author_pool.id}", actor_id=admin.id)
    pools.link_staff_pool(author_pool.id, staff_pool.id, actor_id=admin.id)
    db.session.add(GroupMembership(group_id=staff_pool.group_id, user_id=typist.id, role="member"))
    db.session.commit()
    monkeypatch.setenv("CLINIC_IMPORT_ROOT_ALLOWLIST", "/synthetic-imports")
    # No fixed pool: unique membership must choose the pool for recipients.
    import_source_config.create_source_config(
        actor_user_id=admin.id, source_kind="device", source_ref="usb-1", approved_root="/synthetic-imports",
        target_author_user_id=author.id, target_pool_id=None,
        may_assign_author=lambda actor, target: (actor, target) == (admin.id, author.id),
    )
    data = FIXTURE.read_bytes()
    agent_channel.report_inventory(env["principal"], env["policy"], {"items": [
        dict(source_id=f"source-{i}", root_id="usb-1", relative_path=f"file-{i}.wav", size=len(data),
             sha256=_sha(data), mtime_utc="2026-11-27T09:00:00Z", snapshot_version="v1")
        for i in range(3)
    ]})
    client = _client(admin)
    rows = _call(client, "inventory").json["items"]
    assert len(rows) == 3
    assert all(row["device_recipient_ids"] == [typist.id] for row in rows)
    return {**env, "client": client, "rows": rows, "pool": author_pool.id, "typist": typist}


def test_bt_imp_003_select_two_keep_title_shared_recipient_per_file(scene):
    """Two of three selected; shared recipient; title keep; per-file OPEN; third untouched."""
    client, rows, typist = scene["client"], scene["rows"], scene["typist"]
    selected = [rows[0]["snapshot_id"], rows[1]["snapshot_id"]]
    untouched = rows[2]
    body = {
        "agent_id": scene["agent_id"],
        "source_snapshot_ids": selected,
        "overrides": {
            "title": {"op": "keep"},
            "priority": {"op": "keep"},
            "recipient_user_id": {"op": "set", "value": typist.id},
            "asr": "keep",
        },
    }
    response = _call(client, "device-send", body=body, key="bt-imp-003-keep")
    assert response.status_code == 200
    payload = response.json
    assert set(payload) == {"items", "count"}
    assert "success" not in payload
    assert "ok" not in payload
    assert payload["count"] == 2
    assert [item["snapshot_id"] for item in payload["items"]] == selected
    assert [item["status"] for item in payload["items"]] == ["OPEN", "OPEN"]
    assert all(item.get("intent_id") for item in payload["items"])

    intents = _call(client, "intents").json["items"]
    assert len(intents) == 2
    assert {item["source_ref"] for item in intents} == {rows[0]["source_id"], rows[1]["source_id"]}
    for item in intents:
        meta = item["metadata"]
        assert meta["title"] == {"op": "keep"}
        assert meta["priority"] == {"op": "keep"}
        assert meta["recipient_user_id"] == {"op": "set", "value": typist.id}
        assert meta["asr"] == "keep"
        assert item["target_pool_id"] in (None, scene["pool"])

    inventory = agent_channel.ClinicAgentInventory.query.filter_by(source_id=untouched["source_id"]).one()
    assert inventory.sha256 == untouched["sha256"]
    assert import_centre.ClinicImportDelivery.query.filter_by(source_id=untouched["source_id"]).count() == 0
    assert agent_channel.ClinicAgentIntent.query.filter_by(source_id=untouched["source_id"]).count() == 0


@pytest.mark.parametrize("asr", ["keep", "enable", "disable"])
def test_bt_imp_003_asr_tri_state_on_device_send(scene, asr):
    """Each ASR tri-state is accepted on the batch send and stored per intent."""
    client, rows = scene["client"], scene["rows"]
    body = {
        "agent_id": scene["agent_id"],
        "source_snapshot_ids": [rows[0]["snapshot_id"]],
        "overrides": {"title": {"op": "keep"}, "asr": asr},
    }
    response = _call(client, "device-send", body=body, key=f"bt-imp-003-asr-{asr}")
    assert response.status_code == 200
    assert response.json["items"][0]["status"] == "OPEN"
    queued = _call(client, "intents").json["items"]
    assert len(queued) == 1
    assert queued[0]["metadata"]["asr"] == asr
    assert queued[0]["metadata"]["title"] == {"op": "keep"}


def test_bt_imp_003_partial_batch_keeps_successful_items(scene):
    """One OPEN and one REJECTED in the same request; no atomic all-or-nothing success."""
    client, rows = scene["client"], scene["rows"]
    first = dict(
        agent_id=scene["agent_id"], source_snapshot_ids=[rows[0]["snapshot_id"]],
        overrides={"title": {"op": "keep"}, "asr": "disable"},
    )
    assert _call(client, "device-send", body=first, key="bt-imp-003-first").json["items"][0]["status"] == "OPEN"
    mixed = dict(
        agent_id=scene["agent_id"],
        source_snapshot_ids=[rows[0]["snapshot_id"], rows[1]["snapshot_id"]],
        overrides={"title": {"op": "keep"}, "asr": "enable"},
    )
    response = _call(client, "device-send", body=mixed, key="bt-imp-003-partial")
    assert response.status_code == 200
    items = response.json["items"]
    assert [(item["status"], item.get("code")) for item in items] == [
        ("REJECTED", "CONFLICT"), ("OPEN", None),
    ]
    assert set(response.json) == {"items", "count"}
    assert import_centre.ClinicImportIntent.query.count() == agent_channel.ClinicAgentIntent.query.count() == 2
