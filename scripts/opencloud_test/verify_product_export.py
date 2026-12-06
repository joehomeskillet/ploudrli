#!/usr/bin/env python3
"""Operator browser check for one synthetic export into the fixed OpenCloud.

Steps from the successful proof: test login, that user's own OpenCloud consent,
browse and cancel with no transfer, Markdown deep in the synthetic Klinik tree,
and Word in the personal root. The same session opens each file. No write retry.

OpenCloud is always https://opelcoud.joelduss.xyz. Staged runs use normal TLS.
A local upstream is an explicit loopback map for this browser process only.
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.opencloud_test.product_export_inputs import (
    OPENCLOUD, bare_origin, chromium_args, cloud_file_url, collect_errors, confirm_fixture,
    fid_pattern, parser, path_segments, read_secret, safe_detail, same_origin, write_evidence,
)


def submit_credentials(page, job: argparse.Namespace) -> None:
    """Send the password only after the page is the configured IdP."""
    page.wait_for_url(lambda url: same_origin(url, job.keycloak), timeout=20000)
    frame = page.main_frame
    if not same_origin(frame.url, job.keycloak):
        raise AssertionError("unexpected login origin")
    username = frame.locator("#username")
    username.wait_for(state="visible", timeout=15000)
    if not same_origin(frame.url, job.keycloak):
        raise AssertionError("unexpected login origin")
    secret = read_secret(job.credentials_file)
    try:
        username.fill(job.user)
        frame.locator("#password").fill(secret)
        frame.locator("#kc-login").click()
    finally:
        secret = ""


def finish_consent(context, page, dialog, job: argparse.Namespace) -> None:
    from playwright.sync_api import expect

    authorize = dialog.get_by_role("button", name="Persönliches Konto verbinden")
    listing = dialog.locator(".oc-save-list button").first
    expect(authorize.or_(listing)).to_be_visible(timeout=10000)
    if not authorize.is_visible():
        return
    with context.expect_page(timeout=10000) as opened:
        authorize.click()
    popup = opened.value
    submitted = False
    accepted = False
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if popup.is_closed():
            return
        if same_origin(popup.url, job.keycloak) and popup.main_frame.locator("#username").is_visible():
            if not submitted:
                submit_credentials(popup, job)
                submitted = True
        elif same_origin(popup.url, job.keycloak) and not accepted:
            yes = popup.locator('button[name="accept"], input[name="accept"]')
            if yes.count() and yes.first.is_visible():
                yes.first.click()
                accepted = True
        page.wait_for_timeout(250)
    raise AssertionError("consent did not finish")


def observed_path(dialog, expected: list[str]) -> list[str]:
    """Read the visible destination from opencloud-path (current dialog has no crumb nav)."""
    from playwright.sync_api import expect

    expect(dialog.locator("section[aria-busy]")).to_have_attribute("aria-busy", "false")
    path = dialog.get_by_test_id("opencloud-path")
    wanted = " / ".join(expected) if expected else "Arbeitsbereiche"
    expect(path).to_have_text(wanted, use_inner_text=True)
    text = path.inner_text().strip()
    parts = [] if text == "Arbeitsbereiche" else [part.strip() for part in text.split(" / ")]
    if parts != expected:
        raise AssertionError("Displayed path differs from the selected destination")
    return parts


def click_unique_row(dialog, label: str) -> None:
    from playwright.sync_api import expect

    rows = dialog.locator(".oc-save-list button")
    expect(rows.first).to_be_visible(timeout=12000)
    indexes = [i for i, value in enumerate(rows.all_inner_texts())
               if value.splitlines()[:1] == [label]]
    if len(indexes) != 1:
        raise AssertionError("Expected exactly one visible entry named " + label)
    rows.nth(indexes[0]).click()


def browse_path(dialog, labels: list[str]) -> list[str]:
    parts = []
    for label in labels:
        click_unique_row(dialog, label)
        parts = observed_path(dialog, [*parts, label])
    return parts


def drive(job: argparse.Namespace, meta: dict[str, str | int], run_id: str) -> int:
    from playwright.sync_api import expect, sync_playwright

    clinic = path_segments(job.clinic_path) or []
    evidence = job.evidence_dir / run_id
    evidence.mkdir(parents=True)
    stage = "start"
    traffic: list[str] = []
    result: dict = {
        "at": datetime.now(timezone.utc).isoformat(),
        "status": "running",
        "retries": 0,
        "instance": OPENCLOUD,
        "upstream": job.upstream,
        "ploudrli": bare_origin(job.ploudrli),
        "keycloak": bare_origin(job.keycloak),
        "account": job.user,
        "account_confirmed": False,
        "operator_write": bool(job.operator_write),
        "did": job.did,
        "fid": job.fid,
        "fixture": meta,
        "checks": [],
        "files": [],
        "screenshots": [],
        "navigations": [],
        "targets": [],
    }

    def note(name: str) -> None:
        result["checks"].append(name)
        write_evidence(evidence, result)

    def shoot(target, filename: str) -> None:
        target.screenshot(path=str(evidence / filename))
        result["screenshots"].append(filename)
        write_evidence(evidence, result)

    try:
        launch = chromium_args(job.upstream, bare_origin(job.ploudrli), job.local_upstream or "", job.trust_spki)
        if any(item == "--ignore-certificate-errors" for item in launch):
            raise AssertionError("refusing a global TLS bypass")
        with sync_playwright() as playwright:
            if job.chromium is None:
                browser = playwright.chromium.launch(headless=True, args=launch)
            else:
                browser = playwright.chromium.launch(
                    headless=True, args=launch, executable_path=str(job.chromium))
            context = browser.new_context(
                viewport={"width": 1440, "height": 1000},
                service_workers="block",
                ignore_https_errors=False,
            )
            context.set_default_timeout(15000)
            context.grant_permissions(["local-network-access"], origin=bare_origin(job.ploudrli))
            context.grant_permissions(["local-network-access"], origin=bare_origin(OPENCLOUD))
            page = context.new_page()

            def observe(request) -> None:
                if is_export_response(request.url, request.method):
                    traffic.append("confirmed_save")

            def remember(response) -> None:
                where = urlsplit(response.url)
                host = (where.hostname or "").lower()
                watched = {
                    (urlsplit(job.ploudrli).hostname or "").lower(),
                    (urlsplit(job.keycloak).hostname or "").lower(),
                    (urlsplit(OPENCLOUD).hostname or "").lower(),
                }
                if not response.request.is_navigation_request() or host not in watched:
                    return
                if where.username or where.password:
                    return
                result["navigations"].append([host, where.path, response.status])

            context.on("request", observe)
            context.on("response", remember)
            stage = "login"
            page.goto(bare_origin(job.ploudrli) + "/login")
            page.locator('form[action$="/oidc/keycloak/login"] button').click()
            submit_credentials(page, job)
            page.wait_for_url(lambda url: same_origin(url, bare_origin(job.ploudrli)), timeout=20000)
            stage = "account"
            page.goto(bare_origin(job.ploudrli) + "/account")
            seen = page.locator("#account-username").inner_text(timeout=15000).strip()
            if "local_user" in meta:
                profile = page.evaluate("""async () => {
                    const response = await fetch('/api/v1/users/me', {redirect: 'error'});
                    if (!response.ok) return {status: response.status};
                    const {id, username} = await response.json();
                    return {id, username, status: response.status};
                }""")
                if profile["status"] != 200:
                    raise AssertionError(f"Local account readback returned HTTP {profile['status']}")
                if profile["id"] != meta["local_user"] or seen != profile["username"]:
                    raise AssertionError("Signed login does not match the linked local fixture account")
                result["confirmed_local_user"] = profile["id"]
            elif seen != job.user:
                raise AssertionError("Account differs from the requested test user")
            result["account_confirmed"] = True
            note("exact_test_user")
            stage = "document"
            page.goto(bare_origin(job.ploudrli) + "/#/aufnahmen")
            page.locator(f'[data-testid="open-link"][data-id="{job.did}"]').click(timeout=15000)
            page.get_by_test_id("clinic-dictation-link-detail").filter(visible=True).click(timeout=15000)
            card = page.get_by_test_id("dictation-document")
            expect(card).to_contain_text(fid_pattern(job.fid))
            expect(card).to_contain_text(job.synthetic_marker.strip())
            note("synthetic_document_confirmed")
            stage = "consent"
            card.get_by_role("button", name=re.compile("In OpenCloud speichern")).click()
            dialog = page.get_by_test_id("opencloud-dialog").filter(visible=True)
            finish_consent(context, page, dialog, job)
            targets = dialog.locator(".oc-save-list button")
            expect(targets.first).to_be_visible(timeout=25000)
            labels = [item.splitlines()[0].strip() for item in targets.all_inner_texts()]
            result["targets"] = labels
            if job.personal_label not in labels or clinic[0] not in labels:
                raise AssertionError("expected Klinik and personal roots are not both listed")
            shoot(dialog, "targets.png")
            note("own_opencloud_consent")
            stage = "browse_cancel"
            before = len(traffic)
            result["desktop_browse_target"] = browse_path(dialog, clinic)
            # Current dialog: one «Zurück» goes up one level; re-enter the leaf, then cancel.
            dialog.get_by_role("button", name="Zurück", exact=True).click()
            observed_path(dialog, clinic[:-1])
            click_unique_row(dialog, clinic[-1])
            observed_path(dialog, clinic)
            dialog.get_by_role("button", name="Abbrechen").click()
            if len(traffic) != before:
                raise AssertionError("browse or cancel transferred a file")
            note("browse_cancel_zero_writes")
            if not job.operator_write:
                result["mobile_browse_target"] = browse_mobile(page, job, clinic, traffic, shoot, note)
                result["status"] = "writes_withheld"
                browser.close()
                publish(evidence, result)
                return 3
            stage = "md_save"
            save_and_open(page, card, clinic, "md", f"Ploudrli-{run_id}.md", job, traffic, result, note, shoot)
            stage = "docx_save"
            save_and_open(
                page, card, [job.personal_label], "docx", f"Ploudrli-{run_id}.docx", job, traffic, result, note, shoot
            )
            stage = "mobile"
            result["mobile_browse_target"] = browse_mobile(page, job, clinic, traffic, shoot, note)
            browser.close()
        result["status"] = "ok"
        publish(evidence, result)
        return 0
    except Exception as exc:
        result["status"] = "failed"
        result["failed_stage"] = stage
        result["exception"] = type(exc).__name__
        result["safe_detail"] = safe_detail(stage, exc)
        publish(evidence, result)
        return 1


def is_export_response(url: str, method: str) -> bool:
    return method == "POST" and urlsplit(url).path.rstrip("/").endswith("/opencloud")


def publish(directory: Path, result: dict) -> None:
    write_evidence(directory, result)
    print((directory / "evidence.json").read_text(encoding="utf-8"), end="")


def save_and_open(page, card, labels, fmt, name, job, traffic, result, note, shoot) -> None:
    before = len(traffic)
    card.get_by_role("button", name=re.compile("In OpenCloud speichern")).click()
    dialog = page.get_by_test_id("opencloud-dialog").filter(visible=True)
    browse_path(dialog, labels)
    dialog.get_by_test_id("opencloud-format").select_option(fmt)
    dialog.get_by_test_id("opencloud-filename").fill(name)
    if len(traffic) != before:
        raise AssertionError("transfer started before the save confirmation")
    observed = observed_path(dialog, labels)
    result.setdefault("confirmed_destinations", []).append({"name": name, "target": observed})
    note(f"{fmt}_destination_verified")
    with page.expect_response(
        lambda response: is_export_response(response.url, response.request.method),
        timeout=60000,
    ) as sent:
        dialog.get_by_test_id("opencloud-save").click()
    response = sent.value
    if response.status != 201:
        raise AssertionError(f"save status {response.status}")
    try:
        body = response.json()
    except Exception as exc:
        raise AssertionError("save response was not json") from exc
    if body.get("state") != "saved" or body.get("filename") != name:
        raise AssertionError("save receipt did not match this invocation")
    link = cloud_file_url(str(body.get("open_url") or ""))
    if len(traffic) != before + 1:
        raise AssertionError("save produced an unexpected extra transfer")
    result["files"].append({"name": name, "format": fmt, "target": observed, "open_url": link, "http_status": 201})
    note(f"{fmt}_explicit_save_201")
    with page.expect_popup() as tab:
        dialog.get_by_role("link", name="In OpenCloud öffnen").click()
    remote = tab.value
    remote.wait_for_url(lambda url: same_origin(url, bare_origin(OPENCLOUD)), timeout=30000)
    if fmt == "md":
        remote.get_by_text(fid_pattern(job.fid)).first.wait_for(timeout=25000)
        note("md_same_account_fid")
    else:
        remote.get_by_text(name, exact=False).first.wait_for(timeout=25000)
        note("docx_same_account")
    shoot(remote, f"opencloud-{fmt}.png")
    remote.close()
    # Header close control is labelled «Dialog schliessen»; footer uses exact «Schliessen».
    dialog.get_by_role("button", name="Schliessen", exact=True).click()


def browse_mobile(page, job, clinic, traffic, shoot, note) -> list[str]:
    from playwright.sync_api import expect

    before = len(traffic)
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(bare_origin(job.ploudrli) + "/#/aufnahme")
    page.get_by_role("button", name="Gespeichertes Dokument öffnen").click(timeout=15000)
    page.locator(f'[data-document-for="{job.did}"]').click()
    mobile_card = page.get_by_test_id("dictation-document").filter(visible=True)
    mobile_card.get_by_role("button", name=re.compile("In OpenCloud speichern")).click()
    dialog = page.get_by_test_id("opencloud-dialog").filter(visible=True)
    observed = browse_path(dialog, clinic)
    expect(dialog.get_by_test_id("opencloud-save")).to_be_visible()
    shoot(dialog, "mobile-folder.png")
    dialog.get_by_role("button", name="Abbrechen").click()
    if len(traffic) != before:
        raise AssertionError("mobile browse transferred a file")
    note("mobile_browse_cancel")
    return observed


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    errors = collect_errors(args)
    if errors:
        for item in errors:
            print(item, file=sys.stderr)
        return 2
    try:
        meta = confirm_fixture(args.fixture, args.did, args.fid, args.synthetic_marker.strip())
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    args.keycloak = bare_origin(args.keycloak)
    args.ploudrli = bare_origin(args.ploudrli)
    return drive(args, meta, uuid4().hex[:10])


if __name__ == "__main__":
    sys.exit(main())
