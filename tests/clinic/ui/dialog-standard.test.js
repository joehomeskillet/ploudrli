// Dialog standard (owner 2026-12-04): every popup of the clinic UI is the
// OpenCloud save dialog's building block, dialog.clinic-dialog
// (static/css/primitives.css), and asks through the app's own dialog instead
// of the browser's confirm(), alert() or prompt(). Each dialog is rendered and
// checked in the browser by tests/clinic/browser/test_dialog_standard_browser.py;
// this test makes sure that no dialog of the sources is left out of it.
import { describe, expect, it } from 'vitest';
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('../../../', import.meta.url));
const CLINIC = `${ROOT}static/js/clinic/`;
const sources = [
    ...readdirSync(CLINIC).filter((name) => name.endsWith('.js') && !name.endsWith('.test.js'))
        .map((name) => [`static/js/clinic/${name}`, readFileSync(CLINIC + name, 'utf8')]),
    ['templates/index.html', readFileSync(`${ROOT}templates/index.html`, 'utf8')],
];
const dialogs = sources.flatMap(([file, text]) => [...text.matchAll(/<dialog\b[\s\S]*?<\/dialog>/g)]
    .map((match) => ({ file, markup: match[0], opening: match[0].slice(0, match[0].indexOf('>') + 1) })));
const BROWSER_TEST = readFileSync(`${ROOT}tests/clinic/browser/test_dialog_standard_browser.py`, 'utf8');

describe('dialog standard', () => {
    it('finds the dialogs of the clinic UI', () => {
        expect(dialogs.length).toBe(50);
    });

    it.each(dialogs.map((d) => [`${d.file} ${d.opening.slice(0, 60)}`, d]))('%s is the shared building block', (_, dialog) => {
        expect(dialog.opening).toMatch(/class="clinic-dialog[ "]/);
        expect(dialog.opening).toMatch(/aria-label(ledby)?=|:aria-labelledby=/);
        // Owner 2026-12-06: the document editor is fullscreen; actions live in the head, without a foot.
        const fullscreen = dialog.opening.includes('clinic-dialog--fullscreen');
        const parts = fullscreen
            ? ['clinic-dialog__head', 'clinic-dialog__title', 'clinic-dialog__body', 'clinic-dialog__actions']
            : ['clinic-dialog__head', 'clinic-dialog__title', 'clinic-dialog__body', 'clinic-dialog__foot', 'clinic-dialog__actions'];
        for (const part of parts) {
            expect(dialog.markup).toContain(part);
        }
        if (fullscreen) {
            expect(dialog.markup).not.toContain('clinic-dialog__foot');
        }
        // Every action is a boxed button of the standard; only the icon toolbar of the Markdown editor
        // (owner 2026-12-04) brings its own compact buttons.
        const toolbar = dialog.markup.includes('role="toolbar"') || dialog.markup.includes('<markdown-editor');
        for (const button of dialog.markup.matchAll(/<button\b[^>]*>/g)) {
            expect(button[0]).toMatch(toolbar ? /class="(button[ "]|md-tool")/ : /class="button[ "]/);
        }
    });

    it('renders every dialog in the browser test', () => {
        const names = BROWSER_TEST.match(/^NAMES = \[([\s\S]*?)\]/m)[1].match(/"[^"]+"/g);
        expect(names.length).toBe(dialogs.length);
    });

    it('asks no question with the browser\'s own dialog', () => {
        const native = sources.flatMap(([file, text]) => [...text.matchAll(/\b(?:window|globalThis)\.(?:confirm|alert|prompt)\s*\(/g)]
            .map((match) => `${file}: ${match[0]}`));
        expect(native).toEqual([]);
    });
});
