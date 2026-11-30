/**
 * Tests for the local-download safety-net helper (issue #297).
 *
 * triggerLocalDownload is the last-resort fallback when both the upload and
 * IndexedDB persistence fail. It builds a blob URL, attaches an anchor,
 * synthesises a click, and revokes the URL afterwards. We mock the DOM
 * and URL APIs to verify the call shape.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { readFileSync } from 'node:fs';
import { triggerLocalDownload } from './failed-uploads.js';

describe('triggerLocalDownload', () => {
    let originalDocument;
    let originalURL;
    let createObjectURL;
    let revokeObjectURL;
    let appendChild;
    let removeChild;
    let click;
    let anchor;

    beforeEach(() => {
        createObjectURL = vi.fn(() => 'blob:test-url');
        revokeObjectURL = vi.fn();
        click = vi.fn();
        appendChild = vi.fn();
        removeChild = vi.fn();
        anchor = {
            click,
            style: {},
            set href(val) { this._href = val; },
            get href() { return this._href; },
            set download(val) { this._download = val; },
            get download() { return this._download; },
        };
        originalURL = global.URL;
        originalDocument = global.document;
        global.URL = { createObjectURL, revokeObjectURL };
        global.document = {
            createElement: vi.fn(() => anchor),
            body: { appendChild, removeChild },
        };
    });

    afterEach(() => {
        global.URL = originalURL;
        global.document = originalDocument;
    });

    it('returns false for falsy file', () => {
        expect(triggerLocalDownload(null, 'a.webm')).toBe(false);
        expect(triggerLocalDownload(undefined, 'a.webm')).toBe(false);
    });

    it('returns false for zero-size blob', () => {
        expect(triggerLocalDownload({ size: 0 }, 'a.webm')).toBe(false);
        expect(createObjectURL).not.toHaveBeenCalled();
    });

    it('synthesises a click on an anchor for a non-empty blob', () => {
        const fakeFile = { name: 'recording.webm', size: 1024, type: 'audio/webm' };
        const result = triggerLocalDownload(fakeFile, 'recording.webm');
        expect(result).toBe(true);
        expect(createObjectURL).toHaveBeenCalledWith(fakeFile);
        expect(global.document.createElement).toHaveBeenCalledWith('a');
        expect(anchor.href).toBe('blob:test-url');
        expect(anchor.download).toBe('recording.webm');
        expect(click).toHaveBeenCalledOnce();
        expect(appendChild).toHaveBeenCalledWith(anchor);
        expect(removeChild).toHaveBeenCalledWith(anchor);
    });

    it('falls back to a generated name when none is supplied', () => {
        const fakeFile = { size: 100 };
        triggerLocalDownload(fakeFile);
        expect(anchor.download).toMatch(/^speakr-recording-\d+\.webm$/);
    });

    it('returns false when DOM access throws', () => {
        global.URL.createObjectURL = vi.fn(() => { throw new Error('boom'); });
        const result = triggerLocalDownload({ size: 1 }, 'x.webm');
        expect(result).toBe(false);
    });
});

/**
 * Regression tests for the IndexedDB transaction-lifetime bug (TransactionInactiveError).
 *
 * IndexedDB auto-commits ("finishes") a transaction once control returns to the
 * event loop with no request pending against it. So `await`-ing a non-IndexedDB
 * promise (e.g. File.arrayBuffer(), or a nested helper that opens its own
 * transaction) between `db.transaction(...)` and the first request kills the
 * transaction; a request chained from an earlier request's onsuccess, however,
 * keeps it alive. The mock below models both: it commits only on a microtask
 * checkpoint that finds no request pending, and add()/put()/get() throw if used
 * after that, exactly like a real browser.
 */
describe('IndexedDB transaction lifetime', () => {
    let originalIndexedDB;
    let store;
    let storeFailedUpload;
    let updateRetryCount;

    const inactiveError = (op) => new DOMException(
        `Failed to execute '${op}' on 'IDBObjectStore': The transaction has finished.`,
        'TransactionInactiveError'
    );

    // Build a mock that mirrors real auto-commit semantics: a transaction stays
    // active while a request is outstanding, and commits on the first microtask
    // checkpoint where none is.
    const makeMockDB = () => {
        store = new Map();
        let nextId = 1;

        const db = {
            transaction() {
                const tx = { _active: true, _pending: 0 };
                // Commit if the turn yields with nothing pending against the tx.
                const scheduleCommitCheck = () => queueMicrotask(() => {
                    if (tx._pending === 0) tx._active = false;
                });
                scheduleCommitCheck();

                const makeRequest = (opName, op) => {
                    if (!tx._active) throw inactiveError(opName);
                    tx._pending++;
                    const request = {};
                    queueMicrotask(() => {
                        try {
                            request.result = op();
                            request.onsuccess?.();
                        } catch (err) {
                            request.error = err;
                            request.onerror?.();
                        } finally {
                            tx._pending--;
                            scheduleCommitCheck();
                        }
                    });
                    return request;
                };

                const objectStore = {
                    add: (value) => makeRequest('add', () => {
                        const id = nextId++;
                        store.set(id, { ...value, id });
                        return id;
                    }),
                    put: (value) => makeRequest('put', () => {
                        store.set(value.id, { ...value });
                        return value.id;
                    }),
                    get: (id) => makeRequest('get', () => store.get(id)),
                };
                tx.objectStore = () => objectStore;
                return tx;
            },
            objectStoreNames: { contains: () => true },
        };
        return db;
    };

    beforeEach(async () => {
        // Reset the module so its cached dbInstance does not leak between tests;
        // re-import after wiring the fresh indexedDB mock so initDB() opens it.
        vi.resetModules();
        originalIndexedDB = global.indexedDB;
        const db = makeMockDB();
        global.indexedDB = {
            open: vi.fn(() => {
                const request = {};
                queueMicrotask(() => {
                    request.result = db;
                    request.onsuccess?.();
                });
                return request;
            }),
        };
        ({ storeFailedUpload, updateRetryCount } = await import('./failed-uploads.js'));
    });

    afterEach(() => {
        global.indexedDB = originalIndexedDB;
    });

    it('storeFailedUpload persists a record when the file must be read to an ArrayBuffer', async () => {
        const file = {
            name: 'recording.webm',
            size: 2048,
            type: 'audio/webm',
            arrayBuffer: async () => new ArrayBuffer(8),
        };

        const id = await storeFailedUpload({
            file,
            clientId: 'client-123',
            notes: 'n',
            tags: ['t'],
            asrOptions: {},
            error: '413 Payload Too Large',
        });

        expect(id).toBeTruthy();
        const stored = store.get(id);
        expect(stored.fileName).toBe('recording.webm');
        expect(stored.fileData).toBeInstanceOf(ArrayBuffer);
        expect(stored.lastError).toBe('413 Payload Too Large');
    });

    it('updateRetryCount reads and writes in one transaction without a finished transaction', async () => {
        // Seed a record first.
        const file = {
            name: 'r.webm', size: 10, type: 'audio/webm',
            arrayBuffer: async () => new ArrayBuffer(4),
        };
        const id = await storeFailedUpload({ file, clientId: 'c' });

        await expect(updateRetryCount(id, 2, 'still failing')).resolves.not.toThrow();
        const updated = store.get(id);
        expect(updated.retryCount).toBe(2);
        expect(updated.lastError).toBe('still failing');
    });

    it('updateRetryCount resolves without writing when the id is absent', async () => {
        await expect(updateRetryCount(999, 1, 'nope')).resolves.not.toThrow();
        expect(store.has(999)).toBe(false);
    });
});

/**
 * SA-49: browser storage written before the Ploudrli rename. A browser
 * upgraded from an earlier release holds failed uploads and an unfinished
 * recording under the old IndexedDB names. On a managed profile (the page
 * allows local audio) they are found again through the persistence gate; on
 * a BYOD profile the gate never opens IndexedDB, so nothing migrates in.
 */
describe('browser storage from before the Ploudrli rename (SA-49)', () => {
    let opened;
    let originalIndexedDB;
    let originalDocument;

    // What an earlier release left in the browser (synthetic).
    const legacy = () => ({
        SpeakrFailedUploads: {
            failedUploads: new Map([[7, {
                id: 7, fileName: 'synthetisch-diktat.webm', fileData: new ArrayBuffer(4),
                mimeType: 'audio/webm', retryCount: 1,
            }]]),
        },
        SpeakrRecordings: {
            activeRecording: new Map([['current', {
                id: 'current', startTime: '2026-11-01T08:00:00.000Z', mimeType: 'audio/webm', duration: 12,
                chunks: [{ index: 0, data: new ArrayBuffer(3), size: 3 }, { index: 1, data: new ArrayBuffer(2), size: 2 }],
            }]]),
        },
    });

    const request = (op) => {
        const req = {};
        queueMicrotask(() => {
            try { req.result = op(); req.onsuccess?.(); } catch (err) { req.error = err; req.onerror?.(); }
        });
        return req;
    };

    // A database under any other name is empty, as a renamed one would be.
    const fakeIndexedDB = (databases) => ({
        open: vi.fn((name, version) => {
            opened.push([name, version]);
            const stores = databases[name] || {};
            return request(() => ({
                objectStoreNames: { contains: (s) => s in stores },
                transaction: () => ({
                    objectStore: (s) => {
                        const map = stores[s] || new Map();
                        return {
                            getAll: () => request(() => [...map.values()]),
                            get: (key) => request(() => map.get(key)),
                            count: () => request(() => map.size),
                        };
                    },
                }),
            }));
        }),
    });

    const page = (persistentAudio) => ({
        getElementById: (id) => (id === 'app'
            ? { dataset: persistentAudio ? { clinicPersistentAudio: 'True' } : {} }
            : null),
    });

    const load = async (persistentAudio) => {
        vi.resetModules();
        global.document = page(persistentAudio);
        global.indexedDB = fakeIndexedDB(legacy());
        const { gateFailedUploads, gateRecordingDB } = await import('../../clinic/persistence-gate.js');
        return {
            uploads: gateFailedUploads(await import('./failed-uploads.js')),
            recordings: gateRecordingDB(await import('./recording-persistence.js')),
        };
    };

    beforeEach(() => {
        opened = [];
        originalIndexedDB = global.indexedDB;
        originalDocument = global.document;
    });

    afterEach(() => {
        global.indexedDB = originalIndexedDB;
        global.document = originalDocument;
    });

    it('a managed profile finds the failed uploads of an earlier release', async () => {
        const { uploads } = await load(true);
        const found = await uploads.getFailedUploads();
        expect(found.map((u) => u.fileName)).toEqual(['synthetisch-diktat.webm']);
        expect(await uploads.getFailedUploadCount()).toBe(1);
        expect(opened).toContainEqual(['SpeakrFailedUploads', 1]);
    });

    it('a managed profile recovers the unfinished recording of an earlier release', async () => {
        const { recordings } = await load(true);
        const pending = await recordings.checkForRecoverableRecording();
        expect(pending.totalSize).toBe(5);
        expect(pending.duration).toBe(12);
        const recovered = await recordings.recoverRecording();
        expect(recovered.chunks).toHaveLength(2);
        expect(recovered.metadata.startTime).toBe('2026-11-01T08:00:00.000Z');
        expect(opened).toContainEqual(['SpeakrRecordings', 1]);
    });

    it('a BYOD profile never opens the old stores and gains no local copy', async () => {
        const { uploads, recordings } = await load(false);
        expect(await uploads.getFailedUploads()).toEqual([]);
        expect(await uploads.getFailedUploadCount()).toBe(0);
        expect(await recordings.checkForRecoverableRecording()).toBeNull();
        expect(await recordings.recoverRecording()).toBeNull();
        await expect(uploads.storeFailedUpload({ file: { name: 'x.webm', size: 1 } }))
            .rejects.toThrow('PERSISTENCE_DENIED');
        expect(uploads.triggerLocalDownload({ size: 1 }, 'x.webm')).toBe(false);
        expect(opened).toEqual([]);
    });

    it('the sign-out wipe clears the same stores and keys the modules use', () => {
        const src = (rel) => readFileSync(new URL(rel, import.meta.url), 'utf-8');
        const worker = src('../../service-worker-client.js');
        expect(src('./failed-uploads.js')).toContain("const DB_NAME = 'SpeakrFailedUploads';");
        expect(src('./recording-persistence.js')).toContain("const DB_NAME = 'SpeakrRecordings';");
        expect(worker).toContain("['SpeakrRecordings', 'activeRecording'], ['SpeakrFailedUploads', 'failedUploads']");
        expect(src('./sliced-file-upload.js')).toContain("const RESUME_KEY = 'speakr.slicedUploads';");
        expect(worker).toContain("const SLICED_UPLOADS_KEY = 'speakr.slicedUploads';");
        expect(src('./server-recording-sessions.js')).toContain("const PENDING_KEY = 'speakr.serverRecordingSession';");
    });
});

describe('storeFailedUpload structured-clone safety (Proxy metadata)', () => {
    // A mock whose add() runs structuredClone(value) first — exactly what a real
    // browser does. The previous mocks skipped this, which is why the
    // "Proxy object could not be cloned" DataCloneError slipped through: tags /
    // asrOptions arrive as Vue reactive proxies and IndexedDB rejects them.
    let store;
    let originalIndexedDB;
    let storeFailedUpload;

    beforeEach(async () => {
        vi.resetModules();
        store = new Map();
        let nextId = 1;
        const makeRequest = (op) => {
            const request = {};
            queueMicrotask(() => {
                try { request.result = op(); request.onsuccess?.(); }
                catch (err) { request.error = err; request.onerror?.(); }
            });
            return request;
        };
        const db = {
            transaction() {
                const objectStore = {
                    add: (value) => makeRequest(() => {
                        // Throws DataCloneError on a Proxy, like a real engine.
                        const cloned = structuredClone(value);
                        const id = nextId++;
                        store.set(id, { ...cloned, id });
                        return id;
                    }),
                };
                return { objectStore: () => objectStore };
            },
            objectStoreNames: { contains: () => true },
        };
        originalIndexedDB = global.indexedDB;
        global.indexedDB = {
            open: vi.fn(() => {
                const request = {};
                queueMicrotask(() => { request.result = db; request.onsuccess?.(); });
                return request;
            }),
        };
        ({ storeFailedUpload } = await import('./failed-uploads.js'));
    });

    afterEach(() => { global.indexedDB = originalIndexedDB; });

    it('persists even when tags/asrOptions are reactive proxies', async () => {
        const file = {
            name: 'r.webm', size: 8, type: 'audio/webm',
            arrayBuffer: async () => new ArrayBuffer(8),
        };
        // Simulate Vue reactive() state: a Proxy that structuredClone rejects.
        const reactiveTags = new Proxy([{ id: 1, name: 'Work' }], {});
        const reactiveAsr = new Proxy({ language: 'en', diarize: true }, {});

        const id = await storeFailedUpload({
            file, clientId: 'c', tags: reactiveTags, asrOptions: reactiveAsr,
        });

        expect(id).toBeTruthy();
        const stored = store.get(id);
        expect(stored.tags).toEqual([{ id: 1, name: 'Work' }]);
        expect(stored.asrOptions).toEqual({ language: 'en', diarize: true });
    });
});
