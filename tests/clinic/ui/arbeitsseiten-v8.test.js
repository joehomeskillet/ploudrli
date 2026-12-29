import fs from 'node:fs';
import { describe, expect, it } from 'vitest';
import { ArchiveView, archiveSummary } from '../../../static/js/clinic/compose-archive.js';
import { SETTINGS_TEMPLATE } from '../../../static/js/clinic/compose-settings.js';
import { RECORDER_ICON_KEYS } from '../../../static/js/clinic/recordings-ui.js';
import { PHASE_CAPTIONS, RECORDING_TEMPLATE } from '../../../static/js/clinic/compose-recording.js';
import { LiveView } from '../../../static/js/clinic/compose-live.js';
import { SETTINGS_TEMPLATE } from '../../../static/js/clinic/compose-settings.js';
import { ReviewView } from '../../../static/js/clinic/compose-review.js';
import { PHASES } from '../../../static/js/clinic/recorder-phases-ui.js';
import { createLiveSessionComponent } from '../../../static/js/clinic/live-session-ui.js';

const templates = {
    archive: ArchiveView.template,
    recording: RECORDING_TEMPLATE,
    live: LiveView.components.LiveBody.template,
    review: ReviewView.components.ReviewBody.template,
};

describe('V8 work pages: prototype structure', () => {
    for (const [name, template] of Object.entries(templates)) {
        it(name + ' follows the prototype page head, breadcrumb and panel structure', () => {
            expect(template).toContain('v8-page');
            if (name === 'recording') {
                for (const part of ['breadcrumb', 'pagehead', 'eyebrow', 'subline', 'head-actions']) {
                    expect(template).not.toContain(`class="${part}"`);
                }
                expect(template).not.toMatch(/class="(panel|editor-workspace)"/);
                expect(template).toContain('data-testid="rec-begin"');
                expect(template).toMatch(/<a v-if="!recorderOnly"[^>]*data-testid="mode-file"[^>]*>[\s\S]*?\{\{ c.text.modeFile \}\}/);
            } else {
                expect(template).toContain('class="breadcrumb"');
                expect(template).toContain('class="pagehead"');
                expect(template).not.toContain('class="eyebrow"');
                if (name === 'review') expect(template).not.toContain('class="subline"');
                else expect(template).toContain('class="subline"');
                expect(template).toContain('class="head-actions"');
                expect(template).toMatch(/class="(panel|editor-workspace)"/);
            }
        });

        it(name + ' styles every button with the shared button class', () => {
            const buttons = template.match(/<button[^>]*>/g) || [];
            expect(buttons.length).toBeGreaterThan(0);
            for (const tag of buttons) expect(tag).toMatch(/\sclass="[^"]*\bbutton\b/);
        });

        it(name + ' uses the clinic heading and field styles', () => {
            if (name === 'recording') {
                expect(template).toContain('<h1 id="crv-title" :class="{ \'sr-only\': !recorderScreen }">{{ recorderTitle }}</h1>');
                expect(template).toMatch(/<label for="crv-microphone">Mikrofon<\/label>\s*<select id="crv-microphone"/);
            } else {
                expect(template).not.toMatch(/class="field[ "]/);
                if (name === 'review') {
                    expect(template).toContain('<h1 id="crv-title">');
                    const css = fs.readFileSync('static/css/clinic-v8.css', 'utf8');
                    expect(css).toMatch(/h1\s*\{\s*font-size:\s*var\(--ui-font-h1\)/);
                } else {
                    expect(template).toMatch(/<h1 id="[a-z-]+" style="font-size: var\(--ui-font-h1\)/);
                }
            }
            expect(template).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
        });
    }

    it('uses Ploudrli in clinic breadcrumbs and settings hints', () => {
        for (const template of [templates.archive, templates.live, templates.review]) {
            expect(template).toContain('<span>Ploudrli</span>');
            expect(template).not.toContain('Speakr');
        }
        expect(SETTINGS_TEMPLATE).toContain('<a href="#/aufnahmen">Ploudrli</a>');
        expect(SETTINGS_TEMPLATE).not.toContain('Speakr');
        const settingsSource = fs.readFileSync(new URL('../../../static/js/clinic/compose-settings.js', import.meta.url), 'utf8');
        expect(settingsSource).toContain('Hinweise Sie in Ploudrli erhalten');
        expect(settingsSource).not.toMatch(/>\s*Speakr\s*<|in Speakr /);
    });

    it('the review page keeps the acceptance state and the confirmation dialog', () => {
        const t = templates.review;
        for (const part of ['data-testid="acceptance-state"', 'role="alertdialog"', 'data-testid="wiedervorlage"', 'data-testid="actions"', 'class="metadata"', 'class="keyvalues"']) {
            expect(t).toContain(part);
        }
    });

    it('keeps archive actions in the trailing column and gates reopening', () => {
        expect(templates.archive).toMatch(/<th scope="col"><span class="sr-only">Aktion<\/span><\/th>\s*<\/tr>/);
        expect(templates.archive).toMatch(/<td>\s*<button[^>]*data-testid="archive-open"[^>]*>[^<]*<\/button>\s*<archive-resume-action v-if="canResume\(row\)"[^>]*><\/archive-resume-action>\s*<\/td>\s*<\/tr>/);
    });

    it('distinguishes playback from resuming a recording', () => {
        expect(RECORDER_ICON_KEYS.play).not.toBe(RECORDER_ICON_KEYS.resume);
    });

    it('the live page keeps one polite live region and the saved-state label per phrase', () => {
        const t = templates.live;
        expect(t.match(/aria-live="polite"/g)).toHaveLength(1);
        expect(t).toContain('p.view.label');
        expect(t).toContain('compact-recorder');
    });

    it('the recording page keeps recorder test ids without showing the author', () => {
        const t = templates.recording;
        expect(t).not.toContain('data-testid="author"');
        expect(t.match(/data-testid="rec-begin"/g)).toHaveLength(1);
        expect(t).toMatch(/<input type="radio" name="crv-recording-purpose"[^>]*:checked="chosenType === type.id"[^>]*@change="chooseType\(type.id\)"/);
        expect(t).toMatch(/<svg[^>]*:data-clinic-icon="purposeIcons\[type.id\]"[^>]*aria-hidden="true" focusable="false"/);
        expect(t).toMatch(/<button[^>]*data-testid="rec-begin"[^>]*@click="beginRecording"/);
        expect(t).toContain(`:data-testid="'file-type-' + type.id"`);
        for (const action of ['pause', 'resume', 'stop', 'send', 'cancel']) {
            expect(t).toContain(`data-testid="rec-${action}"`);
        }
        for (const part of ['data-testid="file-upload"', 'data-testid="created"', 'data-testid="status"']) {
            expect(t).toContain(part);
        }
        const recipientSelect = /<select id="crv-send-target"[^>]*>[\s\S]*?<\/select>/;
        expect(t.match(recipientSelect)).not.toBeNull();
        expect(t).not.toMatch(/<input[^>]*readonly/);
    });
});

describe('archive summary', () => {
    const row = (author, pool, archived) => ({ dictated_by: { display_name: author }, staff_pools: [{ name: pool }], archived_at: archived });

    it('counts rows, authors and pools and finds the oldest archive date in Zurich time', () => {
        const s = archiveSummary([
            row('A', 'P1', '2026-11-17T14:08:00Z'),
            row('B', 'P2', '2026-11-12T10:41:00Z'),
            row('A', 'P1', '2026-11-16T08:20:00Z'),
        ]);
        expect(s).toEqual({ count: 3, authors: 2, pools: 2, oldest: '12.11.2026' });
    });

    it('shows dashes for an empty list or rows without data', () => {
        expect(archiveSummary([])).toEqual({ count: 0, authors: 0, pools: 0, oldest: '–' });
        expect(archiveSummary([{}, null])).toEqual({ count: 2, authors: 0, pools: 0, oldest: '–' });
        expect(archiveSummary(undefined).count).toBe(0);
    });
});

describe('recorder captions and panels', () => {
    it('names every recorder phase and every file phase', () => {
        for (const phase of [...PHASES, 'idle', 'selected']) expect(typeof PHASE_CAPTIONS[phase]).toBe('string');
    });

    it('the live session panel marks unsaved phrases with a tag class and uses button classes', () => {
        const template = createLiveSessionComponent({ computed: (fn) => ({ get value() { return fn(); } }) }).template;
        expect(template).toContain("p.state === 'final_unsaved' ? 'wait'");
        expect(template).toMatch(/<button[^>]*class="button small"/);
    });
});
