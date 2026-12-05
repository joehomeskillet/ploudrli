import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { toViewRow } from '../../../static/js/clinic/recordings-ui.js';
import {
    SAVING_LABEL,
    SUMMARY_PENDING_LABEL,
    TEXT_PENDING_LABEL,
    UPLOADING_LABEL,
} from '../../../static/js/clinic/recorder-phases-ui.js';

const root = new URL('../../../', import.meta.url);
const read = (file) => readFileSync(new URL(file, root), 'utf8');

describe('KI wait indicator while transcription or summary runs', () => {
    it('uses the loading icon for active recording-list processing', () => {
        const active = toViewRow({
            dictation_id: 'd1',
            workflow_status: 'zu_schreiben',
            processing_status: 'PROCESSING',
        });
        expect(active).toMatchObject({
            processing: 'Text wird erstellt',
            processingActive: true,
            processingIcon: 'loading',
        });
        const done = toViewRow({
            dictation_id: 'd2',
            workflow_status: 'zu_schreiben',
            processing_status: 'COMPLETED',
            text_created: true,
        });
        expect(done.processingIcon).toBe('source-text');
        expect(done.processingActive).toBe(false);
    });

    it('keeps calm spin and reduced-motion rules for wait placeholders', () => {
        const css = read('static/css/clinic-lists.css');
        expect(css).toMatch(/\.clinic-ki-wait\s*\{[^}]*min-block-size:\s*2\.75rem/);
        expect(css).toMatch(/\.cl-spin\s*\{[^}]*animation:\s*cl-spin/);
        expect(css).toMatch(/@media\s*\(prefers-reduced-motion:\s*reduce\)\s*\{\s*\.cl-spin\s*\{\s*animation:\s*none/);
        expect(css).toMatch(/\.record-processing\.is-active\s*\{[^}]*var\(--ui-info\)/);
    });

    it('exposes plain Swiss High German wait copy without ß', () => {
        expect(UPLOADING_LABEL).toBe('Aufnahme wird hochgeladen …');
        expect(SAVING_LABEL).toBe('Wird gespeichert …');
        expect(TEXT_PENDING_LABEL).toBe('Text wird erstellt …');
        expect(SUMMARY_PENDING_LABEL).toBe(
            'Zusammenfassung wird erstellt – das kann 1 bis 3 Minuten dauern.',
        );
        expect(UPLOADING_LABEL + SAVING_LABEL + TEXT_PENDING_LABEL + SUMMARY_PENDING_LABEL).not.toMatch(/ß/);
    });

    it('wires spin class and aria-live into list and detail wait markup', () => {
        const recordings = read('static/js/clinic/compose-recordings.js');
        expect(recordings).toMatch(/:class="\{\s*'cl-spin':\s*r\.processingActive\s*\}"/);
        expect(recordings).toMatch(/:aria-live="r\.processingActive \? 'polite' : null"/);

        const worklist = read('static/js/clinic/compose-worklist.js');
        expect(worklist).toMatch(/data-clinic-icon="loading"/);
        expect(worklist).toMatch(/'cl-spin':\s*\['PENDING',\s*'RUNNING'\]\.includes\(row\.asr_state\)/);

        const privateView = read('static/js/clinic/private-recording-view.js');
        expect(privateView).toMatch(/clinic-ki-wait/);
        expect(privateView).toMatch(/aria-live="polite"/);
        expect(privateView).toMatch(/data-clinic-icon="loading"/);

        const summary = read('static/js/clinic/dictation-summary-ui.js');
        expect(summary).toMatch(/SUMMARY_PENDING_LABEL/);
        expect(summary).toMatch(/clinic-ki-wait/);
        expect(summary).toMatch(/\$\{SUMMARY_PENDING_LABEL\}/);

        const live = read('static/js/clinic/compose-live.js');
        expect(live).toMatch(/recorder-caption[\s\S]*is-waiting/);
        expect(live).toMatch(/data-clinic-icon="loading"/);
    });

    it('shows the same calm wait on the recording device after stop', () => {
        const recording = read('static/js/clinic/compose-recording.js');
        expect(recording).toMatch(/clinic-ki-wait--recorder/);
        expect(recording).toMatch(/recorderWait/);
        expect(recording).toMatch(/UPLOADING_LABEL/);
        expect(recording).toMatch(/SAVING_LABEL/);
        expect(recording).toMatch(/TEXT_PENDING_LABEL/);
        expect(recording).toMatch(/aria-live="polite"/);
        expect(recording).toMatch(/data-clinic-icon="loading"/);
        expect(recording).toMatch(/class="cl-spin"/);

        const css = read('static/css/clinic-lists.css');
        expect(css).toMatch(/\.clinic-ki-wait--recorder/);
        expect(css).toMatch(/\.ploudrli-recorder\s+\.clinic-ki-wait/);
        expect(css).toMatch(/font-size:\s*var\(--ui-font-h2-scalable\)/);
    });
});
