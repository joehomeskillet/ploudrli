import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { SETTINGS_TEMPLATE } from '../../../static/js/clinic/compose-settings.js';
import { MarkdownEditor, TEMPLATE_TOOLS } from '../../../static/js/clinic/markdown-toolbar-ui.js';

const read = (path) => readFileSync(new URL('../../../' + path, import.meta.url), 'utf8');
const Vue = runInNewContext(read('static/vendor/js/vue.global.js') + '\nVue', { console });

const node = (text = '') => ({ text, children: [], props: {} });
const renderer = Vue.createRenderer({
    createElement: (tag) => ({ ...node(), tag }),
    createText: node,
    createComment: () => node(),
    setText: (item, text) => { item.text = text; },
    setElementText: (item, text) => { item.text = text; item.children = []; },
    patchProp: (item, name, _previous, value) => { item.props[name] = value; },
    insert: (item, parent, before) => {
        item.parent = parent;
        const index = before ? parent.children.indexOf(before) : parent.children.length;
        parent.children.splice(index, 0, item);
    },
    remove: (item) => { item.parent.children.splice(item.parent.children.indexOf(item), 1); },
    parentNode: (item) => item.parent,
    nextSibling: (item) => item.parent.children[item.parent.children.indexOf(item) + 1] || null,
});
const findAll = (item, predicate) => [...(predicate(item) ? [item] : []), ...item.children.flatMap((c) => findAll(c, predicate))];

function mountEditor(props = {}) {
    const root = node();
    const updates = [];
    const app = renderer.createApp(MarkdownEditor, {
        id: 'f', testid: 'x', modelValue: 'Puls ruhig', 'onUpdate:modelValue': (value) => updates.push(value), ...props,
    });
    app.mount(root);
    const byTestId = (id) => findAll(root, (item) => item.props['data-testid'] === id)[0];
    const area = byTestId((props.areaTestid) || 'x-textarea');
    const execCommand = vi.fn(() => false);
    Object.assign(area, {
        value: 'Puls ruhig', selectionStart: 5, selectionEnd: 10, ownerDocument: { execCommand }, focus: vi.fn(),
        setSelectionRange(start, end) { this.selectionStart = start; this.selectionEnd = end; },
        setRangeText(text, start, end) { this.value = this.value.slice(0, start) + text + this.value.slice(end); },
    });
    return { root, app, area, updates, execCommand, byTestId };
}

beforeEach(() => { vi.stubGlobal('Vue', Vue); });
afterEach(() => { vi.unstubAllGlobals(); });

describe('MarkdownEditor', () => {
    it('applies a format at the selection and emits the new text', () => {
        const m = mountEditor();
        try {
            m.byTestId('x-format-bold').props.onClick();
            expect(m.area.value).toBe('Puls **ruhig**');
            expect(m.updates).toEqual(['Puls **ruhig**']);
            expect(m.area.focus).toHaveBeenCalled();
            expect(m.execCommand).toHaveBeenCalledWith('insertText', false, '**ruhig**');
        } finally {
            m.app.unmount();
        }
    });

    it('emits the typed text from the text field and shows the value, label target and attributes', () => {
        const m = mountEditor({ describedby: 'help', invalid: true, maxlength: 8000, rows: 8, required: true, areaTestid: 'own-area' });
        try {
            m.area.props.onInput({ target: { value: 'neu' } });
            expect(m.updates).toEqual(['neu']);
            expect(m.area.props).toMatchObject({
                id: 'f', value: 'Puls ruhig', rows: 8, maxlength: 8000, required: true,
                'aria-describedby': 'help', 'aria-invalid': 'true', 'data-testid': 'own-area',
            });
            expect(m.byTestId('x-toolbar').props['aria-controls']).toBe('f');
            expect(m.byTestId('x-editor').props.class).toBe('md-editor');
        } finally {
            m.app.unmount();
        }
    });

    it('leaves the optional attributes off when they are not set', () => {
        const m = mountEditor();
        try {
            expect(m.area.props['aria-describedby']).toBeUndefined();
            expect(m.area.props['aria-invalid']).toBeUndefined();
            expect(m.area.props.maxlength).toBeUndefined();
            expect(m.area.props.required).toBeUndefined();
        } finally {
            m.app.unmount();
        }
    });

    it('locks the buttons, the field and the shortcuts while disabled', () => {
        const m = mountEditor({ disabled: true });
        try {
            const buttons = findAll(m.root, (item) => item.tag === 'button');
            expect(buttons.length).toBeGreaterThan(0);
            expect(buttons.every((item) => item.props.disabled === true)).toBe(true);
            expect(m.area.props.disabled).toBe(true);
            m.byTestId('x-format-bold').props.onClick();
            const event = { ctrlKey: true, metaKey: false, altKey: false, shiftKey: false, key: 'b', preventDefault: vi.fn() };
            m.area.props.onKeydown(event);
            expect(event.preventDefault).not.toHaveBeenCalled();
            expect(m.area.value).toBe('Puls ruhig');
            expect(m.updates).toEqual([]);
        } finally {
            m.app.unmount();
        }
    });

    it('handles the shortcuts and undo and redo through the field history', () => {
        const m = mountEditor();
        try {
            const event = { ctrlKey: true, metaKey: false, altKey: false, shiftKey: false, key: 'i', preventDefault: vi.fn() };
            m.area.props.onKeydown(event);
            expect(event.preventDefault).toHaveBeenCalled();
            expect(m.area.value).toBe('Puls *ruhig*');
            expect(m.updates).toEqual(['Puls *ruhig*']);
            const altGr = { ctrlKey: true, metaKey: false, altKey: true, shiftKey: false, key: 'b', preventDefault: vi.fn() };
            m.area.props.onKeydown(altGr);
            expect(altGr.preventDefault).not.toHaveBeenCalled();
            m.byTestId('x-format-undo').props.onClick();
            expect(m.execCommand).toHaveBeenLastCalledWith('undo');
            m.byTestId('x-format-redo').props.onClick();
            expect(m.execCommand).toHaveBeenLastCalledWith('redo');
        } finally {
            m.app.unmount();
        }
    });

    it('shows only the kinds in `tools` and ignores the shortcut of a hidden kind', () => {
        const m = mountEditor({ tools: TEMPLATE_TOOLS });
        try {
            const labels = findAll(m.root, (item) => item.tag === 'button').map((item) => item.props['aria-label']);
            expect(labels).toEqual([
                'Überschrift 1', 'Überschrift 2', 'Überschrift 3', 'Fett', 'Kursiv', 'Aufzählung', 'Nummerierte Liste', 'Zitat',
                'Rückgängig', 'Wiederholen',
            ]);
            for (const kind of ['strike', 'task', 'rule']) expect(m.byTestId('x-format-' + kind)).toBeUndefined();
            const event = { ctrlKey: true, metaKey: false, altKey: false, shiftKey: true, key: 'x', code: 'KeyX', preventDefault: vi.fn() };
            m.area.props.onKeydown(event);
            expect(event.preventDefault).not.toHaveBeenCalled();
            expect(m.area.value).toBe('Puls ruhig');
        } finally {
            m.app.unmount();
        }
    });

    it('shows the whole toolbar when no `tools` list is given', () => {
        const m = mountEditor();
        try {
            expect(findAll(m.root, (item) => item.tag === 'button')).toHaveLength(13);
        } finally {
            m.app.unmount();
        }
    });
});

describe('MarkdownEditor places', () => {
    it('TEMPLATE_TOOLS leaves out what the template renderer does not know', () => {
        expect(TEMPLATE_TOOLS).not.toContain('strike');
        expect(TEMPLATE_TOOLS).not.toContain('task');
        expect(TEMPLATE_TOOLS).not.toContain('rule');
    });

    it('Diktatvorlagen use it for the document and summary fields and keep the test ids on the text field', async () => {
        const { default: Templates } = await import('../../../static/js/clinic/admin-recording-templates.js');
        expect(Templates.components.MarkdownEditor).toBe(MarkdownEditor);
        expect(Templates.template).toMatch(/<markdown-editor id="rt-markdown"[^>]*area-testid="rt-markdown"[^>]*:tools="TEMPLATE_TOOLS"/);
        expect(Templates.template).toMatch(/<markdown-editor id="rt-summary-markdown"[^>]*:invalid="summaryBlank"[^>]*area-testid="rt-summary-markdown"[^>]*:tools="TEMPLATE_TOOLS"/);
        expect(Templates.template).toMatch(/:maxlength="MAX_CHARS"/);
        expect(Templates.template).toContain('describedby="rt-markdown-help"');
        expect(Templates.template).not.toMatch(/<textarea id="rt-(summary-)?markdown"/);
        expect(Templates.template.match(/So sieht die Vorlage aus/g)).toHaveLength(1);
    });

    it('Einstellungen use it for the summary template', () => {
        expect(SETTINGS_TEMPLATE).toMatch(/<markdown-editor id="summary-template-text" v-model="summaryTemplates\.selected\.draft"[^>]*required/);
        expect(SETTINGS_TEMPLATE).toContain(':tools="TEMPLATE_TOOLS"');
        expect(SETTINGS_TEMPLATE).not.toContain('<textarea id="summary-template-text"');
    });
});
