/**
 * Composed clinic processing view (V8 P17, PAR-OPS-008).
 *
 * Builds on jobs-ui (GET /jobs/health, retry with idempotency key and version
 * guard, UNKNOWN routed to reconciliation). This module adds the view: health
 * summary, job list, a filter by state, a permission message and the
 * registered component. Nothing from jobs-ui is re-implemented here.
 *
 * Only redacted job data is shown: queue health, id, type, state and fixed cause labels.
 * The free-text failure message is not rendered, so no transcript text, audio
 * path or patient data can reach the page. Everything stays in memory; there
 * is no browser storage. Colours come from tokens.js, requests from the
 * shared api client handed in as `client`.
 */

import { AdminListState } from './admin-list.js';
import { AdminPageHeader } from './admin-shell.js';
import { surfaceFor } from './tokens.js';
import { V8_PAGE } from './compose-import.js';
import { LABELS as JOB_LABELS, TRAY_AUTOSTART_PARITY, jobTypeLabel, useJobs } from './jobs-ui.js';
import { dataStandText } from './admin-shell.js';

export { TRAY_AUTOSTART_PARITY };

export const COMPOSE_JOBS_VERSION = 1;
export const FILTER_ALL = 'all';

// The label does not change while loading (the loading text lives in the status line), so the width stays stable.
// A failed load offers the same button as a clear retry; it stays disabled while a request runs.
const REFRESH_BUTTON = `<button type="button" class="btn btn--ghost" :disabled="c.state.value.loading" :aria-busy="c.state.value.loading ? 'true' : 'false'"
              data-testid="reload" @click="c.load()"><i data-clinic-icon="reload" aria-hidden="true"></i> {{ c.state.value.error && !c.denied.value ? c.text.reloadRetry : c.text.refresh }}</button>`;

export const TEXT = Object.freeze({
    title: 'Verarbeitung',
    statDone: 'Abgeschlossen',
    oldestQueued: 'Längste Wartezeit',
    causeHidden: 'Fehlerdetails ausgeblendet',
    statFailed: 'Fehlgeschlagen',
    rulesTitle: 'Vor dem Wiederholen',
    rulesCorrected: 'Eine erneute Spracherkennung darf korrigierten Text nicht ohne Bestätigung ersetzen.',
    rulesUnknown: 'Gleichen Sie unklare Ausgaben ab, bevor Sie sie erneut senden.',
    health: 'Übersicht',
    refresh: JOB_LABELS.reload,
    reloadRetry: 'Erneut laden',
    processing: 'Verarbeitung im Hintergrund',
    runningNote: 'Läuft. Der Arbeitsstand des Diktats bleibt davon unberührt.',
    retry: JOB_LABELS.retry,
    reconcile: JOB_LABELS.reconcile,
    loading: JOB_LABELS.loading,
    list: JOB_LABELS.failures,
    empty: JOB_LABELS.none,
    emptyHint: 'Neue Einträge erscheinen hier. «Aktualisieren» holt den neusten Stand.',
    emptyFiltered: 'Keine Aufträge in diesem Zustand.',
    filter: 'Status',
    filterAll: 'Alle',
    unknown: 'Unbekannt',
    denied: 'Keine Berechtigung für die Verarbeitungsübersicht oder diese Aktion.',
    failed: 'Der Verarbeitungsstatus konnte nicht geladen werden.',
    reference: JOB_LABELS.correlation,
    stuckIds: 'Ohne Fortschritt',
    scopedTitle: 'Aufträge dieses Diktats',
    scopedEmpty: 'Für dieses Diktat liegen keine Aufträge vor.',
    colJob: 'Referenz',
    colType: 'Art',
    colState: 'Status',
    colAction: 'Aktion',
});

/** Filter key of a failure row: UNKNOWN stays separate, otherwise its own state, else "failed". */
export function stateKey(failure) {
    if (failure.unknown) return 'unknown';
    return failure.state ? failure.state.toLowerCase() : 'failed';
}

/** Filter options for the rows currently loaded: "all" first, then each present state once. */
export function filterOptions(failures) {
    const seen = [];
    for (const f of failures) {
        const key = stateKey(f);
        if (!seen.includes(key)) seen.push(key);
    }
    return [FILTER_ALL, ...seen.sort()];
}

const FAILURE_CAUSES = new Map([
    ['storage_unavailable', 'Ablage nicht verfügbar'],
    ['engine_unavailable', 'Spracherkennung nicht verfügbar'],
    ['missing_author_pool', 'Autor oder Autorenpool fehlt'],
    ['corrupt_audio', 'Audiodatei beschädigt'],
    ['CAPABILITY_UNAVAILABLE', 'Training nicht verfügbar'],
]);

export function failureCause(failure) {
    if (stateKey(failure) !== 'failed') return '';
    return FAILURE_CAUSES.get(failure.errorClass) || TEXT.causeHidden;
}

export function filterLabel(key) {
    if (key === FILTER_ALL) return TEXT.filterAll;
    if (key === 'unknown') return TEXT.unknown;
    if (key === 'failed') return JOB_LABELS.failed;
    if (key === 'queued') return JOB_LABELS.queued;
    if (key === 'running' || key === 'processing') return JOB_LABELS.running;
    if (key === 'completed') return TEXT.statDone;
    return TEXT.unknown;
}

/**
 * Rows of one dictation. The jobs route does not yet name the dictation of a failure, so a row
 * counts only when its raw payload carries a matching `dictation_id`; without one it is dropped,
 * never shown from the global list.
 */
export function scopeToDictation(failures, rawRows, dictationId) {
    const id = String(dictationId || '');
    if (!id) return failures;
    const own = new Set((Array.isArray(rawRows) ? rawRows : [])
        .filter((r) => r && r.dictation_id !== undefined && r.dictation_id !== null && String(r.dictation_id) === id)
        .map((r) => r.id));
    return failures.filter((f) => own.has(f.id));
}

export function applyFilter(failures, filter) {
    return filter === FILTER_ALL ? failures : failures.filter((f) => stateKey(f) === filter);
}

/** Text for a failed request: a 403 gets the permission message, everything else the load error. */
export function errorText(error) {
    if (!error) return '';
    if (error.outcome === 'permission') return TEXT.denied;
    const base = error.message || TEXT.failed;
    return error.correlationId ? base + ' (' + TEXT.reference + ' ' + error.correlationId + ')' : base;
}

/**
 * Running or waiting jobs get the semantic class "info" (CSS: `.tag.info` on --ui-info/-bg, requested from CC-03c);
 * without that rule the tag stays neutral. Never a success tone without a finished result.
 */
export function stateTagClass(failure) {
    const key = stateKey(failure);
    return key === 'queued' || key === 'running' || key === 'processing' ? 'info' : '';
}

export function rowSurface(failure) {
    const s = surfaceFor(failure.unknown ? 'warning' : 'error');
    return { background: s.background, color: s.color, border: '1px solid ' + s.border, label: s.label };
}

const plainRef = (init) => {
    let value = init;
    return { get value() { return value; }, set value(next) { value = next; } };
};

/**
 * Controller behind JobsView. `vue` is optional: without it plain holders are
 * used (unit tests). One retry request per click: a click while a retry is
 * running is ignored by jobs-ui (busy), and the idempotency key is reused after
 * an unclear outcome.
 */
export function createJobsViewController(options) {
    const opts = options || {};
    const client = opts.client;
    if (!client || typeof client.request !== 'function') throw new Error('client is required');
    const V = opts.vue || (typeof window !== 'undefined' ? window.Vue : null) || null;
    const ref = (V && V.ref) || plainRef;
    const computed = (V && V.computed) || ((fn) => ({ get value() { return fn(); } }));
    const jobs = useJobs({
        api: client,
        canRetry: opts.canRetry === true,
        onReconcile: opts.onReconcile,
        newRequestId: opts.newRequestId,
        Vue: V && V.ref ? V : undefined,
    });
    const filter = ref(FILTER_ALL);
    let disposed = false;
    const scope = () => (typeof opts.dictationId === 'function' ? opts.dictationId() : opts.dictationId) || '';
    const scoped = () => {
        const s = jobs.state.value;
        if (scope() && Array.isArray(s.health && s.health.jobs)) {
            return s.health.jobs.filter((r) => String(r.dictation_id || '') === String(scope()))
                .map((r) => s.failures.find((f) => f.id === r.id) || {
                    id: r.id, jobType: r.job_type, state: r.state, version: null,
                    unknown: r.state === 'UNKNOWN', errorClass: '',
                });
        }
        return scopeToDictation(s.failures, s.health && s.health.recent_failures, scope());
    };

    const options_ = computed(() => filterOptions(scoped()));
    const rows = computed(() => {
        const list = scoped();
        // A filter whose state no longer occurs falls back to all rows.
        const active = filterOptions(list).includes(filter.value) ? filter.value : FILTER_ALL;
        return applyFilter(list, active);
    });
    const oldestQueuedAge = computed(() => {
        const age = jobs.state.value.health?.oldest_queued_age_s;
        return Number.isSafeInteger(age) && age > 0 ? age : 0;
    });
    const denied = computed(() => {
        const err = jobs.state.value.error;
        return Boolean(err && err.outcome === 'permission');
    });
    // ABP-06: a list and its health figures exist only after a confirmed answer. A failed refresh keeps the last
    // answer with its time and calls it possibly outdated; a first load that fails is an error, never an empty list.
    const loadedAt = ref(null);
    const loaded = computed(() => jobs.state.value.health !== null && jobs.state.value.health !== undefined);
    const dataStand = computed(() => (loaded.value
        ? dataStandText(loadedAt.value, Boolean(jobs.state.value.error) && !denied.value) : ''));

    async function load() {
        if (disposed || jobs.state.value.loading) return null;
        const res = await jobs.load();
        if (res && res.outcome === 'ok') loadedAt.value = new Date();
        else if (res && res.outcome === 'permission') loadedAt.value = null;
        return res;
    }

    function setFilter(key) {
        filter.value = typeof key === 'string' && key ? key : FILTER_ALL;
    }

    function retry(jobId) {
        if (disposed) return null;
        return jobs.retry(jobId);
    }

    /** Drops rows held in memory; later calls are ignored. */
    function dispose() { disposed = true; }

    return {
        vue: V, jobs, state: jobs.state, filter, filterOptions: options_, rows, denied, loaded, loadedAt, dataStand, scoped: () => Boolean(scope()),
        load, retry, setFilter, dispose, canRetry: opts.canRetry === true, canRetryJob: jobs.canRetryJob,
        text: TEXT, surface: rowSurface, stateTagClass, jobTypeLabel, stateKey, filterLabel, failureCause, oldestQueuedAge,
        errorText: () => errorText(jobs.state.value.error),
    };
}

export const JobsView = {
    name: 'ClinicJobsView',
    components: { AdminPageHeader, AdminListState },
    props: {
        client: { type: Object, required: true },
        canRetry: { type: Boolean, default: false },
        adminLayout: { type: Boolean, default: false },
        vue: { type: Object, default: null },
        onReconcile: { type: Function, default: null },
        autoStart: { type: Boolean, default: true },
        dictationId: { type: String, default: '' },
    },
    setup(props) {
        const c = createJobsViewController({
            client: props.client,
            canRetry: props.canRetry,
            vue: props.vue || undefined,
            onReconcile: props.onReconcile || undefined,
            dictationId: () => props.dictationId,
        });
        const V = c.vue;
        if (!V) throw new Error('Vue is required to mount the jobs view');
        if (typeof V.onMounted === 'function' && props.autoStart) V.onMounted(() => c.load());
        if (typeof V.onBeforeUnmount === 'function') V.onBeforeUnmount(() => c.dispose());
        return { c };
    },
    template: `
<section class="${V8_PAGE} clinic-jobs-view" data-testid="clinic-jobs-view" aria-labelledby="cjv-title"
         :data-scoped="c.scoped() ? 'true' : 'false'">
  <admin-page-header :title="c.scoped() ? c.text.scopedTitle : c.text.title" title-id="cjv-title">
    <template v-if="!adminLayout || c.denied.value" #actions>
      ${REFRESH_BUTTON}
    </template>
  </admin-page-header>
  <div role="status" aria-live="polite" class="result-count" data-testid="status">{{ c.state.value.loading ? c.text.loading : c.state.value.notice }}</div>
  <p v-if="!c.denied.value" class="hint" data-testid="processing-scope">{{ c.text.processing }}</p>
  <div v-if="c.state.value.error" role="alert" class="note burgundy" data-testid="load-error"
       :data-denied="c.denied.value ? 'true' : 'false'">{{ c.errorText() }}</div>
  <p v-if="c.state.value.error && !c.loaded.value && !c.denied.value" class="hint" data-testid="data-unknown">Datenstand unbekannt. Es wird keine leere Liste angezeigt.</p>
  <p v-if="c.dataStand.value" class="hint" data-testid="data-stand"
     :data-stale="c.state.value.error ? 'true' : 'false'">{{ c.dataStand.value }}</p>
  <template v-if="!c.denied.value">
    <template v-if="c.loaded.value">
    <dl v-if="!c.scoped()" class="cadm-metrics mb-4" data-testid="health" :aria-label="c.text.health">
      <div class="cadm-metric"><dt class="cadm-metric__label">{{ c.text.statDone }}</dt><dd class="cadm-metric__value">{{ c.state.value.progress.completed }} von {{ c.state.value.progress.total }}</dd></div>
      <div class="cadm-metric"><dt class="cadm-metric__label">{{ c.text.statFailed }}</dt><dd class="cadm-metric__value">{{ c.state.value.progress.failed }}</dd></div>
      <div class="cadm-metric"><dt class="cadm-metric__label">{{ c.text.stuckIds }}</dt><dd class="cadm-metric__value">{{ c.state.value.stuckIds.length }}</dd></div>
    </dl>
    </template>
    <details v-if="!c.scoped() && (c.state.value.stuckIds.length || c.oldestQueuedAge.value)" class="mb-4">
      <summary class="button !min-h-12">Details zur Verarbeitung</summary>
      <p v-if="c.state.value.stuckIds.length" data-testid="stuck-ids">{{ c.text.stuckIds }}: {{ c.state.value.stuckIds.join(', ') }}</p>
      <p v-if="c.oldestQueuedAge.value" data-testid="oldest-queued-age">{{ c.text.oldestQueued }}: {{ c.oldestQueuedAge.value }}&nbsp;s</p>
    </details>
    <section class="panel" :class="{ 'cadm-card cadm-card--zones': adminLayout }" :aria-label="c.scoped() ? c.text.scopedTitle : c.text.list" :aria-busy="c.state.value.loading ? 'true' : 'false'">
      <header class="cadm-card__head">
      <h2 v-if="!c.scoped()" id="cjv-list" class="cadm-card__title">{{ c.text.list }}</h2>
      <div class="filterbar" :class="{ 'cadm-jobs-filter': adminLayout }">
        <div class="field">
          <label for="cjv-filter">{{ c.text.filter }}</label>
          <select id="cjv-filter" data-testid="state-filter" :value="c.filter.value" @change="c.setFilter($event.target.value)">
            <option v-for="key in c.filterOptions.value" :key="key" :value="key">{{ c.filterLabel(key) }}</option>
          </select>
        </div>
        <template v-if="adminLayout">${REFRESH_BUTTON}</template>
      </div>
      </header>
      <div class="cadm-card__body cadm-card__body--flush">
      <admin-list-state v-if="c.loaded.value && !c.rows.value.length" state="empty" icon="empty" data-testid="empty-state"
          :title="c.scoped() ? c.text.scopedEmpty : (c.state.value.failures.length ? c.text.emptyFiltered : c.text.empty)"
          :text="c.text.emptyHint"></admin-list-state>
      <div v-else-if="c.rows.value.length" class="table-wrap">
        <table :aria-label="c.scoped() ? 'Aufträge dieses Diktats' : c.text.list" data-testid="job-list">
          <thead>
            <tr>
              <th scope="col">{{ c.text.colJob }}</th>
              <th scope="col">{{ c.text.colType }}</th>
              <th scope="col">{{ c.text.colState }}</th>
              <th scope="col">{{ c.text.colAction }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="f in c.rows.value" :key="f.id" :data-id="f.id">
              <td><strong>{{ f.id }}</strong></td>
              <td>{{ c.jobTypeLabel(f.jobType) }}</td>
              <td>
                <span class="tag" :class="f.unknown ? 'wait' : (c.stateKey(f) === 'failed' ? 'error' : c.stateTagClass(f))">{{ c.filterLabel(c.stateKey(f)) }}</span>
                <div v-if="c.stateTagClass(f)" class="hint" data-testid="running-note">{{ c.text.runningNote }}</div>
                <div v-if="c.stateKey(f) === 'failed'" data-testid="failure-cause" class="hint">{{ c.failureCause(f) }}</div>
              </td>
              <td>
                <button v-if="f.unknown || c.canRetryJob(f)" type="button" class="small"
                        data-testid="retry" :aria-busy="c.state.value.busy === f.id ? 'true' : 'false'" :disabled="c.state.value.busy === f.id"
                        :aria-label="(f.unknown ? c.text.reconcile : c.text.retry) + ', Auftrag ' + f.id"
                        @click="c.retry(f.id)">{{ f.unknown ? c.text.reconcile : c.text.retry }}</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      </div>
      <footer v-if="c.rows.value.length" class="cadm-card__foot">
        <p class="result-count"><span data-testid="job-count">{{ c.rows.value.length }}</span> {{ c.rows.value.length === 1 ? 'Auftrag' : 'Aufträge' }}</p>
      </footer>
    </section>
    <details v-if="!c.scoped()" class="mt-4">
      <summary class="button !min-h-12">{{ c.text.rulesTitle }}</summary>
      <p class="hint">{{ c.text.rulesCorrected }}</p>
      <p class="hint">{{ c.text.rulesUnknown }}</p>
    </details>
  </template>
</section>`,
};

export function registerJobsView(app) {
    app.component('clinic-jobs-view', JobsView);
    return app;
}
