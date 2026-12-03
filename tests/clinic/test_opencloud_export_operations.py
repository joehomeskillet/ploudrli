"""Durable ownership and replay protection with real SQL transactions."""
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
