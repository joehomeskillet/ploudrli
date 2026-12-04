"""Upstream UI lockdown (v8-06): no entry whose backing route the route policy disables.

The account and admin pages render no tab, link or panel for a feature that
src/clinic/route_policy.py lists under DISABLED. The hidden entries are declared here as
(page, feature, markers); the test derives the policy side from ROUTE_POLICY, so an entry
cannot name a feature the policy no longer disables. Both shells are unconditional.
The real application renders the real templates in a child process (throwaway SQLite
database, synthetic users, no patient data); no browser is needed.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from src.clinic import route_policy

ROOT = Path(__file__).resolve().parents[2]

# page -> hidden entry -> (route_policy feature, markers that must be absent in clinic mode)
HIDDEN = {
    "/account": {
        "Prompts tab": ("generative_summary", ['id="tab-prompts"', 'id="content-prompts"']),
        "Speakers tab": ("speaker_identification", ['id="tab-speakers"', 'id="content-speakers"']),
        "API tokens tab": ("/api/tokens", ['id="tab-tokens"', 'id="content-tokens"']),
    },
    "/admin": {
        "Default prompts tab": ("generative_summary", ["activeTab = 'prompts'", "activeTab !== 'prompts'"]),
        "Groups tab": ("/api/admin/groups", ["activeTab = 'groups'", "activeTab !== 'groups'"]),
    },
}

RENDER = r'''
import json, sys
from src.app import app, db
from src.init_db import initialize_database
from src.models import User

with app.app_context():
    initialize_database(app)
    admin = User(username="v806a", email="v806a@local.test", password="x", is_admin=True)
    db.session.add(admin); db.session.commit()
    uid = admin.id
out = {}
for path in ("/account", "/admin"):
    client = app.test_client()
    with client.session_transaction() as s:
        s["_user_id"] = str(uid); s["_fresh"] = True
    resp = client.get(path)
    out[path] = [resp.status_code, resp.get_data(as_text=True)]
sys.stdout.write("BODY:" + json.dumps(out))
'''


def _render(tmp_path: Path, clinic: bool) -> dict:
    env = {**os.environ, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'v806.db'}",
           "UPLOAD_FOLDER": str(tmp_path / "uploads"), "RATELIMIT_ENABLED": "false",
           "DISABLE_VOICE_EMBEDDING_CHECK": "true", "ENABLE_AUTO_PROCESSING": "false"}
    env.pop("CLINIC_MODE", None)
    if clinic:
        env["CLINIC_MODE"] = "1"
    done = subprocess.run([sys.executable, "-c", RENDER], cwd=ROOT, env=env, capture_output=True, text=True, timeout=300)
    assert "BODY:" in done.stdout, done.stderr[-3000:]
    pages = json.loads(done.stdout.split("BODY:", 1)[1])
    for path, (status, _) in pages.items():
        assert status == 200, (path, status)
    return {path: body for path, (_, body) in pages.items()}


@pytest.fixture(scope="module")
def clinic_pages(tmp_path_factory):
    return _render(tmp_path_factory.mktemp("v806on"), True)


@pytest.fixture(scope="module")
def upstream_pages(tmp_path_factory):
    return _render(tmp_path_factory.mktemp("v806off"), False)


def _entries():
    return [(page, entry, feature, markers) for page, items in HIDDEN.items()
            for entry, (feature, markers) in items.items()]


@pytest.mark.parametrize("page,entry,feature,markers", _entries(), ids=lambda v: v if isinstance(v, str) else None)
def test_hidden_entry_has_no_active_backing_route(page, entry, feature, markers):
    if feature.startswith("/"):
        from src.app import app

        assert not any(rule.rule == feature or rule.rule.startswith(feature + "/")
                       for rule in app.url_map.iter_rules()), entry
        return
    backing = [name for name, rule in route_policy.ROUTE_POLICY.items()
               if rule.kind == route_policy.DISABLED and rule.feature == feature]
    assert backing, f"{entry}: route_policy disables no route for feature {feature}"


@pytest.mark.parametrize("page,entry,feature,markers", _entries(), ids=lambda v: v if isinstance(v, str) else None)
def test_clinic_mode_renders_no_disabled_entry(clinic_pages, page, entry, feature, markers):
    for marker in markers:
        assert marker not in clinic_pages[page], f"{page}: {entry} still rendered ({marker})"


@pytest.mark.parametrize("page,entry,feature,markers", _entries(), ids=lambda v: v if isinstance(v, str) else None)
def test_shells_render_no_disabled_entry_without_mode_flag(upstream_pages, page, entry, feature, markers):
    for marker in markers:
        assert marker not in upstream_pages[page], (page, entry, marker)


def test_webhooks_tab_is_absent_with_clinic_on_and_off(clinic_pages, upstream_pages):
    for pages in (clinic_pages, upstream_pages):
        body = pages["/account"]
        for marker in ('id="tab-webhooks"', 'id="content-webhooks"', "account-webhooks.js"):
            assert marker not in body, marker


def test_vector_store_tab_is_absent_with_clinic_on_and_off(clinic_pages, upstream_pages):
    for pages in (clinic_pages, upstream_pages):
        for marker in ("activeTab = 'vectorstore'", "activeTab !== 'vectorstore'"):
            assert marker not in pages["/admin"], marker


def test_clinic_mode_keeps_the_functional_entries(clinic_pages, upstream_pages):
    for pages in (clinic_pages, upstream_pages):
        for marker in ('id="tab-account"', 'id="tab-preferences"',
                       'id="tab-about"', 'v8-focus', 'data-recorder-only-hint'):
            assert marker in pages["/account"], marker
        for slug in ("statistik", "einstellungen", "audit"):
            assert pages["/admin"].count(f'href="#/system/{slug}"') == 1, slug
        assert 'id="clinic-admin-root"' in pages["/admin"]


def test_account_has_no_speakr_organize_or_template_tabs(clinic_pages, upstream_pages):
    # ACC-03 (Q-F1): the Speakr "Tags & folders" and "Templates" tabs, their panels, their
    # inline JS and their scripts are gone; /account keeps Account, Preferences and About.
    for pages in (clinic_pages, upstream_pages):
        body = pages["/account"]
        for absent in ('id="tab-organize"', 'id="tab-templates"', 'id="content-organize"',
                       'id="content-templates"', 'id="tagModal"', 'id="folderModal"',
                       "js/folder-tree.js", "js/organizer-modals.js", "function loadTemplates(", "function loadTags("):
            assert absent not in body, absent
        assert body.count('class="tab is-active"') + body.count('class="tab"') == 3


def test_account_offers_the_ploudrli_source_and_keeps_the_speakr_attribution(clinic_pages, upstream_pages):
    # ACC-01: AGPL-3.0 §13 source offer, Speakr attribution, no Speakr branding or upstream
    # placeholders, no AI-token usage row.
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    for pages in (clinic_pages, upstream_pages):
        body = pages["/account"]
        for absent in ("Speakr v", "Speakr ${data.version}", "Acme", "Software Engineer", "KI-Tokens",
                       "account.aiTokensMonth", "account.companyPlaceholder",
                       "account.jobTitlePlaceholder", "hub.docker.com", "murtaza-nasir.github.io"):
            assert absent not in body, absent
        for present in (f'id="about-source-link" href="https://github.com/joehomeskillet/ploudrli/tree/{commit}"',
                        'id="about-handbook-link" href="https://joehomeskillet.github.io/ploudrli/de/"',
                        'href="https://github.com/murtaza-nasir/speakr"', "Version 0.11.1", "AGPL-3.0",
                        "Ploudrli ${data.version}"):
            assert present in body, present


def test_both_pages_mount_the_desktop_hint_without_the_flag(upstream_pages):
    for path in ("/admin", "/account"):
        assert "/static/js/clinic/recorder-only.js" in upstream_pages[path]


def test_clinic_pages_mount_one_app_with_reachable_grants_and_rules():
    # One API client and one Vue app serve each administration page.
    for name in ("admin.html", "group-admin.html"):
        src = (ROOT / "templates" / name).read_text(encoding="utf-8")
        assert src.count("createClinicApiClient()") == 1, name
        assert src.count("createApp(Root)") == 1, name
        assert "ClinicRegexHost" in src, name
        if name == "group-admin.html":
            assert "ClinicGrantsHost" in src
        else:
            assert "clinic-users-view" in src
            users_view = (ROOT / "static/js/clinic/compose-users.js").read_text(encoding="utf-8")
            assert "createGrantsComponent" in users_view and "Fachrechte" in users_view
        assert "admin-clinic-tab.js" not in src, name
