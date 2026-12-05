/**
 * Composed admin view "Sekretariate" (V8 P10, PAR-ADM-003).
 *
 * Staff pools (Sekretariate) are managed as their own groups, separate
 * from author pools. Existing building blocks carry the work and are not
 * re-implemented here:
 *   - pools-ui.js         createPoolsStore: membership read (GET /pools), member
 *                         add and remove with the persisted revision, the visible
 *                         removal confirmation and the version-conflict state.
 *   - accounts-ui.js      createAccountsAdmin: the account directory that backs
 *                         the member search by name (GET /admin/users).
 *   - tokens.js           status colours. api-client.js supplies the clients.
 * This module adds the pool administration calls of package v8-29 (create,
 * rename, deactivate or reactivate, validity window, usage preview) under
 * /pool-admin and the page composition.
 *
 * Rules from the page specification: users are picked by name search, never by
 * a numeric id; pools are deactivated, never deleted, and the usage preview is
 * shown before a deactivation; a pool without members is not shown as staffed;
 * a 403 shows no admin form. Deactivation never moves open dictations and never
 * changes the author of a dictation. Only counts are shown for usage; no
 * clinical data and no dictation titles. Nothing is written to browser storage.
 *
 * Contract for the mount package:
 *   AdminPoolsView                 Vue options object, props client, currentUser, userClient
 *                                  (optional, defaults to client), vue (optional)
 *   registerAdminPoolsView(app)    app.component('clinic-admin-pools-view', AdminPoolsView)
 * The account directory lives outside /api/clinic/v1 (/admin/users); the mount
 * package passes a userClient that reaches it, as for accounts-ui.js.
 */

import { adminListComponents, useAdminFormDialog } from './admin-list.js';
import { createPoolsStore } from './pools-ui.js';
import { createAccountsAdmin } from './accounts-ui.js';
import { surfaceFor } from './tokens.js';

export const COMPOSE_ADMIN_POOLS_VERSION = 1;
export const ADMIN_BASE = '/pool-admin';
export const SEARCH_LIMIT = 8;
const KIND = 'staff';

export const TEXT = Object.freeze({
    title: 'Sekretariate',
    loading: 'Laden …',
    empty: 'Noch keine Sekretariate.',
    denied: 'Keine Berechtigung für die Verwaltung der Sekretariate.',
    failed: 'Die Sekretariate konnten nicht geladen werden.',
    retry: 'Erneut versuchen',
    reload: 'Aktuellen Stand laden',
    stale: 'Der Stand ist veraltet. Bitte den aktuellen Stand laden und die Änderung wiederholen.',
    listLabel: 'Sekretariate',
    create: 'Sekretariat anlegen',
    createName: 'Name des neuen Sekretariats',
    nameLabel: 'Name',
    rename: 'Umbenennen',
    noSelection: 'Wählen Sie ein Sekretariat aus der Liste.',
    statusActive: 'Aktiv',
    statusInactive: 'Deaktiviert',
    statusOutside: 'Aktiv, derzeit nicht zuweisbar',
    validity: 'Gültigkeit',
    validFrom: 'Gültig ab',
    validTo: 'Gültig bis',
    saveValidity: 'Gültigkeit speichern',
    members: 'Mitglieder',
    noMembers: 'Das Sekretariat ist nicht besetzt und kann keine Diktate bearbeiten.',
    unknownMember: 'Unbekanntes Konto',
    memberSearch: 'Benutzer nach Name suchen',
    searchNone: 'Kein passendes aktives Konto gefunden.',
    searchUnavailable: 'Die Kontensuche ist nicht verfügbar.',
    addMember: 'Hinzufügen',
    removeMember: 'Mitglied entfernen',
    lead: 'Leitung',
    roleUnavailable: 'Rolle nicht verfügbar',
    roleFailed: 'Die Leitungsrolle konnte nicht gespeichert werden. Aktuellen Stand laden und erneut versuchen.',
    confirmRemove: 'Mitgliedschaft wirklich entfernen?',
    confirmRemoveYes: 'Ja, entfernen',
    cancel: 'Abbrechen',
    usage: 'Verwendung',
    usageOpen: 'Offene Diktate',
    usageMembers: 'Mitglieder',
    usageLinks: 'Verknüpfte Autorenpools',
    usageUnavailable: 'Die Verwendung konnte nicht geladen werden.',
    deactivate: 'Deaktivieren',
    reactivate: 'Reaktivieren',
    confirmDeactivate: 'Sekretariat deaktivieren?',
    deactivateNote: 'Das Sekretariat erhält keine neuen Diktate. Offene Diktate werden nicht automatisch umverteilt. Diktiert von bleibt unverändert.',
    deactivateYes: 'Ja, deaktivieren',
    nameRequired: 'Bitte einen Namen eingeben.',
    validityOrder: 'Das Ende der Gültigkeit muss nach dem Beginn liegen.',
    keys: 'Tastatur: Esc bricht eine offene Rückfrage ab.',
    search: 'Suche',
    searchPlaceholder: 'Sekretariat oder Mitglied …',
    resetFilter: 'Filter zurücksetzen',
    filterEmpty: 'Keine passenden Sekretariate.',
    colPool: 'Sekretariat',
    colStatus: 'Status',
    colAction: 'Aktion',
    noMembersShort: 'Keine Mitglieder',
    edit: 'Sekretariat bearbeiten',
    openDetails: 'Details öffnen',
    statPools: 'Sekretariate',
    statActive: 'Aktive Sekretariate',
    statMembers: 'Schreibkräfte',
    statEmpty: 'Ohne Mitglieder',
    delimitLink: 'Diktierende und Autorenpools',
});

const ERROR_TEXT = Object.freeze({
    name_taken: 'Dieser Name ist bereits vergeben.',
    invalid_validity: 'Die Gültigkeit ist ungültig.',
    naive_datetime: 'Die Gültigkeit ist ungültig.',
    invalid_name: 'Der Name ist ungültig.',
    pool_inactive: 'Das Sekretariat ist deaktiviert.',
    not_staff_pool: 'Das Sekretariat wurde nicht gefunden.',
    conflict: 'Der Stand ist veraltet. Bitte den aktuellen Stand laden und die Änderung wiederholen.',
});

function errorText(res) {
    return (res.code && ERROR_TEXT[res.code]) || res.message || TEXT.failed;
}

/** Active accounts whose name matches, minus the excluded ids; at most SEARCH_LIMIT. Never matches on an id. */
export function searchAccounts(accounts, query, excludeIds) {
    const needle = String(query || '').trim().toLowerCase();
    if (!needle) return [];
    const skip = new Set((excludeIds || []).map(Number));
    return (Array.isArray(accounts) ? accounts : [])
        .filter((a) => a.status === 'active' && !skip.has(Number(a.id)) && String(a.username || '').toLowerCase().includes(needle))
        .slice(0, SEARCH_LIMIT);
}

const pad = (n) => String(n).padStart(2, '0');

/** ISO instant to the local value of a datetime-local input; empty for none. */
export function toLocalInput(iso) {
    if (!iso) return '';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return '';
    return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + 'T' + pad(d.getHours()) + ':' + pad(d.getMinutes());
}

/** Local datetime-local value to an ISO instant with offset; null for empty, undefined for unparsable. */
export function fromLocalInput(value) {
    const text = String(value || '').trim();
    if (!text) return null;
    const d = new Date(text);
    return Number.isNaN(d.getTime()) ? undefined : d.toISOString();
}

/** Status of a pool row for display. */
export function poolStatus(pool) {
    if (!pool.active) return { key: 'inactive', label: TEXT.statusInactive, surface: 'warning' };
    if (!pool.routable) return { key: 'outside', label: TEXT.statusOutside, surface: 'warning' };
    return { key: 'active', label: TEXT.statusActive, surface: 'success' };
}

const styleOf = (name) => {
    const s = surfaceFor(name);
    return { background: s.background, color: s.color, border: '1px solid ' + s.border };
};

/**
 * @param {{client: {request: Function}, userClient?: {request: Function}, reactive?: Function}} options
 */
export function createAdminPoolsController(options) {
    const client = options && options.client;
    if (!client || typeof client.request !== 'function') throw new Error('client is required');
    const reactive = options.reactive || ((o) => o);
    let disposed = false;
    let selectionCount = 0;

    const state = reactive({
        status: 'idle', // idle | loading | ready | denied | error
        meta: [], // pool rows from /pool-admin/pools
        selectedId: null,
        usage: null, // counts of the selected pool
        usageFailed: false,
        confirmDeactivate: false,
        message: '',
        busy: false,
        createName: '',
        renameName: '',
        validFrom: '',
        validTo: '',
        search: '',
        filter: '',
        createOpen: false,
        detailOpen: false, // the edit dialog of the selected pool
    });
    const poolsView = reactive({ status: 'idle', revision: null, pools: { author: [], staff: [] }, pendingRemoval: null, failedWrite: null, message: '' });
    const store = createPoolsStore(client, (next) => Object.assign(poolsView, next));
    const accounts = createAccountsAdmin({ client: options.userClient || client, reactive });
    const canManageRoles = () => options.currentUser?.is_admin === true;
    const staffPool = (id) => poolsView.pools.staff.find((pool) => pool.id === id);
    const memberRole = (userId) => staffPool(state.selectedId)?.memberRoles.find((m) => m.userId === userId)?.role;

    async function setLead(userId, enabled) {
        if (!canManageRoles() || disposed || state.busy || state.status !== 'ready'
            || poolsView.status !== 'ready' || !membersOf(state.selectedId).includes(userId)
            || !['lead', 'member'].includes(memberRole(userId))) return { ok: false };
        state.busy = true;
        state.message = '';
        const poolId = state.selectedId;
        try {
            const res = await client.request(ADMIN_BASE + '/pools/staff/' + encodeURIComponent(poolId)
                + '/members/' + encodeURIComponent(userId) + '/role', {
                method: 'PUT', body: { role: enabled ? 'lead' : 'member' },
            });
            if (disposed) return { ok: false };
            if (res.outcome !== 'ok') {
                state.message = res.outcome === 'permission' ? TEXT.denied
                    : res.outcome === 'conflict' ? TEXT.stale : TEXT.roleFailed;
                return { ok: false };
            }
            await load({ silent: true });
            return { ok: state.status === 'ready' };
        } finally {
            state.busy = false;
        }
    }

    async function changeLead(userId, event) {
        const input = event.target;
        try {
            await setLead(userId, input.checked);
        } finally {
            input.checked = memberRole(userId) === 'lead';
        }
    }

    const membersOf = (id) => staffPool(id)?.memberUserIds || [];
    const selected = () => state.meta.find((p) => p.id === state.selectedId) || null;
    const nameOf = (userId) => {
        const a = accounts.state.accounts.find((x) => Number(x.id) === Number(userId));
        return a ? a.username : TEXT.unknownMember;
    };

    function rows() {
        return state.meta.map((p) => ({ ...p, memberUserIds: membersOf(p.id), status: poolStatus(p) }));
    }

    function members() {
        return membersOf(state.selectedId).map((id) => ({ id, name: nameOf(id) }));
    }

    const memberNames = (poolId) => membersOf(poolId).map((id) => nameOf(id));

    /** Rows whose pool name or member name contains the filter text (page-local, case-insensitive). */
    function visibleRows() {
        const needle = state.filter.trim().toLowerCase();
        const all = rows();
        if (!needle) return all;
        return all.filter((p) => p.name.toLowerCase().includes(needle) || memberNames(p.id).some((n) => String(n).toLowerCase().includes(needle)));
    }

    /** Counts for the KPI cards: pools, active pools, distinct members, pools without members. */
    function stats() {
        const all = rows();
        const people = new Set();
        all.forEach((p) => p.memberUserIds.forEach((id) => people.add(Number(id))));
        return { active: all.filter((p) => p.status.key === 'active').length, members: people.size, empty: all.filter((p) => !p.memberUserIds.length).length };
    }

    const countText = () => visibleRows().length + ' von ' + state.meta.length + ' Sekretariaten';

    function results() {
        return searchAccounts(accounts.state.accounts, state.search, membersOf(state.selectedId));
    }

    const searchAvailable = () => accounts.state.loaded;

    function fillForm() {
        const p = selected();
        state.renameName = p ? p.name : '';
        state.validFrom = p ? toLocalInput(p.valid_from) : '';
        state.validTo = p ? toLocalInput(p.valid_to) : '';
    }

    async function loadUsage() {
        const id = state.selectedId;
        state.usage = null;
        state.usageFailed = false;
        if (!id) return null;
        const res = await client.request(ADMIN_BASE + '/pools/' + KIND + '/' + encodeURIComponent(id) + '/usage');
        if (disposed || id !== state.selectedId) return null;
        if (res.outcome !== 'ok' || !res.data) {
            state.usageFailed = true;
            return null;
        }
        state.usage = {
            openDictations: Number(res.data.open_dictations) || 0,
            members: Number(res.data.members) || 0,
            links: Number(res.data.links) || 0,
        };
        return state.usage;
    }

    async function select(id) {
        const next = id == null ? null : String(id);
        if (next !== null && !state.meta.some((p) => p.id === next)) return false;
        selectionCount += 1;
        state.selectedId = next;
        state.confirmDeactivate = false;
        state.search = '';
        store.cancelRemoval();
        fillForm();
        await loadUsage();
        return true;
    }

    async function load(opts) {
        // A reload after a write keeps the page on screen instead of showing the loading state.
        if (!(opts && opts.silent && state.status === 'ready')) state.status = 'loading';
        state.message = '';
        const res = await client.request(ADMIN_BASE + '/pools');
        if (disposed) return res;
        if (res.outcome !== 'ok') {
            state.meta = [];
            state.selectedId = null;
            state.status = res.outcome === 'permission' ? 'denied' : 'error';
            state.message = res.outcome === 'permission' ? TEXT.denied : TEXT.failed;
            return res;
        }
        const list = res.data && Array.isArray(res.data.staff_pools) ? res.data.staff_pools : [];
        state.meta = list.map((p) => ({
            id: String(p.id), name: String(p.name || ''), active: p.active !== false, routable: p.routable !== false,
            valid_from: p.valid_from || null, valid_to: p.valid_to || null,
        }));
        const loaded = await store.load();
        if (disposed) return res;
        if (poolsView.status === 'denied') {
            state.meta = [];
            state.status = 'denied';
            state.message = TEXT.denied;
            return loaded;
        }
        if (poolsView.status !== 'ready') {
            state.status = 'error';
            state.message = TEXT.failed;
            return loaded;
        }
        if (!accounts.state.loaded) await accounts.load();
        if (state.selectedId && !state.meta.some((p) => p.id === state.selectedId)) state.selectedId = null;
        state.status = 'ready';
        fillForm();
        return res;
    }

    function refuse(message) {
        state.message = message;
        return { ok: false, message };
    }

    // One pool-admin write; reloads server state on success, keeps the form on failure.
    async function write(path, method, body) {
        if (state.busy || state.status !== 'ready') return refuse(state.message);
        state.busy = true;
        state.message = '';
        try {
            const res = await client.request(ADMIN_BASE + path, { method, body });
            if (disposed) return { ok: false };
            if (res.outcome !== 'ok') return refuse(errorText(res));
            const keep = state.selectedId;
            await load({ silent: true });
            // The list is editable while this reload is in flight. Keep a choice made then.
            if (state.selectedId === keep && keep && state.meta.some((p) => p.id === keep)) {
                fillForm();
                await loadUsage();
            }
            return { ok: true, data: res.data };
        } finally {
            state.busy = false;
        }
    }

    const poolPath = (suffix) => '/pools/' + KIND + '/' + encodeURIComponent(state.selectedId) + suffix;

    async function create() {
        const name = state.createName.trim();
        if (!name) return refuse(TEXT.nameRequired);
        const choice = selectionCount;
        const typed = state.search;
        const done = await write('/pools', 'POST', { kind: KIND, name });
        if (done.ok) {
            state.createName = '';
            state.createOpen = false;
            // Automatic open only when the admin did not choose or type during the reload.
            const untouched = selectionCount === choice && state.search === typed;
            if (untouched && done.data && done.data.id) await select(done.data.id);
        }
        return done;
    }

    async function rename() {
        const p = selected();
        const name = state.renameName.trim();
        if (!p) return refuse('');
        if (!name) return refuse(TEXT.nameRequired);
        if (name === p.name) return { ok: true, unchanged: true };
        return write(poolPath('/name'), 'PUT', { name });
    }

    async function saveValidity() {
        if (!selected()) return refuse('');
        const from = fromLocalInput(state.validFrom);
        const to = fromLocalInput(state.validTo);
        if (from === undefined || to === undefined) return refuse(ERROR_TEXT.invalid_validity);
        if (from && to && new Date(from) >= new Date(to)) return refuse(TEXT.validityOrder);
        return write(poolPath('/validity'), 'PUT', { valid_from: from, valid_to: to });
    }

    /** First step: load the usage and ask for confirmation. Nothing is changed. */
    async function requestDeactivate() {
        const p = selected();
        if (!p || !p.active) return false;
        const usage = await loadUsage();
        if (!usage) {
            refuse(TEXT.usageUnavailable);
            return false;
        }
        state.confirmDeactivate = true;
        return true;
    }

    function cancelDeactivate() {
        state.confirmDeactivate = false;
    }

    async function confirmDeactivate() {
        if (!state.confirmDeactivate) return refuse('');
        state.confirmDeactivate = false;
        return write(poolPath('/active'), 'PUT', { active: false });
    }

    async function reactivate() {
        const p = selected();
        if (!p || p.active) return refuse('');
        return write(poolPath('/active'), 'PUT', { active: true });
    }

    function syncFromStore() {
        if (poolsView.status === 'stale') state.message = TEXT.stale;
        else if (poolsView.status === 'denied') state.message = TEXT.denied;
        else if (poolsView.status === 'error') state.message = poolsView.message || TEXT.failed;
        else state.message = '';
    }

    async function addMember(userId) {
        if (state.busy || !state.selectedId || !searchAvailable()) return null;
        if (!results().some((a) => Number(a.id) === Number(userId))) return null;
        const res = await store.addMember(KIND, state.selectedId, Number(userId));
        state.search = '';
        syncFromStore();
        if (res?.outcome === 'ok') await load({ silent: true });
        await loadUsage();
        return res;
    }

    function requestRemoval(userId) {
        if (state.busy) return false;
        return store.requestRemoval(KIND, state.selectedId, userId);
    }

    async function confirmRemoval() {
        if (state.busy) return null;
        const res = await store.confirmRemoval();
        syncFromStore();
        if (res?.outcome === 'ok') await load({ silent: true });
        await loadUsage();
        return res;
    }

    function cancelRemoval() {
        store.cancelRemoval();
    }

    function openDetail(id) {
        select(id);
        state.detailOpen = true;
    }

    /** Escape or close in the edit dialog: an open question closes first, then the dialog. */
    function closeDetail(force) {
        if (!force && state.confirmDeactivate) { cancelDeactivate(); return; }
        if (!force && poolsView.pendingRemoval) { cancelRemoval(); return; }
        state.detailOpen = false;
        select(null);
    }

    function closeCreate() {
        state.createOpen = false;
    }

    /** Esc cancels an open confirmation; returns true when handled. */
    function onKey(event) {
        if (!event || event.key !== 'Escape') return false;
        if (state.confirmDeactivate) { cancelDeactivate(); return true; }
        if (poolsView.pendingRemoval) { cancelRemoval(); return true; }
        return false;
    }

    function dispose() {
        if (disposed) return;
        disposed = true;
        state.meta = [];
        state.usage = null;
        state.selectedId = null;
        state.confirmDeactivate = false;
        store.cancelRemoval();
    }

    return {
        state, poolsView, store, accounts, text: TEXT,
        load: () => load(), select, create, rename, saveValidity, requestDeactivate, cancelDeactivate, confirmDeactivate, reactivate,
        addMember, requestRemoval, confirmRemoval, cancelRemoval, openDetail, closeDetail, closeCreate, onKey, dispose,
        canManageRoles, memberRole, setLead, changeLead,
        rows, members, results, selected, searchAvailable, memberNames, visibleRows, stats, countText,
        pendingRemovalName: () => (poolsView.pendingRemoval ? nameOf(poolsView.pendingRemoval.userId) : ''),
        retryWrite: () => store.retry(),
        errorStyle: styleOf('error'),
        warningStyle: styleOf('warning'),
        badgeStyle: (pool) => styleOf(pool.status.surface),
    };
}

// Line icons of the V8 prototype (03_Prototyp/assets/ui.css icon set); decorative, the buttons carry the labels.

export const ADMIN_POOLS_TEMPLATE = `
<section class="clinic-admin-pools-view v8-page v8-admin-page cadm-list" data-admin-blueprint="ABP-01" data-testid="clinic-admin-pools-view" aria-labelledby="cap-title" @keydown="c.onKey($event)">
  <admin-page-header :title="c.text.title" title-id="cap-title">
    <template #actions>
      <button v-if="c.state.status === 'ready'" type="button" class="btn btn--primary" data-testid="create-open"
        aria-haspopup="dialog" @click="c.state.createOpen = true">{{ c.text.create }}</button>
    </template>
  </admin-page-header>
  <p v-if="c.state.status === 'loading' || c.state.status === 'idle'" role="status" aria-live="polite" class="hint" data-testid="loading-state">{{ c.text.loading }}</p>
  <p v-else-if="c.state.status === 'denied'" role="alert" class="note burgundy" data-testid="denied-state">{{ c.text.denied }}</p>
  <div v-else-if="c.state.status === 'error'" role="alert" class="note burgundy" data-testid="load-error">
    {{ c.state.message }}
    <button type="button" class="small" @click="c.load()">{{ c.text.retry }}</button>
  </div>
  <template v-else>
    <p class="sr-only">{{ c.text.keys }}</p>
    <div v-if="c.state.message && !c.state.createOpen && !c.state.detailOpen" role="alert" class="note warning" data-testid="message">
      {{ c.state.message }}
      <button type="button" class="small" @click="c.load()">{{ c.text.reload }}</button>
    </div>
    <dialog ref="createDialog" class="clinic-dialog" aria-labelledby="cap-create-title" @cancel.prevent="cancelCreate()" @keydown.stop>
      <form v-if="c.state.createOpen" :aria-label="c.text.create" data-testid="create-panel" @submit.prevent="c.create()">
        <header class="clinic-dialog__head"><div class="clinic-dialog__titles"><h2 id="cap-create-title" class="clinic-dialog__title">{{ c.text.create }}</h2></div></header>
        <div class="clinic-dialog__body">
          <div class="clinic-dialog__field">
            <label for="cap-create-name">{{ c.text.createName }}</label>
            <input id="cap-create-name" ref="createName" type="text" maxlength="100" autocomplete="off" v-model="c.state.createName">
          </div>
          <div v-if="c.state.message" role="alert" class="clinic-dialog__error" data-testid="message">
            {{ c.state.message }}
            <button type="button" class="button" @click="c.load()">{{ c.text.reload }}</button>
          </div>
        </div>
        <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
          <button type="button" class="button" @click="c.closeCreate()">{{ c.text.cancel }}</button>
          <button type="submit" class="button accent" :disabled="c.state.busy">{{ c.text.create }}</button>
        </div></footer>
      </form>
    </dialog>
    <section class="cadm-card cadm-card--zones" :aria-label="c.text.listLabel">
      <div class="cadm-card__head">
        <div class="filterbar cadm-list-filters">
          <div class="field search">
            <label for="cap-filter">{{ c.text.search }}</label>
            <input id="cap-filter" type="search" autocomplete="off" :placeholder="c.text.searchPlaceholder" v-model="c.state.filter" data-testid="pool-filter">
          </div>
          <button v-if="!c.rows().length || c.visibleRows().length" type="button" class="btn btn--ghost" data-testid="pool-filter-reset" @click="c.state.filter = ''">{{ c.text.resetFilter }}</button>
        </div>
      </div>
      <div class="cadm-card__body cadm-card__body--flush">
        <admin-list-state v-if="!c.rows().length" state="empty" icon="empty" title="Noch kein Sekretariat" data-testid="empty-state" :text="c.text.empty"></admin-list-state>
        <admin-list-state v-else-if="!c.visibleRows().length" state="no-results" icon="no-match" title="Keine Treffer" data-testid="filter-empty" :text="c.text.filterEmpty">
          <button type="button" class="btn btn--ghost" data-testid="pool-filter-reset" @click="c.state.filter = ''">{{ c.text.resetFilter }}</button>
        </admin-list-state>
        <div v-else class="table-wrap cap-list">
          <table class="cadm-list-table" role="table" :aria-label="c.text.listLabel" data-testid="pool-list">
            <thead role="rowgroup"><tr role="row">
              <th role="columnheader" scope="col">{{ c.text.colPool }}</th><th role="columnheader" scope="col">{{ c.text.members }}</th>
              <th role="columnheader" scope="col">{{ c.text.colStatus }}</th><th role="columnheader" scope="col" class="cadm-col-actions">{{ c.text.colAction }}</th>
            </tr></thead>
            <tbody role="rowgroup">
              <tr v-for="p in c.visibleRows()" :key="p.id" role="row" :data-id="p.id" :class="{ 'is-selected': c.state.selectedId === p.id }">
                <td role="cell" class="cap-identity"><strong>{{ p.name }}</strong></td>
                <td role="cell" class="wrap cap-members">
                  <span v-if="p.memberUserIds.length">{{ c.memberNames(p.id).join(', ') }}</span>
                  <span v-else class="muted">{{ c.text.noMembersShort }}</span>
                </td>
                <td role="cell"><span class="tag" :class="p.status.key === 'active' ? 'neutral' : 'wait'">{{ p.status.label }}</span></td>
                <td role="cell" class="cap-action cadm-col-actions">
                  <admin-icon-action class="cap-open icon-button" icon="edit" :label="c.text.openDetails" :aria-label="c.text.edit + ': ' + p.name"
                          :aria-current="c.state.selectedId === p.id ? 'true' : 'false'" :data-id="p.id"
                          @click="c.openDetail(p.id)"></admin-icon-action>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
      <div class="cadm-card__foot">
        <p class="result-count" aria-live="polite" data-testid="pool-count">{{ c.countText() }}</p>
        <p v-if="!c.selected() && c.visibleRows().length" class="hint" data-testid="detail-panel">{{ c.text.noSelection }}</p>
      </div>
    </section>
    <dialog ref="detailDialog" class="clinic-dialog clinic-dialog--wide" aria-labelledby="cap-detail-title" @cancel.prevent="cancelDetail()" @keydown.stop>
    <header class="clinic-dialog__head"><div class="clinic-dialog__titles"><h2 id="cap-detail-title" class="clinic-dialog__title">{{ c.selected() ? c.text.edit + ': ' + c.selected().name : c.text.edit }}</h2></div></header>
    <div v-if="c.state.detailOpen && c.selected()" class="clinic-dialog__body">
    <div v-if="c.state.message" role="alert" class="clinic-dialog__error" data-testid="message">
      {{ c.state.message }}
      <button type="button" class="button" @click="c.load()">{{ c.text.reload }}</button>
    </div>
    <aside class="grid equal" aria-labelledby="cap-detail-title" data-testid="detail-panel">
      <section class="cadm-section" :key="c.state.selectedId">
        <form class="field-grid" @submit.prevent="c.rename()">
          <div class="field full">
            <label for="cap-rename">{{ c.text.nameLabel }}</label>
            <input id="cap-rename" type="text" maxlength="100" autocomplete="off" v-model="c.state.renameName">
          </div>
          <div class="actions full"><button type="submit" class="button" :disabled="c.state.busy">{{ c.text.rename }}</button></div>
        </form>
        <details>
          <summary>Gültigkeit und Nutzung</summary>
          <fieldset class="cadm-fieldset mt-3">
            <legend>{{ c.text.validity }}</legend>
            <div class="field-grid">
              <div class="field">
                <label for="cap-valid-from">{{ c.text.validFrom }}</label>
                <input id="cap-valid-from" type="datetime-local" v-model="c.state.validFrom">
              </div>
              <div class="field">
                <label for="cap-valid-to">{{ c.text.validTo }}</label>
                <input id="cap-valid-to" type="datetime-local" v-model="c.state.validTo">
              </div>
            </div>
            <div class="actions"><button type="button" class="button" :disabled="c.state.busy" @click="c.saveValidity()">{{ c.text.saveValidity }}</button></div>
          </fieldset>
          <section class="mt-3" aria-labelledby="cap-usage-title" data-testid="usage">
            <h3 id="cap-usage-title">{{ c.text.usage }}</h3>
            <p v-if="c.state.usageFailed" class="hint">{{ c.text.usageUnavailable }}</p>
            <dl v-else-if="c.state.usage" class="keyvalues">
              <div><dt>{{ c.text.usageOpen }}</dt><dd>{{ c.state.usage.openDictations }}</dd></div>
              <div><dt>{{ c.text.usageMembers }}</dt><dd>{{ c.state.usage.members }}</dd></div>
              <div><dt>{{ c.text.usageLinks }}</dt><dd>{{ c.state.usage.links }}</dd></div>
            </dl>
          </section>
        </details>
        <div class="actions">
          <button v-if="c.selected().active" type="button" class="button danger" :disabled="c.state.busy" data-testid="deactivate" @click="c.requestDeactivate()">{{ c.text.deactivate }}</button>
          <button v-else type="button" class="button" :disabled="c.state.busy" data-testid="reactivate" @click="c.reactivate()">{{ c.text.reactivate }}</button>
        </div>
        <div v-if="c.state.confirmDeactivate" role="alertdialog" aria-modal="false" aria-labelledby="cap-deact-title" class="note warning" data-testid="deactivate-confirm">
          <p id="cap-deact-title"><strong>{{ c.text.confirmDeactivate }}</strong></p>
          <p>{{ c.text.usageOpen }}: {{ c.state.usage ? c.state.usage.openDictations : 0 }}</p>
          <p>{{ c.text.deactivateNote }}</p>
          <div class="actions">
            <button type="button" class="button" @click="c.cancelDeactivate()">{{ c.text.cancel }}</button>
            <button type="button" class="button accent" @click="c.confirmDeactivate()">{{ c.text.deactivateYes }}</button>
          </div>
        </div>
      </section>
      <section class="cadm-section" aria-labelledby="cap-members-title">
        <h3 id="cap-members-title">{{ c.text.members }}</h3>
        <ul :aria-label="c.text.members" data-testid="member-list" style="list-style: none; margin: 0; padding: 0">
          <li v-if="!c.members().length" class="hint">{{ c.text.noMembers }}</li>
          <li v-for="m in c.members()" :key="m.id" style="display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 6px 0">
            <span>{{ m.name }}</span>
            <label v-if="c.canManageRoles()" class="inline-label">
              <input type="checkbox" :checked="c.memberRole(m.id) === 'lead'"
                :disabled="c.state.busy || c.poolsView.status !== 'ready' || !['lead', 'member'].includes(c.memberRole(m.id))"
                :aria-label="c.text.lead + ': ' + m.name"
                @change="c.changeLead(m.id, $event)">
              {{ c.text.lead }}
              <small v-if="!['lead', 'member'].includes(c.memberRole(m.id))">{{ c.text.roleUnavailable }}</small>
            </label>
            <span v-else-if="c.memberRole(m.id) === 'lead'">{{ c.text.lead }}</span>
            <button type="button" class="button" :disabled="c.state.busy" :aria-label="c.text.removeMember + ': ' + m.name" :title="c.text.removeMember" @click="c.requestRemoval(m.id)">&times;</button>
          </li>
        </ul>
        <div v-if="c.poolsView.pendingRemoval" role="alertdialog" aria-modal="false" aria-labelledby="cap-rm-title" class="note warning" data-testid="remove-confirm">
          <p id="cap-rm-title"><strong>{{ c.text.confirmRemove }} {{ c.pendingRemovalName() }}</strong></p>
          <div class="actions">
            <button type="button" class="button" @click="c.cancelRemoval()">{{ c.text.cancel }}</button>
            <button type="button" class="button accent" @click="c.confirmRemoval()">{{ c.text.confirmRemoveYes }}</button>
          </div>
        </div>
        <p v-if="!c.searchAvailable()" role="status" class="hint">{{ c.text.searchUnavailable }}</p>
        <div v-else class="field" style="margin-top: 14px">
          <label for="cap-member-search">{{ c.text.memberSearch }}</label>
          <input id="cap-member-search" type="search" autocomplete="off" v-model="c.state.search">
          <ul v-if="c.state.search.trim()" :aria-label="c.text.memberSearch" data-testid="search-results" style="list-style: none; margin: 6px 0 0; padding: 0">
            <li v-if="!c.results().length" class="hint">{{ c.text.searchNone }}</li>
            <li v-for="a in c.results()" :key="a.id" style="display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 6px 0">
              <span>{{ a.username }}</span>
              <button type="button" class="button" :disabled="c.state.busy" :aria-label="c.text.addMember + ': ' + a.username" @click="c.addMember(a.id)">{{ c.text.addMember }}</button>
            </li>
          </ul>
        </div>
      </section>
    </aside>
    </div>
    <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
      <button type="button" class="button" @click="c.closeDetail(true)">Schliessen</button>
    </div></footer>
    </dialog>
    <div class="stats cadm-metrics" data-testid="pool-stats">
      <div class="stat"><span>{{ c.text.statPools }}</span><strong>{{ c.rows().length }}</strong></div>
      <div class="stat"><span>{{ c.text.statActive }}</span><strong>{{ c.stats().active }}</strong></div>
      <div class="stat"><span>{{ c.text.statMembers }}</span><strong>{{ c.stats().members }}</strong></div>
      <div class="stat"><span>{{ c.text.statEmpty }}</span><strong>{{ c.stats().empty }}</strong></div>
    </div>
    <a class="button mt-4" href="/#/verwaltung/diktierende">{{ c.text.delimitLink }}</a>
  </template>
</section>`;

export const AdminPoolsView = {
    name: 'ClinicAdminPoolsView',
    props: {
        client: { type: Object, required: true },
        userClient: { type: Object, default: null },
        currentUser: { type: Object, default: null },
        vue: { type: Object, default: null },
    },
    components: adminListComponents(globalThis.Vue || {}),
    template: ADMIN_POOLS_TEMPLATE,
    setup(props) {
        const V = props.vue || globalThis.Vue;
        if (!V) throw new Error('Vue is required to mount the admin pools view');
        const c = createAdminPoolsController({ client: props.client, userClient: props.userClient || undefined, currentUser: props.currentUser, reactive: V.reactive });
        if (typeof V.onMounted === 'function') V.onMounted(() => c.load());
        if (typeof V.onBeforeUnmount === 'function') V.onBeforeUnmount(() => c.dispose());
        const create = useAdminFormDialog(V, () => c.state.createOpen, () => c.closeCreate());
        const detail = useAdminFormDialog(V, () => c.state.detailOpen && Boolean(c.selected()), () => c.closeDetail());
        return { c, createDialog: create.dialog, cancelCreate: create.cancel, detailDialog: detail.dialog, cancelDetail: detail.cancel };
    },
};

export function registerAdminPoolsView(app) {
    app.component('clinic-admin-pools-view', AdminPoolsView);
    return app;
}
