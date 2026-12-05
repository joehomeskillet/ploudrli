import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { SETTINGS_TEMPLATE, createPedalSettingsComponent, createConsentComponent } from '../../../static/js/clinic/compose-settings.js';
import { OfflineView } from '../../../static/js/clinic/compose-offline.js';

const ROOT = new URL('../../../', import.meta.url);
const read = (rel) => readFileSync(new URL(rel, ROOT), 'utf8');

function expectDarkWarning(classes) {
    const tokens = classes.split(/\s+/);
    for (const theme of ['[.dark_&]', '[[data-theme=dark]_&]']) {
        expect(tokens).toContain(theme + ':!text-[color:var(--v8-text)]');
        expect(tokens).toContain(theme + ':!bg-[var(--v8-s2)]');
        expect(tokens).toContain(theme + ':!border-[color:var(--line)]');
    }
}

// Structure of the V8 prototype pages einstellungen.html (P19), offline.html (P21), anmeldung.html (P20):
// page head with h1 and subline, then panels. Data, test ids and German labels stay with the modules.
describe('v8-118 settings page structure', () => {
    it('opens with the prototype page head and puts every section into a panel', () => {
        expect(SETTINGS_TEMPLATE).toContain('class="pagehead"');
        expect(SETTINGS_TEMPLATE).not.toContain('class="eyebrow"');
        expect(SETTINGS_TEMPLATE).toContain('<h1>{{ labels.title }}</h1>');
        expect(SETTINGS_TEMPLATE).toContain('class="subline"');
        expect(SETTINGS_TEMPLATE).toContain('v-for="card in cards"');
        // Owner 2026-12-04: the section opens as a dialog, so the list under it does not move.
        expect(SETTINGS_TEMPLATE).toContain('class="clinic-dialog clinic-dialog--wide"');
        // The card is a panel. The old inline expander was the extra panel; it is the dialog now.
        expect(SETTINGS_TEMPLATE.match(/class="panel[ "]/g).length).toBeGreaterThanOrEqual(2);
    });

    it('keeps the origin rows, the empty state and the section mounts', () => {
        expect(SETTINGS_TEMPLATE).toContain('data-testid="clinic-settings-origins"');
        expect(SETTINGS_TEMPLATE).toContain('data-testid="clinic-settings-empty"');
        expect(SETTINGS_TEMPLATE).toContain(':data-key="r.key" :data-origin="r.origin"');
        expect(SETTINGS_TEMPLATE).toContain('<component :is="pedal"');
        expect(SETTINGS_TEMPLATE).toContain('<component :is="consent"');
    });

    it('does not use the app field class on wrappers (it would add its own border) nor demo text', () => {
        for (const tpl of [SETTINGS_TEMPLATE, createPedalSettingsComponent({ ref: (v) => ({ value: v }), onBeforeUnmount() {} }).template,
            createConsentComponent({}, {}).template]) {
            expect(tpl).not.toMatch(/class="field[ "]/);
            expect(tpl).not.toMatch(/Gestaltungsvorschau|Beispieldaten|V8\.0/);
        }
    });

    it('renders pedal and consent as panels with their test ids', () => {
        const pedal = createPedalSettingsComponent({ ref: (v) => ({ value: v }), onBeforeUnmount() {} }).template;
        const consent = createConsentComponent({}, {}).template;
        expect(pedal).toContain('class="panel col-span-full"');
        expect(pedal).toContain('data-testid="clinic-settings-pedal"');
        expect(pedal).toContain('<table');
        expect(consent).toContain('class="panel"');
        expect(consent).toContain('data-testid="clinic-settings-consent-state"');
        expect(consent).toContain('class="keyvalues"');
    });

    it('keeps denied, unsaved pedal and revoke warnings readable under both dark theme selectors', () => {
        for (const template of [SETTINGS_TEMPLATE, createPedalSettingsComponent({}).template]) {
            const warning = template.match(/class="(note warning[^"]*)"/);
            expect(warning).not.toBeNull();
            expectDarkWarning(warning[1]);
        }
        // The revoke question is a dialog. Its error uses the dialog token, which is readable in both themes.
        const consent = createConsentComponent({}, {}).template;
        expect(consent).toContain('class="clinic-dialog__error"');
        expect(consent).toContain('role="alertdialog"');
    });
});

describe('v8-118 offline page structure', () => {
    const tpl = OfflineView.template;

    it('uses dark warning colours for both the locked notice and discard confirmation', () => {
        const view = OfflineView.setup({ vue: {}, crypto: {} });
        view.s.noticeKind = 'warning';
        expectDarkWarning(view.noticeClass());
        expectDarkWarning(tpl.match(/class="([^"]*)" role="alert" data-testid="discard-confirm"/)[1]);
    });

    it('has the prototype page head and two panels (drafts table, connection and check)', () => {
        expect(tpl).toContain('class="pagehead"');
        expect(tpl).not.toContain('class="eyebrow"');
        expect(tpl).toContain('<h1 id="clinic-offline-title">');
        expect(tpl).not.toContain('class="subline"');
        expect(tpl.match(/<section class="panel"/g)).toHaveLength(2);
        expect(tpl).toContain('class="table-wrap"');
        expect(tpl).toContain('class="keyvalues"');
    });

    it('keeps every test id of the module', () => {
        for (const id of ['profile', 'connection', 'notice', 'no-drafts', 'draft', 'restore', 'discard', 'discard-confirm',
            'discard-yes', 'discard-no', 'usage', 'unlock', 'lock', 'refresh', 'logout']) {
            expect(tpl).toContain('data-testid="' + id + '"');
        }
    });

    it('shows no demo content and keeps draft content out of the template', () => {
        expect(tpl).not.toMatch(/Gestaltungsvorschau|Beispieldaten|simuliert|Revisionskonflikt/);
        expect(tpl).not.toMatch(/class="field[ "]/);
    });
});

describe('v8-118 standalone login page', () => {
    const html = read('templates/login.html');
    it('links clinic-v8.css and uses the v8-ui root unconditionally', () => {
        expect(html).toContain("filename='css/clinic-v8.css'");
        expect(html).toContain('<body class="v8-ui">');
        expect(html).not.toContain('clinic_login');
        expect(html.match(/<body\b/g)).toHaveLength(1);
    });

    it('has the page head, the two panels, the password toggle and no remember checkbox', () => {
        expect(html).toContain('class="pagehead"');
        expect(html).not.toContain('class="eyebrow"');
        expect(html).toContain('<span>Zugriff</span>');
        expect(html).toContain('Der Zugriff richtet sich nach Ihrer Rolle und Ihren Berechtigungen.');
        expect(html.match(/<section class="panel"/g)).toHaveLength(2);
        expect(html).toContain('data-password-toggle="password"');
        expect(html).toContain('js/clinic/login-ui.js');
        expect(html).not.toContain('remember');
        expect(html).not.toMatch(/Gestaltungsvorschau|Beispieldaten|Demo/);
    });

    it('keeps one CSRF-protected local form and drops the stock provider controls', () => {
        expect(html.match(/form\.hidden_tag\(\)/g)).toHaveLength(1);
        expect(html).not.toContain("url_for('auth.sso_login')");
        expect(html).not.toContain('id="admin-login-form"');
    });
});
