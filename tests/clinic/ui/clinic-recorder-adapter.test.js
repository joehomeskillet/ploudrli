import { afterEach, describe, expect, it, vi } from 'vitest';
import { createClinicRecorder } from '../../../static/js/clinic/recorder-phases-ui.js';

function stoppedTake(offlineDrafts, recordingFormats) {
    const state = {
        audioChunks: { value: [new Blob(['first']), new Blob(['last'])] },
        audioBlobURL: { value: 'blob:synthetic' },
        mediaRecorder: { value: { mimeType: 'audio/webm;codecs=opus' } },
        isRecording: { value: false },
    };
    const stock = { uploadRecordedAudio: vi.fn(), discardRecording: vi.fn(), clearRecording: vi.fn() };
    const upload = vi.fn();
    return { recorder: createClinicRecorder(stock, state, upload, offlineDrafts, recordingFormats), state, stock, upload };
}

afterEach(() => vi.unstubAllGlobals());

describe('clinic recorder upload', () => {
    it('sends every recorded chunk in one file and returns the original receipt', async () => {
        const { recorder, stock, upload } = stoppedTake();
        const receipt = { id: 42, dictation_id: 'synthetic-dictation' };
        upload.mockResolvedValue(receipt);
        expect(await recorder.uploadRecordedAudio({ title: 'Testaufnahme' })).toBe(receipt);
        expect(upload).toHaveBeenCalledTimes(1);
        const [file, title] = upload.mock.calls[0];
        expect(file).toBeInstanceOf(File);
        expect(file.name).toMatch(/\.webm$/);
        expect(file.type).toBe('audio/webm');
        expect(await file.text()).toBe('firstlast');
        expect(title).toBe('Testaufnahme');
        expect(stock.clearRecording).toHaveBeenCalledOnce();
        expect(stock.uploadRecordedAudio).not.toHaveBeenCalled();
        expect(stock.discardRecording).not.toHaveBeenCalled();
    });

    it('rejects a failed request or missing receipt and keeps the take for retry', async () => {
        const { recorder, stock, upload } = stoppedTake();
        upload.mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce({});
        await expect(recorder.uploadRecordedAudio({ title: 'Test' })).rejects.toThrow('offline');
        await expect(recorder.uploadRecordedAudio({ title: 'Test' })).rejects.toThrow('no_receipt');
        expect(stock.clearRecording).not.toHaveBeenCalled();
        expect(stock.uploadRecordedAudio).not.toHaveBeenCalled();
        expect(stock.discardRecording).not.toHaveBeenCalled();
    });

    it('names a managed local take using the captured container', async () => {
        const mimeType = 'audio/mp4;codecs=opus';
        const { recorder, state } = stoppedTake(() => ({ canUseLocalFiles: true }), [{ mimeType, extension: 'm4a' }]);
        state.mediaRecorder.value.mimeType = mimeType;
        const file = recorder.recordedFile();
        expect(file.name).toBe('aufnahme.m4a');
        expect(file.type).toBe('audio/mp4');
        expect(await file.text()).toBe('firstlast');
    });

    it('keeps the original title, type and take ID across upload retries', async () => {
        const { recorder, stock, upload } = stoppedTake();
        const receipt = { id: 42, dictation_id: 'synthetic-dictation', recording_type: 'notiz' };
        upload.mockResolvedValueOnce({ id: 42 }).mockResolvedValueOnce(receipt);
        await expect(recorder.uploadRecordedAudio({ title: 'Original', recording_type: 'notiz' }))
            .rejects.toThrow('no_receipt');
        expect(stock.clearRecording).not.toHaveBeenCalled();
        await expect(recorder.uploadRecordedAudio({ title: 'Edited', recording_type: 'bericht' }))
            .resolves.toEqual(receipt);
        expect(stock.clearRecording).toHaveBeenCalledOnce();
        const [, title, metadata] = upload.mock.calls[0];
        expect(title).toBe('Original');
        expect(metadata).toEqual({ id: expect.any(String), clientUploadId: metadata.id, retry: false, recording_type: 'notiz' });
        expect(upload).toHaveBeenLastCalledWith(expect.any(File), title, { ...metadata, retry: true });
    });

    it('keeps an encrypted recovery until its retried upload has a receipt', async () => {
        const { recorder, upload } = stoppedTake();
        const file = new File(['recovered audio'], 'aufnahme.wav', { type: 'audio/wav' });
        const onSaved = vi.fn();
        recorder.restoreRecoveredFile({ file, onSaved });
        const take = { title: 'Wiederhergestellte Aufnahme', recording_type: 'bericht' };
        const receipt = { dictation_id: 'synthetic-dictation', recording_type: 'bericht' };
        upload.mockResolvedValueOnce({}).mockResolvedValueOnce(receipt);

        await expect(recorder.uploadRecordedAudio(take)).rejects.toThrow('no_receipt');
        expect(onSaved).not.toHaveBeenCalled();
        await expect(recorder.uploadRecordedAudio(take)).resolves.toEqual(receipt);
        expect(onSaved).toHaveBeenCalledOnce();
        const [, , metadata] = upload.mock.calls[0];
        expect(upload).toHaveBeenLastCalledWith(file, take.title, { ...metadata, retry: true });
    });

    it('keeps a new recording when the previous upload finishes', async () => {
        const { recorder, state, stock, upload } = stoppedTake();
        upload.mockResolvedValue({ id: 1 });
        const pending = recorder.uploadRecordedAudio({ title: 'Erste Aufnahme' });
        state.audioChunks.value = [];
        expect(await pending).toEqual({ id: 1 });
        expect(stock.clearRecording).not.toHaveBeenCalled();
    });

    it('retains an approved offline take as unsent until a retry returns a receipt', async () => {
        const drafts = { saveTake: vi.fn(async () => true), removeTake: vi.fn() };
        const { recorder, stock, upload } = stoppedTake(() => drafts);
        vi.stubGlobal('navigator', { onLine: false });
        upload.mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce({}).mockResolvedValueOnce({ id: 1 });

        const options = { useSpeechRecognition: false, clientUploadId: 'synthetic-upload' };
        const take = { title: 'Test', ...options };
        await expect(recorder.uploadRecordedAudio(take)).rejects.toThrow('offline_retained');
        const [binding, file, title] = drafts.saveTake.mock.calls[0];
        expect(await file.text()).toBe('firstlast');
        expect(title).toBe('Test');
        expect(drafts.removeTake).not.toHaveBeenCalled();
        expect(stock.clearRecording).not.toHaveBeenCalled();

        vi.stubGlobal('navigator', { onLine: true });
        const retry = { title: 'Geänderter Titel', useSpeechRecognition: true, clientUploadId: 'other-upload' };
        await expect(recorder.uploadRecordedAudio(retry)).rejects.toThrow('offline_retained');
        expect(drafts.removeTake).not.toHaveBeenCalled();
        expect(await recorder.uploadRecordedAudio(retry)).toEqual({ id: 1 });
        const firstOptions = { ...options, id: options.clientUploadId, retry: false };
        const retryOptions = { ...firstOptions, retry: true };
        expect(upload.mock.calls.map(([, sentTitle, sentOptions]) => [sentTitle, sentOptions])).toEqual([
            ['Test', firstOptions], ['Test', retryOptions], ['Test', retryOptions],
        ]);
        expect(drafts.removeTake).toHaveBeenCalledOnce();
        expect(drafts.removeTake).toHaveBeenCalledWith(binding);
        expect(stock.clearRecording).toHaveBeenCalledOnce();
    });

    it.each(['sitzung', 'patientengespraech', 'notiz'])('keeps a failed %s upload out of the managed report drafts', async (recordingType) => {
        const drafts = { saveTake: vi.fn(), removeTake: vi.fn() };
        const { recorder, stock, upload } = stoppedTake(() => drafts);
        vi.stubGlobal('navigator', { onLine: false });
        upload.mockRejectedValue(new Error('offline'));

        await expect(recorder.uploadRecordedAudio({ title: 'Test', recordingType })).rejects.toThrow('offline');
        expect(drafts.saveTake).not.toHaveBeenCalled();
        expect(stock.clearRecording).not.toHaveBeenCalled();
    });
});
