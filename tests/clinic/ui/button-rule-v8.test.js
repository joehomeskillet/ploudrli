import fs from 'node:fs';
import { describe, expect, it } from 'vitest';

const read = (path) => fs.readFileSync(new URL('../../../' + path, import.meta.url), 'utf8');

describe('button rule (owner Q-BUTTONS)', () => {
    it('header, menu, tabs and icon buttons have no fixed size below 44 px', () => {
        const css = read('static/css/clinic-v8.css');
        const rules = css.match(/[^{}\n]*(top-action|button\.topavatar|v8-usermenu \.v8-item|icon-button|icon-btn|closebtn)[^{}]*\{[^}]*\}/g);
        const small = rules.filter((rule) => !rule.includes('.ui-icon') && /[{;](min-)?(width|height):(0|[1-3]\dpx|4[0-3]px)[;}]/.test(rule));
        expect(small).toEqual([]);
        // Freigabe V1 (owner correction 2026-12-04): dictation tabs are flat text tabs, the active one has a Bordeaux underline.
        expect(css).toMatch(/\.record-tabs button\{border:0;border-bottom:3px solid transparent;border-radius:0;background:transparent;/);
        expect(css).toMatch(/\.record-tabs button:is\(\.active,\[aria-current=page\]\)\{[^}]*border-bottom-color:var\(--burgundy\)/);
        expect(css).toMatch(/\.record-tabs button\{[^}]*min-height:48px/);
        expect(css).toMatch(/\.clinic-header \.topnav :is\(a,button\)\[aria-current=page\]\{[^}]*inset 0 -3px 0 var\(--burgundy\)/);
        expect(css).toMatch(/button\.topavatar\{[^}]*border:0;border-radius:50%/);
        expect(css).toMatch(/\.recorder-header \.v6-admin > summary\{[^}]*border:0;[^}]*border-radius:50%/);
        expect(css).toMatch(/\.recorder-header \.v6-admin > summary\{[^}]*min-width:var\(--ui-touch-min\)/);
        expect(css).toMatch(/\.recorder-header \.recorder-home-button\{[^}]*border:0;[^}]*background:transparent/);
    });

    it('the disclosure toggles of the recording page and the summary look like buttons', () => {
        for (const path of ['static/js/clinic/compose-recording.js', 'static/js/clinic/dictation-summary-ui.js']) {
            const tags = read(path).match(/<summary[\s>][^>]*>/g);
            expect(tags.length).toBeGreaterThan(0);
            for (const tag of tags) expect(tag).toMatch(/class="button\b/);
        }
    });

    it('makes header New Recording secondary on dictation views only (DM-06, Befund 1)', () => {
        const css = read('static/css/clinic-v8.css');
        const header = read('templates/components/header-controls.html');
        expect(css).toMatch(/\.top-action\.top-action--secondary\{background:var\(--surface\);border-color:var\(--v8-input-line\);color:var\(--v8-text\)\}/);
        expect(header).toContain("top-action--secondary");
        for (const view of ['clinic-correction', 'clinic-detail', 'clinic-private-recording', 'clinic-review', 'clinic-output', 'clinic-jobs', 'clinic-activity']) {
            expect(header).toContain(`'${view}'`);
        }
    });
});
