"""Start the persistent test identity provider. Re-running preserves users and secrets."""
from pathlib import Path
import subprocess
import sys
import time

import requests

from configure_realm import ADMIN_CA, ADMIN_ORIGIN, SECRETS, STATE

HERE = Path(__file__).resolve().parent


def run(*args):
    subprocess.run(args, cwd=HERE, check=True)


def main():
    if not (STATE / "trust/ad-ca.crt").is_file() or not Path(ADMIN_CA).is_file():
        raise SystemExit("Install the test AD CA and the Caddy test CA before starting Keycloak.")
    run(sys.executable, "init_secrets.py")
    base = ["docker", "compose", "--env-file", str(SECRETS / "identity.env")]
    run(*base, "config", "--quiet")
    run(*base, "up", "-d")
    run(sys.executable, "caddy_route.py", "identity")
    run(sys.executable, "caddy_route.py", "public-identity")
    deadline = time.monotonic() + 150
    session = requests.Session()
    session.trust_env = False
    while time.monotonic() < deadline:
        try:
            response = session.get(ADMIN_ORIGIN + "/realms/master/.well-known/openid-configuration",
                                   verify=ADMIN_CA, timeout=5)
            if response.status_code == 200:
                break
        except requests.ConnectionError:
            pass
        time.sleep(2)
    else:
        raise SystemExit("Keycloak did not become ready within 150 seconds")
    run(sys.executable, "configure_realm.py")


if __name__ == "__main__":
    main()
