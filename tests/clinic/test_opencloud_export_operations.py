"""Durable ownership and replay protection with real SQL transactions."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from flask import Flask

from src.clinic import opencloud_operations as ops
from src.database import db


@pytest.fixture
def app(tmp_path):
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + str(tmp_path / "ops.db")
    db.init_app(app)
    with app.app_context():
        ops.Operation.__table__.create(db.engine)
        yield app


def reserve(opid, *, uid=3, name="Notizen.md", folder="stable-id", handle="user-handle", doc="doc-version"):
    return ops.reserve(uid=uid, operation_id=opid, origin="https://example.invalid", folder_key=folder,
                       folder_handle=handle, filename=name, fmt="md", doc_id=doc, did="dictation",
                       digest="a" * 64)


def test_replay_is_owner_bound_and_uses_resource_identity(app):
    first = str(uuid4())
    second = str(uuid4())
    row, fresh = reserve(first)
    assert fresh and row.state == "checking"
    db.session.remove()
    assert reserve(first, handle="another-signed-envelope")[1] is False
    assert ops.find(4, first) is None
    with pytest.raises(ops.Conflict, match="operation_mismatch"):
        reserve(first, name="Anders.md")
    with pytest.raises(ops.Conflict, match="target_busy"):
        reserve(second)
    assert reserve(second, uid=4)[1]
    row = ops.find(3, first)
    ops.finish(row, "saved", open_url="https://example.invalid/f/id")
    assert reserve(first)[0].state == "saved"
    assert reserve(second)[1]


def test_other_target_or_source_cannot_reuse_operation_id(app):
    opid = str(uuid4())
    reserve(opid)
    for override in ({"folder": "other"}, {"doc": "other"}):
        with pytest.raises(ops.Conflict, match="operation_mismatch"):
            reserve(opid, **override)


def test_only_explicit_frontmatter_fid_is_compared_as_text():
    from src.clinic.opencloud_document import CaseMetadataError, export_fid
    assert export_fid("Text mit Fall 00142") is None
    assert export_fid("fall_id: 142") is None
    for value in ("'00142'", '"00142"', '00142'):
        assert export_fid(f"---\nfall_id: {value}\n---\nFliesstext") == "00142"
    assert export_fid("---\nfall_id: FID-0007\n---") == "FID-0007"
    with pytest.raises(CaseMetadataError):
        export_fid("---\nfall_id: '142'\nfall_id: '00142'\n---")


def test_callback_codes_and_target_handles_do_not_reach_access_log():
    import logging
    from src.clinic.case_handoff import CaseAccessLogFilter
    for path in ("oidc/keycloak/callback", "opencloud/connection/callback", "opencloud/folders"):
        record = logging.LogRecord("werkzeug", logging.INFO, "", 0, "GET %s HTTP/1.1",
                                   (f"/api/clinic/v1/{path}?code=synthetic_marker",), None)
        assert CaseAccessLogFilter().filter(record)
        assert "synthetic_marker" not in record.getMessage()


@pytest.mark.parametrize("same_operation", (False, True))
def test_simultaneous_confirmations_reserve_once(app, same_operation):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    ready = Barrier(2)
    first = str(uuid4())
    def attempt(opid):
        with app.app_context():
            ready.wait(timeout=5)
            try:
                return reserve(opid)[1]
            except ops.Conflict as error:
                return str(error)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, (first, first if same_operation else str(uuid4()))))
    assert results.count(True) == 1
    assert (False if same_operation else "target_busy") in results


def _aware(value):
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


def test_lease_starts_at_reserve_and_late_claim_cannot_put(app):
    from src.clinic.opencloud_upload import SECONDS
    assert ops.LEASE == timedelta(seconds=SECONDS)
    assert ops.GRACE == timedelta(seconds=5 + 25 + 3 * 25)
    opid = str(uuid4())
    row, fresh = reserve(opid)
    assert fresh and _aware(row.lock_until) > datetime.now(timezone.utc)
    expiry = datetime.now(timezone.utc) + timedelta(seconds=30)
    assert ops.claim_put(row, "file", expiry) is True
    assert ops.find(3, opid).remote_id == "file"
    ops.finish(row, "saved", open_url="https://example.invalid/f/file")
    assert ops.claim_put(row, "other", expiry) is False
    done = ops.find(3, opid)
    assert done.state == "saved" and done.remote_id == "file" and done.active_target is None
    blocked = str(uuid4())
    waiting, _ = reserve(blocked, name="Andere.md")
    ops.finish(waiting, "unconfirmed", error_code="upload_unconfirmed", status=200)
    assert ops.claim_put(waiting, "late", expiry) is False
    released = ops.find(3, blocked)
    assert released.state == "unconfirmed" and released.remote_id is None and released.active_target is None
    again, fresh_again = reserve(str(uuid4()), name="Andere.md")
    assert fresh_again and again.state == "checking"
    assert reserve(blocked, name="Andere.md")[0].state == "unconfirmed"


def test_missing_lease_is_armed_once(app):
    row, _ = reserve(str(uuid4()), name="Alt.md")
    row.lock_until = None
    db.session.commit()
    started = datetime.now(timezone.utc)
    ops.arm_lease(row, started)
    assert _aware(row.lock_until) >= started + ops.LEASE + ops.GRACE - timedelta(seconds=1)
    stamped = row.lock_until
    ops.arm_lease(row, started + timedelta(hours=1))
    assert row.lock_until == stamped


def test_new_explicit_attempt_can_reuse_expired_name_without_old_browser_receipt(app):
    earlier, _ = reserve("old-receipt")
    earlier.lock_until = datetime.now(timezone.utc) - ops.GRACE - timedelta(seconds=1)
    db.session.commit()
    later, fresh = reserve("new-receipt")
    assert fresh and later.active_target
    old = ops.find(3, "old-receipt")
    assert (old.state, old.active_target) == ("unconfirmed", None)
    assert not ops.claim_put(old, "too-late", datetime.now(timezone.utc) + ops.LEASE)
