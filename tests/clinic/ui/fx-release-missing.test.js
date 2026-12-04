import { describe, expect, it, vi } from 'vitest';

import { createReviewViewController, reviewProgress, toWorkflowRow } from '../../../static/js/clinic/compose-review.js';
import { createWorkflowActions } from '../../../static/js/clinic/workflow-actions-ui.js';

const release = { original_version_id: 'a1', transcript_revision_id: 'r1', context_revision_id: 'c1', text_sha256: 'h' };
const row = (extra) => toWorkflowRow('d1', { etag: 'e', revision: 1, allowed_actions: ['release'], binding: { release }, ...extra });
const blocked = (extra) => {
    const wf = createWorkflowActions({ client: {} });
    wf.load(row(extra));
    return wf.blockedReason('release');
};

describe('blocked release names what is missing', () => {
    it('names only the case context the server lists', () => {
        const text = blocked({ release_missing: ['case_context'] });
        expect(text).toBe('Fertigstellen ist gesperrt. Es fehlt: der Fall-Kontext (bestätigte Fallnummer).');
        expect(text).not.toMatch(/Audio|Text/);
    });

    it('joins several missing versions', () => {
        expect(blocked({ release_missing: ['audio', 'reviewed_text', 'case_context'] })).toBe('Fertigstellen ist gesperrt. '
            + 'Es fehlt: die Aufnahme (Audio), ein von einer Person geprüfter Text und der Fall-Kontext (bestätigte Fallnummer).');
    });

    it('derives the list from the binding when the answer has none', () => {
        expect(blocked({ binding: { release: { ...release, context_revision_id: null } } })).toContain('Es fehlt: der Fall-Kontext');
        expect(blocked({ release_missing: [] })).toBeNull();
    });

    it('makes the capture the one primary step only while it can be used', () => {
        const base = { actions: [{ id: 'release', disabled: true, why: 'x' }], review: {}, acceptance: null,
            policy: { loaded: true, required: false }, confirming: null, newer: false, offline: false };
        expect(reviewProgress({ ...base, lease: { writable: true }, capture: true }).primary).toBe('context');
        expect(reviewProgress({ ...base, lease: { writable: false }, capture: true }).primary).toBeNull();
        expect(reviewProgress({ ...base, lease: { writable: true } }).primary).toBeNull();
    });

    it('offers the existing context capture only when the server lets this person use it', async () => {
        for (const may of [true, false]) {
            const request = vi.fn(async (path) => path.endsWith('/review')
                ? { outcome: 'ok', status: 200, data: { etag: 'e', revision: 1, allowed_actions: ['release'],
                    release_missing: ['case_context'], can_capture_context: may, binding: { release } } }
                : path.endsWith('/context') ? { outcome: 'ok', status: 200, data: { case_display: null } }
                    : { outcome: 'ok', status: 200, data: {} });
            const c = createReviewViewController({ client: { request, command: vi.fn(), switchContext() {} },
                dictationId: 'd1', currentUser: { id: 7 } });
            await c.load();
            expect(c.contextBinding.state.available).toBe(may);
            c.dispose();
        }
    });
});
