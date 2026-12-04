import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const css = readFileSync(new URL('../../../static/css/primitives.css', import.meta.url), 'utf8');

function block(pattern) {
    const m = css.match(pattern);
    expect(m).not.toBe(null);
    return m[1];
}

describe('primitives.css Q-BUTTONS & primary-action contract', () => {
    it('enforces >= 44px targets on .btn, .btn--sm, .btn--icon, and .btn--icon.btn--sm', () => {
        const btn = block(/(?:^|\n)\.btn\s*\{([^}]*)\}/);
        expect(btn).toMatch(/min-height:\s*44px/);

        const sm = block(/(?:^|\n)\.btn--sm\s*\{([^}]*)\}/);
        expect(sm).toMatch(/min-height:\s*44px/);

        const icon = block(/(?:^|\n)\.btn--icon\s*\{([^}]*)\}/);
        expect(icon).toMatch(/width:\s*44px/);
        expect(icon).toMatch(/min-width:\s*44px/);
        expect(icon).toMatch(/min-height:\s*44px/);

        const iconSm = block(/(?:^|\n)\.btn--icon\.btn--sm\s*\{([^}]*)\}/);
        expect(iconSm).toMatch(/width:\s*44px/);
        expect(iconSm).toMatch(/min-width:\s*44px/);
        expect(iconSm).toMatch(/min-height:\s*44px/);
    });

    it('keeps >= 44px touch targets inside the 768px media query', () => {
        const mobile = block(/@media \(max-width: 768px\)\s*\{([\s\S]*?)\n\}/);
        // Only button and tab rules: .field and .toggle are outside this contract.
        expect(mobile).not.toMatch(/\.(btn|tab)[^{}]*\{[^}]*(width|height):\s*(28|32|36|40)px/);
        expect(mobile).toMatch(/\.btn\s*\{[^}]*min-height:\s*44px/);
        expect(mobile).toMatch(/\.btn--sm\s*\{[^}]*min-height:\s*44px/);
        expect(mobile).toMatch(/\.btn--icon\s*\{[^}]*min-height:\s*44px/);
    });

    it('raises buttons, tabs and the close button to the 48px touch minimum on coarse pointers', () => {
        const coarse = block(/Raises the 44px floor[^\n]*\n@media \(pointer: coarse\)\s*\{([\s\S]*?)\n\}/);
        for (const selector of ['.btn', '.btn.btn--icon', '.btn.header-action.btn--icon', '.tab', '.modal-close']) {
            expect(coarse).toContain(selector);
        }
        expect(coarse).toMatch(/min-height:\s*var\(--ui-touch-min, 48px\)/);
    });

    it('gives .btn--quiet a visible border and surface background', () => {
        const quiet = block(/(?:^|\n)\.btn--quiet\s*\{([^}]*)\}/);
        expect(quiet).toMatch(/background:\s*var\(--bg-secondary\)/);
        expect(quiet).toMatch(/border-color:\s*var\(--border-primary\)/);
    });

    it('uses the burgundy accent token on .btn--primary', () => {
        const primary = block(/(?:^|\n)\.btn--primary\s*\{([^}]*)\}/);
        expect(primary).toMatch(/background:\s*var\(--burgundy/);
        expect(primary).toMatch(/border-color:\s*var\(--burgundy/);
    });

    it('gives .modal-close >= 44px dimensions, border, and surface background', () => {
        const close = block(/(?:^|\n)\.modal-close\s*\{([^}]*)\}/);
        expect(close).toMatch(/min-width:\s*44px/);
        expect(close).toMatch(/min-height:\s*44px/);
        expect(close).toMatch(/border:\s*1px solid var\(--border-primary\)/);
        expect(close).toMatch(/background:\s*var\(--bg-secondary\)/);
    });

    // V1 (orchestrator release 2026-12-04): the former assertion pinned the rejected box look
    // (surface background, 1px frame). Replaced by the flat tab contract; the 44px floor stays.
    it('styles .tab as a flat text tab with a 3px accent underline and >= 44px height', () => {
        const tab = block(/\.tab,\s*\n\.tabs > \.tab\s*\{([^}]*)\}/);
        expect(tab).toMatch(/background:\s*transparent/);
        expect(tab).toMatch(/border:\s*0;/);
        expect(tab).toMatch(/border-bottom:\s*var\(--ui-focus-width, 3px\) solid transparent/);
        expect(tab).toMatch(/border-radius:\s*0/);
        expect(tab).toMatch(/font-weight:\s*var\(--ui-weight-body, 400\)/);
        expect(tab).toMatch(/min-height:\s*var\(--ui-control-min, 44px\)/);
        expect(tab).not.toMatch(/var\(--bg-(secondary|tertiary)\)|1px solid/);

        const active = block(/\.tab\.is-active,\s*\n\.tabs > \.tab\.is-active,\s*\n\.tabs > \.tab\[aria-selected="true"\]\s*\{([^}]*)\}/);
        expect(active).toMatch(/border-bottom-color:\s*var\(--brand-accent/);
        expect(active).toMatch(/font-weight:\s*var\(--ui-weight-semibold, 600\)/);
        expect(active).not.toMatch(/background|box-shadow/);
    });

    it('keeps the hover and disabled states of .tab flat', () => {
        expect(css).toMatch(/\.tab:hover:not\(:disabled\)[^{]*\{[^}]*border-bottom-color:/);
        const hover = block(/\.tab:hover:not\(:disabled\):not\(\[aria-disabled="true"\]\),\s*\n\.tabs > \.tab:hover:not\(:disabled\):not\(\[aria-disabled="true"\]\)\s*\{([^}]*)\}/);
        expect(hover).not.toMatch(/background/);
        expect(css).toMatch(/\.tab:disabled,\s*\n\.tab\[aria-disabled="true"\]\s*\{[^}]*cursor:\s*not-allowed/);
    });

    it('uses only the weights 400 and 600 (DM-05)', () => {
        const weights = [...css.matchAll(/font-weight:\s*([^;]+);/g)].map((m) => m[1].trim());
        const bad = weights.filter((w) => !/^(400|600|var\(--ui-weight-(body|semibold), (400|600)\))$/.test(w));
        expect(bad).toEqual([]);
    });

    it('draws the focus ring 3px wide and 3px off the edge on buttons, tabs and fields (DM-17)', () => {
        const ring = block(/\.field:focus-visible,\s*\n\.btn:focus-visible,\s*\n\.tab:focus-visible,\s*\n\.toggle:focus-visible,\s*\n\.modal-close:focus-visible\s*\{([^}]*)\}/);
        expect(ring).toMatch(/outline:\s*var\(--ui-focus-width, 3px\) solid var\(--border-focus\)/);
        expect(ring).toMatch(/outline-offset:\s*var\(--ui-focus-offset, 3px\)/);
        expect(css).not.toMatch(/outline:\s*2px solid var\(--border-focus\)/);
    });

    it('gives .field and .field--sm the 44px control height and a text size of 14px or more', () => {
        const field = block(/(?:^|\n)\.field\s*\{([^}]*)\}/);
        expect(field).toMatch(/min-height:\s*var\(--ui-control-min, 44px\)/);
        const sm = block(/(?:^|\n)\.field--sm\s*\{([^}]*)\}/);
        expect(sm).toMatch(/min-height:\s*var\(--ui-control-min, 44px\)/);
        expect(css).toMatch(/--fs-meta:\s*var\(--ui-font-meta, 14px\)/);
        expect(css).toMatch(/--fs-label:\s*var\(--ui-label-min, 12px\)/);
    });

    it('shows a busy .btn as loading and keeps the disabled state', () => {
        expect(css).toMatch(/\.btn\[aria-busy="true"\], \.btn\.is-loading\s*\{[^}]*cursor:\s*progress/);
        expect(css).toMatch(/\.btn:disabled, \.btn\.is-disabled\s*\{[^}]*cursor:\s*not-allowed/);
    });
});
