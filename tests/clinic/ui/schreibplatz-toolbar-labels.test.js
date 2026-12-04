import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { describe, expect, it } from 'vitest';

import { TEXT, CorrectionView } from '../../../static/js/clinic/compose-correction.js';
import { LABELS, PlaybackTempo } from '../../../static/js/clinic/playback-tempo-ui.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '../../..');
const read = (path) => readFileSync(join(root, path), 'utf8');
const body = () => CorrectionView.components.CorrectionBody.template;

describe('Schreibplatz toolbar captions', () => {
    it('shows a short text on the frequent player controls and keeps their accessible names', () => {
        const tpl = PlaybackTempo.template;
        expect(LABELS.rewindShort).toBe('Zurück');
        expect(LABELS.skipShort).toBe('Vor');
        expect(LABELS.speedShort).toBe('Geschwindigkeit');
        expect(LABELS.rewind.startsWith(LABELS.rewindShort)).toBe(true);
        expect(LABELS.skip.startsWith(LABELS.skipShort)).toBe(true);
        expect(tpl).toContain(':aria-label="playing ? clockLabels.pause : clockLabels.play"');
        expect(tpl).toContain(':aria-label="labels.rewind"');
        expect(tpl).toContain(':aria-label="labels.skip"');
        expect(tpl).toContain(':aria-label="labels.speed"');
        expect(tpl).toContain('clockLabels.playShort');
        expect(tpl).toContain('clockLabels.pauseShort');
        expect(tpl).toContain('labels.rewindShort');
        expect(tpl).toContain('labels.skipShort');
        expect(tpl).toContain('labels.speedShort');
        expect(tpl.match(/class="tool-caption"/g)).toHaveLength(3);
        expect(tpl).toContain('class="tempo-caption"');
        expect(tpl).toContain('class="tempo-speed"');
        expect(tpl).toContain('data-testid="play-toggle"');
        expect(tpl).toContain('data-testid="tempo-select"');
        expect(tpl).toContain('@click="toggle()"');
        expect(tpl).toContain('@click="tempo.rewind(stepSeconds)"');
        expect(tpl).toContain('@click="tempo.skip(stepSeconds)"');
        expect(tpl).toContain('aria-keyshortcuts="Delete Backspace"');
        expect(tpl).not.toContain('font-size: 11px');
        expect(read('static/js/clinic/playback-tempo-ui.js')).toContain("playShort: 'Abspielen'");
        expect(read('static/js/clinic/playback-tempo-ui.js')).toContain("pauseShort: 'Pause'");
        expect(read('static/js/clinic/playback-tempo-ui.js')).toContain("play: 'Wiedergabe starten'");
        expect(read('static/js/clinic/playback-tempo-ui.js')).toContain("pause: 'Wiedergabe anhalten'");
    });

    it('names the vocabulary proposal in plain language without moving the action', () => {
        expect(TEXT.proposeWord).toBe('Wort merken');
        expect(TEXT.proposeWord).not.toMatch(/ß/);
        const tpl = body();
        expect(tpl).toContain('data-testid="propose-vocabulary" @click="proposeVocabulary">{{ TEXT.proposeWord }}</button>');
        expect(tpl).not.toContain('Vokabular vormerken');
        expect(tpl).toContain("vocabularyPending ? 'Die Stelle wird vorgemerkt …'");
    });

    it('captions undo and save in the symbol toolbar and leaves rare tools as icons', () => {
        const tpl = body();
        const bar = tpl.slice(tpl.indexOf('data-testid="toolbar"'), tpl.indexOf('data-testid="search-panel"'));
        const buttons = bar.match(/<button[\s\S]*?<\/button>/g);
        const captioned = buttons.filter((button) => button.includes('class="tool-caption"'));
        expect(captioned).toHaveLength(2);
        expect(captioned[0]).toContain('data-tool="undo"');
        expect(captioned[0]).toContain('{{ TEXT.undo }}');
        expect(captioned[0]).toContain(':aria-label="TEXT.undo"');
        expect(captioned[1]).toContain('data-testid="save"');
        expect(captioned[1]).toContain('{{ TEXT.save }}');
        expect(captioned[1]).toContain(':aria-label="dirty ? TEXT.saveDirty : TEXT.save"');
        expect(TEXT.undo).toBe('Rückgängig');
        expect(TEXT.save).toBe('Speichern');
        for (const tool of ['redo', 'paragraph', 'marker', 'template', 'search', 'replace', 'upper-case', 'lower-case', 'fontDown', 'fontUp', 'focus', 'shortcuts']) {
            const button = buttons.find((item) => item.includes(`data-tool="${tool}"`) || (tool === 'shortcuts' && item.includes('data-tool="shortcuts"')));
            expect(button, tool).toBeTruthy();
            expect(button).not.toContain('tool-caption');
            expect(button).toContain('aria-label');
        }
        expect(bar.match(/v-tip=/g).length).toBeGreaterThanOrEqual(buttons.length);
    });

    it('lets the captioned bar wrap from 1280 px without a fixed icon width', () => {
        const css = read('static/css/clinic-v8.css');
        expect(css).toContain('.v8-ui .compact-player{flex-wrap:wrap;max-width:100%;min-width:0}');
        expect(css).toContain('.v8-ui .player-controls{flex-wrap:wrap;max-width:100%;min-width:0}');
        expect(css).toContain('.v8-ui .symbol-toolbar{max-width:100%;min-width:0}');
        expect(css).toContain('.v8-ui :is(.compact-player,.symbol-toolbar) .icon-button:has(.tool-caption){width:auto;height:auto;min-width:var(--v8-action-min,44px);min-height:var(--v8-action-min,44px)');
        expect(css).toContain('font-size:var(--ui-font-control-scalable)');
        expect(css).toContain('.v8-ui .compact-player .tempo-speed{display:inline-flex;align-items:center;gap:var(--ui-space-2);max-width:100%;flex:none}');
    });
});
