/**
 * Composed clinic recording view, "Neue Aufnahme" (V8 P04, PAR-REC-001, PAR-REC-002).
 *
 * One Vue view over recorder-phases-ui (prepare, record, pause, review, upload)
 * plus the file upload path. The recorder itself is injected (the existing
 * recorder composable) and nothing from recorder-phases-ui is re-implemented.
 *
 * Rules applied:
 *   - The author is the logged-in user. A server check confirms a route before capture.
 *   - Audio and title stay in memory. The recorder reports if a managed
 *     staging browser retained an encrypted copy after a failed upload.
 *   - A dictation counts as created only when the upload resolves with a server
 *     receipt (an object carrying an id). The microphone receipt displays the
 *     generated timestamp title and duration. It does not display patient data.
 *   - Leaving the view (dispose) discards an unsent recording; an upload in
 *     flight is not cancelled and its late result is ignored.
 *
 * Exports:
 *   RecordingView  Vue options; props client, currentUser, recorder, uploadFile,
 *                  player?, vue?, authorized?; emits `open` ({ dictationId }) and
 *                  `worklist`.
 *   registerRecordingView(app)  app.component('clinic-recording-view', ...).
 *   createRecordingViewController(options)  the controller behind the view.
 *
 * Injected `uploadFile(file, title, options)` resolves with the server receipt (id or
 * dictation_id); it is supplied by the mount package together with the recorder.
 */

import { isControlTarget, isTypingTarget } from '../modules/utils/keyboard-shortcuts.js';
import { dispatchBinding, scopedKeyEvent, useKeyBindings } from './key-bindings-ui.js';
import { createHandmicView } from './handmic-webhid.js';
import { DictationProtectionComponent } from './dictation-protection-ui.js';
import {
    createRecorderPhases, formatRecordingDuration, hasUploadReceipt, isTitleEditable, LABELS, receiptDictationId, UPLOAD_PROGRESS,
} from './recorder-phases-ui.js';
import { createRecordLevelController, RECORD_LEVEL_TEMPLATE } from './record-level-ui.js';
import { createPedalController } from './pedal-ui.js';
import { CATEGORIES, RequiredCategories } from './categories-ui.js';
import { PRIORITY_OPTIONS } from './dictation-properties-ui.js';
import { surfaceFor } from './tokens.js';
import { CorrectionView } from './compose-correction.js';
import { SessionTransportNotice } from './compose-settings.js';
import { continueSavedRecording } from './recorder-only.js';

function microphoneChoices(microphone) {
    return (microphone?.inputs || []).filter(({ deviceId }) => deviceId && deviceId !== 'default')
        .map(({ deviceId, label }, index) => ({ deviceId, label: label || `Mikrofon ${index + 1}` }));
}

export { receiptDictationId };
export const COMPOSE_RECORDING_VERSION = 1;

const TOUCH = 'min-height: 2.75rem; min-block-size: max(2.75rem, 48px)';
const LINK = `${TOUCH}; display: inline-flex; align-items: center; text-decoration: underline`;
const MICROPHONE_ICON = 'M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z M5 10v2a7 7 0 0 0 14 0v-2 M12 19v3 M8 22h8';
const DRAFT_EDIT_ACTION = { title: 'rename', notes: 'rename', priority: 'priority', deadline_date: 'priority' };
const UPLOAD_STALL_MS = 10_000;

export const TEXT = Object.freeze({
    title: 'Neue Aufnahme',
    author: 'Diktiert von',
    modes: 'Quelle',
    modeRecord: 'Aufnehmen',
    modeFile: 'Datei hochladen',
    dictationTitle: 'Titel',
    file: 'Audiodatei',
    fileSelected: 'Ausgewählte Datei',
    fileInvalid: 'Bitte eine nicht leere Audiodatei wählen.',
    localFileHint: 'Nur auf einem freigegebenen Gerät speichern. Die Datei ist nicht verschlüsselt.',
    localSaveStarted: 'Dateispeicherung im Browser gestartet. Prüfen Sie, ob die Datei gespeichert wurde.',
    localSaveFailed: 'Die Dateispeicherung konnte nicht gestartet werden.',
    localOpened: 'Datei geöffnet. Sie können sie anhören und bei Verbindung senden.',
    localOpenFailed: 'Die Datei konnte nicht geöffnet werden.',
    localDenied: 'Dateien auf diesem Gerät zu speichern oder hier zu öffnen ist nicht freigegeben.',
    upload: LABELS.send,
    uploading: LABELS.sending,
    sendingBytes: 'Wird gesendet …',
    awaitingReceipt: 'Empfang wird bestätigt …',
    slowUpload: 'Die Verbindung ist langsam. Es geht weiter – Sie müssen nichts tun.',
    recordingControls: 'Aufnahmesteuerung',
    pairHandmic: 'Handmikrofon koppeln',
    startFailed: 'Prüfen Sie Ihr Mikrofon oder wählen Sie „oder Datei hochladen“.',
    noCaptureFormat: 'Dieser Browser kann hier keine Aufnahme starten. Sie können eine Audiodatei hochladen.',
    microphoneDenied: 'Erlauben Sie den Mikrofonzugriff in den Website-Einstellungen Ihres Browsers und starten Sie die Aufnahme erneut.',
    routingPending: 'Zugang zum Schreibdienst wird geprüft …',
    routingMissing: 'Der Schreibdienst ist für Ihr Konto nicht eingerichtet. Bitte wenden Sie sich an die Verwaltung.',
    routingError: 'Der Zugang zum Schreibdienst konnte nicht geprüft werden. Bitte laden Sie die Seite neu.',
    recordFailed: 'Speichern nicht bestätigt. Das Diktat wurde nicht gesendet. Die Aufnahme wird nicht lokal gespeichert.',
    recordRetry: 'Speichern nicht bestätigt. Das Diktat wurde nicht gesendet. Sie können es erneut versuchen.',
    recordRetained: 'Die Aufnahme liegt verschlüsselt unter „Offline und Wiederherstellung“. Der Server hat den Entwurf nicht bestätigt.',
    takeNotConfirmed: 'Senden fehlgeschlagen. Die Aufnahme ist weiterhin in diesem Browser verfügbar.',
    takeSendUnconfirmed: 'Aufnahme gespeichert. Einreichung nicht bestätigt.',
    retryPending: 'Sie müssen nichts tun – es wird automatisch erneut gesendet.',
    fileFailed: 'Speichern nicht bestätigt. Das Diktat wurde nicht gesendet. Die Audiodatei wird nicht lokal gespeichert.',
    draftSaveUnconfirmed: 'Speichern nicht bestätigt. Die Aufnahme ist weiterhin in diesem Browser verfügbar.',
    sent: 'Gespeichert. Noch nicht eingereicht.',
    privateSaved: 'Gespeichert – nur für Sie sichtbar',
    privateSaving: 'Aufnahme wird gespeichert …',
    privateSaveFailed: 'Das Speichern wurde nicht bestätigt. Bitte versuchen Sie es erneut.',
    submit: 'Einreichen',
    retrySave: 'Erneut sichern',
    submitting: 'Diktat wird eingereicht …',
    checkingTarget: 'Das vorgesehene Ziel wird geladen …',
    targetUnavailable: 'Die Vorgabe ist nicht verfügbar.',
    previewFailed: 'Das vorgesehene Ziel konnte nicht geladen werden. Bitte erneut versuchen.',
    submitted: 'Eingereicht.',
    localVisibility: 'Noch nicht gesendet. Die Aufnahme ist nur auf diesem Gerät.',
    submittedVisibility: 'Bestätigte Zugriffe beim Versandziel',
    audienceUnknown: 'Wer Ton und Text sehen kann, konnte nicht bestätigt werden.',
    submitUnknown: 'Einreichung nicht bestätigt. Bitte erneut versuchen.',
    recognition: 'Spracherkennung',
    recognitionOn: 'ein',
    recognitionOff: 'aus',
    categoriesLoading: 'Pflichtkategorien werden geladen …',
    categoriesFailed: 'Pflichtkategorien konnten nicht geladen werden. Bitte versuchen Sie es erneut.',
    categoriesChanged: 'Die Pflichtkategorien wurden geändert. Bitte prüfen Sie Ihre Auswahl.',
    created: 'Erstelltes Diktat',
    toWorklist: 'Zur Arbeitsliste',
    open: 'Diktat öffnen',
    another: 'Weitere Aufnahme',
    discardFailed: 'Die Aufnahme konnte nicht verworfen werden.',
    denied: 'Keine Berechtigung für diese Aktion.',
    eyebrow: 'Aufnahmen',
    subline: 'Titel festlegen, anschliessend die Aufnahme im Browser starten oder eine Audiodatei hochladen.',
    info: 'Aufnahmeinformationen',
    authorHint: 'Angemeldete Person. Sie kann hier nicht geändert werden.',
    titleHint: 'Ein Titel ist erforderlich, bevor die Aufnahme startet.',
    storageNote: '„Entwurf sichern“ speichert die Aufnahme auf dem Server. Mit „Einreichen“ geben Sie sie an den Schreibdienst weiter.',
    state: 'Stand',
    noValue: '–',
    cancel: 'Abbrechen',
    vox: 'Stimmsteuerung',
    voxOff: 'Aus: Sprachpausen bleiben erhalten.',
    voxNext: 'Ein ab der nächsten Aufnahme.',
    voxActive: 'Diese Aufnahme wird stimmgesteuert.',
    voxActiveNextOff: 'Diese Aufnahme bleibt stimmgesteuert. Ab der nächsten Aufnahme aus.',
});

/** Short phase caption next to the recording controls; the live region carries the full message. */
export const PHASE_CAPTIONS = Object.freeze({
    title: 'Titel eingeben',
    ready: 'Bereit zur Aufnahme',
    recording: 'Aufnahme läuft',
    paused: 'Pausiert',
    review: 'Aufnahme beendet · Entwurf noch nicht gesichert',
    sending: LABELS.sending,
    sent: LABELS.sent,
    failed: 'Speicherung nicht bestätigt',
    idle: 'Keine Datei gewählt',
    selected: 'Datei gewählt',
    submitting: TEXT.submitting,
    submitted: TEXT.submitted,
    notDraft: 'Kein neuer Entwurf',
});

/** Inline SVG paths (24x24, filled with currentColor) of the recorder icon buttons. Shared with the live page. */
export const ICON_PATHS = Object.freeze({
    start: 'M12 5a7 7 0 1 0 0 14a7 7 0 0 0 0-14z',
    pause: 'M7 5h3v14H7z M14 5h3v14h-3z',
    resume: 'M8 5l11 7-11 7z',
    play: 'M3 9h4l5-4v14l-5-4H3z M16 8a6 6 0 0 1 0 8l-1-1a5 5 0 0 0 0-6z M19 5a10 10 0 0 1 0 14l-1-1a9 9 0 0 0 0-12z',
    stop: 'M6 6h12v12H6z',
    rewind: 'M6 5h2v14H6z M20 5v14L9 12z',
});

export const RECORDING_TYPES = Object.freeze([
    Object.freeze({ id: 'sitzung', label: 'Sitzung', description: 'mehrere Personen', hint: '' }),
    Object.freeze({
        id: 'patientengespraech', label: 'Patientengespräch', description: 'meist 2 Personen',
        hint: 'Bitte informieren Sie die Patientin oder den Patienten und holen Sie das Einverständnis ein.',
    }),
    Object.freeze({ id: 'bericht', label: 'Bericht', description: 'Sie diktieren allein', hint: '' }),
    Object.freeze({
        id: 'notiz', label: 'Persönliche Notizen', description: 'nur für Sie',
        hint: 'Nur für Sie sichtbar. Bitte keine Patientendaten.',
    }),
]);

const REPORT = 'bericht';
const validType = (type) => RECORDING_TYPES.some(({ id }) => id === type);

export const MODES = Object.freeze(['record', 'file']);
export const FILE_PHASES = Object.freeze(['idle', 'selected', 'sending', 'sent', 'failed']);

const AUDIO_EXTENSION = /\.(wav|mp3|m4a|aac|ogg|oga|opus|flac|webm|wma|ds2|dss)$/i;

/** A non-empty file that is an audio MIME type or has a known audio extension. */
export function isAudioFile(file) {
    if (!file || typeof file !== 'object') return false;
    if (!(Number(file.size) > 0)) return false;
    const type = typeof file.type === 'string' ? file.type : '';
    return type.startsWith('audio/') || AUDIO_EXTENSION.test(String(file.name || ''));
}

const SEND_REFUSALS = Object.freeze({
    AUDIO_REQUIRED: 'Für diesen Entwurf liegt keine gültige Audiofassung vor.',
    NOT_DRAFT: 'Das Diktat ist kein neuer Entwurf mehr. Bitte den aktuellen Stand öffnen.',
    NO_STAFF_POOL: 'Das Diktat wurde nicht gesendet. Es ist kein Schreibdienst zugeordnet.',
    STALE_VERSION: 'Der Entwurf oder die Vorgabe wurde geändert. Bitte das Ziel erneut prüfen.',
    RECIPIENT_NOT_ELIGIBLE: 'Das gewählte Ziel ist nicht mehr verfügbar. Bitte das Ziel erneut prüfen.',
    CHOICE_DISABLED: 'Die erlaubten Ziele haben sich geändert. Bitte das Ziel erneut prüfen.',
    PERSON_NOT_ALLOWED: 'Die erlaubten Ziele haben sich geändert. Bitte das Ziel erneut prüfen.',
});

const CATEGORY_REFUSALS = ['missing_category', 'invalid_category', 'unknown_category_set', 'stale_version'];

function displayName(user) {
    const name = user.display_name || user.name || user.username || '';
    return typeof name === 'string' && name.trim() ? name.trim() : '';
}

/**
 * Framework-free controller. Subscribers are called after every state change.
 * @param {{client?: object, currentUser: {id: *}, recorder: object, uploadFile: Function,
 *   player?: object, hid?: object, focusedRecordingType?: () => string,
 *   authorized?: () => boolean, onOpen?: Function, onWorklist?: Function}} options
 */
export function createRecordingViewController(options) {
    const opts = options || {};
    const user = opts.currentUser || {};
    if (user.id === undefined || user.id === null || String(user.id) === '') throw new Error('currentUser.id is required');
    if (!opts.recorder) throw new Error('recorder is required');
    if (typeof opts.uploadFile !== 'function') throw new Error('uploadFile is required');
    const client = opts.client || null;
    const authorized = typeof opts.authorized === 'function' ? opts.authorized : () => true;
    const allowed = () => authorized() !== false;
    let knownMicrophone = null;
    let attemptedMicrophone = '';

    const append = opts.appendDraftId ? continueSavedRecording(client, opts.appendDraftId) : null;
    const recorder = append
        ? { ...opts.recorder, uploadRecordedAudio: () => append.append(opts.recorder) }
        : opts.recorder;
    const machine = createRecorderPhases({
        recorder, player: opts.player || null, api: client,
        authorized: allowed, automaticTitle: opts.oneButton,
    });
    const listeners = new Set();
    const state = { mode: 'record', file: null, filePhase: 'idle', fileError: null, fileReceipt: null, disposed: false };
    let fileGeneration = 0;
    let routingGeneration = 0;
    let fileTarget = null;
    let useSpeechRecognition = true;
    let clientUploadId = null;
    let switchingUser = false;
    let submission = null;
    let submitError = '';
    let pendingSend = null;
    let sendPreview = null;
    let selectedTarget = -1;
    let confirmedTarget = '';
    let savingTakeAsDraft = false;
    let confirmedAudience = null;
    let savingDefault = false;
    let defaultNotice = '';
    let retryTimer = null;
    let retriedAutomatically = false;
    let plannedServices = [];
    let plannedDirectDestination = '';
    const serviceNames = (names) => Array.isArray(names)
        ? names.filter((name) => typeof name === 'string' && name.trim()) : [];
    const singleService = (name) => /\bSchreibdienst\b/i.test(name) ? name : 'Schreibdienst ' + name;
    const availableServicesLabel = (names) => {
        if (!names.length) return '';
        const services = names.length === 1 ? singleService(names[0]) : 'Schreibdienste ' + names.join(', ');
        return 'Für diesen Bericht verfügbar: ' + services;
    };
    const directDestination = (data) => typeof data?.direct_destination === 'string' ? data.direct_destination : '';
    let localMessage = '';
    let usedLocalFile = false;
    let pendingMicrophone = null;
    let microphoneSwitch = null;
    let microphoneNotice = '';
    let draft = null;
    let resumedDraftId = opts.draftId || null;
    let recordingType = resumedDraftId ? REPORT : null;
    let starting = false;
    let pendingMetadata = null;
    let pedal;
    let releasePedalCapture;
    let pedalPlayback = false;
    let categoryLoad = null;
    let categorySets = [];
    let categoryValues = {};
    // A host that calls checkRouting() right after mounting (RecordingView) starts without the pending state.
    let routing = opts.oneButton && !opts.preflightOnMount ? 'routingPending' : null;
    let voxEnabled = false;
    let takeVoxEnabled = false;

    const notifyUi = () => { for (const listener of listeners) listener(); };
    const handmic = createHandmicView(opts.hid, { feedback: handmicFeedback, onCommand: onHandmicCommand, onChange: notifyUi });
    const notify = () => {
        handmic.sync();
        notifyUi();
    };
    const unsubscribeMachine = machine.subscribe(({ phase }) => {
        if (!['title', 'ready', 'recording'].includes(phase)) releasePedalCapture = null;
        if (phase !== 'review' || !machine.isPlaying()) pedalPlayback = false;
        notify();
    });

    // Upload progress of the running attempt: real bytes sent, and a calm note after 10 s without progress.
    let uploadProgress = null;
    async function trackUpload(run) {
        const attempt = { started: false, loaded: 0, percent: null, awaitingReceipt: false, slow: false, timer: null };
        const watch = () => {
            clearTimeout(attempt.timer);
            attempt.slow = false;
            attempt.timer = attempt.awaitingReceipt ? null : setTimeout(() => {
                attempt.slow = true;
                notify();
            }, UPLOAD_STALL_MS);
        };
        const onEvent = ({ type, detail = {} }) => {
            if (uploadProgress !== attempt || state.disposed) return;
            attempt.started = true;
            if (type === 'loadstart') {
                Object.assign(attempt, { loaded: 0, percent: null, awaitingReceipt: false });
            } else if (type === 'load') {
                Object.assign(attempt, { percent: null, awaitingReceipt: true });
            } else if (!attempt.awaitingReceipt && detail.loaded > attempt.loaded) {
                attempt.loaded = detail.loaded;
                attempt.percent = detail.lengthComputable && detail.total > 0
                    ? Math.min(100, Math.floor(100 * detail.loaded / detail.total)) : null;
            } else {
                return;
            }
            watch();
            notify();
        };
        const types = ['loadstart', 'progress', 'load'];
        uploadProgress = attempt;
        for (const type of types) UPLOAD_PROGRESS.addEventListener(type, onEvent);
        watch();
        try {
            return await run();
        } finally {
            for (const type of types) UPLOAD_PROGRESS.removeEventListener(type, onEvent);
            clearTimeout(attempt.timer);
            if (uploadProgress === attempt) {
                uploadProgress = null;
                if (!state.disposed) notify();
            }
        }
    }
    const transfer = () => (phase() === 'sending' && allowed() && !state.disposed ? uploadProgress : null);

    const denied = (code) => ({ ok: false, code: code });
    const recorderIdle = () => ['title', 'ready'].includes(machine.getState().phase);
    const recorderBusy = () => starting || !recorderIdle();
    const captureAvailable = () => opts.recorder.available !== false && typeof opts.recorder.startRecording === 'function' && !noCaptureFormat();
    const isPrivate = () => recordingType !== null && recordingType !== REPORT;
    const reportBlocked = () => recordingType === REPORT && Boolean(routing);
    const canStart = () => state.mode === 'record' && !state.disposed && !starting && !recordingType && captureAvailable()
        && machine.controls().some(({ id, disabled }) => id === 'start' && !disabled);
    const canSelectFile = () => allowed() && !state.disposed && state.mode === 'file'
        && ['idle', 'selected', 'failed'].includes(state.filePhase);
    const desktopFile = () => opts.recorderOnly?.() !== true;
    const canUploadFile = () => desktopFile() && canSelectFile() && recordingType !== null && !reportBlocked()
        && state.filePhase !== 'idle';
    const recognitionRequired = () => ['sitzung', 'patientengespraech'].includes(recordingType);

    function canChangeSpeechRecognition() {
        return allowed() && !state.disposed && !reportBlocked() && !starting && !created() && !recognitionRequired()
            && ['title', 'ready', 'review', 'idle', 'selected'].includes(phase());
    }

    function toggleSpeechRecognition() {
        if (!canChangeSpeechRecognition()) return denied('invalid_phase');
        useSpeechRecognition = !useSpeechRecognition;
        notify();
        return { ok: true };
    }

    function uploadOptions() {
        // The same draft keeps its identity on retry, even if another draft uses identical audio.
        clientUploadId ||= globalThis.crypto.randomUUID();
        return { useSpeechRecognition: recognitionRequired() || useSpeechRecognition, clientUploadId };
    }

    function resetUploadChoice() {
        useSpeechRecognition = true;
        clientUploadId = null;
    }

    async function checkRouting() {
        const generation = ++routingGeneration;
        routing = 'routingPending';
        fileTarget = null;
        plannedServices = [];
        plannedDirectDestination = '';
        notify();
        let preflight;
        try {
            const path = opts.preflightPath || '/api/config?recording_preflight=1';
            const response = await (opts.fetchPreflight || globalThis.fetch)(path, { cache: 'no-store' });
            if (response.ok) preflight = await response.json();
        } catch {
            // A failed preflight must never enable the report tile.
        }
        if (state.disposed || !allowed() || generation !== routingGeneration) return;
        const available = preflight?.routable;
        if (available === true) fileTarget = preflight.file_target;
        plannedServices = available === true ? serviceNames(preflight.staff_service_names) : [];
        plannedDirectDestination = available === true ? directDestination(preflight) : '';
        routing = available === true ? null : available === false ? 'routingMissing' : 'routingError';
        notify();
    }

    function setMode(mode) {
        if (!allowed()) return denied('unauthorized');
        if (!MODES.includes(mode)) return denied('invalid_mode');
        if (mode === 'file' && !desktopFile()) return denied('recorder_only');
        if (state.disposed || created() || machine.capturePending() || recorderBusy()
            || ['sending', 'sent'].includes(state.filePhase)) return denied('invalid_phase');
        if (mode !== state.mode) {
            localMessage = '';
            resetUploadChoice();
            recordingType = null;
            Object.assign(state, { mode, file: null, filePhase: 'idle', fileError: null });
            notify();
        }
        return { ok: true };
    }

    function toggleVox() {
        if (!allowed()) return denied('unauthorized');
        if (state.disposed) return denied('invalid_phase');
        voxEnabled = !voxEnabled;
        notify();
        return { ok: true, enabled: voxEnabled };
    }

    function selectFileType(type) {
        if (!allowed()) return denied('unauthorized');
        if (!validType(type)) return denied('invalid_recording_type');
        if (!desktopFile() || !canSelectFile() || state.file) return denied('invalid_phase');
        if (type === REPORT && routing) return denied(routing);
        if (recordingType !== type) clientUploadId = null;
        recordingType = type;
        notify();
        return { ok: true };
    }

    function selectFile(file) {
        if (!allowed()) return denied('unauthorized');
        if (!desktopFile() || !canSelectFile() || !recordingType) return denied('invalid_phase');
        if (file !== state.file) clientUploadId = null;
        if (!isAudioFile(file)) {
            Object.assign(state, { file: null, filePhase: 'idle', fileError: 'invalid_file' });
            notify();
            return denied('invalid_file');
        }
        Object.assign(state, { file: file, filePhase: 'selected', fileError: null });
        notify();
        return { ok: true };
    }

    async function sendFile() {
        if (!allowed()) return denied('unauthorized');
        if (!canUploadFile()) return denied('invalid_phase');
        const mine = ++fileGeneration;
        Object.assign(state, { filePhase: 'sending', fileError: null });
        notify();
        let receipt = null;
        try {
            const file = state.file;
            receipt = await trackUpload(() => opts.uploadFile(file, undefined, { ...uploadOptions(), recording_type: recordingType }));
        } catch (e) {
            receipt = null;
        }
        if (mine !== fileGeneration || state.disposed) return denied('stale');
        if (!hasUploadReceipt(receipt, recordingType)) {
            Object.assign(state, { filePhase: 'failed', fileError: 'no_receipt' });
            notify();
            return denied('no_receipt');
        }
        Object.assign(state, { filePhase: 'sent', fileReceipt: receipt });
        if (!isPrivate() && opts.draftMetadata) await loadDraft();
        notify();
        return { ok: true, receipt: receipt };
    }

    function cancelFile() {
        if (!allowed()) return denied('unauthorized');
        if (!canSelectFile()) return denied('invalid_phase');
        fileGeneration += 1;
        resetUploadChoice();
        Object.assign(state, { file: null, filePhase: 'idle', fileError: 'selection_cancelled' });
        notify();
        return { ok: true };
    }

    function fileDestination() {
        if (recordingType === 'notiz') return 'Nur für Sie sichtbar. Bitte keine Patientendaten.';
        if (isPrivate()) return 'Die Aufnahme bleibt bei Ihnen.';
        if (fileTarget?.mode === 'self_correction') return 'Sie korrigieren den Bericht selbst.';
        if (typeof fileTarget?.label === 'string' && fileTarget.label.trim()) return `Ziel beim Einreichen: ${fileTarget.label}`;
        if (routing === 'routingPending') return 'Das Ziel wird geprüft …';
        return 'Der Schreibdienst konnte noch nicht bestätigt werden.';
    }

    function receipt() {
        return resumedDraftId ? { dictation_id: resumedDraftId }
            : state.mode === 'file' ? state.fileReceipt : machine.getState().receipt;
    }

    function created() {
        const id = receiptDictationId(receipt());
        return id === null ? null : { dictationId: id };
    }

    async function loadDraft() {
        if (recordingType !== REPORT) return;
        const id = receipt()?.dictation_id;
        if (isPrivate() || typeof id !== 'string' || !client?.request || !allowed() || state.disposed || draft?.loading) return;
        const path = '/dictations/' + encodeURIComponent(id);
        draft ||= { path, fields: null, editActions: [], etag: null, saved: false, saving: false, acceptanceRequired: null };
        opts.onDraft?.(id);
        const target = draft;
        target.loading = true;
        target.audience = null;
        submitError = '';
        notify();
        try {
            const [detail, policy] = await Promise.allSettled([
                client.request(path + '/detail'), client.request(path + '/acceptance-policy'),
            ]);
            if (state.disposed || target !== draft) return;
            const current = detail.value?.data;
            if (detail.value?.outcome === 'ok' && current?.dictation_id === id && current.etag) {
                if (current.status_axes?.workflow && current.status_axes.workflow !== 'neu_angelegt') {
                    if (current.routing_target?.label) {
                        confirmedTarget = current.routing_target.label;
                        confirmedAudience = current.audience ?? null;
                        submission = 'submitted';
                    } else {
                        submission = 'notDraft';
                        submitError = SEND_REFUSALS.NOT_DRAFT;
                    }
                    return;
                }
                target.etag = current.etag;
                target.audience = current.audience;
                target.useSpeechRecognition = current.use_speech_recognition;
                target.fields = null;
                target.editActions = Array.isArray(current.draft_edit_actions) ? current.draft_edit_actions : [];
                target.canSend = current.allowed_actions?.includes('send') === true;
                if (current.draft_metadata) {
                    const { title, ...fields } = current.draft_metadata;
                    target.fields = { ...fields, title: title || receipt().title || machine.getState().title || state.file?.name || '' };
                } else {
                    submitError = 'Die gespeicherten Versanddaten sind nicht verfügbar.';
                }
                target.saved = false;
                target.dirty = false;
                target.stale = false;
            } else {
                submitError = 'Der aktuelle Entwurf konnte nicht geladen werden.';
            }
            const required = policy.value?.data?.acceptance_required;
            if (policy.value?.outcome === 'ok' && typeof required === 'boolean') target.acceptanceRequired = required;
        } finally {
            target.loading = false;
            if (!state.disposed && target === draft) notify();
        }
    }

    function setDraftField(field, value) {
        if (!editableDraft() || !draft.editActions.includes(DRAFT_EDIT_ACTION[field]) || draft.fields[field] === value) return;
        draft.fields[field] = value;
        draft.saved = false;
        draft.dirty = true;
        pendingMetadata = null;
        submitError = '';
        notify();
    }

    function editableDraft() {
        return draft?.fields && draft.editActions.length > 0 && !draft.saving && !draft.loading
            && !draft.stale && !submission && !sendPreview && !pendingSend && !state.disposed && allowed();
    }

    async function saveDraft() {
        if (!editableDraft() || (draft.editActions.includes('rename') && !draft.fields.title.trim())) return denied('invalid_phase');
        const target = draft;
        const id = receipt().dictation_id;
        target.saving = true;
        target.saved = false;
        submitError = '';
        notify();
        const saveFailed = 'Entwurfsdaten wurden nicht bestätigt. Bitte erneut speichern.';
        try {
            const command = (body) => ({ method: 'POST', body, idempotencyKey: globalThis.crypto.randomUUID() });
            const held = await client.request(target.path + '/leases', command({}));
            if (state.disposed || !allowed()) return denied('cancelled');
            if (held.outcome !== 'ok' || held.data?.dictation_id !== id || !held.data.lease_id) {
                submitError = 'Bearbeitung nicht verfügbar. Der Entwurf bleibt geöffnet.';
                return denied(held.code || 'lease_unavailable');
            }
            const { title, notes, priority, deadline_date } = target.fields;
            const fields = {
                ...(target.editActions.includes('rename') && { title, notes }),
                ...(target.editActions.includes('priority') && { priority, deadline_date: deadline_date || null, deadline_time: null }),
            };
            pendingMetadata ||= { ...command({ fields }), ifMatch: target.etag };
            const res = await client.request(target.path + '/metadata', pendingMetadata);
            if (state.disposed || !allowed()) return denied('cancelled');
            if (res.outcome !== 'ok' || res.data?.dictation_id !== id || !res.data.etag) {
                if (['conflict', 'permission', 'validation'].includes(res.outcome)) pendingMetadata = null;
                target.stale = res.code === 'STALE_VERSION';
                submitError = SEND_REFUSALS[res.code] || (res.code?.startsWith('LEASE_')
                    ? 'Bearbeitung nicht mehr gültig. Der Entwurf bleibt geöffnet.' : (res.message || saveFailed));
                return denied(res.code || 'unconfirmed');
            }
            target.etag = res.data.etag;
            target.saved = true;
            target.dirty = false;
            pendingMetadata = null;
            return { ok: true };
        } catch {
            submitError = saveFailed;
            return denied('unconfirmed');
        } finally {
            target.saving = false;
            if (!state.disposed) notify();
        }
    }

    // The numeric recording id on older upload receipts is not a workflow target.
    function canSubmit() {
        const id = receipt()?.dictation_id;
        // A read-only draft already has a durable ETag from detail and has no local changes to save.
        const confirmed = draft?.canSend && draft.fields && !draft.loading && !draft.stale
            && (draft.saved || !draft.editActions.length);
        return recordingType === REPORT && (!reportBlocked() || Boolean(draft))
            && typeof id === 'string' && !!id.trim() && typeof client?.request === 'function'
            && allowed() && !state.disposed && !submission && retryTimer === null
            && (!(draft || resumedDraftId || state.mode === 'file' && opts.draftMetadata) || Boolean(confirmed));
    }

    async function loadCategories() {
        if (isPrivate() || !client?.request || !allowed() || state.disposed || categoryLoad === 'loading' || pendingSend) return false;
        categoryLoad = 'loading';
        categorySets = [];
        categoryValues = {};
        notify();
        try {
            const result = await client.request(CATEGORIES);
            if (!state.disposed && result.outcome === 'ok' && Array.isArray(result.data?.sets)) {
                categorySets = result.data.sets.filter((set) => set.required);
                categoryLoad = 'ready';
                return true;
            }
        } catch {
            return false;
        } finally {
            if (categoryLoad === 'loading') categoryLoad = 'failed';
            if (!state.disposed) notify();
        }
        return false;
    }

    function selectCategory(setId, value) {
        if (!canSubmit() || sendPreview || pendingSend) return;
        const set = categorySets.find((item) => item.id === setId);
        if (!set || (value !== '' && !set.categories.includes(value))) return;
        categoryValues[setId] = value;
        submitError = '';
        notify();
    }

    function scheduleRetry() {
        if (retriedAutomatically || state.disposed || !allowed() || globalThis.navigator?.onLine === false) return;
        retriedAutomatically = true;
        retryTimer = setTimeout(() => {
            retryTimer = null;
            if (state.disposed || !allowed()) return notify();
            void submit(true);
        }, 750);
    }

    const dictationPath = () => '/dictations/' + encodeURIComponent(receipt().dictation_id);

    function handleRefusal(result) {
        submitError = SEND_REFUSALS[result.code] || result.message;
        if (result.code === 'NOT_DRAFT') submission = 'notDraft';
        if (draft && result.code === 'STALE_VERSION') {
            draft.saved = false;
            draft.stale = true;
            submitError = 'Der Entwurf wurde geändert. Bitte laden Sie den gespeicherten Stand.';
        }
    }

    async function prepareSubmit() {
        if (!canSubmit() || sendPreview || pendingSend) return denied('invalid_phase');
        if (categoryLoad === 'loading') return denied('categories_loading');
        if (categoryLoad === 'failed' && !(await loadCategories())) return denied('categories_unavailable');
        if (!canSubmit() || sendPreview || pendingSend) return denied('invalid_phase');
        const missing = categorySets.find((set) => !categoryValues[set.id]);
        if (missing) {
            submitError = 'Bitte wählen Sie eine Kategorie für „' + missing.name + '“.';
            notify();
            return denied('missing_category');
        }
        const id = receipt().dictation_id;
        submission = 'checkingTarget';
        submitError = '';
        notify();
        try {
            const res = await client.request(dictationPath() + '/send-preview');
            if (state.disposed || !allowed()) return denied('cancelled');
            const data = res.data;
            if (res.outcome === 'ok' && data?.dictation_id === id && data.etag
                && Number.isInteger(data.default_version) && Array.isArray(data.options)) {
                if (draft && data.etag !== draft.etag) {
                    handleRefusal({ code: 'STALE_VERSION' });
                    return denied('STALE_VERSION');
                }
                sendPreview = data;
                return { ok: true };
            }
            handleRefusal(res);
            return denied(res.code || 'preview_unavailable');
        } catch {
            return denied('preview_unavailable');
        } finally {
            if (submission === 'checkingTarget') submission = null;
            if (!sendPreview) submitError ||= TEXT.previewFailed;
            if (!state.disposed) notify();
        }
    }

    const chosenTarget = () => sendPreview?.options[selectedTarget];
    const canSaveDefault = () => desktopFile() && canSubmit() && !savingDefault && !pendingSend && !!chosenTarget();

    function selectTarget(index) {
        if (!allowed() || !sendPreview || submission || pendingSend || savingDefault) return;
        if (index !== -1 && !sendPreview.options[index]) return;
        selectedTarget = index;
        notify();
    }

    function cancelSubmit() {
        if (!sendPreview || submission || pendingSend || savingDefault) return;
        sendPreview = null;
        selectedTarget = -1;
        defaultNotice = '';
        notify();
    }

    async function saveRecipientDefault() {
        if (!canSaveDefault()) return denied('invalid_phase');
        const { mode, target_ids } = chosenTarget();
        const expected_version = sendPreview.default_version;
        savingDefault = true;
        defaultNotice = '';
        notify();
        let saved = false;
        try {
            const res = await client.request('/preferences/recipient-default', {
                method: 'PUT', body: { mode, target_ids, expected_version },
            });
            saved = res.outcome === 'ok' && res.data?.version === expected_version + 1;
        } catch {
            // Refresh below even if the write's outcome is unknown.
        }
        try {
            if (state.disposed || !allowed()) return denied('cancelled');
            sendPreview = null;
            selectedTarget = -1;
            defaultNotice = saved ? 'Standard gespeichert.' : 'Standard nicht bestätigt. Bitte prüfen Sie das aktuelle Ziel.';
            await prepareSubmit();
            return saved ? { ok: true } : denied('default_unconfirmed');
        } finally {
            savingDefault = false;
            if (!state.disposed) notify();
        }
    }

    const canConfirm = () => canSubmit() && !savingDefault && !!(chosenTarget() || sendPreview?.default_label);

    async function submit(useSavedDefault = false) {
        if (useSavedDefault === false && opts.draftMetadata && !sendPreview && canSubmit()) useSavedDefault = true;
        if (useSavedDefault ? !canSubmit() || sendPreview : !canConfirm()) return denied('invalid_phase');
        if (useSavedDefault && (categoryLoad === 'loading' || categoryLoad === 'failed' || categorySets.some((set) => !categoryValues[set.id]))) {
            return denied('invalid_phase');
        }
        const id = receipt().dictation_id;
        const path = dictationPath();
        const takeId = useSavedDefault && opts.oneButton && state.mode === 'record' ? receipt().take_id : null;
        const deadline = takeId ? { timeoutMs: 20_000 } : {};
        submission = 'submitting';
        submitError = '';
        notify();
        try {
            if (!pendingSend) {
                const body = useSavedDefault ? (takeId ? { take_id: takeId } : {}) : { expected_version: sendPreview.default_version };
                if (categorySets.length) body.categories = categorySets.map((set) => ({
                    set_id: set.id, version: set.version, value: categoryValues[set.id],
                }));
                const override = useSavedDefault ? null : chosenTarget();
                if (override) body.override = { mode: override.mode, target_ids: override.target_ids };
                let etag = sendPreview?.etag;
                if (useSavedDefault) {
                    const detail = draft ? { outcome: 'ok', data: { dictation_id: id, etag: draft.etag } }
                        : await (takeId ? client.request(path + '/detail', deadline) : client.request(path + '/detail'));
                    if (detail.outcome !== 'ok' || detail.data?.dictation_id !== id || !detail.data.etag) {
                        submitError = takeId && ['network', 'UNKNOWN'].includes(detail.outcome)
                            ? TEXT.takeSendUnconfirmed : detail.message || 'Der aktuelle Diktatstand konnte nicht geladen werden.';
                        return denied('detail_unavailable');
                    }
                    etag = detail.data.etag;
                }
                pendingSend = { method: 'POST', body, idempotencyKey: takeId || globalThis.crypto.randomUUID(), ifMatch: etag, ...deadline };
            }
            if (state.disposed || !allowed()) return denied('cancelled');
            const res = await client.request(path + '/send', pendingSend);
            if (state.disposed || !allowed()) return denied('cancelled');
            const label = res.data?.routing_target?.label;
            const namedReceipt = typeof label === 'string' && Boolean(label);
            if (res.outcome === 'ok' && res.data?.dictation_id === id && res.data.status && (useSavedDefault || namedReceipt)) {
                confirmedTarget = namedReceipt ? label : directDestination(res.data);
                confirmedAudience = res.data.audience ?? null;
                defaultNotice = '';
                sendPreview = null;
                pendingSend = null;
                submission = 'submitted';
                return { ok: true };
            }
            const categoryRefusal = CATEGORY_REFUSALS.includes(res.code);
            if (categoryRefusal || ['conflict', 'permission', 'validation'].includes(res.outcome)) {
                pendingSend = null;
                sendPreview = null;
                selectedTarget = -1;
                if (categoryRefusal) {
                    submitError = await loadCategories() ? TEXT.categoriesChanged : TEXT.categoriesFailed;
                } else {
                    handleRefusal(res);
                }
            }
            if (takeId && ['network', 'UNKNOWN'].includes(res.outcome)) scheduleRetry();
            return denied(res.code || 'unconfirmed');
        } catch {
            if (takeId && pendingSend) scheduleRetry();
            else if (takeId) submitError = TEXT.takeSendUnconfirmed;
            return denied('unconfirmed');
        } finally {
            if (submission === 'submitting') {
                submission = null;
                submitError ||= TEXT.submitUnknown;
            }
            if (!state.disposed) notify();
        }
    }

    const localReady = () => desktopFile() && allowed() && !state.disposed && state.mode === 'record' && !created()
        && !isPrivate() && !starting && opts.recorder.canUseLocalFiles?.() === true;
    const canOpenLocal = () => localReady() && ['title', 'ready', 'review', 'failed'].includes(phase());
    const canSaveLocal = () => localReady() && ['review', 'failed'].includes(phase());
    function localResult(result, text) {
        localMessage = text;
        notify();
        return result;
    }

    function saveLocal() {
        if (!canSaveLocal()) return localResult(denied('local_denied'), TEXT.localDenied);
        try {
            const take = opts.recorder.recordedFile();
            const link = document.createElement('a');
            link.href = opts.recorder.reviewSource();
            link.download = take.name;
            link.click();
            usedLocalFile = true;
            return localResult({ ok: true }, TEXT.localSaveStarted);
        } catch {
            return localResult(denied('local_save_failed'), TEXT.localSaveFailed);
        }
    }

    function openLocal(file) {
        if (!canOpenLocal()) return localResult(denied('local_denied'), TEXT.localDenied);
        if (!isAudioFile(file)) return localResult(denied('invalid_file'), TEXT.fileInvalid);
        try {
            const result = machine.openFile(file);
            if (result.ok) {
                recordingType = REPORT;
                usedLocalFile = true;
                clientUploadId = null;
                savingTakeAsDraft = false;
            }
            return localResult(result, result.ok ? TEXT.localOpened : TEXT.localOpenFailed);
        } catch {
            return localResult(denied('local_open_failed'), TEXT.localOpenFailed);
        }
    }

    function send() {
        const options = {
            ...(opts.oneButton || opts.draftMetadata || !useSpeechRecognition ? uploadOptions() : {}),
            ...(recordingType ? { recording_type: recordingType } : {}),
        };
        return trackUpload(() => machine.send(options));
    }

    async function start(type) {
        if (!allowed()) return denied('unauthorized');
        if (!validType(type)) return denied(type == null ? 'recording_type_required' : 'invalid_recording_type');
        if (append && type !== REPORT) return denied('invalid_recording_type');
        if (type === REPORT && routing) return denied(routing);
        const recovering = !starting && !created() && state.mode === 'record' && phase() === 'review'
            && opts.recorder.hasRecoveredAudio?.();
        if ((!canStart() && !recovering) || noCaptureFormat()) return denied('invalid_phase');
        localMessage = '';
        usedLocalFile = false;
        if (opts.microphone) {
            clearMicrophoneChoice();
            microphoneNotice = '';
            attemptedMicrophone = microphoneLabel(selectedMicrophone());
        }
        const forTake = voxEnabled;
        recordingType = type;
        starting = true;
        notify();
        try {
            const result = await machine.start(recordingType, { voxEnabled: forTake });
            if (result.ok) takeVoxEnabled = forTake;
            return result;
        } finally {
            if (recorderIdle()) recordingType = null;
            starting = false;
            notify();
        }
    }

    const separateSubmit = () => categorySets.length > 0 || ['loading', 'failed'].includes(categoryLoad);

    async function saveRecording() {
        if (state.mode !== 'record' || (opts.oneButton && !recordingType) || reportBlocked() || state.disposed || !allowed()
            || !['review', 'failed'].includes(phase())) {
            return denied('invalid_phase');
        }
        localMessage = '';
        if (isPrivate()) return send();
        savingTakeAsDraft = true;
        const uploaded = await send();
        if (uploaded.ok && opts.draftMetadata) await loadDraft();
        return uploaded;
    }

    async function sendRecording() {
        if (!allowed()) return denied('unauthorized');
        if (state.mode !== 'record' || (opts.oneButton && !recordingType) || reportBlocked() || retryTimer !== null || state.disposed) {
            return denied('invalid_phase');
        }
        if (isPrivate()) return saveRecording();
        localMessage = '';
        if (!receipt()) {
            if (savingTakeAsDraft || (separateSubmit() && opts.draftMetadata)
                || (opts.draftMetadata && !opts.oneButton)) return saveRecording();
            const uploaded = await send();
            if (!uploaded.ok || separateSubmit() || savingTakeAsDraft) return uploaded;
        }
        if (usedLocalFile || (opts.oneButton && !savingTakeAsDraft && !separateSubmit() && !draft && !sendPreview)) return submit(true);
        return { ok: true };
    }

    async function cancelRecording() {
        if (state.mode !== 'record' || starting || state.disposed) return denied('invalid_phase');
        localMessage = '';
        const result = await machine.cancel();
        if (result.ok) {
            recordingType = null;
            savingTakeAsDraft = false;
            usedLocalFile = false;
            resetUploadChoice();
            notify();
        }
        return result;
    }

    function restoreTake(take) {
        const result = machine.restoreTake(take);
        if (result.ok) {
            recordingType = REPORT;
            notify();
        }
        return result;
    }

    /** Opens the created dictation in the page; false when none was created. */
    function openCreated() {
        const done = created();
        if (!done || typeof opts.onOpen !== 'function') return false;
        const target = { dictationId: done.dictationId };
        if (isPrivate()) Object.assign(target, { mode: 'author_case', authorUserId: user.id });
        opts.onOpen(target);
        return true;
    }

    function toWorklist() {
        if (!created() || typeof opts.onWorklist !== 'function') return false;
        opts.onWorklist();
        return true;
    }

    /** Starts the next dictation from a clean state after a successful send. */
    function another() {
        if (!created() || draft?.saving || draft?.loading || submission === 'submitting'
            || submission === 'checkingTarget' || pendingSend || retryTimer !== null || savingDefault) return denied('invalid_phase');
        submission = null;
        submitError = '';
        pendingSend = null;
        clearTimeout(retryTimer);
        retryTimer = null;
        retriedAutomatically = false;
        savingTakeAsDraft = false;
        sendPreview = null;
        selectedTarget = -1;
        confirmedTarget = '';
        confirmedAudience = null;
        defaultNotice = '';
        pendingMetadata = null;
        draft = null;
        resumedDraftId = null;
        recordingType = null;
        localMessage = '';
        usedLocalFile = false;
        opts.onDraft?.(null);
        categoryValues = {};
        Object.assign(state, { file: null, filePhase: 'idle', fileError: null, fileReceipt: null });
        resetUploadChoice();
        if (machine.getState().phase === 'sent') machine.reset();
        if (client && typeof client.switchContext === 'function') client.switchContext({});
        if (categoryLoad) void loadCategories();
        notify();
        if (opts.oneButton && state.mode === 'record') void checkRouting();
        return { ok: true };
    }

    function phase() {
        return state.mode === 'file' ? state.filePhase : machine.getState().phase;
    }

    const canUseRecorder = () => !state.disposed && !switchingUser && state.mode === 'record' && allowed()
        && !(opts.draftMetadata && created());
    // The mounted compose view requires an explicit template; direct controllers can start a report.
    const canStartReportFromHandmic = () => !opts.preflightOnMount && !routing && canStart() && !noCaptureFormat();
    const enabled = (id) => machine.controls().some((control) => control.id === id && !control.disabled);
    const { pause, resume, play, skip, stopPlayback } = machine;

    function handmicFeedback() {
        if (!canUseRecorder() || (reportBlocked() || (routing && !recordingType))) return { message: 'Handmikrofon inaktiv.', led: 'off' };
        const p = phase();
        if (p === 'recording') return { message: 'Aufnahme läuft.', led: 'recording' };
        if (p === 'paused') return { message: 'Aufnahme pausiert.', led: 'standby' };
        if (canStartReportFromHandmic()) return { message: 'Bereit zur Aufnahme.', led: 'standby' };
        if (p === 'review' || p === 'failed') return { message: 'Aufnahme beendet.', led: 'off' };
        return { message: 'Handmikrofon inaktiv.', led: 'off' };
    }

    function onHandmicCommand(command, fromSlide) {
        if (!canUseRecorder()) return;
        if (command === 'record' && canStart()) {
            // Like the keyboard shortcut, the hand microphone can start the focused recording type.
            const kind = opts.focusedRecordingType?.() ?? null;
            if (kind) return start(kind);
        }
        if (reportBlocked() || (routing && !recordingType)) return;
        const p = phase();
        switch (command) {
            case 'record':
                if (canStartReportFromHandmic()) return start(REPORT);
                if (!fromSlide && enabled('stop')) return stop();
                return fromSlide && p === 'paused' ? resume() : undefined;
            case 'play':
                if (p === 'recording') return pause();
                if (p === 'paused') return resume();
                return enabled('play') ? play() : undefined;
            case 'stop':
                if (enabled('stop')) return stop();
                return enabled('play') ? stopPlayback() : undefined;
            case 'eol':
                if (opts.draftMetadata) return enabled('send') ? saveRecording() : undefined;
                return (p === 'sent' ? canSubmit() : enabled('send')) ? sendRecording() : undefined;
            case 'rewind': return enabled('rewind') ? skip(-REVIEW_SKIP_SECONDS) : undefined;
            case 'forward': return enabled('play') ? skip(REVIEW_SKIP_SECONDS) : undefined;
        }
    }

    function microphoneOptions() {
        const deviceId = opts.microphone?.deviceId;
        const choices = microphoneChoices(opts.microphone);
        const selected = choices.find((device) => device.deviceId === deviceId);
        if (selected) knownMicrophone = selected;
        if (deviceId && deviceId !== 'default' && !selected) {
            choices.push({ deviceId, label: knownMicrophone?.deviceId === deviceId ? knownMicrophone.label : 'Gewähltes Mikrofon' });
        }
        return choices;
    }

    const selectedMicrophone = () => opts.microphone?.deviceId === 'default' ? '' : (opts.microphone?.deviceId || '');
    const microphoneLabel = (id) => microphoneOptions().find(device => device.deviceId === id)?.label || 'Standardmikrofon';
    const canSwitchMicrophone = () => allowed() && !state.disposed && state.mode === 'record'
        && ['recording', 'paused'].includes(phase()) && typeof opts.microphone?.switchInput === 'function';
    const noCaptureFormat = () => opts.microphone?.formats?.length === 0;

    function chooseMicrophone(id) {
        if (!opts.microphone || !allowed() || state.disposed || microphoneSwitch) return;
        if (id && !microphoneOptions().some(device => device.deviceId === id)) return;
        if (canSwitchMicrophone()) {
            pendingMicrophone = id === selectedMicrophone() ? null : { id, label: microphoneLabel(id) };
            microphoneNotice = '';
        } else if (!recorderBusy()) {
            opts.microphone.select(id);
        }
        notify();
    }

    function cancelMicrophone() {
        if (pendingMicrophone === null || microphoneSwitch) return;
        pendingMicrophone = null;
        microphoneNotice = `„${microphoneLabel(selectedMicrophone())}“ bleibt ausgewählt.`;
        notify();
    }

    async function confirmMicrophone() {
        if (!canSwitchMicrophone() || pendingMicrophone === null || microphoneSwitch) return denied('invalid_phase');
        const { id, label } = pendingMicrophone;
        const attempt = Symbol();
        microphoneSwitch = attempt;
        notify();
        try {
            if (!await opts.microphone.switchInput(id) || microphoneSwitch !== attempt || !canSwitchMicrophone()) return denied('stale');
            opts.microphone.select(id);
            microphoneNotice = `Neuer Abschnitt mit „${label}“.`;
            return { ok: true };
        } catch {
            if (microphoneSwitch === attempt) {
                microphoneNotice = `Wechsel fehlgeschlagen. Die Aufnahme bleibt bei „${microphoneLabel(selectedMicrophone())}“.`;
            }
            return denied('microphone_unavailable');
        } finally {
            if (microphoneSwitch === attempt) {
                clearMicrophoneChoice();
                notify();
            }
        }
    }

    function clearMicrophoneChoice() {
        pendingMicrophone = null;
        microphoneSwitch = null;
    }

    function stop() {
        clearMicrophoneChoice();
        return machine.stop();
    }

    function message() {
        if (!allowed()) return TEXT.denied;
        if (retryTimer !== null) return TEXT.retryPending;
        if (retryingTake()) return TEXT.takeSendUnconfirmed;
        if (submitError) return submitError;
        if (state.mode === 'record' && machine.getState().error === 'playback_failed') return LABELS.playbackFailed;
        if (localMessage) return reportBlocked() ? `${localMessage} ${TEXT[routing]}` : localMessage;
        if (reportBlocked() && !draft) return TEXT[routing];
        if (isPrivate()) {
            const privatePhase = phase();
            if (privatePhase === 'sent') return created() ? TEXT.privateSaved : TEXT.privateSaveFailed;
            if (privatePhase === 'sending') return TEXT.privateSaving;
            if (privatePhase === 'failed') return TEXT.privateSaveFailed;
        }
        if (submission) return TEXT[submission];
        if (sendPreview) return '';
        const upload = transfer();
        if (upload?.started) return upload.awaitingReceipt ? TEXT.awaitingReceipt : TEXT.sendingBytes;
        if (!isPrivate() && created() && categoryLoad === 'failed') return TEXT.categoriesFailed;
        if (!isPrivate() && created() && categoryLoad === 'loading') return TEXT.categoriesLoading;
        const s = machine.getState();
        if (state.mode === 'file') {
            if (state.filePhase === 'sending') return TEXT.uploading;
            if (state.filePhase === 'sent') return TEXT.sent;
            if (state.filePhase === 'failed') return TEXT.fileFailed;
            if (state.fileError === 'selection_cancelled') return 'Dateiauswahl abgebrochen.';
            return state.fileError === 'invalid_file' ? TEXT.fileInvalid : '';
        }
        if (!recorderBusy() && noCaptureFormat()) return TEXT.noCaptureFormat;
        if (canSwitchMicrophone() && microphoneNotice) return microphoneNotice;
        if (s.phase === 'sent' && editableDraftId()) return TEXT.sent;
        if (s.phase === 'failed') {
            if (s.error === 'offline_retained') return TEXT.recordRetained;
            if (usedLocalFile) return TEXT.recordRetry;
            if (opts.oneButton && globalThis.navigator?.onLine !== false) {
                return savingTakeAsDraft ? TEXT.draftSaveUnconfirmed : TEXT.takeNotConfirmed;
            }
            return s.title.trim() ? TEXT.recordFailed : LABELS.titleHint;
        }
        if (s.error === 'microphone_unavailable' && attemptedMicrophone) {
            return `„${attemptedMicrophone}“ ist nicht verfügbar. Schliessen Sie es erneut an oder wählen Sie ein anderes Mikrofon.`;
        }
        if (s.error === 'microphone_denied') return TEXT.microphoneDenied;
        if (s.error === 'start_failed' || s.error === 'microphone_unavailable') return TEXT.startFailed;
        if (s.error === 'discard_failed') return TEXT.discardFailed;
        if (routing && !created() && !recorderBusy()) return TEXT[routing];
        if (isPrivate() && s.phase === 'sent') return 'Aufnahme gespeichert.';
        if (s.phase === 'sent') return TEXT.sent;
        if ((opts.oneButton || isPrivate()) && s.phase === 'sending') return isPrivate() ? 'Aufnahme wird gespeichert.' : TEXT.submitting;
        return machine.announcement();
    }

    function surface() {
        if (submission === 'submitting' || submission === 'checkingTarget' || retryTimer !== null) return surfaceFor('processing');
        if (submitError) return surfaceFor('error');
        if (state.mode !== 'file') return machine.surface();
        const status = { idle: 'normal', selected: 'pending', sending: 'processing', sent: 'success', failed: 'error' }[state.filePhase];
        return surfaceFor(status);
    }

    function editableDraftId() {
        if (recordingType !== REPORT || routing || sendPreview || pendingSend || draft?.dirty) return null;
        const canEditAudio = opts.draftMetadata
            ? draft?.canSend && !draft.loading && !draft.saving && !submission && !state.disposed && allowed()
            : canSubmit();
        return canEditAudio ? receipt().dictation_id : null;
    }

    function retryingTake() {
        return opts.oneButton && state.mode === 'record' && !!receipt()?.take_id && !submission
            && Boolean(submitError && (pendingSend || submitError === TEXT.takeSendUnconfirmed));
    }

    /** Plain snapshot for rendering. */
    function model() {
        const s = machine.getState();
        const fileBusy = state.filePhase === 'sending' || state.filePhase === 'sent';
        const oneButtonRecording = opts.oneButton && recordingType === REPORT && state.mode === 'record' && allowed();
        const saved = oneButtonRecording && created() ? s.receipt : null;
        const retry = retryingTake();
        const review = s.phase === 'review';
        const directReview = review && !savingTakeAsDraft && !separateSubmit()
            && (!opts.draftMetadata || opts.oneButton);
        const showStatusBySend = Boolean(created() && submitError && !submission && retryTimer === null);
        const destination = plannedDirectDestination || (plannedServices.length === 1 ? singleService(plannedServices[0])
            : plannedServices.length ? 'Schreibdienste ' + plannedServices.join(', ') : '');
        const audience = !allowed() || state.disposed || pendingSend || savingDefault || submission === 'notDraft' ? null
            : submission === 'submitted' ? confirmedAudience
            : sendPreview ? (chosenTarget() ? chosenTarget().audience : sendPreview.default_audience)
            : draft?.audience;
        const confirmedTeams = submission === 'submitted' && audience
            ? [...new Set(audience.flatMap((entry) => entry.teams))] : [];
        let recordActionLabel = s.phase === 'review' ? 'Senden' : 'Erneut senden';
        if (separateSubmit() && !pendingSend) recordActionLabel = created() ? TEXT.submit : s.phase === 'review' ? TEXT.upload : TEXT.retrySave;
        if (opts.draftMetadata && (savingTakeAsDraft || !opts.oneButton || separateSubmit()) && !created()) {
            recordActionLabel = s.phase === 'review' ? 'Entwurf sichern' : TEXT.retrySave;
        }
        if (isPrivate()) recordActionLabel = s.phase === 'failed' ? 'Erneut speichern' : 'Speichern';
        return {
            mode: state.mode,
            phase: retryTimer !== null ? 'retryPending' : submission || phase(),
            routing: state.mode === 'file' || !isPrivate() ? routing : null,
            recordingType,
            isPrivate: isPrivate(),
            privateTake: isPrivate(),
            canConfirm: canConfirm(),
            canSaveDefault: canSaveDefault(),
            savingDefault,
            defaultNotice,
            sendPreview,
            selectedTarget,
            retrySend: !!pendingSend,
            confirmedTarget,
            audience: audience ?? null,
            canOpenLocal: canOpenLocal(),
            canSaveLocal: canSaveLocal(),
            starting,
            captureAvailable: captureAvailable(),
            canStart: canStart(),
            privateSaved: isPrivate() && Boolean(created()),
            canSubmit: canSubmit(),
            retryingTake: retry,
            directSend: Boolean(saved && (!savingTakeAsDraft || usedLocalFile) && !draft && !separateSubmit() && !sendPreview),
            draft: draft && { ...draft, fields: draft.fields && { ...draft.fields } },
            canEditDraft: Boolean(editableDraft()),
            recordActionLabel,
            categoriesLoading: !isPrivate() && categoryLoad === 'loading',
            canSelectCategory: canSubmit() && !sendPreview && !pendingSend,
            categories: isPrivate() ? [] : categorySets.map((set) => ({ ...set, value: categoryValues[set.id] || '' })),
            author: displayName(user),
            authorId: String(user.id),
            title: s.title,
            plannedDestination: oneButtonRecording && !routing && destination
                && (directReview || retry || (saved && !submission && !submitError))
                ? (retry || plannedDirectDestination ? 'Vorgesehen: ' + destination : availableServicesLabel(plannedServices)) : '',
            localVisibility: opts.oneButton && recordingType && state.mode === 'record' && allowed() && !usedLocalFile
                && !state.disposed && review ? TEXT.localVisibility : '',
            draftVisibility: !isPrivate() && created() && !submission && !pendingSend ? 'Entwurf gespeichert. Noch nicht eingereicht.' : '',
            submittedVisibility: submission === 'submitted' && audience?.length ? TEXT.submittedVisibility : '',
            recordingReceipt: saved ? {
                title: typeof saved.title === 'string' && /^Diktat \d{2}\.\d{2}\.\d{4} \d{2}:\d{2}$/.test(saved.title) ? saved.title : '',
                duration: formatRecordingDuration(saved.audio_duration),
                availableServices: availableServicesLabel(confirmedTeams),
            } : null,
            showStatusBySend,
            titleLocked: !isTitleEditable(s.phase),
            handmic: handmic.model(),
            authorized: allowed(),
            microphoneOptions: microphoneOptions(),
            selectedMicrophoneId: selectedMicrophone(),
            pendingMicrophone: pendingMicrophone?.id ?? null,
            pendingMicrophoneLabel: pendingMicrophone?.label || '',
            canSwitchMicrophone: canSwitchMicrophone(),
            microphoneSwitching: microphoneSwitch !== null,
            activeMicrophone: microphoneLabel(selectedMicrophone()),
            startError: ['microphone_denied', 'microphone_unavailable', 'start_failed'].includes(s.error) ? s.error : null,
            needsMicrophoneAccess: !opts.microphone?.inputs?.some(({ deviceId, label }) => deviceId && deviceId !== 'default' && label),
            voxEnabled,
            voxStatus: ['recording', 'paused', 'review', 'failed'].includes(s.phase) && takeVoxEnabled
                ? (voxEnabled ? TEXT.voxActive : TEXT.voxActiveNextOff)
                : (voxEnabled ? TEXT.voxNext : TEXT.voxOff),
            canToggleVox: allowed() && !state.disposed,
            controls: machine.controls().map(control =>
                control.id === 'start' && noCaptureFormat() ? { ...control, disabled: true } : control),
            file: state.file ? { name: String(state.file.name || ''), size: Number(state.file.size) || 0 } : null,
            canSelectFile: desktopFile() && canSelectFile(),
            fileDestination: state.file ? fileDestination() : '',
            canUpload: canUploadFile(),
            uploadLabel: recordingType === null ? 'Datei hochladen'
                : isPrivate() ? (state.filePhase === 'failed' ? 'Erneut speichern' : 'Speichern')
                    : state.filePhase === 'failed' ? 'Erneut hochladen' : 'Jetzt hochladen',
            canCancelFile: desktopFile() && canSelectFile() && Boolean(state.file),
            canSwitchMode: allowed() && !state.disposed && !created() && !recorderBusy() && !fileBusy,
            canChangeSpeechRecognition: canChangeSpeechRecognition(),
            useSpeechRecognition: draft?.useSpeechRecognition ?? receipt()?.use_speech_recognition
                ?? (created() && !clientUploadId ? null : recognitionRequired() || useSpeechRecognition),
            created: created(),
            editableDraftId: editableDraftId(),
            canSaveRecording: recordingType === REPORT && (!opts.draftMetadata || opts.oneButton === true)
                && !reportBlocked() && allowed() && !state.disposed && state.mode === 'record'
                && !separateSubmit() && !s.receipt && s.phase === 'review',
            message: message() || (!sendPreview && created() && s.phase === 'sent' ? TEXT.sent : ''),
            uploadPercent: transfer()?.percent ?? null,
            slowUpload: transfer()?.slow ? TEXT.slowUpload : '',
            surface: surface(),
        };
    }

    const switchBusy = () => machine.capturePending() || microphoneSwitch !== null || machine.getState().phase === 'sending'
        || state.filePhase === 'sending' || submission === 'checkingTarget' || submission === 'submitting'
        || draft?.saving || draft?.loading || !!pendingSend || retryTimer !== null;
    const hasDraft = () => {
        const { phase: capturePhase, title } = machine.getState();
        return switchBusy() || !!draft?.dirty || (capturePhase !== 'sent' && (recorderBusy() || !!title.trim()))
            || (!!state.file && state.filePhase !== 'sent');
    };

    async function prepare(action) {
        if (state.disposed || switchingUser || switchBusy()) return false;
        if (!['save', 'discard', 'leave'].includes(action) || (action === 'leave' && hasDraft())) return false;
        switchingUser = true;
        try {
            if (hasDraft()) {
                const p = machine.getState().phase;
                if (action === 'save') {
                    if (draft?.dirty) {
                        if (!(await saveDraft()).ok) return false;
                    } else if (state.mode === 'file') {
                        if (!(await sendFile()).ok) return false;
                    } else {
                        if (['recording', 'paused'].includes(p) && !(await stop()).ok) return false;
                        if (state.disposed || !(await saveRecording()).ok) return false;
                    }
                } else if (state.mode === 'file') {
                    if (state.filePhase !== 'sent' && state.file && !cancelFile().ok) return false;
                } else {
                    if (p !== 'sent' && !(await cancelRecording()).ok) return false;
                }
            }
            if (state.disposed) return false;
            await dispose(true);
            return true;
        } catch {
            return false;
        } finally {
            switchingUser = false;
        }
    }

    const whileActive = (fn) => (...args) => state.disposed || switchingUser ? denied('invalid_phase') : fn(...args);

    function attachPedal(target) {
        if (pedal || state.disposed) return;
        const inRecorder = () => Boolean(recordingType) && (!routing || isPrivate()) && !created()
            && state.mode === 'record' && !state.disposed && !switchingUser;
        // A pedal has no template context; it can control an explicitly started take.
        const enabled = (id) => inRecorder()
            && machine.controls().some((control) => control.id === id && !control.disabled);
        function hold() {
            if (!enabled('resume')) return;
            const release = () => {
                if (releasePedalCapture !== release) return;
                releasePedalCapture = null;
                machine.pauseActiveMedia('recording');
            };
            releasePedalCapture = release;
            controller.resume();
            return release;
        }

        pedal = createPedalController({
            ...opts.pedalOptions, target, context: 'recording',
            commands: {
                recordToggle: () => enabled('pause') ? controller.pause() : hold(),
                hold,
                stop: () => enabled('stop') ? controller.stop() : enabled('play') && machine.stopPlayback(),
                playPause: () => {
                    if (!enabled('play')) return;
                    pedalPlayback = !machine.isPlaying();
                    return controller.play();
                },
                rewind: (seconds) => { if (enabled('rewind')) machine.skip(-seconds); },
            },
            onFocusLost: () => {
                releasePedalCapture?.();
                if (pedalPlayback) machine.pauseActiveMedia('review');
                pedalPlayback = false;
            },
        });
        pedal.attach();
    }

    /** Leaves the view: discards an unsent recording and drops late upload results. */
    async function dispose(forSwitch = false) {
        if (state.disposed) return;
        state.disposed = true;
        void append?.dispose();
        clearTimeout(retryTimer);
        retryTimer = null;
        clearMicrophoneChoice();
        pedal?.detach();
        clearTimeout(uploadProgress?.timer);
        uploadProgress = null;
        fileGeneration += 1;
        unsubscribeMachine();
        if (forSwitch) {
            Object.assign(state, { file: null, filePhase: 'idle', fileError: null, fileReceipt: null });
            submission = sendPreview = null;
            confirmedTarget = defaultNotice = submitError = '';
            confirmedAudience = null;
            plannedServices = [];
            pendingSend = pendingMetadata = draft = resumedDraftId = null;
            categoryValues = {};
            opts.onDraft?.(null);
            machine.clearForSwitch();
        }
        listeners.clear();
        const releasingHandmic = handmic.dispose();
        const p = machine.getState().phase;
        const discard = !forSwitch && p !== 'sending' && p !== 'sent' ? machine.cancel().catch(() => {
            // The managed offline view owns any encrypted copy.
        }) : undefined;
        await Promise.all([releasingHandmic, discard]);
    }

    const controller = {
        text: TEXT,
        machine,
        handmic,
        model,
        saveRecording: whileActive(saveRecording),
        subscribe(listener) {
            listeners.add(listener);
            return () => listeners.delete(listener);
        },
        setMode: whileActive(setMode), setTitle: whileActive(machine.setTitle),
        toggleVox: whileActive(toggleVox),
        start: whileActive(start), chooseMicrophone: whileActive(chooseMicrophone),
        cancelMicrophone: whileActive(cancelMicrophone), confirmMicrophone: whileActive(confirmMicrophone),
        pause: whileActive(pause), resume: whileActive(resume), stop: whileActive(stop),
        rewind: whileActive(machine.rewind), play: whileActive(play),
        beginning: machine.beginning, end: machine.end,
        send: whileActive(send), cancel: whileActive(cancelRecording), toggleSpeechRecognition: whileActive(toggleSpeechRecognition),
        restoreTake: whileActive(restoreTake),
        canOpenLocal, saveLocal: whileActive(saveLocal), openLocal: whileActive(openLocal),
        selectFileType: whileActive(selectFileType), selectFile: whileActive(selectFile),
        sendFile: whileActive(sendFile), cancelFile: whileActive(cancelFile),
        prepareSubmit: whileActive(prepareSubmit), selectTarget: whileActive(selectTarget),
        cancelSubmit: whileActive(cancelSubmit), submit: whileActive(() => submit()),
        saveRecipientDefault: whileActive(() => saveRecipientDefault()),
        sendRecording: whileActive(sendRecording), checkRouting, loadCategories, selectCategory: whileActive(selectCategory),
        loadDraft: whileActive(loadDraft), setDraftField: whileActive(setDraftField), saveDraft: whileActive(saveDraft),
        openCreated: () => !state.disposed && !switchingUser && openCreated(),
        toWorklist: () => !state.disposed && !switchingUser && toWorklist(), another: whileActive(another), dispose,
        attachPedal, hasDraft, prepare,
    };
    return controller;
}

const RECORDER_ACTIONS = ['start', 'pause', 'resume', 'stop', 'rewind', 'play', 'beginning', 'end', 'send', 'cancel'];
const REVIEW_SKIP_SECONDS = 5;
const CAPTURE_TOGGLE = { recording: 'pause', paused: 'resume' };
const TYPE_GRID = 'gap: var(--ui-space-2); align-items: stretch; width: 100%';
const TYPE_TILE = `${TOUCH}; display: grid; align-content: start; justify-items: start; justify-content: stretch; width: 100%; min-width: 0; padding: var(--ui-space-3); gap: var(--ui-space-1); text-align: left; white-space: normal; overflow-wrap: anywhere`;
const TYPE_COPY = `<strong>{{ type.label }}</strong>
              <span style="font-weight: 400">{{ type.description }}</span>
              <small v-if="type.hint" style="font-weight: 400">{{ type.hint }}</small>`;

const DRAFT_FIELD = 'display: grid; gap: var(--ui-space-1); margin-bottom: var(--ui-space-3); min-width: 0';

const DraftSendFields = {
    props: ['m', 'c'],
    emits: ['reload'],
    setup: () => ({ priorities: PRIORITY_OPTIONS }),
    template: `
  <div>
    <h2 style="margin: 0 0 var(--ui-space-3); font-size: 1.25rem">Versanddaten</h2>
    <p role="status" v-if="m.draft.loading">Entwurfsdaten werden geladen …</p>
    <button v-else-if="!m.draft.fields" type="button" class="button" style="${TOUCH}" @click="c.loadDraft()">Erneut laden</button>
    <form v-else class="draft-metadata" data-testid="draft-metadata" style="text-align: left" @submit.prevent="c.saveDraft()">
      <fieldset :disabled="!m.canEditDraft" style="min-width: 0">
        <legend class="sr-only">Versanddaten bearbeiten</legend>
        <label style="${DRAFT_FIELD}"><span>Titel</span>
          <input class="!border-ui-text-muted" style="${TOUCH}" required maxlength="200" :disabled="!m.draft.editActions.includes('rename')" :value="m.draft.fields.title" @input="c.setDraftField('title', $event.target.value)" />
        </label>
        <label style="${DRAFT_FIELD}"><span>Anmerkung</span>
          <textarea class="!border-ui-text-muted" style="${TOUCH}" maxlength="4000" rows="2" :disabled="!m.draft.editActions.includes('rename')" :value="m.draft.fields.notes" @input="c.setDraftField('notes', $event.target.value)"></textarea>
        </label>
        <div class="field-grid">
          <label style="${DRAFT_FIELD}"><span>Priorität</span>
            <select class="!border-ui-text-muted" style="${TOUCH}" :disabled="!m.draft.editActions.includes('priority')" :value="m.draft.fields.priority" @change="c.setDraftField('priority', Number($event.target.value))">
              <option v-for="p in priorities" :key="p.value" :value="p.value">{{ p.label }}</option>
            </select>
          </label>
          <label style="${DRAFT_FIELD}"><span>Frist</span>
            <input class="!border-ui-text-muted" style="${TOUCH}" type="date" :disabled="!m.draft.editActions.includes('priority')" :value="m.draft.fields.deadline_date" @input="c.setDraftField('deadline_date', $event.target.value)" />
            <small>Tagesende (Europe/Zurich)</small>
          </label>
        </div>
        <button v-if="m.draft.editActions.length" type="submit" class="button" style="${TOUCH}"
                :disabled="m.draft.editActions.includes('rename') && !m.draft.fields.title.trim()" data-testid="save-draft">Versanddaten speichern</button>
      </fieldset>
      <p role="status" style="margin: var(--ui-space-2) 0">{{ m.draft.saving ? 'Versanddaten werden gespeichert …' : m.draft.saved ? 'Versanddaten gespeichert.' : '' }}</p>
      <p data-testid="draft-acceptance" style="margin: var(--ui-space-2) 0 var(--ui-space-3)">Abnahme: {{ m.draft.acceptanceRequired === null ? 'Nicht verfügbar' : m.draft.acceptanceRequired ? 'Erforderlich' : 'Nicht erforderlich' }}</p>
    </form>
    <button v-if="m.draft.stale && !m.draft.loading" type="button" class="button" style="${TOUCH}"
            @click="$emit('reload')">Gespeicherten Stand laden</button>
  </div>`,
};

const AUDIENCE_DETAILS = `
  <details v-if="!recorderOnly" data-testid="recipient-audience"
           style="text-align: left; width: 100%; margin-bottom: var(--ui-space-3); overflow-wrap: anywhere">
    <summary class="focus-visible:outline focus-visible:outline-2 focus-visible:outline-ui-text"
             style="${TOUCH}; cursor: pointer; align-content: center">Wer sieht Ton und Text?</summary>
    <div style="margin-top: var(--ui-space-3)">
      <p v-if="m.draftVisibility && m.sendPreview" style="margin: 0 0 var(--ui-space-2)">{{ m.draftVisibility }}</p>
      <template v-if="m.audience?.length">
        <p v-if="m.submittedVisibility" data-testid="submitted-visibility" style="margin: 0">{{ m.submittedVisibility }}</p>
        <p v-else style="margin: 0">Aktuell bestätigte Zugriffe für das gewählte Ziel</p>
        <ul style="margin: var(--ui-space-2) 0; padding-inline-start: var(--ui-space-6); list-style: disc">
          <li v-for="(entry, index) in m.audience" :key="index">
            <strong>{{ entry.name }}</strong><template v-if="entry.teams.length"> ({{ entry.teams.join(', ') }})</template>
            · {{ entry.audio && entry.text ? 'Ton und Text' : entry.audio ? 'Ton' : 'Text' }}
          </li>
        </ul>
      </template>
      <p v-else style="margin: 0">{{ c.text.audienceUnknown }}</p>
    </div>
  </details>`;

export const RECORDING_TEMPLATE = `
<CorrectionView v-if="editingDraft" :client="client" :current-user="currentUser" :dictation-id="editingDraft"
                open-audio-edits @close="closeAudioEdits">
  <template #back-action="{ close }">
    <button type="button" class="button" style="${TOUCH}" data-testid="close" @click="close()">Zurück zur Aufnahme</button>
  </template>
</CorrectionView>
<section v-else ref="root" class="clinic-recording-view v8-page" :class="{ 'ploudrli-recorder': recorderScreen }" data-testid="clinic-recording-view" aria-labelledby="crv-title">
  <div class="clinic-recording-body">
    <component :is="SessionTransportNotice" v-if="!recorderOnly" :client="client" :vue="vue" class="mb-3" />
    <h1 id="crv-title" :class="{ 'sr-only': !recorderScreen }">{{ recorderTitle }}</h1>
    <span v-if="m.phase === 'recording' || m.phase === 'paused'" class="sr-only" data-testid="capture-status">{{ recorderTitle }}</span>
    <p v-if="!m.showStatusBySend" v-show="status" role="status" aria-live="polite" tabindex="-1" data-testid="status" class="recorder-status"
       :class="{ 'recorder-status-live': m.phase === 'recording' }"
       :style="m.phase === 'submitted' ? { fontSize: '1.25rem', fontWeight: 650 } : null"><span>{{ status }}</span><span
         v-if="m.uploadPercent !== null && status === c.text.sendingBytes" data-testid="upload-percent" aria-hidden="true"
         style="font-variant-numeric: tabular-nums">{{ ' ' + m.uploadPercent + ' %' }}</span><span
         v-if="m.slowUpload" data-testid="upload-slow" style="display: block; margin-top: var(--ui-space-2)">{{ m.slowUpload }}</span>{{ m.confirmedTarget ? ' ' : '' }}
      <span v-if="m.confirmedTarget" data-testid="send-receipt" style="display: block; font-size: 1rem; font-weight: normal; overflow-wrap: anywhere">Ziel: {{ m.confirmedTarget }}</span>
    </p>
    <button v-if="!recorderScreen && !choosingRecording && m.canChangeSpeechRecognition" type="button" role="switch" data-testid="recognition-switch"
            class="button quiet focus-visible:outline focus-visible:outline-2 focus-visible:outline-ui-text"
            :aria-checked="m.useSpeechRecognition" @click="c.toggleSpeechRecognition()"
            style="${TOUCH}; border-color: var(--ui-border); margin-bottom: var(--ui-space-3)">
      {{ c.text.recognition }} <span aria-hidden="true">{{ m.useSpeechRecognition ? c.text.recognitionOn : c.text.recognitionOff }}</span>
    </button>
    <p v-else-if="!recorderScreen && m.useSpeechRecognition !== null && (m.created || (!m.routing && ['sending', 'failed'].includes(m.phase)))"
       data-testid="recognition-status" style="margin: 0 0 var(--ui-space-3)">
      {{ c.text.recognition }} {{ m.useSpeechRecognition ? c.text.recognitionOn : c.text.recognitionOff }}
    </p>
    <div v-if="selectedType && m.mode === 'record' && !choosingRecording"
         :class="{ 'recorder-template': recorderScreen }" style="margin-bottom: var(--ui-space-4)">
      <p data-testid="recording-type" style="margin: 0; font-weight: 650">{{ selectedType.label }}</p>
      <p v-if="selectedType.hint" style="margin: var(--ui-space-2) 0 0">{{ selectedType.hint }}</p>
    </div>
    <div v-if="!m.isPrivate && m.recordingReceipt" role="status" style="margin-bottom: var(--ui-space-4); overflow-wrap: anywhere">
      <p v-if="m.message !== c.text.takeSendUnconfirmed" data-testid="receipt-saved" style="margin: 0; font-weight: 650">Aufnahme gespeichert</p>
      <p v-if="m.recordingReceipt.title || m.recordingReceipt.duration" style="margin: var(--ui-space-2) 0 0">
        <span v-if="m.recordingReceipt.title" data-testid="receipt-title">{{ m.recordingReceipt.title }}</span><template v-if="m.recordingReceipt.title && m.recordingReceipt.duration"> · </template><span v-if="m.recordingReceipt.duration" data-testid="receipt-duration" :aria-label="'Aufnahmedauer ' + m.recordingReceipt.duration">{{ m.recordingReceipt.duration }}</span>
      </p>
      <p v-if="m.recordingReceipt.availableServices" data-testid="receipt-services" style="margin: var(--ui-space-2) 0 0">{{ m.recordingReceipt.availableServices }}</p>
    </div>
    <template v-if="m.mode === 'record' && !m.created">
        <div v-if="choosingRecording" style="display: grid; justify-items: center; gap: var(--ui-space-2)">
          <h2 id="crv-record-types" tabindex="-1" style="margin: 0; font-size: 1.25rem">Was möchten Sie aufnehmen?</h2>
          <p v-if="routingHint" id="crv-record-routing" role="status" style="margin: 0">{{ routingHint }}</p>
          <p v-if="!m.captureAvailable" style="margin: 0">Aufnehmen ist hier nicht möglich.<template v-if="!recorderOnly"> Sie können eine Audiodatei hochladen.</template></p>
          <div class="grid equal" role="group" aria-labelledby="crv-record-types" style="${TYPE_GRID}">
            <template v-for="type in recordingTypes" :key="type.id">
              <button v-if="type.id === 'bericht'" type="button" class="button" data-testid="rec-start" :data-recording-type="type.id"
                      :aria-describedby="routingHint ? 'crv-record-routing' : undefined"
                      :disabled="!captureReady || !!m.routing" :aria-keyshortcuts="shortcuts.reportType"
                      @click="chooseType(type.id)" style="${TYPE_TILE}">${TYPE_COPY}</button>
              <button v-else type="button" class="button" :data-testid="'rec-start-' + type.id" :data-recording-type="type.id"
                      :disabled="!captureReady" :aria-keyshortcuts="shortcuts.privateStart"
                      @click="chooseType(type.id)" style="${TYPE_TILE}">${TYPE_COPY}</button>
            </template>
          </div>
          <a v-if="!recorderOnly" href="#/neu" data-testid="mode-file" :aria-disabled="!m.canSwitchMode || m.starting || undefined"
             @click.prevent="openFileMode" style="${LINK}; font-size: .875rem">oder Datei hochladen</a>
        </div>
        <template v-else-if="recorderScreen">
          <template v-if="preparingRecording">
            <template v-if="m.startError && !m.starting">
              <span class="recorder-mic-error" aria-hidden="true">
                <svg class="ui-icon" viewBox="0 0 24 24"><path :d="microphoneIcon" /></svg>
              </span>
              <p class="recorder-mic-help" aria-live="polite">{{ m.message }}</p>
            </template>
            <button type="button" class="button recorder-primary" :class="{ 'recorder-start': !m.startError || m.starting }"
                    data-testid="rec-begin" :aria-keyshortcuts="shortcuts.start" :disabled="!m.starting && !captureReady"
                    :aria-disabled="m.starting || undefined" @click="beginRecording">
              <svg v-if="!m.startError || m.starting" class="ui-icon" viewBox="0 0 24 24" aria-hidden="true"><path :d="icons.start" /></svg>
              <span>{{ m.startError && !m.starting ? (m.startError === 'start_failed' ? 'Aufnahme erneut starten' : 'Mikrofon prüfen und starten') : labels.start }}</span>
            </button>
            <div v-if="microphone" class="recorder-device" role="group" aria-labelledby="crv-microphone-label">
              <span id="crv-microphone-label">Mikrofon</span>
              <details class="recorder-devices" @keydown.esc.stop="closeMicrophones">
                <summary class="button" aria-labelledby="crv-microphone-label crv-microphone-choice">
                  <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true"><path :d="microphoneIcon" /></svg>
                  <span id="crv-microphone-choice">{{ microphoneLabel }}</span>
                </summary>
                <button v-for="device in [{ deviceId: '', label: 'Standardmikrofon' }, ...m.microphoneOptions]" :key="device.deviceId"
                        type="button" class="button" :aria-pressed="device.deviceId === m.selectedMicrophoneId"
                        :disabled="!captureReady || m.starting" @click="selectMicrophone(device.deviceId, $event)">
                  <span>{{ device.label }}</span>
                </button>
                <button v-if="m.needsMicrophoneAccess" type="button" class="button quiet"
                        :disabled="!captureReady || m.starting" @click="microphone.requestAccess()">
                  Mikrofonzugriff erlauben
                </button>
              </details>
            </div>
          </template>
          <output v-else class="recorder-elapsed" aria-label="Aufnahmedauer" aria-live="off" data-testid="elapsed">{{ elapsed }}</output>
          <div v-if="!m.startError || !preparingRecording" class="recorder-signal" :class="{ 'recorder-signal-active': !preparingRecording }">
            <span v-if="preparingRecording" aria-hidden="true">Mikrofonpegel</span>
            <div class="recorder-meter" aria-hidden="true" data-testid="recorder-meter-bars">
              <span v-for="step in 24" :key="step" :class="{ 'is-lit': filledMeter >= step }"
                    :style="!preparingRecording && filledMeter >= step ? { blockSize: (4 + step * 2) + 'px' } : null"></span>
            </div>
            <div class="recorder-level-source">${RECORD_LEVEL_TEMPLATE}</div>
          </div>
          <a v-if="preparingRecording && !recorderOnly" href="#/neu" class="button recorder-upload" data-testid="mode-file"
             :aria-disabled="!m.canSwitchMode || m.starting || undefined" @click.prevent="openFileMode">
            <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 16V3m-5 5l5-5 5 5M4 15v5h16v-5" /></svg>{{ c.text.modeFile }}
          </a>
          <template v-if="!preparingRecording">
            <div class="recorder-actions">
              <button v-if="m.phase === 'paused'" type="button" class="button recorder-primary" data-testid="rec-resume" :aria-keyshortcuts="shortcuts.resume" @click="c.resume()">
                <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true"><path :d="icons.resume" /></svg>{{ labels.resume }}
              </button>
              <button type="button" class="button" :class="{ 'recorder-primary': m.phase === 'recording' }" data-testid="rec-stop" :aria-keyshortcuts="shortcuts.stop" @click="c.stop()">
                <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true"><path :d="icons.stop" /></svg>{{ labels.stop }}
              </button>
              <button v-if="m.phase === 'recording'" type="button" class="button" data-testid="rec-pause" :aria-keyshortcuts="shortcuts.pause" @click="c.pause()">
                <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true"><path :d="icons.pause" /></svg>{{ labels.pause }}
              </button>
            </div>
            <p class="recorder-device-in-use">
              <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true"><path :d="microphoneIcon" /></svg>{{ m.activeMicrophone }}
            </p>
          </template>
        </template>
        <div v-else-if="m.phase === 'review' || m.phase === 'failed'"
             style="display: grid; justify-items: center; gap: var(--ui-space-3)">
          <audio v-if="!m.created && previewUrl" :key="previewUrl" :ref="bindReview" controls controlslist="nodownload" preload="metadata" :src="previewUrl" aria-label="Aufnahme anhören"
                 @contextmenu.prevent
                 @loadedmetadata="loadReview" @durationchange="c.machine.syncPlayback()" @seeked="finishDurationProbe"
                 @play="c.machine.syncPlayback()" @pause="c.machine.syncPlayback()" @ended="c.machine.syncPlayback()"
                 @error="c.machine.playbackFailed()" style="width: 100%; min-height: 3rem"></audio>
          <p v-if="m.plannedDestination && !m.canSaveRecording" data-testid="send-destination" style="margin: 0; overflow-wrap: anywhere">{{ m.plannedDestination }}</p>
          <p v-if="m.localVisibility" data-testid="local-visibility" style="margin: 0">{{ m.localVisibility }}</p>
          <button type="button" class="button primary" style="${TOUCH}; width: 100%; font-size: 1rem" data-testid="rec-send" :disabled="!!m.routing && !m.isPrivate" :aria-keyshortcuts="shortcuts.send" @click="c.sendRecording()">
            {{ m.recordActionLabel }}
          </button>
          <button v-if="!m.created" type="button" class="button quiet" style="${TOUCH}; font-size: .875rem"
                  data-testid="rec-cancel" @click="discard">Neu aufnehmen</button>
          <div v-if="!m.created && previewUrl" style="display: grid; gap: var(--ui-space-1); width: 100%; text-align: left; font-size: .875rem">
            <span id="crv-output-label">Wiedergabegerät</span>
            <div role="group" aria-labelledby="crv-output-label" data-testid="rec-output" style="display: grid; gap: var(--ui-space-1)">
              <button type="button" class="button" :class="{ accent: outputSupported && outputId === '' }" :aria-pressed="outputId === ''"
                      :disabled="!outputSupported" data-testid="rec-output-default" @click="chooseOutput('')" style="${TOUCH}; justify-content: flex-start">Systemstandard</button>
              <button v-for="(d, i) in outputs" :key="d.deviceId" type="button" class="button" :class="{ accent: outputId === d.deviceId }"
                      :aria-pressed="outputId === d.deviceId" :disabled="!outputSupported" data-testid="rec-output-device" @click="chooseOutput(d.deviceId)"
                      style="${TOUCH}; justify-content: flex-start; min-width: 0; overflow-wrap: anywhere">{{ d.label || ('Ausgabegerät ' + (i + 1)) }}</button>
            </div>
            <p v-if="!outputSupported" data-testid="rec-output-note" style="margin: 0; color: var(--ui-text-muted, var(--ui-text))">Dieser Browser verwendet für die Wiedergabe immer den Systemausgang.</p>
          </div>
          <button v-if="m.phase === 'review' && recorder.hasRecoveredAudio?.()" type="button" class="button" style="${TOUCH}" @click="c.start(m.recordingType)">Weiter aufnehmen</button>
          <template v-if="!m.isPrivate">${AUDIENCE_DETAILS}</template>
        </div>
        <div v-if="!recorderOnly && (m.canOpenLocal || m.canSaveLocal)" class="actions" style="justify-content: center; margin-top: var(--ui-space-3)">
          <button v-if="m.canSaveLocal" type="button" class="button" style="${TOUCH}" data-testid="rec-save-file"
                  aria-describedby="crv-local-hint" @click="c.saveLocal()">Als Datei speichern</button>
          <button v-if="m.canOpenLocal" type="button" class="button quiet" style="${TOUCH}" data-testid="rec-open-file"
                  @click="chooseLocal">Aufnahmedatei öffnen</button>
          <input v-if="m.canOpenLocal" ref="localPicker" type="file" accept="audio/*,.webm" hidden @change="pickLocal" />
        </div>
        <p v-if="!recorderOnly && m.canSaveLocal" id="crv-local-hint" style="margin-top: var(--ui-space-2); font-size: .875rem">{{ c.text.localFileHint }}</p>
        <details v-if="microphone && m.canSwitchMicrophone" class="recorder-settings"
             style="display: grid; gap: var(--ui-space-2); width: 100%; max-width: 20rem; margin: var(--ui-space-4) auto 0; text-align: left">
          <summary>Mikrofon wechseln</summary>
          <div ref="microphonePicker" role="group" aria-labelledby="crv-active-microphone-label"
               style="display: grid; gap: var(--ui-space-2)">
            <span id="crv-active-microphone-label">Mikrofon</span>
            <button v-for="device in [{ deviceId: '', label: 'Standardmikrofon' }, ...m.microphoneOptions]" :key="device.deviceId"
                    type="button" class="button" :class="{ accent: device.deviceId === m.selectedMicrophoneId }"
                    :aria-pressed="device.deviceId === m.selectedMicrophoneId"
                    :disabled="m.microphoneSwitching" @click="c.chooseMicrophone(device.deviceId)"
                    style="${TOUCH}; white-space: normal; overflow-wrap: anywhere">
              {{ device.label }}
            </button>
          </div>
          <div v-if="m.canSwitchMicrophone && m.pendingMicrophone !== null" role="group" aria-labelledby="crv-microphone-prompt"
               @keydown.esc.stop="finishMicrophoneChoice(false)">
            <p id="crv-microphone-prompt" role="status" style="margin: 0 0 var(--ui-space-2)">
              Zu „{{ m.pendingMicrophoneLabel }}“ wechseln? Der bisherige Ton bleibt erhalten.
            </p>
            <div class="actions">
              <button type="button" class="button primary" :disabled="m.microphoneSwitching" @click="finishMicrophoneChoice(true)" style="${TOUCH}">
                {{ m.microphoneSwitching ? 'Mikrofon wird geöffnet …' : 'Mikrofon wechseln' }}
              </button>
              <button type="button" class="button quiet" :disabled="m.microphoneSwitching" @click="finishMicrophoneChoice(false)" style="${TOUCH}">Abbrechen</button>
            </div>
          </div>
        </details>
        <details v-if="!choosingRecording" class="recorder-settings">
          <summary>Aufnahmeeinstellungen</summary>
          <div class="recorder-settings-fields">
            <button type="button" role="switch" class="button" :class="{ accent: m.voxEnabled }" data-testid="vox-toggle"
                    aria-label="Stimmsteuerung" aria-describedby="vox-status" :aria-checked="m.voxEnabled"
                    :disabled="!m.canToggleVox" @click="c.toggleVox()" style="${TOUCH}">
              {{ c.text.vox }}: {{ m.voxEnabled ? 'Ein' : 'Aus' }}
            </button>
            <small id="vox-status" class="hint" data-testid="vox-status">{{ m.voxStatus }}</small>
            <button v-if="preparingRecording && m.canChangeSpeechRecognition && !['sitzung', 'patientengespraech'].includes(chosenType)"
                    type="button" role="switch" class="button quiet" data-testid="recognition-switch"
                    :disabled="m.starting" :aria-checked="m.useSpeechRecognition" @click="c.toggleSpeechRecognition()" style="${TOUCH}">
              {{ c.text.recognition }} <span aria-hidden="true">{{ m.useSpeechRecognition ? c.text.recognitionOn : c.text.recognitionOff }}</span>
            </button>
            <details v-if="preparingRecording && microphone?.formats?.length > 1"
                     data-testid="capture-format" style="width: 100%; max-width: 20rem; margin: var(--ui-space-4) auto 0; text-align: left">
              <summary class="focus-visible:outline-ui-text" style="${TOUCH}; align-content: center; cursor: pointer">
                Aufnahmeformat ({{ microphone.formats.find(format => format.mimeType === microphone.mimeType)?.label || 'Automatisch' }})
              </summary>
              <div class="actions" role="group" aria-label="Aufnahmeformat" style="margin-top: var(--ui-space-2)">
                <button type="button" class="button" :aria-pressed="!microphone.mimeType" :disabled="!captureReady || m.starting"
                        @click="microphone.selectFormat('')" style="${TOUCH}">Automatisch</button>
                <button v-for="format in microphone.formats" :key="format.mimeType" type="button" class="button"
                        :aria-pressed="format.mimeType === microphone.mimeType" :disabled="!captureReady || m.starting"
                        @click="microphone.selectFormat(format.mimeType)" style="${TOUCH}">{{ format.label }}</button>
              </div>
            </details>
            <button v-if="preparingRecording" type="button" class="button quiet" :disabled="m.starting" style="${TOUCH}"
                    @click="chosenType = null">Vorlage ändern</button>
          </div>
        </details>
        <p v-if="recorderScreen" class="recorder-location">Verarbeitungsort nicht bestätigt</p>
      </template>
      <div v-else-if="!m.created && !recorderOnly" style="display: grid; gap: var(--ui-space-3); text-align: left">
        <h2 v-if="!m.file" id="crv-file-types" tabindex="-1" style="margin: 0; font-size: 1.25rem">Was enthält die Audiodatei?</h2>
        <p v-if="!m.file && routingHint" id="crv-file-routing" role="status" style="margin: 0">{{ routingHint }}</p>
        <div v-if="!m.file" class="grid equal" role="group" aria-labelledby="crv-file-types" style="${TYPE_GRID}">
          <button v-for="type in recordingTypes" :key="type.id" type="button" class="button"
                  :class="{ accent: m.recordingType === type.id }" :aria-pressed="m.recordingType === type.id"
                  :data-testid="'file-type-' + type.id" :disabled="!m.canSelectFile || (type.id === 'bericht' && !!m.routing)"
                  :aria-describedby="type.id === 'bericht' && routingHint ? 'crv-file-routing' : undefined"
                  @click="c.selectFileType(type.id)" style="${TYPE_TILE}">${TYPE_COPY}</button>
        </div>
        <input ref="filePicker" id="crv-file" type="file" accept="audio/*,.dss,.ds2" hidden aria-label="Datei auswählen"
               :disabled="!selectedType || !m.canSelectFile" @change="pick" />
        <div v-if="m.file" data-testid="file-confirmation" style="display: grid; gap: var(--ui-space-2); min-width: 0">
          <h2 ref="fileHeading" tabindex="-1" style="margin: 0; font-size: 1.25rem">Ausgewählte Datei</h2>
          <p data-testid="file-name" style="margin: 0; overflow-wrap: anywhere">{{ m.file.name }}</p>
          <p style="margin: 0">{{ selectedType.label }}</p>
          <p data-testid="file-destination" style="margin: 0; overflow-wrap: anywhere">{{ m.fileDestination }}</p>
          <p v-if="!m.isPrivate" style="margin: 0">Der Bericht wird als Entwurf gespeichert. Sie reichen ihn separat ein.</p>
        </div>
        <div v-if="m.file" class="actions">
          <button type="button" class="button primary" style="${TOUCH}" data-testid="file-upload"
                  :disabled="!selectedType || !m.canUpload" @click="c.sendFile()">{{ m.uploadLabel }}</button>
          <button type="button" class="button quiet" style="${TOUCH}" data-testid="file-cancel"
                  :disabled="!m.canCancelFile" @click="cancelSelection">Abbrechen</button>
        </div>
        <div v-else class="actions">
          <button ref="fileChooseButton" type="button" class="button primary" style="${TOUCH}"
                  :disabled="!selectedType || !m.canSelectFile" @click="filePicker?.click()">Datei auswählen</button>
          <button type="button" class="button quiet" style="${TOUCH}" data-testid="file-back"
                  :disabled="!m.canSwitchMode" @click="backToRecorder">Zurück zur Aufnahme</button>
        </div>
      </div>
      <div v-if="m.privateSaved && m.created" data-testid="created" style="display: grid; justify-items: center; gap: var(--ui-space-2)">
        <span class="sr-only" data-testid="created-id">{{ m.created.dictationId }}</span>
        <p role="status" data-testid="private-saved" style="margin: 0; font-size: 1.25rem; font-weight: 650">{{ c.text.privateSaved }}</p>
        <a v-if="!recorderOnly" :href="'#/diktat/' + m.created.dictationId" data-testid="open-created" style="${LINK}" @click.prevent="c.openCreated()">Aufnahme öffnen</a>
        <a v-if="!recorderOnly" href="#/neu" data-testid="another" style="${LINK}" @click.prevent="c.another()">{{ c.text.another }}</a>
      </div>
      <div v-else-if="m.created && !m.isPrivate" data-testid="created">
        <p v-if="!m.directSend && !m.retryingTake && m.phase === 'sent' && m.plannedDestination" data-testid="send-destination"
           style="margin: 0; overflow-wrap: anywhere">{{ m.plannedDestination }}</p>
        <draft-send-fields v-if="m.draft && !m.retryingTake && !['retryPending', 'submitted', 'notDraft'].includes(m.phase)" :m="m" :c="c" @reload="reloadDraft" />
        <required-categories v-if="!m.retryingTake && !['retryPending', 'submitting'].includes(m.phase) && m.categories.length && m.canSubmit"
                             :items="m.categories" :disabled="!m.canSelectCategory" @select="c.selectCategory" />
        <span class="sr-only" data-testid="created-id">{{ m.created.dictationId }}</span>
        <p v-if="m.showStatusBySend" role="status" aria-live="polite" tabindex="-1" data-testid="status" style="margin: 0 0 var(--ui-space-2)">{{ status }}</p>
        <template v-if="!m.privateTake && !m.sendPreview">${AUDIENCE_DETAILS}</template>
        <p v-if="!recorderOnly" role="status" data-testid="default-notice" style="margin: 0">{{ m.defaultNotice }}</p>
        <fieldset v-if="m.sendPreview" :disabled="protecting()" data-testid="send-preview" style="display: grid; gap: var(--ui-space-3); margin: 0 0 var(--ui-space-3); border: 0; padding: 0; min-inline-size: 0">
          <h2 ref="previewHeading" tabindex="-1" style="margin: 0">Diktat einreichen</h2>
          <p v-if="m.sendPreview.default_label" style="margin: 0; overflow-wrap: anywhere">
            Vorgabe <strong data-testid="send-default">{{ m.sendPreview.default_label }}</strong>
          </p>
          <p v-else style="margin: 0">{{ c.text.targetUnavailable }}</p>
          <template v-if="m.sendPreview.options.length">
            <label for="crv-send-target" style="text-align: left">{{ m.sendPreview.default_label ? 'Anderes Ziel wählen' : 'Ziel wählen' }}</label>
            <select id="crv-send-target" :value="m.selectedTarget" :disabled="m.retrySend || m.savingDefault || m.phase === 'submitting'"
                    @change="c.selectTarget(Number($event.target.value))" style="${TOUCH}; min-width: 0; border-color: var(--ui-text-muted)">
              <option :value="-1" :disabled="!m.sendPreview.default_label">{{ m.sendPreview.default_label ? 'Vorgabe verwenden' : 'Bitte wählen' }}</option>
              <option v-for="(target, index) in m.sendPreview.options" :key="index" :value="index">{{ target.label }}</option>
            </select>
          </template>
          ${AUDIENCE_DETAILS}
          <div class="actions" style="justify-content: center">
            <button v-if="m.sendPreview.default_label || m.sendPreview.options.length" type="button" class="button primary"
                    style="${TOUCH}" :disabled="!m.canConfirm" @click="c.submit()">{{ m.retrySend && m.phase !== 'submitting' ? 'Erneut einreichen' : 'Jetzt einreichen' }}</button>
            <button v-if="!m.retrySend" type="button" class="button quiet" style="${TOUCH}"
                    :disabled="m.phase === 'submitting' || m.savingDefault" @click="c.cancelSubmit()">{{ c.text.cancel }}</button>
          </div>
          <div v-if="!recorderOnly && m.sendPreview.options.length && !m.retrySend" class="actions" role="group"
               aria-label="Standard für künftige Diktate" style="justify-content: center; padding-top: var(--ui-space-3); border-top: 1px solid var(--ui-border)">
            <button type="button" class="button quiet" style="${TOUCH}" :disabled="!m.canSaveDefault" @click="c.saveRecipientDefault()">Als Standard speichern</button>
          </div>
        </fieldset>
        <div v-else-if="!m.routing && m.canSubmit && (m.retryingTake || m.directSend) && m.phase !== 'retryPending'"
             style="display: grid; justify-items: center; gap: var(--ui-space-3)">
          <p v-if="m.plannedDestination" data-testid="send-destination" style="margin: 0; overflow-wrap: anywhere">{{ m.plannedDestination }}</p>
          <button type="button" class="button primary" style="${TOUCH}; width: 100%; font-size: 1rem" data-testid="rec-send" :disabled="protecting()" :aria-keyshortcuts="shortcuts.send" @click="c.sendRecording()">{{ m.recordActionLabel }}</button>
        </div>
        <div v-else-if="m.mode === 'record' && m.phase === 'submitted'" style="display: grid; justify-items: center; gap: var(--ui-space-2)">
          <button v-if="!recorderOnly" type="button" class="button primary" data-testid="open-created" style="${TOUCH}; width: 100%; font-size: 1rem" @click="c.openCreated()">Diktat öffnen</button>
          <a v-if="!recorderOnly" href="#/neu" data-testid="another" style="${LINK}" @click.prevent="c.another()">{{ c.text.title }}</a>
        </div>
        <template v-else-if="!m.directSend && !m.retryingTake && m.phase !== 'retryPending'">
          <details v-if="m.canSubmit" class="draft-protection" style="margin-bottom: var(--ui-space-3); text-align: left">
            <summary style="${TOUCH}; cursor: pointer; align-content: center">Diktat-Schutz (optional)</summary>
            <component :is="Protection" ref="protection" :key="m.created.dictationId"
                       :client="client" :dictation-id="m.created.dictationId" />
          </details>
          <fieldset class="actions" :disabled="protecting()" style="justify-content: center; border: 0; padding: 0; margin: 0; min-inline-size: 0">
            <button v-if="!m.privateTake && !m.sendPreview && !['submitted', 'notDraft'].includes(m.phase)" ref="submitOpener"
                    type="button" class="button primary" style="${TOUCH}" data-testid="submit-draft" :aria-keyshortcuts="shortcuts.send" :disabled="!m.canSubmit || m.categoriesLoading"
                    @click="c.prepareSubmit()">{{ recorderOnly ? 'Senden' : c.text.submit }}</button>
            <a v-if="!recorderOnly" :href="'#/diktat/' + m.created.dictationId" data-testid="open-created" style="${LINK}" :aria-disabled="protecting()" @click.prevent="!protecting() && c.openCreated()">{{ m.mode === 'file' ? c.text.open : 'Diktat öffnen' }}</a>
            <template v-if="!m.sendPreview && m.phase !== 'checkingTarget'">
              <button v-if="!recorderOnly && m.mode === 'file'" type="button" class="button" style="${TOUCH}" data-testid="to-worklist" @click="c.toWorklist()">{{ c.text.toWorklist }}</button>
              <button v-if="!recorderOnly" type="button" class="button" style="${TOUCH}" data-testid="another" :disabled="m.draft?.saving || m.draft?.loading || m.phase === 'submitting'" @click="c.another()">{{ c.text.title }}</button>
            </template>
          </fieldset>
        </template>
      </div>
    <div v-if="m.mode === 'record'" style="margin-block-start: var(--ui-space-3); font-size: .875rem">
      <button v-if="!m.created && m.handmic.available" type="button" class="button quiet" style="${TOUCH}" data-testid="handmic-pair"
              :disabled="!m.authorized || !m.handmic.canPair" @click="c.handmic.pair()">{{ c.text.pairHandmic }}</button>
      <p role="status" aria-live="polite" data-testid="handmic-status" style="margin: 0">{{ m.handmic.message }}</p>
    </div>
    <div v-if="!m.isPrivate && m.canSaveRecording" style="margin-top: var(--ui-space-3)">
      <button type="button" class="button" style="${TOUCH}; width: 100%" data-testid="rec-save-draft" @click="c.saveRecording()">
        {{ m.phase === 'review' ? 'Entwurf sichern' : c.text.retrySave }}
      </button>
    </div>
    <div v-if="!recorderOnly && !m.isPrivate && m.editableDraftId" class="actions" style="justify-content: center; margin-top: var(--ui-space-3)">
      <button ref="audioEditButton" type="button" class="button" style="${TOUCH}"
              data-testid="edit-created-audio" @click="openAudioEdits">Audio bearbeiten</button>
    </div>
  </div>
</section>`;


export const RecordingView = {
    name: 'ClinicRecordingView',
    components: { CorrectionView, DraftSendFields, RequiredCategories },
    emits: ['open', 'worklist', 'take'],
    props: {
        client: { type: Object, default: null },
        currentUser: { type: Object, required: true },
        recorder: { type: Object, required: true },
        uploadFile: { type: Function, required: true },
        player: { type: Object, default: null },
        authorized: { type: Function, default: null },
        vue: { type: Object, default: null },
        microphone: { type: Object, default: null },
        recorderOnly: Boolean,
        active: { type: Boolean, default: true },
        target: { type: Object, default: null },
    },
    setup(props, ctx) {
        const V = props.vue || (typeof window !== 'undefined' ? window.Vue : null);
        if (!V) throw new Error('Vue is required to mount the recording view');
        const registerSwitch = V.inject?.('clinicUserSwitch', null);
        let unregisterSwitch;
        const emit = (name, payload) => { if (ctx && typeof ctx.emit === 'function') ctx.emit(name, payload); };
        const history = globalThis.window?.history;
        const accountId = props.currentUser.id;
        const authorized = () => props.currentUser?.id === accountId && props.authorized?.() !== false;
        const c = createRecordingViewController({
            client: props.client,
            currentUser: props.currentUser,
            recorder: props.recorder,
            uploadFile: props.uploadFile,
            player: props.player,
            hid: globalThis.navigator?.hid,
            focusedRecordingType: () => root.value?.querySelector('[data-recording-type]:focus:enabled')?.dataset.recordingType,
            microphone: props.microphone,
            recorderOnly: () => props.recorderOnly === true,
            authorized,
            oneButton: true,
            draftMetadata: true,
            draftId: props.target ? (props.target.append ? null : props.target.id)
                : (history?.state?.recordingDraftAccount === props.currentUser.id ? history.state.recordingDraftId : null),
            appendDraftId: props.target?.append ? props.target.id : null,
            onDraft: (id) => {
                if (props.active) history?.replaceState({ ...history.state, recordingDraftId: id,
                    recordingDraftAccount: id ? props.currentUser.id : null }, '');
            },
            preflightOnMount: true,
            preflightPath: '/api/clinic/v1/recording-takes/preflight',
            onOpen: (payload) => emit('open', payload),
            onWorklist: () => emit('worklist'),
        });
        const level = V.ref(0);
        const recordLevel = createRecordLevelController({
            level,
            readLevel: () => props.recorder.readLevel?.() ?? 0,
        });
        const tick = V.ref(0);
        const off = c.subscribe(() => {
            tick.value += 1;
            recordLevel.sync(c.machine.getState().phase);
            const phase = c.machine.getState().phase;
            if (props.active === false && phase === 'recording') c.machine.pauseActiveMedia(phase);
            const model = c.model();
            emit('take', {
                open: ['recording', 'paused', 'review', 'failed', 'sending'].includes(phase),
                busy: phase === 'sending' || ['submitting', 'checkingTarget', 'retryPending'].includes(model.phase),
                privateTake: model.privateTake,
            });
        });
        V.watch?.(() => props.active, (active) => {
            if (active === false) c.machine.pauseActiveMedia(c.machine.getState().phase);
        });
        ctx?.expose?.({
            resumeTake: (send) => {
                if (c.machine.getState().phase === 'paused') return send ? c.stop() : c.resume();
            },
            restoreTake: c.restoreTake,
        });
        const m = V.computed(() => (tick.value, c.model()));
        V.watch?.(authorized, () => c.handmic.sync());
        const root = V.ref(null);
        const filePicker = V.ref(null);
        const fileHeading = V.ref(null);
        const fileChooseButton = V.ref(null);
        V.watch?.(() => props.recorderOnly && m.value.mode === 'file' && m.value.canSwitchMode, (returnToRecording) => {
            if (returnToRecording) c.setMode('record');
        });
        async function pick({ target }) {
            const file = target.files?.[0];
            target.value = '';
            if (file && c.selectFile(file).ok) {
                await V.nextTick();
                fileHeading.value?.focus();
            }
        }
        async function cancelSelection() {
            if (!c.cancelFile().ok) return;
            await V.nextTick();
            fileChooseButton.value?.focus();
        }
        const previewHeading = V.ref(null);
        const submitOpener = V.ref(null);
        V.watch?.(() => !!m.value.sendPreview, (open) => {
            (open ? previewHeading.value : submitOpener.value)?.focus();
        }, { flush: 'post' });
        const localPicker = V.ref(null);
        const microphonePicker = V.ref(null);
        async function finishMicrophoneChoice(confirm) {
            if (confirm) await c.confirmMicrophone();
            else c.cancelMicrophone();
            await V.nextTick();
            microphonePicker.value?.querySelector('[aria-pressed="true"]')?.focus();
        }
        const protection = V.ref(null);
        const Protection = { ...DictationProtectionComponent(V), mounted() { void this.model.load(); } };
        const protecting = () => protection.value?.model.state.status === 'busy';
        const editingDraft = V.ref(null);
        const audioEditButton = V.ref(null);
        const recordingTypes = props.target?.append ? RECORDING_TYPES.filter(({ id }) => id === REPORT) : RECORDING_TYPES;
        const chosenType = V.ref(null);
        const selectedType = V.computed(() => recordingTypes.find(({ id }) => id === (m.value.recordingType || chosenType.value)));
        const preparingRecording = V.computed(() => ['title', 'ready'].includes(m.value.phase));
        const choosingRecording = V.computed(() => preparingRecording.value && !selectedType.value);
        const recorderScreen = V.computed(() => m.value.mode === 'record' && !m.value.created
            && (preparingRecording.value ? !choosingRecording.value : ['recording', 'paused'].includes(m.value.phase)));
        const recorderTitle = V.computed(() => {
            if (!recorderScreen.value) return TEXT.title;
            if (m.value.phase === 'paused') return 'Aufnahme pausiert';
            if (m.value.phase === 'recording') return PHASE_CAPTIONS.recording;
            if (!m.value.startError || m.value.starting) return PHASE_CAPTIONS.ready;
            return m.value.startError === 'start_failed' ? 'Aufnahme konnte nicht starten' : 'Mikrofon nicht verfügbar';
        });
        const microphoneLabel = V.computed(() => m.value.microphoneOptions.find(({ deviceId }) => deviceId === m.value.selectedMicrophoneId)?.label
            || 'Standardmikrofon');
        const captureReady = V.computed(() => m.value.captureAvailable !== false
            && (m.value.starting || m.value.canStart)
            && (chosenType.value !== REPORT || !m.value.routing));
        const routingHint = V.computed(() => m.value.routing ? `Bericht: ${c.text[m.value.routing]}` : '');
        const status = V.computed(() => {
            const { mode, routing, message, starting, privateSaved, created } = m.value;
            if (privateSaved || (routing && message === c.text[routing]
                && (!created && (mode === 'file' || choosingRecording.value)))) return '';
            if (recorderScreen.value) {
                if (starting) return 'Mikrofon wird geprüft …';
                if (message && (!m.value.startError || message === TEXT.denied || (routing && message === TEXT[routing]))) return message;
                if (m.value.phase === 'recording') return 'Mikrofon zeichnet auf';
                if (m.value.phase === 'paused') return 'Die Aufnahme ist unterbrochen.';
                if (chosenType.value === REPORT && routing) return TEXT[routing];
                return m.value.startError ? 'Aufnahmen sind noch nicht möglich.' : 'Mikrofon wird beim Start geprüft.';
            }
            if (choosingRecording.value && m.value.startError) return '';
            return message;
        });
        const focusTarget = V.computed(() => {
            const { mode, phase, created, privateSaved, retryingTake } = m.value;
            if (privateSaved || phase === 'submitted' || phase === 'notDraft') return '[data-testid="open-created"]';
            if (retryingTake || (mode === 'record' && !created && ['review', 'failed'].includes(phase))) return '[data-testid="rec-send"]';
            if (created) return '[data-testid="submit-draft"]:not(:disabled), [data-testid="open-created"]';
            if (mode === 'file' && phase !== 'sending') return '#crv-file-types';
            if (mode === 'record' && choosingRecording.value) return '#crv-record-types';
            if (mode === 'record' && preparingRecording.value) return '[data-testid="rec-begin"]';
            if (phase === 'recording') return '[data-testid="rec-pause"]';
            if (phase === 'paused') return '[data-testid="rec-resume"]';
            return '[data-testid="status"]';
        });
        // Restore focus only when a state change removes or disables its current control.
        V.watch?.(focusTarget, async (target) => {
            const section = root.value;
            const doc = section?.ownerDocument;
            const focused = doc?.activeElement;
            if (!focused || !section.contains(focused)) return;
            await V.nextTick();
            if (doc.activeElement !== doc.body && doc.activeElement !== focused) return;
            if (section.contains(focused) && !focused.disabled && focused.getClientRects().length
                && focused.dataset.testid !== 'status') return;
            const enteringCapture = ['recording', 'paused'].includes(m.value.phase)
                && !['rec-pause', 'rec-resume'].includes(focused.dataset.testid);
            section.querySelector(enteringCapture ? '[data-testid="rec-stop"]' : target)?.focus();
        });
        const canStartCapture = () => captureReady.value && !m.value.starting;
        const canStartType = (type) => recordingTypes.some(({ id }) => id === type) && canStartCapture() && (type !== REPORT || !m.value.routing);
        function chooseType(type) {
            if (choosingRecording.value && canStartType(type)) chosenType.value = type;
        }
        async function beginRecording() {
            const type = selectedType.value?.id;
            if (!preparingRecording.value || !canStartType(type)) return;
            const result = await c.start(type);
            if (result.ok) chosenType.value = null;
        }
        function closeMicrophones(event) {
            const details = event.currentTarget.closest('details');
            details.open = false;
            details.querySelector('summary').focus();
        }
        function selectMicrophone(deviceId, event) {
            props.microphone.select(deviceId);
            closeMicrophones(event);
        }
        function openFileMode() {
            if (!props.recorderOnly && m.value.canSwitchMode && !m.value.starting) {
                chosenType.value = null;
                c.setMode('file');
            }
        }
        function openAudioEdits() {
            editingDraft.value = c.model().editableDraftId;
        }
        function closeAudioEdits() {
            editingDraft.value = null;
            V.nextTick(() => audioEditButton.value?.focus());
        }
        const reviewSource = () => props.player ? null : props.recorder.reviewSource?.();
        let probingDuration = false;
        const outputSupported = V.ref(false);
        const outputs = V.ref([]);
        const outputId = V.ref('');
        let reviewMedia = null;
        let switchingMedia = null;
        async function chooseOutput(deviceId) {
            const media = reviewMedia;
            if (!outputSupported.value || switchingMedia === media) return;
            switchingMedia = media;
            try {
                await media.setSinkId(deviceId);
                if (reviewMedia === media) outputId.value = deviceId;
            } catch {
                if (reviewMedia !== media) return;
                if (media.sinkId && deviceId) {
                    try { await media.setSinkId(''); } catch { /* Keep the actual sink if fallback fails. */ }
                }
                if (reviewMedia === media) outputId.value = media.sinkId || '';
            } finally {
                if (switchingMedia === media) switchingMedia = null;
            }
        }
        async function listOutputs(media) {
            try {
                const all = await globalThis.navigator?.mediaDevices?.enumerateDevices?.();
                if (reviewMedia === media) {
                    outputs.value = (all || []).filter((d) => d.kind === 'audiooutput' && d.deviceId && d.deviceId !== 'default');
                }
            } catch {
                // The system output stays available when the browser cannot list devices.
            }
        }
        function bindReview(media) {
            if (reviewMedia === media) return;
            reviewMedia = media;
            outputs.value = [];
            outputSupported.value = !!media && typeof media.setSinkId === 'function';
            if (outputSupported.value) {
                void listOutputs(media);
                if (outputId.value) void chooseOutput(outputId.value);
            } else if (!media) {
                probingDuration = false;
                c.machine.setPlayer(null);
            }
        }
        function loadReview({ currentTarget: media }) {
            if (media.duration === Infinity) {
                probingDuration = true;
                media.currentTime = Number.MAX_SAFE_INTEGER;
            } else {
                c.machine.setPlayer(media);
            }
        }
        function finishDurationProbe({ currentTarget: media }) {
            if (!probingDuration) return;
            probingDuration = false;
            media.currentTime = 0;
            c.machine.setPlayer(media);
        }
        let doc;
        const { state: keyBindings } = useKeyBindings(V, props.client, () => props.currentUser.id);
        const enabled = (id) => m.value.controls.some((control) => control.id === id && !control.disabled);
        const filledMeter = V.computed(() => Math.ceil(Math.sqrt(level.value) * 24));
        const canUseShortcuts = () => props.active !== false && !editingDraft.value && m.value.mode === 'record' && m.value.authorized;
        const finishAction = () => {
            const { phase, created, canSubmit, categoriesLoading, routing, isPrivate } = m.value;
            if (routing || isPrivate) return null;
            if (created) return !protecting() && canSubmit && !categoriesLoading && !m.value.sendPreview
                && !['retryPending', 'submitted', 'notDraft'].includes(phase) ? c.prepareSubmit : null;
            return (phase === 'review' || phase === 'failed') && enabled('send') ? c.sendRecording : null;
        };
        const hasSpaceFallback = () => !Object.values(keyBindings.bindings).includes('Space');
        const shortcuts = V.computed(() => {
            if (!canUseShortcuts()) return {};
            const ariaChord = (id) => {
                const chord = keyBindings.bindings[id];
                return chord && !chord.startsWith('Pedal:') ? chord.replace(/^Ctrl\+/, 'Control+') : null;
            };
            const withSpace = (chord) => [chord, hasSpaceFallback() ? 'Space' : null].filter(Boolean).join(' ') || null;
            const toggle = ariaChord('record_toggle');
            return {
                start: preparingRecording.value && canStartType(selectedType.value?.id) ? toggle : null,
                reportType: choosingRecording.value && canStartType(REPORT) ? toggle : null,
                privateStart: choosingRecording.value && canStartCapture() ? toggle : null,
                pause: enabled('pause') ? toggle : null,
                resume: enabled('resume') ? toggle : null,
                stop: enabled('stop') ? withSpace(ariaChord('stop')) : null,
                send: finishAction() ? ariaChord('finish') : null,
            };
        });
        function onKeydown(event) {
            if (!canUseShortcuts()) return;
            const { phase, created } = m.value;
            const toggle = !created && CAPTURE_TOGGLE[phase];
            const kind = event.target?.closest?.('[data-recording-type]')?.dataset.recordingType;
            const review = !created && phase === 'review' && enabled('play');
            const actions = {};
            let result;
            const bind = (id, action) => { actions[id] = () => { result = action(); }; };
            if (toggle && enabled(toggle)) bind('record_toggle', c[toggle]);
            else if (!created && choosingRecording.value && canStartType(kind)) bind('record_toggle', () => chooseType(kind));
            else if (!created && preparingRecording.value && canStartType(selectedType.value?.id)) bind('record_toggle', beginRecording);
            if (!created && enabled('stop')) bind('stop', c.stop);
            else if (review) bind('stop', c.machine.stopPlayback);
            if (review) {
                bind('play_pause', c.play);
                bind('rewind', () => c.machine.skip(-REVIEW_SKIP_SECONDS));
                bind('forward', () => c.machine.skip(REVIEW_SKIP_SECONDS));
            }
            const finish = finishAction();
            if (finish) bind('finish', finish);
            return dispatchBinding(event, root.value, keyBindings.bindings, actions) ? result : space(event);
        }
        const elapsed = V.computed(() => formatRecordingDuration(props.recorder.elapsedSeconds || 0));
        const previewUrl = V.computed(() => (tick.value, props.recorder.previewUrl));
        function recheckRouting() {
            if (m.value.routing) void c.checkRouting();
        }
        const space = (event) => {
            if (props.active === false || event.code !== 'Space' || event.repeat || event.defaultPrevented || event.isComposing
                || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey
                || !hasSpaceFallback() || !scopedKeyEvent(event, root.value)
                || isTypingTarget(event.target) || isControlTarget(event.target)
                || event.target?.closest?.('a, button, input, select, textarea, audio, summary')) return;
            if (m.value.created || !enabled('stop')) return;
            event.preventDefault();
            return c.stop();
        };
        V.onMounted?.(() => {
            unregisterSwitch = registerSwitch?.({ hasDraft: c.hasDraft, prepare: (action) => !protecting() && c.prepare(action) });
            doc = root.value?.ownerDocument;
            doc?.addEventListener('keydown', onKeydown);
            if (doc) c.attachPedal(doc);
            doc?.defaultView?.addEventListener('online', recheckRouting);
        });
        V.onMounted?.(() => {
            void c.checkRouting();
            void c.loadCategories();
            if (m.value.created) void c.loadDraft();
        });
        V.onBeforeUnmount?.(() => {
            unregisterSwitch?.();
            off();
            recordLevel.stop();
            doc?.removeEventListener('keydown', onKeydown);
            doc?.defaultView?.removeEventListener('online', recheckRouting);
            return c.dispose();
        });
        return {
            SessionTransportNotice,
            c,
            m,
            root,
            filePicker, fileHeading, fileChooseButton, pick, cancelSelection,
            previewHeading, submitOpener,
            recordingTypes, selectedType, chosenType, choosingRecording, preparingRecording,
            recorderScreen, recorderTitle, captureReady, chooseType, beginRecording, openFileMode, routingHint, status,
            microphoneLabel, microphoneIcon: MICROPHONE_ICON, selectMicrophone, closeMicrophones,
            microphonePicker, finishMicrophoneChoice,
            Protection, protection, protecting,
            editingDraft, audioEditButton, openAudioEdits, closeAudioEdits,
            reviewSource,
            bindReview,
            outputSupported, outputs, outputId, chooseOutput,
            loadReview,
            finishDurationProbe,
            shortcuts,
            labels: LABELS,
            icons: ICON_PATHS,
            enabled, level, filledMeter, elapsed, previewUrl, localPicker,
            levelInactive: V.computed(() => m.value.phase !== 'recording'),
            chooseLocal() {
                if (!c.canOpenLocal()) return;
                if (m.value.canSaveLocal && !window.confirm('Die aktuelle Aufnahme durch eine Datei ersetzen?')) return;
                localPicker.value?.click();
            },
            pickLocal({ target }) {
                const file = target.files?.[0];
                target.value = '';
                if (file) c.openLocal(file);
            },
            reloadDraft: () => {
                if (window.confirm('Ungespeicherte Änderungen verwerfen und den gespeicherten Stand laden?')) void c.loadDraft();
            },
            act: (id) => { if (id !== 'start' && RECORDER_ACTIONS.includes(id)) c[id](); },
            discard: () => {
                if (window.confirm('Diese Aufnahme verwerfen und neu aufnehmen?')) void c.cancel();
            },
            backToRecorder: () => c.setMode('record'),
        };
    },
    template: RECORDING_TEMPLATE,
};

export function registerRecordingView(app) {
    app.component('clinic-recording-view', RecordingView);
    return app;
}
