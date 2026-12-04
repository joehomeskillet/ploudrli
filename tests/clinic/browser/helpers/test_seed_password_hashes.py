"""The fixed browser seed hashes each synthetic account once per worker."""

import json
from unittest.mock import Mock

import v8_browser_support as support

from src.clinic import identity


def test_seed_password_hashes_are_reused_by_later_servers(monkeypatch):
    emails = tuple(support.ROLES.values())
    hash_password = Mock(side_effect=[f"synthetic-hash-{i}" for i in range(len(emails))])
    monkeypatch.setattr(identity, "hash_password", hash_password)
    support._seed_password_hashes.cache_clear()
    try:
        first = support._seed_password_hashes()
        assert support._seed_password_hashes() == first
        assert json.loads(first) == {email: f"synthetic-hash-{i}" for i, email in enumerate(emails)}
        assert hash_password.call_count == len(emails)
    finally:
        support._seed_password_hashes.cache_clear()
