"""Retired Windows SSO (IWA/Negotiate) entry, owner decision Q-15.

Ploudrli has one user and one sign-in: the local account, with the prepared
Entra provider as the only external option. There is no IWA, Kerberos or
Negotiate entry and no trusted-ingress assertion. This module only keeps the
disabled contract that ``routes_identity_providers`` reports in discovery and
answers with ``CAPABILITY_UNAVAILABLE``; nothing here can sign a user in.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import NoReturn

from src.clinic.identity import AuthenticationFailed

__all__ = ["AuthenticationFailed", "IwaConfig", "resolve_identity"]


@dataclass(frozen=True)
class IwaConfig:
    """Always disabled; an enabled IWA profile is refused at construction."""

    enabled: bool = False

    def __post_init__(self) -> None:
        if self.enabled is not False:
            raise ValueError("IWA sign-in is retired (Q-15)")


def resolve_identity(
    config: IwaConfig,
    environ: Mapping[str, object],
    *,
    claim_once: Callable[[str, str, int], bool] | None = None,
) -> NoReturn:
    """Always deny; no environ value, header or replay store is consulted."""
    raise AuthenticationFailed()
