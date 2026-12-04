/**
 * Composed clinic recordings view (V8 P01 Aufnahmen): one responsive list of
 * record rows in a pending section and day groups (the grid of .recording-row changes at the
 * prototype breakpoints). The server filters and sorts; only the free-text
 * search runs client-side over the loaded rows. Mounting into the page and the shared api-client
 * come from the page (package v8-03). Opening a row emits `open` with
 * { dictationId, mode }, the payload of the worklist.
 *
 * The list shows approved titles. Case numbers remain searchable, and identifiers
 * are displayed in the authorized details view.
 * Colours come from tokens.js. Nothing is written to browser storage or URLs.
 */

import {
    PERIODS, RECORDINGS_PAGE_SIZE, RECORDING_TYPES, TEXT, createRecordingsController, createRecordingsMemory, formatDay,
    recordingTypePresentation,
} from './recordings-ui.js';

export const COMPOSE_RECORDINGS_VERSION = 1;
export { RECORDINGS_PAGE_SIZE, createRecordingsController, createRecordingsMemory };

/** Use the same title in the row and its accessible name. */
export function recordingLabel(row) {
    return row.heading;
}

export const RecordingTypeDetails = {
    props: { kind: String },
    computed: {
        r() { return recordingTypePresentation(this.kind); },
    },
    template: `
      <template v-if="r.typeLabel">
        <span class="record-subtitle-item" data-testid="recording-type">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
               stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">
            <path :d="r.typeIcon" />
          </svg>
          {{ r.typeLabel }}
        </span>
        <span class="record-subtitle-item" data-testid="recording-routing">
          <i :class="r.isReport ? 'fa-regular fa-envelope' : 'fa-solid fa-lock'" aria-hidden="true"></i>
          {{ r.routingLabel }}
        </span>
      </template>`,
};

export const RecordingsView = {
    name: 'ClinicRecordingsView',
    components: { RecordingTypeDetails },
    emits: ['open'],
    props: {
        client: { type: Object, required: true },
        currentUser: { type: Object, required: true },
        startSelection: { type: Promise, default: null },
        vue: { type: Object, default: null },
        memory: { type: Object, default: null },
        returnContext: { type: Object, default: null },
        autoStart: { type: Boolean, default: true },
    },
    setup(props, ctx) {
        const c = createRecordingsController({
            client: props.client,
            currentUser: props.currentUser,
            startSelection: props.startSelection,
            vue: props.vue || undefined,
            memory: props.memory || undefined,
            pendingFirst: true,
            captureWindow: () => captureWindow(),
            onOpen: (payload) => ctx?.emit?.('open', payload),
        });
        const V = props.vue || (typeof window !== 'undefined' ? window.Vue : null);
        if (!V) throw new Error('Vue is required to mount the recordings view');
        const scroller = V.ref(null);
        const root = V.ref(null);
        const trashDialog = V.ref(null);
        const loadErrorDialog = V.ref(null);
        const trashItems = V.ref([]);
        const trashBusy = V.ref(false);
        const trashError = V.ref('');

        async function loadTrash() {
            trashBusy.value = true;
            trashError.value = '';
            const result = await props.client.request('/recordings/trash');
            trashBusy.value = false;
            if (result.outcome === 'ok' && Array.isArray(result.data?.items)) trashItems.value = result.data.items;
            else trashError.value = 'Der Papierkorb konnte nicht geladen werden.';
        }

        function openTrash() {
            trashDialog.value?.showModal();
            void loadTrash();
        }

        async function restore(row) {
            if (trashBusy.value) return;
            trashBusy.value = true;
            trashError.value = '';
            const result = await props.client.request('/recordings/' + encodeURIComponent(row.dictation_id) + '/restore', { method: 'POST' });
            trashBusy.value = false;
            if (result.outcome !== 'ok') {
                trashError.value = 'Die Aufnahme konnte nicht wiederhergestellt werden.';
                return;
            }
            trashItems.value = trashItems.value.filter(item => item.dictation_id !== row.dictation_id);
            await V.nextTick();
            const dialog = trashDialog.value;
            (dialog?.querySelector('li button:not(:disabled)') || dialog?.querySelector('button[autofocus]'))?.focus();
            await c.refresh({ afterMutation: true });
        }

        const onScroll = (event) => c.setScroll(event && event.target ? event.target.scrollTop : 0);
        // The V8 shell scrolls its content area (or the document), not the list: find the element that really scrolls.
        let host = null;
        let starting = true;
        const isWindow = (h) => typeof window !== 'undefined' && h === window;
        const hostScrollTop = () => (isWindow(host) ? window.scrollY : host.scrollTop);
        const onHostScroll = () => c.setScroll(hostScrollTop());
        const findHost = () => {
            const start = root.value;
            if (start && typeof getComputedStyle === 'function') {
                for (let n = start.parentElement; n; n = n.parentElement) {
                    const oy = getComputedStyle(n).overflowY;
                    if (oy === 'auto' || oy === 'scroll') return n;
                }
                return typeof window !== 'undefined' ? window : null;
            }
            return scroller.value || null;
        };
        const restoreScroll = () => {
            if (!host) return;
            if (isWindow(host)) window.scrollTo(0, c.scrollTop());
            else host.scrollTop = c.scrollTop();
        };
        const rowsIn = (list) => Array.from(list.querySelectorAll('[data-recording-id]'));
        const findRow = (list, id) => id && rowsIn(list).find(row => row.dataset.recordingId === id);
        const rowButton = (row, action) => Array.from(row?.querySelectorAll('[data-row-action]:not(:disabled)') || [])
            .find(button => button.dataset.rowAction === action);
        const hostTop = () => isWindow(host) ? 0 : host.getBoundingClientRect().top;
        function captureReturn(payload) {
            const snapshot = props.memory?.snapshot;
            const list = root.value;
            if (!snapshot || !list || !host) return null;
            const row = findRow(list, String(payload.dictationId));
            if (!row) return null;
            // c.open has already persisted filters and pages before emitting; read the real scroller now.
            c.setScroll(hostScrollTop());
            return { snapshot: { ...props.memory.snapshot }, action: 'open', rowTop: row.getBoundingClientRect().top - hostTop() };
        }

        function restoreReturn(context) {
            const list = root.value;
            if (!list?.isConnected || !host || context !== props.returnContext || !context.canRestore()) return;
            const heading = list.querySelector('#crv-title');
            const focused = document.activeElement;
            if (focused && ![document.body, document.documentElement, host, heading].includes(focused)) return;
            const row = findRow(list, context.id);
            if (row && Number.isFinite(context.rowTop)) {
                c.setScroll(hostScrollTop() + row.getBoundingClientRect().top - hostTop() - context.rowTop);
            }
            restoreScroll();
            const button = rowButton(row, context.action) || rowButton(row, 'open');
            const target = button || heading;
            target?.focus({ preventScroll: true });
            if (!button) target?.scrollIntoView({ block: 'nearest', behavior: 'instant' });
            c.setScroll(hostScrollTop());
        }

        function captureWindow() {
            const list = root.value;
            if (!list || !host || starting) return;
            const focus = document.activeElement;
            const focusRow = focus?.closest('[data-recording-id]');
            const action = focusRow && list.contains(focusRow) ? focus.dataset.rowAction : null;
            const bounds = isWindow(host) ? { top: 0, bottom: window.innerHeight } : host.getBoundingClientRect();
            const inView = (row) => {
                const box = row.getBoundingClientRect();
                return box.bottom > bounds.top && box.top < bounds.bottom;
            };
            const anchor = action && inView(focusRow) ? focusRow : rowsIn(list).find(inView);
            const top = anchor?.getBoundingClientRect().top;
            const offset = hostScrollTop();
            const listControlFocused = focus?.matches('[data-recordings-retry], [data-testid="load-more"]');
            return async () => {
                await V.nextTick();
                if (!active.value || root.value !== list) return;
                const replacement = findRow(list, anchor?.dataset.recordingId);
                c.setScroll(replacement ? hostScrollTop() + replacement.getBoundingClientRect().top - top : offset);
                restoreScroll();
                c.setScroll(hostScrollTop());
                if (document.activeElement !== document.body || (!action && !listControlFocused)) return;
                const button = rowButton(findRow(list, focusRow?.dataset.recordingId), action);
                (button || list.querySelector('[data-recordings-refresh]'))?.focus({ preventScroll: true });
            };
        }
        const active = V.ref(false);
        const pageVisible = V.ref(typeof document !== 'undefined' && !document.hidden);
        const visibilityChanged = () => { pageVisible.value = !document.hidden; };
        const shouldPoll = () => active.value && pageVisible.value && !c.state.denied
            && c.visibleRows().some(row => row.processingActive);
        if (props.autoStart && typeof V.watch === 'function') {
            let pending = false;
            V.watch(shouldPoll, (enabled, previous, onCleanup) => {
                if (!enabled) return;
                const timer = setInterval(async () => {
                    if (pending || !shouldPoll()) return;
                    pending = true;
                    try { await c.refreshIfChanged(shouldPoll); }
                    finally { pending = false; }
                }, 5000); // Same cadence as the active job queue.
                onCleanup(() => clearInterval(timer));
            });
        }
        if (typeof V.onMounted === 'function' && props.autoStart) {
            V.onMounted(async () => {
                active.value = true;
                host = findHost();
                if (typeof document !== 'undefined') document.addEventListener('visibilitychange', visibilityChanged);
                const context = props.returnContext;
                if (context && props.memory?.snapshot?.error) {
                    props.memory.snapshot = { ...props.memory.snapshot, error: null };
                }
                const started = c.start();
                // start already refreshes on a local revision change. Otherwise revalidate the same
                // loaded window once on return, since the row could have disappeared elsewhere.
                await (context && c.state.loaded && !c.state.loading ? c.refresh() : started);
                if (typeof V.nextTick === 'function') await V.nextTick();
                if (!active.value) return;
                starting = false;
                host = findHost();
                if (host && typeof host.addEventListener === 'function') host.addEventListener('scroll', onHostScroll, { passive: true });
                if (context) restoreReturn(context);
                else restoreScroll();
            });
        }
        if (typeof V.onActivated === 'function' && props.autoStart) {
            V.onActivated(() => {
                active.value = true;
                void c.refreshIfChanged();
            });
        }
        if (typeof V.onDeactivated === 'function') V.onDeactivated(() => { active.value = false; });
        if (typeof V.onBeforeUnmount === 'function') {
            V.onBeforeUnmount(() => {
                active.value = false;
                if (typeof document !== 'undefined') document.removeEventListener('visibilitychange', visibilityChanged);
                if (host && typeof host.removeEventListener === 'function') host.removeEventListener('scroll', onHostScroll);
                c.dispose();
            });
        }
        function rowContext(id) {
            const row = c.state.rows.find((entry) => entry.dictationId === id);
            return row && {
                dictator: row.author,
                pool: row.poolText,
                recordingWorklist: { available: row.inWorklist === true, reason: row.worklistReason },
            };
        }
        function jumpToPending() {
            const heading = root.value?.querySelector('#crv-pending-title');
            heading?.focus({ preventScroll: true });
            heading?.scrollIntoView({ block: 'start' });
        }
        const empty = () => c.state.loaded && !c.visibleRows().length && !c.state.error;
        const showFilterReset = () => c.canReset() && !empty();
        const secondaryFilterCount = () => {
            const f = c.state.filters;
            return (f.from || f.to ? 1 : 0) + (f.recording_type ? 1 : 0) + (f.pool_id ? 1 : 0) + (f.author_id ? 1 : 0);
        };
        if (typeof V.watch === 'function') {
            V.watch(() => [c.state.loading || c.state.loadingMore, c.state.error], ([busy, error]) => {
                const dialog = loadErrorDialog.value;
                if (!busy && error && dialog && !dialog.open) dialog.showModal();
            }, { flush: 'post' });
        }
        // The removed chip leaves the DOM: keep keyboard focus inside the filter area.
        async function removeChip(key) {
            await c.removeCriterion(key);
            if (typeof V.nextTick === 'function') await V.nextTick();
            const form = root.value?.querySelector?.('#crv-filters');
            (form?.querySelector('[data-testid="remove-filter"]') || form?.querySelector('[data-testid="filter-search"]'))?.focus?.();
        }
        return { c, removeChip, rowContext, captureReturn, recordingLabel, empty, showFilterReset, jumpToPending, scroller, root, onScroll, t: TEXT, periods: PERIODS,
            types: RECORDING_TYPES, trashDialog, loadErrorDialog, trashItems, trashBusy, trashError, openTrash, restore, formatDay, secondaryFilterCount };
    },
    template: `
<section ref="root" class="clinic-recordings-view clinic-list-page cl-view content-inner v8-page" data-testid="clinic-recordings-view"
         aria-labelledby="crv-title">
  <div class="page-head recordings-head">
    <div class="hline">
      <h1 id="crv-title" class="cl-title" tabindex="-1">{{ t.title }}</h1>
      <span v-if="c.countLabel() && !c.state.denied" role="status" class="count-pill" data-testid="total-count"
            :aria-label="c.countLabel()" :title="c.countLabel()">{{ c.visibleRows().length }}</span>
    </div>
    <a href="/#/neu" data-testid="start-recording" class="button primary">
      <i class="fa-solid fa-microphone" aria-hidden="true"></i>{{ t.startRecording }}
    </a>
  </div>
  <p v-if="c.state.startNotice" class="break-words" role="status" data-testid="start-selection-status">{{ c.state.startNotice }}</p>
  <button v-if="c.pendingLabel()" type="button" class="btn btn--ghost record-pending-shortcut"
          data-testid="pending-shortcut" aria-controls="crv-pending" @click="jumpToPending">
    {{ c.pendingLabel() }} <i class="fa-solid fa-arrow-down" aria-hidden="true"></i>
  </button>
  <dialog ref="trashDialog" id="crv-trash" class="clinic-dialog" aria-labelledby="crv-trash-title" :aria-busy="trashBusy"
          @cancel.prevent="!trashBusy && trashDialog.close()">
    <header class="clinic-dialog__head"><h2 id="crv-trash-title" class="clinic-dialog__title">Papierkorb</h2></header>
    <div class="clinic-dialog__body">
    <p v-if="trashError" role="alert">{{ trashError }}</p>
    <p v-else-if="!trashBusy && !trashItems.length">Der Papierkorb ist leer.</p>
    <ul v-if="trashItems.length">
      <li v-for="row in trashItems" :key="row.dictation_id">
        <strong>{{ row.title || types[row.recording_type] }} · {{ formatDay(row.recorded_day) }}</strong>
        <p>Wird am {{ formatDay(row.purge_day) }} endgültig gelöscht.</p>
        <button type="button" class="button" :disabled="trashBusy" @click="restore(row)">Wiederherstellen</button>
      </li>
    </ul>
    </div>
    <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
      <button type="button" class="button" autofocus :disabled="trashBusy" @click="trashDialog.close()">Schliessen</button>
    </div></footer>
  </dialog>
  <!-- The server filters by author, pool, status, period and type; the search runs over the loaded rows. -->
  <form id="crv-filters" role="search" :aria-label="t.filters" data-testid="filters"
        @submit.prevent="if (c.hasDraftChanges()) { c.applyFilters(); $refs.moreFilters.close(); }">
    <div id="crv-role-filters" class="record-filter-grid">
      <label><span>{{ t.searchLabel }}</span>
        <span class="record-search-field">
          <i class="fa-solid fa-magnifying-glass" aria-hidden="true"></i>
          <input type="search" class="record-select" data-testid="filter-search" :placeholder="t.searchPlaceholder"
                 autocomplete="off" v-model="c.state.query">
        </span>
      </label>
      <label><span>{{ t.statusLabel }}</span>
        <select class="record-select" data-testid="filter-status" v-model="c.state.draft.status" @change="c.applyFilters()">
          <option value="">{{ t.statusAny }}</option>
          <option v-for="(label, key) in c.statusOptions" :key="key" :value="key">{{ label }}</option>
        </select>
      </label>
      <div class="record-filter-field">
        <button type="button" class="record-select record-more-filters-btn" data-testid="more-filters-toggle"
                aria-controls="crv-more-filters" aria-haspopup="dialog" @click="$refs.moreFilters.showModal()">
          <i class="fa-solid fa-sliders" aria-hidden="true"></i>
          <span>Weitere Filter</span>
          <span v-if="secondaryFilterCount()" class="num-circle" data-testid="more-filters-count"><span class="cl-sr-only">Aktive Kriterien: </span>{{ secondaryFilterCount() }}</span>
        </button>
      </div>
    </div>
    <dialog ref="moreFilters" id="crv-more-filters" class="clinic-dialog" data-testid="more-filters-panel" aria-labelledby="crv-more-title">
      <header class="clinic-dialog__head"><h2 id="crv-more-title" class="clinic-dialog__title">Weitere Filter</h2></header>
      <div class="clinic-dialog__body">
      <div class="record-filter-grid">
        <label><span>{{ t.periodLabel }}</span>
          <select class="record-select" data-testid="filter-period" autofocus :value="c.picker.period"
                  @change="c.setPeriod($event.target.value); if ($event.target.value !== 'custom') c.applyFilters()">
            <option v-for="p in periods" :key="p.key" :value="p.key">{{ p.label }}</option>
          </select>
        </label>
        <label><span>{{ t.typeLabel }}</span>
          <select class="record-select" data-testid="filter-type" v-model="c.state.draft.recording_type" @change="c.applyFilters()">
            <option value="">{{ t.typeAll }}</option>
            <option v-for="(label, kind) in types" :key="kind" :value="kind">{{ label }}</option>
          </select>
        </label>
        <label><span>{{ t.poolId }}</span>
          <input type="text" class="record-select" data-testid="filter-pool" list="crv-pools" autocomplete="off"
                 :placeholder="t.poolAny" :value="c.picker.pool" @input="c.pick('pool', $event.target.value)">
          <datalist id="crv-pools"><option v-for="o in c.options.pools" :key="o.value" :value="o.label"></option></datalist>
        </label>
        <label><span>{{ t.authorId }}</span>
          <input type="text" class="record-select" data-testid="filter-author" list="crv-authors" autocomplete="off"
                 :placeholder="t.authorAny" :value="c.picker.author" @input="c.pick('author', $event.target.value)">
          <datalist id="crv-authors"><option v-for="o in c.options.authors" :key="o.value" :value="o.label"></option></datalist>
        </label>
      </div>
      <div v-if="c.picker.period === 'custom'" class="record-filter-grid record-date-fields">
        <label><span>{{ t.from }}</span>
          <input type="date" lang="de-CH" class="record-select" data-testid="filter-from" v-model="c.state.draft.from">
        </label>
        <label><span>{{ t.to }}</span>
          <input type="date" lang="de-CH" class="record-select" data-testid="filter-to" v-model="c.state.draft.to">
        </label>
      </div>
      </div>
      <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
        <button type="button" class="button" @click="$refs.moreFilters.close()">Schliessen</button>
        <button v-if="c.hasDraftChanges()" type="submit" class="button accent" data-testid="apply">{{ t.apply }}</button>
      </div></footer>
    </dialog>
    <ul v-if="c.activeCriteria().length" class="record-active-filters" data-testid="active-filters" :aria-label="t.activeFilters">
      <li v-for="chip in c.activeCriteria()" :key="chip.key">
        <button type="button" class="record-filter-chip" data-testid="remove-filter" :data-filter="chip.key"
                :aria-label="chip.removeLabel" :title="chip.removeLabel" @click="removeChip(chip.key)">
          <span>{{ chip.label }}</span><span class="cl-sr-only"> entfernen</span><i class="fa-solid fa-xmark" aria-hidden="true"></i>
        </button>
      </li>
    </ul>
    <div class="record-list-actions">
      <div class="record-filter-actions">
        <button v-if="showFilterReset()" type="button" class="button quiet" data-testid="reset" @click="c.resetFilters()">{{ t.resetFilters }}</button>
      </div>
      <span v-if="c.state.loading && c.state.loaded" role="status">{{ t.refreshing }}</span>
      <span class="sort-label" data-testid="recordings-sort">{{ t.sortFixed }}</span>
      <button type="button" class="record-refresh" data-recordings-refresh :aria-label="t.refresh" :title="t.refresh"
              :aria-disabled="c.state.loading || c.state.loadingMore" @click="c.refresh()">
        <i class="fa-solid fa-arrows-rotate" aria-hidden="true"></i>
      </button>
    </div>
  </form>
  <div v-if="c.state.denied" role="alert" class="cl-alert" data-testid="denied-state">{{ t.denied }}</div>
  <template v-else>
    <dialog v-if="c.state.error" ref="loadErrorDialog" class="clinic-dialog" role="alertdialog" data-testid="load-error" aria-labelledby="crv-load-error">
      <header class="clinic-dialog__head"><h2 id="crv-load-error" class="clinic-dialog__title">{{ c.state.error }}</h2></header>
      <div class="clinic-dialog__body"><p v-if="c.state.stale">{{ t.stale }}</p></div>
      <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
        <button type="button" class="button" @click="loadErrorDialog.close()">Schliessen</button>
        <button type="button" class="button accent" autofocus data-recordings-retry
                @click="loadErrorDialog.close(); c.retry()">{{ t.retry }}</button>
      </div></footer>
    </dialog>
    <p v-if="c.searchPartial() && c.visibleRows().length" class="sort-label" data-testid="search-hint">{{ t.searchLoadedHint }}</p>
    <div v-if="c.state.loaded && (!c.state.error || c.visibleRows().length)" class="record-column-head record-row-grid" aria-hidden="true">
      <span class="record-time">{{ t.time }}</span>
      <span class="record-text">{{ t.recording }}</span>
      <span class="record-author">{{ t.author }}</span>
      <span class="record-team">{{ t.pool }}</span>
      <span class="record-workflow">{{ t.status }}</span>
      <span class="record-duration">{{ t.duration }}</span>
    </div>
    <div v-if="c.state.loading && !c.state.loaded" class="record-empty" role="status" aria-live="polite" data-testid="loading-state">
      <i class="fa-solid fa-spinner cl-spin" aria-hidden="true"></i>
      <p>{{ t.loading }}</p>
    </div>
    <div v-else-if="empty()" class="record-empty" data-testid="empty-state">
      <i class="fa-solid record-empty-icon" :class="c.hasFilters() || c.hasQuery() ? 'fa-magnifying-glass' : 'fa-microphone'" aria-hidden="true"></i>
      <h2>{{ c.searchPartial() ? t.noMatchLoaded : (c.hasFilters() || c.hasQuery() ? t.noMatch : t.empty) }}</h2>
      <p :data-testid="c.searchPartial() ? 'search-hint' : null">{{ c.searchPartial() ? t.searchLoadedHint : (c.hasFilters() || c.hasQuery() ? t.noMatchHint : t.emptyHint) }}</p>
      <button v-if="c.canReset()" type="button" class="button quiet" data-testid="reset" @click="c.resetFilters()">{{ t.resetFilters }}</button>
    </div>
    <!-- The native row button is the single editor entry point. -->
    <div v-if="c.visibleRows().length" ref="scroller" class="record-timeline" data-testid="scroller">
      <section v-for="g in c.groups()" :key="g.key || 'd:' + g.day" class="date-group"
               :id="g.pending ? 'crv-pending' : null" :aria-labelledby="g.pending ? 'crv-pending-title' : null"
               :aria-label="g.pending ? null : (g.caption ? g.title + ', ' + g.caption : g.title)">
        <div class="date-heading">
          <h2 :id="g.pending ? 'crv-pending-title' : null" :tabindex="g.pending ? -1 : null"
              :data-testid="g.pending ? 'pending-heading' : 'day-heading'">{{ g.title }}</h2>
          <span v-if="g.caption" class="date-caption">{{ g.caption }}</span>
          <span v-if="g.countText" class="group-count">{{ g.countText }}</span>
        </div>
        <div class="record-group-list" data-testid="cards">
          <div v-for="r in g.rows" :key="r.key" class="cl-reference-row record-row-frame" :data-recording-id="r.dictationId">
            <button type="button" class="recording-row record-row-grid" data-row data-card data-row-action="open" :data-id="r.dictationId" data-testid="open-link"
                    :disabled="!r.dictationId" :aria-label="r.ariaLabel"
                    :aria-describedby="'crv-workflow-' + r.key + ' crv-processing-' + r.key"
                    @click="c.open(r)">
              <time class="record-time" :datetime="r.datetime || null">{{ r.time }}</time>
              <span class="record-text">
                <span class="record-title" :data-testid="r.ownTitle ? 'own-title' : null">{{ recordingLabel(r) }}</span>
                <span class="record-subtitle" :id="'crv-processing-' + r.key">
                  <RecordingTypeDetails :kind="r.recordingType" />
                  <span class="record-processing" :class="{ 'is-active': r.processingActive }">
                    <i class="fa-regular" :class="r.processingActive ? 'fa-clock' : 'fa-file-lines'" aria-hidden="true"></i>
                    <span class="cl-sr-only">Spracherkennung: </span>
                    <span data-testid="recording-text-state">{{ r.processing || r.processingDetail || t.noText }}</span>
                    <span v-if="r.processingActive && r.processingDetail"
                          data-testid="recording-transcription-phase"> ({{ r.processingDetail }})</span>
                  </span>
                  <span v-if="r.isReport" class="record-tablet-team"><span class="cl-sr-only">{{ t.pool }}: </span>{{ r.poolText }}</span>
                </span>
              </span>
              <span class="record-author" data-cell="author">{{ r.author }}</span>
              <span class="record-team" data-cell="pool">{{ r.isReport ? r.poolText : t.none }}</span>
              <span class="record-workflow" :id="'crv-workflow-' + r.key">
                <span class="status record-status" data-testid="recording-status" :class="r.statusClass || 'neu'">
                  <i class="fa-regular" :class="r.statusClass === 'erledigt' ? 'fa-circle-check' : 'fa-clock'" aria-hidden="true"></i>
                  <span class="cl-sr-only">Arbeitsstand: </span>
                  {{ r.sendAttention === 'unconfirmed' ? t.receiptOpen : r.sendAttention ? t.notSent : r.isReport ? r.status : t.privateRecording }}
                </span>
              </span>
              <span class="record-duration">{{ r.duration }}</span>
            </button>
          </div>
        </div>
      </section>
    </div>
    <div v-if="c.state.loaded && c.state.nextCursor" class="cl-more">
      <button type="button" class="btn btn--ghost" data-testid="load-more" :aria-disabled="c.state.loading || c.state.loadingMore" @click="c.loadMore()">
        {{ c.state.loadingMore ? t.loadingMore : t.loadMore }}
      </button>
    </div>
    <div class="record-list-actions">
      <button type="button" class="button" data-testid="trash-toggle" aria-controls="crv-trash"
              aria-haspopup="dialog" :disabled="trashBusy" @click="openTrash">Papierkorb</button>
    </div>
  </template>
</section>`,
};

export function registerRecordingsView(app) {
    app.component('clinic-recordings-view', RecordingsView);
    app.component('clinic-recording-type-details', RecordingTypeDetails);
    return app;
}
