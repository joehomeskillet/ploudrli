import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { describe, expect, it, vi } from 'vitest';
import { createPoolsComponent, createPoolsStore, handleKey, label, statusSurface, POOLS_TEMPLATE } from '../../../static/js/clinic/pools-ui.js';

const ok = (data) => ({ outcome: 'ok', data });
const bad = (outcome) => ({ outcome, message: 'm' });
const SNAP = (rev) => ok({
    revision: rev,
    author_pools: [{ id: 'a1', name: 'Autoren A', member_user_ids: [1, 2] }],
    staff_pools: [{ id: 's1', name: 'Schreibdienst', member_user_ids: [2] }],
});

function setup(writeResults, rev = 3) {
    const client = {
        request: vi.fn(async (path, opts) => (opts && opts.method === 'PUT'
            ? (writeResults.shift() || ok({}))
            : SNAP(rev))),
        command: vi.fn(),
    };
    const writes = () => client.request.mock.calls.filter((c) => c[1] && c[1].method === 'PUT');
    return { client, writes, store: createPoolsStore(client) };
}

const src0 = () => readFileSync(new URL('../../../static/js/clinic/pools-ui.js', import.meta.url), 'utf8');

describe('pools ui', () => {
    it('lists both pool types separately with the persisted revision', async () => {
        const { store, client } = setup([]);
        await store.load();
        expect(client.request.mock.calls).toEqual([['/pools']]);
        expect(store.state.revision).toBe(3);
        expect(store.state.pools.author.map((p) => p.id)).toEqual(['a1']);
        expect(store.state.pools.staff.map((p) => p.id)).toEqual(['s1']);
        expect(store.state.pools.author[0].memberUserIds).toEqual([1, 2]);
    });

    it('loads usage only for staff pools the viewer leads and never sends a write in read-only mode', async () => {
        const usage = { members: 3, open_dictations: 0, links: 1 };
        const client = { request: vi.fn()
            .mockResolvedValueOnce(ok({ ...SNAP(3).data, staff_pools: [
                { id: 'led/1', name: 'Nord', member_user_ids: [2], members: [{ user_id: 2, role: 'lead' }] },
                { id: 'led-2', name: 'Süd', member_user_ids: [2], members: [{ user_id: 2, role: 'lead' }] },
                { id: 'member-1', name: 'West', member_user_ids: [2], members: [{ user_id: 2, role: 'member' }] },
            ] }))
            .mockResolvedValueOnce(ok(usage))
            .mockResolvedValueOnce(bad('permission')) };
        const store = createPoolsStore(client, undefined, { readOnly: true });
        await store.load();
        expect(store.state.status).toBe('ready');
        expect(store.state.pools.staff.map((pool) => pool.usage)).toEqual([usage, null, undefined]);
        expect(await store.addMember('staff', 'led/1', 9)).toBeNull();
        expect(store.requestRemoval('staff', 'led/1', 2)).toBe(false);
        expect(await store.confirmRemoval()).toBeNull();
        expect(await store.retry()).toBeNull();
        expect(client.request.mock.calls).toEqual([
            ['/pools'], ['/pool-admin/pools/staff/led%2F1/usage'], ['/pool-admin/pools/staff/led-2/usage'],
        ]);
    });

    it('allows the same user in several pools and adds a membership', async () => {
        const { store, client, writes } = setup([]);
        await store.load();
        await store.addMember('staff', 's1', 1);
        const [path, opts] = writes()[0];
        expect(path).toBe('/pools/staff/s1');
        expect(opts.body).toEqual({ expected_revision: 3, name: 'Schreibdienst', member_user_ids: [2, 1] });
        expect(typeof opts.idempotencyKey).toBe('string');
        expect(client.command).not.toHaveBeenCalled();
    });

    it('needs a visible confirmation before removing, and cancel sends nothing', async () => {
        const { store, writes } = setup([]);
        await store.load();
        expect(store.requestRemoval('author', 'a1', 2)).toBe(true);
        expect(store.state.pendingRemoval).toEqual({ type: 'author', poolId: 'a1', userId: 2 });
        expect(handleKey(store, { key: 'Escape' })).toBe(true);
        expect(store.state.pendingRemoval).toBeNull();
        expect(writes()).toHaveLength(0);
        store.requestRemoval('author', 'a1', 2);
        await store.confirmRemoval();
        const [path, opts] = writes()[0];
        expect(path).toBe('/pools/author/a1');
        expect(opts.body.member_user_ids).toEqual([1]);
    });

    it('stale revision keeps newer state and does not overwrite', async () => {
        const { store, writes } = setup([bad('conflict')]);
        await store.load();
        store.requestRemoval('author', 'a1', 1);
        await store.confirmRemoval();
        expect(store.state.status).toBe('stale');
        expect(store.state.pools.author[0].memberUserIds).toEqual([1, 2]);
        expect(writes()).toHaveLength(1);
        expect(store.state.failedWrite).toBeNull();
        expect(statusSurface(store.state).status).toBe('warning');
    });

    it('unauthorized write is denied without retry state', async () => {
        const { store } = setup([bad('permission')]);
        await store.load();
        await store.addMember('author', 'a1', 9);
        expect(store.state.status).toBe('denied');
        expect(store.state.failedWrite).toBeNull();
    });

    it('network failure retries with the same request id', async () => {
        const { store, writes } = setup([bad('network'), ok({})]);
        await store.load();
        await store.addMember('author', 'a1', 9);
        expect(store.state.status).toBe('error');
        await store.retry();
        const [first, second] = writes();
        expect(second[0]).toBe(first[0]);
        expect(second[1].body).toEqual(first[1].body);
        expect(second[1].idempotencyKey).toBe(first[1].idempotencyKey);
        expect(store.state.status).toBe('ready');
    });

    it('ignores duplicate or invalid additions', async () => {
        const { store, writes } = setup([]);
        await store.load();
        await store.addMember('author', 'a1', 1);
        await store.addMember('author', 'a1', 0);
        await store.addMember('other', 'a1', 5);
        expect(writes()).toHaveLength(0);
    });

    it.each([true, false])('mounts the pool panel with readOnly=%s', async (readOnly) => {
        const vueSource = new URL('../../../static/vendor/js/vue.global.js', import.meta.url);
        const Vue = runInNewContext(readFileSync(vueSource, 'utf8') + '\nVue', { console });
        const node = (tag = '', text = '') => ({ tag, text, children: [], addEventListener() {} });
        const remove = (item) => {
            const siblings = item.parent.children;
            siblings.splice(siblings.indexOf(item), 1);
        };
        const insert = (item, parent, before) => {
            item.parent = parent;
            parent.children.splice(before ? parent.children.indexOf(before) : parent.children.length, 0, item);
        };
        const renderer = Vue.createRenderer({
            createElement: (tag) => node(tag), createText: (text) => node('', text), createComment: () => node(),
            setText: (item, text) => { item.text = text; },
            setElementText: (item, text) => { item.text = text; item.children = []; },
            patchProp: () => {}, insert, remove, parentNode: (item) => item.parent,
            nextSibling: (item) => item.parent.children[item.parent.children.indexOf(item) + 1] || null,
            insertStaticContent(text, parent, before) {
                const item = node('', text);
                insert(item, parent, before);
                return [item, item];
            },
        });
        const client = { request: vi.fn()
            .mockResolvedValueOnce(ok({ ...SNAP(3).data, staff_pools: [{
                ...SNAP(3).data.staff_pools[0], members: [{ user_id: 2, role: 'lead' }],
            }] }))
            .mockResolvedValueOnce(ok({ members: 3, open_dictations: 0, links: 1 })) };
        const component = createPoolsComponent(Vue, client, readOnly ? { readOnly } : undefined);
        const root = node();
        const app = renderer.createApp({ ...component, render: Vue.compile(component.template, { decodeEntities: (raw) => raw }) });
        const flatten = (item) => [item, ...item.children.flatMap(flatten)];
        app.mount(root);
        try {
            await vi.waitFor(() => expect(flatten(root).some((item) => item.text === 'Schreibdienst')).toBe(true));
            const nodes = flatten(root);
            expect(nodes.filter((item) => item.tag === 'form' || item.tag === 'input')).toHaveLength(readOnly ? 0 : 4);
            expect(nodes.filter((item) => item.tag === 'button')).toHaveLength(readOnly ? 1 : 6);
            const text = nodes.map((item) => item.text).join(' ');
            if (readOnly) {
                expect(text).toContain('Meine Teams');
                expect(text).toContain('Mitglieder: 3');
                expect(text).toContain('Offene Diktate: 0');
                expect(text).toContain('Zugeordnete Diktierteams: 1');
            } else {
                expect(text).toContain('Mitglied hinzufügen');
                expect(text).not.toContain('Offene Diktate');
            }
        } finally {
            app.unmount();
        }
    });

    it('has german labels, accessible markup, no hex colours and no storage', () => {
        expect(label('clinic.pools.confirmRemove')).toContain('entfernen');
        expect(POOLS_TEMPLATE).toContain('role="alertdialog"');
        expect(POOLS_TEMPLATE).toContain('aria-live="polite"');
        expect(POOLS_TEMPLATE).toContain('addFromDraft');
        expect(POOLS_TEMPLATE).toContain('<label :for="\'pools-add-\'');
        expect(src0()).not.toMatch(/save_(author|staff)_pool/);
        const src = readFileSync(new URL('../../../static/js/clinic/pools-ui.js', import.meta.url), 'utf8');
        expect(src).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
        expect(src).not.toMatch(/localStorage|sessionStorage|indexedDB/);
    });
});
