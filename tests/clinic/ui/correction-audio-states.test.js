import { describe, expect, it, vi } from 'vitest';
import { LABELS, readAudioRevision, useCorrectionEditor } from '../../../static/js/clinic/correction-editor-ui.js';

// FX-AUDIO-02: the Schreibplatz tells "audio is still being prepared" apart from "no audio".
const D = '11111111-1111-4111-8111-111111111111';
const REV = '22222222-2222-4222-8222-222222222222';
const AUDIO = '33333333-3333-4333-8333-333333333333';
const base = '/dictations/' + D;

const ok = (data) => ({ outcome: 'ok', status: 200, data });
const PENDING = { outcome: 'UNKNOWN', status: 404, code: 'AUDIO_PENDING', message: '' };
const MISSING = { outcome: 'UNKNOWN', status: 404, code: 'NOT_FOUND', message: '' };

function editorWith(audioResponse) {
    const routes = {
        ['GET ' + base + '/correction']: ok({ dictation_id: D, text_revision_id: REV, text: 'Befund unauffällig', links: [] }),
        ['GET ' + base + '/audio-revisions/current']: audioResponse,
        ['GET /templates?dictation_id=' + D]: ok({ items: [] }),
    };
    const client = {
        switchContext: vi.fn(),
        request: vi.fn(async (path, options) => {
            const hit = routes[((options && options.method) || 'GET') + ' ' + path];
            return (typeof hit === 'function' ? hit() : hit) || { outcome: 'UNKNOWN', status: 500, code: null, message: '' };
        }),
    };
    return useCorrectionEditor({ client, dictationId: D, currentUser: { id: 7 } });
}

describe('correction audio states', () => {
    it('uses plain wording for the new state', () => {
        expect(LABELS.audioPending).toBe('Audio wird noch vorbereitet. Bitte später neu laden.');
    });

    it('keeps the labels of the other states unchanged', () => {
        expect(LABELS.audioMissing).toBe('Kein Audio verfügbar.');
        expect(LABELS.audioDenied).toBe('Keine Berechtigung für das Audio.');
        expect(LABELS.audioFailed).toBe('Das Audio konnte nicht geladen werden.');
        expect(readAudioRevision(D, { outcome: 'permission', status: 403, code: 'FORBIDDEN' }))
            .toMatchObject({ status: 'denied', message: LABELS.audioDenied });
        expect(readAudioRevision(D, { outcome: 'network', status: 503, code: null }))
            .toMatchObject({ status: 'error', message: LABELS.audioFailed });
    });

    it('shows "Audio wird noch vorbereitet" while the original waits for its audio', async () => {
        const editor = editorWith(PENDING);
        expect((await editor.load()).ok).toBe(true);
        expect(editor.audio.value).toMatchObject({ status: 'pending', src: null, revisionId: null, message: LABELS.audioPending });
        expect(editor.text.value).toBe('Befund unauffällig');
    });

    it('shows "Kein Audio verfügbar" when there is no original', async () => {
        const editor = editorWith(MISSING);
        expect((await editor.load()).ok).toBe(true);
        expect(editor.audio.value).toMatchObject({ status: 'unavailable', src: null, message: LABELS.audioMissing });
    });

    it('plays the audio once it is ready', async () => {
        let ready = false;
        const editor = editorWith(() => (ready ? ok({ revision_id: AUDIO, segments: [] }) : PENDING));
        await editor.load();
        expect(editor.audio.value.status).toBe('pending');
        ready = true;
        expect((await editor.load()).ok).toBe(true);
        expect(editor.audio.value).toMatchObject({ status: 'ready', revisionId: AUDIO, message: '' });
        expect(editor.audio.value.src).toBe(`/api/clinic/v1${base}/audio/derived?format=wav&audio_revision_id=${AUDIO}`);
    });

    it('treats pending audio as a normal state on a preserving reload', async () => {
        const editor = editorWith(PENDING);
        const res = await editor.load({ preserveOnFailure: true });
        expect(res.ok).toBe(true);
        expect(editor.audio.value.status).toBe('pending');
    });
});
