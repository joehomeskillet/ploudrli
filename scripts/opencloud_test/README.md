# Synthetic OpenCloud export check

Operator script for one synthetic Ploudrli document. It logs in as the named test user, connects that user's own OpenCloud, browses and cancels without a transfer, then saves Markdown under the Klinik path and Word in the personal root. The same session opens both files. Markdown must show the FID. Each process picks a new `Ploudrli-<id>` name, writes `evidence.json` plus screenshots, and does not retry.

OpenCloud is fixed at `https://opelcoud.joelduss.xyz`. Pass the test Ploudrli origin and the test Keycloak origin yourself. `--upstream staged` uses normal TLS. `--upstream local` maps only that Ploudrli host to `127.0.0.1:PORT` or `localhost:PORT` inside this browser process. An SPKI pin is optional and only legal in local mode. The script refuses a global TLS switch.

Use the test operator's Python 3.10+ with Python Playwright, plus its compatible Chromium or `/usr/bin/chromium`. The browser must reach the local candidate, the test Keycloak issuer and OpenCloud. For normal staging TLS, install the public test CA in the browser trust store. The credentials file contains one password line and must be protected with mode 600 outside the checkout and evidence directory. The browser reads it only on the configured Keycloak origin. Screenshots start after login.

`--operator-write` is required for the two saves. Without it the run still performs login, consent, browse, and cancel, then exits 3 with `writes_withheld`. Exit 0 is a completed write. Exit 2 is a bad argument or fixture. Exit 1 is a failed browser step.

Use the JSON source declaration generated when the operator seeds the synthetic document in this candidate. The required fields are `did` and `text`. A declared `fid` must match the command-line value exactly. The text must contain the complete FID and a synthetic marker. Leading zeroes and prefixes are significant. The optional positive integer `local_user` binds the expected local Ploudrli identity for fixtures whose account name differs from the AD sign-in. For fixtures without that field the account name must equal the test login.

The following command reads the existing synthetic fixture on the test host, checks the account and records the actual complete desktop and mobile destination. It browses and cancels. Exit 3 is its expected result. The loopback port and public SPKI pins belong to the existing isolated candidate and Keycloak leaf certificates. Compare the current port and public certificates before repeating after a restart or certificate rotation.

```bash
rtk python3 scripts/opencloud_test/verify_product_export.py \
  --upstream local --local-upstream 127.0.0.1:43125 \
  --ploudrli https://speakr.joelduss.xyz --keycloak https://192.168.1.216:19443 \
  --trust-spki ARXR32sD+NXj2RxsvBEyizqqsnmN8JufrahE0t1qhPY= \
  --trust-spki i6qlxaULTneW9GCwDh5qEUAoalvAHXCvldNUbQhFu8w= \
  --chromium /usr/bin/chromium --user p-sozialarbeit \
  --did 0bc22757-6f50-41f7-a089-1970540d2ab5 --fid 00004201 \
  --fixture /tmp/ploudrli-prod-proof/source.json \
  --synthetic-marker 'KEINE ECHTEN PATIENTENDATEN' \
  --clinic-path Klinik/Faelle/00142/Verlauf/Berichte \
  --personal-label 'Test p-sozialarbeit' \
  --credentials-file /var/lib/ploudrli-oc-test/secrets/personas/p-sozialarbeit.password \
  --evidence-dir /tmp/ploudrli-export-readback
```

With explicit write approval, add `--operator-write` to the same command. The browser requires exactly one folder row with the requested visible label. Before each save it compares the full breadcrumb and the displayed destination, then records the observed segments under `confirmed_destinations`. A missing, ambiguous or incorrect destination stops the run before the save click.

Do not point the fixture or the credentials file at real patient records or a shared password. This script does not install browsers, change the app, or delete a previous upload. A failed save stays failed until an operator starts a new process.
