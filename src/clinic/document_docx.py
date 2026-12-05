"""Word rendering of a dictation document (PLAN-templates section 7, owner decision V4).

With a clinic letterhead (a DOCX ``ClinicTemplate``) the restricted-Markdown
blocks replace the one paragraph at the letterhead's insertion mark or
bookmark. Macro parts and a missing or ambiguous mark raise
``TemplateMarkError`` exactly as ``docx_template.insert_into_template`` does;
its helpers are imported, not copied. Every part without a change, headers,
footers and images included, is copied byte for byte.

Without a letterhead a plain DOCX is built with ``new_document`` and the Word
styles ``Heading 1..3``, ``List Bullet`` and ``List Number``.

Strikethrough becomes ``w:strike``, a check item a paragraph that starts with
``☐`` or ``☑`` (text, not a form field) and the rule ``---`` an empty paragraph
with a bottom border. Quotes stay italic paragraphs.

The output is deterministic: fixed ZIP timestamps and no clock-dependent
metadata. Nothing is read from the database; the caller passes the values.
"""

from __future__ import annotations

import zipfile
from datetime import datetime
from io import BytesIO
from zoneinfo import ZoneInfo

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from lxml import etree

from src.clinic.document_markdown import Block, Run, parse
from src.clinic.docx_template import TemplateMarkError, _has_macro, _mark_paragraphs, _xml_parts
from src.clinic.export import DRAFT_MARK
from src.clinic.recording_type import PRIVATE_TYPES
from src.services.document import add_document_header, new_document

RECORDING_TYPE_LABELS = {
    'bericht': 'Bericht',
    'sitzung': 'Sitzung',
    'patientengespraech': 'Patientengespräch',
    'notiz': 'Persönliche Notizen',
}
OPTIONAL_MARKS = ('DICTATION_TITLE', 'DATE', 'PROVIDER_NAME', 'PATIENT_NAME')
FIXED_ZIP_TIME = (1980, 1, 1, 0, 0, 0)
_ZONE = ZoneInfo('Europe/Zurich')
_FALLBACK_HEADING_SIZE = '24'  # half-points: 12 pt
_CHECK_BOX = {False: '☐ ', True: '☑ '}
# Letterheads are uploaded files: no entities, no DTD, no network, no huge trees.
_PARSER = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, dtd_validation=False, huge_tree=False)


def _parse_part(data: bytes) -> etree._Element:
    """Parse one OOXML part; a DOCTYPE or broken XML is ``TemplateMarkError('invalid')``."""
    if b'<!DOCTYPE' in data.upper():
        raise TemplateMarkError('invalid')
    try:
        root = etree.fromstring(data, _PARSER)
    except etree.XMLSyntaxError as exc:
        raise TemplateMarkError('invalid') from exc
    if root.getroottree().docinfo.internalDTD is not None:
        raise TemplateMarkError('invalid')
    return root


def render_document_docx(
    markdown: str,
    *,
    recording_type: str,
    recording_time: datetime | None,
    author_name: str | None,
    letterhead=None,
    draft: bool = False,
) -> bytes:
    """DOCX bytes of ``markdown``; raises ``MarkdownError`` or ``TemplateMarkError``.

    ``draft`` puts ``DRAFT_MARK`` on the first line. Private recording types
    never get it. ``PATIENT_NAME`` is always left empty.
    """
    blocks = parse(markdown)
    draft = bool(draft) and recording_type not in PRIVATE_TYPES
    values = {
        'DICTATION_TITLE': RECORDING_TYPE_LABELS.get(recording_type, recording_type),
        'DATE': _date_text(recording_time),
        'PROVIDER_NAME': (author_name or '').strip(),
        'PATIENT_NAME': '',
    }
    if letterhead is None:
        return _plain(blocks, values, draft=draft)
    return _with_letterhead(letterhead.content_bytes, letterhead.insertion_mark, blocks, values, draft=draft)


def _date_text(moment: datetime | None) -> str:
    if moment is None:
        return ''
    if moment.tzinfo is not None:
        moment = moment.astimezone(_ZONE)
    return moment.strftime('%d.%m.%Y')


# ---------------------------------------------------------------------------
# Without letterhead
# ---------------------------------------------------------------------------


def _plain(blocks: list[Block], values: dict, *, draft: bool) -> bytes:
    doc = new_document()
    if draft:
        doc.add_paragraph().add_run(DRAFT_MARK).bold = True
    add_document_header(doc, values['DICTATION_TITLE'], [line for line in (values['DATE'], values['PROVIDER_NAME']) if line])
    for block in blocks:
        if block.kind == 'heading':
            paragraph = doc.add_paragraph(style=f'Heading {block.level}')
        elif block.kind == 'bullet' and block.checked is None:
            paragraph = doc.add_paragraph(style='List Bullet')
        elif block.kind == 'number':
            paragraph = doc.add_paragraph(style='List Number')
        else:
            paragraph = doc.add_paragraph()
        if block.kind == 'rule':
            paragraph._p.get_or_add_pPr().append(_rule_border())
        if block.checked is not None:
            paragraph.add_run(_CHECK_BOX[block.checked])
        for run in block.runs:
            added = paragraph.add_run(run.text)
            added.bold = run.bold or None
            added.italic = (run.italic or block.kind == 'quote') or None
            added.font.strike = run.strike or None
    # Pin the core property dates so no clock time reaches the file.
    doc.core_properties.created = doc.core_properties.modified = datetime(2000, 1, 1)
    buffer = BytesIO()
    doc.save(buffer)
    return _fixed_zip(buffer.getvalue())


def _fixed_zip(payload: bytes) -> bytes:
    """Repack with fixed timestamps so equal input gives equal bytes."""
    out_buffer = BytesIO()
    with zipfile.ZipFile(BytesIO(payload)) as source, zipfile.ZipFile(out_buffer, 'w') as out:
        for info in source.infolist():
            clone = zipfile.ZipInfo(info.filename, date_time=FIXED_ZIP_TIME)
            clone.compress_type = zipfile.ZIP_DEFLATED
            clone.external_attr = info.external_attr
            out.writestr(clone, source.read(info))
    return out_buffer.getvalue()


# ---------------------------------------------------------------------------
# With letterhead
# ---------------------------------------------------------------------------


def _with_letterhead(template: bytes, mark: str | None, blocks: list[Block], values: dict, *, draft: bool) -> bytes:
    if not isinstance(mark, str) or not mark.strip():
        raise TemplateMarkError('missing')
    mark = mark.strip()
    try:
        source = zipfile.ZipFile(BytesIO(template))
    except zipfile.BadZipFile as exc:
        raise TemplateMarkError('invalid') from exc
    with source:
        names = source.namelist()
        if _has_macro(names):
            raise TemplateMarkError('macro')
        if 'word/document.xml' not in names:
            raise TemplateMarkError('invalid')
        trees: dict[str, etree._Element] = {}
        hits: list[tuple[str, etree._Element]] = []
        for name in _xml_parts(names):
            trees[name] = _parse_part(source.read(name))
            hits.extend((name, paragraph) for paragraph in _mark_paragraphs(trees[name], mark))
        if len(hits) != 1:
            raise TemplateMarkError('missing' if not hits else 'ambiguous')
        styles = _style_ids(source, names)
        changed = {hits[0][0]}
        _replace(hits[0][1], blocks, styles, draft=draft)

        for optional in OPTIONAL_MARKS:
            if optional == mark:
                continue
            found = [(name, p) for name, root in trees.items() for p in _mark_paragraphs(root, optional)]
            if len(found) == 1 or (optional == 'PATIENT_NAME' and found):
                for name, paragraph in found:
                    _fill(paragraph, values[optional])
                    changed.add(name)

        buffer = BytesIO()
        with zipfile.ZipFile(buffer, 'w') as out:
            for info in source.infolist():
                if info.filename in changed:
                    payload = etree.tostring(trees[info.filename], xml_declaration=True, encoding='UTF-8', standalone=True)
                else:
                    payload = source.read(info)
                clone = zipfile.ZipInfo(info.filename, date_time=info.date_time)
                clone.compress_type = info.compress_type
                clone.external_attr = info.external_attr
                out.writestr(clone, payload)
    return buffer.getvalue()


def _style_ids(source: zipfile.ZipFile, names: list[str]) -> set[str]:
    if 'word/styles.xml' not in names:
        return set()
    root = _parse_part(source.read('word/styles.xml'))
    return {node.get(qn('w:styleId')) for node in root.iter(qn('w:style')) if node.get(qn('w:styleId'))}


def _replace(anchor: etree._Element, blocks: list[Block], styles: set[str], *, draft: bool) -> None:
    """The mark paragraph goes away; the draft line and the blocks take its place."""
    paragraphs = []
    if draft:
        paragraphs.append(_paragraph([Run(DRAFT_MARK, True, False)]))
    for block in blocks:
        paragraphs.append(_block_paragraph(block, styles))
    parent = anchor.getparent()
    position = list(parent).index(anchor)
    parent.remove(anchor)
    for offset, paragraph in enumerate(paragraphs or [_paragraph([])]):
        parent.insert(position + offset, paragraph)


def _block_paragraph(block: Block, styles: set[str]) -> etree._Element:
    runs = list(block.runs)
    box = [] if block.checked is None else [Run(_CHECK_BOX[block.checked], False, False)]
    if block.kind == 'heading':
        style = f'Heading{block.level}'
        if style in styles:
            return _paragraph(runs, style=style)
        return _paragraph([run._replace(bold=True) for run in runs], size=_FALLBACK_HEADING_SIZE)
    if block.kind == 'bullet':
        if box:
            return _paragraph(box + runs)
        if 'ListBullet' in styles:
            return _paragraph(runs, style='ListBullet')
        return _paragraph([Run('• ', False, False)] + runs)
    if block.kind == 'number':
        return _paragraph([Run(f'{block.number}. ', False, False)] + box + runs)
    if block.kind == 'quote':
        return _paragraph([run._replace(italic=True) for run in runs])
    if block.kind == 'rule':
        return _paragraph([], border=True)
    return _paragraph(runs)


def _rule_border() -> etree._Element:
    """Bottom border of an empty paragraph: the Markdown rule ``---``."""
    borders = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    for name, value in (('w:val', 'single'), ('w:sz', '6'), ('w:space', '1'), ('w:color', 'auto')):
        bottom.set(qn(name), value)
    borders.append(bottom)
    return borders


def _paragraph(runs: list[Run], *, style: str | None = None, size: str | None = None,
               border: bool = False) -> etree._Element:
    paragraph = OxmlElement('w:p')
    if style or border:
        props = OxmlElement('w:pPr')
        if style:
            style_node = OxmlElement('w:pStyle')
            style_node.set(qn('w:val'), style)
            props.append(style_node)
        if border:
            props.append(_rule_border())
        paragraph.append(props)
    for run in runs:
        paragraph.append(_run(run.text, bold=run.bold, italic=run.italic, strike=run.strike, size=size))
    return paragraph


def _run(text: str, *, bold: bool = False, italic: bool = False, strike: bool = False, size: str | None = None,
         props=None) -> etree._Element:
    node = OxmlElement('w:r')
    if props is not None:
        node.append(props)
    elif bold or italic or strike or size:
        props = OxmlElement('w:rPr')
        if bold:
            props.append(OxmlElement('w:b'))
        if italic:
            props.append(OxmlElement('w:i'))
        if strike:
            props.append(OxmlElement('w:strike'))
        if size:
            for tag in ('w:sz', 'w:szCs'):
                size_node = OxmlElement(tag)
                size_node.set(qn('w:val'), size)
                props.append(size_node)
        node.append(props)
    text_node = OxmlElement('w:t')
    if text != text.strip() or '  ' in text:
        text_node.set(qn('xml:space'), 'preserve')
    text_node.text = text
    node.append(text_node)
    return node


def _fill(paragraph: etree._Element, value: str) -> None:
    """Replace the runs of an optional mark paragraph by ``value``; bookmarks and paragraph props stay."""
    runs = [node for node in paragraph if node.tag == qn('w:r')]
    props = None
    if runs:
        first_props = runs[0].find(qn('w:rPr'))
        if first_props is not None:
            props = etree.fromstring(etree.tostring(first_props))
    position = list(paragraph).index(runs[0]) if runs else None
    for node in runs:
        paragraph.remove(node)
    if not value:
        return
    run = _run(value, props=props)
    if position is None:
        start = paragraph.find(qn('w:bookmarkStart'))
        position = list(paragraph).index(start) + 1 if start is not None else len(paragraph)
    paragraph.insert(position, run)
