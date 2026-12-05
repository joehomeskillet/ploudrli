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
 *                  `worklist` and `overview`.
 *   registerRecordingView(app)  app.component('clinic-recording-view', ...).
 *   createRecordingViewController(options)  the controller behind the view.
 *
 * Injected `uploadFile(file, title, options)` resolves with the server receipt (id or
 * dictation_id); it is supplied by the mount package together with the recorder.
 */

import { RECORDER_ICON_KEYS, RECORDING_TYPE_ICON_KEYS } from './recordings-ui.js';
import { isControlTarget, isTypingTarget } from '../modules/utils/keyboard-shortcuts.js';
import { dispatchBinding, scopedKeyEvent, useKeyBindings } from './key-bindings-ui.js';
import { createHandmicView } from './handmic-webhid.js';
import { DictationProtectionComponent } from './dictation-protection-ui.js';
import {
    BACKGROUND_TRANSCRIPTION_HINT, SAVING_LABEL, TEXT_PENDING_LABEL, UPLOADING_LABEL,
    createRecorderPhases, formatRecordingDuration, hasUploadReceipt, isTitleEditable,
    LABELS, receiptDictationId, UPLOAD_PROGRESS,
} from './recorder-phases-ui.js';
import { createRecordLevelController, RECORD_LEVEL_TEMPLATE } from './record-level-ui.js';
import { createPedalController } from './pedal-ui.js';
import { CATEGORIES, RequiredCategories } from './categories-ui.js';
import { PRIORITY_OPTIONS } from './dictation-properties-ui.js';
import { surfaceFor } from './tokens.js';
import { CorrectionView } from './compose-correction.js';
import { SavedSummary } from './dictation-summary-ui.js';
import { readAudioRevision } from './correction-editor-ui.js';
import { continueSavedRecording, watchRecorderOnly } from './recorder-only.js';
import { BatchImportPanel } from './batch-import-ui.js';
import { usePlaybackOutput } from './playback-gain-ui.js';
import { confirmDialog } from '../modules/utils/dialogs.js';

const RELOAD_DRAFT_QUESTION = Object.freeze({
    title: 'Gespeicherten Stand laden',
    message: 'Ungespeicherte Änderungen verwerfen und den gespeicherten Stand laden?',
    confirmLabel: 'Verwerfen und laden', cancelLabel: 'Abbrechen', danger: true,
});

function microphoneChoices(microphone) {
    return (microphone?.inputs || []).filter(({ deviceId }) => deviceId && deviceId !== 'default')
        .map(({ deviceId, label }, index) => ({ deviceId, label: label || `Mikrofon ${index + 1}` }));
}

export { receiptDictationId };
export const COMPOSE_RECORDING_VERSION = 1;

const TOUCH = 'min-height: 2.75rem; min-block-size: max(2.75rem, 48px)';
const FIELD_TOUCH = `${TOUCH}; border-color: var(--ui-text-muted)`;
const DRAFT_EDIT_ACTION = { title: 'rename', notes: 'rename', priority: 'priority', deadline_date: 'priority' };
const UPLOAD_STALL_MS = 10_000;
const EDITOR_OPEN_MS = 1500;
const SELF_CORRECTION_LABEL = 'Selbst korrigieren';
const isSelfCorrectionLabel = (label) => label === SELF_CORRECTION_LABEL || label?.startsWith(SELF_CORRECTION_LABEL + ' (');
const NO_SECRETARIAT = 'Kein Sekretariat hinterlegt – wird nur als Entwurf gespeichert. Nichts wird gesendet.';
const SENDS_TO_SECRETARIAT = 'Geht nach dem Speichern automatisch an:';

/** Drop the account list the server appends as " (name, name)". */
export function secretariatName(label) {
    // shortcut: a secretariat name that itself ends in parentheses is cut; upgrade when pool names can contain parentheses.
    if (typeof label !== 'string') return '';
    const trimmed = label.trim();
    return trimmed.replace(/\s*\([^)]*\)\s*$/, '').trim() || trimmed;
}

/** Owner B1: «Beenden und speichern» only when stopping stores the recording at once. */
export function stopActionLabel({ privateTake, mobileDestination } = {}) {
    if (privateTake) return 'Beenden und speichern';
    const destination = typeof mobileDestination === 'string' ? mobileDestination : '';
    if (destination.startsWith(SENDS_TO_SECRETARIAT)) return 'Beenden und senden';
    if (destination.startsWith('Kein Sekretariat')) return 'Beenden und speichern';
    return 'Aufnahme beenden';
}

function swissDeadline(value) {
    return value?.split('-').reverse().join('.') || '';
}

function isoDeadline(value) {
    if (!value) return '';
    const match = /^(\d{2})\.(\d{2})\.(\d{4})$/.exec(value);
    if (!match || match[3] === '0000') return null;
    const iso = [match[3], match[2], match[1]].join('-');
    const date = new Date(iso + 'T00:00:00Z');
    return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === iso ? iso : null;
}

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
    sendingBytes: UPLOADING_LABEL,
    awaitingReceipt: SAVING_LABEL,
    slowUpload: 'Die Verbindung ist langsam. Es geht weiter – Sie müssen nichts tun.',
    recordingControls: 'Aufnahmesteuerung',
    pairHandmic: 'Handmikrofon koppeln',
    startFailed: 'Prüfen Sie Ihr Mikrofon oder wählen Sie „oder Datei hochladen“.',
    noCaptureFormat: 'Dieser Browser kann hier keine Aufnahme starten. Sie können eine Audiodatei hochladen.',
    microphoneDenied: 'Erlauben Sie den Mikrofonzugriff in den Website-Einstellungen Ihres Browsers und starten Sie die Aufnahme erneut.',
    routingPending: 'Berechtigung wird geprüft …',
    routingMissing: 'Ihr Konto ist noch nicht für Diktate freigeschaltet. Bitte wenden Sie sich an die Verwaltung.',
    routingError: 'Die Berechtigung konnte nicht geprüft werden. Bitte laden Sie die Seite neu.',
    recordFailed: 'Speichern nicht bestätigt. Das Diktat wurde nicht gesendet. Die Aufnahme wird nicht lokal gespeichert und geht beim Schliessen dieses Tabs verloren.',
    recordRetry: 'Speichern nicht bestätigt. Sie können es erneut versuchen.',
    recordRetained: 'Die Aufnahme liegt verschlüsselt unter „Offline und Wiederherstellung“. Der Server hat den Entwurf nicht bestätigt.',
    fileFailed: 'Speichern nicht bestätigt. Das Diktat wurde nicht gesendet. Die Audiodatei wird nicht lokal gespeichert.',
    sent: 'Gespeichert. Noch nicht eingereicht.',
    takeNotConfirmed: 'Senden fehlgeschlagen. Die Aufnahme ist weiterhin in diesem Browser verfügbar.',
    takeSendUnconfirmed: 'Aufnahme gespeichert. Einreichung nicht bestätigt.',
    retryPending: 'Sie müssen nichts tun – es wird automatisch erneut gesendet.',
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
    another: 'Weitere Aufnahme vorbereiten',
    discardFailed: 'Die Aufnahme konnte nicht verworfen werden.',
    interrupted: 'Die Aufnahme wurde unterbrochen. Der bisherige Ton ist noch da. Speichern Sie ihn, damit er nicht verloren geht.',
    interruptedEmpty: 'Die Aufnahme wurde unterbrochen, bevor Ton ankam. Starten Sie die Aufnahme erneut.',
    denied: 'Keine Berechtigung für diese Aktion.',
    eyebrow: 'Aufnahmen',
    subline: 'Titel festlegen, anschliessend die Aufnahme im Browser starten oder eine Audiodatei hochladen.',
    info: 'Aufnahmeinformationen',
    authorHint: 'Angemeldete Person. Sie kann hier nicht geändert werden.',
    titleHint: 'Ein Titel ist erforderlich, bevor die Aufnahme startet.',
    storageNote: '„Entwurf sichern“ speichert die Aufnahme auf dem Server. Mit „Einreichen“ geben Sie sie an das Sekretariat weiter.',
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


export const RECORDING_TYPES = Object.freeze([
    Object.freeze({
        id: 'sitzung', label: 'Sitzung', description: 'mehrere Personen', hint: '',
        recordingNote: 'Für mehrere Personen. Informieren Sie alle Beteiligten vor der Aufnahme.',
    }),
    Object.freeze({
        id: 'patientengespraech', label: 'Patientengespräch', description: 'meist 2 Personen',
        hint: 'Bitte informieren Sie die Patientin oder den Patienten und holen Sie die Einwilligung ein.',
        recordingNote: 'Informieren Sie die Patientin oder den Patienten vor der Aufnahme und holen Sie die Einwilligung ein.',
    }),
    Object.freeze({
        id: 'bericht', label: 'Bericht', description: 'Sie diktieren allein', hint: '',
        recordingNote: 'Sie diktieren allein.',
    }),
    Object.freeze({
        id: 'notiz', label: 'Persönliche Notizen', description: 'nur für Sie',
        hint: 'Nur für Sie sichtbar. Bitte keine Patientendaten.',
        recordingNote: 'Für Ihre eigenen Gedanken. Bitte keine Patientendaten.',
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
    NO_STAFF_POOL: 'Das Diktat wurde nicht gesendet. Es ist kein Sekretariat zugeordnet.',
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
    if (!opts.reportEditor && typeof opts.uploadFile !== 'function') throw new Error('uploadFile is required');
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
        requiresDictationReceipt: opts.inlineReview === true,
        savedPlayback: () => inlineReview() && Boolean(resumedDraftId) && !submission,
    });
    const listeners = new Set();
    const state = { mode: 'record', file: null, filePhase: 'idle', fileError: null, fileReceipt: null, disposed: false };
    let fileGeneration = 0;
    let routingGeneration = 0;
    let fileTarget = null;
    let selectedRecordingType = REPORT;
    let useSpeechRecognition = true;
    let clientUploadId = null;
    let switchingUser = false;
    let submission = null;
    let submitError = '';
    let pendingSend = null;
    let sendPreview = null;
    let selectedTarget = -1;
    let confirmedTarget = '';
    let announcedTarget = ''; // the secretariat name shown before an automatic send
    let confirmedAudience = null;
    let savingDefault = false;
    let defaultNotice = '';
    let localMessage = '';
    let usedLocalFile = false;
    let pendingMicrophone = null;
    let microphoneSwitch = null;
    let microphoneNotice = '';
    let retryTimer = null;
    let retriedAutomatically = false;
    let plannedServices = [];
    let plannedDirectDestination = '';
    const serviceNames = (names) => Array.isArray(names)
        ? names.filter((name) => typeof name === 'string' && name.trim()) : [];
    const availableServicesLabel = (names) => names.length ? 'Für diesen Bericht verfügbar: ' + names.join(', ') : '';
    const directDestination = (data) => typeof data?.direct_destination === 'string' ? data.direct_destination : '';
    let draft = null;
    let resumedDraftId = opts.draftId || null;
    let recordingType = resumedDraftId && !opts.reportEditor ? REPORT : null;
    let starting = false;
    let startingType = null;
    let pendingMetadata = null;
    let takeDuration = null;
    let mobileDelivery = null;
    let defaultSecretariat = null;
    let takeSecretariat;
    let editorOpenTimer = null;
    let textStatusTimer = null;
    let textStatusReceipt = null;
    let takeTextState = null;
    let pedal;
    let releasePedalCapture;
    let pedalPlayback = false;
    let categoryLoad = null;
    let categoryRequest = null;
    let categorySets = [];
    let categoryValues = {};
    // A host that calls checkRouting() right after mounting (RecordingView) starts without the pending state.
    let routing = opts.oneButton && !opts.preflightOnMount ? 'routingPending' : null;
    let voxEnabled = false;
    let takeVoxEnabled = false;

    const notifyUi = () => { for (const listener of listeners) listener(); };
    const handmic = createHandmicView(opts.hid, {
        feedback: handmicFeedback, onCommand: onHandmicCommand, onChange: notifyUi,
        disconnectedMessage: 'Kein Handmikrofon verbunden.', usesTouch: opts.usesTouch,
    });
    const notify = () => {
        handmic.sync();
        notifyUi();
    };
    const unsubscribeMachine = machine.subscribe(({ phase }) => {
        if (!['title', 'ready', 'recording'].includes(phase)) releasePedalCapture = null;
        if (phase !== 'review' || !machine.isPlaying()) pedalPlayback = false;
        notify();
    });
    const unsubscribeUnexpectedStop = recorder.onUnexpectedRecordingStop?.((detail) => {
        if (state.disposed || !['recording', 'paused'].includes(machine.getState().phase)) return;
        takeDuration = opts.recorder.elapsedSeconds;
        machine.noteInterrupted(detail);
    });

    // Upload progress of the running attempt: real bytes sent, and a calm note after 10 s without progress.
    let uploadProgress = null;
    async function trackUpload(run) {
        if (uploadProgress) return run();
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
    const captureAvailable = () => !noCaptureFormat() && opts.recorder.available !== false && typeof opts.recorder.startRecording === 'function';
    const isPrivate = () => recordingType !== null && recordingType !== REPORT;
    const reportBlocked = () => recordingType === REPORT && Boolean(routing);
    const canStart = () => state.mode === 'record' && !state.disposed && !starting && !recordingType && captureAvailable()
        && machine.controls().some(({ id, disabled }) => id === 'start' && !disabled);
    const canSelectFile = () => allowed() && !state.disposed && state.mode === 'file'
        && ['idle', 'selected', 'failed'].includes(state.filePhase);
    const desktopFile = () => opts.recorderOnly?.() !== true;
    const phone = () => opts.isPhone?.() === true;
    const inlineReview = () => opts.inlineReview === true && state.mode === 'record';
    const canUploadFile = () => desktopFile() && canSelectFile() && recordingType !== null && !reportBlocked()
        && state.filePhase !== 'idle';
    const recognitionRequired = () => state.mode === 'file' && ['sitzung', 'patientengespraech'].includes(recordingType);

    function canChangeSpeechRecognition() {
        if (state.mode === 'record' && recorderIdle()) return allowed() && !state.disposed && !starting && !created() && !append;
        return allowed() && !state.disposed && (!routing || privateTake()) && !starting && !created() && !recognitionRequired()
            && machine.getState().useSpeechRecognition === null
            && ['title', 'ready', 'review', 'idle', 'selected'].includes(phase());
    }

    function selectRecordingType(kind) {
        if (!validType(kind) || (append && kind !== REPORT) || !allowed() || state.disposed
            || state.mode !== 'record' || !recorderIdle() || starting || created()) return denied('invalid_phase');
        if (selectedRecordingType !== kind) {
            selectedRecordingType = kind;
            useSpeechRecognition = true; // owner 2026-11-30: every recording type starts with recognition on
            notify();
        }
        return { ok: true };
    }

    function setSpeechRecognition(enabled) {
        if (!canChangeSpeechRecognition() || typeof enabled !== 'boolean') return denied('invalid_phase');
        useSpeechRecognition = enabled;
        notify();
        return { ok: true };
    }

    function uploadOptions() {
        // The same draft keeps its identity on retry, even if another draft uses identical audio.
        clientUploadId ||= globalThis.crypto.randomUUID();
        return { useSpeechRecognition: recognitionRequired() || useSpeechRecognition, clientUploadId };
    }

    function resetUploadChoice() {
        selectedRecordingType = REPORT;
        useSpeechRecognition = true;
        clientUploadId = null;
    }

    async function checkRouting() {
        const generation = ++routingGeneration;
        routing = 'routingPending';
        fileTarget = null;
        defaultSecretariat = null;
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
        const names = serviceNames(preflight?.default_secretariat?.names);
        const version = preflight?.default_secretariat?.version;
        if (available === true && names.length && Number.isInteger(version) && version > 0) {
            defaultSecretariat = { label: names.join(', '), version };
        } else if (available === true && preflight.pool_route?.version === 0) {
            // Q-PHONE-FALLBACK: no stored default, the phone uses the author-pool route like the desktop.
            const route = serviceNames(preflight.pool_route.names);
            if (route.length) defaultSecretariat = { label: route.join(', '), version: 0 };
        }
        if (available === true) fileTarget = preflight.file_target;
        plannedServices = available === true ? serviceNames(preflight.staff_service_names) : [];
        plannedDirectDestination = available === true ? directDestination(preflight) : '';
        // Q-PC-AUTOSEND: the PC follows the phone fallback (Q-PHONE-FALLBACK) and saves an unroutable Bericht as a draft.
        const canSave = preflight?.can_save_report === true;
        routing = available === true || canSave ? null : available === false ? 'routingMissing' : 'routingError';
        notify();
    }

    function setMode(mode) {
        if (opts.reportEditor) return denied('invalid_phase');
        if (!allowed()) return denied('unauthorized');
        if (!MODES.includes(mode)) return denied('invalid_mode');
        if (mode === 'file' && !desktopFile()) return denied('recorder_only');
        if (state.disposed || created() || machine.capturePending() || recorderBusy() || state.filePhase === 'sending') return denied('invalid_phase');
        if (mode !== state.mode) {
            localMessage = '';
            recordingType = null;
            Object.assign(state, { mode, file: null, filePhase: 'idle', fileError: null });
            resetUploadChoice();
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
        clientUploadId = null;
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
        let fileError = null;
        try {
            const file = state.file;
            receipt = await trackUpload(() => opts.uploadFile(file, undefined, { ...uploadOptions(), recordingType }));
        } catch (e) {
            if (e?.code === 'audio_decode_failed') fileError = e.message;
        }
        if (mine !== fileGeneration || state.disposed) return denied('stale');
        if (!hasUploadReceipt(receipt, recordingType)) {
            Object.assign(state, { filePhase: 'failed', fileError });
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
        if (privateTake()) return 'Die Aufnahme bleibt bei Ihnen.';
        if (fileTarget?.mode === 'self_correction') return 'Sie korrigieren den Bericht selbst.';
        if (typeof fileTarget?.label === 'string' && fileTarget.label.trim()) return `Ziel beim Einreichen: ${fileTarget.label}`;
        if (routing === 'routingPending') return 'Das Ziel wird geprüft …';
        return 'Das Sekretariat konnte noch nicht bestätigt werden.';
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
        const id = receipt()?.dictation_id;
        if (privateTake() || typeof id !== 'string' || !client?.request || !allowed() || state.disposed || draft?.loading
            || submission || (sendPreview && !inlineReview()) || pendingSend) return;
        sendPreview = null;
        selectedTarget = -1;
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
            if (state.disposed || !allowed() || target !== draft) return;
            const current = detail.value?.data;
            if (detail.value?.outcome === 'ok' && current?.dictation_id === id && current.etag) {
                target.etag = current.etag;
                target.recordingType = current.recording_type;
                target.staffPools = current.staff_pools?.map((pool) => pool.name).filter(Boolean) ?? [];
                target.duration = current.duration_seconds;
                target.asrStatus = current.asr_no_speech ? 'NO_SPEECH' : current.status_axes?.processing;
                target.useSpeechRecognition = current.use_speech_recognition;
                if (resumedDraftId && (opts.reportEditor || validType(current.recording_type))) recordingType = current.recording_type ?? null;
                if (privateTake()) return;
                if (current.status_axes?.workflow && current.status_axes.workflow !== 'neu_angelegt') {
                    if (current.routing_target?.label && (!inlineReview() || current.routing_target.mode !== 'self_correction')) {
                        confirmedTarget = current.routing_target.label;
                        confirmedAudience = current.audience ?? null;
                        submission = 'submitted';
                    } else {
                        submission = 'notDraft';
                        submitError = SEND_REFUSALS.NOT_DRAFT;
                    }
                    return;
                }
                target.audience = current.audience;
                target.fields = null;
                target.editActions = Array.isArray(current.draft_edit_actions) ? current.draft_edit_actions : [];
                target.canSend = current.allowed_actions?.includes('send') === true;
                if (current.draft_metadata) {
                    const { title, ...fields } = current.draft_metadata;
                    target.fields = { ...fields, title: title || receipt().title || machine.getState().title || state.file?.name || '' };
                    target.deadlineText = swissDeadline(fields.deadline_date);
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

    async function loadReviewDraft() {
        await loadDraft();
        if (inlineReview() && canReviewTarget() && !sendPreview) await prepareSubmit();
    }

    function setDraftField(field, value) {
        if (!editableDraft() || !draft.editActions.includes(DRAFT_EDIT_ACTION[field])) return;
        if (inlineReview() && field === 'deadline_date') {
            if (draft.deadlineText === value) return;
            draft.deadlineText = value;
        } else {
            if (draft.fields[field] === value) return;
            draft.fields[field] = value;
        }
        draft.saved = false;
        draft.dirty = true;
        pendingMetadata = null;
        submitError = '';
        notify();
    }

    function editableDraft() {
        return draft?.fields && draft.editActions.length > 0 && !draft.saving && !draft.loading
            && !draft.stale && !submission && (!sendPreview || inlineReview()) && !pendingSend && !savingDefault && !state.disposed && allowed();
    }

    async function saveDraft() {
        if (!editableDraft() || (draft.editActions.includes('rename') && !draft.fields.title.trim())) return denied('invalid_phase');
        const target = draft;
        const deadline = inlineReview() && target.editActions.includes('priority') ? isoDeadline(target.deadlineText) : target.fields.deadline_date;
        if (deadline === null && inlineReview() && target.editActions.includes('priority')) {
            submitError = 'Bitte geben Sie die Frist im Format TT.MM.JJJJ ein.';
            notify();
            return denied('invalid_deadline');
        }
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
            const { title, notes, priority } = target.fields;
            const fields = {
                ...(target.editActions.includes('rename') && { title, notes }),
                ...(target.editActions.includes('priority') && { priority, deadline_date: deadline || null, deadline_time: null }),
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
            target.fields.deadline_date = deadline;
            target.saved = true;
            target.dirty = false;
            pendingMetadata = null;
            if (inlineReview()) {
                sendPreview = null;
                selectedTarget = -1;
            }
            return { ok: true };
        } catch {
            submitError = saveFailed;
            return denied('unconfirmed');
        } finally {
            target.saving = false;
            if (!state.disposed) {
                if (target.saved && inlineReview()) await prepareSubmit();
                notify();
            }
        }
    }

    // The numeric recording id on older upload receipts is not a workflow target.
    function canReviewTarget() {
        const id = receipt()?.dictation_id;
        return typeof id === 'string' && !!id.trim() && typeof client?.request === 'function'
            && !privateTake() && allowed() && !state.disposed && !submission && retryTimer === null
            && (!inlineReview() || (draft?.recordingType === REPORT
                && (resumedDraftId ? recordingType : machine.getState().recordingType) === REPORT))
            && (!opts.draftMetadata || Boolean(draft?.canSend && draft.fields && !draft.loading && !draft.stale && !draft.saving));
    }

    function canSubmit() {
        return canReviewTarget() && (!opts.draftMetadata || (inlineReview() ? !draft.dirty : draft.saved || !draft.editActions.length));
    }

    function privateTake() {
        if (state.mode === 'file' || resumedDraftId) return isPrivate();
        const kind = machine.getState().recordingType;
        return kind !== null && kind !== REPORT;
    }

    function loadCategories() {
        if (categoryRequest) return categoryRequest;
        if (privateTake() || !client?.request || !allowed() || state.disposed || pendingSend) return false;
        categoryRequest = readCategories().finally(() => { categoryRequest = null; });
        return categoryRequest;
    }

    async function readCategories() {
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
        if (!(inlineReview() ? canReviewTarget() : canSubmit()) || (!inlineReview() && sendPreview) || pendingSend || savingDefault) return;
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
            void submit();
        }, 750);
    }

    const dictationPath = () => '/dictations/' + encodeURIComponent(receipt().dictation_id);

    function handleRefusal(result) {
        submitError = inlineReview() && result.code === 'NO_STAFF_POOL'
            ? 'Kein Sekretariat hinterlegt.' : SEND_REFUSALS[result.code] || result.message;
        if (result.code === 'NOT_DRAFT') submission = 'notDraft';
    }

    function checkCategories() {
        if (categoryLoad === 'loading') return denied('categories_loading');
        if (categoryLoad === 'failed') return denied('categories_unavailable');
        const missing = categorySets.find((set) => !categoryValues[set.id]);
        if (missing) {
            submitError = 'Bitte wählen Sie eine Kategorie für „' + missing.name + '“.';
            notify();
            return denied('missing_category');
        }
        return { ok: true };
    }

    async function prepareSubmit() {
        const canPrepare = inlineReview() ? canReviewTarget : canSubmit;
        if (!canPrepare() || sendPreview) return denied('invalid_phase');
        if (!inlineReview()) {
            if (categoryLoad === 'failed') await loadCategories();
            const categories = checkCategories();
            if (!categories.ok) return categories;
        }
        if (!canPrepare() || sendPreview) return denied('invalid_phase');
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
                if (draft && draft.etag !== data.etag) {
                    draft.saved = false;
                    draft.stale = true;
                    submitError = 'Der Entwurf wurde geändert. Bitte laden Sie den gespeicherten Stand.';
                    return denied('STALE_VERSION');
                }
                sendPreview = inlineReview()
                    ? {
                        ...data,
                        default_label: isSelfCorrectionLabel(data.default_label) ? null : data.default_label,
                        options: data.options.filter(({ mode }) => mode !== 'self_correction'),
                    }
                    : data;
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
    const targetLabel = () => chosenTarget()?.label || sendPreview?.default_label || '';
    const targetAudience = () => chosenTarget() ? chosenTarget().audience : sendPreview?.default_audience;
    const targetTeam = () => {
        const choice = chosenTarget();
        const label = targetLabel();
        if (choice?.mode === 'staff_pool' || (!choice && draft?.staffPools?.includes(label))) return label;
        return [...new Set((targetAudience() ?? []).flatMap(({ teams }) => teams || []))].join(', ');
    };
    const canSaveDefault = () => (inlineReview() || desktopFile()) && canSubmit() && !savingDefault && !pendingSend && !!chosenTarget();

    // Q-F3: members of the routed Sekretariat play the audio through the pool rule, so they hear and read.
    function fullAccess(entry) {
        const choice = chosenTarget();
        const routed = submission === 'submitted' ? confirmedTarget
            : !choice || choice.mode === 'staff_pool' ? targetLabel() : '';
        return Boolean((entry?.audio && entry.text) || (routed && entry?.teams?.includes(routed)));
    }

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

    const canConfirm = () => canSubmit() && !savingDefault && !!targetLabel()
        && (!inlineReview() || (!routing && Array.isArray(targetAudience()) && categoryLoad !== 'loading'));

    async function sendReviewed(saveDefault) {
        if (!canConfirm()) return denied('invalid_phase');
        if (!pendingSend) {
            const preview = sendPreview;
            const selection = selectedTarget;
            if (categoryLoad === 'failed') await loadCategories();
            const categories = checkCategories();
            if (!categories.ok) return categories;
            if (!canConfirm() || sendPreview !== preview || selectedTarget !== selection) return denied('invalid_phase');
            if (saveDefault && canSaveDefault()) {
                const visibleTarget = JSON.stringify([targetLabel(), targetAudience()]);
                const nextVersion = sendPreview.default_version + 1;
                const saved = await saveRecipientDefault();
                if (!saved.ok || sendPreview?.default_version !== nextVersion
                    || visibleTarget !== JSON.stringify([targetLabel(), targetAudience()])) {
                    submitError ||= SEND_REFUSALS.STALE_VERSION;
                    notify();
                    return denied(saved.ok ? 'STALE_VERSION' : saved.code);
                }
            }
        }
        return submit();
    }

    async function submit() {
        if (!canConfirm()) return denied('invalid_phase');
        const id = receipt().dictation_id;
        const path = dictationPath();
        const takeId = opts.oneButton && state.mode === 'record' ? receipt().take_id : null;
        const deadline = takeId ? { timeoutMs: 20_000 } : {};
        submission = 'submitting';
        submitError = '';
        notify();
        try {
            if (!pendingSend) {
                const body = { expected_version: sendPreview.default_version };
                if (takeId) body.take_id = takeId;
                if (categorySets.length) {
                    body.categories = categorySets.map((set) => ({ set_id: set.id, version: set.version, value: categoryValues[set.id] }));
                }
                const override = chosenTarget();
                if (override) body.override = { mode: override.mode, target_ids: override.target_ids };
                pendingSend = { method: 'POST', body, idempotencyKey: takeId || globalThis.crypto.randomUUID(), ifMatch: sendPreview.etag };
            }
            if (state.disposed || !allowed()) return denied('cancelled');
            const res = await client.request(path + '/send', takeId ? { ...pendingSend, ...deadline } : pendingSend);
            if (state.disposed || !allowed()) return denied('cancelled');
            const label = res.data?.routing_target?.label;
            if (res.outcome === 'ok' && res.data?.dictation_id === id && res.data.status && typeof label === 'string' && label) {
                confirmedTarget = label;
                // «Alle berechtigten Schreibkräfte» of the default is the secretariat the author was shown: keep that name.
                announcedTarget = res.data.routing_target.mode === 'all_eligible' && !pendingSend.body.override
                    ? takeSecretariat?.label || '' : '';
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

    // Owner Q-UX-PANEL B3 and Q-SUMMARY: the result view (sent, draft hint or private save) stays
    // until the author taps «Weitere Aufnahme vorbereiten»; there is no automatic return to the recorder.
    const mobileBusy = () => mobileDelivery === 'preparing' || retryTimer !== null || switchBusyExceptPendingSend();

    async function sendMobileReport() {
        if (submission === 'submitted') return;
        if (takeSecretariat === null) {
            mobileDelivery = 'missing';
            return;
        }
        if (!sendPreview || routing || !allowed() || state.disposed) {
            mobileDelivery = 'refused';
            return;
        }
        const poolRoute = takeSecretariat?.version === 0;
        if ((sendPreview.default_version < 1 && !poolRoute) || !sendPreview.default_label
            || !Array.isArray(sendPreview.default_audience)) {
            mobileDelivery = 'missing';
            return;
        }
        if (takeSecretariat && takeSecretariat.version !== sendPreview.default_version) {
            submitError = 'Das Sekretariat hat sich seit dem Aufnahmestart geändert.';
            mobileDelivery = 'refused';
            return;
        }
        await (categoryRequest || (categoryLoad === null ? loadCategories() : null));
        const result = await sendReviewed(false);
        if (!result.ok) mobileDelivery = result.code === 'NO_STAFF_POOL' ? 'missing' : 'refused';
    }

    const localReady = () => desktopFile() && allowed() && !state.disposed && state.mode === 'record' && !created()
        && !privateTake() && !starting && opts.recorder.canUseLocalFiles?.() === true;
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
            const result = machine.openFile(file, REPORT);
            if (result.ok) {
                usedLocalFile = true;
                clientUploadId = null;
            }
            return localResult(result, result.ok ? TEXT.localOpened : TEXT.localOpenFailed);
        } catch {
            return localResult(denied('local_open_failed'), TEXT.localOpenFailed);
        }
    }

    function send() {
        const captureChoice = machine.getState().useSpeechRecognition;
        const options = opts.oneButton || opts.draftMetadata || !(captureChoice ?? useSpeechRecognition) ? uploadOptions() : undefined;
        return trackUpload(() => machine.send(options));
    }

    function start(kind = null) {
        if (!allowed()) return denied('unauthorized');
        if (starting || created() || state.mode !== 'record' || state.disposed || noCaptureFormat()) return denied('invalid_phase');
        if (append && kind !== 'bericht') return denied('invalid_phase');
        if ((opts.oneButton || kind !== null) && !RECORDING_TYPES.some(type => type.id === kind)) {
            return denied('recording_type_required');
        }
        if (routing && (!kind || kind === 'bericht')) return denied('invalid_phase');
        return startTake(kind);
    }

    async function startTake(kind) {
        localMessage = '';
        usedLocalFile = false;
        clearMicrophoneChoice();
        microphoneNotice = '';
        attemptedMicrophone = opts.microphone ? microphoneLabel(selectedMicrophone()) : '';
        const forTake = voxEnabled;
        const previousChoice = machine.getState().useSpeechRecognition;
        const recognition = append ? false : previousChoice ?? (kind && kind !== selectedRecordingType ? true : useSpeechRecognition);
        if (opts.preflightOnMount) takeSecretariat = defaultSecretariat;
        startingType = kind;
        starting = true;
        notify();
        try {
            const result = await machine.start(kind, { voxEnabled: forTake }, kind === null ? null : recognition);
            if (result.ok) takeVoxEnabled = forTake;
            return result;
        } finally {
            starting = false;
            startingType = null;
            notify();
        }
    }

    function saveRecording() {
        if (state.mode !== 'record' || (routing && !privateTake() && !inlineReview()) || state.disposed) return denied('invalid_phase');
        localMessage = '';
        return send();
    }

    async function sendRecording() {
        if (!allowed()) return denied('unauthorized');
        if (state.mode !== 'record') return denied('invalid_phase');
        localMessage = '';
        const uploaded = await saveRecording();
        if (!uploaded.ok || state.disposed || !allowed()) return uploaded;
        if (inlineReview() && uploaded.receipt.use_speech_recognition === true && client?.request) {
            textStatusReceipt = uploaded.receipt;
            void refreshTakeText(uploaded.receipt);
        }
        // Owner Q-PC-AUTOSEND: on the PC a Bericht is sent like on the phone; only private takes open the editor.
        if (inlineReview() && !phone() && privateTake() && !switchingUser && opts.active?.() !== false) {
            clearTimeout(editorOpenTimer);
            editorOpenTimer = setTimeout(() => {
                editorOpenTimer = null;
                if (opts.active?.() !== false) openCreated();
            }, EDITOR_OPEN_MS);
            return uploaded;
        }
        if (mobileDelivery === 'awaitingSave') mobileDelivery = 'preparing';
        try {
            if (opts.draftMetadata) await loadReviewDraft();
            if (mobileDelivery === 'preparing' && !privateTake()) await sendMobileReport();
        } finally {
            if (mobileDelivery === 'preparing') mobileDelivery = 'settled';
            if (!state.disposed) notify();
        }
        return uploaded;
    }

    async function cancelRecording() {
        if (state.mode !== 'record' || starting || state.disposed) return denied('invalid_phase');
        localMessage = '';
        const result = await machine.cancel();
        if (result.ok) {
            localMessage = '';
            usedLocalFile = false;
            mobileDelivery = null;
            resetUploadChoice();
            notify();
        }
        return result;
    }

    function restoreTake(take) {
        const result = machine.restoreTake(take);
        if (result.ok) {
            recordingType = REPORT;
            useSpeechRecognition = take.useSpeechRecognition ?? true;
            notify();
        }
        return result;
    }

    /** Opens the created dictation in the page; false when none was created. */
    function openCreated() {
        const done = created();
        if (!done || !allowed() || phone() || opts.active?.() === false || typeof opts.onOpen !== 'function') return false;
        clearTimeout(editorOpenTimer);
        editorOpenTimer = null;
        clearTimeout(textStatusTimer);
        textStatusReceipt = null;
        const target = { dictationId: done.dictationId };
        if (privateTake() || inlineReview()) Object.assign(target, { mode: 'author_case', authorUserId: user.id });
        if (inlineReview()) opts.onDraft?.(null);
        opts.onOpen(target);
        return true;
    }

    function toWorklist() {
        if (!created() || typeof opts.onWorklist !== 'function') return false;
        opts.onWorklist();
        return true;
    }

    /** Returns the recorder to its ready state once the current take is saved. */
    function another() {
        if (!created() || !allowed() || state.disposed || mobileBusy()
            || (pendingSend && mobileDelivery === null)) return denied('invalid_phase');
        submission = null;
        submitError = '';
        pendingSend = null;
        sendPreview = null;
        selectedTarget = -1;
        confirmedTarget = announcedTarget = '';
        confirmedAudience = null;
        defaultNotice = '';
        clearTimeout(retryTimer);
        retryTimer = null;
        clearTimeout(editorOpenTimer);
        editorOpenTimer = null;
        clearTimeout(textStatusTimer);
        textStatusReceipt = null;
        takeTextState = null;
        mobileDelivery = null;
        takeSecretariat = undefined;
        retriedAutomatically = false;
        pendingMetadata = null;
        takeDuration = null;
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

    const canUseRecorder = () => opts.active?.() !== false && !state.disposed && !switchingUser && state.mode === 'record' && allowed()
        && !(opts.draftMetadata && created());
    // The mounted compose view requires an explicit template; direct controllers can start a report.
    const canStartReportFromHandmic = () => !opts.preflightOnMount && !routing && canStart() && !noCaptureFormat();
    const enabled = (id) => machine.controls().some((control) => control.id === id && !control.disabled);
    const { pause, resume, play, skip, stopPlayback } = machine;

    function handmicFeedback() {
        if (!canUseRecorder() || (routing && !privateTake())) return { message: 'Handmikrofon inaktiv.', led: 'off' };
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
        if (routing && !privateTake()) return;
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
            case 'eol': return enabled('send') ? sendRecording() : undefined;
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

    async function stop() {
        clearMicrophoneChoice();
        const stopped = await machine.stop();
        if (stopped.ok && inlineReview() && !state.disposed) {
            takeDuration = opts.recorder.elapsedSeconds;
            if ((phone() || machine.getState().recordingType === REPORT) && !switchingUser && opts.active?.() !== false) {
                mobileDelivery = 'awaitingSave';
            }
            return sendRecording();
        }
        return stopped;
    }

    function message() {
        if (!allowed()) return TEXT.denied;
        if (retryTimer !== null) return TEXT.retryPending;
        if (retryingTake()) return TEXT.takeSendUnconfirmed;
        if (submitError) return submitError;
        if (state.mode === 'record' && machine.getState().error === 'playback_failed') return LABELS.playbackFailed;
        if (localMessage) return routing ? `${localMessage} ${TEXT[routing]}` : localMessage;
        if (submission) return inlineReview() && submission === 'submitting' ? 'Wird ans Sekretariat gesendet …' : TEXT[submission];
        if (sendPreview) return '';
        const upload = transfer();
        if (upload?.started) return upload.awaitingReceipt ? TEXT.awaitingReceipt : TEXT.sendingBytes;
        if (!privateTake() && created() && categoryLoad === 'failed') return TEXT.categoriesFailed;
        if (!privateTake() && created() && categoryLoad === 'loading') return TEXT.categoriesLoading;
        const s = machine.getState();
        if (state.mode === 'file') {
            if (state.filePhase === 'sending') return TEXT.uploading;
            if (state.filePhase === 'sent') return TEXT.sent;
            if (state.filePhase === 'failed') return state.fileError ? `${TEXT.fileFailed} ${state.fileError}` : TEXT.fileFailed;
            if (state.fileError === 'selection_cancelled') return 'Dateiauswahl abgebrochen.';
            return state.fileError === 'invalid_file' ? TEXT.fileInvalid : '';
        }
        if (!recorderBusy() && noCaptureFormat()) return TEXT.noCaptureFormat;
        if (canSwitchMicrophone() && microphoneNotice) return microphoneNotice;
        if (s.phase === 'sent' && editableDraftId()) return TEXT.sent;
        if (s.phase === 'failed') {
            if (privateTake()) return 'Speichern fehlgeschlagen. Bitte versuchen Sie es erneut.';
            if (s.error === 'offline_retained') return TEXT.recordRetained;
            if (usedLocalFile) return TEXT.recordRetry;
            return opts.oneButton || s.title.trim() ? TEXT.recordFailed : LABELS.titleHint;
        }
        if (s.error === 'microphone_unavailable' && attemptedMicrophone) {
            return `„${attemptedMicrophone}“ ist nicht verfügbar. Schliessen Sie es erneut an oder wählen Sie ein anderes Mikrofon.`;
        }
        if (s.error === 'microphone_denied') return TEXT.microphoneDenied;
        if (s.error === 'start_failed' || s.error === 'microphone_unavailable') return TEXT.startFailed;
        if (s.error === 'discard_failed') return TEXT.discardFailed;
        if (s.error === 'recording_interrupted') return TEXT.interrupted;
        if (s.error === 'recording_interrupted_empty') return TEXT.interruptedEmpty;
        if (routing && !created() && !recorderBusy()) return TEXT[routing];
        if (privateTake() && s.phase === 'sent') return 'Aufnahme gespeichert.';
        if (s.phase === 'sent') return TEXT.sent;
        if ((opts.oneButton || privateTake()) && s.phase === 'sending') return SAVING_LABEL;
        return machine.announcement();
    }

    function surface() {
        if (submission === 'submitting' || retryTimer !== null) return surfaceFor('processing');
        if (submitError) return surfaceFor('error');
        if (submission === 'submitting' || submission === 'checkingTarget') return surfaceFor('processing');
        if (state.mode !== 'file') return machine.surface();
        const status = { idle: 'normal', selected: 'pending', sending: 'processing', sent: 'success', failed: 'error' }[state.filePhase];
        return surfaceFor(status);
    }

    function editableDraftId() {
        if (privateTake() || routing || (sendPreview && !inlineReview()) || pendingSend) return null;
        const canEditAudio = opts.draftMetadata
            ? draft?.canSend && !draft.dirty && !draft.loading && !draft.saving && !submission && !state.disposed && allowed()
            : canSubmit();
        return canEditAudio ? receipt().dictation_id : null;
    }

    function retryingTake() {
        return opts.oneButton && state.mode === 'record' && !!receipt()?.take_id && !submission
            && Boolean(submitError && (pendingSend || submitError === TEXT.takeSendUnconfirmed));
    }

    function mobileStatus() {
        if (privateTake()) return 'Nur für Sie sichtbar';
        if (submission === 'submitted') return 'Ans Sekretariat gesendet';
        if (takeSecretariat === null || mobileDelivery === 'missing') return 'Noch nicht gesendet: kein Sekretariat hinterlegt.';
        if (mobileBusy()) return 'Versand ans Sekretariat ausstehend';
        if (pendingSend || submission === 'notDraft') return 'Versand ans Sekretariat nicht bestätigt.';
        return 'Noch nicht gesendet: ' + (submitError || 'Das Sekretariat konnte nicht bestätigt werden.');
    }

    async function refreshTakeText(savedReceipt) {
        const current = () => textStatusReceipt === savedReceipt && !state.disposed && allowed()
            && !switchingUser && opts.active?.() !== false;
        if (!current()) return;
        const id = savedReceipt.dictation_id;
        const result = await client.request('/dictations/' + encodeURIComponent(id) + '/detail', { timeoutMs: 1500 })
            .catch(() => null);
        if (!current()) return;
        const next = result?.outcome === 'ok' && result.data?.dictation_id === id && result.data.status_axes?.processing;
        if (next) {
            takeTextState = result.data.asr_no_speech ? 'NO_SPEECH' : next;
            notify();
        }
        if (!['SUCCEEDED', 'FAILED', 'SKIPPED', 'NO_SPEECH'].includes(takeTextState)) {
            textStatusTimer = setTimeout(() => void refreshTakeText(savedReceipt), 1000);
        }
    }

    /** Plain snapshot for rendering. */
    function model() {
        const s = machine.getState();
        const fileBusy = state.filePhase === 'sending' || state.filePhase === 'sent';
        const oneButtonRecording = opts.oneButton && s.recordingType === REPORT && state.mode === 'record' && allowed();
        const saved = oneButtonRecording && created() ? s.receipt : null;
        const saveConfirmed = Boolean(created() && allowed() && (!resumedDraftId || draft?.etag));
        const deliveryStatus = saveConfirmed && mobileDelivery !== null ? mobileStatus() : '';
        const useRecognition = receipt()?.use_speech_recognition ?? draft?.useSpeechRecognition ?? s.useSpeechRecognition
            ?? (created() && !clientUploadId ? null : recognitionRequired() || useSpeechRecognition);
        const asrStatus = takeTextState ?? draft?.asrStatus;
        const textPending = useRecognition !== false && !['SKIPPED', 'FAILED', 'SUCCEEDED', 'NO_SPEECH'].includes(asrStatus)
            && (useRecognition === true || ['PENDING', 'RUNNING'].includes(asrStatus));
        const secretariat = allowed() && !state.disposed && (starting || s.recordingType ? takeSecretariat : defaultSecretariat);
        const retry = retryingTake();
        const destination = plannedDirectDestination || plannedServices.join(', ');
        const audience = !allowed() || state.disposed || pendingSend || savingDefault || submission === 'notDraft' ? null
            : submission === 'submitted' ? confirmedAudience
            : sendPreview ? targetAudience()
            : draft?.audience;
        const confirmedTeams = submission === 'submitted' && audience
            ? [...new Set(audience.flatMap((entry) => entry.teams))] : [];
        let recordActionLabel = s.phase === 'review' ? 'Entwurf sichern' : TEXT.retrySave;
        if (created()) recordActionLabel = TEXT.submit;
        if (privateTake()) recordActionLabel = s.phase === 'failed' ? 'Erneut speichern' : 'Aufnahme speichern';
        return {
            mode: state.mode,
            phase: retryTimer !== null ? 'retryPending' : submission || phase(),
            routing: state.mode === 'file' || !privateTake() ? routing : null,
            privateTake: privateTake(),
            recordingType: state.mode === 'file' || resumedDraftId ? recordingType : s.recordingType ?? startingType,
            selectedRecordingType,
            isPrivate: privateTake(),
            starting,
            captureAvailable: captureAvailable(),
            canStart: canStart(),
            privateSaved: privateTake() && Boolean(created()),
            retryingTake: retry,
            canSubmit: canSubmit(),
            canConfirm: canConfirm(),
            canSaveDefault: canSaveDefault(),
            savingDefault,
            defaultNotice,
            sendPreview,
            targetLabel: targetLabel(),
            targetTeam: opts.reportEditor && sendPreview ? targetTeam() : '',
            targetAudience: allowed() && !state.disposed && !phone() ? targetAudience() ?? null : null,
            canReviewTarget: canReviewTarget(),
            duration: formatRecordingDuration(draft?.duration ?? receipt()?.audio_duration ?? takeDuration),
            saveConfirmed,
            savedRouting: privateTake() ? 'Nur für mich sichtbar · nicht gesendet'
                : submission === 'submitted' ? 'Beim Sekretariat eingegangen' : deliveryStatus || 'Versand ans Sekretariat ausstehend',
            savedText: useRecognition === false || asrStatus === 'SKIPPED' ? 'Keine automatische Textumwandlung'
                : asrStatus === 'SUCCEEDED' ? 'Text erstellt'
                : asrStatus === 'NO_SPEECH' ? 'Keine Sprache erkannt'
                : asrStatus === 'FAILED' ? 'Text konnte nicht erstellt werden · Aufnahme gespeichert'
                : textPending ? TEXT_PENDING_LABEL : '',
            noSpeech: asrStatus === 'NO_SPEECH',
            textPending,
            mobileDestination: secretariat ? `${SENDS_TO_SECRETARIAT} ${secretariat.label}`
                : !starting && !s.recordingType && routing ? '' : NO_SECRETARIAT,
            saveStatus: phase() === 'sending' ? SAVING_LABEL : '',
            /** Post-capture wait on the phone: uploading → saving/confirming → text. */
            waitKind: (() => {
                if (phase() !== 'sending') return null;
                const upload = transfer();
                if (upload?.started && !upload.awaitingReceipt) return 'uploading';
                if (upload?.awaitingReceipt) return 'confirming';
                return 'saving';
            })(),
            mobileCompletion: saveConfirmed && mobileDelivery !== null,
            mobileStatus: deliveryStatus,
            mobileSendDefault: Boolean(phone() && resumedDraftId && canConfirm() && sendPreview.default_version > 0),
            canStartAnother: saveConfirmed && !mobileBusy() && (!pendingSend || mobileDelivery !== null),
            capturePhase: phase(),
            interrupted: s.phase === 'review' && s.error === 'recording_interrupted',
            canLeaveReview: Boolean(created() && allowed() && !draft?.dirty && !switchBusy()),
            selectedTarget,
            retrySend: !!pendingSend,
            confirmedTarget,
            destinationName: announcedTarget || secretariatName(confirmedTarget),
            audience: audience ?? null,
            canOpenLocal: canOpenLocal(),
            canSaveLocal: canSaveLocal(),
            draft: draft && { ...draft, fields: draft.fields && { ...draft.fields } },
            canEditDraft: Boolean(editableDraft()),
            recordActionLabel,
            categoriesLoading: categoryLoad === 'loading',
            canSelectCategory: (inlineReview() ? canReviewTarget() && !savingDefault : canSubmit() && !sendPreview) && !pendingSend,
            categories: categorySets.map((set) => ({ ...set, value: categoryValues[set.id] || '' })),
            author: displayName(user),
            authorId: String(user.id),
            title: s.title,
            plannedDestination: oneButtonRecording && !routing && destination
                && (retry || (saved && !submission && !submitError))
                ? (retry || plannedDirectDestination ? 'Vorgesehen: ' + destination : availableServicesLabel(plannedServices)) : '',
            localVisibility: opts.oneButton && (s.recordingType ?? startingType) && state.mode === 'record' && allowed()
                && !usedLocalFile && !state.disposed && s.phase === 'review' ? TEXT.localVisibility : '',
            draftVisibility: !privateTake() && created() && !submission && !pendingSend ? 'Entwurf gespeichert. Noch nicht eingereicht.' : '',
            submittedVisibility: submission === 'submitted' && audience?.length ? TEXT.submittedVisibility : '',
            recordingReceipt: saved ? {
                title: typeof saved.title === 'string' && /^Diktat \d{2}\.\d{2}\.\d{4} \d{2}:\d{2}$/.test(saved.title) ? saved.title : '',
                duration: formatRecordingDuration(saved.audio_duration),
                availableServices: availableServicesLabel(confirmedTeams),
            } : null,
            showStatusBySend: Boolean(saved && submitError && !submission),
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
            uploadLabel: state.filePhase === 'failed' ? 'Erneut hochladen' : 'Jetzt hochladen',
            canCancelFile: desktopFile() && canSelectFile() && Boolean(state.file),
            canSwitchMode: allowed() && !state.disposed && !created() && !recorderBusy() && !fileBusy,
            canChangeSpeechRecognition: canChangeSpeechRecognition(),
            useSpeechRecognition: useRecognition,
            created: created(),
            editableDraftId: editableDraftId(),
            canSaveRecording: !opts.draftMetadata && !privateTake() && !routing && state.mode === 'record'
                && !categorySets.length && !s.receipt && ['review', 'failed'].includes(s.phase),
            message: message() || (created() && s.phase === 'sent' ? TEXT.sent : ''),
            uploadPercent: transfer()?.percent ?? null,
            slowUpload: transfer()?.slow ? TEXT.slowUpload : '',
            surface: surface(),
        };
    }

    const switchBusyExceptPendingSend = () => machine.capturePending() || microphoneSwitch !== null || machine.getState().phase === 'sending'
        || state.filePhase === 'sending' || submission === 'checkingTarget' || submission === 'submitting'
        || draft?.saving || draft?.loading || savingDefault;
    const switchBusy = () => switchBusyExceptPendingSend() || !!pendingSend;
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
                        if (state.disposed || (!created() && !(await saveRecording()).ok)) return false;
                    }
                } else {
                    // The app calls this only after the user confirms discard.
                    if (state.mode === 'file' && state.filePhase !== 'sent' && state.file && !cancelFile().ok) return false;
                    if (state.mode === 'record' && p !== 'sent' && !(await cancelRecording()).ok) return false;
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
        const inRecorder = () => (!routing || privateTake()) && !created() && state.mode === 'record'
            && !state.disposed && !switchingUser;
        // A pedal has no template context; it can control an explicitly started take.
        const enabled = (id) => inRecorder() && (id !== 'start' || !opts.oneButton)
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
        clearTimeout(retryTimer);
        retryTimer = null;
        clearTimeout(editorOpenTimer);
        editorOpenTimer = null;
        clearTimeout(textStatusTimer);
        textStatusReceipt = null;
        clearMicrophoneChoice();
        pedal?.detach();
        clearTimeout(uploadProgress?.timer);
        uploadProgress = null;
        void append?.dispose();
        fileGeneration += 1;
        if (forSwitch) {
            Object.assign(state, { file: null, filePhase: 'idle', fileError: null, fileReceipt: null });
            submission = sendPreview = null;
            selectedTarget = -1;
            recordingType = null;
            retriedAutomatically = false;
            confirmedAudience = null;
            confirmedTarget = announcedTarget = submitError = defaultNotice = localMessage = '';
            plannedServices = [];
            plannedDirectDestination = '';
            resetUploadChoice();
            pendingSend = pendingMetadata = draft = resumedDraftId = null;
            categoryValues = {};
            opts.onDraft?.(null);
            machine.clearForSwitch();
        }
        unsubscribeUnexpectedStop?.();
        unsubscribeMachine();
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
        fullAccess,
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
        send: whileActive(send), cancel: whileActive(cancelRecording), restoreTake: whileActive(restoreTake),
        selectRecordingType: whileActive(selectRecordingType), setSpeechRecognition: whileActive(setSpeechRecognition),
        toggleSpeechRecognition: whileActive(() => setSpeechRecognition(!useSpeechRecognition)),
        canOpenLocal, saveLocal: whileActive(saveLocal), openLocal: whileActive(openLocal),
        selectFileType: whileActive(selectFileType), selectFile: whileActive(selectFile),
        sendFile: whileActive(sendFile), cancelFile: whileActive(cancelFile),
        prepareSubmit: whileActive(prepareSubmit), selectTarget: whileActive(selectTarget),
        sendReviewed: whileActive(sendReviewed),
        cancelSubmit: whileActive(cancelSubmit), submit: whileActive(() => submit()),
        saveRecipientDefault: whileActive(() => saveRecipientDefault()),
        sendRecording: whileActive(sendRecording), checkRouting, loadCategories, selectCategory: whileActive(selectCategory),
        loadDraft: whileActive(loadReviewDraft), setDraftField: whileActive(setDraftField), saveDraft: whileActive(saveDraft),
        openCreated: () => !state.disposed && !switchingUser && openCreated(),
        toWorklist: () => !state.disposed && !switchingUser && toWorklist(), another: whileActive(another), dispose,
        attachPedal, hasDraft, prepare,
    };
    return controller;
}

const RECORDER_ACTIONS = ['start', 'pause', 'resume', 'stop', 'rewind', 'play', 'beginning', 'end', 'send', 'cancel'];
const REVIEW_SKIP_SECONDS = 5;
const CAPTURE_TOGGLE = { recording: 'pause', paused: 'resume' };
const TYPE_TILE = `${TOUCH}; display: grid; align-content: start; justify-items: start; justify-content: stretch; width: 100%; min-width: 0; padding: var(--ui-space-3); gap: var(--ui-space-1); text-align: left; white-space: normal; overflow-wrap: anywhere`;
const TYPE_COPY = `<strong>{{ type.label }}</strong>
              <span style="font-weight: 400">{{ type.description }}</span>
              <small v-if="type.hint" style="font-weight: 400">{{ type.hint }}</small>`;

const ENVELOPE_ICON = '<svg width="16" height="16" data-clinic-icon="send-to-office" aria-hidden="true" focusable="false"></svg>';
const LOCK_ICON = '<svg width="16" height="16" data-clinic-icon="private" aria-hidden="true" focusable="false"></svg>';
const CHECK_ICON = '<span class="recorder-check" aria-hidden="true"><svg width="36" height="36" data-clinic-icon="recording-saved" aria-hidden="true" focusable="false"></svg></span>';

const DRAFT_FIELD = 'display: grid; gap: var(--ui-space-1); margin-bottom: var(--ui-space-3); min-width: 0';

const DraftSendFields = {
    props: ['m', 'c', 'inline'],
    emits: ['reload'],
    setup: () => ({ priorities: PRIORITY_OPTIONS, swissDeadline }),
    template: `
  <div>
    <h2 v-if="!inline" style="margin: 0 0 var(--ui-space-3); font-size: 1.25rem">Versanddaten</h2>
    <p role="status" v-if="m.draft.loading">Entwurfsdaten werden geladen …</p>
    <button v-else-if="!m.draft.fields" type="button" class="button" style="${TOUCH}" @click="c.loadDraft()">Erneut laden</button>
    <form v-else class="draft-metadata" data-testid="draft-metadata" style="text-align: left" @submit.prevent="c.saveDraft()">
      <fieldset :disabled="!m.canEditDraft" style="min-width: 0">
        <legend class="sr-only">Versanddaten bearbeiten</legend>
        <label style="${DRAFT_FIELD}"><span>Titel</span>
          <input class="!border-ui-text-muted" required maxlength="200" style="${TOUCH}" :disabled="!m.draft.editActions.includes('rename')" :value="m.draft.fields.title" @input="c.setDraftField('title', $event.target.value)" />
        </label>
        <label style="${DRAFT_FIELD}"><span>Anmerkung</span>
          <textarea class="!border-ui-text-muted" maxlength="4000" rows="2" style="${TOUCH}" :disabled="!m.draft.editActions.includes('rename')" :value="m.draft.fields.notes" @input="c.setDraftField('notes', $event.target.value)"></textarea>
        </label>
        <div class="field-grid">
          <div v-if="inline && !m.draft.editActions.includes('priority')" style="${DRAFT_FIELD}">
            <span>Priorität</span><span>{{ priorities.find(p => p.value === m.draft.fields.priority)?.label || '–' }}</span>
          </div>
          <label v-else style="${DRAFT_FIELD}"><span>Priorität</span>
            <select class="!border-ui-text-muted" style="${TOUCH}" :disabled="!m.draft.editActions.includes('priority')" :value="m.draft.fields.priority" @change="c.setDraftField('priority', Number($event.target.value))">
              <option v-for="p in priorities" :key="p.value" :value="p.value">{{ p.label }}</option>
            </select>
          </label>
          <div v-if="inline && !m.draft.editActions.includes('priority')" style="${DRAFT_FIELD}">
            <span>Frist</span><span>{{ swissDeadline(m.draft.fields.deadline_date) || '–' }}</span>
          </div>
          <label v-else style="${DRAFT_FIELD}"><span>Frist</span>
            <input v-if="inline" class="!border-ui-text-muted" type="text" maxlength="10" placeholder="TT.MM.JJJJ"
                   style="${TOUCH}; font-size: 1rem" :value="m.draft.deadlineText" @input="c.setDraftField('deadline_date', $event.target.value)" />
            <input v-else class="!border-ui-text-muted" type="date" style="${TOUCH}" :disabled="!m.draft.editActions.includes('priority')" :value="m.draft.fields.deadline_date" @input="c.setDraftField('deadline_date', $event.target.value)" />
            <small>Tagesende (Europe/Zurich)</small>
          </label>
        </div>
        <button v-if="m.draft.editActions.length" type="submit" class="button quiet" style="${TOUCH}"
                :disabled="(inline && !m.draft.dirty) || (m.draft.editActions.includes('rename') && !m.draft.fields.title.trim())" data-testid="save-draft">Versanddaten speichern</button>
      </fieldset>
      <p role="status" style="margin: var(--ui-space-2) 0">{{ m.draft.saving ? 'Versanddaten werden gespeichert …' : m.draft.saved ? 'Versanddaten gespeichert.' : '' }}</p>
      <p data-testid="draft-acceptance" style="margin: var(--ui-space-2) 0 var(--ui-space-3)">Abnahme: {{ m.draft.acceptanceRequired === null ? 'Nicht verfügbar' : m.draft.acceptanceRequired ? 'Erforderlich' : 'Nicht erforderlich' }}</p>
    </form>
    <button v-if="m.draft.stale && !m.draft.loading" type="button" class="button" style="${TOUCH}"
            @click="$emit('reload')">Gespeicherten Stand laden</button>
  </div>`,
};

function recorderPopup(name, title, trigger, body, { cancel = '', testId = '' } = {}) {
    return `${recorderPopupButton(name, trigger)}${recorderPopupDialog(name, title, body, { cancel, testId })}`;
}

function recorderPopupButton(name, trigger) {
    return `<button type="button" class="button recorder-popup-trigger !min-h-12" aria-haspopup="dialog" @click="$refs.${name}.showModal()">${trigger}</button>`;
}

function recorderPopupDialog(name, title, body, { cancel = '', testId = '' } = {}) {
    const close = cancel || `$refs.${name}.close()`;
    return `
    <dialog ref="${name}" class="clinic-dialog" aria-labelledby="${name}-title"${testId ? ` data-testid="${testId}"` : ''}
            @cancel.prevent="${close}">
      <header class="clinic-dialog__head"><h2 id="${name}-title" class="clinic-dialog__title">${title}</h2></header>
      <div class="clinic-dialog__body">${body}</div>
      <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
        <button type="button" class="button" autofocus @click="${close}">Schliessen</button>
      </div></footer>
    </dialog>`;
}

const AUDIENCE_TITLE = 'Wer sieht Ton und Text?';
function audienceDialog(name) {
    return recorderPopupDialog(name, AUDIENCE_TITLE, `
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
    `, { testId: 'recipient-audience' });
}

const VOX_SETTING = `
  <button type="button" role="switch" class="button" :class="{ accent: m.voxEnabled }" data-testid="vox-toggle"
          aria-label="Stimmsteuerung" aria-describedby="vox-status" :aria-checked="m.voxEnabled"
          :disabled="!m.canToggleVox || m.starting" @click="c.toggleVox()" style="${TOUCH}">
    {{ c.text.vox }}: {{ m.voxEnabled ? 'Ein' : 'Aus' }}
  </button>
  <small id="vox-status" class="hint" data-testid="vox-status">{{ m.voxStatus }}</small>`;

const LOCAL_RECORDING_ACTIONS = `
  <div v-if="!recorderOnly && (m.canOpenLocal || m.canSaveLocal)" class="actions" style="justify-content: center; margin-top: var(--ui-space-3)">
    <button v-if="m.canSaveLocal" type="button" class="button" style="${TOUCH}" data-testid="rec-save-file"
            aria-describedby="crv-local-hint" @click="c.saveLocal()">Als Datei speichern</button>
    <button v-if="m.canOpenLocal" type="button" class="button quiet" style="${TOUCH}" data-testid="rec-open-file"
            @click="chooseLocal">Aufnahmedatei öffnen</button>
    <input v-if="m.canOpenLocal" ref="localPicker" type="file" accept="audio/*,.webm" hidden @change="pickLocal" />
  </div>
  <p v-if="!recorderOnly && m.canSaveLocal" id="crv-local-hint" style="margin-top: var(--ui-space-2); font-size: .875rem">{{ c.text.localFileHint }}</p>`;

const RECORDER_REVIEW = `
  <div v-if="reviewComplete" class="recorder-complete" data-testid="created">
    ${CHECK_ICON}
    <h1 id="crv-title" ref="reviewHeading" tabindex="-1" data-testid="send-receipt">Aufnahme gespeichert</h1>
    <p class="recorder-routing" role="status" data-testid="saved-routing">
      <template v-if="m.privateTake">${LOCK_ICON}</template>
      <i v-else-if="m.mobileCompletion && m.phase !== 'submitted'" data-clinic-icon="document" aria-hidden="true"></i>
      <template v-else>${ENVELOPE_ICON}</template>
      {{ m.savedRouting }}
    </p>
    <p v-if="m.phase === 'submitted' && m.confirmedTarget" data-testid="saved-destination">Versandziel: {{ m.destinationName || secretariatName(m.confirmedTarget) }}</p>
    <p v-if="m.textPending" class="clinic-ki-wait" role="status" aria-live="polite" data-testid="saved-text">
      <i class="cl-spin" data-clinic-icon="loading" aria-hidden="true"></i>
      <span class="clinic-ki-wait__text">{{ m.savedText || '${TEXT_PENDING_LABEL}' }}
        <span class="clinic-ki-wait__hint">${BACKGROUND_TRANSCRIPTION_HINT}</span>
      </span>
    </p>
    <p v-else-if="m.savedText" :class="{ 'text-base': m.noSpeech }" role="status" data-testid="saved-text">{{ m.savedText }}</p>
    <p v-if="reviewDuration" data-testid="receipt-duration">Aufnahmedauer {{ reviewDuration }}</p>
    <p v-if="recorderOnly && m.privateTake">Sie finden die Aufnahme am Computer unter «Aufnahmen».</p>
    <p v-else-if="recorderOnly && m.phase === 'submitted'">Sie finden den Bericht am Computer unter «Aufnahmen».</p>
    <p v-else-if="recorderOnly && m.canStartAnother">Sie finden den Entwurf am Computer unter «Aufnahmen».</p>
    <template v-else-if="!m.privateTake && m.mobileCompletion">
      <p>Sie finden den {{ m.phase === 'submitted' ? 'Bericht' : 'Entwurf' }} unter «Aufnahmen».</p>
    </template>
    <template v-if="!m.noSpeech">
      <SavedSummary v-if="client && m.created && (recorderOnly || !m.privateTake)" :key="m.created.dictationId" :client="client" :dictation-id="m.created.dictationId" />
    </template>
    <div v-if="recorderOnly || !m.privateTake" class="recorder-complete-actions">
      <button type="button" class="button recorder-primary" data-testid="another" :disabled="!m.canStartAnother" @click="c.another()">{{ c.text.another }}</button>
    </div>
    <div class="recorder-complete-progress" aria-hidden="true"></div>
    <button v-if="!recorderOnly" type="button" class="button quiet" data-testid="open-created" @click="c.openCreated()">Aufnahme öffnen</button>
  </div>
  <template v-else>
    <div class="recorder-review-content" :data-testid="m.created ? 'created' : undefined">
      <h1 id="crv-title" ref="reviewHeading" tabindex="-1">{{ m.interrupted ? 'Aufnahme unterbrochen' : 'Aufnahme beendet' }}</h1>
      <p v-if="reviewDuration" class="recorder-review-duration" data-testid="receipt-duration">Aufnahmedauer {{ reviewDuration }}</p>
      <audio v-if="reviewAudio && m.authorized" :key="reviewAudio" :ref="bindReview" controls controlslist="nodownload" preload="metadata"
             :src="reviewAudio" aria-label="Aufnahme anhören" @contextmenu.prevent @loadedmetadata="loadReview"
             @durationchange="c.machine.syncPlayback()" @seeked="finishDurationProbe" @play="c.machine.syncPlayback()"
             @pause="c.machine.syncPlayback()" @ended="c.machine.syncPlayback()" @error="c.machine.playbackFailed()"></audio>
      <p v-if="reviewMediaNotice" role="status">{{ reviewMediaNotice }}</p>
      <p v-if="recorderWait" class="clinic-ki-wait clinic-ki-wait--recorder" role="status" aria-live="polite"
         :data-testid="recorderWait.testId">
        <i class="cl-spin" data-clinic-icon="loading" aria-hidden="true"></i>
        <span class="clinic-ki-wait__text">{{ recorderWait.text }}</span>
      </p>
      <p v-else-if="reviewStatus" role="status" data-testid="status">{{ reviewStatus }}</p>
      <p v-if="m.slowUpload" role="status" data-testid="upload-slow">{{ m.slowUpload }}</p>
      <details v-if="m.authorized && (reviewAudio || m.handmic.available || m.canOpenLocal || m.canSaveLocal)" class="recorder-settings recorder-review-details">
        <summary class="button">Weitere Einstellungen</summary>
        <div v-if="reviewAudio" class="field">
          <label for="crv-output">Wiedergabegerät</label>
          <select id="crv-output" data-testid="rec-output" :value="outputId" :disabled="!outputSupported" @change="chooseOutputFromSelect">
            <option value="">Systemstandard</option>
            <option v-for="(device, index) in outputs" :key="device.deviceId" :value="device.deviceId">{{ device.label || 'Ausgabegerät ' + (index + 1) }}</option>
          </select>
          <p v-if="!outputSupported" data-testid="rec-output-note">Dieser Browser verwendet für die Wiedergabe immer den Systemausgang.</p>
        </div>
        ${LOCAL_RECORDING_ACTIONS}
        <template v-if="m.handmic.available && !m.created">
          <button type="button" class="button quiet" data-testid="handmic-pair" :disabled="!m.handmic.canPair" @click="c.handmic.pair()">{{ c.text.pairHandmic }}</button>
          <p role="status" data-testid="handmic-status">{{ m.handmic.message }}</p>
        </template>
      </details>
      <button v-if="m.capturePhase === 'review' && recorder.hasRecoveredAudio?.()" type="button" class="button quiet" :disabled="!!m.routing" @click="c.start('bericht')">Weiter aufnehmen</button>
      <p v-if="m.localVisibility" data-testid="local-visibility">{{ m.localVisibility }}</p>
      <div v-if="canRetake" class="recorder-review-secondary">
        <button type="button" class="button quiet" data-testid="rec-cancel" :disabled="protecting()" @click="discard">Neu aufnehmen</button>
      </div>
    </div>
    <div class="recorder-review-bar">
      <button v-if="!m.created && ['failed', 'review'].includes(m.capturePhase)" type="button" class="button recorder-primary"
              data-testid="rec-send" :disabled="!m.authorized" :aria-keyshortcuts="shortcuts.send" @click="c.sendRecording()">{{ m.capturePhase === 'failed' ? 'Erneut speichern' : 'Aufnahme speichern' }}</button>
      <button v-else-if="m.mobileSendDefault" type="button" class="button recorder-primary" data-testid="confirm-send"
              :aria-keyshortcuts="shortcuts.send" @click="sendReviewed">Ans Sekretariat senden</button>
    </div>
  </template>`;

export const RECORDING_TEMPLATE = `
<CorrectionView v-if="editingDraft" :client="client" :current-user="currentUser" :dictation-id="editingDraft"
                open-audio-edits @close="closeAudioEdits">
  <template #back-action="{ close }">
    <button type="button" class="button" style="${TOUCH}" data-testid="close" @click="close()">Zurück zur Aufnahme</button>
  </template>
</CorrectionView>
<section v-else ref="root" class="clinic-recording-view v8-page"
         :class="{ 'ploudrli-recorder': recorderScreen || postCapture, 'recorder-preparation': preparingRecording, 'recorder-review-screen': postCapture, 'recorder-only-capture': recorderOnly }"
         data-testid="clinic-recording-view" aria-labelledby="crv-title">
  <div v-if="postCapture" class="clinic-recording-body recorder-review-body">${RECORDER_REVIEW}</div>
  <div v-else class="clinic-recording-body">
    <a v-if="!recorderOnly && preparingRecording && !m.starting" href="#/aufnahmen" class="recorder-overview"
       @click.prevent="$emit('overview')">
      <i data-clinic-icon="back" aria-hidden="true"></i> Zur Übersicht
    </a>
    <h1 id="crv-title" :class="{ 'sr-only': !recorderScreen }">{{ recorderTitle }}</h1>
    <span v-if="m.phase === 'recording' || m.phase === 'paused'" class="sr-only" data-testid="capture-status">{{ recorderTitle }}</span>
    <p v-if="!m.showStatusBySend" v-show="status || m.mode === 'file'" role="status" aria-live="polite" tabindex="-1"
       :data-testid="m.file && !m.created ? null : 'status'" class="recorder-status"
       :class="{ 'h-12 overflow-y-auto break-words': m.mode === 'file', 'recorder-status-live': m.phase === 'recording',
                 'recorder-ready-hint': preparingRecording && !m.starting && !m.startError && !m.message,
                 'text-xl font-semibold': m.phase === 'submitted' }"><template v-if="!m.file || m.created">{{ status }}<span
         v-if="m.uploadPercent !== null && status === c.text.sendingBytes" data-testid="upload-percent" aria-hidden="true"
         style="font-variant-numeric: tabular-nums">{{ ' ' + m.uploadPercent + ' %' }}</span><span
         v-if="m.slowUpload" data-testid="upload-slow" style="display: block; margin-top: var(--ui-space-2)">{{ m.slowUpload }}</span>
      <span v-if="m.confirmedTarget" data-testid="send-receipt" style="display: block; font-size: 1rem; font-weight: normal; overflow-wrap: anywhere">{{ ' Ziel: ' + m.confirmedTarget }}</span>
      </template>
    </p>
    <button v-if="m.mode === 'file' && m.canChangeSpeechRecognition" type="button" role="switch" data-testid="recognition-switch"
            class="button quiet focus-visible:outline focus-visible:outline-2 focus-visible:outline-ui-text"
            :aria-checked="m.useSpeechRecognition" @click="c.toggleSpeechRecognition()"
            style="${TOUCH}; border-color: var(--ui-border); margin-bottom: var(--ui-space-3)">
      {{ c.text.recognition }} <span aria-hidden="true">{{ m.useSpeechRecognition ? c.text.recognitionOn : c.text.recognitionOff }}</span>
    </button>
    <p v-else-if="!recorderScreen && m.useSpeechRecognition !== null && (m.created || (!m.routing && ['sending', 'failed'].includes(m.phase)))"
       data-testid="recognition-status" style="margin: 0 0 var(--ui-space-3)">
      {{ c.text.recognition }} {{ m.useSpeechRecognition ? c.text.recognitionOn : c.text.recognitionOff }}
    </p>
    <div v-if="!m.isPrivate && m.recordingReceipt" role="status" style="margin-bottom: var(--ui-space-4); overflow-wrap: anywhere">
      <p v-if="m.message !== c.text.takeSendUnconfirmed" data-testid="receipt-saved" style="margin: 0; font-weight: 650">Aufnahme gespeichert</p>
      <p v-if="m.recordingReceipt.title || m.recordingReceipt.duration" style="margin: var(--ui-space-2) 0 0">
        <span v-if="m.recordingReceipt.title" data-testid="receipt-title">{{ m.recordingReceipt.title }}</span><template v-if="m.recordingReceipt.title && m.recordingReceipt.duration"> · </template><span v-if="m.recordingReceipt.duration" data-testid="receipt-duration" :aria-label="'Aufnahmedauer ' + m.recordingReceipt.duration">{{ m.recordingReceipt.duration }}</span>
      </p>
      <p v-if="m.recordingReceipt.availableServices" data-testid="receipt-services" style="margin: var(--ui-space-2) 0 0">{{ m.recordingReceipt.availableServices }}</p>
    </div>
    <template v-if="m.mode === 'record' && !m.created">
        <div v-if="preparingRecording" class="recorder-setup">
          <div class="recorder-setup-main">
            <fieldset class="recorder-purposes" :disabled="m.starting" aria-describedby="crv-purpose-note">
              <legend id="crv-record-types">Was möchten Sie aufnehmen?</legend>
              <div class="recorder-purpose-grid">
                <label v-for="type in purposeTypes" :key="type.id" class="recorder-purpose"
                       :data-testid="type.id === 'bericht' ? 'rec-start' : 'rec-start-' + type.id">
                  <input type="radio" name="crv-recording-purpose" :value="type.id" :checked="chosenType === type.id"
                         :data-recording-type="type.id" @change="chooseType(type.id)">
                  <span>
                    <svg width="28" height="28" :data-clinic-icon="purposeIcons[type.id]" aria-hidden="true" focusable="false"></svg>
                    <span lang="de" class="recorder-purpose-label">{{ type.label }}</span>
                    <small class="recorder-routing">
                      <template v-if="type.id === 'bericht'">${ENVELOPE_ICON} <span class="recorder-routing-text">{{ recorderOnly ? 'geht ans Sekretariat' : 'Ans Sekretariat' }}</span></template>
                      <template v-else>${LOCK_ICON} <span class="recorder-routing-text">Nur für mich · wird nicht gesendet</span></template>
                    </small>
                  </span>
                </label>
              </div>
            </fieldset>
            <p id="crv-purpose-note" class="recorder-purpose-note" aria-live="polite">{{ selectedType.recordingNote }}</p>
            <fieldset v-if="!target?.append" class="recorder-recognition" :disabled="!m.canChangeSpeechRecognition"
                      aria-describedby="crv-recognition-hint">
              <legend>Automatisch in Text umwandeln?</legend>
              <div class="recorder-recognition-options">
                <label v-for="enabled in [true, false]" :key="enabled">
                  <input type="radio" name="crv-recognition" :value="enabled" :checked="m.useSpeechRecognition === enabled"
                         @change="c.setSpeechRecognition(enabled)">
                  <span>{{ enabled ? 'Ja' : 'Nein' }}</span>
                </label>
              </div>
              <p id="crv-recognition-hint">Die Spracherkennung läuft auf dem Klinikserver.</p>
            </fieldset>
            <p id="crv-start-destination" class="recorder-start-destination" aria-live="polite">
              <template v-if="chosenType !== 'bericht'">${LOCK_ICON} Nur für mich · wird nicht gesendet</template>
              <template v-else>{{ secretariatName(m.mobileDestination) }}</template>
            </p>
            <button type="button" class="button recorder-primary recorder-start" data-testid="rec-begin"
                    :aria-keyshortcuts="shortcuts.start" :disabled="!m.starting && !captureReady"
                    :aria-describedby="routingHint ? 'crv-start-destination crv-record-routing' : 'crv-start-destination'"
                    :aria-disabled="m.starting || undefined" @click="beginRecording">
              <svg class="ui-icon" data-clinic-icon="record" aria-hidden="true" focusable="false"></svg>
              <span>{{ labels.start }}</span>
            </button>
            <p v-if="routingHint" id="crv-record-routing" role="status">{{ routingHint }}</p>
            <p v-if="!m.captureAvailable">Aufnehmen ist hier nicht möglich.<template v-if="!recorderOnly"> Sie können eine Audiodatei hochladen.</template></p>
          </div>
          <aside class="recorder-setup-settings" aria-labelledby="crv-settings-title">
            <h2 id="crv-settings-title">Einstellungen</h2>
            <div v-if="microphone" class="field">
              <label for="crv-microphone">Mikrofon</label>
              <select id="crv-microphone" :value="m.selectedMicrophoneId" :disabled="m.starting"
                      @change="c.chooseMicrophone($event.target.value)">
                <option value="">Standardmikrofon</option>
                <option v-for="device in m.microphoneOptions" :key="device.deviceId" :value="device.deviceId">{{ device.label }}</option>
              </select>
            </div>
            ${recorderPopup('recorderSetupDialog', 'Weitere Einstellungen', `
                <span>Weitere Einstellungen</span>
                <small class="recorder-settings-summary">Stimmsteuerung {{ m.voxEnabled ? 'ein' : 'aus' }}<template v-if="captureFormat !== 'Automatisch'"> · Format {{ captureFormat }}</template></small>
              `, `
              <div class="recorder-settings-fields">
                ${VOX_SETTING}
                <div v-if="microphone?.formats?.length > 1" class="field" data-testid="capture-format">
                  <label for="crv-capture-format">Aufnahmeformat</label>
                  <select id="crv-capture-format" :value="microphone.mimeType || ''" :disabled="m.starting"
                          @change="microphone.selectFormat($event.target.value)">
                    <option value="">Automatisch</option>
                    <option v-for="format in microphone.formats" :key="format.mimeType" :value="format.mimeType">{{ format.label }}</option>
                  </select>
                </div>
                <p v-else>Aufnahmeformat · {{ captureFormat }}</p>
                <button v-if="microphone && m.needsMicrophoneAccess" type="button" class="button quiet"
                        :disabled="m.starting" @click="microphone.requestAccess()">Mikrofonzugriff erlauben</button>
              </div>
            `)}
            <a v-if="!recorderOnly" href="#/neu" class="button recorder-upload" data-testid="mode-file"
               :aria-disabled="!m.canSwitchMode || undefined" @click.prevent="openFileMode">
              <svg class="ui-icon" data-clinic-icon="upload" aria-hidden="true" focusable="false"></svg>{{ c.text.modeFile }}
            </a>
          </aside>
        </div>
        <template v-else-if="recorderScreen">
          <div class="recorder-capture-summary">
            <label class="recorder-capture-time">
              <span>Aufnahmedauer</span>
              <output class="recorder-elapsed" aria-live="off" data-testid="elapsed">{{ elapsed }}</output>
            </label>
            <div v-if="selectedType" class="recorder-capture-choices">
              <p data-testid="recording-type">{{ selectedType.label }}<template v-if="m.privateTake"> · Nur für mich</template></p>
              <p v-if="!m.privateTake && m.mobileDestination">{{ secretariatName(m.mobileDestination) }}</p>
              <p data-testid="capture-recognition">Automatische Textumwandlung: {{ m.useSpeechRecognition ? 'Ja' : 'Nein' }}</p>
            </div>
          </div>
          <div class="recorder-signal recorder-signal-active">
            <div class="recorder-meter" aria-hidden="true" data-testid="recorder-meter-bars">
              <span v-for="step in 24" :key="step" :class="{ 'is-lit': filledMeter >= step }"
                    :style="filledMeter >= step ? { blockSize: (4 + step * 2) + 'px' } : null"></span>
            </div>
            <div class="recorder-level-source">${RECORD_LEVEL_TEMPLATE}</div>
          </div>
          <div class="recorder-actions">
            <button v-if="m.phase === 'paused'" type="button" class="button recorder-primary" data-testid="rec-resume" :aria-keyshortcuts="shortcuts.resume" @click="c.resume()">
              <svg class="ui-icon" :data-clinic-icon="icons.resume" aria-hidden="true" focusable="false"></svg>{{ labels.resume }}
            </button>
            <button type="button" class="button" :class="{ 'recorder-primary': m.phase === 'recording' }" data-testid="rec-stop" :aria-keyshortcuts="shortcuts.stop" @click="c.stop()">
              <svg class="ui-icon" :data-clinic-icon="icons.stop" aria-hidden="true" focusable="false"></svg>{{ stopLabel }}
            </button>
            <button v-if="m.phase === 'recording'" type="button" class="button recorder-pause" data-testid="rec-pause"
                    :aria-keyshortcuts="shortcuts.pause" @click="c.pause()">
              <svg class="ui-icon" :data-clinic-icon="icons.pause" aria-hidden="true" focusable="false"></svg><span>{{ recorderOnly ? 'Pause' : labels.pause }}</span>
            </button>
          </div>
          <div role="status">
            <p v-if="iosWakeLockWarning" class="note warning" style="font-size: .875rem" data-testid="ios-wake-lock-warning">{{ iosWakeLockWarning }}</p>
          </div>
          <p class="recorder-device-in-use">
            <svg class="ui-icon" data-clinic-icon="microphone" aria-hidden="true" focusable="false"></svg>{{ m.activeMicrophone }}
          </p>
        </template>
        ${LOCAL_RECORDING_ACTIONS}
        <template v-if="microphone && m.canSwitchMicrophone">
          ${recorderPopup('microphoneDialog', 'Mikrofon wechseln', 'Mikrofon wechseln', `
          <div class="field">
            <label for="crv-active-microphone">Mikrofon</label>
            <select id="crv-active-microphone" ref="microphonePicker"
                    :value="m.pendingMicrophone ?? m.selectedMicrophoneId" :disabled="m.microphoneSwitching"
                    @change="c.chooseMicrophone($event.target.value)">
              <option value="">Standardmikrofon</option>
              <option v-for="device in m.microphoneOptions" :key="device.deviceId" :value="device.deviceId">{{ device.label }}</option>
            </select>
          </div>
          <div v-if="m.pendingMicrophone !== null" role="group" aria-labelledby="crv-microphone-prompt">
            <p id="crv-microphone-prompt" role="status">
              Zu „{{ m.pendingMicrophoneLabel }}“ wechseln? Der bisherige Ton bleibt erhalten.
            </p>
            <div class="actions">
              <button type="button" class="button primary" :disabled="m.microphoneSwitching" @click="finishMicrophoneChoice(true)" style="${TOUCH}">
                {{ m.microphoneSwitching ? 'Mikrofon wird geöffnet …' : 'Mikrofon wechseln' }}
              </button>
              <button type="button" class="button quiet" :disabled="m.microphoneSwitching" @click="finishMicrophoneChoice(false)" style="${TOUCH}">Abbrechen</button>
            </div>
          </div>
          `, { cancel: 'closeMicrophoneDialog($refs.microphoneDialog)' })}
        </template>
        <template v-if="!preparingRecording">
          ${recorderPopup('captureSettings', 'Aufnahmeeinstellungen', 'Aufnahmeeinstellungen', VOX_SETTING)}
        </template>
      </template>
      <div v-else-if="!m.created && !recorderOnly" style="display: grid; gap: var(--ui-space-3); text-align: left">
        <h2 id="crv-file-types" tabindex="-1" class="m-0 text-xl">Was enthält die Audiodatei?</h2>
        <p v-if="routingHint" id="crv-file-routing" role="status" class="m-0">{{ routingHint }}</p>
        <div class="grid equal w-full items-stretch gap-2" role="group" aria-labelledby="crv-file-types">
          <button v-for="type in recordingTypes" :key="type.id" type="button" class="button"
                  :class="{ accent: m.recordingType === type.id }" :aria-pressed="m.recordingType === type.id"
                  :data-testid="'file-type-' + type.id" :disabled="!m.canSelectFile || (type.id === 'bericht' && !!m.routing)"
                  :aria-describedby="type.id === 'bericht' && routingHint ? 'crv-file-routing' : undefined"
                  @click="c.selectFileType(type.id)" style="${TYPE_TILE}">${TYPE_COPY}</button>
        </div>
        <input ref="filePicker" id="crv-file" type="file" accept="audio/*,.dss,.ds2" hidden aria-label="Datei auswählen"
               :disabled="!selectedType || !m.canSelectFile" @change="pick" />
        <batch-import-panel :client="client" @open-change="batchImportOpen = $event" />
        <dialog v-if="m.file" ref="fileDialog" class="clinic-dialog" aria-labelledby="crv-file-confirm-title"
                data-testid="file-confirmation" @cancel.prevent="m.canCancelFile && cancelSelection()">
          <header class="clinic-dialog__head"><h2 id="crv-file-confirm-title" class="clinic-dialog__title">Ausgewählte Datei</h2></header>
          <div class="clinic-dialog__body">
          <p data-testid="file-name" style="margin: 0; overflow-wrap: anywhere">{{ m.file.name }}</p>
          <p style="margin: 0">{{ selectedType.label }}</p>
          <p data-testid="file-destination" style="margin: 0; overflow-wrap: anywhere">{{ m.fileDestination }}</p>
          <p v-if="!m.isPrivate" style="margin: 0">Der Bericht wird als Entwurf gespeichert. Sie reichen ihn separat ein.</p>
          <p role="status" aria-live="polite" data-testid="status">{{ status }}<span
             v-if="m.uploadPercent !== null && status === c.text.sendingBytes" data-testid="upload-percent" aria-hidden="true">{{ ' ' + m.uploadPercent + ' %' }}</span></p>
          <p v-if="m.slowUpload" role="status" data-testid="upload-slow">{{ m.slowUpload }}</p>
          </div>
          <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
          <button type="button" class="button" autofocus data-testid="file-cancel"
                  :disabled="!m.canCancelFile" @click="cancelSelection">Abbrechen</button>
          <button type="button" class="button accent" data-testid="file-upload"
                  :disabled="!selectedType || !m.canUpload" @click="c.sendFile()">{{ m.uploadLabel }}</button>
          </div></footer>
        </dialog>
        <div class="actions">
          <button ref="fileChooseButton" type="button" class="button" :class="{ primary: !batchImportOpen }" style="${TOUCH}"
                  :disabled="!selectedType || !m.canSelectFile" @click="filePicker?.click()">Datei auswählen</button>
          <button type="button" class="button quiet" style="${TOUCH}" data-testid="file-back"
                  :disabled="!m.canSwitchMode" @click="backToRecorder">Zurück zur Aufnahme</button>
        </div>
      </div>
      <div v-if="m.privateSaved && m.created" data-testid="created" style="display: grid; justify-items: center; gap: var(--ui-space-2)">
        <span class="sr-only" data-testid="created-id">{{ m.created.dictationId }}</span>
        <p role="status" data-testid="private-saved" style="margin: 0; font-size: 1.25rem; font-weight: 650">{{ c.text.privateSaved }}</p>
        <p v-if="m.textPending" class="clinic-ki-wait" role="status" aria-live="polite" data-testid="saved-text">
          <i class="cl-spin" data-clinic-icon="loading" aria-hidden="true"></i>
          <span class="clinic-ki-wait__text">{{ m.savedText || '${TEXT_PENDING_LABEL}' }}
            <span class="clinic-ki-wait__hint">${BACKGROUND_TRANSCRIPTION_HINT}</span>
          </span>
        </p>
        <button v-if="!recorderOnly" type="button" class="button quiet" style="${TOUCH}" data-testid="open-created" @click="c.openCreated()">Aufnahme öffnen</button>
        <button v-if="!recorderOnly" type="button" class="button" style="${TOUCH}" data-testid="another" @click="c.another()">{{ c.text.another }}</button>
      </div>
      <div v-else-if="m.created && !m.isPrivate" data-testid="created">
        <p v-if="m.showStatusBySend && !m.sendPreview" role="status" aria-live="polite" tabindex="-1" data-testid="status">{{ m.message }}</p>
        <p v-if="m.draft && m.plannedDestination && (m.phase === 'sent' || m.phase === 'checkingTarget' || m.sendPreview)"
           data-testid="send-destination" style="margin: 0; overflow-wrap: anywhere">{{ m.plannedDestination }}</p>
        <draft-send-fields v-if="m.draft && !['submitted', 'notDraft'].includes(m.phase)" :m="m" :c="c" @reload="reloadDraft" />
        <required-categories v-if="m.categories.length && (m.canSubmit || m.sendPreview || m.phase === 'checkingTarget')"
                             :items="m.categories" :disabled="!m.canSelectCategory" @select="c.selectCategory" />
        <template v-if="m.canSubmit || m.sendPreview || m.phase === 'checkingTarget'">
          ${recorderPopup('draftProtection', 'Diktat-Schutz (optional)', 'Diktat-Schutz (optional)', `
          <component :is="Protection" ref="protection" :key="m.created.dictationId"
                     :client="client" :dictation-id="m.created.dictationId" />
          `, { cancel: '!protecting() && $refs.draftProtection.close()' })}
        </template>
        <span class="sr-only" data-testid="created-id">{{ m.created.dictationId }}</span>
        <template v-if="!recorderOnly && !m.privateTake">
          <span :class="{ invisible: m.sendPreview }">${recorderPopupButton('draftAudience', AUDIENCE_TITLE)}</span>
          ${audienceDialog('draftAudience')}
        </template>
        <dialog v-if="m.sendPreview" ref="previewDialog" class="clinic-dialog" data-testid="send-preview"
                aria-labelledby="crv-submit-title" @cancel.prevent="c.cancelSubmit()">
          <header class="clinic-dialog__head"><h2 id="crv-submit-title" class="clinic-dialog__title" :autofocus="m.retrySend" tabindex="-1">Diktat einreichen</h2></header>
          <div class="clinic-dialog__body">
          <p v-if="m.sendPreview.default_label" style="margin: 0; overflow-wrap: anywhere">
            Vorgabe <strong data-testid="send-default">{{ m.sendPreview.default_label }}</strong>
          </p>
          <p v-else style="margin: 0">{{ c.text.targetUnavailable }}</p>
          <template v-if="m.sendPreview.options.length">
            <label for="crv-send-target" style="text-align: left">{{ m.sendPreview.default_label ? 'Anderes Ziel wählen' : 'Ziel wählen' }}</label>
            <select id="crv-send-target" :value="m.selectedTarget" :disabled="m.retrySend || m.savingDefault || m.phase === 'submitting'"
                    @change="c.selectTarget(Number($event.target.value))" style="${FIELD_TOUCH}; min-width: 0">
              <option :value="-1" :disabled="!m.sendPreview.default_label">{{ m.sendPreview.default_label ? 'Vorgabe verwenden' : 'Bitte wählen' }}</option>
              <option v-for="(target, index) in m.sendPreview.options" :key="index" :value="index">{{ target.label }}</option>
            </select>
          </template>
          <template v-if="!recorderOnly">${recorderPopupButton('submitAudience', AUDIENCE_TITLE)}</template>
          <p v-if="m.showStatusBySend" role="status" data-testid="status">{{ m.message }}</p>
          <p v-if="!recorderOnly && m.defaultNotice" role="status" data-testid="default-notice">{{ m.defaultNotice }}</p>
          </div>
          <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
            <button v-if="!m.retrySend" type="button" class="button" autofocus
                    :disabled="m.phase === 'submitting' || m.savingDefault" @click="c.cancelSubmit()">{{ c.text.cancel }}</button>
            <button v-if="!recorderOnly && m.sendPreview.options.length && !m.retrySend" type="button" class="button"
                    :disabled="!m.canSaveDefault" @click="c.saveRecipientDefault()">Als Standard speichern</button>
            <button v-if="m.sendPreview.default_label || m.sendPreview.options.length" type="button" class="button accent"
                    data-testid="confirm-send" :aria-keyshortcuts="shortcuts.send" :disabled="!m.canConfirm" @click="c.submit()">{{ m.retrySend && m.phase !== 'submitting' ? 'Erneut einreichen' : 'Jetzt einreichen' }}</button>
          </div></footer>
        </dialog>
        <template v-if="!recorderOnly && m.sendPreview">${audienceDialog('submitAudience')}</template>
        <fieldset class="actions" :disabled="protecting()" style="justify-content: center; border: 0; padding: 0; margin: 0; min-inline-size: 0">
          <button v-if="!m.privateTake && !['submitted', 'notDraft'].includes(m.phase)" ref="submitOpener"
                  type="button" class="button primary" style="${TOUCH}" data-testid="submit-draft" :aria-keyshortcuts="shortcuts.send" :disabled="!m.canSubmit || m.categoriesLoading"
                  @click="c.prepareSubmit()">{{ recorderOnly ? 'Senden' : c.text.submit }}</button>
          <button v-if="!recorderOnly" type="button" class="button quiet" style="${TOUCH}" data-testid="open-created" @click="c.openCreated()">{{ m.mode === 'file' ? c.text.open : 'Diktat öffnen' }}</button>
          <template v-if="!recorderOnly">
            <button v-if="m.mode === 'file'" type="button" class="button" style="${TOUCH}" data-testid="to-worklist" @click="c.toWorklist()">{{ c.text.toWorklist }}</button>
            <button type="button" class="button" style="${TOUCH}" data-testid="another" :disabled="m.draft?.saving || m.draft?.loading" @click="c.another()">{{ c.text.title }}</button>
          </template>
        </fieldset>
      </div>
    <div v-if="m.mode === 'record' && (m.handmic.message || (!m.created && m.handmic.available))" style="margin-block-start: var(--ui-space-3); font-size: .875rem">
      <button v-if="!m.created && m.handmic.available" type="button" class="button quiet" style="${TOUCH}" data-testid="handmic-pair"
              :disabled="!m.authorized || !m.handmic.canPair" @click="c.handmic.pair()">{{ c.text.pairHandmic }}</button>
      <p v-if="m.handmic.message" role="status" aria-live="polite" data-testid="handmic-status" style="margin: 0">{{ m.handmic.message }}</p>
    </div>
    <div v-if="m.canSaveRecording" style="margin-top: var(--ui-space-3)">
      <button type="button" class="button" style="${TOUCH}; width: 100%" data-testid="rec-save-draft" @click="c.saveRecording()">
        {{ m.phase === 'review' ? c.text.upload : c.text.retrySave }}
      </button>
    </div>
    <div v-if="!recorderOnly && !m.isPrivate && (m.editableDraftId || m.sendPreview || m.phase === 'checkingTarget')" class="actions justify-center mt-3">
      <button ref="audioEditButton" type="button" class="button !min-h-12"
              :class="{ invisible: !m.editableDraftId }" data-testid="edit-created-audio" @click="openAudioEdits">Audio bearbeiten</button>
    </div>
  </div>
  <teleport v-if="showOpenTakeFacts" to="#clinic-open-take-facts">
    <p data-testid="open-take-facts">{{ startedClock ? 'Uhrzeit ' + startedClock + ' · ' : '' }}Dauer {{ elapsed }}</p>
  </teleport>
</section>`;


export const RecordingView = {
    name: 'ClinicRecordingView',
    components: { BatchImportPanel, CorrectionView, DraftSendFields, RequiredCategories, SavedSummary },
    emits: ['open', 'worklist', 'overview', 'take'],
    props: {
        client: { type: Object, default: null },
        currentUser: { type: Object, required: true },
        recorder: { type: Object, required: true },
        uploadFile: { type: Function, required: true },
        player: { type: Object, default: null },
        authorized: { type: Function, default: null },
        vue: { type: Object, default: null },
        microphone: { type: Object, default: null },
        iosWakeLockWarning: { type: String, default: '' },
        // The recorder policy is unverified until deployment supplies confirmation.
        recorderOnly: Boolean,
        active: { type: Boolean, default: true },
        target: { type: Object, default: null },
    },
    setup(props, ctx) {
        const V = props.vue || (typeof window !== 'undefined' ? window.Vue : null);
        if (!V) throw new Error('Vue is required to mount the recording view');
        const registerSwitch = V.inject?.('clinicUserSwitch', null);
        let unregisterSwitch;
        const emit =(name, payload) => { if (ctx && typeof ctx.emit === 'function') ctx.emit(name, payload); };
        const history = globalThis.window?.history;
        const mediaRecorderOnly = V.ref(false);
        const batchImportOpen = V.ref(false);
        const matchMedia = globalThis.window?.matchMedia?.bind(globalThis.window);
        const coarsePointer = matchMedia?.('(pointer: coarse)');
        const stopWatchingDisplay = matchMedia && watchRecorderOnly(matchMedia, (only) => { mediaRecorderOnly.value = only; });
        const recorderOnly = V.computed(() => props.recorderOnly || mediaRecorderOnly.value);
        const accountId = props.currentUser.id;
        const authorized = () => props.currentUser?.id === accountId && props.authorized?.() !== false;
        const c = createRecordingViewController({
            client: props.client,
            currentUser: props.currentUser,
            recorder: props.recorder,
            uploadFile: props.uploadFile,
            player: props.player,
            authorized,
            hid: globalThis.navigator?.hid,
            usesTouch: () => Boolean(props.recorderOnly || mediaRecorderOnly.value || coarsePointer?.matches),
            focusedRecordingType: () => root.value?.querySelector('[data-recording-type]:focus:enabled')?.dataset.recordingType,
            microphone: props.microphone,
            recorderOnly: () => recorderOnly.value,
            isPhone: () => recorderOnly.value,
            active: () => props.active,
            oneButton: true,
            draftMetadata: true,
            inlineReview: true,
            draftId: props.target ? (props.target.append ? null : props.target.id) : history?.state?.recordingDraftId,
            appendDraftId: props.target?.append ? props.target.id : null,
            onDraft: (id) => {
                if (props.active) history?.replaceState({ ...history.state, recordingDraftId: id }, '');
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
                busy: phase === 'sending' || model.mobileCompletion && !model.canStartAnother || model.phase === 'submitting',
                privateTake: model.privateTake,
                recordingType: model.recordingType,
                canSend: stopActionLabel(model) === 'Beenden und senden',
            });
        });
        coarsePointer?.addEventListener('change', c.handmic.sync);
        V.watch?.(mediaRecorderOnly, () => c.handmic.sync());
        V.watch?.(() => props.active, (active) => {
            if (active === false) c.machine.pauseActiveMedia(c.machine.getState().phase);
            c.handmic.sync();
        });
        ctx?.expose?.({
            resumeTake: (send) => {
                if (c.machine.getState().phase === 'paused') return send ? c.stop() : c.resume();
            },
            restoreTake: c.restoreTake,
        });
        const m = V.computed(() => (tick.value, c.model()));
        const stopLabel = V.computed(() => stopActionLabel(m.value));
        const startedClock = V.computed(() => {
            const match = /^Diktat \d{2}\.\d{2}\.\d{4} (\d{2}:\d{2})$/.exec(m.value.title || '');
            return match ? match[1] : '';
        });
        const factsTick = V.ref(0);
        V.watch?.(() => props.active, () => { V.nextTick(() => { factsTick.value += 1; }); });
        const showOpenTakeFacts = V.computed(() => {
            factsTick.value;
            return recorderOnly.value && props.active === false && ['recording', 'paused'].includes(m.value.phase)
                && typeof document !== 'undefined' && !!document.getElementById('clinic-open-take-facts');
        });
        V.watch?.(authorized, () => c.handmic.sync());
        const root = V.ref(null);
        const filePicker = V.ref(null);
        const fileDialog = V.ref(null);
        const fileChooseButton = V.ref(null);
        V.watch?.(() => recorderOnly.value && m.value.mode === 'file' && m.value.canSwitchMode, (returnToRecording) => {
            if (returnToRecording) c.setMode('record');
        });
        async function pick({ target }) {
            const file = target.files?.[0];
            target.value = '';
            if (file && c.selectFile(file).ok) {
                await V.nextTick();
                fileDialog.value?.showModal();
            }
        }
        async function cancelSelection() {
            if (!c.cancelFile().ok) return;
            await V.nextTick();
            fileChooseButton.value?.focus();
        }
        const previewDialog = V.ref(null);
        const submitOpener = V.ref(null);
        V.watch?.(() => !!m.value.sendPreview, (open) => {
            if (open) previewDialog.value?.showModal();
            else submitOpener.value?.focus();
        }, { flush: 'post' });
        const reviewHeading = V.ref(null);
        function sendReviewed() {
            if (m.value.mobileSendDefault) return c.sendReviewed(false);
        }
        const localPicker = V.ref(null);
        const microphonePicker = V.ref(null);
        function closeMicrophoneDialog(dialog) {
            if (m.value.microphoneSwitching) return;
            c.cancelMicrophone();
            dialog.close();
        }
        async function finishMicrophoneChoice(confirm) {
            if (confirm) await c.confirmMicrophone();
            else c.cancelMicrophone();
            await V.nextTick();
            microphonePicker.value?.focus();
        }
        const protection = V.ref(null);
        const Protection = { ...DictationProtectionComponent(V), mounted() { void this.model.load(); } };
        const protecting = () => protection.value?.model.state.status === 'busy';
        const editingDraft = V.ref(null);
        const audioEditButton = V.ref(null);
        const recordingTypes = props.target?.append ? RECORDING_TYPES.filter(({ id }) => id === REPORT) : RECORDING_TYPES;
        const purposeTypes = [recordingTypes.find(({ id }) => id === REPORT), ...recordingTypes.filter(({ id }) => id !== REPORT)];
        const chosenType = V.computed(() => m.value.selectedRecordingType);
        const preparingRecording = V.computed(() => m.value.mode === 'record' && !m.value.created && ['title', 'ready'].includes(m.value.phase));
        const selectedType = V.computed(() => RECORDING_TYPES.find(({ id }) => id === (preparingRecording.value ? chosenType.value : m.value.recordingType)));
        const recorderScreen = V.computed(() => m.value.mode === 'record' && !m.value.created
            && (preparingRecording.value || ['recording', 'paused'].includes(m.value.phase)));
        const postCapture = V.computed(() => m.value.mode === 'record' && (Boolean(m.value.created)
            || ['review', 'sending', 'failed'].includes(m.value.capturePhase)));
        const reviewComplete = V.computed(() => m.value.saveConfirmed && (m.value.mobileCompletion
            || m.value.capturePhase === 'sent' || m.value.phase === 'submitted' || m.value.privateSaved));
        const canRetake = V.computed(() => m.value.authorized && (m.value.created ? m.value.canLeaveReview
            : ['review', 'failed'].includes(m.value.capturePhase)));
        const recorderWait = V.computed(() => {
            if (reviewComplete.value || !m.value.authorized) return null;
            const { waitKind, uploadPercent } = m.value;
            if (waitKind === 'uploading') {
                const text = uploadPercent === null
                    ? UPLOADING_LABEL
                    : `${UPLOADING_LABEL} ${uploadPercent} %`;
                return { text, testId: 'status' };
            }
            if (waitKind === 'confirming') {
                return { text: SAVING_LABEL, testId: 'status' };
            }
            if (waitKind === 'saving') {
                return { text: SAVING_LABEL, testId: 'save-status' };
            }
            return null;
        });
        const reviewStatus = V.computed(() => {
            const { message, capturePhase, created, draft, privateTake, phase, routing, retryingTake, sendPreview, targetLabel } = m.value;
            if (recorderWait.value || retryingTake || message === TEXT.sent || message === TEXT.takeSendUnconfirmed
                || capturePhase === 'sending') return '';
            if (message) return message;
            if (routing && !privateTake) return TEXT[routing];
            if (created && draft?.fields && !draft.canSend && phase !== 'notDraft') return 'Sie können diesen Entwurf nicht senden.';
            if (recorderOnly.value && sendPreview && !targetLabel) {
                return 'Kein Sekretariat hinterlegt. Die Aufnahme bleibt als Entwurf gespeichert.';
            }
            return '';
        });
        const recorderTitle = V.computed(() => {
            if (!recorderScreen.value) return TEXT.title;
            if (m.value.phase === 'paused') return 'Aufnahme pausiert';
            if (m.value.phase === 'recording') return PHASE_CAPTIONS.recording;
            if (!m.value.startError || m.value.starting) return TEXT.title;
            return m.value.startError === 'start_failed' ? 'Aufnahme konnte nicht starten' : 'Mikrofon nicht verfügbar';
        });
        const captureFormat = V.computed(() => props.microphone?.formats?.find(({ mimeType }) => mimeType === props.microphone.mimeType)?.label
            || 'Automatisch');
        const captureReady = V.computed(() => m.value.captureAvailable !== false
            && (m.value.starting || m.value.canStart)
            && (chosenType.value !== REPORT || !m.value.routing));
        const routingHint = V.computed(() => chosenType.value === REPORT && m.value.routing ? c.text[m.value.routing] : '');
        const status = V.computed(() => {
            const { mode, routing, message, starting, privateSaved, created } = m.value;
            if (privateSaved || (routing && message === c.text[routing]
                && !created && (mode === 'file' || preparingRecording.value))) return '';
            if (recorderScreen.value) {
                if (starting) return 'Mikrofon wird geprüft …';
                if (message) return message;
                if (m.value.phase === 'recording') return 'Mikrofon zeichnet auf';
                if (m.value.phase === 'paused') return 'Die Aufnahme ist unterbrochen.';
                return PHASE_CAPTIONS.ready;
            }
            return message;
        });
        const focusTarget = V.computed(() => {
            const { mode, phase, created, privateSaved, retryingTake } = m.value;
            if (postCapture.value) {
                if (reviewComplete.value || !created) return '#crv-title';
                if (retryingTake) return '[data-testid="confirm-send"]';
                return '#crv-title';
            }
            if (privateSaved || phase === 'submitted' || phase === 'notDraft') return '[data-testid="open-created"]';
            if (retryingTake) return '[data-testid="confirm-send"]';
            if (mode === 'record' && !created && ['review', 'failed'].includes(phase)) return '[data-testid="rec-send"]';
            if (created) return '[data-testid="submit-draft"]:not(:disabled), [data-testid="open-created"]';
            if (mode === 'file' && phase !== 'sending') return '#crv-file-types';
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
        async function beginRecording() {
            if (!preparingRecording.value || !captureReady.value || m.value.starting) return;
            return c.start(chosenType.value);
        }
        function openFileMode() {
            if (m.value.canSwitchMode && !m.value.starting) {
                c.setMode('file');
            }
        }
        function openAudioEdits() {
            editingDraft.value = c.model().editableDraftId;
        }
        async function closeAudioEdits() {
            editingDraft.value = null;
            V.nextTick(() => audioEditButton.value?.focus());
            if (postCapture.value) {
                await c.loadDraft();
                await refreshSavedAudio(savedAudioId.value);
            }
        }
        const reviewSource = () => props.player ? null : props.recorder.reviewSource?.();
        let probingDuration = false;
        const { outputSupported, outputs, outputId, chooseOutput, chooseOutputFromSelect, bindOutput } = usePlaybackOutput(V);
        function bindReview(media) {
            bindOutput(media);
            if (!media) {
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
        const canUseShortcuts = () => props.active !== false && !editingDraft.value && m.value.mode === 'record' && m.value.authorized !== false
            && props.authorized?.() !== false;
        const finishAction = () => {
            const { phase, created, canSubmit, categoriesLoading, routing, privateTake, sendPreview, canConfirm } = m.value;
            if (protecting()) return null;
            if (postCapture.value) {
                if (!created && ['failed', 'review'].includes(phase) && enabled('send')) return c.sendRecording;
                return m.value.mobileSendDefault && !reviewComplete.value ? sendReviewed : null;
            }
            if (privateTake) return null;
            if (!created) {
                if (routing) return null;
                return (phase === 'review' || phase === 'failed') && enabled('send') ? c.sendRecording : null;
            }
            if (routing || categoriesLoading || ['retryPending', 'submitted', 'notDraft', 'submitting', 'checkingTarget'].includes(phase)) return null;
            if (sendPreview) return canConfirm ? c.submit : null;
            return canSubmit ? c.prepareSubmit : null;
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
                start: preparingRecording.value && captureReady.value && !m.value.starting ? toggle : null,
                pause: enabled('pause') ? toggle : null,
                resume: enabled('resume') ? toggle : null,
                stop: enabled('stop') ? withSpace(ariaChord('stop')) : null,
                send: finishAction() ? ariaChord('finish') : null,
            };
        });
        function onKeydown(event) {
            if (!canUseShortcuts()) return;
            const dialog = event.target?.closest?.('dialog:modal');
            if (dialog?.tagName === 'DIALOG' && dialog !== previewDialog.value) return;
            const { phase, created } = m.value;
            const toggle = !created && CAPTURE_TOGGLE[phase];
            const review = postCapture.value && !reviewComplete.value && enabled('play');
            const actions = {};
            let result;
            const bind = (id, action) => { actions[id] = () => { result = action(); }; };
            if (toggle && enabled(toggle)) bind('record_toggle', c[toggle]);
            else if (preparingRecording.value && captureReady.value && !m.value.starting) bind('record_toggle', beginRecording);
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
        const savedAudio = V.ref(null);
        const savedAudioId = V.computed(() => postCapture.value && !reviewComplete.value && m.value.authorized && !props.player
            ? m.value.created?.dictationId : null);
        let audioRequest = 0;
        async function refreshSavedAudio(id) {
            const mine = ++audioRequest;
            savedAudio.value = null;
            if (!id || !props.client?.request) return;
            let res;
            try {
                res = await props.client.request('/dictations/' + encodeURIComponent(id) + '/audio-revisions/current');
            } catch {
                res = { outcome: 'network' };
            }
            if (mine === audioRequest && id === savedAudioId.value) savedAudio.value = readAudioRevision(id, res);
        }
        V.watch?.(() => savedAudioId.value, refreshSavedAudio, { immediate: true });
        V.watch?.(reviewComplete, async (complete) => {
            if (!complete || props.active === false) return;
            await V.nextTick();
            reviewHeading.value?.focus();
        });
        const reviewAudio = V.computed(() => m.value.created ? savedAudio.value?.src : previewUrl.value);
        const reviewMediaNotice = V.computed(() => m.value.authorized ? savedAudio.value?.message : '');
        const reviewDuration = V.computed(() => m.value.duration || (!m.value.created ? elapsed.value : ''));
        function recheckRouting() {
            if (m.value.routing) void c.checkRouting();
        }
        const filledMeter = V.computed(() => Math.ceil(Math.sqrt(level.value) * 24));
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
            if (m.value.created) void c.loadDraft().then(() => {
                if (!recorderOnly.value && m.value.saveConfirmed) c.openCreated();
            });
        });
        V.onBeforeUnmount?.(() => {
            audioRequest += 1;
            unregisterSwitch?.();
            off();
            recordLevel.stop();
            stopWatchingDisplay?.();
            coarsePointer?.removeEventListener('change', c.handmic.sync);
            doc?.removeEventListener('keydown', onKeydown);
            doc?.defaultView?.removeEventListener('online', recheckRouting);
            return c.dispose();
        });
        return {
            c,
            m,
            root,
            recorderOnly, batchImportOpen, filePicker, fileDialog, fileChooseButton, pick, cancelSelection,
            previewDialog, submitOpener, reviewHeading, sendReviewed,
            microphonePicker, finishMicrophoneChoice, closeMicrophoneDialog,
            Protection, protection, protecting,
            selectedType, chosenType, preparingRecording, purposeTypes, purposeIcons: RECORDING_TYPE_ICON_KEYS,
            recorderScreen, recorderTitle, captureReady, chooseType: c.selectRecordingType, beginRecording, openFileMode, routingHint, status,
            postCapture, reviewComplete, recorderWait, reviewStatus, reviewDuration, reviewAudio, reviewMediaNotice, canRetake,
            captureFormat,
            editingDraft, audioEditButton, openAudioEdits, closeAudioEdits,
            reviewSource,
            bindReview,
            outputSupported, outputs, outputId, chooseOutput, chooseOutputFromSelect,
            loadReview,
            finishDurationProbe,
            shortcuts,
            labels: LABELS,
            stopLabel, secretariatName, showOpenTakeFacts, startedClock,
            icons: RECORDER_ICON_KEYS,
            recordingTypes,
            localPicker,
            async chooseLocal() {
                if (!c.canOpenLocal()) return;
                if (m.value.canSaveLocal && !await confirmDialog({
                    title: 'Datei öffnen', message: 'Die aktuelle Aufnahme durch eine Datei ersetzen?',
                    confirmLabel: 'Datei öffnen', cancelLabel: 'Abbrechen', danger: true,
                })) return;
                localPicker.value?.click();
            },
            pickLocal({ target }) {
                const file = target.files?.[0];
                target.value = '';
                if (file) c.openLocal(file);
            },
            reloadDraft: async () => {
                if (await confirmDialog(RELOAD_DRAFT_QUESTION)) void c.loadDraft();
            },
            enabled, level, filledMeter, elapsed, previewUrl,
            levelInactive: V.computed(() => m.value.phase !== 'recording'),
            act: (id) => { if (id !== 'start' && RECORDER_ACTIONS.includes(id)) c[id](); },
            discard: async () => {
                if (!canRetake.value || protecting()) return;
                const created = m.value.created;
                const agreed = await confirmDialog({
                    title: 'Neue Aufnahme',
                    message: created
                        ? 'Eine neue Aufnahme ersetzt die aktuelle Aufnahme hier. Ihr gespeicherter Entwurf bleibt unter Aufnahmen erhalten.'
                        : 'Eine neue Aufnahme ersetzt die aktuelle Aufnahme. Wenn Sie sie behalten möchten, brechen Sie ab und speichern Sie sie als Entwurf.',
                    confirmLabel: 'Neue Aufnahme', cancelLabel: 'Abbrechen', danger: !created,
                });
                // The recording may have changed while the question was open
                if (!agreed || !canRetake.value || protecting()) return;
                if (created) c.another();
                else void c.cancel();
            },
            backToRecorder: () => c.setMode('record'),
        };
    },
    template: RECORDING_TEMPLATE,
};

export const ReportSend = {
    props: {
        client: { type: Object, required: true },
        currentUser: { type: Object, required: true },
        dictationId: { type: String, required: true },
        active: Boolean,
        editorBusy: Boolean,
        textRevisionId: String,
        shortcut: String,
        vue: { type: Object, default: null },
    },
    components: { DraftSendFields, RequiredCategories },
    emits: ['sent', 'later', 'again', 'overview'],
    setup(props, { emit, expose }) {
        const V = props.vue || window.Vue;
        const userId = props.currentUser.id;
        const c = createRecordingViewController({
            client: props.client,
            currentUser: props.currentUser,
            recorder: {},
            draftId: props.dictationId,
            draftMetadata: true,
            inlineReview: true,
            reportEditor: true,
            authorized: () => props.active && props.currentUser.id === userId,
        });
        const tick = V.ref(0);
        const off = c.subscribe(() => { tick.value += 1; });
        const m = V.computed(() => (tick.value, c.model()));
        const rememberTarget = V.ref(false);
        const protection = V.ref(null);
        const Protection = { ...DictationProtectionComponent(V), mounted() { void this.model.load(); } };
        const completion = V.ref(null);
        const busy = V.computed(() => props.editorBusy || protection.value?.model.state.status === 'busy');
        const canSend = V.computed(() => m.value.canConfirm && !busy.value);
        const canLeave = V.computed(() => m.value.canLeaveReview && !busy.value);
        async function load() {
            if (!props.active || m.value.draft?.dirty || m.value.phase === 'submitted' || m.value.retrySend) return;
            await c.loadDraft();
        }
        async function reloadDraft() {
            if (!m.value.draft?.dirty || await confirmDialog(RELOAD_DRAFT_QUESTION)) {
                return c.loadDraft();
            }
        }
        async function sendReviewed() {
            if (!canSend.value) return;
            if ((await c.sendReviewed(rememberTarget.value)).ok) {
                emit('sent');
                await V.nextTick();
                completion.value?.focus();
            }
        }
        expose({ canSend: () => canSend.value, sendReviewed });
        V.watch(() => [props.active, props.textRevisionId], load, { immediate: true });
        V.watch([() => m.value.sendPreview, () => m.value.selectedTarget], () => { rememberTarget.value = false; });
        V.onMounted(() => { if (props.active) void c.loadCategories(); });
        V.onBeforeUnmount(() => { off(); void c.dispose(); });
        return {
            c, m, canSend, canLeave, rememberTarget, Protection, protection, completion,
            secretariatName,
            reloadDraft, sendReviewed,
        };
    },
    template: `
<section class="clinic-report-send" aria-label="Versand ans Sekretariat">
  <div v-if="m.phase === 'submitted'" class="recorder-complete" data-testid="report-sent">
    ${CHECK_ICON}
    <h2 id="ccv-report-sent" ref="completion" tabindex="-1">Aufnahme gespeichert</h2>
    <p role="status" data-testid="saved-routing">{{ m.savedRouting }}</p>
    <p v-if="m.textPending" class="clinic-ki-wait" role="status" aria-live="polite" data-testid="saved-text">
      <i class="cl-spin" data-clinic-icon="loading" aria-hidden="true"></i>
      <span class="clinic-ki-wait__text">{{ m.savedText || '${TEXT_PENDING_LABEL}' }}
        <span class="clinic-ki-wait__hint">${BACKGROUND_TRANSCRIPTION_HINT}</span>
      </span>
    </p>
    <p v-else-if="m.savedText" role="status" data-testid="saved-text">{{ m.savedText }}</p>
    <p v-if="m.confirmedTarget">{{ m.destinationName || secretariatName(m.confirmedTarget) }}</p>
    <p v-if="m.duration">Dauer {{ m.duration }}</p>
    <div class="recorder-complete-actions">
      <button type="button" class="button primary" @click="$emit('again')">${TEXT.another}</button>
      <button type="button" class="button quiet" @click="$emit('overview')">Zur Übersicht</button>
    </div>
    <div class="recorder-complete-progress" aria-hidden="true"></div>
  </div>
  <template v-else-if="!m.privateTake && m.authorized">
  <section class="recorder-destination" aria-label="Versandziel und Zugriff">
    <p data-testid="send-destination"><strong>Geht an:</strong> {{ m.targetTeam || (m.targetLabel ? 'Sekretariat' : 'Noch nicht bestätigt') }}</p>
    <div v-if="m.targetAudience?.length" data-testid="recipient-audience">
      <p><strong>Anhören und lesen können:</strong></p>
      <ul>
        <li v-for="(entry, index) in m.targetAudience" :key="index">
          <strong>{{ entry.name }}</strong><template v-if="entry.teams.length"> ({{ entry.teams.join(', ') }})</template>
          · {{ c.fullAccess(entry) ? 'Ton und Text' : entry.audio ? 'Nur Ton' : 'Nur Text' }}
        </li>
      </ul>
    </div>
    <p v-else-if="m.targetLabel" data-testid="recipient-audience">{{ m.targetAudience ? 'Keine Personen mit Ton- oder Textzugriff aufgeführt.' : c.text.audienceUnknown }}</p>
    <button v-if="m.sendPreview?.options.length" type="button" class="button quiet" aria-controls="crv-recipient-choice"
            aria-haspopup="dialog" :disabled="m.retrySend || m.savingDefault || m.phase === 'submitting'"
            @click="$refs.targetDialog.showModal()">Ändern</button>
    <dialog v-if="m.sendPreview?.options.length" ref="targetDialog" id="crv-recipient-choice" class="clinic-dialog" aria-labelledby="crv-review-target-title">
      <header class="clinic-dialog__head"><h2 id="crv-review-target-title" class="clinic-dialog__title">Ziel wählen</h2></header>
      <div class="clinic-dialog__body">
      <div class="clinic-dialog__field">
      <label for="crv-review-target">Ziel wählen</label>
      <select id="crv-review-target" autofocus :value="m.selectedTarget"
              :disabled="m.retrySend || m.savingDefault || m.phase === 'submitting'"
              @change="c.selectTarget(Number($event.target.value)); rememberTarget = false">
        <option :value="-1" :disabled="!m.sendPreview.default_label">{{ m.sendPreview.default_label || 'Bitte wählen' }}</option>
        <option v-for="(target, index) in m.sendPreview.options" :key="index" :value="index">{{ target.label }}</option>
      </select>
      <label class="recorder-check-option"><input v-model="rememberTarget" type="checkbox" :disabled="!m.canSaveDefault"> Als Standard speichern</label>
      </div>
      </div>
      <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
        <button type="button" class="button" @click="$refs.targetDialog.close()">Auswahl schliessen</button>
      </div></footer>
    </dialog>
    <p v-if="m.defaultNotice" role="status" data-testid="default-notice">{{ m.defaultNotice }}</p>
    <p v-if="m.sendPreview && !m.targetLabel">{{ c.text.targetUnavailable }}</p>
    <button v-if="m.canReviewTarget && !m.sendPreview" type="button" class="button quiet" @click="c.prepareSubmit()">Ziel erneut prüfen</button>
    <button v-if="!m.draft?.fields && !m.draft?.loading && m.phase !== 'notDraft'" type="button"
            class="button quiet" @click="c.loadDraft()">Entwurf erneut laden</button>
    <button v-if="m.draft?.stale" type="button" class="button quiet" @click="reloadDraft">Gespeicherten Stand laden</button>
  </section>
  <required-categories v-if="m.categories.length" :items="m.categories" :disabled="!m.canSelectCategory" @select="c.selectCategory" />
  <template v-if="m.draft && m.phase !== 'notDraft'">
    ${recorderPopup('reportDetails', 'Details (optional)', 'Details (optional)', `
    <draft-send-fields :m="m" :c="c" :inline="true" @reload="reloadDraft" />
    <p v-if="m.draft.dirty">Speichern Sie Ihre Änderungen vor dem Senden.</p>
    <div v-if="m.authorized" v-show="m.canSubmit && !m.retrySend" class="draft-protection">
      <component :is="Protection" ref="protection" :client="client" :dictation-id="dictationId" />
    </div>
    `, { cancel: '!(protection?.model.state.status === \'busy\' || m.draft?.saving) && $refs.reportDetails.close()' })}
  </template>
    <p v-if="m.draft?.fields && !m.draft.canSend" role="status">Sie können diesen Entwurf nicht senden.</p>
    <p v-if="editorBusy" role="status">Speichern Sie Ihre Textänderungen vor dem Senden.</p>
    <p v-if="m.message && m.message !== c.text.sent" role="status">{{ m.message }}</p>
    <template v-if="m.saveConfirmed">
      <p>Aufnahme gespeichert</p>
      <p role="status" data-testid="saved-routing">{{ m.savedRouting }}</p>
      <p v-if="m.textPending" class="clinic-ki-wait" role="status" aria-live="polite" data-testid="saved-text">
        <i class="cl-spin" data-clinic-icon="loading" aria-hidden="true"></i>
        <span class="clinic-ki-wait__text">{{ m.savedText || '${TEXT_PENDING_LABEL}' }}</span>
      </p>
      <p v-else-if="m.savedText" role="status" data-testid="saved-text">{{ m.savedText }}</p>
    </template>
    <div class="actions">
      <button v-if="m.draft?.canSend" type="button" class="button primary" data-testid="confirm-send"
              :disabled="!canSend" :aria-keyshortcuts="canSend ? shortcut : null"
              @click="sendReviewed">Ans Sekretariat senden</button>
      <button type="button" class="button quiet" data-testid="send-later" :disabled="!canLeave" @click="$emit('later')">Später senden</button>
    </div>
  </template>
</section>`,
};

export function registerRecordingView(app) {
    app.component('clinic-recording-view', RecordingView);
    app.component('clinic-report-send', ReportSend);
    return app;
}
