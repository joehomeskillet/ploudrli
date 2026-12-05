"""TPL-03: Word rendering of a dictation document with and without clinic letterhead.

Synthetic letterheads only (python-docx built in the test); no patient data.
"""

from __future__ import annotations

import io
import zipfile
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from lxml import etree

from src.clinic import docx_template
from src.clinic.docx_template import TemplateMarkError
from src.clinic.document_docx import FIXED_ZIP_TIME, render_document_docx
from src.clinic.export import DRAFT_MARK

MARK = 'DOKUMENT_TEXT'
WHEN = datetime(2026, 11, 30, 9, 15, tzinfo=timezone.utc)
MARKDOWN = '## Anlass\nKontrolle nach **Entzug** am Morgen.\n\n- erster Punkt\n- zweiter *Punkt*\n\n1. Schritt eins\n\n> Hinweis'


def _bookmark(paragraph, name: str, bookmark_id: str) -> None:
    start = OxmlElement('w:bookmarkStart')
    start.set(qn('w:id'), bookmark_id)
    start.set(qn('w:name'), name)
    end = OxmlElement('w:bookmarkEnd')
    end.set(qn('w:id'), bookmark_id)
    paragraph.append(start)
    paragraph.append(end)


def _letterhead(*body: str, bookmarks: dict | None = None) -> bytes:
    """Header, footer and body paragraphs; ``bookmarks`` maps a body index to a bookmark name."""
    document = Document()
    document.sections[0].header.paragraphs[0].text = 'Klinik Kopfzeile (synthetisch)'
    document.sections[0].footer.paragraphs[0].text = 'Klinik Fusszeile (synthetisch)'
    for index, text in enumerate(body):
        paragraph = document.add_paragraph(text)
        if bookmarks and index in bookmarks:
            _bookmark(paragraph._p, bookmarks[index], str(10 + index))
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _template(content: bytes, mark: str | None = MARK):
    return SimpleNamespace(content_bytes=content, insertion_mark=mark)


def _parts(payload: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def _paragraphs(payload: bytes) -> list:
    root = etree.fromstring(_parts(payload)['word/document.xml'])
    return list(root.iter(qn('w:p')))


def _text(paragraph) -> str:
    return ''.join(node.text or '' for node in paragraph.iter(qn('w:t')))


def _style(paragraph) -> str | None:
    node = paragraph.find(qn('w:pPr') + '/' + qn('w:pStyle'))
    return None if node is None else node.get(qn('w:val'))


def _render(letterhead=None, *, draft=False, recording_type='bericht', markdown=MARKDOWN) -> bytes:
    return render_document_docx(
        markdown,
        recording_type=recording_type,
        recording_time=WHEN,
        author_name='Dr. Test Autorin',
        letterhead=letterhead,
        draft=draft,
    )


@pytest.mark.parametrize('use_bookmark', [False, True], ids=['text-mark', 'bookmark'])
def test_blocks_land_at_the_mark_and_header_footer_stay_byte_equal(use_bookmark):
    if use_bookmark:
        source = _letterhead('Briefanfang', '', 'Freundliche Grüsse', bookmarks={1: MARK})
    else:
        source = _letterhead('Briefanfang', MARK, 'Freundliche Grüsse')
    out = _render(_template(source))

    texts = [_text(p) for p in _paragraphs(out)]
    start = texts.index('Briefanfang')
    assert texts[start:start + 7] == [
        'Briefanfang', 'Anlass', 'Kontrolle nach Entzug am Morgen.', 'erster Punkt',
        'zweiter Punkt', '1. Schritt eins', 'Hinweis',
    ]
    assert texts[start + 7] == 'Freundliche Grüsse'
    assert MARK not in ''.join(texts)

    paragraphs = {_text(p): p for p in _paragraphs(out)}
    assert _style(paragraphs['Anlass']) == 'Heading2'
    assert _style(paragraphs['erster Punkt']) == 'ListBullet'
    bold = [r for r in paragraphs['Kontrolle nach Entzug am Morgen.'].iter(qn('w:r')) if r.find(qn('w:rPr') + '/' + qn('w:b')) is not None]
    assert [_text(r) for r in bold] == ['Entzug']
    italic = [r for r in paragraphs['zweiter Punkt'].iter(qn('w:r')) if r.find(qn('w:rPr') + '/' + qn('w:i')) is not None]
    assert [_text(r) for r in italic] == ['Punkt']
    assert paragraphs['Hinweis'].find('.//' + qn('w:i')) is not None

    before, after = _parts(source), _parts(out)
    assert set(before) == set(after)
    for name in before:
        if name.startswith(('word/header', 'word/footer', 'word/media', 'word/styles')):
            assert before[name] == after[name], name


def test_missing_styles_fall_back_to_bold_heading_and_bullet_text():
    source = _letterhead('Briefanfang', MARK)
    parts = _parts(source)
    styles = etree.fromstring(parts['word/styles.xml'])
    for style in list(styles.iter(qn('w:style'))):
        if style.get(qn('w:styleId')) in ('Heading2', 'ListBullet'):
            style.getparent().remove(style)
    parts['word/styles.xml'] = etree.tostring(styles, xml_declaration=True, encoding='UTF-8', standalone=True)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as out:
        for name, payload in parts.items():
            out.writestr(name, payload)

    paragraphs = {_text(p): p for p in _paragraphs(_render(_template(buffer.getvalue())))}
    heading = paragraphs['Anlass']
    assert _style(heading) is None
    assert heading.find('.//' + qn('w:b')) is not None
    assert heading.find('.//' + qn('w:sz')).get(qn('w:val')) == '24'
    assert '• erster Punkt' in paragraphs


def _with_macro(payload: bytes) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(payload)) as source, zipfile.ZipFile(buffer, 'w') as out:
        for info in source.infolist():
            out.writestr(info, source.read(info))
        out.writestr('word/vbaProject.bin', b'macro-bytes-not-executed')
    return buffer.getvalue()


@pytest.mark.parametrize('source, mark, code', [
    (_letterhead('Briefanfang', 'kein Platzhalter'), MARK, 'missing'),
    (_letterhead('Briefanfang', MARK), None, 'missing'),
    (_letterhead(MARK, 'Mitte', MARK), MARK, 'ambiguous'),
    (_with_macro(_letterhead('Briefanfang', MARK)), MARK, 'macro'),
    (b'not a zip archive', MARK, 'invalid'),
], ids=['missing', 'no-mark-set', 'ambiguous', 'macro', 'invalid'])
def test_bad_letterhead_raises_template_mark_error(source, mark, code):
    with pytest.raises(TemplateMarkError) as caught:
        _render(_template(source, mark))
    assert caught.value.code == code


@pytest.mark.parametrize('part', ['word/document.xml', 'word/styles.xml'])
def test_doctype_in_a_letterhead_part_is_refused(part):
    parts = _parts(_letterhead('Briefanfang', MARK))
    body = parts[part].split(b'?>', 1)
    parts[part] = body[0] + b'?><!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/hostname">]>' + body[1]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as out:
        for name, payload in parts.items():
            out.writestr(name, payload)
    with pytest.raises(TemplateMarkError) as caught:
        _render(_template(buffer.getvalue()))
    assert caught.value.code == 'invalid'


def test_without_letterhead_is_a_valid_docx_with_word_styles():
    out = _render(None)
    document = Document(io.BytesIO(out))
    styled = {(p.style.name, p.text) for p in document.paragraphs}
    assert ('Title', 'Bericht') in styled
    assert ('Heading 2', 'Anlass') in styled
    assert ('List Bullet', 'erster Punkt') in styled
    assert ('List Number', 'Schritt eins') in styled
    texts = [p.text for p in document.paragraphs]
    assert '30.11.2026' in texts and 'Dr. Test Autorin' in texts
    assert DRAFT_MARK not in texts
    bold = [r.text for p in document.paragraphs for r in p.runs if r.bold]
    assert 'Entzug' in bold


EXTENDED = (
    '## Plan\nDosis ~~5 mg~~ neu.\n\n- [ ] offen\n- [x] erledigt\n- normal\n\n'
    '1. [ ] Termin\n\n---\n\n> Hinweis'
)


def _strike_texts(paragraph) -> list[str]:
    return [_text(r) for r in paragraph.iter(qn('w:r')) if r.find(qn('w:rPr') + '/' + qn('w:strike')) is not None]


def _has_bottom_border(paragraph) -> bool:
    bottom = paragraph.find(qn('w:pPr') + '/' + qn('w:pBdr') + '/' + qn('w:bottom'))
    return bottom is not None and bottom.get(qn('w:val')) == 'single'


@pytest.mark.parametrize('with_letterhead', [False, True], ids=['plain', 'letterhead'])
def test_strike_check_items_and_rule_reach_word(with_letterhead):
    letterhead = _template(_letterhead('Briefanfang', MARK, 'Schluss')) if with_letterhead else None
    out = _render(letterhead, markdown=EXTENDED)
    paragraphs = _paragraphs(out)
    texts = [_text(p) for p in paragraphs]
    start = texts.index('Plan')
    numbered = '1. ☐ Termin' if with_letterhead else '☐ Termin'
    assert texts[start:start + 8] == [
        'Plan', 'Dosis 5 mg neu.', '☐ offen', '☑ erledigt', 'normal', numbered, '', 'Hinweis',
    ]
    by_text = {_text(p): p for p in paragraphs}
    assert _strike_texts(by_text['Dosis 5 mg neu.']) == ['5 mg']
    rule = paragraphs[start + 6]
    assert _has_bottom_border(rule)
    assert not any(_has_bottom_border(p) for i, p in enumerate(paragraphs) if i != start + 6)
    # Check items are text, not form fields; a plain bullet keeps its list style.
    assert b'w:fldChar' not in _parts(out)['word/document.xml'] and b'w14:checkbox' not in _parts(out)['word/document.xml']
    assert _style(by_text['☐ offen']) is None
    assert _style(by_text['normal']) == 'ListBullet'
    if not with_letterhead:
        document = Document(io.BytesIO(out))
        styled = {(p.style.name, p.text) for p in document.paragraphs}
        assert ('List Number', '☐ Termin') in styled
        assert ('List Bullet', 'normal') in styled
        assert [r.text for p in document.paragraphs for r in p.runs if r.font.strike] == ['5 mg']


def test_draft_mark_is_the_first_line_and_private_types_never_get_it():
    plain = Document(io.BytesIO(_render(None, draft=True)))
    assert plain.paragraphs[0].text == DRAFT_MARK

    with_head = _render(_template(_letterhead(MARK, 'Schluss')), draft=True)
    assert _text(_paragraphs(with_head)[0]) == DRAFT_MARK

    private = Document(io.BytesIO(_render(None, draft=True, recording_type='notiz')))
    assert DRAFT_MARK not in [p.text for p in private.paragraphs]
    assert private.paragraphs[0].text == 'Persönliche Notizen'


def test_optional_marks_are_filled_once_and_patient_name_stays_empty():
    source = _letterhead(
        'DICTATION_TITLE', 'DATE', '', 'PATIENT_NAME', MARK, 'PROVIDER_NAME', 'PROVIDER_NAME',
    )
    texts = [_text(p) for p in _paragraphs(_render(_template(source)))]
    assert texts[:3] == ['Bericht', '30.11.2026', '']
    assert texts[3] == ''  # PATIENT_NAME: no patient data in the document
    assert 'PATIENT_NAME' not in texts
    # PROVIDER_NAME appears twice: not exactly once, so it stays untouched.
    assert texts.count('PROVIDER_NAME') == 2
    assert 'Dr. Test Autorin' not in texts


def test_optional_bookmark_is_filled_and_keeps_the_bookmark():
    source = _letterhead('', MARK, bookmarks={0: 'PROVIDER_NAME'})
    first = _paragraphs(_render(_template(source)))[0]
    assert _text(first) == 'Dr. Test Autorin'
    assert first.find(qn('w:bookmarkStart')).get(qn('w:name')) == 'PROVIDER_NAME'


def test_output_is_deterministic():
    source = _letterhead('Briefanfang', MARK)
    assert _render(_template(source)) == _render(_template(source))
    assert _render(None) == _render(None)
    with zipfile.ZipFile(io.BytesIO(_render(None))) as archive:
        assert {info.date_time for info in archive.infolist()} == {FIXED_ZIP_TIME}
        core = archive.read('docProps/core.xml').decode()
    assert '2000-01-01' in core


def test_helpers_are_imported_from_docx_template_not_copied():
    from src.clinic import document_docx

    assert document_docx._has_macro is docx_template._has_macro
    assert document_docx._mark_paragraphs is docx_template._mark_paragraphs
    assert document_docx._xml_parts is docx_template._xml_parts
    assert document_docx.TemplateMarkError is docx_template.TemplateMarkError
