import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import {
    DictationDocument, applyDocumentFormat, documentFileName, saveTextFile, templateHeadings,
} from '../../../static/js/clinic/document-ui.js';
import { MarkdownEditor } from '../../../static/js/clinic/markdown-toolbar-ui.js';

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
const compiled = (component) => ({ ...component, render: Vue.compile(component.template, { decodeEntities: (raw) => raw }) });
const ok = (data, status = 200) => ({ outcome: 'ok', status, data });
const fail = (outcome, status) => ({ outcome, status, code: null });

const TEMPLATE = { recording_type: 'bericht', version: 2, markdown: '## Anlass\n## Verlauf\n## Befund' };
const state = (extra = {}) => ({
    status: 'empty', document: null, template: TEMPLATE, transcript_revision_id: 'rev-1',
    may_edit: true, may_generate: false, ...extra,
});
const doc = (extra = {}) => ({
    id: 'doc-7', markdown: '## Anlass\nSynthetischer Text', kind: 'HUMAN', transcript_revision_id: 'rev-1',
    template_version: 2, created_at: '2026-11-30T09:15:00Z', author: { id: 7, name: 'Dr. Synthetisch' }, ...extra,
});

let confirmDialog;
beforeEach(() => {
    confirmDialog = vi.fn(async () => false);
    vi.stubGlobal('Vue', Vue);
    vi.stubGlobal('marked', marked);
    vi.stubGlobal('window', { confirmDialog, addEventListener: vi.fn(), removeEventListener: vi.fn() });
});
afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    vi.useRealTimers();
});

function mountDocument(client, props = {}) {
    const root = node();
    const app = renderer.createApp({
        ...compiled(DictationDocument),
        components: DictationDocument.components,
    }, { client, dictationId: 'd-1', recordingType: 'bericht', recordingTime: { at: '2026-11-29T14:06:00Z' }, ...props });
    app.mount(root);
    const byTestId = (id) => findAll(root, (item) => item.props['data-testid'] === id)[0];
    const button = (label) => findAll(root, (item) => item.tag === 'button' && textOf(item).trim() === label)[0];
    return { root, app, byTestId, button };
}

describe('Dokument tab content', () => {
    it('renders script and links only as text, without v-html, and links Word to the shown version', async () => {
        const markdown = '## Befund\n<script>alert(1)</script>\n\n[Klick](javascript:alert(2)) und **fett**';
        const client = { request: vi.fn(async () => ok(state({ status: 'ready', document: doc({ markdown }) }))) };
        const { root, app, byTestId } = mountDocument(client);
        try {
            await vi.waitFor(() => expect(byTestId('document-view')).toBeDefined());
            const view = byTestId('document-view');
            expect(findAll(view, (item) => ['script', 'a', 'iframe', 'img'].includes(item.tag))).toEqual([]);
            expect(findAll(root, (item) => 'innerHTML' in item.props)).toEqual([]);
            expect(textOf(view)).toContain('<script>alert(1)</script>');
            expect(textOf(view)).toContain('Klick');
            expect(findAll(view, (item) => item.tag === 'strong').map(textOf)).toEqual(['fett']);
            expect(findAll(view, (item) => item.tag === 'h3').map(textOf)).toEqual(['Befund']);
            expect(byTestId('document-word').props.href).toBe('/api/clinic/v1/dictations/d-1/document/doc-7/docx');
            expect(textOf(byTestId('document-word'))).toContain('Word herunterladen');
            expect(byTestId('document-onenote').props.href).toBe('/api/clinic/v1/dictations/d-1/document/doc-7/mht');
            expect(textOf(byTestId('document-onenote'))).toContain('OneNote (.mht)');
            expect(textOf(byTestId('document-basis'))).toContain('Vorlage Version 2');
            expect(client.request.mock.calls).toEqual([['/dictations/d-1/document']]);
        } finally {
            app.unmount();
        }
        for (const file of ['document-ui.js', 'compose-detail.js', 'private-recording-view.js']) {
            expect(read('static/js/clinic/' + file)).not.toMatch(/v-html|innerHTML/);
        }
    });

    it('shows the preview of the edited text through the same renderer', async () => {
        const client = { request: vi.fn(async () => ok(state())) };
        const { app, byTestId, button } = mountDocument(client);
        try {
            await vi.waitFor(() => expect(button('Ausfüllen')).toBeDefined());
            expect(textOf(byTestId('document-template'))).toContain('Verlauf');
            button('Ausfüllen').props.onClick();
            await vi.waitFor(() => expect(byTestId('document-textarea')).toBeDefined());
            expect(byTestId('document-textarea').props.value).toBe(TEMPLATE.markdown);
            byTestId('document-textarea').props.onInput({ target: { value: '## Anlass\n<b>x</b> [a](https://x.example)' } });
            await vi.waitFor(() => expect(textOf(byTestId('document-preview'))).toContain('<b>x</b>'));
            const preview = byTestId('document-preview');
            expect(findAll(preview, (item) => ['a', 'b'].includes(item.tag))).toEqual([]);
        } finally {
            app.unmount();
        }
    });

    it('offers the AI button only with may_generate and posts the shown version as parent', async () => {
        const responses = [ok(state({ may_generate: true })), ok(state({ status: 'queued', may_generate: true }), 202),
            ok(state({ status: 'ready', document: doc({ kind: 'AI' }), may_generate: true }))];
        const client = { request: vi.fn(async () => responses.shift()) };
        vi.useFakeTimers();
        const { root, app, byTestId, button } = mountDocument(client);
        try {
            await vi.waitFor(() => expect(byTestId('document-generate')).toBeDefined());
            expect(textOf(byTestId('document-generate'))).toBe('Mit KI ausfüllen');
            expect(textOf(byTestId('document-fill'))).toBe('Selbst ausfüllen');
            byTestId('document-generate').props.onClick();
            await vi.waitFor(() => expect(client.request).toHaveBeenCalledTimes(2));
            expect(client.request.mock.calls[1]).toEqual(['/dictations/d-1/document/generate',
                { method: 'POST', body: { parent_document_id: null } }]);
            await vi.waitFor(() => expect(textOf(root)).toContain('Das dauert bis zu 2 Minuten.'));
            await vi.advanceTimersByTimeAsync(2500);
            await vi.waitFor(() => expect(byTestId('document-view')).toBeDefined());
            expect(button('Mit KI ausfüllen')).toBeUndefined();
            expect(textOf(root)).not.toContain('Das dauert bis zu 2 Minuten.');
        } finally {
            app.unmount();
        }

        const without = { request: vi.fn(async () => ok(state({ status: 'stale', document: doc() }))) };
        const second = mountDocument(without);
        try {
            await vi.waitFor(() => expect(second.byTestId('document-stale')).toBeDefined());
            expect(second.byTestId('document-generate')).toBeUndefined();
            expect(second.button('Neu ausfüllen')).toBeUndefined();
        } finally {
            second.app.unmount();
        }
    });

    it('keeps the text after a 409 and offers to reload; a save shows a confirmation', async () => {
        const saved = state({ status: 'ready', document: doc({ id: 'doc-8', markdown: '## Anlass\nNeu' }) });
        const responses = [ok(state({ status: 'ready', document: doc() })), fail('conflict', 409), ok(saved, 201)];
        const client = { request: vi.fn(async () => responses.shift()) };
        const { app, byTestId, button } = mountDocument(client);
        try {
            await vi.waitFor(() => expect(button('Dokument bearbeiten')).toBeDefined());
            button('Dokument bearbeiten').props.onClick();
            await vi.waitFor(() => expect(byTestId('document-textarea')).toBeDefined());
            byTestId('document-textarea').props.onInput({ target: { value: '## Anlass\nNeu' } });
            button('Speichern').props.onClick();
            await vi.waitFor(() => expect(byTestId('document-error')).toBeDefined());
            expect(client.request.mock.calls[1]).toEqual(['/dictations/d-1/document',
                { method: 'POST', body: { parent_document_id: 'doc-7', markdown: '## Anlass\nNeu' } }]);
            expect(textOf(byTestId('document-error'))).toContain('Ihre Fassung wurde nicht gespeichert');
            expect(byTestId('document-textarea').props.value).toBe('## Anlass\nNeu');
            expect(button('Neu laden')).toBeDefined();
            button('Speichern').props.onClick();
            await vi.waitFor(() => expect(textOf(byTestId('document-notice'))).toBe('Das Dokument wurde gespeichert.'));
            expect(byTestId('document-word').props.href).toContain('/document/doc-8/docx');
        } finally {
            app.unmount();
        }
    });

    it('shows the no-patient-data hint for Persönliche Notizen and saves Markdown with the shared helper', async () => {
        const client = { request: vi.fn(async () => ok(state({ status: 'ready', document: doc() }))) };
        const { app, byTestId, button } = mountDocument(client, { recordingType: 'notiz' });
        const link = { click: vi.fn() };
        vi.stubGlobal('document', { createElement: () => link });
        const objectUrl = vi.spyOn(URL, 'createObjectURL').mockReturnValue('blob:doc');
        vi.spyOn(URL, 'revokeObjectURL').mockImplementation(() => {});
        try {
            await vi.waitFor(() => expect(byTestId('document-view')).toBeDefined());
            expect(textOf(byTestId('document-no-patient-data'))).toBe('Nur für Sie. Bitte keine Patientendaten.');
            expect(byTestId('document-no-patient-data').props.class).toBe('hint');
            button('Markdown herunterladen').props.onClick();
            expect(link.download).toBe('Persönliche Notizen 29.11.2026 15-06.md');
            const blob = objectUrl.mock.calls[0][0];
            expect(blob.type).toBe('text/markdown;charset=utf-8');
            expect(await blob.text()).toBe('## Anlass\nSynthetischer Text');
        } finally {
            app.unmount();
        }
        const second = mountDocument(client);
        try {
            await vi.waitFor(() => expect(second.byTestId('document-view')).toBeDefined());
            expect(second.byTestId('document-no-patient-data')).toBeUndefined();
        } finally {
            second.app.unmount();
        }
        expect(read('static/js/clinic/private-recording-view.js')).toMatch(/saveTextFile\(RECORDING_TYPES/);
        expect(read('static/js/clinic/private-recording-view.js')).not.toMatch(/createObjectURL/);
    });

    it('helpers: headings and file names', () => {
        expect(templateHeadings('> Hinweis\n\n## Gedanken\n### Ideen\ntext')).toEqual(['Gedanken', 'Ideen']);
        expect(documentFileName('bericht', { at: '2026-11-29T14:06:00Z' }, 'md')).toBe('Bericht 29.11.2026 15-06.md');
        expect(documentFileName('x', null, 'md')).toBe('Dokument.md');
        expect(typeof saveTextFile).toBe('function');
    });
});

// Owner Q-VIEW-CARDS (2026-11-30): the tabs «Diktat»/«Aufnahme» / «Dokument» are replaced by one page of cards.
describe('cards instead of tabs', () => {
    it('titles the card with the recording type, keeps «Selbst ausfüllen» a real button and says the AI runs locally', async () => {
        const client = { request: vi.fn(async () => ok(state({ may_generate: true }))) };
        const { app, byTestId, root } = mountDocument(client, { recordingType: 'notiz' });
        try {
            await vi.waitFor(() => expect(byTestId('document-generate')).toBeDefined());
            expect(textOf(findAll(root, (item) => item.tag === 'h2')[0])).toBe('Word-Dokument «Persönliche Notizen»');
            expect(byTestId('document-generate').props.class).toContain('primary');
            const fill = byTestId('document-fill');
            expect(fill.props.class).toBe('button !min-h-12');
            expect(JSON.stringify(fill.props.class)).not.toContain('quiet');
            expect(textOf(byTestId('document-local-ai'))).toBe('Die KI läuft lokal, ohne Cloud-Dienst.');
        } finally {
            app.unmount();
        }
        const plain = mountDocument({ request: vi.fn(async () => ok(state())) }, { recordingType: '' });
        try {
            await vi.waitFor(() => expect(plain.byTestId('document-fill')).toBeDefined());
            expect(textOf(findAll(plain.root, (item) => item.tag === 'h2')[0])).toBe('Word-Dokument');
            expect(plain.byTestId('document-local-ai')).toBeUndefined();
        } finally {
            plain.app.unmount();
        }
    });

    it('reports whether a document exists, so the parent can switch its primary action to Word', async () => {
        const events = [];
        const responses = [ok(state()), ok(state({ status: 'ready', document: doc() }), 201)];
        const client = { request: vi.fn(async () => responses.shift()) };
        const { root, app, byTestId, button } = mountDocument(client, { 'onHas-document': (value) => events.push(value) });
        try {
            await vi.waitFor(() => expect(button('Ausfüllen')).toBeDefined());
            expect(events).toEqual([false]);
            button('Ausfüllen').props.onClick();
            await vi.waitFor(() => expect(byTestId('document-textarea')).toBeDefined());
            button('Speichern').props.onClick();
            await vi.waitFor(() => expect(byTestId('document-word')).toBeDefined());
            expect(events).toEqual([false, true]);
            // DD-11: one dominant action. With edit rights «Dokument bearbeiten» is primary, the download is not.
            expect(byTestId('document-word').props.class).not.toContain('primary');
            const edit = findAll(root, (item) => item.tag === 'button' && textOf(item) === 'Dokument bearbeiten')[0];
            expect(edit.props.class).toContain('primary');
            expect(findAll(root, (item) => String(item.props.class || '').split(' ').includes('primary'))).toHaveLength(1);
            // DM-12: the document is named as editable and separate from source and summary; text keeps the reading width.
            expect(textOf(byTestId('document-role'))).toContain('Diktattext (Quelle)');
            expect(read('static/js/clinic/document-ui.js')).toMatch(/data-testid="document-view" style="max-inline-size: var\(--ui-read-max\)/);
        } finally {
            app.unmount();
        }
    });

    it('asks before leaving unsaved changes through the card ref', async () => {
        const client = { request: vi.fn(async () => ok(state({ status: 'ready', document: doc() }))) };
        const root = node();
        const app = renderer.createApp({
            components: { DictationDocument: compiled(DictationDocument) },
            render: Vue.compile('<DictationDocument ref="doc" :client="client" dictation-id="d-1" recording-type="bericht" />'),
            setup: () => ({ client }),
        });
        const vm = app.mount(root);
        const byTestId = (id) => findAll(root, (item) => item.props['data-testid'] === id)[0];
        try {
            expect(await vm.$refs.doc.confirmLeave()).toBe(true);
            await vi.waitFor(() => expect(findAll(root, (item) => item.tag === 'button' && textOf(item) === 'Dokument bearbeiten')).toHaveLength(1));
            findAll(root, (item) => item.tag === 'button' && textOf(item) === 'Dokument bearbeiten')[0].props.onClick();
            await vi.waitFor(() => expect(byTestId('document-textarea')).toBeDefined());
            byTestId('document-textarea').props.onInput({ target: { value: 'geändert' } });
            await Vue.nextTick();
            expect(await vm.$refs.doc.confirmLeave()).toBe(false);
            expect(confirmDialog).toHaveBeenCalledTimes(1);
            confirmDialog.mockResolvedValue(true);
            expect(await vm.$refs.doc.confirmLeave()).toBe(true);
        } finally {
            app.unmount();
        }
    });

    it('is wired as cards into the detail and the private view; no tabs; the correction editor is not touched', () => {
        const detail = read('static/js/clinic/compose-detail.js');
        expect(detail).not.toMatch(/DocumentTabs|role="tablist"/);
        expect(detail).toMatch(/<DictationSummary[^>]*\/>\s*<DictationDocument ref="documentCard"/);
        expect(detail).toMatch(/documentCard\.value\.confirmLeave\(\)/);
        expect(detail).toMatch(/@click="goBack\(\)"/);
        const priv = read('static/js/clinic/private-recording-view.js');
        expect(priv).not.toMatch(/DocumentTabs|role="tablist"/);
        expect(priv).toMatch(/<h2 id="private-transcript-title">Text<\/h2>/);
        expect(priv).toMatch(/<ClinicPlayer[^>]+:src="state\.audio\.src"[\s\S]*<h2 id="private-transcript-title">[\s\S]*<DictationSummary[\s\S]*<DictationDocument ref="doc"/);
        // ICON-02 (DM-06): the document card owns the one filled action; the text download stays outlined.
        expect(priv).toMatch(/<button class="button !min-h-12" type="button" :disabled="!state\.text"[^>]*data-testid="private-text-download"/);
        expect(priv).not.toMatch(/primary/);
        expect(priv).toMatch(/doc\.value\.confirmLeave\(\)/);
        expect(priv).toMatch(/@click="back\(\)"><i data-clinic-icon="back" aria-hidden="true"><\/i> Zurück zu Aufnahmen/);
        const ui = read('static/js/clinic/document-ui.js');
        expect(ui).not.toMatch(/compose-correction/);
        expect(ui).not.toMatch(/role="tab/);
    });

    // Owner order 2026-12-04 («Integrierter Markdown-Editor») replaces the written buttons «Überschrift»,
    // «Aufzählung», «Fett» and their hint text (owner decision of the same morning) with an icon toolbar.
    it('shows the icon toolbar in one frame with the text field, without the former hint', async () => {
        const client = { request: vi.fn(async () => ok(state())) };
        const { root, app, button, byTestId } = mountDocument(client);
        try {
            await vi.waitFor(() => expect(button('Ausfüllen')).toBeDefined());
            button('Ausfüllen').props.onClick();
            await vi.waitFor(() => expect(byTestId('document-toolbar')).toBeDefined());
            const frame = byTestId('document-editor');
            const toolbar = byTestId('document-toolbar');
            expect(frame.props.class).toBe('md-editor');
            expect(frame.children.filter((item) => item.tag)).toEqual([toolbar, byTestId('document-textarea')]);
            expect(toolbar.props).toMatchObject({ role: 'toolbar', 'aria-label': 'Text formatieren', 'aria-controls': 'cdoc-markdown' });
            const tools = findAll(toolbar, (item) => item.tag === 'button');
            expect(tools.map((item) => item.props['aria-label'])).toEqual([
                'Überschrift 1', 'Überschrift 2', 'Überschrift 3', 'Fett', 'Kursiv', 'Durchgestrichen', 'Aufzählung',
                'Nummerierte Liste', 'Checkliste', 'Zitat', 'Trennlinie', 'Rückgängig', 'Wiederholen',
            ]);
            for (const tool of tools) {
                expect(textOf(tool).trim()).toBe('');
                expect(tool.props.class).toBe('md-tool');
                expect(tool.props.type).toBe('button');
                expect(findAll(tool, (item) => item.tag === 'svg')).toHaveLength(1);
            }
            expect(byTestId('document-format-bold').props['aria-keyshortcuts']).toBe('Control+B Meta+B');
            expect(byTestId('document-format-quote').props['aria-keyshortcuts']).toBeNull();
            expect(button('Speichern').props.class).toContain('accent');
            expect(textOf(root)).not.toContain('Die Knöpfe setzen');
            expect(findAll(root, (item) => item.props.id === 'cdoc-help')).toEqual([]);
            expect(byTestId('document-textarea').props['aria-describedby']).toBeUndefined();
            // The toolbar lives in the shared MarkdownEditor since the owner order of 2026-12-06; the tooltip binding moved with it.
            expect(DictationDocument.template).toContain('<markdown-editor id="cdoc-markdown"');
            expect(MarkdownEditor.template).toContain('v-tip="{ label: tool.label, keys: tool.keys }"');
            // Owner 2026-12-06: document edit is a fullscreen editor, not clinic-dialog--wide.
            const editDialog = findAll(root, (item) => item.tag === 'dialog' && item.props['data-testid'] === 'document-edit-dialog')[0];
            expect(editDialog.props.class).toBe('clinic-dialog clinic-dialog--fullscreen');
            expect(editDialog.props.class).not.toContain('clinic-dialog--wide');
            expect(findAll(editDialog, (item) => item.tag === 'footer')).toEqual([]);
            expect(findAll(editDialog, (item) => item.tag === 'header')[0].children
                .some((item) => item.props?.class === 'clinic-dialog__actions')).toBe(true);
        } finally {
            app.unmount();
        }
    });

    it('opens the edit dialog as a fullscreen clinic-dialog modifier', () => {
        const css = read('static/css/primitives.css');
        expect(css).toMatch(/dialog\.clinic-dialog\.clinic-dialog--fullscreen\[open\]/);
        expect(css).toMatch(/border-radius:\s*0/);
        expect(DictationDocument.template).toMatch(/class="clinic-dialog clinic-dialog--fullscreen"/);
        expect(DictationDocument.template).toMatch(/data-testid="document-edit-dialog"/);
        expect(DictationDocument.template).not.toMatch(/editDialog"[^>]*clinic-dialog--wide/);
    });

    it('formats at the selection, updates the preview and keeps undo and the shortcuts on the text field', async () => {
        const client = { request: vi.fn(async () => ok(state())) };
        const { app, button, byTestId } = mountDocument(client);
        try {
            await vi.waitFor(() => expect(button('Ausfüllen')).toBeDefined());
            button('Ausfüllen').props.onClick();
            await vi.waitFor(() => expect(byTestId('document-toolbar')).toBeDefined());
            const area = byTestId('document-textarea');
            const execCommand = vi.fn(() => false);
            Object.assign(area, {
                value: 'Puls ruhig', selectionStart: 5, selectionEnd: 10, ownerDocument: { execCommand },
                focus: vi.fn(),
                setSelectionRange(start, end) { this.selectionStart = start; this.selectionEnd = end; },
                setRangeText(text, start, end) { this.value = this.value.slice(0, start) + text + this.value.slice(end); },
            });
            byTestId('document-format-strike').props.onClick();
            expect(area.value).toBe('Puls ~~ruhig~~');
            expect([area.selectionStart, area.selectionEnd]).toEqual([7, 12]);
            expect(execCommand).toHaveBeenCalledWith('insertText', false, '~~ruhig~~');
            await vi.waitFor(() => expect(findAll(byTestId('document-preview'), (item) => item.tag === 'del').map(textOf)).toEqual(['ruhig']));

            const event = { ctrlKey: true, metaKey: false, altKey: false, shiftKey: false, key: 'i', preventDefault: vi.fn() };
            area.props.onKeydown(event);
            expect(event.preventDefault).toHaveBeenCalled();
            expect(area.value).toBe('Puls ~~*ruhig*~~');
            await vi.waitFor(() => expect(findAll(byTestId('document-preview'), (item) => item.tag === 'em').map(textOf)).toEqual(['ruhig']));

            const altGr = { ctrlKey: true, metaKey: false, altKey: true, shiftKey: false, key: 'b', preventDefault: vi.fn() };
            area.props.onKeydown(altGr);
            expect(altGr.preventDefault).not.toHaveBeenCalled();

            byTestId('document-format-undo').props.onClick();
            expect(execCommand).toHaveBeenLastCalledWith('undo');
            byTestId('document-format-redo').props.onClick();
            expect(execCommand).toHaveBeenLastCalledWith('redo');
            expect(byTestId('document-format-bold').props.onMousedown).toBeTypeOf('function');
        } finally {
            app.unmount();
        }
    });
});

describe('applyDocumentFormat', () => {
    it('prefixes the current line and every selected line without doubling marks', () => {
        const heading = applyDocumentFormat('Befund heute', 3, 3, 'heading');
        expect(heading).toEqual({ text: '## Befund heute', start: 6, end: 6 });
        expect(applyDocumentFormat(heading.text, 0, heading.text.length, 'heading').text).toBe('## Befund heute');
        expect(applyDocumentFormat('# Alt', 0, 0, 'heading').text).toBe('## Alt');

        const lines = applyDocumentFormat('Schlaf\nAppetit\nRuhe', 0, 'Schlaf\nAppetit\nRuhe'.length, 'list');
        expect(lines.text).toBe('- Schlaf\n- Appetit\n- Ruhe');
        expect(lines.text).toContain('Schlaf');
        expect(applyDocumentFormat('1. Punkt', 0, 0, 'list').text).toBe('1. Punkt');
        expect(applyDocumentFormat('- schon', 0, 0, 'list').text).toBe('- schon');

        const middle = applyDocumentFormat('abc\ndef\nghi', 4, 7, 'heading');
        expect(middle.text).toBe('abc\n## def\nghi');
        const throughBreak = applyDocumentFormat('abc\ndef', 0, 4, 'list');
        expect(throughBreak.text).toBe('- abc\ndef');
    });

    it('wraps the selection in bold marks and leaves the characters in the text', () => {
        expect(applyDocumentFormat('Puls ruhig', 5, 10, 'bold')).toEqual({
            text: 'Puls **ruhig**', start: 7, end: 12,
        });
        expect(applyDocumentFormat('Puls **ruhig**', 7, 12, 'bold').text).toBe('Puls ruhig');
        expect(applyDocumentFormat('**fertig**', 0, 10, 'bold').text).toBe('fertig');
        const empty = applyDocumentFormat('Hallo', 5, 5, 'bold');
        expect(empty).toEqual({ text: 'Hallo****', start: 7, end: 7 });
        expect(applyDocumentFormat('Zeile', 0, 5, 'bold').text).toBe('**Zeile**');
    });
});
