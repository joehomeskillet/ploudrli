import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { afterEach, describe, expect, it, vi } from 'vitest';
import OtherServices, { PATH, displayValue, issuerLabel, statusLabel } from '../../../static/js/clinic/admin-other-services.js';

const vueSource = new URL('../../../static/vendor/js/vue.global.js', import.meta.url);
const Vue = runInNewContext(readFileSync(vueSource, 'utf8') + '\nVue', { console });
const adminSource = readFileSync(new URL('../../../templates/admin.html', import.meta.url), 'utf8');
const componentSource = readFileSync(new URL('../../../static/js/clinic/admin-other-services.js', import.meta.url), 'utf8');
const shellSource = readFileSync(new URL('../../../static/js/clinic/admin-shell.js', import.meta.url), 'utf8');

const node = (text = '') => ({ text, children: [], props: {}, tag: null });
function remove(item) {
    item.parent.children.splice(item.parent.children.indexOf(item), 1);
    item.parent = null;
}
function insert(item, parent, before) {
    if (item.parent) remove(item);
    item.parent = parent;
    const index = before ? parent.children.indexOf(before) : parent.children.length;
    parent.children.splice(index, 0, item);
}
const renderer = Vue.createRenderer({
    createElement: (tag) => Object.assign(node(), { tag }),
    createText: node,
    createComment: () => node(),
    setText: (item, text) => { item.text = text; },
    setElementText: (item, text) => { item.text = text; item.children = []; },
    patchProp: (item, name, _previous, value) => { item.props[name] = value; },
    insert,
    remove,
    parentNode: (item) => item.parent,
    nextSibling: (item) => item.parent.children[item.parent.children.indexOf(item) + 1] || null,
    insertStaticContent(text, parent, before) {
        const item = node(text);
        insert(item, parent, before);
        return [item, item];
    },
});
const findAll = (item, predicate) => [...(predicate(item) ? [item] : []), ...item.children.flatMap((child) => findAll(child, predicate))];
const textOf = (item) => (item.props.textContent ?? item.text) + item.children.map(textOf).join('');

const view = (extra = {}) => ({
    enabled: false,
    origin: 'https://oc11.invalid',
    issuer: 'https://kc.invalid/realms/suedhang',
    client_id: 'ploudrli-web',
    status: 'off',
    ca: 'system',
    ...extra,
});

function mount(routes = {}) {
    const calls = [];
    const client = {
        request: vi.fn(async (path, options) => {
            const method = (options && options.method) || 'GET';
            calls.push({ path, method, body: options && options.body });
            const handler = routes[method + ' ' + path];
            if (handler) return handler(options);
            if (method === 'GET' && path === PATH) return { outcome: 'ok', status: 200, data: view() };
            return { outcome: 'network', status: 500, code: null };
        }),
        switchContext: vi.fn(),
    };
    globalThis.Vue = Vue;
    const root = node();
    const app = renderer.createApp({
        ...OtherServices,
        render: Vue.compile(OtherServices.template, { decodeEntities: (raw) => raw }),
    }, { client });
    const vm = app.mount(root);
    const byTestId = (id) => findAll(root, (item) => item.props['data-testid'] === id)[0];
    return { app, root, client, calls, byTestId, vm };
}

let mounted = null;
afterEach(() => {
    mounted?.app.unmount();
    mounted = null;
    delete globalThis.Vue;
});

const loaded = async (routes) => {
    mounted = mount(routes);
    await vi.waitFor(() => expect(mounted.byTestId('oc-origin')).toBeDefined());
    await vi.waitFor(() => expect(textOf(mounted.byTestId('oc-status'))).not.toBe('Wird geladen …'));
    return mounted;
};

describe('Andere Dienste labels', () => {
    it('names the OpenCloud states in Swiss German', () => {
        expect(statusLabel(view({ status: 'ready', enabled: true }))).toBe('Aktiviert');
        expect(statusLabel(view())).toBe('Deaktiviert');
        expect(statusLabel(view({ status: 'origin_missing', origin: null }))).toBe('Instanz nicht konfiguriert');
        expect(statusLabel(view({ status: 'origin_invalid', origin: null }))).toBe('Instanz ungültig');
        expect(statusLabel(view({ status: 'ca_missing' }))).toBe('Zertifikat fehlt');
        expect(displayValue(null)).toBe('Nicht konfiguriert');
        expect(issuerLabel(view())).toBe('Keycloak · https://kc.invalid/realms/suedhang');
        expect(issuerLabel(view({ issuer: null }))).toBe('Nicht konfiguriert');
        expect(componentSource).not.toMatch(/ß|#(?:[0-9a-fA-F]{3,8})\b/);
    });
});

describe('Andere Dienste admin page', () => {
    it('shows OpenCloud first and keeps the save control off until the switch changes', async () => {
        const page = await loaded();
        expect(textOf(page.root)).toContain('Andere Dienste');
        expect(textOf(page.root).indexOf('OpenCloud')).toBeLessThan(textOf(page.root).indexOf('Registrierte Instanz'));
        expect(textOf(page.byTestId('oc-origin'))).toBe('https://oc11.invalid');
        expect(textOf(page.byTestId('oc-issuer'))).toContain('Keycloak · https://kc.invalid/realms/suedhang');
        expect(textOf(page.byTestId('oc-client'))).toBe('ploudrli-web');
        expect(page.byTestId('oc-enabled').props.checked).toBe(false);
        expect(page.byTestId('oc-save').props.disabled).toBe(true);
        expect(page.byTestId('oc-save').tag).toBe('button');
    });

    it('sends only the boolean and shows the stored result', async () => {
        const page = await loaded({
            ['PATCH ' + PATH]: (options) => ({
                outcome: 'ok', status: 200, data: view({ enabled: options.body.enabled, status: 'ready' }),
            }),
        });
        page.byTestId('oc-enabled').props.onChange({ target: { checked: true } });
        await Vue.nextTick();
        expect(page.byTestId('oc-save').props.disabled).toBe(false);
        const form = findAll(page.root, (item) => item.tag === 'form')[0];
        await form.props.onSubmit({ preventDefault() {} });
        await Vue.nextTick();
        expect(page.calls.at(-1)).toEqual({ path: PATH, method: 'PATCH', body: { enabled: true } });
        expect(textOf(page.byTestId('oc-message'))).toBe('OpenCloud ist für Ploudrli freigegeben.');
        expect(textOf(page.byTestId('oc-status'))).toBe('Aktiviert');
    });

    it('discards an unsaved switch without a request', async () => {
        const page = await loaded();
        page.byTestId('oc-enabled').props.onChange({ target: { checked: true } });
        await Vue.nextTick();
        page.byTestId('oc-discard').props.onClick();
        await Vue.nextTick();
        expect(page.byTestId('oc-enabled').props.checked).toBe(false);
        expect(page.byTestId('oc-save').props.disabled).toBe(true);
        expect(page.calls.map(({ method }) => method)).toEqual(['GET']);
    });

    it('keeps the switch unchanged when the origin is refused', async () => {
        const page = await loaded({
            ['PATCH ' + PATH]: () => ({ outcome: 'conflict', status: 409, code: 'origin_required' }),
        });
        page.byTestId('oc-enabled').props.onChange({ target: { checked: true } });
        await Vue.nextTick();
        const form = findAll(page.root, (item) => item.tag === 'form')[0];
        await form.props.onSubmit({ preventDefault() {} });
        await Vue.nextTick();
        expect(textOf(page.byTestId('oc-message'))).toContain('https-Adresse');
        expect(page.byTestId('oc-enabled').props.checked).toBe(true);
        expect(textOf(page.byTestId('oc-status'))).toBe('Deaktiviert');
    });

    it('names a refused first read «Kein Zugriff», not an unknown state (AWP-07 M-02)', async () => {
        mounted = mount({
            ['GET ' + PATH]: () => ({ outcome: 'permission', status: 403, code: 'forbidden' }),
        });
        await vi.waitFor(() => expect(textOf(mounted.byTestId('oc-status'))).toBe('Kein Zugriff'));
        expect(textOf(mounted.byTestId('oc-load-error'))).toContain('keinen Zugriff');
        expect(mounted.byTestId('oc-enabled')).toBeUndefined();
        mounted.app.unmount();
        mounted = null;
    });

    it('names a first load failure as unknown and keeps the last stand after a later failure', async () => {
        mounted = mount({
            ['GET ' + PATH]: () => ({ outcome: 'network', status: 503, code: null }),
        });
        await vi.waitFor(() => expect(textOf(mounted.byTestId('oc-status'))).toBe('Status unbekannt'));
        expect(textOf(mounted.byTestId('oc-origin'))).toBe('Nicht geladen');
        expect(textOf(mounted.byTestId('oc-issuer'))).toBe('Status unbekannt');
        expect(textOf(mounted.byTestId('oc-client'))).toBe('Nicht geladen');
        expect(textOf(mounted.byTestId('oc-load-error'))).toContain('konnte nicht geladen werden');
        expect(mounted.byTestId('oc-enabled')).toBeUndefined();
        mounted.app.unmount();

        const page = await loaded();
        page.client.request.mockImplementation(async () => ({ outcome: 'network', status: 503, code: null }));
        await page.vm.load();
        await Vue.nextTick();
        expect(textOf(page.byTestId('oc-origin'))).toBe('https://oc11.invalid');
        expect(textOf(page.byTestId('oc-status'))).toBe('Deaktiviert');
        expect(textOf(page.byTestId('oc-message'))).toContain('möglicherweise veraltet');
        expect(page.byTestId('oc-enabled')).toBeDefined();
        expect(page.byTestId('oc-load-error')).toBeUndefined();
    });

    it('is a real administration link, not only a label', () => {
        expect(adminSource).toContain("'#/system/andere-dienste': {'tab': 'services', 'label': 'Andere Dienste'}");
        expect(adminSource).toContain('data-testid="clinic-admin-nav-services"');
        expect(adminSource).toContain('<a href="{{ hash }}" class="cadm-nav__item"');
        expect(adminSource).toMatch(/<template v-if="activeTab === 'services'">\s*<clinic-other-services><\/clinic-other-services>\s*<keycloak-admin><\/keycloak-admin>\s*<\/template>/);
        expect(adminSource).toContain('js/clinic/admin-other-services.js');
        // Admin-Shell (AWP-03): «Andere Dienste» liegt im Bereich «Integrationen» neben dem Import.
        expect(adminSource).toContain('<admin-shell :targets="targets"');
        expect(shellSource).toContain("'clinic-admin-system-nav-' + d.id");
        expect(shellSource).toContain("{ id: 'integrations', label: 'Integrationen', ids: ['import', 'devices', 'services'] }");
        expect(adminSource).toContain("'opencloud_enabled'");
    });
});
