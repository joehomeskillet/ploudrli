import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
import {
    assignmentError, authorMismatchText, createDevicesController, DEVICES_TEMPLATE, DevicesView, filterDevices, jobPhrase,
    personLabel, profileDraft, registerDevicesView, settingRows, settingsFromDraft, sortDevices,
    syncLabel, transferLabel,
} from '../../../static/js/clinic/compose-devices.js';

const ok = (data) => ({ outcome: 'ok', data });
const source = () => ['compose-devices.js', 'compose-devices-model.js'].map((name) => readFileSync(new URL(`../../../static/js/clinic/${name}`, import.meta.url), 'utf8')).join('\n');

const anna = { user_id: 7, display_name: 'Anna Beispiel', kind: 'personal', valid_from: '2026-12-01T08:00:00Z' };
const benno = { user_id: 8, display_name: 'Benno Beispiel', kind: 'shared', valid_from: '2026-12-01T08:00:00Z' };
const carla = { user_id: 9, display_name: 'Carla Beispiel', kind: 'shared', valid_from: '2026-12-01T08:00:00Z' };

function device(extra) {
    return {
        device_id: '11111111-1111-4111-8111-111111111111',
        device_type: 'SpeechMike', serial: 'SM-100', label: null, status: 'active',
        profile_id: null, last_seen_at: '2026-12-04T09:00:00Z', last_station_name: 'Station Nord',
        newly_detected: true, assignment_kind: null, assignments: [], desired: null, latest_state: null,
        secret_set: false, sync_status: 'not_read', unsupported_capabilities: [], firmware_status: 'unknown',
        firmware_target_version: null, active_jobs: [], read_only: false, ...extra,
    };
}

describe('device admin helpers', () => {
    it('names the assigned person without treating a shared device as one person', () => {
        expect(personLabel(device({}))).toBe('Noch niemand zugeordnet');
        expect(personLabel(device({ assignments: [anna], assignment_kind: 'personal', newly_detected: false }))).toBe('Anna Beispiel');
        expect(personLabel(device({ assignments: [benno, carla], assignment_kind: 'shared' }))).toBe('Geteilt (2 Personen)');
    });

    it('keeps transfer status honest when no job exists and lets a failed job win', () => {
        expect(transferLabel(device({ sync_status: 'not_read' }))).toBe('Noch keine Übertragung');
        expect(transferLabel(device({ sync_status: 'in_sync' }))).toBe('übertragen');
        expect(transferLabel(device({ sync_status: 'in_progress', active_jobs: [{ status: 'OPEN', kind: 'apply_settings' }] }))).toBe('ausstehend');
        expect(transferLabel(device({ sync_status: 'unknown' }))).toBe('fehlgeschlagen');
        const failed = device({
            sync_status: 'in_sync',
            jobs: [{ kind: 'apply_settings', status: 'FAILED', result: { outcome: 'failed' } }],
        });
        expect(transferLabel(failed)).toBe('fehlgeschlagen');
        expect(syncLabel('drifted')).toBe('Weicht ab');
        expect(syncLabel('in_sync')).toBe('Stimmt überein');
    });

    it('phrases jobs in plain language', () => {
        expect(jobPhrase({ kind: 'apply_settings', status: 'OPEN' })).toBe('Einstellungen: ausstehend');
        expect(jobPhrase({ kind: 'apply_settings', status: 'DONE', result: { outcome: 'applied' } })).toBe('Einstellungen: übertragen');
        expect(jobPhrase({ kind: 'read_state', status: 'DONE', result: { outcome: 'failed' } })).toContain('fehlgeschlagen');
        expect(jobPhrase({ kind: 'update_firmware', status: 'UNKNOWN', result: { outcome: 'unknown' } })).toContain('Gerätesoftware');
    });

    it('sorts new devices first and filters deviations without dropping the search', () => {
        const fresh = device({ device_id: 'a', newly_detected: true, label: 'Neu' });
        const known = device({ device_id: 'b', newly_detected: false, label: 'Alt', sync_status: 'in_sync', assignments: [anna] });
        const drifted = device({ device_id: 'c', newly_detected: false, label: 'Alt zwei', serial: 'SM-9', sync_status: 'drifted' });
        expect(sortDevices([known, fresh]).map((row) => row.device_id)).toEqual(['a', 'b']);
        expect(filterDevices([fresh, known, drifted], 'anna', false).map((row) => row.device_id)).toEqual(['b']);
        expect(filterDevices([fresh, known, drifted], '', true).map((row) => row.device_id)).toEqual(['c']);
        expect(filterDevices([fresh, known, drifted], 'fehlt', false)).toEqual([]);
    });

    it('checks assignment size and the closed settings shape', () => {
        expect(assignmentError('personal', [])).toMatch(/genau eine Person/);
        expect(assignmentError('personal', [7])).toBe('');
        expect(assignmentError('shared', [7])).toMatch(/mindestens zwei/);
        expect(assignmentError('shared', [])).toBe('');
        expect(assignmentError('shared', [7, 8])).toBe('');
        const built = settingsFromDraft({ name: 'Station', authors: 'AB, CD', defaultAuthor: 'AB', encryption: true, minutes: 10 });
        expect(built.settings).toEqual({
            author_list: { authors: ['AB', 'CD'], default: 'AB' },
            recording_encryption: { enabled: false },
            power_saving: { standby_after_minutes: 10 },
        });
        expect(settingsFromDraft({ name: '', authors: 'AB', defaultAuthor: '', encryption: false, minutes: 15 }).error).toMatch(/Namen/);
        expect(settingsFromDraft({ name: 'Station', authors: 'AB, AB', defaultAuthor: 'AB', encryption: false, minutes: 15 }).error).toMatch(/doppelt/);
        expect(settingsFromDraft({ name: 'Station', authors: 'AB', defaultAuthor: 'AB', encryption: false, minutes: 7 }).error).toMatch(/Minuten/);
    });

    it('compares desired and read settings without a password value', () => {
        const row = device({
            desired: { settings: { author_list: { authors: ['AB'], default: 'AB' }, recording_encryption: { enabled: true }, power_saving: { standby_after_minutes: 15 } } },
            latest_state: { settings: { author_list: { authors: ['AB'], default: 'AB' }, recording_encryption: { enabled: false, password_set: true }, power_saving: { standby_after_minutes: 15 } }, capabilities: {} },
            unsupported_capabilities: ['power_saving'],
        });
        const rows = settingRows(row);
        expect(rows.find((item) => item.key === 'author_list').match).toBe('Ja');
        expect(rows.find((item) => item.key === 'recording_encryption').match).toBe('Nein');
        expect(rows.find((item) => item.key === 'power_saving').match).toBe('Kann dieses Gerät nicht');
        expect(settingRows(device({})).every((item) => item.match === 'Noch nicht gelesen')).toBe(true);
        expect(JSON.stringify(rows)).not.toMatch(/password/);
    });
});

describe('device admin controller', () => {
    function harness(handler) {
        const requests = [];
        const client = {
            request: vi.fn(async (path, opts) => {
                requests.push({ path, opts });
                return handler(path, opts || {});
            }),
        };
        const adminClient = { request: vi.fn(async () => ok({ users: [
            { id: 7, username: 'anna', name: 'Anna Beispiel', status: 'active' },
            { id: 8, username: 'bn', name: 'Benno Beispiel', status: 'active' },
            { id: 9, username: 'weg', name: 'Gesperrt Beispiel', status: 'disabled' },
        ] })) };
        const c = createDevicesController({ client, adminClient, reactive: (value) => value });
        return { c, requests, adminClient };
    }

    const list = () => ok({
        read_only: false,
        items: [
            device({ device_id: 'known', newly_detected: false, label: 'Alt', last_seen_at: '2026-12-04T10:00:00Z' }),
            device({ device_id: 'fresh', label: null, newly_detected: true }),
        ],
    });

    it('loads the list, keeps a 404 visible and withholds the page only on 403', async () => {
        const denied = harness(() => ({ outcome: 'permission', code: 'forbidden' }));
        await denied.c.load();
        expect(denied.c.state.phase).toBe('denied');

        const missing = harness(() => ({ outcome: 'UNKNOWN', message: 'Das Ergebnis ist unbekannt.' }));
        await missing.c.load();
        expect(missing.c.state.phase).toBe('error');

        const ready = harness((path) => (path === '/admin/clinic/devices' ? list() : ok({})));
        await ready.c.load();
        expect(ready.c.state.items.map((row) => row.device_id)).toEqual(['fresh', 'known']);
        expect(ready.c.visible).toHaveLength(2);
        ready.c.state.query = 'Alt';
        expect(ready.c.visible.map((row) => row.device_id)).toEqual(['known']);
        ready.c.resetFilters();
        expect(ready.c.state.query).toBe('');
    });

    it('saves an assignment only after the consequence is accepted', async () => {
        const detail = device({
            device_id: 'known', label: 'Alt', newly_detected: false, assignments: [], profile_id: null,
        });
        const { c, requests } = harness((path, opts) => {
            if (path === '/admin/clinic/devices') return list();
            if (opts.method === 'PUT') return ok({ device_id: 'known', kind: 'personal', assignments: [anna] });
            return ok(detail);
        });
        await c.load();
        await c.openDevice('known');
        expect(c.state.users.map((user) => user.id)).toEqual([7, 8]);
        c.state.userQuery = ' ANNA BEISPIEL ';
        expect(c.userChoices).toEqual([{ id: 7, name: 'Anna Beispiel' }]);
        c.state.userChoice = 7;
        c.chooseUser();
        c.askAssign();
        expect(c.state.dialog.text).toMatch(/keine zusätzlichen Rechte/);
        expect(c.state.dialog.text).toContain('Anna Beispiel');
        expect(requests.some((call) => (call.opts || {}).method === 'PUT')).toBe(false);
        await c.confirmDialog();
        const put = requests.find((call) => (call.opts || {}).method === 'PUT');
        expect(put.path).toBe('/admin/clinic/devices/known/assignments');
        expect(put.opts.body).toEqual({ kind: 'personal', user_ids: [7] });
        expect(c.state.notice).toMatch(/gespeichert/);
    });

    it('creates a preset and links it, and does not enqueue a transfer', async () => {
        const detail = device({
            device_id: 'known', label: 'Alt', newly_detected: false, device_type: 'SpeechMike',
        });
        const { c, requests } = harness((path, opts) => {
            if (path === '/admin/clinic/devices') return list();
            if (opts.method === 'POST') return ok({ profile_id: 'p1', name: 'Station', revision: 1, settings: opts.body.settings });
            if (opts.method === 'PATCH') return ok(detail);
            return ok(detail);
        });
        await c.load();
        await c.openDevice('known');
        expect(profileDraft(c.state.detail).name).toBe('');
        expect(c.profileDirty).toBe(true);
        c.state.draft.name = 'Station';
        c.state.draft.authors = 'AB';
        c.askProfile();
        await c.confirmDialog();
        const post = requests.find((call) => (call.opts || {}).method === 'POST');
        expect(post.path).toBe('/admin/clinic/devices/profiles');
        expect(post.opts.body.settings.recording_encryption).toEqual({ enabled: false });
        expect(post.opts.body.settings.author_list.default).toBe('AB');
        const patch = requests.find((call) => (call.opts || {}).method === 'PATCH');
        expect(patch.opts.body).toEqual({ profile_id: 'p1' });
        expect(requests.some((call) => String(call.path).includes('/jobs'))).toBe(false);
    });

    it('offers to save an older preset with the fixed encryption setting', async () => {
        const settings = {
            author_list: { authors: ['AB'], default: 'AB' },
            recording_encryption: { enabled: true },
            power_saving: { standby_after_minutes: 15 },
        };
        const detail = device({ device_id: 'known', profile_id: 'p1', desired: { name: 'Station', revision: 2, settings } });
        const { c, requests } = harness((path) => path === '/admin/clinic/devices' ? list() : ok(detail));
        await c.load();
        await c.openDevice('known');
        expect(c.profileDirty).toBe(true);
        c.askProfile();
        await c.confirmDialog();
        const put = requests.find((call) => call.opts?.method === 'PUT');
        expect(put.path).toBe('/admin/clinic/devices/profiles/p1');
        expect(put.opts.body).toEqual({
            expected_revision: 2, name: 'Station', settings: { ...settings, recording_encryption: { enabled: false } },
        });
    });
});

describe('device admin view contract', () => {
    it('registers the component and does not mention a PIN or a manual transfer', () => {
        const app = { component: vi.fn() };
        registerDevicesView(app);
        expect(app.component).toHaveBeenCalledWith('clinic-devices-view', DevicesView);
        expect(DEVICES_TEMPLATE).toContain('data-testid="clinic-devices-view"');
        expect(DEVICES_TEMPLATE).toContain('Nur Abweichungen');
        expect(DEVICES_TEMPLATE).toContain('Zuordnung speichern');
        expect(DEVICES_TEMPLATE).toContain('data-testid="device-author-mismatch"');
        const mismatch = device({ sync_status: 'in_sync', author_mismatch: true, reported_author: 'CD', assigned_author: 'AB' });
        const matching = device({ sync_status: 'in_sync', author_mismatch: false });
        expect(filterDevices([matching, mismatch], '', true)).toEqual([mismatch]);
        expect(authorMismatchText(mismatch)).toBe('Das Gerät meldet «CD». Zugeordnet ist «AB».');
        expect(authorMismatchText(device({ author_mismatch: true, reported_author: 'CD' }))).toContain('kein Kürzel');
        expect(DEVICES_TEMPLATE).toContain('<dialog ref="dlg" class="clinic-dialog"');
        expect(DEVICES_TEMPLATE).not.toContain('oc-save-dialog');
        expect(DEVICES_TEMPLATE).not.toMatch(/PIN|pin_lock|Einstellungen übertragen/);
        expect(source()).not.toMatch(/PIN|pin_lock/);
        expect(DEVICES_TEMPLATE).not.toContain('role="tab"');
    });
});
