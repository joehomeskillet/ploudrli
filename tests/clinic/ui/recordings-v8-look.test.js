import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
import { RecordingTypeDetails, RecordingsView } from '../../../static/js/clinic/compose-recordings.js';
import {
    createRecordingsController, createRecordingsMemory, dayHeading, formatLongDay, groupByDay, matchesQuery, periodOf, periodRange,
    shiftDay, toViewRow, TEXT,
} from '../../../static/js/clinic/recordings-ui.js';

const item = (id, extra) => ({
    dictation_id: id, recorded_at: '2026-11-20T08:30:00Z', time_source: 'recorded', sort_time: '2026-11-20T08:30:00Z', day: '2026-11-20',
    dictated_by: { id: 5, display_name: 'Dr. Zeller' }, staff_pools: [{ id: 2, name: 'Radiologie' }], lease_holder: null,
    processing_status: 'completed', workflow_status: 'zu_schreiben', duration_ms: 65000, case_display: 'F-77', ...extra,
});

describe('recordings prototype look (V8 P01)', () => {
    it('renders a single heading, count and recording action above day groups and rows', () => {
        const tpl = RecordingsView.template;
        for (const part of ['count-pill', 'record-filter-grid', 'record-select',
            'date-group', 'date-heading', 'group-count', 'record-group-list', 'recording-row', 'record-column-head',
            'record-author', 'record-team', 'record-subtitle', 'record-status', 'record-workflow', 'record-duration', 'record-refresh']) {
            expect(tpl).toContain(part);
        }
        expect(tpl.match(/<h1\b/g)).toHaveLength(1);
        expect(tpl.match(/data-testid="total-count"/g)).toHaveLength(1);
        expect(tpl).not.toContain('data-testid="result-count"');
        expect(tpl).not.toContain('class="eyebrow"');
        expect(tpl).toMatch(/href="\/#\/neu"[^>]*data-testid="start-recording"/);
        expect(tpl).toContain('data-testid="open-link"');
        expect(tpl).toContain('data-testid="filter-status"');
        expect(tpl).toContain('data-testid="filter-period"');
        expect(tpl).toContain('data-testid="filter-type"');
        expect(tpl).toMatch(/class="record-subtitle"[\s\S]*<RecordingTypeDetails[\s\S]*data-testid="recording-text-state"/);
        expect(RecordingTypeDetails.template).toMatch(/data-testid="recording-type"[\s\S]*data-testid="recording-routing"/);
        expect(RecordingTypeDetails.template).toContain('<path :d="r.typeIcon"');
        expect(RecordingTypeDetails.template).toContain("'fa-regular fa-envelope' : 'fa-solid fa-lock'");
    });

    it('formats day headings relative to the Zurich day', () => {
        expect(formatLongDay('2026-11-20')).toBe('Freitag, 20. November 2026');
        expect(formatLongDay('')).toBe('Ohne Datum');
        expect(dayHeading('2026-11-20', '2026-11-20')).toEqual({ title: 'Heute', caption: '20. November' });
        expect(dayHeading('2026-11-19', '2026-11-20')).toEqual({ title: 'Gestern', caption: '19. November' });
        expect(dayHeading('2026-11-10', '2026-11-20')).toEqual({ title: 'Dienstag', caption: '10. November' });
        expect(shiftDay('2026-03-01', -1)).toBe('2026-02-28');
        const groups = groupByDay([toViewRow(item(1)), toViewRow(item(2)), toViewRow(item(3, { day: '2026-11-19' }))], '2026-11-20');
        expect(groups.map((g) => [g.title, g.countText])).toEqual([['Heute', '2 Aufnahmen'], ['Gestern', '1 Aufnahme']]);
    });

    it('derives the heading, Fallnummer and fallback text of a row from contract fields only and infers no origin from time_source', () => {
        const rec = toViewRow(item(1));
        expect(rec).toMatchObject({ heading: 'Aufnahme · Freitag, 20.11.2026, 09:30', caseDisplay: 'F-77', fallbackText: '', hasLease: false });
        const imp = toViewRow(item(2, { time_source: 'imported', case_display: '', lease_holder: { id: 9, display_name: 'Frau Typ' } }));
        expect(imp).toMatchObject({ heading: 'Importdatum · Freitag, 20.11.2026, 09:30', fallbackText: 'Importdatum', hasLease: true });
        for (const row of [rec, imp, toViewRow(item(3, { time_source: 'created' }))]) {
            expect(row).not.toHaveProperty('sourceKind');
            expect(row).not.toHaveProperty('sourceLabel');
        }
        expect(RecordingsView.template).not.toMatch(/Mikrofon|sourceKind|sourceLabel/);
        expect(toViewRow(item(3, { time_source: 'created' })).fallbackText).toBe('Erstelldatum');
    });

    it('carries the author-entered title apart from the Fall-ID and renders it only when present', () => {
        const own = toViewRow(item(1, { own_title: ' Eigener Titel ' }));
        expect(own).toMatchObject({ ownTitle: 'Eigener Titel', heading: 'Eigener Titel', caseDisplay: 'F-77' });
        expect(toViewRow(item(2, { own_title: null })).ownTitle).toBe('');
        expect(toViewRow(item(3)).ownTitle).toBe('');
        expect(RecordingsView.template).toContain("r.ownTitle ? 'own-title' : null");
        expect(matchesQuery(own, 'zeller eigener')).toBe(true);
        expect(matchesQuery(toViewRow(item(2, { case_display: '', capture_label: 'Sichtbare Aufnahme' })), 'sichtbare')).toBe(true);
        expect(matchesQuery(toViewRow(item(3, { own_title: 'Sichtbarer Titel', capture_label: 'Verdeckter Titel' })), 'verdeckter')).toBe(false);
    });

    it('maps period presets to a Zurich date range and back', () => {
        expect(periodRange('today', '2026-11-20')).toEqual({ from: '2026-11-20', to: '2026-11-20' });
        expect(periodRange('week', '2026-11-20')).toEqual({ from: '2026-11-14', to: '2026-11-20' });
        expect(periodRange('month', '2026-11-20')).toEqual({ from: '2026-10-22', to: '2026-11-20' });
        expect(periodRange('all', '2026-11-20')).toEqual({ from: '', to: '' });
        expect(periodOf('', '', '2026-11-20')).toBe('all');
        expect(periodOf('2026-11-14', '2026-11-20', '2026-11-20')).toBe('week');
        expect(periodOf('2026-11-01', '', '2026-11-20')).toBe('custom');
    });

    it('searches the loaded rows by author, pool, Fall-ID and ID and reports "x von y"', async () => {
        const rows = [item(1), item(2, { dictated_by: { id: 6, display_name: 'Dr. Amrein' }, staff_pools: [], case_display: '' })];
        const client = { request: vi.fn(async () => ({ outcome: 'ok', data: { items: rows, next_cursor: null } })) };
        const c = createRecordingsController({ client, currentUser: { id: 1, role: 'typist' }, memory: createRecordingsMemory() });
        await c.start();
        expect(matchesQuery(c.state.rows[0], 'zeller radio')).toBe(true);
        expect(matchesQuery(c.state.rows[0], 'amrein')).toBe(false);
        c.state.query = 'amrein';
        expect(c.visibleRows().map((r) => r.key)).toEqual(['2']);
        expect(c.countLabel()).toBe('1 von 2 Aufnahmen');
        expect(c.state.rows).toHaveLength(2);
        expect(client.request).toHaveBeenCalledTimes(1); // the search never goes to the server
        await c.resetFilters();
        expect(c.state.query).toBe('');
    });

    it('sets a period preset on the draft and keeps "custom" for the date fields', async () => {
        const client = { request: vi.fn(async () => ({ outcome: 'ok', data: { items: [], next_cursor: null } })) };
        const c = createRecordingsController({ client, currentUser: { id: 1, role: 'typist' }, memory: createRecordingsMemory() });
        await c.start();
        c.setPeriod('week');
        expect(c.state.draft.from).not.toBe('');
        expect(c.picker.period).toBe('week');
        await c.applyFilters();
        expect(client.request.mock.calls[1][0]).toContain('from=');
        c.setPeriod('custom');
        expect(c.picker.period).toBe('custom');
        expect(c.state.draft.from).not.toBe('');
        c.setPeriod('all');
        expect(c.state.draft).toMatchObject({ from: '', to: '' });
    });
});

describe('recordings review fixes (V8 P01)', () => {
    const tpl = RecordingsView.template;
    const mk = (rows, cursor) => ({ request: vi.fn(async () => ({ outcome: 'ok', data: { items: rows, next_cursor: cursor || null } })) });
    const user = { id: 1, role: 'typist' };

    it('has no inline colour that only reads on a light surface', () => {
        expect(tpl).not.toContain('color: var(--ink)');
        expect(tpl).not.toContain('var(--ink)');
        expect(tpl).not.toMatch(/style="[^"]*(?:^|[\s;"])color\s*:/);
    });

    it('remembers the search text over open and return', async () => {
        const memory = createRecordingsMemory();
        const client = mk([item(1), item(2, { dictated_by: { id: 6, display_name: 'Dr. Amrein' } })]);
        const a = createRecordingsController({ client, currentUser: user, memory });
        await a.start();
        a.state.query = 'amrein';
        a.open(a.visibleRows()[0]);
        const b = createRecordingsController({ client, currentUser: user, memory });
        await b.start();
        expect(b.state.query).toBe('amrein');
        expect(b.visibleRows().map((r) => r.key)).toEqual(['2']);
        expect(client.request).toHaveBeenCalledTimes(1);
    });

    it('keeps load-more outside the row list and warns that the search covers loaded rows only', async () => {
        expect(tpl.indexOf('data-testid="load-more"')).toBeGreaterThan(tpl.indexOf('data-testid="cards"'));
        expect(tpl).toMatch(/<div v-if="c\.state\.loaded && c\.state\.nextCursor" class="cl-more">/);
        const c = createRecordingsController({ client: mk([item(1), item(2)], 'next'), currentUser: user, memory: createRecordingsMemory() });
        await c.start();
        expect(c.searchPartial()).toBe(false);
        c.state.query = 'kein-treffer';
        expect(c.visibleRows()).toEqual([]);
        expect(c.searchPartial()).toBe(true);
        expect(c.countLabel()).toBe('0 von 2 geladenen Aufnahmen');
        expect(tpl).toContain('t.noMatchLoaded');
        expect(tpl).toContain('data-testid="search-hint"');
        c.state.nextCursor = null;
        expect(c.searchPartial()).toBe(false);
        expect(c.countLabel()).toBe('0 von 2 Aufnahmen');
    });

    it('finds a visible title when its page loads and preserves the loaded order on reset', async () => {
        const client = mk([item(1), item(2)], 'next');
        client.request.mockResolvedValueOnce({ outcome: 'ok', data: { items: [item(1), item(2)], next_cursor: 'next' } })
            .mockResolvedValueOnce({ outcome: 'ok', data: { items: [item(3, { own_title: 'Späterer Treffer' })], next_cursor: null } });
        const c = createRecordingsController({ client, currentUser: user, memory: createRecordingsMemory() });
        await c.start();
        c.state.query = 'zeller späterer';
        expect(c.countLabel()).toBe('0 von 2 geladenen Aufnahmen');
        await c.loadMore();
        expect(c.visibleRows().map((r) => r.key)).toEqual(['3']);
        expect(c.countLabel()).toBe('1 von 3 Aufnahmen');
        expect(c.state.rows.map((r) => r.key)).toEqual(['1', '2', '3']);
        await c.resetFilters();
        expect(c.visibleRows().map((r) => r.key)).toEqual(['1', '2']);
        expect(c.state.nextCursor).toBe('next');
    });

    it('renders the group before the author, with the Diktiert-von label', () => {
        expect(tpl.indexOf('data-testid="filter-pool"')).toBeLessThan(tpl.indexOf('data-testid="filter-author"'));
        expect(TEXT.authorId).toBe('Diktiert von');
        expect(tpl).toContain('record-empty-icon');
        expect(tpl).toContain('data-cell="author"');
    });

    it('omits the fixed scope and order choices', () => {
        for (const id of ['filter-scope', 'sort-select']) {
            expect(tpl).not.toContain('data-testid="' + id + '"');
        }
    });

    it('maps workflow statuses to prototype tints and builds a label that starts with the visible heading', () => {
        expect(toViewRow(item(1, { workflow_status: 'in_bearbeitung' })).statusClass).toBe('in-arbeit');
        expect(toViewRow(item(1, { workflow_status: 'fertiggestellt' })).statusClass).toBe('erledigt');
        expect(toViewRow(item(1, { workflow_status: 'zu_schreiben' })).statusClass).toBe('neu');
        expect(toViewRow(item(1, { workflow_status: 'unbekannt' })).statusClass).toBe('neu');
        const row = toViewRow(item(1));
        expect(row.ariaLabel.startsWith(row.heading + ', Diktiert von Dr. Zeller, Sekretariat: Radiologie')).toBe(true);
        expect(row.ariaLabel).toMatch(/09:30, 01:05$/);
        expect(row.ariaLabel).not.toContain('Zu schreiben');
        expect(row.nextStep).toBe('Sekretariat ist zuständig – Sie müssen nichts tun');
        expect(tpl).toContain("'crv-workflow-' + r.key");
        expect(row.datetime).toBe('2026-11-20T08:30:00Z');
        expect(tpl).toContain(':datetime="r.datetime || null"');
        expect(tpl).toContain(':aria-label="r.ariaLabel"');
    });

    it('restores the scroll position on the element that really scrolls and stops listening on unmount', async () => {
        const mounted = []; const unmounted = [];
        const vue = { ref: (v) => ({ value: v }), reactive: (o) => o, onMounted: (f) => mounted.push(f), onBeforeUnmount: (f) => unmounted.push(f), nextTick: () => Promise.resolve() };
        const host = { scrollTop: 0, addEventListener: vi.fn(), removeEventListener: vi.fn() };
        const memory = { snapshot: { accountId: String(user.id), rows: [], nextCursor: null, filters: {}, draft: {}, query: '', scrollTop: 340 } };
        const s = RecordingsView.setup({ client: mk([]), currentUser: user, vue, memory, autoStart: true }, { emit: vi.fn() });
        s.scroller.value = host; // no DOM in the unit test: the fallback host is used
        await mounted[0]();
        expect(host.scrollTop).toBe(340);
        expect(host.addEventListener).toHaveBeenCalledWith('scroll', expect.any(Function), { passive: true });
        const listener = host.addEventListener.mock.calls[0][1];
        host.scrollTop = 500; listener();
        expect(s.c.scrollTop()).toBe(500);
        unmounted[0]();
        expect(host.removeEventListener).toHaveBeenCalledWith('scroll', listener);
    });
});

describe('recordings design package CC-05a', () => {
    const tpl = RecordingsView.template;
    const css = readFileSync('static/css/clinic-lists.css', 'utf8');
    const mk = (rows) => ({ request: vi.fn(async () => ({ outcome: 'ok', data: { items: rows, next_cursor: null } })) });
    const user = { id: 1, role: 'typist' };

    it('orders the six filters by use without removing one', () => {
        const order = ['search', 'status', 'period', 'type', 'pool', 'author']
            .map((name) => tpl.indexOf('data-testid="filter-' + name + '"'));
        expect(order.every((at) => at > 0)).toBe(true);
        expect([...order].sort((a, b) => a - b)).toEqual(order);
    });

    it('lists applied criteria as removable chips and removes them one by one', async () => {
        const client = mk([item(1)]);
        const c = createRecordingsController({ client, currentUser: user, memory: createRecordingsMemory() });
        await c.start();
        expect(c.activeCriteria()).toEqual([]);
        c.state.draft.status = 'zu_schreiben';
        c.setPeriod('week');
        await c.applyFilters();
        c.state.query = 'zeller';
        expect(c.activeCriteria().map((chip) => chip.key)).toEqual(['query', 'status', 'period']);
        expect(c.activeCriteria()[2]).toMatchObject({ label: 'Zeitraum: Letzte 7 Tage', removeLabel: 'Zeitraum: Letzte 7 Tage entfernen' });
        c.state.draft.recording_type = 'bericht'; // unapplied draft edit stays untouched
        await c.removeCriterion('period');
        expect(c.state.filters).toMatchObject({ status: 'zu_schreiben', from: '', to: '', recording_type: '' });
        expect(c.state.draft.recording_type).toBe('bericht');
        expect(c.picker.period).toBe('all');
        expect(client.request.mock.calls.at(-1)[0]).toContain('status=zu_schreiben');
        expect(client.request.mock.calls.at(-1)[0]).not.toContain('from=');
        await c.removeCriterion('query');
        expect(c.state.query).toBe('');
        expect(c.activeCriteria().map((chip) => chip.key)).toEqual(['status']);
        expect(tpl).toContain('data-testid="remove-filter"');
        expect(tpl).toContain('class="cl-sr-only"> entfernen</span>');
        expect(tpl).toContain('data-testid="recordings-sort">{{ t.sortFixed }}');
        expect(tpl).toContain('@click="removeChip(chip.key)"');
    });

    it('renders flat rows, one error dialog and one empty component without inline styles', () => {
        expect(tpl).not.toMatch(/style="/);
        expect(tpl).not.toContain('errorStyle');
        expect(tpl).toMatch(/<dialog[^>]*class="clinic-dialog" role="alertdialog" data-testid="load-error"/);
        expect(tpl).toContain('data-recordings-retry');
        expect(css).toMatch(/\.recording-row \{[^}]*min-height: var\(--ui-row-min\)/);
        expect(css).toMatch(/\.cl-alert \{[^}]*var\(--ui-danger-bg\)/);
        expect(css).toMatch(/\.record-title \{[^}]*font-weight: var\(--ui-weight-semibold\)/);
        expect(css.slice(0, css.indexOf('.cl-title:focus')).match(/font-weight:\s*(650|700)/)).toBeNull();
        expect(css).toMatch(/\.record-processing\.is-active \{[^}]*var\(--ui-info\)/);
        expect(css).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
    });

    it('gives Suche the primary width and moves secondary criteria into Weitere Filter without locking (DM-11, Befund 4)', async () => {
        expect(tpl).toContain('data-testid="more-filters-toggle"');
        expect(tpl).toContain('data-testid="more-filters-panel"');
        expect(tpl).toContain('data-testid="more-filters-count"');
        expect(tpl).toMatch(/<dialog[^>]*class="clinic-dialog" data-testid="more-filters-panel"/);
        expect(tpl.indexOf('data-testid="filter-status"')).toBeLessThan(tpl.indexOf('data-testid="more-filters-toggle"'));
        expect(tpl.indexOf('data-testid="more-filters-panel"')).toBeLessThan(tpl.indexOf('data-testid="filter-period"'));
        expect(css).toMatch(/#crv-role-filters\.record-filter-grid \{ grid-template-columns: minmax\(0, 2\.4fr\) minmax\(0, 1fr\) auto; \}/);

        const mounted = [];
        const watchers = [];
        const vue = {
            ref: (v) => ({ value: v }), reactive: (o) => o,
            watch: (source, cb) => watchers.push({ source, cb }),
            onMounted: (fn) => mounted.push(fn), onBeforeUnmount: () => {}, nextTick: () => Promise.resolve(),
        };
        const emptySetup = RecordingsView.setup({ client: mk([item(1)]), currentUser: user, vue, memory: createRecordingsMemory(), autoStart: false }, { emit: vi.fn() });
        expect(emptySetup.loadErrorDialog.value).toBeNull();
        expect(emptySetup.secondaryFilterCount()).toBe(0);

        const memory = createRecordingsMemory();
        memory.snapshot = {
            accountId: String(user.id), rows: [toViewRow(item(1), user.id)], nextCursor: null,
            filters: { author_id: '', pool_id: '2', status: '', from: '', to: '', recording_type: 'bericht' },
            draft: { author_id: '', pool_id: '2', status: '', from: '', to: '', recording_type: 'bericht' },
            query: '', period: 'all', scrollTop: 0, options: { authors: [], pools: [['2', 'Radiologie']] },
        };
        const activeSetup = RecordingsView.setup({ client: mk([item(1)]), currentUser: user, vue, memory, autoStart: true }, { emit: vi.fn() });
        await mounted[0]();
        for (const w of watchers) w.cb(w.source());
        expect(activeSetup.loadErrorDialog.value).toBeNull();
        expect(activeSetup.secondaryFilterCount()).toBe(2);
    });
});
