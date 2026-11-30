"""SA-50: durable runtime identifiers keep their historic bytes after the rename.

Lock names, protocol signature inputs, correlation ids, idempotency keys and
retry keys are shared between an old and a new process during an update, or
stored by clients. They must not change with the product name. The background
skip switch gets the Ploudrli name and still accepts the old one.
"""

import hashlib
import os
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_single_instance_lock_names_are_unchanged():
    from src.config import startup

    assert startup.SINGLE_INSTANCE_LOCKS == (
        'speakr.job_queue_owner',
        'speakr.auto_deletion_owner',
        'speakr.session_cleanup_owner',
        'speakr.voice_embedding_check_owner',
    )


def test_migration_advisory_lock_key_and_lock_file_are_unchanged():
    from src.utils import database

    assert database._PG_MIGRATION_LOCK_KEY == 176125392
    engine = SimpleNamespace(name='postgresql', url=SimpleNamespace(database='app', query={}))
    digest = hashlib.sha256(b'postgresql://synthetic/app').hexdigest()[:16]
    assert database._lock_path(engine, 'migration', 'postgresql://synthetic/app') == os.path.join(
        tempfile.gettempdir(), f'speakr_migration_{digest}.lock')


def test_agent_protocol_inputs_are_unchanged():
    from src.clinic import agent_channel

    assert agent_channel.SIGNATURE_VERSION == 'speakr-import-intent-v2'
    assert agent_channel._KEY_LABEL == 'speakr-agent-intent-key-v1'
    # The installed Windows agent signs the same version string.
    agent = (ROOT / 'apps/windows-import/src/Speakr.Clinic.ImportAgent/IntentBinding.cs').read_text(encoding='utf-8')
    assert '"speakr-import-intent-v2"' in agent


@pytest.mark.parametrize(('path', 'literal'), [
    ('src/clinic/agent_channel_ingest.py', '"speakr-agent-ingest/" + row.id'),
    ('src/clinic/routes_output.py', "f'speakr/file-export/{actor_id}/{dictation_id}/{key}'"),
    ('src/services/transcription/provider_tasks.py', 'f"speakr-{recording_id}-{job_id}-{audio_sha256[:16]}"'),
])
def test_retry_and_correlation_keys_are_unchanged(path, literal):
    assert literal in (ROOT / path).read_text(encoding='utf-8')


@pytest.mark.parametrize(('env', 'skipped'), [
    ({}, False),
    ({'PLOUDRLI_SKIP_BACKGROUND_TASKS': 'true'}, True),
    ({'SPEAKR_SKIP_BACKGROUND_TASKS': 'true'}, True),
    ({'PLOUDRLI_SKIP_BACKGROUND_TASKS': '1', 'SPEAKR_SKIP_BACKGROUND_TASKS': 'false'}, True),
    ({'PLOUDRLI_SKIP_BACKGROUND_TASKS': 'false', 'SPEAKR_SKIP_BACKGROUND_TASKS': 'yes'}, True),
    ({'PLOUDRLI_SKIP_BACKGROUND_TASKS': 'false', 'SPEAKR_SKIP_BACKGROUND_TASKS': 'false'}, False),
])
def test_background_skip_accepts_new_and_old_name(monkeypatch, env, skipped):
    from src.config import startup

    monkeypatch.delenv('PLOUDRLI_SKIP_BACKGROUND_TASKS', raising=False)
    monkeypatch.delenv('SPEAKR_SKIP_BACKGROUND_TASKS', raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    assert startup.background_tasks_skipped() is skipped
