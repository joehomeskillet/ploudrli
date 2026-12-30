import { acquireMicrophoneStream } from '../modules/composables/audio.js';
import { getUploadCsrfToken, getCsrfTokenFromMeta } from '../modules/csrf.js';

export const LIVE = '/api/clinic/v1/live';
export const sessionPath = (id) => `${LIVE}/sessions/${encodeURIComponent(id)}`;
const SAMPLE_RATE = 24000;
const FRAME_BYTES = 960;
const MIN_FRAMES = 5;
const MAX_FRAMES = 500;
// Hold at least 0.5 s of speech before the first byte reaches Speaches. Shorter remnants invent text.
const MIN_SPEECH_FRAMES = 25;
// «ready» names turn_timeout_seconds: the server answers each turn within that time, counted from
// before «ready». Waiting 5 s longer after «finish» lets the server's own error arrive first; the timer
// only fires when no answer at all arrives. A server without the field ends turns after 45 s.
// Measured on staging (2026-12-05, CPU): 17 to 19 s from «finish» to the saved phrase.
const LEGACY_TURN_SECONDS = 45;
const FINISH_GRACE_SECONDS = 5;
// The microphone keeps running while a phrase is recognised. The backlog covers the longest wait
// for an answer plus 10 s to open the next turn and 5 s reserve (45 s turns: 60 s, 2.9 MB).
const BACKLOG_EXTRA_SECONDS = 15;
const FRAMES_PER_SECOND = 50;
// Send the backlog no faster than the socket takes it. No progress for 10 s means the connection is dead.
const SOCKET_BYTES = 48000;
const STALL_MS = 10000;
const QUIET_FRAMES = 33;
const SPEECH_PEAK = 0.015;
const PROTOCOL = 'clinic-live-v1';

export function releaseLiveHolder(position, fence) {
    const token = getCsrfTokenFromMeta();
    if (!token) return;
    void fetch(sessionPath(position.sessionId) + '/pause', {
        method: 'POST', credentials: 'same-origin', cache: 'no-store', keepalive: true,
        headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': token },
        body: JSON.stringify({ ...fence, release: true }),
    }).catch(() => {});
}

export function createLiveCapture({ position, clientId, onPartial, onSaved, onFailure, canWrite, renew, onPendingChange,
    replay, onReplayDiscarded }) {
    let context, stream, source, node, turn;
    let closed = false;
    let draining = false;
    let queue = replay?.queue || [];
    let lead = replay?.audio?.lead || [];
    let held = replay?.audio?.held || [];
    // Keep sent PCM in this turn's buffer until the server answers. `frames` is the send cursor.
    let outbox = replay?.audio?.outbox || [];
    let speechHeld = replay?.audio?.speechHeld || 0;
    let frames = 0;
    let quiet = replay?.audio?.quiet || 0;
    let finishReplay = replay?.audio?.finishing || false;
    let missedSpeech = replay?.truncated || false;
    let opening;
    let readyWait;
    let started = false;
    let turnSeconds = LEGACY_TURN_SECONDS;
    let awaitingSave = 0;
    let lastPending = -1;

    function pendingRecognition() {
        let n = awaitingSave;
        if (draining && (queue.length || (turn && !turn.finishing && frames))) n += 1;
        return n;
    }

    function notifyPending() {
        const n = pendingRecognition();
        if (n === lastPending) return;
        lastPending = n;
        onPendingChange?.(n);
    }

    function silenceInput() {
        if (node) node.port.onmessage = null;
        source?.disconnect();
        node?.disconnect();
        for (const track of stream?.getTracks() || []) {
            track.onended = null;
            track.stop();
        }
        if (context && context.state !== 'closed') void context.close().catch(() => {});
        context = stream = source = node = null;
    }

    function endTurn(current, saved) {
        if (turn !== current) return;
        turn = null;
        clearTimeout(current.timer);
        clearTimeout(current.retry);
        current.socket.onopen = current.socket.onmessage = current.socket.onerror = current.socket.onclose = null;
        current.socket.close();
        if (current.finishing) awaitingSave = Math.max(0, awaitingSave - 1);
        current.done(saved);
        frames = quiet = speechHeld = 0;
        finishReplay = false;
        // Three separate arrays: a shared one would send leading silence through the outbox.
        lead = [];
        held = [];
        outbox = [];
        notifyPending();
    }

    function close() {
        closed = true;
        silenceInput();
        queue = [];
        lead = [];
        held = [];
        outbox = [];
        speechHeld = 0;
        awaitingSave = 0;
        if (turn) endTurn(turn, false);
        readyWait?.(false);
        notifyPending();
    }

    function armStreaming() {
        // At the frame limit only the silent pre-roll may give way.
        outbox = lead.concat(held).slice(-MAX_FRAMES);
        lead = [];
        held = [];
    }

    function dropShortTurn(current) {
        if (speechHeld) markReplayDiscarded();
        held = [];
        outbox = [];
        speechHeld = 0;
        lead = [];
        quiet = 0;
        endTurn(current, true);
    }

    function openNextTurn() {
        if (!closed && (!draining || queue.length || outbox.length || speechHeld)) opening = openTurn();
    }

    function markReplayDiscarded() {
        if (!onReplayDiscarded) return;
        missedSpeech = true;
        onReplayDiscarded();
    }

    function fail(code, overflow = false) {
        if (closed) return;
        const audio = outbox.length || speechHeld ? {
            outbox, lead, held, speechHeld, quiet, finishing: !!turn?.finishing || finishReplay,
        } : null;
        const queuedSpeech = queue.some(({ peak }) => peak >= SPEECH_PEAK);
        const { sessionId, generation, checkpoint } = position();
        const truncated = overflow || missedSpeech;
        const interrupted = audio || queuedSpeech || truncated ? {
            sessionId, generation, checkpoint, audio, queue, queuedSpeech, truncated,
        } : null;
        close();
        onFailure(code, interrupted);
    }

    async function prepare() {
        if (!globalThis.AudioContext || !globalThis.AudioWorkletNode || !navigator.mediaDevices?.getUserMedia) {
            throw new Error('capture_unavailable');
        }
        context = new AudioContext({ sampleRate: SAMPLE_RATE });
        const resumed = context.resume();
        void resumed.catch(() => {});
        const { stream: input } = await acquireMicrophoneStream(navigator.mediaDevices);
        if (closed) {
            input.getTracks().forEach((track) => track.stop());
            return false;
        }
        stream = input;
        for (const track of stream.getTracks()) track.onended = () => fail('microphone');
        const audio = context;
        await Promise.all([resumed, audio.audioWorklet.addModule(new URL('./live-capture-worklet.js', import.meta.url))]);
        if (closed) return false;
        if (audio.sampleRate !== SAMPLE_RATE) throw new Error('capture_unavailable');
        source = audio.createMediaStreamSource(stream);
        node = new AudioWorkletNode(audio, 'clinic-live-pcm', { channelCount: 1, channelCountMode: 'explicit', numberOfOutputs: 0 });
        node.port.onmessage = ({ data }) => {
            if (!started || draining || closed) return;
            if (!canWrite()) return fail('POLICY_DENIED');
            if (queue.length >= (turnSeconds + BACKLOG_EXTRA_SECONDS) * FRAMES_PER_SECOND) {
                return fail('network', data.peak >= SPEECH_PEAK);
            }
            queue.push(data);
            flush();
        };
        return true;
    }

    function finish(current) {
        while (frames < MIN_FRAMES) {
            const pcm = new ArrayBuffer(FRAME_BYTES);
            outbox.push(pcm);
            current.socket.send(pcm);
            frames += 1;
        }
        current.finishing = true;
        awaitingSave += 1;
        clearTimeout(current.timer);
        current.timer = setTimeout(() => fail('network'), (turnSeconds + FINISH_GRACE_SECONDS) * 1000);
        current.socket.send('finish');
        notifyPending();
    }

    function waitForSocket(current) {
        current.blockedSince ??= Date.now();
        if (Date.now() - current.blockedSince >= STALL_MS) return fail('network');
        current.retry ??= setTimeout(() => { current.retry = undefined; flush(); }, 50);
    }

    function flush() {
        const current = turn;
        if (!current?.ready || current.finishing) return;
        try {
            while ((frames < outbox.length || queue.length) && !current.finishing && turn === current) {
                if (current.socket.bufferedAmount > SOCKET_BYTES) {
                    // A due turn may finish once the outbox is out; queued frames go to the next turn.
                    if (current.due && frames === outbox.length) break;
                    return waitForSocket(current);
                }
                current.blockedSince = undefined;
                if (frames < outbox.length) {
                    current.socket.send(outbox[frames]);
                    frames += 1;
                    if (frames >= MAX_FRAMES || (frames === outbox.length && (finishReplay || quiet >= QUIET_FRAMES))) {
                        finish(current);
                    }
                    continue;
                }
                const { pcm, peak } = queue.shift();
                const voice = peak >= SPEECH_PEAK;
                if (!frames && !outbox.length) {
                    if (!held.length && !voice) {
                        lead.push(pcm);
                        if (lead.length > MIN_FRAMES) lead.shift();
                        continue;
                    }
                    held.push(pcm);
                    if (voice) speechHeld += 1;
                    quiet = voice ? 0 : quiet + 1;
                    if (speechHeld >= MIN_SPEECH_FRAMES) {
                        armStreaming();
                        continue;
                    }
                    if (quiet >= QUIET_FRAMES || held.length >= MAX_FRAMES) {
                        dropShortTurn(current);
                        openNextTurn();
                        return;
                    }
                    continue;
                }
                outbox.push(pcm);
                quiet = voice ? 0 : quiet + 1;
                current.socket.send(pcm);
                frames += 1;
                if (frames >= MAX_FRAMES || quiet >= QUIET_FRAMES) finish(current);
            }
            if (current.due && !current.finishing && turn === current) finish(current);
            if (draining && !current.finishing && turn === current) {
                if (!frames && !outbox.length && speechHeld >= MIN_SPEECH_FRAMES) armStreaming();
                if (frames < outbox.length) return flush();
                if (frames) finish(current);
                else dropShortTurn(current);
            }
        } catch {
            fail('network');
        }
    }

    async function openTurn() {
        let token;
        try { token = await getUploadCsrfToken(); }
        catch { fail('network'); return false; }
        if (closed) return false;
        if (!token) { fail('network'); return false; }
        const { sessionId, generation, checkpoint } = position();
        const url = new URL(sessionPath(sessionId) + '/stream', location.href);
        url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
        let socket;
        try { socket = new WebSocket(url, [PROTOCOL, token]); }
        catch { fail('network'); return false; }
        let done;
        const complete = new Promise((resolve) => { done = resolve; });
        const current = turn = { socket, done, complete, ready: false, finishing: false };
        current.timer = setTimeout(() => fail('network'), 10000);
        socket.onopen = () => {
            if (socket.protocol !== PROTOCOL || !canWrite()) return fail('POLICY_DENIED');
            try { socket.send(JSON.stringify({ client_id: clientId, generation, after_sequence: checkpoint })); }
            catch { fail('network'); }
        };
        socket.onerror = socket.onclose = () => fail('network');
        socket.onmessage = ({ data }) => {
            if (turn !== current || closed) return;
            if (!canWrite()) return fail('POLICY_DENIED');
            let event;
            try { event = JSON.parse(data); }
            catch { return fail('network'); }
            if (!event || event.session_id !== sessionId) return;
            if (event.status === 'error' && event.generation === generation && event.sequence === checkpoint + 1) return fail(event.code);
            if (event.generation !== generation || event.sequence !== checkpoint + 1) return;
            if (!current.ready && event.status === 'ready') {
                const seconds = event.turn_timeout_seconds ?? LEGACY_TURN_SECONDS;
                if (event.sample_rate !== SAMPLE_RATE || event.max_frame_bytes < FRAME_BYTES
                    || event.max_audio_seconds < MAX_FRAMES / 50
                    || !Number.isInteger(seconds) || seconds <= 0) return fail('network');
                turnSeconds = seconds;
                current.ready = true;
                clearTimeout(current.timer);
                current.timer = setTimeout(() => {
                    if (frames || outbox.length) {
                        current.due = true;
                        flush();
                        return;
                    }
                    dropShortTurn(current);
                    opening = (async () => {
                        try {
                            if (!await renew()) return fail('network');
                            openNextTurn();
                        } catch { fail('network'); }
                    })();
                }, 20000);
                readyWait?.(true);
                flush();
            } else if (current.ready && event.status === 'partial' && typeof event.text === 'string') {
                if (!draining) onPartial(event.text);
            } else if (current.finishing && event.status === 'server_saved') {
                if (!onSaved(event)) return fail('network');
                endTurn(current, true);
                openNextTurn();
            } else if (current.finishing && event.status === 'discarded') {
                markReplayDiscarded();
                endTurn(current, true);
                openNextTurn();
            }
        };
        return true;
    }

    return {
        prepare,
        async start() {
            const ready = new Promise((resolve) => { readyWait = resolve; });
            opening = openTurn();
            if (!await ready || closed) return false;
            readyWait = null;
            try { source.connect(node); }
            catch { fail('microphone'); return false; }
            started = true;
            return true;
        },
        async drain() {
            draining = true;
            silenceInput();
            if (!opening) openNextTurn();
            notifyPending();
            while (!closed) {
                await opening;
                if (!turn) break;
                const current = turn;
                flush();
                if (!await current.complete) return false;
            }
            if (closed) return false;
            close();
            return true;
        },
        pendingRecognition,
        interrupt: () => fail('network'),
        close,
    };
}
