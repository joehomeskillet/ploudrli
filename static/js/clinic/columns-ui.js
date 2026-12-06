/**
 * Metadata column definition editor and preview (PAR-CFG-005).
 *
 * Server contract (src/clinic/routes_metadata_fields.py, registered by x29):
 * definitions come from GET /api/clinic/v1/metadata-fields and are saved with
 * PUT /api/clinic/v1/metadata-fields/<name> through api-client (no parity
 * command). The version is an opaque content hash sent back as
 * expected_version; HTTP 409 (stale_version) marks the row stale. If the
 * endpoint is not registered yet, load() returns code "endpoint_missing".
 * Drafts apply the same bounds as src/clinic/routes_columns.py: display types
 * from DISPLAY_TYPES, field names matching the server identifier rule, and an
 * XML path restricted to plain element names (no DOCTYPE/entity, no axis,
 * wildcard or predicate syntax). Preview rows are HTML-escaped and refuse
 * fields that are unavailable, inactive or not readable for the caller.
 * Clinical values stay in memory and are never written to browser storage.
 * Status colours come from tokens.js only.
 */

import { adminListComponents, useAdminFormDialog, useAdminListSearch } from './admin-list.js';
import { createClinicApiClient } from './api-client.js';
import { surfaceFor } from './tokens.js';

const FIELDS = '/metadata-fields';

// Server contract provided by src/clinic/routes_metadata_fields.py (x28).
export const SERVER_CONTRACT = Object.freeze({
    implemented: true,
    provider: 'x28',
    list: Object.freeze({ method: 'GET', path: '/api/clinic/v1' + FIELDS, item: Object.freeze(['name', 'label', 'field_type', 'xml_path', 'version']) }),
    save: Object.freeze({ method: 'PUT', path: '/api/clinic/v1' + FIELDS + '/<name>', payload: Object.freeze(['label', 'field_type', 'xml_path', 'display_format']), expected: 'expected_version' }),
});

export const DISPLAY_TYPES = Object.freeze(['string', 'integer', 'decimal', 'boolean', 'date', 'datetime']);
export const MAX_XML_PATH = 256;
export const MAX_FIELDS = 30;
export const MAX_FORMAT = 64;

const FIELD_NAME = /^[A-Za-z][A-Za-z0-9_]{0,63}$/;
const XML_PATH = /^[A-Za-z_][A-Za-z0-9_.-]*(\/[A-Za-z_][A-Za-z0-9_.-]*){0,7}$/;
const RESERVED = Object.freeze(['constructor', 'prototype', '__proto__']);

export const LABELS = Object.freeze({
    title: 'Spalten',
    list: 'Vorhandene Spalten',
    label: 'Bezeichnung',
    displayType: 'Anzeigetyp',
    xmlPath: 'XML-Pfad',
    displayFormat: 'Anzeigeformat',
    name: 'Spaltenname',
    create: 'Neue Spalte anlegen',
    add: 'Anlegen',
    save: 'Speichern',
    preview: 'Vorschau Spalten',
    empty: 'Kein Wert',
});

export const TYPE_LABELS = Object.freeze({
    string: 'Text',
    integer: 'Ganzzahl',
    decimal: 'Dezimalzahl',
    boolean: 'Ja/Nein',
    date: 'Datum',
    datetime: 'Datum und Uhrzeit',
});

const REASONS = Object.freeze({
    unknown_field: 'Die Spalte ist unbekannt.',
    bad_display_type: 'Dieser Anzeigetyp wird nicht unterstützt.',
    bad_xml_path: 'Der XML-Pfad ist ungültig oder zu lang.',
    bad_key: 'Der Spaltenname ist ungültig.',
    bad_display_format: 'Das Anzeigeformat ist ungültig oder zu lang.',
    exists: 'Eine Spalte mit diesem Namen existiert bereits.',
    bad_label: 'Die Bezeichnung darf nicht leer sein.',
    too_many: 'Es sind höchstens 30 Spalten möglich.',
    unavailable: 'Die Spalte ist nicht verfügbar.',
    unauthorized: 'Keine Berechtigung für diese Spalte.',
    stale_version: 'Der Stand ist veraltet. Bitte neu laden.',
    permission: 'Keine Berechtigung für diese Aktion.',
    validation: 'Die Eingabe wurde vom Server abgelehnt.',
    failure: 'Das Speichern ist fehlgeschlagen.',
    endpoint_missing: 'Die Spalten konnten nicht geladen werden.',
});

// Keyboard states: Enter saves the focused row, Escape reverts it.
export const KEYS = Object.freeze({ save: 'Enter', revert: 'Escape' });

export function escapeHtml(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, (ch) => (
        { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]
    ));
}

const xmlDateTimeFormat = typeof Intl !== 'undefined'
    ? new Intl.DateTimeFormat('de-CH', {
        timeZone: 'Europe/Zurich', day: '2-digit', month: '2-digit', year: 'numeric',
        hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23',
    })
    : null;

/**
 * Apply a metadata display_format for worklist cells and the columns preview.
 * Raw identity and UTC values stay unchanged; only the returned text is formatted.
 */
export function formatXmlCellDisplay(value, { type, format } = {}) {
    if (value == null || value === '') return '';
    const text = String(value);
    if (!format) return text;
    if (type === 'string' && (format === 'Nachname, Vorname' || format === 'Vorname Nachname')) {
        const name = /^([^,]+),\s*([^,]+)$/.exec(text);
        if (name) return format === 'Vorname Nachname' ? `${name[2].trim()} ${name[1].trim()}` : text;
        const parts = /^([^\s,]+)\s+([^\s,]+)$/.exec(text);
        return parts && format === 'Nachname, Vorname' ? `${parts[2]}, ${parts[1]}` : text;
    }
    if (type !== 'date' && type !== 'datetime') return text;
    const calendar = /^(\d{4})-(\d{2})-(\d{2})/.exec(text);
    const at = new Date(text);
    if (!calendar || Number.isNaN(at.getTime())) return text;
    const day = calendar[0];
    const utcDay = new Date(day);
    if (Number.isNaN(utcDay.getTime()) || !utcDay.toISOString().startsWith(day)) return text;
    let parts = { year: calendar[1], month: calendar[2], day: calendar[3] };
    if (type === 'datetime') {
        if (!/^T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})$/.test(text.slice(day.length))) return text;
        if (!xmlDateTimeFormat) return text;
        parts = Object.fromEntries(xmlDateTimeFormat.formatToParts(at).map(({ type: part, value: token }) => [part, token]));
    } else if (text !== day) return text;
    const tokens = { YYYY: 'year', yyyy: 'year', MM: 'month', DD: 'day', dd: 'day', HH: 'hour', mm: 'minute', ss: 'second' };
    const pattern = /YYYY|yyyy|MM|DD|dd|HH|mm|ss/g;
    const requested = format.match(pattern);
    if (!requested || requested.some((token) => !parts[tokens[token]])) return text;
    return format.replace(pattern, (token) => parts[tokens[token]]);
}

function refuse(code) {
    return { ok: false, code: code, message: REASONS[code] || REASONS.failure };
}

/**
 * @param {{client?: object, reactive?: function}} [options]
 */
export function createColumnsEditor(options) {
    const client = (options && options.client) || createClinicApiClient();
    const wrap = (options && options.reactive) || ((value) => value);
    const state = wrap({
        loaded: false,
        fields: [], // { name, label, displayType, xmlPath, displayFormat, version, available, readable, active, stale, saved }
        status: 'normal',
    });

    function find(name) {
        return state.fields.find((row) => row.name === name) || null;
    }

    function setStatus(status) {
        state.status = surfaceFor(status).status;
    }

    async function load() {
        setStatus('processing');
        const row = await client.request(FIELDS);
        if (row.outcome !== 'ok') {
            if (row.status === 404 || row.status === 405) {
                setStatus('warning');
                return refuse('endpoint_missing');
            }
            setStatus(row.outcome === 'permission' ? 'warning' : 'error');
            return { ok: false, code: row.outcome === 'permission' ? 'permission' : 'failure', message: row.message };
        }
        const items = (row.data && row.data.fields) || [];
        state.fields = items.slice(0, MAX_FIELDS).filter((item) => (
            item && typeof item.name === 'string' && FIELD_NAME.test(item.name) && !RESERVED.includes(item.name)
        )).map((item) => {
            const draft = {
                name: item.name,
                label: String(item.label || ''),
                displayType: item.field_type,
                xmlPath: item.xml_path || '',
                displayFormat: item.display_format || '',
                version: item.version,
                available: item.available !== false,
                readable: item.readable !== false,
                active: item.is_active !== false,
                stale: false,
            };
            draft.saved = { label: draft.label, displayType: draft.displayType, xmlPath: draft.xmlPath, displayFormat: draft.displayFormat };
            return draft;
        });
        state.loaded = true;
        setStatus('success');
        return { ok: true };
    }

    function editable(name) {
        const row = find(name);
        if (!row) return [null, refuse('unknown_field')];
        if (!row.available || !row.active) return [null, refuse('unavailable')];
        if (!row.readable) return [null, refuse('unauthorized')];
        return [row, null];
    }

    function setDisplayType(name, type) {
        const [row, refusal] = editable(name);
        if (refusal) return refusal;
        if (!DISPLAY_TYPES.includes(type)) return refuse('bad_display_type');
        row.displayType = type;
        return { ok: true };
    }

    function setXmlPath(name, path) {
        const [row, refusal] = editable(name);
        if (refusal) return refusal;
        const clean = typeof path === 'string' ? path.trim() : '';
        if (clean === '') {
            row.xmlPath = '';
            return { ok: true };
        }
        if (clean.length > MAX_XML_PATH || !XML_PATH.test(clean)) return refuse('bad_xml_path');
        row.xmlPath = clean;
        return { ok: true };
    }

    function cleanFormat(format) {
        const clean = typeof format === 'string' ? format.trim() : '';
        // eslint-disable-next-line no-control-regex
        if (clean.length > MAX_FORMAT || /[\u0000-\u001f\u007f]/.test(clean)) return null;
        return clean;
    }

    function setDisplayFormat(name, format) {
        const [row, refusal] = editable(name);
        if (refusal) return refusal;
        const clean = cleanFormat(format);
        if (clean === null) return refuse('bad_display_format');
        row.displayFormat = clean;
        return { ok: true };
    }

    /**
     * Create a new column definition with PUT /metadata-fields/<name> and no
     * expected_version (the server creates it only if the name is unused).
     * draft: { name, label, displayType, xmlPath, displayFormat }.
     */
    async function create(draft) {
        const input = draft || {};
        const name = typeof input.name === 'string' ? input.name.trim() : '';
        if (!FIELD_NAME.test(name) || RESERVED.includes(name)) return refuse('bad_key');
        if (find(name)) return refuse('exists');
        if (state.fields.length >= MAX_FIELDS) return refuse('too_many');
        const label = typeof input.label === 'string' ? input.label.trim() : '';
        if (!label || label.length > 128) return refuse('bad_label');
        const type = input.displayType || 'string';
        if (!DISPLAY_TYPES.includes(type)) return refuse('bad_display_type');
        const path = typeof input.xmlPath === 'string' ? input.xmlPath.trim() : '';
        if (path !== '' && (path.length > MAX_XML_PATH || !XML_PATH.test(path))) return refuse('bad_xml_path');
        const format = cleanFormat(input.displayFormat);
        if (format === null) return refuse('bad_display_format');
        setStatus('processing');
        const body = { label: label, field_type: type, xml_path: path || null };
        if (format) body.display_format = format;
        const result = await client.request(FIELDS + '/' + name, { method: 'PUT', body: body });
        if (result.outcome === 'ok') {
            const data = result.data || {};
            const row = {
                name: name,
                label: label,
                displayType: type,
                xmlPath: path,
                displayFormat: format,
                version: typeof data.version === 'string' ? data.version : undefined,
                available: true,
                readable: true,
                active: true,
                stale: false,
            };
            row.saved = { label: label, displayType: type, xmlPath: path, displayFormat: format };
            state.fields.push(row);
            setStatus('success');
            return { ok: true };
        }
        if (result.outcome === 'conflict') {
            setStatus('warning');
            return refuse('exists');
        }
        if (result.outcome === 'validation') {
            setStatus('error');
            return refuse('validation');
        }
        setStatus(result.outcome === 'permission' ? 'warning' : 'error');
        return refuse(result.outcome === 'permission' ? 'permission' : 'failure');
    }

    function setLabel(name, label) {
        const [row, refusal] = editable(name);
        if (refusal) return refusal;
        const clean = typeof label === 'string' ? label.trim() : '';
        if (!clean || clean.length > 128) return refuse('bad_label');
        row.label = clean;
        return { ok: true };
    }

    /**
     * Preview projected columns as the worklist would show them. `projected`
     * is the server projection ({key,label,display_type,display_format,value}).
     * Keys without an available, readable, active definition are rejected
     * before anything is rendered. Values and labels come back HTML-escaped.
     */
    function preview(projected) {
        const rows = Array.isArray(projected) ? projected : [];
        if (rows.length > MAX_FIELDS) return refuse('too_many');
        const out = [];
        for (const item of rows) {
            const key = item && item.key;
            if (typeof key !== 'string' || !FIELD_NAME.test(key) || RESERVED.includes(key)) return refuse('bad_key');
            const [, refusal] = editable(key);
            if (refusal) return refusal;
            if (!DISPLAY_TYPES.includes(item.display_type)) return refuse('bad_display_type');
            const empty = item.value == null || item.value === '';
            const shown = empty ? LABELS.empty : formatXmlCellDisplay(item.value, {
                type: item.display_type,
                format: item.display_format || find(key)?.displayFormat || '',
            });
            out.push({
                key: key,
                label: escapeHtml(item.label),
                displayType: item.display_type,
                value: escapeHtml(shown),
                empty: empty,
                ariaLabel: escapeHtml(item.label) + ' (' + TYPE_LABELS[item.display_type] + ')',
            });
        }
        return { ok: true, rows: out };
    }

    async function save(name) {
        const [row, refusal] = editable(name);
        if (refusal) return refusal;
        if (row.stale) return refuse('stale_version');
        setStatus('processing');
        const body = {
            label: row.label,
            field_type: row.displayType,
            xml_path: row.xmlPath || null,
            expected_version: row.version,
        };
        if (row.displayFormat || row.saved.displayFormat) body.display_format = row.displayFormat || null;
        const result = await client.request(FIELDS + '/' + row.name, { method: 'PUT', body: body });
        if (result.outcome === 'ok') {
            const data = result.data || {};
            if (typeof data.version === 'string') row.version = data.version;
            row.saved = { label: row.label, displayType: row.displayType, xmlPath: row.xmlPath, displayFormat: row.displayFormat };
            setStatus('success');
            return { ok: true };
        }
        if (result.outcome === 'conflict') {
            row.stale = true;
            setStatus('warning');
            return refuse('stale_version');
        }
        if (result.outcome === 'validation') {
            setStatus('error');
            return refuse('validation');
        }
        setStatus(result.outcome === 'permission' ? 'warning' : 'error');
        return refuse(result.outcome === 'permission' ? 'permission' : 'failure');
    }

    function revert(name) {
        const row = find(name);
        if (!row) return refuse('unknown_field');
        row.label = row.saved.label;
        row.displayType = row.saved.displayType;
        row.xmlPath = row.saved.xmlPath;
        row.displayFormat = row.saved.displayFormat;
        return { ok: true };
    }

    /** Keyboard handler for a row: Enter saves, Escape reverts. */
    function onKey(name, event) {
        if (!event) return Promise.resolve({ ok: false });
        if (event.key === KEYS.save) return save(name);
        if (event.key === KEYS.revert) return Promise.resolve(revert(name));
        return Promise.resolve({ ok: false });
    }

    function reset() {
        state.fields = [];
        state.loaded = false;
        state.status = 'normal';
        client.switchContext({ accountId: null, dictationId: null });
    }

    return { state, load, create, setDisplayType, setXmlPath, setDisplayFormat, setLabel, preview, save, revert, onKey, reset };
}

/**
 * Vue composable. `vue` supplies { reactive } (the global Vue build or an
 * import). The returned editor shares one reactive state object.
 */
export function useColumnsEditor(vue, options) {
    const editor = createColumnsEditor(Object.assign({}, options, { reactive: vue.reactive }));
    return Object.assign(editor, { labels: LABELS, keys: KEYS, displayTypes: DISPLAY_TYPES, typeLabels: TYPE_LABELS });
}

/**
 * Component definition for the admin mount (w226). Markup carries labels and
 * roles; the colours are CSS variables from tokens.js.
 */
export function columnsComponent(vue, options) {
    return {
        name: 'ClinicColumns',
        components: adminListComponents(vue),
        setup() {
            const editor = useColumnsEditor(vue, options);
            const loadState = vue.ref('loading');
            const createOpen = vue.ref(false);
            const emptyDraft = () => ({ name: '', label: '', displayType: 'string', xmlPath: '', displayFormat: '' });
            const closeCreate = () => { createOpen.value = false; Object.assign(draft, emptyDraft()); };
            const { dialog: createDialog, cancel: cancelCreateDialog } = useAdminFormDialog(vue, () => createOpen.value, () => closeCreate());
            // Editing a column is a dialog too; Escape and Abbrechen revert to the saved values.
            const editName = vue.ref(null);
            const editRow = vue.computed(() => editor.state.fields.find((row) => row.name === editName.value) || null);
            const openEdit = (row) => { feedback.message = ''; editName.value = row.name; };
            const closeEdit = () => { if (editName.value !== null) editor.revert(editName.value); editName.value = null; };
            const { dialog: editDialog, cancel: cancelEditDialog } = useAdminFormDialog(vue, () => editName.value !== null, closeEdit);
            const { query, matches } = useAdminListSearch(vue);
            const visible = vue.computed(() => editor.state.fields.filter((row) => matches(row.label, row.name)));
            const draft = vue.reactive({ name: '', label: '', displayType: 'string', xmlPath: '', displayFormat: '' });
            const feedback = vue.reactive({ message: '', ok: false });
            async function load() {
                loadState.value = 'loading';
                const result = await editor.load();
                loadState.value = result.ok ? '' : result.code === 'permission' ? 'denied' : 'error';
                if (!result.ok) feedback.message = result.message;
            }
            void load();
            async function submit() {
                const result = await editor.create(draft);
                feedback.ok = !!result.ok;
                feedback.message = result.ok ? 'Die Spalte wurde angelegt.' : result.message;
                if (result.ok) {
                    Object.assign(draft, { name: '', label: '', displayType: 'string', xmlPath: '', displayFormat: '' });
                    createOpen.value = false;
                    vue.nextTick(() => document.getElementById('col-create')?.focus());
                }
            }
            async function save(name) {
                const result = await editor.save(name);
                feedback.ok = result.ok;
                feedback.message = result.ok ? 'Die Spalte wurde gespeichert.' : result.message;
                if (result.ok) editName.value = null;
            }
            return { editor, draft, feedback, submit, load, loadState, createOpen, createDialog, cancelCreateDialog, closeCreate, editName, editRow, openEdit, closeEdit, editDialog, cancelEditDialog, query, visible, save };
        },
        template: `
<section role="region" aria-labelledby="clinic-col-title" :aria-busy="editor.state.status === 'processing'"
  class="v8-page v8-admin-page cadm-list" data-admin-blueprint="ABP-01">
  <admin-page-header title="${LABELS.title}" title-id="clinic-col-title">
    <template #actions>
      <button v-if="!loadState" id="col-create" type="button" class="btn btn--primary" aria-haspopup="dialog"
        @click="feedback.message = ''; createOpen = true">${LABELS.create}</button>
    </template>
  </admin-page-header>
  <admin-list-state v-if="loadState" :state="loadState" :text="loadState === 'loading' ? 'Spalten werden geladen.' : feedback.message || 'Spalten konnten nicht geladen werden.'">
    <button v-if="loadState === 'error'" type="button" class="btn btn--ghost" @click="load">Erneut laden</button>
  </admin-list-state>
  <div v-show="!loadState" class="stack">
    <dialog ref="createDialog" class="clinic-dialog clinic-dialog--wide" aria-labelledby="clinic-col-create-title" data-testid="popup-columns-create" @cancel.prevent="cancelCreateDialog()">
      <form v-if="createOpen" aria-label="${LABELS.create}" @submit.prevent="submit">
        <header class="clinic-dialog__head"><h2 id="clinic-col-create-title" class="clinic-dialog__title">${LABELS.create}</h2></header>
        <div class="clinic-dialog__body">
          <div class="clinic-dialog__field">
            <label>${LABELS.name}
            <input ref="newName" type="text" class="font-mono" v-model="draft.name" maxlength="64" required autofocus></label>
          </div>
          <div class="clinic-dialog__field">
            <label>${LABELS.label}
            <input type="text" v-model="draft.label" maxlength="128" required></label>
          </div>
          <div class="clinic-dialog__field">
            <label>${LABELS.displayType}
            <select v-model="draft.displayType">
              <option v-for="type in editor.displayTypes" :key="type" :value="type">{{ editor.typeLabels[type] }}</option>
            </select></label>
          </div>
          <details class="v8-ui">
            <summary class="button !min-h-12">Datenquelle und Anzeigeformat</summary>
            <div class="clinic-dialog__field mt-2">
              <label>${LABELS.xmlPath}
              <input type="text" class="font-mono" v-model="draft.xmlPath" maxlength="${MAX_XML_PATH}"></label>
            </div>
            <div class="clinic-dialog__field">
              <label>${LABELS.displayFormat}
              <input type="text" class="font-mono" v-model="draft.displayFormat" maxlength="${MAX_FORMAT}"></label>
            </div>
          </details>
          <p v-if="feedback.message && !feedback.ok" role="alert" class="hint">{{ feedback.message }}</p>
        </div>
        <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
          <button type="button" class="button" @click="closeCreate()">Abbrechen</button>
          <button type="submit" class="button accent" :disabled="editor.state.status === 'processing'">${LABELS.add}</button>
        </div></footer>
      </form>
    </dialog>
    <p v-if="feedback.message && !createOpen && editName === null" :role="feedback.ok ? 'status' : 'alert'" class="hint">{{ feedback.message }}</p>
    <div class="cadm-card cadm-card--zones">
      <div class="cadm-card__head">
        <div class="cadm-list-filters">
          <label for="col-search" class="field search">Spalten suchen<input id="col-search" type="search" v-model="query"></label>
          <button v-if="query && visible.length" type="button" class="btn btn--ghost" @click="query = ''">Filter zurücksetzen</button>
        </div>
      </div>
      <div class="cadm-card__body cadm-card__body--flush">
        <admin-list-state v-if="!editor.state.fields.length" state="empty" icon="empty" title="Noch keine Spalten" text="Noch keine Spalten vorhanden."></admin-list-state>
        <admin-list-state v-else-if="!visible.length" state="no-results" icon="no-match" title="Keine Treffer" text="Keine Spalten für diese Suche.">
          <button type="button" class="btn btn--ghost" @click="query = ''">Filter zurücksetzen</button>
        </admin-list-state>
        <ul v-if="editor.state.fields.length" v-show="visible.length" role="list" aria-label="${LABELS.list}" class="cadm-rows">
          <li v-for="row in editor.state.fields" v-show="visible.includes(row)" :key="row.name" class="cadm-list-item cadm-row">
            <span class="cadm-row__main">{{ row.label || row.name }}</span>
            <span class="cadm-row__side">
              <span v-if="!row.available || !row.readable || !row.active" class="pill-status pill-status--pending">Nur lesen</span>
              <admin-icon-action icon="edit" label="Bearbeiten" :aria-label="(row.label || row.name) + ' bearbeiten'" aria-haspopup="dialog" @click="openEdit(row)"></admin-icon-action>
            </span>
          </li>
        </ul>
      </div>
      <div v-if="editor.state.fields.length" class="cadm-card__foot">
        <p role="status" class="hint">{{ visible.length }} von {{ editor.state.fields.length }} Spalten</p>
      </div>
    </div>
    <dialog ref="editDialog" class="clinic-dialog clinic-dialog--wide" aria-labelledby="clinic-col-edit-title" data-testid="popup-columns-edit" @cancel.prevent="cancelEditDialog()">
      <div v-if="editRow">
        <header class="clinic-dialog__head"><h2 id="clinic-col-edit-title" class="clinic-dialog__title">{{ editRow.label || editRow.name }}</h2></header>
        <div class="clinic-dialog__body">
          <admin-list-state v-if="!editRow.available || !editRow.readable || !editRow.active" state="read-only" text="Diese Spalte kann nicht bearbeitet werden."></admin-list-state>
          <fieldset class="stack min-w-0 border-0 p-0" :disabled="!editRow.available || !editRow.readable || !editRow.active || editRow.stale || editor.state.status === 'processing'"
            @keydown.enter="if ($event.target.tagName === 'INPUT') { $event.preventDefault(); save(editRow.name); }">
            <div class="clinic-dialog__field">
              <label>${LABELS.label}
              <input type="text" :value="editRow.label" @change="editor.setLabel(editRow.name, $event.target.value)"></label>
            </div>
            <div class="clinic-dialog__field">
              <label>${LABELS.displayType}
              <select :value="editRow.displayType" @change="editor.setDisplayType(editRow.name, $event.target.value)">
                <option v-for="type in editor.displayTypes" :key="type" :value="type">{{ editor.typeLabels[type] }}</option>
              </select></label>
            </div>
            <details class="v8-ui">
              <summary class="button !min-h-12" @keydown.enter.stop>Datenquelle und Anzeigeformat</summary>
              <p class="mt-2 text-sm text-ui-text-muted">${LABELS.name} {{ editRow.name }}</p>
              <div class="clinic-dialog__field mt-2">
                <label>${LABELS.xmlPath}
                <input type="text" class="font-mono" :value="editRow.xmlPath" maxlength="${MAX_XML_PATH}" @change="editor.setXmlPath(editRow.name, $event.target.value)"></label>
              </div>
              <div class="clinic-dialog__field">
                <label>${LABELS.displayFormat}
                <input type="text" class="font-mono" :value="editRow.displayFormat" maxlength="${MAX_FORMAT}" @change="editor.setDisplayFormat(editRow.name, $event.target.value)"></label>
              </div>
            </details>
          </fieldset>
          <p v-if="editRow.stale" role="alert" class="hint">Diese Spalte wurde inzwischen geändert.</p>
          <p v-if="feedback.message && !feedback.ok" role="alert" class="hint">{{ feedback.message }}</p>
        </div>
        <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
          <button type="button" class="button" @click="closeEdit()">Abbrechen</button>
          <button type="button" class="button accent" :disabled="!editRow.available || !editRow.readable || !editRow.active || editRow.stale || editor.state.status === 'processing'" @click="save(editRow.name)">${LABELS.save}</button>
        </div></footer>
      </div>
    </dialog>
  </div>
</section>`,
    };
}
