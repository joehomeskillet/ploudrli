import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
import {
    createSettingsController, LABELS, ORIGIN_LABELS, originLabel, registerSettingsView, SettingsView, SETTINGS_TEMPLATE,
} from '../../../static/js/clinic/compose-settings.js';
import { createPreferencesComponent } from '../../../static/js/clinic/preferences-ui.js';
import { CorrectionModes } from '../../../static/js/clinic/correction-modes-ui.js';

const ok = (data) => ({ outcome: 'ok', status: 200, data });
const denied = { outcome: 'permission', status: 403, code: 'FORBIDDEN', message: 'Keine Berechtigung' };

// Shapes of routes_preferences.py (recipient-default, workstations/<id>, correction-mode).
const DEFAULT = { version: 2, mode: 'person', target_ids: ['9'], choice: 'open', overrides: { person: ['9'], staff_pool: [] } };
const WORKSTATION = {
    values: { audio_player_position: 'top', keyboard_shortcuts: true, show_timestamps_simple_view: true,
        ui_language: 'de', ui_theme: 'focus', theme_color_scheme: 'blue', theme_dark_mode: false },
    origins: { audio_player_position: 'workstation', keyboard_shortcuts: 'central', show_timestamps_simple_view: 'ceiling',
        ui_language: 'central', ui_theme: 'workstation', theme_color_scheme: 'workstation', theme_dark_mode: 'workstation' },
    version: 4,
};

function fakeVue() {
    const hooks = { mounted: [], unmount: [], watchers: [] };
    return {
        hooks,
        reactive: (o) => o,
        ref: (v) => ({ value: v }),
        shallowRef: (v) => ({ value: v }),
        markRaw: (o) => o,
        computed: (fn) => ({ get value() { return fn(); } }),
        watch: (getter, cb) => hooks.watchers.push({ getter, cb }),
        onMounted: (fn) => hooks.mounted.push(fn),
        onBeforeUnmount: (fn) => hooks.unmount.push(fn),
    };
}

function fakeClient(handler) {
    return {
        request: vi.fn(async (path, opts) => (handler ? handler(path, opts) : ok({}))),
        command: vi.fn(async () => ok({})),
        switchContext: vi.fn(),
    };
}

const routes = (path) => {
    if (path === '/preferences/recipient-default') return ok(DEFAULT);
    if (path === '/preferences/workstations/ws-1') return ok(WORKSTATION);
    if (path === '/preferences/correction-mode') return ok({ mode: 'type_while_playing', version: 1 });
    return ok({});
};

describe('settings view composition', () => {
    it('orders the visible cards by author-pool membership and opens only one section', async () => {
        for (const [overrides, expected] of [
            [{}, ['recipient', 'summaries', 'notices', 'devices', 'shortcuts']],
            [null, ['summaries', 'devices', 'shortcuts', 'notices']],
        ]) {
            const vue = fakeVue();
            const client = fakeClient(() => ok({ mode: 'staff_pool', target_ids: ['pool-1'], overrides,
                default_targets: { staff_pools: [{ id: 'pool-1', name: 'Sekretariat Bern' }] } }));
            const view = SettingsView.setup({ client, currentUser: { id: 7 }, vue });
            await view.client.request('/preferences/recipient-default');
            expect(view.cards.value.filter((card) => card !== 'recipient' || view.hasRecipientCard.value)).toEqual(expected);
            expect(view.summaries.value.recipient).toBe('Ihre Berichte gehen an: Sekretariat Bern');
            expect(view.open.value).toBeNull();
            view.toggle('devices');
            expect(view.open.value).toBe('devices');
            view.toggle('shortcuts');
            expect(view.open.value).toBe('shortcuts');
            view.toggle('shortcuts');
            expect(view.open.value).toBeNull();
        }
    });

    it('offers a row reset only for a custom shortcut and translates the display only', async () => {
        const defaults = { play_pause: 'Alt+Shift+Space', rewind: 'Alt+Shift+ArrowLeft' };
        const vue = fakeVue();
        const client = fakeClient(() => ok({ defaults, bindings: { ...defaults, play_pause: 'Alt+PageDown' }, version: 1 }));
        const view = SettingsView.setup({ client, currentUser: { id: 7 }, vue });
        const child = view.keyBindings.setup();
        await vue.hooks.mounted[0]();
        expect(child.isCustomized('play_pause')).toBe(true);
        expect(child.isCustomized('rewind')).toBe(false);
        expect(view.keyBindings.template).toMatch(/<button v-if="isCustomized\(action\)"[^>]+auf Standard zurücksetzen/);
        expect(view.keyBindings.template).toContain('Alt+Umschalt+P');
        expect(view.keyBindings.template).not.toContain('Alt+Shift+P');
        expect(child.displayChord(child.state.bindings.play_pause)).toBe('Alt+Bild ab');
        expect(child.displayChord(child.state.bindings.rewind)).toBe('Alt+Umschalt+Pfeil links');
        expect(child.state.bindings.play_pause).toBe('Alt+PageDown');
    });

    it('exports the registration contract and reuses the existing building blocks', () => {
        const app = { component: vi.fn() };
        registerSettingsView(app);
        expect(app.component).toHaveBeenCalledWith('clinic-settings-view', SettingsView);
        expect(Object.keys(SettingsView.props)).toEqual(['client', 'currentUser', 'workstationId', 't', 'vue']);
        const src = readFileSync(new URL('../../../static/js/clinic/compose-settings.js', import.meta.url), 'utf8');
        expect(src).toContain("from './preferences-ui.js'");
        expect(src).toContain("from './correction-modes-ui.js'");
        expect(src).toContain("from './tokens.js'");
        expect(src).not.toMatch(/localStorage|sessionStorage|indexedDB/);
        const view = SettingsView.setup({ client: fakeClient(), currentUser: { id: 1 }, workstationId: 'ws-1', vue: fakeVue() });
        expect(view.preferences.name).toBe(createPreferencesComponent(fakeVue(), fakeClient()).name);
        expect(view.correction).toBe(CorrectionModes);
    });

    it('renders only editor values and their origins from the workstation response', async () => {
        const Vue = fakeVue();
        const client = fakeClient(routes);
        const view = SettingsView.setup({ client, currentUser: { id: 7 }, workstationId: 'ws-1', vue: Vue });
        expect(client.switchContext).toHaveBeenLastCalledWith({ accountId: '7', dictationId: null });
        expect(view.rows()).toEqual([]);
        // The preferences child loads through the tapped client; the origins appear without a second request.
        const child = view.preferences.setup();
        await Vue.hooks.mounted[0]();
        expect(client.request.mock.calls.map((c) => c[0])).toEqual([
            '/preferences/recipient-default', '/preferences/workstations/ws-1',
        ]);
        expect(view.rows()).toEqual([
            { key: 'audio_player_position', origin: 'workstation', label: 'Persönlich', locked: false },
            { key: 'keyboard_shortcuts', origin: 'central', label: 'Zentral festgelegt', locked: true },
            { key: 'show_timestamps_simple_view', origin: 'ceiling', label: 'Zentral begrenzt', locked: true },
        ]);
        expect(child.view.value.settings.map(({ key, locked }) => [key, locked])).toEqual([
            ['audio_player_position', false], ['keyboard_shortcuts', true], ['show_timestamps_simple_view', true],
        ]);
        expect(view.state.forbidden).toBe(false);
        expect(view.state.denied).toBe(false);
    });

    it('opens settings with a server-issued workstation and inherited editable values', async () => {
        const Vue = fakeVue();
        const client = fakeClient((path) => {
            if (path === '/preferences/workstations') return ok({ workstation_id: 'ws-1', defaults: { editor_autosave: false } });
            return routes(path);
        });
        const view = SettingsView.setup({ client, currentUser: { id: 7 }, vue: Vue });
        const child = view.preferences.setup();
        await Vue.hooks.mounted[0]();
        expect(client.request).toHaveBeenCalledWith('/preferences/workstations', { method: 'POST', body: { reuse: true } });
        expect(client.request).toHaveBeenCalledWith('/preferences/workstations/ws-1', undefined);
        expect(child.view.value.settings.find((field) => field.key === 'editor_autosave')).toMatchObject({
            value: false, origin: 'Persönlich (Konto)', locked: false,
        });
    });

    it('does not publish an origin response from the previous account', async () => {
        let resolve;
        const client = fakeClient(() => new Promise((done) => { resolve = done; }));
        const ctrl = createSettingsController({ client, currentUser: { id: 7 } });
        const pending = ctrl.client.request('/preferences/workstations/ws-1');
        ctrl.setUser({ id: 8 });
        resolve(ok(WORKSTATION));
        expect(await pending).toMatchObject({ outcome: 'cancelled' });
        expect(ctrl.originRows()).toEqual([]);
    });

    it('offers the correction mode preference without audio and keeps the saved mode', async () => {
        const Vue = fakeVue();
        const client = fakeClient(routes);
        const view = SettingsView.setup({ client, currentUser: { id: 7 }, workstationId: 'ws-1', vue: Vue });
        expect(view.audio.isPlaying()).toBe(false);
        const modes = view.correction.setup({ audio: view.audio, client: view.client, vue: Vue });
        await modes.load();
        expect(modes.mode.value).toBe('type_while_playing');
        expect(client.request).toHaveBeenCalledWith('/preferences/correction-mode', undefined);
    });

    it('mounts the per-account shortcuts panel with errors linked to the affected input', async () => {
        const Vue = fakeVue();
        const defaults = { play_pause: 'Alt+Shift+Space' };
        const client = fakeClient((path) => path === '/preferences/key-bindings'
            ? ok({ bindings: { play_pause: 'Alt+P' }, defaults, version: 1 }) : routes(path));
        const view = SettingsView.setup({ client, currentUser: { id: 7 }, workstationId: 'ws-1', vue: Vue });
        const child = view.keyBindings.setup();
        await Vue.hooks.mounted[0]();
        expect(child.state.bindings.play_pause).toBe('Alt+P');
        expect(child.hasOverrides.value).toBe(true);
        expect(view.fieldLabels.ui_theme.label).toBe('Ansicht');
        expect(SETTINGS_TEMPLATE).toContain(`:is="keyBindings" :key="'keys:' + state.epoch"`);
        expect(view.keyBindings.template).toMatch(/state\.errorAction === action[^\n]+role="alert"/);
        expect(view.keyBindings.template).toMatch(/:aria-describedby="[^\n]+clinic-shortcut-error-/);
    });

    it('shows the 403 state and hides all content', async () => {
        const Vue = fakeVue();
        const client = fakeClient((path) => (path === '/preferences/recipient-default' ? denied : ok({})));
        const view = SettingsView.setup({ client, currentUser: { id: 7 }, workstationId: 'ws-1', vue: Vue });
        view.preferences.setup();
        await Vue.hooks.mounted[0]();
        expect(view.state.forbidden).toBe(true);
        expect(view.labels.forbidden).toBe('Keine Berechtigung für diese Einstellungen.');
        expect(SETTINGS_TEMPLATE).toContain('v-else-if="state.forbidden"');
        expect(SETTINGS_TEMPLATE).toContain('role="alert"');
        // Content sits in the final v-else branch only.
        expect(SETTINGS_TEMPLATE.indexOf('state.forbidden')).toBeLessThan(SETTINGS_TEMPLATE.indexOf(':is="preferences"'));
        expect(view.errorStyle.color).toBe('var(--text-danger-strong)');
    });

    it('shows the empty state when there are no personal values', async () => {
        const Vue = fakeVue();
        const client = fakeClient((path) => (path.startsWith('/preferences/workstations/')
            ? ok({ values: {}, origins: {}, version: 0 }) : routes(path)));
        const view = SettingsView.setup({ client, currentUser: { id: 7 }, workstationId: 'ws-1', vue: Vue });
        view.preferences.setup();
        await Vue.hooks.mounted[0]();
        expect(view.rows()).toEqual([]);
        expect(SETTINGS_TEMPLATE).toContain('data-testid="clinic-settings-empty"');
        expect(LABELS.empty).toBe('Keine eigenen Werte. Es gelten die Standardwerte.');
    });

    it('refuses an unauthenticated user and loads nothing', () => {
        const client = fakeClient();
        const ctrl = createSettingsController({ client, currentUser: null });
        expect(ctrl.state.denied).toBe(true);
        expect(SETTINGS_TEMPLATE).toContain('v-if="state.denied"');
        expect(client.request).not.toHaveBeenCalled();
    });

    it('scopes state to the current user and drops origins on user change', async () => {
        const Vue = fakeVue();
        const client = fakeClient(routes);
        const props = { client, currentUser: { id: 1 }, workstationId: 'ws-1', vue: Vue };
        const view = SettingsView.setup(props);
        view.preferences.setup();
        await Vue.hooks.mounted[0]();
        expect(view.rows()).toHaveLength(3);
        const epoch = view.state.epoch;
        props.currentUser = { id: 2 };
        const watcher = Vue.hooks.watchers[0];
        expect(watcher.getter()).toBe('2');
        watcher.cb();
        expect(client.switchContext).toHaveBeenLastCalledWith({ accountId: '2', dictationId: null });
        expect(view.rows()).toEqual([]);
        expect(view.state.epoch).toBe(epoch + 1);
        watcher.cb();
        expect(view.state.epoch).toBe(epoch + 1);
    });

    it('releases in-flight calls on unmount and ignores late answers', async () => {
        const Vue = fakeVue();
        const client = fakeClient(routes);
        const ctrl = createSettingsController({ client, currentUser: { id: 3 } });
        Vue.hooks.unmount.length = 0;
        ctrl.dispose();
        expect(client.switchContext).toHaveBeenLastCalledWith({ accountId: null, dictationId: null });
        await ctrl.client.request('/preferences/workstations/ws-1');
        expect(ctrl.originRows()).toEqual([]);
        const before = client.switchContext.mock.calls.length;
        ctrl.dispose();
        expect(client.switchContext.mock.calls.length).toBe(before);
    });

    it('labels every known origin in german and flags unknown ones', () => {
        expect(Object.values(ORIGIN_LABELS)).toEqual([
            'Persönlich', 'Zentral festgelegt', 'Zentral begrenzt',
        ]);
        expect(originLabel('workstation')).toBe('Persönlich');
        expect(originLabel('workstation')).not.toBe('Unbekannte Herkunft');
        expect(originLabel('pool')).toBe('Unbekannte Herkunft');
        expect(originLabel('bogus')).toBe('Unbekannte Herkunft');
        expect(originLabel('toString')).toBe('Unbekannte Herkunft');
    });
});
