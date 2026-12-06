/**
 * Markdown toolbar of the Word-document editor (owner order 2026-12-04 «Integrierter Markdown-Editor»).
 *
 * applyMarkdownFormat(text, start, end, kind) is pure: the next text and selection for one action.
 * It writes only the Markdown that src/clinic/document_markdown.py accepts and the preview renders:
 * `# `..`### `, `- `, `1. `, `- [ ] `, `> `, `---` after a blank line, `**fett**`, `*kursiv*`,
 * `~~durchgestrichen~~`. Inline marks go on each touched line and leave out spaces at the ends,
 * so they never span two blocks and never stand next to a space.
 * writeEditorText(area, next) puts that result into the textarea as one native edit: Strg+Z,
 * Strg+Y and the buttons «Rückgängig»/«Wiederholen» undo and redo it with the typing steps.
 * markdownShortcut(event) maps the keyboard shortcuts; MarkdownIcon renders the icons.
 *
 * Icons: Lucide (https://lucide.dev), lucide-static 1.87.0, element data copied unchanged.
 *
 * ISC License
 *
 * Copyright (c) 2026 Lucide Icons and Contributors
 *
 * Permission to use, copy, modify, and/or distribute this software for any
 * purpose with or without fee is hereby granted, provided that the above
 * copyright notice and this permission notice appear in all copies.
 *
 * THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
 * WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
 * MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
 * ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
 * WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
 * ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
 * OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.
 *
 * The Lucide icon «italic» is derived from the Feather project:
 *
 * The MIT License (MIT) (for the icons listed above)
 *
 * Copyright (c) 2013-present Cole Bemis
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in all
 * copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
 * SOFTWARE.
 */

import { vTip } from './correction-toolbar-ui.js';

export const MARKDOWN_TOOLS = Object.freeze([
    Object.freeze([
        { kind: 'h1', label: 'Überschrift 1', icon: 'heading-1' },
        { kind: 'h2', label: 'Überschrift 2', icon: 'heading-2' },
        { kind: 'h3', label: 'Überschrift 3', icon: 'heading-3' },
    ]),
    Object.freeze([
        { kind: 'bold', label: 'Fett', icon: 'bold', keys: 'Strg/Cmd+B', aria: 'Control+B Meta+B' },
        { kind: 'italic', label: 'Kursiv', icon: 'italic', keys: 'Strg/Cmd+I', aria: 'Control+I Meta+I' },
        { kind: 'strike', label: 'Durchgestrichen', icon: 'strikethrough', keys: 'Strg/Cmd+Umschalt+X', aria: 'Control+Shift+X Meta+Shift+X' },
    ]),
    Object.freeze([
        { kind: 'bullet', label: 'Aufzählung', icon: 'list', keys: 'Strg/Cmd+Umschalt+8', aria: 'Control+Shift+8 Meta+Shift+8' },
        { kind: 'number', label: 'Nummerierte Liste', icon: 'ordered-list', keys: 'Strg/Cmd+Umschalt+7', aria: 'Control+Shift+7 Meta+Shift+7' },
        { kind: 'task', label: 'Checkliste', icon: 'tasks', keys: 'Strg/Cmd+Umschalt+9', aria: 'Control+Shift+9 Meta+Shift+9' },
        { kind: 'quote', label: 'Zitat', icon: 'quote' },
        { kind: 'rule', label: 'Trennlinie', icon: 'divider' },
    ]),
    Object.freeze([
        { kind: 'undo', label: 'Rückgängig', icon: 'undo', keys: 'Strg/Cmd+Z', aria: 'Control+Z Meta+Z' },
        { kind: 'redo', label: 'Wiederholen', icon: 'redo', keys: 'Strg/Cmd+Y', aria: 'Control+Y Meta+Y' },
    ]),
]);

/** Lucide icon elements [tag, attributes] on the 24x24 grid. Static data, never built from text. */
const ICONS = Object.freeze({
    'heading-1': [['path', { d: 'M4 12h8' }], ['path', { d: 'M4 18V6' }], ['path', { d: 'M12 18V6' }], ['path', { d: 'm17 12 3-2v8' }]],
    'heading-2': [['path', { d: 'M4 12h8' }], ['path', { d: 'M4 18V6' }], ['path', { d: 'M12 18V6' }], ['path', { d: 'M21 18h-4c0-4 4-3 4-6 0-1.5-2-2.5-4-1' }]],
    'heading-3': [['path', { d: 'M4 12h8' }], ['path', { d: 'M4 18V6' }], ['path', { d: 'M12 18V6' }], ['path', { d: 'M17.5 10.5c1.7-1 3.5 0 3.5 1.5a2 2 0 0 1-2 2' }], ['path', { d: 'M17 17.5c2 1.5 4 .3 4-1.5a2 2 0 0 0-2-2' }]],
    'bold': [['path', { d: 'M6 12h9a4 4 0 0 1 0 8H7a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h7a4 4 0 0 1 0 8' }]],
    'italic': [['line', { x1: '19', x2: '10', y1: '4', y2: '4' }], ['line', { x1: '14', x2: '5', y1: '20', y2: '20' }], ['line', { x1: '15', x2: '9', y1: '4', y2: '20' }]],
    'strikethrough': [['path', { d: 'M16 4H9a3 3 0 0 0-2.83 4' }], ['path', { d: 'M14 12a4 4 0 0 1 0 8H6' }], ['line', { x1: '4', x2: '20', y1: '12', y2: '12' }]],
    'list': [['path', { d: 'M3 5h.01' }], ['path', { d: 'M3 12h.01' }], ['path', { d: 'M3 19h.01' }], ['path', { d: 'M8 5h13' }], ['path', { d: 'M8 12h13' }], ['path', { d: 'M8 19h13' }]],
    'ordered-list': [['path', { d: 'M11 5h10' }], ['path', { d: 'M11 12h10' }], ['path', { d: 'M11 19h10' }], ['path', { d: 'M4 4h1v5' }], ['path', { d: 'M4 9h2' }], ['path', { d: 'M6.5 20H3.4c0-1 2.6-1.925 2.6-3.5a1.5 1.5 0 0 0-2.6-1.02' }]],
    'tasks': [['path', { d: 'M13 5h8' }], ['path', { d: 'M13 12h8' }], ['path', { d: 'M13 19h8' }], ['path', { d: 'm3 17 2 2 4-4' }], ['path', { d: 'm3 7 2 2 4-4' }]],
    'quote': [['path', { d: 'M16 3a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2 1 1 0 0 1 1 1v1a2 2 0 0 1-2 2 1 1 0 0 0-1 1v2a1 1 0 0 0 1 1 6 6 0 0 0 6-6V5a2 2 0 0 0-2-2z' }], ['path', { d: 'M5 3a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2 1 1 0 0 1 1 1v1a2 2 0 0 1-2 2 1 1 0 0 0-1 1v2a1 1 0 0 0 1 1 6 6 0 0 0 6-6V5a2 2 0 0 0-2-2z' }]],
    'divider': [['line', { x1: '3', x2: '21', y1: '12', y2: '12' }], ['polyline', { points: '8 8 12 4 16 8' }], ['polyline', { points: '16 16 12 20 8 16' }]],
    'undo': [['path', { d: 'M9 14 4 9l5-5' }], ['path', { d: 'M4 9h10.5a5.5 5.5 0 0 1 5.5 5.5 5.5 5.5 0 0 1-5.5 5.5H11' }]],
    'redo': [['path', { d: 'm15 14 5-5-5-5' }], ['path', { d: 'M20 9H9.5A5.5 5.5 0 0 0 4 14.5 5.5 5.5 0 0 0 9.5 20H13' }]],
});

/** One toolbar icon; decorative (aria-hidden), the button carries the name. Rendered with h(), no HTML strings. */
export const MarkdownIcon = {
    name: 'ClinicMarkdownIcon',
    props: { name: { type: String, required: true } },
    render() {
        const h = globalThis.Vue.h;
        return h('svg', {
            class: 'ui-icon', viewBox: '0 0 24 24', width: '18', height: '18', fill: 'none', stroke: 'currentColor',
            'stroke-width': '2', 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true', focusable: 'false',
        }, (ICONS[this.name] || []).map(([tag, attrs]) => h(tag, attrs)));
    },
};

const INLINE = Object.freeze({
    bold: { mark: '**', char: '*', marked: (n) => n >= 2 },
    italic: { mark: '*', char: '*', marked: (n) => n === 1 || n >= 3 },
    strike: { mark: '~~', char: '~', marked: (n) => n >= 2 },
});
// Block mark at the start of a line: indent, then heading, quote, check item, bullet or numbered item.
const BLOCK_MARK = /^( {0,3})(#{1,6}[ \t]+|>[ \t]?|[-*][ \t]+\[[ xX]\][ \t]+|[-*][ \t]+|\d{1,9}\.[ \t]+)?/;
const LINE_KINDS = Object.freeze({
    h1: { mark: () => '# ', is: (mark) => /^#[ \t]/.test(mark) },
    h2: { mark: () => '## ', is: (mark) => /^##[ \t]/.test(mark) },
    h3: { mark: () => '### ', is: (mark) => /^###[ \t]/.test(mark) },
    bullet: { mark: () => '- ', is: (mark) => /^[-*][ \t]/.test(mark) && !mark.includes('[') },
    number: { mark: (n) => n + '. ', is: (mark) => /^\d/.test(mark) },
    task: { mark: () => '- [ ] ', is: (mark) => mark.includes('[') },
    quote: { mark: () => '> ', is: (mark) => mark.startsWith('>') },
});
const RULE = '---';
const RULE_LINE = /^ {0,3}---[ \t]*$/;
const HEADING_LINE = /^ {0,3}#{1,6}[ \t]/;
const NUMBERED = /^ {0,3}(\d{1,9})\.[ \t]+/;

function clampIndex(value, length) {
    const index = Number(value);
    if (!Number.isFinite(index)) return 0;
    return Math.max(0, Math.min(length, index));
}

function lineStartAt(text, index) {
    return index <= 0 ? 0 : text.lastIndexOf('\n', index - 1) + 1;
}

function lineEndAt(text, index) {
    const nl = text.indexOf('\n', index);
    return nl === -1 ? text.length : nl;
}

/** The whole lines that the selection touches; a selection that ends right after a line break leaves the next line out. */
function touchedLines(text, from, to) {
    const start = lineStartAt(text, from);
    const anchor = to > from && text.charAt(to - 1) === '\n' ? to - 1 : to;
    return { start, end: lineEndAt(text, Math.max(anchor, start)) };
}

function runOf(text, at, step, char, limit) {
    let count = 0;
    while (count < limit) {
        const index = step > 0 ? at + count : at - 1 - count;
        if (index < 0 || index >= text.length || text[index] !== char) break;
        count += 1;
    }
    return count;
}

/** Locate complete pairs of this mark, skipping escapes and leaving other formats in place. */
function inlinePairs(line, kind) {
    const spec = INLINE[kind];
    const width = spec.mark.length;
    const pairs = [];
    let open;
    for (const { 0: run, index } of line.matchAll(/\\[\s\S]|\*+|~+/g)) {
        if (run.length > 3) continue;
        if (run[0] !== spec.char || !spec.marked(run.length) || (kind === 'strike' && run.length !== 2)) continue;
        const at = index + (kind === 'italic' && run.length === 3 ? 2 : 0);
        const edge = open === undefined ? line[at + width] : line[at - 1];
        if (!edge || /\s/.test(edge)) continue;
        if (open === undefined) open = at;
        else {
            pairs.push([open, at]);
            open = undefined;
        }
    }
    return pairs;
}

function applyInline(text, from, to, kind) {
    const spec = INLINE[kind];
    const width = spec.mark.length;
    const segments = [];
    let touchesRule = false;
    for (let lineStart = lineStartAt(text, from); ;) {
        const lineEnd = lineEndAt(text, lineStart);
        const line = text.slice(lineStart, lineEnd);
        const isRule = RULE_LINE.test(line);
        touchesRule ||= isRule;
        const mark = BLOCK_MARK.exec(line)[0].length;
        let a = Math.max(from, lineStart + mark);
        let b = Math.min(to, lineEnd);
        while (a < b && /\s/.test(text[a])) a += 1;
        while (b > a && /\s/.test(text[b - 1])) b -= 1;
        if (!isRule && a < b) segments.push({ a, b, line, lineStart });
        if (lineEnd >= to || lineEnd >= text.length) break;
        lineStart = lineEnd + 1;
    }
    if (!segments.length) {
        if (touchesRule) return { text, start: from, end: to };
        return { text: text.slice(0, from) + spec.mark + spec.mark + text.slice(from), start: from + width, end: from + width };
    }
    for (const s of segments) {
        const inner = s.b - s.a;
        const lead = runOf(text, s.a, 1, spec.char, inner);
        const trail = runOf(text, s.b, -1, spec.char, inner);
        const outside = Math.min(runOf(text, s.a, -1, spec.char, Infinity), runOf(text, s.b, 1, spec.char, Infinity));
        s.state = inner >= 2 * width && spec.marked(lead) && spec.marked(trail) ? 'inside'
            : spec.marked(outside) ? 'outside' : 'plain';
        const pairs = inlinePairs(s.line, kind)
            .map(([open, close]) => [s.lineStart + open, s.lineStart + close])
            .filter(([open, close]) => open < s.b && close + width > s.a);
        if (pairs.length > 1 || (s.state === 'plain' && pairs.length === 1
                && (pairs[0][0] >= s.a || pairs[0][1] + width <= s.b))) {
            s.state = 'merge';
            s.marks = pairs.flat();
        }
    }
    const remove = segments.every((s) => s.state === 'inside' || s.state === 'outside');
    for (const s of segments) {
        const selected = text.slice(s.a, s.b);
        if (s.state === 'merge') {
            s.from = Math.min(s.a, s.marks[0]);
            s.to = Math.max(s.b, s.marks.at(-1) + width);
            let visible = '';
            let cursor = s.from;
            for (const at of s.marks) {
                visible += text.slice(cursor, at);
                cursor = at + width;
            }
            s.put = spec.mark + visible + text.slice(cursor, s.to) + spec.mark;
            const offset = (position) => position - s.from + width - s.marks.reduce(
                (removed, at) => removed + Math.min(width, Math.max(0, position - at)), 0);
            s.selectFrom = offset(s.a);
            s.selectTo = offset(s.b);
        } else if (remove && s.state === 'inside') Object.assign(s, { from: s.a, to: s.b, put: selected.slice(width, -width) });
        else if (remove) Object.assign(s, { from: s.a - width, to: s.b + width, put: selected });
        else if (s.state === 'plain') Object.assign(s, { from: s.a, to: s.b, put: spec.mark + selected + spec.mark, lead: width });
        else Object.assign(s, { from: s.a, to: s.b, put: selected });
    }
    let out = '';
    let cursor = 0;
    let start = null;
    let end = 0;
    for (const s of segments) {
        out += text.slice(cursor, s.from);
        const at = out.length + (s.selectFrom ?? s.lead ?? 0);
        if (start === null) start = at;
        end = out.length + (s.selectTo ?? s.put.length - (s.lead || 0));
        out += s.put;
        cursor = s.to;
    }
    return { text: out + text.slice(cursor), start, end };
}

function applyLines(text, from, to, kind) {
    const spec = LINE_KINDS[kind];
    const { start, end } = touchedLines(text, from, to);
    const lines = text.slice(start, end).split('\n').map((line) => {
        const match = BLOCK_MARK.exec(line);
        return { line, indent: match[1], mark: match[2] || '', rest: line.slice(match[0].length), next: line };
    });
    let targets = lines.filter((item) => item.line.trim() && !RULE_LINE.test(item.line));
    if (!targets.length) {
        if (lines.some((item) => RULE_LINE.test(item.line))) return { text, start: from, end: to };
        targets = [lines[0]];
    }
    const remove = targets.every((item) => spec.is(item.mark));
    const above = start > 0 ? NUMBERED.exec(text.slice(lineStartAt(text, start - 1), start - 1)) : null;
    let number = above ? Number(above[1]) + 1 : 1;
    const chosen = new Set(targets);
    let previous;
    for (const item of lines) {
        if (RULE_LINE.test(item.line)) {
            number = 1;
            if (previous && HEADING_LINE.test(previous.line) && !HEADING_LINE.test(previous.next)) previous.next += '\n';
        }
        previous = item;
        if (!chosen.has(item)) continue;
        let mark = '';
        if (!remove) mark = kind === 'task' && spec.is(item.mark) ? item.mark : spec.mark(number++);
        item.next = item.indent + mark + item.rest;
        item.before = item.indent.length + item.mark.length;
        item.after = item.indent.length + mark.length;
    }
    const last = lines.at(-1);
    const ruleBelow = RULE_LINE.test(text.slice(end + 1, lineEndAt(text, end + 1)));
    const gap = ruleBelow && HEADING_LINE.test(last.line) && !HEADING_LINE.test(last.next) ? '\n' : '';
    const chunk = lines.map((item) => item.next).join('\n') + gap;
    const delta = chunk.length - (end - start);
    const place = (position, keepLineStart) => {
        if (position < start) return position;
        if (position > end) return position + delta;
        let oldAt = start;
        let newAt = start;
        for (const item of lines) {
            const col = position - oldAt;
            if (col <= item.line.length) {
                if (item.before === undefined || (keepLineStart && col === 0)) return newAt + col;
                return newAt + (col <= item.before ? item.after : col - item.before + item.after);
            }
            oldAt += item.line.length + 1;
            newAt += item.next.length + 1;
        }
        return position + delta;
    };
    const next = text.slice(0, start) + chunk + text.slice(end);
    if (from === to) {
        const caret = place(from, false);
        return { text: next, start: caret, end: caret };
    }
    return { text: next, start: place(from, true), end: place(to, false) };
}

/** `---` on its own line with a blank line before it, so it is never read as a heading underline. */
function insertRule(text, from, to) {
    const lineStart = lineStartAt(text, to);
    const lineEnd = lineEndAt(text, to);
    const blank = !text.slice(lineStart, lineEnd).trim();
    const at = blank ? lineStart : lineEnd;
    const head = text.slice(0, at);
    const tail = text.slice(lineEnd);
    const lead = !head || head.endsWith('\n\n') ? '' : head.endsWith('\n') ? '\n' : '\n\n';
    const trail = tail.startsWith('\n\n') ? '' : '\n';
    const caret = head.length + lead.length + RULE.length + 1;
    return { text: head + lead + RULE + trail + tail, start: caret, end: caret };
}

/**
 * Next text and selection for one toolbar action. kind: h1, h2, h3, bold, italic, strike, bullet,
 * number, task, quote or rule. Headings, lists and quotes switch off again when every touched line
 * already has them; bold, italic and strike likewise when every marked piece already has them.
 */
export function applyMarkdownFormat(text, start, end, kind) {
    const value = String(text ?? '');
    const from = clampIndex(Math.min(start, end), value.length);
    const to = clampIndex(Math.max(start, end), value.length);
    if (INLINE[kind]) return applyInline(value, from, to, kind);
    if (LINE_KINDS[kind]) return applyLines(value, from, to, kind);
    if (kind === 'rule') return insertRule(value, from, to);
    return { text: value, start: from, end: to };
}

/**
 * Writes `next` ({ text, start, end }) into the textarea and selects next.start..next.end.
 * Only the changed part is replaced, with execCommand('insertText'), so the browser records one undo
 * step and fires "input". execCommand is deprecated but is the only way a textarea edit reaches the
 * native undo stack; without it the text is set directly.
 */
export function writeEditorText(area, next) {
    const old = area.value;
    if (next.text !== old) {
        const limit = Math.min(old.length, next.text.length);
        let head = 0;
        while (head < limit && old[head] === next.text[head]) head += 1;
        let tail = 0;
        while (tail < limit - head && old[old.length - 1 - tail] === next.text[next.text.length - 1 - tail]) tail += 1;
        const insert = next.text.slice(head, next.text.length - tail);
        area.setSelectionRange(head, old.length - tail);
        let native = false;
        try {
            const doc = area.ownerDocument;
            native = typeof doc?.execCommand === 'function' && doc.execCommand(insert ? 'insertText' : 'delete', false, insert);
        } catch {
            native = false;
        }
        // shortcut: without execCommand this edit is not on the undo stack; later keystrokes still are.
        if (!native || area.value !== next.text) area.setRangeText(next.text, 0, area.value.length, 'end');
    }
    area.setSelectionRange(next.start, next.end);
}

/**
 * Action of a shortcut in the text field, or null. Strg or Cmd, never with Alt: AltGr (Strg+Alt) types
 * characters such as @ and #, and the recorder bindings are Alt+Shift. Letters follow the layout
 * (Swiss Y and Z), digits the key position because Shift changes their character.
 */
export function markdownShortcut(event) {
    if (!event || event.defaultPrevented || event.isComposing || event.repeat || event.altKey) return null;
    if (event.ctrlKey === event.metaKey) return null;
    const key = String(event.key || '').toLowerCase();
    if (!event.shiftKey) return { b: 'bold', i: 'italic', y: 'redo' }[key] || null;
    if (key === 'x') return 'strike';
    return { Digit7: 'number', Digit8: 'bullet', Digit9: 'task' }[event.code] || null;
}

/** Arrow keys, Home and End move between the toolbar buttons (ARIA toolbar pattern). */
export function moveToolbarFocus(event) {
    const steps = { ArrowLeft: -1, ArrowRight: 1, Home: 0, End: 0 };
    if (!(event.key in steps) || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const buttons = [...event.currentTarget.querySelectorAll('button:not(:disabled)')];
    const at = buttons.indexOf(event.target);
    if (at < 0 || !buttons.length) return;
    event.preventDefault();
    let next = (at + steps[event.key] + buttons.length) % buttons.length;
    if (event.key === 'Home') next = 0;
    if (event.key === 'End') next = buttons.length - 1;
    buttons[next].focus();
}

/**
 * Kinds that the template renderers of the clinic understand (checkTemplate and TemplatePreview in
 * admin-recording-templates.js, document_markdown.TEMPLATE on the server, the summary instructions):
 * headings 1-3, bold, italic, bullet and numbered lists, quote. Strike, check list and rule are not
 * accepted or not shown there, so those fields pass this list as `tools`.
 */
export const TEMPLATE_TOOLS = Object.freeze(['h1', 'h2', 'h3', 'bold', 'italic', 'bullet', 'number', 'quote', 'undo', 'redo']);

// vTip draws into the DOM; a renderer without a document (unit tests) keeps the aria-label only.
const tip = { mounted: (el, binding) => { if (el.ownerDocument) vTip.mounted(el, binding); }, updated: vTip.updated };

/**
 * The one Markdown editor: icon toolbar, text field, shortcuts and undo-capable writing.
 * v-model is the text. The label stays outside (for = id). Test ids: `<testid>-editor`, `-toolbar`,
 * `-format-<kind>`, and `-textarea` (or `areaTestid` for the text field). `tools` limits the kinds shown.
 */
export const MarkdownEditor = {
    name: 'ClinicMarkdownEditor',
    components: { MarkdownIcon },
    directives: { tip },
    props: {
        modelValue: { type: String, default: '' },
        id: { type: String, required: true },
        rows: { type: Number, default: 14 },
        disabled: Boolean,
        required: Boolean,
        autofocus: Boolean,
        maxlength: { type: Number, default: 0 },
        describedby: { type: String, default: '' },
        invalid: Boolean,
        testid: { type: String, default: 'markdown' },
        areaTestid: { type: String, default: '' },
        tools: { type: Array, default: null },
    },
    emits: ['update:modelValue'],
    setup(props, { emit }) {
        const { ref, computed } = globalThis.Vue;
        const area = ref(null);
        const groups = computed(() => MARKDOWN_TOOLS
            .map((group) => group.filter((tool) => !props.tools || props.tools.includes(tool.kind)))
            .filter((group) => group.length));
        const allowed = (kind) => groups.value.some((group) => group.some((tool) => tool.kind === kind));

        // Toolbar action at the selection or caret; the selection stays on the formatted text.
        // Undo and redo use the browser's own history of the field, so typing and formatting share one history.
        function applyFormat(kind) {
            const el = area.value;
            if (props.disabled || !allowed(kind) || !el || typeof el.setRangeText !== 'function') return;
            el.focus();
            if (kind === 'undo' || kind === 'redo') el.ownerDocument?.execCommand?.(kind);
            else writeEditorText(el, applyMarkdownFormat(el.value, el.selectionStart, el.selectionEnd, kind));
            if (props.modelValue !== el.value) emit('update:modelValue', el.value);
        }

        function onKeydown(event) {
            // Recorder bindings are Alt+Shift (key_bindings.DEFAULTS); these Strg/Cmd chords are not among them.
            const kind = markdownShortcut(event);
            if (!kind || props.disabled || !allowed(kind)) return;
            event.preventDefault();
            applyFormat(kind);
        }

        return { area, groups, applyFormat, onKeydown, moveToolbarFocus, onInput: (event) => emit('update:modelValue', event.target.value) };
    },
    template: `
<div class="md-editor" :data-testid="testid + '-editor'">
  <div class="md-toolbar" role="toolbar" aria-label="Text formatieren" :aria-controls="id" :data-testid="testid + '-toolbar'"
       @keydown="moveToolbarFocus">
    <div v-for="(group, index) in groups" :key="index" class="toolbar-group">
      <span v-for="tool in group" :key="tool.kind" class="tool-wrap" v-tip="{ label: tool.label, keys: tool.keys }">
        <button type="button" class="md-tool" :aria-label="tool.label" :aria-keyshortcuts="tool.aria || null"
                :data-testid="testid + '-format-' + tool.kind" :disabled="disabled" @mousedown.prevent @click="applyFormat(tool.kind)"><MarkdownIcon :name="tool.icon" /></button>
      </span>
    </div>
  </div>
  <textarea :id="id" ref="area" :autofocus="autofocus" :value="modelValue" @input="onInput" @keydown="onKeydown" :rows="rows" spellcheck="true"
            class="w-full font-mono" :data-testid="areaTestid || testid + '-textarea'" :disabled="disabled" :required="required || undefined"
            :maxlength="maxlength || undefined" :aria-describedby="describedby || undefined" :aria-invalid="invalid ? 'true' : undefined"></textarea>
</div>`,
};
