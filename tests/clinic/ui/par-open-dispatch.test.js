import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';

import { CorrectionView, resolveClinicOpenTarget } from '../../../static/js/clinic/compose-correction.js';
import { createPrivateRecordingController } from '../../../static/js/clinic/private-recording-view.js';

const author = { id: 7, role: 'author' };
const typist = { id: 9, role: 'typist' };
const worklist = (user) => ({ view: 'clinic-worklist', user });

const open = (payload, ctx) => resolveClinicOpenTarget(payload, ctx);

describe('PAR-WF-001 open dispatch', () => {
    it('routes an own author case directly to the editor, for every case kind', () => {
        for (const source_kind of ['audio', 'recognized', 'document']) {
            expect(open({
                dictationId: 'd-' + source_kind, mode: 'author_case', source_kind, status: 'zu_schreiben', author_user_id: 7,
            }, worklist(author))).toEqual({ surface: 'correction', dictationId: 'd-' + source_kind, openMode: 'correction' });
        }
    });

    it('keeps the Aufnahmen row control on the editor so an author still reaches the mounted correction view', () => {
        expect(open({ dictationId: 'own', mode: 'author_case', author_user_id: 7 }, { view: 'clinic-recordings', user: author }))
            .toEqual({ surface: 'correction', dictationId: 'own', openMode: 'correction' });
    });

    it('opens only the owner’s private takes in the read-only view, including on phones', () => {
        const take = { dictationId: 'own', mode: 'private', recordingType: 'notiz', authorUserId: 7 };
        const target = { surface: 'private', dictationId: 'own', openMode: null };
        expect(open(take, { view: 'clinic-recordings', user: author })).toEqual(target);
        expect(open(take, { view: 'clinic-recorder-home', user: author })).toEqual(target);
        expect(open(take, { view: 'clinic-recorder-home', user: typist })).toBeNull();
        expect(open({ ...take, recordingType: 'bericht' }, { view: 'clinic-recorder-home', user: author })).toBeNull();
    });

    it('opens the own case editor for an author who also works as a typist', () => {
        expect(open({ dictationId: 'own', mode: 'author_case', author_user_id: 9 }, worklist(typist)))
            .toEqual({ surface: 'correction', dictationId: 'own', openMode: 'correction' });
    });

    it('sends a permitted typist to the player, the correction editor, or stays closed', () => {
        expect(open({
            dictationId: 'audio', mode: 'player', status: 'zu_schreiben', source_kind: 'audio', author_user_id: 7,
        }, worklist(typist))).toEqual({ surface: 'correction', dictationId: 'audio', openMode: 'player' });
        expect(open({
            dictationId: 'recognized', mode: 'correction', status: 'zu_korrigieren', source_kind: 'recognized', author_user_id: 7,
        }, worklist(typist))).toEqual({ surface: 'correction', dictationId: 'recognized', openMode: 'correction' });
        expect(open({
            dictationId: 'document', mode: 'player', status: 'zu_schreiben', source_kind: 'document', author_user_id: 7,
        }, worklist(typist))).toEqual({ surface: 'correction', dictationId: 'document', openMode: 'correction' });
        expect(open({ dictationId: 'mode-only', mode: 'player' }, worklist(typist)).openMode).toBe('player');
        expect(open({ dictationId: 'mode-only', mode: 'correction' }, worklist(typist)).openMode).toBe('correction');
    });

    it('leaves a denied row closed', () => {
        expect(open({ dictationId: 'x', mode: 'player', permitted: false }, worklist(typist))).toBeNull();
        expect(open({ dictationId: 'x', mode: 'correction', denied: true }, worklist(typist))).toBeNull();
        expect(open({ dictationId: 'x', mode: 'author_case', author_user_id: 8 }, worklist(author))).toBeNull();
        expect(open({ dictationId: 'x', mode: 'author_case', author_user_id: 7 }, worklist(typist))).toBeNull();
        expect(open({ dictationId: '', mode: 'player' }, worklist(typist))).toBeNull();
        expect(open({ dictationId: 'x', mode: 'custom_mode' }, worklist(typist))).toBeNull();
        expect(open(null, worklist(typist))).toBeNull();
    });

    it('marks the player and the editor on the correction view and wires the shell', () => {
        const body = CorrectionView.components.CorrectionBody.template;
        expect(body).toContain('data-testid="clinic-correction-view"');
        expect(body).toContain(':data-open-mode="openMode === \'player\' ? \'player\' : \'correction\'"');
        expect(body).toContain('TEXT.playerPage');
        expect(body).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
        expect(CorrectionView.template).toContain(':open-mode="openMode"');
        const app = readFileSync('static/js/app.modular.js', 'utf8');
        const html = readFileSync('templates/index.html', 'utf8');
        expect(app).toContain('resolveClinicOpenTarget');
        expect(app).toContain("const viewOnly = locked || target.surface === 'details'");
        expect(app).toContain("navigateClinic(viewOnly ? { view: 'clinic-detail', id, origin, context, listOpener }");
        expect(app).toContain(": { view: 'clinic-correction', id, origin, mode: openMode, context, listOpener });");
        expect(html).toContain('@open="openClinicDictation"');
        expect(app).toContain("typeof source === 'string' ? source : currentView.value");
        expect(html).toContain(':open-mode="clinicOpenMode"');
    });
});

describe('private recording details', () => {
    it('uses a temporary lease to start recognition and updates the text when it is ready', async () => {
        vi.useFakeTimers();
        let processing = 'SKIPPED';
        const state = {};
        const request = vi.fn(async (path) => {
            switch (path) {
            case '/dictations/own/detail':
                return { outcome: 'ok', data: { dictation_id: 'own', author: { user_id: 7 }, recording_type: 'notiz',
                    status_axes: { processing }, recording_time: { at: '2026-11-29T14:06:00Z', source: 'recorded' } } };
            case '/dictations/own/correction':
                return { outcome: 'ok', data: { dictation_id: 'own', recording_id: 42,
                    text: processing === 'SUCCEEDED' ? 'Grüezi\n<Beispiel>' : '' } };
            case '/dictations/own/audio-revisions/current':
                return { outcome: 'ok', data: { revision_id: 'audio', segments: [{ start_ms: 0, end_ms: 2000 }] } };
            case '/recordings/own/trash':
                return { outcome: 'ok', status: 204 };
            default:
                throw new Error(path);
            }
        });
        const lease = { acquire: vi.fn(async () => ({ writable: true, generation: 3 })), release: vi.fn(), dispose: vi.fn() };
        const post = vi.fn(async () => {
            processing = 'RUNNING';
            return { ok: true, json: async () => ({ success: true }) };
        });
        const confirmTrash = vi.fn().mockResolvedValueOnce(false).mockResolvedValueOnce(true);
        const review = createPrivateRecordingController({ client: { request }, dictationId: 'own', userId: 7, state,
            csrf: async () => 'token', post, newLease: () => lease, confirmTrash });
        try {
            await review.load();
            expect(review.canCreate()).toBe(true);
            expect(state.audio).toMatchObject({ status: 'ready', duration: 2 });
            await Promise.all([review.createText(), review.createText()]);
            expect(post.mock.calls).toEqual([[42, 3, 'token']]);
            expect(lease.release).toHaveBeenCalledTimes(1);
            expect(state.processing).toBe(true);
            processing = 'SUCCEEDED';
            await vi.advanceTimersByTimeAsync(3000);
            expect(state.text).toBe('Grüezi\n<Beispiel>');
            expect(review.canCreate()).toBe(false);
            const link = { click: vi.fn() };
            vi.stubGlobal('document', { createElement: () => link });
            const objectUrl = vi.spyOn(URL, 'createObjectURL').mockReturnValue('blob:private');
            const revoke = vi.spyOn(URL, 'revokeObjectURL').mockImplementation(() => {});
            review.download();
            expect(link.download).toBe('Persönliche Notizen 29.11.2026 15-06.txt');
            expect(link.click).toHaveBeenCalledOnce();
            const blob = objectUrl.mock.calls[0][0];
            expect(blob.type).toBe('text/plain;charset=utf-8');
            expect(await blob.text()).toBe('Grüezi\n<Beispiel>');
            await vi.advanceTimersByTimeAsync(1000);
            expect(revoke).toHaveBeenCalledWith('blob:private');
            expect(await review.trash()).toBe(false);
            expect(request.mock.calls.some(([path]) => path.endsWith('/trash'))).toBe(false);
            expect(await Promise.all([review.trash(), review.trash()])).toEqual([true, false]);
            expect(request.mock.calls.filter(([path]) => path.endsWith('/trash')))
                .toEqual([['/recordings/own/trash', { method: 'POST' }]]);
            expect(state).toMatchObject({ detail: null, text: '', audio: null });
        } finally {
            review.dispose();
            vi.unstubAllGlobals();
            vi.restoreAllMocks();
            vi.useRealTimers();
        }
    });

    it('withholds the audio and text requests for a foreign private recording', async () => {
        const request = vi.fn(async () => ({ outcome: 'ok', data: {
            dictation_id: 'foreign', author: { user_id: 9 }, recording_type: 'sitzung',
        } }));
        const state = {};
        const review = createPrivateRecordingController({ client: { request }, dictationId: 'foreign', userId: 7, state });
        await review.load();
        expect(await review.trash()).toBe(false);
        expect(state).toMatchObject({ detail: null, text: '', audio: null });
        expect(request.mock.calls).toEqual([['/dictations/foreign/detail']]);
    });
});
