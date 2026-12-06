"""PAR-EXP-003: supported PNG graphics embed as RTF \\pict\\pngblip groups."""

from __future__ import annotations

import hashlib
import struct
import zlib

from src.clinic.output_rtf import validate_rtf
from src.clinic.rich_text_doc import graphic_node
from src.clinic.richtext import CanonicalDocument, Node, Segment
from src.clinic.richtext_formats import FormatError, export_losses, render_rtf
from src.clinic.rtf_pict import png_pict_group


def _chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def _png() -> bytes:
    header = struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0)
    pixels = b"\x00\xff\x00\x00\xff"
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(pixels))
        + _chunk(b"IEND", b"")
    )


PNG = _png()
OBJECT_ID = hashlib.sha256(PNG).hexdigest()


def _doc() -> CanonicalDocument:
    return CanonicalDocument((
        Node("p1", "paragraph", (Segment(id="s1", text="Befund", bold=True),)),
        graphic_node("g1", OBJECT_ID, "Röntgen"),
        Node("p2", "paragraph", (Segment(id="s2", text="Größe"),)),
    ))


def test_png_pict_group_is_balanced_and_labelled():
    pict = png_pict_group(PNG, alt_text="Röntgen")
    assert pict.count("{") == pict.count("}")
    assert "\\pngblip" in pict and PNG.hex()[:16] in pict
    assert "[graphic: R\\u246?ntgen]" in pict


def test_render_rtf_embeds_supported_png_and_keeps_text():
    rtf = render_rtf(_doc(), {OBJECT_ID: PNG})
    parsed = validate_rtf(rtf)
    assert "Befund" in parsed.full_text and "Größe" in parsed.full_text
    assert b"\\pngblip" in rtf and OBJECT_ID.encode() not in rtf
    assert "graphic" not in {loss.code for loss in export_losses(_doc(), "rtf")}


def test_render_rtf_refuses_missing_or_tampered_graphics():
    try:
        render_rtf(_doc(), {})
        raise AssertionError("expected graphic_not_found")
    except FormatError as exc:
        assert str(exc) == "graphic_not_found"
    try:
        render_rtf(_doc(), {OBJECT_ID: PNG + b"x"})
        raise AssertionError("expected graphic_integrity_error")
    except FormatError as exc:
        assert str(exc) == "graphic_integrity_error"
