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
