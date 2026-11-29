"""Recording lifecycle operations complete without enqueueing webhooks."""

import ast
import json
import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.app import app, db
from src.models import ProcessingJob, Recording, RecordingTombstone, User, Webhook, WebhookDelivery
import src.tasks.processing as proc

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def rec():
    with app.app_context():
        s = uuid.uuid4().hex[:8]
        u = User(username=f"lc_{s}", email=f"lc_{s}@local.test", password="x")
        db.session.add(u)
        db.session.commit()
        r = Recording(user_id=u.id, title="Sync", original_filename="s.wav", status="PROCESSING",
                      transcription="Speaker 1: " + "we agreed on the plan. " * 5)
        db.session.add(r)
        db.session.commit()
        ids = (u.id, r.id)
    yield ids
    with app.app_context():
        for model, oid in ((Recording, ids[1]), (User, ids[0])):
            obj = db.session.get(model, oid)
            if obj is not None:
                db.session.delete(obj)
        db.session.commit()


def _completion(text):
    return MagicMock(choices=[MagicMock(message=MagicMock(content=text, reasoning=None))])


def test_edit_and_delete_preserve_change_tracking_without_enqueuing(rec):
    from src.services.recording_deletion import delete_recording_completely

    uid, rid = rec
    with app.app_context():
        hook = Webhook(user_id=uid, name="synthetic", url="https://example.invalid/hook",
                       secret="a" * 40, events=json.dumps(["recording.updated", "recording.deleted"]))
        db.session.add(hook)
        db.session.commit()
        hook_id = hook.id
        # SQLite reuses ids: another file may have left a tombstone for the same pair.
        older = [t.id for t in RecordingTombstone.query.filter_by(recording_id=rid, user_id=uid)]
        ours = RecordingTombstone.query.filter_by(recording_id=rid, user_id=uid).filter(
            RecordingTombstone.id.notin_(older))
        try:
            recording = db.session.get(Recording, rid)
            previous = recording.updated_at
            recording.title = "Synthetic edit"
            db.session.commit()
            assert recording.updated_at > previous
            assert WebhookDelivery.query.filter_by(webhook_id=hook_id).count() == 0

            delete_recording_completely(recording, reason="retention")
            assert db.session.get(Recording, rid) is None
            tombstone = ours.one()
            assert tombstone.reason == "retention"
            assert WebhookDelivery.query.filter_by(webhook_id=hook_id).count() == 0
        finally:
            WebhookDelivery.query.filter_by(webhook_id=hook_id).delete()
            Webhook.query.filter_by(id=hook_id).delete()
            ours.delete(synchronize_session=False)
            db.session.commit()


@pytest.fixture
def local_text_model(monkeypatch):
    url = "http://127.0.0.1:9/v1"
    monkeypatch.setenv("TEXT_MODEL_BASE_URL", url)
    monkeypatch.setattr(proc, "client", MagicMock(base_url=url))


def test_a_summary_completes_without_a_webhook(rec, local_text_model):
    _, rid = rec
    with app.app_context(), patch.object(proc, "call_llm_completion", return_value=_completion("## Summary")):
        before = WebhookDelivery.query.count()
        proc.generate_summary_only_task(app.app_context(), rid)
        assert db.session.get(Recording, rid).summary == "## Summary"
        assert db.session.get(Recording, rid).status == "COMPLETED"
        assert WebhookDelivery.query.count() == before


def test_a_failed_summary_step_raises_without_a_webhook(rec, local_text_model):
    from src.services.error_classification import SummaryStepFailed
    _, rid = rec
    with app.app_context(), patch.object(proc, "call_llm_completion", side_effect=RuntimeError("model unavailable")):
        before = WebhookDelivery.query.count()
        with pytest.raises(SummaryStepFailed):
            proc.generate_summary_only_task(app.app_context(), rid)
        assert WebhookDelivery.query.count() == before


@pytest.mark.parametrize("module", [
    "api/recording_sessions",
    "api/recordings",
    "services/recording_changes",
    "services/recording_deletion",
    "services/recording_ingestion",
    "services/recording_merge",
    "services/job_queue",
    "tasks/processing",
    "app",
    "config/startup",
])
def test_lifecycle_module_has_no_webhook_dispatch_dependency(module):
    tree = ast.parse((ROOT / "src" / f"{module}.py").read_text(encoding="utf-8"))
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            imports.add(node.module or "")
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            imports.update(alias.name for alias in node.names)
    assert not any(name.endswith("webhook_dispatch") for name in imports)


def test_webhook_dispatcher_module_is_gone():
    assert not (ROOT / "src" / "services" / "webhook_dispatch.py").is_file()


def test_merge_enqueues_job_without_a_webhook(rec):
    uid, rid = rec
    from src.services import recording_merge
    with app.app_context():
        user = db.session.get(User, uid)
        a = db.session.get(Recording, rid)
        b = Recording(user_id=uid, title="Sync 2", original_filename="t.wav", status="COMPLETED")
        db.session.add(b)
        db.session.commit()
        before = WebhookDelivery.query.count()
        with patch.object(recording_merge, "_validate_sources", return_value=[a, b]):
            merged = recording_merge.create_merge_recording(user, [a.id, b.id])
        try:
            assert WebhookDelivery.query.count() == before
            assert ProcessingJob.query.filter_by(recording_id=merged.id, job_type="merge").one().status == "queued"
        finally:
            ProcessingJob.query.filter_by(recording_id=merged.id).delete()
            for obj in (merged, b):
                db.session.delete(db.session.merge(obj))
            db.session.commit()
