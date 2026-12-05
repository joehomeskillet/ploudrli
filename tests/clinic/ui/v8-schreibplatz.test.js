import { describe, expect, it } from 'vitest';

import { CorrectionView, TEXT } from '../../../static/js/clinic/compose-correction.js';
import { TEXT as TOOLBAR_TEXT, createCorrectionToolbar, vTip } from '../../../static/js/clinic/correction-toolbar-ui.js';
import { createCorrectionToolbar as reExported } from '../../../static/js/clinic/correction-editor-ui.js';
import { PlaybackTempo } from '../../../static/js/clinic/playback-tempo-ui.js';

const body = () => CorrectionView.components.CorrectionBody.template;

function fakeEditor(text) {
    const st = { text, start: 0, end: 0 };
    return {
        st,
        read: () => ({ ...st }),
        write: (v) => { st.text = v.text; st.start = v.start; st.end = v.end; },
        type(t) { st.text = t; st.start = st.end = t.length; },
    };
}

describe('V8 Schreibplatz markup (prototype structure, test ids kept)', () => {
    it('follows the prototype: page head, editor card, meta strip, player bar, toolbar row, text area', () => {
        const t = body();
        for (const marker of [
            'class="pagehead"', 'class="head-actions"', 'class="editor-workspace"', 'class="editor-heading"', 'class="document-title"',
            'class="document-id"', 'class="document-context"', 'class="player compact-player"', 'editorbar symbol-toolbar',
            'toolbar-group', 'class="writing-surface"', 'class="editor"', 'icon-button save-button', 'class="editor-status"',
        ]) expect(t).toContain(marker);
        expect(TEXT.toWorklist).toBe('Zur Arbeitsliste');
        expect(t).toContain('TEXT.dictatedBy');
        expect(t).toContain('TEXT.pool');
        expect(t).toContain('TEXT.editing');
    });

    it('keeps every test id the mounted view and its browser tests rely on', () => {
        const t = body();
        for (const id of [
            'clinic-correction-view', 'close', 'lease-bar', 'toolbar', 'text', 'save', 'save-state', 'resume', 'reload',
            'seek-selection', 'player-bar', 'alignment', 'conflict-choice', 'keep-mine', 'take-server', 'compare', 'diff',
            'load-error', 'loading-state', 'pedal-status', 'alignment-notice',
        ]) expect(t).toContain('data-testid="' + id + '"');
        expect(t.match(/data-testid="save"/g)).toHaveLength(1);
        expect(t.match(/data-testid="text"/g)).toHaveLength(1);
        expect(t).toContain('clinic-correction-modes');
        expect(t).toContain('role="radiogroup"');
    });

    it('keeps the read-along and seek action in the editor when the marks drawer is closed', () => {
        const [editor, drawer] = body().split('id="ccv-drawer"');
        const document = editor.split('class="editor-document"')[1].split('class="editor-status"')[0];
        expect(document).toContain('data-testid="alignment"');
        expect(document).toContain('data-testid="seek-selection"');
        expect(drawer).toContain('<AudioMarkers');
        expect(drawer).not.toContain('data-testid="alignment"');
    });

    it('uses the assignment fallback for each missing metadata prop in both locations', () => {
        expect(TEXT.openAssignment).toBe('Zuordnung offen');
        expect(TEXT.noPool).toBe('Kein Sekretariat zugeordnet');
        expect(body().split('{{ dictator || detailPeople?.dictator || TEXT.openAssignment }}')).toHaveLength(3);
        expect(body().split('{{ pool || detailPeople?.pool || TEXT.noPool }}')).toHaveLength(3);
    });

    it('is labelled in German, has no hard colours and no patient data', () => {
        const t = body();
        expect(t).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
        expect(t).not.toMatch(/patient|Patient|Fall-ID|Titel|Empf/);
        expect(t).toContain('aria-label');
    });

    it('offers the player controls inside the tempo component and keeps its accessible group', () => {
        const t = PlaybackTempo.template;
        expect(PlaybackTempo.directives.tip).toBe(vTip);
        expect(t).toContain('data-testid="play-toggle"');
        expect(t).toContain('type="range"');
        expect(t).toContain('data-player-time');
        expect(t).toContain('player-controls');
        expect(t).toContain('aria-label="Wiedergabe"');
    });

    it('keeps the author view calm (owner Q-UX-PANEL B4/B8)', () => {
        const t = body();
        // C8-B1 M5 (owner): the technical dictation id is shown to administrators only.
        expect(t).toContain(`<details v-if="!authorView && (currentUser?.role === 'admin' || currentUser?.is_admin === true)" class="document-id">`);
        expect(t).toContain('<dl v-if="!authorView" class="document-context">');
        expect(t).toContain("ownReportDraft && !lease.writable ? '' : lease.message");
        expect(t).toContain('handmicModel && (handmicTried || !handmicModel.canPair)');
        expect(t).toContain('@click="handmicTried = true; c.handmic.pair()"');
    });

    it('keeps the typist Schreibplatz calm without removing a function (owner UX-02, Q-EDITOR)', () => {
        const t = body();
        expect(t).toContain('<span v-if="c.pedalMapped()" data-testid="pedal-status">');
        expect(t.match(/id="ccv-readonly"/g)).toHaveLength(1);
        // C8-B1: the read-only line stays for screen readers while a take or acquire button is offered.
        expect(t).toContain("'sr-only': !editAllowed && (take.may || lease.mayAcquire !== false)");
        expect(t.indexOf('id="ccv-readonly"')).toBeLessThan(t.indexOf('class="writing-surface"'));
        expect(t).toContain('(reviewLoaded && reviewList.length) || reviewMessage');
        expect(t).toContain('<span v-if="c.saver.resumePosition.value !== null" role="note">');
        expect(t).toContain('data-testid="resume"');
        const mode = t.split('data-testid="correction-mode-panel"')[1].split('</details>')[0];
        expect(t).toMatch(/<details class="panel correction-mode-panel"[^>]*:open="modeStatus === 'error' \? true : undefined"/);
        expect(mode).toContain('role="radiogroup"');
        expect(mode).toContain('Rücksprung in Sekunden');
    });
});

describe('toolbar additions for the V8 toolbar row', () => {
    it('explains the unavailable server mark and preserves the clinical transcript and selection', () => {
        const editor = fakeEditor('Text');
        editor.st.start = editor.st.end = 4;
        const toolbar = createCorrectionToolbar({ editor });
        expect(toolbar.insertMarker()).toBe(false);
        expect(editor.st).toEqual({ text: 'Text', start: 4, end: 4 });
        expect(toolbar.getState().message).toBe(TOOLBAR_TEXT.markerUnavailable);
        expect(toolbar.getState().canUndo).toBe(false);
    });

    it('blocks the marker without a lease', () => {
        const editor = fakeEditor('Text');
        const toolbar = createCorrectionToolbar({ editor, canEdit: () => false });
        expect(toolbar.insertMarker()).toBe(false);
        expect(editor.st.text).toBe('Text');
    });

    it('never writes demo text into the transcript when the marker tool is used', () => {
        const editor = fakeEditor('Text');
        editor.st.start = editor.st.end = 4;
        const toolbar = createCorrectionToolbar({ editor });
        expect(toolbar.insertMarker()).toBe(false);
        expect(editor.st.text).toBe('Text');
        expect(toolbar.getState().message).toContain('Prüfmarken');
        expect(toolbar.getState().canUndo).toBe(false);
    });

    it('renders the marker button aria-disabled and the tooltips as role=tooltip, not as title', () => {
        const t = body();
        expect(t).toMatch(/aria-disabled="true" data-tool="marker"/);
        expect(t).toContain('v-tip=');
        expect(t).not.toMatch(/\stitle="/);
        expect(typeof vTip.mounted).toBe('function');
    });

    it('reset drops undo and redo after the text was replaced from outside', () => {
        const editor = fakeEditor('alt');
        const toolbar = createCorrectionToolbar({ editor });
        editor.type('alt neu');
        toolbar.notifyChange();
        expect(toolbar.getState().canUndo).toBe(true);
        editor.type('Serverstand');
        toolbar.reset();
        expect(toolbar.getState().canUndo).toBe(false);
        expect(toolbar.undo()).toBe(false);
        expect(editor.st.text).toBe('Serverstand');
    });

    it('points the default back button to the left (C8-MIN m4)', () => {
        expect(body()).toContain('<ClinicUiIcon name="back" /><span>{{ TEXT.toWorklist }}</span>');
        expect(body()).not.toContain('arrow-right');
    });

    it('is reachable through the editor module the composed view already imports', () => {
        expect(reExported).toBe(createCorrectionToolbar);
    });
});
