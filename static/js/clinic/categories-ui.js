/**
 * Category set editor and send-form preview (PAR-CFG-003).
 *
 * Sets come from GET /api/clinic/v1/categories. Edits stay in memory as drafts
 * until saved through the categories API with the set version as expected
 * revision for updates. The same match rule as the server (case-insensitive
 * substring, src/clinic/presets.py validate_category_requirement) decides
 * whether a pending selection stays valid, so a removal that would invalidate
 * one is rejected before any request. Clinical selection values are never
 * written to browser storage. Status colours come from tokens.js only.
 */

import { adminListComponents, useAdminFormDialog, useAdminListSearch } from './admin-list.js';
import { createClinicApiClient } from './api-client.js';
import { surfaceFor } from './tokens.js';

export const CATEGORIES = '/categories';

export const LABELS = Object.freeze({
    title: 'Kategorien',
    required: 'Pflichtfeld',
    add: 'Kategorie hinzufügen',
    remove: 'Entfernen',
    save: 'Speichern',
    preview: 'Vorschau fürs Senden',
    name: 'Neue Kategorie',
    list: 'Kategorien der Gruppe',
});

const REASONS = Object.freeze({
    empty_category: 'Eine Kategorie darf nicht leer sein.',
    duplicate_category: 'Diese Kategorie existiert bereits.',
    invalid_name: 'Geben Sie einen Gruppennamen mit höchstens 128 Zeichen ein.',
    unsaved_set: 'Speichern oder verwerfen Sie zuerst die neue Gruppe.',
    empty_set: 'Fügen Sie mindestens eine Kategorie hinzu.',
    no_category: 'Eine Pflichtgruppe braucht mindestens eine Kategorie.',
    pending_selection_invalid: 'Eine ausstehende Auswahl wäre danach ungültig.',
    unknown_set: 'Die Kategoriegruppe ist unbekannt.',
    stale_version: 'Der Stand ist veraltet. Bitte neu laden.',
    permission: 'Keine Berechtigung für diese Aktion.',
    failure: 'Das Speichern ist fehlgeschlagen.',
    create_unconfirmed: 'Die neue Gruppe wurde nicht bestätigt. Laden Sie die Kategorien vor einem weiteren Versuch neu.',
});

// Keyboard states: Enter adds, Delete/Backspace removes the focused entry.
export const KEYS = Object.freeze({ add: 'Enter', remove: ['Delete', 'Backspace'] });

function matches(categories, value) {
    const text = String(value || '').trim().toLowerCase();
    return text !== '' && categories.some((cat) => text.includes(cat.toLowerCase()));
}

function refuse(code) {
    return { ok: false, code: code, message: REASONS[code] || REASONS.failure };
}

function editableSet(item) {
    return {
        id: item.id,
        name: item.name,
        version: item.version,
        categories: item.categories.slice(),
        required: !!item.required,
        targetField: item.target_field,
        scope: item.scope,
        stale: false,
    };
}

/**
 * @param {{client?: object}} [options]
 */
export function createCategoriesEditor(options) {
    const client = (options && options.client) || createClinicApiClient();
    const wrap = (options && options.reactive) || ((value) => value);
    const state = wrap({
        loaded: false,
        sets: [], // { id, name, version, categories, required, targetField, stale }
        selections: {}, // setId -> pending value (memory only)
        status: 'normal',
    });

    function find(setId) {
        return state.sets.find((row) => row.id === setId) || null;
    }

    function setStatus(status) {
        state.status = surfaceFor(status).status;
    }

    // The draft is always valid for what the caller has pending.
    function pendingBreaks(row, categories, required) {
        const value = state.selections[row.id];
        if (value === undefined || value === '') return false;
        if (!required) return false;
        return !matches(categories, value);
    }

    async function load() {
        setStatus('processing');
        const row = await client.request(CATEGORIES);
        if (row.outcome !== 'ok') {
            setStatus(row.outcome === 'permission' ? 'warning' : 'error');
            return { ok: false, code: row.outcome === 'permission' ? 'permission' : 'failure', message: row.message };
        }
        const sets = (row.data && row.data.sets) || [];
        state.sets = sets.map(editableSet);
        state.loaded = true;
        setStatus('success');
        return { ok: true };
    }

    function select(setId, value) {
        if (typeof value === 'string' && value !== '') state.selections[setId] = value;
        else delete state.selections[setId];
    }

    function createSet(name) {
        const clean = name.trim();
        if (!clean || clean.length > 128) return refuse('invalid_name');
        if (find(null)) return refuse('unsaved_set');
        state.sets.unshift(editableSet({ id: null, name: clean, categories: [], target_field: 'notes' }));
        return { ok: true };
    }

    function cancelCreate() {
        state.sets = state.sets.filter((row) => row.id !== null);
        return { ok: true };
    }

    function addCategory(setId, name) {
        const row = find(setId);
        if (!row) return refuse('unknown_set');
        const clean = typeof name === 'string' ? name.trim() : '';
        if (!clean) return refuse('empty_category');
        if (row.categories.some((cat) => cat.toLowerCase() === clean.toLowerCase())) return refuse('duplicate_category');
        row.categories.push(clean);
        return { ok: true };
    }

    function removeCategory(setId, name) {
        const row = find(setId);
        if (!row) return refuse('unknown_set');
        const next = row.categories.filter((cat) => cat !== name);
        if (next.length === row.categories.length) return { ok: true };
        if (row.required && next.length === 0) return refuse('no_category');
        if (pendingBreaks(row, next, row.required)) return refuse('pending_selection_invalid');
        row.categories = next;
        return { ok: true };
    }

    function setRequired(setId, required) {
        const row = find(setId);
        if (!row) return refuse('unknown_set');
        const flag = !!required;
        if (flag && row.categories.length === 0) return refuse('no_category');
        if (pendingBreaks(row, row.categories, flag)) return refuse('pending_selection_invalid');
        row.required = flag;
        return { ok: true };
    }

    /** Send-form rows as the draft would produce them. */
    function preview() {
        return state.sets.map((row) => {
            const value = state.selections[row.id] || '';
            return {
                setId: row.id,
                label: row.name,
                field: row.targetField,
                required: row.required,
                options: row.categories.slice(),
                satisfied: !row.required || matches(row.categories, value),
                ariaLabel: row.name + (row.required ? ' (' + LABELS.required + ')' : ''),
            };
        });
    }

    async function save(setId) {
        const row = find(setId);
        if (!row) return refuse('unknown_set');
        if (row.stale) return refuse('stale_version');
        if (row.categories.length === 0) return refuse('empty_set');
        setStatus('processing');
        const creating = row.id === null;
        const body = { categories: row.categories.slice(), required: row.required };
        const result = await client.request(CATEGORIES, creating
            ? { method: 'POST', body: { ...body, name: row.name } }
            : { method: 'PUT', body: { ...body, id: row.id, version: row.version } });
        if (result.outcome === 'ok' && result.data?.id && Number.isInteger(result.data.version)) {
            Object.assign(row, editableSet(result.data));
            setStatus('success');
            return { ok: true };
        }
        if (result.outcome === 'conflict') {
            row.stale = true;
            setStatus('warning');
            return refuse('stale_version');
        }
        setStatus(result.outcome === 'permission' ? 'warning' : 'error');
        if (creating && !['permission', 'validation'].includes(result.outcome)) {
            row.stale = true;
            return refuse('create_unconfirmed');
        }
        return refuse(result.outcome === 'permission' ? 'permission' : 'failure');
    }

    /** Keyboard handler for the entry input and entry buttons. */
    function onKey(setId, event, value) {
        if (!event) return { ok: false };
        if (event.key === KEYS.add) return addCategory(setId, value);
        if (KEYS.remove.includes(event.key)) return removeCategory(setId, value);
        return { ok: false };
    }

    function reset() {
        state.sets = [];
        state.selections = {};
        state.loaded = false;
        state.status = 'normal';
        client.switchContext({ accountId: null, dictationId: null });
    }

    return { state, load, select, createSet, cancelCreate, addCategory, removeCategory, setRequired, preview, save, onKey, reset };
}

/**
 * Vue composable. `vue` supplies { reactive } (the global Vue build or an
 * import). The returned editor shares one reactive state object.
 */
export function useCategoriesEditor(vue, options) {
    const editor = createCategoriesEditor(Object.assign({}, options, { reactive: vue.reactive }));
    return Object.assign(editor, { labels: LABELS, keys: KEYS });
}

/**
 * Component definition for the admin mount (w226). Markup carries labels and
 * roles; the colours are CSS variables from tokens.js.
 */
export function categoriesComponent(vue, options) {
    return {
        name: 'ClinicCategories',
        components: adminListComponents(vue),
        setup() {
            const editor = useCategoriesEditor(vue, options);
            const canManage = options?.canManage === true;
            const name = vue.ref('');
            const createOpen = vue.ref(false);
            const loadState = vue.ref('loading');
            const closeCreate = () => { createOpen.value = false; name.value = ''; };
            const { dialog: createDialog, cancel: cancelCreateDialog } = useAdminFormDialog(vue, () => createOpen.value, closeCreate);
            // Editing a group (existing or new draft) is a dialog as well: editId null = the unsaved draft.
            const editOpen = vue.ref(false);
            const editId = vue.ref(null);
            const editRow = vue.computed(() => (editOpen.value ? editor.state.sets.find((row) => row.id === editId.value) || null : null));
            const openEdit = (row) => { feedback.value = ''; editId.value = row.id; editOpen.value = true; };
            const closeEdit = () => {
                if (editId.value === null && editor.state.sets.some((row) => row.id === null)) report(editor.cancelCreate());
                editOpen.value = false;
            };
            const { dialog: editDialog, cancel: cancelEditDialog } = useAdminFormDialog(vue, () => editOpen.value, closeEdit);
            const { query, matches } = useAdminListSearch(vue);
            const visible = vue.computed(() => editor.state.sets.filter((row) => row.id === null || matches(row.name, ...row.categories)));
            const feedback = vue.ref('');
            const report = (result, success = '') => { feedback.value = result.ok ? success : result.message; };
            const load = async () => {
                loadState.value = 'loading';
                const result = await editor.load();
                loadState.value = result.ok ? '' : result.code === 'permission' ? 'denied' : 'error';
                report(result);
            };
            void load();
            return {
                editor, canManage, name, feedback, editOpen, editRow, openEdit, closeEdit, editDialog, cancelEditDialog, createDialog, cancelCreateDialog, closeCreate, report, load, loadState, createOpen, query, visible,
                create() {
                    const result = editor.createSet(name.value);
                    report(result);
                    if (result.ok) {
                        name.value = '';
                        createOpen.value = false;
                        openEdit(editor.state.sets.find((row) => row.id === null));
                    }
                },
                add(row, input) {
                    const result = editor.addCategory(row.id, input.value);
                    report(result);
                    if (result.ok) input.value = '';
                },
                toggle(row, input) {
                    report(editor.setRequired(row.id, input.checked));
                    input.checked = row.required;
                },
                async save(row) {
                    const result = await editor.save(row.id);
                    report(result, row.name + ' gespeichert.');
                    if (result.ok) editOpen.value = false;
                },
            };
        },
        template: `
<section role="region" aria-labelledby="clinic-cat-title" :aria-busy="editor.state.status === 'processing'"
  class="v8-page v8-admin-page cadm-list" data-admin-blueprint="ABP-01">
  <admin-page-header title="${LABELS.title}" title-id="clinic-cat-title">
    <template #actions>
      <button v-if="canManage && !loadState && !editor.state.sets.some(row => row.id === null)" type="button" class="btn btn--primary"
        aria-haspopup="dialog" @click="createOpen = true">Gruppe anlegen</button>
    </template>
  </admin-page-header>
  <admin-list-state v-if="loadState" :state="loadState" :text="loadState === 'loading' ? 'Kategorien werden geladen.' : feedback || 'Kategorien konnten nicht geladen werden.'">
    <button v-if="loadState === 'error'" type="button" class="btn btn--ghost" @click="load">Erneut laden</button>
  </admin-list-state>
  <div v-show="!loadState" class="stack">
    <dialog ref="createDialog" class="clinic-dialog" aria-labelledby="clinic-cat-create-title" data-testid="popup-categories-create" @cancel.prevent="cancelCreateDialog()">
      <form v-if="createOpen" @submit.prevent="create">
        <header class="clinic-dialog__head"><h2 id="clinic-cat-create-title" class="clinic-dialog__title">Gruppe anlegen</h2></header>
        <div class="clinic-dialog__body">
          <div class="clinic-dialog__field">
            <label for="clinic-cat-name">Name der Gruppe</label>
            <input id="clinic-cat-name" ref="newName" v-model="name" type="text" maxlength="128" required autofocus :disabled="editor.state.status === 'processing'">
          </div>
        </div>
        <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
          <button type="button" class="button" @click="closeCreate">Abbrechen</button>
          <button type="submit" class="button accent" :disabled="editor.state.status === 'processing'">Kategorien erfassen</button>
        </div></footer>
      </form>
    </dialog>
    <admin-list-state v-if="!canManage" state="read-only" text="Sie können die Kategorien ansehen."></admin-list-state>
    <p v-if="(feedback || editor.state.status === 'processing') && !editOpen" :role="editor.state.status === 'error' ? 'alert' : 'status'" class="hint">{{ editor.state.status === 'processing' ? 'Bitte warten …' : feedback }}</p>
    <button v-if="editor.state.sets.some(row => row.stale)" type="button" class="button" :disabled="editor.state.status === 'processing'" @click="load">Kategorien neu laden</button>
    <div class="cadm-card cadm-card--zones">
      <div class="cadm-card__head">
        <div class="cadm-list-filters">
          <label for="cat-search" class="field search">Kategorien suchen<input id="cat-search" type="search" v-model="query"></label>
          <button v-if="query && visible.length" type="button" class="btn btn--ghost" @click="query = ''">Filter zurücksetzen</button>
        </div>
      </div>
      <div class="cadm-card__body cadm-card__body--flush">
        <admin-list-state v-if="!editor.state.sets.length" state="empty" icon="empty" title="Noch keine Kategorien" text="Noch keine Kategoriegruppen vorhanden."></admin-list-state>
        <admin-list-state v-else-if="!visible.length" state="no-results" icon="no-match" title="Keine Treffer" text="Keine Kategoriegruppen für diese Suche.">
          <button type="button" class="btn btn--ghost" @click="query = ''">Filter zurücksetzen</button>
        </admin-list-state>
        <ul v-if="editor.state.sets.length" v-show="visible.length" role="list" aria-label="${LABELS.list}" class="cadm-rows">
          <li v-for="row in editor.state.sets" v-show="visible.includes(row)" :key="row.id" class="cadm-list-item cadm-row">
            <span class="cadm-row__main">{{ row.name }}</span>
            <span class="cadm-row__side">
              <span v-if="row.id === null" class="pill-status pill-status--pending">Entwurf</span>
              <span v-if="row.required" class="pill-status pill-status--info">${LABELS.required}</span>
              <admin-icon-action icon="edit" label="Bearbeiten" :aria-label="row.name + ' bearbeiten'" aria-haspopup="dialog" @click="openEdit(row)"></admin-icon-action>
            </span>
          </li>
        </ul>
      </div>
      <div v-if="editor.state.sets.length" class="cadm-card__foot">
        <p role="status" class="hint">{{ visible.length }} von {{ editor.state.sets.length }} Gruppen</p>
      </div>
    </div>
    <dialog ref="editDialog" class="clinic-dialog clinic-dialog--wide" aria-labelledby="clinic-cat-edit-title" data-testid="popup-categories-edit" @cancel.prevent="cancelEditDialog()">
      <div v-if="editRow">
        <header class="clinic-dialog__head"><h2 id="clinic-cat-edit-title" class="clinic-dialog__title">{{ editRow.name }}</h2></header>
        <div class="clinic-dialog__body">
          <fieldset class="min-w-0 border-0 p-0" :disabled="!canManage || editRow.stale || editor.state.status === 'processing'">
            <legend class="sr-only">{{ editRow.name }}</legend>
            <label class="inline-label"><input type="checkbox" :checked="editRow.required" @change="toggle(editRow, $event.target)"> ${LABELS.required}</label>
            <ul v-if="editRow.categories.length" role="list" aria-label="${LABELS.list}" class="my-3 space-y-1">
              <li v-for="cat in editRow.categories" :key="cat" class="actions justify-between">
                <span class="min-w-0 break-words">{{ cat }}</span>
                <button v-if="canManage" type="button" class="button quiet" :aria-label="cat + ' entfernen'" @click="report(editor.removeCategory(editRow.id, cat))" @keydown.delete.prevent="report(editor.onKey(editRow.id, $event, cat))" @keydown.backspace.prevent="report(editor.onKey(editRow.id, $event, cat))">${LABELS.remove}</button>
              </li>
            </ul>
            <form v-if="canManage" class="actions my-3" @submit.prevent="add(editRow, $event.target.elements.category)">
              <input name="category" type="text" maxlength="128" required aria-label="${LABELS.name}" placeholder="${LABELS.name}" class="min-w-0 flex-1">
              <button type="submit" class="button">${LABELS.add}</button>
            </form>
          </fieldset>
          <p v-if="editRow.stale" role="alert" class="hint">Der Stand ist veraltet. Bitte neu laden.</p>
          <p v-if="feedback" :role="editor.state.status === 'error' ? 'alert' : 'status'" class="hint">{{ feedback }}</p>
        </div>
        <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
          <button type="button" class="button" @click="closeEdit()">{{ editRow.id === null ? 'Verwerfen' : 'Schliessen' }}</button>
          <button v-if="canManage" type="button" class="button accent" :disabled="editRow.stale || editor.state.status === 'processing'" @click="save(editRow)">${LABELS.save}</button>
        </div></footer>
      </div>
    </dialog>
  </div>
  <details v-if="!loadState && editor.state.sets.length" class="mt-4">
    <summary class="btn btn--ghost">${LABELS.preview}</summary>
    <ul role="list" class="mt-2 space-y-1 text-sm">
      <li v-for="item in editor.preview()" :key="item.setId" :aria-label="item.ariaLabel" class="actions"><span class="min-w-0 break-words">{{ item.label }}</span> <span v-if="item.required" class="muted">${LABELS.required}</span></li>
    </ul>
  </details>
</section>`,
    };
}

export const RequiredCategories = {
    props: { items: Array, disabled: Boolean },
    emits: ['select'],
    template: `
<section class="panel mb-3 text-left" aria-labelledby="crv-categories-title">
  <h2 id="crv-categories-title" class="min-w-0 break-words">Pflichtkategorien</h2>
  <div v-for="item in items" :key="item.id" class="field">
    <label :for="'crv-category-' + item.id" class="break-words">{{ item.name }}</label>
    <select :id="'crv-category-' + item.id" class="!border-ui-text-muted" :value="item.value" required :disabled="disabled"
            @change="$emit('select', item.id, $event.target.value)">
      <option value="">Kategorie wählen</option>
      <option v-for="value in item.categories" :key="value" :value="value">{{ value }}</option>
    </select>
  </div>
</section>`,
};
