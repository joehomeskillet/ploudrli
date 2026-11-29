import { afterEach, describe, expect, it } from 'vitest';
import { clinicRecordingFormats } from '../../../static/js/modules/composables/audio.js';

const original = globalThis.MediaRecorder;
afterEach(() => { globalThis.MediaRecorder = original; });

describe('clinicRecordingFormats', () => {
    it('offers plain audio/mp4 when Safari rejects the codec-qualified MP4 types', () => {
        globalThis.MediaRecorder = { isTypeSupported: (type) => type === 'audio/mp4' };
        expect(clinicRecordingFormats().map(({ mimeType }) => mimeType)).toEqual(['audio/mp4']);
    });
});
