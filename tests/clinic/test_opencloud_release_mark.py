"""OpenCloud export before the release: allowed, only marked (owner decision 2026-12-04).

Real app, database, release service and renderers; only the remote OpenCloud server is replaced.
Synthetic users and texts only.
"""
from datetime import datetime, timezone
import io
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch
from uuid import uuid4
import zipfile

from test_tpl_routes_documents import ROOT, _client, _seed


def test_export_reports_release_state_of_the_exact_version(tmp_path):
    env = {**os.environ, "SPEAKR_SKIP_BACKGROUND_TASKS": "true", "PYTHONPATH": str(ROOT),
           "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'oc-release.db'}",
           "TRANSCRIPTION_BASE_URL": "http://127.0.0.1:9/v1", "UPLOAD_FOLDER": str(tmp_path / "uploads")}
    result = subprocess.run([sys.executable, str(Path(__file__).resolve())], cwd=ROOT, env=env,
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr


def _word_text(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return archive.read("word/document.xml").decode()


def _exercise():
    from src.app import app
    from src.clinic import release, revisions, routes_opencloud_export as export
    from src.clinic.export import DRAFT_MARK
    from src.clinic.models import ClinicAudioRevision, ClinicContextRevision, ClinicDictation
    from src.database import db
    from src.init_db import initialize_database
    from src.models import AuditEvent
    from src.services import audit

    app.config.update(TESTING=True, WTF_CSRF_ENABLED=True)
    with app.app_context():
        initialize_database(app)
        (_, author, _, _, _), (report, _, private, _, _) = _seed()
    client, headers = _client(app, author)
    written = []

    def write(folder, name, data, mime, *, on_reserved):
        on_reserved("f", datetime.now(timezone.utc))
        written.append((name, data))
        return {"file_id": "f", "open_url": "https://synthetic.invalid/f/f"}

    def save(did, version, filename, fmt):
        body = {"folder_id": "folder", "filename": filename, "format": fmt, "operation_id": str(uuid4())}
        return client.post(f"/api/clinic/v1/dictations/{did}/document/{version}/opencloud", headers=headers, json=body)

    def exported():
        with app.app_context():
            audit.flush()
            rows = AuditEvent.query.filter_by(event="recording.exported").order_by(AuditEvent.id).all()
            return [row.details for row in rows]

    def new_document(did, text):
        response = client.post(f"/api/clinic/v1/dictations/{did}/document", headers=headers,
                               json={"parent_document_id": None, "markdown": text})
        assert response.status_code == 201, response.get_data(as_text=True)
        return response.json["document"]

    text = "## Anlass\nSynthetischer Bericht 00142.\n"
    doc = new_document(report, text)
    base = f"/api/clinic/v1/dictations/{report}/document"
    with (patch.object(export.opencloud_settings, "enabled", return_value=True),
          patch.object(export.opencloud_settings, "base_url", return_value="https://synthetic.invalid"),
          patch.object(export.opencloud_targets, "folder_key", return_value="folder-id"),
          patch.object(export.opencloud_upload, "save", side_effect=write)):
        # Not released: the server says so, saving stays possible, the audit event records it.
        assert client.get(base).json["document"]["released"] is False
        assert save(report, doc["id"], "Bericht (nicht freigegeben).docx", "docx").status_code == 201
        assert exported()[-1] == {"count": 1, "released": False}
        assert DRAFT_MARK in _word_text(written[-1][1])
        assert save(report, doc["id"], "Bericht (nicht freigegeben).md", "md").status_code == 201
        assert written[-1] == ("Bericht (nicht freigegeben).md", text.encode())
        assert exported()[-1] == {"count": 1, "released": False}

        # Released: the exact saved version leaves without draft line; the audit event says released.
        with app.app_context():
            row = db.session.get(ClinicDictation, report)
            audio = ClinicAudioRevision(dictation_id=report, content_hash="a" * 64)
            context = ClinicContextRevision(dictation_id=report, source_system="kis", tenant_scope="site",
                                            case_ref="case-1", patient_ref="patient-1")
            db.session.add_all([audio, context])
            db.session.flush()
            head = revisions.current_revision(row)
            assert head.id == doc["transcript_revision_id"]
            release.create_release(row, audio, head, context, head.normalised_text_hash, author,
                                   {"allowed": True}, datetime.now(timezone.utc),
                                   document_type="report", release_type="clinical")
            db.session.commit()
            context_id = context.id
        assert client.get(base).json["document"]["released"] is True
        assert save(report, doc["id"], "Bericht.docx", "docx").status_code == 201
        assert exported()[-1] == {"count": 1, "released": True}
        assert DRAFT_MARK not in _word_text(written[-1][1])
        assert written[-1] == ("Bericht.docx", client.get(f"{base}/{doc['id']}/docx").data)

        # A later context revision ends the release: the same version is marked again.
        with app.app_context():
            db.session.add(ClinicContextRevision(dictation_id=report, source_system="kis", tenant_scope="site",
                                                 case_ref="case-2", patient_ref="patient-1",
                                                 parent_revision_id=context_id))
            db.session.commit()
        assert client.get(base).json["document"]["released"] is False
        assert save(report, doc["id"], "Bericht neu.docx", "docx").status_code == 201
        assert exported()[-1] == {"count": 1, "released": False}
        assert DRAFT_MARK in _word_text(written[-1][1])

        # A private recording type has no release: no state, no audit key, unchanged content.
        note = "## Sitzung\nSynthetische Sitzungsnotiz.\n"
        own = new_document(private, note)
        assert client.get(f"/api/clinic/v1/dictations/{private}/document").json["document"]["released"] is None
        assert save(private, own["id"], "Sitzung.md", "md").status_code == 201
        assert written[-1] == ("Sitzung.md", note.encode())
        assert exported()[-1] == {"count": 1}


if __name__ == "__main__":
    _exercise()
