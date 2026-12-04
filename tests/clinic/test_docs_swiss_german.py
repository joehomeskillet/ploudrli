"""The German handbook is Swiss High German: «ss», never the sharp s."""

from pathlib import Path

DOCS = Path(__file__).resolve().parents[2] / "docs" / "de"


def test_the_german_handbook_has_no_sharp_s():
    pages = sorted(DOCS.rglob("*.md"))
    assert pages
    found = [
        f"{page.relative_to(DOCS)}:{number}"
        for page in pages
        for number, line in enumerate(page.read_text(encoding="utf-8").splitlines(), 1)
        if "ß" in line
    ]
    assert not found, found
