import { describe, expect, it } from 'vitest';
import { displaySummary } from './dictation-summary-ui.js';

const RUBRICS = [
    'Teilnehmende', 'Themen', 'Besprochenes', 'Beschlüsse',
    'Aufgaben (wer, was, bis wann)', 'Offene Punkte', 'Nächster Termin',
];
const ALL_EMPTY = 'In der Quelle wurden zu diesen Rubriken keine Angaben genannt.';

function session(bodies) {
    return RUBRICS.map((title, index) => `### ${title}\n${bodies[index]}`).join('\n\n');
}

describe('displaySummary', () => {
    it('replaces a summary whose rubrics are only empty markers with one sentence', () => {
        const stored = session([
            'Nicht genannt', 'Keine Angaben.', '—', 'nicht genannt!',
            'KEINE ANGABEN', ' – ', '«Nicht genannt»',
        ]);
        expect(displaySummary(stored)).toBe(ALL_EMPTY);
        expect(stored).toContain('### Teilnehmende');
        expect(displaySummary(stored)).not.toContain('ß');
    });

    it('keeps filled rubrics and lists only the empty ones', () => {
        const stored = session([
            'Nicht genannt',
            'Alkoholentzug und letzter Konsum gestern.',
            'Keine Angaben.',
            'Der Beschluss steht.',
            '—',
            'Offen bis Freitag.',
            '-',
        ]);
        const shown = displaySummary(stored);
        expect(shown).toContain('### Themen\nAlkoholentzug und letzter Konsum gestern.');
        expect(shown).toContain('### Beschlüsse\nDer Beschluss steht.');
        expect(shown).toContain('### Offene Punkte\nOffen bis Freitag.');
        expect(shown).toContain('In der Quelle nicht genannt: Teilnehmende, Besprochenes, Aufgaben (wer, was, bis wann), Nächster Termin');
        expect(shown).not.toContain(ALL_EMPTY);
        expect(shown).not.toContain('### Teilnehmende');
        expect(stored).toContain('### Teilnehmende');
    });

    it('keeps a long rubric in full and still collapses the empty ones', () => {
        const longBody = 'Der Verlauf wurde ausführlich besprochen. '.repeat(80);
        const stored = session([longBody, 'Nicht genannt', 'Keine Angaben', '—', 'nicht genannt', 'keine angaben', '–']);
        const shown = displaySummary(stored);
        expect(shown.startsWith(`### Teilnehmende\n${longBody}`)).toBe(true);
        expect(shown).toContain(longBody);
        expect(shown).toContain(
            'In der Quelle nicht genannt: Themen, Besprochenes, Beschlüsse, Aufgaben (wer, was, bis wann), Offene Punkte, Nächster Termin',
        );
        expect(shown).not.toContain('### Themen');
    });

    it('leaves negations visible', () => {
        const stored = [
            '### Risiko',
            'keine Suizidgedanken',
            '',
            '### Verlauf',
            'verneint',
            '',
            '### Medikation',
            'Nicht genannt',
        ].join('\n');
        const shown = displaySummary(stored);
        expect(shown).toContain('### Risiko\nkeine Suizidgedanken');
        expect(shown).toContain('### Verlauf\nverneint');
        expect(shown).toContain('In der Quelle nicht genannt: Medikation');
        expect(shown).not.toContain(ALL_EMPTY);
        const mixed = '### Risiko\nKeine Angaben, der Patient verneint Suizidgedanken.';
        expect(displaySummary(mixed)).toBe(mixed);
    });

    it('leaves uncertainty visible', () => {
        const stored = [
            '### Offene Punkte',
            'unklar',
            '',
            '### Nächster Termin',
            'fraglich',
            '',
            '### Themen',
            'Nicht genannt.',
        ].join('\n');
        const shown = displaySummary(stored);
        expect(shown).toContain('### Offene Punkte\nunklar');
        expect(shown).toContain('### Nächster Termin\nfraglich');
        expect(shown).toContain('In der Quelle nicht genannt: Themen');
        const phrase = '### Offene Punkte\nunklar, ob der Termin bleibt; fraglich';
        expect(displaySummary(phrase)).toBe(phrase);
    });

    it('returns text without rubric headings unchanged, including line endings', () => {
        const plain = 'Synthetische Übersicht.\n<em>Prüftext als Klartext</em>';
        const crlf = '### Themen\r\nAlkoholentzug.';
        expect(displaySummary(plain)).toBe(plain);
        expect(displaySummary(crlf)).toBe(crlf);
        expect(displaySummary('### Befund\nCIWA-Ar — 14')).toBe('### Befund\nCIWA-Ar — 14');
        expect(displaySummary('### Medikation\nKeine Angaben zur Dosis, Diazepam 10 mg.')).toContain('Diazepam 10 mg');
    });
});
