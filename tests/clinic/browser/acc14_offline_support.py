"""Managed offline profile of WP-ACC-14. The browser attestation is a synthetic ingress header, not mTLS."""
from __future__ import annotations

from playwright.sync_api import expect

import v8_browser_support as support
from acc14_browser_support import HOOK

PROXY_SECRET = "synthetic-ingress-fixture-" * 2
PASSPHRASE = "synthetic offline passphrase"
CAPABILITY = "/api/clinic/v1/offline-web/capability"
ATTESTED = {"x-clinic-client-cert-sha256": "a" * 64, "x-clinic-offline-proxy-secret": PROXY_SECRET}

HOOKS = r'''
import os
from time import time
from flask import jsonify, request
from src.clinic.config import dev_defaults
os.environ['CLINIC_PROFILE'] = 'staging'
os.environ['CLINIC_OFFLINE_TEST_PROXY_SECRET'] = 'synthetic-ingress-fixture-' * 2
with app.app_context():
    admin_id = User.query.filter_by(email=emails['admin']).one().id
    pools.allow(User.query.filter_by(email=emails['author']).one().id, 'own', actor_id=admin_id,
                actions=('export', 'audio_export'))
    dictation_id = ClinicDictation.query.one().id

def acc_grant():
    policy = dev_defaults()['web_client']
    policy.update(managed_offline_enabled=True, default_profile=request.args.get('profile', 'managed_web_online'))
    policy.pop('managed_offline_test_grant', None)
    if request.args.get('email'):
        user = User.query.filter_by(email=request.args['email']).one()
        policy['managed_offline_test_grant'] = dict(
            browser_id='a' * 64, account_version=user.get_id(), quota_bytes=1024 * 1024,
            version=int(request.args.get('version', 1)), expires_at=int(time()) + 600)
    return jsonify(ok=True)

def acc_revoke():
    user = User.query.filter_by(email=request.args['email']).one()
    user.session_version = (user.session_version or 0) + 1
    db.session.commit()
    return jsonify(ok=True)

def acc_facts():
    return jsonify(dictation_id=dictation_id, ids={u.email: str(u.id) for u in User.query},
                   recordings=[[r.id, r.user_id] for r in Recording.query.order_by(Recording.id)])

HOOKS = (('grant', acc_grant), ('revoke', acc_revoke), ('facts', acc_facts))
''' + HOOK

# Everything the origin keeps in this browser, plus the object types inside IndexedDB.
DUMP = """async () => {
    const out = {local: {...localStorage}, session: {...sessionStorage}, caches: [], idb: [], types: []};
    for (const name of await caches.keys()) {
        const cache = await caches.open(name);
        for (const r of await cache.keys()) out.caches.push([r.url, await (await cache.match(r)).text()]);
    }
    const done = (r) => new Promise((ok, no) => { r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
    const walk = (v) => { if (v && typeof v === 'object') {
        out.types.push(Object.prototype.toString.call(v)); Object.values(v).forEach(walk); } };
    for (const {name} of await indexedDB.databases()) {
        const db = await done(indexedDB.open(name));
        for (const store of db.objectStoreNames) {
            const keys = await done(db.transaction(store).objectStore(store).getAllKeys());
            const values = await done(db.transaction(store).objectStore(store).getAll());
            values.forEach(walk);
            keys.forEach((key, i) => out.idb.push({db: name, key, value: values[i]}));
        }
        db.close();
    }
    return out;
}"""

# The shipped crypto module against copied records, as someone holding a storage copy would use it.
DECRYPT = """async ({wrapped, record, key, passphrase, asUser, forge}) => {
    const {createOfflineCrypto} = await import('/static/js/clinic/offline-crypto-ui.js');
    const {createClinicApiClient} = await import('/static/js/clinic/api-client.js');
    const crypto = createOfflineCrypto({client: createClinicApiClient(), requireExpiry: true});
    if (!(await crypto.refreshAuthorization()).available) return {error: 'NO_GRANT'};
    const [, userId, profile, dictationId, sequence] = key.split('/');
    const who = {userId: asUser || userId, profile};
    try {
        await crypto.unlock(passphrase, forge ? {...wrapped, ...crypto.reference} : wrapped, who);
        const value = await crypto.decryptRecord({...who, dictationId, sequence: Number(sequence)}, record);
        return {title: value.title, audio: value.audio.slice(0, 5)};
    } catch (error) { return {error: error.code || error.name}; }
}"""


# A real stored original, so that an allowed export really delivers bytes (control of X4-005).
STORED_ORIGINAL = r'''    import io, wave
    from hashlib import sha256
    from pathlib import Path
    from src.clinic.startup import originals_root
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(bytes(128000))
    media, storage_key = buffer.getvalue(), "clinic/originals/v1/" + uuid.uuid4().hex
    stored = Path(originals_root(app), storage_key)
    stored.parent.mkdir(parents=True, exist_ok=True)
    stored.write_bytes(media)
    original = ClinicOriginal(dictation_id=dic.id, content_hash=sha256(media).hexdigest(), size_bytes=len(media),
                              storage_key=storage_key, receipt="stored", origin_ref="device:synthetic")
'''


def serve(tmp_path):
    start = support.SERVER.index('    original = ClinicOriginal(')
    end = support.SERVER.index('    db.session.add(original)')
    source = support.SERVER[:start] + STORED_ORIGINAL + support.SERVER[end:]
    return support.serve_app(tmp_path, source.replace("server = make_server(", HOOKS + "\nserver = make_server("))


def context_for(browser, base, role, state=None):
    return browser.new_context(storage_state=state or support.login(browser, base, support.ROLES[role]),
                               service_workers="block", viewport={"width": 1440, "height": 900})


def open_offline(context, base, headers=ATTESTED):
    page = context.new_page()
    page.route(base + CAPABILITY, lambda route: route.continue_(headers={**route.request.headers, **headers}))
    with page.expect_response(base + CAPABILITY) as checked:
        page.goto(base + "/#/offline")
    return page, checked.value


def unlock(page, passphrase=PASSPHRASE):
    page.get_by_label("Passphrase").fill(passphrase)
    page.get_by_test_id("unlock").click()


def record_offline_take(context, page):
    """Record with Chromium's synthetic microphone; the network drops before the take is stopped."""
    page.evaluate("location.hash = '#/neu'")
    view = page.get_by_test_id("clinic-recording-view")
    view.get_by_test_id("rec-start").click()
    view.get_by_test_id("rec-begin").click()
    page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 1")
    context.set_offline(True)
    view.get_by_test_id("rec-stop").click()
    expect(view.get_by_test_id("status")).to_contain_text("liegt verschlüsselt")
    expect(view.get_by_test_id("created-id")).to_have_count(0)
    return view


def records(dump):
    """(wrapped keys, sealed drafts) of the managed offline database."""
    rows = [r for r in dump["idb"] if r["db"] == "clinic-managed-offline"]
    return ([r for r in rows if r["key"].startswith("wrapped/")],
            [r for r in rows if r["key"].startswith("clinic-managed-offline/")])
