import { webcrypto } from 'node:crypto';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { createClinicRecorder, postClinicUpload, UPLOAD_PROGRESS } from '../../../static/js/clinic/recorder-phases-ui.js';

// Fake XMLHttpRequest: `respond(xhr)` runs on send and decides the outcome.
function fakeXhr(respond) {
    const sent = [];
    class FakeXhr {
        upload = {};
        headers = {};
        open(method, url) { Object.assign(this, { method, url }); }
        setRequestHeader(name, value) { this.headers[name] = value; }
        getResponseHeader() { return 'application/json'; }
        abort() { this.onabort(); }
        send(body) { sent.push(this); this.body = body; respond(this, sent.length); }
    }
    vi.stubGlobal('XMLHttpRequest', FakeXhr);
    return sent;
}

describe('clinic upload transport (PB-02)', () => {
    const csrf = () => vi.stubGlobal('window', { csrfManager: { refreshToken: vi.fn(async () => 'synthetic-csrf') } });

    it('forwards real upload events and resolves with the JSON receipt', async () => {
        csrf();
        const seen = [];
        const listen = (event) => seen.push([event.type, event.detail.loaded, event.detail.total]);
        for (const type of ['loadstart', 'progress', 'load']) UPLOAD_PROGRESS.addEventListener(type, listen);
        const sent = fakeXhr((xhr) => {
            xhr.upload.onloadstart({ type: 'loadstart', loaded: 0, total: 100, lengthComputable: true });
            xhr.upload.onprogress({ type: 'progress', loaded: 60, total: 100, lengthComputable: true });
            xhr.upload.onload({ type: 'load', loaded: 100, total: 100, lengthComputable: true });
            Object.assign(xhr, { status: 200, responseText: '{"dictation_id":"d-1"}', responseURL: 'https://synthetic.test/upload' });
            xhr.onload();
        });
        const body = new FormData();
        await expect(postClinicUpload(body, 1200)).resolves.toEqual({ dictation_id: 'd-1' });
        for (const type of ['loadstart', 'progress', 'load']) UPLOAD_PROGRESS.removeEventListener(type, listen);
        expect(seen).toEqual([['loadstart', 0, 100], ['progress', 60, 100], ['load', 100, 100]]);
        expect(sent).toHaveLength(1);
        expect(sent[0]).toMatchObject({ method: 'POST', url: '/upload', body, headers: { 'X-CSRFToken': 'synthetic-csrf' } });
        expect(sent[0].timeout).toBeGreaterThan(0);
    });

    it.each(['error', 'abort', 'timeout'])('rejects on %s instead of waiting for a receipt', async (event) => {
        csrf();
        fakeXhr((xhr) => xhr['on' + event]());
        await expect(postClinicUpload(new FormData(), 4)).rejects.toThrow('upload_failed');
    });

    it('does not send after cancellation and aborts an in-flight take', async () => {
        csrf();
        const sent = fakeXhr(() => {});
        const cancelled = new AbortController();
        cancelled.abort();
        await expect(postClinicUpload(new FormData(), 4, cancelled.signal)).rejects.toMatchObject({ name: 'AbortError' });
        expect(sent).toHaveLength(0);

        const active = new AbortController();
        const upload = postClinicUpload(new FormData(), 4, active.signal);
        await vi.waitFor(() => expect(sent).toHaveLength(1));
        const failure = expect(upload).rejects.toThrow('upload_failed');
        active.abort();
        await failure;
    });

    it('rejects HTTP errors and malformed receipts', async () => {
        csrf();
        fakeXhr((xhr) => { Object.assign(xhr, { status: 500, responseText: '{}' }); xhr.onload(); });
        await expect(postClinicUpload(new FormData(), 4)).rejects.toThrow('upload_failed');
        fakeXhr((xhr) => { Object.assign(xhr, { status: 202, responseText: '<html>nicht bestätigt</html>' }); xhr.onload(); });
        await expect(postClinicUpload(new FormData(), 4)).rejects.toThrow(SyntaxError);
    });

    it('passes the unreadable-file message to the caller', async () => {
        csrf();
        const error = 'Die Audiodatei ist möglicherweise beschädigt.';
        const code = 'audio_decode_failed';
        fakeXhr((xhr) => {
            Object.assign(xhr, { status: 400, responseText: JSON.stringify({ code, error }) });
            xhr.onload();
        });
        await expect(postClinicUpload(new FormData(), 4)).rejects.toMatchObject({ code, message: error });
    });

    it('sends byte count and SHA-256 for the exact uploaded take', async () => {
        csrf();
        vi.stubGlobal('crypto', webcrypto);
        const sent = fakeXhr((xhr) => {
            Object.assign(xhr, { status: 202, responseText: '{"dictation_id":"d-1"}' });
            xhr.onload();
        });
        const body = new FormData();
        body.set('clinic_take_id', 'take-1');
        body.set('file', new Blob(['abc']), 'take.webm');
        await expect(postClinicUpload(body, 3)).resolves.toEqual({ dictation_id: 'd-1' });
        expect(sent[0].body.get('total_bytes')).toBe('3');
        expect(sent[0].body.get('sha256')).toBe('ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad');
    });

    it('retries once with a fresh token after a retryable CSRF rejection', async () => {
        const refreshToken = vi.fn().mockResolvedValueOnce('stale-csrf').mockResolvedValueOnce('fresh-csrf');
        vi.stubGlobal('window', { csrfManager: { refreshToken } });
        const sent = fakeXhr((xhr, n) => {
            Object.assign(xhr, n === 1
                ? { status: 400, responseText: '{"csrf_retryable":true}' }
                : { status: 200, responseText: '{"dictation_id":"d-2"}' });
            xhr.onload();
        });
        await expect(postClinicUpload(new FormData(), 4)).resolves.toEqual({ dictation_id: 'd-2' });
        expect(sent.map((xhr) => xhr.headers['X-CSRFToken'])).toEqual(['stale-csrf', 'fresh-csrf']);
    });
});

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
        await expect(recorder.uploadRecordedAudio({ title: 'Original', recordingType: 'notiz', clientUploadId: 'first-take' }))
            .rejects.toThrow('no_receipt');
        expect(stock.clearRecording).not.toHaveBeenCalled();
        await expect(recorder.uploadRecordedAudio({ title: 'Edited', recordingType: 'bericht', clientUploadId: 'second-take' }))
            .resolves.toEqual(receipt);
        expect(stock.clearRecording).toHaveBeenCalledOnce();
        const [, title, metadata] = upload.mock.calls[0];
        expect(title).toBe('Original');
        expect(metadata).toEqual({ id: 'first-take', retry: false, clientUploadId: 'first-take', recordingType: 'notiz' });
        expect(upload).toHaveBeenLastCalledWith(expect.any(File), title, { ...metadata, retry: true });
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

    it('checks the original receipt when retrying an unchanged recovered take', async () => {
        const { recorder, upload } = stoppedTake();
        const file = new File(['synthetic'], 'take.webm', { type: 'audio/webm' });
        const onSaved = vi.fn();
        recorder.restoreRecoveredFile({ file, title: 'Test', clientUploadId: 'stored-id', useSpeechRecognition: false, onSaved });
        const receipt = { id: 42, dictation_id: 'synthetic-dictation', recording_type: 'bericht' };
        upload.mockResolvedValue(receipt);
        await expect(recorder.uploadRecordedAudio({ title: 'Test', recordingType: 'bericht', clientUploadId: 'new-id' }))
            .resolves.toBe(receipt);
        expect(upload).toHaveBeenCalledWith(file, 'Test', {
            id: 'stored-id', clientUploadId: 'stored-id', retry: true, recordingType: 'bericht', useSpeechRecognition: false,
        });
        expect(onSaved).toHaveBeenCalledOnce();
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
