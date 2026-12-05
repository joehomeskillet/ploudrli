"""OneNote (.mht) export: multipart/related, escaped HTML, audit-ready render."""

from __future__ import annotations

import email
import hashlib
from email import policy

import pytest

from src.clinic.export import DRAFT_MARK, RENDERED, ExportRefused, export_filename, render_mht
from src.clinic.export_mht import MHT_MIMETYPE, wrap_mht
from tests.clinic.test_export_service import LONG, clinic_db, _pair, _release, _released  # noqa: F401


def _parse_mht(payload: bytes):
    message = email.message_from_bytes(payload, policy=policy.default)
    assert message.get_content_type() == 'multipart/related'
    parts = list(message.iter_parts())
    assert len(parts) == 1
    html_part = parts[0]
    assert html_part.get_content_type() == 'text/html'
    assert html_part.get_content_charset() == 'utf-8'
    return html_part.get_content()


def _released_body(body: str):
    author, dict_a, dict_b, audio, transcript, context = _pair(body=body)
    release = _release(dict_a, audio, transcript, context, author)
    return release, transcript, dict_b


def test_mht_multipart_umlauts_and_script_escaping(clinic_db):
    release, transcript, _dict_b = _released_body(
        'Grösse & Prüfung <script>alert(1)</script>\n## Überschrift\n- Liste äöü',
    )
    rendered = render_mht(release)
    assert rendered.mimetype == MHT_MIMETYPE
    assert rendered.filename.endswith('.mht')
    assert rendered.sha256 == hashlib.sha256(rendered.content).hexdigest()
    assert rendered.outcome.action == RENDERED
    assert rendered.outcome.local_save_proven is False

    html = _parse_mht(rendered.content)
    assert 'Grösse' in html
    assert 'Überschrift' in html
    assert 'Liste äöü' in html
    assert '<script>' not in html
    assert '&lt;script&gt;' in html
    assert 'Status: freigegeben' in html
    assert DRAFT_MARK not in html
    assert transcript.id


def test_mht_draft_mark_and_filename(clinic_db):
    _release_row, transcript, _dict_b = _released()
    draft = render_mht(transcript, allow_draft=True)
    html = _parse_mht(draft.content)
    assert DRAFT_MARK in html
    assert draft.mode == 'draft'
    assert draft.filename.endswith('.mht')
    assert draft.filename.startswith('clinic-draft-')

    name = export_filename(transcript.dictation_id, transcript.id, '.mht', mode='released', label='Bericht')
    assert name.endswith('.mht')
    assert 'Bericht' in name


def test_mht_refuses_draft_without_flag(clinic_db):
    _release_row, transcript, _dict_b = _released()
    with pytest.raises(ExportRefused) as caught:
        render_mht(transcript)
    assert caught.value.reason == 'draft_not_explicit'


def test_wrap_mht_is_deterministic():
    first = wrap_mht('<html><body>Hallo</body></html>')
    second = wrap_mht('<html><body>Hallo</body></html>')
    assert first == second
    assert b'multipart/related' in first
    assert b'text/html' in first


def test_long_body_roundtrip(clinic_db):
    release, _transcript, _dict_b = _released_body(LONG)
    rendered = render_mht(release)
    html = _parse_mht(rendered.content)
    assert 'äöüÄÖÜß' in html or 'äöü' in html
    assert 'umschreiben' in html
