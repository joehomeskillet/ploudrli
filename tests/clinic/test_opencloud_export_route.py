"""Real app, ACLs, database and renderers. Only the remote server is replaced in these fault tests."""
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch
from uuid import uuid4

from test_tpl_routes_documents import ROOT, _client, _seed


def test_opencloud_export_through_registered_routes(tmp_path):
    env = {**os.environ, "SPEAKR_SKIP_BACKGROUND_TASKS": "true", "PYTHONPATH": str(ROOT),
           "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'oc.db'}",
           "TRANSCRIPTION_BASE_URL": "http://127.0.0.1:9/v1", "UPLOAD_FOLDER": str(tmp_path / "uploads")}
    result = subprocess.run([sys.executable, str(Path(__file__).resolve())], cwd=ROOT, env=env,
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr


def _exercise():
    from src.app import app
    from src.clinic import opencloud_operations as ops, routes_opencloud_export as export
    from src.clinic.opencloud_transport import CloudError
    from src.database import db
    from src.init_db import initialize_database
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=True)
    with app.app_context():
        initialize_database(app)
        (_, author, _, _, foreign), (did, _, _, _, _) = _seed()
    client, headers = _client(app, author)
    stranger, other_headers = _client(app, foreign)
    base = f"/api/clinic/v1/dictations/{did}/document"
    text = "## Testdaten\nFall 00004201. Nur synthetische Angaben.\n"
    doc = client.post(base, headers=headers, json={"parent_document_id": None, "markdown": text})
    assert doc.status_code == 201, doc.status_code
    assert client.get(base).json["may_export"] is True
    version = doc.json["document"]["id"]
    url = f"{base}/{version}/opencloud"
    status = "/api/clinic/v1/opencloud/operations/"
    payload = {"folder_id": "folder", "filename": "Notiz.md", "format": "md", "operation_id": str(uuid4())}
    saved = {"file_id": "f", "open_url": "https://synthetic.invalid/f/f"}
    recording = []

    def write(folder, name, data, mime, *, on_reserved):
        on_reserved("f", datetime.now(timezone.utc) + timedelta(seconds=30))
        recording.append((name, data))
        return saved

    def post(body):
        return client.post(url, headers=headers, json=body)

    with (patch.object(export.opencloud_settings, "enabled", return_value=True),
          patch.object(export.opencloud_settings, "base_url", return_value="https://synthetic.invalid"),
          patch.object(export.opencloud_targets, "folder_key", return_value="folder-id"),
          patch.object(export.opencloud_upload, "save", side_effect=write)):
        assert stranger.post(url, headers=other_headers, json=payload).status_code == 404
        assert client.post(url, json=payload).status_code in (400, 403)
        assert post({**payload, "arbitrary_url": "https://synthetic.invalid/f"}).status_code == 400
        assert post({**payload, "format": "pdf"}).status_code == 400
        assert recording == []
        assert post(payload).status_code == 201
        assert post(payload).json["open_url"] == saved["open_url"]
        assert recording == [("Notiz.md", text.encode())]
        assert post({**payload, "filename": "Anders.md"}).status_code == 409
        assert stranger.get(status + payload["operation_id"]).status_code == 404
        assert client.get(status + payload["operation_id"]).json["state"] == "saved"

        word = {**payload, "filename": "Bericht.docx", "format": "docx", "operation_id": str(uuid4())}
        assert post(word).status_code == 201
        assert recording[-1][1] == client.get(f"{base}/{version}/docx").data

        lost = {**payload, "filename": "Netz.md", "operation_id": str(uuid4())}
        def interrupted(*args, on_reserved):
            on_reserved("from-lock", datetime.now(timezone.utc))
            raise CloudError(202, "checking", "Status offen")
        with patch.object(export.opencloud_upload, "save", side_effect=interrupted) as writer:
            assert post(lost).status_code == 202
            assert post(lost).status_code == 202 and writer.call_count == 1
            with patch.object(export.opencloud_upload, "check_saved", return_value=None) as check:
                assert client.get(status + lost["operation_id"]).json["state"] == "checking"
                assert check.call_args.args[-1] == "from-lock"
            with patch.object(export.opencloud_upload, "check_saved", return_value=saved):
                assert client.get(status + lost["operation_id"]).json["state"] == "saved"

        def expire(opid):
            with app.app_context():
                row = ops.find(author, opid)
                row.lock_until = datetime.now(timezone.utc) - ops.GRACE - timedelta(seconds=2)
                db.session.commit()

        def unchanged_put(opid):
            with app.app_context():
                row = ops.find(author, opid)
                return row.state, row.remote_id, row.active_target

        orphan = {**payload, "filename": "Ohne-Id.md", "operation_id": str(uuid4())}

        def died(*args, on_reserved):
            raise CloudError(202, "checking", "Status offen")

        with patch.object(export.opencloud_upload, "save", side_effect=died) as writer:
            assert post(orphan).status_code == 202 and writer.call_count == 1
            with patch.object(export.opencloud_upload, "check_saved", side_effect=AssertionError("no id")):
                assert client.get(status + orphan["operation_id"]).json["state"] == "checking"
            assert unchanged_put(orphan["operation_id"])[1] is None
            expire(orphan["operation_id"])
            with patch.object(export.opencloud_upload, "check_saved", side_effect=AssertionError("no id")):
                done = client.get(status + orphan["operation_id"])
            assert done.status_code == 200 and done.json["state"] == "unconfirmed"
            assert done.json["error"] == "upload_unconfirmed" and "open_url" not in done.json
            assert "Zielordner" in done.json["message"] and "Platzhalter" in done.json["message"]
            assert post(orphan).json["state"] == "unconfirmed" and writer.call_count == 1
            chosen = {**orphan, "operation_id": str(uuid4())}
            with patch.object(export.opencloud_upload, "save", side_effect=write) as explicit:
                assert post(chosen).status_code == 201 and explicit.call_count == 1

        held = {**payload, "filename": "Lease.md", "operation_id": str(uuid4())}
        blank = {**payload, "filename": "Leer.md", "operation_id": str(uuid4())}
        offline = {**payload, "filename": "Offline.md", "operation_id": str(uuid4())}
        reauth = {**payload, "filename": "Reauth.md", "operation_id": str(uuid4())}

        def locked(remote):
            def accept(*args, on_reserved):
                on_reserved(remote, datetime.now(timezone.utc) + timedelta(hours=1))
                raise CloudError(202, "checking", "Status offen")
            return accept

        with patch.object(export.opencloud_upload, "save", side_effect=locked("held-id")):
            assert post(held).status_code == 202
            with patch.object(export.opencloud_upload, "check_saved", side_effect=CloudError(503, "CLOUD_OFFLINE", "weg")):
                assert client.get(status + held["operation_id"]).status_code == 503
            assert unchanged_put(held["operation_id"])[0] == "checking"
            with patch.object(export.opencloud_upload, "check_saved", return_value=None):
                assert client.get(status + held["operation_id"]).json["state"] == "checking"

        with patch.object(export.opencloud_upload, "save", side_effect=locked("blank-id")) as writer:
            assert post(blank).status_code == 202
            expire(blank["operation_id"])
            with patch.object(export.opencloud_upload, "check_saved", return_value=None) as check:
                body = client.get(status + blank["operation_id"]).json
            assert check.call_args.args[-1] == "blank-id"
            assert body["state"] == "unconfirmed" and "Zielordner" in body["message"] and "Platzhalter" in body["message"]
            assert post(blank).status_code == 200 and writer.call_count == 1

        with patch.object(export.opencloud_upload, "save", side_effect=locked("offline-id")) as writer:
            assert post(offline).status_code == 202
            expire(offline["operation_id"])
            with patch.object(export.opencloud_upload, "check_saved", side_effect=CloudError(503, "CLOUD_OFFLINE", "weg")):
                body = client.get(status + offline["operation_id"]).json
            assert body["state"] == "unconfirmed" and "Platzhalter" in body["message"]
            assert post(offline).status_code == 200 and writer.call_count == 1
            with patch.object(export.opencloud_upload, "check_saved", side_effect=AssertionError("closed")):
                assert client.get(status + offline["operation_id"]).json["state"] == "unconfirmed"

        with patch.object(export.opencloud_upload, "save", side_effect=locked("reauth-id")):
            assert post(reauth).status_code == 202
            expire(reauth["operation_id"])
            with patch.object(export.opencloud_upload, "check_saved", side_effect=CloudError(401, "CLOUD_REAUTH", "erneut")):
                assert client.get(status + reauth["operation_id"]).status_code == 401
            state, remote, target = unchanged_put(reauth["operation_id"])
            assert state == "checking" and remote == "reauth-id" and target

        fenced = {**payload, "filename": "Zu-spaet.md", "operation_id": str(uuid4())}
        puts = []

        def late(*args, on_reserved):
            ops.finish(ops.find(author, fenced["operation_id"]), "unconfirmed",
                       error_code="upload_unconfirmed", status=200)
            on_reserved("should-not-stick", datetime.now(timezone.utc) + timedelta(seconds=30))
            puts.append("put")

        with patch.object(export.opencloud_upload, "save", side_effect=late):
            blocked = post(fenced)
        assert puts == [] and blocked.json["state"] == "unconfirmed"
        assert unchanged_put(fenced["operation_id"])[1] is None

        for status_code in (401, 403, 409, 503):
            rejected = {**payload, "operation_id": str(uuid4()), "filename": "Abgewiesen.md"}
            with patch.object(export.opencloud_upload, "save", side_effect=CloudError(status_code, "refused", "Fehler")):
                assert post(rejected).status_code == status_code
                receipt = client.get(status + rejected["operation_id"]).json
                assert receipt["state"] in ("failed", "conflict") and "open_url" not in receipt
        changed = client.post(base, headers=headers, json={"parent_document_id": version, "markdown": "Geändert."})
        assert changed.status_code == 201
        assert post({**payload, "operation_id": str(uuid4())}).json["error"] == "stale_document"
        with app.app_context():
            assert ops.find(author, payload["operation_id"]).state == "saved"


if __name__ == "__main__":
    _exercise()
