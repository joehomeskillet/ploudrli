"""Install a single test route into the existing host Caddy after drift/validation checks."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.request import urlopen

BASE = Path("/etc/caddy/Caddyfile")
HERE = Path(__file__).resolve().parent


def configuration(path):
    result = subprocess.run(["caddy", "adapt", "--config", str(path), "--adapter", "caddyfile"],
                            capture_output=True, check=True)
    return json.loads(result.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("route", choices=["identity", "public-identity", "opencloud"])
    parser.add_argument("--remove", action="store_true")
    args = parser.parse_args()
    route = BASE.parent / f"ploudrli-oc-test-{args.route}.caddy"
    source = (HERE / (args.route + ".caddy")).read_bytes()
    if route.exists() and (route.is_symlink() or route.read_bytes() != source):
        raise SystemExit("Existing route differs; refusing to replace it")
    current = BASE.read_bytes()
    line = f"import {route}\n".encode()
    with urlopen("http://127.0.0.1:2019/config/", timeout=5) as response:
        if configuration(BASE) != json.load(response):
            raise SystemExit("Live Caddy and disk differ. No route changed.")
    if not args.remove and line in current.splitlines(keepends=True):
        print(f"{args.route}: already installed")
        return
    if args.remove and line not in current.splitlines(keepends=True):
        print(f"{args.route}: already absent")
        return
    if not args.remove and not route.exists():
        with route.open("xb") as out:
            out.write(source)
        route.chmod(0o644)
    new = (b"".join(row for row in current.splitlines(keepends=True) if row != line)
           if args.remove else current.rstrip(b"\n") + b"\n" + line)
    with tempfile.TemporaryDirectory(dir=BASE.parent) as td:
        temp = Path(td) / "Caddyfile"
        backup = Path(td) / "backup"
        shutil.copy2(BASE, backup)
        shutil.copy2(BASE, temp)
        temp.write_bytes(new)
        subprocess.run(["caddy", "validate", "--config", str(temp), "--adapter", "caddyfile"],
                       capture_output=True, check=True)
        if current != BASE.read_bytes():
            raise SystemExit("Caddyfile changed concurrently")
        os.replace(temp, BASE)
        result = subprocess.run(["systemctl", "reload", "caddy"], capture_output=True)
        if result.returncode:
            os.replace(backup, BASE)
            raise SystemExit("Caddy reload failed; previous configuration restored")
    if args.remove:
        route.unlink()
    print(f"{args.route}: existing Caddy reloaded")


if __name__ == "__main__":
    main()
