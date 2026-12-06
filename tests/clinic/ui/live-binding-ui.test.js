import { describe, expect, it } from 'vitest';
import { liveDraftFence, LiveBindingRule, LiveBindingStatus } from '../../../static/js/clinic/live-binding-ui.js';

describe('clinic live-binding ui', () => {
    it('exposes visible bind and release controls without inline styles', () => {
        expect(LiveBindingStatus.template).toContain('data-testid="live-binding-status"');
        expect(LiveBindingStatus.template).toContain('Bindung lösen');
        expect(LiveBindingStatus.template).toContain('Gebunden:');
        expect(LiveBindingStatus.template).toContain('Kein Entwurf gebunden');
        expect(LiveBindingStatus.template).toContain('Nur dieser Webentwurf, keine anderen Programme.');
        expect(LiveBindingRule.template).not.toContain('Webentwurf');
        expect(LiveBindingStatus.template).not.toMatch(/\bstyle\s*=/);
        expect(LiveBindingRule.template).toContain('data-testid="live-automatic-binding"');
        expect(LiveBindingRule.template).toContain('Automatik einschalten');
        expect(LiveBindingRule.template).toContain('in dieser Ansicht');
        expect(LiveBindingRule.template).not.toMatch(/Fenster|Programm/);
        expect(LiveBindingRule.template).not.toMatch(/\bstyle\s*=/);
    });

    it('builds a fence only for a paused draft session of the same draft', () => {
        const ok = {
            state: 'PAUSED', dictation_id: 'd1', draft_id: 'd1',
            session_id: 's1', generation: 2,
        };
        expect(liveDraftFence(ok, 'd1', 'tab-a')).toEqual({
            session_id: 's1', client_id: 'tab-a', generation: 2,
        });
        expect(liveDraftFence({ ...ok, state: 'LIVE' }, 'd1', 'tab-a')).toBeNull();
        expect(liveDraftFence({ ...ok, draft_id: 'other' }, 'd1', 'tab-a')).toBeNull();
        expect(liveDraftFence({ ...ok, generation: 0 }, 'd1', 'tab-a')).toBeNull();
        expect(liveDraftFence(null, 'd1', 'tab-a')).toBeNull();
    });
});
