// Persona run 2026-12-04-b9 low findings (NS-30).
import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';

import { createDictationChoices } from '../../../static/js/clinic/dictation-choices.js';
import { OutputView, TEXT as OUTPUT_TEXT, createOutputViewController } from '../../../static/js/clinic/compose-output.js';

const read = (name) => readFileSync(new URL('../../../static/js/clinic/' + name, import.meta.url), 'utf8');
const ok = (data, status = 200) => ({ outcome: 'ok', status, data });
const job = (extra = {}) => ({
    id: 'j1', kind: 'file', status: 'ready', format: 'txt', revision_id: 'r1', filename: 'x.txt', ...extra,
});

describe('persona b9 niedrig', () => {
    it('uses plain language when the typist has no own recording for live dictation', async () => {
        const client = { request: vi.fn(async () => ({ outcome: 'ok', data: { items: [] } })) };
        const choices = createDictationChoices({ client, authorId: 7 });
        await choices.load();
        expect(choices.state.message).toBe('Sie haben noch keine eigene Aufnahme.');
        expect(choices.state.message).not.toMatch(/Berechtigungsbereich/);
    });

    it('hints that the live draft title must omit patient names', () => {
        const source = read('live-drafts-ui.js');
        expect(source).toContain('clinic-live-title-hint');
        expect(source).toContain('ohne Patientennamen');
    });

    it('points Word users to the formatted copy action', () => {
        expect(OUTPUT_TEXT.wordHint).toBe('Für Word: Mit Formatierung kopieren.');
        expect(OUTPUT_TEXT.wordHint).not.toMatch(/ß/);
        expect(OutputView.template).toContain('data-testid="word-hint"');
        expect(OutputView.template.indexOf('TEXT.wordHint'))
            .toBeLessThan(OutputView.template.indexOf('<ClipboardCopy'));
    });

    it('shortens private purpose cards to «Nur für mich» with the lock beside the text', () => {
        const source = read('compose-recording.js');
        expect(source).toContain('<span class="recorder-routing-text">${LOCK_ICON} Nur für mich</span>');
        expect(source).not.toContain('Nur für mich · wird nicht gesendet');
        expect(source).not.toContain('recorder-complete-progress');
    });

    it('asks to save each file after a batch export is ready', async () => {
        expect(OUTPUT_TEXT.saveEachFile).toBe('Jetzt jede Datei speichern.');
        expect(OutputView.template).toContain('data-testid="save-each-hint"');
        let n = 0;
        const client = {
            request: vi.fn(async (path, options) => {
                const method = String((options && options.method) || 'GET').toUpperCase();
                if (method === 'GET' && path.split('?')[0].endsWith('/output-targets')) {
                    return ok({
                        dictation_id: 'd1',
                        released_revision_id: 'r1',
                        targets: [
                            { id: 'txt', channel: 'file', available: true },
                            { id: 'docx', channel: 'file', available: true },
                            { id: 'clipboard', channel: 'clipboard', available: true },
                        ],
                    });
                }
                if (method === 'POST' && path.endsWith('/exports')) {
                    const format = options.body.format;
                    return ok(job({ id: `${format}-job`, format, filename: `x.${format}` }), 201);
                }
                return { outcome: 'http', status: 404, code: null, message: '' };
            }),
        };
        const c = createOutputViewController({
            client, dictationId: 'd1', newKey: () => 'key-' + (++n),
        });
        await c.load();
        c.toggleTarget('txt', true);
        c.toggleTarget('docx', true);
        expect(c.needsSaveEach()).toBe(false);
        await c.exportSelected();
        expect(c.results.value.txt.phase).toBe('ready');
        expect(c.results.value.docx.phase).toBe('ready');
        expect(c.needsSaveEach()).toBe(true);
    });
});
