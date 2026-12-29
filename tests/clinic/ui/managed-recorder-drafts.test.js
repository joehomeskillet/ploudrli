import { afterEach, describe, expect, it, vi } from 'vitest';
import { createManagedRecorderDrafts } from '../../../static/js/clinic/managed-recorder-drafts.js';
import { createClinicRecorder } from '../../../static/js/clinic/recorder-phases-ui.js';

// Smallest IndexedDB, lock and FileReader stand-ins the managed draft store touches.
function stubBrowser({ failDraftWrites = false, failDraftDeletes = false } = {}) {
    const rows = new Map();
    const store = (done, abort) => {
        const op = (result) => { queueMicrotask(done); return { result }; };
        const failed = () => { queueMicrotask(abort); return {}; };
        return {
            get: (key) => op(rows.get(key)),
            put: (value, key) => failDraftWrites ? failed() : op(rows.set(key, value) && key),
            add: (value, key) => op(rows.set(key, value) && key),
            delete: (key) => failDraftDeletes ? failed() : op(rows.delete(key)),
            getAllKeys: ({ low, high }) => op([...rows.keys()].filter((key) => key >= low && key <= high)),
        };
    };
    const db = {
        transaction() {
            const transaction = {
                error: new DOMException('IndexedDB operation failed', 'UnknownError'),
                objectStore: () => store(() => transaction.oncomplete(), () => transaction.onabort()),
            };
            return transaction;
        },
        close() {},
    };
    vi.stubGlobal('indexedDB', { open() {
        const request = { result: db };
        queueMicrotask(() => request.onsuccess());
        return request;
    } });
    vi.stubGlobal('IDBKeyRange', { bound: (low, high) => ({ low, high }) });
    vi.stubGlobal('navigator', { onLine: true, locks: { request: async (_name, run) => run() } });
    vi.stubGlobal('FileReader', class {
        readAsDataURL(file) {
            file.arrayBuffer().then((bytes) => {
                this.result = 'data:;base64,' + btoa(String.fromCharCode(...new Uint8Array(bytes)));
                this.onload();
            });
        }
    });
}

afterEach(() => vi.unstubAllGlobals());

describe('managed recorder drafts after a confirmed upload retry', () => {
    it.each([
        ['a stored copy', 100000, 1, 0, {}],
        ['a copy over quota', 10, 0, 1, {}],
        ['a RAM copy when IndexedDB rejects both writing and deleting', 100000, 0, 1,
            { failDraftWrites: true, failDraftDeletes: true }],
    ])(
        'clears %s without reporting a loss', async (_name, quota, stored, unsaved, browser) => {
            stubBrowser(browser);
            const client = { request: async () => ({ outcome: 'ok', grantExpiresAt: Math.floor(Date.now() / 1000) + 600,
                data: { available: true, version: 1, account_version: 'av1', browser_id: 'b1',
                    quota_bytes: quota, key_policy: 'encrypted_user_unlock' } }) };
            const drafts = await createManagedRecorderDrafts({ client, userId: 'u1' });
            const { state } = drafts.controller;
            state.passphrase = 'correct horse battery';
            expect(await drafts.controller.unlock(() => drafts.getWrapped())).toBe(true);
            const upload = vi.fn().mockRejectedValueOnce(new TypeError('offline')).mockResolvedValueOnce({ id: 1 });
            const capture = {
                audioChunks: { value: [new Blob(['synthetic'])] }, audioBlobURL: { value: 'blob:synthetic' },
                mediaRecorder: { value: { mimeType: 'audio/webm' } },
            };
            const recorder = createClinicRecorder({ clearRecording: vi.fn() }, capture, upload, () => drafts);

            await expect(recorder.uploadRecordedAudio({ title: 'Test' })).rejects.toThrow();
            expect([state.drafts.length, state.unsaved]).toEqual([stored, unsaved]);
            expect(await recorder.uploadRecordedAudio({ title: 'Test' })).toEqual({ id: 1 });
            expect([state.drafts.length, state.unsaved]).toEqual([0, 0]);
            expect(state.notice).not.toMatch(/Nicht lokal gespeichert/);
            await drafts.controller.refresh();
            expect([state.drafts.length, state.unsaved, state.lost]).toEqual([0, 0, 0]);
            drafts.dispose();
        });
});
