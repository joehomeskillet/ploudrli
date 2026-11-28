"""
Local/private base URL validation.

Ensures that automatic transcription only connects to a
local or private ASR service (loopback, RFC1918/ULA, or a single-label
hostname such as a container/compose service name) and fails closed otherwise.
"""

import ipaddress
import re
import socket
import urllib.parse
from typing import Optional

from .exceptions import ConfigurationError


def is_local_base_url(url: Optional[str]) -> bool:
    """
    Decide whether a base URL is local/private.

    Accepts:
    - Loopback addresses (localhost, 127.0.0.0/8, ::1)
    - RFC 1918 IPv4 private addresses (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16)
    - IPv4 link-local addresses (169.254.0.0/16)
    - IPv6 Unique Local Addresses (fc00::/7) and link-local (fe80::/10)
    - Single-label hostnames without dots (e.g. docker-compose service names like 'speaches')
    - Hostnames ending in .local, .internal, .lan, or .localhost

    Rejects:
    - Public domains (e.g. api.openai.com, api.mistral.ai)
    - Public IP addresses
    - Empty or missing URLs
    """
    if not isinstance(url, str):
        return False
    url = url.strip()
    if not url or any(char.isspace() or ord(char) < 32 for char in url):
        return False

    try:
        parsed = urllib.parse.urlsplit(url if "://" in url else f"http://{url}")
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        return False
    if not hostname or port == 0 or "\\" in parsed.netloc:
        return False

    try:
        ip = ipaddress.ip_address(hostname)
        return bool(ip.is_loopback or ip.is_private or ip.is_link_local)
    except ValueError:
        pass

    if not re.fullmatch(r"[a-z0-9_-]+(?:\.[a-z0-9_-]+)*", hostname):
        return False
    if "." not in hostname:
        # Socket resolvers can treat a single label as a numeric IPv4 literal.
        try:
            socket.inet_aton(hostname)
        except OSError:
            return True
        return False

    if (
        hostname.endswith(".local")
        or hostname.endswith(".internal")
        or hostname.endswith(".lan")
        or hostname.endswith(".localhost")
    ):
        return True

    return False


def validate_clinic_base_url(base_url: Optional[str]) -> None:
    """
    Validate that base_url is an HTTP(S) URL of a local/private service.

    Ploudrli only transcribes locally, so this check is unconditional. The
    received value is not echoed: it may carry credentials.

    Raises:
        ConfigurationError: When base_url is missing, malformed, not HTTP(S)
            or not local.
    """
    scheme = ""
    if isinstance(base_url, str) and base_url.strip():
        try:
            scheme = urllib.parse.urlsplit(base_url.strip()).scheme.lower()
        except ValueError:
            scheme = ""
    if scheme not in ("http", "https") or not is_local_base_url(base_url):
        raise ConfigurationError(
            "Transcription base URL must be an http(s) URL of a local or private service "
            "(loopback, RFC1918, ULA, or single-label container name)."
        )
