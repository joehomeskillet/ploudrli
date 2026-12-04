import { readFileSync } from 'node:fs';
import { afterEach, describe, expect, it } from 'vitest';
import OtherServices from '../../../static/js/clinic/admin-other-services.js';
import KeycloakAdmin from '../../../static/js/clinic/admin-keycloak.js';
import RecordingTemplates from '../../../static/js/clinic/admin-recording-templates.js';
import { WorklistView } from '../../../static/js/clinic/compose-worklist.js';

const source = (name) => readFileSync(new URL('../../../static/js/clinic/' + name, import.meta.url), 'utf8');

const keycloakView = {
    issuer: 'https://kc.invalid', client_id: 'c', admission_group: 'AP-Ploudrli', directory_status: 'ok', revision: 1,
    groups: [{ id: 'g', name: 'G', path: '/G' }], targets: [{ id: 't', label: 'T', kind: 'group' }], mappings: [],
};

async function setup(component, data) {
    const mounted = [];
    globalThis.Vue = {
        ref: (value) => ({ value }),
        computed: (getter) => ({ get value() { return getter(); } }),
        onMounted: (fn) => mounted.push(fn),
        onBeforeUnmount: () => {},
    };
    const api = component.setup({ client: { request: async () => ({ outcome: 'ok', status: 200, data }) } });
    await mounted[0]();
    await new Promise((resolve) => setTimeout(resolve, 0));
    return api;
}

const target = new EventTarget();
function installWindowEvents() {
    for (const name of ['addEventListener', 'removeEventListener', 'dispatchEvent']) {
        globalThis[name] = target[name].bind(target);
    }
}

afterEach(() => {
    delete globalThis.Vue;
    for (const name of ['addEventListener', 'removeEventListener', 'dispatchEvent']) delete globalThis[name];
});

describe('Eine Hauptaktion pro Bildschirm', () => {
    it('gibt auf «Andere Dienste» nur dem zuletzt geänderten Abschnitt die Hauptaktion', async () => {
        installWindowEvents();
        const cloud = await setup(OtherServices, { enabled: false, status: 'off' });
        const keycloak = await setup(KeycloakAdmin, keycloakView);
        const leads = () => [cloud.leads.value, keycloak.leads.value];
        expect(leads()).toEqual([false, false]);
        cloud.edit({ target: { checked: true } });
        expect(leads()).toEqual([true, false]);
        keycloak.chooseGroup({ target: { value: 'g' } });
        keycloak.chooseTarget({ target: { value: 't' } });
        keycloak.addMapping();
        expect(leads()).toEqual([false, true]);
        keycloak.discard();
        expect(leads()).toEqual([true, false]);
    });

    it('macht in der Arbeitsliste je Kontext nur eine Aktion dominant (Fehlerfall: Wiederholung)', () => {
        const tpl = WorklistView.template;
        expect(tpl).toContain(`class="button" :class="{ primary: !c.loadFailed.value && !c.previewId.value }"`);
        expect(tpl).toMatch(/<button type="button" class="btn primary cl-load-action" @click="c\.reload\(\)">/);
        expect(tpl).toContain(`:class="c.loadFailed.value ? 'secondary' : 'primary'" data-testid="open-dictation"`);
        expect(tpl).not.toMatch(/'btn primary'/);
        expect(tpl.match(/class="btn primary/g)).toHaveLength(1);
    });

    it('führt «Speichern» im Live-Entwurf und bei der Gesamtanweisung nur als Nebenaktion', () => {
        expect(source('live-drafts-ui.js')).toMatch(/class="button" :style="minTarget" data-testid="live-draft-save"/);
        expect(RecordingTemplates.template).toMatch(/<button type="submit" class="!min-h-12"/);
        expect(RecordingTemplates.template.match(/class="primary[ "]/g)).toHaveLength(1);
        expect(source('compose-live.js'))
            .toContain("a.id === 'continueRecording'");
    });
});
