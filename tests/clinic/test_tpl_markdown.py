"""TPL-02: restricted Markdown for templates, documents and model output."""

from __future__ import annotations

import hashlib

import pytest

from src.clinic import document_markdown as dm
from src.clinic.document_markdown import Block, MarkdownError, Run

BERICHT = "## Anlass\n## Verlauf\n## Befund\n## Beurteilung\n## Weiteres Vorgehen\n"
NOTIZ = (
    "> Nur für Sie sichtbar. Bitte keine Patientendaten.\n\n"
    "## Gedanken\n## Ideen\n## Zu erledigen\n"
)


def _refused(text: str, *, limit: dm.Limits = dm.DOCUMENT) -> MarkdownError:
    with pytest.raises(MarkdownError) as caught:
        dm.validate(text, limit=limit)
    return caught.value


def test_every_allowed_construct_parses_into_blocks():
    text = (
        "# Titel\n"
        "## Abschnitt\n"
        "### Unterabschnitt\n"
        "\n"
        "Erste Zeile des Absatzes\n"
        "zweite Zeile mit **fett** und *kursiv*.\n"
        "\n"
        "- Punkt eins\n"
        "* Punkt zwei\n"
        "1. Schritt eins\n"
        "2. Schritt zwei\n"
        "\n"
        "> Hinweis für die Vorlage\n"
    )
    dm.validate(text, limit=dm.TEMPLATE)
    assert dm.parse(text) == [
        Block("heading", 1, (Run("Titel", False, False),), 1),
        Block("heading", 2, (Run("Abschnitt", False, False),), 2),
        Block("heading", 3, (Run("Unterabschnitt", False, False),), 3),
        Block(
            "paragraph",
            0,
            (
                Run("Erste Zeile des Absatzes zweite Zeile mit ", False, False),
                Run("fett", True, False),
                Run(" und ", False, False),
                Run("kursiv", False, True),
                Run(".", False, False),
            ),
            5,
        ),
        Block("bullet", 0, (Run("Punkt eins", False, False),), 8),
        Block("bullet", 0, (Run("Punkt zwei", False, False),), 9),
        Block("number", 0, (Run("Schritt eins", False, False),), 10, 1),
        Block("number", 0, (Run("Schritt zwei", False, False),), 11, 2),
        Block("quote", 0, (Run("Hinweis für die Vorlage", False, False),), 13),
    ]


def test_runs_cover_bold_italic_combined_escapes_and_literal_stars():
    [block] = dm.parse("***beides*** und \\*kein\\* Stern, 2 * 3 = 6")
    assert block.runs == (
        Run("beides", True, True),
        Run(" und *kein* Stern, 2 * 3 = 6", False, False),
    )
    [item] = dm.parse("- **Dosis:** unverändert")
    assert item.kind == "bullet"
    assert item.runs == (Run("Dosis:", True, False), Run(" unverändert", False, False))
    assert item.text == "Dosis: unverändert"


def test_toolbar_extensions_strike_check_items_and_rule():
    # Owner order 2026-12-04 (Markdown toolbar): strikethrough, check items and a rule, as Marked reads them.
    text = (
        "Dosis ~~5 mg~~ **~~alt~~** neu\n"
        "\n"
        "- [ ] offen\n"
        "- [x] erledigt\n"
        "* [X] auch erledigt\n"
        "1. [ ] nummeriert\n"
        "- normal\n"
        "\n"
        "---\n"
        "## Titel\n"
        "---\n"
    )
    dm.validate(text, limit=dm.DOCUMENT)
    assert dm.parse(text) == [
        Block(
            "paragraph",
            0,
            (
                Run("Dosis ", False, False),
                Run("5 mg", False, False, True),
                Run(" ", False, False),
                Run("alt", True, False, True),
                Run(" neu", False, False),
            ),
            1,
        ),
        Block("bullet", 0, (Run("offen", False, False),), 3, None, False),
        Block("bullet", 0, (Run("erledigt", False, False),), 4, None, True),
        Block("bullet", 0, (Run("auch erledigt", False, False),), 5, None, True),
        Block("number", 0, (Run("nummeriert", False, False),), 6, 1, False),
        Block("bullet", 0, (Run("normal", False, False),), 7),
        Block("rule", 0, (), 9),
        Block("heading", 2, (Run("Titel", False, False),), 10),
        Block("rule", 0, (), 11),
    ]


@pytest.mark.parametrize(
    "text",
    ["ca. ~5 mg bis ~10 mg", "nur ~~ halb", "a ~~b", "a ~~~x~~~", "\\~~x~~", "~~x~~~", "- [ ]", "-  [ ]x"],
)
def test_other_tildes_and_boxes_stay_text(text):
    blocks = dm.parse(text)
    assert all(not run.strike for block in blocks for run in block.runs)
    assert all(block.checked is None for block in blocks)


def test_headings_returns_level_and_plain_text_in_order():
    text = "# Bericht\n\nText\n## **Anlass**\n### Details *neu*\n## Verlauf\n"
    assert dm.headings(text) == [(1, "Bericht"), (2, "Anlass"), (3, "Details neu"), (2, "Verlauf")]
    assert dm.headings(BERICHT) == [
        (2, "Anlass"), (2, "Verlauf"), (2, "Befund"), (2, "Beurteilung"), (2, "Weiteres Vorgehen"),
    ]


def test_default_templates_are_valid():
    for text in (BERICHT, NOTIZ, "## Aufgaben (wer, was, bis wann)\n## Nächster Termin\n"):
        dm.validate(text, limit=dm.TEMPLATE)
    assert dm.parse(NOTIZ)[0].kind == "quote"
    assert dm.headings(NOTIZ) == [(2, "Gedanken"), (2, "Ideen"), (2, "Zu erledigen")]


@pytest.mark.parametrize(
    ("text", "line", "reason"),
    [
        ("## Anlass\n<script>alert(1)</script>", 2, "html"),
        ("Text\n\nmit <b>fett</b>", 3, "html"),
        ("<!-- Kommentar -->", 1, "html"),
        ("Absatz\n<https://example.org>", 2, "html"),
        ("Siehe javascript:alert(1)", 1, "javascript"),
        ("## A\nJavaScript :void(0)", 2, "javascript"),
        ("Ein [Link](https://example.org)", 1, "link"),
        ("Ein [Link][ref]", 1, "link"),
        ("Text\n[ref]: https://example.org", 2, "link"),
        ("## Bild\n![Bild](bild.png)", 2, "link"),
        ("| a | b |\n|---|---|", 1, "table"),
        ("Absatz\n\na | b", 3, "table"),
        ("## Code\n```\nx = 1\n```", 2, "code"),
        ("~~~\ncode\n~~~", 1, "code"),
        ("Inline `code`", 1, "code"),
        ("Absatz\n\n    eingerückter Code", 3, "code"),
        ("Absatz\n\teingerückt", 2, "code"),
        ("Zeile\nmit \x00 Null", 2, "control_character"),
        ("mit \x1b Escape", 1, "control_character"),
        ("mit \x7f Delete", 1, "control_character"),
        ("mit \x85 C1", 1, "control_character"),
        ("mit ‮ Richtungswechsel", 1, "control_character"),
        ("#### Zu tief", 1, "heading_level"),
        ("##", 1, "empty_heading"),
        ("Text\n---", 2, "unsupported_block"),
        ("Text\n===", 2, "unsupported_block"),
        ("* * *", 1, "unsupported_block"),
        ("***", 1, "unsupported_block"),
        ("___", 1, "unsupported_block"),
        ("- Punkt\n---", 2, "unsupported_block"),
        ("> Zitat\n---", 2, "unsupported_block"),
        ("~~~~", 1, "code"),
        ("> > verschachtelt", 1, "unsupported_block"),
        ("> - Liste im Zitat", 1, "unsupported_block"),
        ("+ Plus-Liste", 1, "unsupported_list"),
        ("1) Klammer-Liste", 1, "unsupported_list"),
        ("-", 1, "unsupported_list"),
        ("## A\n\nnur **halb fett", 3, "unclosed_emphasis"),
        ("*offen", 1, "unclosed_emphasis"),
    ],
)
def test_refused_constructs_name_the_line(text, line, reason):
    error = _refused(text)
    assert (error.code, error.reason, error.line) == ("invalid_markdown", reason, line)
    with pytest.raises(MarkdownError):
        dm.parse(text)


def test_line_numbers_count_crlf_and_cr_as_one_line_break():
    error = _refused("## A\r\nText\r\n<i>x</i>")
    assert error.line == 3
    error = _refused("## A\rText\r[x](y)")
    assert (error.reason, error.line) == ("link", 3)


def test_template_limits_characters_and_headings():
    dm.validate("x" * 8_000, limit=dm.TEMPLATE)
    error = _refused("x" * 8_001, limit=dm.TEMPLATE)
    assert (error.code, error.reason) == ("markdown_too_large", "too_many_characters")

    forty = "".join(f"## Abschnitt {n}\n" for n in range(1, 41))
    dm.validate(forty, limit=dm.TEMPLATE)
    error = _refused(forty + "## Abschnitt 41\n", limit=dm.TEMPLATE)
    assert (error.code, error.reason, error.line) == ("invalid_markdown", "too_many_headings", 41)
    dm.validate(forty + "## Abschnitt 41\n", limit=dm.DOCUMENT)


def test_document_limit_is_100000_characters():
    assert dm.DOCUMENT.max_headings is None
    dm.validate("y" * 100_000, limit=dm.DOCUMENT)
    error = _refused("y" * 100_001, limit=dm.DOCUMENT)
    assert error.code == "markdown_too_large"
    # Line-end spaces and CR do not count: the limit applies to the normalised text.
    dm.validate("y" * 99_990 + "\r\n" + " " * 50, limit=dm.DOCUMENT)


def test_normalise_and_body_hash():
    assert dm.normalise("## A  \r\nText\t \rEnde") == "## A\nText\nEnde"
    expected = hashlib.sha256("## A\nText".encode()).hexdigest()
    assert dm.body_hash("## A \r\nText") == expected
    assert dm.body_hash("## A\nText") == expected
    assert dm.body_hash("## B\nText") != expected


def test_non_text_input_is_refused():
    with pytest.raises(MarkdownError) as caught:
        dm.validate(b"## A", limit=dm.DOCUMENT)  # type: ignore[arg-type]
    assert caught.value.reason == "not_text"


def test_plain_brackets_angles_and_hashes_stay_text():
    text = "[sic] Wert a < b und 3 > 2\n#5 Termin\n## Abschnitt ##\n\\# kein Titel"
    dm.validate(text, limit=dm.TEMPLATE)
    blocks = dm.parse(text)
    assert [(b.kind, b.level, b.text) for b in blocks] == [
        ("paragraph", 0, "[sic] Wert a < b und 3 > 2 #5 Termin"),
        ("heading", 2, "Abschnitt"),
        ("paragraph", 0, "# kein Titel"),
    ]


def test_parse_has_no_database_dependency():
    source = open(dm.__file__, encoding="utf-8").read()
    for forbidden in ("sqlalchemy", "src.database", "src.models", "flask"):
        assert forbidden not in source
