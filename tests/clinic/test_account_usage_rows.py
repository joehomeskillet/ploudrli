#!/usr/bin/env python3
"""ACC-02: the Account page usage rows carry no AI token row.

Transcription and storage rows stay with their limit and percentage.
"""

import os
import sys
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.app import app  # noqa: E402
from src.api import auth as auth_mod  # noqa: E402


def _rows(seconds, transcription_budget, storage):
    user = SimpleNamespace(id=4711, monthly_token_budget=1000,
                           monthly_transcription_budget=transcription_budget)
    from src.services.token_tracking import token_tracker
    from src.services.transcription_tracking import transcription_tracker
    with app.test_request_context('/account'), \
            mock.patch.object(token_tracker, 'get_monthly_usage', return_value=900) as tokens, \
            mock.patch.object(transcription_tracker, 'get_monthly_usage', return_value=seconds), \
            mock.patch.object(auth_mod, '_storage_usage', return_value=storage):
        rows = auth_mod._usage_limits(user)
    return rows, tokens


def test_no_tokens_row_but_transcription_and_storage_stay():
    storage = {'used_bytes': 512, 'quota_bytes': 2048}
    rows, tokens = _rows(30 * 60, 120 * 60, storage)

    assert [r['key'] for r in rows] == ['transcription', 'storage']
    assert all(r['label_key'] != 'account.aiTokensMonth' for r in rows)
    tokens.assert_not_called()

    transcription, stored = rows
    assert transcription['label_key'] == 'account.transcriptionMonth'
    assert transcription['icon'] == 'fa-microphone'
    assert transcription['percentage'] == 25.0
    assert transcription['used'] and transcription['limit']
    assert '30' in transcription['used'] and '120' in transcription['limit']

    assert stored['label_key'] == 'account.storage'
    assert stored['icon'] == 'fa-hdd'
    assert stored['percentage'] == 25.0
    assert stored['used'] == auth_mod.format_file_size(512)
    assert stored['limit'] == auth_mod.format_file_size(2048)


def test_rows_without_limits_have_no_percentage():
    rows, _ = _rows(90, None, {'used_bytes': 10, 'quota_bytes': None})

    assert [r['key'] for r in rows] == ['transcription', 'storage']
    assert all(r['limit'] is None and r['percentage'] is None for r in rows)


def test_no_storage_row_when_usage_unavailable():
    rows, _ = _rows(0, None, None)

    assert [r['key'] for r in rows] == ['transcription']
