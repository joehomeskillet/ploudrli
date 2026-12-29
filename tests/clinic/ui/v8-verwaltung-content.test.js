import { readFileSync } from 'node:fs';
import { adminListComponents } from '../../../static/js/clinic/admin-list.js';
import { describe, expect, it, vi } from 'vitest';
import { AdminPageHeader } from '../../../static/js/clinic/admin-shell.js';
import { VocabularyView, VOCABULARY_VIEW_TEMPLATE } from '../../../static/js/clinic/compose-vocabulary.js';
import { COMMANDS_TEMPLATES_TEMPLATE, CommandsTemplatesView } from '../../../static/js/clinic/compose-commands-templates.js';
import { AsrProfilesView, createSections, createTrainingController } from '../../../static/js/clinic/compose-asr-profiles.js';

const head = adminListComponents({}).AdminPageHeader.template;
const css = readFileSync(new URL('../../../static/css/clinic-admin.css', import.meta.url), 'utf8');

describe('V8 prototype structure of the content Verwaltung pages', () => {
    it.each([
        ['vocabulary', VocabularyView],
        ['commands and templates', CommandsTemplatesView],
        ['asr profiles', AsrProfilesView],
    ])('%s renders the V8 page head under the v8-page root', (_name, view) => {
        const { template } = view;
        expect(template).toContain('v8-page');
        expect(view.components.AdminPageHeader).toBe(AdminPageHeader);
        expect(template.match(/<admin-page-header\b/g)).toHaveLength(1);
        expect(AdminPageHeader.template).toContain('class="pagehead cadm-pagehead"');
        expect(AdminPageHeader.template).toContain('class="head-actions"');
        expect(AdminPageHeader.template.match(/<h1\b/g)).toHaveLength(1);
        if (view === AsrProfilesView) expect(template).not.toMatch(/class="subline"|#actions/);
        else expect(template).toMatch(/<template #details>[\s\S]*?class="subline"[\s\S]*?<\/template>/);
        expect(template).not.toContain('class="eyebrow"');
        expect(template).not.toMatch(/<h1\b/);
        if (view !== AsrProfilesView) {
            expect(template).toMatch(/<p v-if="state\.status === 'loading'"[^>]*role="status"/);
        }
        expect(template + head).not.toContain('class="eyebrow"');
        expect((template + head).match(/<h1[ >]/g)).toHaveLength(1);
    });

    it('uses the prototype tab bar and panel card, keeping tab roles', () => {
        for (const template of [VOCABULARY_VIEW_TEMPLATE, COMMANDS_TEMPLATES_TEMPLATE]) {
            expect(template).toContain('class="tabs" role="tablist"');
            expect(template).toContain('role="tab"');
            expect(template).toContain('class="panel cadm-list-panel"');
        }
    });

    it('keeps the reload control in the head actions of the commands view', () => {
        expect(COMMANDS_TEMPLATES_TEMPLATE).toMatch(/<template #actions>\s*<button[^>]*data-testid="reload"/);
        expect(COMMANDS_TEMPLATES_TEMPLATE).toMatch(/<template #actions>[\s\S]*data-testid="reload"[\s\S]*<\/template>/);
    });

    it.each([VOCABULARY_VIEW_TEMPLATE, COMMANDS_TEMPLATES_TEMPLATE])('scrolls wide tab content inside its panel', (template) => {
        expect(template).toMatch(/<div[^>]*class="panel cadm-list-panel"[^>]*>\s*(?:<keep-alive[^>]*>\s*)?<component/);
        expect(css).toMatch(/\.cadm-list-panel\s*\{[^}]*overflow-x:\s*auto/);
    });

    it('loads Bausteine from the text-blocks resource with a create dialog', async () => {
        const vue = {
            reactive: (state) => state, computed: (get) => ({ get value() { return get(); } }),
            markRaw: (value) => value, ref: (value) => ({ value }),
            watch() {}, onMounted() {}, onBeforeUnmount() {},
        };
        const client = {
            switchContext() {},
            request: async (path) => {
                expect(path).toBe('/resources/text-blocks');
                return { outcome: 'ok', status: 200, data: { items: [{ id: 'b1', title: 'Schlussformel', scope: 'personal' }] } };
            },
        };
        const view = CommandsTemplatesView.setup({ currentUser: { id: 1 }, client, vue });
        view.choose('blocks');
        await vi.waitFor(() => expect(view.state.status).toBe('ready'));
        expect(view.state.blocks).toHaveLength(1);
        expect(COMMANDS_TEMPLATES_TEMPLATE).toContain('data-testid="block-catalog"');
        expect(COMMANDS_TEMPLATES_TEMPLATE).toMatch(/id="cct-block-editor"/);
        expect(COMMANDS_TEMPLATES_TEMPLATE).toMatch(/class="btn btn--primary"[^>]*>Baustein anlegen/);
        expect(COMMANDS_TEMPLATES_TEMPLATE).not.toContain("Textbausteine sind noch nicht verfügbar.");
    });

    it('moves the active training chip with the checked radio', () => {
        const training = createSections({}).training;
        const radio = training.template.match(/<button[^>]*role="radio"[^>]*>/)[0];
        expect(radio).toContain('class="filter-pill" :class="{ active: k.selected }"');
        expect(radio).toContain(':aria-checked="k.selected');
        const controller = createTrainingController({ client: {} });
        expect(controller.view().kinds.filter(k => k.selected).map(k => k.value)).toEqual(['language_model']);
        controller.setKind('acoustic');
        expect(controller.view().kinds.filter(k => k.selected).map(k => k.value)).toEqual(['acoustic']);
    });

    it('asr sections are cards with table wrappers and status tags', () => {
        const Vue = { shallowRef: (v) => ({ value: v }), onMounted() {}, onBeforeUnmount() {} };
        const s = createSections(Vue);
        for (const part of [s.consent, s.training, s.capabilities]) expect(part.template).toContain('class="panel"');
        expect(s.training.template).toContain('table-wrap');
        expect(s.capabilities.template).toContain('table-wrap');
        expect(s.capabilities.template).toContain('class="tag"');
    });

    it('maps run states to prototype tag variants', () => {
        const c = createTrainingController({ client: { request: async () => ({ outcome: 'ok', data: {} }) } });
        c.state.runs = [
            { id: 'a', kind: 'acoustic', items: 1, state: 'queued' },
            { id: 'b', kind: 'acoustic', items: 1, state: 'failed' },
            { id: 'c', kind: 'acoustic', items: 1, state: 'completed' },
        ];
        expect(c.view().runs.map((r) => r.stateTag)).toEqual(['wait', 'error', '']);
    });
});
