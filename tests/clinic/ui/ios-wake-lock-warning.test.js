import { afterEach, describe, expect, it, vi } from 'vitest';
import { useAudio } from '../../../static/js/modules/composables/audio.js';

const ref = (value) => ({ value });

class FakeMediaRecorder {
    static isTypeSupported(mimeType) { return mimeType === 'audio/webm;codecs=opus'; }

    state = 'inactive';
    start() { this.state = 'recording'; }
    pause() { this.state = 'paused'; }
    resume() { this.state = 'recording'; }
    stop() { this.state = 'inactive'; }
}

function deferred() {
    let resolve;
    let reject;
    const promise = new Promise((res, rej) => {
        resolve = res;
        reject = rej;
    });
    return { promise, resolve, reject };
}

function setup({ playImpl } = {}) {
    vi.useFakeTimers({ toFake: ['Date', 'performance', 'setInterval', 'clearInterval'] });
    const track = { stop: vi.fn() };
    const stream = { getTracks: () => [track], getAudioTracks: () => [track] };
    class FakeAudioContext {
        createMediaStreamSource() { return { connect: vi.fn() }; }
        createAnalyser() { return { connect: vi.fn() }; }
        createMediaStreamDestination() { return { stream: { getTracks: () => [] } }; }
        close() {}
    }

    const fakeAudio = {
        loop: false,
        volume: 1,
        currentTime: 0,
        play: vi.fn(() => playImpl()),
        pause: vi.fn(),
    };
    const app = { dataset: { serverRecordingChunks: 'false' } };
    vi.stubGlobal('document', { getElementById: (id) => (id === 'app' ? app : null) });
    vi.stubGlobal('navigator', {
        userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1',
        mediaDevices: { getUserMedia: vi.fn().mockResolvedValue(stream) },
    });
    vi.stubGlobal('window', { AudioContext: FakeAudioContext });
    vi.stubGlobal('Audio', vi.fn(() => fakeAudio));
    vi.stubGlobal('MediaRecorder', FakeMediaRecorder);
    vi.stubGlobal('Vue', { ref });
    vi.stubGlobal('URL', { revokeObjectURL: vi.fn(), createObjectURL: vi.fn(() => 'blob:take') });
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) }));
    vi.stubGlobal('requestAnimationFrame', () => 1);
    vi.stubGlobal('cancelAnimationFrame', vi.fn());

    const state = Object.fromEntries(Object.entries({
        activeStreams: [], analyser: null, animationFrameId: null, audioChunks: [], audioContext: null,
        audioBlobURL: null, canRecordAudio: true, currentView: 'clinic-recording', estimatedFileSize: 0,
        fileSizeWarningShown: false, isPaused: false, isRecording: false, isServerStreamedRecording: false,
        mediaRecorder: null, recorderOnly: true, recordingDisclaimer: '', recordingInterval: null,
        pendingRecordingMode: null, showRecordingDisclaimerModal: false,
        recordingMode: '', recordingTime: 0, recordingVideoActive: false, showUploadModal: false,
        sizeCheckInterval: null, visualizer: null, wakeLock: null,
        recordingNotes: '', selectedTagIds: [], asrLanguage: '', asrMinSpeakers: '', asrMaxSpeakers: '',
        asrInitialPrompt: '', asrHotwords: '', asrTranscriptionModel: '',
    }).map(([key, value]) => [key, ref(value)]));

    const dismissals = [];
    const showToast = vi.fn(() => {
        const dismiss = vi.fn();
        dismissals.push(dismiss);
        return dismiss;
    });
    const setGlobalError = vi.fn();
    const audio = useAudio(state, { showToast, setGlobalError, t: (key) => key });
    return { audio, state, fakeAudio, showToast, dismissals };
}

afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
});

describe('iOS wake lock warning binding (UX-HANDY-A2)', () => {
    it('shows the warning during an active recording and dismisses it on stop and save', async () => {
        const { audio, showToast, dismissals } = setup({
            playImpl: () => Promise.reject(new Error('NotAllowedError')),
        });

        await audio.startRecording();
        await Promise.resolve();
        await Promise.resolve();

        expect(showToast).toHaveBeenCalledTimes(1);
        expect(showToast).toHaveBeenCalledWith('toasts.iosWakeLockUnreliable', 'warning');
        expect(dismissals[0]).not.toHaveBeenCalled();

        await audio.stopRecording();
        expect(dismissals[0]).toHaveBeenCalledTimes(1);

        await audio.clearRecording();
        expect(dismissals[0]).toHaveBeenCalledTimes(1);
    });

    it('ignores a late silent-audio rejection after stop and save', async () => {
        const pendingPlay = deferred();
        const { audio, showToast } = setup({
            playImpl: () => pendingPlay.promise,
        });

        await audio.startRecording();
        await audio.stopRecording();
        await audio.clearRecording();

        pendingPlay.reject(new Error('AbortError'));
        await Promise.resolve();
        await Promise.resolve();

        expect(showToast).not.toHaveBeenCalled();
    });

    it('ignores a rejection after the recorder becomes inactive but before its stop event', async () => {
        const pendingPlay = deferred();
        const { audio, state, showToast } = setup({ playImpl: () => pendingPlay.promise });

        await audio.startRecording();
        const recorder = state.mediaRecorder.value;
        recorder.stop();
        expect(state.isRecording.value).toBe(true);

        pendingPlay.reject(new Error('AbortError'));
        await Promise.resolve();

        expect(showToast).not.toHaveBeenCalled();
        recorder.onstop();
    });

    it('keeps a stale rejection silent during the next recording while allowing legitimate warnings', async () => {
        const firstPlay = deferred();
        const secondPlay = deferred();
        const plays = [firstPlay.promise, secondPlay.promise];
        const { audio, state, fakeAudio, showToast, dismissals } = setup({
            playImpl: () => plays.shift(),
        });

        await audio.startRecording();
        await audio.stopRecording();
        await audio.clearRecording();

        await audio.startRecording();
        expect(state.isRecording.value).toBe(true);

        // Late failure from the first take must not warn or interfere with the active second take.
        firstPlay.reject(new Error('AbortError'));
        await Promise.resolve();
        await Promise.resolve();
        expect(showToast).not.toHaveBeenCalled();

        // Legitimate failure during the second active take still warns, then clears on stop/save.
        secondPlay.reject(new Error('NotAllowedError'));
        await Promise.resolve();
        await Promise.resolve();
        expect(showToast).toHaveBeenCalledTimes(1);
        expect(showToast).toHaveBeenCalledWith('toasts.iosWakeLockUnreliable', 'warning');

        await audio.stopRecording();
        await audio.clearRecording();
        expect(dismissals[0]).toHaveBeenCalledTimes(1);
        expect(fakeAudio.pause).toHaveBeenCalled();
    });

    it('does not pause silent audio of a new recording if an older play promise resolves late', async () => {
        const firstPlay = deferred();
        const secondPlay = deferred();
        const plays = [firstPlay.promise, secondPlay.promise];
        const { audio, fakeAudio, showToast } = setup({
            playImpl: () => plays.shift(),
        });

        await audio.startRecording();
        await audio.stopRecording();
        const pausesAfterFirstStop = fakeAudio.pause.mock.calls.length;

        await audio.startRecording();
        firstPlay.resolve();
        await Promise.resolve();
        await Promise.resolve();

        expect(fakeAudio.pause).toHaveBeenCalledTimes(pausesAfterFirstStop);
        expect(showToast).not.toHaveBeenCalled();

        secondPlay.resolve();
        await audio.stopRecording();
    });
});
