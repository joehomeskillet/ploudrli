/**
 * Composed clinic correction view for typists (PAR-COR-001, PAR-COR-002, PAR-COR-005).
 *
 * One Vue view over the eight correction building blocks: correction-editor-ui
 * (text, audio revision, lease, templates), correction-alignment-ui (text/audio
 * words), correction-waveform-ui, playback-tempo-ui, correction-modes-ui,
 * correction-save-ui, audio-markers-ui and playback-gain-ui. Nothing from those
 * modules is re-implemented; the composed view owns only the wiring.
 *
 * Shared wiring (one instance per dictation):
 *   - one editor (w149) with its single lease controller; the save module reads
 *     the lease through an adapter on the editor's authoritative lease state;
 *   - one audio element; its play position feeds alignment, markers, save and
 *     modes, the element itself feeds tempo (w152) and gain (w156).
 * Switching `dictationId` re-keys the inner body, which disposes every child,
 * releases the held lease and clears all clinical data held in memory. Nothing is
 * written to browser storage. Colours come from tokens.js, requests from the
 * injected api-client.js client.
 *
 * Owner decisions applied: W6 default mode "Auf zu hörendes Wort zeigen"
 * (correction-modes-ui), W10 text and audio follow every save (the alignment is
 * reloaded after each new text revision; words typed since carry no audio anchor),
 * W16 no patient data (the view shows the dictation id only).
 *
 * Exports:
 *   CorrectionView  Vue options; props client, dictationId, currentUser, vue,
 *                   recordingId?, createAudioContext?; emits `close`.
 *   registerCorrectionView(app)  app.component('clinic-correction-view', ...).
 *   createCorrectionViewController(options)  the controller behind the view.
 */

import { useCorrectionPlayerPosition } from './correction-player-position.js';
import { formatDictationReference, STATUS_LABELS } from './worklist-ui.js';
import { isPrivateRecordingType } from './recordings-ui.js';
import { createClinicApiClient } from './api-client.js';
import { BACKGROUND_TRANSCRIPTION_HINT } from './recorder-phases-ui.js';
import { FOCUS_INDICATOR, surfaceFor } from './tokens.js';
import { CorrectionAudioPanel, DictationSummary, createCorrectionToolbar, useCorrectionEditor, vTip, createRepeatTranscription, REPEAT_TEXT, insertDocumentChoiceRun } from './correction-editor-ui.js';
import { LABELS as ALIGN_LABELS, createPlaybackHighlighter, useCorrectionAlignment } from './correction-alignment-ui.js';
import { CorrectionWaveform } from './correction-waveform-ui.js';
import { createHandmicView } from './handmic-webhid.js';
import { PlaybackTempo, TEMPO_MAX, TEMPO_MIN, usePlaybackTempo } from './playback-tempo-ui.js';
import { BACKSTEP_UNITS, MODES, useCorrectionModes } from './correction-modes-ui.js';
import { useCorrectionSave } from './correction-save-ui.js';
import { useCorrectionVocabulary } from './correction-vocabulary-ui.js';
import { applyReplacements, findMatches, transformSelectionCase } from './correction-toolbar-ui.js';
import { FORMATS, label as richTextLabel, sanitizePaste } from './richtext-editor-ui.js';
import { AudioMarkers } from './audio-markers-ui.js';
import { PlaybackGain, usePlaybackGain, usePlaybackOutput } from './playback-gain-ui.js';
import { dispatchBinding, displayChord, KEY_BINDING_LABELS, KEY_BINDING_SCOPE, useKeyBindings } from './key-bindings-ui.js';
import { createVocabularyStore, useVocabularyEntryDialog, VOCABULARY_ENTRY_DIALOG } from './vocabulary-ui.js';
import { FinishOptions } from './finish-options-ui.js';
import { createWorkflowActions } from './workflow-actions-ui.js';
import { showToast } from '../modules/utils/toast.js';
import { confirmDialog } from '../modules/utils/dialogs.js';

export const COMPOSE_CORRECTION_VERSION = 1;

const CLINIC_OPEN_MODES = Object.freeze(['author_case', 'player', 'correction', 'details', 'private']);
const SESSION_FORMATS = Object.freeze([
    { id: 'sdict', label: 'Diktatdatei (.sdict)', mime: 'application/zip' },
    { id: 'rtf', label: 'Formatierter Text (.rtf)', mime: 'application/rtf' },
    { id: 'txt', label: 'Reiner Text (.txt)', mime: 'text/plain' },
]);

function downloadSession(blob, format) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'diktat.' + format;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/**
 * Where a list open event lands.
 * An own private recording opens read-only. Report author cases go to the existing editor.
 * An explicit details action (including the Aufnahmen arrow) still opens details.
 * A permitted typist reaches the player for audio still to write, and the correction editor
 * for a recognised case or a document. A denied row stays closed (null).
 */
export function resolveClinicOpenTarget(payload, context) {
    const ctx = context || {};
    if (!payload || typeof payload !== 'object') return null;
    if (payload.denied === true || payload.permitted === false) return null;
    const mode = payload.mode;
    if (!CLINIC_OPEN_MODES.includes(mode)) return null;
    if (payload.dictationId === undefined || payload.dictationId === null || payload.dictationId === '') return null;
    const id = String(payload.dictationId);
    if (mode === 'details') return { surface: 'details', dictationId: id, openMode: null };
    const user = ctx.user || {};
    const role = String(user.role || ctx.role || '').toLowerCase();
    const authorId = payload.author_user_id != null ? payload.author_user_id : payload.authorUserId;
    const hasAuthor = authorId != null && user.id != null && String(user.id) !== '';
    const isAuthor = hasAuthor && String(authorId) === String(user.id);
    if (mode === 'private') return isAuthor && isPrivateRecordingType(payload.recordingType)
        ? { surface: 'private', dictationId: id, openMode: null } : null;
    if (mode === 'author_case' && !isAuthor && (hasAuthor || role === 'typist' || role === 'staff')) return null;
    if (mode === 'author_case' && !['clinic-recordings', 'clinic-worklist'].includes(ctx.view)
        && !(ctx.view === 'clinic-recording' && isAuthor)) {
        return { surface: 'details', dictationId: id, openMode: null };
    }
    const openMode = typistOpenMode(payload, mode);
    // Keep correction tools available after an explicit lease acquisition.
    return { surface: 'correction', dictationId: id,
        openMode: openMode === 'correction' && payload.readOnly === true ? 'correction-read' : openMode };
}

function typistOpenMode(payload, mode) {
    if (mode === 'author_case') return 'correction';
    const status = String(payload.status || '').toLowerCase();
    const kind = String(payload.source_kind || payload.sourceKind || '').toLowerCase();
    if (kind === 'document') return 'correction';
    if (kind === 'recognized' || status === 'zu_korrigieren') return 'correction';
    if (kind === 'audio' || status === 'zu_schreiben' || mode === 'player') return 'player';
    return 'correction';
}

/** The upstream player (modules/composables/audioPlayer.js) defines no skip step, so the view uses 3 s. */
export const STEP_SECONDS = 3;

/** V8 editor contract (UI8-004): skip and rewind step in seconds. Used when the controller runs with contract 'v8'. */
export const STEP_SECONDS_V8 = 5;
/** Extra save passes close() may run after the first one while edits are still dirty. */
const CLOSE_EXTRA_SAVES = 2;

export const TEXT = Object.freeze({
    title: 'Korrektur',
    page: 'Schreibplatz',
    playerPage: 'Wiedergabe',
    playerKind: 'Diktat',
    listenKind: 'Aufnahme',
    playerSubline: 'Aufnahme anhören. Der Text bleibt sichtbar und wird hier nicht umgeschrieben.',
    subline: 'Diktat prüfen, Text korrigieren und mit der Aufnahme abgleichen.',
    toWorklist: 'Zur Arbeitsliste',
    workspace: 'Schreibplatz',
    dictatedBy: 'Diktiert von',
    pool: 'Sekretariat',
    editing: 'Bearbeitung',
    workerHeld: 'Von Ihnen übernommen',
    workerForeign: 'Von anderer Person übernommen',
    workerLost: 'Übernahme verloren',
    workerFree: 'Noch nicht übernommen',
    templateMenu: 'Vorlage einfügen',
    blocksHeading: 'Textbausteine',
    blocksMore: 'Weitere Bausteine',
    blocksFailed: 'Textbaustein konnte nicht geladen werden.',
    openAssignment: 'Zuordnung offen',
    noPool: 'Kein Sekretariat zugeordnet',
    options: 'Wiedergabeoptionen',
    audioUnsynced: 'Text und Audio sind nicht synchronisiert.',
    highlightOn: 'Wortmarkierung ausschalten',
    highlightOff: 'Wortmarkierung einschalten',
    follow: 'Aktuelles Wort mitverfolgen',
    undo: 'Rückgängig',
    redo: 'Wiederholen',
    paragraph: 'Absatz einfügen',
    moveUp: 'Absatz nach oben',
    moveDown: 'Absatz nach unten',
    insertManual: 'Neuen Textabschnitt einfügen',
    marker: 'Prüfmarke einfügen',
    markerTip: 'Prüfmarke einfügen (noch nicht angebunden)',
    ctxAssignment: 'Zuständigkeit und Übernahme',
    ctxMarks: 'Prüfmarken und Hinweise',
    ctxOptions: 'Diktatdetails und Wiedergabeoptionen',
    // Visible short texts of the context buttons (persona f1-04); each is the start of the full name above.
    ctxAssignmentShort: 'Zuständigkeit',
    ctxMarksShort: 'Prüfmarken',
    ctxOptionsShort: 'Diktatdetails',
    closeContext: 'Kontext schliessen',
    ctxClosed: 'Kontextbereich',
    find: 'Im Text suchen',
    replace: 'Suchen und Ersetzen',
    upperCase: 'Auswahl in Grossbuchstaben',
    lowerCase: 'Auswahl in Kleinbuchstaben',
    fontDown: 'Text kleiner anzeigen',
    fontUp: 'Text grösser anzeigen',
    focusOn: 'Vollbild öffnen',
    focusOff: 'Vollbild schliessen',
    shortcuts: 'Tastaturhilfe',
    shortcutsClose: 'Tastaturhilfe schliessen',
    query: 'Suchen nach',
    replacement: 'Ersetzen durch',
    caseSensitive: 'Gross-/Kleinschreibung beachten',
    prev: 'Vorheriger Treffer',
    next: 'Nächster Treffer',
    replaceOne: 'Ersetzen',
    replaceAll: 'Alle ersetzen',
    closeSearch: 'Suche schliessen',
    noMatches: 'Keine Treffer',
    saveDirty: 'Speichern (nicht gespeicherte Änderungen)',
    dictation: 'Diktat',
    close: 'Schliessen',
    closeFailed: 'Schliessen nicht möglich: Die Änderungen konnten nicht gespeichert werden.',
    closeReleaseFailed: 'Das Ende der Bearbeitung konnte nicht bestätigt werden. Bitte versuchen Sie es erneut.',
    toolbar: 'Werkzeugleiste',
    noTemplate: 'Keine Vorlage gewählt',
    seekSelection: 'Zur Auswahl im Audio springen',
    reload: 'Neu laden',
    conflictChoice: 'Eigenen Text und Serverstand vergleichen und bewusst wählen.',
    keepMine: 'Eigenen Text behalten',
    takeServer: 'Serverstand übernehmen',
    compare: 'Vergleichen',
    mine: 'Eigener Text',
    server: 'Serverstand',
    retry: 'Erneut versuchen',
    text: 'Transkript',
    audio: 'Audio zum Diktat',
    alignment: 'Text und Audio',
    alignmentText: 'Transkript mit Audio-Zuordnung',
    wordAria: 'Wort abspielen',
    passageAria: 'Passage abspielen',
    startTyping: 'Hier mit dem Schreiben beginnen',
    unalignedMark: 'ohne Audio',
    markers: 'Marken im Audio',
    reviewTitle: 'Zu prüfende Wörter',
    reviewHint: 'Pfeiltasten wechseln den Treffer. Eingabe bestätigt, Esc wählt die Textstelle aus.',
    reviewConfirm: 'Bestätigen',
    reviewConfirmed: 'Bestätigt',
    reviewOpen: 'Offen',
    reviewNone: 'Keine offenen Treffer',
    reviewFailed: 'Bestätigung nicht möglich. Bitte erneut versuchen.',
    reviewLoadFailed: 'Treffer konnten nicht geladen werden.',
    reviewDraft: 'Geänderte Stelle zuerst speichern.',
    lease: 'Bearbeitungsstatus',
    save: 'Speichern',
    // Plain name for the vocabulary proposal. The action still marks the selection for later review.
    proposeWord: 'Wort merken',
    saveSection: 'Speicherstand',
    resume: 'Zur gespeicherten Position springen',
    mode: 'Korrekturmodus',
    modeGroup: 'Wiedergabe beim Korrigieren',
    modeRetry: 'Erneut speichern',
    readOnly: 'Schreibgeschützt: Bearbeitung zuerst anfordern.',
    readOnlyAccess: 'Sie haben für dieses Diktat Leserechte.',
    // Q-WORKLIST-POOL: a Sekretariat member takes an untaken dictation and writes in one step.
    take: 'Diktat übernehmen und schreiben',
    takeBusy: 'Diktat wird übernommen …',
    takeDone: 'Das Diktat ist Ihnen zugewiesen. Sie können jetzt schreiben.',
    takeGone: 'Dieses Diktat hat inzwischen eine andere Person übernommen. Bitte laden Sie die Seite neu.',
    takeFailed: 'Das Diktat konnte nicht übernommen werden. Bitte versuchen Sie es erneut.',
    readOnlyTake: 'Schreibgeschützt: Wählen Sie zuerst «Diktat übernehmen und schreiben».',
    readOnlyMember: 'Sie dürfen dieses Diktat nur lesen. Bitte melden Sie sich bei der Leitung Sekretariat.',
    unsaved: 'Nicht gespeicherte Änderungen sind vorhanden.',
    manual: 'Keine automatische Erkennung vorhanden. Bitte manuell transkribieren.',
    loading: 'Wird geladen …',
    keys: 'Tastatur: Strg + S speichert. Im Transkript hält die Wiedergabe beim Tippen an, wenn der Modus «Auf zu hörendes Wort zeigen» gewählt ist. Das Audio wird mit den Tasten des Players bedient.',
});

const plainRef = (init) => {
    let value = init;
    return { get value() { return value; }, set value(next) { value = next; } };
};

const PLAIN_VUE = Object.freeze({
    ref: plainRef,
    shallowRef: plainRef,
    computed: (fn) => ({ get value() { return fn(); } }),
});

const isNode = (n) => n !== null && typeof n === 'object';

/**
 * Client handed to every child. The editor clears the client context when it is
 * disposed, which would abort the lease release that is still in flight; only a
 * switch to a real dictation is forwarded, so the next dictation's context
 * replaces this one and a plain unmount lets the release finish.
 */
export function scopedClient(client) {
    if (!client || typeof client.request !== 'function') throw new Error('client is required');
    const shared = releaseState(client);
    return {
        request: (path, options) => {
            if (LEASE_RELEASE.test(String(path))) return trackRelease(shared, client.request(path, options));
            return shared.gate ? shared.gate.then(() => client.request(path, options)) : client.request(path, options);
        },
        command: (body, options) => client.command(body, options),
        switchContext(next) {
            if (!next || next.dictationId === null || next.dictationId === undefined) return;
            if (shared.pending.size === 0) {
                client.switchContext(next);
                return;
            }
            // A lease release of the previous dictation is still in flight. A context switch would abort it
            // and the server would keep the lease until it expires, so the switch waits for the release and
            // requests of the new dictation queue behind it.
            shared.next = next;
            shared.gate = Promise.allSettled([...shared.pending]).then(() => {
                const queued = shared.next;
                shared.next = null;
                shared.gate = null;
                if (queued) client.switchContext(queued);
            });
        },
    };
}

const LEASE_RELEASE = /\/leases\/release$/;
const releaseStates = new WeakMap();

function releaseState(client) {
    let shared = releaseStates.get(client);
    if (!shared) {
        shared = { pending: new Set(), gate: null, next: null };
        releaseStates.set(client, shared);
    }
    return shared;
}

function trackRelease(shared, promise) {
    const tracked = Promise.resolve(promise);
    shared.pending.add(tracked);
    const done = () => { shared.pending.delete(tracked); };
    tracked.then(done, done);
    return tracked;
}

/**
 * Lease access for the save module. The editor (w149) owns the only lease
 * controller; this adapter exposes its authoritative snapshot. A controller the
 * editor may expose later (`editor.leaseController`) is used as is.
 */
export function createLeaseAdapter(editor, vue) {
    if (editor.leaseController) return editor.leaseController;
    return {
        getState: () => editor.lease.value,
        subscribe(fn) {
            if (vue && typeof vue.watch === 'function') return vue.watch(editor.lease, (snap) => fn(snap));
            return () => {};
        },
        setUnsaved() { return false; },
        notifyGeneration() {},
    };
}

/**
 * Controller behind CorrectionView. `vue` supplies ref, shallowRef, computed and
 * optionally watch; without it plain (non-reactive) holders are used, which is
 * what the unit tests rely on.
 */
export function createCorrectionViewController(options) {
    const opts = options || {};
    const base = opts.client || createClinicApiClient();
    const scoped = scopedClient(base);
    const client = scoped;
    const user = opts.currentUser || {};
    if (opts.dictationId === undefined || opts.dictationId === null || opts.dictationId === '') throw new Error('dictationId is required');
    if (user.id === undefined || user.id === null) throw new Error('currentUser.id is required');
    const dictationId = String(opts.dictationId);
    const V = opts.vue || globalThis.Vue || null;
    const api = V && V.ref && V.shallowRef && V.computed ? V : { ...PLAIN_VUE, ...(V || {}) };
    const ref = api.ref || plainRef;
    const shallowRef = api.shallowRef || ref;

    const ready = ref(false);
    const loadGeneration = ref(0); // bumps on every successful (re)load: remounts waveform and markers
    const revisionGeneration = ref(0); // bumps when a save produced a new text revision
    const audioEl = shallowRef(null);
    const gainState = shallowRef(null);
    const documentLoading = ref(false);
    const reloadBusy = ref(false);
    const reloadMessage = ref('');
    const closeMessage = ref('');
    const fileAction = ref('');
    const fileMessage = ref('');
    const fileError = ref(false);
    let gain = null;
    let gainContext = null;
    let highlighter = null;
    let alignmentRoot = null;
    let knownRevision;
    let disposed = false;
    let active = opts.active !== false;
    let acquireOnResume = false;
    let opening = null;
    let closing = false;
    const switchingUser = ref(false);
    let leaseOperation = null;
    let closed = false;
    const stops = [];
    const audioListeners = [];
    let activeRange = null;
    let tempo = null;
    let pedal = null;
    let pedalReady = Promise.resolve(null);
    const pedalStatus = ref('');
    let pedalNoneText = null;

    // contract 'v8': shared lease controller, reconcile before a new key, +-5 s step. Without it the pre-V8 behaviour stays.
    const v8 = opts.contract === 'v8';
    const stepSeconds = v8 ? STEP_SECONDS_V8 : STEP_SECONDS;
    const dictationPath = '/dictations/' + encodeURIComponent(dictationId);
    const asrWait = shallowRef(null);
    const ownReportDraft = ref(false);
    // Author and Sekretariat from the detail payload, for opens without a list row (e.g. right after saving a recording).
    const detailPeople = shallowRef(null);
    const asrSkipBusy = ref(false);
    const asrSkipError = ref('');
    const asrSkipStatus = ref('');
    // Q-WORKLIST-POOL: the server decides whether this Sekretariat member may take the dictation.
    const take = ref({ may: false, member: false, busy: false, message: '', error: '' });
    let takeKey = null;
    let waitTimer;
    let waitGeneration = 0;
    let pendingSkip;
    const editor = useCorrectionEditor({
        client, dictationId, currentUser: user, vue: V || undefined, exposeLeaseController: v8,
    });
    const lease = createLeaseAdapter(editor, V);

    const position = () => {
        const el = audioEl.value;
        return el && Number.isFinite(el.currentTime) ? el.currentTime : 0;
    };
    const getPositionMs = () => (audioEl.value ? Math.round(position() * 1000) : null);
    const seek = (seconds) => { if (audioEl.value) audioEl.value.currentTime = seconds; };

    function clearRange() {
        const range = activeRange;
        activeRange = null;
        if (range?.frame != null) range.view.cancelAnimationFrame(range.frame);
        return range;
    }

    function stopRange() {
        clearRange()?.el.pause();
    }

    function checkRange() {
        const range = activeRange;
        if (!range) return;
        if (editor.textRevisionId.value !== range.textRevision || editor.audio.value !== range.audio) {
            stopRange();
        } else if (range.el.currentTime >= range.end) {
            stopRange();
            range.el.currentTime = range.end;
        }
    }

    async function playRange(start, end) {
        const el = audioEl.value;
        const audio = editor.audio.value;
        if (!active || !el || audio.status !== 'ready' || !audio.src || !el.currentSrc
            || el.currentSrc !== new URL(audio.src, el.ownerDocument.baseURI).href
            || !Number.isFinite(el.duration) || !Number.isFinite(start) || !Number.isFinite(end)
            || start < 0 || start >= end || start >= el.duration || end > el.duration + 0.001) return false;
        manuallyPaused = false;
        modes.cancelResume();
        clearRange();
        const range = { el, start, end: Math.min(end, el.duration), audio,
            textRevision: editor.textRevisionId.value, view: el.ownerDocument.defaultView };
        activeRange = range;
        try {
            el.currentTime = start;
            await el.play();
        } catch {
            if (activeRange === range) clearRange();
            return false;
        }
        if (activeRange !== range) return false;
        // Keep short marks bounded between the media element's timeupdate events.
        const tick = () => {
            checkRange();
            if (activeRange === range) range.frame = range.view.requestAnimationFrame(tick);
        };
        if (range.view?.requestAnimationFrame) range.frame = range.view.requestAnimationFrame(tick);
        return true;
    }

    const alignment = useCorrectionAlignment({
        editor, client, dictationId, seek, vue: V || undefined,
        canRequestAlignment() {
            const audio = audioEl.value;
            // A revision can exist before its media is available to the player.
            return active && !closing && audio?.readyState >= 1 && !audio.error && audio.currentSrc
                && audio.currentSrc === audio.src && audio.getAttribute('src') === editor.audio.value.src;
        },
    });

    // Adapter for the correction modes (w153); inert until the element is bound.
    const modeAudio = {
        play() { const el = audioEl.value; if (active && typeof el?.play === 'function') Promise.resolve(el.play()).catch(() => {}); },
        pause() { const el = audioEl.value; if (el && typeof el.pause === 'function') el.pause(); },
        seek,
        position,
        isPlaying() { const el = audioEl.value; return Boolean(el) && el.paused === false; },
    };
    const modes = useCorrectionModes({
        alignment, audio: modeAudio, client, vue: V || undefined,
        ...(opts.modesOptions || {}),
    });

    let manuallyPaused = false;
    function togglePlayback() {
        if (!active) return;
        const wasWaiting = modes.waiting.value;
        if (modeAudio.isPlaying()) {
            modes.cancelResume();
            manuallyPaused = true;
            modeAudio.pause();
        } else {
            const backstep = manuallyPaused || wasWaiting;
            manuallyPaused = false;
            if (backstep) modes.resumeWithBackstep(); // uses the anchors held since the pause, then cancels
            else { modes.cancelResume(); modeAudio.play(); }
        }
    }

    function pedalPlayback(command) {
        if (!active) return;
        manuallyPaused = false;
        modes.cancelResume();
        command();
    }

    const saver = useCorrectionSave({
        editor, client, dictationId, getPositionMs, active, vue: V || undefined,
        lease,
        canSave: () => fileAction.value !== 'open' && !reloadBusy.value,
        ...(opts.autosaveMs !== undefined ? { autosaveMs: opts.autosaveMs } : {}),
        ...(v8 ? { reconcileFirst: true } : {}),
        ...(opts.document === true ? { document: true, seek } : {}),
        ...(opts.saveOptions || {}),
    });
    const doc = saver.document;
    const vocabulary = useCorrectionVocabulary({
        vue: api, client, dictationId, editor, saver, loadGeneration,
        isActive: () => ready.value && !disposed && !closing && !documentLoading.value && !editor.loading.value,
    });

    function seekDocument(runId, play = false) {
        if (editor.audio.value.status !== 'ready' || !audioEl.value || !doc?.seekToSegment(runId)) return false;
        if (play) modeAudio.play();
        return true;
    }

    // Keep the waveform's existing alignment in step; only the read-along uses stable document runs.
    const playbackAlignment = doc ? {
        ...alignment,
        highlightAt(seconds) {
            const word = alignment.highlightAt(seconds);
            if (!doc.available.value) return word;
            const id = doc.highlightAt(seconds);
            return id ? { id } : null;
        },
        granularityOf: (id) => doc.available.value ? 'segment' : alignment.granularityOf(id),
    } : alignment;
    if (doc && api.watch) stops.push(api.watch([doc.doc, doc.version, editor.audio], () => highlighter?.refresh()));

    const handmicWritable = () => active && !disposed && opts.openMode !== 'player'
        && editor.canEdit.value && lease.getState().writable;
    const handmicVersion = ref(0);
    const handmic = opts.openMode === 'player' ? null : createHandmicView(opts.hid, {
        feedback() {
            return handmicWritable()
                ? { message: 'Handmikrofon bereit.', led: 'standby' }
                : { message: 'Handmikrofon gesperrt. Bearbeitung nicht möglich.', led: 'off' };
        },
        onCommand(command) {
            if (!handmicWritable()) {
                handmic.sync();
                return;
            }
            switch (command) {
            case 'play': return togglePlayback();
            case 'stop': return modeAudio.pause();
            case 'rewind': return tempo?.rewind(stepSeconds);
            case 'forward': return tempo?.skip(stepSeconds);
            case 'eol': return !fileAction.value && editor.dirty.value ? save() : undefined;
            }
        },
        onChange() { handmicVersion.value += 1; },
    });
    const handmicModel = api.computed(() => {
        handmicVersion.value;
        return handmic?.model() ?? null;
    });
    if (handmic) {
        if (editor.leaseController) stops.push(lease.subscribe(() => handmic.sync()));
        if (api.watch) stops.push(api.watch(handmicWritable, () => handmic.sync(), { flush: 'sync' }));
    }

    const repeat = createRepeatTranscription({ editor, ref });
    const resumeLabel = (api.computed)(() => {
        const ms = saver.resumePosition.value;
        if (ms === null) return 'Keine gespeicherte Position.';
        const total = Math.floor(ms / 1000);
        const pad = (n) => String(n).padStart(2, '0');
        return 'Letzte gespeicherte Position: ' + pad(Math.floor(total / 60)) + ':' + pad(total % 60);
    });

    // --- waveform peaks (V8 P06) ---------------------------------------------
    // The waveform module asks for a URL by recording id; the view answers it from the peaks route of the
    // audio revision the editor currently shows. No revision, a 404, or a 503 DEPENDENCY_UNAVAILABLE (no durable
    // audio source) reads as "no peaks" (honest fallback text); every other failure stays a load failure.
    const peaksKey = () => editor.audio.value.revisionId || null;
    async function peaksFetch(_url, init) {
        const revision = peaksKey();
        if (!revision) return { status: 404 };
        const url = '/api/clinic/v1/dictations/' + encodeURIComponent(dictationId)
            + '/audio-revisions/' + encodeURIComponent(revision) + '/peaks';
        const res = await (opts.peaksFetch || ((u, i) => fetch(u, i)))(url, init);
        if (res && res.status === 503 && typeof res.clone === 'function') {
            const body = await res.clone().json().catch(() => null);
            if (body && body.code === 'DEPENDENCY_UNAVAILABLE') return { status: 404 };
        }
        if (res && res.status === 500 && typeof res.clone === 'function') {
            const body = await res.clone().json().catch(() => null);
            if (body && body.code === 'PEAKS_FAILED') return { status: 500, peaksFailed: true };
        }
        return res;
    }

    // --- audio wiring -------------------------------------------------------
    function unbindAudio() {
        stopRange();
        manuallyPaused = false;
        modes.cancelResume();
        for (const [node, name, fn] of audioListeners.splice(0)) {
            if (typeof node.removeEventListener === 'function') node.removeEventListener(name, fn);
        }
        if (highlighter) { highlighter.dispose(); highlighter = null; }
        if (tempo) { tempo.dispose(); tempo = null; }
        if (gain) { gain.dispose(); gain = null; }
        if (gainContext && typeof gainContext.close === 'function') Promise.resolve(gainContext.close()).catch(() => {});
        gainContext = null;
        gainState.value = null;
    }

    /** Called with the audio element when it is mounted and with null when it is removed. */
    function bindAudio(node) {
        const el = isNode(node) ? node : null;
        if (disposed || el === audioEl.value) return;
        unbindAudio();
        audioEl.value = el;
        if (!el) return;
        const listen = (name, fn) => {
            if (typeof el.addEventListener !== 'function') return;
            el.addEventListener(name, fn);
            audioListeners.push([el, name, fn]);
        };
        // The page's AudioContext factory is injected; without one (jsdom, old browser) gain reports "nicht verfügbar".
        const Ctor = globalThis.AudioContext || globalThis.webkitAudioContext;
        const factory = opts.createAudioContext || (typeof Ctor === 'function' ? () => new Ctor() : null);
        gain = usePlaybackGain({
            audio: el,
            createAudioContext: factory ? () => { gainContext = factory(); return gainContext; } : undefined,
        }, { shallowRef: api.shallowRef || shallowRef });
        gainState.value = gain.state;
        listen('loadedmetadata', alignment.requestMissingAlignment);
        listen('play', () => {
            if (gainContext && typeof gainContext.resume === 'function') Promise.resolve(gainContext.resume()).catch(() => {});
            if (gain) gain.start();
        });
        const onPlaybackStop = () => {
            if (el.paused) clearRange();
            if (gain) gain.stop();
        };
        listen('pause', onPlaybackStop);
        listen('ended', () => {
            manuallyPaused = false;
            modes.cancelResume();
            onPlaybackStop();
        });
        listen('timeupdate', checkRange);
        listen('seeking', () => { if (activeRange && Math.abs(el.currentTime - activeRange.start) > 0.001) clearRange(); });
        listen('emptied', clearRange);
        // Same tempo controller the player buttons use (seek, rewind); the pedal calls it too.
        tempo = usePlaybackTempo({ audio: el, onSync });
        // Highlight follows the real media position (rAF while playing, events otherwise); it never touches focus or editor state.
        highlighter = createPlaybackHighlighter({ alignment: playbackAlignment, audio: el, root: alignmentRoot, follow: false });
        highlighter.refresh();
        void alignment.requestMissingAlignment();
    }

    /** Element holding the aligned words; the highlighter marks [data-link] children and follows them. */
    function bindAlignmentRoot(node) {
        const root = isNode(node) ? node : null;
        if (root === alignmentRoot) return;
        alignmentRoot = root;
        if (highlighter) highlighter.setRoot(root);
    }

    /** Honest notice for the current binding: "nicht ausgerichtet" or the coarse segment highlight. */
    const alignmentNotice = api.computed(() => {
        if (doc?.available.value) return doc.activeRunId.value ? ALIGN_LABELS.segmentHighlight : '';
        alignment.status.value; alignment.currentWord.value; // dependencies
        return highlighter ? highlighter.notice() : (alignment.status.value === 'stale' || alignment.status.value === 'error' ? ALIGN_LABELS.notAligned : '');
    });

    /** Tempo sync (seek, rate change): the current word follows the player. */
    function onSync(event) {
        if (!disposed && event && Number.isFinite(event.positionMs)) playbackAlignment.highlightAt(event.positionMs / 1000);
    }

    // --- load and revision follow-up (W10) -----------------------------------
    async function load(loadOptions) {
        if (disposed) return { ok: false, code: 'cancelled', message: '' };
        closeMessage.value = '';
        if (documentLoading.value) return { ok: false, code: 'loading' };
        documentLoading.value = Boolean(doc);
        const { discard, readOnlyAlignment } = loadOptions ?? {};
        let res;
        try {
            // The picker loads the templates on demand, once editing is available.
            res = await editor.load({ discard, loadTemplates: false });
            if (disposed || !res?.ok) return res;
            knownRevision = editor.textRevisionId.value;
            if (doc) {
                const resume = await saver.loadResume();
                if (disposed) return { ok: false, code: 'cancelled' };
                if (!resume.ok) {
                    ready.value = false;
                    editor.error.value = { code: 'failed', message: resume.message };
                    return { ok: false, code: 'failed', message: resume.message };
                }
            }
        } finally {
            documentLoading.value = false;
        }
        ready.value = true;
        loadGeneration.value += 1;
        await Promise.all([alignment.refresh({ readOnly: readOnlyAlignment }),
            doc ? null : saver.loadResume(), modes.load(), loadReview()]);
        return res;
    }

    async function acquireAutomaticLease(isCurrent = () => true) {
        // A hidden editor can still finish loading. Defer its automatic write until it is visible again.
        const canSend = () => {
            if (disposed || closed || asrWait.value || !isCurrent()) return false;
            if (!active) acquireOnResume = true;
            return active;
        };
        // An untaken pool dictation opens read-only; «Diktat übernehmen und schreiben» assigns it first.
        if (!canSend() || take.value.may) return;
        const res = await client.request(dictationPath + '/leases', { canSend });
        if (res.outcome === 'ok' && res.data?.may_acquire === true && canSend()) await editor.acquire({ canSend });
    }

    async function loadTake() {
        if (String(user.role || '').toLowerCase() !== 'typist') return;
        const res = await client.request(dictationPath + '/assignment/take');
        if (disposed || res?.outcome !== 'ok') return;
        take.value = { ...take.value, may: res.data?.may_take === true, member: res.data?.member === true };
    }

    /** One click: assign the dictation to the current typist, then take the write lease. */
    async function takeAndWrite() {
        if (disposed || !take.value.may || take.value.busy) return false;
        take.value = { ...take.value, busy: true, message: '', error: '' };
        // Keep the key after an unknown outcome so a retry cannot assign twice.
        takeKey = takeKey || globalThis.crypto.randomUUID();
        const res = await client.request(dictationPath + '/assignment/take', { method: 'POST', idempotencyKey: takeKey });
        if (disposed) return false;
        if (res?.outcome !== 'ok') {
            const gone = res?.outcome === 'conflict' || res?.status === 409;
            if (gone || res?.outcome === 'permission') takeKey = null;
            take.value = { ...take.value, busy: false, may: gone ? false : take.value.may,
                error: gone ? TEXT.takeGone : TEXT.takeFailed };
            return false;
        }
        takeKey = null;
        take.value = { ...take.value, may: false };
        await editor.acquire();
        if (disposed) return false;
        const writable = Boolean(editor.canEdit.value);
        take.value = { ...take.value, busy: false, message: writable ? TEXT.takeDone : '' };
        return writable;
    }

    async function refreshAsrWait() {
        const generation = ++waitGeneration;
        const res = await client.request(dictationPath + '/detail');
        if (disposed || generation !== waitGeneration) return;
        const wasWaiting = Boolean(asrWait.value);
        if (res.outcome === 'ok') {
            const data = res.data;
            const axes = data?.status_axes;
            const isAuthor = data?.author?.user_id != null && String(data.author.user_id) === String(user.id);
            const pools = (Array.isArray(data?.staff_pools) ? data.staff_pools : []).map((p) => p?.name).filter(Boolean);
            detailPeople.value = { dictator: data?.author?.display_name || null, pool: pools.length ? pools.join(', ') : null };
            ownReportDraft.value = isAuthor && data.recording_type === 'bericht' && axes?.workflow === 'neu_angelegt';
            const pendingAsr = axes?.processing === 'RUNNING' || (axes?.processing === 'PENDING'
                && (data?.use_speech_recognition === true || ['sitzung', 'patientengespraech'].includes(data?.recording_type)));
            asrWait.value = data?.asr_wait_message ? data : isAuthor && pendingAsr
                ? { asr_wait_message: 'Text wird erstellt …', status_axes: axes } : null;
            if (wasWaiting && !asrWait.value && ready.value && active && !editor.dirty.value) {
                if (opts.openMode === 'correction') {
                    await acquireAutomaticLease(() => generation === waitGeneration);
                }
                if (!disposed && generation === waitGeneration && !editor.dirty.value) await load({ readOnlyAlignment: true });
            }
        } else if (res.outcome === 'network') {
            if (asrWait.value) asrWait.value = { ...asrWait.value, can_start_manual: false };
        } else {
            asrWait.value = null;
        }
        if (asrWait.value || res.outcome === 'network') waitTimer = setTimeout(refreshAsrWait, 5000);
    }

    async function skipAsr() {
        const wait = asrWait.value;
        if (disposed || asrSkipBusy.value || fileAction.value || wait?.can_start_manual !== true || !wait.etag) return false;
        clearTimeout(waitTimer);
        waitGeneration += 1;
        pendingSkip ||= { ifMatch: wait.etag, idempotencyKey: globalThis.crypto.randomUUID() };
        asrSkipBusy.value = true;
        asrSkipError.value = '';
        try {
            const res = await client.request(dictationPath + '/asr/skip', { method: 'POST', body: {}, ...pendingSkip });
            if (disposed) return false;
            if (res.outcome === 'ok' && res.data?.status === 'zu_schreiben') {
                pendingSkip = null;
                asrSkipStatus.value = STATUS_LABELS[res.data.status];
                const lease = await editor.acquire();
                if (disposed) return false;
                asrWait.value = null;
                if (lease.status !== 'held') return false;
                return (await load()).ok;
            }
            if (res.outcome === 'network' || (res.outcome === 'UNKNOWN' && res.status !== 404) || res.outcome === 'ok') {
                asrSkipError.value = 'Der Wechsel konnte nicht bestätigt werden. Bitte erneut versuchen.';
            } else {
                asrSkipError.value = 'Manuelles Schreiben konnte nicht gestartet werden.';
                pendingSkip = null;
                asrWait.value = null;
                await refreshAsrWait();
            }
            return false;
        } finally {
            asrSkipBusy.value = false;
        }
    }

    /** After a save produced a new text revision, text and audio are linked again by the server; adopt the new links. */
    function syncRevision() {
        if (disposed || !ready.value || documentLoading.value) return null;
        const revision = editor.textRevisionId.value;
        if (revision === knownRevision) return null;
        knownRevision = revision;
        revisionGeneration.value += 1;
        return Promise.all([alignment.refresh(), loadReview()]);
    }

    if (api.watch) {
        stops.push(api.watch(editor.textRevisionId, () => { checkRange(); syncRevision(); }));
        stops.push(api.watch(editor.audio, checkRange));
    }

    async function save() {
        if (switchingUser.value) return { ok: false, code: 'cancelled', message: '' };
        return saveRevision();
    }

    async function saveRevision(allowSuspended = false) {
        if (doc && (!ready.value || documentLoading.value)) return { ok: false, state: saver.state.value };
        const res = await saver.save({ allowSuspended });
        if (res && res.ok) await syncRevision();
        return res;
    }

    const bundlePath = '/bundles/' + encodeURIComponent(dictationId);

    async function sessionVersion() {
        const res = await client.request('/dictations/' + encodeURIComponent(dictationId) + '/correction');
        if (res.outcome !== 'ok' || !Number.isSafeInteger(res.data?.bundle_version)) {
            throw new Error('Der aktuelle Stand konnte nicht geprüft werden.');
        }
        if (res.data.text_revision_id !== editor.textRevisionId.value
            || (res.data.audio_revision_id ?? null) !== editor.audio.value.revisionId) {
            throw new Error('Das Diktat wurde in der Zwischenzeit geändert. Laden Sie es zuerst neu.');
        }
        return res.data.bundle_version;
    }

    async function withFileAction(action, work) {
        if (disposed || closing || !ready.value || fileAction.value || asrSkipBusy.value || editor.loading.value || documentLoading.value || reloadBusy.value
            || saver.state.value === 'saving') return false;
        fileAction.value = action;
        fileError.value = false;
        fileMessage.value = action === 'open' ? 'Datei wird geöffnet …' : 'Datei wird vorbereitet …';
        try {
            const message = await work();
            if (disposed) return false;
            fileMessage.value = message;
            return true;
        } catch (error) {
            if (disposed) return false;
            fileError.value = true;
            fileMessage.value = error instanceof Error ? error.message : 'Die Datei konnte nicht verarbeitet werden.';
            return false;
        } finally {
            fileAction.value = '';
            if (!disposed && editor.dirty.value) saver.touch();
        }
    }

    function saveSession(format) {
        const kind = SESSION_FORMATS.find((row) => row.id === format);
        if (!kind) return false;
        return withFileAction('save', async () => {
            if (editor.dirty.value) {
                const res = await save();
                if (!res.ok || editor.dirty.value) throw new Error('Speichern Sie zuerst Ihre Änderungen am Diktat.');
            }
            if (disposed) return '';
            const version = await sessionVersion();
            if (disposed) return '';
            const res = await client.request(bundlePath + '/export?format=' + format + '&version=' + version,
                { responseType: 'blob' });
            if (disposed) return '';
            if (res.outcome !== 'ok' || res.data?.type?.split(';')[0] !== kind.mime) {
                const reason = res.status === 404 ? 'Keine Berechtigung zum Speichern dieser Datei.' : res.message;
                throw new Error('Die Datei konnte nicht gespeichert werden. ' + (reason || ''));
            }
            (opts.downloadSession || downloadSession)(res.data, format);
            return 'Download gestartet: diktat.' + format + ' Prüfen Sie die Datei in den Downloads Ihres Browsers.';
        });
    }

    function openSession(file) {
        if (!file || asrWait.value || !editor.canEdit.value) return false;
        const format = /\.(sdict|rtf|txt)$/i.exec(file.name)?.[1].toLowerCase();
        return withFileAction('open', async () => {
            if (!format) throw new Error('Wählen Sie eine Datei mit der Endung .sdict, .rtf oder .txt.');
            const replacement = format === 'sdict' ? 'Text und Ton' : 'den Text (der bisherige Ton bleibt)';
            const warning = editor.dirty.value ? ' Nicht gespeicherte Änderungen gehen verloren.' : '';
            const ask = opts.confirm || ((message) => confirmDialog({
                title: 'Datei öffnen', message, confirmLabel: 'Datei öffnen', cancelLabel: 'Abbrechen', danger: !!warning,
                initialFocus: 'cancel',     // the file replaces the open text
            }));
            if (!await ask('Diese Datei ersetzt ' + replacement + ' im offenen Diktat.' + warning + ' Datei öffnen?')) {
                return 'Öffnen abgebrochen.';
            }
            const version = await sessionVersion();
            if (disposed) return '';
            if (asrWait.value || !editor.canEdit.value) throw new Error('Das Diktat kann gerade nicht bearbeitet werden.');
            const res = await client.request(bundlePath + '/import?format=' + format, {
                method: 'POST', rawBody: file, ifMatch: '"' + version + '"', idempotencyKey: globalThis.crypto.randomUUID(),
            });
            if (disposed) return '';
            if (res.outcome !== 'ok' || res.data?.status !== 'committed') {
                if (res.status === 404) throw new Error('Die Datei wurde nicht geöffnet. Keine Berechtigung für dieses Diktat.');
                if (res.status === 413) throw new Error('Die Datei wurde nicht geöffnet. Sie ist zu gross.');
                if (res.outcome === 'network' || res.outcome === 'UNKNOWN' || res.outcome === 'ok') {
                    throw new Error('Ob die Datei übernommen wurde, ist unklar. Prüfen Sie den Stand, bevor Sie es erneut versuchen.');
                }
                throw new Error('Die Datei wurde nicht geöffnet. ' + (res.message || ''));
            }
            const loaded = await reloadLatest();
            if (!loaded.ok || editor.audio.value.status !== 'ready') {
                throw new Error('Die Datei wurde übernommen, aber das Diktat konnte nicht vollständig geladen werden. Laden Sie es neu.');
            }
            return res.data.audio_synced === true ? 'Diktatdatei mit Text und Ton geöffnet.'
                : 'Text geöffnet. Die Datei enthielt keinen Ton. Der bisherige Ton bleibt. Beim Abspielen folgt die Markierung dem neuen Text nicht.';
        });
    }

    function adoptAudioRevision(id) {
        if (disposed || !id || editor.audio.value.revisionId === id) return;
        editor.audio.value = { status: 'ready', revisionId: id, etag: '"' + id + '"', src: editor.audioSource(id), message: '' };
        alignment.refresh();
    }

    /** Conflict choice: keep the local text on the newest server revision. */
    function keepMine() {
        if (!switchingUser.value && !reloadBusy.value) return saver.keepMine();
    }

    /** Conflict choice: adopt the server text; the new revision's alignment is loaded again. */
    async function takeServer() {
        if (switchingUser.value || reloadBusy.value) return;
        const res = await saver.takeServer();
        if (res && res.ok) {
            knownRevision = editor.textRevisionId.value;
            loadGeneration.value += 1;
            await Promise.all([alignment.refresh(), loadReview()]);
        }
        return res;
    }

    function setText(next) {
        if (switchingUser.value || asrWait.value || fileAction.value || doc?.available.value || documentLoading.value || reloadBusy.value) return false;
        const accepted = editor.setText(next);
        if (accepted) saver.touch();
        return accepted;
    }

    async function reloadLatest() {
        if (disposed || !active || closing || switchingUser.value || reloadBusy.value || editor.loading.value
            || documentLoading.value) return { ok: false, code: 'loading' };
        reloadBusy.value = true;
        reloadMessage.value = '';
        const resume = saver.pauseAutosave();
        try {
            const res = await saver.reloadLatest();
            if (disposed) return res;
            if (res?.ok) {
                knownRevision = editor.textRevisionId.value;
                loadGeneration.value += 1;
                await Promise.all([alignment.refresh(), loadReview()]);
                reloadMessage.value = 'Aktueller Text geladen.';
            } else {
                reloadMessage.value = 'Der aktuelle Text konnte nicht geladen werden. Ihr Text bleibt erhalten.';
            }
            return res;
        } finally {
            reloadBusy.value = false;
            resume(false);
        }
    }

    // --- text area handlers --------------------------------------------------
    const MODIFIER_KEYS = ['Shift', 'Control', 'Alt', 'Meta', 'AltGraph', 'CapsLock'];

    /** Ctrl/Cmd + S anywhere in the view saves. */
    function onShortcut(event) {
        if (!active || !event || !(event.ctrlKey || event.metaKey) || String(event.key).toLowerCase() !== 's') return false;
        if (typeof event.preventDefault === 'function') event.preventDefault();
        if (!fileAction.value) save();
        return true;
    }

    /** A typing key in the text area. Shortcuts and bare modifiers do not count as typing. */
    function onKeydown(event) {
        if (!active || !event || event.ctrlKey || event.metaKey || MODIFIER_KEYS.includes(event.key)) return;
        modes.onKey();
    }

    function onInput(event) {
        if (event && event.target) setText(event.target.value);
    }

    function onSelect(event) {
        const t = event && event.target;
        if (t && Number.isInteger(t.selectionStart) && Number.isInteger(t.selectionEnd)) {
            modes.onSelectionChange(t.selectionStart, t.selectionEnd);
        }
    }

    function onTemplate(event) {
        if (event && event.target && event.target.value) editor.applyTemplate(event.target.value);
    }

    function seekToResume() {
        const ms = saver.resumePosition.value;
        if (ms === null) return false;
        seek(ms / 1000);
        return true;
    }

    // --- review markers at the affected span (PAR-VOC-004) ---------------------------
    // Server offsets and confirmations belong to the saved text revision (UTF-16 units).
    const reviewHits = ref([]);
    const reviewActive = ref(0);
    const reviewMessage = ref('');
    let reviewBase = '';
    const reviewRevision = ref(null);
    const reviewLoaded = ref(false);
    let reviewSeq = 0;
    const reviewPath = () => '/dictations/' + encodeURIComponent(dictationId) + '/correction/review-markers';
    const reviewKeys = new Map();
    const newReviewKey = () => (globalThis.crypto && globalThis.crypto.randomUUID ? globalThis.crypto.randomUUID() : 'rk-' + Date.now() + '-' + Math.random().toString(16).slice(2));

    /** Changed range in the saved and draft texts, excluding their common prefix and suffix. */
    function reviewEdit(current) {
        if (current === reviewBase) return null;
        let p = 0;
        const max = Math.min(current.length, reviewBase.length);
        while (p < max && current[p] === reviewBase[p]) p += 1;
        let s = 0;
        while (s < max - p && current[current.length - 1 - s] === reviewBase[reviewBase.length - 1 - s]) s += 1;
        return { start: p, end: reviewBase.length - s, draftEnd: current.length - s };
    }

    /** Hits with their state: 'confirmed' only while the confirmed span is untouched in the editor text. */
    const reviewList = api.computed(() => {
        if (reviewRevision.value !== editor.textRevisionId.value) return [];
        const text = editor.text.value;
        const edit = reviewEdit(text);
        // A word also changes when an adjacent edit joins it to another word or extends it.
        const joinedBefore = edit && text.slice(0, edit.draftEnd).match(/[\p{L}\p{N}_]+$/u)?.[0];
        const joinedAfter = edit && text.slice(edit.start).match(/^[\p{L}\p{N}_]+/u)?.[0];
        return reviewHits.value.map((h) => {
            const savedEnd = h.offset + h.label.length;
            const shift = edit ? edit.draftEnd - edit.end : 0;
            const start = !edit || h.offset < edit.start ? h.offset : h.offset >= edit.end ? h.offset + shift : edit.start;
            const end = !edit || savedEnd <= edit.start ? savedEnd : savedEnd >= edit.end ? savedEnd + shift : edit.draftEnd;
            const before = edit && h.offset === edit.end && joinedBefore ? joinedBefore.length : 0;
            const after = edit && savedEnd === edit.start && joinedAfter ? joinedAfter.length : 0;
            const touched = Boolean(before || after || (edit && h.offset < edit.end && savedEnd > edit.start));
            return {
                ...h, start: start - before, end: end + after, touched, state: h.confirmed && !touched ? 'confirmed' : 'open',
                context: reviewBase.slice(Math.max(0, h.offset - 20), savedEnd + 20).replace(/\s+/g, ' '),
            };
        });
    });
    const reviewOutstanding = api.computed(() => reviewList.value.filter((h) => h.state === 'open').length);

    async function loadReview() {
        if (disposed) return { ok: false, code: 'cancelled', message: '' };
        const mine = ++reviewSeq;
        const revision = editor.textRevisionId.value;
        const text = editor.text.value;
        if (reviewRevision.value !== revision) reviewLoaded.value = false;
        const [res, base] = await Promise.all([
            client.request(reviewPath()),
            editor.dirty.value ? client.request('/dictations/' + encodeURIComponent(dictationId) + '/correction') : null,
        ]);
        if (mine !== reviewSeq || disposed || revision !== editor.textRevisionId.value || res?.outcome === 'cancelled') {
            return { ok: false, code: 'cancelled', message: '' };
        }
        const data = res?.data;
        if (res?.outcome !== 'ok' || data?.text_revision_id !== revision || !Array.isArray(data?.review_markers)
            || (base && (base.outcome !== 'ok' || base.data?.text_revision_id !== revision || typeof base.data.text !== 'string'))) {
            reviewMessage.value = TEXT.reviewLoadFailed;
            return { ok: false, code: 'failed', message: TEXT.reviewLoadFailed };
        }
        reviewBase = base ? base.data.text : text;
        reviewRevision.value = revision;
        const list = data.review_markers;
        reviewHits.value = list.filter((h) => h && typeof h.id === 'string' && typeof h.label === 'string' && Number.isInteger(h.anchor_offset))
            .map((h) => ({ id: h.id, label: h.label, offset: h.anchor_offset, confirmed: false }));
        reviewActive.value = 0;
        reviewMessage.value = '';
        reviewLoaded.value = true;
        return { ok: true };
    }

    function moveReview(step) {
        const n = reviewHits.value.length;
        if (!n) return null;
        reviewActive.value = (reviewActive.value + step + n) % n;
        return reviewActive.value;
    }

    /** Confirm one open hit (server: lease generation and expected text revision). */
    async function confirmReview(id) {
        const hit = reviewList.value.find((h) => h.id === id);
        const snap = editor.lease && editor.lease.value;
        const generation = snap && Number.isInteger(snap.generation) ? snap.generation : null;
        if (disposed || !hit || hit.touched || hit.state !== 'open') return { ok: false, code: 'noop', message: '' };
        const revision = reviewRevision.value;
        if (fileAction.value || !editor.canEdit.value || generation === null || !revision) return { ok: false, code: 'readOnly', message: TEXT.readOnly };
        const body = { expected_text_revision_id: revision, lease_generation: generation };
        const digest = id + JSON.stringify(body);
        if (!reviewKeys.has(digest)) reviewKeys.set(digest, newReviewKey());
        const res = await client.request(reviewPath() + '/' + encodeURIComponent(id) + '/confirm',
            { method: 'POST', idempotencyKey: reviewKeys.get(digest), body });
        if (disposed || revision !== editor.textRevisionId.value || res?.outcome === 'cancelled') {
            return { ok: false, code: 'cancelled', message: '' };
        }
        if (res && res.outcome === 'ok') {
            reviewKeys.delete(digest);
            reviewHits.value = reviewHits.value.map((h) => (h.id === id ? { ...h, confirmed: true } : h));
            reviewMessage.value = '';
            return { ok: true };
        }
        reviewMessage.value = TEXT.reviewFailed;
        return { ok: false, code: 'failed', message: TEXT.reviewFailed };
    }


    // --- lifecycle ------------------------------------------------------------
    const runLease = (fn) => async () => {
        if (disposed || closing || switchingUser.value || leaseOperation) return;
        leaseOperation = fn();
        try {
            return await leaseOperation;
        } finally {
            leaseOperation = null;
        }
    };
    const leaseRun = { acquire: runLease(editor.acquire), release: () => endSession(false), takeOver: runLease(editor.takeOver),
        take: runLease(takeAndWrite) };
    const resumeAutomaticLease = runLease(async () => {
        await opening;
        if (ready.value && editor.lease.value.status !== 'held') await acquireAutomaticLease();
    });
    const leaseButtons = () => editor.availableLeaseActions()
        .filter((a) => typeof leaseRun[a.id] === 'function' && (!(asrWait.value || take.value.may) || a.id !== 'acquire'))
        .map((a) => a.id === 'release' ? {
            ...a, label: editor.lease.value.releaseUnconfirmed ? 'Erneut versuchen' : 'Bearbeitung beenden',
        } : a);

    // --- foot pedal, keyboard mode (PAR-OPS-001) -----------------------------
    // Pedal commands bypass correction backstep: hold release already applies its own rewind.
    // No playback action mutates data; `mutating` stays empty and canMutate
    // follows the lease so a future mutating command cannot bypass it. The module is loaded on demand.
    function startPedal() {
        if (opts.pedal === false) return Promise.resolve(null);
        return import('./pedal-ui.js').then((mod) => {
            if (disposed) return null;
            pedalNoneText = mod.TEXT.none;
            pedal = mod.createPedalController({
                vue: api,
                commands: {
                    play: () => pedalPlayback(modeAudio.play),
                    pause: () => pedalPlayback(modeAudio.pause),
                    playPause: () => pedalPlayback(modeAudio.isPlaying() ? modeAudio.pause : modeAudio.play),
                    rewind: (s) => pedalPlayback(() => tempo?.rewind(s)),
                    skip: (s) => pedalPlayback(() => tempo?.skip(s)),
                },
                mutating: [],
                canMutate: () => Boolean(editor.canEdit.value),
                ...(opts.pedalOptions || {}),
            });
            if (active) pedal.attach();
            pedalStatus.value = pedal.status.value;
            return pedal;
        }).catch(() => null);
    }

    /** Applies and stores new pedal settings (settings page); keeps the status line in step. */
    function setPedalSettings(next) {
        if (!pedal) return null;
        const applied = pedal.setSettings(next);
        pedalStatus.value = pedal.status.value;
        return applied;
    }

    async function open() {
        const taking = loadTake();
        const waiting = v8 && refreshAsrWait();
        if (opts.openMode === 'correction') {
            await taking;
            await waiting;
            if (disposed) return null;
            await acquireAutomaticLease();
        }
        // Opening can acquire the write lease while only reading alignment.
        const [res] = await Promise.all([load({ readOnlyAlignment: true }), waiting]);
        if (!disposed && !res?.ok && opts.openMode === 'correction'
            && editor.lease.value.status === 'held') await editor.release();
        return res;
    }

    function start() {
        if (disposed) return Promise.resolve(null);
        if (!opening) {
            if (active) modes.start();
            pedalReady = startPedal();
            opening = open();
        }
        return opening;
    }

    function setActive(next) {
        if (disposed || active === next) return;
        active = next;
        saver.setActive(active);
        handmic?.sync();
        if (active) {
            modes.start();
            pedal?.attach();
            if (acquireOnResume) {
                acquireOnResume = false;
                void resumeAutomaticLease();
            } else {
                void alignment.requestMissingAlignment();
            }
        } else {
            pedal?.detach();
            modes.cancelResume();
            modes.stop();
            clearRange();
            modeAudio.pause();
        }
    }

    /** Save before releasing the lease, then let the optional session review finish before navigating. */
    async function endSession(navigate, { action = 'save', notify = true, review = notify, allowSuspended = false } = {}) {
        if (disposed || (!active && !allowSuspended) || closing || closed || fileAction.value || reloadBusy.value) return false;
        closing = true;
        try {
            if (opening) await opening;
            if (leaseOperation) await leaseOperation;
            if (disposed) return false;
            const reviewOnClose = typeof opts.onSessionEnd === 'function';
            // A manual save can still be in flight even when the text is clean.
            if (saver.state.value === 'saving'
                && (action !== 'save' || !editor.dirty.value)) {
                await saver.whenSettled();
                if (disposed) return false;
                if (action === 'save' && !editor.dirty.value && saver.state.value !== 'saved') {
                    closeMessage.value = TEXT.closeFailed;
                    return false;
                }
            }
            if (action === 'leave' && hasDraft()) return false;
            if (action === 'save' && !(await saveBeforeClose(allowSuspended))) return false;
            if (editor.lease.value.status === 'held' || editor.lease.value.releaseUnconfirmed) {
                const result = await editor.release({ confirm: true }).catch(() => null);
                if (disposed) return false;
                if (!result?.released) {
                    closeMessage.value = TEXT.closeReleaseFailed;
                    return false;
                }
                closeMessage.value = '';
                if (reviewOnClose && review && !allowSuspended) await opts.onSessionEnd(navigate);
                if (disposed) return false;
            } else if (navigate && editor.lease.value.status === 'held') {
                await editor.release();
                if (disposed) return false;
            }
            if (!navigate || !notify) return true;
            closed = true;
            if (typeof opts.onClose === 'function') opts.onClose({ dictationId });
            return true;
        } finally {
            closing = false;
        }
    }

    const close = () => endSession(true);
    const finishReport = (navigate = false) => endSession(navigate, { review: false });
    async function saveBeforeClose(allowSuspended) {
        // A save can settle an older pending operation and leave newer text dirty (reconcile first),
        // or the text can change while the save is awaited: save again, bounded, until nothing is dirty.
        // A save already in flight (autosave follow-up) is awaited, not counted as a failure or a pass.
        for (let pass = 0; editor.dirty.value;) {
            const res = pass > CLOSE_EXTRA_SAVES ? null : await saveRevision(allowSuspended).catch(() => null);
            if (disposed) return false;
            if (res && res.state === 'saving') {
                await saver.whenSettled();
                if (disposed) return false;
                continue;
            }
            pass += 1;
            if (!res || !res.ok) {
                closeMessage.value = TEXT.closeFailed;
                return false;
            }
        }
        return true;
    }

    const hasDraft = () => Boolean(editor.dirty.value || saver.state.value === 'saving');

    async function depart(action, allowSuspended = false, review = false) {
        if (switchingUser.value || closing) return false;
        switchingUser.value = true;
        try {
            return await endSession(true, { action, notify: false, review, allowSuspended });
        } finally {
            switchingUser.value = false;
        }
    }

    async function prepare(action) {
        if (disposed || closing || fileAction.value || !['save', 'discard', 'leave'].includes(action)) return false;
        if (action === 'leave' && hasDraft()) return false;
        const resumeAutosave = saver.pauseAutosave();
        try {
            if (!(await depart(action, true))) return false;
            await dispose();
            return true;
        } catch {
            return false;
        } finally {
            if (!disposed) resumeAutosave();
        }
    }

    /** Stops every timer, listener and request, releases a held lease and clears clinical data held in memory. */
    function dispose() {
        if (disposed) return;
        const holdsLease = editor.lease.value && editor.lease.value.status === 'held';
        disposed = true;
        clearTimeout(waitTimer);
        asrWait.value = null;
        pendingSkip = null;
        repeat.dispose();
        for (const stop of stops.splice(0)) if (typeof stop === 'function') stop();
        const handmicClosed = handmic?.dispose().catch((error) => console.warn('WebHID close failed', error));
        if (pedal) { pedal.detach(); pedal = null; }
        pedalStatus.value = '';
        audioEl.value?.pause?.();
        unbindAudio();
        audioEl.value = null;
        const released = holdsLease ? editor.release() : null; // writes stop first, then the server is told
        const releases = Promise.allSettled([released, handmicClosed, ...releaseState(base).pending]);
        modes.dispose();
        saver.dispose();
        alignment.dispose();
        editor.dispose();
        ready.value = false;
        editor.text.value = '';
        if (doc) {
            doc.reset({ text: '' });
            doc.available.value = false;
        }
        return releases;
    }

    return {
        vue: V, api, editor, alignment, modes, saver, vocabulary, repeat, gain: () => gain,
        ready, loadGeneration, revisionGeneration, audioEl, gainState, closeMessage, resumeLabel, documentLoading, reloadBusy, reloadMessage, seekDocument,
        playbackOutput: () => gain?.state.value.available ? gainContext : audioEl.value,
        reviewList, reviewOutstanding, reviewActive, reviewMessage, reviewLoaded, loadReview, moveReview, confirmReview,
        recordingId: () => opts.recordingId || editor.audio.value.recordingId || null,
        peaksKey, peaksFetch, playRange,
        stepSeconds, togglePlayback,
        leaseRun, leaseButtons, take, takeAndWrite: leaseRun.take,
        asrWait, asrSkipBusy, asrSkipError, asrSkipStatus, skipAsr, ownReportDraft, detailPeople,
        pedalStatus, pedalMapped: () => Boolean(pedalStatus.value) && pedalStatus.value !== pedalNoneText, pedalReady: () => pedalReady, pedal: () => pedal, setPedalSettings,
        start, setActive, load, save, setText, reloadLatest, keepMine, takeServer, compare: () => saver.compare(), close, finishReport, dispose, syncRevision,
        hasDraft, depart, prepare, switchingUser,
        fileAction, fileMessage, fileError, saveSession, openSession,
        client: scoped, adoptAudioRevision, bindAudio, bindAlignmentRoot, alignmentRootEl: () => alignmentRoot, alignmentNotice, onSync, onShortcut, onKeydown, onInput, onSelect, onTemplate, seekToResume, getPositionMs, seek,
        handmic, handmicModel,
        text: TEXT,
    };
}

/** Icon paths of the V8 symbol set (24x24 grid, stroke icons). Static markup, never built from data. */
const ICON_PATHS = Object.freeze({
    snippet: '<path d="M14 3H5v18h14V8zM14 3v5h5M8 12h8M8 16h6"/>',
    'arrow-left': '<path d="M20 12H4m6-6-6 6 6 6"/>',
    undo: '<path d="M9 5 4 10l5 5M4 10h9a6 6 0 0 1 0 12" transform="translate(0 -2)"/>',
    redo: '<path d="m15 5 5 5-5 5m5-5h-9a6 6 0 0 0 0 12" transform="translate(0 -2)"/>',
    paragraph: '<path d="M13 4v16m5-16v16M20 4H9a5 5 0 0 0 0 10h4"/>',
    marker: '<path d="M6 21V4m0 0c4-4 8 4 12 0v10c-4 4-8-4-12 0"/>',
    search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>',
    replace: '<path d="M4 6h13l-3-3m3 3-3 3M20 18H7l3-3m-3 3 3 3M5 11v2m14-2v2"/>',
    'upper-case': '<path d="m3 19 5-14 5 14M5 14h6m7 3V7m-3 3 3-3 3 3"/>',
    'lower-case': '<path d="M11 11v8m0-4a4 4 0 1 0-8 0 4 4 0 0 0 8 0m7-8v10m-3-3 3 3 3-3"/>',
    'font-down': '<path d="m3 19 6-14 6 14M5 14h8m4-2h5"/>',
    'font-up': '<path d="m2 19 6-14 6 14M4 14h8m4-2h6m-3-3v6"/>',
    focus: '<path d="M8 3H3v5m13-5h5v5M3 16v5h5m13-5v5h-5"/>',
    unfocus: '<path d="M3 8h5V3m13 5h-5V3M8 21v-5H3m13 5v-5h5"/>',
    keyboard: '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M5 9h1m3 0h1m3 0h1m3 0h1M5 12h1m3 0h1m3 0h1m3 0h1M7 16h10"/>',
    save: '<path d="M4 3h13l3 3v15H4zM8 3v6h8V3M8 21v-7h8v7"/>',
    previous: '<path d="m15 5-7 7 7 7"/>',
    next: '<path d="m9 5 7 7-7 7"/>',
    close: '<path d="m6 6 12 12M18 6 6 18"/>',
    highlight: '<path d="m8 13 7-9 5 4-7 9zM8 13l-3 6h6M3 22h18M13 6l5 4"/>',
    'follow-word': '<path d="M4 5h9M4 10h7M4 15h9m4-12v16m-4-4 4 4 4-4M4 21h7"/>',
    refresh: '<path d="M20 12a8 8 0 1 1-2.3-5.7M20 4v5h-5"/>',
    users: '<circle cx="9" cy="8" r="3"/><path d="M3 21v-3a6 6 0 0 1 12 0v3M16 5a3 3 0 0 1 0 6m2 4a5 5 0 0 1 3 5"/>',
    settings: '<path d="M4 7h16M4 17h16"/><circle cx="9" cy="7" r="3"/><circle cx="15" cy="17" r="3"/>',
    'move-player': '<path d="M12 3v18M3 12h18M9 6l3-3 3 3M9 18l3 3 3-3M6 9l-3 3 3 3m12-6 3 3-3 3"/>',
    target: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="2"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/>'
});

/** One inline SVG icon of the V8 set; decorative (aria-hidden), the button carries the accessible name. */
const UiIcon = {
    name: 'ClinicUiIcon',
    props: { name: { type: String, required: true } },
    setup(props) {
        return { markup: () => ICON_PATHS[props.name] || '' };
    },
    template: '<svg class="ui-icon" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false" v-html="markup()"></svg>',
};

/**
 * Page-local rules on top of clinic-v8.css (owned by v8-110): narrow-screen wrapping of the status row,
 * theme-aware colours for the dirty status line and the key chips, lease buttons, the context drawer
 * and the spacing of the child panels. Tokens only, so light and dark both work.
 */
const LOCAL_CSS = `
.v8-ui .editor-page .document-choice{position:static;margin:var(--ui-space-2) var(--ui-space-3);color:var(--v8-text)}
.v8-ui .document-choice :is(.button,.snippet-option),.v8-ui .editor-page [data-tool=template]{min-height:var(--ui-touch-min);min-width:var(--ui-touch-min)}
.v8-ui .document-choice .snippet-option{overflow-wrap:anywhere;display:block}
.v8-ui .document-choice :is(h3,h4,.document-preview):focus-visible{outline:var(--focus-outline);outline-offset:var(--focus-offset)}
.v8-ui .document-choice .document-preview{white-space:pre-wrap;overflow-wrap:anywhere;overflow:auto;max-height:9lh;padding:10px;border:1px solid var(--line);border-radius:7px;background:var(--v8-s2)}
.v8-ui .document-choice-actions{display:flex;flex-wrap:wrap;gap:var(--ui-space-2);margin-top:10px}
.v8-ui .editor-page :is(.subline,.document-id,.document-context dt,.word-sync-info,.font-size,.template-meta,.editor-status){color:var(--v8-text-2)}
.v8-ui .editor-page .correction-vocabulary{display:flex;flex-wrap:wrap;align-items:center;gap:var(--ui-space-2);padding:var(--ui-space-2) var(--ui-space-3);color:var(--v8-text)}
.v8-ui .editor-page .correction-vocabulary .button{min-height:var(--ui-touch-min)}
.v8-ui .editor-page :is(.context-tools,.player-controls,.word-sync-controls) .icon-button:not(:hover):not([aria-pressed=true]):not([aria-expanded=true]){background:var(--surface);border-color:var(--line)}
.v8-ui .editor-page :is(.context-tools,.player-controls,.word-sync-controls) .icon-button:is(:hover,[aria-expanded=true]):not([aria-pressed=true]){background:var(--v8-s2);border-color:var(--line)}
.v8-ui .editor-page .context-tools{flex-wrap:wrap;justify-content:flex-end;gap:var(--ui-space-2)}
.v8-ui .editor-page .context-tools .icon-button{width:auto;padding-inline:var(--ui-space-3);gap:var(--ui-space-2);font-size:var(--ui-font-control);font-weight:var(--ui-weight-semibold);color:var(--v8-text);white-space:nowrap}
.v8-ui .editor-page .compact-player select{appearance:auto}
.v8-ui .correction-audio-panel {margin:var(--ui-space-4) 0;border-block:1px solid var(--line);padding-block:var(--ui-space-3)}
.v8-ui .audio-edit-fields {display:grid;gap:14px;margin-top:var(--ui-space-3)}
.v8-ui .audio-edit-fields fieldset {display:grid;gap:var(--ui-space-2);min-width:0;padding:0;border:0}
.v8-ui .audio-edit-fields legend {font-weight:650;margin-bottom:6px}
.v8-ui .audio-edit-fields label {display:grid;gap:3px;min-width:0}
.v8-ui .audio-edit-range {display:grid;grid-template-columns:minmax(75px,1fr) auto;gap:var(--ui-space-2);align-items:end}
.v8-ui .audio-edit-fields input {max-width:100%;min-width:0}
.v8-ui .audio-edit-fields button {justify-self:start}
.v8-ui .audio-edit-fields .clinic-audio-edit {display:flex;gap:6px;flex-wrap:wrap;padding:10px;border-radius:var(--ui-radius-sm)}
.v8-ui .audio-edit-fields .clinic-audio-edit p {flex-basis:100%;margin:0}
.v8-ui .editor-page :is(.context-tools,.toolbar-group:last-child,.find-row,.word-sync-controls,.dialoghead,.popover-heading) .tooltip{left:auto;right:0;transform:none}
.v8-ui .editor-page .alignment-text{max-height:8lh;overflow:auto;overflow-wrap:anywhere;white-space:pre-wrap;line-height:1.8;margin:0}
.v8-ui .editor-page .document-editor{width:100%;min-width:0;min-height:160px;max-height:55dvh;overflow:auto;padding:clamp(var(--ui-space-3),3vw,30px)}
.v8-ui .editor-page .document-paragraph{display:grid;gap:var(--ui-space-1);margin-bottom:14px}
.v8-ui .editor-page .document-run{width:100%;min-height:var(--ui-touch-min);line-height:1.6;resize:vertical;background:var(--surface);color:var(--v8-text);border-color:var(--line)}
.v8-ui .editor-page .document-run[data-playing]{background:var(--v8-s2);border-color:var(--brand-accent)}
.v8-ui .editor-page .document-tools .icon-button,.v8-ui .editor-page .document-passage{min-width:var(--ui-touch-min);min-height:var(--ui-touch-min)}
.v8-ui .editor-page .document-passage{max-width:100%;white-space:pre-wrap;overflow-wrap:anywhere;text-align:start;color:var(--v8-text);border-color:var(--line)}
.v8-ui .editor-page .alignment-panel .panel-header{flex-wrap:wrap}
.v8-ui .editor-page .alignment-panel .panel-header>button{white-space:nowrap}
.v8-ui #ccv-title:focus-visible{outline:2px solid var(--v8-text);outline-offset:2px}
.v8-ui .editor-page .review-hits button:focus-visible{outline:2px solid var(--brand-accent);outline-offset:2px}
.v8-ui .editor-page .review-hits button[aria-disabled=true]{cursor:default}
.v8-ui .editor-page .editor-status{flex-wrap:wrap}
.v8-ui .editor-page .session-files{padding-inline:var(--ui-space-4);margin-bottom:var(--ui-space-2)}
.v8-ui .editor-page .session-files summary{display:flex;align-items:center;gap:var(--ui-space-2);cursor:pointer;font-weight:600}
.v8-ui .editor-page .session-files summary::before{content:'▸'}
.v8-ui .editor-page .session-files[open] summary::before{content:'▾'}
.v8-ui .editor-page .session-file-actions{display:flex;flex-wrap:wrap;gap:var(--ui-space-2);margin-block:var(--ui-space-2)}
.v8-ui .editor-page .session-files :is(summary,button){min-height:var(--ui-touch-min)}
.v8-ui .editor-page .session-files button{max-width:100%;padding:var(--ui-space-2) var(--ui-space-3);white-space:normal;text-align:start}
.v8-ui .editor-page .session-files .template-meta{margin:0 0 var(--ui-space-2)}
.v8-ui .editor-page .session-files :is(summary,button):focus-visible{outline:var(--focus-outline);outline-offset:var(--focus-offset)}
.v8-ui .editor-page .editor-status>[role=status]{flex:1 1 220px;min-width:0}
.v8-ui .editor-page .editor-status-right{flex-wrap:wrap;white-space:normal;min-width:0}
.v8-ui .editor-page .editor-workspace[data-dirty=true] .editor-status>[role=status]{color:var(--v8-text);font-weight:650}
.v8-ui .editor-page .editor-workspace[data-dirty=true] .status-dot{background:var(--burgundy)}
.v8-ui .editor-page .shortcut-list kbd{background:var(--v8-s2);color:var(--v8-text);border-color:var(--line);white-space:normal;overflow-wrap:anywhere}
.v8-ui .editor-page .shortcut-list dd{min-width:0}
.v8-ui .editor-page .shortcut-popover .popover-heading button{min-width:var(--ui-touch-min);min-height:var(--ui-touch-min)}
.v8-ui .editor-page .live-inline-status .button{min-height:32px;padding:5px var(--ui-space-3);font-size:var(--ui-label-min)}
.v8-ui .editor-page .live-inline-status :is([data-action="acquire"],[data-testid="take-and-write"]){font-size:var(--ui-font-control-scalable)}
.v8-ui .editor-page .vocab-hint{display:flex;flex-wrap:wrap;align-items:center;gap:var(--ui-space-2);padding:var(--ui-space-2) var(--ui-space-4);border-bottom:1px solid var(--line);background:var(--surface);color:var(--v8-text);font-size:var(--ui-font-control-scalable)}
.v8-ui .editor-page .vocab-hint .button{min-height:var(--ui-touch-min);min-width:var(--ui-touch-min);border-color:var(--ui-input-border-strong);font-size:inherit}
.v8-ui .editor-page .vocab-hint .button:focus-visible{outline:var(--ui-focus-width) solid var(--ui-focus);outline-offset:var(--ui-focus-offset)}
.v8-ui .editor-page .live-inline-status .button:not(.primary){color:var(--v8-text)}
.v8-ui .editor-page :is(.live-inline-status .button,.alignment-panel .panel-header>button):disabled{background:var(--v8-s2);border-color:var(--line);color:var(--v8-text);opacity:.55;cursor:not-allowed}
.v8-ui .editor-page .asr-wait-status{display:flex;flex-wrap:wrap;align-items:center;gap:var(--ui-space-2) var(--ui-space-3);font-size:var(--ui-font-control);color:var(--v8-text)}
.v8-ui .editor-page .asr-wait-status .button{min-height:var(--ui-touch-min);font-size:var(--ui-font-control)}
.v8-ui .editor-page .live-inline-status.asr-wait-status .button:disabled{background:var(--v8-s2);color:var(--v8-text-2);border-color:var(--line);opacity:1;cursor:not-allowed}
.v8-ui .editor-page .context-drawer{background:var(--surface);color:var(--v8-text);border:1px solid var(--line);box-shadow:var(--shadow-lg,var(--shadow));z-index:120}
.v8-ui .editor-page .context-drawer:not([data-open]){transform:translateX(calc(100% + var(--ui-space-10)));pointer-events:none;box-shadow:none}
.v8-ui .editor-page .context-drawer .dialoghead{display:flex;align-items:center;justify-content:space-between;gap:var(--ui-space-3)}
.v8-ui .editor-page .context-drawer :is(h2,h3){text-wrap:balance}
.v8-ui .editor-page .context-drawer h2{font-size:var(--ui-font-body);font-weight:700;letter-spacing:-.2px;color:var(--v8-text);margin:0}
.v8-ui .editor-page .context-drawer h3{font-size:13px;font-weight:700;color:var(--v8-text);margin:0 0 6px}
.v8-ui .editor-page .context-drawer .panel-header h2{font-size:var(--ui-font-control)}
.v8-ui .editor-page .context-drawer .hint{font-size:11px;color:var(--v8-text-2)}
.v8-ui .editor-page .context-drawer .keyvalues{margin:0}
.v8-ui .editor-page .context-drawer .keyvalues>div{display:flex;justify-content:space-between;gap:var(--ui-space-3);padding:7px 0;border-bottom:1px solid var(--v8-line-2)}
.v8-ui .editor-page .context-drawer .keyvalues dt{color:var(--v8-text-2)}
.v8-ui .editor-page .context-drawer .keyvalues dd{margin:0;font-weight:600;text-align:right}
.v8-ui .editor-page .clinic-audio-markers-actions{display:flex;flex-wrap:wrap;gap:var(--ui-space-2);margin:var(--ui-space-2) 0}
.v8-ui .editor-page .clinic-audio-markers button{padding:5px var(--ui-space-3);font-size:var(--ui-label-min);border:1px solid var(--line);border-radius:7px;background:var(--surface);color:var(--v8-text)}
.v8-ui .editor-page .clinic-audio-markers ul{list-style:none;margin:0;padding:0;display:grid;gap:var(--ui-space-2)}
.v8-ui .editor-page .clinic-audio-markers li{display:flex;flex-wrap:wrap;align-items:center;gap:6px var(--ui-space-2);padding:var(--ui-space-2);border-radius:var(--ui-radius-sm)}
.v8-ui .editor-page .clinic-correction-waveform-uncertain,.v8-ui .editor-page .clinic-correction-waveform-unaligned{font-size:var(--ui-label-min)}
.v8-ui .editor-page .editor-aux{display:grid;gap:14px;margin-top:var(--ui-space-4)}
.v8-ui .editor-page .correction-unit{display:flex;flex-wrap:wrap;align-items:center;gap:var(--ui-space-2) var(--ui-space-3);margin-top:14px}
.v8-ui .editor-page .correction-unit label{display:inline-flex;align-items:center;gap:var(--ui-space-2);box-sizing:border-box;min-height:var(--ui-control-min);padding:6px 14px;border:1px solid var(--v8-input-line);border-radius:7px;color:var(--v8-text);background:var(--surface);cursor:pointer}
.v8-ui .editor-page .correction-unit label:has(input:checked){border-color:var(--v8-text);box-shadow:inset 0 0 0 1px var(--v8-text);font-weight:700}
@media (pointer:coarse){.v8-ui .editor-page .correction-unit label,.v8-ui .editor-page .correction-backstep input{min-height:var(--ui-touch-min)}}
.v8-ui .editor-page .correction-backstep{display:flex;flex-wrap:wrap;align-items:center;gap:var(--ui-space-2) var(--ui-space-3);margin-block:14px 0}
.v8-ui .editor-page .correction-backstep input{width:7ch;min-height:var(--ui-control-min);padding:6px var(--ui-space-2);border:1px solid var(--v8-input-line);border-radius:7px;color:var(--v8-text);background:var(--surface)}
.v8-ui .editor-page :is(.panel-header h2,.clinic-correction-waveform h3){font-size:var(--ui-font-control);font-weight:700;letter-spacing:-.1px;color:var(--v8-text)}
.v8-ui .editor-page .sr-only{position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player{display:flex;align-items:center;flex-wrap:wrap;gap:var(--ui-space-4);box-sizing:border-box;max-width:100%;min-width:0;margin:0 0 var(--ui-space-6);padding:var(--ui-space-3) var(--ui-space-4);background:var(--ui-surface);color:var(--ui-text);border:var(--ui-border-width) solid var(--ui-border);border-radius:var(--ui-radius-md)}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player .player-controls{order:1;gap:var(--ui-space-2)}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player .player-controls .icon-button:not(:hover):not([aria-pressed=true]):not([aria-expanded=true]){background:var(--ui-hover);border:var(--ui-border-width) solid var(--ui-border);color:var(--ui-text)}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player .icon-button{width:auto;height:auto;min-width:var(--ui-control-min);min-height:var(--ui-control-min);padding:var(--ui-space-1) var(--ui-space-2);border-radius:var(--ui-radius-sm)}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player .icon-button:not([aria-pressed=true]){border:var(--ui-border-width) solid var(--ui-border);background:var(--ui-hover);color:var(--ui-text)}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player .icon-button:hover:not(:disabled):not([aria-pressed=true]){border-color:var(--ui-input-border-strong);background:var(--ui-hover)}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player .player-divider{display:none}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player .time{order:2;font-size:var(--ui-font-control-scalable);color:var(--ui-text);white-space:nowrap;font-variant-numeric:tabular-nums}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player input[type=range]{order:3;flex:1 1 var(--ui-space-8);min-width:var(--ui-space-8);max-width:100%;height:var(--ui-control-min);margin:0;accent-color:var(--ui-text-muted);background:transparent}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player .tempo-speed{order:4;display:inline-flex;align-items:center;flex-wrap:wrap;gap:var(--ui-space-2);max-width:100%}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player .tempo-caption{color:var(--ui-text);font-size:var(--ui-font-control-scalable)}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player select{border:var(--ui-border-width) solid var(--ui-border);border-radius:var(--ui-radius-sm);background:var(--ui-surface);color:var(--ui-text);font-size:var(--ui-font-control-scalable);font-variant-numeric:tabular-nums;min-height:var(--ui-control-min);min-width:var(--ui-control-min);padding:var(--ui-space-2)}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player select:hover:not(:disabled){background:var(--ui-hover);border-color:var(--ui-input-border-strong)}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player .schreibplatz-player-kind{order:5;font-size:var(--ui-font-control-scalable);color:var(--ui-text-muted);white-space:nowrap}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player .word-sync-controls{order:6}
.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player :is(button,select,input):focus-visible{outline:var(--ui-focus-width) solid var(--ui-focus);outline-offset:var(--ui-focus-offset)}
.v8-ui .editor-page .player-dock[data-player-moved] .schreibplatz-player{position:relative;z-index:30;width:min(100%,640px);transform:translate(var(--player-x, 0px),var(--player-y, 0px));box-shadow:var(--ui-shadow)}
.v8-ui .editor-page .player-dock:not([data-player-moved]) .player-reset{display:none}
@media (max-width:900px){.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player .schreibplatz-player-kind{display:none}}
@media (max-width:760px){.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player{gap:var(--ui-space-2);padding:var(--ui-space-3)}.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player input[type=range]{flex-basis:100%;min-width:var(--ui-space-12)}}
@media (pointer:coarse){.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player :is(button,select){min-width:var(--ui-touch-min);min-height:var(--ui-touch-min)}.v8-ui :is(.editor-page, .clinic-correction) .schreibplatz-player input[type=range]{min-height:var(--ui-touch-min)}}
.v8-ui .editor-page .player-placement{display:flex;gap:var(--ui-v8-space-2);align-items:center;flex:none}
.v8-ui .editor-page .player-move{cursor:grab;touch-action:none;user-select:none}
.v8-ui .editor-page .player-move:active{cursor:grabbing}
`;
const LOCAL_CSS_ID = 'clinic-v8-schreibplatz-local';

const FOCUS = { '--focus-outline': FOCUS_INDICATOR.outline, '--focus-offset': FOCUS_INDICATOR.outlineOffset };
const dismissedVocabHints = new WeakMap();
const box = (name) => {
    const s = surfaceFor(name);
    return { background: s.background, color: s.color, border: '1px solid ' + s.border };
};

const BODY_PROPS = {
    client: { type: Object, default: null },
    dictationId: { type: String, required: true },
    currentUser: { type: Object, required: true },
    vue: { type: Object, default: null },
    recordingId: { type: String, default: null },
    createAudioContext: { type: Function, default: null },
    dictator: { type: String, default: null },
    pool: { type: String, default: null },
    openMode: { type: String, default: '' },
    openAudioEdits: { type: Boolean, default: false },
    active: { type: Boolean, default: true },
    registerDeparture: { type: Function, default: null },
    shouldReviewOnClose: { type: Function, default: () => true },
};

/** Inner body: one instance per dictation. The outer view re-keys it, which disposes everything. */
export const CorrectionBody = {
    name: 'ClinicCorrectionBody',
    components: { DictationSummary, CorrectionAudioPanel, CorrectionWaveform, AudioMarkers, PlaybackTempo, PlaybackGain, UiIcon, FinishOptions },
    directives: { tip: vTip },
    props: BODY_PROPS,
    emits: ['close', 'again'],
    setup(props, ctx) {
        const V = props.vue || globalThis.Vue;
        if (!V) throw new Error('Vue is required to mount the correction view');
        const SessionVocabularyReview = V.defineAsyncComponent?.(() =>
            import('./vocabulary-review-ui.js').then((mod) => mod.SessionVocabularyReview));
        const leaseBar = V.ref(null);
        const sessionReviewOpen = V.ref(false);
        const vocabHint = V.ref(0);
        const vocabHintReview = V.ref(null);
        // Keep «Später» across editor remounts in this browser session.
        const hintKey = JSON.stringify([props.currentUser.id, props.dictationId]);
        const hiddenHints = dismissedVocabHints.get(props.client) || new Set();
        let finishSessionReview;
        let vocabHintLoad = 0;
        function focusAcquire() {
            V.nextTick(() => {
                if (props.active) leaseBar.value?.querySelector('button[data-action="acquire"]:enabled')?.focus();
            });
        }
        async function loadVocabHint() {
            if (hiddenHints.has(hintKey)) return;
            const load = ++vocabHintLoad;
            const review = await import('./vocabulary-review-ui.js').catch(() => null);
            if (!review || load !== vocabHintLoad) return;
            const probe = review.createVocabularyReviewController({
                client: c.client, scope: { type: 'user', id: props.currentUser.id }, status: 'OPEN',
                active: () => load === vocabHintLoad,
            });
            if (!(await probe.load()) || load !== vocabHintLoad) return;
            const hadFocus = vocabHintReview.value?.matches(':focus');
            vocabHint.value = probe.state.items.length;
            if (hadFocus && !vocabHint.value) focusAcquire();
        }
        function dismissSessionReview() {
            sessionReviewOpen.value = false;
            const finish = finishSessionReview;
            finishSessionReview = null;
            if (finish) return finish();
            V.nextTick(() => { if (props.active) vocabHintReview.value?.focus(); });
            void loadVocabHint();
        }
        function hideVocabHint() {
            vocabHintLoad += 1;
            vocabHint.value = 0;
            hiddenHints.add(hintKey);
            if (props.client) dismissedVocabHints.set(props.client, hiddenHints);
            focusAcquire();
        }
        function openVocabReview() {
            if (sessionReviewOpen.value) return;
            sessionReviewOpen.value = true;
        }
        const registerSwitch = V.inject?.('clinicUserSwitch', null);
        let unregisterSwitch, unregisterDeparture;
        const c = createCorrectionViewController({
            client: props.client || undefined,
            dictationId: props.dictationId,
            currentUser: props.currentUser,
            vue: props.vue || undefined,
            contract: 'v8', // the mounted view runs the V8 save contract: lease controller, reconcile first, +-5 s step
            // Owner 2026-11-28 (emergency): the rich-text document mode (P-072/P-085, paragraphs as blocks) replaced the
            // word-by-word editor and was never wanted. The editor stays on the word-aligned text view.
            document: false,
            active: props.active,
            openMode: props.openMode,
            onSessionEnd: (navigate) => {
                if (!props.active) return;
                if (navigate) {
                    if (!props.shouldReviewOnClose()) return;
                    return new Promise((resolve) => {
                        finishSessionReview = resolve;
                        sessionReviewOpen.value = true;
                    });
                }
                // The lease is released. Loading the optional hint must not delay the next action.
                focusAcquire();
                void loadVocabHint();
            },
            recordingId: props.recordingId || undefined,
            get openMode() { return props.openMode; },
            hid: props.openMode === 'player' ? undefined : globalThis.navigator?.hid,
            createAudioContext: props.createAudioContext || undefined,
            onClose: () => { if (ctx && typeof ctx.emit === 'function') ctx.emit('close'); },
        });
        V.watch?.(() => props.active, c.setActive, { flush: 'sync' });
        ctx?.expose?.({ close: c.close });
        V.onMounted?.(() => {
            unregisterSwitch = registerSwitch?.({ hasDraft: c.hasDraft, prepare: c.prepare });
            unregisterDeparture = props.registerDeparture?.({
                hasDraft: c.hasDraft,
                depart: (action, { allowSuspended = false, review = false } = {}) => c.depart(action, allowSuspended, review),
                pauseAutosave: c.saver.pauseAutosave,
            });
            c.start();
        });
        V.onBeforeUnmount?.(() => {
            unregisterSwitch?.();
            unregisterDeparture?.();
            vocabHintLoad += 1;
            finishSessionReview?.();
            return c.dispose();
        });
        if (typeof document !== 'undefined' && document.head && !document.getElementById(LOCAL_CSS_ID)) {
            const styleEl = document.createElement('style');
            styleEl.id = LOCAL_CSS_ID;
            styleEl.textContent = LOCAL_CSS;
            document.head.appendChild(styleEl);
        }
        // Controller-only callers can supply a minimal Vue facade without reactive/watch.
        const bindingVue = V.reactive ? V : { reactive: (value) => value, watch: () => () => {}, ...V };
        const { state: keyBindings } = useKeyBindings(bindingVue, c.client, () => props.currentUser?.id);
        const showDiff = V.ref(false);
        const reloadDialog = V.ref(null);
        let reloadTrigger;
        let resumeReloadPrompt;
        function requestReload(event) {
            if (!props.active || c.reloadBusy.value || c.fileAction.value || reloadDialog.value?.open) return;
            if (!c.hasDraft()) return c.ready.value ? c.reloadLatest() : c.load();
            reloadTrigger = event.currentTarget;
            const dialog = reloadDialog.value;
            dialog.returnValue = 'cancel';
            resumeReloadPrompt = c.saver.pauseAutosave();
            dialog.showModal();
        }
        async function finishReloadPrompt() {
            resumeReloadPrompt?.(false);
            if (!props.active || !reloadDialog.value) return;
            if (reloadDialog.value.returnValue === 'reload') await c.reloadLatest();
            if (props.active) reloadTrigger?.focus({ preventScroll: true });
        }
        V.watch?.(() => props.active, active => {
            if (!active && reloadDialog.value?.open) reloadDialog.value.close('cancel');
        });
        const e = c.editor;
        const a = c.alignment;
        const s = c.saver;
        const doc = s.document;
        const documentMode = V.computed(() => Boolean(doc?.available.value));
        const canEdit = V.computed(() => e.canEdit.value && !c.asrWait.value && !c.documentLoading.value
            && !c.fileAction.value && !c.switchingUser.value && !c.reloadBusy.value);
        const loading = V.computed(() => e.loading.value || c.documentLoading.value);
        const editorDescription = V.computed(() => {
            if (canEdit.value) return 'ccv-keys';
            if (c.asrWait.value) return 'ccv-keys ccv-asr-status';
            return loading.value ? 'ccv-keys' : 'ccv-keys ccv-readonly';
        });
        const m = c.modes;
        const playbackOutput = usePlaybackOutput(V);
        function bindEditorAudio(node) {
            c.bindAudio(node);
            playbackOutput.bindOutput(c.playbackOutput());
        }
        const reportSend = V.ref(null);
        const reportSubmitted = V.ref(false);
        // Owner Q-UX-PANEL B4/B8: the author's own view stays calm; the hand-mic line only after a pairing attempt.
        const handmicTried = V.ref(false);
        const authorView = V.computed(() => c.ownReportDraft.value || props.currentUser?.role === 'author');
        let reportRelease;
        const sendShortcut = V.computed(() => {
            const binding = keyBindings.bindings.finish;
            return binding?.startsWith('Pedal:') ? null : binding?.replace(/^Ctrl\+/, 'Control+');
        });
        async function sendLater() {
            if (await c.finishReport(true)) showToast('Der Entwurf bleibt unter «Aufnahmen» gespeichert.');
        }
        function onReportSent() {
            reportSubmitted.value = true;
            reportRelease = c.finishReport();
        }
        async function leaveSentReport(again) {
            await reportRelease;
            if (!props.active) return;
            if (again) ctx?.emit?.('again');
            else await c.finishReport(true);
        }
        const finishOptions = V.shallowRef(null);
        const finishWorkflow = createWorkflowActions({ client: c.client, reactive: V.reactive });
        if (typeof V.watch === 'function') {
            V.watch([c.loadGeneration, e.textRevisionId, () => e.audio.value.revisionId], async ([loaded, textId, audioId], _, onCleanup) => {
                finishWorkflow.load(null);
                if (!loaded || !textId || !audioId || props.openMode === 'player') return;
                let current = true;
                onCleanup(() => { current = false; });
                const { outcome, data } = await c.client.request('/dictations/' + encodeURIComponent(props.dictationId) + '/detail');
                const binding = data?.binding?.release;
                if (!current || outcome !== 'ok' || !Array.isArray(data?.allowed_actions)
                        || binding?.transcript_revision_id !== textId
                        || binding.original_version_id !== audioId || !binding.context_revision_id || !binding.text_sha256) return;
                finishWorkflow.load({ dictationId: props.dictationId, etag: data.etag, revision: data.revision,
                    allowedActions: data.allowed_actions, binding: data.binding });
            });
        }
        function onFinishKeydown(event) {
            if (props.active === false) return;
            // Handle F5 before the nested dialog's own shortcut listener.
            event.stopPropagation();
            if (!c.fileAction.value && !c.reloadBusy.value && !reloadDialog.value?.open) finishOptions.value?.onKeydown(event);
            if (!event.defaultPrevented) event.preventDefault();
        }
        const highlightOn = V.ref(true);
        const editorScroll = V.ref(0);
        const reviewFocused = V.ref(false);
        const reviewMark = V.shallowRef(null);
        const reviewSpan = V.computed(() => reviewFocused.value ? c.reviewList.value[c.reviewActive.value] : null);
        const inlineWord = V.computed(() => {
            if (documentMode.value) return null;
            if (reviewSpan.value) return reviewSpan.value;
            if (!highlightOn.value || e.dirty.value || a.activeGranularity.value !== 'word') return null;
            const state = a.alignmentState.value;
            return state === 'succeeded' || state === 'partial' ? a.currentWord.value : null;
        });
        const currentLink = V.computed(() => documentMode.value ? doc.activeRunId.value : a.currentWord.value?.id);
        const styleFor = (seg) => {
            if (highlightOn.value && seg.linkId && seg.linkId === currentLink.value) return box('processing');
            if (seg.flagged) { const w = surfaceFor('warning'); return { background: w.background, color: w.color }; }
            return {};
        };

        // V8 chrome stays shared. In document mode the fields and all edits use the same canonical draft.
        const textEl = V.shallowRef(null);
        const player = V.shallowRef(null);
        const audioMarkers = V.shallowRef(null);
        const markerMessage = V.ref('');
        const runRoot = V.shallowRef(null);
        const rawDocumentText = V.computed(() => doc.doc.value.nodes.map((node) => node.runs.map((run) => run.text).join('')).join('\n'));
        const runRanges = V.computed(() => {
            if (!documentMode.value) return [];
            let offset = 0;
            return doc.doc.value.nodes.flatMap((node, i) => {
                if (i) offset += 1;
                return node.runs.map((run, index) => {
                    const start = offset;
                    offset += run.text.length;
                    return { node, run, index, start, end: offset, startsParagraph: i > 0 && index === 0 };
                });
            });
        });
        const currentRun = V.computed(() => runRanges.value.find(({ run }) => run.id === doc?.selection.value.runId));
        const selectedNodeIndex = V.computed(() => doc?.doc.value.nodes.findIndex((node) => node.id === doc.selection.value.nodeId) ?? -1);
        const runField = (id) => runRoot.value?.querySelector('[data-run-id="' + id + '"]');
        const FORMAT_KEYS = Object.freeze({ b: 'bold', i: 'italic', u: 'underline' });
        const canSeekRun = (id) => e.audio.value.status === 'ready' && Boolean(c.audioEl.value) && doc.canSeek(id);
        const documentSegments = V.computed(() => runRanges.value.flatMap(({ run, start, end, startsParagraph }) => {
            const aligned = canSeekRun(run.id);
            const segment = { start, end, text: run.text, linkId: aligned ? run.id : null, aligned, unavailable: !aligned && !!run.text.trim() };
            return [...(startsParagraph ? [{ start: start - 1, text: '\n' }] : []), ...(run.text ? [segment] : [])];
        }));
        // Legacy waveform/marker offsets refer to the saved revision, not a reordered draft.
        const savedOffsets = () => !documentMode.value || !e.dirty.value;
        const revisionAlignment = doc ? {
            ...a,
            status: V.computed(() => savedOffsets() ? a.status.value : 'stale'),
            links: V.computed(() => savedOffsets() ? a.links.value : []),
            currentWord: V.computed(() => savedOffsets() ? a.currentWord.value : null),
            segments: V.computed(() => documentMode.value ? documentSegments.value : a.segments.value),
            seekToSegment(seg) {
                if (!documentMode.value) return a.seekToSegment(seg);
                return { ok: c.seekDocument(seg?.linkId) };
            },
        } : a;
        const formatName = (format) => richTextLabel('clinic.richtext.' + format);
        function runLabel(run, nodeIndex, runIndex) {
            const parts = [richTextLabel('clinic.richtext.run', { run: runIndex + 1, node: nodeIndex + 1 }),
                ...FORMATS.filter((format) => run[format]).map(formatName)];
            if (run.text.trim() && !canSeekRun(run.id)) parts.push(TEXT.unalignedMark);
            return parts.join(', ');
        }
        const fontPx = V.ref(16);
        const focusMode = V.ref(false);
        const shortcutsOpen = V.ref(false);
        const followOn = V.ref(false);
        const drawer = V.ref('');
        const drawerClose = V.shallowRef(null);
        let drawerOpener = null;
        const later = (fn) => { if (typeof V.nextTick === 'function') V.nextTick(fn); else fn(); };
        const proposeVocabulary = () => c.vocabulary.propose(editorPort.read());
        const editorPort = {
            read() {
                if (documentMode.value) {
                    const selected = currentRun.value;
                    const el = selected && runField(selected.run.id);
                    return { text: rawDocumentText.value, runId: selected?.run.id ?? null,
                        start: el ? selected.start + el.selectionStart : 0, end: el ? selected.start + el.selectionEnd : 0 };
                }
                const el = textEl.value;
                return { text: e.text.value, start: el?.selectionStart ?? 0, end: el?.selectionEnd ?? 0, direction: el?.selectionDirection };
            },
            write(next) {
                if (documentMode.value) return;
                if (c.setText(next.text)) {
                    later(() => {
                        const field = textEl.value;
                        if (next.direction === undefined) field?.setSelectionRange(next.start, next.end);
                        else field?.setSelectionRange(next.start, next.end, next.direction);
                    });
                }
            },
            select(start, end) {
                const range = documentMode.value && (runRanges.value.find((r) => r.end > start) || runRanges.value.at(-1));
                const el = range ? runField(range.run.id) : textEl.value;
                if (!el) return;
                el.focus();
                const offset = range ? range.start : 0;
                el.setSelectionRange(Math.max(0, start - offset), end - offset);
            },
        };
        const vocabulary = createVocabularyStore(c.client);
        const editorField = () => documentMode.value
            ? runField(currentRun.value?.run.id) || runRoot.value?.querySelector('[data-run-id]')
            : textEl.value;
        const canAddPhrase = V.computed(() => canEdit.value && props.openMode !== 'player');
        const entryModal = useVocabularyEntryDialog(V, (draft) => canAddPhrase.value
            ? vocabulary.saveEntry(draft)
            : { message: 'Zum Hinzufügen muss das Diktat bearbeitbar sein.' }, 'ccv-voc', () => editorField()?.focus());
        V.watch?.(() => props.active, (active) => {
            const dialog = entryModal.entryDialog.value;
            if (!active && dialog?.open) dialog.close();
            else if (active && dialog && !dialog.open && entryModal.entryDraft.value) dialog.showModal();
        }, { flush: 'post' });
        const addSelectedPhrase = () => {
            if (!canAddPhrase.value) return;
            const { text, start, end } = editorPort.read();
            return entryModal.openSelectedEntry(text.slice(start, end));
        };
        const tb = createCorrectionToolbar({
            editor: editorPort,
            canEdit: () => canEdit.value,
            onFontSize: (px) => { fontPx.value = px; },
            onFocusMode: (on) => {
                focusMode.value = on;
                if (typeof document !== 'undefined' && document.body) document.body.classList.toggle('editor-focus-mode', on);
            },
            onShowShortcuts: () => { shortcutsOpen.value = !shortcutsOpen.value; },
        });
        const tbState = V.shallowRef(tb.getState());
        const historyState = V.computed(() => documentMode.value ? {
            canUndo: canEdit.value && doc.historyState.value.canUndo,
            canRedo: canEdit.value && doc.historyState.value.canRedo,
        } : tbState.value);
        function restoreRunSelection({ runId, start, end, direction }) {
            later(() => {
                const field = runField(runId);
                field?.focus();
                if (start !== undefined) field?.setSelectionRange(start, end, direction);
            });
        }
        function historyAction(action) {
            if (!documentMode.value) return tb[action]();
            let selection;
            if (!canEdit.value || !doc[action]((entry) => { selection = entry; })) return false;
            const { nodeId, runId } = doc.selection.value;
            const target = runId || doc.doc.value.nodes.find((node) => node.id === nodeId)?.runs[0]?.id;
            if (selection || target) restoreRunSelection(selection || { runId: target });
            return true;
        }
        function editSelection(text) {
            if (!canEdit.value || !currentRun.value) return false;
            const { node, run } = currentRun.value;
            const field = runField(run.id);
            if (!field || field.value !== run.text) return false;
            const before = { runId: run.id, start: field.selectionStart, end: field.selectionEnd, direction: field.selectionDirection };
            const next = run.text.slice(0, before.start) + text + run.text.slice(before.end);
            if (sanitizePaste(next).changed) return false;
            const caret = before.start + text.length;
            const after = { runId: run.id, start: caret, end: caret };
            if (!doc.editRun(node.id, run.id, next, { before, after })) return false;
            restoreRunSelection(after);
            return true;
        }
        function insertManualRun(text = '', before = false) {
            if (!canEdit.value || !currentRun.value) return false;
            const { node, index } = currentRun.value;
            const id = doc.insertRun(node.id, index + (before ? 0 : 1), text);
            if (id) later(() => {
                const field = runField(id);
                field?.focus();
                field?.setSelectionRange(text.length, text.length);
            });
            return Boolean(id);
        }
        function insertParagraph() {
            if (!documentMode.value) return tb.insertParagraph();
            const field = currentRun.value && runField(currentRun.value.run.id);
            if (field && field.selectionStart === field.selectionEnd && field.value) {
                // A boundary break can live in its own unaligned run without touching the spoken text.
                if (field.selectionStart === 0) return insertManualRun('\n\n', true);
                if (field.selectionStart === field.value.length) return insertManualRun('\n\n');
            }
            // P-072 exposes run edits, not node insertion; keep the existing blank-line shortcut.
            return editSelection('\n\n');
        }
        const documentFeedback = V.ref('');
        function moveParagraph(step) {
            if (!canEdit.value || !doc.moveParagraph(step)) return;
            documentFeedback.value = `Absatz verschoben. Jetzt an Position ${selectedNodeIndex.value + 1}.`;
            later(() => runField(doc.selection.value.runId)?.focus());
        }
        function replaceMatches(all) {
            if (!documentMode.value) return all ? tb.replaceAll() : tb.replaceCurrent();
            if (!canEdit.value) return false;
            const { query, caseSensitive, replacement, current } = tbState.value;
            const { text, start, end } = editorPort.read();
            const matches = findMatches(text, query, caseSensitive);
            if (!matches.length) return false;
            const ranges = all ? matches : [matches.find((m) => m.start === start && m.end === end) || matches[current] || matches[0]];
            const clean = sanitizePaste(replacement).text;
            // Work from the original offsets. Only touched runs change; no flattened text is written to the saver.
            let first = 0;
            for (const { node, run, start: from, end: to } of runRanges.value) {
                while (ranges[first]?.end <= from) first += 1;
                if (from === to) continue;
                if (!(ranges[first]?.start < to)) continue;
                const parts = [];
                let offset = 0;
                for (let i = first; ranges[i]?.start < to; i += 1) {
                    const { start: a, end: b } = ranges[i];
                    parts.push(run.text.slice(offset, Math.max(a, from) - from));
                    if (a >= from) parts.push(clean);
                    offset = Math.min(b, to) - from;
                }
                parts.push(run.text.slice(offset));
                doc.editRun(node.id, run.id, parts.join(''));
            }
            const caret = all ? applyReplacements(text, ranges, clean, end).caret : ranges[0].start + clean.length;
            later(() => editorPort.select(caret, caret));
            return true;
        }
        const offToolbar = tb.subscribe((snapshot) => { tbState.value = snapshot; });
        if (typeof V.onBeforeUnmount === 'function') {
            V.onBeforeUnmount(() => {
                offToolbar();
                if (typeof document !== 'undefined' && document.body) document.body.classList.remove('editor-focus-mode');
            });
        }
        if (typeof V.watch === 'function') {
            V.watch(c.loadGeneration, () => { tb.reset(); });
            V.watch(canEdit, () => { tb.refresh(); });
            V.watch(audioMarkers, () => { markerMessage.value = ''; });
            if (doc) V.watch(doc.doc, () => tb.notifyChange());
            V.watch([followOn, currentLink, highlightOn], ([follow, word, highlight]) => {
                if (!follow || !word || !highlight || drawer.value) return;
                const followWithin = (root, node) => {
                    if (!node || !root.clientHeight || root.scrollHeight <= root.clientHeight) return;
                    const panel = root.getBoundingClientRect();
                    if (panel.bottom <= 0 || panel.top >= root.ownerDocument.documentElement.clientHeight) return;
                    const cue = node.getBoundingClientRect();
                    if (cue.top < panel.top) root.scrollTop += cue.top - panel.top;
                    else if (cue.bottom > panel.bottom) root.scrollTop += cue.bottom - panel.bottom;
                };
                const root = c.alignmentRootEl();
                followWithin(root, root?.querySelector('[aria-current="true"]'));
                const editorRoot = runRoot.value;
                if (editorRoot && !editorRoot.contains(editorRoot.ownerDocument.activeElement)) {
                    followWithin(editorRoot, runField(word));
                }
            }, { flush: 'post' });
        }
        const setTextEl = (node) => { textEl.value = node && typeof node === 'object' ? node : null; };
        function onSelectionCase(mode) {
            if (!documentMode.value) {
                if (tb.changeSelectionCase(mode)) textEl.value?.focus();
                return;
            }
            if (!canEdit.value || !currentRun.value) return;
            const { node, run } = currentRun.value;
            const field = runField(run.id);
            if (!field || field.value !== run.text) return;
            const before = { runId: run.id, start: field.selectionStart, end: field.selectionEnd, direction: field.selectionDirection };
            const next = transformSelectionCase({ text: run.text, ...before }, mode);
            // Reject edits that the run sanitizer would truncate or change outside the selection.
            if (!next || sanitizePaste(next.text).text !== next.text) return;
            const after = { ...before, end: next.end };
            if (doc.editRun(node.id, run.id, next.text, { before, after })) restoreRunSelection(after);
        }
        const setRunRoot = (node) => { runRoot.value = node; };
        const onTextInput = (event) => { c.onInput(event); tb.notifyChange(); };
        // Same `finish` chord as recording send. Here it opens Fertigstellen, unless this view is still sending the recording.
        function finishCommand() {
            if (reportSend.value?.canSend()) return reportSend.value.sendReviewed;
            if (props.openMode === 'player' || !finishWorkflow.state.allowed.includes('release')) return null;
            return () => {
                if (c.fileAction.value || c.reloadBusy.value || reloadDialog.value?.open) return;
                finishOptions.value?.open();
            };
        }
        const onSectionKeydown = (event) => {
            if (event.defaultPrevented || !event.currentTarget.ownerDocument.hasFocus()) return;
            if (event.isComposing || event.keyCode === 229 || entryModal.entryDialog.value?.contains(event.target)) return;
            if (props.active && !event.target?.closest?.('dialog[open]')) {
                const finish = finishCommand();
                if (finish && dispatchBinding(event, event.currentTarget, keyBindings.bindings, { finish })) {
                    event.stopPropagation();
                    return;
                }
            }
            if (event.key === 'F5' && !event.altKey && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
                onFinishKeydown(event);
                return;
            }
            const inRun = documentMode.value && runRoot.value?.contains(event.target);
            const inEditor = event.target === textEl.value || inRun;
            if (inEditor && canAddPhrase.value && !event.shiftKey && event.altKey
                && (event.ctrlKey || event.metaKey) && !event.getModifierState?.('AltGraph')
                && (event.key?.toLowerCase() === 'p' || (event.metaKey && event.code === 'KeyP'))) {
                event.preventDefault();
                if (!event.repeat) addSelectedPhrase();
                return;
            }
            if (event.repeat) return;
            if (!event.altKey) {
                if (!event.shiftKey && Boolean(event.ctrlKey) !== Boolean(event.metaKey) && c.onShortcut(event)) return;
                const key = event.key.toLowerCase();
                const mod = Boolean(event.ctrlKey) !== Boolean(event.metaKey);
                const helpKey = key === 'f1' && !event.ctrlKey && !event.metaKey && !event.shiftKey;
                const format = FORMAT_KEYS[key];
                if (mod && inRun && (format || key === 'z' || key === 'y' || key === 'enter')) {
                    event.preventDefault();
                    if (format && canEdit.value) doc.toggleFormat(format);
                    else if (key === 'enter') insertParagraph();
                    else if (key === 'z' || key === 'y') historyAction(key === 'y' || event.shiftKey ? 'redo' : 'undo');
                    return;
                }
                const editKey = mod && (key === 'z' || key === 'f' || (key === 'm' && event.shiftKey)
                    || (!event.shiftKey && ['y', 'h', 'enter'].includes(key)));
                if ((helpKey || (inEditor && editKey)) && tb.shortcut(event)) {
                    event.preventDefault();
                    return;
                }
            }
            const actions = {};
            if (canEdit.value && historyState.value.canUndo) actions.undo = () => historyAction('undo');
            if (canEdit.value && historyState.value.canRedo) actions.redo = () => historyAction('redo');
            const media = c.audioEl.value;
            const controls = player.value;
            const marks = audioMarkers.value;
            if (e.audio.value.status === 'ready' && media && controls) {
                actions.play_pause = controls.toggle;
                if (!media.paused) actions.stop = () => media.pause();
                const tempo = controls.tempo;
                if (media.playbackRate < TEMPO_MAX) actions.speed_up = tempo.faster;
                if (media.playbackRate > TEMPO_MIN) actions.speed_down = tempo.slower;
                if (Number.isFinite(media.duration)) {
                    actions.rewind = () => tempo.rewind(c.stepSeconds);
                    actions.forward = () => tempo.skip(c.stepSeconds);
                }
                const position = c.getPositionMs();
                if (marks && Number.isInteger(position) && position >= 0) {
                    if (marks.writable && !marks.busy) actions.insert_marker = async () => {
                        const result = await marks.create({ type: 'SECTION' });
                        if (marks === audioMarkers.value && result?.message) markerMessage.value = result.message;
                    };
                    let previous;
                    for (const mark of marks.markers) {
                        if (mark.historical) continue;
                        if (mark.positionMs < position) previous = mark;
                        if (mark.positionMs > position) {
                            actions.next_marker = () => marks.goTo(mark.id);
                            break;
                        }
                    }
                    if (previous) actions.previous_marker = () => marks.goTo(previous.id);
                }
            }
            if (dispatchBinding(event, event.currentTarget, keyBindings.bindings, actions)) event.stopPropagation();
        };
        const onTextKeydown = (event) => {
            if (!event.defaultPrevented) c.onKeydown(event);
        };
        function onRunSelection(event, nodeId, runId) {
            doc.select(nodeId, runId);
            const { start, end } = editorPort.read();
            m.onSelectionChange(start, end);
            if (event.type === 'select' || event.type === 'pointerdown') followOn.value = false;
        }
        function onRunInput(event, nodeId, run) {
            if (event.isComposing) return;
            let accepted = run.text;
            if (canEdit.value) {
                doc.select(nodeId, run.id);
                doc.editRun(nodeId, run.id, event.target.value);
                accepted = currentRun.value?.run.text ?? run.text;
            }
            if (event.target.value !== accepted) event.target.value = accepted;
        }
        function onRunPaste(event) {
            editSelection(sanitizePaste(event.clipboardData?.getData('text/plain')).text);
        }
        function activatePassage(seg) {
            if (documentMode.value) c.seekDocument(seg.linkId, true);
            else a.seekToSegment(seg);
        }
        const onFindKeydown = (event) => {
            if (event.key === 'Enter') { event.preventDefault(); tb.step(event.shiftKey ? -1 : 1); }
        };
        const onQuery = (event) => { tb.setQuery(event.target.value); };
        const onReplacement = (event) => { tb.setReplacement(event.target.value); };
        const onCase = (event) => { tb.setCaseSensitive(event.target.checked); };
        const countLabel = () => {
            const s = tbState.value;
            if (!s.query) return '';
            return s.matches ? (s.current >= 0 ? (s.current + 1) + ' / ' + s.matches : s.matches + ' Treffer') : TEXT.noMatches;
        };
        const bindingKeys = (id) => {
            const chord = keyBindings.bindings[id];
            return chord?.startsWith('Pedal:') ? null : chord;
        };
        const undoKeys = () => displayChord([bindingKeys('undo'), 'Strg/Cmd+Z'].filter(Boolean).join(' / '));
        const redoKeys = () => displayChord([bindingKeys('redo'), 'Strg/Cmd+Umschalt+Z'].filter(Boolean).join(' / '));
        const playerBindings = ['play_pause', 'stop', 'rewind', 'forward', 'speed_up', 'speed_down', 'insert_marker', 'next_marker', 'previous_marker'];
        const SHORTCUTS = V.computed(() => [
            [TEXT.save, displayChord('Strg/Cmd+S')], [TEXT.undo, undoKeys()], [TEXT.redo, redoKeys()],
            [TEXT.paragraph, displayChord('Strg/Cmd+Enter')], [TEXT.marker, displayChord('Strg/Cmd+Umschalt+M')], [TEXT.find, displayChord('Strg/Cmd+F')],
            ['Markierten Text hinzufügen', displayChord('Strg/Cmd+Alt+P')],
            ['Vollbild', displayChord('Strg/Cmd+Umschalt+F')], [TEXT.shortcuts, 'F1'],
            ['Fertigstellen (wenn verfügbar)', 'F5'],
            ...playerBindings.filter(bindingKeys).map((id) => [KEY_BINDING_LABELS[id], displayChord(bindingKeys(id))]),
            ...(documentMode.value ? Object.entries(FORMAT_KEYS).map(([key, format]) => [formatName(format), displayChord('Strg/Cmd+' + key.toUpperCase())]) : []),
        ]);
        const WORKER = { held: TEXT.workerHeld, foreign: TEXT.workerForeign, lost: TEXT.workerLost };
        const workerLabel = () => WORKER[e.lease.value.status] || TEXT.workerFree;
        const choice = V.shallowRef(null);
        const templatesOpen = V.computed(() => Boolean(choice.value));
        const choiceHeading = V.shallowRef(null);
        const previewHeading = V.shallowRef(null);
        const choiceNotice = V.ref('');
        const choiceDocument = () => documentMode.value ? doc.doc.value : null;
        const choiceWritable = () => canEdit.value && e.leaseController.canWrite();
        let choiceOpener;
        const staleChoice = 'Der Text oder die Bearbeitung hat sich geändert. Bitte öffnen Sie die Vorschau erneut.';
        // Text blocks (personal, pool, global) appear in the same choice dialog as templates.
        const blocks = V.shallowRef({ items: [], next_cursor: null });
        const blocksBusy = V.ref(false);
        const blocksError = V.ref('');
        let blocksGeneration = 0;
        const resetBlocks = () => {
            blocksGeneration += 1;
            blocks.value = { items: [], next_cursor: null };
            blocksBusy.value = false;
            blocksError.value = '';
        };
        const requestBlock = async (suffix, apply) => {
            if (!choice.value || blocksBusy.value || !canEdit.value) return;
            const generation = ++blocksGeneration;
            blocksBusy.value = true;
            blocksError.value = '';
            const response = await c.client.request('/resources/text-blocks' + suffix);
            if (generation !== blocksGeneration) return;
            blocksBusy.value = false;
            if (response.outcome === 'ok' && response.data) apply(response.data);
            else blocksError.value = TEXT.blocksFailed;
        };
        const loadBlocks = (cursor = null) => requestBlock(cursor ? '?cursor=' + encodeURIComponent(cursor) : '',
            (page) => { blocks.value = page; });
        const closeChoice = (message = 'Nicht eingefügt. Der Text wurde nicht geändert.', focusEditor = false) => {
            if (!choice.value) return;
            const { runId } = choice.value.draft;
            const heading = choiceHeading.value;
            const restoreFocus = heading?.parentElement?.contains(heading.ownerDocument.activeElement);
            choice.value = null;
            resetBlocks();
            choiceNotice.value = message;
            if (focusEditor || restoreFocus) {
                later(() => {
                    const editor = (runId && runField(runId)) || editorField();
                    (focusEditor || choiceOpener?.disabled ? editor : choiceOpener)?.focus();
                });
            }
        };
        function readChoiceDraft(document) {
            if (!document) return editorPort.read();
            const target = currentRun.value || runRanges.value[0];
            if (!target) return null;
            const { node, run } = target;
            const field = runField(run.id);
            if (!field || field.value !== run.text) return null;
            return { nodeId: node.id, runId: run.id, text: run.text,
                start: field.selectionStart, end: field.selectionEnd, direction: field.selectionDirection };
        }
        const toggleChoice = async (opener) => {
            if (choice.value) return closeChoice();
            if (!choiceWritable()) return;
            const document = choiceDocument();
            const draft = readChoiceDraft(document);
            if (!draft) {
                choiceNotice.value = 'Wählen Sie zuerst einen Textabschnitt aus.';
                return;
            }
            choiceOpener = opener;
            choiceNotice.value = '';
            shortcutsOpen.value = false;
            choice.value = { draft, document, text: document ? rawDocumentText.value : e.text.value, revision: e.textRevisionId.value,
                generation: e.lease.value.generation, load: c.loadGeneration.value };
            later(() => choiceHeading.value?.focus());
            await Promise.all([e.loadTemplates(), loadBlocks()]);
        };
        const sameDraft = (current) => choiceWritable()
            && current.generation === e.lease.value.generation && current.revision === e.textRevisionId.value
            && current.load === c.loadGeneration.value && current.document === choiceDocument()
            && (current.document || current.text === e.text.value);
        async function pickTemplate(templateId) {
            const current = choice.value;
            if (!current || !sameDraft(current)) return closeChoice(staleChoice);
            const pending = { ...current, preview: null, error: '', busy: true };
            choice.value = pending;
            const res = await e.previewTemplate(templateId);
            if (choice.value !== pending) return;
            const data = res.data;
            if (!sameDraft(pending) || (res.outcome === 'ok' && data?.text_revision_id !== pending.revision)) {
                return closeChoice(staleChoice);
            }
            const text = typeof data?.text === 'string' ? data.text.replace(/\r\n?/g, '\n') : '';
            const mark = typeof data?.insertion_mark === 'string' ? data.insertion_mark : '';
            const at = mark ? text.indexOf(mark) : -1;
            const preview = at < 0 ? text : text.slice(0, at) + text.slice(at + mark.length);
            if (res.outcome !== 'ok' || !preview.trim()) {
                const error = 'Keine Vorschau möglich. Wählen Sie eine andere Vorlage.';
                choice.value = { ...pending, busy: false, error };
                return;
            }
            const ready = { ...pending, busy: false, preview, caret: at < 0 ? preview.length : at, losses: data.losses };
            choice.value = ready;
            later(() => {
                const heading = previewHeading.value;
                if (choice.value === ready && heading?.parentElement?.contains(heading.ownerDocument.activeElement)) heading.focus();
            });
        }
        // A block is shown in the same preview as a template; only «Text einfügen» changes the dictation.
        async function pickBlock(blockId) {
            const current = choice.value;
            if (!current || !sameDraft(current)) return closeChoice(staleChoice);
            const pending = { ...current, preview: null, error: '', busy: true };
            choice.value = pending;
            let block = null;
            await requestBlock('/' + encodeURIComponent(blockId), (data) => { block = data; });
            if (choice.value !== pending) return;
            if (!sameDraft(pending)) return closeChoice(staleChoice);
            const preview = typeof block?.insert_text === 'string' ? block.insert_text.replace(/\r\n?/g, '\n') : '';
            if (!preview.trim()) {
                choice.value = { ...pending, busy: false };
                if (block) blocksError.value = TEXT.blocksFailed;
                return;
            }
            const ready = { ...pending, busy: false, preview, caret: preview.length, losses: [] };
            choice.value = ready;
            later(() => {
                const heading = previewHeading.value;
                if (choice.value === ready && heading?.parentElement?.contains(heading.ownerDocument.activeElement)) heading.focus();
            });
        }
        function insertChoice() {
            const current = choice.value;
            if (!current?.preview) return;
            if (!sameDraft(current)) return closeChoice(staleChoice);
            const { draft, document } = current;
            const { text, start, end } = draft;
            const next = text.slice(0, start) + current.preview + text.slice(end);
            if (next === text) return closeChoice('Der ausgewählte Text ist bereits im Diktat.');
            // A document sends both its structure and its plain text in the correction save.
            const encoder = new TextEncoder();
            const size = (value) => encoder.encode(JSON.stringify(value)).length;
            const bytes = document ? size({ text: current.text, document }) + 2 * (size(next) - size(text)) : size(next);
            const tooManyCharacters = document && [...current.text].length - [...text].length + [...next].length > 1_000_000;
            if (tooManyCharacters || bytes > 2 * 1024 * 1024 - 512) {
                choice.value = { ...current, preview: null, error: 'Der Text wäre zu lang zum Speichern. Wählen Sie eine kürzere Vorlage.' };
                return;
            }
            closeChoice('', true);
            const caret = start + current.caret;
            const inserted = document ? insertDocumentChoiceRun(doc, draft, next, caret)
                : tb.insertText(current.preview, draft, current.caret);
            if (inserted && document) restoreRunSelection({ runId: draft.runId, start: caret, end: caret });
            choiceNotice.value = inserted ? 'Text eingefügt. Mit «Rückgängig» stellen Sie den vorherigen Text wieder her.'
                : 'Dieser Text kann hier nicht unverändert eingefügt werden.';
        }
        V.watch?.([canEdit, e.text, e.textRevisionId, e.lease, c.loadGeneration, choiceDocument], () => {
            if (choice.value && !sameDraft(choice.value)) closeChoice(staleChoice);
        }, { flush: 'sync' });
        V.watch?.(() => props.currentUser.id, () => closeChoice());
        V.onBeforeUnmount?.(() => { choice.value = null; resetBlocks(); });
        const DRAWER_TITLES = { assignment: TEXT.ctxAssignment, marks: TEXT.ctxMarks, options: TEXT.ctxOptions };
        const drawerTitle = () => DRAWER_TITLES[drawer.value] || '';
        const closeDrawer = () => {
            const opener = drawerOpener;
            drawerOpener = null;
            drawer.value = '';
            later(() => { if (!drawer.value && opener?.isConnected) opener.focus(); });
        };
        const toggleDrawer = (id, opener) => {
            if (drawer.value === id) return closeDrawer();
            drawerOpener = opener;
            drawer.value = id;
            later(() => { if (drawer.value === id) drawerClose.value?.focus(); });
        };
        if (props.openAudioEdits) {
            const stop = V.watch([c.ready, e.canEdit, e.audio], ([ready, canEdit, audio]) => {
                if (!ready || !canEdit || audio.status !== 'ready') return;
                if (drawer.value !== 'options') toggleDrawer('options');
                stop();
            });
        }
        // saveMessage already says "Nicht gespeicherte Änderungen." while dirty; do not repeat it.
        const unsavedSuffix = () => Boolean(e.dirty.value) && !/nicht gespeicherte/i.test(String(s.message.value || ''));
        // UX-02: the read-only note (#ccv-readonly) already says why the text is locked; do not repeat it here.
        const readOnlyShown = () => !canEdit.value && !loading.value && !c.asrWait.value;
        const toolStatus = () => (!c.asrWait.value && !readOnlyShown() && tbState.value.readOnlyReason) || tbState.value.message || '';
        async function startManualWriting() {
            if (!await c.skipAsr()) return;
            await V.nextTick();
            const field = documentMode.value ? runRoot.value?.querySelector('textarea.document-run') : textEl.value;
            field?.focus();
        }
        const fileInput = V.shallowRef(null);
        const onSessionFile = (event) => {
            const file = event.currentTarget.files[0];
            event.currentTarget.value = '';
            c.openSession(file);
        };
        const reviewRefs = new Map();
        const setReviewRef = (id, node) => { if (node) reviewRefs.set(id, node); else reviewRefs.delete(id); };
        const activateReview = (index) => {
            c.reviewActive.value = index;
            reviewFocused.value = true;
            const hit = c.reviewList.value[index];
            textEl.value?.setSelectionRange(hit.start, hit.end);
            later(() => {
                const el = textEl.value;
                if (!reviewFocused.value || c.reviewActive.value !== index || !el || !reviewMark.value) return;
                const editorBounds = el.getBoundingClientRect();
                const markBounds = reviewMark.value.getBoundingClientRect();
                if (markBounds.top < editorBounds.top || markBounds.bottom > editorBounds.bottom) {
                    el.scrollTop += markBounds.top - editorBounds.top - el.clientHeight / 2;
                }
            });
        };
        const onReviewKeydown = (event, index) => {
            if (event.key === 'Escape') {
                event.preventDefault();
                const hit = c.reviewList.value[index];
                editorPort.select(hit.start, hit.end);
                return;
            }
            const n = c.reviewList.value.length;
            const step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1, Home: -index, End: n - 1 - index }[event.key];
            if (typeof step !== 'number') return;
            event.preventDefault();
            const next = c.reviewList.value[c.moveReview(step)];
            if (next) reviewRefs.get(next.id)?.focus();
        };
        return {
            ...useCorrectionPlayerPosition(V),
            reviewList: c.reviewList, reviewOutstanding: c.reviewOutstanding, reviewActive: c.reviewActive, reviewMessage: c.reviewMessage,
            reviewLoaded: c.reviewLoaded, reviewFocused, reviewSpan, reviewMark, setReviewRef, activateReview, onReviewKeydown,
            formatDictationReference,
            c, FOCUS, MODES, box, styleFor, TEXT, showDiff, finishOptions, finishWorkflow, onFinishKeydown,
            ...playbackOutput, bindEditorAudio,
            ownReportDraft: c.ownReportDraft, take: c.take, handmicTried, authorView,
            detailPeople: c.detailPeople, reportSend, reportSubmitted, sendShortcut, sendLater, onReportSent, leaveSentReport,
            reloadDialog, requestReload, finishReloadPrompt, reloadBusy: c.reloadBusy, reloadMessage: c.reloadMessage,
            SESSION_FORMATS, fileInput, onSessionFile, fileAction: c.fileAction, fileMessage: c.fileMessage, fileError: c.fileError,
            leaseBar, sessionReviewOpen, dismissSessionReview, SessionVocabularyReview,
            vocabHint, vocabHintReview, hideVocabHint, openVocabReview,
            tb, tbState, textEl, setTextEl, fontPx, focusMode, shortcutsOpen, highlightOn, inlineWord, editorScroll, followOn, onTextInput, onTextKeydown, onFindKeydown,
            onSectionKeydown, player, audioMarkers, markerMessage, undoKeys, redoKeys, KEY_BINDING_SCOPE,
            ...entryModal, entryListName: 'Eigene Liste', entryCanWrite: canAddPhrase, addSelectedPhrase, canAddPhrase,
            onQuery, onReplacement, onCase, onSelectionCase, countLabel, SHORTCUTS, toolStatus, workerLabel, templatesOpen, pickTemplate, drawer, drawerTitle, drawerClose, closeDrawer, toggleDrawer, unsavedSuffix,
            blocks, blocksBusy, blocksError, loadBlocks, pickBlock,
            repeatState: c.repeat.state, REPEAT_TEXT,
            documentMode, doc, setRunRoot, currentRun, selectedNodeIndex, canSeekRun, currentLink, historyState, historyAction,
            FORMATS, formatName, runLabel, insertParagraph, insertManualRun, moveParagraph, documentFeedback, replaceMatches, onRunSelection, onRunInput, onRunPaste, activatePassage,
            text: e.text, canEdit, editAllowed: e.canEdit, dirty: e.dirty, textRevisionId: e.textRevisionId,
            loading, editorDescription, error: e.error, manual: e.manual,
            lease: e.lease, audio: e.audio, audioSynced: e.audioSynced,
            template: e.template, templates: e.templates, templatesError: e.templatesError,
            editorAnnouncement: e.announcement,
            alignStatus: a.status, alignError: a.error,
            revisionAlignment, segments: revisionAlignment.segments, alignAnnouncement: a.announcement,
            saveState: s.state, saveMessage: s.message,
            choice, choiceHeading, previewHeading, choiceNotice, closeChoice, toggleChoice, insertChoice,
            proposeVocabulary, vocabularyFeedback: c.vocabulary.feedback, vocabularyPending: c.vocabulary.pending,
            mode: m.mode, modeStatus: m.status, modeError: m.error, modeAnnouncement: m.announcement,
            BACKSTEP_UNITS, backstepSeconds: m.backstepSeconds, backstepWords: m.backstepWords, backstepUnit: m.backstepUnit,
            ready: c.ready, loadGeneration: c.loadGeneration, revisionGeneration: c.revisionGeneration,
            audioEl: c.audioEl, gainState: c.gainState, closeMessage: c.closeMessage, resumeLabel: c.resumeLabel,
            pedalStatus: c.pedalStatus, alignmentNotice: c.alignmentNotice, handmicModel: c.handmicModel,
            asrWait: c.asrWait, asrSkipBusy: c.asrSkipBusy, asrSkipError: c.asrSkipError, asrSkipStatus: c.asrSkipStatus,
            startManualWriting,
        };
    },
    template: `
<section class="clinic-correction-view editor-page v8-page" data-testid="clinic-correction-view" :data-dictation-id="dictationId" :data-open-mode="openMode === 'player' ? 'player' : 'correction'" :aria-labelledby="reportSubmitted ? 'ccv-report-sent' : 'ccv-title'" :aria-busy="loading ? 'true' : 'false'"
         :data-report-submitted="reportSubmitted || null"
         @keydown.capture="onSectionKeydown">
  <div class="pagehead">
    <div>
      <div class="hline">
        <h1 id="ccv-title" style="font-weight: 700; letter-spacing: -.8px; color: var(--v8-text)">{{ openMode === 'player' ? TEXT.playerPage : TEXT.page }}</h1>
        <FinishOptions v-if="finishWorkflow.state.allowed.includes('release')" :inert="Boolean(fileAction)" :active="active"
                       ref="finishOptions" :workflow="finishWorkflow" :client="c.client" :vue="vue"
                       :disabled="!ready || !lease.writable || dirty || loading || !!error" @finished="c.close(false)" />
      </div>
      <p class="subline">{{ openMode === 'player' ? TEXT.playerSubline : TEXT.subline }}</p>
    </div>
    <div class="head-actions">
      <slot name="back-action" :close="c.close">
        <button type="button" class="button" :style="FOCUS" data-testid="close" @click="c.close()">
          <UiIcon name="arrow-left" /><span>{{ TEXT.toWorklist }}</span>
        </button>
      </slot>
    </div>
  </div>
  <clinic-report-send v-if="(ownReportDraft || reportSubmitted) && openMode !== 'player' && !openAudioEdits"
                      ref="reportSend" :client="c.client" :current-user="currentUser" :dictation-id="dictationId"
                      :active="active" :editor-busy="dirty || saveState === 'saving' || !!fileAction || reloadBusy || sessionReviewOpen"
                      :text-revision-id="textRevisionId" :shortcut="sendShortcut" :vue="vue"
                      @sent="onReportSent" @again="leaveSentReport(true)" @overview="leaveSentReport(false)" @later="sendLater" />
  <p v-if="closeMessage" role="alert" class="note editor-close-error" :style="box('error')">{{ closeMessage }}</p>
  <p class="sr-only" id="ccv-keys">{{ TEXT.keys }}</p>
  <dialog ref="reloadDialog" class="clinic-dialog" aria-labelledby="ccv-reload-title"
          aria-describedby="ccv-reload-message" @close="finishReloadPrompt" @keydown.stop>
    <header class="clinic-dialog__head"><div class="clinic-dialog__titles"><h2 id="ccv-reload-title" class="clinic-dialog__title">Text neu laden?</h2></div></header>
    <div class="clinic-dialog__body"><p id="ccv-reload-message">Wenn Sie neu laden, wird Ihr Text durch den zuletzt gespeicherten Stand ersetzt.</p></div>
    <form method="dialog" class="clinic-dialog__foot"><div class="clinic-dialog__actions">
      <button type="submit" value="reload" class="button danger">Änderungen verwerfen und neu laden</button>
      <button type="submit" value="cancel" class="button accent" autofocus>Weiter bearbeiten</button>
    </div></form>
  </dialog>
  <p v-if="reloadBusy || reloadMessage" role="status" data-testid="reload-status" class="note">{{ reloadBusy ? 'Aktueller Text wird geladen …' : reloadMessage }}</p>

  <div v-if="loading && !ready" role="status" aria-live="polite" class="note" data-testid="loading-state">{{ TEXT.loading }}</div>
  <div v-if="error" role="alert" class="note" :style="box('error')" data-testid="load-error">
    {{ error.message }}
    <button type="button" class="small" :style="FOCUS"
            @click="requestReload">{{ error.code === 'stale' ? TEXT.reload : TEXT.retry }}</button>
  </div>

  <DictationSummary v-if="ready" :client="c.client" :dictation-id="dictationId" :text-revision-id="textRevisionId" :dirty="dirty" />
  <section class="editor-workspace" :class="{ 'is-focus': focusMode }" :data-dirty="dirty ? 'true' : 'false'" :aria-label="TEXT.workspace">
    <div class="editor-heading">
      <div class="document-title">
        <UiIcon name="snippet" />
        <h2 style="font-weight: 700; color: var(--v8-text)">{{ TEXT.dictation }}</h2>
        <details v-if="!authorView && (currentUser?.role === 'admin' || currentUser?.is_admin === true)" class="document-id">
          <summary :title="dictationId"><span aria-hidden="true">{{ formatDictationReference(dictationId) }}</span><span class="sr-only">Vollständige Diktatkennung {{ dictationId }}</span></summary>
          <span class="document-id-full">{{ dictationId }}</span>
        </details>
      </div>
      <div class="context-tools">
        <span class="tool-wrap" v-tip="{ label: TEXT.ctxAssignment }">
          <button type="button" class="icon-button" :style="FOCUS" :disabled="!ready" :aria-label="TEXT.ctxAssignment" :aria-expanded="String(drawer === 'assignment')"
                  aria-haspopup="dialog" aria-controls="ccv-drawer" data-context-toggle="assignment" @click="toggleDrawer('assignment', $event.currentTarget)"><UiIcon name="users" /><span>{{ TEXT.ctxAssignmentShort }}</span></button>
        </span>
        <span class="tool-wrap" v-tip="{ label: TEXT.ctxMarks }">
          <button type="button" class="icon-button" :style="FOCUS" :disabled="!ready" :aria-label="TEXT.ctxMarks" :aria-expanded="String(drawer === 'marks')"
                  aria-haspopup="dialog" aria-controls="ccv-drawer" data-context-toggle="marks" @click="toggleDrawer('marks', $event.currentTarget)"><UiIcon name="marker" /><span>{{ TEXT.ctxMarksShort }}</span></button>
        </span>
        <span class="tool-wrap" v-tip="{ label: TEXT.ctxOptions }">
          <button type="button" class="icon-button" :style="FOCUS" :disabled="!ready" :aria-label="TEXT.ctxOptions" :aria-expanded="String(drawer === 'options')"
                  aria-haspopup="dialog" aria-controls="ccv-drawer" data-context-toggle="options" @click="toggleDrawer('options', $event.currentTarget)"><UiIcon name="settings" /><span>{{ TEXT.ctxOptionsShort }}</span></button>
        </span>
        <span class="tool-wrap" v-tip="{ label: TEXT.reload }">
          <button type="button" class="icon-button" :style="FOCUS" :disabled="loading || reloadBusy || Boolean(fileAction)" :aria-label="TEXT.reload"
                  data-testid="reload" @click="requestReload"><UiIcon name="refresh" /><span>{{ TEXT.reload }}</span></button>
        </span>
      </div>
    </div>

    <div v-if="openMode !== 'player' && ready && canEdit" class="correction-vocabulary">
      <button type="button" class="button secondary" :style="FOCUS" :aria-disabled="vocabularyPending"
              data-testid="propose-vocabulary" @click="proposeVocabulary">{{ TEXT.proposeWord }}</button>
      <span role="status" :data-testid="vocabularyFeedback && !vocabularyFeedback.error ? 'vocabulary-feedback' : null">{{ vocabularyPending ? 'Die Stelle wird vorgemerkt …' : vocabularyFeedback && !vocabularyFeedback.error ? vocabularyFeedback.message : '' }}</span>
      <span role="alert" :data-testid="vocabularyFeedback?.error ? 'vocabulary-feedback' : null">{{ vocabularyFeedback?.error ? vocabularyFeedback.message : '' }}</span>
    </div>

    <dl v-if="!authorView" class="document-context">
      <div><dt>{{ TEXT.dictatedBy }}</dt><dd data-dictator-name>{{ dictator || detailPeople?.dictator || TEXT.openAssignment }}</dd></div>
      <div><dt>{{ TEXT.pool }}</dt><dd data-pool-name>{{ pool || detailPeople?.pool || TEXT.noPool }}</dd></div>
      <div><dt>{{ TEXT.editing }}</dt><dd data-worker-name>{{ workerLabel() }}</dd></div>
    </dl>

    <div v-if="asrWait || asrSkipStatus" class="live-inline-status asr-wait-status">
      <span id="ccv-asr-status" role="status">{{ asrSkipStatus || asrWait.asr_wait_message }}</span>
      <p v-if="!asrSkipStatus && ['PENDING', 'RUNNING'].includes(asrWait?.status_axes?.processing)"
         class="hint">${BACKGROUND_TRANSCRIPTION_HINT}</p>
      <button v-if="asrWait?.can_start_manual === true && asrWait.etag && !asrSkipStatus" type="button"
              class="button" :class="{ primary: !ownReportDraft }" :style="FOCUS" :disabled="asrSkipBusy || loading || sessionReviewOpen || Boolean(fileAction)"
              @click="startManualWriting">Manuell schreiben</button>
    </div>
    <p v-if="asrSkipError" role="alert" class="note" :style="box('error')">{{ asrSkipError }}</p>
    <div v-if="vocabHint && !lease.writable && !sessionReviewOpen" class="vocab-hint" data-testid="vocab-hint">
      <span role="status">{{ vocabHint === 1 ? '1 Wortvorschlag' : vocabHint + ' Wortvorschläge' }}</span>
      <button type="button" class="button" ref="vocabHintReview" data-testid="vocab-hint-review"
              aria-haspopup="dialog" @click="openVocabReview">Jetzt prüfen</button>
      <button type="button" class="button" data-testid="vocab-hint-later"
              @click="hideVocabHint">Später</button>
    </div>
    <div ref="leaseBar" class="live-inline-status" role="group" :aria-label="TEXT.lease" data-testid="lease-bar"
         style="display: flex; flex-wrap: wrap; align-items: center; gap: 10px">
      <span role="status" aria-live="polite" :style="{ color: lease.surface.color }">{{ ownReportDraft && !lease.writable ? '' : lease.message }}</span>
      <button v-if="take.may && !canEdit" type="button" class="button primary" :style="FOCUS" style="min-height: 48px"
              :disabled="take.busy || loading || sessionReviewOpen || Boolean(fileAction)"
              data-testid="take-and-write" @click="c.takeAndWrite()">{{ take.busy ? TEXT.takeBusy : TEXT.take }}</button>
      <button v-for="b in c.leaseButtons()" :key="b.id" type="button" :class="['button', 'small', b.id === 'acquire' && !ownReportDraft ? 'primary' : '']"
              :style="FOCUS" style="min-height: 48px" :disabled="b.disabled || sessionReviewOpen || Boolean(fileAction)"
              :data-action="b.id" @click="c.leaseRun[b.id]()">{{ b.label }}</button>
      <button v-if="openMode !== 'player' && handmicModel?.available" type="button" class="button" :style="FOCUS"
              style="min-height: 48px" :disabled="!handmicModel.canPair" data-testid="handmic-pair"
              @click="handmicTried = true; c.handmic.pair()">Handmikrofon koppeln</button>
    </div>
    <p v-if="take.message" role="status" class="note" data-testid="take-status">{{ take.message }}</p>
    <p v-if="take.error" role="alert" class="note" :style="box('error')" data-testid="take-error">{{ take.error }}</p>
    <p v-if="openMode !== 'player' && handmicModel && (handmicTried || !handmicModel.canPair)" role="status" aria-live="polite" data-testid="handmic-status"
       style="margin: 0 0 var(--ui-space-2); color: var(--v8-text)">{{ handmicModel.message }}</p>

    <template v-if="ready">
      <details class="session-files" data-testid="session-files">
        <summary class="button !min-h-12" :style="FOCUS">Diktatdateien</summary>
        <div class="session-file-actions" role="group" aria-label="Diktatdateien speichern oder öffnen">
          <button v-for="format in SESSION_FORMATS" :key="format.id" type="button" class="button" :style="FOCUS"
                  :disabled="loading || Boolean(fileAction) || asrSkipBusy || saveState === 'saving'" :data-session-format="format.id"
                  :aria-describedby="format.id === 'txt' ? 'ccv-session-hint' : null"
                  @click="c.saveSession(format.id)">{{ format.label }} speichern</button>
          <button type="button" class="button" :style="FOCUS" :disabled="!canEdit || saveState === 'saving'"
                  @click="fileInput.click()">Datei ins Diktat laden …</button>
          <input ref="fileInput" type="file" accept=".sdict,.rtf,.txt" hidden data-testid="session-file-input" @change="onSessionFile">
        </div>
        <p id="ccv-session-hint" class="template-meta">Diktatdatei: Text und Ton, hier wieder zu öffnen. TXT: nur Text, ohne Ton und Wortmarkierung beim Abspielen.</p>
        <p v-if="!canEdit && !fileAction && !asrWait" class="template-meta">Wählen Sie zuerst «Übernehmen und bearbeiten», um eine Datei zu laden.</p>
      </details>
      <p role="status" :class="{ note: fileMessage }" :style="fileError ? box('error') : {}" data-testid="session-file-status">{{ fileMessage }}</p>
      <div class="player-dock" ref="playerDock">
      <div class="player compact-player" :class="'schreibplatz-player'" data-testid="player-bar">
        <span class="player-placement">
          <span class="tool-wrap" v-tip="{ label: 'Player verschieben', keys: 'Pfeiltasten · Pos1 zurücksetzen' }">
            <button type="button" class="icon-button player-move" :style="FOCUS" data-testid="player-move"
                    aria-label="Player verschieben" aria-keyshortcuts="ArrowUp ArrowDown ArrowLeft ArrowRight Home Escape"
                    @pointerdown="startMove" @pointermove="movePlayer" @pointerup="endMove"
                    @pointercancel="endMove" @lostpointercapture="endMove" @keydown="playerPositionKey"><UiIcon name="move-player" /></button>
          </span>
          <span class="tool-wrap player-reset" v-tip="{ label: 'Playerposition zurücksetzen' }">
            <button type="button" class="icon-button" :style="FOCUS" data-testid="player-reset"
                    aria-label="Playerposition zurücksetzen" @click="resetPlayer(); $event.currentTarget.closest('.player-placement').querySelector('.player-move').focus({ preventScroll: true })"><UiIcon name="refresh" /></button>
          </span>
        </span>
        <audio preload="metadata" hidden :ref="bindEditorAudio" :src="audio.status === 'ready' ? audio.src : null" :aria-label="TEXT.audio"></audio>
        <PlaybackTempo v-if="audioEl" ref="player" :audio="audioEl" :step-seconds="c.stepSeconds" :on-sync="c.onSync" :on-toggle="c.togglePlayback" />
        <span class="schreibplatz-player-kind">{{ openMode === 'player' ? TEXT.listenKind : TEXT.playerKind }}</span>
        <span class="word-sync-controls">
          <span class="tool-wrap" v-tip="{ label: highlightOn ? TEXT.highlightOn : TEXT.highlightOff }">
            <button type="button" class="icon-button" :style="FOCUS" :aria-pressed="String(highlightOn)" :aria-label="highlightOn ? TEXT.highlightOn : TEXT.highlightOff"
                    data-testid="highlight-toggle" @click="highlightOn = !highlightOn"><UiIcon name="highlight" /></button>
          </span>
          <span class="tool-wrap" v-tip="{ label: TEXT.follow }">
            <button type="button" class="icon-button" :style="FOCUS" :aria-pressed="String(followOn)" :aria-label="TEXT.follow"
                    data-testid="follow-toggle" @click="followOn = !followOn"><UiIcon name="follow-word" /></button>
          </span>
        </span>
      </div>
      </div>
      <p class="word-sync-info" role="status" aria-live="polite">
        <template v-if="audio.status !== 'ready' && audio.status !== 'idle' && audio.status !== 'loading'">{{ audio.message + ' ' }}</template>
        <span v-if="audioSynced === false">{{ TEXT.audioUnsynced + ' ' }}</span>
        <span v-if="alignmentNotice" data-testid="alignment-notice">{{ alignmentNotice + ' ' }}</span>
        <span v-if="c.pedalMapped()" data-testid="pedal-status">{{ pedalStatus }}</span>
        <span v-if="markerMessage">{{ markerMessage }}</span>
      </p>

      <div class="editor-document" @keydown.esc="shortcutsOpen = false; closeChoice()">
        <div class="editorbar symbol-toolbar" role="toolbar" :aria-label="TEXT.toolbar" data-testid="toolbar">
          <div class="toolbar-group">
            <span class="tool-wrap" v-tip="{ label: TEXT.undo, keys: undoKeys() }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.undo"
                    :aria-disabled="historyState.canUndo ? null : 'true'" data-tool="undo" @click="historyAction('undo')"><UiIcon name="undo" /><span class="tool-caption">{{ TEXT.undo }}</span></button></span>
            <span class="tool-wrap" v-tip="{ label: TEXT.redo, keys: redoKeys() }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.redo"
                    :aria-disabled="historyState.canRedo ? null : 'true'" data-tool="redo" @click="historyAction('redo')"><UiIcon name="redo" /></button></span>
          </div>
          <div class="toolbar-group">
            <span class="tool-wrap" v-tip="{ label: TEXT.paragraph, keys: 'Strg/Cmd+Eingabe' }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.paragraph"
                    :disabled="documentMode && (!canEdit || !currentRun)" data-tool="paragraph" @click="insertParagraph()"><UiIcon name="paragraph" /></button></span>
            <span class="tool-wrap" v-tip="{ label: TEXT.markerTip, keys: 'Strg/Cmd+Umschalt+M' }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.marker"
                    aria-disabled="true" data-tool="marker" @click="tb.insertMarker()"><UiIcon name="marker" /></button></span>
            <span class="tool-wrap" v-tip="{ label: TEXT.templateMenu }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.templateMenu"
                    :aria-expanded="String(templatesOpen)" aria-haspopup="dialog" :aria-controls="templatesOpen ? 'ccv-templates' : null" :disabled="!canEdit" data-tool="template" @click="toggleChoice($event.currentTarget)"><UiIcon name="snippet" /></button></span>
          </div>
          <div class="toolbar-group">
            <span class="tool-wrap" v-tip="{ label: TEXT.find, keys: 'Strg/Cmd+F' }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.find"
                    :aria-expanded="String(tbState.searchOpen)" data-tool="search" @click="tb.toggleSearch()"><UiIcon name="search" /></button></span>
            <span class="tool-wrap" v-tip="{ label: TEXT.replace }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.replace"
                    :aria-expanded="String(tbState.searchOpen)" data-tool="replace" @click="tb.openSearch()"><UiIcon name="replace" /></button></span>
          </div>
          <div class="toolbar-group">
            <span class="tool-wrap" v-tip="{ label: TEXT.upperCase }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.upperCase"
                    :disabled="!canEdit" data-tool="upper-case" @mousedown.left.prevent @click="onSelectionCase('upper')"><UiIcon name="upper-case" /></button></span>
            <span class="tool-wrap" v-tip="{ label: TEXT.lowerCase }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.lowerCase"
                    :disabled="!canEdit" data-tool="lower-case" @mousedown.left.prevent @click="onSelectionCase('lower')"><UiIcon name="lower-case" /></button></span>
          </div>
          <div v-if="documentMode" class="toolbar-group document-tools">
            <span v-for="format in FORMATS" :key="format" class="tool-wrap" v-tip="{ label: formatName(format) }">
              <button type="button" class="icon-button" :style="{ ...FOCUS, fontWeight: format === 'bold' ? 'bold' : null, fontStyle: format === 'italic' ? 'italic' : null, textDecoration: format === 'underline' ? 'underline' : null }"
                      :aria-label="formatName(format)" :aria-pressed="String(Boolean(currentRun?.run[format]))" :disabled="!canEdit || !currentRun"
                      :data-tool="format" @click="doc.toggleFormat(format)">{{ { bold: 'F', italic: 'K', underline: 'U' }[format] }}</button>
            </span>
            <span class="tool-wrap" v-tip="{ label: TEXT.insertManual }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.insertManual"
                    :disabled="!canEdit || !currentRun" data-tool="insert-run" @click="insertManualRun()">+</button></span>
          </div>
          <div v-if="documentMode" class="toolbar-group document-tools">
            <span class="tool-wrap" v-tip="{ label: TEXT.moveUp }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.moveUp"
                    :disabled="!canEdit || selectedNodeIndex < 1" data-tool="move-up" @click="moveParagraph(-1)">↑</button></span>
            <span class="tool-wrap" v-tip="{ label: TEXT.moveDown }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.moveDown"
                    :disabled="!canEdit || selectedNodeIndex < 0 || selectedNodeIndex >= doc.doc.value.nodes.length - 1" data-tool="move-down" @click="moveParagraph(1)">↓</button></span>
          </div>
          <div class="toolbar-group font-group">
            <span class="tool-wrap" v-tip="{ label: TEXT.fontDown }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.fontDown"
                    :aria-disabled="tbState.fontMin ? 'true' : null" data-tool="fontDown" @click="tb.fontDown()"><UiIcon name="font-down" /></button></span>
            <span class="font-size" role="status" data-testid="font-size">{{ fontPx }} px</span>
            <span class="tool-wrap" v-tip="{ label: TEXT.fontUp }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.fontUp"
                    :aria-disabled="tbState.fontMax ? 'true' : null" data-tool="fontUp" @click="tb.fontUp()"><UiIcon name="font-up" /></button></span>
          </div>
          <span class="toolbar-spacer"></span>
          <div class="toolbar-group">
            <span class="tool-wrap" v-tip="{ label: focusMode ? TEXT.focusOff : TEXT.focusOn }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="focusMode ? TEXT.focusOff : TEXT.focusOn"
                    :aria-pressed="String(focusMode)" data-tool="focus" @click="tb.toggleFocus()"><UiIcon :name="focusMode ? 'unfocus' : 'focus'" /></button></span>
            <span class="tool-wrap" v-tip="{ label: TEXT.shortcuts, keys: 'F1' }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.shortcuts"
                    :aria-expanded="String(shortcutsOpen)" data-tool="shortcuts" @click="shortcutsOpen = !shortcutsOpen; closeChoice(undefined, true)"><UiIcon name="keyboard" /></button></span>
            <span class="tool-wrap" v-tip="{ label: TEXT.save, keys: 'Strg/Cmd+S' }"><button type="button" class="icon-button save-button" :class="{ 'has-changes': dirty }" :style="FOCUS"
                    :aria-label="dirty ? TEXT.saveDirty : TEXT.save"
                    :disabled="saveState === 'saving' || saveState === 'saved' || Boolean(fileAction)" data-testid="save" @click="c.save()"><UiIcon name="save" /><span class="tool-caption">{{ TEXT.save }}</span></button></span>
          </div>
        </div>

        <div v-if="tbState.searchOpen" class="editor-find" role="search" :aria-label="TEXT.replace" data-testid="search-panel">
          <div class="find-row">
            <input type="text" :aria-label="TEXT.query" :placeholder="TEXT.query" :value="tbState.query" data-testid="search-query" @input="onQuery" @keydown="onFindKeydown">
            <label class="case-option"><input type="checkbox" :checked="tbState.caseSensitive" data-testid="search-case" @change="onCase"> {{ TEXT.caseSensitive }}</label>
            <span class="find-count" role="status" data-testid="search-count">{{ countLabel() }}</span>
            <span class="tool-wrap" v-tip="{ label: TEXT.prev }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.prev" @click="tb.step(-1)"><UiIcon name="previous" /></button></span>
            <span class="tool-wrap" v-tip="{ label: TEXT.next }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.next" @click="tb.step(1)"><UiIcon name="next" /></button></span>
            <span class="tool-wrap" v-tip="{ label: TEXT.closeSearch }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.closeSearch" @click="tb.closeSearch()"><UiIcon name="close" /></button></span>
          </div>
          <div class="replace-row">
            <input type="text" :aria-label="TEXT.replacement" :placeholder="TEXT.replacement" :value="tbState.replacement" data-testid="search-replacement" @input="onReplacement">
            <button type="button" class="small" :style="FOCUS" :disabled="!canEdit" @click="replaceMatches(false)">{{ TEXT.replaceOne }}</button>
            <button type="button" class="small" :style="FOCUS" :disabled="!canEdit" @click="replaceMatches(true)">{{ TEXT.replaceAll }}</button>
          </div>
        </div>

        <div v-if="shortcutsOpen" class="editor-popover shortcut-popover" role="dialog" :aria-label="TEXT.shortcuts">
          <div class="popover-heading">
            <strong>{{ TEXT.shortcuts }}</strong>
            <span class="tool-wrap" v-tip="{ label: TEXT.shortcutsClose }"><button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.shortcutsClose" @click="shortcutsOpen = false"><UiIcon name="close" /></button></span>
          </div>
          <dl class="shortcut-list">
            <div v-for="row in SHORTCUTS" :key="row[0]"><dt>{{ row[0] }}</dt><dd><kbd>{{ row[1] }}</kbd></dd></div>
          </dl>
          <p class="hint">{{ KEY_BINDING_SCOPE }}</p>
        </div>

        <div v-if="templatesOpen" id="ccv-templates" class="editor-popover document-choice" role="dialog" aria-labelledby="ccv-choice-heading" data-testid="template-menu">
          <h3 id="ccv-choice-heading" ref="choiceHeading" tabindex="-1" :style="FOCUS">{{ TEXT.templateMenu }}</h3>
          <p>Prüfen Sie den Text in der Vorschau. Erst «Text einfügen» ändert Ihr Diktat.</p>
          <p v-if="choice.draft.start !== choice.draft.end">Der markierte Text wird dabei ersetzt.</p>
          <p v-if="templatesError" role="status">{{ templatesError }}</p>
          <p v-else-if="!templates.loaded" role="status">Vorlagen werden gesucht …</p>
          <p v-else-if="!templates.items.length">Für dieses Diktat sind keine Vorlagen verfügbar.</p>
          <div v-if="templates.items.length" class="snippet-options">
            <button v-for="row in templates.items" :key="row.id" type="button" class="snippet-option" :style="FOCUS" :disabled="!canEdit"
                    @click="pickTemplate(row.id)">{{ row.name }}</button>
          </div>
          <div v-if="blocks.items.length" class="snippet-options" role="group" :aria-label="TEXT.blocksHeading">
            <button v-for="row in blocks.items" :key="'block-' + row.id" type="button" class="snippet-option" :style="FOCUS"
                    :disabled="!canEdit || blocksBusy" @click="pickBlock(row.id)">{{ row.title }}</button>
            <button v-if="blocks.next_cursor" type="button" class="small" :style="FOCUS" :disabled="!canEdit || blocksBusy"
                    @click="loadBlocks(blocks.next_cursor)">{{ TEXT.blocksMore }}</button>
          </div>
          <p v-if="choice.busy" role="status">Vorschau wird geladen …</p>
          <p v-if="choice.error" role="alert">{{ choice.error }}</p>
          <template v-if="choice.preview">
            <h4 id="ccv-preview-heading" ref="previewHeading" tabindex="-1" :style="FOCUS">Vorschau</h4>
            <div class="document-preview" role="region" aria-labelledby="ccv-preview-heading" tabindex="0" :style="FOCUS">{{ choice.preview }}</div>
            <ul v-if="choice.losses?.length"><li v-for="loss in choice.losses" :key="loss.code">{{ loss.detail }}</li></ul>
          </template>
          <div class="document-choice-actions">
            <button v-if="choice.preview" type="button" class="button primary" :style="FOCUS" :disabled="!canEdit" @click="insertChoice">Text einfügen</button>
            <button type="button" class="button" :style="FOCUS" @click="closeChoice()">Abbrechen</button>
          </div>
          <p v-if="blocksError" class="template-meta" role="status">{{ blocksError }}</p>
        </div>
        <p v-if="choiceNotice" class="template-meta" role="status">{{ choiceNotice }}</p>
        <p v-if="manual && !asrWait && !asrSkipStatus" class="template-meta" role="note">{{ TEXT.manual }}</p>
        <p v-if="toolStatus()" class="template-meta" role="status" data-testid="toolbar-reason">{{ toolStatus() }}</p>
        <!-- UX-02: one read-only line above the text; the lease bar already offers «Übernehmen und bearbeiten», so that case stays for screen readers only. -->
        <!-- C8-B1: a Sekretariat member who may take sees the take button in the lease bar; without the right a plain hint replaces the dead text. -->
        <p v-if="!canEdit && !loading && !asrWait" id="ccv-readonly" class="template-meta" :class="{ 'sr-only': !editAllowed && (take.may || lease.mayAcquire !== false) }"
           :role="editAllowed ? null : 'status'" style="margin: 0">{{ editAllowed ? fileMessage : take.may ? TEXT.readOnlyTake : (lease.mayAcquire === false ? (take.member ? TEXT.readOnlyMember : TEXT.readOnlyAccess) : TEXT.readOnly) }}</p>

        <div class="writing-surface" :class="{ 'has-word-sync': inlineWord }">
          <p v-if="documentMode" role="status" class="sr-only">{{ documentFeedback }}</p>
          <div v-if="documentMode" :ref="setRunRoot" class="document-editor clinic-richtext" data-testid="correction-document" :aria-label="TEXT.text" role="group"
               @wheel.passive="followOn = false" @touchmove.passive="followOn = false">
            <div v-for="(node, nodeIndex) in doc.doc.value.nodes" :key="node.id" :data-node-id="node.id" class="document-paragraph" role="group" :aria-label="'Absatz ' + (nodeIndex + 1)">
              <textarea v-for="(run, runIndex) in node.runs" :key="run.id" class="document-run" :data-run-id="run.id" :rows="Math.min(6, run.text.split('\\n').length)"
                        :data-testid="nodeIndex === 0 && runIndex === 0 ? 'text' : null" :value="run.text" :readonly="!canEdit" :aria-readonly="String(!canEdit)"
                        :placeholder="!text && canEdit ? TEXT.startTyping : null" :aria-label="runLabel(run, nodeIndex, runIndex)" :aria-describedby="editorDescription"
                        :data-playing="highlightOn && run.id === currentLink ? 'true' : null"
                        :style="{ ...FOCUS, fontSize: fontPx + 'px', fontWeight: run.bold ? 'bold' : null, fontStyle: run.italic ? 'italic' : null, textDecoration: run.underline ? 'underline' : null }"
                        @focus="onRunSelection($event, node.id, run.id)" @pointerdown="onRunSelection($event, node.id, run.id)" @select="onRunSelection($event, node.id, run.id)"
                        @keyup="onRunSelection($event, node.id, run.id)" @mouseup="onRunSelection($event, node.id, run.id)"
                        @input="onRunInput($event, node.id, run)" @compositionend="onRunInput($event, node.id, run)" @keydown="onTextKeydown($event)" @paste.prevent="onRunPaste($event)"></textarea>
            </div>
          </div>
          <div v-if="inlineWord" class="word-backdrop" aria-hidden="true">
            <div class="word-backdrop-content" :style="{ fontSize: fontPx + 'px', transform: 'translateY(' + (-editorScroll) + 'px)' }">{{ text.slice(0, inlineWord.start) }}<mark ref="reviewMark" data-active-word :data-review-span="reviewSpan ? '' : null" :style="reviewSpan ? { background: 'var(--ui-hover)', boxShadow: 'inset 0 -2px 0 var(--brand-accent)' } : null">{{ text.slice(inlineWord.start, inlineWord.end) }}</mark>{{ text.slice(inlineWord.end) }}</div>
          </div>
          <textarea v-if="!documentMode" class="editor" :ref="setTextEl" :style="{ ...FOCUS, fontSize: fontPx + 'px' }" :value="text" :readonly="!canEdit" :aria-readonly="String(!canEdit)"
                    :aria-label="TEXT.text" :aria-describedby="editorDescription" data-testid="text"
                    @scroll.passive="editorScroll = $event.target.scrollTop" @input="onTextInput($event)" @keydown="onTextKeydown($event)" @select="followOn = false; c.onSelect($event)"
                    @keyup="c.onSelect($event)" @mouseup="c.onSelect($event)"></textarea>
        </div>
        <div v-if="canAddPhrase" class="actions" style="padding-inline:var(--sp-3)">
          <button type="button" class="small" style="min-height:48px" :style="FOCUS" aria-haspopup="dialog"
            aria-keyshortcuts="Control+Alt+P Meta+Alt+P" @click="addSelectedPhrase()">Markierten Text hinzufügen</button>
          <span role="status">{{ entryNotice }}</span>
        </div>
        <section v-if="(reviewLoaded && reviewList.length) || reviewMessage" class="panel review-hits" :aria-label="TEXT.reviewTitle" data-testid="review-hits">
          <div class="panel-header" style="flex-wrap: wrap; margin-bottom: 0">
            <h2>{{ TEXT.reviewTitle }}</h2>
            <span v-if="reviewLoaded" class="hint" role="status" data-testid="review-outstanding">{{ reviewOutstanding ? reviewOutstanding + ' ' + TEXT.reviewOpen.toLowerCase() : TEXT.reviewNone }}</span>
          </div>
          <p v-if="reviewList.length" id="ccv-review-keys" class="hint" style="margin: var(--ui-space-2) 0">{{ TEXT.reviewHint }}</p>
          <ul v-if="reviewList.length" role="list" style="list-style: none; margin: 0; padding: 0; display: grid; gap: var(--ui-space-2)">
            <li v-for="(hit, i) in reviewList" :key="hit.id" class="review-hit" :data-state="hit.state" :data-testid="'review-hit-' + hit.id"
                style="display: flex; flex-wrap: wrap; align-items: center; gap: var(--ui-space-2); min-width: 0; overflow-wrap: anywhere">
              <button type="button" class="button small" :ref="node => setReviewRef(hit.id, node)" :style="FOCUS" :tabindex="i === reviewActive ? 0 : -1"
                      :aria-disabled="!canEdit || hit.touched || hit.state !== 'open' ? 'true' : null"
                      :aria-label="(hit.state === 'confirmed' ? TEXT.reviewConfirmed : TEXT.reviewConfirm) + ': ' + hit.label"
                      :aria-describedby="hit.touched ? 'ccv-review-keys ccv-review-draft-' + i : 'ccv-review-keys'"
                      @focus="activateReview(i)" @blur="reviewFocused = false" @keydown="onReviewKeydown($event, i)" @click="c.confirmReview(hit.id)">
                {{ hit.state === 'confirmed' ? TEXT.reviewConfirmed : TEXT.reviewConfirm }}
              </button>
              <strong>{{ hit.label }}</strong>
              <span class="hint" style="min-width: 0">{{ hit.context }}</span>
              <span class="sr-only">{{ hit.state === 'confirmed' ? TEXT.reviewConfirmed : TEXT.reviewOpen }}</span>
              <span v-if="hit.touched" :id="'ccv-review-draft-' + i" class="hint">{{ TEXT.reviewDraft }}</span>
            </li>
          </ul>
          <p v-if="reviewMessage" role="alert" class="hint" data-testid="review-message">{{ reviewMessage }}</p>
        </section>
        <section class="panel alignment-panel" :aria-label="TEXT.alignment" :data-status="alignStatus" data-testid="alignment">
          <div class="panel-header">
            <h2>{{ TEXT.alignment }}</h2>
            <button type="button" class="small" :style="FOCUS" :disabled="documentMode ? !canSeekRun(currentRun?.run.id) : alignStatus !== 'ready'" data-testid="seek-selection"
                    @click="documentMode ? c.seekDocument(currentRun?.run.id) : c.alignment.seekToSelection()">{{ TEXT.seekSelection }}</button>
          </div>
          <div v-if="!documentMode && (alignStatus === 'error' || alignStatus === 'stale')" role="alert" class="note" :style="box(alignStatus === 'error' ? 'error' : 'warning')">
            {{ alignStatus === 'error' && alignError ? alignError.message : 'Die Audio-Zuordnung ist veraltet.' }}
            <button type="button" class="small" :style="FOCUS" @click="c.alignment.refresh()">{{ TEXT.retry }}</button>
          </div>
          <p role="group" :aria-label="TEXT.alignmentText" :ref="c.bindAlignmentRoot" class="alignment-text"
             @wheel.passive="followOn = false" @touchmove.passive="followOn = false" @pointerdown="followOn = false">
            <template v-for="seg in segments" :key="seg.start">
              <button v-if="documentMode && seg.aligned" type="button" class="button small document-passage" :data-start="seg.start" :data-link="seg.linkId"
                      :aria-label="TEXT.passageAria + ': ' + seg.text" :aria-current="highlightOn && currentLink === seg.linkId ? 'true' : null"
                      :style="{ ...FOCUS, ...styleFor(seg) }" @click="activatePassage(seg)">{{ seg.text }}</button>
              <span v-else-if="seg.aligned" role="button" tabindex="0" :data-start="seg.start" :data-link="seg.linkId"
                    :aria-label="TEXT.wordAria + ': ' + seg.text" :aria-current="highlightOn && currentLink === seg.linkId ? 'true' : null"
                    :style="{ ...FOCUS, ...styleFor(seg) }"
                    @click="activatePassage(seg)" @keydown.enter.prevent="activatePassage(seg)"
                    @keydown.space.prevent="activatePassage(seg)">{{ seg.text }}</span>
              <span v-else :data-start="seg.start" :data-unaligned="seg.flagged || seg.unavailable ? 'true' : null"
                    :title="seg.flagged || seg.unavailable ? TEXT.unalignedMark : null" :style="styleFor(seg)">{{ seg.text }}</span>
            </template>
          </p>
          <div role="status" aria-live="polite" class="sr-only">{{ alignAnnouncement }}</div>
        </section>
      </div>

      <div class="editor-status" :data-state="saveState" data-testid="save-state"
           :style="saveState === 'error' || saveState === 'conflict' ? { color: 'var(--danger)' } : {}">
        <span role="status" aria-live="polite"><span class="status-dot" aria-hidden="true"></span>{{ saveMessage }}<template v-if="unsavedSuffix()"> · {{ TEXT.unsaved }}</template></span>
        <span class="editor-status-right">
          <span v-if="c.saver.resumePosition.value !== null" role="note">{{ resumeLabel }}</span>
          <button type="button" class="small" :style="FOCUS" :disabled="c.saver.resumePosition.value === null" data-testid="resume" @click="c.seekToResume()">{{ TEXT.resume }}</button>
        </span>
      </div>
      <div v-if="saveState === 'conflict'" class="editor-workflow" role="group" :aria-label="TEXT.conflictChoice" data-testid="conflict-choice">
        <p class="hint">{{ TEXT.conflictChoice }}</p>
        <div class="actions">
          <button type="button" class="small" :style="FOCUS" data-testid="keep-mine" @click="c.keepMine()">{{ TEXT.keepMine }}</button>
          <button type="button" class="small" :style="FOCUS" data-testid="take-server" @click="c.takeServer()">{{ TEXT.takeServer }}</button>
          <button type="button" class="small" :style="FOCUS" data-testid="compare" :aria-expanded="String(showDiff)" @click="showDiff = !showDiff">{{ TEXT.compare }}</button>
        </div>
        <ul v-if="showDiff" data-testid="diff" style="flex-basis: 100%; margin: 0; padding-left: 18px">
          <li v-for="(row, i) in (c.compare() || [])" :key="i" :data-kind="row.kind">{{ row.kind === 'mine' ? TEXT.mine + ': ' : (row.kind === 'server' ? TEXT.server + ': ' : '') }}{{ row.text }}</li>
        </ul>
      </div>
    </template>
  </section>

  <div v-if="ready" class="editor-aux">
    <!-- UX-02: a set-once setting, collapsed by default; it opens by itself when saving the mode fails. -->
    <details class="panel correction-mode-panel" data-testid="correction-mode-panel" :open="modeStatus === 'error' ? true : undefined">
      <summary :style="FOCUS"><h2>{{ TEXT.mode }}</h2><span class="hint">{{ (MODES.find((opt) => opt.id === mode) || {}).label }}</span></summary>
      <fieldset class="clinic-correction-modes" :aria-busy="modeStatus === 'saving'" :data-mode="mode" style="border: 0; padding: 0; margin: 0">
        <legend class="sr-only">{{ TEXT.mode }}</legend>
          <div role="radiogroup" :aria-label="TEXT.modeGroup" style="display: grid; gap: 8px">
          <label v-for="opt in MODES" :key="opt.id" class="inline-label" style="display: grid; grid-template-columns: auto 1fr; gap: 2px 8px; align-items: start">
            <input type="radio" name="clinic-correction-view-mode" :value="opt.id" :checked="mode === opt.id"
                   :aria-describedby="'ccv-mode-' + opt.id" :style="FOCUS" @change="c.modes.setMode(opt.id)">
            <span>{{ opt.label }}</span>
            <small :id="'ccv-mode-' + opt.id" class="hint" style="grid-column: 2; margin: 0">{{ opt.hint }}</small>
          </label>
        </div>
        <div class="correction-unit" role="radiogroup" aria-labelledby="ccv-unit-title">
          <span id="ccv-unit-title">Zurückspringen nach</span>
          <label v-for="unit in BACKSTEP_UNITS" :key="unit.id">
            <input type="radio" name="clinic-correction-view-unit" :value="unit.id" :checked="backstepUnit === unit.id"
                   :style="FOCUS" @change="c.modes.setBackstepUnit(unit.id)">
            <span>{{ unit.label }}</span>
          </label>
        </div>
        <label class="correction-backstep">
          <span>{{ backstepUnit === 'words' ? 'Rücksprung in Wörtern' : 'Rücksprung in Sekunden' }}</span>
          <input type="number" min="0" step="1" required :value="backstepUnit === 'words' ? backstepWords : backstepSeconds" :style="FOCUS"
                 aria-describedby="ccv-backstep-hint" @input="c.modes.setBackstepAmount" @change="c.modes.setBackstepAmount">
        </label>
        <p id="ccv-backstep-hint" class="hint">Gilt nach einer Tipp-Pause und beim erneuten Starten. 0 bedeutet kein Rücksprung.<template v-if="backstepUnit === 'words'"> Ist die Stelle eines Wortes im Audio nicht bekannt, läuft das Audio ohne Rücksprung weiter.</template></p>
        <div v-if="modeStatus === 'error'" role="alert" class="note" :style="box('error')">
          {{ modeError && modeError.message }}
          <button type="button" class="small" :style="FOCUS" @click="c.modes.setMode(mode)">{{ TEXT.modeRetry }}</button>
        </div>
        <div role="status" aria-live="polite" class="sr-only">{{ modeAnnouncement }}</div>
      </fieldset>
    </details>
    <section class="panel">
      <CorrectionWaveform :key="'w' + loadGeneration + '-' + revisionGeneration + audio.revisionId" :editor="c.editor" :alignment="revisionAlignment" :client="c.client"
                          :dictation-id="dictationId" :recording-id="c.peaksKey()" :audio="audioEl" :seek="c.seek" :fetch-fn="c.peaksFetch" :play-range="c.playRange" :vue="c.vue" />
    </section>

  </div>

  <div v-if="ready" id="ccv-drawer" class="context-drawer" role="dialog" aria-modal="false" :aria-label="drawerTitle() || TEXT.ctxClosed" :inert="!drawer" :aria-hidden="drawer ? null : 'true'" :data-open="drawer ? 'true' : null"
       data-testid="context-drawer" @keydown.esc.stop.prevent="closeDrawer">
    <div class="dialoghead">
      <h2>{{ drawerTitle() }}</h2>
      <span class="tool-wrap" v-tip="{ label: TEXT.closeContext }">
        <button type="button" class="icon-button" :style="FOCUS" :aria-label="TEXT.closeContext" ref="drawerClose" data-testid="drawer-close" @click="closeDrawer"><UiIcon name="close" /></button>
      </span>
    </div>
    <div v-show="!drawer || drawer === 'assignment'" style="display: grid; gap: 14px; min-width: 0">
      <p class="hint" style="margin: 0">{{ lease.message }}</p>
      <dl class="keyvalues">
        <div><dt>{{ TEXT.dictatedBy }}</dt><dd>{{ dictator || detailPeople?.dictator || TEXT.openAssignment }}</dd></div>
        <div><dt>{{ TEXT.pool }}</dt><dd>{{ pool || detailPeople?.pool || TEXT.noPool }}</dd></div>
        <div><dt>{{ TEXT.editing }}</dt><dd>{{ workerLabel() }}</dd></div>
      </dl>
    </div>
    <div v-show="!drawer || drawer === 'marks'" style="display: grid; gap: 20px; min-width: 0">
      <section class="panel">
        <AudioMarkers ref="audioMarkers" :key="'m' + loadGeneration + '-' + revisionGeneration + audio.revisionId" :editor="c.editor" :alignment="revisionAlignment" :client="c.client"
                      :dictation-id="dictationId" :get-position-ms="c.getPositionMs" :seek="c.seek" :vue="c.vue" />
      </section>
    </div>

    <div v-show="!drawer || drawer === 'options'" style="display: grid; gap: 20px; min-width: 0">
      <section class="panel" :aria-label="TEXT.options">
        <div class="panel-header"><h2>{{ TEXT.options }}</h2></div>
        <details v-if="audioEl" class="recorder-settings">
          <summary class="button !min-h-12">Weitere Einstellungen</summary>
          <div class="field">
            <label for="ccv-playback-output">Wiedergabegerät</label>
            <select id="ccv-playback-output" :value="outputId" :disabled="!outputSupported" @change="chooseOutputFromSelect" style="min-height: 44px">
              <option value="">Systemstandard</option>
              <option v-for="(device, index) in outputs" :key="device.deviceId" :value="device.deviceId">{{ device.label || 'Ausgabegerät ' + (index + 1) }}</option>
            </select>
            <p v-if="!outputSupported">Dieser Browser verwendet den Systemausgang.</p>
          </div>
        </details>
        <PlaybackGain v-if="gainState" :state="gainState.value" :controller="c.gain()" />
        <CorrectionAudioPanel v-if="canEdit && audio.status === 'ready'" :client="c.client" :dictation-id="dictationId"
            :lease="c.editor.leaseController" :position="c.getPositionMs" :visible="drawer === 'options'" :open-on-mount="openAudioEdits"
            @revision="c.adoptAudioRevision" />
        <div data-testid="repeat-transcription">
          <button type="button" class="button small" :style="FOCUS" :disabled="!c.repeat.eligible()"
                  data-testid="repeat-open" @click="c.repeat.open()">{{ REPEAT_TEXT.title }}</button>
          <p v-if="!c.repeat.eligible() && !repeatState.message" class="hint">{{ REPEAT_TEXT.unavailable }}</p>
          <div v-if="repeatState.confirming" role="group" :aria-label="REPEAT_TEXT.title">
            <p class="hint">{{ REPEAT_TEXT.explanation }}</p>
            <button type="button" class="button primary small" :style="FOCUS" :disabled="!c.repeat.eligible()"
                    data-testid="repeat-confirm" @click="c.repeat.submit()">{{ REPEAT_TEXT.confirm }}</button>
            <button type="button" class="button small" :style="FOCUS" @click="c.repeat.cancel()">Abbrechen</button>
          </div>
          <p v-if="repeatState.message" :role="repeatState.phase === 'error' ? 'alert' : 'status'"
             class="hint" data-testid="repeat-result" :data-state="repeatState.phase">{{ repeatState.message }}</p>
        </div>
      </section>
    </div>
  </div>
  <div role="status" aria-live="polite" class="sr-only">{{ editorAnnouncement }}</div>
  ${VOCABULARY_ENTRY_DIALOG}
  <component :is="SessionVocabularyReview" v-if="sessionReviewOpen" :client="c.client" :user-id="currentUser.id" :vue="vue"
      :active="active" skip-empty @close="dismissSessionReview" />
</section>`,
};

/** Re-key the editor when the account, dictation or open mode changes. */
export const CorrectionView = {
    name: 'ClinicCorrectionView',
    components: { CorrectionBody },
    props: BODY_PROPS,
    emits: ['close', 'again'],
    methods: {
        close(reviewVocabulary) { return this.$refs.body?.close(reviewVocabulary); },
    },
    template: `<CorrectionBody ref="body" :key="JSON.stringify([currentUser?.id, dictationId, openMode])" :client="client" :dictation-id="dictationId" :current-user="currentUser"
                              :vue="vue" :recording-id="recordingId" :create-audio-context="createAudioContext"
        :should-review-on-close="shouldReviewOnClose"
        :dictator="dictator" :pool="pool" :open-mode="openMode" :open-audio-edits="openAudioEdits" :active="active"
        :register-departure="registerDeparture" @close="$emit('close')" @again="$emit('again')">
          <template v-if="$slots['back-action']" #back-action="scope"><slot name="back-action" v-bind="scope"></slot></template>
        </CorrectionBody>`,
};

export function registerCorrectionView(app) {
    app.component('clinic-correction-view', CorrectionView);
    return app;
}
