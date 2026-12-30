/**
 * Composed clinic live dictation view (V8 P05, PAR-LIVE-001/003/004).
 *
 * One Vue view over the existing live building block: live-session-ui
 * (createLiveSessionController: phrase states, durable receipts, resume from the
 * checkpoint). The view owns only the wiring: start, pause, continue and stop
 * commands, the reconnect state and the accessible announcements.
 *
 * Server contract (src/clinic/routes_live.py):
 *   start  parity command start_live_session {dictation_id}, then the resume
 *          POST adopts the new session id and position;
 *   pause / continue  POST live/sessions/<id>/pause and /continue;
 *   resume            recover() returns state PAUSED; the view stays paused until
 *                     continue answers with a state other than PAUSED;
 *   stop   parity command stop_live_session {session_id, generation, last_sequence}
 *          and expected_revision = ack_seq + 1 (positive server revision);
 *   phrases and reconnect  handled by the live-session controller.
 *
 * Phases: idle, starting, live, paused, reconnecting, stopping, stopped, stale, error.
 * The recorder announces the phase, never a word, a partial or a phrase.
 *
 * Persistence: none in the browser. Phrases, partial text and audio references
 * stay in memory and are cleared on dispose. Durable draft state is server-side
 * (src/clinic/live_drafts.py LiveDrafts, live_phrases) and comes back through the
 * resume call. The draft picker owns the tab's acknowledged binding.
 * Switching "dictationId" re-keys the body, which disposes the previous one.
 * No patient data is shown: the view shows the dictation id only.
 *
 * Exports:
 *   LiveView  Vue options; props client, dictationId, vue?, canWrite?, onReady? (receives the controller).
 *   registerLiveView(app)  app.component('clinic-live-view', LiveView).
 *   createLiveViewController(options)  the controller behind the view.
 *   liveViewActions(state)  the buttons for a state.
 */

import { RECORDER_ICON_KEYS } from './recordings-ui.js';
import { createClinicApiClient } from './api-client.js';
import { LiveTransfer } from './live-transfer-ui.js';
import { FOCUS_INDICATOR, surfaceFor } from './tokens.js';
import { createLiveSessionController, liveActions } from './live-session-ui.js';
import { ReadAloud } from './read-aloud-ui.js';


export const PHASES = Object.freeze([
    'idle', 'recovering', 'starting', 'live', 'paused', 'reconnecting', 'stopping', 'stopped', 'read_only', 'stale', 'error',
]);

// clinic-v8.css states heading, button and form-control styles with zero-specificity element selectors; the Tailwind
// base layer, loaded after it, resets those. These strings restate them where this page needs them.
const H1 = 'font-size: var(--ui-font-h1); line-height: 1.2; font-weight: var(--ui-weight-heading); letter-spacing: -.8px; margin: 0 0 9px';
const H2 = 'font-size: 16px; line-height: 1.35; font-weight: var(--ui-weight-heading); letter-spacing: -.2px; margin: 0 0 14px';

export const TEXT = Object.freeze({
    title: 'Live-Diktat',
    dictation: 'Diktat',
    controls: 'Aufnahme',
    phrases: 'Sätze',
    start: 'Starten',
    pause: 'Pausieren',
    continue: 'Fortsetzen',
    stop: 'Beenden',
    reconnect: 'Verbindung wiederherstellen',
    save: 'Erneut speichern',
    partial: 'Vorläufig',
    unsaved: 'Nicht auf dem Server gespeichert',
    saved: 'Gespeichert',
    empty: 'Noch kein Text. Mit der Aufnahmetaste beginnen.',
    ready: 'Bereit zum Diktieren',
    eyebrow: 'Aufnahmen',
    subline: 'Nach jedem Satz kurz pausieren. Gespeicherte Sätze sind markiert.',
    transcript: 'Live-Transkription',
    noneSaved: 'Noch kein Satz gespeichert',
    loadingPhrases: 'Sätze werden geladen …',
    allSaved: 'Alle Sätze sind gespeichert.',
    count: (n) => (n === 0 ? 'Noch kein Satz gespeichert' : n === 1 ? '1 Satz' : n + ' Sätze'),
    saving: (n) => (n === 1 ? '1 Satz wird noch gespeichert …' : n + ' Sätze werden noch gespeichert …'),
    recognizing: (n) => (n === 1 ? '1 Satz wird noch erkannt …' : n + ' Sätze werden noch erkannt …'),
});

/** Announced when the phase changes. Never used for words, partials or phrases. */
export const ANNOUNCEMENTS = Object.freeze({
    idle: 'Keine Live-Sitzung.',
    recovering: 'Gespeicherte Sätze werden geladen.',
    starting: 'Live-Sitzung wird gestartet.',
    live: 'Live-Diktat läuft.',
    paused: 'Live-Diktat pausiert.',
    reconnecting: 'Verbindung unterbrochen. Wiederaufnahme ab dem gespeicherten Stand.',
    stopping: 'Live-Sitzung wird beendet.',
    stopped: 'Live-Sitzung beendet.',
    read_only: 'Sie können die gespeicherten Sätze ansehen, aber hier nicht aufnehmen.',
    stale: 'Sie sind nicht mehr der aktive Sprecher. Neue Sätze werden nicht gespeichert.',
    error: 'Die Live-Sitzung konnte nicht gestartet werden.',
});

const NOTES = Object.freeze({
    stopBlocked: 'Beenden nicht möglich: Es gibt nicht gespeicherte Sätze.',
    stopFailed: 'Beenden fehlgeschlagen. Bitte erneut versuchen.',
    denied: 'Keine Berechtigung für diese Live-Sitzung.',
    retry: 'Verbindung unterbrochen. Speichern wird wiederholt.',
    checkSaved: 'Bitte verbinden Sie sich erneut, um den Speicherstand zu prüfen.',
    recoveryFailed: 'Die gespeicherten Sätze konnten nicht vollständig geladen werden. Bitte versuchen Sie es erneut.',
    restored: 'Die gespeicherten Sätze wurden geladen.',
    recognitionUnavailable: 'Die Spracherkennung ist momentan nicht verfügbar. Bitte versuchen Sie es später erneut.',
});

function captureNote(key, fallback) {
    const message = globalThis.i18n?.t(`clinicLive.${key}`);
    return message && message !== `clinicLive.${key}` ? message : fallback;
}
const unconfirmedAudio = () => captureNote('unconfirmedAudio',
    'Der letzte Satz ist noch nicht als gespeichert bestätigt. Falls er nach dem Verbinden fehlt, diktieren Sie ihn erneut.');
const missingAudio = () => captureNote('missingAudio',
    'Der letzte Satz wurde nicht vollständig gespeichert. Bitte diktieren Sie die fehlende Stelle erneut.');

/** Semantische Symbole für die bestehenden Aufnahmeknöpfe. */
const LIVE_ICON_KEYS = Object.freeze({
    start: RECORDER_ICON_KEYS.start,
    pause: RECORDER_ICON_KEYS.pause,
    continueRecording: RECORDER_ICON_KEYS.resume,
    stop: RECORDER_ICON_KEYS.stop,
});

const LIVE = '/api/clinic/v1/live';
const DEFAULT_PROFILE_REVISION = '00000000-0000-0000-0000-000000000000';
const loadCapture = () => import('./live-capture-ui.js');
const microphoneNote = (error) => ({
    NotAllowedError: 'Bitte erlauben Sie den Mikrofonzugriff im Browser.',
    NotFoundError: 'Kein Mikrofon gefunden. Bitte schliessen Sie ein Mikrofon an.',
})[error?.name] || 'Das Mikrofon ist nicht verfügbar. Bitte prüfen Sie Ihr Mikrofon und versuchen Sie es erneut.';
const defaultKey = () => globalThis.crypto.randomUUID();

const FOCUS = { '--focus-ring': FOCUS_INDICATOR.outlineColor, '--focus-offset': FOCUS_INDICATOR.outlineOffset };
const DISABLED = { background: 'var(--v8-s2)', color: 'var(--v8-muted)', cursor: 'not-allowed', opacity: 1 };
const box = (name) => {
    const s = surfaceFor(name);
    return { background: s.background, color: s.color, border: '1px solid ' + s.border };
};

/** Buttons for a state. The save entry comes from the live-session block. */
export function liveViewActions(state) {
    const p = state.phase;
    const actions = [];
    if (p === 'idle' || p === 'stopped' || p === 'error') actions.push({ id: 'start', label: TEXT.start, disabled: false });
    if (p === 'live') actions.push({ id: 'pause', label: TEXT.pause, disabled: false });
    if (p === 'paused') actions.push({ id: 'continueRecording', label: TEXT.continue, disabled: false });
    if (p === 'live' || p === 'paused') actions.push({ id: 'stop', label: TEXT.stop, disabled: false });
    if (p === 'reconnecting' || p === 'stale') actions.push({ id: 'reconnect', label: TEXT.reconnect, disabled: false });
    for (const a of liveActions(state.session)) {
        if (a.id === 'save') actions.push({ id: 'saveUnsaved', label: TEXT.save, disabled: a.disabled });
    }
    return actions;
}

/**
 * Controller behind LiveView. Feed it from the transport with partial(), finalizePhrase()
 * and markDisconnected(); the view buttons call start, pause, continueRecording, stop, reconnect.
 */
export function createLiveViewController(options) {
    const opts = options || {};
    if (opts.dictationId === undefined || opts.dictationId === null || opts.dictationId === '') throw new Error('dictationId is required');
    const dictationId = String(opts.dictationId);
    const base = opts.client || createClinicApiClient();
    if (!base || typeof base.request !== 'function' || typeof base.command !== 'function') throw new Error('client is required');
    const newKey = opts.newKey || defaultKey;
    const draftSession = opts.draftSession;
    const canWriteOuter = opts.canWrite || (() => true);
    const listeners = new Set();
    const captureModule = opts.captureModule;
    // A named draft holds its session under the picker's tab id; the capture path reuses it as its fence.
    const clientId = draftSession?.tabId || (captureModule ? newKey() : null);
    const fence = () => clientId ? { client_id: clientId, generation: session.getState().generation } : {};
    const commandOptions = () => ({ idempotencyKey: newKey(), liveClientId: clientId });
    let capture;
    let interruptedAudio;
    let audioWarning = '';
    let busy = false;
    let pendingNote = '';
    let captureFailureNote = '';
    let holder = null;
    let stopPending = false;
    let recognitionPending = 0;

    let phase = 'idle';
    let announcement = '';
    let note = '';
    let lost = false; // the last request ended without an answer
    let disposed = false;
    let switchingUser = false;
    let pending = 0;
    let recovering = false;
    // The last resume request; a named draft's holder may only be released or switched once it has answered.
    let adopting = Promise.resolve();

    const client = {
        async request(path, o) {
            const res = await base.request(path, o);
            if (res.outcome === 'network') lost = true;
            else if (res.outcome === 'ok') lost = false;
            return res;
        },
        command: (body, o) => base.command(body, o),
        switchContext: (next) => { if (typeof base.switchContext === 'function') base.switchContext(next); },
    };

    const session = createLiveSessionController({
        client, dictationId, newKey, fullRecovery: true,
        clientId: draftSession?.tabId,
        canWrite: () => !disposed && (phase === 'live' || (draftSession && phase === 'paused')) && canWriteOuter(),
    });

    // Recognised but not yet saved phrases wait for the server; a stale or failed session shows no spinner.
    function unsavedCount() {
        if (!['live', 'paused', 'stopping', 'reconnecting'].includes(phase)) return 0;
        return session.getState().phrases.filter((p) => p.state === 'final_unsaved').length;
    }

    function waitLabel() {
        if (recognitionPending > 0) return TEXT.recognizing(recognitionPending);
        const unsaved = unsavedCount();
        return unsaved > 0 ? TEXT.saving(unsaved) : '';
    }

    function snapshot() {
        const s = session.getState();
        const wait = waitLabel();
        const waiting = busy || wait !== ''
            || ['starting', 'recovering', 'stopping', 'reconnecting'].includes(phase);
        return {
            phase,
            announcement: audioWarning || announcement,
            note: pendingNote || note || wait,
            waitLabel: wait,
            recognitionPending,
            waiting,
            dictationId,
            session: s,
            busy,
            actions: [],
        };
    }

    function state() {
        const snap = snapshot();
        snap.actions = liveViewActions(snap).map((action) => busy || switchingUser ? { ...action, disabled: true } : action);
        return snap;
    }

    function emit() {
        const snap = state();
        for (const fn of listeners) fn(snap);
    }

    function setPhase(next, text) {
        note = text || '';
        if (next !== phase) {
            phase = next;
            announcement = ANNOUNCEMENTS[next] || '';
        }
        emit();
    }

    function confirmStop(s) {
        holder = null;
        recognitionPending = 0;
        draftSession?.ended(s.sessionId);
        const saved = s.phrases.filter((p) => p.state === 'server_saved').length;
        setPhase('stopped', saved > 0 && !audioWarning ? TEXT.allSaved : '');
        if (!disposed && !switchingUser) opts.onStopConfirmed?.({ dictationId, sessionId: s.sessionId });
    }

    session.subscribe(() => { if (!disposed) emit(); });

    /** Map a failed answer to a phase. Conflict and permission end the holder role. */
    function failed(res, back) {
        if (res.outcome === 'conflict' || res.outcome === 'permission') {
            session.holderLost();
            setPhase('stale', res.outcome === 'permission' ? NOTES.denied : '');
        } else if (res.outcome === 'network') {
            setPhase('reconnecting', NOTES.retry);
        } else {
            setPhase(back, res.message || '');
        }
    }

    async function saveUnsaved() {
        for (const p of session.getState().phrases) {
            if (p.state === 'final_unsaved') await session.save(p.sequence);
        }
        if (lost && phase === 'live') setPhase('reconnecting', NOTES.retry);
        return state();
    }

    function releaseHolder(position) {
        captureModule.releaseLiveHolder(position, { client_id: clientId, generation: position.generation });
    }

    function adoptSession(autoContinue = false) {
        const pending = resumeSession(autoContinue);
        adopting = pending.catch(() => {});
        return pending;
    }

    async function resumeSession(autoContinue) {
        const position = draftSession?.position;
        if (draftSession && (!position || draftSession.uncertain)) return state();
        recovering = true;
        // The draft picker owns and releases a named draft's holder.
        const onHolder = captureModule && !draftSession ? (position) => {
            if (disposed) releaseHolder(position);
            else holder = position;
        } : undefined;
        const generation = holder?.generation ?? position?.generation ?? session.getState().generation;
        const snap = await session.resume(clientId, clientId ? generation : undefined, onHolder);
        recovering = false;
        if (disposed) return state();
        if (snap.recovery === 'failed') setPhase('reconnecting', captureModule ? NOTES.checkSaved : NOTES.recoveryFailed);
        else if (position && (snap.sessionId !== position.session_id || snap.generation !== position.generation
                || snap.status !== 'paused')) {
            session.holderLost();
            setPhase('stale');
        }
        else if (snap.status === 'stale') setPhase('stale', snap.message);
        else if (!(autoContinue && snap.status === 'paused')) {
            const next = captureModule && snap.status === 'live' ? 'error' : snap.status;
            setPhase(next, snap.phrases.some((p) => p.state === 'server_saved') ? NOTES.restored : '');
        }
        return state();
    }

    function closeCapture() {
        session.setPartial(null);
        capture?.close();
        capture = null;
        recognitionPending = 0;
    }

    async function transition(name) {
        const { sessionId } = session.getState();
        return client.request(`${LIVE}/sessions/${encodeURIComponent(sessionId)}/${name}`, {
            method: 'POST', idempotencyKey: newKey(), body: fence(),
        });
    }

    async function recoverCaptureFailure(message) {
        if (!session.getState().sessionId) return setPhase('error', message);
        // Closing capture can leave a saved phrase in flight. Resume from the durable server checkpoint.
        pendingNote = message;
        setPhase('recovering');
        await adoptSession();
        if (!disposed && phase === 'paused') setPhase('paused', message);
    }

    function captureFailed(code, audio) {
        closeCapture();
        if (disposed) return;
        if (code === 'POLICY_DENIED' || code === 'FORBIDDEN' || code === 'UNAUTHORIZED') {
            if (audio) audioWarning = unconfirmedAudio();
            holder = null;
            session.holderLost();
            setPhase('stale', NOTES.denied);
        } else if (audio) {
            interruptedAudio = audio;
            audioWarning = unconfirmedAudio();
            setPhase('reconnecting', NOTES.checkSaved);
        } else if (code === 'CAPABILITY_UNAVAILABLE' || code === 'microphone') {
            const message = code === 'microphone' ? microphoneNote() : NOTES.recognitionUnavailable;
            if (busy) captureFailureNote = message;
            else void exclusive(() => recoverCaptureFailure(message), message);
        } else {
            setPhase('reconnecting', NOTES.checkSaved);
        }
    }

    function newCapture(replay, onReplayDiscarded) {
        return captureModule.createLiveCapture({
            position: session.getState, clientId, replay, onReplayDiscarded,
            onPartial: session.setPartial, onFailure: captureFailed,
            onSaved(...saved) {
                // The hint to repeat a lost sentence stays until something new is safely stored.
                if (!replay) audioWarning = '';
                return session.acceptSaved(...saved);
            },
            canWrite: canWriteOuter,
            renew: async () => (await transition('continue')).data?.state === 'RECORDING',
            onPendingChange: (n) => {
                if (disposed) return;
                recognitionPending = n;
                emit();
            },
        });
    }

    async function prepareCapture() {
        if (!captureModule) return true;
        try {
            capture = newCapture();
            return await capture.prepare();
        } catch (error) {
            closeCapture();
            if (!disposed) setPhase(phase === 'starting' ? 'error' : 'paused', microphoneNote(error));
            return false;
        }
    }

    async function continueWithCapture() {
        const prepared = capture;
        const res = await transition('continue');
        if (disposed || capture !== prepared) return;
        if (res.outcome !== 'ok' || res.data?.state !== 'RECORDING') {
            closeCapture();
            failed(res, 'paused');
            return;
        }
        session.applyServerState(res.data);
        if (await prepared.start() && !disposed && capture === prepared) setPhase('live');
    }

    async function drainCapture() {
        if (!capture) return true;
        session.setPartial(null);
        const ok = await capture.drain();
        capture = null;
        recognitionPending = 0;
        return ok && !disposed;
    }

    async function pauseAfterDrain() {
        if (!await drainCapture()) return;
        const res = await transition('pause');
        if (disposed) return;
        if (res.outcome === 'ok' && res.data?.state === 'PAUSED') {
            session.applyServerState(res.data);
            setPhase('paused');
        } else failed(res, 'reconnecting');
    }

    async function replayInterruptedAudio() {
        const s = session.getState();
        const replay = interruptedAudio;
        if (!replay || disposed || s.recovery === 'failed') return;
        const sequence = replay.checkpoint + 1;
        // A lost reply may hide a committed turn. The socket uses this deterministic event id.
        if (replay.audio?.finishing && s.phrases.some((p) => p.state === 'server_saved'
                && p.sessionId === replay.sessionId && p.sequence === sequence && p.generation === replay.generation
                && p.eventId === `asr:${replay.generation}:${sequence}`)) {
            replay.audio = null;
            replay.checkpoint = sequence;
        }
        if (!replay.audio && !replay.queuedSpeech) {
            interruptedAudio = null;
            audioWarning = replay.truncated ? missingAudio() : '';
            return;
        }
        if (phase !== 'paused' || s.sessionId !== replay.sessionId || s.generation !== replay.generation
                || s.checkpoint !== replay.checkpoint || !canWriteOuter()) {
            interruptedAudio = null;
            audioWarning = s.recovery === 'denied' ? unconfirmedAudio() : missingAudio();
            return;
        }
        const res = await transition('continue');
        if (disposed) return;
        if (res.outcome === 'conflict' || res.outcome === 'permission') {
            interruptedAudio = null;
            failed(res, 'reconnecting');
            return;
        }
        if (res.outcome !== 'ok' || res.data?.state !== 'RECORDING' || res.data.session_id !== replay.sessionId
                || res.data.generation !== replay.generation || res.data.sequence !== replay.checkpoint) {
            setPhase('reconnecting', NOTES.checkSaved);
            return;
        }
        session.applyServerState(res.data);
        interruptedAudio = null;
        audioWarning = replay.truncated ? missingAudio() : '';
        capture = newCapture(replay, () => { audioWarning = missingAudio(); });
        await pauseAfterDrain();
    }

    async function exclusive(action, message = '') {
        if (disposed || busy) return state();
        busy = true;
        pendingNote = message;
        emit();
        try {
            await action();
            if (!disposed && captureFailureNote) await recoverCaptureFailure(captureFailureNote);
        } finally {
            captureFailureNote = '';
            busy = false;
            pendingNote = '';
            if (!disposed) emit();
        }
        return state();
    }

    const hasPartialOrStale = (s) => !!s.partial || s.phrases.some((p) => p.state === 'stale');
    const canStop = (s) => (phase === 'live' || phase === 'paused') && s.status !== 'stale';
    const hasDraft = () => {
        const s = session.getState();
        return pending > 0 || !!capture || s.hasUnsaved || hasPartialOrStale(s)
            || (!!s.sessionId && !['stopped', 'read_only'].includes(phase) && !canStop(s));
    };

    async function prepare(action) {
        if (disposed || switchingUser || pending || !['save', 'discard', 'leave'].includes(action)) return false;
        if (action === 'leave' && hasDraft()) return false;
        const snap = session.getState();
        if (action === 'save' && (phase === 'stale' || snap.status === 'stale'
            || (!capture && hasPartialOrStale(snap)))) return false;
        switchingUser = true;
        try {
            if (canStop(snap) && (action === 'save' || !hasDraft())) {
                if ((await controller.stop(true)).phase !== 'stopped') return false;
            } else if (action !== 'discard' && hasDraft()) {
                return false;
            }
            if (disposed) return false;
            // Discard never uploads local phrases; a session we cannot stop stays owned by this account.
            dispose(true);
            client.switchContext({ accountId: 'signed-out' });
            return true;
        } catch {
            return false;
        } finally {
            switchingUser = false;
        }
    }

    function dispose(forSwitch = false) {
        if (disposed) return;
        disposed = true;
        interruptedAudio = null;
        audioWarning = '';
        closeCapture();
        if (holder) releaseHolder(holder);
        holder = null;
        session.dispose(); // clears phrases, partial and session id from memory
        if (forSwitch) setPhase('idle');
        listeners.clear();
    }

    const controller = {
        getState: state,
        subscribe(fn) { listeners.add(fn); return () => listeners.delete(fn); },
        session,

        async restore() {
            if (disposed || recovering || phase !== 'idle') return state();
            if (draftSession && (!draftSession.position || draftSession.uncertain)) return state();
            setPhase('recovering');
            return adoptSession();
        },

        async adoptDraftBinding() {
            if (!draftSession?.position || draftSession.uncertain || disposed || recovering || busy) return state();
            setPhase('recovering');
            return adoptSession();
        },

        async start() {
            if (draftSession && ['idle', 'stopped', 'error', 'stale'].includes(phase)) {
                setPhase('starting');
                if (await draftSession.claim()) return adoptSession();
                if (!disposed) setPhase('error');
                return state();
            }
            if (phase !== 'idle' && phase !== 'stopped' && phase !== 'error') return state();
            if (captureModule) return exclusive(async () => {
                if (!canWriteOuter()) return setPhase('error', NOTES.denied);
                audioWarning = '';
                session.reset();
                holder = null;
                setPhase('starting');
                if (!await prepareCapture() || disposed || !capture) return;
                const res = await client.command({
                    command: 'start_live_session', request_id: newKey(), expected_revision: 0,
                    payload: { dictation_id: dictationId, profile_revision_id: DEFAULT_PROFILE_REVISION, capture_mime: 'audio/pcm' },
                }, commandOptions());
                if (disposed && res.outcome !== 'ok') return;
                if (res.outcome !== 'ok' && res.outcome !== 'conflict') {
                    closeCapture();
                    failed(res, 'error');
                    return;
                }
                const prepared = capture;
                const fresh = res.outcome === 'ok';
                if (!fresh) closeCapture();
                await adoptSession(fresh);
                if (!disposed && phase === 'starting' && fresh && capture && capture === prepared) await continueWithCapture();
                else closeCapture();
            });
            setPhase('starting');
            const res = await client.command({
                command: 'start_live_session', request_id: newKey(), expected_revision: 0,
                payload: { dictation_id: dictationId },
            }, { idempotencyKey: newKey() });
            if (disposed || res.outcome === 'cancelled') return state();
            // An open session of this holder (conflict) is adopted through the same resume call.
            if (res.outcome === 'ok' || res.outcome === 'conflict') return adoptSession();
            if (res.outcome === 'permission') setPhase('error', NOTES.denied);
            else setPhase('error', res.message || '');
            return state();
        },

        async pause() {
            if (phase !== 'live') return state();
            if (captureModule) return exclusive(pauseAfterDrain, 'Aufnahme angehalten. Der letzte Satz wird gespeichert.');
            const id = session.getState().sessionId;
            session.setPartial(null); // a partial is never durable and is dropped
            const res = await client.request(LIVE + '/sessions/' + encodeURIComponent(id) + '/pause', {
                method: 'POST', idempotencyKey: newKey(), body: fence(),
            });
            if (disposed || res.outcome === 'cancelled') return state();
            if (res.outcome === 'ok') {
                const data = res.data || {};
                // An answer that is still RECORDING did not pause.
                session.applyServerState(data.state === 'RECORDING' ? data : { ...data, state: 'PAUSED' });
                setPhase(session.getState().status === 'live' ? 'live' : 'paused');
            } else failed(res, 'live');
            return state();
        },

        async continueRecording() {
            if (phase !== 'paused' || draftSession?.uncertain) return state();
            if (captureModule) return exclusive(async () => {
                if (!canWriteOuter()) return captureFailed('POLICY_DENIED');
                if (await prepareCapture() && !disposed && capture) await continueWithCapture();
            }, 'Mikrofon und Verbindung werden vorbereitet.');
            const id = session.getState().sessionId;
            const res = await client.request(LIVE + '/sessions/' + encodeURIComponent(id) + '/continue', {
                method: 'POST', idempotencyKey: newKey(), body: fence(),
            });
            if (disposed || res.outcome === 'cancelled') return state();
            // Phase stays paused until this answer. PAUSED is not recording.
            if (res.outcome === 'ok') {
                const data = res.data || {};
                if (data.state === 'PAUSED') {
                    session.applyServerState(data);
                    setPhase('paused');
                } else if (data.state === 'RECORDING') {
                    session.applyServerState(data);
                    setPhase('live');
                }
            } else failed(res, 'paused');
            return state();
        },

        /** Stop needs every final phrase saved; otherwise the stop would drop text. */
        async stop(forSwitch = false) {
            if (disposed || stopPending || (phase !== 'live' && phase !== 'paused')) return state();
            if (captureModule) return exclusive(async () => {
                if (!await drainCapture()) return;
                const s = session.getState();
                setPhase('stopping');
                const res = await client.command({
                    command: 'stop_live_session', request_id: newKey(), expected_revision: s.revision,
                    payload: { session_id: s.sessionId, generation: s.generation, last_sequence: s.checkpoint },
                }, commandOptions());
                if (disposed) return;
                if (res.outcome === 'ok' && res.data?.status === 'committed') confirmStop(s);
                else if (res.outcome === 'conflict' || res.outcome === 'ok') setPhase('reconnecting', NOTES.stopFailed);
                else failed(res, 'reconnecting');
            }, 'Aufnahme angehalten. Der letzte Satz wird gespeichert.');
            stopPending = true;
            try {
                const back = phase;
                if (phase === 'paused') phase = 'live'; // saving needs the writable gate
                await saveUnsaved();
                if (disposed) return state();
                phase = back;
                const s = session.getState();
                if (s.hasUnsaved || s.status === 'stale' || (forSwitch && hasPartialOrStale(s))) {
                    // A conflict or a failed save keeps the phrase text and does not end the session.
                    if (s.status === 'stale') setPhase('stale', s.hasUnsaved ? NOTES.stopBlocked : NOTES.stopFailed);
                    else setPhase(lost ? 'reconnecting' : back, NOTES.stopBlocked);
                    return state();
                }
                if (!Number.isInteger(s.revision) || s.revision < 1) {
                    setPhase(back, NOTES.stopFailed);
                    return state();
                }
                setPhase('stopping');
                const res = await client.command({
                    command: 'stop_live_session', request_id: newKey(), expected_revision: s.revision,
                    payload: { session_id: s.sessionId, generation: s.generation, last_sequence: s.checkpoint },
                }, { idempotencyKey: newKey(), ...(draftSession ? { liveClientId: draftSession.tabId } : {}) });
                if (disposed || res.outcome === 'cancelled') return state();
                if (res.outcome === 'ok' && res.data?.status === 'committed') confirmStop(s);
                else if (res.outcome === 'conflict' || res.outcome === 'ok') setPhase(back, NOTES.stopFailed);
                else failed(res, back);
                return state();
            } finally {
                stopPending = false;
            }
        },

        /** Resume from the durable checkpoint, then retry the unsaved phrases of the adopted generation. */
        async reconnect() {
            if (draftSession && (!draftSession.position || draftSession.uncertain || phase === 'stale')) return state();
            if (disposed || recovering || !['reconnecting', 'stale', 'live', 'paused'].includes(phase)) return state();
            if (captureModule) return exclusive(async () => {
                capture?.interrupt?.();
                closeCapture();
                setPhase('reconnecting');
                await adoptSession();
                await replayInterruptedAudio();
            }, 'Der gespeicherte Stand wird geprüft.');
            setPhase('reconnecting');
            await adoptSession();
            if (disposed) return state();
            if (session.getState().hasUnsaved && (phase === 'live' || phase === 'paused')) {
                const back = phase;
                phase = 'live'; // save gate only; the view still shows the last emitted phase
                await saveUnsaved();
                if (!disposed && phase === 'live') setPhase(back);
            }
            return state();
        },

        /** The transport lost its connection. */
        markDisconnected() {
            if (captureModule) {
                if (capture?.interrupt) capture.interrupt();
                else if (capture) captureFailed('network');
                return;
            }
            if (phase === 'live' || phase === 'paused') setPhase('reconnecting', NOTES.retry);
        },

        /** Interim recognition text. It replaces the previous partial and is never announced. */
        partial(text) { return !captureModule && session.setPartial(text); },

        /** A final phrase from the engine: take the next sequence and save it. */
        async finalizePhrase(text, wire) {
            if (captureModule) return null;
            const p = session.finalize(text, wire);
            if (!p) return null;
            await session.save(p.sequence);
            if (lost && phase === 'live') setPhase('reconnecting', NOTES.retry);
            return p;
        },

        saveUnsaved,

        async prepareRelease({ allowUnconfirmed = false } = {}) {
            await adopting;
            if (disposed || switchingUser || busy || phase === 'starting' || phase === 'stopping') return false;
            if (phase === 'reconnecting' && !draftSession?.uncertain && (!allowUnconfirmed || capture)) return false;
            if (phase !== 'live') return true;
            await controller.pause();
            return phase === 'paused';
        },

        released() { setPhase('idle'); },

        dispose, hasDraft, prepare,
    };

    // Block new transport and UI mutations while stop/save is being confirmed.
    const active = (fn, fallback) => async (...args) => {
        if (disposed || switchingUser) return fallback();
        pending += 1;
        try { return await fn(...args); } finally { pending -= 1; }
    };
    return {
        ...controller,
        restore: active(controller.restore, state),
        start: active(controller.start, state), pause: active(controller.pause, state),
        continueRecording: active(controller.continueRecording, state),
        stop: active(() => controller.stop(), state), reconnect: active(controller.reconnect, state),
        saveUnsaved: active(saveUnsaved, state), finalizePhrase: active(controller.finalizePhrase, () => null),
        partial: (text) => !disposed && !switchingUser && controller.partial(text),
        markDisconnected: () => { if (!disposed && !switchingUser) controller.markDisconnected(); },
    };
}

const BODY_PROPS = {
    client: { type: Object, default: null },
    dictationId: { type: String, required: true },
    currentUser: { type: Object, default: null },
    vue: { type: Object, default: null },
    canWrite: { type: Function, default: null },
    onReady: { type: Function, default: null },
    captureModule: { type: Object, default: null },
    draftTitle: { type: String, default: '' },
    draftSession: { type: Object, default: null },
    draftBusy: Boolean,
    draftDirty: Boolean,
    draftText: { type: String, default: '' },
};

/** Inner body: one instance per dictation. */
const LiveBody = {
    name: 'ClinicLiveBody',
    props: BODY_PROPS,
    components: { LiveTransfer, ReadAloud },
    emits: ['correct', 'close'],
    setup(props, { emit }) {
        const V = props.vue || globalThis.Vue;
        if (!V) throw new Error('Vue is required to mount the live view');
        const registerSwitch = V.inject?.('clinicUserSwitch', null);
        let unregisterSwitch;
        const LiveHandoff = V.defineAsyncComponent?.(() => import('./live-handoff-ui.js').then((mod) => mod.LiveHandoff));
        const LiveFloatControl = V.defineAsyncComponent?.(() => import('./live-float-ui.js').then((mod) => mod.LiveFloatControl));
        const SessionVocabularyReview = V.defineAsyncComponent?.(() =>
            import('./vocabulary-review-ui.js').then((mod) => mod.SessionVocabularyReview));
        const client = props.client || createClinicApiClient();
        // The app passes its clinic client, which opts in to browser capture. A bare mount keeps the injected transport hooks.
        const captureEnabled = props.client?.supportsLiveCapture === true;
        const userId = props.currentUser?.id;
        const reviewOpen = V.shallowRef(false);
        const controls = V.shallowRef(null);
        let active = true;
        let loaded = props.captureModule;
        const pending = V.shallowRef(captureEnabled && !loaded);
        const captureModule = loaded || (captureEnabled ? {
            createLiveCapture: (options) => loaded.createLiveCapture(options),
            releaseLiveHolder: (...args) => loaded.releaseLiveHolder(...args),
        } : null);
        const loading = pending.value ? loadCapture().then((module) => {
            loaded = module;
            pending.value = false;
        }, () => {
            loaded = {
                createLiveCapture: () => ({ prepare() { throw new Error('capture_unavailable'); }, close() {} }),
                releaseLiveHolder() {},
            };
            pending.value = false;
        }) : null;
        const c = createLiveViewController({
            client,
            dictationId: props.dictationId,
            canWrite: props.canWrite || undefined,
            captureModule,
            draftSession: props.draftSession,
            onStopConfirmed: () => { if (userId != null && userId !== '') reviewOpen.value = true; },
        });
        const state = V.shallowRef(c.getState());
        const stop = c.subscribe((snap) => { state.value = snap; });
        const leave = () => {
            active = false;
            reviewOpen.value = false;
            unregisterSwitch?.();
            stop();
            c.dispose();
        };
        async function dismissReview() {
            reviewOpen.value = false;
            await V.nextTick();
            if (active) controls.value?.querySelector('button[data-action="start"]:enabled')?.focus();
        }
        V.onMounted?.(() => {
            unregisterSwitch = registerSwitch?.({
                hasDraft: c.hasDraft,
                prepare: async (action) => {
                    if (handoffLocked.value && !submitted.value) return false;
                    const prepared = await c.prepare(action);
                    if (prepared) reviewOpen.value = false;
                    return prepared;
                },
            });
            globalThis.addEventListener('pagehide', leave);
            globalThis.addEventListener('offline', c.markDisconnected);
            if (loading) void loading.then(() => c.restore());
            else void c.restore();
            if (props.onReady) props.onReady(c);
        });
        V.onBeforeUnmount?.(() => {
            globalThis.removeEventListener('pagehide', leave);
            globalThis.removeEventListener('offline', c.markDisconnected);
            leave();
        });
        const confirmed = V.computed(() => state.value.session.phrases.filter((p) => p.state === 'server_saved'));
        const local = V.computed(() => state.value.session.phrases.filter((p) => p.state !== 'server_saved'));
        const phraseCountLabel = V.computed(() => {
            if (state.value.phase === 'recovering') return TEXT.loadingPhrases;
            if (!confirmed.value.length) return TEXT.noneSaved;
            return TEXT.count(confirmed.value.length) + ' · ' + TEXT.saved;
        });
        const statusText = V.computed(() => state.value.waitLabel || state.value.announcement || '');
        const emptyHint = V.computed(() => {
            if (!props.draftSession && state.value.phase === 'idle') return TEXT.empty;
            return TEXT.noneSaved;
        });
        const handoffLocked = V.ref(false);
        const submitted = V.ref(false);
        const showHandoff = V.computed(() => userId != null && state.value.phase === 'stopped' && confirmed.value.length > 0
            && (!props.canWrite || props.canWrite()));
        const handoffReady = V.computed(() => showHandoff.value && !pending.value && !reviewOpen.value
            && !state.value.session.hasUnsaved && state.value.actions.every((action) => !action.disabled));
        function openCorrection() {
            if (handoffReady.value && !submitted.value && !handoffLocked.value) emit('correct', props.dictationId);
        }
        const cleared = V.ref(false);
        const restoreButton = V.ref(null);
        const workspaceTitle = V.ref(null);
        const transferSafe = V.computed(() => ['idle', 'stopped', 'read_only'].includes(state.value.phase)
            && !pending.value && !reviewOpen.value && !handoffLocked.value && !submitted.value
            && !props.draftBusy && !props.draftDirty
            && !state.value.session.hasUnsaved && !state.value.session.partial);
        let transferVersion = 0;
        V.watch([
            transferSafe, () => state.value.phase, () => state.value.session.sessionId,
            () => state.value.session.checkpoint, () => state.value.session.generation,
            () => props.draftText,
        ], () => { transferVersion += 1; }, { flush: 'sync' });
        const transferContext = () => active && transferSafe.value && !cleared.value ? transferVersion : null;
        function finishTransfer({ action, context }) {
            if (context === null || context !== transferContext()) return;
            transferVersion += 1;
            if (action === 'close') emit('close', props.dictationId);
            if (action === 'clear') {
                cleared.value = true;
                V.nextTick(() => restoreButton.value?.focus());
            }
        }
        function restoreWorkspace() {
            cleared.value = false;
            V.nextTick(() => workspaceTitle.value?.focus());
        }
        const controlsPinned = V.ref(false);
        async function toggleControlsPin(event) {
            const button = event.currentTarget;
            controlsPinned.value = !controlsPinned.value;
            if (controlsPinned.value) return;
            await V.nextTick();
            if (button === button.ownerDocument.activeElement) button.scrollIntoView({ block: 'nearest' });
        }
        const actions = V.computed(() => {
            const { actions, phase } = state.value;
            if (!props.draftSession) return actions;
            if (props.draftSession.uncertain && props.draftSession.position) return [];
            if (phase === 'stale' || (!props.draftSession.position && ['idle', 'stopped', 'error'].includes(phase))) {
                return [{ id: 'start', label: 'Zum Diktieren binden' }];
            }
            return actions;
        });
        return { c, state, actions, pending, confirmed, local, phraseCountLabel, statusText, emptyHint,
            controlsPinned, toggleControlsPin, handoffLocked, submitted, openCorrection,
            cleared, restoreButton, workspaceTitle, transferContext, finishTransfer, restoreWorkspace,
            showHandoff, handoffReady, FOCUS, DISABLED, box, TEXT, LIVE_ICON_KEYS,
            client, userId, controls, reviewOpen, dismissReview, SessionVocabularyReview, LiveHandoff, LiveFloatControl };
    },
    template: `
<section class="clinic-live-view v8-page" data-testid="clinic-live-view" aria-labelledby="clv-title" :data-phase="state.phase" style="width: 100%; max-width: 1440px; margin-inline: auto">
  <nav v-if="!draftTitle" class="breadcrumb" aria-label="Pfad"><span>Ploudrli</span><i data-clinic-icon="breadcrumb" aria-hidden="true"></i><span>{{ TEXT.eyebrow }}</span><i data-clinic-icon="breadcrumb" aria-hidden="true"></i><span aria-current="page">{{ TEXT.title }}</span></nav>
  <div v-if="!draftTitle" class="pagehead">
    <div>
      <h1 id="clv-title" style="${H1}">{{ TEXT.title }}</h1>
      <p class="subline">{{ TEXT.subline }}</p>
    </div>
    <div class="head-actions">
      <button v-if="!cleared && showHandoff && !submitted && !handoffLocked" type="button" class="button"
              style="min-height:48px" :disabled="!handoffReady" @click="openCorrection">Text korrigieren</button>
      <component :is="LiveHandoff" v-if="!cleared && (showHandoff || submitted)" :client="client" :dictation-id="state.dictationId"
        :ready="handoffReady" @lock="handoffLocked = $event" @submitted="submitted = true" />
    </div>
  </div>
  <div v-else class="pagehead" style="flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 12px">
    <h2 id="clv-title" tabindex="-1" style="overflow-wrap: anywhere; min-width: 0; margin: 0">{{ draftTitle }}</h2>
    <div class="actions">
      <slot name="draft-actions" />
      <button v-if="!cleared && showHandoff && !submitted && !handoffLocked" type="button" class="button"
              style="min-height:48px" :disabled="!handoffReady || draftBusy" @click="openCorrection">Text korrigieren</button>
      <component :is="LiveHandoff" v-if="!cleared && (showHandoff || submitted)" :client="client" :dictation-id="state.dictationId"
        :ready="handoffReady && !draftBusy" @lock="handoffLocked = $event" @submitted="submitted = true" />
    </div>
  </div>
  <LiveTransfer :client="client" :dictation-id="state.dictationId" :vue="vue"
    :transfer-context="transferContext" @confirmed="finishTransfer" />
  <section v-if="cleared" class="panel">
    <p role="status">Die Ansicht ist leer. Das gespeicherte Diktat bleibt erhalten.</p>
    <button ref="restoreButton" type="button" class="button" style="min-width:48px; min-height:48px"
      @click="restoreWorkspace">Diktat wieder anzeigen</button>
  </section>
  <section v-show="!cleared" class="editor-workspace" :aria-label="TEXT.transcript">
    <div class="editor-heading" style="flex-wrap: wrap; gap: 8px 16px">
      <div class="document-title" style="flex-wrap: wrap; gap: 4px 12px">
        <h2 ref="workspaceTitle" tabindex="-1" style="${H2}; margin: 0; white-space: normal">{{ TEXT.transcript }}</h2>
        <span v-if="!draftTitle" class="document-id" style="white-space: normal; overflow-wrap: anywhere">{{ TEXT.dictation }} {{ state.dictationId }}</span>
      </div>
      <span class="tag neutral dot" data-testid="live-phrase-count">{{ phraseCountLabel }}</span>
    </div>
    <slot name="binding" :phase="state.phase" :busy="state.busy" />
    <div class="recorder compact-recorder" data-testid="live-recorder"
         :class="{ recording: state.phase === 'live' && !state.actions[0]?.disabled }"
         :style="draftSession && controlsPinned ? { position: 'sticky', top: 0, zIndex: 2 } : null">
      <div ref="controls" class="recorder-controls" style="flex-wrap: wrap; gap: 8px" role="group" :aria-label="TEXT.controls" data-testid="live-controls">
        <span v-if="!submitted && state.phase === 'read_only'">Nur ansehen</span>
        <template v-for="a in submitted ? [] : actions" :key="a.id">
          <button type="button" class="button" style="min-width: 48px; min-height: 48px"
                  :class="{ primary: (a.id === 'start' && !showHandoff) || a.id === 'continueRecording' || a.id === 'reconnect' }"
                  :style="[FOCUS, (a.disabled || pending || handoffLocked || reviewOpen || draftBusy) ? DISABLED : null]"
                  :disabled="a.disabled || pending || handoffLocked || reviewOpen || draftBusy" :data-action="a.id" @click="c[a.id]()">
            <svg v-if="LIVE_ICON_KEYS[a.id]" width="19" height="19" :data-clinic-icon="LIVE_ICON_KEYS[a.id]" aria-hidden="true" focusable="false"></svg>
            {{ a.label }}
          </button>
        </template>
        <component :is="LiveFloatControl" v-if="LiveFloatControl" :controller="c" :client="client" :dictation-id="state.dictationId"
          :vue="vue" :draft-title="draftTitle" :draft-session="draftSession"
          :bound="!!draftSession?.position" :uncertain="!!draftSession?.uncertain"
          :has-draft-session="!!draftSession" :pending="pending" :handoff-locked="handoffLocked" :review-open="reviewOpen"
          :draft-busy="draftBusy" :submitted="submitted" />
        <button v-if="draftSession" type="button" class="button" data-testid="live-pin-controls"
                style="min-width: 48px; min-height: 48px" :style="FOCUS"
                :aria-pressed="controlsPinned" @click="toggleControlsPin">
          Bedienung anheften <span class="tag neutral" aria-hidden="true">{{ controlsPinned ? 'An' : 'Aus' }}</span>
        </button>
      </div>
      <div class="recorder-caption" data-testid="live-caption"
           :class="{ 'is-waiting': state.waiting }">
        <i v-if="state.waiting" class="cl-spin" data-clinic-icon="loading" aria-hidden="true"></i>
        <strong v-if="!statusText">{{ TEXT.ready }}</strong>
        <span role="status" aria-live="polite" data-testid="live-announcement">{{ statusText }}</span>
        <small v-if="state.note && state.note !== statusText" role="note" data-testid="live-note">{{ state.note }}</small>
      </div>
    </div>
    <slot name="draft-text" />
    <div class="writing-surface" :style="draftTitle ? null : 'min-height: clamp(360px, calc(100dvh - 370px), 760px)'">
      <div style="width: 100%; min-width: 0">
        <ol class="live-phrases" :aria-label="TEXT.phrases" aria-live="off" data-testid="live-phrases"
            style="list-style: none; margin: 0; display: grid; gap: 4px; font-size: 16px; line-height: 1.75; align-content: start"
            :style="confirmed.length ? { padding: '22px 28px' } : null">
          <li v-for="(p, index) in confirmed" :key="JSON.stringify([p.sessionId, p.eventId])" :data-state="p.state"
              style="display: grid; gap: 4px; padding: 8px 0; min-width: 0; border-bottom: 1px solid var(--v8-line-2)">
            <small class="tag neutral" style="justify-self: start; font-size: 12px">Satz {{ index + 1 }} · {{ p.view.label }}</small>
            <span style="white-space: pre-wrap; overflow-wrap: anywhere">{{ p.text }}</span>
            <audio v-if="p.audioUrl" controls preload="none" :src="p.audioUrl" :aria-label="'Originalaufnahme zu Satz ' + (index + 1)"
                   style="width: 100%; max-width: 300px; height: 54px; color-scheme: light dark"></audio>
          </li>
        </ol>
        <p v-if="!confirmed.length && !local.length && !state.session.partial && (draftSession || ['idle', 'read_only', 'stopped'].includes(state.phase))"
           role="note" class="hint live-empty-hint">{{ emptyHint }}</p>
        <section v-if="local.length || state.session.partial" aria-labelledby="clv-local" style="padding: 12px 28px">
          <h3 id="clv-local" style="${H2}">{{ TEXT.unsaved }}</h3>
          <ul style="list-style: none; margin: 0; padding: 0; overflow-wrap: anywhere">
            <li v-for="p in local" :key="JSON.stringify([p.sessionId, p.eventId])" :data-state="p.state">
              {{ p.text }} <small class="tag wait">{{ p.state === 'stale' ? 'Nicht mehr speicherbar' : p.view.label }}</small>
            </li>
            <li v-if="state.session.partial" data-state="partial"><em>{{ state.session.partial }}</em> <small class="tag neutral">{{ TEXT.partial }}</small></li>
          </ul>
        </section>
        <ReadAloud v-if="userId != null" :client="client" :dictation-id="dictationId"
          :checkpoint="state.session.checkpoint" />
      </div>
    </div>
    <div class="editor-status"><span data-testid="live-saved-count">{{ phraseCountLabel }}</span><span class="editor-status-right"><span>{{ statusText }}</span></span></div>
  </section>
  <component :is="SessionVocabularyReview" v-if="reviewOpen" :client="client" :user-id="userId" :vue="vue" skip-empty @close="dismissReview" />
</section>`,
};

/** Registered view. Re-keying the body on dictationId disposes the previous dictation's state. */
export const LiveView = {
    name: 'ClinicLiveView',
    components: { LiveBody },
    props: BODY_PROPS,
    setup(props) {
        const V = props.vue || globalThis.Vue;
        const visit = V.ref(0);
        const restore = (event) => { if (event.persisted) visit.value += 1; };
        V.onMounted(() => globalThis.addEventListener('pageshow', restore));
        V.onBeforeUnmount(() => globalThis.removeEventListener('pageshow', restore));
        return { visit };
    },
    emits: ['correct', 'close'],
    template: `<LiveBody :key="JSON.stringify([currentUser?.id, dictationId, visit])" :client="client" :dictation-id="dictationId" :current-user="currentUser"
      :vue="vue" :can-write="canWrite" :on-ready="onReady" :capture-module="captureModule" @correct="$emit('correct', $event)"
      :draft-title="draftTitle" :draft-session="draftSession" :draft-busy="draftBusy"
      :draft-dirty="draftDirty" :draft-text="draftText" @close="$emit('close', $event)">
      <template #binding="status"><slot name="binding" v-bind="status" /></template>
      <template #draft-actions><slot name="draft-actions" /></template>
      <template #draft-text><slot name="draft-text" /></template>
    </LiveBody>`,
};

export function registerLiveView(app) {
    app.component('clinic-live-view', LiveView);
    return app;
}
