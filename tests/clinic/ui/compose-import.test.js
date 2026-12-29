import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
import {
    ENDPOINTS, ImportView, IMPORT_TEMPLATE, countOlderDevices, createImportController, mayClarify,
    olderDeviceLabel, registerImportView, statusView,
} from '../../../static/js/clinic/compose-import.js';
import {
    ImportSourceRouting, LANGUAGE_OPTIONS, languageLabel, priorityLabel,
} from '../../../static/js/clinic/import-source-routing.js';

const ok = (data) => ({ outcome: 'ok', data });
const INTENTS = [
    { id: 'i1', status: 'OPEN', source_ref: 'dev-a', expected_files: ['a.dss'], created_at: '2026-11-20T08:00:00Z' },
    { id: 'i2', status: 'FAILED', source_ref: 'dev-b', expected_files: ['b.dss', 'c.dss'], created_at: '2026-11-20T08:05:00Z' },
];
const INVENTORY = [{ source_id: 'dev-a', root_id: 'r', relative_path: 'a.dss', size: 10, mtime_utc: '2026-11-20T07:00:00Z', snapshot_version: 's1' }];
const FIRMWARE_CATALOG = [
    { device_type: 'LFH9600', target_version: '1.10', version: 1 },
    { device_type: 'LFH9620', target_version: '2.1', version: 1 },
];
const FIRMWARE_REPORTS = [
    { source_id: 'dev-a', snapshot_version: 's1', device_type: 'LFH9600', firmware_version: '1.10.0', target_version: '1.10', comparison_status: 'equal' },
    { source_id: 'dev-b', snapshot_version: 's1', device_type: 'LFH9620', firmware_version: '2.0', target_version: '2.1', comparison_status: 'older' },
    { source_id: 'dev-c', snapshot_version: '1.10', device_type: 'LFH9600', firmware_version: null, target_version: '1.10', comparison_status: 'unknown' },
];
const UNASSIGNED = [{ id: 'd1', source_id: 'dev-a', relative_path: 'x.dss', snapshot_version: 's1' }];

function fakeClient(overrides) {
    const routes = {
        [ENDPOINTS.intents]: () => ok({ items: INTENTS }),
        [ENDPOINTS.inventory]: () => ok({ items: INVENTORY }),
        [ENDPOINTS.firmware]: () => ok({ catalog: FIRMWARE_CATALOG, items: FIRMWARE_REPORTS }),
        [ENDPOINTS.unassigned]: () => ok({ items: UNASSIGNED }),
        ...(overrides || {}),
    };
    return {
        request: vi.fn(async (path, opts) => {
            const h = routes[path];
            return h ? h(opts) : ok({});
        }),
        command: vi.fn(),
        switchContext: vi.fn(),
    };
}
const calls = (client, path) => client.request.mock.calls.filter((c) => c[0] === path);

async function mountSourceRouting(canConfigureBackup, overrides = {}) {
    let source = {
        id: 'source-1', source_kind: 'device', source_ref: 'dev-a', policy_version: 3,
        target_author_user_id: 5, target_pool_id: null,
        backup_enabled: false, backup_folder: null, backup_filename_template: '', backup_retention_days: null,
        ...overrides,
    };
    const path = `/imports/sources/${source.id}`;
    const client = fakeClient({
        '/imports/sources': () => ok({ items: [source], authors: [{ id: 5 }], pools: [{ id: 'p1', author_id: 5 }] }),
        [path]: ({ body }) => {
            const { expected_version, ...changes } = body;
            source = { ...source, ...changes, policy_version: expected_version + 1 };
            return ok(source);
        },
    });
    let mounted;
    const vue = { ref: (value) => ({ value }), onMounted: (fn) => { mounted = fn; } };
    vi.stubGlobal('window', { Vue: vue });
    let routing;
    try {
        routing = ImportView.components.ImportSourceRouting.setup({ client, canConfigureBackup });
    } finally {
        vi.unstubAllGlobals();
    }
    await mounted();
    return { routing, client, path };
}

const CONFIGURED_BACKUP = {
    backup_enabled: true,
    backup_folder: '/approved/backup',
    backup_filename_template: '%A_%T',
    backup_retention_days: 14,
};

function expectSourceSave(client, path, body) {
    expect(calls(client, path)).toEqual([[path, {
        method: 'PUT', body, idempotencyKey: expect.any(String),
    }]]);
    expect(calls(client, '/imports/sources')).toHaveLength(2);
}

describe('import source backup settings', () => {
    it.each([null, CONFIGURED_BACKUP.backup_folder])('enables backup with folder %s and reloads the saved settings', async (folder) => {
        const { backup_folder, ...settings } = CONFIGURED_BACKUP;
        const { routing, client, path } = await mountSourceRouting(true, { backup_folder: folder });
        routing.edit(routing.sources.value[0]);
        routing.form.value.backup_enabled = true;
        if (!folder) routing.form.value.backup_folder = backup_folder;
        routing.form.value.backup_filename_template = settings.backup_filename_template;
        routing.form.value.backup_retention_days = '14';
        await routing.save();
        expectSourceSave(client, path, { expected_version: 3, ...settings, ...(!folder && { backup_folder }) });

        routing.edit(routing.sources.value[0]);
        expect(routing.form.value.backup_enabled).toBe(true);
        expect(routing.form.value.backup_folder).toBe(backup_folder);
        expect(routing.form.value.backup_filename_template).toBe('%A_%T');
        expect(String(routing.form.value.backup_retention_days)).toBe('14');
    });

    it('clears retention with null and leaves the existing folder and template unchanged', async () => {
        const { routing, client, path } = await mountSourceRouting(true, CONFIGURED_BACKUP);
        routing.edit(routing.sources.value[0]);
        routing.form.value.backup_retention_days = '';
        await routing.save();
        expectSourceSave(client, path, { expected_version: 3, backup_retention_days: null });
    });

    it('disables backup without discarding its existing settings', async () => {
        const { routing, client, path } = await mountSourceRouting(true, CONFIGURED_BACKUP);
        routing.edit(routing.sources.value[0]);
        routing.form.value.backup_enabled = false;
        await routing.save();
        expectSourceSave(client, path, { expected_version: 3, backup_enabled: false });
        expect(routing.sources.value[0]).toMatchObject({ ...CONFIGURED_BACKUP, backup_enabled: false });
    });

    it('saves non-admin routing changes without writing backup settings', async () => {
        const { routing, client, path } = await mountSourceRouting(false, CONFIGURED_BACKUP);
        routing.edit(routing.sources.value[0]);
        routing.form.value.target_pool_id = 'p1';
        routing.form.value.backup_enabled = false;
        routing.form.value.backup_filename_template = 'ignored';
        routing.form.value.backup_retention_days = '';
        await routing.save();
        expectSourceSave(client, path, { expected_version: 3, target_author_user_id: 5, target_pool_id: 'p1' });
    });
});

describe('import view composition', () => {
    it('exports the registration contract', () => {
        const app = { component: vi.fn() };
        registerImportView(app);
        expect(app.component).toHaveBeenCalledWith('clinic-import-view', ImportView);
        expect(Object.keys(ImportView.props)).toEqual(['client', 'currentUser', 'vue']);
    });

    it('renders the list with a status per item and the device inventory', async () => {
        const c = createImportController({ client: fakeClient(), currentUser: { id: 5 } });
        await c.load();
        expect(c.state.intents.map((r) => r.id)).toEqual(['i1', 'i2']);
        expect(c.statusView('OPEN').label).toBe('Ausstehend');
        expect(c.statusView('FAILED').label).toBe('Fehlgeschlagen');
        expect(c.statusView('FULFILLED').label).toBe('Übernommen');
        expect(c.state.inventory).toHaveLength(1);
        expect(statusView('OPEN').style.border).toContain('var(--');
        expect(IMPORT_TEMPLATE).toContain('data-testid="intent-list"');
        expect(IMPORT_TEMPLATE).toContain('data-testid="inventory-list"');
    });

    it.each([
        ['Philips EOL', { completion_source: 'philips_eol' }, 'Bestätigt', true],
        ['file stability', { completion_source: 'file_stability' }, 'Nicht bestätigt', false],
        ['explicit unknown', { completion_source: 'unknown' }, 'Unbekannt', false],
        ['absent field', {}, 'Unbekannt', false],
        ['null field', { completion_source: null }, 'Unbekannt', false],
        ['unexpected value', { completion_source: 'PHILIPS_EOL' }, 'Unbekannt', false],
    ])('shows the expected inventory badge for %s', async (_name, fields, label, positive) => {
        const client = fakeClient({ [ENDPOINTS.inventory]: () => ok({ items: [{ ...INVENTORY[0], ...fields }] }) });
        const c = createImportController({ client, currentUser: { id: 5 } });
        await c.loadInventory();
        expect(c.completionView(c.state.inventory[0].completion_source)).toEqual({
            label,
            tag: positive ? '' : 'neutral',
            style: {
                background: positive ? 'var(--bg-success-light)' : 'var(--bg-secondary)',
                color: positive ? 'var(--text-success-strong)' : 'var(--text-primary)',
                border: '1px solid var(--border-primary)',
            },
        });
    });

    it('shows no device detection without an agent report', async () => {
        const c = createImportController({ client: fakeClient({ [ENDPOINTS.inventory]: () => ok({ items: [] }) }), currentUser: { id: 5 } });
        await c.load();
        expect(c.state.inventory).toEqual([]);
        expect(c.text.inventoryEmpty).toBe('Es wurden keine Gerätedateien gemeldet.');
    });

    it('sends only checked snapshots with shared choices and reports each result', async () => {
        const inventory = ['a', 'b', 'c'].map((id) => ({
            agent_id: 'agent', snapshot_id: id, relative_path: id + '.dss', device_recipient_ids: id === 'a' ? [7, 8] : [7],
        }));
        let attempts = 0;
        const client = fakeClient({
            [ENDPOINTS.inventory]: () => ok({ items: inventory, recipients: [{ id: 7, name: 'Lisa' }, { id: 8, name: 'Lara' }] }),
            '/imports/device-send': () => ++attempts === 1 ? { outcome: 'network' } : ok({ items: [
                { snapshot_id: 'b', status: 'REJECTED', code: 'NOT_FOUND' },
                { snapshot_id: 'a', status: 'OPEN', intent_id: 'i3' },
            ] }),
        });
        const c = createImportController({ client, currentUser: { id: 5 } });
        await c.load();
        await c.sendSelected();
        expect(calls(client, '/imports/device-send')).toHaveLength(0);
        c.selectDevice(inventory[0], true);
        c.state.deviceForm.recipient = 8;
        c.selectDevice(inventory[1], true);
        expect(c.state.deviceForm.recipient).toBe('');
        expect(c.sharedRecipients).toEqual([{ id: 7, name: 'Lisa' }]);
        Object.assign(c.state.deviceForm, { recipient: 7, priority: 0, asr: 'disable' });

        await c.sendSelected();
        await c.sendSelected();
        const sent = calls(client, '/imports/device-send');
        expect(sent).toHaveLength(2);
        expect(sent[1][1]).toEqual(sent[0][1]);
        expect(sent[0][1].idempotencyKey).toBeTruthy();
        expect(sent[0][1].body).toEqual({ agent_id: 'agent', source_snapshot_ids: ['a', 'b'], overrides: {
            title: { op: 'keep' }, priority: { op: 'set', value: 0 },
            recipient_user_id: { op: 'set', value: 7 }, asr: 'disable',
        } });
        expect(c.state.deviceResults).toEqual({ a: 'Zur Übernahme vorgemerkt.', b: 'Datei nicht mehr verfügbar.' });
        expect(c.state.selectedSnapshots).toEqual(['b']);
        expect(c.state.deviceNotice).toBe('1 von 2 zur Übernahme vorgemerkt.');
        expect(calls(client, ENDPOINTS.intents)).toHaveLength(2);
    });

    it('loads the firmware catalog and server comparisons without a write', async () => {
        const client = fakeClient();
        const c = createImportController({ client, currentUser: { id: 1, role: 'admin' } });
        await c.load();
        expect(calls(client, '/imports/firmware')).toEqual([['/imports/firmware', { method: 'GET' }]]);
        expect(c.state.firmware).toEqual({ catalog: FIRMWARE_CATALOG, reports: FIRMWARE_REPORTS });
        expect(FIRMWARE_REPORTS.map((row) => c.firmwareStatusView(row.comparison_status).label))
            .toEqual(['Gleich', 'Älter', 'Unbekannt']);
        expect(c.firmwareStatusView('newer').label).toBe('Neuer');
        expect(c.firmwareStatusView().label).toBe('Unbekannt');
        expect(c.firmwareStatusView('constructor').label).toBe('Unbekannt');
        expect(c.text.firmwareBlocked).toBe('Die Gerätesoftware kann hier nicht aktualisiert werden.');
        expect(c.olderFirmwareCount).toBe(1);
        expect(c.olderFirmwareLabel).toBe('1 Gerät betroffen.');
        expect(c.text.firmwareOlderHint).toBe('Gerätesoftware ist älter als die Vorgabe. Bitte der IT melden – die Aktualisierung über Ploudrli folgt, sobald sie freigegeben ist.');
        expect(c.isAdmin).toBe(true);
        expect(c.text.firmwareDevices).toBe('Zu den Diktiergeräten');
        expect(IMPORT_TEMPLATE).toContain('data-testid="firmware-older"');
        expect(IMPORT_TEMPLATE).toContain('v-if="c.isAdmin"');
        expect(IMPORT_TEMPLATE).toContain('href="/admin#/diktiergeraete"');
        expect(IMPORT_TEMPLATE).toContain('<a v-if="c.isAdmin" class="button inline-flex min-h-12');
        expect(client.command).not.toHaveBeenCalled();
    });

    it('counts each older device once and hides the devices link from people who are not admins', async () => {
        const items = [
            { source_id: 'dev-b', comparison_status: 'older' },
            { source_id: 'dev-b', comparison_status: 'older' },
            { source_id: 'dev-d', comparison_status: 'older' },
            { comparison_status: 'older' },
            { source_id: '  ', comparison_status: 'older' },
            { source_id: 'dev-a', comparison_status: 'equal' },
            { source_id: 'dev-n', comparison_status: 'newer' },
        ];
        expect(countOlderDevices(items)).toBe(4);
        expect(countOlderDevices(null)).toBe(0);
        expect(olderDeviceLabel(0)).toBe('');
        expect(olderDeviceLabel(2)).toBe('2 Geräte betroffen.');
        const typist = createImportController({
            client: fakeClient({ [ENDPOINTS.firmware]: () => ok({ catalog: [], items }) }),
            currentUser: { id: 5, role: 'typist' },
        });
        await typist.load();
        expect(typist.olderFirmwareCount).toBe(4);
        expect(typist.olderFirmwareLabel).toBe('4 Geräte betroffen.');
        expect(typist.isAdmin).toBe(false);
        const current = createImportController({
            client: fakeClient({
                [ENDPOINTS.firmware]: () => ok({ catalog: FIRMWARE_CATALOG, items: FIRMWARE_REPORTS.filter((row) => row.comparison_status !== 'older') }),
            }),
            currentUser: { id: 1, is_admin: true },
        });
        await current.load();
        expect(current.olderFirmwareCount).toBe(0);
        expect(current.olderFirmwareLabel).toBe('');
        expect(current.isAdmin).toBe(true);
    });

    it('refreshes firmware independently and clears old rows on refusal or failure', async () => {
        const firmware = vi.fn()
            .mockReturnValueOnce(ok({ catalog: FIRMWARE_CATALOG, items: [] }))
            .mockReturnValueOnce({ outcome: 'permission' })
            .mockReturnValueOnce({ outcome: 'network' })
            .mockReturnValueOnce(ok({ catalog: [], items: [] }));
        const client = fakeClient({ [ENDPOINTS.firmware]: firmware });
        const c = createImportController({ client, currentUser: { id: 1, role: 'admin' } });
        await c.load();
        expect(c.state.firmware).toEqual({ catalog: FIRMWARE_CATALOG, reports: [] });
        await c.load();
        expect(c.state.firmware).toBeNull();
        expect(c.state.firmwareError).toBe(c.text.denied);
        await c.load();
        expect(c.state.firmware).toBeNull();
        expect(c.state.firmwareError).toBe(c.text.firmwareFailed);
        expect(c.state.inventory).toEqual(INVENTORY);
        expect(c.state.unassigned).toEqual(UNASSIGNED);
        await c.load();
        expect(c.state.firmware).toEqual({ catalog: [], reports: [] });
        expect(c.state.firmwareError).toBeNull();
        expect(firmware).toHaveBeenCalledTimes(4);
    });

    it('ignores a firmware response that arrives after disposal', async () => {
        let release;
        const firmware = new Promise((resolve) => { release = resolve; });
        const client = fakeClient({ [ENDPOINTS.firmware]: () => firmware });
        const c = createImportController({ client, currentUser: { id: 1, role: 'admin' } });
        const load = c.load();
        c.dispose();
        release(ok({ catalog: FIRMWARE_CATALOG, items: FIRMWARE_REPORTS }));
        await load;
        expect(c.state.firmware).toBeNull();
    });

    it('W13: an ordinary typist gets no clarification list and never requests it', async () => {
        const client = fakeClient();
        const c = createImportController({ client, currentUser: { id: 5, role: 'typist' } });
        await c.load();
        expect(c.canClarify).toBe(false);
        expect(calls(client, ENDPOINTS.unassigned)).toHaveLength(0);
        expect(c.askAssign('d1')).toBe(false);
        expect(await c.confirmAssign('d1', 'i1', 's1')).toBeNull();
        expect(calls(client, ENDPOINTS.assign('d1'))).toHaveLength(0);
        expect(readFileSync(new URL('../../../static/js/clinic/compose-import.js', import.meta.url), 'utf8')).toContain('v-if="c.canClarify"');
    });

    it('W13: admins and pool leads see the clarification list', async () => {
        expect(mayClarify({ role: 'admin' })).toBe(true);
        expect(mayClarify({ isPoolLead: true })).toBe(true);
        expect(mayClarify({ role: 'typist' })).toBe(false);
        const client = fakeClient();
        const c = createImportController({ client, currentUser: { id: 1, role: 'admin' } });
        await c.load();
        expect(c.state.unassigned.map((r) => r.id)).toEqual(['d1']);
    });

    it('a server refusal hides the clarification list', async () => {
        const client = fakeClient({ [ENDPOINTS.unassigned]: () => ({ outcome: 'permission' }) });
        const c = createImportController({ client, currentUser: { id: 1, isPoolLead: true } });
        await c.load();
        expect(c.state.clarificationDenied).toBe(true);
        expect(c.state.unassigned).toEqual([]);
        expect(c.askAssign('d1')).toBe(false);
    });

    it('loads candidates and submits the author and pool chosen by a routed lead', async () => {
        const candidate = { target_author_user_id: 6, target_pool_id: 'p2', author_name: 'Test', pool_name: 'Pool 2' };
        const client = fakeClient({
            [ENDPOINTS.inventory]: () => ok({ items: INVENTORY, can_clarify: true }),
            '/imports/unassigned/d1/candidates': () => ok({ items: [candidate] }),
        });
        const c = createImportController({ client, currentUser: { id: 5, role: 'typist' } });
        await c.load();
        expect(c.canClarify).toBe(true);
        expect(c.state.unassigned).toEqual(UNASSIGNED);
        expect(c.askAssign('d1')).toBe(true);
        await c.loadCandidates('d1');
        expect(c.state.candidates).toEqual([candidate]);
        await c.confirmAssign('d1', candidate, 's1');
        expect(calls(client, ENDPOINTS.assign('d1'))[0][1].body).toEqual({
            target_author_user_id: 6, target_pool_id: 'p2', expected_snapshot_version: 's1',
        });
    });

    it('shows only eligible names as an optional hint and assigns the lead’s different choice once', async () => {
        const hinted = { target_author_user_id: 6, target_pool_id: 'p1', author_name: 'Anna Test', pool_name: 'A' };
        const chosen = { target_author_user_id: 7, target_pool_id: 'p2', author_name: 'Eva Test', pool_name: 'B' };
        let delivered = false;
        let finish;
        const gate = new Promise((resolve) => { finish = resolve; });
        const client = fakeClient({
            [ENDPOINTS.unassigned]: () => ok({ items: delivered ? [] : UNASSIGNED }),
            [ENDPOINTS.candidates('d1')]: () => ok({ items: [hinted, chosen] }),
            [ENDPOINTS.suggestion('d1')]: () => ok({ band: 'choice', candidates: [6, 99] }),
            [ENDPOINTS.assign('d1')]: async () => { await gate; delivered = true; return ok({}); },
        });
        const c = createImportController({ client, currentUser: { id: 5, isPoolLead: true } });
        await c.load();
        c.askAssign('d1');
        await c.loadCandidates('d1');
        expect(calls(client, ENDPOINTS.suggestion('d1'))).toHaveLength(0);
        await c.loadSuggestion('d1');
        expect(c.state.hint.names).toEqual(['Anna Test']);
        expect(c.state.target).toBeNull();
        expect(await c.confirmAssign('d1', { ...hinted, target_pool_id: 'p2' }, 's1')).toBeNull();
        expect(calls(client, ENDPOINTS.assign('d1'))).toHaveLength(0);

        c.state.target = chosen;
        const first = c.confirmAssign('d1', c.state.target, 's1');
        expect(await c.confirmAssign('d1', c.state.target, 's1')).toBeNull();
        finish();
        await first;
        expect(calls(client, ENDPOINTS.assign('d1'))).toEqual([[
            '/imports/unassigned/d1/assign',
            { method: 'POST', idempotencyKey: expect.any(String), body: {
                target_author_user_id: 7, target_pool_id: 'p2', expected_snapshot_version: 's1',
            } },
        ]]);
        await c.load();
        expect(c.state.unassigned).toEqual([]);
        expect(c.state.notice).toBe(c.text.assigned);
        expect(c.state.hint).toBeNull();
    });

    it.each([
        [ok({ band: 'none', candidates: [6] }), []],
        [{ outcome: 'network' }, []],
        [ok({ band: 'single', candidates: [6] }), ['Anna Test']],
    ])('keeps the picker blank independently of the hint response %j', async (response, names) => {
        const client = fakeClient({
            [ENDPOINTS.candidates('d1')]: () => ok({ items: [{
                target_author_user_id: 6, target_pool_id: 'p1', author_name: 'Anna Test', pool_name: 'A',
            }] }),
            [ENDPOINTS.suggestion('d1')]: () => response,
        });
        const c = createImportController({ client, currentUser: { id: 5, isPoolLead: true } });
        c.askAssign('d1');
        await c.loadCandidates('d1');
        await c.loadSuggestion('d1');
        expect(c.state.hint.names).toEqual(names);
        expect(c.state.target).toBeNull();
        expect(calls(client, ENDPOINTS.assign('d1'))).toHaveLength(0);
    });

    it('ignores hints from a closed picker even when the same delivery was reopened', async () => {
        const candidate = { target_author_user_id: 6, target_pool_id: 'p1', author_name: 'Anna Test' };
        let finish;
        const client = fakeClient({
            [ENDPOINTS.candidates('d1')]: () => ok({ items: [candidate] }),
            [ENDPOINTS.suggestion('d1')]: () => new Promise((resolve) => { finish = resolve; }),
        });
        const c = createImportController({ client, currentUser: { id: 5, isPoolLead: true } });
        c.askAssign('d1');
        await c.loadCandidates('d1');
        const hint = c.loadSuggestion('d1');
        c.cancelAssign();
        c.askAssign('d1');
        await c.loadCandidates('d1');
        finish(ok({ band: 'single', candidates: [6] }));
        await hint;
        expect(c.state.hint).toBeNull();
        expect(c.state.target).toBeNull();
    });

    it('assignment needs a confirmation step and sends one request with a key', async () => {
        const client = fakeClient({ [ENDPOINTS.assign('d1')]: () => ok({}) });
        const c = createImportController({ client, currentUser: { id: 1, role: 'admin' } });
        await c.load();
        expect(await c.confirmAssign('d1', 'i1', 's1')).toBeNull(); // not confirmed yet
        expect(calls(client, ENDPOINTS.assign('d1'))).toHaveLength(0);
        c.askAssign('d1');
        await c.confirmAssign('d1', 'i1', 's1');
        const sent = calls(client, ENDPOINTS.assign('d1'));
        expect(sent).toHaveLength(1);
        expect(sent[0][1].method).toBe('POST');
        expect(sent[0][1].body).toEqual({ intent_id: 'i1', expected_snapshot_version: 's1' });
        expect(sent[0][1].idempotencyKey.length).toBeGreaterThanOrEqual(8);
        expect(c.state.pending).toBeNull();
    });

    it('retry calls the API once per click with the same key until it succeeds', async () => {
        let n = 0;
        const client = fakeClient({ [ENDPOINTS.retry('i2')]: () => (++n < 3 ? { outcome: 'network' } : ok({})) });
        const c = createImportController({ client, currentUser: { id: 5 } });
        await c.load();
        await c.retry('i2');
        await c.retry('i2');
        await c.retry('i2');
        const sent = calls(client, ENDPOINTS.retry('i2'));
        expect(sent).toHaveLength(3);
        const keys = new Set(sent.map((s) => s[1].idempotencyKey));
        expect(keys.size).toBe(1);
        // after success a later retry gets a fresh key
        await c.retry('i2');
        const all = calls(client, ENDPOINTS.retry('i2'));
        expect(all[3][1].idempotencyKey).not.toBe(all[0][1].idempotencyKey);
    });

    it('a double click while a retry is in flight sends one request', async () => {
        let release;
        const gate = new Promise((r) => { release = r; });
        const client = fakeClient({ [ENDPOINTS.retry('i2')]: async () => { await gate; return ok({}); } });
        const c = createImportController({ client, currentUser: { id: 5 } });
        await c.load();
        const first = c.retry('i2');
        const second = await c.retry('i2');
        expect(second).toBeNull();
        release();
        await first;
        expect(calls(client, ENDPOINTS.retry('i2'))).toHaveLength(1);
    });

    it('only failed or expired items can be retried', async () => {
        const client = fakeClient();
        const c = createImportController({ client, currentUser: { id: 5 } });
        await c.load();
        expect(await c.retry('i1')).toBeNull();
        expect(calls(client, ENDPOINTS.retry('i1'))).toHaveLength(0);
    });

    it('requires an eligible receipt and explicit confirmation; cancelling makes no request', async () => {
        const eligible = { ...INVENTORY[0], agent_id: 'agent-1', snapshot_id: 'snap-1',
            cleanup: { receipt_id: 'receipt-1', policy_version: 3 } };
        const client = fakeClient({
            [ENDPOINTS.inventory]: () => ok({ items: [INVENTORY[0], eligible] }),
            [ENDPOINTS.cleanup]: () => ok({ status: 'ACCEPTED' }),
        });
        const c = createImportController({ client, currentUser: { id: 5 } });
        await c.load();
        client.request.mockClear();
        expect(c.askCleanup(c.state.inventory[0])).toBe(false);
        expect(await c.confirmCleanup()).toBe(false);
        expect(c.askCleanup(eligible)).toBe(true);
        expect(c.cancelCleanup()).toBe(true);
        expect(await c.confirmCleanup()).toBe(false);
        expect(client.request).not.toHaveBeenCalled();
        expect(c.askCleanup(eligible)).toBe(true);
        await Promise.all([c.confirmCleanup(), c.confirmCleanup()]);
        expect(calls(client, ENDPOINTS.cleanup)).toEqual([[ENDPOINTS.cleanup, {
            method: 'POST', idempotencyKey: expect.stringMatching(/^cleanup-.{8,}$/),
            body: { agent_id: 'agent-1', source_snapshot_id: 'snap-1', receipt_id: 'receipt-1',
                expected_revision: 3, confirmation: true },
        }]]);
        expect(c.state.cleanupNotice).toBe(c.text.cleanupAccepted);
        expect(c.canClean(c.state.inventory[1])).toBe(false);
    });

    it('rejects stale confirmation after refresh and reuses a key only for the same binding', async () => {
        let eligible = { ...INVENTORY[0], agent_id: 'agent-1', snapshot_id: 'snap-1',
            cleanup: { receipt_id: 'receipt-1', policy_version: 3 } };
        const client = fakeClient({
            [ENDPOINTS.inventory]: () => ok({ items: [eligible] }),
            [ENDPOINTS.cleanup]: () => ({ outcome: 'network' }),
        });
        const c = createImportController({ client, currentUser: { id: 5 } });
        await c.load();
        for (let attempt = 0; attempt < 2; attempt += 1) {
            expect(c.askCleanup(eligible)).toBe(true);
            await c.confirmCleanup();
            expect(c.state.cleanupNotice).toBe(c.text.cleanupFailed);
        }
        expect(c.askCleanup(eligible)).toBe(true);
        eligible = { ...eligible, cleanup: { ...eligible.cleanup, policy_version: 4 } };
        await c.loadInventory();
        await c.confirmCleanup();
        expect(c.state.cleanupNotice).toBe(c.text.cleanupChanged);
        expect(calls(client, ENDPOINTS.cleanup)).toHaveLength(2);
        expect(c.askCleanup(eligible)).toBe(true);
        await c.confirmCleanup();
        const keys = calls(client, ENDPOINTS.cleanup).map(([, options]) => options.idempotencyKey);
        expect(keys[0]).toBe(keys[1]);
        expect(keys[2]).not.toBe(keys[1]);
    });

    it('dispose releases data and the client context', async () => {
        const client = fakeClient();
        const c = createImportController({ client, currentUser: { id: 1, role: 'admin' } });
        await c.load();
        c.dispose();
        expect(c.state.intents).toEqual([]);
        expect(c.state.unassigned).toEqual([]);
        expect(c.state.firmware).toBeNull();
        expect(client.switchContext).toHaveBeenLastCalledWith({ accountId: null, dictationId: null });
    });

    it('uses device observations, not file counts, and filters without changing the server count', async () => {
        const last_report_at = '2026-11-20T08:00:00Z';
        const devices = [
            { agent_id: 'a', root_id: 'r', device_id: 'philips-lfh9600', driver_status: 'missing', last_report_at },
            { agent_id: 'a', root_id: 'r', device_id: 'serial-9620', driver_status: 'unknown', last_report_at },
        ];
        let observation = { items: devices, device_count: 2, last_report_at };
        const client = fakeClient({ [ENDPOINTS.devices]: () => ok(observation) });
        const c = createImportController({ client, currentUser: { id: 5 } });
        await c.load();
        expect(c.state.deviceCount).toBe(2);
        expect(c.agentReport('a')).toBe(last_report_at);
        expect(c.agentReport('another-agent')).toBeNull();
        expect(c.driverLabel(devices[0])).toBe('Treiber fehlt');
        expect(c.driverLabel(devices[1])).toBe('Treiberstatus unbekannt');
        expect(c.deviceModel(devices[1])).toBe('Modell nicht gemeldet');
        expect(c.deviceModel({ device_id: '9620' })).toBe('Modell nicht gemeldet');
        c.state.model = 'Philips LFH9600';
        expect(c.visibleDevices).toEqual([devices[0]]);
        expect(c.state.deviceCount).toBe(2);
        c.state.model = '';
        expect(c.visibleDevices).toEqual(devices);
        observation = { items: [], device_count: 0, last_report_at };
        await c.load();
        expect(c.state.deviceCount).toBe(0);
        expect(c.state.lastReport).toBe(last_report_at);
        observation = { items: [], device_count: null, last_report_at: null };
        await c.load();
        expect(c.state.deviceCount).toBeNull();
        expect(c.state.lastReport).toBeNull();
        expect(calls(client, ENDPOINTS.agents)).toHaveLength(0);
        // PAR-IMP-001 Web: Typfilter und unterscheidbare Leer-/Treiberzustände in der Vorlage.
        expect(IMPORT_TEMPLATE).toContain('data-testid="device-model-filter"');
        expect(IMPORT_TEMPLATE).toContain('In den letzten Meldungen wurden keine Geräte gefunden.');
        expect(IMPORT_TEMPLATE).toContain('data-testid="device-card"');
        expect(IMPORT_TEMPLATE).toContain('data-testid="confirm-assign"');
    });

    it('accepts only the explicit site-admin flag and refreshes the registry on enablement', async () => {
        const agent = { agent_id: 'a', enabled: false };
        let enabled = false;
        const client = fakeClient({
            [ENDPOINTS.agents]: () => ok({ items: [{ ...agent, enabled }] }),
            [ENDPOINTS.agent('a')]: () => { enabled = true; return ok({}); },
        });
        const lead = createImportController({ client, currentUser: { id: 2, role: 'admin', isPoolLead: true } });
        await lead.load();
        await lead.enableAgent(agent);
        expect(calls(client, ENDPOINTS.agents)).toHaveLength(0);
        expect(calls(client, ENDPOINTS.agent('a'))).toHaveLength(0);
        const admin = createImportController({ client, currentUser: { id: 1, is_admin: true } });
        await admin.load();
        await Promise.all([admin.enableAgent(agent), admin.enableAgent(agent)]);
        expect(calls(client, ENDPOINTS.agent('a'))).toEqual([[ENDPOINTS.agent('a'), { method: 'PATCH', body: { enabled: true } }]]);
        expect(admin.state.agents).toEqual([{ ...agent, enabled: true }]);
        expect(admin.state.agentNotice).toBe('Die Importstation wurde aktiviert.');
    });

    it('keeps the last intent and firmware rows after a failed refresh and still clears devices', async () => {
        let fail = false;
        const client = fakeClient({
            [ENDPOINTS.intents]: () => (fail ? { outcome: 'network' } : ok({ items: INTENTS })),
            [ENDPOINTS.firmware]: () => (fail ? { outcome: 'network' } : ok({ catalog: FIRMWARE_CATALOG, items: FIRMWARE_REPORTS })),
            [ENDPOINTS.devices]: () => ({ outcome: 'network' }),
        });
        const c = createImportController({ client, currentUser: { id: 1, role: 'admin' } });
        await c.load();
        expect(c.state.intents).toEqual(INTENTS);
        expect(c.state.firmware.catalog).toEqual(FIRMWARE_CATALOG);
        expect(c.state.devices).toEqual([]);
        expect(c.state.deviceCount).toBeNull();
        expect(c.importStatus().label).toBe('Eingeschränkt');
        fail = true;
        await c.load();
        expect(c.state.intents).toEqual(INTENTS);
        expect(c.state.intentsError).toContain('möglicherweise veraltet');
        expect(c.state.firmware.catalog).toEqual(FIRMWARE_CATALOG);
        expect(c.state.firmwareError).toContain('möglicherweise veraltet');
        expect(c.state.devices).toEqual([]);
        expect(c.importStatus().label).toBe('Eingeschränkt');
    });

    it('does not show stale device or registry data after a failed refresh or a permission refusal', async () => {
        const agent = { agent_id: 'a', enabled: false };
        const client = fakeClient({
            [ENDPOINTS.agents]: () => ok({ items: [agent] }),
            [ENDPOINTS.devices]: () => ({ outcome: 'network' }),
            [ENDPOINTS.agent('a')]: () => ({ outcome: 'permission' }),
        });
        const c = createImportController({ client, currentUser: { id: 1, is_admin: true } });
        await c.load();
        expect(c.state.devicesError).toContain('konnten nicht geladen werden');
        expect(c.state.deviceCount).toBeNull();
        await c.enableAgent(agent);
        expect(c.state.agents).toEqual([]);
        expect(c.state.canManageAgents).toBe(false);
        expect(c.state.agentsError).toBe(c.text.denied);
    });

    it('refreshes the registry without showing a successful activation after a lost response', async () => {
        const agent = { agent_id: 'a', enabled: false };
        const client = fakeClient({
            [ENDPOINTS.agents]: () => ok({ items: [agent] }),
            [ENDPOINTS.agent('a')]: () => ({ outcome: 'network' }),
        });
        const c = createImportController({ client, currentUser: { id: 1, is_admin: true } });
        await c.load();
        await c.enableAgent(agent);
        expect(c.state.agents).toEqual([agent]);
        expect(c.state.agentNotice).toBe('');
        expect(c.state.agentError).toContain('Aktivierung nicht bestätigt');
        expect(calls(client, ENDPOINTS.agents)).toHaveLength(2);
    });

    it('uses no browser storage and no patient fields', () => {
        const src = readFileSync(new URL('../../../static/js/clinic/compose-import.js', import.meta.url), 'utf8');
        expect(src).not.toMatch(/localStorage|sessionStorage|indexedDB/);
        expect(src).not.toMatch(/patient_(name|ref|display|reference)/);
    });
});

function makeVueStub() {
    const mounted = [];
    return {
        ref: (initial) => ({ value: initial }),
        nextTick: (fn) => Promise.resolve().then(fn),
        onMounted: (fn) => mounted.push(fn),
        runMounted: () => Promise.all(mounted.map((fn) => fn())),
    };
}

describe('import source routing (dropfolders and devices)', () => {
    const AUTHORS = [{ id: 1, name: 'Admin' }, { id: 6, name: 'Dr. Test' }];
    const POOLS = [{ id: 'p6', name: 'Pool Test', author_id: 6 }];

    it('loads authors and pools when starting with zero sources', async () => {
        const vue = makeVueStub();
        const client = fakeClient({
            '/imports/sources': () => ok({ items: [], authors: AUTHORS, pools: POOLS }),
        });
        const vm = ImportSourceRouting.setup({ client, vue });
        await vue.runMounted();
        expect(vm.access.value).toBe(true);
        expect(vm.sources.value).toEqual([]);
        expect(vm.authors.value).toEqual(AUTHORS);
        expect(vm.pools.value).toEqual(POOLS);
    });

    it('hides routing when server refuses access', async () => {
        const vue = makeVueStub();
        const client = fakeClient({
            '/imports/sources': () => ({ outcome: 'permission' }),
        });
        const vm = ImportSourceRouting.setup({ client, vue });
        await vue.runMounted();
        expect(vm.access.value).toBe(false);
    });

    it('creates a dropfolder with defaults and sends null for empty optional fields', async () => {
        const vue = makeVueStub();
        const createdItem = {
            id: 'f1', source_kind: 'folder', source_ref: 'labor', approved_root: '/srv/dropfolders/labor',
            target_author_user_id: 6, target_pool_id: 'p6', file_pattern: '*.ds2', priority: 128,
            language_id: 1033, asr_profile_id: null, policy_version: 1,
        };
        let items = [];
        const client = fakeClient({
            '/imports/sources': (opts) => {
                if (opts?.method === 'POST') {
                    items = [createdItem];
                    return ok(createdItem);
                }
                return ok({ items, authors: AUTHORS, pools: POOLS });
            },
        });
        const vm = ImportSourceRouting.setup({ client, vue });
        await vue.runMounted();

        vm.startCreate();
        expect(vm.creating.value).toBe(true);
        expect(vm.form.value.file_pattern).toBe('*');
        expect(vm.form.value.priority).toBe(1);
        expect(vm.form.value.language_id).toBe(1031);
        expect(vm.form.value.target_author_user_id).toBeNull();
        vm.form.value.source_ref = 'labor';
        vm.form.value.approved_root = '/srv/dropfolders/labor';
        await vm.save();
        expect(calls(client, '/imports/sources')).toHaveLength(1);
        expect(vm.error.value).toContain('Person');

        vm.form.value.target_author_user_id = 6;
        vm.form.value.target_pool_id = 'p6';
        vm.form.value.file_pattern = '*.ds2';
        vm.form.value.priority = 128;
        vm.form.value.language_id = 1033;
        vm.form.value.asr_profile_id = '   ';
        await vm.save();

        const postCall = client.request.mock.calls.find((c) => c[0] === '/imports/sources' && c[1]?.method === 'POST');
        expect(postCall[1].body).toEqual({
            source_kind: 'folder',
            source_ref: 'labor',
            approved_root: '/srv/dropfolders/labor',
            target_author_user_id: 6,
            target_pool_id: 'p6',
            file_pattern: '*.ds2',
            priority: 128,
            language_id: 1033,
            asr_profile_id: null,
        });
        expect(vm.creating.value).toBe(false);
        expect(vm.sources.value).toEqual([createdItem]);
        expect(vm.notice.value).toBe('Ordner angelegt.');
    });

    it('keeps the create draft on server conflict or disallowed root', async () => {
        const vue = makeVueStub();
        const client = fakeClient({
            '/imports/sources': (opts) => (opts?.method === 'POST' ? { outcome: 'conflict' } : ok({ items: [], authors: AUTHORS, pools: POOLS })),
        });
        const vm = ImportSourceRouting.setup({ client, vue });
        await vue.runMounted();
        vm.startCreate();
        vm.form.value.source_ref = 'dup';
        vm.form.value.approved_root = '/srv/dropfolders/dup';
        vm.form.value.target_author_user_id = 6;
        await vm.save();
        expect(vm.creating.value).toBe(true);
        expect(vm.form.value.source_ref).toBe('dup');
        expect(vm.error.value).toContain('existiert bereits');
    });

    it('edits folder options and device routing without leaking folder fields onto devices', async () => {
        const vue = makeVueStub();
        const folder = {
            id: 'f1', source_kind: 'folder', source_ref: 'labor', approved_root: '/srv/dropfolders/a',
            target_author_user_id: 6, target_pool_id: 'p6', file_pattern: '*.ds2', priority: 128,
            language_id: 1033, asr_profile_id: 'prof-1', policy_version: 1,
        };
        const device = {
            id: 'd1', source_kind: 'device', source_ref: 'usb-1',
            target_author_user_id: 1, target_pool_id: null, policy_version: 2,
        };
        const client = fakeClient({
            '/imports/sources': () => ok({ items: [folder, device], authors: AUTHORS, pools: POOLS }),
            '/imports/sources/f1': () => ok({ ...folder, policy_version: 2 }),
            '/imports/sources/d1': () => ok({ ...device, target_author_user_id: 6, target_pool_id: 'p6', policy_version: 3 }),
        });
        const vm = ImportSourceRouting.setup({ client, vue });
        await vue.runMounted();

        vm.edit(folder);
        vm.form.value.approved_root = '/srv/dropfolders/b';
        vm.form.value.priority = 0;
        vm.form.value.asr_profile_id = '';
        vm.form.value.target_author_user_id = 1;
        vm.onAuthorChange();
        expect(vm.form.value.target_pool_id).toBeNull();
        await vm.save();

        const putFolder = client.request.mock.calls.find((c) => c[0] === '/imports/sources/f1' && c[1]?.method === 'PUT');
        expect(putFolder[1].body).toEqual({
            expected_version: 1,
            target_author_user_id: 1,
            target_pool_id: null,
            approved_root: '/srv/dropfolders/b',
            file_pattern: '*.ds2',
            priority: 0,
            language_id: 1033,
            asr_profile_id: null,
        });
        expect(putFolder[1].idempotencyKey).toBeTruthy();

        vm.edit(device);
        vm.form.value.target_author_user_id = 6;
        vm.onAuthorChange();
        vm.form.value.target_pool_id = 'p6';
        await vm.save();

        const putDevice = client.request.mock.calls.find((c) => c[0] === '/imports/sources/d1' && c[1]?.method === 'PUT');
        expect(putDevice[1].body).toEqual({
            expected_version: 2,
            target_author_user_id: 6,
            target_pool_id: 'p6',
        });
        expect(vm.notice.value).toBe('Importzuordnung gespeichert.');
    });

    it('requires confirmation before removing a folder and ignores device removal', async () => {
        const vue = makeVueStub();
        const folder = { id: 'f1', source_kind: 'folder', source_ref: 'labor', approved_root: '/srv/dropfolders/a', target_author_user_id: 1, target_pool_id: null, policy_version: 1 };
        const device = { id: 'd1', source_kind: 'device', source_ref: 'usb-1', target_author_user_id: 1, target_pool_id: null, policy_version: 1 };
        let items = [folder, device];
        const client = fakeClient({
            '/imports/sources': () => ok({ items, authors: AUTHORS, pools: POOLS }),
            '/imports/sources/f1': (opts) => {
                if (opts?.method === 'DELETE') {
                    items = [device];
                    return { outcome: 'ok', status: 204, data: null };
                }
                return ok(folder);
            },
        });
        const vm = ImportSourceRouting.setup({ client, vue });
        await vue.runMounted();

        vm.askRemove(device);
        expect(vm.confirmDeleteId.value).toBeNull();

        vm.askRemove(folder);
        expect(vm.confirmDeleteId.value).toBe('f1');
        vm.cancelRemove();
        expect(vm.confirmDeleteId.value).toBeNull();
        expect(calls(client, '/imports/sources/f1')).toHaveLength(0);

        vm.askRemove(folder);
        await vm.confirmRemove(folder);
        const del = calls(client, '/imports/sources/f1');
        expect(del).toHaveLength(1);
        expect(del[0][1]).toEqual({ method: 'DELETE' });
        expect(vm.sources.value).toEqual([device]);
        expect(vm.notice.value).toBe('Ordnerkonfiguration entfernt.');
    });

    it('formats priorities, known languages, and preserves unknown language ids', () => {
        expect(priorityLabel(0)).toBe('Bei Gelegenheit');
        expect(priorityLabel(1)).toBe('Normal');
        expect(priorityLabel(128)).toBe('Dringend');
        expect(LANGUAGE_OPTIONS.some((l) => l.value === 1031)).toBe(true);
        expect(languageLabel(1031)).toBe('Deutsch');
        expect(languageLabel(1033)).toBe('Englisch');
        expect(languageLabel(3079)).toBe('Sprache 3079');
    });

    it('uses no browser storage, patient fields, or hard-coded hex colours', () => {
        const src = readFileSync(new URL('../../../static/js/clinic/import-source-routing.js', import.meta.url), 'utf8');
        expect(src).not.toMatch(/localStorage|sessionStorage|indexedDB/);
        expect(src).not.toMatch(/patient_(name|ref|display|reference)/);
        expect(src).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
    });

    it('renders the empty source list via AdminListState', () => {
        const src = readFileSync(new URL('../../../static/js/clinic/import-source-routing.js', import.meta.url), 'utf8');
        expect(src).toMatch(/import\s*\{[^}]*AdminListState[^}]*\}\s*from\s*'\.\/admin-list\.js'/);
        expect(src).toContain('components: { AdminListState }');
        expect(src).toMatch(/<admin-list-state[\s\S]*data-testid="source-routing-empty"/);
        expect(src).not.toMatch(/class="cadm-list-state cadm-list-state--block"/);
    });

    it('saves autosend and EOL filter independently and documents defaults in the template', async () => {
        const src = readFileSync(new URL('../../../static/js/clinic/import-source-routing.js', import.meta.url), 'utf8');
        expect(src).toContain('isr-autosend-hint');
        expect(src).toContain('autosend-state-');
        expect(src).toContain('eol-filter-state-');
        expect(src).toMatch(/Standard: Automatisch versenden aus, Nur beendete Diktate an\./);
        expect(src).toMatch(/<strong>Nächster Ablauf: <\/strong>/);

        const vue = makeVueStub();
        const device = {
            id: 'd1', source_kind: 'device', source_ref: 'usb-1',
            target_author_user_id: 1, target_pool_id: null, policy_version: 1,
            autosend_enabled: false, eol_filter_enabled: true,
        };
        const client = fakeClient({
            '/imports/sources': () => ok({ items: [device], authors: AUTHORS, pools: POOLS }),
            '/imports/sources/d1': () => ok({
                ...device, autosend_enabled: true, eol_filter_enabled: false, policy_version: 2,
            }),
        });
        const vm = ImportSourceRouting.setup({ client, vue });
        await vue.runMounted();

        vm.startCreate();
        expect(vm.form.value.autosend_enabled).toBe(false);
        expect(vm.form.value.eol_filter_enabled).toBe(true);
        vm.cancelForm();

        vm.edit(device);
        expect(vm.form.value.autosend_enabled).toBe(false);
        expect(vm.form.value.eol_filter_enabled).toBe(true);
        vm.form.value.autosend_enabled = true;
        vm.form.value.eol_filter_enabled = false;
        await vm.save();

        const put = client.request.mock.calls.find((c) => c[0] === '/imports/sources/d1' && c[1]?.method === 'PUT');
        expect(put[1].body).toEqual({
            expected_version: 1,
            autosend_enabled: true,
            eol_filter_enabled: false,
        });
        expect(vm.notice.value).toBe('Importzuordnung gespeichert.');
    });
});

describe('import findings of WP-ACC-11', () => {
    it('shows a removed end of recording differently from a never completed one', async () => {
        const { completionView, IMPORT_TEMPLATE, TEXT } = await import('../../../static/js/clinic/compose-import.js');
        expect(completionView('unknown', '2026-11-18T07:00:00Z').label).toBe('Zurückgenommen');
        expect(completionView('unknown').label).toBe('Unbekannt');
        expect(TEXT.instructionUnsupported).toContain('nicht unterstützt');
        expect(IMPORT_TEMPLATE).toContain('data-testid="instruction-unsupported"');
        expect(IMPORT_TEMPLATE).toContain("'#/diktat/' + encodeURIComponent(item.predecessor_dictation_id)");
    });
});

describe('import list search', () => {
    it('narrows the shown intents by source or status label and leaves the loaded list untouched', async () => {
        const { ImportView } = await import('../../../static/js/clinic/compose-import.js');
        const intents = [{ id: '1', source_ref: 'station-nord', status: 'OPEN' }, { id: '2', source_ref: 'station-sued', status: 'OPEN' }];
        const vue = { ref: (value) => ({ value }), computed: (get) => ({ get value() { return get(); } }), reactive: (o) => o };
        const view = ImportView.setup({ client: fakeClient({}), currentUser: { id: 1 }, vue: { ...vue, watch: () => {} } });
        view.c.state.intents = intents;
        view.intentQuery.value = 'NORD';
        expect(view.shownIntents().map((row) => row.id)).toEqual(['1']);
        view.intentQuery.value = '';
        expect(view.shownIntents()).toHaveLength(2);
        expect(view.c.state.intents).toBe(intents);
    });
});

describe('import registration and assignment dialogs', () => {
    it('keeps the station form and the assignment picker in dialog.clinic-dialog with one trigger each', () => {
        const T = IMPORT_TEMPLATE;
        expect(T).toMatch(/<dialog id="civ-enroll" ref="enrollDialog" class="clinic-dialog"[^>]*@cancel\.prevent="cancelEnroll\(\)">\s*<form[^>]*name="display_name"|<dialog id="civ-enroll"[\s\S]*?name="display_name"/);
        expect(T.match(/<button[^>]*>Importstation registrieren<\/button>/g)).toHaveLength(1);
        expect(T).not.toMatch(/<form v-if="c\.state\.enrollmentOpen" id="civ-enroll"/);
        expect(T).toMatch(/<dialog id="civ-assign" ref="assignDialog" class="clinic-dialog"[^>]*@cancel\.prevent="cancelAssignDialog\(\)">[\s\S]*data-testid="confirm-assign"/);
        expect(T).not.toContain('<tr v-if="c.state.pending === item.id">');
        expect(T).toMatch(/data-testid="reload" class="btn btn--ghost"/);
    });
});
