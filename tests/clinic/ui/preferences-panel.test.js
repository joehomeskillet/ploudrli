import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
import { createCentralPreferencesComponent, createPreferencesComponent } from '../../../static/js/clinic/preferences-ui.js';

function ok(data) {
    return { outcome: 'ok', status: 200, data, message: '' };
}
function bad(outcome, code, status, message) {
    return { outcome, status, code, message: message || 'msg ' + outcome };
}

// Minimal Vue stand-in for the node environment: refs, computed and lifecycle hooks only.
function fakeVue() {
    const mounted = [];
    const unmounted = [];
    const box = (value) => ({ value });
    return {
        mounted,
        unmounted,
        ref: box,
        shallowRef: box,
        computed: (fn) => ({ get value() { return fn(); } }),
        onMounted: (fn) => mounted.push(fn),
        onBeforeUnmount: (fn) => unmounted.push(fn),
    };
}

function makeClient(routes) {
    const calls = [];
    return {
        calls,
        switchContext: vi.fn(),
        request: vi.fn(async (path, options) => {
            const method = (options && options.method) || 'GET';
            calls.push({ path, method, body: options && options.body });
            const handler = routes[method + ' ' + path];
            return handler ? handler(options) : bad('UNKNOWN', 'UNKNOWN', null);
        }),
    };
}

const DEFAULT = {
    version: 2, mode: 'person', target_ids: ['7'], choice: 'open',
    overrides: { person: ['7', '8'], staff_pool: ['p1'], self_correction: true },
};
const WS = {
    values: { theme_dark_mode: true, ui_language: 'de' },
    origins: { theme_dark_mode: 'workstation', ui_language: 'central' },
    version: 3,
};

function routes(extra) {
    return Object.assign({
        'GET /preferences/recipient-default': () => ok(DEFAULT),
        'GET /preferences/workstations/ws1': () => ok(WS),
    }, extra || {});
}

async function mountPanel(client, props) {
    const Vue = fakeVue();
    const comp = createPreferencesComponent(Vue, client, props || { workstationId: 'ws1' });
    const bindings = comp.setup();
    for (const fn of Vue.mounted) await fn();
    return { comp, b: bindings, Vue };
}

describe('preferences panel component', () => {
    it('renders German labels, accessible markup and read-only locked values', async () => {
        const { comp, b } = await mountPanel(makeClient(routes()));
        expect(b.loading.value).toBe(false);
        const v = b.view.value;
        expect(v.title).toBe('Persönliche Vorgaben');
        expect(v.modes.find((m) => m.selected).value).toBe('person');
        expect(v.settings.find((s) => s.key === 'ui_language')).toMatchObject({ locked: true, lockedLabel: 'Zentral festgelegt' });
        expect(comp.template).toContain('role="radiogroup"');
        expect(comp.template).toContain('role="alert"');
        expect(comp.template).toContain('aria-live="polite"');
        expect(comp.template).toContain('@keydown');
        expect(comp.template).toContain('type="submit"');
        // Locked values render as output, never as an input.
        expect(comp.template).toContain('clinic-preferences-locked-');
        expect(comp.template.split('v-if="s.locked"')[1].split('</template>')[0]).not.toContain('<input');
        const source = readFileSync(new URL('../../../static/js/clinic/preferences-ui.js', import.meta.url), 'utf8');
        expect(source).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
        expect(source).not.toMatch(/\brgba?\(/);
        expect(b.controller.setWorkstationValue('ui_language', 'fr')).toBe(false);
    });

    it('saves a changed default with the expected version and shows a success notice', async () => {
        const puts = [];
        const client = makeClient(routes({
            'PUT /preferences/recipient-default': (o) => { puts.push(o.body); return ok({ version: 3 }); },
        }));
        const { comp, b } = await mountPanel(client);
        b.controller.setMode('staff_pool');
        b.controller.setTarget('p1');
        expect(b.view.value.dirty).toBe(true);
        expect(await b.onSave('recipient')).toBe(true);
        expect(puts).toEqual([{ mode: 'staff_pool', target_ids: ['p1'], choice: 'open', expected_version: 2 }]);
        expect(b.view.value.notice).toBe('Gespeichert.');
        expect(comp.template).toContain('banner banner--success');
        expect(b.busy.value).toBe(false);
    });

    it('keeps workstation edits in their own form until that form is saved', async () => {
        const wsPuts = [];
        const client = makeClient(routes({
            'PUT /preferences/recipient-default': () => ok({ version: 3 }),
            'PUT /preferences/workstations/ws1': (o) => { wsPuts.push(o.body); return ok({ version: 4 }); },
        }));
        const { b } = await mountPanel(client);
        b.controller.setMode('all_eligible');
        b.controller.setWorkstationValue('theme_dark_mode', false);
        expect(await b.onSave('recipient')).toBe(true);
        expect(wsPuts).toEqual([]);
        expect(b.view.value.workstationDirty).toBe(true);
        expect(await b.onSave('workstation')).toBe(true);
        expect(wsPuts).toEqual([{ changes: { theme_dark_mode: false }, expected_version: 3 }]);
    });

    it('discards only the current draft and writes only changed editable values', async () => {
        let saved = { ...WS.values };
        const client = makeClient(routes({
            'GET /preferences/workstations/ws1': () => ok({ ...WS, values: saved }),
            'PUT /preferences/workstations/ws1': ({ body }) => {
                saved = { ...saved, ...body.changes };
                return ok({ version: 4 });
            },
        }));
        const { b } = await mountPanel(client);
        b.controller.setWorkstationValue('theme_dark_mode', true);
        expect(b.view.value.dirty).toBe(false);
        b.controller.setWorkstationValue('theme_dark_mode', false);
        b.controller.cancel();
        expect(b.view.value.settings.find((field) => field.key === 'theme_dark_mode').value).toBe(true);
        expect(client.calls.filter(({ method }) => method === 'PUT')).toEqual([]);
        b.controller.setWorkstationValue('theme_dark_mode', false);
        expect(b.controller.setWorkstationValue('ui_language', 'fr')).toBe(false);
        expect(await b.onSave('workstation')).toBe(true);
        b.controller.setWorkstationValue('theme_dark_mode', true);
        b.controller.cancel();
        expect(b.view.value.settings.find((field) => field.key === 'theme_dark_mode').value).toBe(false);
        expect(client.calls.filter(({ method }) => method === 'PUT').map(({ body }) => body)).toEqual([
            { changes: { theme_dark_mode: false }, expected_version: 3 },
        ]);
    });

    it('shows the server refusal on 403 and sends no retry offer', async () => {
        const client = makeClient(routes({
            'PUT /preferences/recipient-default': () => bad('permission', 'RECIPIENT_NOT_ELIGIBLE', 403, 'Nicht erlaubt'),
        }));
        const { comp, b } = await mountPanel(client);
        b.controller.setMode('all_eligible');
        expect(await b.onSave('recipient')).toBe(false);
        const v = b.view.value;
        expect(v.error).toMatchObject({ outcome: 'permission', retryable: false });
        expect(comp.template).toContain('banner banner--danger');
        expect(comp.template).toContain('v-if="view.error && view.error.retryable &&');
    });

    it('keeps the draft on a 409 stale version and reload resolves it', async () => {
        let version = 2;
        const client = makeClient(routes({
            'GET /preferences/recipient-default': () => ok(Object.assign({}, DEFAULT, { version })),
            'PUT /preferences/recipient-default': () => bad('conflict', 'STALE_VERSION', 409),
        }));
        const { b } = await mountPanel(client);
        b.controller.setMode('all_eligible');
        expect(await b.onSave('recipient')).toBe(false);
        expect(b.view.value.error.message).toBe('Der Stand ist veraltet. Bitte neu laden.');
        expect(b.controller.state.draft.mode).toBe('all_eligible');
        version = 5;
        await b.controller.load();
        expect(b.controller.state.version).toBe(5);
        expect(b.view.value.error).toBe(null);
        expect(b.view.value.modes.find((m) => m.selected).value).toBe('person');
    });

    it('offers retry after a network failure and the retry saves', async () => {
        let fail = true;
        const client = makeClient(routes({
            'PUT /preferences/recipient-default': () => {
                if (fail) { fail = false; return bad('network', 'NETWORK', null); }
                return ok({ version: 3 });
            },
        }));
        const { b } = await mountPanel(client);
        b.controller.setChoice('staff_pools_only');
        expect(await b.onSave('recipient')).toBe(false);
        expect(b.view.value.error.retryable).toBe(true);
        expect(await b.onSave('recipient')).toBe(true);
        expect(client.calls.filter((x) => x.method === 'PUT')).toHaveLength(2);
        expect(b.view.value.error).toBe(null);
    });

    it('surfaces a refused load and Escape discards the draft', async () => {
        const denied = await mountPanel(makeClient({
            'GET /preferences/recipient-default': () => bad('permission', 'FORBIDDEN', 403, 'Kein Zugriff'),
        }), {});
        expect(denied.b.view.value.error).toMatchObject({ outcome: 'permission', message: 'Kein Zugriff' });
        expect(denied.b.loading.value).toBe(false);

        const { comp, b } = await mountPanel(makeClient(routes()));
        b.controller.setMode('all_eligible');
        expect(comp.template).toContain('@keydown.esc="onCancel(\'recipient\')"');
        b.onCancel('recipient');
        expect(b.controller.state.draft.mode).toBe('person');
        expect(b.view.value.dirty).toBe(false);
    });

    it('stops listening on unmount', async () => {
        const { Vue, b } = await mountPanel(makeClient(routes()));
        const before = b.view.value;
        for (const fn of Vue.unmounted) fn();
        b.controller.setMode('all_eligible');
        expect(b.view.value).toBe(before);
    });
});

describe('central preferences component', () => {
    const central = {
        workstation_locks: { theme_dark_mode: false },
        presets: {},
        preset_defaults: { priority: 1, use_speech_recognition: true, with_approval: false },
    };

    async function mountCentral(extra = {}) {
        const client = makeClient({ 'GET /preferences/central': () => ok(structuredClone(central)), ...extra });
        const Vue = fakeVue();
        const comp = createCentralPreferencesComponent(Vue, client);
        const b = comp.setup();
        await Vue.mounted[0]();
        return { b, client, comp };
    }

    it('hides the editor when the central server gate refuses access', async () => {
        const { b, client, comp } = await mountCentral({
            'GET /preferences/central': () => bad('permission', 'FORBIDDEN', 403),
        });
        expect(comp.template).toContain('v-if="!denied"');
        expect(b.denied.value).toBe(true);
        expect(b.data.value).toBeNull();
        expect(await b.save()).toBe(false);
        expect(client.calls.map(({ method }) => method)).toEqual(['GET']);
    });

    it('shows false as a lock, saves it as a boolean and confirms before removing it', async () => {
        const { b, client } = await mountCentral({
            'PUT /preferences/workstation-locks/theme_dark_mode': () => ok(null),
            'DELETE /preferences/workstation-locks/theme_dark_mode': () => ok(null),
        });
        const confirm = vi.fn().mockReturnValueOnce(false).mockReturnValueOnce(true);
        vi.stubGlobal('window', { confirm });
        try {
            b.select('theme_dark_mode');
            expect(b.currentStatus.value).toBe('Gesperrter Wert: Aus');
            expect(await b.save()).toBe(true);
            expect(await b.remove()).toBe(false);
            expect(b.hasOverride.value).toBe(true);
            expect(await b.remove()).toBe(true);
            expect(confirm).toHaveBeenCalledTimes(2);
            expect(b.currentStatus.value).toBe('Nicht zentral gesperrt: Jede Person stellt diesen Wert selbst ein.');
            expect(b.notice.value).toContain('entfernt');
            expect(client.calls.slice(1)).toEqual([
                { path: '/preferences/workstation-locks/theme_dark_mode', method: 'PUT', body: { value: false } },
                { path: '/preferences/workstation-locks/theme_dark_mode', method: 'DELETE', body: undefined },
            ]);
        } finally {
            vi.unstubAllGlobals();
        }
    });

    it('preserves the draft on failure and saves typed presets independently', async () => {
        const priority = vi.fn().mockReturnValueOnce(bad('validation', 'bad_value', 400, 'Ungültiger Wert'))
            .mockReturnValueOnce(ok(null));
        const { b, client } = await mountCentral({
            'PUT /preferences/presets/priority': priority,
            'PUT /preferences/presets/with_approval': () => ok(null),
        });
        b.select('priority');
        expect(b.currentStatus.value).toBe('Standardwert: Normal');
        b.draftValue.value = 128;
        b.draftLocked.value = true;
        expect(await b.save()).toBe(false);
        expect(b.error.value).toBe('Ungültiger Wert');
        expect(b.currentStatus.value).toContain('Normal');
        expect(b.draftValue.value).toBe(128);
        expect(await b.save()).toBe(true);
        expect(b.currentStatus.value).toBe('Gesperrter Wert: Dringend');
        b.select('with_approval');
        b.draftValue.value = true;
        expect(await b.save()).toBe(true);
        expect(b.currentStatus.value).toBe('Änderbare Vorgabe: Ein');
        b.select('use_speech_recognition');
        expect(b.hasOverride.value).toBe(false);
        expect(client.calls.slice(1).map(({ body }) => body)).toEqual([
            { value: 128, is_locked: true }, { value: 128, is_locked: true }, { value: true, is_locked: false },
        ]);
    });

    it('discards the draft back to the confirmed value without a request', async () => {
        const { b, client } = await mountCentral();
        b.select('priority');
        b.draftValue.value = 128;
        b.draftLocked.value = true;
        expect(b.dirty.value).toBe(true);
        b.discard();
        expect([b.draftValue.value, b.draftLocked.value, b.dirty.value]).toEqual([1, false, false]);
        expect(client.calls.map(({ method }) => method)).toEqual(['GET']);
    });

    it('shows Herkunft for system, central locked and locally allowed values (PAR-CFG-001)', async () => {
        const { b, comp } = await mountCentral({
            'GET /preferences/central': () => ok({
                workstation_locks: { theme_dark_mode: false },
                presets: { priority: { value: 128, is_locked: true }, with_approval: { value: true, is_locked: false } },
                preset_defaults: { priority: 1, use_speech_recognition: true, with_approval: false },
            }),
        });
        expect(comp.template).toContain('data-testid="central-origin"');
        expect(comp.template).toContain('Herkunft:');
        expect(comp.template).toContain('admin-list-state');
        expect(comp.template).toContain('Erneut laden');
        expect(comp.template).toContain('Aktualisieren');
        expect(comp.template).toContain('data-clinic-icon="reload"');
        expect(comp.template).toContain('Wert festlegen und sperren');
        expect(comp.template).toContain('Vorgabe speichern');
        expect(comp.template).not.toContain('Neu laden');
        b.select('priority');
        expect(b.originLabel.value).toBe('Zentrale Vorgabe (gesperrt)');
        b.select('with_approval');
        expect(b.originLabel.value).toBe('Zentrale Vorgabe (änderbar)');
        b.select('use_speech_recognition');
        expect(b.originLabel.value).toBe('Systemvorgabe');
        b.select('theme_dark_mode');
        expect(b.originLabel.value).toBe('Zentral festgelegt');
        b.select('ui_language');
        expect(b.originLabel.value).toBe('Lokal erlaubt');
    });

    it('keeps the open setting when a switch is declined and keeps the draft on a conflict', async () => {
        const { b } = await mountCentral({
            'PUT /preferences/presets/priority': () => bad('conflict', 'conflict', 409, 'Konflikt'),
        });
        b.select('priority');
        b.draftValue.value = 128;
        vi.stubGlobal('window', { confirm: vi.fn(() => false) });
        try {
            await b.select('with_approval');
            expect(b.key.value).toBe('priority');
            expect(b.draftValue.value).toBe(128);
            expect(await b.save()).toBe(false);
            expect(b.draftValue.value).toBe(128);
            expect(b.error.value).toContain('bleibt erhalten');
        } finally {
            vi.unstubAllGlobals();
        }
    });

    it('asks with the app dialog, not the browser confirm, before a switch discards a draft (AWP-07 M-05)', async () => {
        const { b } = await mountCentral();
        b.select('priority');
        b.draftValue.value = 128;
        const confirmDialog = vi.fn(async () => false);
        const confirm = vi.fn(() => true);
        vi.stubGlobal('window', { confirmDialog, confirm });
        try {
            await b.select('with_approval');
            expect(confirmDialog).toHaveBeenCalledOnce();
            expect(confirmDialog.mock.calls[0][0]).toMatchObject({ confirmLabel: 'Änderungen verwerfen', cancelLabel: 'Weiter bearbeiten' });
            expect(confirm).not.toHaveBeenCalled();
            expect(b.key.value).toBe('priority');
            expect(b.draftValue.value).toBe(128);
        } finally {
            vi.unstubAllGlobals();
        }
    });

    it('removes a workflow override without touching workstation locks', async () => {
        const { b, client } = await mountCentral({
            'GET /preferences/central': () => ok({ ...structuredClone(central), presets: { with_approval: { value: true, is_locked: false } } }),
            'DELETE /preferences/presets/with_approval': () => ok(null),
        });
        vi.stubGlobal('window', { confirm: vi.fn(() => true) });
        try {
            b.select('with_approval');
            expect(await b.remove()).toBe(true);
            expect(b.currentStatus.value).toBe('Standardwert: Aus');
            expect(client.calls.at(-1)).toEqual({ path: '/preferences/presets/with_approval', method: 'DELETE', body: undefined });
            b.select('theme_dark_mode');
            expect(b.currentStatus.value).toBe('Gesperrter Wert: Aus');
        } finally {
            vi.unstubAllGlobals();
        }
    });
});
