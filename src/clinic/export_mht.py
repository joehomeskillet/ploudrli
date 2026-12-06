"""MHTML (.mht) export for OneNote file print (O-EXPORT-ONENOTE).

Builds a deterministic ``multipart/related`` archive (RFC 2557) with one
UTF-8 ``text/html`` part. Content is HTML-escaped. No external resources
and no script. Response MIME is ``application/x-mimearchive``.
"""
from __future__ import annotations

import base64
import re
from collections.abc import Sequence
from html import escape

from src.clinic.document_markdown import Block, Run

MHT_MIMETYPE = 'application/x-mimearchive'
_BOUNDARY = '----=_ClinicExport_MHT_001'
_CONTENT_LOCATION = 'clinic-export.html'
_NUMBER_ITEM = re.compile(r'^(\d{1,9})\.\s+(.*)$')


def escape_html(value: str) -> str:
    """Escape text for HTML body content and attributes."""
    return escape(value or '', quote=True)


def wrap_mht(html: str) -> bytes:
    """Wrap an HTML document as multipart/related MHTML bytes."""
    if not isinstance(html, str):
        raise TypeError('html must be str')
    # Base64 keeps the archive deterministic and handles UTF-8 without soft breaks.
    encoded = base64.encodebytes(html.encode('utf-8'))
    header = (
        'MIME-Version: 1.0\r\n'
        f'Content-Type: multipart/related; type="text/html"; boundary="{_BOUNDARY}"\r\n'
        '\r\n'
        f'--{_BOUNDARY}\r\n'
        'Content-Type: text/html; charset="utf-8"\r\n'
        'Content-Transfer-Encoding: base64\r\n'
        f'Content-Location: {_CONTENT_LOCATION}\r\n'
        '\r\n'
    ).encode('ascii')
    footer = f'--{_BOUNDARY}--\r\n'.encode('ascii')
    return header + encoded + footer


def html_document(*, title: str, meta_lines: Sequence[str], body_html: str) -> str:
    """Minimal self-contained HTML document. No script, no external URLs."""
    meta = '\n'.join(f'<p class="meta">{escape_html(line)}</p>' for line in meta_lines)
    return (
        '<!DOCTYPE html>\n'
        '<html lang="de-CH">\n'
        '<head>\n'
        '<meta charset="utf-8">\n'
        f'<title>{escape_html(title)}</title>\n'
        '<style>'
        'body{font-family:system-ui,sans-serif;line-height:1.45;margin:1.5rem;color:#111}'
        'h1{font-size:1.35rem}h2{font-size:1.2rem}h3{font-size:1.05rem}'
        '.meta{color:#444;margin:0.15rem 0}hr{border:none;border-top:1px solid #ccc;margin:1rem 0}'
        'ul,ol{padding-inline-start:1.4rem}'
        '</style>\n'
        '</head>\n'
        '<body>\n'
        f'<h1>{escape_html(title)}</h1>\n'
        f'{meta}\n'
        '<hr>\n'
        f'{body_html}\n'
        '</body>\n'
        '</html>\n'
    )


def paragraphs_to_html(paragraphs: Sequence[str]) -> str:
    """Turn plain export paragraphs into escaped HTML blocks."""
    parts: list[str] = []
    for raw in paragraphs:
        line = raw if isinstance(raw, str) else ''
        if line.startswith('### '):
            parts.append(f'<h3>{escape_html(line[4:])}</h3>')
        elif line.startswith('## '):
            parts.append(f'<h2>{escape_html(line[3:])}</h2>')
        elif line.startswith('# '):
            parts.append(f'<h1>{escape_html(line[2:])}</h1>')
        elif line.startswith('- ') or line.startswith('* '):
            parts.append(f'<ul><li>{escape_html(line[2:])}</li></ul>')
        else:
            numbered = _NUMBER_ITEM.match(line)
            if numbered:
                parts.append(f'<ol><li>{escape_html(numbered.group(2))}</li></ol>')
            elif line == '':
                parts.append('<p></p>')
            else:
                parts.append(f'<p>{escape_html(line)}</p>')
    return '\n'.join(parts)


def _run_html(run: Run) -> str:
    text = escape_html(run.text)
    if run.bold:
        text = f'<strong>{text}</strong>'
    if run.italic:
        text = f'<em>{text}</em>'
    if run.strike:
        text = f'<s>{text}</s>'
    return text


def blocks_to_html(blocks: Sequence[Block]) -> str:
    """Render restricted-Markdown blocks as escaped HTML."""
    parts: list[str] = []
    for block in blocks:
        inner = ''.join(_run_html(run) for run in block.runs)
        if block.kind == 'heading':
            level = min(max(block.level, 1), 3)
            parts.append(f'<h{level}>{inner}</h{level}>')
        elif block.kind == 'bullet' and block.checked is None:
            parts.append(f'<ul><li>{inner}</li></ul>')
        elif block.kind == 'bullet' and block.checked is not None:
            mark = '☑ ' if block.checked else '☐ '
            parts.append(f'<ul><li>{escape_html(mark)}{inner}</li></ul>')
        elif block.kind == 'number':
            parts.append(f'<ol><li>{inner}</li></ol>')
        elif block.kind == 'quote':
            parts.append(f'<blockquote><p>{inner}</p></blockquote>')
        elif block.kind == 'rule':
            parts.append('<hr>')
        else:
            parts.append(f'<p>{inner}</p>' if inner else '<p></p>')
    return '\n'.join(parts)


def render_mht_bytes(*, title: str, meta_lines: Sequence[str], paragraphs: Sequence[str]) -> bytes:
    """MHT bytes from plain title, metadata lines and body paragraphs."""
    body = paragraphs_to_html(paragraphs)
    return wrap_mht(html_document(title=title, meta_lines=meta_lines, body_html=body))


def render_mht_from_blocks(*, title: str, meta_lines: Sequence[str], blocks: Sequence[Block]) -> bytes:
    """MHT bytes from title, metadata and restricted-Markdown blocks."""
    body = blocks_to_html(blocks)
    return wrap_mht(html_document(title=title, meta_lines=meta_lines, body_html=body))
