import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
import { toViewRow } from '../../../static/js/clinic/recordings-ui.js';
import { RecordingsView, registerRecordingsView } from '../../../static/js/clinic/compose-recordings.js';

describe('recordings view component', () => {
    const tpl = RecordingsView.template;

    it('declares the open and worklist emits and German labelled controls', () => {
        expect(RecordingsView.emits).toEqual(['open', 'locate-worklist']);
        for (const text of ['t.author', 't.pool', 't.lease', 't.loadMore', 't.apply', 't.reset', 't.authorId', 't.poolId', 't.from', 't.to']) {
            expect(tpl).toContain(text);
        }
        expect(tpl).toContain('data-testid="load-more"');
        expect(tpl).toContain('@click.prevent="c.open(r)"');
    });

    it('renders three separate role cells and the fallback marker in a single responsive list', () => {
        for (const cell of ['data-cell="author"', 'data-cell="pool"', 'data-cell="lease"']) expect(tpl).toContain(cell);
        expect(tpl.match(/data-testid="fallback"/g)).toHaveLength(2);
        expect(tpl).toContain('r.fallbackTip');
        expect(tpl.match(/data-testid="open-link"/g)).toHaveLength(1);
        expect(tpl).toContain('class="record-filter-grid"');
        expect(tpl).toContain('class="record-column-head record-row-frame"');
        expect(tpl).toContain('{{ t.recordingNumber }} {{ r.reference }}');
        expect(tpl).toContain('{{ t.caseId }} {{ r.caseDisplay }}');
        expect(tpl).not.toContain('<details v-if="r.dictationId"');
        expect(tpl.indexOf('class="record-actions"')).toBeGreaterThan(tpl.indexOf('</button>', tpl.indexOf('data-testid="open-link"')));
    });

    it('keeps the visible title, workflow, processing and verified facts independent', () => {
        const item = {
            dictation_id: 'abcd1234-0000-4000-8000-00000000abcd',
            own_title: 'Testaufnahme',
            case_display: 'F-42',
            capture_label: 'Diktat 10:00',
            workflow_status: 'unknown',
            processing_status: 'FAILED',
            dictated_by: { id: 1, display_name: 'Angela' },
            staff_pools: [{ name: 'Nord' }],
        };
        const row = toViewRow(item, 1);
        expect(row).toMatchObject({
            heading: 'Testaufnahme', reference: '#abcd1234…abcd', caseDisplay: 'F-42',
            poolText: 'Nord', audience: '', originalStored: false, status: 'Status unbekannt',
            statusClass: 'neu', nextStep: 'Der nächste Schritt ist nicht bekannt',
            processing: 'Text konnte nicht erstellt werden',
        });
        expect(row.ariaLabel).toMatch(/^Testaufnahme, Aufnahmenummer #abcd1234…abcd,/);
        const shared = { ...item, original_stored: true, shared_with_staff_pools: [{ name: 'Nord' }] };
        expect(toViewRow(shared, 1)).toMatchObject({ originalStored: true, audience: 'Sie und Schreibteam Nord' });
        expect(toViewRow(shared, 2).audience).toBe('Diktierende Person und Schreibteam Nord');
        expect(toViewRow({ ...shared, recording_type: 'notiz' }, 1)).toMatchObject({
            isReport: false, audience: '', originalStored: true, nextStep: 'Nur für Sie',
        });
    });

    it('uses no hard colours, patient fields, storage or URL state', () => {
        expect(tpl).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
        expect(tpl).not.toMatch(/patient|\br\.(title|notes|name)\b|item\.(title|notes)/i);
        for (const file of ['compose-recordings.js', 'recordings-ui.js']) {
            const src = readFileSync('static/js/clinic/' + file, 'utf8');
            expect(src).not.toMatch(/localStorage|sessionStorage|indexedDB|location\.|history\./);
        }
    });

    it('setup forwards the open payload and restores scroll after mount', async () => {
        const mounted = [];
        const vue = {
            ref: (v) => ({ value: v }), reactive: (o) => o,
            onMounted: (fn) => mounted.push(fn), onBeforeUnmount: () => {}, nextTick: () => Promise.resolve(),
        };
        const client = { request: vi.fn(async () => ({ outcome: 'ok', data: { items: [{ dictation_id: 5, workflow_status: 'zu_schreiben', day: '2026-11-19', time_source: 'recorded', sort_time: '2026-11-19T08:00:00Z' }], next_cursor: null } })) };
        const emit = vi.fn();
        const state = RecordingsView.setup({ client, currentUser: { id: 1, role: 'typist' }, vue, memory: { snapshot: null }, autoStart: true }, { emit });
        state.scroller.value = { scrollTop: 0 };
        state.c.setScroll(0);
        await mounted[0]();
        state.c.open(state.c.state.rows[0]);
        expect(emit).toHaveBeenCalledWith('open', { dictationId: '5', mode: 'player' });
        state.onScroll({ target: { scrollTop: 42 } });
        expect(state.c.scrollTop()).toBe(42);
    });

    it('registers the element name used by the page', () => {
        const app = { component: vi.fn() };
        expect(registerRecordingsView(app)).toBe(app);
        expect(app.component).toHaveBeenCalledWith('clinic-recordings-view', RecordingsView);
    });
});
