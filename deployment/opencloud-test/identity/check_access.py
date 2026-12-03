"""Exercise the same verified issuer from the host, the Ploudrli backend and Chromium."""
import json
import subprocess
from datetime import datetime, timezone
import requests

from playwright.sync_api import sync_playwright
from configure_realm import CA, ORIGIN, REALM

ISSUER = ORIGIN + "/realms/" + REALM
DISCOVERY = ISSUER + "/.well-known/openid-configuration"


def main():
    session = requests.Session()
    session.trust_env = False
    result = session.get(DISCOVERY, verify=CA, timeout=15)
    result.raise_for_status()
    if result.json()["issuer"] != ISSUER:
        raise RuntimeError("Host received an unexpected issuer")
    code = """
import json, ssl, sys, urllib.request
url = sys.argv[1] + '/.well-known/openid-configuration'
ctx = ssl.create_default_context()
with urllib.request.urlopen(url, context=ctx, timeout=12) as r:
    assert json.load(r)['issuer'] == sys.argv[1]
"""
    subprocess.run(["docker", "exec", "speakr-clinic-app-1", "python", "-c", code, ISSUER],
                   capture_output=True, check=True, timeout=30)
    with sync_playwright() as runner:
        browser = runner.chromium.launch(executable_path="/usr/bin/chromium")
        page = browser.new_page()
        response = page.goto(DISCOVERY, timeout=20000)
        if response.status != 200 or response.json()["issuer"] != ISSUER:
            raise RuntimeError("Browser discovery failed")
    print(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "issuer": ISSUER,
                      "host": "verified TLS and issuer", "ploudrliBackend": "verified with system CA",
                      "chromium": "verified TLS and issuer"}))


if __name__ == "__main__":
    main()
