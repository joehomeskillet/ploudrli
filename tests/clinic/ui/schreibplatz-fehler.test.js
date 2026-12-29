import { readFileSync } from 'node:fs';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { createReviewViewController } from '../../../static/js/clinic/compose-review.js';
import { WorklistView, createWorklistViewController } from '../../../static/js/clinic/compose-worklist.js';
import { createWorkflowActions } from '../../../static/js/clinic/workflow-actions-ui.js';
import { CorrectionBody } from '../../../static/js/clinic/compose-correction.js';

const ok = (data) => ({ outcome: 'ok', status: 200, data });
const fail = (outcome, status, message = 'm') => ({ outcome, status, code: null, message });
const lease = () => ok({ lease_id: 'L1', generation: 1, expires_at: new Date(Date.now() + 600000).toISOString() });
const method = (options) => String(options?.method || 'GET').toUpperCase();
const deferred = () => { let resolve; const promise = new Promise((r) => { resolve = r; }); return { promise, resolve }; };

afterEach(() => vi.unstubAllGlobals());

describe('Prüfung: Diktatwechsel mit gehaltener Bearbeitung', () => {
    it('wechselt den Kontext erst, wenn die Freigabe beantwortet ist', async () => {
        const release = deferred();
        const log = [];
        const client = {
            request: vi.fn(async (path, options) => {
                log.push(method(options) + ' ' + path);
                if (path.endsWith('/leases/release')) return release.promise;
                if (path.endsWith('/leases') && method(options) === 'POST') return lease();
                return ok({ items: [] });
            }),
            command: vi.fn(),
            switchContext: vi.fn((next) => log.push('switch ' + next.dictationId)),
        };
        const open = (dictationId) => createReviewViewController({ client, dictationId, currentUser: { id: 7 } });
        const first = open('d1');
        await first.start();
        await first.editor.acquire();
        first.dispose();
        const second = open('d2');
        const started = second.start();
        await new Promise((resolve) => setTimeout(resolve, 0));
        expect(client.switchContext.mock.calls.map(([next]) => next.dictationId)).not.toContain('d2');
        release.resolve(ok({}));
        await started;
        expect(log.indexOf('switch d2')).toBeGreaterThan(log.indexOf('POST /dictations/d1/leases/release'));
        second.dispose();
    });
});

describe('Arbeitsliste: Zeilenwechsel bei fehlgeschlagener Freigabe', () => {
    const row = (id) => ({ dictation_id: id, status: 'zu_schreiben', revision: 3, etag: '"' + id + ':3"', allowed_actions: [] });

    async function switched() {
        const releases = [fail('network', 0), ok({})];
        const calls = [];
        const client = {
            request: vi.fn(async (path, options) => {
                calls.push(method(options) + ' ' + path);
                if (path.endsWith('/leases/release')) return releases.shift();
                if (path.endsWith('/leases') && method(options) === 'POST') return lease();
                if (path.startsWith('/worklist/rows')) return ok({ items: [row('1'), row('2')], total: 2 });
                if (path.startsWith('/worklist/layout')) return ok({ version: 1, layout: { version: 1, columns: [], sort: [], group_by: [] } });
                return ok({ items: [] });
            }),
            command: vi.fn(),
            switchContext: vi.fn(),
        };
        const c = createWorklistViewController({
            client, currentUser: { id: 7, role: 'staff' }, storage: null, intervalMs: 0, heartbeatMs: 600000,
            fetchChanges: vi.fn(async () => ok({ changes: [], next_cursor: 'c1', has_more: false })),
        });
        await c.start();
        c.select(c.worklist.rows.value[0]);
        await c.leaseRun.acquire();
        c.select(c.worklist.rows.value[1]);
        await new Promise((resolve) => setTimeout(resolve, 0));
        const released = () => calls.filter((x) => x === 'POST /dictations/1/leases/release').length;
        return { c, released };
    }

    it('meldet den Fehler und gibt über «Erneut freigeben» frei', async () => {
        const { c, released } = await switched();
        expect(c.stuckLeases.value.map((s) => s.id)).toEqual(['1']);
        expect(WorklistView.template).toContain('data-testid="release-failed"');
        await c.retryRelease('1');
        expect(released()).toBe(2);
        expect(c.stuckLeases.value).toEqual([]);
        c.dispose();
    });

    it('zeigt beim Zurückwechseln «Erneut freigeben» in der Vorschau', async () => {
        const { c, released } = await switched();
        c.select(c.worklist.rows.value[0]);
        expect(c.stuckLeases.value).toEqual([]);
        expect(c.leaseState.value.releaseUnconfirmed).toBe(true);
        await c.leaseRun.release();
        expect(released()).toBe(2);
        expect(c.leaseState.value.releaseUnconfirmed).toBe(false);
        c.dispose();
    });
});

describe('Workflow: Antwort nach neu geladenem Stand', () => {
    const state = (etag) => ({ dictationId: 'd1', etag, revision: 3, allowedActions: ['archive', 'request_delete'], binding: {} });

    it.each([
        ['archive', fail('conflict', 409)],
        ['request_delete', ok({ applied: true })],
    ])('schreibt die Antwort von %s nicht in den neuen Stand', async (action, answer) => {
        const post = deferred();
        const wf = createWorkflowActions({ client: { request: () => post.promise, command: vi.fn() } });
        wf.load(state('"a"'));
        wf.request(action);
        const sent = wf.confirm();
        wf.load(state('"b"'));
        post.resolve(answer);
        expect(await sent).toBeNull();
        expect(wf.state).toMatchObject({ stale: false, error: null, notice: null, deletionRequested: false, busy: false });
    });

    it('fragt für einen geschlossenen Dialog keine Übersetzung ab', () => {
        const t = vi.fn((key) => key);
        vi.stubGlobal('window', { i18n: { t } });
        const wf = createWorkflowActions({ client: {} });
        expect([wf.confirmText(null), wf.confirmButtonLabel(null), wf.confirmText('bogus')]).toEqual(['', '', '']);
        expect(t).not.toHaveBeenCalled();
    });
});

describe('Schreibplatz: Kürzel in anderen Eingabefeldern', () => {
    function view() {
        const ref = (value) => ({ value });
        const vue = { ref, shallowRef: ref, reactive: (value) => value, computed: (fn) => ({ get value() { return fn(); } }) };
        const client = { request: vi.fn(async () => ok({})), command: vi.fn(), switchContext: vi.fn() };
        const ui = CorrectionBody.setup({ client, dictationId: 'd1', currentUser: { id: 7 }, vue, active: true });
        ui.finishWorkflow.state.allowed = ['release'];
        const open = vi.fn();
        ui.finishOptions.value = { open, onKeydown: vi.fn() };
        const press = (target, key = 'Enter', mods = { altKey: true, shiftKey: true }) => {
            const ownerDocument = { hasFocus: () => true };
            const event = { key, ...mods, target, preventDefault: vi.fn(), stopPropagation: vi.fn(),
                currentTarget: { ownerDocument, contains: () => true } };
            ui.onSectionKeydown(event);
            return event;
        };
        return { ui, open, press };
    }

    it('lässt Fertigstellen im Suchfeld aus, im Diktatfeld bleibt es', () => {
        const { ui, open, press } = view();
        const search = press({ tagName: 'INPUT', type: 'text', closest: () => null });
        expect(open).not.toHaveBeenCalled();
        expect(search.preventDefault).not.toHaveBeenCalled();
        const area = { tagName: 'TEXTAREA', closest: () => null };
        ui.setTextEl(area);
        press(area);
        expect(open).toHaveBeenCalledOnce();
    });

    it('lässt Fertigstellen auch in einem Dialogfeld aus', () => {
        const { open, press } = view();
        press({ tagName: 'TEXTAREA', closest: (selector) => (selector === 'dialog' ? {} : null) });
        expect(open).not.toHaveBeenCalled();
    });

    it('lässt Kürzel auf Reglern und F-Tasten im Suchfeld unverändert', () => {
        const { open, press } = view();
        press({ tagName: 'INPUT', type: 'range', closest: () => null });
        expect(open).toHaveBeenCalledOnce();
        const event = press({ tagName: 'INPUT', type: 'text', closest: () => null }, 'F5', {});
        expect(event.preventDefault).toHaveBeenCalled();
    });
});

describe('Schreibplatz: Speichern bei Konflikt', () => {
    it('ist gesperrt und verweist auf die Konfliktwahl', () => {
        const template = readFileSync(new URL('../../../static/js/clinic/compose-correction.js', import.meta.url), 'utf8');
        const button = template.split('\n').filter((line) => line.includes('data-testid="save"') || line.includes('save-button')
            || line.includes('saveDirty : TEXT.save')).join(' ');
        expect(button).toContain("saveState === 'conflict' || Boolean(fileAction)");
        expect(button).toContain("saveState === 'conflict' ? 'ccv-conflict-hint' : null");
        expect(template).toContain('id="ccv-conflict-hint"');
    });
});

describe('Sprachkatalog', () => {
    const keys = ['workflow.group.correction', 'workflow.group.acceptance', 'workflow.group.release', 'workflow.group.archive',
        'workflow.group.delete_request', 'workflow.action.release', 'vocabulary.title', 'vocabulary.propose'];
    it.each(['de', 'en'])('%s enthält die fehlenden Schlüssel', (locale) => {
        const catalog = JSON.parse(readFileSync(new URL('../../../static/locales/' + locale + '.json', import.meta.url), 'utf8'));
        for (const key of keys) expect(key.split('.').reduce((node, part) => node?.[part], catalog.clinic), key).toBeTruthy();
    });
});
