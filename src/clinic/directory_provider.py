"""Server-selected, read-only snapshots for directory comparison.

Webalternative zu WG-ADM-009: ``keycloak-v1`` reads members of configured
AD-federated Keycloak groups. It does not read workstation accounts, does not
write to the directory, and does not link people by e-mail. ``synthetic-v1``
remains the local fixture. Preview and confirmation stay on the existing routes.
"""

import hashlib
import json
from functools import partial
from pathlib import Path
from typing import Callable
from uuid import UUID

from src.clinic import keycloak_directory
from src.clinic.directory_diff import DirectoryMembership, DirectorySnapshot, build_preview
from src.clinic.directory_reconcile import DirectoryEntry
from src.clinic.ldap_profile import LdapCapabilityError

PROVIDER_EXTENSION = "clinic_directory_provider"
SnapshotProvider = Callable[[], DirectorySnapshot | None]
_MAX_FIXTURE_BYTES = 1024 * 1024
_MAX_GROUPS = 64
# author and staff pool ids are 36 characters; keep a little room for the same check.
_MAX_POOL_ID = 64


def select_provider(name: str | None, snapshot_file: str | None,
                    groups_file: str | None = None) -> SnapshotProvider | None:
    """Return one configured read-only source, or None when that source is not configured."""
    if name == "synthetic-v1" and snapshot_file:
        return partial(_read_synthetic, Path(snapshot_file))
    if name == "keycloak-v1" and groups_file:
        return partial(_read_keycloak, Path(groups_file))
    return None


def _read_synthetic(path: Path) -> DirectorySnapshot:
    try:
        if not path.is_file():
            raise LdapCapabilityError()
        with path.open("rb") as source:
            raw = source.read(_MAX_FIXTURE_BYTES + 1)
        if len(raw) > _MAX_FIXTURE_BYTES:
            raise LdapCapabilityError()
        document = json.loads(raw.decode("utf-8"))
        if (not isinstance(document, dict) or document.keys() != {"version", "entries", "memberships"}
                or not isinstance(document["entries"], list) or not isinstance(document["memberships"], list)):
            raise LdapCapabilityError()

        entries = tuple(DirectoryEntry(email=None, **entry) for entry in document["entries"])
        if any(not entry.object_id or "@" in entry.object_id for entry in entries):
            raise LdapCapabilityError()
        memberships = tuple(DirectoryMembership(**row) for row in document["memberships"])
        snapshot = DirectorySnapshot("synthetic", document["version"], entries, memberships)
        return build_preview(snapshot, (), enabled=True).snapshot
    except (OSError, ValueError, TypeError, RecursionError) as error:
        raise LdapCapabilityError() from error


def _canonical_uuid(value: object) -> str | None:
    if not isinstance(value, str) or len(value) != 36:
        return None
    try:
        parsed = UUID(value)
    except ValueError:
        return None
    canonical = str(parsed)
    if value.lower() != canonical:
        return None
    return canonical


def _group_specs(path: Path) -> tuple[tuple[str, str, str], ...]:
    """Read ``{"groups": [{"id", "pool_kind", "pool_id"}, ...]}``. No secrets belong in this file."""
    try:
        if not path.is_file():
            raise LdapCapabilityError()
        with path.open("rb") as source:
            raw = source.read(_MAX_FIXTURE_BYTES + 1)
        if len(raw) > _MAX_FIXTURE_BYTES:
            raise LdapCapabilityError()
        document = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError, TypeError, RecursionError):
        raise LdapCapabilityError() from None
    if not isinstance(document, dict) or set(document) != {"groups"} or not isinstance(document["groups"], list):
        raise LdapCapabilityError()
    rows = document["groups"]
    if not rows or len(rows) > _MAX_GROUPS:
        raise LdapCapabilityError()
    specs: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"id", "pool_kind", "pool_id"}:
            raise LdapCapabilityError()
        group_id = _canonical_uuid(row.get("id"))
        kind = row.get("pool_kind")
        pool_id = row.get("pool_id")
        if (group_id is None or kind not in {"author", "staff"} or not isinstance(pool_id, str)
                or pool_id != pool_id.strip() or not 1 <= len(pool_id) <= _MAX_POOL_ID
                or any(ord(char) < 32 for char in pool_id)):
            raise LdapCapabilityError()
        spec = (group_id, kind, pool_id)
        if spec in seen:
            raise LdapCapabilityError()
        seen.add(spec)
        specs.append(spec)
    return tuple(specs)


def _read_keycloak(path: Path) -> DirectorySnapshot:
    """One snapshot of configured groups. The same person keeps one stable AD id."""
    specs = _group_specs(path)
    try:
        wanted: dict[str, list[tuple[str, str]]] = {}
        for group_id, kind, pool_id in specs:
            wanted.setdefault(group_id, []).append((kind, pool_id))
        people: dict[str, dict] = {}
        memberships: list[DirectoryMembership] = []
        for group_id, pools in wanted.items():
            for member in keycloak_directory.group_members(group_id):
                prior = people.get(member["id"])
                if prior is not None and prior != member:
                    raise ValueError("conflicting directory person")
                people.setdefault(member["id"], member)
                for kind, pool_id in pools:
                    memberships.append(DirectoryMembership(member["id"], kind, pool_id))
        entries = tuple(
            DirectoryEntry(object_id=row["id"], account=row["account"], display_name=row["display_name"],
                           email=row["email"], enabled=row["enabled"])
            for row in sorted(people.values(), key=lambda row: row["id"]))
        unique = tuple(sorted(set(memberships), key=lambda row: (row.subject_id, row.pool_kind, row.pool_id)))
        version = hashlib.sha256(json.dumps({
            "entries": [[item.object_id, item.account, item.display_name, item.email, item.enabled] for item in entries],
            "memberships": [[item.subject_id, item.pool_kind, item.pool_id] for item in unique],
        }, ensure_ascii=True).encode()).hexdigest()
        # Distinct from synthetic-v1 so the synthetic new-account link is not reused.
        snapshot = DirectorySnapshot("keycloak", version, entries, unique)
        return build_preview(snapshot, (), enabled=True).snapshot
    except (OSError, ValueError, TypeError, RecursionError, keycloak_directory.KeycloakDirectoryError):
        raise LdapCapabilityError() from None
