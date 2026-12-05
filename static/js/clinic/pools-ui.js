/**
 * Author pool and staff pool management (PAR-ADM-002, PAR-ADM-003).
 *
 * Both pool types are listed and edited separately; a user may belong to
 * several pools of either type. Removal needs a visible confirmation. Every
 * write carries the persisted revision (expected_revision); a conflict keeps
 * the newer server state and never overwrites it. Clinical data and
 * membership lists stay in memory only (no browser storage).
 *
 * Server reads use GET /pools and writes use PUT /pools/<kind>/<pool_id> with
 * the full membership set via the shared api client. Colours come only from the token contract.
 */

import { surfaceFor } from './tokens.js';

export const POOL_TYPES = Object.freeze({
    author: Object.freeze({ kind: 'author', listKey: 'author_pools' }),
    staff: Object.freeze({ kind: 'staff', listKey: 'staff_pools' }),
});

const LABELS = {
    'clinic.pools.title': 'Pools verwalten',
    'clinic.pools.description': 'Autorenpools und Sekretariate mit ihren Mitgliedern. Änderungen gelten sofort und werden mit dem Stand abgeglichen.',
    'clinic.pools.leadTitle': 'Meine Teams',
    'clinic.pools.leadDescription': 'Hier sehen Sie die Zahlen für die Sekretariate, die Sie leiten.',
    'clinic.pools.openDictations': 'Offene Diktate',
    'clinic.pools.linkedAuthorPools': 'Zugeordnete Diktierteams',
    'clinic.pools.usageUnavailable': 'Nutzungszahlen konnten nicht geladen werden.',
    'clinic.pools.loading': 'Teams werden geladen …',
    'clinic.pools.reloaded': 'Aktueller Stand geladen.',
    'clinic.pools.authorTeams': 'Diktierteams',
    'clinic.pools.staffTeams': 'Sekretariate',
    'clinic.pools.noTeams': 'Keine Teams vorhanden.',
    'clinic.pools.noPools': 'Keine Pools vorhanden.',
    'clinic.pools.userId': 'Kontonummer',
    'clinic.pools.author': 'Autorenpools',
    'clinic.pools.staff': 'Sekretariate',
    'clinic.pools.members': 'Mitglieder',
    'clinic.pools.add': 'Mitglied hinzufügen',
    'clinic.pools.addLabel': 'Kontonummer des neuen Mitglieds',
    'clinic.pools.remove': 'Entfernen',
    'clinic.pools.confirmRemove': 'Mitgliedschaft wirklich entfernen?',
    'clinic.pools.confirm': 'Ja, entfernen',
    'clinic.pools.cancel': 'Abbrechen',
    'clinic.pools.reload': 'Aktuellen Stand laden',
    'clinic.pools.retry': 'Erneut versuchen',
    'clinic.pools.empty': 'Keine Mitglieder',
    'clinic.pools.stale': 'Laden Sie die Pools neu und wiederholen Sie die Änderung.',
    'clinic.pools.revision': 'Stand',
};

export function label(key) {
    if (Object.hasOwn(LABELS, key)) return LABELS[key];
    const i18n = typeof window !== 'undefined' ? window.i18n : undefined;
    if (i18n && typeof i18n.t === 'function') {
        const text = i18n.t(key);
        if (text && text !== key) return text;
    }
    return key;
}

function newId() {
    const c = globalThis.crypto;
    if (c && typeof c.randomUUID === 'function') return c.randomUUID();
    return 'xxxxxxxx-xxxx-4xxx-8xxx-xxxxxxxxxxxx'.replace(/x/g, () => Math.floor(Math.random() * 16).toString(16));
}

function normalize(list) {
    return (Array.isArray(list) ? list : []).map((pool) => ({
        id: String(pool.id),
        name: String(pool.name || ''),
        memberUserIds: Array.isArray(pool.member_user_ids) ? pool.member_user_ids.slice() : [],
        memberRoles: Array.isArray(pool.members) ? pool.members.map(({ user_id, role }) => ({ userId: user_id, role })) : [],
    }));
}

/**
 * @param {{request: Function, command: Function}} client  createClinicApiClient()
 * @param {Function} [onChange]
 * @param {{readOnly?: boolean}} [options]
 */
export function createPoolsStore(client, onChange, { readOnly = false } = {}) {
    const state = {
        status: 'idle', // idle | loading | ready | denied | stale | error
        revision: null,
        pools: { author: [], staff: [] },
        pendingRemoval: null, // {type, poolId, userId}
        failedWrite: null, // kept for retry with the same idempotency key
        message: '',
    };
    const emit = () => { if (typeof onChange === 'function') onChange(state); };

    function fail(res) {
        state.message = res.message;
        if (res.outcome === 'conflict') state.status = 'stale';
        else if (res.outcome === 'permission') state.status = 'denied';
        else state.status = 'error';
        emit();
        return res;
    }

    async function load(showConfirmation = false) {
        state.status = 'loading';
        state.message = '';
        emit();
        const res = await client.request('/pools');
        if (res.outcome !== 'ok') return fail(res);
        const data = res.data || {};
        const author = normalize(data[POOL_TYPES.author.listKey]);
        const staff = normalize(data[POOL_TYPES.staff.listKey]);
        if (readOnly) {
            // /pools exposes the viewer's own role; only led staff pools need a counts request.
            await Promise.all(staff.filter((pool) => pool.memberRoles.some(({ role }) => role === 'lead'))
                .map(async (pool) => {
                    const usage = await client.request('/pool-admin/pools/staff/' + encodeURIComponent(pool.id) + '/usage');
                    pool.usage = usage.outcome === 'ok' && usage.data ? usage.data : null;
                }));
        }
        state.revision = Number.isInteger(data.revision) ? data.revision : 0;
        state.pools.author = author;
        state.pools.staff = staff;
        state.pendingRemoval = null;
        state.failedWrite = null;
        state.status = 'ready';
        if (readOnly && showConfirmation) state.message = label('clinic.pools.reloaded');
        emit();
        return res;
    }

    function find(type, poolId) {
        if (!Object.prototype.hasOwnProperty.call(POOL_TYPES, type)) return null;
        return state.pools[type].find((p) => p.id === poolId) || null;
    }

    async function send(write) {
        if (readOnly) return null;
        const res = await client.request(write.path, { method: 'PUT', body: write.body, idempotencyKey: write.key });
        if (res.outcome === 'ok') {
            state.failedWrite = null;
            return load();
        }
        // Network/unknown: keep the write so retry() reuses request id and key.
        state.failedWrite = res.outcome === 'network' || res.outcome === 'UNKNOWN' ? write : null;
        return fail(res);
    }

    function save(type, pool, memberUserIds) {
        if (readOnly || !POOL_TYPES[type] || !pool || state.revision === null) return Promise.resolve(null);
        const requestId = newId();
        return send({
            key: requestId,
            path: '/pools/' + POOL_TYPES[type].kind + '/' + encodeURIComponent(pool.id),
            body: { expected_revision: state.revision, name: pool.name, member_user_ids: memberUserIds },
        });
    }

    return {
        state,
        load,
        reload: load,
        addMember(type, poolId, userId) {
            const pool = find(type, poolId);
            if (!pool || !Number.isInteger(userId) || userId < 1 || pool.memberUserIds.includes(userId)) {
                return Promise.resolve(null);
            }
            return save(type, pool, pool.memberUserIds.concat(userId));
        },
        requestRemoval(type, poolId, userId) {
            const pool = find(type, poolId);
            if (readOnly || !pool || !pool.memberUserIds.includes(userId)) return false;
            state.pendingRemoval = { type, poolId, userId };
            emit();
            return true;
        },
        cancelRemoval() {
            state.pendingRemoval = null;
            emit();
        },
        confirmRemoval() {
            const p = state.pendingRemoval;
            if (!p) return Promise.resolve(null);
            const pool = find(p.type, p.poolId);
            state.pendingRemoval = null;
            if (!pool) return Promise.resolve(null);
            return save(p.type, pool, pool.memberUserIds.filter((id) => id !== p.userId));
        },
        retry() {
            return state.failedWrite ? send(state.failedWrite) : Promise.resolve(null);
        },
    };
}

/** Keyboard: Escape cancels a pending removal; returns true when handled. */
export function handleKey(store, event) {
    if (event && event.key === 'Escape' && store.state.pendingRemoval) {
        store.cancelRemoval();
        return true;
    }
    return false;
}

export function statusSurface(state) {
    const map = { ready: 'success', loading: 'processing', stale: 'warning', denied: 'error', error: 'error' };
    return surfaceFor(map[state.status] || 'normal');
}

export const POOLS_TEMPLATE = `
<section class="pools-ui cadm-section" :aria-labelledby="titleId || 'pools-title'" @keydown="onKey">
  <header class="cadm-panel__head">
    <div>
      <h2 v-if="!titleId" id="pools-title" class="cadm-title">{{ label(readOnly ? 'clinic.pools.leadTitle' : 'clinic.pools.title') }}</h2>
      <p class="cadm-desc">{{ label(readOnly ? 'clinic.pools.leadDescription' : 'clinic.pools.description') }}</p>
    </div>
    <div class="cadm-panel__tools">
      <button type="button" class="btn btn--ghost min-h-12" :disabled="readOnly && state.status === 'loading'" @click="store.reload(true)"><i data-clinic-icon="reload" aria-hidden="true"></i><span>{{ label('clinic.pools.reload') }}</span></button>
      <button type="button" class="btn btn--primary" v-if="!readOnly && state.failedWrite" @click="store.retry()">{{ label('clinic.pools.retry') }}</button>
    </div>
  </header>
  <p role="status" aria-live="polite" :class="readOnly && state.status === 'ready' && !state.message ? 'sr-only' : 'cadm-status'" :style="surfaceStyle">
    <span v-if="!readOnly">{{ label('clinic.pools.revision') }}: {{ state.revision === null ? '–' : state.revision }}</span>
    <span v-if="readOnly && state.status === 'loading'">{{ label('clinic.pools.loading') }}</span>
    <span v-else-if="state.status === 'stale'">{{ label('clinic.pools.stale') }}</span>
    <span v-else>{{ state.message }}</span>
  </p>
  <section v-for="type in (!readOnly || state.status === 'ready' ? ['author', 'staff'] : [])" :key="type" class="cadm-section" :aria-labelledby="'pools-' + type">
      <component :is="titleId ? 'h2' : 'h3'" :id="'pools-' + type" class="cadm-subtitle">{{ label(readOnly ? (type === 'author' ? 'clinic.pools.authorTeams' : 'clinic.pools.staffTeams') : (type === 'author' ? 'clinic.pools.author' : 'clinic.pools.staff')) }}
      <span class="pill-status pill-status--pending">{{ state.pools[type].length }}</span></component>
      <p v-if="state.status === 'ready' && !state.pools[type].length" class="cadm-empty">{{ label(readOnly ? 'clinic.pools.noTeams' : 'clinic.pools.noPools') }}</p>
    <div class="cadm-cards">
      <article v-for="pool in state.pools[type]" :key="pool.id" class="cadm-section">
        <component :is="titleId ? 'h3' : 'h4'" class="cadm-card__title">{{ pool.name }}</component>
        <ul v-if="readOnly && pool.usage" class="cadm-chips">
          <li class="cadm-chip">{{ label('clinic.pools.members') }}: {{ pool.usage.members }}</li>
          <li class="cadm-chip">{{ label('clinic.pools.openDictations') }}: {{ pool.usage.open_dictations }}</li>
          <li class="cadm-chip">{{ label('clinic.pools.linkedAuthorPools') }}: {{ pool.usage.links }}</li>
        </ul>
        <p v-else-if="readOnly && pool.usage === null" class="cadm-hint">{{ label('clinic.pools.usageUnavailable') }}</p>
        <ul v-if="!readOnly" class="cadm-chips" :aria-label="label('clinic.pools.members')">
          <li v-if="!pool.memberUserIds.length" class="cadm-chip cadm-chip--empty">{{ label('clinic.pools.empty') }}</li>
          <li v-for="uid in pool.memberUserIds" :key="uid" class="cadm-chip">
            <span>{{ memberLabel(uid) }}</span>
            <button type="button" class="btn btn--quiet btn--sm" :title="label('clinic.pools.remove')" :aria-label="label('clinic.pools.remove') + ': ' + memberLabel(uid)" @click="store.requestRemoval(type, pool.id, uid)"><i data-clinic-icon="close" aria-hidden="true"></i></button>
          </li>
        </ul>
        <form v-if="!readOnly" class="cadm-inline" @submit.prevent="addFromDraft(type, pool.id)">
          <div class="cadm-field">
            <label :for="'pools-add-' + pool.id">{{ label('clinic.pools.addLabel') }}</label>
            <input :id="'pools-add-' + pool.id" class="field" type="number" min="1" step="1" inputmode="numeric" v-model="drafts[pool.id]">
          </div>
          <button type="submit" class="btn btn--ghost">{{ label('clinic.pools.add') }}</button>
        </form>
      </article>
    </div>
  </section>
  <div v-if="!readOnly && state.pendingRemoval" role="alertdialog" aria-modal="false" aria-labelledby="pools-confirm" class="banner banner--warn cadm-dialog">
    <p id="pools-confirm">{{ label('clinic.pools.confirmRemove') }}</p>
    <button type="button" class="btn btn--danger btn--sm" @click="store.confirmRemoval()">{{ label('clinic.pools.confirm') }}</button>
    <button type="button" class="btn btn--ghost btn--sm" @click="store.cancelRemoval()">{{ label('clinic.pools.cancel') }}</button>
  </div>
</section>`;

/** Vue component definition; pass the Vue global (window.Vue) and an api client. */
export function createPoolsComponent(Vue, client, { readOnly = false, accountName = () => null } = {}) {
    return {
        template: POOLS_TEMPLATE,
        props: { titleId: { type: String, default: null } },
        setup() {
            const state = Vue.reactive({ status: 'idle', revision: null, pools: { author: [], staff: [] }, pendingRemoval: null, failedWrite: null, message: '' });
            const store = createPoolsStore(client, (next) => Object.assign(state, next), { readOnly });
            const surfaceStyle = Vue.computed(() => {
                if (state.status === 'ready') return {};
                const s = statusSurface(state);
                return { background: s.background, color: s.color, borderColor: s.border };
            });
            const drafts = Vue.reactive({});
            function addFromDraft(type, poolId) {
                const userId = Number(drafts[poolId]);
                drafts[poolId] = '';
                return store.addMember(type, poolId, userId);
            }
            Vue.onMounted(() => store.load());
            const memberLabel = (id) => accountName(id) || label('clinic.pools.userId') + ' ' + id;
            return { state, store, label, surfaceStyle, drafts, addFromDraft, memberLabel, readOnly, onKey: (e) => handleKey(store, e) };
        },
    };
}
