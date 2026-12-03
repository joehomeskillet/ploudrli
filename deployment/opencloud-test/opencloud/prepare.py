"""Prepare protected OpenCloud inputs from the synthetic AD and Keycloak packages."""
import os
from pathlib import Path
import tempfile


def install_file(target, data, uid, mode):
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(data)
            out.flush()
            os.fchmod(out.fileno(), mode)
            os.fchown(out.fileno(), uid, uid)
            os.replace(tmp, target)
        finally:
            tmp.unlink(missing_ok=True)


def main():
    root = Path(os.environ.get("OC_TEST_ROOT", "/var/lib/ploudrli-oc-test"))
    directory = root / "opencloud"
    directory.mkdir(mode=0o700, exist_ok=True)
    pem = (Path("/etc/ssl/certs/ca-certificates.crt").read_bytes()
           + b"\n" + (root / "trust/keycloak-ca.crt").read_bytes())
    password = (root / "secrets/ldap-opencloud.password").read_bytes().strip()
    if not password or b"\n" in password:
        raise ValueError("One synthetic AD bind credential required")
    if not (root / "trust/ad-ca.crt").is_file():
        raise ValueError("AD trust anchor required")
    install_file(directory / "ldap-bind", password + b"\n", 1000, 0o400)
    install_file(directory / "trust.pem", pem, 0, 0o444)


if __name__ == "__main__":
    main()
