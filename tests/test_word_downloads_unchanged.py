"""The summary, notes and chat Word downloads, pinned to the files they return.

Ploudrli locks these stock downloads (stock_unversioned_export): each case now
pins the guard's refusal (see _REFUSED below). The history that follows
describes the files the routes returned before the lock.

The values were first captured before the shared helpers in
src/services/document.py (#554, #555). They were re-recorded on purpose when
the downloads moved to one font (Arial on the styles, so runs carry no font of
their own) and to style spacing in place of empty paragraphs, and again when
markdown links became Word hyperlinks.

Each case records the status, Content-Type and Content-Disposition, then every
paragraph (style, text) and every run (text, font name, east-Asia font, bold,
italic) of the document, including table cells, and each paragraph's
hyperlinks (text, target, run styles) when it has any. An ASCII and a Japanese title
cover both Content-Disposition forms. The chat case
includes an assistant turn with thinking, so the [Model Reasoning] paragraph
is part of the pinned file.
"""
import io
import os
import sys
import uuid
from datetime import datetime

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from docx import Document
from docx.oxml.ns import qn

from src.app import app, db
from src.models import User, Recording
from src.models.organization import Tag, RecordingTag

app.config["WTF_CSRF_ENABLED"] = False

_PREFIX = "wordpin"

_BODY = (
    "## Overview\n"
    "\n"
    "Plain line with **bold**, *italic*, ***both***, ~~gone~~ and `code`.\n"
    "日本語の行に **太字** と `コード` と [リンク](https://example.com/会議) があります。\n"
    "\n"
    "- first item\n"
    "- 二番目の項目\n"
    "\n"
    "1. one\n"
    "2. 二\n"
    "\n"
    "| Name | 担当 |\n"
    "| --- | --- |\n"
    "| Ada | 予算 |\n"
    "\n"
    "---\n"
    "\n"
    "```\n"
    "print('x')\n"
    "```\n"
)




_TITLES = {"ascii": "Weekly Sync", "japanese": "週次会議"}


def _run_info(run):
    rpr = run._element.rPr
    fonts = rpr.rFonts if rpr is not None else None
    east_asia = fonts.get(qn("w:eastAsia")) if fonts is not None else None
    return [run.text, run.font.name, east_asia, run.bold, run.italic]


def _paragraph_info(paragraph):
    info = [paragraph.style.name, paragraph.text, [_run_info(r) for r in paragraph.runs]]
    if paragraph.hyperlinks:
        info.append([[h.text, h.url, [r.style.name for r in h.runs]] for h in paragraph.hyperlinks])
    return info


def _capture(resp):
    out = {
        "status": resp.status_code,
        "content_type": resp.headers.get("Content-Type"),
        "disposition": resp.headers.get("Content-Disposition"),
    }
    if resp.status_code != 200:
        out["code"] = resp.get_json().get("code")
        return out
    doc = Document(io.BytesIO(resp.data))
    out["paragraphs"] = [_paragraph_info(p) for p in doc.paragraphs]
    out["tables"] = [
        [[[_paragraph_info(p) for p in cell.paragraphs] for cell in row.cells] for row in table.rows]
        for table in doc.tables
    ]
    return out


@pytest.fixture(scope="module")
def recordings():
    with app.app_context():
        suffix = uuid.uuid4().hex[:8]
        user = User(username=f"{_PREFIX}_{suffix}", email=f"{_PREFIX}_{suffix}@test.local",
                    password="x", timezone="UTC")
        db.session.add(user)
        db.session.commit()
        ids = {}
        for key, title in _TITLES.items():
            rec = Recording(
                user_id=user.id, title=title, status="COMPLETED",
                audio_path="local://wordpin/a.mp3", original_filename="a.mp3",
                transcription="hello", summary=_BODY, notes=_BODY,
                participants="Ada, Lin" if key == "ascii" else "佐藤, 鈴木",
                created_at=datetime(2026, 3, 4, 9, 30),
                meeting_date=datetime(2026, 3, 3, 14, 0),
            )
            db.session.add(rec)
            db.session.commit()
            tag = Tag(name=f"Planning-{suffix}" if key == "ascii" else f"会議-{suffix}", user_id=user.id)
            db.session.add(tag)
            db.session.commit()
            db.session.add(RecordingTag(recording_id=rec.id, tag_id=tag.id, order=1))
            db.session.commit()
            ids[key] = rec.id
        user_id = user.id
    yield user_id, ids, suffix
    with app.app_context():
        for rid in ids.values():
            RecordingTag.query.filter_by(recording_id=rid).delete()
            Recording.query.filter_by(id=rid).delete()
        Tag.query.filter_by(user_id=user_id).delete()
        User.query.filter_by(id=user_id).delete()
        db.session.commit()


def _client(user_id):
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["_user_id"] = str(user_id)
        sess["_fresh"] = True
    return client


def _download(user_id, rid, kind):
    client = _client(user_id)
    return client.get(f"/recording/{rid}/download/{kind}")


def _normalise(value, suffix):
    """Replace the per-run tag suffix so the pinned values do not depend on it."""
    if isinstance(value, str):
        return value.replace(suffix, "SUFFIX")
    if isinstance(value, list):
        return [_normalise(v, suffix) for v in value]
    if isinstance(value, dict):
        return {k: _normalise(v, suffix) for k, v in value.items()}
    return value


@pytest.mark.parametrize("kind", ["summary", "notes"])
@pytest.mark.parametrize("title_key", ["ascii", "japanese"])
def test_word_download_unchanged(recordings, kind, title_key):
    user_id, ids, suffix = recordings
    got = _normalise(_capture(_download(user_id, ids[title_key], kind)), suffix)
    assert got == EXPECTED[f"{kind}-{title_key}"]


# Ploudrli: the unversioned stock Word downloads are locked
# (stock_unversioned_export). The owner gets the guard's refusal and no file;
# the clinic output is the only export. The shared Word helpers stay pinned in
# tests/test_word_download_helpers.py.
_REFUSED = {
    "status": 403,
    "content_type": "application/json",
    "disposition": None,
    "code": "clinic_feature_disabled",
}
EXPECTED = {f"{kind}-{key}": _REFUSED for kind in ("summary", "notes") for key in _TITLES}
