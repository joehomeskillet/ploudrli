"""Run with the operator Python, Playwright and local Chromium; no network needed."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from playwright.sync_api import sync_playwright

from scripts.opencloud_test.product_export_inputs import confirm_fixture, fid_pattern
from scripts.opencloud_test.verify_product_export import browse_path


class ProofChecks(unittest.TestCase):
    def test_fid_identity_in_source_and_visible_text(self):
        self.assertFalse(fid_pattern("142").search("Fall 00142."))
        self.assertFalse(fid_pattern("0007").search("Fall FID-0007."))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source.json"
            for fid in ("142", "00142", "FID-0007"):
                data = {"did": "synthetic-id", "fid": fid, "text": f"TESTDATEN: Fall {fid}."}
                path.write_text(json.dumps(data))
                self.assertEqual(confirm_fixture(path, data["did"], fid, "TESTDATEN")["fid"], fid)
            with self.assertRaises(ValueError):
                confirm_fixture(path, "synthetic-id", "0007", "TESTDATEN")

    def test_browse_requires_exact_unique_name_and_full_observed_path(self):
        with sync_playwright() as runtime:
            browser = runtime.chromium.launch(executable_path=shutil.which("chromium"))
            page = browser.new_page()
            page.set_content(r"""
            <dialog open>
              <nav aria-label="Pfadnavigation"><button>Arbeitsbereiche</button></nav>
              <section aria-busy="false"><div class="oc-save-list">
                <button>00142-alt<br>Ordner</button><button>00142<br>Ordner</button>
              </div></section>
              <p data-testid="opencloud-path"></p>
            </dialog>
            <script>
              document.querySelector('.oc-save-list').onclick = event => {
                const part = event.target.innerText.split('\n')[0];
                const crumb = document.createElement('button');
                crumb.textContent = part;
                document.querySelector('nav').append(crumb);
                document.querySelector('p').textContent = part;
              };
            </script>""")
            dialog = page.locator("dialog")
            self.assertEqual(browse_path(dialog, ["00142"]), ["00142"])
            page.evaluate("""const list = document.querySelector('.oc-save-list');
                             list.append(list.lastElementChild.cloneNode(true));""")
            with self.assertRaisesRegex(AssertionError, "exactly one"):
                browse_path(dialog, ["00142"])
            page.evaluate("document.querySelector('.oc-save-list').lastElementChild.remove()")
            # The matching leaf is visible, but an unexpected ancestor from the previous step persists.
            with self.assertRaises(AssertionError):
                browse_path(dialog, ["00142"])
            browser.close()


if __name__ == "__main__":
    unittest.main()
