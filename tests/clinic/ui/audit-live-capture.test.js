import { afterEach, describe, expect, it, vi } from 'vitest';
import { createLiveViewController } from '../../../static/js/clinic/compose-live.js';
import * as captureModule from '../../../static/js/clinic/live-capture-ui.js';

const position = (state, sequence = 0) => ({ state, session_id: 's1', generation: 1, sequence });
const event = (status, sequence = 1, extra = {}) => ({ status, session_id: 's1', generation: 1, sequence, ...extra });
const ok = (data) => ({ outcome: 'ok', data });

function harness() {
    const sockets = [];
    const track = { stop: vi.fn() };
    const stream = { getTracks: () => [track] };
    const microphone = vi.fn(async () => stream);
    const source = { connect: vi.fn(), disconnect: vi.fn() };
    let port;
    vi.stubGlobal('navigator', { mediaDevices: { getUserMedia: microphone } });
    vi.stubGlobal('location', { href: 'https://example.test/#/live' });
    vi.stubGlobal('document', { querySelector: () => ({ getAttribute: () => 'token', setAttribute() {} }) });
    vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => ({ csrf_token: 'token' }) })));
    vi.stubGlobal('AudioContext', class {
        state = 'running';
        sampleRate = 24000;
        audioWorklet = { addModule: async () => {} };
        resume = async () => {};
        close = async () => {};
        createMediaStreamSource = () => source;
    });
    vi.stubGlobal('AudioWorkletNode', class {
        constructor() { this.port = port = {}; }
        disconnect() {}
    });
    vi.stubGlobal('WebSocket', class {
        protocol = 'clinic-live-v1';
        bufferedAmount = 0;
        send = vi.fn();
        close = vi.fn();
        constructor(url, protocols) {
            this.url = url.href;
            this.protocols = protocols;
            sockets.push(this);
        }
        receive(payload) { this.onmessage?.({ data: JSON.stringify(payload) }); }
    });
    let sequence = 0;
    let key = 0;
    const command = vi.fn(async () => ok({ status: 'committed', revision: 1 }));
    const onStopConfirmed = vi.fn();
    const request = vi.fn(async (path) => ok(position(path.endsWith('/continue') ? 'RECORDING' : 'PAUSED', sequence)));
    const c = createLiveViewController({ client: { request, command }, dictationId: 'd1', captureModule, onStopConfirmed, newKey: () => `key-${++key}` });
    const ready = async (index, extra = {}, nextSequence = index + 1) => {
        await vi.waitFor(() => expect(sockets[index]).toBeDefined());
        const socket = sockets[index];
        socket.onopen();
        socket.receive(event('ready', nextSequence, { sample_rate: 24000, max_frame_bytes: 4800, max_audio_seconds: 30, ...extra }));
        return socket;
    };
    return {
        c, command, request, track, microphone, sockets, ready, onStopConfirmed,
        frame(peak, pcm = new ArrayBuffer(960)) { port.onmessage?.({ data: { pcm, peak } }); },
        save(socket, n) {
            sequence = n;
            socket.receive(event('server_saved', n, { text: `Testsatz ${n}`, event_id: `ev${n}`, phrase_id: `p${n}` }));
        },
    };
}

afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); });

describe('browser live capture', () => {
    it('prompts once, gates audio on ready, displays partials and durable finals before stop, and drains to the stop revision', async () => {
        const h = harness();
        const start = h.c.start();
        await h.c.start();
        expect(h.microphone).toHaveBeenCalledTimes(1);
        await vi.waitFor(() => expect(h.sockets).toHaveLength(1));
        expect(h.c.getState().phase).not.toBe('live');
        const first = await h.ready(0);
        await start;
        expect(h.command.mock.calls[0][0].payload).toMatchObject({ dictation_id: 'd1', capture_mime: 'audio/pcm' });
        expect(h.command.mock.calls[0][1].liveClientId).toBe('key-1');
        expect(h.request.mock.calls[0][1].body).toEqual({ after_sequence: 0, client_id: 'key-1', generation: 1 });
        expect(first.url).toBe('wss://example.test/api/clinic/v1/live/sessions/s1/stream');
        expect(first.protocols).toEqual(['clinic-live-v1', 'token']);
        expect(JSON.parse(first.send.mock.calls[0][0])).toEqual({ client_id: 'key-1', generation: 1, after_sequence: 0 });
        expect(h.c.getState().phase).toBe('live');
        for (let i = 0; i < 25; i += 1) h.frame(0.1);
        first.receive(event('partial', 1, { text: 'Vorher' }));
        first.receive(event('partial', 1, { text: 'Vorläufig' }));
        first.receive(event('partial', 1, { text: 'Fremd', generation: 2 }));
        expect(h.c.getState().session.partial).toBe('Vorläufig');
        for (let i = 0; i < 33; i += 1) h.frame(0);
        expect(first.send.mock.lastCall[0]).toBe('finish');
        expect(h.c.getState().waitLabel).toBe('1 Satz wird noch erkannt …');
        expect(h.c.getState().waiting).toBe(true);
        expect(h.c.getState().announcement).toBe('Live-Diktat läuft.');
        h.save(first, 1);
        expect(h.c.getState().waitLabel).toBe('');
        expect(h.c.getState().session).toMatchObject({ partial: null, checkpoint: 1, phrases: [{ text: 'Testsatz 1', state: 'server_saved' }] });
        const second = await h.ready(1);
        first.receive(event('partial', 1, { text: 'Verspätet' }));
        for (let i = 0; i < 25; i += 1) h.frame(0.1);
        const stop = h.c.stop();
        expect(h.track.stop).toHaveBeenCalledOnce();
        await vi.waitFor(() => expect(second.send.mock.lastCall[0]).toBe('finish'));
        expect(h.c.getState().waitLabel).toMatch(/Satz wird noch erkannt/);
        expect(h.c.getState().waiting).toBe(true);
        expect(h.command).toHaveBeenCalledTimes(1);
        expect(h.onStopConfirmed).not.toHaveBeenCalled();
        h.save(second, 2);
        const stopped = await stop;
        expect(stopped.phase).toBe('stopped');
        expect(stopped.note).toBe('Alle Sätze sind gespeichert.');
        expect(stopped.waitLabel).toBe('');
        expect(h.onStopConfirmed.mock.calls).toEqual([[{ dictationId: 'd1', sessionId: 's1' }]]);
        expect(h.command.mock.lastCall[0]).toMatchObject({ expected_revision: 3, payload: { last_sequence: 2 } });
        expect(h.request.mock.calls.some(([path]) => path.endsWith('/phrases'))).toBe(false);
        expect(first.close).toHaveBeenCalledOnce();
        expect(second.close).toHaveBeenCalledOnce();
        h.c.dispose();
    });

    it('never leaves the wait label hanging after a socket error or an abandoned stop', async () => {
        const h = harness();
        const start = h.c.start();
        const first = await h.ready(0);
        await start;
        // A real sentence (as in the first test): since NS-01 a single short frame is a remnant the speech gate drops.
        for (let i = 0; i < 25; i += 1) h.frame(0.1);
        for (let i = 0; i < 33; i += 1) h.frame(0);
        expect(h.c.getState().waitLabel).toBe('1 Satz wird noch erkannt …');
        first.onerror();
        const failed = h.c.getState();
        expect(failed.waitLabel).toBe('');
        expect(failed.recognitionPending).toBe(0);
        expect(failed.note).not.toBe('Alle Sätze sind gespeichert.');
        expect(failed.phase).not.toBe('stopped');
        h.c.dispose();
    });

    it('pauses, requests fresh capture on continue, and closes and releases on leaving', async () => {
        const h = harness();
        const start = h.c.start();
        const first = await h.ready(0);
        await start;
        expect((await h.c.pause()).phase).toBe('paused');
        expect(first.close).toHaveBeenCalledOnce();
        const resume = h.c.continueRecording();
        await vi.waitFor(() => expect(h.sockets).toHaveLength(2));
        const next = h.sockets[1];
        next.onopen();
        next.receive(event('ready', 1, { sample_rate: 24000, max_frame_bytes: 4800, max_audio_seconds: 30 }));
        expect((await resume).phase).toBe('live');
        h.c.dispose();
        expect(h.track.stop).toHaveBeenCalledTimes(2);
        expect(next.close).toHaveBeenCalledOnce();
        expect(h.c.getState().session.sessionId).toBeNull();
        expect(fetch.mock.lastCall).toMatchObject(['/api/clinic/v1/live/sessions/s1/pause', { keepalive: true }]);
        expect(JSON.parse(fetch.mock.lastCall[1].body)).toEqual({ client_id: 'key-1', generation: 1, release: true });
    });

    it.each(['NotAllowedError', 'NotFoundError'])('does not start a server session on %s', async (name) => {
        const h = harness();
        h.microphone.mockRejectedValueOnce(Object.assign(new Error(), { name }));
        expect((await h.c.start()).phase).toBe('error');
        expect(h.command).not.toHaveBeenCalled();
        expect(h.sockets).toHaveLength(0);
        h.c.dispose();
    });

    it('stops a late microphone stream after disposal', async () => {
        const h = harness();
        let release;
        h.microphone.mockImplementationOnce(() => new Promise((resolve) => { release = resolve; }));
        const start = h.c.start();
        h.c.dispose();
        release({ getTracks: () => [h.track] });
        await start;
        expect(h.track.stop).toHaveBeenCalledOnce();
        expect(h.command).not.toHaveBeenCalled();
    });

    it('releases the current holder when history recovery is still pending on leave', async () => {
        const h = harness();
        const cursor = { session_id: 's1', after_sequence: 1 };
        let respond;
        h.request.mockResolvedValueOnce(ok({ ...position('PAUSED', 2), generation: 3, next_cursor: cursor }))
            .mockImplementationOnce(() => new Promise((resolve) => { respond = resolve; }));
        const restore = h.c.restore();
        await vi.waitFor(() => expect(respond).toBeTypeOf('function'));
        expect(h.request.mock.lastCall[1].body).toEqual({ cursor });

        h.c.dispose();
        expect(fetch).toHaveBeenCalledOnce();
        expect(fetch).toHaveBeenCalledWith('/api/clinic/v1/live/sessions/s1/pause', expect.objectContaining({
            keepalive: true, body: JSON.stringify({ client_id: 'key-1', generation: 3, release: true }),
        }));
        respond(ok(position('PAUSED', 2)));
        expect((await restore).session.sessionId).toBeNull();
        expect(h.onStopConfirmed).not.toHaveBeenCalled();
    });

    it('does not open transport unless continue explicitly reports recording', async () => {
        const h = harness();
        h.request.mockResolvedValueOnce(ok(position('PAUSED'))).mockResolvedValueOnce(ok({}));
        expect((await h.c.start()).phase).toBe('paused');
        expect(h.track.stop).toHaveBeenCalledOnce();
        expect(h.sockets).toHaveLength(0);
        h.c.dispose();
    });

    it('recovers the text of a receipt lost on the wire without reopening the microphone', async () => {
        const h = harness();
        const start = h.c.start();
        const socket = await h.ready(0);
        await start;
        socket.receive(event('partial', 1, { text: 'Vorläufig' }));
        socket.onclose();
        expect(h.c.getState()).toMatchObject({ phase: 'reconnecting', session: { partial: null, checkpoint: 0 } });
        h.request.mockResolvedValueOnce(ok({ ...position('PAUSED', 1), events: [
            event('server_saved', 1, { text: 'Gesicherter Text', event_id: 'e1', phrase_id: 'p1' }),
        ] }));
        expect(await h.c.reconnect()).toMatchObject({ phase: 'paused', session: { checkpoint: 1,
            phrases: [{ text: 'Gesicherter Text', state: 'server_saved' }] } });
        expect(h.track.stop).toHaveBeenCalledOnce();
        expect(h.microphone).toHaveBeenCalledOnce();
        h.c.dispose();
    });

    it.each(['socket close', 'offline', 'server error'])('replays the unfinished turn and unsent frames after %s', async (failure) => {
        const h = harness();
        const start = h.c.start();
        const first = await h.ready(0);
        await start;
        const audio = Array.from({ length: 30 }, (_, index) => new Uint8Array(960).fill(index + 1).buffer);
        const messages = (socket) => socket.send.mock.calls.map(([value]) => typeof value === 'string' ? value : new Uint8Array(value)[0]);
        for (const pcm of audio.slice(0, 25)) h.frame(0.1, pcm);
        first.bufferedAmount = 96000;
        for (const pcm of audio.slice(25)) h.frame(0.1, pcm);
        expect(messages(first).slice(1)).toEqual(audio.slice(0, 25).map((pcm) => new Uint8Array(pcm)[0]));
        if (failure === 'offline') h.c.markDisconnected();
        else if (failure === 'server error') first.receive(event('error', 1, { code: 'DEPENDENCY_UNAVAILABLE' }));
        else first.onclose();

        const reconnect = h.c.reconnect();
        const replay = await h.ready(1, {}, 1);
        expect(messages(replay)).toEqual([
            first.send.mock.calls[0][0], ...audio.map((pcm) => new Uint8Array(pcm)[0]), 'finish',
        ]);
        h.save(replay, 1);
        expect(await reconnect).toMatchObject({ phase: 'paused', session: { checkpoint: 1,
            phrases: [{ text: 'Testsatz 1', state: 'server_saved' }] } });
        expect(h.microphone).toHaveBeenCalledOnce();
        h.c.dispose();
    });

    it('asks the speaker to repeat the missing sentence when reconnect still fails', async () => {
        const h = harness();
        const start = h.c.start();
        const socket = await h.ready(0);
        await start;
        for (let i = 0; i < 25; i += 1) h.frame(0.1);
        socket.onerror();
        h.request.mockResolvedValueOnce({ outcome: 'network' });

        expect(await h.c.reconnect()).toMatchObject({ phase: 'reconnecting', announcement: expect.stringMatching(/diktieren Sie ihn erneut/) });
        expect(h.sockets).toHaveLength(1);
        h.c.dispose();
    });

    it.each([false, true])('adopts a lost receipt before replaying queued speech (queued: %s)', async (queued) => {
        const h = harness();
        const start = h.c.start();
        const first = await h.ready(0);
        await start;
        for (let i = 0; i < 25; i += 1) h.frame(0.1);
        for (let i = 0; i < 33; i += 1) h.frame(0);
        expect(first.send.mock.lastCall[0]).toBe('finish');
        const nextPcm = new Uint8Array(960).fill(9).buffer;
        if (queued) for (let i = 0; i < 25; i += 1) h.frame(0.1, nextPcm);
        first.onclose();
        h.request.mockResolvedValueOnce(ok({ ...position('PAUSED', 1), events: [
            event('server_saved', 1, { text: 'Bereits gespeichert', event_id: 'asr:1:1', phrase_id: 'p1' }),
        ] }));
        const reconnect = h.c.reconnect();
        if (queued) {
            h.request.mockResolvedValueOnce(ok(position('RECORDING', 1)));
            const replay = await h.ready(1);
            expect(JSON.parse(replay.send.mock.calls[0][0]).after_sequence).toBe(1);
            expect(replay.send.mock.calls.slice(1, -1)).toHaveLength(25);
            expect(replay.send.mock.calls.slice(1, -1).every(([pcm]) => pcm === nextPcm)).toBe(true);
            expect(replay.send.mock.lastCall[0]).toBe('finish');
            h.save(replay, 2);
        }
        const state = await reconnect;
        expect(state.phase).toBe('paused');
        expect(state.session.phrases.map(({ sequence }) => sequence)).toEqual(queued ? [1, 2] : [1]);
        expect(h.sockets).toHaveLength(queued ? 2 : 1);
        expect(h.microphone).toHaveBeenCalledOnce();
        h.c.dispose();
    });

    it('does not replay speech under a different holder generation', async () => {
        const h = harness();
        const start = h.c.start();
        const first = await h.ready(0);
        await start;
        for (let i = 0; i < 25; i += 1) h.frame(0.1);
        first.onclose();
        h.request.mockResolvedValueOnce(ok({ ...position('PAUSED'), generation: 2 }));

        expect(await h.c.reconnect()).toMatchObject({ phase: 'paused', announcement: expect.stringMatching(/fehlende Stelle erneut/) });
        expect(h.sockets).toHaveLength(1);
        h.c.dispose();
    });

    it('keeps the hint about a lost sentence after resuming until a new sentence is saved', async () => {
        const h = harness();
        const start = h.c.start();
        const first = await h.ready(0);
        await start;
        for (let i = 0; i < 25; i += 1) h.frame(0.1);
        first.onclose();
        h.request.mockImplementation(async (path) => ok({ ...position(path.endsWith('/continue') ? 'RECORDING' : 'PAUSED'), generation: 2 }));
        await h.c.reconnect();
        const resume = h.c.continueRecording();
        const second = await h.ready(1, { generation: 2 }, 1);
        await resume;

        expect(h.c.getState()).toMatchObject({ phase: 'live', announcement: expect.stringMatching(/fehlende Stelle erneut/) });
        for (let i = 0; i < 25; i += 1) h.frame(0.1);
        for (let i = 0; i < 33; i += 1) h.frame(0);
        second.receive(event('server_saved', 1, { generation: 2, text: 'Nachdiktiert', event_id: 'asr:2:1', phrase_id: 'p1' }));
        expect(h.c.getState().announcement).toBe('Live-Diktat läuft.');
        h.c.dispose();
    });

    it('stops on holder loss without accepting late events', async () => {
        const h = harness();
        const start = h.c.start();
        const socket = await h.ready(0);
        await start;
        socket.receive(event('partial', 1, { text: 'Vorläufig' }));
        socket.receive(event('error', 1, { code: 'POLICY_DENIED' }));
        expect(h.c.getState()).toMatchObject({ phase: 'stale', session: { partial: null, checkpoint: 0 } });
        expect(h.track.stop).toHaveBeenCalledOnce();
        expect(socket.close).toHaveBeenCalledOnce();
        h.c.dispose();
    });

    // Staging 2026-12-05: a saved phrase arrived 17 to 19 s after «finish»; the server gives up after 45 s
    // unless «ready» names another turn time.
    async function finishedTurn(extra = {}) {
        vi.useFakeTimers();
        const h = harness();
        const start = h.c.start();
        const first = await h.ready(0, extra);
        await start;
        for (let i = 0; i < 25; i += 1) h.frame(0.1);
        for (let i = 0; i < 33; i += 1) h.frame(0);
        expect(first.send.mock.lastCall[0]).toBe('finish');
        return { h, first };
    }

    it('keeps the microphone while recognition is slow and sends the backlog as the socket takes it', async () => {
        const { h, first } = await finishedTurn();
        for (let i = 0; i < 950; i += 1) h.frame(0.1);
        await vi.advanceTimersByTimeAsync(19000);
        expect(h.c.getState().phase).toBe('live');
        h.save(first, 1);
        await vi.waitFor(() => expect(h.sockets[1]).toBeDefined());
        h.sockets[1].bufferedAmount = 48001;
        const second = await h.ready(1);
        second.send.mockClear();
        h.frame(0.1);
        await vi.advanceTimersByTimeAsync(5000);
        expect(second.send).not.toHaveBeenCalled();
        second.bufferedAmount = 0;
        await vi.advanceTimersByTimeAsync(100);
        const sent = second.send.mock.calls.map(([data]) => data);
        expect(sent.at(-1)).toBe('finish');
        expect(sent.slice(0, -1).map((data) => data.byteLength)).toEqual(Array(500).fill(960));
        expect(h.c.getState().phase).toBe('live');
        h.c.dispose();
    });

    it('still reports a missing answer, 50 s after finish', async () => {
        const { h, first } = await finishedTurn();
        await vi.advanceTimersByTimeAsync(49999);
        expect(h.c.getState().phase).toBe('live');
        await vi.advanceTimersByTimeAsync(1);
        expect(h.c.getState().phase).toBe('reconnecting');
        expect(first.close).toHaveBeenCalledOnce();
        expect(h.track.stop).toHaveBeenCalledOnce();
        h.c.dispose();
    });

    it('still fails when the backlog exceeds 60 s', async () => {
        const { h } = await finishedTurn();
        for (let i = 0; i < 3000; i += 1) h.frame(0.1);
        expect(h.c.getState().phase).toBe('live');
        h.frame(0.1);
        expect(h.c.getState().phase).toBe('reconnecting');
        h.c.dispose();
    });

    it('waits for the turn time named in ready plus 5 s, so the server error arrives first', async () => {
        const { h, first } = await finishedTurn({ turn_timeout_seconds: 55 });
        await vi.advanceTimersByTimeAsync(59999);
        expect(h.c.getState().phase).toBe('live');
        await vi.advanceTimersByTimeAsync(1);
        expect(h.c.getState().phase).toBe('reconnecting');
        expect(first.close).toHaveBeenCalledOnce();
        h.c.dispose();
    });

    it('accepts a phrase saved at the end of the named turn time', async () => {
        const { h, first } = await finishedTurn({ turn_timeout_seconds: 55 });
        await vi.advanceTimersByTimeAsync(55000);
        h.save(first, 1);
        expect(h.c.getState()).toMatchObject({ phase: 'live', session: { checkpoint: 1 } });
        h.c.dispose();
    });

    it('keeps a backlog of the named turn time plus 15 s', async () => {
        const { h } = await finishedTurn({ turn_timeout_seconds: 55 });
        for (let i = 0; i < 3500; i += 1) h.frame(0.1);
        expect(h.c.getState().phase).toBe('live');
        h.frame(0.1);
        expect(h.c.getState().phase).toBe('reconnecting');
        h.c.dispose();
    });

    it.each([0, -5, 1.5, '90'])('does not start with a turn time of %s', async (value) => {
        const h = harness();
        const start = h.c.start();
        const socket = await h.ready(0, { turn_timeout_seconds: value });
        await start;
        expect(h.c.getState().phase).not.toBe('live');
        expect(socket.close).toHaveBeenCalledOnce();
        h.c.dispose();
    });

    it('still fails when the socket takes nothing for 10 s', async () => {
        vi.useFakeTimers();
        const h = harness();
        const start = h.c.start();
        const socket = await h.ready(0);
        await start;
        for (let i = 0; i < 25; i += 1) h.frame(0.1);
        socket.bufferedAmount = 48001;
        h.frame(0.1);
        await vi.advanceTimersByTimeAsync(9900);
        expect(h.c.getState().phase).toBe('live');
        await vi.advanceTimersByTimeAsync(200);
        expect(h.c.getState().phase).toBe('reconnecting');
        expect(socket.close).toHaveBeenCalledOnce();
        h.c.dispose();
    });

    const audioSent = (socket) => socket.send.mock.calls.filter(([data]) => data?.byteLength === 960).length;

    it('holds back finish at the 20 s turn limit until the whole outbox is sent', async () => {
        vi.useFakeTimers();
        const h = harness();
        const start = h.c.start();
        const socket = await h.ready(0);
        await start;
        socket.send = vi.fn(() => { if (audioSent(socket) >= 10) socket.bufferedAmount = 48001; });
        await vi.advanceTimersByTimeAsync(19000);
        for (let i = 0; i < 25; i += 1) h.frame(0.1);
        await vi.advanceTimersByTimeAsync(1000);
        expect(socket.send).not.toHaveBeenCalledWith('finish');
        socket.send.mockImplementation(() => {});
        socket.bufferedAmount = 0;
        await vi.advanceTimersByTimeAsync(100);
        expect(socket.send.mock.lastCall[0]).toBe('finish');
        expect(audioSent(socket)).toBe(25);
        h.c.dispose();
    });

    it('drops silent pre-roll, never speech, when a turn starts at the frame limit', async () => {
        const h = harness();
        const start = h.c.start();
        const socket = await h.ready(0);
        await start;
        socket.send.mockClear();
        for (let i = 0; i < 5; i += 1) h.frame(0);
        // 25 voiced frames, the last one as held frame 497: pre-roll plus speech exceeds 500.
        const voiced = new Set([...Array(16).keys()].map((n) => n * 21));
        for (let n = 1; n <= 8; n += 1) voiced.add(315 + n * 20);
        const last = new ArrayBuffer(960);
        for (let i = 0; i < 496; i += 1) h.frame(voiced.has(i) ? 0.1 : 0);
        h.frame(0.1, last);
        const sent = socket.send.mock.calls.map(([data]) => data);
        expect(sent.at(-1)).toBe('finish');
        expect(audioSent(socket)).toBe(500);
        expect(sent).toContain(last);
        h.c.dispose();
    });

    it('keeps the speech gate closed on the turn after a saved phrase', async () => {
        const { h, first } = await finishedTurn();
        h.save(first, 1);
        const second = await h.ready(1);
        second.send.mockClear();
        for (let i = 0; i < 40; i += 1) h.frame(0);
        for (let i = 0; i < 15; i += 1) h.frame(0.1);
        for (let i = 0; i < 33; i += 1) h.frame(0);
        expect(second.send).not.toHaveBeenCalled();
        h.c.dispose();
    });

    it('does not send a 0.3 s remnant or silence to recognition', async () => {
        const h = harness();
        const start = h.c.start();
        const first = await h.ready(0);
        await start;
        first.send.mockClear();
        for (let i = 0; i < 15; i += 1) h.frame(0.1);
        for (let i = 0; i < 33; i += 1) h.frame(0);
        expect(first.send).not.toHaveBeenCalled();
        expect(first.close).toHaveBeenCalledOnce();
        await vi.waitFor(() => expect(h.sockets).toHaveLength(2));
        const second = await h.ready(1);
        second.send.mockClear();
        for (let i = 0; i < 40; i += 1) h.frame(0);
        expect(second.send).not.toHaveBeenCalled();
        h.c.dispose();
    });
});
