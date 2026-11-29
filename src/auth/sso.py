"""Environment settings for the legacy API token exchange (SA-17)."""

import os


def get_sso_config() -> dict[str, bool | str | None]:
    return {
        "enabled": os.environ.get("ENABLE_SSO", "false").lower() == "true",
        "discovery_url": os.environ.get("SSO_DISCOVERY_URL"),
    }
