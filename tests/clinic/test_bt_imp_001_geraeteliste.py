"""BT-IMP-001 software path: Geräteliste und Status in der Importzentrale (PAR-IMP-001).

Covers the web slice: device reports react to connect / empty / reconnect without
duplicates, driver_status missing stays distinct from «no device found», inventory
files are listed with device_count, and the HTTP devices view scopes correctly.
Philips 9600/9620 hardware and station-side type monitoring remain a lab_gap;
Original-BT stays not_run.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.app import app, db
from src.clinic import agent_channel, import_source_config, pools, policy
from src.clinic.identity import ClinicAccountPolicy
from src.models import GroupMembership

from test_import_centre import _data, _env as _env, _sha, env as env
from test_wp_v8_import_routes import _assert_problem, _client, _get, _items


@pytest.fixture
def scene(env, monkeypatch):
    admin, author, lead = (env[key] for key in ("admin", "author", "other"))
    admin.is_admin = True
    db.session.add_all(ClinicAccountPolicy(user_id=user.id, status="active") for user in (admin, author, lead))
    db.session.commit()
    author_pool = pools.create_author_pool("BT-IMP-001 Autoren", actor_id=admin.id)
    staff_pool = pools.create_staff_pool(f"BT-IMP-001 Schreibdienst {author_pool.id}", actor_id=admin.id)
    pools.link_staff_pool(author_pool.id, staff_pool.id, actor_id=admin.id)
    membership = GroupMembership(group_id=staff_pool.group_id, user_id=lead.id, role="admin")
    db.session.add(membership)
    db.session.commit()
    monkeypatch.setenv("CLINIC_IMPORT_ROOT_ALLOWLIST", "/synthetic-imports")
    import_source_config.create_source_config(
        actor_user_id=admin.id, source_kind="device", source_ref="usb-1", approved_root="/synthetic-imports",
        target_author_user_id=author.id, target_pool_id=author_pool.id,
        may_assign_author=lambda actor, target: (actor, target) == (admin.id, author.id),
    )
    policy.register_grant_provider(
        lambda uid: [policy.Grant("own", frozenset({"import"}))] if uid == author.id else [],
    )
    return {**env, "lead_membership": membership, "author_pool": author_pool}


def _report(scene, devices, *, hour, root="usb-1", items=None):
    agent_channel.report_inventory(
        scene["principal"], scene["policy"],
        {
            "items": items if items is not None else [],
            "device_reports": [{"root_id": root, "devices": devices}],
        },
        now=datetime(2026, 12, 6, hour, tzinfo=timezone.utc),
    )


def test_bt_imp_001_reconnect_keeps_single_device_entry(scene):
    """Anstecken / Abziehen / Wiederanschluss: Liste reagiert, keine Duplikate."""
    client = _client(scene["author"])
    device = {
        "device_id": "philips-lfh9600",
        "device_type": "philips-9600",
        "driver_status": "available",
        "capabilities": {"author_list": True},
    }
    _report(scene, [device], hour=9)
    first = _get(client, "devices").json
    assert first["device_count"] == 1
    assert first["items"][0]["device_id"] == "philips-lfh9600"
    assert first["items"][0]["driver_status"] == "available"

    _report(scene, [], hour=10)
    empty = _get(client, "devices").json
    assert empty == {
        "items": [],
        "device_count": 0,
        "last_report_at": "2026-12-06T10:00:00Z",
    }

    _report(scene, [device], hour=11)
    again = _get(client, "devices").json
    assert again["device_count"] == 1
    assert [row["device_id"] for row in again["items"]] == ["philips-lfh9600"]
    assert again["last_report_at"] == "2026-12-06T11:00:00Z"


def test_bt_imp_001_missing_driver_distinct_from_not_found(scene):
    """Fehlender Treiber und nicht gefundenes Gerät sind unterscheidbar."""
    client = _client(scene["author"])
    missing = {
        "device_id": "philips-lfh9620",
        "device_type": "philips-9620",
        "driver_status": "missing",
        "capabilities": None,
    }
    _report(scene, [missing], hour=12)
    reported = _get(client, "devices").json
    assert reported["device_count"] == 1
    assert reported["items"][0]["driver_status"] == "missing"
    assert reported["items"][0]["device_id"] == "philips-lfh9620"

    _report(scene, [], hour=13)
    not_found = _get(client, "devices").json
    assert not_found["device_count"] == 0
    assert not_found["items"] == []
    assert not_found["last_report_at"] == "2026-12-06T13:00:00Z"
    assert reported["items"][0]["driver_status"] != "available"
    assert not_found != reported


def test_bt_imp_001_inventory_files_and_device_count_together(scene):
    """Geräteanzahl und Diktatdateien der Quelle sind zusammen sichtbar."""
    data = _data("bt-imp-001")
    items = [
        dict(
            source_id="src-a", root_id="usb-1", relative_path="synth/a.dss",
            size=len(data), sha256=_sha(data), mtime_utc="2026-12-06T09:00:00Z",
            snapshot_version="v1",
        ),
        dict(
            source_id="src-b", root_id="usb-1", relative_path="synth/b.dss",
            size=len(data), sha256=_sha(data + b"b"), mtime_utc="2026-12-06T09:05:00Z",
            snapshot_version="v1",
        ),
    ]
    device = {
        "device_id": "philips-lfh9600",
        "driver_status": "available",
        "capabilities": {"author_list": True},
    }
    _report(scene, [device], hour=14, items=items)
    author_client = _client(scene["author"])
    devices = _get(author_client, "devices").json
    inventory = _items(author_client, "inventory")
    assert devices["device_count"] == 1
    assert {row["relative_path"] for row in inventory} == {"synth/a.dss", "synth/b.dss"}
    assert all(row["root_id"] == "usb-1" for row in inventory)


def test_bt_imp_001_late_older_report_does_not_duplicate(scene):
    """Späterer Commit einer älteren Meldung erzeugt keinen zweiten Eintrag."""
    client = _client(scene["author"])
    device = {"device_id": "local-device", "driver_status": "unknown"}
    _report(scene, [device], hour=15)
    _report(scene, [device], hour=16)
    _report(scene, [], hour=15)
    view = _get(client, "devices").json
    assert view["device_count"] == 1
    assert view["items"] == [{
        "agent_id": scene["agent_id"],
        "root_id": "usb-1",
        "device_id": "local-device",
        "capabilities": None,
        "driver_status": "unknown",
        "last_report_at": "2026-12-06T16:00:00Z",
    }]


def test_bt_imp_001_devices_endpoint_is_read_only(scene):
    """Geräteansicht ist GET-only; keine Schreibmethode am HTTP-Pfad."""
    rule = next(rule for rule in app.url_map.iter_rules() if rule.rule.endswith("/imports/devices"))
    assert {"POST", "PUT", "PATCH", "DELETE"}.isdisjoint(rule.methods)
    _assert_problem(_get(app.test_client(), "devices"), 401)
