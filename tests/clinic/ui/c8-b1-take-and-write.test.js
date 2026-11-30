// C8-B1 (owner Q-WORKLIST-POOL): «Diktat übernehmen und schreiben» assigns and opens editable in one click.
import { describe, expect, it } from 'vitest';
import { createCorrectionViewController, CorrectionBody, TEXT } from '../../../static/js/clinic/compose-correction.js';

const D = 'd1';
const base = '/dictations/' + D;
const leases = base + '/leases';
const take = base + '/assignment/take';
const ok = (data) => ({ outcome: 'ok', status: 200, data });
const denied = { outcome: 'permission', status: 404 };

function server({ mayTake = true, member = true, mayAcquire = true, takeReply = null } = {}) {
    let holder = null;
    let generation = 0;
    let assignee = null;
    const calls = [];
    const client = {
        switchContext() {},
        async request(path, options = {}) {
            const method = options.method || 'GET';
            calls.push([method, path, options.idempotencyKey || null]);
            if (path === take && method === 'GET') return ok({ may_take: mayTake && assignee === null, member });
            if (path === take) {
                if (takeReply) return takeReply;
                if (!mayTake || assignee !== null) return { outcome: 'conflict', status: 409 };
                assignee = 7;
                return ok({ dictation_id: D, assignee_user_id: 7, etag: '"' + D + ':1"' });
            }
            if (path === leases && method === 'GET') return ok({ held: holder !== null, holder_user_id: holder, may_acquire: mayAcquire });
            if (path === leases) {
                if (!mayAcquire) return denied;
                generation += 1;
                holder = 7;
                return ok({ lease_id: 'l' + generation, generation, expires_at: new Date(Date.now() + 60000).toISOString() });
            }
            if (path === leases + '/release') { holder = null; return ok({}); }
            if (path === base + '/correction') return ok({ text: 'Synthetischer Text', text_revision_id: 'r0', etag: '"r0.g' + generation + '"' });
            if (path === base + '/detail') return ok({ dictation_id: D });
            if (path === '/templates') return ok({ items: [] });
            return denied;
        },
    };
    return { client, calls, assignee: () => assignee, writes: () => calls.filter(([m]) => m === 'POST').map(([, p]) => p) };
}

function view(s, { role = 'typist', openMode = 'correction' } = {}) {
    return createCorrectionViewController({
        client: s.client, currentUser: { id: 7, role }, dictationId: D,
        contract: 'v8', openMode, pedal: false, autosaveMs: 0,
    });
}

describe('C8-B1 take and write', () => {
    it('opens an untaken pool dictation read-only with one take action instead of the lease acquire', async () => {
        const s = server();
        const c = view(s);
        try {
            await c.start();
            expect(c.take.value.may).toBe(true);
            expect(c.editor.canEdit.value).toBe(false);
            expect(s.writes()).toEqual([]); // no automatic lease before the dictation is taken
            expect(c.leaseButtons().map((b) => b.id)).not.toContain('acquire');
        } finally {
            c.dispose();
        }
    });

    it('one click assigns the dictation, then takes the lease and makes the text editable', async () => {
        const s = server();
        const c = view(s);
        try {
            await c.start();
            expect(await c.takeAndWrite()).toBe(true);
            expect(s.writes()).toEqual([take, leases]);
            expect(s.assignee()).toBe(7);
            expect(c.editor.canEdit.value).toBe(true);
            expect(c.take.value).toMatchObject({ may: false, busy: false, message: TEXT.takeDone, error: '' });
            expect(s.calls.find(([m, p]) => m === 'POST' && p === take)[2]).toMatch(/^[0-9a-f-]{36}$/);
        } finally {
            c.dispose();
        }
    });

    it('reports plainly when another person took it first and offers no take button any more', async () => {
        const s = server({ takeReply: { outcome: 'conflict', status: 409 } });
        const c = view(s);
        try {
            await c.start();
            expect(await c.takeAndWrite()).toBe(false);
            expect(c.take.value).toMatchObject({ may: false, busy: false, error: TEXT.takeGone });
            expect(c.editor.canEdit.value).toBe(false);
            expect(s.writes()).toEqual([take]);
        } finally {
            c.dispose();
        }
    });

    it('keeps the take state closed for a member without the edit right and for non-typists', async () => {
        const reader = server({ mayTake: false, mayAcquire: false });
        const r = view(reader);
        const author = server();
        const a = view(author, { role: 'author' });
        try {
            await Promise.all([r.start(), a.start()]);
            expect(r.take.value).toMatchObject({ may: false, member: true });
            expect(await r.takeAndWrite()).toBe(false);
            expect(reader.writes()).toEqual([]);
            expect(author.calls.some(([, p]) => p === take)).toBe(false);
        } finally {
            r.dispose();
            a.dispose();
        }
    });

    it('shows the take button, the plain read-only hint and hides the technical id for non-admins', () => {
        const source = CorrectionBody.template;
        expect(TEXT.take).toBe('Diktat übernehmen und schreiben');
        expect(TEXT.readOnlyMember).toBe('Sie dürfen dieses Diktat nur lesen. Bitte melden Sie sich bei der Leitung Sekretariat.');
        expect(source).toContain('data-testid="take-and-write"');
        expect(source).toContain('take.member ? TEXT.readOnlyMember : TEXT.readOnlyAccess');
        expect(source).toContain(`<details v-if="!authorView && (currentUser?.role === 'admin' || currentUser?.is_admin === true)" class="document-id">`);
    });
});
