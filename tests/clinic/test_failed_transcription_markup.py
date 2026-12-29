"""Locale keys for a failed transcription remain available to clinic UIs.

The Speakr detail panels that once rendered `_transcription-failed.html` were
removed (Ballast 2: never included by clinic pages). The German/English copy
stays so clinic surfaces can keep using the same keys.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _read(*parts):
    with open(os.path.join(*parts), encoding='utf-8') as handle:
        return handle.read()


def test_the_texts_are_locale_keys_in_german_and_english():
    for code in ('de', 'en'):
        block = json.loads(_read(ROOT, 'static', 'locales', f'{code}.json'))['transcription']
        assert block['failedTitle'] and block['failedMessage'], code
    german = json.loads(_read(ROOT, 'static', 'locales', 'de.json'))['transcription']
    assert german['failedTitle'] == 'Transkription fehlgeschlagen'
