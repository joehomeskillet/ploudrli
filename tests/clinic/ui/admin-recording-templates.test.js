import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { afterEach, describe, expect, it, vi } from 'vitest';
import RecordingTemplates, { checkTemplate, PATH } from '../../../static/js/clinic/admin-recording-templates.js';

const vueSource = new URL('../../../static/vendor/js/vue.global.js', import.meta.url);
const Vue = runInNewContext(readFileSync(vueSource, 'utf8') + '\nVue', { console });
const componentSource = readFileSync(new URL('../../../static/js/clinic/admin-recording-templates.js', import.meta.url), 'utf8');
const adminSource = readFileSync(new URL('../../../templates/admin.html', import.meta.url), 'utf8');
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

const ok = (data) => ({ outcome: 'ok', status: 200, data });
const refused = (status, outcome) => ({ outcome, status, code: null });

const row = (type, label, version, markdown, extra = {}) => ({
    recording_type: type, label, version, markdown, letterhead_template_id: null, letterhead_name: null,
    summary_markdown: null, default_summary_markdown: '### Standard für ' + label,
    updated_at: version > 1 ? '2026-11-29T10:15:00Z' : null, updated_by: version > 1 ? 'QA Admin' : null, ...extra,
});
const ITEMS = [
    row('bericht', 'Bericht', 3, '## Anlass\n## Verlauf\n'),
    row('sitzung', 'Sitzung', 1, '## Teilnehmende\n'),
    row('patientengespraech', 'Patientengespräch', 1, '## Anlass des Gesprächs\n'),
    row('notiz', 'Persönliche Notizen', 1, '> Nur für Sie sichtbar. Bitte keine Patientendaten.\n\n## Gedanken\n'),
];
const LETTERHEADS = [{ id: 'lh-1', name: 'Klinik Briefkopf', version: 2 }];

function mount(routes = {}, ask = vi.fn(async () => true)) {
    const calls = [];
    const client = {
        switchContext: vi.fn(),
        request: vi.fn(async (path, options) => {
            const method = (options && options.method) || 'GET';
            calls.push({ path, method, body: options && options.body });
            const handler = routes[method + ' ' + path];
            if (handler) return handler(options);
            if (method === 'GET' && path === PATH) return ok({ items: ITEMS.map((r) => ({ ...r })), letterheads: LETTERHEADS });
            return refused(500, 'network');
        }),
    };
    globalThis.Vue = Vue;
    const root = node();
    const app = renderer.createApp({
        ...RecordingTemplates,
        render: Vue.compile(RecordingTemplates.template, { decodeEntities: (raw) => raw }),
    }, { client, ask });
    app.mount(root);
    const byTestId = (id) => findAll(root, (item) => item.props['data-testid'] === id)[0];
    return { app, root, client, calls, ask, byTestId };
}

let mounted = null;
afterEach(() => {
    mounted?.app.unmount();
    mounted = null;
    delete globalThis.Vue;
});

const loaded = async (routes, ask) => {
    mounted = mount(routes, ask);
    await vi.waitFor(() => expect(mounted.byTestId('rt-editor')).toBeDefined());
    return mounted;
};
const type = (m, text) => m.byTestId('rt-markdown').props.onInput({ target: { value: text } });
const click = async (m, id) => {
    await m.byTestId(id).props.onClick();
    await Vue.nextTick();
};

describe('admin recording templates', () => {
    it('shows the four recording types as flat text tabs, Bericht selected first with version in the editor head', async () => {
        const m = await loaded();
        for (const [kind, label] of [['bericht', 'Bericht'], ['sitzung', 'Sitzung'],
            ['patientengespraech', 'Patientengespräch'], ['notiz', 'Persönliche Notizen']]) {
            const button = m.byTestId('rt-type-' + kind);
            expect(textOf(button)).toBe(label);
            expect(button.props.class).toMatch(/\btab\b/);
        }
        expect(textOf(m.byTestId('rt-editor'))).toMatch(/Aktuell Version 3 · Geändert am \d\d\.\d\d\.2026, \d\d:\d\d von QA Admin/);
        expect(m.byTestId('rt-type-bericht').props['aria-pressed']).toBe('true');
        expect(m.byTestId('rt-markdown').props.value).toBe('## Anlass\n## Verlauf\n');
        // Version, Änderungsstand und Startvorlage der übrigen Arten stehen nach dem Wechsel im Editorkopf.
        await click(m, 'rt-type-sitzung');
        expect(m.byTestId('rt-type-sitzung').props['aria-pressed']).toBe('true');
        expect(textOf(m.byTestId('rt-editor'))).toContain('Aktuell Version 1 · Startvorlage');
        expect(textOf(m.byTestId('rt-editor'))).not.toContain('QA Admin');
    });

    it('saves a change as a new version with the expected version and shows a confirmation', async () => {
        const m = await loaded({
            ['PUT ' + PATH + '/bericht']: (opts) => ok(row('bericht', 'Bericht', 4, opts.body.markdown,
                { letterhead_template_id: opts.body.letterhead_template_id, letterhead_name: 'Klinik Briefkopf' })),
        });
        expect(m.byTestId('rt-save').props.disabled).toBe(true);
        type(m, '## Anlass\n## Verlauf\n## Befund\n');
        m.byTestId('rt-letterhead').props.onChange({ target: { value: 'lh-1' } });
        await Vue.nextTick();
        expect(m.byTestId('rt-save').props.disabled).toBe(false);
        await click(m, 'rt-save');
        const put = m.calls.find((c) => c.method === 'PUT');
        expect(put.body).toEqual({ expected_version: 3, markdown: '## Anlass\n## Verlauf\n## Befund\n',
            letterhead_template_id: 'lh-1', summary_markdown: null });
        expect(textOf(m.byTestId('rt-saved'))).toBe('Gespeichert als Version 4.');
        expect(textOf(m.byTestId('rt-editor'))).toContain('Aktuell Version 4');
        expect(m.byTestId('rt-save').props.disabled).toBe(true);
    });

    it('edits and restores the summary without changing the document template', async () => {
        let version = 1;
        const m = await loaded({
            ['PUT ' + PATH + '/sitzung']: ({ body }) => ok(row('sitzung', 'Sitzung', ++version, body.markdown,
                { summary_markdown: body.summary_markdown })),
        });
        await click(m, 'rt-type-sitzung');
        const field = () => m.byTestId('rt-summary-markdown');
        expect(field().props.value).toBe('### Standard für Sitzung');
        expect(m.byTestId('rt-summary-restore').props.disabled).toBe(true);
        field().props.onInput({ target: { value: '### Eigene Stichpunkte' } });
        await Vue.nextTick();
        await click(m, 'rt-save');
        expect(m.calls.at(-1).body).toEqual({ expected_version: 1, markdown: '## Teilnehmende\n',
            letterhead_template_id: null, summary_markdown: '### Eigene Stichpunkte' });
        expect(field().props.value).toBe('### Eigene Stichpunkte');
        await click(m, 'rt-summary-restore');
        expect(field().props.value).toBe('### Standard für Sitzung');
        expect(textOf(m.byTestId('rt-saved'))).toContain('Speichern Sie die Änderung als neue Version');
        expect(m.calls.filter((call) => call.method === 'PUT')).toHaveLength(1);
        await click(m, 'rt-save');
        expect(m.calls.at(-1).body).toEqual({ expected_version: 2, markdown: '## Teilnehmende\n',
            letterhead_template_id: null, summary_markdown: null });
        expect(textOf(m.byTestId('rt-saved'))).toBe('Gespeichert als Version 3.');
    });

    it('explains a 409 conflict and offers reloading; the typed text stays until then', async () => {
        const m = await loaded({ ['PUT ' + PATH + '/bericht']: () => refused(409, 'conflict') });
        type(m, '## Anlass\n');
        await Vue.nextTick();
        await click(m, 'rt-save');
        expect(textOf(m.byTestId('rt-error'))).toContain('Jemand hat die Vorlage inzwischen geändert');
        expect(textOf(m.byTestId('rt-error'))).toContain('Bitte neu laden');
        expect(m.byTestId('rt-markdown').props.value).toBe('## Anlass\n');
        expect(m.byTestId('rt-save').props.disabled).toBe(true);
        const reload = findAll(m.byTestId('rt-error'), (item) => item.tag === 'button')[0];
        expect(textOf(reload)).toBe('Erneut laden');
        await reload.props.onClick();
        await vi.waitFor(() => expect(m.byTestId('rt-markdown').props.value).toBe('## Anlass\n## Verlauf\n'));
        expect(m.ask).toHaveBeenCalledTimes(1);
        expect(m.byTestId('rt-error')).toBeUndefined();
    });

    it('names the line of refused Markdown before saving and explains a server 422', async () => {
        const m = await loaded({ ['PUT ' + PATH + '/bericht']: () => refused(422, 'validation') });
        type(m, '## Anlass\n\nText\n<b>fett</b>\n');
        await Vue.nextTick();
        expect(textOf(m.byTestId('rt-issue'))).toBe('Zeile 4: HTML ist nicht erlaubt.');
        expect(m.byTestId('rt-save').props.disabled).toBe(true);
        expect(m.calls.some((c) => c.method === 'PUT')).toBe(false);
        m.byTestId('rt-letterhead').props.onChange({ target: { value: 'lh-1' } });
        type(m, '## Anlass\n');
        await Vue.nextTick();
        await click(m, 'rt-save');
        expect(textOf(m.byTestId('rt-error'))).toContain('Briefkopf ist nicht mehr verfügbar');
    });

    it('mirrors the server rule with line numbers', () => {
        expect(checkTemplate('## A\n[x](http://a)').issue.text).toBe('Zeile 2: Links und Bilder sind nicht erlaubt.');
        expect(checkTemplate('a | b').issue.text).toBe('Zeile 1: Tabellen und das Zeichen | sind nicht erlaubt.');
        expect(checkTemplate('x\n\n#### Zu tief').issue.line).toBe(3);
        expect(checkTemplate('**offen').issue.text).toBe('Zeile 1: Ein * für fett oder kursiv ist nicht geschlossen.');
        expect(checkTemplate('javascript:alert(1)').issue.line).toBe(1);
        expect(checkTemplate('x'.repeat(8001)).issue.text).toContain('höchstens 8000 Zeichen');
        expect(checkTemplate(Array.from({ length: 41 }, (_, i) => '## H' + i).join('\n')).issue.line).toBe(41);
        const { blocks, issue } = checkTemplate('## Anlass\n- **fett** und *kursiv*\n1. eins\n> Hinweis');
        expect(issue).toBeNull();
        expect(blocks.map((b) => b.kind)).toEqual(['heading', 'bullet', 'number', 'quote']);
        expect(blocks[1].runs).toEqual([{ text: 'fett', bold: true, italic: false }, { text: ' und ', bold: false, italic: false },
            { text: 'kursiv', bold: false, italic: true }]);
    });

    it('previews with fixed elements and text nodes only, never v-html', async () => {
        expect(RecordingTemplates.template).not.toMatch(/v-html|innerHTML/);
        expect(componentSource).not.toMatch(/\.innerHTML|innerHTML:|v-html=/);
        const m = await loaded();
        type(m, '## Anlass\n- **fett** Punkt\n\nKurzer Text');
        await Vue.nextTick();
        const preview = m.byTestId('rt-preview');
        expect(findAll(preview, (item) => item.tag && item.tag !== null).map((item) => item.tag))
            .toEqual(['div', 'h4', 'ul', 'li', 'strong', 'p']);
        expect(textOf(preview)).toContain('Kurzer Text');
    });

    it('shows an old version and takes it over as a new version', async () => {
        const m = await loaded({
            ['GET ' + PATH + '/bericht/versions']: () => ok({ items: [
                { version: 1, created_at: null, created_by: null },
                { version: 3, created_at: '2026-11-29T10:15:00Z', created_by: 'QA Admin' },
                { version: 2, created_at: '2026-11-28T09:00:00Z', created_by: 'QA Admin' },
            ] }),
            ['GET ' + PATH + '/bericht/versions/2']: () => ok(row('bericht', 'Bericht', 2, '## Alt\n',
                { letterhead_template_id: 'lh-1', letterhead_name: 'Klinik Briefkopf', summary_markdown: '### Alte Zusammenfassung' })),
            ['PUT ' + PATH + '/bericht']: (opts) => ok(row('bericht', 'Bericht', 4, opts.body.markdown,
                { letterhead_template_id: opts.body.letterhead_template_id })),
        });
        await click(m, 'rt-versions');
        const list = textOf(m.byTestId('rt-version-list'));
        expect(list.indexOf('Version 3')).toBeLessThan(list.indexOf('Version 2'));
        expect(list).toContain('aktuell');
        expect(m.byTestId('rt-view-3')).toBeUndefined();
        await click(m, 'rt-view-2');
        const old = m.byTestId('rt-old-version');
        expect(textOf(old)).toContain('Version 2 (nur ansehen)');
        expect(textOf(old)).toContain('Briefkopf: Klinik Briefkopf');
        expect(textOf(old)).toContain('Alt');
        await click(m, 'rt-adopt');
        const put = m.calls.find((c) => c.method === 'PUT');
        expect(put.body).toEqual({ expected_version: 3, markdown: '## Alt\n', letterhead_template_id: 'lh-1',
            summary_markdown: '### Alte Zusammenfassung' });
        expect(textOf(m.byTestId('rt-saved'))).toBe('Version 2 wurde als neue Version 4 übernommen.');
        expect(m.ask).not.toHaveBeenCalled();
    });

    it('offers only Kein Briefkopf and the system DOCX letterheads from the API', async () => {
        const m = await loaded();
        const options = findAll(m.byTestId('rt-letterhead'), (item) => item.tag === 'option');
        expect(options.map(textOf)).toEqual(['Kein Briefkopf', 'Klinik Briefkopf (Version 2)']);
        expect(options.map((o) => o.props.value)).toEqual(['', 'lh-1']);
    });

    it('warns without blocking when Persönliche Notizen lose the patient data hint', async () => {
        const m = await loaded();
        await m.byTestId('rt-type-notiz').props.onClick();
        await Vue.nextTick();
        expect(m.byTestId('rt-privacy-warning')).toBeUndefined();
        type(m, '## Gedanken\n');
        await Vue.nextTick();
        expect(textOf(m.byTestId('rt-privacy-warning'))).toContain('Bitte keine Patientendaten');
        expect(m.byTestId('rt-save').props.disabled).toBe(false);
    });

    it('asks before discarding unsaved changes when switching the type', async () => {
        const ask = vi.fn(async () => false);
        const m = await loaded({}, ask);
        type(m, '## Neu\n');
        await m.byTestId('rt-type-sitzung').props.onClick();
        await Vue.nextTick();
        expect(ask).toHaveBeenCalledTimes(1);
        expect(m.byTestId('rt-type-bericht').props['aria-pressed']).toBe('true');
        expect(m.byTestId('rt-markdown').props.value).toBe('## Neu\n');
    });

    it('says plainly when no recording type is set up and when loading fails', async () => {
        mounted = mount({ ['GET ' + PATH]: () => ok({ items: [], letterheads: [] }) });
        await vi.waitFor(() => expect(textOf(mounted.byTestId('rt-empty'))).toContain('keine Aufnahmearten'));
        expect(mounted.byTestId('rt-empty').props['data-list-state'] || mounted.byTestId('rt-empty').props.state).toBeTruthy();
        expect(mounted.byTestId('rt-editor')).toBeUndefined();
        mounted.app.unmount();
        mounted = mount({ ['GET ' + PATH]: () => refused(403, 'permission') });
        await vi.waitFor(() => expect(textOf(mounted.byTestId('rt-load-error') || mounted.root)).toContain('keinen Zugriff auf die Diktatvorlagen'));
        expect(mounted.byTestId('rt-empty')).toBeUndefined();
        mounted.app.unmount();
        mounted = mount({ ['GET ' + PATH]: () => refused(500, 'network') });
        await vi.waitFor(() => expect(textOf(mounted.byTestId('rt-load-error'))).toContain('nicht geladen'));
        const retry = findAll(mounted.byTestId('rt-load-error'), (item) => item.tag === 'button')[0];
        expect(textOf(retry)).toBe('Erneut laden');
    });

    it('keeps both drafts when the part changes and saves the global instruction on its own', async () => {
        const m = await loaded({
            ['GET ' + PATH]: () => ok({
                items: ITEMS.map((row) => ({ ...row })),
                letterheads: LETTERHEADS,
                summary_agent_prompt: 'Kurz.',
                default_summary_agent_prompt: 'Standard.',
            }),
            ['PUT ' + PATH + '/summary-agent-prompt']: ({ body }) => ok({ summary_agent_prompt: body.prompt }),
        });
        type(m, '## Anlass\nNeu\n');
        await click(m, 'rt-pane-summary');
        m.byTestId('rt-summary-markdown').props.onInput({ target: { value: '### Stichpunkte' } });
        await Vue.nextTick();
        await click(m, 'rt-pane-document');
        expect(m.byTestId('rt-markdown').props.value).toBe('## Anlass\nNeu\n');
        await click(m, 'rt-pane-summary');
        expect(m.byTestId('rt-summary-markdown').props.value).toBe('### Stichpunkte');
        await click(m, 'rt-pane-agent');
        m.byTestId('rt-agent-prompt').props.onInput({ target: { value: 'Nur Stichpunkte.' } });
        await Vue.nextTick();
        const form = findAll(m.byTestId('rt-agent'), (item) => item.tag === 'form')[0];
        await form.props.onSubmit({ preventDefault() {} });
        await Vue.nextTick();
        const put = m.calls.find((call) => call.path.endsWith('/summary-agent-prompt'));
        expect(put.body).toEqual({ prompt: 'Nur Stichpunkte.' });
        expect(m.calls.some((call) => call.method === 'PUT' && call.path.endsWith('/bericht'))).toBe(false);
        expect(m.byTestId('rt-markdown').props.value).toBe('## Anlass\nNeu\n');
        expect(m.byTestId('rt-summary-markdown').props.value).toBe('### Stichpunkte');
    });

    it('is wired as the system section Diktatvorlagen in the administration', () => {
        expect(adminSource).toContain("'#/system/diktatvorlagen': {'tab': 'recording-templates', 'label': 'Diktatvorlagen'}");
        expect(adminSource).toContain("js/clinic/admin-recording-templates.js");
        expect(adminSource).toContain('<clinic-recording-templates v-if="activeTab === \'recording-templates\'"></clinic-recording-templates>');
        // Admin-Shell (AWP-03): «Diktatvorlagen» liegt im Bereich «Sprache & Vorlagen», getrennt von «Befehle und Vorlagen».
        expect(adminSource).toContain('<admin-shell :targets="targets"');
        expect(shellSource).toContain("'clinic-admin-system-nav-' + d.id");
        expect(shellSource).toMatch(/'commands-templates', 'recording-templates', 'asr-profiles'/);
    });
});
