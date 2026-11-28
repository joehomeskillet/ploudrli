"""Bounded, read-only text parsing of TXT, RTF, DOCX and ODT templates."""
from __future__ import annotations

import hashlib
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from io import BytesIO

from src.clinic import rtf_text
from src.clinic.revisions import normalise_text
from src.clinic.richtext_formats import _RTF_MACRO

MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_TEXT_CHARS = 2_000_000
MAX_ZIP_MEMBERS = 100
MAX_PART_BYTES = 20 * 1024 * 1024
MAX_ZIP_TOTAL_BYTES = 50 * 1024 * 1024
MAX_RATIO = 100
EXTENSIONS = {".txt": "txt", ".rtf": "rtf", ".docx": "docx", ".odt": "odt"}

_W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_TEXT_NS = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
_ODT_MIME = b"application/vnd.oasis.opendocument.text"
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_ACTIVE_NAME = re.compile(r"(?i)vba|macro|\.bin$|\.docm$|\.jar$|^(?:basic|scripts)/")

MESSAGES = {
    "forbidden": "Keine Berechtigung für dieses Diktat.",
    "not_found": "Das gewählte Diktat existiert nicht.",
    "invalid_input": "Die Eingabe ist ungültig.",
    "unsupported_format": "Dateityp nicht unterstützt. Erlaubt sind TXT, RTF, DOCX und ODT.",
    "format_mismatch": "Der Inhalt passt nicht zur Dateiendung.",
    "too_large": "Das Dokument überschreitet die zulässige Grösse.",
    "unsafe_archive": "Das Dokument enthält ein unzulässiges Archiv (Grösse, Makro oder Verschlüsselung).",
    "unsafe_xml": "Das Dokument enthält unzulässiges XML.",
    "malformed": "Das Dokument konnte nicht gelesen werden.",
    "empty": "Das Dokument enthält keinen Text.",
}


class DocumentIngestError(Exception):
    """Refusal with a stable ``code`` and the German ``message``."""

    def __init__(self, code: str):
        self.code = code
        self.message = MESSAGES[code]
        super().__init__(code)


@dataclass(frozen=True)
class ParsedDocument:
    fmt: str
    text: str
    sha256: str
    size: int


def parse_document(data: bytes, filename: str) -> ParsedDocument:
    """Validate and read one document. Raises ``DocumentIngestError``; writes nothing."""
    if not isinstance(data, (bytes, bytearray)) or not isinstance(filename, str):
        raise DocumentIngestError("invalid_input")
    data = bytes(data)
    if not data:
        raise DocumentIngestError("empty")
    if len(data) > MAX_FILE_BYTES:
        raise DocumentIngestError("too_large")
    dot = filename.rfind(".")
    fmt = EXTENSIONS.get(filename[dot:].lower() if dot >= 0 else "")
    if fmt is None:
        raise DocumentIngestError("unsupported_format")
    try:
        if fmt == "txt":
            text = rtf_text.load_text_file(data)
        elif fmt == "rtf":
            text = _rtf(data)
        elif fmt == "docx":
            text = _docx(data)
        else:
            text = _odt(data)
    except rtf_text.RtfError as exc:
        raise DocumentIngestError("too_large" if exc.code == "too_large" else "malformed") from exc
    text = normalise_text(text)
    if len(text) > MAX_TEXT_CHARS:
        raise DocumentIngestError("too_large")
    if _CONTROL.search(text):
        raise DocumentIngestError("malformed")
    if not text.strip():
        raise DocumentIngestError("empty")
    return ParsedDocument(fmt, text, hashlib.sha256(data).hexdigest(), len(data))


def _rtf(data: bytes) -> str:
    if not data.lstrip().startswith(b"{\\rtf"):
        raise DocumentIngestError("format_mismatch")
    source = data.decode("latin-1")
    if _RTF_MACRO.search(source):
        raise DocumentIngestError("unsafe_archive")
    return rtf_text.rtf_to_text(source, max_chars=MAX_FILE_BYTES)


def _open_zip(data: bytes) -> zipfile.ZipFile:
    if not data.startswith(b"PK\x03\x04"):
        raise DocumentIngestError("format_mismatch")
    try:
        archive = zipfile.ZipFile(BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise DocumentIngestError("malformed") from exc
    infos = archive.infolist()
    if len(infos) > MAX_ZIP_MEMBERS or sum(i.file_size for i in infos) > MAX_ZIP_TOTAL_BYTES:
        raise DocumentIngestError("unsafe_archive")
    for info in infos:
        name = info.filename
        if (info.flag_bits & 0x1 or name.startswith("/") or ".." in name.split("/")
                or _ACTIVE_NAME.search(name) or info.file_size > MAX_PART_BYTES
                or info.file_size > MAX_RATIO * max(info.compress_size, 1)):
            raise DocumentIngestError("unsafe_archive")
    return archive


def _read_part(archive: zipfile.ZipFile, name: str) -> bytes:
    try:
        with archive.open(name) as handle:
            payload = handle.read(MAX_PART_BYTES + 1)
    except (KeyError, zipfile.BadZipFile, RuntimeError) as exc:
        raise DocumentIngestError("malformed") from exc
    if len(payload) > MAX_PART_BYTES:
        raise DocumentIngestError("unsafe_archive")
    return payload


def _xml_root(payload: bytes) -> ET.Element:
    # Entities and external references are never needed for text. Refuse before parsing.
    if re.search(rb"<!\s*(?:DOCTYPE|ENTITY)", payload, re.IGNORECASE):
        raise DocumentIngestError("unsafe_xml")
    try:
        return ET.fromstring(payload)
    except ET.ParseError as exc:
        raise DocumentIngestError("malformed") from exc


def _docx(data: bytes) -> str:
    with _open_zip(data) as archive:
        root = _xml_root(_read_part(archive, "word/document.xml"))
    lines = []
    for paragraph in root.iter(f"{_W_NS}p"):
        parts = []
        for node in paragraph.iter():
            if node.tag == f"{_W_NS}t":
                parts.append(node.text or "")
            elif node.tag == f"{_W_NS}tab":
                parts.append("\t")
            elif node.tag in (f"{_W_NS}br", f"{_W_NS}cr"):
                parts.append("\n")
        lines.append("".join(parts))
    return "\n".join(lines)


def _odt(data: bytes) -> str:
    with _open_zip(data) as archive:
        if _read_part(archive, "mimetype").strip() != _ODT_MIME:
            raise DocumentIngestError("format_mismatch")
        root = _xml_root(_read_part(archive, "content.xml"))
    return "\n".join(
        _odt_text(block) for block in root.iter()
        if block.tag in (f"{_TEXT_NS}p", f"{_TEXT_NS}h")
    )


def _odt_text(element: ET.Element) -> str:
    parts = [element.text or ""]
    for child in element:
        if child.tag == f"{_TEXT_NS}tab":
            parts.append("\t")
        elif child.tag == f"{_TEXT_NS}line-break":
            parts.append("\n")
        elif child.tag == f"{_TEXT_NS}s":
            count = child.get(f"{_TEXT_NS}c", "1")
            parts.append(" " * (min(int(count), 1000) if count.isdigit() else 1))
        else:
            parts.append(_odt_text(child))
        parts.append(child.tail or "")
    return "".join(parts)
