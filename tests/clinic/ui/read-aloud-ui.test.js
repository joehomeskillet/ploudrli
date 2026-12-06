import { describe, expect, it } from 'vitest';
import { SPEEDS, TEMPO_DEFAULT } from '../../../static/js/clinic/playback-tempo-ui.js';
import { ReadAloud, selection } from '../../../static/js/clinic/read-aloud-ui.js';

function field(text, start, end = start, open = true) {
    const input = {
        value: text,
        selectionStart: start,
        selectionEnd: end,
        closest: () => (open ? { open: true } : null),
    };
    return input;
}

describe('clinic read-aloud ui', () => {
    it('reuses the shared tempo range for Geschwindigkeit', () => {
        expect(TEMPO_DEFAULT).toBe(1);
        expect(SPEEDS[0]).toBe(0.5);
        expect(SPEEDS.at(-1)).toBe(2);
        expect(ReadAloud.name).toBe('ClinicReadAloud');
        expect(ReadAloud.template).toContain('aria-label="Geschwindigkeit"');
        expect(ReadAloud.template).toContain('aria-label="Stimme"');
        expect(ReadAloud.template).not.toMatch(/\bstyle\s*=/);
    });

    it('maps a marked range and a cursor to code-point offsets', () => {
        const text = 'Anamnese\nBefund\nTherapie';
        expect(selection(field(text, 9, 15), text)).toEqual({ start: 9, end: 15 });
        expect(selection(field(text, 9), text)).toEqual({ cursor: 9 });
    });

    it('rejects a closed marker, a stale value and a split surrogate', () => {
        const text = 'Café 🩺 Ende';
        expect(selection(field(text, 0, 4, false), text)).toBeNull();
        expect(selection({ ...field(text, 0, 4), value: 'anders' }, text)).toBeNull();
        const emojiAt = text.indexOf('🩺');
        expect(selection(field(text, emojiAt + 1), text)).toBeNull();
    });
});
