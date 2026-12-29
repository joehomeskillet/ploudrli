import { describe, expect, it, vi } from 'vitest';
import { LABELS, createRecorderPhases } from '../../../static/js/clinic/recorder-phases-ui.js';

function recorder(upload) {
    return {
        startRecording: vi.fn(async () => {}),
        pauseRecording: vi.fn(),
        resumeRecording: vi.fn(),
        stopRecording: vi.fn(async () => {}),
        discardRecording: vi.fn(async () => {}),
        uploadRecordedAudio: vi.fn(upload || (async () => ({ id: 'rec-1' }))),
    };
}

async function toReview(machine) {
    machine.setTitle('Bericht');
    await machine.start();
    machine.pause();
    machine.resume();
    await machine.stop();
}

describe('recorder phases', () => {
    it('cannot send while «Weiter aufnehmen» is still opening the microphone', async () => {
        const rec = { ...recorder(), openRecordedFile: vi.fn(), hasRecoveredAudio: () => true };
        let open;
        rec.startRecording.mockImplementation(() => new Promise((resolve) => { open = resolve; }));
        const m = createRecorderPhases({ recorder: rec, automaticTitle: true });
        const sendDisabled = () => m.controls().find(({ id }) => id === 'send').disabled;
        m.openFile({}, 'bericht');
        const starting = m.start('bericht');
        expect(sendDisabled()).toBe(true);
        expect((await m.send()).code).toBe('capture_pending');
        expect(rec.uploadRecordedAudio).not.toHaveBeenCalled();
        open(true);
        expect(await starting).toEqual({ ok: true });
        expect(m.getState().phase).toBe('recording');
        expect(rec.discardRecording).not.toHaveBeenCalled();
    });

    it('offers send again once stopping has finished', async () => {
        const m = createRecorderPhases({ recorder: recorder() });
        let disabled;
        m.subscribe(() => { disabled = m.controls().find(({ id }) => id === 'send').disabled; });
        await toReview(m);
        expect(disabled).toBe(false);
    });

    it('requires a title before recording', async () => {
        const rec = recorder();
        const m = createRecorderPhases({ recorder: rec });
        expect((await m.start()).code).toBe('invalid_phase');
        m.setTitle('   ');
        expect(m.getState().phase).toBe('title');
        expect(m.announcement()).toBe(LABELS.titleHint);
        expect(rec.startRecording).not.toHaveBeenCalled();
    });

    it('runs title, record, pause, resume, stop, rewind, play, send', async () => {
        const rec = recorder();
        const player = { currentTime: 9, play: vi.fn() };
        const m = createRecorderPhases({ recorder: rec, player });
        await toReview(m);
        expect(m.getState().phase).toBe('review');
        m.rewind();
        m.play();
        expect(player.currentTime).toBe(0);
        expect(player.play).toHaveBeenCalledOnce();
        const out = await m.send();
        expect(out.ok).toBe(true);
        expect(rec.uploadRecordedAudio).toHaveBeenCalledWith({ title: 'Bericht' });
        expect(m.getState().phase).toBe('sent');
        expect(m.announcement()).toBe(LABELS.sent);
    });

    it('does not show sent when the upload rejects, then retries', async () => {
        let calls = 0;
        const rec = recorder(async () => {
            calls += 1;
            if (calls === 1) throw new Error('offline');
            return { id: 7 };
        });
        const m = createRecorderPhases({ recorder: rec });
        await toReview(m);
        expect((await m.send()).code).toBe('no_receipt');
        expect(m.getState().phase).toBe('failed');
        expect(m.announcement()).toBe(LABELS.failed);
        expect(m.controls().find((c) => c.id === 'send').label).toBe(LABELS.retry);
        expect((await m.send()).ok).toBe(true);
        expect(m.getState().phase).toBe('sent');
    });

    it('uploads the successfully started type across retries without changing VOX options', async () => {
        const rec = recorder();
        const m = createRecorderPhases({ recorder: rec, automaticTitle: true });
        rec.startRecording.mockResolvedValueOnce(false);
        expect((await m.start('bericht')).ok).toBe(false);
        m.setTitle('Test');
        expect((await m.start('sitzung', { voxEnabled: true })).ok).toBe(true);
        expect(rec.startRecording).toHaveBeenLastCalledWith({ voxEnabled: true });
        expect((await m.start('notiz')).ok).toBe(false);
        await m.stop();
        rec.uploadRecordedAudio.mockRejectedValueOnce(new Error('offline'))
            .mockResolvedValueOnce({ dictation_id: 'synthetic-dictation', recording_type: 'sitzung' });
        expect((await m.send()).ok).toBe(false);
        expect((await m.send()).ok).toBe(true);
        expect(rec.uploadRecordedAudio.mock.calls).toEqual([
            [{ title: 'Test', recordingType: 'sitzung' }],
            [{ title: 'Test', recordingType: 'sitzung' }],
        ]);
        m.reset();
        await toReview(m);
        await m.send();
        expect(rec.uploadRecordedAudio).toHaveBeenLastCalledWith({ title: 'Bericht' });
    });

    it('treats an upload without receipt as failed', async () => {
        const m = createRecorderPhases({ recorder: recorder(async () => undefined) });
        await toReview(m);
        await m.send();
        expect(m.getState().phase).toBe('failed');
    });

    it('refuses every action when unauthorized', async () => {
        const rec = recorder();
        const m = createRecorderPhases({ recorder: rec, authorized: () => false });
        m.setTitle('x');
        expect((await m.start()).code).toBe('unauthorized');
        expect((await m.cancel()).code).toBe('unauthorized');
        expect(m.controls().every((c) => c.disabled)).toBe(true);
        expect(m.announcement()).toBe(LABELS.unauthorized);
        expect(rec.startRecording).not.toHaveBeenCalled();
    });

    it('blocks cancel while sending and still records the late receipt', async () => {
        let release;
        const rec = recorder(() => new Promise((resolve) => { release = resolve; }));
        const m = createRecorderPhases({ recorder: rec });
        await toReview(m);
        const pending = m.send();
        expect((await m.cancel()).code).toBe('invalid_phase');
        release({ id: 'late' });
        expect((await pending).ok).toBe(true);
        expect(m.getState().phase).toBe('sent');
    });

    it('cancel discards the recording and clears the title', async () => {
        const rec = recorder();
        const switchContext = vi.fn();
        const m = createRecorderPhases({ recorder: rec, api: { switchContext } });
        await toReview(m);
        expect((await m.cancel()).ok).toBe(true);
        expect(rec.discardRecording).toHaveBeenCalledOnce();
        expect(switchContext).toHaveBeenCalledOnce();
        expect(m.getState()).toMatchObject({ phase: 'title', title: '' });
    });

    it('maps phases to token surfaces without hex colours', async () => {
        const m = createRecorderPhases({ recorder: recorder() });
        expect(m.surface().tokens.color).toMatch(/^--/);
        await toReview(m);
        expect(m.surface().status).toBe('pending');
    });
});
