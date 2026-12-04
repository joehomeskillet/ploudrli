"""Read-only projection and Soll/Ist comparison for device administration."""

from __future__ import annotations

from collections import defaultdict

from src.clinic import agent_channel, firmware_catalog, worklist_entries
from src.clinic import device_management as dm
from src.clinic.author_resolution import AuthorResolutionError, normalise_alias
from src.clinic.dictation_roles import display_name
from src.clinic.pools import ClinicAuthorPoolMember
from src.database import db
from src.models import User


def stamp(value) -> str | None:
    return agent_channel.stamp(value) if value is not None else None


def visible_author_ids(actor_id: int) -> set[int]:
    led_pools = worklist_entries._led_author_pools(actor_id)
    if not led_pools:
        return set()
    return {uid for (uid,) in db.session.query(ClinicAuthorPoolMember.user_id).filter(
        ClinicAuthorPoolMember.pool_id.in_(led_pools),
    ).all()}


def user_names(user_ids: set[int]) -> dict[int, str]:
    if not user_ids:
        return {}
    return {user.id: display_name(user) for user in User.query.filter(User.id.in_(user_ids)).all()}


def serialize_station(station: dm.ClinicDeviceStation) -> dict:
    return {
        "station_id": station.id, "display_name": station.display_name, "enabled": bool(station.enabled),
        "firmware_allowed": bool(station.firmware_allowed), "key_version": station.key_version,
        "created_at": stamp(station.created_at),
    }


def serialize_profile(profile: dm.ClinicDeviceProfile) -> dict:
    return {
        "profile_id": profile.id, "name": profile.name, "device_type": profile.device_type,
        "settings": profile.settings, "revision": profile.revision, "updated_by": profile.updated_by,
        "updated_at": stamp(profile.updated_at),
    }


def serialize_state(state: dm.ClinicDeviceState) -> dict:
    return {
        "state_id": state.id, "station_id": state.station_id, "reported_at": stamp(state.reported_at),
        "firmware_version": state.firmware_version, "settings": state.settings,
        "capabilities": state.capabilities, "adapter": state.adapter, "sha256": state.sha256,
        "pnp_instance_id_sha256": state.pnp_instance_id_sha256,
    }


def serialize_job(job: dm.ClinicDeviceJob) -> dict:
    return {
        "job_id": job.id, "device_id": job.device_id, "kind": job.kind, "status": job.status,
        "desired_revision": job.desired_revision, "expected_settings": job.expected_settings,
        "station_id": job.station_id, "created_at": stamp(job.created_at),
        "claimed_at": stamp(job.claimed_at), "expires_at": stamp(job.expires_at),
        "finished_at": stamp(job.finished_at), "before_state_id": job.before_state_id,
        "after_state_id": job.after_state_id, "result": job.result,
    }


def serialize_assignments(rows: list[dm.ClinicDeviceAssignment], names: dict[int, str], *, include_end: bool = False) -> list[dict]:
    items = []
    for row in rows:
        entry = {
            "user_id": row.user_id, "display_name": names.get(row.user_id, ""),
            "kind": row.kind, "valid_from": stamp(row.valid_from),
        }
        if include_end:
            entry["valid_to"] = stamp(row.valid_to)
        items.append(entry)
    return items


def sync_status(profile, latest_state, live_jobs, unreconciled_unknown: bool) -> tuple[str, list[str]]:
    if any(job.kind in ("apply_settings", "update_firmware") for job in live_jobs):
        return "in_progress", []
    if unreconciled_unknown:
        return "unknown", []
    if latest_state is None:
        return "not_read", []
    if profile is None:
        return "no_profile", []
    unsupported: list[str] = []
    drifted = False
    for key, expected_values in profile.settings.items():
        if not latest_state.capabilities.get(key):
            unsupported.append(key)
            continue
        actual_values = latest_state.settings.get(key, {})
        if any(actual_values.get(field) != value for field, value in expected_values.items()):
            drifted = True
    if drifted:
        return "drifted", sorted(unsupported)
    return ("unsupported", sorted(unsupported)) if unsupported else ("in_sync", [])


def _fold_author(value):
    if not isinstance(value, str):
        return None
    try:
        return normalise_alias(value)
    except AuthorResolutionError:
        return None


def _reported_author(state):
    if state is None or not isinstance(state.settings, dict):
        return None
    author_list = state.settings.get("author_list")
    if not isinstance(author_list, dict):
        return None
    default = author_list.get("default")
    if not isinstance(default, str) or not default.strip():
        return None
    return default


def _author_deviation(assigned, latest_state, aliases_by_user):
    """Compare the device-reported author with the one alias of the assigned person."""
    reported = _reported_author(latest_state)
    personal = assigned[0] if len(assigned) == 1 and assigned[0].kind == "personal" else None
    assigned_author = None
    if personal is not None:
        rows = aliases_by_user.get(personal.user_id, [])
        if len(rows) == 1:
            assigned_author = rows[0].code
    mismatch = False
    if personal is not None and reported is not None:
        folded = _fold_author(reported)
        mismatch = folded is None or assigned_author is None or folded != assigned_author.casefold()
    return reported, assigned_author, mismatch


# The team lead sees only these fields: no internal ids, settings, jobs or secret metadata.
_LEAD_FIELDS = (
    "device_id", "device_type", "serial", "label", "status", "last_seen_at", "last_station_name",
    "assignment_kind", "assignments", "sync_status", "unsupported_capabilities",
    "firmware_status", "firmware_target_version", "read_only",
    "reported_author", "assigned_author", "author_mismatch",
)
_LEAD_ASSIGNMENT_FIELDS = ("display_name", "kind", "valid_from", "valid_to")


def _lead_assignments(entries: list[dict]) -> list[dict]:
    return [{key: entry[key] for key in _LEAD_ASSIGNMENT_FIELDS if key in entry} for entry in entries]


def _lead_state(state: dm.ClinicDeviceState) -> dict:
    return {"reported_at": stamp(state.reported_at), "firmware_version": state.firmware_version}


def serialize_states(rows: list[dm.ClinicDeviceState], visible: set[int] | None) -> list[dict]:
    return [serialize_state(row) if visible is None else _lead_state(row) for row in rows]


def build_device_items(devices: list[dm.ClinicDevice], *, visible: set[int] | None = None) -> list[dict]:
    """`visible` is None for administration, otherwise the authors a team lead may see."""
    if not devices:
        return []
    device_ids = [row.id for row in devices]
    profile_ids = {row.profile_id for row in devices if row.profile_id}
    station_ids = {row.last_station_id for row in devices if row.last_station_id}
    profiles = {r.id: r for r in dm.ClinicDeviceProfile.query.filter(
        dm.ClinicDeviceProfile.id.in_(profile_ids)).all()} if profile_ids else {}
    stations = {r.id: r for r in dm.ClinicDeviceStation.query.filter(
        dm.ClinicDeviceStation.id.in_(station_ids)).all()} if station_ids else {}
    secrets = {r.device_id: r for r in dm.ClinicDeviceSecret.query.filter(
        dm.ClinicDeviceSecret.device_id.in_(device_ids)).all()}
    active_assignments: dict[str, list[dm.ClinicDeviceAssignment]] = defaultdict(list)
    for row in dm.ClinicDeviceAssignment.query.filter(
        dm.ClinicDeviceAssignment.device_id.in_(device_ids), dm.ClinicDeviceAssignment.valid_to.is_(None),
    ).order_by(dm.ClinicDeviceAssignment.valid_from, dm.ClinicDeviceAssignment.id).all():
        active_assignments[row.device_id].append(row)
    names = user_names({row.user_id for rows in active_assignments.values() for row in rows})
    personal_ids = {
        rows[0].user_id for rows in active_assignments.values()
        if len(rows) == 1 and rows[0].kind == "personal"
    }
    aliases_by_user: dict[int, list] = defaultdict(list)
    if personal_ids:
        for row in dm.ClinicAuthorAlias.query.filter(
            dm.ClinicAuthorAlias.kind == "author",
            dm.ClinicAuthorAlias.author_user_id.in_(personal_ids),
        ).all():
            aliases_by_user[row.author_user_id].append(row)
    latest_states: dict[str, dm.ClinicDeviceState] = {}
    for row in dm.ClinicDeviceState.query.filter(dm.ClinicDeviceState.device_id.in_(device_ids)).order_by(
        dm.ClinicDeviceState.reported_at.desc(), dm.ClinicDeviceState.id.desc(),
    ).all():
        latest_states.setdefault(row.device_id, row)
    live_jobs: dict[str, list[dm.ClinicDeviceJob]] = defaultdict(list)
    for row in dm.ClinicDeviceJob.query.filter(
        dm.ClinicDeviceJob.device_id.in_(device_ids), dm.ClinicDeviceJob.status.in_(("OPEN", "CLAIMED")),
    ).order_by(dm.ClinicDeviceJob.created_at.desc()).all():
        live_jobs[row.device_id].append(row)
    targets = firmware_catalog.list_targets()
    items = []
    for device in devices:
        assigned = active_assignments.get(device.id, [])
        profile = profiles.get(device.profile_id) if device.profile_id else None
        station = stations.get(device.last_station_id)
        latest_state = latest_states.get(device.id)
        secret = secrets.get(device.id)
        device_live_jobs = live_jobs.get(device.id, [])
        unreconciled = False
        try:
            dm._require_reconciled(device.id)
        except dm.DeviceManagementError:
            unreconciled = True
        status_code, unsupported = sync_status(profile, latest_state, device_live_jobs, unreconciled)
        reported_author, assigned_author, author_mismatch = _author_deviation(
            assigned, latest_state, aliases_by_user)
        fw = firmware_catalog.compare(
            {"device_type": device.device_type,
             "firmware_version": latest_state.firmware_version if latest_state else None},
            targets,
        )
        items.append({
            "device_id": device.id, "device_type": device.device_type, "serial": device.serial,
            "label": device.label, "status": device.status, "profile_id": device.profile_id,
            "import_root_id": device.import_root_id, "first_seen_at": stamp(device.first_seen_at),
            "last_seen_at": stamp(device.last_seen_at), "last_station_id": device.last_station_id,
            "last_station_name": station.display_name if station else None,
            "newly_detected": not assigned and device.label is None,
            "assignment_kind": assigned[0].kind if assigned else None,
            "assignments": serialize_assignments(assigned, names),
            "desired": serialize_profile(profile) if profile else None,
            "latest_state": serialize_state(latest_state) if latest_state else None,
            "secret_set": secret is not None, "secret_revision": secret.revision if secret else 0,
            "secret_set_at": stamp(secret.set_at) if secret else None,
            "sync_status": status_code, "unsupported_capabilities": unsupported,
            "reported_author": reported_author, "assigned_author": assigned_author,
            "author_mismatch": author_mismatch,
            "firmware_status": fw["comparison_status"], "firmware_target_version": fw["target_version"],
            "active_jobs": [serialize_job(job) for job in device_live_jobs], "read_only": visible is not None,
        })
        if visible is not None:
            item = {key: items[-1][key] for key in _LEAD_FIELDS}
            item["assignments"] = _lead_assignments(
                serialize_assignments([row for row in assigned if row.user_id in visible], names))
            item["firmware_version"] = latest_state.firmware_version if latest_state else None
            items[-1] = item
    return items


def build_device_detail(device: dm.ClinicDevice, *, visible: set[int] | None = None) -> dict:
    item = build_device_items([device], visible=visible)[0]
    states = dm.ClinicDeviceState.query.filter_by(device_id=device.id).order_by(
        dm.ClinicDeviceState.reported_at.desc(), dm.ClinicDeviceState.id.desc()).limit(20).all()
    query = dm.ClinicDeviceAssignment.query.filter_by(device_id=device.id)
    if visible is not None:
        query = query.filter(dm.ClinicDeviceAssignment.user_id.in_(visible))
    assignments = query.order_by(
        dm.ClinicDeviceAssignment.valid_from.desc(), dm.ClinicDeviceAssignment.id.desc()).all()
    names = user_names({row.user_id for row in assignments})
    history = serialize_assignments(assignments, names, include_end=True)
    item["state_history"] = serialize_states(states, visible)
    if visible is not None:
        item["assignment_history"] = _lead_assignments(history)
        return item
    jobs = dm.ClinicDeviceJob.query.filter_by(device_id=device.id).order_by(
        dm.ClinicDeviceJob.created_at.desc(), dm.ClinicDeviceJob.id.desc()).limit(20).all()
    item["assignment_history"] = history
    item["jobs"] = [serialize_job(row) for row in jobs]
    return item
