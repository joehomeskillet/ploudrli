/**
 * Composed clinic recordings view (V8 P01 Aufnahmen): one responsive list of
 * record rows in a pending section and day groups (the grid of .recording-row changes at the
 * prototype breakpoints). The server filters and sorts; only the free-text
 * search runs client-side over the loaded rows. Mounting into the page and the shared api-client
 * come from the page (package v8-03). Opening a row emits `open` with
 * { dictationId, mode }, the payload of the worklist.
 *
 * Only list-approved titles and case numbers are shown. Full dictation identifiers
 * are displayed in the authorized details view.
 * Colours come from tokens.js. Nothing is written to browser storage or URLs.
 */

import { PERIODS, RECORDINGS_PAGE_SIZE, RECORDING_TYPES, TEXT, createRecordingsController, createRecordingsMemory, formatDay } from './recordings-ui.js';

export const COMPOSE_RECORDINGS_VERSION = 1;
export { RECORDINGS_PAGE_SIZE, createRecordingsController, createRecordingsMemory };

/** Use the same title in the row and its accessible name. */
export function recordingLabel(row) {
    return row.heading;
}

export const RecordingsView = {
    name: 'ClinicRecordingsView',
    emits: ['open', 'locate-worklist'],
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
            onOpen: (payload) => {
                try { ctx?.emit?.('open', payload); }
                finally { clickedAction = null; }
            },
        });
        const V = props.vue || (typeof window !== 'undefined' ? window.Vue : null);
        if (!V) throw new Error('Vue is required to mount the recordings view');
        const scroller = V.ref(null);
        const root = V.ref(null);
        const trashOpen = V.ref(false);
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

        function toggleTrash() {
            trashOpen.value = !trashOpen.value;
            if (trashOpen.value) void loadTrash();
            else trashItems.value = [];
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
            await c.refresh({ afterMutation: true });
        }

        const typeLabel = kind => RECORDING_TYPES[kind];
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
        let clickedAction = null;
        function rememberClickedAction(event) {
            clickedAction = event.target.closest('[data-row-action]');
        }

        function locateWorklist(event, row) {
            if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
            event.preventDefault();
            try { ctx.emit('locate-worklist', { dictationId: row.dictationId }); }
            finally { clickedAction = null; }
        }

        function captureReturn(payload) {
            const snapshot = props.memory?.snapshot;
            const list = root.value;
            if (!snapshot || !list || !host) return null;
            const row = findRow(list, String(payload.dictationId));
            if (!row) return null;
            const action = payload.mode === 'details' ? 'details'
                : row.contains(clickedAction) ? clickedAction.dataset.rowAction : 'open';
            // c.open has already persisted filters and pages before emitting; read the real scroller now.
            c.setScroll(hostScrollTop());
            return { snapshot: { ...props.memory.snapshot }, action, rowTop: row.getBoundingClientRect().top - hostTop() };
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
            return row && { dictator: row.author, pool: row.poolText };
        }
        function jumpToPending() {
            const heading = root.value?.querySelector('#crv-pending-title');
            heading?.focus({ preventScroll: true });
            heading?.scrollIntoView({ block: 'start' });
        }
        const empty = () => c.state.loaded && !c.visibleRows().length && !c.state.error;
        const showFilterReset = () => c.canReset() && !empty();
        return { c, rowContext, captureReturn, rememberClickedAction, locateWorklist, recordingLabel, empty, showFilterReset, jumpToPending, scroller, root, onScroll, t: TEXT, periods: PERIODS,
            types: RECORDING_TYPES, trashOpen, trashItems, trashBusy, trashError, toggleTrash, restore, typeLabel, formatDay };
    },
    template: `
<section ref="root" class="clinic-recordings-view cl-view content-inner v8-page" data-testid="clinic-recordings-view"
         aria-labelledby="crv-title" @click.capture="rememberClickedAction">
  <div class="page-head recordings-head">
    <div class="hline">
      <h1 id="crv-title" class="cl-title" tabindex="-1">{{ t.title }}</h1>
      <span role="status" class="count-pill" data-testid="total-count">{{ c.countLabel() }}</span>
    </div>
    <a href="/#/neu" data-testid="start-recording" class="button primary">
      <i class="fa-solid fa-microphone" aria-hidden="true"></i>{{ t.startRecording }}
    </a>
  </div>
  <p v-if="c.state.startNotice" class="break-words" role="status" data-testid="start-selection-status">{{ c.state.startNotice }}</p>
  <button v-if="c.pendingLabel()" type="button" class="btn btn--ghost"
          style="min-height: 48px; margin-bottom: var(--ui-space-4); white-space: normal"
          data-testid="pending-shortcut" aria-controls="crv-pending" @click="jumpToPending">
    {{ c.pendingLabel() }} <i class="fa-solid fa-arrow-down" aria-hidden="true"></i>
  </button>
  <section v-if="trashOpen" id="crv-trash" class="panel" aria-labelledby="crv-trash-title" :aria-busy="trashBusy">
    <h2 id="crv-trash-title">Papierkorb</h2>
    <p v-if="trashError" role="alert">{{ trashError }}</p>
    <p v-else-if="!trashBusy && !trashItems.length">Der Papierkorb ist leer.</p>
    <ul v-if="trashItems.length">
      <li v-for="row in trashItems" :key="row.dictation_id">
        <strong>{{ row.title || types[row.recording_type] }} · {{ formatDay(row.recorded_day) }}</strong>
        <p>Wird am {{ formatDay(row.purge_day) }} endgültig gelöscht.</p>
        <button type="button" class="btn btn--primary" :disabled="trashBusy" @click="restore(row)">Wiederherstellen</button>
      </li>
    </ul>
  </section>
  <!-- The server filters by author, pool, status and period; the search runs over the loaded rows. -->
  <form id="crv-filters" role="search" :aria-label="t.filters" data-testid="filters"
        @submit.prevent="c.hasDraftChanges() && c.applyFilters()">
    <div class="record-filter-grid">
      <label><span>{{ t.searchLabel }}</span>
        <input type="search" class="record-select" data-testid="filter-search" :placeholder="t.searchPlaceholder"
               autocomplete="off" v-model="c.state.query">
      </label>
      <label><span>{{ t.statusLabel }}</span>
        <select class="record-select" data-testid="filter-status" v-model="c.state.draft.status" @change="c.applyFilters()">
          <option value="">{{ t.statusAny }}</option>
          <option v-for="(label, key) in c.statusOptions" :key="key" :value="key">{{ label }}</option>
        </select>
      </label>
      <label><span>{{ t.periodLabel }}</span>
        <select class="record-select" data-testid="filter-period" :value="c.picker.period"
                @change="c.setPeriod($event.target.value); if ($event.target.value !== 'custom') c.applyFilters()">
          <option v-for="p in periods" :key="p.key" :value="p.key">{{ p.label }}</option>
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
      <label><span>{{ t.typeLabel }}</span>
        <select class="record-select" data-testid="filter-type" v-model="c.state.draft.recording_type" @change="c.applyFilters()">
          <option value="">{{ t.typeAll }}</option>
          <option v-for="(label, kind) in types" :key="kind" :value="kind">{{ label }}</option>
        </select>
      </label>
    </div>
    <div v-if="c.picker.period === 'custom'" class="record-filter-grid record-date-fields">
      <label><span>{{ t.from }}</span>
        <input type="date" class="record-select" data-testid="filter-from" v-model="c.state.draft.from">
      </label>
      <label><span>{{ t.to }}</span>
        <input type="date" class="record-select" data-testid="filter-to" v-model="c.state.draft.to">
      </label>
    </div>
    <div v-if="showFilterReset() || c.hasDraftChanges()" class="page-actions record-filter-actions">
      <button v-if="c.hasDraftChanges()" type="submit" class="button" data-testid="apply">{{ t.apply }}</button>
      <button v-if="showFilterReset()" type="button" class="button quiet" data-testid="reset" @click="c.resetFilters()">{{ t.resetFilters }}</button>
    </div>
  </form>
  <div class="page-actions record-list-actions">
    <button type="button" class="btn btn--ghost btn--icon" data-testid="trash-toggle" aria-controls="crv-trash"
            aria-label="Papierkorb" title="Papierkorb" :aria-expanded="trashOpen" :disabled="trashBusy"
            @click="toggleTrash"><i class="fa-solid fa-trash" aria-hidden="true"></i></button>
    <span v-if="c.state.loading && c.state.loaded" class="self-center" role="status">{{ t.refreshing }}</span>
    <button type="button" class="btn btn--ghost btn--icon" data-recordings-refresh :aria-label="t.refresh" :title="t.refresh"
            :aria-disabled="c.state.loading || c.state.loadingMore" @click="c.refresh()"><i class="fa-solid fa-rotate" aria-hidden="true"></i></button>
  </div>
  <div v-if="c.state.denied" role="alert" class="cl-alert" data-testid="denied-state">{{ t.denied }}</div>
  <template v-else>
    <div v-if="c.state.error" role="alert" class="cl-alert" :style="c.errorStyle" data-testid="load-error">
      <span><span v-if="c.state.stale">{{ t.stale }} </span>{{ c.state.error }}</span>
      <button type="button" class="btn btn--ghost btn--sm" style="min-height: 48px" data-recordings-retry
              :aria-disabled="c.state.loading || c.state.loadingMore" @click="c.retry()">{{ t.retry }}</button>
    </div>
    <p v-if="c.searchPartial() && c.visibleRows().length" class="sort-label" data-testid="search-hint">{{ t.searchLoadedHint }}</p>
    <div v-if="c.state.loading && !c.state.loaded" class="record-empty" role="status" aria-live="polite" data-testid="loading-state">
      <i class="fa-solid fa-spinner cl-spin" aria-hidden="true"></i>
      <p>{{ t.loading }}</p>
    </div>
    <div v-else-if="empty()" class="record-empty" data-testid="empty-state">
      <div class="empty-icon" aria-hidden="true">◉</div>
      <h2 class="font-bold">{{ c.searchPartial() ? t.noMatchLoaded : (c.hasFilters() || c.hasQuery() ? t.noMatch : t.empty) }}</h2>
      <p :data-testid="c.searchPartial() ? 'search-hint' : null">{{ c.searchPartial() ? t.searchLoadedHint : (c.hasFilters() || c.hasQuery() ? t.noMatchHint : t.emptyHint) }}</p>
      <button v-if="c.canReset()" type="button" class="button quiet" data-testid="reset" @click="c.resetFilters()">{{ t.resetFilters }}</button>
    </div>
    <!-- One responsive list: the grid of .recording-row changes at the prototype breakpoints.
         The row and its secondary actions are separate native buttons. -->
    <div v-if="c.visibleRows().length" ref="scroller" class="record-timeline" data-testid="scroller">
      <div class="record-column-head record-row-frame" aria-hidden="true">
        <div class="record-row-grid">
          <span class="record-time">{{ t.time }}</span>
          <span class="record-text">{{ t.recording }}</span>
          <span class="record-author">{{ t.author }}</span>
          <span class="record-team">{{ t.pool }}</span>
          <span class="record-workflow">{{ t.status }}</span>
          <span class="record-duration">{{ t.duration }}</span>
        </div>
      </div>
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
                    :aria-describedby="[
                      'crv-workflow-' + r.key, r.typeLabel && 'crv-type-' + r.key,
                      r.caseDisplay && 'crv-case-' + r.key, (r.processing || r.processingDetail) && 'crv-processing-' + r.key,
                      r.originalStored && 'crv-stored-' + r.key, r.audience && 'crv-audience-' + r.key
                    ].filter(Boolean).join(' ')"
                    @click.prevent="c.open(r)">
              <time class="record-time" :datetime="r.datetime || null">{{ r.time }}</time>
              <span class="record-text">
                <span class="record-title" :id="'crv-title-' + r.key"
                      :data-testid="r.ownTitle ? 'own-title' : null">{{ recordingLabel(r) }}</span>
                <span class="record-subtitle record-identifiers">
                  <span v-if="r.reference">{{ t.recordingNumber }} {{ r.reference }}</span>
                  <span v-if="r.caseDisplay" :id="'crv-case-' + r.key">{{ t.caseId }} {{ r.caseDisplay }}</span>
                  <span v-if="r.fallbackText" class="date-fallback" data-testid="fallback" :title="r.fallbackTip" :aria-label="r.fallbackTip">{{ r.fallbackText }}</span>
                  <span v-else-if="r.isFallback" class="date-fallback" data-testid="fallback" :title="r.fallbackTip" :aria-label="r.fallbackTip">{{ r.fallbackLabel }}</span>
                </span>
                <span v-if="r.typeLabel" :id="'crv-type-' + r.key" class="cl-badge" data-testid="recording-type">{{ r.typeLabel }}</span>
                <span v-if="r.processing || r.processingDetail" :id="'crv-processing-' + r.key" class="cl-processing">
                  <span class="cl-sr-only">Spracherkennung: </span>
                  <span v-if="r.processing" data-testid="recording-text-state">{{ r.processing }}</span>
                  <span v-if="r.processing && r.processingDetail" aria-hidden="true"> · </span>
                  <span v-if="r.processingDetail" data-testid="recording-text-detail">{{ r.processingDetail }}</span>
                </span>
                <span v-if="r.originalStored" :id="'crv-stored-' + r.key" class="record-subtitle" data-testid="original-stored">{{ t.recordingSaved }} <span aria-hidden="true">✓</span></span>
              </span>
              <span class="record-author">
                <span class="dictator-name" data-cell="author">{{ r.author }}</span>
                <span v-if="r.hasLease" class="record-subtitle">
                  <span class="dictator-name" data-cell="lease"><span class="record-role-label font-normal">{{ t.lease }}:</span> {{ r.leaseHolder }}</span>
                </span>
              </span>
              <span v-if="r.isReport" class="record-team">
                <span class="record-team-label">{{ t.pool }}: </span><span data-cell="pool">{{ r.poolText }}</span>
                <span v-if="r.audience" :id="'crv-audience-' + r.key" class="record-subtitle" data-testid="recording-audience">{{ t.visibleTo }}: {{ r.audience }}</span>
              </span>
              <span class="record-workflow" :id="'crv-workflow-' + r.key">
                <span v-if="r.isReport" class="status" :class="r.statusClass"><span class="cl-sr-only">Arbeitsstand:</span> {{ r.status }}</span>
                <span class="record-next-step" :id="'crv-next-' + r.key" data-testid="recording-next-step"
                      :data-action-needed="r.needsAction ? 'true' : 'false'">{{ r.nextStep }}</span>
              </span>
              <span class="record-duration">{{ r.duration }}</span>
            </button>
            <div v-if="r.dictationId" class="record-actions">
              <button v-if="r.canCorrect" type="button" class="btn btn--primary" data-row-action="correction" :aria-describedby="'crv-title-' + r.key"
                      @click="c.open(r, 'correction')">{{ t.checkText }}</button>
              <button type="button" class="btn btn--quiet btn--icon record-chevron" data-row-action="details" :aria-label="t.openDetails" :title="t.openDetails"
                      :aria-describedby="'crv-title-' + r.key" @click="c.open(r, 'details')">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m9 18 6-6-6-6"/></svg>
              </button>
            </div>
            <div v-if="r.dictationId" class="record-actions" style="grid-column: 1 / -1">
              <a v-if="r.inWorklist === true" href="#/arbeitsliste" class="btn btn--quiet cl-load-action"
                 style="white-space: nowrap" data-row-action="worklist"
                 :aria-label="t.showInWorklist + ': ' + r.ariaLabel"
                 @click="locateWorklist($event, r)">{{ t.showInWorklist }}</a>
              <span v-else class="record-subtitle" data-testid="worklist-reason">{{ r.worklistReason }}</span>
              <details class="cl-id-disclosure" @keydown.esc.stop.prevent="$event.currentTarget.open = false; $event.currentTarget.querySelector('summary').focus()">
                <summary class="btn btn--quiet btn--icon" style="min-width: var(--ui-touch-min)"
                         :aria-label="'Kennung anzeigen: ' + r.heading + ' ' + r.reference"><i class="fa-solid fa-circle-info" aria-hidden="true"></i></summary>
                <label class="cl-id-value" style="display: grid; gap: var(--ui-space-1)">Vollständige Diktatkennung
                  <textarea readonly rows="2" :value="r.dictationId" @focus="$event.target.select()" aria-label="Vollständige Diktatkennung" style="width: 100%; min-width: 0"></textarea>
                  <span>Zum Kopieren markieren.</span>
                </label>
              </details>
            </div>
          </div>
        </div>
      </section>
    </div>
    <div v-if="c.state.loaded && c.state.nextCursor" class="cl-more">
      <button type="button" class="btn btn--ghost" data-testid="load-more" style="min-height: 48px" :aria-disabled="c.state.loading || c.state.loadingMore" @click="c.loadMore()">
        {{ c.state.loadingMore ? t.loadingMore : t.loadMore }}
      </button>
    </div>
  </template>
</section>`,
};

export function registerRecordingsView(app) {
    app.component('clinic-recordings-view', RecordingsView);
    return app;
}
