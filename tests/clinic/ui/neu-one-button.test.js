import { afterEach, describe, expect, it, vi } from 'vitest';
import { createRecordingViewController, RECORDING_TEMPLATE } from '../../../static/js/clinic/compose-recording.js';

const id = '636677e5-622e-4fa1-ba8e-18858971edc6';
const path = '/dictations/' + id;
function setup(routable = true, requiresConfirmation = false) {
    const request = vi.fn();
    const fetchPreflight = vi.fn().mockResolvedValue(new Response(JSON.stringify({ routable, requires_confirmation: requiresConfirmation })));
    const recorder = {
        startRecording: vi.fn(), stopRecording: vi.fn(), discardRecording: vi.fn(),
        uploadRecordedAudio: vi.fn().mockResolvedValue({ dictation_id: id }),
    };
    const controller = createRecordingViewController({
        oneButton: true, currentUser: { id: 1 }, client: { request }, recorder, uploadFile: vi.fn(), fetchPreflight,
    });
    return { controller, request, recorder, fetchPreflight };
}

afterEach(() => vi.useRealTimers());

describe('Neue Aufnahme', () => {
    it('waits for the routing check and refuses report capture without a route', async () => {
        const { controller, fetchPreflight, recorder } = setup(false);
        expect((await controller.start('bericht')).ok).toBe(false);
        await controller.checkRouting();
        expect(fetchPreflight).toHaveBeenCalledWith('/api/config?recording_preflight=1', { cache: 'no-store' });
        expect(controller.model().routing).toBe('routingMissing');
        expect(controller.model().message).toBe('Ihr Konto ist noch nicht für Diktate freigeschaltet. Bitte wenden Sie sich an die Verwaltung.');
        expect(controller.text[controller.model().routing]).toBe(controller.model().message);
        expect(RECORDING_TEMPLATE).toContain('{{ routingHint }}');
        expect((await controller.start()).ok).toBe(false);
        expect((await controller.start('bericht')).ok).toBe(false);
        expect((await controller.start()).ok).toBe(false);
        expect(recorder.startRecording).not.toHaveBeenCalled();
        expect((await controller.start('notiz')).ok).toBe(true);
        expect(controller.model()).toMatchObject({ recordingType: 'notiz', isPrivate: true });
        expect(recorder.startRecording).toHaveBeenCalledOnce();
    });

    it('generates a local title, saves the draft and retries a confirmed selection without re-uploading', async () => {
        vi.useFakeTimers();
        vi.setSystemTime(new Date(2026, 10, 27, 9, 3));
        const { controller, request, recorder } = setup(true, true);
        request.mockResolvedValueOnce({ outcome: 'ok', data: { dictation_id: id, etag: '"1"', default_version: 0,
            default_label: 'Schreibdienst', options: [] } })
            .mockResolvedValueOnce({ outcome: 'network' })
            .mockResolvedValueOnce({ outcome: 'ok', data: { dictation_id: id, status: 'vorbereitung_online',
                routing_target: { label: 'Schreibdienst' } } });
        await controller.checkRouting();
        expect(controller.model()).toMatchObject({ recordingType: null, isPrivate: false });
        expect((await controller.start()).ok).toBe(false);
        expect(recorder.startRecording).not.toHaveBeenCalled();
        expect((await controller.start('bericht')).ok).toBe(true);
        await controller.stop();
        expect((await controller.saveRecording()).ok).toBe(true);
        expect(request).not.toHaveBeenCalled();
        expect((await controller.prepareSubmit()).ok).toBe(true);
        expect((await controller.submit()).ok).toBe(false);
        expect(controller.model().phase).not.toBe('submitted');
        expect((await controller.submit()).ok).toBe(true);
        expect(controller.model().phase).toBe('submitted');
        expect(recorder.uploadRecordedAudio.mock.calls).toEqual([[{
            title: 'Diktat 27.11.2026 09:03',
            recordingType: 'bericht',
            useSpeechRecognition: true,
            clientUploadId: expect.stringMatching(/^[\da-f]{8}-[\da-f]{4}-4[\da-f]{3}-[89ab][\da-f]{3}-[\da-f]{12}$/i),
        }]]);
        expect(request.mock.calls[1]).toEqual([path + '/send', {
            method: 'POST', body: { expected_version: 0 }, ifMatch: '"1"', idempotencyKey: expect.any(String),
        }]);
        expect(request.mock.calls[2]).toEqual(request.mock.calls[1]);
    });

    it('blocks a second start while waiting for microphone permission and stays ready if denied', async () => {
        const { controller, recorder } = setup();
        let deny;
        recorder.startRecording.mockImplementationOnce(() => new Promise((_resolve, reject) => { deny = reject; }));
        await controller.checkRouting();
        const start = controller.start('bericht');
        expect(controller.model()).toMatchObject({ starting: true, recordingType: 'bericht' });
        expect((await controller.start('notiz')).ok).toBe(false);
        expect((await controller.start('bericht')).ok).toBe(false);
        deny(new DOMException('Permission denied', 'NotAllowedError'));
        expect((await start).code).toBe('microphone_denied');
        expect(controller.model()).toMatchObject({ starting: false, recordingType: null, isPrivate: false });
        expect(controller.model().message).toContain('Website-Einstellungen Ihres Browsers');
        expect(recorder.startRecording).toHaveBeenCalledOnce();
    });
});
