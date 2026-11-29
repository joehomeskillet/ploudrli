/**
 * Browser persistence gate for recording recovery and failed uploads.
 *
 * #app must carry data-clinic-persistent-audio="True" to allow local audio
 * storage or automatic downloads. A missing or different value denies access.
 *
 * The policy is read on every call (never cached), so a changed page state is
 * honoured and a stale allow cannot outlive its source.
 */

export const NOT_STORED_MESSAGE =
    'Der Upload ist fehlgeschlagen. Die Aufnahme wird nicht lokal gespeichert. Bitte erneut aufnehmen.';

function appDataset() {
    try {
        return (typeof document !== 'undefined' && document.getElementById('app')?.dataset) || {};
    } catch (_) {
        return {};
    }
}

/** True when the browser has permission to keep audio locally. */
export function persistenceAllowed() {
    return appDataset().clinicPersistentAudio === 'True';
}

/** True when local persistence is denied. */
export function persistenceDenied() {
    return !persistenceAllowed();
}

/** How a failed in-progress recording upload is handled: 'notice' (memory only) or 'store' (approved recovery). */
export function failedRecordingHandling() {
    return persistenceDenied() ? 'notice' : 'store';
}

// What a denied call resolves to; keys are the persistence functions.
const RECORDING_DENIED = {
    initDB: () => null,
    startRecordingSession: () => null,
    saveChunk: () => undefined,
    updateRecordingMetadata: () => undefined,
    pruneOldChunks: () => undefined,
    checkForRecoverableRecording: () => null,
    recoverRecording: () => null,
    clearRecordingSessionIfStartedAt: () => undefined,
    clearRecordingSession: () => undefined,
    getDatabaseSize: () => 0,
};

const FAILED_DENIED = {
    initDB: () => null,
    storeFailedUpload: () => { throw new Error('PERSISTENCE_DENIED'); },
    getFailedUploads: () => [],
    getFailedUpload: () => null,
    updateRetryCount: () => undefined,
    deleteFailedUpload: () => undefined,
    clearAllFailedUploads: () => undefined,
    getFailedUploadCount: () => 0,
};

function gate(module, denied) {
    const wrapped = { ...module };
    for (const [name, fallback] of Object.entries(denied)) {
        const real = module[name];
        if (typeof real !== 'function') continue;
        wrapped[name] = (...args) => {
            if (persistenceAllowed()) return real(...args);
            try {
                return Promise.resolve(fallback());
            } catch (e) {
                return Promise.reject(e);
            }
        };
    }
    return wrapped;
}

/** Same API as db/recording-persistence.js; touches IndexedDB only when allowed. */
export const gateRecordingDB = (module) => gate(module, RECORDING_DENIED);

/** Same API as db/failed-uploads.js; touches IndexedDB only when allowed. */
export const gateFailedUploads = (module) => ({
    ...gate(module, FAILED_DENIED),
    triggerLocalDownload: (...args) => persistenceAllowed() && module.triggerLocalDownload(...args),
});
