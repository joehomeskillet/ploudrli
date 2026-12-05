// Persona run 2026-12-04 (clinic-spec/evidence/persona/2026-12-04-b9), high and medium findings.
import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';

import { createDictationChoices } from '../../../static/js/clinic/dictation-choices.js';
import { OutputView, releaseLine, TEXT as OUTPUT_TEXT } from '../../../static/js/clinic/compose-output.js';
import { CONTEXT_BIND_TEMPLATE } from '../../../static/js/clinic/context-bind-ui.js';
import { TEXT as FLOAT_TEXT } from '../../../static/js/clinic/live-float-ui.js';

const read = (name) => readFileSync(new URL('../../../static/js/clinic/' + name, import.meta.url), 'utf8');

describe('persona b9', () => {
    it('offers only own recordings that were not sent for a new live draft', async () => {
        const row = (id, status) => ({ dictation_id: id, dictated_by: { id: 7 }, workflow_status: status });
        const client = { request: vi.fn(async () => ({ outcome: 'ok', data: { items: [
            row('open', 'neu_angelegt'), row('sent', 'zu_schreiben'), row('correct', 'zu_korrigieren'), row('busy', 'in_bearbeitung'),
        ] } })) };
        const choices = createDictationChoices({ client, authorId: 7 });
        await choices.load();
        expect(choices.state.rows.map((r) => r.id)).toEqual(['open']);
    });

    it('names the released version by date and person in Swiss time, without an id', () => {
        expect(releaseLine({ at: '2026-12-04T09:14:00Z', by: 'Dr. Beispiel' }))
            .toBe('Freigegebene Version vom 04.12.2026, 10:14, freigegeben von Dr. Beispiel.');
        expect(releaseLine(null)).toBe(OUTPUT_TEXT.revisionReleased);
        expect(OutputView.template).not.toContain('class="text-status" style="overflow-wrap: anywhere" data-testid="revision"');
    });

    // Owner F2 (2026-12-05): one sentence about who exports replaces the locked table and the «Teamleitung» hint.
    it('says who exports when no output is allowed', () => {
        expect(OutputView.template).toContain('data-testid="who-exports"');
        expect(OUTPUT_TEXT.whoExports).toBe('Die Ausgabe macht das Sekretariat.');
    });

    it('keeps copy and close in one row of the floating window and says how to release', () => {
        expect(read('live-float-ui.js')).toContain('actions.append(primaryBtn, copyBtn, closeBtn, retryBtn, reloadBtn, copyMsg);');
        expect(FLOAT_TEXT.copyNotReleased).toContain('«Prüfen und Freigeben»');
    });

    it('names the missing step for the case number and the outdated summary', () => {
        expect(CONTEXT_BIND_TEMPLATE).toContain('«Übernehmen und bearbeiten»');
        expect(read('compose-review.js')).toContain('Dazu «Übernehmen und bearbeiten» wählen.');
        expect(read('dictation-summary-ui.js')).toContain('data-testid="summary-stale-hint"');
    });
});
