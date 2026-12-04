import { afterEach, describe, expect, it, vi } from 'vitest';
import { TEXT, createRecordingViewController } from '../../../static/js/clinic/compose-recording.js';
import { createClinicRecorder } from '../../../static/js/clinic/recorder-phases-ui.js';
import { useAudio } from '../../../static/js/modules/composables/audio.js';

const ref = (value) => ({ value });

class FakeMediaRecorder extends EventTarget {
    static isTypeSupported(mimeType) { return mimeType === 'audio/webm;codecs=opus'; }

    state = 'inactive';
    mimeType = 'audio/webm;codecs=opus';
    start() { this.state = 'recording'; }
    pause() { this.state = 'paused'; }
    resume() { this.state = 'recording'; }
    stop() {
        this.state = 'inactive';
        queueMicrotask(() => {
            this.onstop?.();
            this.dispatchEvent(new Event('stop'));
        });
    }
}

function setup() {
    vi.useFakeTimers({ toFake: ['Date', 'performance', 'setInterval', 'clearInterval'] });
    const track = { stop: vi.fn(), getSettings: () => ({}) };
    const stream = { getTracks: () => [track], getAudioTracks: () => [track] };
    class FakeAudioContext {
        createMediaStreamSource() { return { connect: vi.fn(), disconnect: vi.fn() }; }
        createAnalyser() { return { connect: vi.fn(), fftSize: 0 }; }
        createMediaStreamDestination() { return { stream: { getTracks: () => [] }, channelCount: 1 }; }
        close() {}
    }
    const lock = { addEventListener() {}, release: vi.fn(async () => {}) };
    const app = { dataset: { serverRecordingChunks: 'false' } };
    vi.stubGlobal('document', { getElementById: (id) => id === 'app' ? app : null });
    vi.stubGlobal('navigator', {
        mediaDevices: { getUserMedia: vi.fn().mockResolvedValue(stream) },
        wakeLock: { request: vi.fn(async () => lock) },
    });
    vi.stubGlobal('window', { AudioContext: FakeAudioContext });
    vi.stubGlobal('MediaRecorder', FakeMediaRecorder);
    vi.stubGlobal('Vue', { ref });
    vi.stubGlobal('URL', { createObjectURL: vi.fn(() => 'blob:take'), revokeObjectURL: vi.fn() });
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) }));
    vi.stubGlobal('requestAnimationFrame', () => 1);
    vi.stubGlobal('cancelAnimationFrame', vi.fn());

    const state = Object.fromEntries(Object.entries({
        activeStreams: [], analyser: null, animationFrameId: null, audioChunks: [], audioContext: null,
        audioBlobURL: null, canRecordAudio: true, currentView: 'clinic-recording', estimatedFileSize: 0,
        actualBitrate: 0, maxRecordingMB: 200,
        fileSizeWarningShown: false, isPaused: false, isRecording: false, isServerStreamedRecording: false,
        mediaRecorder: null, recorderOnly: false, recordingDisclaimer: '', recordingInterval: null,
        pendingRecordingMode: null, showRecordingDisclaimerModal: false,
        recordingMode: '', recordingTime: 0, recordingVideoActive: false, showUploadModal: false,
        sizeCheckInterval: null, visualizer: null, wakeLock: null,
        recordingNotes: '', selectedTagIds: [], asrLanguage: '', asrMinSpeakers: '', asrMaxSpeakers: '',
        asrInitialPrompt: '', asrHotwords: '', asrTranscriptionModel: '',
    }).map(([key, value]) => [key, ref(value)]));
    const audio = useAudio(state, { showToast: vi.fn(), setGlobalError: vi.fn(), t: (key) => key });
    const clinic = createClinicRecorder(audio, state, vi.fn(async () => ({ id: 'saved' })));
    const view = createRecordingViewController({
        currentUser: { id: 4, display_name: 'Dr. Muster' },
        recorder: clinic,
        uploadFile: vi.fn(async () => ({ dictation_id: 'd-1' })),
        client: { switchContext: vi.fn() },
    });
    return { audio, state, view, track, lock };
}

afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
});

async function record(view) {
    view.setTitle('Bericht');
    const started = await view.start('bericht');
    expect(started.ok).toBe(true);
    expect(view.model().capturePhase).toBe('recording');
}

describe('browser-ended recording', () => {
    it('keeps the audio and leaves the running screen when onstop fires without a user stop', async () => {
        const { state, view, track, lock } = setup();
        await record(view);
        await vi.waitFor(() => expect(state.wakeLock.value).toBe(lock));
        const recorder = state.mediaRecorder.value;
        const chunk = new Blob([new Uint8Array([1, 2, 3])], { type: 'audio/webm' });
        await recorder.ondataavailable({ data: chunk });
        vi.advanceTimersByTime(1200);
        expect(state.isRecording.value).toBe(true);
        expect(view.model().message).not.toContain('unterbrochen');

        recorder.state = 'inactive';
        recorder.onstop();
        await vi.waitFor(() => expect(view.model().capturePhase).toBe('review'));

        expect(state.isRecording.value).toBe(false);
        expect(state.audioChunks.value).toEqual([chunk]);
        expect(state.audioBlobURL.value).toBe('blob:take');
        expect(state.recordingInterval.value).toBe(null);
        expect(track.stop).toHaveBeenCalled();
        expect(lock.release).toHaveBeenCalled();
        expect(state.wakeLock.value).toBe(null);
        const model = view.model();
        expect(model.capturePhase).toBe('review');
        expect(model.interrupted).toBe(true);
        expect(model.message).toBe(TEXT.interrupted);
        expect(model.message).not.toContain('Aufnahme läuft');
        vi.advanceTimersByTime(5000);
        expect(state.isRecording.value).toBe(false);
        expect(state.recordingTime.value).toBeGreaterThan(0);
    });

    it('offers a new start when the browser stops before any audio arrives', async () => {
        const { state, view } = setup();
        await record(view);
        const recorder = state.mediaRecorder.value;
        recorder.state = 'inactive';
        recorder.onstop();
        await vi.waitFor(() => expect(view.model().capturePhase).toBe('ready'));
        expect(state.isRecording.value).toBe(false);
        const model = view.model();
        expect(model.interrupted).toBe(false);
        expect(model.message).toBe(TEXT.interruptedEmpty);
        expect(model.message).not.toContain('Aufnahme läuft');
    });

    it('does not mark a user stop as an interruption when onstop follows it', async () => {
        const { state, view } = setup();
        await record(view);
        const chunk = new Blob([new Uint8Array([4])], { type: 'audio/webm' });
        await state.mediaRecorder.value.ondataavailable({ data: chunk });
        const stopped = await view.stop();
        expect(stopped.ok).toBe(true);
        expect(state.isRecording.value).toBe(false);
        expect(state.audioChunks.value).toEqual([chunk]);
        expect(state.audioBlobURL.value).toBe('blob:take');
        const model = view.model();
        expect(model.capturePhase).toBe('review');
        expect(model.interrupted).toBe(false);
        expect(model.message).not.toContain('unterbrochen');
    });
});
