"""Read-only KIS context adapters.

Delivery, reconcile and ledger writes are retired. Historical
``clinic_delivery`` rows stay readable through the history route.
``LOOKUP_*`` and ``payload_hash`` remain for local output and clipboard
contracts. A mock is never proof of a real KIS and cannot exist in the
production profile. Nothing here sends to a KIS.
"""

import hashlib
import json
import os
from dataclasses import dataclass

PRODUCTION_PROFILE = "production"

# Lookup answers kept for local output and clipboard contracts.
LOOKUP_CONFIRMED = "confirmed"
LOOKUP_ABSENT = "absent"
LOOKUP_UNKNOWN = "unknown"


class AdapterTimeout(Exception):
    """The adapter lost the answer. Nothing was written."""


class MockInProductionError(RuntimeError):
    """A mock adapter was requested under the production profile."""


def _profile() -> str:
    return os.environ.get("CLINIC_PROFILE", "").strip().lower()


@dataclass(frozen=True)
class ContextCheck:
    ok: bool
    reason: str = ""


class KisAdapter:
    """Read-only case context check. There is no delivery or lookup."""

    name = "kis"
    enabled = True
    is_mock = False

    def check_context(self, context: dict) -> ContextCheck:
        raise NotImplementedError


class DisabledAdapter(KisAdapter):
    """Default. Refuses context and has no side effect."""

    name = "kis-disabled"
    enabled = False

    def check_context(self, context: dict) -> ContextCheck:
        return ContextCheck(False, "KIS adapter disabled")


class MockKisAdapter(KisAdapter):
    """Synthetic context double. It stores nothing and cannot deliver."""

    name = "kis-mock"
    is_mock = True

    def __init__(self, known_contexts=None):
        if _profile() == PRODUCTION_PROFILE:
            raise MockInProductionError(
                "MockKisAdapter is not allowed with CLINIC_PROFILE=production"
            )
        # None = every complete context is known. Else a set of
        # (source, tenant, case, patient).
        self.known_contexts = known_contexts

    def check_context(self, context: dict) -> ContextCheck:
        if self.known_contexts is None:
            return ContextCheck(True)
        key = (
            context.get("source_system"),
            context.get("tenant_scope"),
            context.get("case_ref"),
            context.get("patient_ref"),
        )
        if key in self.known_contexts:
            return ContextCheck(True)
        return ContextCheck(False, "case/patient unknown to KIS")


def payload_hash(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
