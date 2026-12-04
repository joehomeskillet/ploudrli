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

function setup(recordingMaxHours) {
    vi.useFakeTimers({ toFake: ['Date', 'performance', 'setInterval', 'clearInterval'] });
    const track = { stop: vi.fn() };
    const stream = { getTracks: () => [track], getAudioTracks: () => [track] };
    class FakeAudioContext {
        createMediaStreamSource() { return { connect: vi.fn() }; }
        createAnalyser() { return { connect: vi.fn() }; }
        createMediaStreamDestination() { return { stream: { getTracks: () => [] } }; }
        close() {}
    }
    const app = { dataset: { serverRecordingChunks: 'true', recordingMaxHours } };
    vi.stubGlobal('document', { getElementById: (id) => id === 'app' ? app : null });
    vi.stubGlobal('navigator', {
        mediaDevices: { getUserMedia: vi.fn().mockResolvedValue(stream) },
        wakeLock: { request: vi.fn().mockResolvedValue({ addEventListener() {}, release() {} }) },
    });
    vi.stubGlobal('window', { AudioContext: FakeAudioContext });
    vi.stubGlobal('MediaRecorder', FakeMediaRecorder);
    vi.stubGlobal('Vue', { ref });
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) }));
    vi.stubGlobal('requestAnimationFrame', () => 1);
    vi.stubGlobal('cancelAnimationFrame', vi.fn());

    const state = Object.fromEntries(Object.entries({
        activeStreams: [], analyser: null, animationFrameId: null, audioChunks: [], audioContext: null,
        canRecordAudio: true, currentView: 'clinic-recording', estimatedFileSize: 0,
        fileSizeWarningShown: false, isPaused: false, isRecording: false, isServerStreamedRecording: false,
        mediaRecorder: null, recorderOnly: true, recordingDisclaimer: '', recordingInterval: null,
        pendingRecordingMode: null, showRecordingDisclaimerModal: false,
        recordingMode: '', recordingTime: 0, recordingVideoActive: false, showUploadModal: false,
        sizeCheckInterval: null, visualizer: null, wakeLock: null,
        recordingNotes: '', selectedTagIds: [], asrLanguage: '', asrMinSpeakers: '', asrMaxSpeakers: '',
        asrInitialPrompt: '', asrHotwords: '', asrTranscriptionModel: '',
    }).map(([key, value]) => [key, ref(value)]));
    const showToast = vi.fn();
    const setGlobalError = vi.fn();
    const audio = useAudio(state, { showToast, setGlobalError, t: (key) => key });
    return { audio, state, showToast, setGlobalError };
}

afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
});

describe('useAudio clinic recording clock', () => {
    it('reports activity while capturing and stops on session expiry', async () => {
        const { audio, state } = setup();
        const path = '/api/user/media-activity';
        await audio.startRecording();
        await vi.advanceTimersByTimeAsync(1000);
        expect(fetch).toHaveBeenCalledWith(path, expect.objectContaining({ method: 'POST' }));
        audio.pauseRecording();
        fetch.mockClear();
        await vi.advanceTimersByTimeAsync(31_000);
        expect(fetch).not.toHaveBeenCalled();
        fetch.mockResolvedValue({ status: 401 });
        audio.resumeRecording();
        await vi.advanceTimersByTimeAsync(1000);
        expect(fetch).toHaveBeenCalledOnce();
        expect(state.isRecording.value).toBe(false);
    });

    it('accumulates subsecond active segments on the same recorder, ignoring pauses and wall-clock jumps', async () => {
        const { audio, state, showToast } = setup();
        state.recorderOnly.value = false;
        await audio.startRecording();
        const recorder = state.mediaRecorder.value;
        expect(recorder.state).toBe('recording');

        vi.advanceTimersByTime(600);
        audio.pauseRecording();
        expect(recorder.state).toBe('paused');
        vi.advanceTimersByTime(3200);
        expect(state.recordingTime.value).toBe(0);

        audio.resumeRecording();
        expect(state.mediaRecorder.value).toBe(recorder);
        vi.advanceTimersByTime(600);
        audio.pauseRecording();
        expect(state.recordingTime.value).toBe(1);
        vi.advanceTimersByTime(2700);
        expect(state.recordingTime.value).toBe(1);

        audio.resumeRecording();
        expect(state.mediaRecorder.value).toBe(recorder);
        expect(recorder.state).toBe('recording');
        expect(showToast).not.toHaveBeenCalled();
        const wallTime = Date.now();
        vi.setSystemTime(wallTime + 60 * 60 * 1000);
        vi.advanceTimersByTime(900);
        expect(state.recordingTime.value).toBe(2);
        vi.setSystemTime(wallTime - 60 * 60 * 1000);
        vi.advanceTimersByTime(1000);
        expect(state.recordingTime.value).toBe(3);
        vi.advanceTimersByTime(1000);
        expect(state.recordingTime.value).toBe(4);
        await audio.stopRecording();
    });

    it('asks for consent before capture and stops if the recorder view has closed', async () => {
        const { audio, state } = setup();
        state.recordingDisclaimer.value = 'Synthetischer Hinweis';
        const cancelled = audio.startRecording();
        expect(state.showRecordingDisclaimerModal.value).toBe(true);
        expect(navigator.mediaDevices.getUserMedia).not.toHaveBeenCalled();
        audio.cancelRecordingDisclaimer();
        expect(await cancelled).toBe(false);

        const stale = audio.startRecording();
        state.currentView.value = 'clinic-worklist';
        audio.acceptRecordingDisclaimer();
        expect(await stale).toBe(false);
        expect(navigator.mediaDevices.getUserMedia).not.toHaveBeenCalled();

        state.currentView.value = 'clinic-recording';
        const accepted = audio.startRecording();
        audio.acceptRecordingDisclaimer();
        await accepted;
        expect(navigator.mediaDevices.getUserMedia).toHaveBeenCalledOnce();
        expect(state.isServerStreamedRecording.value).toBe(false);
        await audio.stopRecording();
    });

    it('snapshots elapsed time when stopped between display ticks and then freezes', async () => {
        const { audio, state } = setup();
        await audio.startRecording();
        vi.advanceTimersByTime(600);
        audio.pauseRecording();
        vi.advanceTimersByTime(700);
        audio.resumeRecording();
        vi.advanceTimersByTime(1400);
        expect(state.recordingTime.value).toBe(1);

        await audio.stopRecording();
        expect(state.mediaRecorder.value.state).toBe('inactive');
        expect(state.isRecording.value).toBe(false);
        expect(state.recordingTime.value).toBe(2);
        vi.advanceTimersByTime(5000);
        expect(state.recordingTime.value).toBe(2);
    });

    it('includes the prior time when continuing a recovered stock server session in clinic mode', async () => {
        const { audio, state, setGlobalError } = setup();
        state.currentView.value = 'worklist';
        await audio.startRecording('microphone', {
            sessionId: 'recovered-session', mimeType: 'audio/webm', startIndex: 4, priorSeconds: 17,
        });
        expect(setGlobalError).not.toHaveBeenCalled();
        expect(state.isServerStreamedRecording.value).toBe(true);
        expect(state.recordingTime.value).toBe(17);

        vi.advanceTimersByTime(600);
        audio.pauseRecording();
        vi.setSystemTime(Date.now() + 60 * 60 * 1000);
        vi.advanceTimersByTime(3000);
        expect(state.recordingTime.value).toBe(17);
        audio.resumeRecording();
        vi.advanceTimersByTime(400);
        expect(state.recordingTime.value).toBe(18);
        await audio.stopRecording();
    });

    it.each([
        { recordingMaxHours: '0.001', warningTick: 49, stopTick: 61, finalDisplay: 60 },
        { recordingMaxHours: String(62.25 / 3600), warningTick: 50, stopTick: 63, finalDisplay: 62 },
    ])('warns once and enforces the active-time cap at $finalDisplay displayed seconds', async ({
        recordingMaxHours, warningTick, stopTick, finalDisplay,
    }) => {
        const { audio, state, showToast } = setup(recordingMaxHours);
        await audio.startRecording();
        vi.advanceTimersByTime(500);
        audio.pauseRecording();
        vi.advanceTimersByTime(70100);
        expect(state.isRecording.value).toBe(true);
        expect(showToast).not.toHaveBeenCalled();
        audio.resumeRecording();

        // After the pause, each display tick observes 0.1 seconds less active time than its index.
        vi.advanceTimersByTime((warningTick - 1) * 1000 - 600);
        expect(showToast).not.toHaveBeenCalled();
        vi.advanceTimersByTime(1000);
        expect(state.recordingTime.value).toBe(warningTick - 1);
        expect(showToast).toHaveBeenCalledTimes(1);
        expect(showToast).toHaveBeenCalledWith('toasts.recordingMaxDurationApproaching', 'fa-exclamation-triangle', 7000);
        vi.advanceTimersByTime((stopTick - warningTick - 1) * 1000);
        expect(state.isRecording.value).toBe(true);
        expect(showToast).toHaveBeenCalledTimes(1);

        await vi.advanceTimersByTimeAsync(1000);
        expect(state.mediaRecorder.value.state).toBe('inactive');
        expect(state.isRecording.value).toBe(false);
        expect(state.recordingTime.value).toBe(finalDisplay);
        expect(showToast).toHaveBeenCalledTimes(2);
        expect(showToast).toHaveBeenLastCalledWith('toasts.recordingMaxDurationReached', 'fa-stop-circle', 7000);
    });
});
