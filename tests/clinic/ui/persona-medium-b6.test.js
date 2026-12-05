// Persona run 2026-12-04 (clinic-spec/evidence/persona/2026-12-04-b6), medium findings covered by manifest 1.1:
// f1-03 «Diktatdetails» button, f1-06 one release hint in Ausgabe, f1-08 «Weitere Formate», f1-04 context buttons with text.
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { OutputView, REASONS, TEXT as OUTPUT_TEXT, targetView } from '../../../static/js/clinic/compose-output.js';
import { DictationDocument } from '../../../static/js/clinic/document-ui.js';
import { CorrectionView, TEXT as CORRECTION_TEXT } from '../../../static/js/clinic/compose-correction.js';

const read = (path) => readFileSync(new URL('../../../' + path, import.meta.url), 'utf8');
const Vue = runInNewContext(read('static/vendor/js/vue.global.js') + '\nVue', { console });
const marked = runInNewContext(read('static/vendor/js/marked.min.js') + '\nmarked', {});

const node = (text = '') => ({ text, children: [], props: {}, style: {} });
function remove(item) {
    const { parent } = item;
    parent.children.splice(parent.children.indexOf(item), 1);
    item.parent = null;
}
function insert(item, parent, before) {
    if (item.parent) remove(item);
    item.parent = parent;
    const index = before ? parent.children.indexOf(before) : parent.children.length;
    parent.children.splice(index, 0, item);
}
const renderer = Vue.createRenderer({
    createElement: (tag) => ({
        ...node(), tag,
        ...(tag === 'dialog' ? { open: false, showModal() { this.open = true; }, close() { this.open = false; } } : {}),
    }),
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
const findAll = (item, predicate) => [...(predicate(item) ? [item] : []), ...item.children.flatMap((c) => findAll(c, predicate))];
const textOf = (item) => item.text + item.children.map(textOf).join('');
const compile = (template) => Vue.compile(template, { decodeEntities: (raw) => raw });
const compiled = (component) => ({ ...component, render: compile(component.template) });
const ok = (data, status = 200) => ({ outcome: 'ok', status, data });
const classOf = (item) => String(item.props.class || '');

beforeEach(() => {
    vi.stubGlobal('Vue', Vue);
    vi.stubGlobal('marked', marked);
    vi.stubGlobal('window', { confirmDialog: vi.fn(async () => false), addEventListener: vi.fn(), removeEventListener: vi.fn() });
});
afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
});

describe('f1-06 Ausgabe without a released version', () => {
    const targets = [
        ...['txt', 'docx', 'rtf', 'odt'].map((id) => ({ id, channel: 'file', available: false, reason: 'not_released' })),
        { id: 'pdf', channel: 'file', available: false, reason: 'forbidden' },
    ];
    const client = (offered = targets) => ({
        request: vi.fn(async (path) => {
            if (path.includes('/output-targets')) return ok({ dictation_id: 'd-1', released_revision_id: null, targets: offered });
            if (path === '/templates') return ok({ items: [] });
            if (path === '/preferences/output') return ok({ formats: [], version: 1, open_after_export: false });
            return { outcome: 'http', status: 404 };
        }),
    });

    it('marks a target that only waits for the release, and keeps other reasons per row', () => {
        expect(targetView({ id: 'txt', channel: 'file', available: false, reason: 'not_released' }, null).needsRelease).toBe(true);
        expect(targetView({ id: 'txt', channel: 'file', available: true }, null).needsRelease).toBe(true);
        expect(targetView({ id: 'txt', channel: 'file', available: false, reason: 'forbidden' }, null).needsRelease).toBe(false);
        expect(targetView({ id: 'txt', channel: 'file', available: false, reason: 'not_released' }, 'r1').needsRelease).toBe(false);
        expect(targetView({ id: 'txt', channel: 'file', available: true }, 'r1').needsRelease).toBe(false);
    });

    it('says once above the list what comes first; rows keep their names and locked buttons without the repeated sentence', async () => {
        const root = node();
        const app = renderer.createApp(compiled(OutputView), { client: client(), dictationId: 'd-1', vue: Vue });
        app.mount(root);
        const byTestId = (id) => findAll(root, (item) => item.props['data-testid'] === id);
        try {
            await vi.waitFor(() => expect(byTestId('not-released')).toHaveLength(1));
            const note = byTestId('not-released')[0];
            expect(textOf(note)).toBe('Den vorhandenen Arbeitsstand können Sie in den Diktatdetails als Textdatei herunterladen, offizielle Ausgabedateien erst nach der Freigabe unter «Prüfen und Freigeben».');
            expect(note.props.id).toBe('out-not-released');
            expect(textOf(root).split(REASONS.not_released)).toHaveLength(1);
            expect(textOf(root)).not.toContain('Keine freigegebene Version');
            // The one different reason is still shown at its row.
            const unavailable = byTestId('unavailable');
            expect(unavailable.map(textOf)).toEqual([REASONS.forbidden]);
            expect(findAll(root, (item) => item.tag === 'th').map(textOf)).toEqual(
                [OUTPUT_TEXT.colTarget, OUTPUT_TEXT.colStatus, OUTPUT_TEXT.colAction]);
            const rows = findAll(root, (item) => item.tag === 'tr' && item.props['data-target']);
            expect(rows.map((row) => row.props['data-target'])).toEqual(['txt', 'docx', 'rtf', 'odt', 'pdf']);
            const buttons = rows.map((row) => findAll(row, (item) => item.tag === 'button')[0]);
            // The server refuses the export without a release: the buttons stay visible and locked, the reason is the note.
            expect(buttons.map((button) => [textOf(button), button.props.disabled])).toEqual(
                Array(5).fill([OUTPUT_TEXT.export, true]));
            expect(buttons.map((button) => button.props['aria-describedby'])).toEqual(
                ['out-not-released', 'out-not-released', 'out-not-released', 'out-not-released', undefined]);
        } finally {
            app.unmount();
        }
    });

    it('says a reason that every format shares once above the list, not in each row', async () => {
        const profile = ['txt', 'docx', 'rtf', 'odt'].map((id) => ({ id, channel: 'file', available: false, reason: 'profile' }));
        const root = node();
        const app = renderer.createApp(compiled(OutputView), { client: client(profile), dictationId: 'd-1', vue: Vue });
        app.mount(root);
        const byTestId = (id) => findAll(root, (item) => item.props['data-testid'] === id);
        try {
            await vi.waitFor(() => expect(byTestId('not-released')).toHaveLength(1));
            expect(textOf(byTestId('not-released')[0])).toBe(REASONS.profile);
            expect(byTestId('unavailable')).toEqual([]);
            expect(textOf(root).split(REASONS.profile)).toHaveLength(2);
            const buttons = findAll(root, (item) => item.tag === 'tr' && item.props['data-target'])
                .map((row) => findAll(row, (item) => item.tag === 'button')[0]);
            expect(buttons.map((button) => [button.props.disabled, button.props['aria-describedby']])).toEqual(
                Array(4).fill([true, 'out-not-released']));
        } finally {
            app.unmount();
        }
    });

    it('shows one sentence about who exports instead of a locked table without permission (owner F2)', async () => {
        const forbidden = ['txt', 'docx', 'rtf', 'odt', 'clipboard'].map((id) => (
            { id, channel: id === 'clipboard' ? 'clipboard' : 'file', available: false, reason: 'forbidden' }));
        const root = node();
        const app = renderer.createApp(compiled(OutputView), { client: client(forbidden), dictationId: 'd-1', vue: Vue });
        app.mount(root);
        const byTestId = (id) => findAll(root, (item) => item.props['data-testid'] === id);
        try {
            await vi.waitFor(() => expect(byTestId('who-exports')).toHaveLength(1));
            expect(textOf(byTestId('who-exports')[0])).toBe('Die Ausgabe macht das Sekretariat.');
            expect(textOf(findAll(root, (item) => item.props.class === 'subline')[0])).toBe(OUTPUT_TEXT.sublineForbidden);
            expect(findAll(root, (item) => ['table', 'button', 'input', 'select'].includes(item.tag))).toEqual([]);
            expect(byTestId('not-released')).toEqual([]);
        } finally {
            app.unmount();
        }
    });

    it('adapts subline to actual clipboard availability and hides an empty Status column (persona f1-04)', async () => {
        const noClipTargets = ['txt', 'docx'].map((id) => ({ id, channel: 'file', available: false, reason: 'not_released' }));
        const root = node();
        const app = renderer.createApp(compiled(OutputView), { client: client(noClipTargets), dictationId: 'd-1', vue: Vue });
        app.mount(root);
        try {
            await vi.waitFor(() => expect(findAll(root, (item) => item.props['data-testid'] === 'not-released')).toHaveLength(1));
            const subline = findAll(root, (item) => item.props.class === 'subline')[0];
            expect(textOf(subline)).toBe(OUTPUT_TEXT.sublineFiles);
            expect(textOf(subline)).not.toContain('Text kopieren');
            const headers = findAll(root, (item) => item.tag === 'th').map(textOf);
            expect(headers).toEqual([OUTPUT_TEXT.colTarget, OUTPUT_TEXT.colAction]);
        } finally {
            app.unmount();
        }

        const withClip = [
            ...noClipTargets,
            { id: 'clipboard', channel: 'clipboard', available: true, reason: null, revision_id: 'r-clip', binding: 'working_copy' },
        ];
        const root2 = node();
        const OutputWithStubClip = {
            ...compiled(OutputView),
            components: { ClipboardCopy: { render: compile('<div data-testid="stub-clipboard" />') } },
        };
        const app2 = renderer.createApp(OutputWithStubClip, { client: client(withClip), dictationId: 'd-1', vue: Vue });
        app2.mount(root2);
        try {
            await vi.waitFor(() => expect(findAll(root2, (item) => item.props['data-testid'] === 'not-released')).toHaveLength(1));
            const subline2 = findAll(root2, (item) => item.props.class === 'subline')[0];
            expect(textOf(subline2)).toBe(OUTPUT_TEXT.subline);
        } finally {
            app2.unmount();
        }
    });
});

describe('f1-08 «Word herunterladen» visible, further formats grouped', () => {
    const state = { status: 'ready', may_edit: true, may_generate: false, transcript_revision_id: 'rev-1',
        template: { recording_type: 'notiz', version: 1, markdown: '## Anlass' },
        document: { id: 'doc-1', markdown: '## Anlass\nText', kind: 'HUMAN', transcript_revision_id: 'rev-1', template_version: 1,
            created_at: '2026-12-04T09:00:00Z', author: { id: 7, name: 'Synthetisch' } } };

    function mount(template, setup) {
        const root = node();
        const app = renderer.createApp({
            components: { DictationDocument: compiled(DictationDocument) },
            render: compile(template),
            setup,
        });
        app.mount(root);
        return { root, app };
    }

    it('shows Word in the button row and Text and Markdown in a native «Weitere Formate» group', async () => {
        const client = { request: vi.fn(async () => ok(state)) };
        const download = vi.fn();
        const events = [];
        const { root, app } = mount(`<DictationDocument :client="client" dictation-id="d-1" recording-type="notiz" @exports-shown="events.push($event)">
            <template #more-formats><button type="button" class="button !min-h-12" @click="download()">Text herunterladen</button></template>
          </DictationDocument>`, () => ({ client, download, events }));
        try {
            await vi.waitFor(() => expect(findAll(root, (item) => item.props['data-testid'] === 'document-word')).toHaveLength(1));
            const word = findAll(root, (item) => item.props['data-testid'] === 'document-word')[0];
            const [details] = findAll(root, (item) => item.props['data-testid'] === 'document-more-formats');
            expect(details.tag).toBe('dialog');
            expect(classOf(details)).toContain('clinic-dialog');
            expect(details.props.open).toBeUndefined();
            expect(findAll(details, (item) => item === word)).toEqual([]);
            const [summary] = findAll(root, (item) => item.tag === 'button' && item.props['aria-haspopup'] === 'dialog');
            expect(textOf(summary)).toBe('Weitere Formate');
            expect(classOf(summary)).toContain('button');
            expect(classOf(summary)).toContain('!min-h-12');
            const inside = findAll(details, (item) => item.tag === 'button');
            expect(inside.map(textOf)).toEqual(['Text herunterladen', 'Markdown herunterladen', 'Schliessen']);
            for (const button of inside.slice(0, 2)) {
                expect(classOf(button)).toContain('button');
                expect(classOf(button)).toContain('!min-h-12');
            }
            inside[0].props.onClick();
            expect(download).toHaveBeenCalledTimes(1);
            // Word stays the visible download; OpenCloud keeps its own button outside the group.
            const opencloud = findAll(root, (item) => item.props['data-testid'] === 'document-opencloud')[0];
            expect(findAll(details, (item) => item === opencloud)).toEqual([]);
            expect(textOf(word)).toBe('Word herunterladen');
            expect(events).toEqual([false, true]);
            // While the dialog is open the background layout and single Text download stay in place.
            findAll(root, (item) => item.tag === 'button' && textOf(item) === 'Dokument bearbeiten')[0].props.onClick();
            await vi.waitFor(() => expect(findAll(root, (item) => item.tag === 'dialog' && item.open)).toHaveLength(1));
            expect(events).toEqual([false, true]);
            expect(findAll(root, (item) => item.props['data-testid'] === 'document-more-formats')).toEqual([details]);
        } finally {
            app.unmount();
        }
    });

    it('has no empty group for a read-only report without further formats', async () => {
        const client = { request: vi.fn(async () => ok(state)) };
        const { root, app } = mount('<DictationDocument :client="client" dictation-id="d-1" recording-type="bericht" read-only />',
            () => ({ client }));
        try {
            await vi.waitFor(() => expect(findAll(root, (item) => item.props['data-testid'] === 'document-word')).toHaveLength(1));
            expect(findAll(root, (item) => item.props['data-testid'] === 'document-more-formats')).toEqual([]);
            expect(findAll(root, (item) => textOf(item) === 'Markdown herunterladen')).toEqual([]);
        } finally {
            app.unmount();
        }
    });

    it('moves the private text download next to Word once the document group is shown', () => {
        const priv = read('static/js/clinic/private-recording-view.js');
        expect(priv).toMatch(/<template v-if="!state\.exportsShown">\s*<button[^>]*data-testid="private-text-download"/);
        expect(priv).toMatch(/@exports-shown="state\.exportsShown = \$event"/);
        expect(priv).toMatch(/<template #more-formats>\s*<button v-if="state\.text"[^>]*data-testid="private-text-download"[^>]*\s*@click="controller\.download\(\)">Text herunterladen<\/button>/);
    });
});

describe('f1-04 context buttons under the summary show a short text', () => {
    const tpl = CorrectionView.components.CorrectionBody.template;
    const tools = tpl.slice(tpl.indexOf('<div class="context-tools">'), tpl.indexOf('</div>', tpl.indexOf('<div class="context-tools">')));

    it('gives every context button a visible text that starts its accessible name', () => {
        const buttons = tools.match(/<button[\s\S]*?<\/button>/g);
        expect(buttons).toHaveLength(4);
        const pairs = [
            ['TEXT.ctxAssignment', 'TEXT.ctxAssignmentShort'], ['TEXT.ctxMarks', 'TEXT.ctxMarksShort'],
            ['TEXT.ctxOptions', 'TEXT.ctxOptionsShort'], ['TEXT.reload', 'TEXT.reload'],
        ];
        pairs.forEach(([name, short], index) => {
            expect(buttons[index]).toContain(`:aria-label="${name}"`);
            // Owner F4 (2026-12-05): «Prüfmarken» carries no flag; the flag only means «Prüfmarke einfügen».
            const icon = name === 'TEXT.ctxMarks' ? '>' : '<ClinicUiIcon name="[a-z-]+" />';
            expect(buttons[index]).toMatch(new RegExp(`${icon}<span>\\{\\{ ${short.replace('.', '\\.')} \\}\\}</span></button>$`));
            expect(buttons[index].includes('ClinicUiIcon')).toBe(name !== 'TEXT.ctxMarks');
            const full = CORRECTION_TEXT[name.slice(5)];
            const visible = CORRECTION_TEXT[short.slice(5)];
            expect(full.startsWith(visible)).toBe(true);
        });
        expect([CORRECTION_TEXT.ctxAssignmentShort, CORRECTION_TEXT.ctxMarksShort, CORRECTION_TEXT.ctxOptionsShort, CORRECTION_TEXT.reload])
            // ICON-02: no second «Diktatdetails» on the Schreibplatz; the tab of that name stays.
            .toEqual(['Zuständigkeit', 'Prüfmarken', 'Wiedergabeoptionen', 'Neu laden']);
        // Nothing removed: the drawers, test hooks and tooltips stay.
        for (const hook of ['data-context-toggle="assignment"', 'data-context-toggle="marks"', 'data-context-toggle="options"', 'data-testid="reload"']) {
            expect(tools).toContain(hook);
        }
        expect(tools.match(/v-tip=/g)).toHaveLength(4);
    });

    it('lets the labelled context buttons grow with their text, at least 44 px high', () => {
        const source = read('static/js/clinic/compose-correction.js');
        expect(source).toContain('.v8-ui .editor-page .context-tools .icon-button{width:auto;padding-inline:var(--ui-space-3);gap:var(--ui-space-2);'
            + 'font-size:var(--ui-font-control)');
        expect(read('static/css/clinic-v8.css')).toContain('.v8-ui .context-tools .icon-button{width:var(--v8-action-min,44px);height:var(--v8-action-min,44px)}');
    });
});
