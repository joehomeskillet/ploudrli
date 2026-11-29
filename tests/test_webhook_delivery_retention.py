"""Historical webhook rows stay after the dispatcher and its sweep are gone.

WEBHOOK_GLOBAL_ENABLED=true and WEBHOOK_DELIVERY_RETENTION_DAYS=1 used to prune
old deliveries and post them. The recording-session cleanup loop must leave
every seeded row untouched and must not open an outbound connection.

SHARED-DB: the user, webhook and deliveries are removed afterwards. The suite
database is SQLite. The cleanup loop uses the same SQLAlchemy models, so a row
that survives here is not deleted by that loop. This is not a disposable
PostgreSQL proof.
"""

from __future__ import annotations

import http.server
import importlib
import json
import threading
import time
import uuid
from datetime import datetime, timedelta

import pytest

from src.app import app, db
from src.config import startup
from src.models import User, Webhook, WebhookDelivery

_COLUMNS = (
    "id", "webhook_id", "event_id", "event_type", "payload", "attempt_count",
    "status", "response_status", "response_body_preview", "error_message",
    "next_retry_at", "created_at", "delivered_at",
)


class _SilentHandler(http.server.BaseHTTPRequestHandler):
    received: list[bytes] = []

    def do_GET(self) -> None:
        type(self).received.append(b"GET " + self.path.encode())
        self.send_response(204)
        self.end_headers()

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        type(self).received.append(self.rfile.read(length))
        self.send_response(204)
        self.end_headers()

    def log_message(self, _format: str, *_args: object) -> None:
        return


def _snapshot(webhook_id: int) -> list[tuple]:
    rows = (
        WebhookDelivery.query.filter_by(webhook_id=webhook_id)
        .order_by(WebhookDelivery.id)
        .all()
    )
    return [tuple(getattr(row, name) for name in _COLUMNS) for row in rows]


def _delivery(webhook_id: int, event_id: str, event_type: str, payload: str, **fields: object) -> WebhookDelivery:
    return WebhookDelivery(
        webhook_id=webhook_id,
        event_id=event_id,
        event_type=event_type,
        payload=payload,
        **fields,
    )


def test_history_survives_cleanup_and_nothing_is_posted(monkeypatch) -> None:
    monkeypatch.setenv("WEBHOOK_GLOBAL_ENABLED", "true")
    monkeypatch.setenv("WEBHOOK_DELIVERY_RETENTION_DAYS", "1")
    monkeypatch.setenv("RECORDING_SESSION_CLEANUP_INTERVAL_SECONDS", "1")

    assert importlib.util.find_spec("src.services.webhook_dispatch") is None
    assert not any(thread.name == "WebhookDispatcher" for thread in threading.enumerate())

    _SilentHandler.received = []
    server = http.server.HTTPServer(("127.0.0.1", 0), _SilentHandler)
    port = server.server_address[1]
    listener = threading.Thread(target=server.serve_forever, daemon=True, name="WebhookHistoryProbe")
    listener.start()

    hook_id = None
    user_id = None
    class SweepFinished(BaseException):
        pass

    sweeps = 0

    def sleep(seconds: float) -> None:
        nonlocal sweeps
        assert seconds == 1
        if sweeps:
            raise SweepFinished
        sweeps += 1

    try:
        with app.app_context():
            suffix = uuid.uuid4().hex[:8]
            user = User(username=f"whhist_{suffix}", email=f"whhist_{suffix}@local.test", password="x")
            db.session.add(user)
            db.session.commit()
            user_id = user.id
            hook = Webhook(
                user_id=user_id,
                name="history",
                url=f"http://127.0.0.1:{port}/hook",
                secret="s" * 40,
                events=json.dumps(["recording.created", "recording.updated"]),
                allow_http=True,
            )
            db.session.add(hook)
            db.session.commit()
            hook_id = hook.id
            old = datetime.utcnow() - timedelta(days=10)
            due = datetime.utcnow() - timedelta(minutes=5)
            db.session.add_all([
                _delivery(hook_id, uuid.uuid4().hex, "recording.created", '{"id":"a"}',
                          attempt_count=1, status="success", response_status=200,
                          response_body_preview="ok", created_at=old, delivered_at=old),
                _delivery(hook_id, uuid.uuid4().hex, "recording.created", '{"id":"b"}',
                          attempt_count=0, status="pending", next_retry_at=due, created_at=old),
                _delivery(hook_id, uuid.uuid4().hex, "recording.updated", '{"id":"c"}',
                          attempt_count=2, status="failed", error_message="timeout",
                          next_retry_at=due, created_at=old),
            ])
            db.session.commit()
            before = _snapshot(hook_id)

            from unittest.mock import patch

            monkeypatch.setattr(startup, "_cleanup_thread_started", False)
            with patch.object(threading, "Thread") as thread:
                startup.initialize_recording_session_cleanup(app)
            thread.return_value.start.assert_called_once_with()
            with monkeypatch.context() as sweep:
                sweep.setattr(time, "sleep", sleep)
                with pytest.raises(SweepFinished):
                    thread.call_args.kwargs["target"]()
            db.session.expire_all()
            assert _snapshot(hook_id) == before
            assert _SilentHandler.received == []
            assert not any(thread.name == "WebhookDispatcher" for thread in threading.enumerate())
    finally:
        server.shutdown()
        server.server_close()
        if hook_id is not None:
            with app.app_context():
                WebhookDelivery.query.filter_by(webhook_id=hook_id).delete()
                Webhook.query.filter_by(id=hook_id).delete()
                user = db.session.get(User, user_id) if user_id is not None else None
                if user is not None:
                    db.session.delete(user)
                db.session.commit()
