"""Apply the stored autosend rule to an authenticated agent's stable snapshot.

Autosend and the EOL filter are independent source flags (PAR-IMP-004).
Defaults: autosend off, EOL filter on. Filter-off imports of stable known
authors keep ``completion_source`` / evidence as reported — never as EOL.
"""

from src.database import db

from . import agent_channel, import_centre, import_source_config
from .batch_import_plan import AUDIO_EXTENSIONS
from .eol_filter import IMPORT, FileFacts, Policy, decide
from .migration_inventory_hints import PHILIPS_EOL, UNVERIFIED


def evaluate_inventory(channel_policy, snapshots, *, now, author_lookup):
    """Stage eligible intent pairs in the inventory writer's transaction."""
    owners = agent_channel.unique_root_owners({
        agent_id: (enabled, {root.upper() for root in roots})
        for agent_id, (enabled, roots) in agent_channel.registered_agent_roots().items()
    })
    for item, raw, changed in snapshots:
        _evaluate_snapshot(channel_policy, item, raw, changed, owners, now, author_lookup)


def _evaluate_snapshot(channel_policy, item, raw, changed, owners, now, author_lookup):
    pair = db.session.get(import_centre.ClinicAutosendIntent, item.id)
    if pair is not None:
        if changed:
            raise agent_channel.AgentChannelError("conflict", "autosend snapshot identity changed")
        if item.eol_revoked_at is not None:
            _withdraw(item, pair)
        elif item.eol_withdrawn:
            _restore(item, pair, now)
        return

    # The import agent only reports snapshots after its stability samples and
    # post-read check. An explicit negative overrides that wire contract.
    if (not item.size or not item.relative_path.lower().endswith(AUDIO_EXTENSIONS)
            or raw.get("file_stable", True) is not True
            or owners.get(item.root_id.upper()) != item.agent_id):
        return
    try:
        config = import_source_config.delivery_config(item.root_id, item.relative_path)
    except agent_channel.AgentChannelError:
        return  # An unapproved path or ambiguous rule can stay visible in inventory.
    if config is None or not config["autosend_enabled"]:
        return
    is_folder = config["source_kind"] == "folder"
    if is_folder and "/" in item.relative_path.replace("\\", "/"):
        return  # The dropfolder autosend contract covers direct files only.
    resolution = author_lookup(device_id=item.root_id)
    author = resolution.author_user_id
    if is_folder and resolution.reason == "no_input":
        author = config["target_author_user_id"]
    eol = (item.completion_source == PHILIPS_EOL and item.evidence_level != UNVERIFIED
           and raw.get("observed_completion") in (None, "completed"))
    filter_enabled = config["eol_filter_enabled"]
    # The authorized, persisted filter-off setting opts this source into non-EOL imports.
    policy = Policy(eol_filter_enabled=filter_enabled, auto_import_non_eol=filter_enabled is False)
    facts = FileFacts(item.relative_path, item.size, eol, stable=True,
                      author_known=author == config["target_author_user_id"])
    if decide(facts, policy).action != IMPORT or agent_channel.live_intent_exists(
        item.agent_id, item.source_id, item.snapshot_version, now,
    ):
        return
    source = db.session.get(import_source_config.ClinicImportSourceConfig, config["id"])
    if source is None:
        return

    overrides = {"priority": {"op": "set", "value": config["priority"]}} if is_folder else {}
    transport = agent_channel.stage_snapshot_intent(
        channel_policy, actor_user_id=source.created_by_user_id, agent_id=item.agent_id,
        source_id=item.source_id, snapshot_version=item.snapshot_version, post_step="none", now=now,
    )
    intent = import_centre._stage_import_intent(
        actor_user_id=source.created_by_user_id, source_kind=config["source_kind"], source_ref=config["source_ref"],
        expected_files=(), author=author, target_pool_id=config["target_pool_id"], language_id=config["language_id"],
        asr_profile_id=config["asr_profile_id"] if is_folder else None,
        metadata=import_centre._stored_metadata(overrides, ()), now=now,
    )
    db.session.flush()
    db.session.add(import_centre.ClinicAutosendIntent(
        inventory_id=item.id, agent_intent_id=transport.id, import_intent_id=intent.id,
    ))


def _filter_off(item):
    try:
        config = import_source_config.delivery_config(item.root_id, item.relative_path)
    except agent_channel.AgentChannelError:
        return False
    return config is not None and config["eol_filter_enabled"] is False


def _pair_rows(pair):
    return (db.session.get(agent_channel.ClinicAgentIntent, pair.agent_intent_id),
            db.session.get(import_centre.ClinicImportIntent, pair.import_intent_id))


def _withdraw(item, pair):
    """X-001: cancel the unfinished automatic pair when its EOL is removed. Stored uploads stay."""
    if item.eol_withdrawn or _filter_off(item):  # without the EOL filter the order never depended on it
        return
    transport, intent = _pair_rows(pair)
    if transport.status not in ("OPEN", "IN_PROGRESS"):
        return
    transport.status = "CANCELLED"
    parts = ["agent"]
    if intent.status == "OPEN":
        intent.status = "CANCELLED"
        parts.append("import")
    item.eol_withdrawn = ",".join(parts)


def _restore(item, pair, now):
    """EOL is back on the same snapshot: reopen the same pair, never a second one."""
    try:
        config = import_source_config.delivery_config(item.root_id, item.relative_path)
    except agent_channel.AgentChannelError:
        return
    if (config is None or not config["autosend_enabled"] or item.completion_source != PHILIPS_EOL
            or item.evidence_level == UNVERIFIED):
        return
    # Someone may have requested the file by hand in the meantime.
    if agent_channel.ClinicAgentIntent.query.filter(
        agent_channel.ClinicAgentIntent.agent_id == item.agent_id,
        agent_channel.ClinicAgentIntent.source_id == item.source_id,
        agent_channel.ClinicAgentIntent.snapshot_version == item.snapshot_version,
        agent_channel.ClinicAgentIntent.status != "CANCELLED",
    ).first() is not None:
        return
    transport, intent = _pair_rows(pair)
    transport.status = "OPEN"
    if "import" in item.eol_withdrawn.split(","):
        intent.status = "OPEN"
    item.eol_withdrawn = None
