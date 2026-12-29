/**
 * Named worklist filters and metadata search (PAR-WF-003).
 *
 * `createWorklistFilters` is a composable around the clinic API client
 * (api-client.js). Pass Vue's `reactive` to make the state reactive. Filter
 * specs and the search text stay in memory. Browser storage keeps only the
 * id of the last selected filter, per user, and it is restored only when
 * that id is in the current user's server list.
 *
 * Server contract used here (relative to /api/clinic/v1):
 *   GET    /worklist/filters
 *   GET    /worklist/filters/<id>       -> {id, name, version, spec}
 *   POST   /worklist/filters            {name, spec}
 *   PUT    /worklist/filters/<id>       {name, spec}  If-Match: <version>
 *   DELETE /worklist/filters/<id>                     If-Match: <version>
 * Operators, fields and the limit mirror src/clinic/saved_filters.py.
 */

export const MAX_FILTERS = 20;
export const MAX_NAME_LENGTH = 60;
export const MAX_CONDITIONS = 20;
export const MAX_QUERY_LENGTH = 200;
// staff_pool and lease_holder are not offered: src/clinic/saved_filters.py does not support them. 'author' is "Diktiert von".
export const FIELDS = ['status', 'priority', 'author', 'pool', 'title', 'created', 'deadline', 'assignee', 'audio_seconds'];
export const OPERATORS = ['eq', 'ne', 'contains', 'startswith', 'lt', 'le', 'gt', 'ge', 'in', 'is_null'];

const META_KEY = /^[a-z0-9_]{1,40}$/;
const BASE = '/worklist/filters';
const STORAGE_PREFIX = 'clinic.worklist.filter.';

export const LABELS = Object.freeze({
    title: 'Gespeicherte Filter',
    select: 'Filter auswählen',
    none: 'Kein Filter',
    name: 'Name des Filters',
    field: 'Feld',
    op: 'Operator',
    value: 'Wert',
    search: 'Name, Team oder Fallnummer',
    filter: 'Weitere Filter',
    editor: 'Filter bearbeiten',
    activeCount: 'Aktive Bedingungen',
    noConditions: 'Noch keine Bedingung. Mit «Bedingung hinzufügen» lässt sich der Filter eingrenzen.',
    addCondition: 'Bedingung hinzufügen',
    removeCondition: 'Bedingung entfernen',
    save: 'Speichern',
    saveNew: 'Als neuen Filter speichern',
    remove: 'Filter löschen',
    reload: 'Erneut laden',
    directGroup: 'Suche und häufige Filter',
    searchChip: 'Suche: {q}',
    filterChip: 'Gespeicherter Filter: {name}',
    removeChip: '{what} entfernen',
    activeFilters: 'Aktive Kriterien',
    criteria: 'Kriterien des Filters',
    count: '{n} von {max} Filtern',
    ops: {
        eq: 'ist gleich', ne: 'ist ungleich', contains: 'enthält', startswith: 'beginnt mit',
        lt: 'kleiner als', le: 'höchstens', gt: 'grösser als', ge: 'mindestens',
        in: 'ist eines von', is_null: 'ist leer',
    },
    fields: {
        status: 'Status', priority: 'Priorität', author: 'Diktiert von (ID)', staff_pool: 'Sekretariat (ID)',
        lease_holder: 'Übernommen von (ID)', pool: 'Gruppe der Diktierenden', title: 'Titel',
        created: 'Erstellt', deadline: 'Frist', assignee: 'Zugewiesen an', audio_seconds: 'Audiodauer',
    },
    errors: {
        name_required: 'Bitte einen Namen für den Filter eingeben.',
        name_too_long: 'Der Name darf höchstens 60 Zeichen haben.',
        condition_required: 'Bitte mindestens eine Bedingung hinzufügen.',
        unknown_field: 'Dieses Feld wird nicht unterstützt.',
        unknown_op: 'Dieser Operator wird nicht unterstützt.',
        bad_value: 'Der Wert ist ungültig.',
        value_required: 'Bitte einen Wert für die Bedingung eingeben.',
        too_many_conditions: 'Es sind höchstens 20 Bedingungen erlaubt.',
        query_too_long: 'Die Suche darf höchstens 200 Zeichen haben.',
        limit_reached: 'Es sind höchstens 20 Filter möglich.',
        conflict: 'Der Filter wurde inzwischen geändert und wurde neu geladen.',
        permission: 'Keine Berechtigung für diese Aktion.',
        network: 'Die Verbindung ist fehlgeschlagen. Bitte erneut versuchen.',
        UNKNOWN: 'Das Ergebnis ist unbekannt.',
        cancelled: 'Die Anfrage wurde abgebrochen.',
        validation: 'Die Eingabe ist ungültig.',
    },
});

function emptyCondition() {
    return { field: 'status', op: 'eq', value: '' };
}

/** One saved condition as plain text, e.g. "Gruppe der Diktierenden ist gleich Pool A". */
export function describeCondition(cond) {
    const field = LABELS.fields[cond.field] || cond.field;
    const op = LABELS.ops[cond.op] || cond.op;
    if (cond.op === 'is_null') return String(cond.value) === 'false' ? `${field} ist nicht leer` : `${field} ${op}`;
    return `${field} ${op} ${cond.value}`;
}

/** Returns an error key or null for one draft condition. */
export function validateCondition(cond) {
    if (!cond || typeof cond !== 'object') return 'bad_value';
    const field = cond.field;
    if (typeof field !== 'string') return 'unknown_field';
    const known = FIELDS.includes(field) || (field.startsWith('meta.') && META_KEY.test(field.slice(5)));
    if (!known) return 'unknown_field';
    if (!OPERATORS.includes(cond.op)) return 'unknown_op';
    if (cond.op === 'is_null') return null;
    const text = String(cond.value ?? '').trim();
    if (!text) return 'bad_value';
    if (cond.op === 'in') {
        const parts = text.split(',').map((p) => p.trim());
        if (parts.some((p) => !p) || parts.length > 50) return 'bad_value';
    }
    return null;
}

/** Returns an error key or null for a whole draft (name, conditions). */
export function validateDraft(draft) {
    const name = String(draft.name ?? '').trim();
    if (!name) return 'name_required';
    if (name.length > MAX_NAME_LENGTH) return 'name_too_long';
    if (!draft.conditions.length) return 'condition_required';
    if (draft.conditions.length > MAX_CONDITIONS) return 'too_many_conditions';
    for (const cond of draft.conditions) {
        const bad = validateCondition(cond);
        if (bad) return bad;
    }
    return null;
}

function toValue(cond) {
    if (cond.op === 'is_null') return String(cond.value) !== 'false';
    const text = String(cond.value).trim();
    if (cond.op === 'in') return text.split(',').map((p) => p.trim());
    return text;
}

export function draftToSpec(draft) {
    return { all: draft.conditions.map((c) => ({ field: c.field, op: c.op, value: toValue(c) })), any: [] };
}

function specToConditions(spec) {
    const rows = [...((spec && spec.all) || []), ...((spec && spec.any) || [])];
    return rows.map((c) => ({
        field: c.field,
        op: c.op,
        value: Array.isArray(c.value) ? c.value.join(', ') : c.value === true || c.value === false ? String(c.value) : String(c.value ?? ''),
    }));
}

function storageKey(userId) {
    return STORAGE_PREFIX + String(userId);
}

function readLast(storage, userId) {
    try {
        return storage ? storage.getItem(storageKey(userId)) : null;
    } catch (e) {
        return null;
    }
}

function writeLast(storage, userId, id) {
    try {
        if (!storage) return;
        if (id) storage.setItem(storageKey(userId), id);
        else storage.removeItem(storageKey(userId));
    } catch (e) {
        // Storage may be blocked. The selection then simply is not remembered.
    }
}

/**
 * @param {{client: {request: Function}, userId: number|string, storage?: object,
 *          reactive?: Function, onApply?: Function}} options
 */
export function createWorklistFilters(options) {
    const { client, userId } = options;
    if (!client || typeof client.request !== 'function' || userId == null) {
        throw new Error('client and userId are required');
    }
    const storage = options.storage === undefined ? (typeof localStorage !== 'undefined' ? localStorage : null) : options.storage;
    const reactive = options.reactive || ((x) => x);
    const onApply = options.onApply || (() => {});

    const state = reactive({
        filters: [],
        selectedId: null,
        draft: { name: '', conditions: [] },
        query: '',
        loading: false,
        busy: false,
        loaded: false,
        specLoaded: true,
        error: null,
        message: '',
        limitReached: false,
    });

    function fail(key) {
        state.error = key;
        state.message = LABELS.errors[key] || LABELS.errors.UNKNOWN;
        return false;
    }

    function clearMessage() {
        state.error = null;
        state.message = '';
    }

    function refreshLimit() {
        state.limitReached = state.filters.length >= MAX_FILTERS;
    }

    function selected() {
        return state.filters.find((f) => f.id === state.selectedId) || null;
    }

    function failFromResult(res) {
        if (res.outcome === 'conflict') {
            fail('conflict');
            return 'conflict';
        }
        if (res.code === 'CAPABILITY_UNAVAILABLE') return fail('limit_reached'), 'limit';
        fail(LABELS.errors[res.outcome] ? res.outcome : 'UNKNOWN');
        return res.outcome;
    }

    async function load({ restorePreference = true } = {}) {
        state.loading = true;
        clearMessage();
        try {
            const res = await client.request(BASE);
            if (res.outcome !== 'ok') return fail(LABELS.errors[res.outcome] ? res.outcome : 'UNKNOWN');
            const items = res.data && Array.isArray(res.data.items) ? res.data.items : [];
            state.filters = items.map((f) => ({ id: f.id, name: f.name, version: f.version, spec: f.spec || null }));
            state.loaded = true;
            refreshLimit();
            if (!restorePreference) return true;
            if (!selected()) {
                const last = readLast(storage, userId);
                const known = last && state.filters.some((f) => f.id === last);
                if (known) await select(last, true);
                else {
                    state.selectedId = null;
                    writeLast(storage, userId, null);
                }
            } else {
                await select(state.selectedId, true);
            }
            return true;
        } finally {
            state.loading = false;
        }
    }

    // The list may omit specs. The spec and version used for editing always come
    // from GET /filters/<id>; until it arrives writes stay blocked (specLoaded).
    async function select(id, silent, { persist = true, apply = true } = {}) {
        const found = id ? state.filters.find((f) => f.id === id) : null;
        state.selectedId = found ? found.id : null;
        if (persist) writeLast(storage, userId, state.selectedId);
        state.draft = { name: found ? found.name : '', conditions: [] };
        state.specLoaded = !found;
        if (!silent) clearMessage();
        if (apply) onApply({ filterId: state.selectedId, query: state.query });
        if (!found) return true;
        const res = await client.request(BASE + '/' + encodeURIComponent(found.id));
        if (state.selectedId !== found.id) return false; // a newer selection won
        if (res.outcome !== 'ok' || !res.data || typeof res.data.spec !== 'object' || res.data.spec === null) {
            return fail(res.outcome !== 'ok' && LABELS.errors[res.outcome] ? res.outcome : 'UNKNOWN');
        }
        found.name = res.data.name;
        found.version = res.data.version;
        found.spec = res.data.spec;
        state.draft = { name: found.name, conditions: specToConditions(found.spec) };
        state.specLoaded = true;
        return true;
    }

    function setQuery(text) {
        state.query = String(text ?? '');
        if (state.query.length > MAX_QUERY_LENGTH) return fail('query_too_long');
        clearMessage();
        onApply({ filterId: state.selectedId, query: state.query });
        return true;
    }

    function addCondition() {
        if (state.draft.conditions.length >= MAX_CONDITIONS) return fail('too_many_conditions');
        if (state.error === 'condition_required') clearMessage();
        state.draft.conditions.push(emptyCondition());
        return true;
    }

    function removeCondition(index) {
        state.draft.conditions.splice(index, 1);
    }

    async function save(asNew) {
        if (!state.specLoaded) return false;
        const bad = validateDraft(state.draft);
        if (bad) return fail(bad);
        const current = selected();
        const creating = asNew || !current;
        if (creating && state.filters.length >= MAX_FILTERS) return fail('limit_reached');
        state.busy = true;
        clearMessage();
        try {
            const body = { name: state.draft.name.trim(), spec: draftToSpec(state.draft) };
            const res = creating
                ? await client.request(BASE, { method: 'POST', body })
                : await client.request(BASE + '/' + encodeURIComponent(current.id), {
                    method: 'PUT', body, ifMatch: String(current.version),
                });
            if (res.outcome !== 'ok') {
                const kind = failFromResult(res);
                if (kind === 'conflict') {
                    await load();
                    fail('conflict');
                }
                return false;
            }
            const keep = res.data && res.data.id ? res.data.id : current && current.id;
            await load();
            if (keep && state.selectedId !== keep) await select(keep, true);
            return true;
        } finally {
            state.busy = false;
        }
    }

    async function remove() {
        const current = selected();
        if (!current || !state.specLoaded) return false;
        state.busy = true;
        clearMessage();
        try {
            const res = await client.request(BASE + '/' + encodeURIComponent(current.id), {
                method: 'DELETE', ifMatch: String(current.version),
            });
            if (res.outcome !== 'ok') {
                if (failFromResult(res) === 'conflict') {
                    await load();
                    fail('conflict');
                }
                return false;
            }
            state.selectedId = null;
            writeLast(storage, userId, null);
            await load();
            await select(null, true);
            return true;
        } finally {
            state.busy = false;
        }
    }

    return { state, load, select, setQuery, addCondition, removeCondition, save, remove, validateDraft };
}

/**
 * Vue component. `controller` is the result of createWorklistFilters made
 * with Vue's `reactive`. All controls are native elements, so Tab, Enter,
 * Space and arrow keys behave as the browser defines. Errors use role="alert".
 * Search, status and saved filters are direct; the rule editor is the
 * "Weitere Filter" area. Active criteria stay visible and removable while
 * the editor is closed. Styling comes from shared classes, not inline styles.
 */
export const WorklistFiltersPanel = {
    name: 'WorklistFiltersPanel',
    props: {
        controller: { type: Object, required: true },
        autoLoad: { type: Boolean, default: true },
    },
    data() {
        return { open: false, labels: LABELS, fields: FIELDS, operators: OPERATORS, max: MAX_FILTERS };
    },
    computed: {
        s() { return this.controller.state; },
        activeCount() {
            const spec = ((this.s.filters || []).find((f) => f.id === this.s.selectedId) || {}).spec || {};
            return (spec.all || []).length + (spec.any || []).length + (String(this.s.query || '').trim() ? 1 : 0);
        },
        countLabel() { return this.labels.count.replace('{n}', this.s.filters.length).replace('{max}', this.max); },
        selectedFilter() { return (this.s.filters || []).find((f) => f.id === this.s.selectedId) || null; },
        criteria() {
            const spec = this.selectedFilter && this.selectedFilter.spec;
            return spec ? specToConditions(spec).map(describeCondition) : [];
        },
        nameError() {
            return this.s.error === 'name_required' || this.s.error === 'name_too_long';
        },
        fieldError() {
            return this.nameError || this.s.error === 'condition_required' || this.s.error === 'bad_value';
        },
        invalidConditionIndex() {
            if (this.s.error !== 'bad_value') return -1;
            return (this.s.draft.conditions || []).findIndex((c) => validateCondition(c) === 'bad_value');
        },
        chips() {
            const out = [];
            const query = String(this.s.query || '').trim();
            if (query) {
                const label = this.labels.searchChip.replace('{q}', query);
                out.push({ key: 'query', label, removeLabel: this.labels.removeChip.replace('{what}', label) });
            }
            if (this.selectedFilter) {
                const label = this.labels.filterChip.replace('{name}', this.selectedFilter.name);
                out.push({ key: 'filter', label, removeLabel: this.labels.removeChip.replace('{what}', label) });
            }
            return out;
        },
    },
    methods: {
        // The removed chip leaves the DOM: keep keyboard focus in the filter area.
        async removeChip(key) {
            if (key === 'query') this.controller.setQuery('');
            else await this.controller.select(null);
            if (typeof this.$nextTick === 'function') await this.$nextTick();
            const root = this.$el;
            (root && root.querySelector ? root.querySelector('#wf-search') : null)?.focus?.();
        },
        toggleEditor() {
            if (this.open) this.closeEditor();
            else this.openEditor();
        },
        openEditor() {
            this.open = true;
            const show = () => {
                const dialog = this.$refs?.editorDialog;
                if (dialog && !dialog.open) dialog.showModal();
            };
            if (typeof this.$nextTick === 'function') this.$nextTick(show);
            else show();
        },
        closeEditor() {
            this.open = false;
            const dialog = this.$refs?.editorDialog;
            if (dialog && dialog.open) dialog.close();
        },
        async removeFilter() {
            const ok = await this.controller.remove();
            if (ok) this.closeEditor();
            return ok;
        },
        async saveDraft(asNew) {
            const ok = await this.controller.save(asNew);
            if (ok) {
                this.closeEditor();
                return true;
            }
            if (typeof this.$nextTick === 'function') await this.$nextTick();
            const root = this.$refs?.editorDialog || this.$el;
            if (this.nameError) {
                root?.querySelector('#wf-name')?.focus();
            } else if (this.s.error === 'condition_required') {
                root?.querySelector('[data-testid="add-condition"]')?.focus();
            } else if (this.invalidConditionIndex >= 0) {
                root?.querySelector(`#wf-v${this.invalidConditionIndex}`)?.focus();
            }
            return false;
        },
    },
    mounted() { if (this.autoLoad && !this.s.loaded) this.controller.load(); },
    template: `
<section aria-labelledby="wf-title" class="wf-panel workspace-top" :aria-busy="s.loading || s.busy ? 'true' : 'false'">
  <h2 id="wf-title" class="cl-sr-only">{{ labels.title }}</h2>
  <div class="record-filter-grid worklist-filter-grid" role="group" :aria-label="labels.directGroup" data-testid="filter-toolbar">
    <label for="wf-search"><span>Suche</span>
      <span class="record-search-field">
        <i data-clinic-icon="search" aria-hidden="true"></i>
        <input id="wf-search" type="search" maxlength="200" autocomplete="off" class="record-select"
               :placeholder="labels.search" :value="s.query"
               @keydown.enter.prevent="controller.setQuery($event.target.value)"
               @change="controller.setQuery($event.target.value)">
      </span>
    </label>
    <slot name="status"></slot>
    <label for="wf-select"><span>Gespeicherte Filter</span>
      <select id="wf-select" class="record-select" :value="s.selectedId || ''" @change="controller.select($event.target.value || null)">
        <option value="">{{ labels.none }}</option>
        <option v-for="f in s.filters" :key="f.id" :value="f.id">{{ f.name }}</option>
      </select>
    </label>
    <div class="record-filter-field">
      <button type="button" class="record-select record-more-filters-btn" data-testid="filter-toggle" aria-controls="wf-editor"
              :aria-expanded="open ? 'true' : 'false'" @click="toggleEditor">
        <i data-clinic-icon="filter" aria-hidden="true"></i> {{ labels.filter }}
        <span v-if="activeCount" class="num-circle" data-testid="filter-count"><span class="cl-sr-only">{{ labels.activeCount }}: </span>{{ activeCount }}</span>
      </button>
    </div>
  </div>
  <ul v-if="chips.length" class="record-active-filters" data-testid="active-filters" :aria-label="labels.activeFilters">
    <li v-for="chip in chips" :key="chip.key">
      <button type="button" class="record-filter-chip" data-testid="remove-filter" :data-filter="chip.key"
              :aria-label="chip.removeLabel" :title="chip.removeLabel" @click="removeChip(chip.key)">
        <span>{{ chip.label }}</span><span class="cl-sr-only"> entfernen</span><i data-clinic-icon="remove" aria-hidden="true"></i>
      </button>
    </li>
  </ul>
  <p v-if="criteria.length" class="cl-hint" data-testid="filter-criteria">{{ labels.criteria }}: {{ criteria.join('; ') }}</p>
  <div role="status" aria-live="polite">
    <p v-if="s.message && !s.error" class="cl-note">{{ s.message }}</p>
  </div>
  <div v-if="s.error && !fieldError && !open" role="alert" class="cl-alert" data-testid="filter-error">
    <span>{{ s.message }}</span>
    <button type="button" class="btn btn--ghost btn--sm" v-if="s.error === 'network'" @click="controller.load()">{{ labels.reload }}</button>
  </div>
  <dialog ref="editorDialog" id="wf-editor" class="clinic-dialog clinic-dialog--wide" aria-labelledby="wf-editor-title" data-testid="filter-editor" @close="open = false">
    <form @submit.prevent="saveDraft(false)" novalidate>
      <header class="clinic-dialog__head">
        <div class="clinic-dialog__titles">
          <h2 id="wf-editor-title" class="clinic-dialog__title">{{ labels.editor }}</h2>
          <p id="wf-count" class="clinic-dialog__subtitle" aria-live="polite">{{ countLabel }}</p>
        </div>
      </header>
      <div class="clinic-dialog__body cl-grow">
        <p v-if="open && s.error && !fieldError" class="clinic-dialog__error" role="alert" data-testid="filter-editor-error">{{ s.message }}
          <button type="button" class="button" v-if="s.error === 'network'" @click="controller.load()">{{ labels.reload }}</button></p>
        <label for="wf-name" class="cl-label cl-namefield clinic-dialog__field">{{ labels.name }}
          <input id="wf-name" type="text" class="field" maxlength="60" autocomplete="off" autofocus v-model="s.draft.name"
                 :readonly="!s.specLoaded"
                 :aria-invalid="nameError ? 'true' : 'false'"
                 :aria-describedby="nameError ? 'wf-name-error' : undefined">
        </label>
        <p v-if="nameError" id="wf-name-error" role="alert" class="cl-alert" data-testid="wf-name-error">{{ s.message }}</p>
        <p v-if="s.error === 'condition_required'" id="wf-conditions-error" role="alert" class="cl-alert" data-testid="wf-conditions-error">{{ s.message }}</p>
        <p v-else-if="!s.draft.conditions.length" class="cl-hint">{{ labels.noConditions }}</p>
        <div class="cl-conditions">
          <fieldset v-for="(c, i) in s.draft.conditions" :key="i" class="cl-condition">
            <legend>{{ labels.fields[c.field] || c.field }}</legend>
            <label :for="'wf-f' + i" class="cl-label">{{ labels.field }}
              <select :id="'wf-f' + i" class="field" v-model="c.field">
                <option v-for="f in fields" :key="f" :value="f">{{ labels.fields[f] }}</option>
              </select>
            </label>
            <label :for="'wf-o' + i" class="cl-label">{{ labels.op }}
              <select :id="'wf-o' + i" class="field" v-model="c.op">
                <option v-for="o in operators" :key="o" :value="o">{{ labels.ops[o] }}</option>
              </select>
            </label>
            <label v-if="c.op !== 'is_null'" :for="'wf-v' + i" class="cl-label">{{ labels.value }}
              <input :id="'wf-v' + i" type="text" class="field" autocomplete="off" v-model="c.value"
                     :aria-invalid="i === invalidConditionIndex ? 'true' : 'false'"
                     :aria-describedby="i === invalidConditionIndex ? 'wf-value-error' : undefined">
            </label>
            <span v-else></span>
            <button type="button" class="button" @click="controller.removeCondition(i)">{{ labels.removeCondition }}</button>
            <p v-if="i === invalidConditionIndex" id="wf-value-error" role="alert" class="cl-alert" data-testid="wf-value-error">{{ c.value.trim() ? s.message : labels.errors.value_required }}</p>
          </fieldset>
        </div>
        <button type="button" class="button" data-testid="add-condition"
                :aria-describedby="s.error === 'condition_required' ? 'wf-conditions-error' : undefined"
                @click="controller.addCondition()">{{ labels.addCondition }}</button>
      </div>
      <footer class="clinic-dialog__foot">
        <div class="clinic-dialog__actions">
          <button type="button" class="button" @click="closeEditor">Abbrechen</button>
          <button type="button" class="button danger" :disabled="s.busy || !s.specLoaded || !s.selectedId" @click="removeFilter">{{ labels.remove }}</button>
          <button type="button" class="button" :disabled="s.busy || !s.specLoaded || s.limitReached || !s.selectedId" @click="saveDraft(true)">{{ labels.saveNew }}</button>
          <button type="submit" class="button accent" :disabled="s.busy || !s.specLoaded">{{ labels.save }}</button>
        </div>
      </footer>
    </form>
  </dialog>
</section>`,
};
