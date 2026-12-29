import { describe, expect, it } from 'vitest';
import { hasSpeakerLabels } from './speaker-labels.js';

describe('hasSpeakerLabels', () => {
    it('is false for segments without a speaker', () => {
        expect(hasSpeakerLabels([{ sentence: 'a' }, { speaker: null, sentence: 'b' }, { speaker: '', sentence: 'c' }])).toBe(false);
    });

    it('is false for the Unknown Speaker placeholder of older transcripts', () => {
        expect(hasSpeakerLabels([{ speaker: 'Unknown Speaker' }, { speaker: 'UNKNOWN_SPEAKER' }])).toBe(false);
    });

    it('is true once a segment has a speaker, generic or named', () => {
        expect(hasSpeakerLabels([{ speaker: null }, { speaker: 'SPEAKER_00' }])).toBe(true);
        expect(hasSpeakerLabels([{ speaker: 'Dr. Meier' }])).toBe(true);
    });

    it('is false for anything that is not a list', () => {
        expect(hasSpeakerLabels(null)).toBe(false);
        expect(hasSpeakerLabels(undefined)).toBe(false);
    });
});

