"""Restricted Markdown for recording templates, documents and model output.

One shared rule (PLAN-templates section 6). Allowed: headings ``#`` to ``###``,
paragraphs, bullets ``- ``/``* ``, numbered items ``1. ``, check items
``- [ ] ``/``- [x] ``, ``**bold**``, ``*italic*``, ``~~strikethrough~~``, block
quotes ``> ``, a rule ``---`` on its own line that does not follow a paragraph,
item or quote line, and blank lines. Everything else is refused
with ``invalid_markdown`` and the 1-based line number. Pure functions, no
database and no third-party parser: the block model feeds the DOCX renderer.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import NamedTuple


class MarkdownError(ValueError):
    """Refused text. ``code`` is ``invalid_markdown`` or ``markdown_too_large``."""

    def __init__(self, code: str, reason: str, line: int | None = None) -> None:
        super().__init__(f"{code}: {reason}" + (f" (line {line})" if line else ""))
        self.code = code
        self.reason = reason
        self.line = line


@dataclass(frozen=True)
class Limits:
    max_chars: int
    max_headings: int | None = None


TEMPLATE = Limits(max_chars=8_000, max_headings=40)
DOCUMENT = Limits(max_chars=100_000)


class Run(NamedTuple):
    text: str
    bold: bool
    italic: bool
    strike: bool = False


@dataclass(frozen=True)
class Block:
    """``kind`` is heading, paragraph, bullet, number, quote or rule.

    ``level`` is 1-3 for headings and 0 otherwise; ``number`` is the source
    number of a numbered item; ``checked`` is False (``[ ]``) or True
    (``[x]``) for a check item and None otherwise. A rule has no runs.
    """

    kind: str
    level: int
    runs: tuple[Run, ...]
    line: int
    number: int | None = None
    checked: bool | None = None

    @property
    def text(self) -> str:
        return "".join(run.text for run in self.runs)


_MARKUP = re.compile(r"<(?:/?[a-zA-Z][^<>]*>|[!?])")  # same rule as richtext._MARKUP
_JAVASCRIPT = re.compile(r"javascript\s*:", re.IGNORECASE)
_LINK = re.compile(r"!?\[[^\]\n]*\][(\[]")
_LINK_DEFINITION = re.compile(r"^ {0,3}\[[^\]\n]+\]:")
_FENCE = re.compile(r"^ {0,3}(```|~~~)")
_INDENTED = re.compile(r"^(?:\t| {4})")
_THEMATIC_BREAK = re.compile(r"^([-*_])(?:[ \t]*\1){2,}[ \t]*$")
_SETEXT = re.compile(r"^=+[ \t]*$")
_HEADING = re.compile(r"^(#{1,6})(?:[ \t]+(.*?))?[ \t]*#*[ \t]*$")
_BULLET = re.compile(r"^[-*][ \t]+(\S.*)$")
_NUMBER = re.compile(r"^(\d{1,9})\.[ \t]+(\S.*)$")
_OTHER_LIST = re.compile(r"^(?:\+[ \t]|\d{1,9}\)[ \t]|[-*+]$|\d{1,9}[.)]$)")
_TASK = re.compile(r"^\[([ xX])\][ \t]+(\S.*)$")
_RULE = "---"
_BIDI = "‪‫‬‭‮⁦⁧⁨⁩"
_PUNCTUATION = "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~"


def normalise(text: str) -> str:
    """CRLF and CR become LF; spaces and tabs at line ends are removed."""
    if not isinstance(text, str):
        raise MarkdownError("invalid_markdown", "not_text")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip(" \t") for line in text.split("\n"))


def body_hash(text: str) -> str:
    """SHA-256 hex digest of the normalised text."""
    return hashlib.sha256(normalise(text).encode("utf-8")).hexdigest()


def validate(text: str, *, limit: Limits) -> None:
    """Raise ``MarkdownError`` unless ``text`` is allowed within ``limit``."""
    text = normalise(text)
    if len(text) > limit.max_chars:
        raise MarkdownError("markdown_too_large", "too_many_characters")
    blocks = _scan(text)
    if limit.max_headings is not None:
        heads = [block for block in blocks if block.kind == "heading"]
        if len(heads) > limit.max_headings:
            raise MarkdownError("invalid_markdown", "too_many_headings", heads[limit.max_headings].line)


def parse(text: str) -> list[Block]:
    """Blocks of the normalised text in order; raises ``MarkdownError``."""
    return _scan(normalise(text))


def headings(text: str) -> list[tuple[int, str]]:
    """(level, plain text) of every heading in order."""
    return [(block.level, block.text) for block in parse(text) if block.kind == "heading"]


def _refuse(reason: str, line: int) -> MarkdownError:
    return MarkdownError("invalid_markdown", reason, line)


def _check_line(raw: str, number: int) -> None:
    for char in raw:
        code = ord(char)
        if char != "\t" and (code < 0x20 or 0x7F <= code <= 0x9F):
            raise _refuse("control_character", number)
        if char in _BIDI or 0xD800 <= code <= 0xDFFF:
            raise _refuse("control_character", number)
    if _MARKUP.search(raw):
        raise _refuse("html", number)
    if _JAVASCRIPT.search(raw):
        raise _refuse("javascript", number)
    if _LINK.search(raw) or _LINK_DEFINITION.match(raw):
        raise _refuse("link", number)
    if "|" in raw:
        raise _refuse("table", number)
    if "`" in raw or _FENCE.match(raw):
        raise _refuse("code", number)
    if raw.strip() and _INDENTED.match(raw):
        raise _refuse("code", number)


def _scan(text: str) -> list[Block]:
    blocks: list[Block] = []
    # Open block that may take continuation lines: [kind, level, first line, number, lines, checked].
    current: list | None = None

    def close() -> None:
        nonlocal current
        if current is not None:
            kind, level, first, item_number, lines, checked = current
            runs = _inline(" ".join(lines), first)
            blocks.append(Block(kind, level, runs, first, item_number, checked))
            current = None

    for number, raw in enumerate(text.split("\n"), start=1):
        _check_line(raw, number)
        line = raw.lstrip(" ")
        if not line:
            close()
            continue
        if line == _RULE and current is None:
            # Not under a paragraph line: there "---" would turn that line into a heading.
            blocks.append(Block("rule", 0, (), number))
            continue
        if _THEMATIC_BREAK.match(line) or _SETEXT.match(line):
            raise _refuse("unsupported_block", number)
        heading = _HEADING.match(line) if line.startswith("#") else None
        if heading:
            if len(heading.group(1)) > 3:
                raise _refuse("heading_level", number)
            if not heading.group(2):
                raise _refuse("empty_heading", number)
            close()
            blocks.append(Block("heading", len(heading.group(1)), _inline(heading.group(2), number), number))
            continue
        if line.startswith(">"):
            content = line[1:].lstrip(" ")
            if content.startswith((">", "#")) or _BULLET.match(content) or _NUMBER.match(content):
                raise _refuse("unsupported_block", number)
            if not content:
                close()
            elif current is not None and current[0] == "quote":
                current[4].append(content)
            else:
                close()
                current = ["quote", 0, number, None, [content], None]
            continue
        if _OTHER_LIST.match(line):
            raise _refuse("unsupported_list", number)
        bullet = _BULLET.match(line)
        item = _NUMBER.match(line)
        if bullet or item:
            close()
            content = bullet.group(1) if bullet else item.group(2)
            task = _TASK.match(content)
            checked = None
            if task:
                content, checked = task.group(2), task.group(1) != " "
            if bullet:
                current = ["bullet", 0, number, None, [content], checked]
            else:
                current = ["number", 0, number, int(item.group(1)), [content], checked]
            continue
        if current is not None:
            current[4].append(line)  # lazy continuation of a paragraph, item or quote
        else:
            current = ["paragraph", 0, number, None, [line], None]
    close()
    return blocks


def _strike_mark(source: str, index: int, is_open: bool) -> bool:
    """True when the ``~~`` at ``index`` closes or opens a strikethrough.

    The rule of the Marked preview: no space inside the marks, no third tilde
    next to them. A ``~~`` opens only when its closing ``~~`` follows; every
    other tilde stays text, so text written before this rule still parses.
    """
    before = source[index - 1] if index else " "
    after = source[index + 2] if index + 2 < len(source) else " "
    if is_open:
        return not before.isspace() and before != "~" and after != "~"
    if after.isspace() or after == "~" or before == "~":
        return False
    scan = index + 2
    while scan < len(source):
        if source[scan] == "\\" and scan + 1 < len(source) and source[scan + 1] in _PUNCTUATION:
            scan += 2
            continue
        if source.startswith("~~", scan) and _strike_mark(source, scan, True):
            return True
        scan += 1
    return False


def _inline(source: str, line: int) -> tuple[Run, ...]:
    """Split ``**bold**``, ``*italic*`` and ``~~strike~~``; a star next to a space is a literal star."""
    runs: list[Run] = []
    buffer: list[str] = []
    bold = italic = strike = False

    def flush() -> None:
        if buffer:
            text = "".join(buffer)
            if runs and (runs[-1].bold, runs[-1].italic, runs[-1].strike) == (bold, italic, strike):
                runs[-1] = runs[-1]._replace(text=runs[-1].text + text)
            else:
                runs.append(Run(text, bold, italic, strike))
            buffer.clear()

    index = 0
    while index < len(source):
        char = source[index]
        if char == "\\" and index + 1 < len(source) and source[index + 1] in _PUNCTUATION:
            buffer.append(source[index + 1])
            index += 2
            continue
        if source.startswith("~~", index) and _strike_mark(source, index, strike):
            flush()
            strike = not strike
            index += 2
            continue
        if char == "*":
            width = 2 if source.startswith("**", index) else 1
            before = source[index - 1] if index else " "
            after = source[index + width] if index + width < len(source) else " "
            is_open = bold if width == 2 else italic
            if (is_open and not before.isspace()) or (not is_open and not after.isspace()):
                flush()
                if width == 2:
                    bold = not bold
                else:
                    italic = not italic
                index += width
                continue
        buffer.append(char)
        index += 1
    if bold or italic or strike:
        raise _refuse("unclosed_emphasis", line)
    flush()
    return tuple(runs)
