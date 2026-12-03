"""Adapt live pool permissions for one central clinic policy decision."""

from __future__ import annotations

from dataclasses import replace
from typing import cast

from src.clinic import policy, pools, recipient_defaults, workflow
from src.clinic.admin_dictation_access import _is_active_site_admin
from src.clinic.models import ClinicDictation
from src.clinic.recording_type import PRIVATE_TYPES
from src.database import db
from src.models import User


def author_pool_ids(author_user_id: int) -> frozenset[str]:
    """Read current author memberships by ID, independently of staff groups."""
    member = pools.ClinicAuthorPoolMember
    rows = db.session.query(member.pool_id).filter(member.user_id == author_user_id)
    return frozenset(pool_id for (pool_id,) in rows)


def may_submit_for_acceptance(subject: policy.Subject, dictation: ClinicDictation) -> bool:
    if not decide(subject, 'edit', dictation).allowed:
        return False
    if decide(subject, 'release', dictation).allowed:
        return True
    item = db.session.get(workflow.ClinicWorkflowDictation, dictation.id, populate_existing=True)
    if not dictation.is_report or item is None or item.assignee_user_id != subject.user_id:
        return False
    return recipient_defaults.is_current_recipient(
        workflow.read_routing_target(item), subject.user_id, dictation.author_user_id, dictation.pool_id,
    )


def _decide_grants(
    subject: policy.Subject, action: str, dictation: ClinicDictation
) -> policy.Decision:
    facts = policy.build_facts(dictation.recording_id, dictation.author_user_id)
    pool_id = dictation.pool_id
    result = pools.grants_for(subject.user_id, dictation)
    grants = subject.grants
    denies = subject.denies
    if any(action in row['actions'] for row in result['denies']):
        # The pool service has already matched scope. Bind the action's deny to
        # this recording because a central Deny has no action field.
        denies += (policy.Deny(recording_ids=frozenset({facts.recording_id})),)
    entry = result['allowed'].get(action)
    scope = entry['reason'] if entry is not None else None
    pool_grant = scope in ('pool', 'staff_link')
    if pool_id is not None and (pool_grant or pool_id in author_pool_ids(facts.owner_id)):
        # Central policy compares pool IDs by equality; its legacy annotation is int-only.
        assigned = cast(frozenset[int], frozenset({pool_id}))
        facts = replace(facts, pool_ids=facts.pool_ids | assigned)
        if pool_grant:
            grants += (policy.Grant('author_pool', frozenset({action}), pool_ids=assigned),)
    if scope in ('own', 'all'):
        grants += (policy.Grant(scope, frozenset({action})),)
    if action == 'play' and entry is None and policy.routed_team_may_listen(subject.user_id, dictation):
        # Owner Q-F3: listen before the lease. Bound to this author; denies above still win.
        grants += (policy.Grant('author', frozenset({'play'}), author_ids=frozenset({facts.owner_id})),)
    return policy.decide_base(replace(subject, grants=grants, denies=denies), action, facts)


def decide(
    subject: policy.Subject, action: str, dictation: ClinicDictation
) -> policy.Decision:
    """Evaluate one action on a server-loaded dictation with a base policy subject.

    The assigned pool scopes the pool service's rules. A current author
    membership can match an explicit central grant for that assigned pool.
    """
    restriction = policy.recording_type_denial(dictation, subject.user_id, action)
    if restriction is not None:
        return restriction
    if dictation.is_report and action in ('view', 'play', 'correction_read'):
        if _is_active_site_admin(db.session, db.session.get(User, subject.user_id)):
            return policy.Decision(True, 'admin_full', visible=True)
    return _decide_grants(subject, action, dictation)


def decide_opencloud_document_export(
    subject: policy.Subject, dictation: ClinicDictation
) -> policy.Decision:
    """Decide voluntary OpenCloud document export across report and private recording types."""
    if dictation is None or dictation.private_purge_at is not None:
        return policy.Decision(False, 'not_found')
    if not dictation.is_report:
        owner = subject.user_id == dictation.author_user_id
        if dictation.recording_type not in PRIVATE_TYPES or not owner:
            return policy.Decision(False, 'private_recording_type', visible=owner)
        view_decision = decide(subject, 'view', dictation)
        if not view_decision.allowed:
            return view_decision
        return _decide_grants(subject, 'export', dictation)
    view_decision = decide(subject, 'view', dictation)
    if not view_decision.allowed:
        return view_decision
    return decide(subject, 'export', dictation)
