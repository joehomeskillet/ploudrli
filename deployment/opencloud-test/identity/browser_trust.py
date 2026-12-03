"""Launch test Chromium with its own NSS store inside a private mount namespace."""
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from playwright.sync_api import sync_playwright


@contextmanager
def trusted_browser(certificate):
    certutil = shutil.which("certutil") or "/var/lib/ploudrli-oc-test/tools/nss/usr/bin/certutil"
    existing = Path.home() / ".pki/nssdb"
    if not existing.is_dir():
        raise RuntimeError("Missing Chromium NSS mount point")
    # Do not change the operator's browser trust database or host mount table.
    os.unshare(os.CLONE_NEWNS)
    subprocess.run(["mount", "--make-rprivate", "/"], check=True)
    with tempfile.TemporaryDirectory() as tmp:
        store = "sql:" + tmp
        subprocess.run([certutil, "-N", "-d", store, "--empty-password"], check=True)
        subprocess.run([certutil, "-A", "-d", store, "-n", "Ploudrli Test CA",
                        "-t", "C,,", "-i", certificate], check=True)
        subprocess.run(["mount", "--bind", tmp, str(existing)], check=True)
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True)
                try:
                    yield browser
                finally:
                    browser.close()
        finally:
            subprocess.run(["umount", str(existing)], check=True)
