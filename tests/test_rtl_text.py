"""Right-to-left text in transcripts and chat (#414)."""

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_transcript_and_chat_text_follow_their_own_direction():
    css = open(os.path.join(ROOT, "static/css/styles.css")).read()
    rule = css[css.index("Right-to-left text (#414)"):]
    for selector in (".speaker-text", ".speaker-bubble-content", ".transcript-segment", ".bidi-auto"):
        assert selector in rule
    assert "unicode-bidi: plaintext" in rule and "text-align: start" in rule
