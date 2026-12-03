"""Validate operator inputs, protect credentials and write redacted evidence."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

OPENCLOUD = "https://opelcoud.joelduss.xyz"
USER_RE = re.compile(r"^p-[a-z0-9-]{1,40}$")
DID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
SPKI_RE = re.compile(r"^[A-Za-z0-9+/]{43}=$")
SYNTHETIC_RE = re.compile(r"(?i)testdaten|synthetisch|synthetic|keine echten")
AUTH_RE = re.compile(r"(?i)(password|access_token|id_token|client_secret|authorization)=")
LOOPBACK = {"127.0.0.1", "localhost"}
SECRET_WORDS = ("password", "access_token", "id_token", "client_secret", "authorization")

FIXTURE_FLAGS = """\
    --user p-sozialarbeit \\
    --did 0bc22757-6f50-41f7-a089-1970540d2ab5 \\
    --fid 00004201 \\
    --synthetic-marker 'KEINE ECHTEN PATIENTENDATEN' \\
    --fixture /secure/synthetic-source.json \\
    --clinic-path Klinik/Faelle/00142/Verlauf/Berichte \\
    --personal-label 'Test p-sozialarbeit' \\
    --credentials-file /secure/p-sozialarbeit.password \\
    --evidence-dir /secure/oc-evidence \\
    --operator-write"""

EXAMPLE = f"""
current synthetic fixture: p-sozialarbeit, did 0bc22757-6f50-41f7-a089-1970540d2ab5,
FID 00004201, path Klinik/Faelle/00142/Verlauf/Berichte, personal label
"Test p-sozialarbeit". OpenCloud stays {OPENCLOUD}. No mock result and no retry.

staged Ploudrli, normal TLS, origins explicit:
  python scripts/opencloud_test/verify_product_export.py \\
    --upstream staged \\
    --ploudrli https://ploudrli-test.example \\
    --keycloak https://keycloak-test.example:19443 \\
{FIXTURE_FLAGS}

bounded local upstream (this process only; loopback; optional SPKI pin):
  python scripts/opencloud_test/verify_product_export.py \\
    --upstream local \\
    --local-upstream 127.0.0.1:8443 \\
    --trust-spki BASE64_SPKI_PIN \\
    --ploudrli https://ploudrli-test.example \\
    --keycloak https://keycloak-test.example:19443 \\
{FIXTURE_FLAGS}

The fixture JSON needs "did" and "text" containing the marker, the FID, and a
synthetic phrase (TESTDATEN, synthetisch, synthetic, or KEINE ECHTEN). The
credentials file is one line, mode 600, outside the checkout and the evidence
directory. Without --operator-write the browser logs in, browses, and cancels,
then stops before any save.
"""


def parser() -> argparse.ArgumentParser:
    tool = argparse.ArgumentParser(
        description=(
            "Synthetic Ploudrli to OpenCloud export check. "
            "Writes only with --operator-write. No retries."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=EXAMPLE,
    )
    tool.add_argument("--upstream", required=True, choices=("staged", "local"))
    tool.add_argument("--ploudrli", required=True, help="explicit test Ploudrli https origin")
    tool.add_argument("--keycloak", required=True, help="explicit test Keycloak https origin")
    tool.add_argument("--user", required=True, help="exact synthetic test user, e.g. p-sozialarbeit")
    tool.add_argument("--did", required=True, help="dictation id of the synthetic document")
    tool.add_argument("--fid", required=True, help="case id that must be visible, e.g. 00004201")
    tool.add_argument("--synthetic-marker", required=True, help="phrase the test document must show")
    tool.add_argument("--fixture", required=True, type=Path, help="JSON source of the synthetic document")
    tool.add_argument(
        "--clinic-path",
        required=True,
        help="slash path in the shared Klinik tree, e.g. Klinik/Faelle/00142/Verlauf/Berichte",
    )
    tool.add_argument("--personal-label", required=True, help='personal root label, e.g. "Test p-sozialarbeit"')
    tool.add_argument("--credentials-file", required=True, type=Path, help="private one-line password file for --user")
    tool.add_argument("--evidence-dir", required=True, type=Path, help="directory for this run's receipt and screenshots")
    tool.add_argument("--operator-write", action="store_true", help="deliberately save Markdown and Word")
    tool.add_argument("--local-upstream", help="loopback host:port used only with --upstream local")
    tool.add_argument("--trust-spki", action="append", default=[], help="SPKI pin, only with --upstream local")
    tool.add_argument("--chromium", type=Path, help="optional Chromium binary; otherwise Playwright's Chromium")
    return tool


def bare_origin(url: str) -> str:
    parts = urlsplit(url)
    host = (parts.hostname or "").lower().rstrip(".")
    if parts.scheme != "https" or not host:
        return ""
    if parts.port and parts.port != 443:
        return f"https://{host}:{parts.port}"
    return f"https://{host}"


def same_origin(url: str, origin: str) -> bool:
    parts = urlsplit(url)
    if parts.username or parts.password:
        return False
    return bare_origin(url) == origin


def https_origin_error(url: str, label: str) -> str:
    parts = urlsplit(url.strip())
    if parts.username or parts.password:
        return f"{label} must not carry credentials"
    if parts.scheme != "https" or not parts.hostname:
        return f"{label} must be an https origin"
    if parts.query or parts.fragment or (parts.path not in ("", "/")):
        return f"{label} must be an origin without a path or query"
    if bare_origin(url) == bare_origin(OPENCLOUD):
        return f"{label} must not be the OpenCloud instance"
    return ""


def path_segments(value: str) -> list[str] | None:
    parts = value.split("/")
    for part in parts:
        if not part or part in {".", ".."} or len(part) > 80:
            return None
        if any(ord(char) < 32 or char in "/\\" for char in part):
            return None
    return parts


def label_error(value: str) -> str:
    if not value or len(value) > 80 or any(ord(char) < 32 or char in "/\\" for char in value):
        return "personal label must be one visible folder name"
    return ""


def repo_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".git").exists():
            return parent
    return here.parents[2]


def is_inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def loopback_upstream(value: str) -> str:
    host, sep, port_text = value.rpartition(":")
    if not sep or host not in LOOPBACK:
        return ""
    try:
        port = int(port_text)
    except ValueError:
        return ""
    if not 1 <= port <= 65535:
        return ""
    return f"{host}:{port}"


def chromium_args(upstream: str, ploudrli: str, local_upstream: str, pins: list[str]) -> list[str]:
    """Browser flags for one run. Never turns TLS off globally.

    shortcut: an SPKI pin is accepted only for --upstream local, replace it when the
    local test certificate is in the operator trust store.
    """
    if upstream != "local":
        return []
    parts = urlsplit(ploudrli)
    mapped = f"--host-resolver-rules=MAP {parts.hostname}:{parts.port or 443} {local_upstream}"
    args = [mapped]
    if pins:
        args.append("--ignore-certificate-errors-spki-list=" + ",".join(pins))
    return args


def tls_environment_error() -> str:
    if os.environ.get("NODE_TLS_REJECT_UNAUTHORIZED") == "0":
        return "NODE_TLS_REJECT_UNAUTHORIZED=0 disables TLS; unset it"
    if os.environ.get("PYTHONHTTPSVERIFY") == "0":
        return "PYTHONHTTPSVERIFY=0 disables TLS; unset it"
    return ""


def collect_errors(args: argparse.Namespace) -> list[str]:
    errors: list[str] = []
    if message := tls_environment_error():
        errors.append(message)
    for label, value in (("--ploudrli", args.ploudrli), ("--keycloak", args.keycloak)):
        if message := https_origin_error(value, label):
            errors.append(message)
    if not errors and bare_origin(args.ploudrli) == bare_origin(args.keycloak):
        errors.append("Ploudrli and Keycloak must be different origins")
    if not USER_RE.fullmatch(args.user):
        errors.append("--user must be one synthetic p- account, such as p-sozialarbeit")
    if not DID_RE.fullmatch(args.did):
        errors.append("--did must be a lowercase uuid")
    if not args.fid or not args.fid.isprintable() or len(args.fid) > 128:
        errors.append("--fid must be a non-empty visible string of at most 128 characters")
    marker = args.synthetic_marker.strip()
    if not 8 <= len(marker) <= 120 or any(ord(char) < 32 for char in marker):
        errors.append("--synthetic-marker must be 8 to 120 visible characters")
    if path_segments(args.clinic_path) is None:
        errors.append("--clinic-path must contain non-empty folder names")
    if message := label_error(args.personal_label):
        errors.append(message)
    if args.upstream == "local":
        if not loopback_upstream(args.local_upstream or ""):
            errors.append("--upstream local requires --local-upstream 127.0.0.1:PORT or localhost:PORT")
    elif args.local_upstream or args.trust_spki:
        errors.append("--local-upstream and --trust-spki are only valid with --upstream local")
    for pin in args.trust_spki:
        if not SPKI_RE.fullmatch(pin):
            errors.append("--trust-spki must be one standard base64 SHA-256 SPKI pin")
    root = repo_root()
    credential = args.credentials_file
    evidence = args.evidence_dir
    fixture = args.fixture
    if is_inside(credential, root):
        errors.append("credentials file must stay outside the checkout")
    if is_inside(evidence, root):
        errors.append("evidence directory must stay outside the checkout")
    try:
        if credential.resolve() == fixture.resolve():
            errors.append("fixture and credentials file must be different files")
        if is_inside(credential, evidence):
            errors.append("credentials file must not live inside the evidence directory")
    except OSError:
        errors.append("credentials, fixture, or evidence path is not usable")
    errors.extend(private_file_errors(credential))
    if args.chromium is not None and not args.chromium.is_file():
        errors.append("--chromium must be an existing binary")
    if not fixture.is_file():
        errors.append("fixture file is missing")
    return errors


def private_file_errors(path: Path) -> list[str]:
    try:
        info = path.lstat()
    except OSError:
        return ["credentials file is missing"]
    if stat.S_ISLNK(info.st_mode):
        return ["credentials file must not be a symlink"]
    if not stat.S_ISREG(info.st_mode):
        return ["credentials file must be a regular file"]
    if info.st_mode & 0o077:
        return ["credentials file must not be readable by group or others (mode 600)"]
    if info.st_size > 1024:
        return ["credentials file is too large"]
    return []


def fid_pattern(fid: str) -> re.Pattern[str]:
    return re.compile(r"(?<![\w-])" + re.escape(fid) + r"(?![\w-])")


def confirm_fixture(path: Path, did: str, fid: str, marker: str) -> dict[str, str | int]:
    info = path.stat()
    if info.st_size > 65536:
        raise ValueError("fixture is larger than 65536 bytes")
    raw = path.read_bytes()
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("fixture must be a UTF-8 JSON object") from exc
    if not isinstance(data, dict):
        raise ValueError("fixture must be a JSON object")
    text = data.get("text")
    if data.get("did") != did:
        raise ValueError("fixture did does not match --did")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("fixture text is missing")
    if ("fid" in data and data["fid"] != fid) or not fid_pattern(fid).search(text):
        raise ValueError("fixture text does not contain the FID")
    if marker not in text:
        raise ValueError("fixture text does not contain the synthetic marker")
    if not SYNTHETIC_RE.search(text):
        raise ValueError("fixture text has no synthetic test phrase")
    info = {
        "name": path.name,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "did": did,
        "fid": fid,
    }
    if "local_user" in data:
        if type(data["local_user"]) is not int or data["local_user"] < 1:
            raise ValueError("fixture local_user must be a positive local user id")
        info["local_user"] = data["local_user"]
    return info


def cloud_file_url(url: str) -> str:
    parts = urlsplit(url)
    host = (parts.hostname or "").lower().rstrip(".")
    if parts.scheme != "https" or host != urlsplit(OPENCLOUD).hostname:
        raise AssertionError("open url is not the fixed OpenCloud instance")
    if parts.username or parts.password or parts.query or parts.fragment or parts.port not in (None, 443):
        raise AssertionError("open url carries auth material or a non-default port")
    if not parts.path.startswith("/f/"):
        raise AssertionError("open url is not a file link")
    return urlunsplit(("https", parts.netloc, parts.path, "", ""))


def safe_detail(stage: str, exc: BaseException) -> str:
    if any(part in stage for part in ("login", "consent", "credential")):
        return ""
    line = str(exc).splitlines()[0] if str(exc) else ""
    if AUTH_RE.search(line) or any(word in line.lower() for word in SECRET_WORDS):
        return ""

    def hide(match: re.Match[str]) -> str:
        parts = urlsplit(match.group(0))
        if parts.username or parts.password or parts.query or AUTH_RE.search(match.group(0)):
            return "[url]"
        return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))

    return re.sub(r"https?://\S+", hide, line)[:180]


def read_secret(path: Path) -> str:
    flags = os.O_RDONLY
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    if nofollow:
        flags |= nofollow
    elif path.is_symlink():
        raise AssertionError("credentials file must not be a symlink")
    fd = os.open(path, flags)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077 or info.st_size > 1024:
            raise AssertionError("credentials file is not a private regular file")
        raw = os.read(fd, 1024)
    finally:
        os.close(fd)
    try:
        secret = raw.decode("utf-8").strip()
    except UnicodeError as exc:
        raise AssertionError("credentials file must be text") from exc
    if not secret or any(char in secret for char in "\r\n\x00"):
        raise AssertionError("credentials file must be a single line")
    return secret


def write_evidence(directory: Path, result: dict) -> None:
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    lowered = text.lower()
    if any(word in lowered for word in SECRET_WORDS) or AUTH_RE.search(text):
        text = json.dumps(
            {
                "status": "failed",
                "failed_stage": result.get("failed_stage") or "evidence",
                "exception": "EvidenceRefused",
                "safe_detail": "",
                "retries": 0,
                "instance": OPENCLOUD,
            },
            indent=2,
        ) + "\n"
    temporary = directory / ".evidence.json.tmp"
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(directory / "evidence.json")
