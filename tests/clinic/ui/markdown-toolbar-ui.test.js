import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { SummaryText } from '../../../static/js/clinic/dictation-summary-ui.js';
import {
    MARKDOWN_TOOLS, MarkdownIcon, applyMarkdownFormat, markdownShortcut, moveToolbarFocus, writeEditorText,
} from '../../../static/js/clinic/markdown-toolbar-ui.js';

const read = (path) => readFileSync(new URL('../../../' + path, import.meta.url), 'utf8');
const Vue = runInNewContext(read('static/vendor/js/vue.global.js') + '\nVue', { console });
const marked = runInNewContext(read('static/vendor/js/marked.min.js') + '\nmarked', {});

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
const textOf = (item) => item.text + item.children.map(textOf).join('');

function render(component, props) {
    const root = node();
    const app = renderer.createApp(component, props);
    app.mount(root);
    return { root, app };
}

beforeEach(() => {
    vi.stubGlobal('Vue', Vue);
    vi.stubGlobal('marked', marked);
});
afterEach(() => {
    vi.unstubAllGlobals();
});

/** Text with the selection written as « and » (or a single | for the caret), for readable cases. */
function apply(marked, kind) {
    const caret = marked.indexOf('|');
    const start = caret >= 0 ? caret : marked.indexOf('«');
    const end = caret >= 0 ? caret : marked.indexOf('»') - 1;
    const plain = marked.replace(/[«»|]/g, '');
    const next = applyMarkdownFormat(plain, start, end, kind);
    if (next.start === next.end) return next.text.slice(0, next.start) + '|' + next.text.slice(next.start);
    return next.text.slice(0, next.start) + '«' + next.text.slice(next.start, next.end) + '»' + next.text.slice(next.end);
}

describe('applyMarkdownFormat: headings, lists, check items and quotes', () => {
    it('sets, replaces and removes a heading level on the caret line', () => {
        expect(apply('Bef|und', 'h1')).toBe('# Bef|und');
        expect(apply('Bef|und', 'h2')).toBe('## Bef|und');
        expect(apply('Bef|und', 'h3')).toBe('### Bef|und');
        expect(apply('## Bef|und', 'h1')).toBe('# Bef|und');
        expect(apply('## Bef|und', 'h2')).toBe('Bef|und');
        expect(apply('- Bef|und', 'h3')).toBe('### Bef|und');
        expect(apply('|', 'h2')).toBe('## |');
        expect(apply('a\n|\nb', 'h1')).toBe('a\n# |\nb');
    });

    it('formats every touched non-empty line and keeps the selection on the same text', () => {
        expect(apply('«Schlaf\n\nAppetit»', 'bullet')).toBe('«- Schlaf\n\n- Appetit»');
        expect(apply('Sch«laf\nApp»etit', 'bullet')).toBe('- Sch«laf\n- App»etit');
        expect(apply('«- Schlaf\n- Appetit»', 'bullet')).toBe('«Schlaf\nAppetit»');
        expect(apply('«- Schlaf\nAppetit»', 'bullet')).toBe('«- Schlaf\n- Appetit»');
        expect(apply('«abc\n»def', 'quote')).toBe('«> abc\n»def');
        expect(apply('«> abc\n> def»', 'quote')).toBe('«abc\ndef»');
    });

    it('numbers lines in order, continues a list above and replaces other list marks', () => {
        expect(apply('«eins\nzwei\ndrei»', 'number')).toBe('«1. eins\n2. zwei\n3. drei»');
        expect(apply('1. eins\n|zwei', 'number')).toBe('1. eins\n2. |zwei');
        expect(apply('«- eins\n* zwei»', 'number')).toBe('«1. eins\n2. zwei»');
        expect(apply('«1. eins\n2. zwei»', 'number')).toBe('«eins\nzwei»');
        expect(apply('«1. eins\n- zwei»', 'bullet')).toBe('«- eins\n- zwei»');
    });

    it('writes check items, keeps a ticked box when more lines join and switches them off together', () => {
        expect(apply('«Bericht senden\nTermin»', 'task')).toBe('«- [ ] Bericht senden\n- [ ] Termin»');
        expect(apply('«- [x] Bericht senden\nTermin»', 'task')).toBe('«- [x] Bericht senden\n- [ ] Termin»');
        expect(apply('«- [ ] Bericht\n- [X] Termin»', 'task')).toBe('«Bericht\nTermin»');
        expect(apply('- Ter|min', 'task')).toBe('- [ ] Ter|min');
        expect(apply('- [ ] Ter|min', 'bullet')).toBe('- Ter|min');
    });
});

describe('applyMarkdownFormat: bold, italic and strikethrough', () => {
    it('wraps the selection, keeps it on the text and removes the marks again', () => {
        expect(apply('Puls «ruhig»', 'bold')).toBe('Puls **«ruhig»**');
        expect(apply('Puls **«ruhig»**', 'bold')).toBe('Puls «ruhig»');
        expect(apply('Puls «**ruhig**»', 'bold')).toBe('Puls «ruhig»');
        expect(apply('Puls «ruhig»', 'italic')).toBe('Puls *«ruhig»*');
        expect(apply('Puls *«ruhig»*', 'italic')).toBe('Puls «ruhig»');
        expect(apply('Puls «ruhig»', 'strike')).toBe('Puls ~~«ruhig»~~');
        expect(apply('Puls ~~«ruhig»~~', 'strike')).toBe('Puls «ruhig»');
        expect(apply('Puls «~~ruhig~~»', 'strike')).toBe('Puls «ruhig»');
    });

    it('tells bold and italic apart', () => {
        expect(apply('**«fett»**', 'italic')).toBe('***«fett»***');
        expect(apply('***«beides»***', 'italic')).toBe('**«beides»**');
        expect(apply('***«beides»***', 'bold')).toBe('*«beides»*');
        expect(apply('*«kursiv»*', 'bold')).toBe('***«kursiv»***');
        expect(apply('«**fett**»', 'italic')).toBe('*«**fett**»*');
    });

    it('leaves spaces at the ends and the block mark outside and marks each line on its own', () => {
        expect(apply('Puls «ruhig »heute', 'bold')).toBe('Puls **«ruhig»** heute');
        expect(apply('«## Befund»', 'bold')).toBe('## **«Befund»**');
        expect(apply('- «eins\n\n- zwei»', 'strike')).toBe('- ~~«eins~~\n\n- ~~zwei»~~');
        expect(apply('- «**eins**\n- **zwei**»', 'bold')).toBe('- «eins\n- zwei»');
        expect(apply('- «eins\n- **zwei**»', 'bold')).toBe('- **«eins**\n- **zwei**»');
    });

    it('puts empty marks at the caret or an empty selection', () => {
        expect(apply('Hallo|', 'bold')).toBe('Hallo**|**');
        expect(apply('Hallo|', 'italic')).toBe('Hallo*|*');
        expect(apply('Hallo |', 'strike')).toBe('Hallo ~~|~~');
        expect(apply('Hallo« »', 'bold')).toBe('Hallo**|** ');
    });
});

describe('applyMarkdownFormat: rule', () => {
    it('puts --- on its own line with a blank line before, and the caret below it', () => {
        expect(apply('Text|', 'rule')).toBe('Text\n\n---\n|');
        expect(apply('Te|xt\nWeiter', 'rule')).toBe('Text\n\n---\n|\nWeiter');
        expect(apply('Text\n|', 'rule')).toBe('Text\n\n---\n|');
        expect(apply('Text\n\n|\n\nWeiter', 'rule')).toBe('Text\n\n---\n|\nWeiter');
        expect(apply('|', 'rule')).toBe('---\n|');
        expect(apply('## Titel|', 'rule')).toBe('## Titel\n\n---\n|');
    });

    it('keeps the text unchanged for an unknown kind and clamps the selection', () => {
        expect(applyMarkdownFormat('abc', 1, 2, 'font-size')).toEqual({ text: 'abc', start: 1, end: 2 });
        expect(applyMarkdownFormat('abc', -4, 99, 'bold')).toEqual({ text: '**abc**', start: 2, end: 5 });
        expect(applyMarkdownFormat(null, 0, 0, 'h1')).toEqual({ text: '# ', start: 2, end: 2 });
    });
});

describe('applyMarkdownFormat: existing rules and multiple marked parts', () => {
    it('leaves a rule line as it is, also when everything is selected', () => {
        const all = '«Eins\n\n---\n\nZwei»';
        expect(apply(all, 'bullet')).toBe('«- Eins\n\n---\n\n- Zwei»');
        expect(apply(all, 'h1')).toBe('«# Eins\n\n---\n\n# Zwei»');
        expect(apply(all, 'quote')).toBe('«> Eins\n\n---\n\n> Zwei»');
        expect(apply(all, 'number')).toBe('«1. Eins\n\n---\n\n1. Zwei»');
        expect(apply(all, 'task')).toBe('«- [ ] Eins\n\n---\n\n- [ ] Zwei»');
        expect(apply(all, 'bold')).toBe('**«Eins**\n\n---\n\n**Zwei»**');
        expect(apply(all, 'strike')).toBe('~~«Eins~~\n\n---\n\n~~Zwei»~~');
        expect(apply('Eins\n\n-|--', 'bullet')).toBe('Eins\n\n-|--');
        expect(apply('Eins\n\n-|--', 'bold')).toBe('Eins\n\n-|--');
        // A rule right under a paragraph, item or quote would be a heading underline: a blank line keeps it a rule.
        expect(apply('# Ti|tel\n---', 'h1')).toBe('Ti|tel\n\n---');
        expect(apply('«# Titel\n---»', 'bullet')).toBe('«- Titel\n\n---»');
    });

    it('joins marked parts of one kind into one pair and never leaves a mark unpaired', () => {
        expect(apply('«**a** b **c**»', 'bold')).toBe('**«a b c»**');
        expect(apply('**«a** b **c»**', 'bold')).toBe('**«a b c»**');
        expect(apply('**«a b c»**', 'bold')).toBe('«a b c»');
        expect(apply('«*a* b *c*»', 'italic')).toBe('*«a b c»*');
        expect(apply('«~~a~~ b ~~c~~»', 'strike')).toBe('~~«a b c»~~');
        expect(apply('**Puls «ruhig** heute»', 'bold')).toBe('**Puls «ruhig heute»**');
        expect(apply('«**a** und *b* und **c**»', 'bold')).toBe('**«a und *b* und c»**');
        expect(apply('«**a** und \\*\\* und **c**»', 'bold')).toBe('**«a und \\*\\* und c»**');
    });
});

describe('writeEditorText', () => {
    function area(value, doc) {
        return {
            value, selectionStart: 0, selectionEnd: 0, ownerDocument: doc, calls: [],
            setSelectionRange(start, end) { this.selectionStart = start; this.selectionEnd = end; this.calls.push([start, end]); },
            setRangeText(text, start, end) { this.value = this.value.slice(0, start) + text + this.value.slice(end); },
        };
    }

    it('replaces only the changed part with one native edit and then selects the result', () => {
        const doc = { execCommand: vi.fn((command, _ui, text) => {
            const field = doc.field;
            field.value = field.value.slice(0, field.selectionStart) + (command === 'insertText' ? text : '') + field.value.slice(field.selectionEnd);
            return true;
        }) };
        doc.field = area('Puls ruhig heute', doc);
        writeEditorText(doc.field, { text: 'Puls **ruhig** heute', start: 7, end: 12 });
        expect(doc.field.calls[0]).toEqual([5, 10]);
        expect(doc.execCommand).toHaveBeenCalledWith('insertText', false, '**ruhig**');
        expect(doc.field.value).toBe('Puls **ruhig** heute');
        expect([doc.field.selectionStart, doc.field.selectionEnd]).toEqual([7, 12]);

        writeEditorText(doc.field, { text: 'Puls ruhig heute', start: 5, end: 10 });
        expect(doc.execCommand).toHaveBeenLastCalledWith('insertText', false, 'ruhig');
        expect(doc.field.value).toBe('Puls ruhig heute');

        doc.field = area('Hallo****', doc);
        writeEditorText(doc.field, { text: 'Hallo', start: 5, end: 5 });
        expect(doc.field.calls[0]).toEqual([5, 9]);
        expect(doc.execCommand).toHaveBeenLastCalledWith('delete', false, '');
        expect(doc.field.value).toBe('Hallo');
    });

    it('sets the text directly when the browser has no execCommand', () => {
        const field = area('abc', { execCommand: () => false });
        writeEditorText(field, { text: '# abc', start: 2, end: 2 });
        expect(field.value).toBe('# abc');
        const bare = area('abc', undefined);
        writeEditorText(bare, { text: 'abc', start: 1, end: 1 });
        expect([bare.selectionStart, bare.selectionEnd]).toEqual([1, 1]);
    });
});

describe('markdownShortcut', () => {
    const key = (extra) => ({ ctrlKey: true, metaKey: false, altKey: false, shiftKey: false, key: '', code: '', ...extra });

    it('maps Strg/Cmd chords and leaves undo, AltGr and plain typing alone', () => {
        expect(markdownShortcut(key({ key: 'b' }))).toBe('bold');
        expect(markdownShortcut(key({ ctrlKey: false, metaKey: true, key: 'i' }))).toBe('italic');
        expect(markdownShortcut(key({ key: 'y', code: 'KeyZ' }))).toBe('redo');
        expect(markdownShortcut(key({ key: 'z' }))).toBeNull();
        expect(markdownShortcut(key({ shiftKey: true, key: 'X', code: 'KeyX' }))).toBe('strike');
        expect(markdownShortcut(key({ shiftKey: true, key: '/', code: 'Digit7' }))).toBe('number');
        expect(markdownShortcut(key({ shiftKey: true, key: '(', code: 'Digit8' }))).toBe('bullet');
        expect(markdownShortcut(key({ shiftKey: true, key: ')', code: 'Digit9' }))).toBe('task');
        expect(markdownShortcut(key({ altKey: true, key: '@', code: 'Digit2' }))).toBeNull();
        expect(markdownShortcut(key({ altKey: true, key: 'b' }))).toBeNull();
        expect(markdownShortcut(key({ ctrlKey: false, key: 'b' }))).toBeNull();
        expect(markdownShortcut(key({ metaKey: true, key: 'b' }))).toBeNull();
        expect(markdownShortcut(key({ key: 'b', isComposing: true }))).toBeNull();
        expect(markdownShortcut(key({ key: 'b', defaultPrevented: true }))).toBeNull();
    });
});

describe('toolbar list and icons', () => {
    it('names every action in Swiss High German and has an icon for each', () => {
        const tools = MARKDOWN_TOOLS.flat();
        expect(tools.map((tool) => tool.kind)).toEqual([
            'h1', 'h2', 'h3', 'bold', 'italic', 'strike', 'bullet', 'number', 'task', 'quote', 'rule', 'undo', 'redo',
        ]);
        for (const tool of tools) {
            expect(tool.label).not.toMatch(/ß/);
            const { root, app } = render(MarkdownIcon, { name: tool.icon });
            const [svg] = root.children;
            expect(svg.tag).toBe('svg');
            expect(svg.props['aria-hidden']).toBe('true');
            expect(svg.children.length).toBeGreaterThan(0);
            expect(findAll(root, (item) => 'innerHTML' in item.props)).toEqual([]);
            app.unmount();
        }
        expect(read('static/js/clinic/markdown-toolbar-ui.js')).toContain('ISC License');
    });

    it('moves focus along the toolbar with the arrow keys, Home and End', () => {
        const buttons = [0, 1, 2].map(() => ({ focus: vi.fn() }));
        const bar = { querySelectorAll: () => buttons };
        const press = (keyName, from) => {
            const event = { key: keyName, currentTarget: bar, target: buttons[from], preventDefault: vi.fn() };
            moveToolbarFocus(event);
            return event;
        };
        press('ArrowRight', 0);
        expect(buttons[1].focus).toHaveBeenCalled();
        press('ArrowLeft', 0);
        expect(buttons[2].focus).toHaveBeenCalled();
        press('Home', 2);
        expect(buttons[0].focus).toHaveBeenCalled();
        expect(press('Tab', 0).preventDefault).not.toHaveBeenCalled();
    });
});

describe('SummaryText for the Word document (clinic-document-text only)', () => {
    const MARKDOWN = 'Dosis ~~5 mg~~ und ~ca.~\n\n- [ ] offen\n- [x] erledigt\n- normal\n\n> Hinweis\n\n---\n\nEnde';

    it('shows strikethrough, check items, quote and rule for the document', () => {
        const { root, app } = render(SummaryText, { text: MARKDOWN, cls: 'clinic-document-text' });
        expect(findAll(root, (item) => item.tag === 'del').map(textOf)).toEqual(['5 mg']);
        expect(textOf(root)).toContain('~ca.~');
        const items = findAll(root, (item) => item.tag === 'li');
        expect(items.map((item) => item.props.class)).toEqual(['task', 'task', undefined]);
        const boxes = findAll(root, (item) => item.props.role === 'img');
        expect(boxes.map((item) => [textOf(item), item.props['aria-label']])).toEqual([['☐', 'offen'], ['☑', 'erledigt']]);
        expect(findAll(root, (item) => item.tag === 'blockquote').map(textOf)).toEqual(['Hinweis']);
        expect(findAll(root, (item) => item.tag === 'hr')).toHaveLength(1);
        app.unmount();
    });

    it('leaves the summary rendering as it was', () => {
        const { root, app } = render(SummaryText, { text: MARKDOWN });
        expect(root.children[0].props.class).toBe('clinic-summary-text');
        for (const tag of ['del', 'blockquote', 'hr']) expect(findAll(root, (item) => item.tag === tag)).toEqual([]);
        expect(findAll(root, (item) => item.props.role === 'img')).toEqual([]);
        expect(textOf(root)).toContain('~~5 mg~~');
        expect(textOf(root)).toContain('> Hinweis');
        expect(textOf(root)).toContain('---');
        app.unmount();
    });
});
