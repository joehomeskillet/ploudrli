import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { describe, expect, it } from 'vitest';
import {
    ADMIN_NAV_GROUPS, ADMIN_SEARCH_SYNONYMS, SAVE_STATES, adminGroupOf, adminIdFromHash, confirmFormLeave,
    createAdminShellComponents, dataStandText, matchAdminTargets, normalizeSearch, saveStateFor, saveStateText, showAdminHash,
} from '../../../static/js/clinic/admin-shell.js';
import { adminListComponents } from '../../../static/js/clinic/admin-list.js';
import { draftFrom } from '../../../static/js/clinic/admin-task-models.js';

// Admin-Shell (AWP-03, ABP-00): Navigation aus dem Register, Suche nur über Admin-Ziele, Speicherleiste als Konvention.
const registry = JSON.parse(readFileSync(new URL('../../../docs/design/admin/ADMIN_REGISTRY.json', import.meta.url), 'utf8'));
const adminSource = readFileSync(new URL('../../../templates/admin.html', import.meta.url), 'utf8');
const vueSource = new URL('../../../static/vendor/js/vue.global.js', import.meta.url);
const Vue = runInNewContext(readFileSync(vueSource, 'utf8') + '\nVue', { console });

const node = (text = '') => ({ text, children: [], props: {}, tag: null, parent: null });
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

function render(component, props) {
    const root = node();
    const app = renderer.createApp({ render: () => Vue.h(component, props) });
    app.mount(root);
    return { root, app };
}

const sourceIds = () => {
    const slugs = /const SLUG_BY_ID = \{([\s\S]*?)\};/.exec(adminSource)[1];
    const clinic = [...slugs.matchAll(/'?([a-z-]+)'?\s*:/g)].map((m) => m[1]);
    const system = [...adminSource.matchAll(/'#\/system\/[a-z-]+': \{'tab': '([a-z-]+)'/g)].map((m) => m[1]);
    return clinic.concat(system);
};

describe('Bereichsnavigation aus dem Register', () => {
    it('übernimmt die sechs Bereiche mit Beschriftung und Reihenfolge aus ADMIN_REGISTRY.json', () => {
        const groups = registry.groups.slice().sort((a, b) => a.order - b.order);
        expect(ADMIN_NAV_GROUPS.map((g) => [g.id, g.label])).toEqual(groups.map((g) => [g.id, g.label]));
        for (const group of ADMIN_NAV_GROUPS) {
            const pages = registry.pages.filter((p) => p.groupId === group.id).sort((a, b) => a.order - b.order);
            expect(group.ids).toEqual(pages.map((p) => p.id));
        }
    });

    it('führt jedes Ziel des echten Routers genau einmal und kein unbekanntes Ziel', () => {
        const navIds = ADMIN_NAV_GROUPS.flatMap((g) => g.ids);
        expect(new Set(navIds).size).toBe(navIds.length);
        expect(navIds.slice().sort()).toEqual(sourceIds().sort());
        expect(navIds).toHaveLength(22);
    });

    it('verwendet in templates/admin.html die Registerbeschriftungen als Navigationstext', () => {
        for (const page of registry.pages) {
            const clinic = new RegExp("\\{ id: '" + page.id + "', label: '([^']+)'").exec(adminSource);
            const system = new RegExp("\\{'tab': '" + page.id + "', 'label': '([^']+)'\\}").exec(adminSource);
            expect((clinic || system)[1], page.id).toBe(page.label);
        }
    });

    it('ordnet jede Seite ihrem Bereich zu und kennt keine Sammelmenüs', () => {
        expect(adminGroupOf('acceptance').label).toBe('Diktat & Workflow');
        expect(adminGroupOf('settings').label).toBe('System & Verarbeitung');
        expect(adminGroupOf('audit').id).toBe('reports');
        expect(adminGroupOf('unbekannt')).toBeNull();
        expect(ADMIN_NAV_GROUPS.map((g) => g.label)).not.toContain('Weitere Einstellungen');
        expect(adminSource).not.toMatch(/more: \{ label:/);
    });
});

describe('Suche nach Admin-Zielen', () => {
    const visible = ADMIN_NAV_GROUPS.flatMap((g) => g.ids)
        .map((id) => ({ id, label: registry.pages.find((p) => p.id === id).label }));

    it('findet Ziele über Beschriftung, Bereich und erlaubte Synonyme', () => {
        expect(matchAdminTargets('wortschatz', visible).map((t) => t.id)).toEqual(['vocabulary']);
        expect(matchAdminTargets('Abnahme', visible).map((t) => t.id)).toEqual(['acceptance']);
        expect(matchAdminTargets('Verzeichnis', visible).map((t) => t.id)).toEqual(['directory']);
        expect(matchAdminTargets('Diktatverlauf und Statistik', visible).map((t) => t.id)).toEqual(['activity']);
        expect(matchAdminTargets('Integrationen', visible).map((t) => t.id)).toEqual(['import', 'devices', 'services']);
        expect(matchAdminTargets('Aktivität', visible).map((t) => t.id)).toEqual(['activity']);
        expect(matchAdminTargets('gerateimport', visible).map((t) => t.id)).toEqual(['import']);
    });

    it('liefert bei leerer Suche alle und bei unbekanntem Begriff keine Ziele', () => {
        expect(matchAdminTargets('   ', visible)).toHaveLength(22);
        expect(matchAdminTargets('Patientin Muster', visible)).toEqual([]);
    });

    it('sucht nur in den übergebenen, für das Konto sichtbaren Zielen', () => {
        const withoutActivity = visible.filter((t) => t.id !== 'activity');
        expect(matchAdminTargets('Diktatverlauf', withoutActivity)).toEqual([]);
    });

    it('vergleicht ohne Gross-/Kleinschreibung, Akzente und ß', () => {
        expect(normalizeSearch('  Geräte  Import ')).toBe('gerate import');
        expect(normalizeSearch('Strasse')).toBe(normalizeSearch('Straße'));
    });

    it('nennt nur Synonyme für vorhandene Ziele', () => {
        const ids = new Set(ADMIN_NAV_GROUPS.flatMap((g) => g.ids));
        expect(Object.keys(ADMIN_SEARCH_SYNONYMS).every((id) => ids.has(id))).toBe(true);
    });
});

describe('Speicherzustände', () => {
    it('meldet Erfolg nur nach bestätigter Antwort', () => {
        expect(saveStateFor({ outcome: 'ok', status: 200 })).toBe('saved');
        expect(saveStateFor({ outcome: 'network', status: null })).toBe('unknown');
        expect(saveStateFor({ outcome: 'network', status: 408 })).toBe('unknown');
        expect(saveStateFor({ outcome: 'UNKNOWN', status: 200 })).toBe('unknown');
        expect(saveStateFor({ outcome: 'cancelled', status: null })).toBe('unknown');
        expect(saveStateFor(null)).toBe('unknown');
    });

    it('unterscheidet Konflikt, verlorenes Schreibrecht, ungültige Eingabe und Serverfehler', () => {
        expect(saveStateFor({ outcome: 'conflict', status: 409 })).toBe('conflict');
        expect(saveStateFor({ outcome: 'permission', status: 403 })).toBe('forbidden');
        expect(saveStateFor({ outcome: 'permission', status: 401 })).toBe('forbidden');
        expect(saveStateFor({ outcome: 'validation', status: 422 })).toBe('invalid');
        expect(saveStateFor({ outcome: 'network', status: 503 })).toBe('error');
    });

    it('beschreibt jeden Zustand in Worten', () => {
        const texts = SAVE_STATES.map((state) => saveStateText(state));
        expect(new Set(texts).size).toBe(SAVE_STATES.length);
        expect(saveStateText('saved', 4)).toBe('Gespeichert. Version 4.');
        expect(saveStateText('conflict')).toContain('Eingaben sind erhalten');
        expect(texts.join(' ')).not.toMatch(/ß/);
    });
});

describe('Datenstand', () => {
    it('nennt einen fehlgeschlagenen Abruf als möglicherweise veraltet und erfindet keinen Stand', () => {
        expect(dataStandText(null, true)).toBe('');
        expect(dataStandText('kein-datum', false)).toBe('');
        const when = new Date('2026-08-01T08:11:12Z');
        expect(dataStandText(when, false)).toMatch(/^Stand: \d{2}\.\d{2}\.\d{4}, \d{2}:\d{2}:\d{2}$/);
        const stale = dataStandText(when, true);
        expect(stale).toContain('Aktualisierung fehlgeschlagen');
        expect(stale).toContain('möglicherweise veraltet');
        expect(stale).not.toContain('Nicht erhoben');
    });

    it('verlinkt im Systemprotokoll keine Diktatinhalte', () => {
        const start = adminSource.indexOf('data-audit-log');
        const table = adminSource.slice(start, start + 12000);
        expect(table).toContain("row.recording_id != null ? '#' + row.recording_id : ''");
        expect(table).not.toMatch(/\/recordings\//);
        expect(table).not.toMatch(/transcript/i);
    });
});

describe('Gemeinsame Bausteine', () => {
    const shell = createAdminShellComponents(Vue);
    const buttons = (root) => findAll(root, (item) => item.tag === 'button');
    const enabled = (root) => buttons(root).filter((b) => !b.props.disabled).map(textOf);

    it('Speicherleiste: speichern nur bei Änderungen, nie zwei Erfolgsbehauptungen ohne Antwort', () => {
        let view = render(shell.AdminSaveBar, { state: 'clean' });
        expect(textOf(view.root)).toContain('Keine ungespeicherten Änderungen.');
        expect(enabled(view.root)).toEqual([]);
        view = render(shell.AdminSaveBar, { state: 'dirty' });
        expect(enabled(view.root)).toEqual(['Änderungen verwerfen', 'Änderungen speichern']);
        view = render(shell.AdminSaveBar, { state: 'saving' });
        expect(enabled(view.root)).toEqual([]);
        const primary = buttons(view.root).find((b) => b.props.class.includes('btn--primary'));
        expect(primary.props['aria-busy']).toBe('true');
    });

    it('Speicherleiste: unklarer Ausgang und Konflikt verlangen erst den aktuellen Stand', () => {
        for (const state of ['unknown', 'conflict']) {
            const { root } = render(shell.AdminSaveBar, { state });
            expect(enabled(root)).toEqual(['Aktuellen Stand laden', 'Änderungen verwerfen']);
            const status = findAll(root, (item) => item.props.role === 'alert');
            expect(status).toHaveLength(1);
        }
        const forbidden = render(shell.AdminSaveBar, { state: 'forbidden' }).root;
        expect(enabled(forbidden)).toEqual(['Änderungen verwerfen']);
        expect(buttons(render(shell.AdminSaveBar, { state: 'readonly' }).root)).toEqual([]);
    });

    it('Speicherleiste: meldet die Handlungen als Ereignisse an die Seite', () => {
        const calls = [];
        const { root } = render(shell.AdminSaveBar, { state: 'dirty', onSave: () => calls.push('save'), onDiscard: () => calls.push('discard') });
        for (const button of buttons(root)) button.props.onClick();
        expect(calls).toEqual(['discard', 'save']);
    });

    it('Seitenkopf: genau ein H1, Zweck-Satz und Aktionsgruppe', () => {
        const root = node();
        renderer.createApp({
            render: () => Vue.h(shell.AdminPageHeader, { title: 'Abnahme je Diktat', lead: 'Je Diktat.', titleId: 'acc-title' },
                { actions: () => Vue.h('button', { type: 'button', class: 'btn btn--primary' }, 'Speichern') }),
        }).mount(root);
        const h1 = findAll(root, (item) => item.tag === 'h1');
        expect(h1).toHaveLength(1);
        expect(textOf(h1[0])).toBe('Abnahme je Diktat');
        expect(h1[0].props.id).toBe('acc-title');
        expect(textOf(root)).toContain('Je Diktat.');
        expect(findAll(root, (item) => item.props.class === 'head-actions')).toHaveLength(1);
    });

    it('Karte (Starter-Muster): Kopf, bündiger Körper und Fusszeile nur bei Inhalt', () => {
        const classOf = (item) => String(item.props.class || '');
        const root = node();
        renderer.createApp({
            render: () => Vue.h(shell.AdminCard, { title: 'Geräte', titleId: 'devices-card', flush: true }, {
                default: () => Vue.h('table'),
                footer: () => Vue.h('p', null, '4 von 4 Geräten'),
            }),
        }).mount(root);
        const card = root.children[0];
        expect(card.tag).toBe('section');
        expect(card.props['aria-labelledby']).toBe('devices-card');
        expect(classOf(card)).toContain('cadm-card--zones');
        expect(findAll(root, (item) => item.tag === 'h2').map(textOf)).toEqual(['Geräte']);
        const body = findAll(root, (item) => classOf(item).includes('cadm-card__body'));
        expect(body).toHaveLength(1);
        expect(classOf(body[0])).toContain('cadm-card__body--flush');
        expect(textOf(findAll(root, (item) => item.tag === 'footer')[0])).toBe('4 von 4 Geräten');

        const plain = render(shell.AdminCard, {}).root;
        expect(plain.children[0].tag).toBe('div');
        expect(findAll(plain, (item) => ['header', 'footer'].includes(item.tag))).toEqual([]);
        expect(classOf(findAll(plain, (item) => classOf(item).includes('cadm-card__body'))[0])).not.toContain('flush');
    });

    it('Leerzustand als Block: Symbol, Titel, Erklärung, eine Aktion; Fehler bleibt ein Alarm', () => {
        const { AdminListState } = adminListComponents(Vue);
        const root = node();
        renderer.createApp({
            render: () => Vue.h(AdminListState, { state: 'no-results', icon: 'no-match', title: 'Keine Geräte für diese Suche', text: 'Suchbegriff ändern.' },
                { default: () => Vue.h('button', { type: 'button' }, 'Filter zurücksetzen') }),
        }).mount(root);
        const block = root.children[0];
        expect(block.props.class).toBe('cadm-list-state cadm-list-state--block');
        expect(findAll(root, (item) => item.props['data-clinic-icon'] === 'no-match')).toHaveLength(1);
        expect(findAll(root, (item) => item.props.role === 'status').map(textOf)).toEqual(['Suchbegriff ändern.']);
        expect(findAll(root, (item) => item.tag === 'button').map(textOf)).toEqual(['Filter zurücksetzen']);
        const error = render(AdminListState, { state: 'error', text: 'Liste konnte nicht geladen werden.' }).root;
        expect(findAll(error, (item) => item.props.role === 'alert')).toHaveLength(1);
        expect(findAll(error, (item) => item.props['data-clinic-icon'])).toEqual([]);
    });

    it('Zeilenaktion mit Symbol: zugänglicher Name mit Objekt, Text im Knopf, Attribute und Klick am Knopf', () => {
        const { AdminIconAction } = adminListComponents(Vue);
        const root = node();
        let clicks = 0;
        const app = renderer.createApp({
            render: () => Vue.h(AdminIconAction, {
                icon: 'password', label: 'Neues Passwort', ariaLabel: 'Neues Passwort: Alpha',
                'data-testid': 'recovery', onClick: () => { clicks += 1; },
            }),
        });
        const { directives } = AdminIconAction;
        AdminIconAction.directives = { tip: {} };
        try {
            app.mount(root);
        } finally {
            AdminIconAction.directives = directives;
        }
        const [button] = findAll(root, (item) => item.tag === 'button');
        expect(button.props['aria-label']).toBe('Neues Passwort: Alpha');
        expect(button.props.title).toBe('Neues Passwort');
        expect(button.props.type).toBe('button');
        expect(button.props['data-testid']).toBe('recovery');
        expect(textOf(button)).toBe('Neues Passwort');
        expect(findAll(button, (item) => item.props['data-clinic-icon'] === 'password')).toHaveLength(1);
        button.props.onClick();
        expect(clicks).toBe(1);
    });

    it('Modellwahl: Verwerfen stellt den bestätigten Serverstand wieder her', () => {
        const config = { models: { asr_gpu: { override: null }, asr_cpu: { override: 'cpu-modell' }, summary: { override: 'text-modell' } } };
        expect(draftFrom(config)).toEqual({ asr_gpu: '', asr_cpu: 'cpu-modell', summary: 'text-modell' });
        expect(draftFrom(null)).toEqual({ asr_gpu: '', asr_cpu: '', summary: '' });
    });

    it('Kontextpfad und Statusbaustein', () => {
        expect(textOf(render(shell.AdminBreadcrumb, { group: 'Integrationen' }).root).replace(/\s+/g, ' ').trim())
            .toBe('Administration › Integrationen');
        const danger = render(shell.AdminStatus, { kind: 'danger', text: 'Wortliste konnte nicht geladen werden.' }).root;
        expect(findAll(danger, (item) => item.props.role === 'alert')).toHaveLength(1);
        const loading = render(shell.AdminStatus, { kind: 'loading', text: 'Lädt …' }).root;
        expect(findAll(loading, (item) => item.props.role === 'status')).toHaveLength(1);
    });
});

describe('Hash-Führung der Verwaltungsziele (S-01)', () => {
    const slugs = { users: 'benutzer', pools: 'teams' };
    const win = (hash) => {
        const calls = [];
        const record = (kind) => (state, title, url) => calls.push([kind, url]);
        return { calls, location: { hash }, history: { state: null, pushState: record('push'), replaceState: record('replace') } };
    };

    it('liest nur bekannte Ziele aus der Adresse, auch mit Abfrageteil', () => {
        expect(adminIdFromHash(slugs, '#/teams?x=1')).toBe('pools');
        expect(adminIdFromHash(slugs, '#/unbekannt')).toBeNull();
        expect(adminIdFromHash(slugs, '#/system/audit')).toBeNull();
        expect(adminIdFromHash(slugs, '')).toBeNull();
    });

    it('schreibt die Adresse nur, wenn sie abweicht', () => {
        const same = win('#/teams');
        showAdminHash(slugs, 'pools', { win: same });
        showAdminHash(slugs, 'unbekannt', { win: same });
        expect(same.calls).toEqual([]);
        const other = win('#/teams');
        showAdminHash(slugs, 'users', { win: other });
        showAdminHash(slugs, 'users', { replace: true, win: other });
        expect(other.calls).toEqual([['push', '#/benutzer'], ['replace', '#/benutzer']]);
    });

    it('fragt vor dem Wechsel nur, wenn eine Seite eine Rückfrage angemeldet hat', async () => {
        expect(await confirmFormLeave({})).toBe(true);
        expect(await confirmFormLeave({ __ploudrliFormLeave: async () => false })).toBe(false);
    });
});
