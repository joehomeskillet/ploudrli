import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { describe, expect, it } from 'vitest';

import { TEXT, CorrectionView } from '../../../static/js/clinic/compose-correction.js';
import { CorrectionEditor, LABELS } from '../../../static/js/clinic/correction-editor-ui.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '../../..');
const compose = readFileSync(join(root, 'static/js/clinic/compose-correction.js'), 'utf8');
const body = () => CorrectionView.components.CorrectionBody.template;

describe('Schreibplatz player bar (template .pp-player)', () => {
    it('keeps play, skip, time, slider and speed, and names the recording kind', () => {
        const tpl = body();
        expect(tpl).toContain('class="player compact-player"');
        expect(tpl).toContain(":class=\"'schreibplatz-player'\"");
        expect(tpl).toContain('data-testid="player-bar"');
        expect(tpl).toContain('<PlaybackTempo ');
        expect(tpl).toContain('class="schreibplatz-player-kind"');
        expect(TEXT.playerKind).toBe('Diktat');
        expect(TEXT.listenKind).toBe('Aufnahme');
        expect(TEXT.playerKind).not.toMatch(/ß/);
        expect(TEXT.listenKind).not.toMatch(/ß/);
        expect(tpl).toContain('openMode === \'player\' ? TEXT.listenKind : TEXT.playerKind');
        expect(tpl).toContain('data-testid="player-move"');
        expect(tpl).toContain('data-testid="highlight-toggle"');
        expect(tpl).toContain('data-testid="follow-toggle"');
    });

    it('styles only the Schreibplatz bar from tokens, with a 3 px focus ring and no hidden speed', () => {
        const css = compose.slice(compose.indexOf('const LOCAL_CSS'), compose.indexOf('const LOCAL_CSS_ID'));
        expect(css).toContain('.schreibplatz-player{display:flex');
        expect(css).toContain('background:var(--ui-surface)');
        expect(css).toContain('border:var(--ui-border-width) solid var(--ui-border)');
        expect(css).toContain('border-radius:var(--ui-radius-md)');
        expect(css).toContain('min-height:var(--ui-control-min)');
        expect(css).toContain('min-height:var(--ui-touch-min)');
        expect(css).toContain('outline:var(--ui-focus-width) solid var(--ui-focus)');
        expect(css).toContain('outline-offset:var(--ui-focus-offset)');
        expect(css).toContain('accent-color:var(--ui-text-muted)');
        expect(css).toContain('font-variant-numeric:tabular-nums');
        expect(css).not.toMatch(/\.schreibplatz-player[^{]*select\{[^}]*display:\s*none/);
        expect(css).not.toMatch(/\.tempo-speed\{[^}]*display:\s*none/);
        expect(css).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
    });

    it('replaces the native audio controls in the correction editor with the same bar', () => {
        const tpl = CorrectionEditor.template;
        expect(tpl).toContain('class="player compact-player schreibplatz-player"');
        expect(tpl).toContain('<audio');
        expect(tpl).not.toContain('controls');
        expect(tpl).toContain('<PlaybackTempo ');
        expect(tpl).toContain('LABELS.playerKind');
        expect(LABELS.playerKind).toBe('Diktat');
        expect(CorrectionEditor.components.PlaybackTempo).toBeTruthy();
    });
});
