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

    it('styles .tab as a bordered button with surface background and >= 44px height', () => {
        const tab = block(/\.tab,\s*\n\.tabs > \.tab\s*\{([^}]*)\}/);
        expect(tab).toMatch(/background:\s*var\(--bg-secondary\)/);
        expect(tab).toMatch(/border:\s*1px solid var\(--border-primary\)/);
        expect(tab).toMatch(/min-height:\s*44px/);
    });
});
