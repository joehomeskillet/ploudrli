import { describe, expect, it } from 'vitest';
import { LiveTransfer } from '../../../static/js/clinic/live-transfer-ui.js';

describe('clinic live-transfer ui', () => {
    it('opens transfer only after an explicit user click and states the web boundary', () => {
        expect(LiveTransfer.template).toContain('data-testid="live-transfer"');
        expect(LiveTransfer.template).toContain('Freigegebene Fassung ausgeben');
        expect(LiveTransfer.template).toContain('@click="toggle"');
        expect(LiveTransfer.template).not.toMatch(/\bstyle\s*=/);
        const panel = LiveTransfer.components.LiveTransferPanel;
        expect(panel.template).toContain('Text kopieren');
        expect(panel.template).toContain('Datei vorbereiten');
        expect(panel.template).toContain('schreibt nicht in andere Programme');
        expect(panel.template).toContain('prüft nicht, ob das Einfügen klappt');
        expect(panel.template).toContain('selbst ein');
        expect(panel.template.match(/selbst/g)).toHaveLength(2);
        expect(panel.template).not.toMatch(/\bstyle\s*=/);
    });
});
