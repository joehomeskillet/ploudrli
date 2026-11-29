import { expect, it } from 'vitest';
import { resolveClinicOpenTarget } from '../../../static/js/clinic/compose-correction.js';
import { RecordingsView } from '../../../static/js/clinic/compose-recordings.js';
import { createRecordingsController, createRecordingsMemory } from '../../../static/js/clinic/recordings-ui.js';

it('opens the editor from the native row and keeps the explicit correction grant check', async () => {
    const user = { id: 7, role: 'author' };
    const items = [
        { dictation_id: 'correctable', workflow_status: 'zu_korrigieren', viewer_can_correct: true },
        { dictation_id: 'no-grant', workflow_status: 'zu_korrigieren' },
        { dictation_id: 'writing', workflow_status: 'zu_schreiben', viewer_can_correct: false },
        { dictation_id: 'private-note', workflow_status: 'neu_angelegt', recording_type: 'notiz' },
    ];
    const targets = [];
    const c = createRecordingsController({
        client: { request: async () => ({ outcome: 'ok', data: { items } }) },
        currentUser: user,
        memory: createRecordingsMemory(),
        onOpen: (payload) => targets.push(resolveClinicOpenTarget(payload, { view: 'clinic-recordings', user })),
    });
    await c.start();
    const [correctable, ...others] = c.state.rows;
    expect(correctable.canCorrect).toBe(true);
    expect(RecordingsView.template).toMatch(/<button type="button"[^>]*data-testid="open-link"[^>]*@click="c\.open\(r\)"/);
    expect(RecordingsView.template).not.toMatch(/data-row-action="(correction|details|worklist)"/);
    expect(c.open(correctable)).toBe(true);
    expect(c.open(correctable, 'correction')).toBe(true);
    for (const row of others) {
        expect(row.canCorrect).toBe(false);
        expect(c.open(row, 'correction')).toBe(false);
    }
    expect(c.open(correctable, 'details')).toBe(true);
    expect(targets).toEqual([
        { surface: 'correction', dictationId: 'correctable', openMode: 'correction' },
        { surface: 'correction', dictationId: 'correctable', openMode: 'correction' },
        { surface: 'details', dictationId: 'correctable', openMode: null },
    ]);
});
