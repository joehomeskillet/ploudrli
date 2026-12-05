// Every Vue template of the administration and team pages compiles with the vendored Vue compiler.
// AWP-07 B-01: a bound attribute with a literal German label (`:aria-label="Gespeicherte Vorlagen"`) left the
// Vorlagen view empty at runtime while the module tests passed, because they never compiled the template.
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';

const Vue = runInNewContext(
    readFileSync(new URL('../../../static/vendor/js/vue.global.js', import.meta.url), 'utf8') + '\nVue',
    { console },
);

const client = {
    request: async () => ({ outcome: 'network', status: 0 }),
    switchContext: () => {},
    abortAll: () => {},
};

function compileErrors(template) {
    const errors = [];
    try {
        // An invalid expression throws while the render function is built (as in the browser).
        Vue.compile(template, {
            decodeEntities: (raw) => raw,
            onError: (error) => errors.push(error.message),
            onWarn: () => {},
        });
    } catch (error) {
        errors.push(String(error && error.message));
    }
    return errors;
}

// Templates of a component and of the components it registers locally.
function templatesOf(name, component, seen = new Set()) {
    if (!component || typeof component !== 'object' || seen.has(component)) return [];
    seen.add(component);
    const own = typeof component.template === 'string' ? [[name, component.template]] : [];
    const nested = Object.entries(component.components || {})
        .flatMap(([child, value]) => templatesOf(name + ' › ' + child, value, seen));
    return own.concat(nested);
}

let previousVue;
const components = {};

beforeAll(async () => {
    previousVue = globalThis.Vue;
    globalThis.Vue = Vue;
    const load = (path) => import('../../../static/js/clinic/' + path);
    const templates = await load('templates-ui.js');
    const categories = await load('categories-ui.js');
    const columns = await load('columns-ui.js');
    const regex = await load('regex-ui.js');
    const preferences = await load('preferences-ui.js');
    const pools = await load('pools-ui.js');
    const accounts = await load('accounts-ui.js');
    const users = await load('compose-users.js');
    const adminPools = await load('compose-admin-pools.js');
    const authors = await load('compose-authors.js');
    const commands = await load('compose-commands-templates.js');
    const importView = await load('compose-import.js');
    const vocabulary = await load('compose-vocabulary.js');
    const asr = await load('compose-asr-profiles.js');
    const jobs = await load('compose-jobs.js');
    const activity = await load('compose-activity.js');
    const otherServices = await load('admin-other-services.js');
    const recordingTemplates = await load('admin-recording-templates.js');
    const taskModels = await load('admin-task-models.js');
    const keycloak = await load('admin-keycloak.js');
    const directory = await load('directory-ui.js');
    const grants = await load('grants-ui.js');
    const statisticsGrants = await load('statistics-grants-ui.js');
    const acceptance = await load('acceptance-policy-ui.js');
    const devices = await load('compose-devices.js');
    const shell = await load('admin-shell.js');
    const shellComponents = shell.createAdminShellComponents(Vue);
    Object.assign(components, {
        'Vorlagen (Verwaltung)': templates.templatesComponent(Vue, { client, listQuery: '?scope=management' }),
        'Vorlagen (Teamleitung)': templates.templatesComponent(Vue, { client }),
        Kategorien: categories.categoriesComponent(Vue, { client, canManage: true }),
        Spalten: columns.columnsComponent(Vue, { client }),
        Regeln: regex.createRegexRulesComponent(Vue),
        Vorgaben: preferences.createPreferencesComponent(Vue, client, {}),
        'Zentrale Vorgaben': preferences.createCentralPreferencesComponent(Vue, client),
        'Meine Teams': pools.createPoolsComponent(Vue, client, { readOnly: true }),
        Konten: accounts.AccountsAdminPanel,
        Benutzer: users.UsersView,
        'Benutzer › Zuordnung': users.createPoolsPanel(Vue),
        Sekretariate: adminPools.AdminPoolsView,
        Diktierende: authors.AuthorsView,
        'Befehle und Vorlagen': commands.CommandsTemplatesView,
        Import: importView.ImportView,
        Wortschatz: vocabulary.VocabularyView,
        Sprachprofile: asr.AsrProfilesView,
        Verarbeitung: jobs.JobsView,
        Diktatverlauf: activity.ActivityView,
        'Andere Dienste': otherServices.default,
        Diktatvorlagen: recordingTemplates.default,
        Modellwahl: taskModels.default,
        Keycloak: keycloak.KeycloakAdmin,
        Verzeichnisabgleich: directory.DirectoryReview,
        Fachrechte: grants.createGrantsComponent(Vue, client, { userId: 1, canEdit: true }),
        Statistikrechte: statisticsGrants.createStatisticsGrantsPanel(Vue),
        'Abnahme je Diktat': acceptance.acceptancePolicyComponent(Vue, { client }),
        Diktiergeräte: devices.DevicesView,
        ...Object.fromEntries(Object.entries(shellComponents).map(([name, value]) => ['Shell ' + name, value])),
    });
});

afterAll(() => {
    if (previousVue === undefined) delete globalThis.Vue;
    else globalThis.Vue = previousVue;
});

describe('Admin-Vorlagen kompilieren mit dem echten Vue-Compiler', () => {
    it('jede Seite liefert mindestens ein Template', () => {
        for (const [name, component] of Object.entries(components)) {
            expect(templatesOf(name, component).length, name).toBeGreaterThan(0);
        }
    });

    it('kein Template meldet einen Kompilierfehler', () => {
        const failures = Object.entries(components)
            .flatMap(([name, component]) => templatesOf(name, component))
            .map(([name, template]) => [name, compileErrors(template)])
            .filter(([, errors]) => errors.length);
        expect(failures).toEqual([]);
    });

    it('meldet einen gebundenen Klartext als Fehler (Gegenprobe B-01)', () => {
        expect(compileErrors('<ul :aria-label="Gespeicherte Vorlagen"></ul>').join(' ')).toMatch(/Unexpected identifier 'Vorlagen'/);
    });
});
