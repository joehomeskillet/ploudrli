import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { afterEach, describe, it } from 'node:test';
import KeycloakAdmin, {
    API_PATH,
    PATH,
    directoryStatusLabel,
    displayValue,
    isKeycloakView,
    issuerLabel,
    kindLabel,
    putBody,
} from '../../static/js/clinic/admin-keycloak.js';

const source = readFileSync(new URL('../../static/js/clinic/admin-keycloak.js', import.meta.url), 'utf8');

const view = (extra = {}) => ({
    issuer: 'https://kc.invalid/realms/suedhang',
    client_id: 'ploudrli-web',
    admission_group: 'AP-Ploudrli',
    directory_status: 'readable',
    revision: 3,
    groups: [
        { id: 'g-ap-ploudrli', name: 'AP-Ploudrli', path: '/Klinik/AP-Ploudrli' },
        { id: 'g-sekretariat', name: 'Sekretariat', path: '/Klinik/Sekretariat' },
    ],
    targets: [
        { id: 't-autor', label: 'Autorin oder Autor', kind: 'ploudrli_role' },
        { id: 't-schreibpool', label: 'Schreibpool Bern', kind: 'ploudrli_group' },
        { id: 't-oc-read', label: 'OpenCloud Lesen', kind: 'opencloud_file' },
    ],
    mappings: [{ group_id: 'g-sekretariat', target_id: 't-schreibpool' }],
    ...extra,
});

function installVue() {
    const mounted = [];
    const unmounted = [];
    globalThis.Vue = {
        ref(value) { return { value }; },
        computed(getter) { return { get value() { return getter(); } }; },
        onMounted(fn) { mounted.push(fn); },
        onBeforeUnmount(fn) { unmounted.push(fn); },
    };
    return { mounted, unmounted };
}

async function boot(routes = {}) {
    const calls = [];
    const client = {
        request: async (path, options) => {
            const method = (options && options.method) || 'GET';
            const body = options && options.body;
            calls.push({ path, method, body });
            const handler = routes[method + ' ' + path];
            if (handler) return handler(options);
            if (method === 'GET' && path === PATH) return { outcome: 'ok', status: 200, data: view() };
            return { outcome: 'network', status: 503, code: null };
        },
        switchContext() { calls.push({ path: 'switch', method: 'LEAVE', body: null }); },
    };
    const hooks = installVue();
    const api = KeycloakAdmin.setup({ client });
    assert.equal(hooks.mounted.length, 1);
    await hooks.mounted[0]();
    return { api, calls, hooks, client };
}

afterEach(() => { delete globalThis.Vue; });

describe('Keycloak-Admin Vertrag', () => {
    it('exports KeycloakAdmin and sends only ids', () => {
        assert.equal(KeycloakAdmin.name, 'KeycloakAdmin');
        assert.equal(PATH, '/admin/keycloak');
        assert.equal(API_PATH, '/api/clinic/v1/admin/keycloak');
        assert.equal(issuerLabel(view()), 'Keycloak · https://kc.invalid/realms/suedhang');
        assert.equal(issuerLabel(view({ issuer: '' })), 'Nicht konfiguriert');
        assert.equal(displayValue(null), 'Nicht konfiguriert');
        assert.equal(directoryStatusLabel(view()), 'Verzeichnis lesbar');
        assert.equal(directoryStatusLabel(view({ directory_status: 'unavailable' })), 'Verzeichnis nicht erreichbar');
        assert.equal(directoryStatusLabel(view({ directory_status: 'secret-status' })), 'Verzeichnisstatus unbekannt');
        assert.equal(kindLabel('ploudrli_role'), 'Ploudrli-Rolle');
        assert.equal(kindLabel('ploudrli_group'), 'Ploudrli-Gruppe');
        assert.equal(kindLabel('opencloud_file'), 'OpenCloud-Dateirecht');
        assert.equal(kindLabel('other'), 'Ziel');
        const body = putBody(3, [{ group_id: 'g-sekretariat', target_id: 't-autor', label: 'nein', token: 'nein' }]);
        assert.deepEqual(Object.keys(body), ['revision', 'mappings']);
        assert.deepEqual(body.mappings, [{ group_id: 'g-sekretariat', target_id: 't-autor' }]);
        assert.deepEqual(Object.keys(body.mappings[0]), ['group_id', 'target_id']);
        assert.equal(putBody(3, [{ group_id: '', target_id: 't-autor' }]), null);
        assert.equal(putBody(undefined, []), null);
        assert.equal(isKeycloakView(view()), true);
        assert.equal(isKeycloakView({ ...view(), revision: null }), false);
        assert.equal(source.includes('ß'), false);
        assert.equal(/#(?:[0-9a-fA-F]{3,8})\b/.test(source), false);
        assert.equal(source.includes('v-html'), false);
        assert.equal(source.includes('innerHTML'), false);
        assert.equal(source.includes('password'), false);
        assert.equal(source.includes('client_secret'), false);
        assert.equal(source.includes('api_token'), false);
    });

    it('documents the Andere-Dienste mount without owning those files', () => {
        assert.match(source, /#\/system\/andere-dienste/);
        assert.match(source, /activeTab === 'services'/);
        assert.match(source, /<keycloak-admin v-if="activeTab === 'services'"><\/keycloak-admin>/);
        assert.match(source, /js\/clinic\/admin-keycloak\.js/);
        assert.match(source, /templates\/admin\.html/);
        assert.match(source, /admin-other-services\.js bleiben unangetastet/);
        assert.match(source, /ploudrli_role, ploudrli_group, opencloud_file/);
        assert.match(KeycloakAdmin.template, /data-testid="clinic-keycloak-admin"/);
        assert.match(KeycloakAdmin.template, /data-testid="kc-save"/);
        assert.match(KeycloakAdmin.template, /class="btn btn--primary btn--lg min-h-12"/);
        assert.match(KeycloakAdmin.template, /type="button"/);
        assert.match(KeycloakAdmin.template, /type="submit"/);
        assert.match(KeycloakAdmin.template, /for="kc-group"/);
        assert.match(KeycloakAdmin.template, /for="kc-target"/);
        assert.equal(KeycloakAdmin.template.includes('<a '), false);
        assert.match(KeycloakAdmin.template, /AP-Ploudrli ist die Zugangsgruppe/);
        assert.match(KeycloakAdmin.template, /OpenCloud-Dateirecht gilt nur für Dateien in OpenCloud/);
    });
});

describe('Keycloak-Admin Bedienung', () => {
    it('shows Keycloak and the readable AD groups from the test directory', async () => {
        const page = await boot();
        assert.equal(page.calls.length, 1);
        assert.deepEqual(page.calls[0], { path: PATH, method: 'GET', body: undefined });
        assert.equal(page.api.issuerText.value, 'Keycloak · https://kc.invalid/realms/suedhang');
        assert.equal(page.api.clientText.value, 'ploudrli-web');
        assert.equal(page.api.admissionText.value, 'AP-Ploudrli');
        assert.equal(page.api.directoryText.value, 'Verzeichnis lesbar');
        assert.deepEqual(page.api.groups.value.map((group) => group.name), ['AP-Ploudrli', 'Sekretariat']);
        assert.equal(page.api.groups.value[1].path, '/Klinik/Sekretariat');
        assert.equal(page.api.rows.value[0].kindLabel, 'Ploudrli-Gruppe');
        assert.equal(page.api.targets.value.find((target) => target.id === 't-oc-read').art, 'OpenCloud-Dateirecht');
        assert.equal(page.api.dirty.value, false);
    });

    it('adds and removes a mapping locally, then saves only ids and the revision', async () => {
        const page = await boot({
            ['PUT ' + PATH]: (options) => ({
                outcome: 'ok',
                status: 200,
                data: view({ revision: 4, mappings: options.body.mappings }),
            }),
        });
        page.api.chooseGroup({ target: { value: 'g-ap-ploudrli' } });
        page.api.chooseTarget({ target: { value: 't-oc-read' } });
        page.api.addMapping();
        assert.equal(page.api.dirty.value, true);
        assert.equal(page.calls.length, 1);
        assert.equal(page.api.rows.value.at(-1).kindLabel, 'OpenCloud-Dateirecht');
        await page.api.save();
        const sent = page.calls.at(-1);
        assert.equal(sent.method, 'PUT');
        assert.deepEqual(sent.body, {
            revision: 3,
            mappings: [
                { group_id: 'g-sekretariat', target_id: 't-schreibpool' },
                { group_id: 'g-ap-ploudrli', target_id: 't-oc-read' },
            ],
        });
        assert.equal(page.api.message.value, 'Die Zuordnungen sind gespeichert.');
        assert.equal(page.api.messageAlert.value, false);
        assert.equal(page.api.dirty.value, false);
        page.api.removeMapping('g-ap-ploudrli', 't-oc-read');
        assert.equal(page.calls.length, 2);
        page.api.discard();
        assert.equal(page.api.rows.value.length, 2);
        page.api.removeMapping('g-sekretariat', 't-schreibpool');
        await page.api.save();
        assert.deepEqual(page.calls.at(-1).body.mappings, [
            { group_id: 'g-ap-ploudrli', target_id: 't-oc-read' },
        ]);
    });

    it('keeps the draft on 409 and reloads explicitly', async () => {
        let revision = 3;
        const page = await boot({
            ['PUT ' + PATH]: () => ({ outcome: 'conflict', status: 409, code: 'REVISION_CONFLICT' }),
            ['GET ' + PATH]: () => ({ outcome: 'ok', status: 200, data: view({ revision: revision }) }),
        });
        page.api.chooseGroup({ target: { value: 'g-ap-ploudrli' } });
        page.api.chooseTarget({ target: { value: 't-autor' } });
        page.api.addMapping();
        await page.api.save();
        assert.match(page.api.message.value, /Konflikt 409/);
        assert.equal(page.api.conflict.value, true);
        assert.equal(page.api.rows.value.length, 2);
        assert.equal(page.api.dirty.value, true);
        revision = 5;
        await page.api.reload();
        assert.equal(page.api.rows.value.length, 1);
        assert.match(page.api.message.value, /verworfen/);
        assert.equal(page.api.conflict.value, false);
    });

    it('explains abort, outage, refusal and a failed load', async () => {
        const aborted = await boot({
            ['PUT ' + PATH]: () => ({ outcome: 'cancelled', status: null }),
        });
        aborted.api.chooseGroup({ target: { value: 'g-sekretariat' } });
        aborted.api.chooseTarget({ target: { value: 't-autor' } });
        aborted.api.addMapping();
        await aborted.api.save();
        assert.match(aborted.api.message.value, /abgebrochen/);
        assert.match(aborted.api.message.value, /Gespeichert wurde nichts/);
        assert.equal(aborted.api.rows.value.length, 2);

        const outage = await boot({
            ['PUT ' + PATH]: () => ({ outcome: 'network', status: 503 }),
        });
        outage.api.removeMapping('g-sekretariat', 't-schreibpool');
        await outage.api.save();
        assert.match(outage.api.message.value, /nicht erreichbar/);
        assert.equal(outage.api.rows.value.length, 0);

        const denied = await boot({
            ['GET ' + PATH]: () => ({ outcome: 'permission', status: 403 }),
        });
        assert.match(denied.api.loadError.value, /keinen Zugriff/);
        assert.equal(denied.api.loaded.value, false);
        await denied.api.save();
        assert.equal(denied.calls.length, 1);

        const stopped = await boot({
            ['GET ' + PATH]: () => ({ outcome: 'cancelled', status: null }),
        });
        assert.match(stopped.api.loadError.value, /abgebrochen/);

        const offline = await boot({
            ['GET ' + PATH]: () => ({ outcome: 'network', status: 503 }),
        });
        assert.match(offline.api.loadError.value, /nicht erreichbar/);
    });

    it('refuses a duplicate and shows an unreadable directory without hiding the meaning', async () => {
        const page = await boot({
            ['GET ' + PATH]: () => ({
                outcome: 'ok',
                status: 200,
                data: view({ directory_status: 'unavailable' }),
            }),
        });
        assert.match(page.api.directoryWarning.value, /nicht erreichbar/);
        assert.match(page.api.directoryWarning.value, /nichts geändert/);
        assert.equal(page.api.groups.value.length, 2);
        page.api.addMapping();
        assert.match(page.api.message.value, /Wählen Sie eine AD-Gruppe/);
        page.api.chooseGroup({ target: { value: 'g-sekretariat' } });
        page.api.chooseTarget({ target: { value: 't-schreibpool' } });
        page.api.addMapping();
        assert.match(page.api.message.value, /bereits vorhanden/);
        assert.equal(page.api.rows.value.length, 1);
        const empty = await boot({
            ['GET ' + PATH]: () => ({
                outcome: 'ok',
                status: 200,
                data: view({ directory_status: 'unconfigured', groups: [], mappings: [] }),
            }),
        });
        assert.equal(empty.api.groups.value.length, 0);
        assert.match(empty.api.directoryWarning.value, /nicht konfiguriert/);
    });
});
