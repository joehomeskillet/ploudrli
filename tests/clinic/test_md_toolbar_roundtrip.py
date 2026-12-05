"""Markdown toolbar (owner order 2026-12-04): the new marks survive save, reopen, Word and OpenCloud.

Real app, ACLs, database and renderers; only the OpenCloud server is replaced. Synthetic users and text.
The document holds every construct the toolbar writes: headings, bold, italic, strikethrough, bullets,
numbered items, check items, a quote and a rule.
"""
import io
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch
import zipfile
from uuid import uuid4

from test_tpl_routes_documents import ROOT, _client, _seed

TOOLBAR_TEXT = (
    "# Bericht\n## Plan\n### Details\n\n"
    "Puls **ruhig**, Schlaf *besser*, Dosis ~~5 mg~~ 4 mg.\n\n"
    "- Gruppe\n- Tagebuch\n\n"
    "1. Termin\n2. Kontrolle\n\n"
    "- [ ] Bericht senden\n- [x] Rezept\n\n"
    "> Synthetischer Hinweis\n\n"
    "---\n\n"
    "Ende.\n"
)


def test_toolbar_markdown_saves_reopens_and_exports(tmp_path):
    env = {**os.environ, "SPEAKR_SKIP_BACKGROUND_TASKS": "true", "PYTHONPATH": str(ROOT),
           "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'toolbar.db'}",
           "TRANSCRIPTION_BASE_URL": "http://127.0.0.1:9/v1", "UPLOAD_FOLDER": str(tmp_path / "uploads")}
    result = subprocess.run([sys.executable, str(Path(__file__).resolve())], cwd=ROOT, env=env,
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr


def _document_xml(payload: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        return archive.read("word/document.xml").decode("utf-8")


def _exercise():
    from datetime import datetime, timedelta, timezone

    from src.app import app
    from src.clinic import routes_opencloud_export as export
    from src.init_db import initialize_database
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=True)
    with app.app_context():
        initialize_database(app)
        (_, author, _, _, _), (did, _, private, _, _) = _seed()
    client, headers = _client(app, author)

    for target in (did, private):
        base = f"/api/clinic/v1/dictations/{target}/document"
        saved = client.post(base, headers=headers, json={"parent_document_id": None, "markdown": TOOLBAR_TEXT})
        assert saved.status_code == 201, saved.get_data(as_text=True)
        reopened = client.get(base).json["document"]
        assert reopened["markdown"] == TOOLBAR_TEXT
        version = reopened["id"]

        word = client.get(f"{base}/{version}/docx")
        assert word.status_code == 200, word.status_code
        xml = _document_xml(word.data)
        assert "<w:strike/>" in xml
        assert "☐ " in xml and "☑ " in xml and "[ ]" not in xml and "[x]" not in xml
        assert '<w:bottom w:val="single"' in xml
        assert "~~" not in xml and "---" not in xml

    # A rule right under a paragraph line stays refused (it would be a heading underline).
    refused = client.post(base, headers=headers, json={"parent_document_id": version, "markdown": "Text\n---\n"})
    assert refused.status_code == 422, refused.status_code

    url = f"{base}/{version}/opencloud"
    stored = []

    def write(folder, name, data, mime, *, on_reserved):
        on_reserved("f", datetime.now(timezone.utc) + timedelta(seconds=30))
        stored.append((name, data))
        return {"file_id": "f", "open_url": "https://synthetic.invalid/f/f"}

    with (patch.object(export.opencloud_settings, "enabled", return_value=True),
          patch.object(export.opencloud_settings, "base_url", return_value="https://synthetic.invalid"),
          patch.object(export.opencloud_targets, "folder_key", return_value="folder-id"),
          patch.object(export.opencloud_upload, "save", side_effect=write)):
        for name, fmt in (("Sitzung.md", "md"), ("Sitzung.docx", "docx")):
            body = {"folder_id": "folder", "filename": name, "format": fmt, "operation_id": str(uuid4())}
            response = client.post(url, headers=headers, json=body)
            assert response.status_code == 201, response.get_data(as_text=True)
    assert stored[0] == ("Sitzung.md", TOOLBAR_TEXT.encode("utf-8"))
    assert stored[1] == ("Sitzung.docx", client.get(f"{base}/{version}/docx").data)


if __name__ == "__main__":
    _exercise()
