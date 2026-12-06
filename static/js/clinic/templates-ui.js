/**
 * Versioned template manager with insertion-marker preview (PAR-CFG-002).
 *
 * Templates come from GET /api/clinic/v1/templates and are append-only on the
 * server: a save creates a new version, it never replaces an older one. The
 * history therefore stays in memory next to the current version. Saves send
 * the latest known version as If-Match and one Idempotency-Key per draft, so a
 * retry after a failure replays instead of duplicating. Marker rules mirror
 * validate_marker in src/clinic/routes_templates.py. In previews %A (author)
 * and %T (title) are substituted by position, as in src/clinic/output.py.
 * Template content and sample text stay in memory and never reach browser
 * storage. Status colours come from tokens.js only.
 */

import { useAdminFormDialog, useAdminListSearch } from './admin-list.js';

import { createClinicApiClient } from './api-client.js';
import { surfaceFor } from './tokens.js';

const TEMPLATES = '/templates';
const MAX_MARKER = 128;

export const LABELS = Object.freeze({
    title: 'Vorlagen',
    list: 'Gespeicherte Vorlagen',
    history: 'Frühere Versionen',
    displayName: 'Anzeigename',
    notes: 'Anmerkung',
    marker: 'Einfügemarke',
    preview: 'Textvorschau',
    assign: 'Zuweisen',
    save: 'Neue Version speichern',
    scope: 'Bereich',
});

const SCOPE_LABELS = Object.freeze({ user: 'Benutzerkonto', pool: 'Autorenpool', system: 'Für alle' });

const REASONS = Object.freeze({
    empty_marker: 'Die Einfügemarke darf nicht leer sein.',
    invalid_marker: 'Die Einfügemarke ist ungültig.',
    missing_marker: 'Ohne Einfügemarke wird der Text am Ende angehängt.',
    marker_not_found: 'Die Einfügemarke kommt im Beispieltext nicht vor.',
    unknown_placeholder: 'Unbekannter Platzhalter in der Vorschau.',
    unknown_template: 'Die Vorlage ist unbekannt.',
    invalid_draft: 'Name, Inhalt und Bereich sind erforderlich.',
    too_large: 'Die Vorlage ist zu gross.',
    stale_version: 'Der Stand ist veraltet. Bitte neu laden.',
    scope_error: 'Keine Berechtigung für diesen Bereich.',
    permission: 'Keine Berechtigung für diese Aktion.',
    failure: 'Die Aktion ist fehlgeschlagen.',
});

// Keyboard states: arrows move the selection, Enter previews, Escape clears.
export const KEYS = Object.freeze({ next: 'ArrowDown', prev: 'ArrowUp', preview: 'Enter', clear: 'Escape' });

function refuse(code) {
    return { ok: false, code: code, message: REASONS[code] || REASONS.failure };
}

function newKey() {
    const c = globalThis.crypto;
    if (c && typeof c.randomUUID === 'function') return c.randomUUID();
    const hex = () => Math.floor(Math.random() * 16).toString(16);
    return 'xxxxxxxx-xxxx-4xxx-8xxx-xxxxxxxxxxxx'.replace(/x/g, hex);
}

/** Same rules as the server: null is allowed, text must be trimmed, <= 128, no control chars or script tags. */
export function validateMarker(marker) {
    if (marker === null || marker === undefined) return { ok: true };
    if (typeof marker !== 'string' || marker.trim() === '') return refuse('empty_marker');
    // eslint-disable-next-line no-control-regex
    if (marker.length > MAX_MARKER || marker !== marker.trim() || /[\u0000-\u001f]/.test(marker)) return refuse('invalid_marker');
    if (/<\/?script/i.test(marker)) return refuse('invalid_marker');
    return { ok: true };
}

/** Positional placeholders: %A author, %T title, %% literal percent sign. */
export function expandPlaceholders(text, values) {
    const vals = values || {};
    let bad = false;
    const out = String(text || '').replace(/%(.?)/g, (all, letter) => {
        if (letter === '%') return '%';
        if (letter === 'A') return vals.author || '';
        if (letter === 'T') return vals.title || '';
        bad = true;
        return all;
    });
    return bad ? null : out;
}

async function sha256Hex(bytes) {
    const digest = await globalThis.crypto.subtle.digest('SHA-256', bytes);
    return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, '0')).join('');
}

function toBase64(bytes) {
    let binary = '';
    for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
    return btoa(binary);
}

function scopeKey(row) {
    return row.scope + '|' + (row.scopeId == null ? '' : row.scopeId) + '|' + row.name;
}

function templateItemPath(id, scopeQuery, action = '') {
    return TEMPLATES + '/' + encodeURIComponent(id) + action + scopeQuery;
}

/**
 * @param {{client?: object, reactive?: Function, listQuery?: string, dictationId?: string}} [options]
 */
export function createTemplatesManager(options) {
    const client = (options && options.client) || createClinicApiClient();
    const wrap = (options && options.reactive) || ((value) => value);
    const scopeQuery = options?.dictationId != null
        ? '?dictation_id=' + encodeURIComponent(options.dictationId)
        : options?.listQuery || '';
    const caseScoped = new URLSearchParams(scopeQuery).has('dictation_id');
    const state = wrap({
        loaded: false,
        items: [], // every known version: { id, name, scope, scopeId, version, mimeType, sha256, marker }
        selectedId: null,
        stale: false,
        status: 'normal',
    });
    let listRequest = 0;
    let pending = null; // { digest, key } of the draft that is being (re)tried

    function setStatus(status) {
        state.status = surfaceFor(status).status;
    }

    function fromSummary(item, prior) {
        return {
            id: item.id,
            name: item.name,
            scope: item.scope,
            scopeId: item.scope_id !== undefined ? item.scope_id : (prior ? prior.scopeId : null),
            version: item.version,
            mimeType: item.mime_type,
            sha256: item.content_sha256,
            marker: item.insertion_mark !== undefined ? item.insertion_mark : (prior ? prior.marker : null),
            notes: item.notes !== undefined ? item.notes : (prior ? prior.notes : ''),
            active: item.is_active !== undefined ? item.is_active : (prior ? prior.active : true),
        };
    }

    function find(id) {
        return state.items.find((row) => row.id === id) || null;
    }

    function latestFor(name, scope, scopeId) {
        // The server exposes only the caller's user templates; an omitted ID means self.
        if ((scope === 'user' || scope === 'system') && scopeId == null) scopeId = state.items.find((row) => row.scope === scope)?.scopeId;
        const key = scope + '|' + (scopeId == null ? '' : scopeId) + '|' + name;
        return state.items.filter((row) => scopeKey(row) === key).reduce((top, row) => (!top || row.version > top.version ? row : top), null);
    }

    // Merge, never replace: older versions the server omitted stay in the history.
    function merge(rows) {
        for (const item of rows) {
            const prior = find(item.id);
            const next = fromSummary(item, prior);
            if (prior) Object.assign(prior, next);
            else state.items.push(next);
        }
    }

    function failure(row, fallback) {
        if (row.status === 412 || row.status === 409 || row.outcome === 'conflict') {
            state.stale = true;
            setStatus('warning');
            return refuse('stale_version');
        }
        if (row.status === 422) { setStatus('error'); return refuse('invalid_marker'); }
        if (row.status === 413) { setStatus('error'); return refuse('too_large'); }
        if (row.status === 403 || row.outcome === 'permission') {
            setStatus('warning');
            return refuse(fallback === 'scope_error' ? 'scope_error' : 'permission');
        }
        setStatus('error');
        return refuse('failure');
    }

    async function load() {
        const request = ++listRequest;
        setStatus('processing');
        if (caseScoped) {
            state.items = [];
            state.selectedId = null;
            state.loaded = false;
        }
        const row = await client.request(TEMPLATES + scopeQuery);
        if (caseScoped && request !== listRequest) return refuse('cancelled');
        // No dictation-scoped templates are visible (e.g. it is not assigned to this typist).
        const unavailable = caseScoped && row.status === 404 && row.code === 'not_found';
        if (row.outcome !== 'ok' && !unavailable) return failure(row, 'permission');
        const rows = (row.data && row.data.items) || [];
        for (const item of state.items) if (!rows.some((next) => next.id === item.id)) item.active = false;
        merge(rows);
        state.loaded = true;
        state.stale = false;
        setStatus('success');
        return { ok: true };
    }

    function select(id) {
        const row = find(id);
        if (!row) return refuse('unknown_template');
        state.selectedId = id;
        return { ok: true, template: row };
    }

    /** List summaries omit scope IDs and markers; the editor needs full metadata. */
    async function refresh() {
        const loading = load();
        const request = listRequest;
        const loaded = await loading;
        if (!loaded.ok) return loaded;
        if (caseScoped && request !== listRequest) return refuse('cancelled');
        setStatus('processing');
        const details = await Promise.all(state.items.filter((row) => row.active)
            .map((row) => client.request(templateItemPath(row.id, scopeQuery))));
        if (caseScoped && request !== listRequest) return refuse('cancelled');
        const failed = details.find((row) => row.outcome !== 'ok');
        if (failed) return failure(failed, 'permission');
        merge(details.map((row) => row.data));
        setStatus('success');
        return { ok: true };
    }

    /** DELETE deactivates the server version; keep its metadata in the local history. */
    async function deactivate(id) {
        const item = find(id);
        if (!item || !item.active) return refuse('unknown_template');
        setStatus('processing');
        const row = await client.request(templateItemPath(id, scopeQuery), { method: 'DELETE' });
        if (row.outcome !== 'ok') return failure(row, 'permission');
        item.active = false;
        setStatus('success');
        return { ok: true };
    }

    /** Versions of one template line, newest first. Older versions stay visible. */
    function history(id) {
        const row = find(id);
        if (!row) return [];
        return state.items.filter((it) => scopeKey(it) === scopeKey(row)).sort((a, b) => b.version - a.version);
    }

    /** Warnings for a template: missing/invalid marker, stale list. */
    function issues(id) {
        const row = find(id);
        if (!row) return [refuse('unknown_template')];
        const out = [];
        if (row.marker === null || row.marker === undefined) out.push({ code: 'missing_marker', message: REASONS.missing_marker });
        else if (!validateMarker(row.marker).ok) out.push({ code: 'invalid_marker', message: REASONS.invalid_marker });
        if (state.stale) out.push({ code: 'stale_version', message: REASONS.stale_version });
        const top = latestFor(row.name, row.scope, row.scopeId);
        if (top && top.version > row.version) out.push({ code: 'stale_version', message: REASONS.stale_version });
        return out;
    }

    /**
     * Preview the insertion into a plain-text sample. Without a marker the text
     * is appended, like the server. %A/%T in the dictation text expand by position.
     */
    function previewInsertion(id, sample, dictationText, values) {
        const row = find(id);
        if (!row) return refuse('unknown_template');
        const insert = expandPlaceholders(dictationText, values);
        if (insert === null) return refuse('unknown_placeholder');
        const base = String(sample || '');
        const mark = row.marker;
        if (!mark) return { ok: true, found: false, text: base + '\n' + insert, warning: 'missing_marker' };
        const check = validateMarker(mark);
        if (!check.ok) return check;
        const at = base.indexOf(mark);
        if (at < 0) return { ok: true, found: false, text: base + '\n' + insert, warning: 'marker_not_found' };
        return { ok: true, found: true, text: base.slice(0, at) + insert + base.slice(at + mark.length) };
    }

    /**
     * Save a new version. draft: { name, scope, scopeId?, mimeType, bytes: Uint8Array, marker?, notes? }.
     * The version in If-Match is the latest known version of the same line (0 = new).
     */
    async function save(draft) {
        const d = draft || {};
        if (!d.name || !d.scope || !d.mimeType || !(d.bytes instanceof Uint8Array)) return refuse('invalid_draft');
        const marker = d.marker === undefined ? null : d.marker;
        const check = validateMarker(marker);
        if (!check.ok) return check;
        if (state.stale) return refuse('stale_version');
        const top = latestFor(d.name, d.scope, d.scopeId == null ? null : d.scopeId);
        const expected = top ? top.version : 0;
        const sha = await sha256Hex(d.bytes);
        const digest = [d.name, d.scope, d.scopeId, sha, marker, d.notes || '', expected].join('|');
        if (!pending || pending.digest !== digest) pending = { digest: digest, key: newKey() };
        const scope = { scope: d.scope };
        if (d.scopeId != null) scope.scope_id = d.scopeId;
        const body = { name: d.name, scope: scope, mime_type: d.mimeType, content_base64: toBase64(d.bytes), content_sha256: sha };
        if (marker !== null) body.insertion_mark = marker;
        if (d.notes) body.notes = d.notes;
        setStatus('processing');
        const row = await client.request(TEMPLATES, { method: 'POST', body: body, idempotencyKey: pending.key, ifMatch: '"' + expected + '"' });
        if (row.outcome !== 'ok') {
            const refusal = failure(row, 'scope_error');
            if (refusal.code === 'stale_version') pending = null; // a changed base needs a new key
            return refusal;
        }
        pending = null;
        const data = row.data || {};
        merge([Object.assign({}, data, { scope_id: d.scopeId == null ? null : d.scopeId, insertion_mark: marker })]);
        state.selectedId = data.id || state.selectedId;
        setStatus('success');
        return { ok: true, template: find(data.id) };
    }

    /** Assign an existing template to another scope; the original stays untouched. */
    async function assign(id, scope, scopeId) {
        const row = find(id);
        if (!row) return refuse('unknown_template');
        const target = { scope: scope };
        if (scopeId != null) target.scope_id = scopeId;
        setStatus('processing');
        const res = await client.request(templateItemPath(id, scopeQuery, '/assign'), { method: 'POST', body: { scope: target } });
        if (res.outcome !== 'ok') return failure(res, 'scope_error');
        const data = res.data || {};
        merge([Object.assign({}, data, { scope_id: scopeId == null ? null : scopeId, insertion_mark: row.marker })]);
        setStatus('success');
        return { ok: true, template: find(data.id) };
    }

    /** Keyboard handler for the template list. */
    function onKey(event) {
        if (!event) return { ok: false };
        const at = state.items.findIndex((row) => row.id === state.selectedId);
        if (event.key === KEYS.next && state.items.length) return select(state.items[Math.min(at + 1, state.items.length - 1)].id);
        if (event.key === KEYS.prev && state.items.length) return select(state.items[Math.max(at - 1, 0)].id);
        if (event.key === KEYS.clear) { state.selectedId = null; return { ok: true }; }
        return { ok: false };
    }

    function reset() {
        state.items = [];
        state.selectedId = null;
        state.loaded = false;
        state.stale = false;
        state.status = 'normal';
        pending = null;
        client.switchContext({ accountId: null, dictationId: null });
    }

    return { state, load, refresh, deactivate, select, history, issues, previewInsertion, save, assign, onKey, reset };
}

/**
 * Vue composable. `vue` supplies { reactive } (the global Vue build or an
 * import). The returned manager shares one reactive state object.
 */
export function useTemplatesManager(vue, options) {
    const manager = createTemplatesManager(Object.assign({}, options, { reactive: vue.reactive }));
    return Object.assign(manager, { labels: LABELS, keys: KEYS });
}

/**
 * Component definition for the admin mount (w226). Markup carries labels and
 * roles; the colours are CSS variables from tokens.js.
 */
export function templatesComponent(vue, options) {
    return {
        name: 'ClinicTemplates',
        setup() {
            const manager = useTemplatesManager(vue, options);
            const management = options?.listQuery === '?scope=management';
            const uploadOpen = vue.ref(false);
            const assignOpen = vue.ref(false);
            const { query, matches } = useAdminListSearch(vue);
            const visible = vue.computed(() => manager.state.items.filter((row) => matches(row.name, row.notes, SCOPE_LABELS[row.scope])));
            const { dialog: uploadDialog, cancel: cancelUpload } = useAdminFormDialog(vue, () => uploadOpen.value, () => closeUpload());
            const { dialog: assignDialog, cancel: cancelAssign } = useAdminFormDialog(vue, () => assignOpen.value, () => closeAssign());
            // The insertion preview is a dialog too (owner 2026-12-04: no area that unfolds in the page).
            const previewOpen = vue.ref(false);
            const { dialog: previewDialog, cancel: cancelPreview } = useAdminFormDialog(vue, () => previewOpen.value, () => closePreview());
            // A fresh draft on every open; the dialog content is rendered anew, so the file input starts empty too.
            function openUpload() {
                Object.assign(form, { name: '', notes: '', marker: '', scope: 'user', scopeId: '', file: null, message: '' });
                uploadOpen.value = true;
            }
            const closeUpload = () => { uploadOpen.value = false; };
            function openAssign() {
                Object.assign(form, { target: 'user', targetId: '', message: '' });
                assignOpen.value = true;
            }
            const closeAssign = () => { assignOpen.value = false; };
            const openPreview = () => { previewOpen.value = true; };
            const closePreview = () => { previewOpen.value = false; };
            const form = vue.reactive({ name: '', notes: '', marker: '', scope: 'user', scopeId: '', file: null,
                target: 'user', targetId: '', sample: '', text: '', author: '', title: '', message: '', error: false, busy: false, ready: false });
            const selected = () => manager.state.items.find((row) => row.id === manager.state.selectedId);
            async function run(action, message) {
                if (form.busy) return;
                form.busy = true;
                form.message = '';
                try {
                    const result = await action();
                    form.error = !result.ok;
                    form.message = result.ok ? message : result.message;
                    return result;
                } catch {
                    form.error = true;
                    form.message = REASONS.failure;
                } finally { form.busy = false; }
            }
            async function reload() {
                form.ready = false;
                const result = await run(() => manager.refresh(), '');
                form.ready = !!result?.ok;
            }
            async function upload() {
                return run(async () => {
                    const file = form.file;
                    const types = { docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', odt: 'application/vnd.oasis.opendocument.text' };
                    const mimeType = types[file?.name.split('.').pop().toLowerCase()];
                    if (!mimeType || !file.size || !form.name.trim() || (form.scope === 'pool' && !form.scopeId.trim())) return refuse('invalid_draft');
                    if (file.size > 2 * 1024 * 1024) return refuse('too_large');
                    const result = await manager.save({ name: form.name.trim(), notes: form.notes, marker: form.marker || null,
                        scope: form.scope, scopeId: form.scope === 'system' ? null : form.scopeId.trim() || null,
                        mimeType, bytes: new Uint8Array(await file.arrayBuffer()) });
                    if (!result.ok) return result;
                    form.ready = false;
                    const refreshed = await manager.refresh();
                    form.ready = refreshed.ok;
                    return refreshed;
                }, 'Vorlage gespeichert.').then((result) => { if (result?.ok) closeUpload(); return result; });
            }
            function assign() {
                return run(async () => {
                    if (form.target === 'pool' && !form.targetId.trim()) return refuse('invalid_draft');
                    const result = await manager.assign(manager.state.selectedId, form.target, form.targetId.trim() || null);
                    if (!result.ok) return result;
                    form.ready = false;
                    const refreshed = await manager.refresh();
                    form.ready = refreshed.ok;
                    return refreshed;
                }, 'Vorlage zugewiesen.').then((result) => { if (result?.ok) closeAssign(); return result; });
            }
            const preview = () => manager.previewInsertion(manager.state.selectedId, form.sample, form.text, { author: form.author, title: form.title });
            reload();
            return { manager, form, selected, reload, upload, assign, preview, management, query, visible,
                uploadOpen, assignOpen, previewOpen, uploadDialog, assignDialog, previewDialog, cancelUpload, cancelAssign, cancelPreview,
                openUpload, openAssign, openPreview, reasons: REASONS, scopeLabels: SCOPE_LABELS,
                onKey: (event) => { if (manager.onKey(event).ok) event.preventDefault(); },
                contentUrl: (id) => '/api/clinic/v1' + templateItemPath(id, options?.listQuery || '', '/content'),
                deactivate: () => run(() => manager.deactivate(manager.state.selectedId), 'Vorlage deaktiviert.') };
        },
        template: `
<section role="region" aria-label="${LABELS.title}" :aria-busy="manager.state.status === 'processing'" class="space-y-4">
  <div class="cadm-inline">
    <button type="button" class="btn btn--ghost" :disabled="form.busy" @click="reload">Vorlagen neu laden</button>
    <p v-if="form.message && !uploadOpen && !assignOpen" :role="form.error ? 'alert' : 'status'">{{ form.message }}</p>
  </div>
  <div v-if="!management" class="border-b border-ui-border pb-3">
    <button type="button" class="btn btn--primary" aria-haspopup="dialog" @click="openUpload">Vorlage hochladen</button>
  </div>
  <dialog ref="uploadDialog" class="clinic-dialog" aria-labelledby="tpl-upload-title" @cancel.prevent="cancelUpload()">
    <form v-if="uploadOpen" aria-label="Vorlage hochladen" @submit.prevent="upload">
      <header class="clinic-dialog__head"><div class="clinic-dialog__titles"><h2 id="tpl-upload-title" class="clinic-dialog__title">Vorlage hochladen</h2></div></header>
      <div class="clinic-dialog__body">
        <p v-if="form.message && form.error" role="alert" class="clinic-dialog__error">{{ form.message }}</p>
        <div class="clinic-dialog__field"><label for="tpl-upload-name">${LABELS.displayName}</label><input id="tpl-upload-name" class="field min-h-12" v-model="form.name" required maxlength="128" :disabled="form.busy || !form.ready" data-testid="tpl-upload-name"></div>
        <div class="clinic-dialog__field"><label for="tpl-upload-file">Datei (DOCX oder ODT, bis 2 MiB)</label><input id="tpl-upload-file" class="field min-h-12" type="file" accept=".docx,.odt" required :disabled="form.busy || !form.ready" @change="form.file = $event.target.files[0] || null"></div>
        <div class="clinic-dialog__field"><label for="tpl-scope">${LABELS.scope}</label><select id="tpl-scope" class="field min-h-12" v-model="form.scope" :disabled="form.busy || !form.ready" @change="form.scopeId = ''"><option v-for="(label, value) in scopeLabels" :key="value" :value="value">{{ label }}</option></select></div>
        <div v-if="form.scope !== 'system'" class="clinic-dialog__field"><label for="tpl-upload-scope-id">{{ form.scope === 'pool' ? 'Kennung des Autorenpools' : 'Kontokennung (leer für Ihr eigenes Konto)' }}</label><input id="tpl-upload-scope-id" class="field min-h-12" v-model="form.scopeId" :required="form.scope === 'pool'" :disabled="form.busy || !form.ready"></div>
        <details class="v8-ui">
          <summary class="button !min-h-12">Weitere Einstellungen</summary>
          <div class="clinic-dialog__field"><label for="tpl-upload-notes">${LABELS.notes}</label><textarea id="tpl-upload-notes" class="field" v-model="form.notes" maxlength="4000" rows="2" :disabled="form.busy || !form.ready" data-testid="tpl-upload-notes"></textarea></div>
          <div class="clinic-dialog__field"><label for="tpl-upload-marker">${LABELS.marker}</label><input id="tpl-upload-marker" class="field min-h-12" v-model="form.marker" maxlength="128" placeholder="[[TEXT]]" :disabled="form.busy || !form.ready" data-testid="tpl-upload-marker"></div>
        </details>
      </div>
      <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
        <button type="button" class="button !min-h-12" :disabled="form.busy" @click="cancelUpload()">Abbrechen</button>
        <button type="submit" class="button accent !min-h-12" :disabled="form.busy || !form.ready">${LABELS.save}</button>
      </div></footer>
    </form>
  </dialog>
  <p v-if="manager.state.status === 'processing'" role="status" class="text-sm text-ui-text-muted">{{ manager.state.loaded ? 'Bitte warten …' : 'Vorlagen werden geladen.' }}</p>
  <p v-else-if="!management && manager.state.loaded && !manager.state.items.length" role="status" class="text-sm text-ui-text-muted">Keine Vorlagen vorhanden.</p>
  <div v-if="management && form.ready" class="cadm-card cadm-card--zones">
    <div class="cadm-card__head">
      <div class="cadm-list-filters">
        <label for="tpl-search" class="field search">Vorlagen suchen<input id="tpl-search" type="search" v-model="query"></label>
        <button v-if="query && visible.length" type="button" class="btn btn--ghost" @click="query = ''">Filter zurücksetzen</button>
      </div>
    </div>
    <div class="cadm-card__body cadm-card__body--flush">
      <div v-if="manager.state.loaded && !manager.state.items.length" class="cadm-list-state cadm-list-state--block" data-list-state="empty">
        <i class="cadm-list-state__icon" data-clinic-icon="empty" aria-hidden="true"></i>
        <p class="cadm-list-state__title">Noch keine Vorlagen</p>
        <p role="status">Keine Vorlagen vorhanden.</p>
      </div>
      <div v-else-if="manager.state.items.length && !visible.length" class="cadm-list-state cadm-list-state--block">
        <i class="cadm-list-state__icon" data-clinic-icon="no-match" aria-hidden="true"></i>
        <p class="cadm-list-state__title">Keine Treffer</p>
        <p role="status" data-list-state="no-results">Keine Vorlagen für diese Suche.</p>
        <button type="button" class="btn btn--ghost" @click="query = ''">Filter zurücksetzen</button>
      </div>
      <ul v-if="visible.length" class="cadm-rows" aria-label="${LABELS.list}">
        <li v-for="row in visible" :key="row.id" class="cadm-row">
          <span class="cadm-row__main">
            <button type="button" class="btn btn--ghost" :aria-expanded="row.id === manager.state.selectedId" @click="manager.select(row.id)">{{ row.name }}</button>
            <span class="cadm-row__meta">{{ scopeLabels[row.scope] || 'Unbekannter Bereich' }} · Version {{ row.version }}</span>
          </span>
          <span class="cadm-row__side"><span class="pill-status" :class="row.active ? 'pill-status--success' : 'pill-status--warn'">{{ row.active ? 'Aktiv' : 'Deaktiviert' }}</span></span>
        </li>
      </ul>
    </div>
    <div v-if="manager.state.items.length" class="cadm-card__foot"><p role="status" class="hint">{{ visible.length }} von {{ manager.state.items.length }} Vorlagen</p></div>
  </div>
  <ul v-if="!management" role="listbox" aria-label="${LABELS.list}" tabindex="0" :aria-activedescendant="manager.state.selectedId ? 'tpl-' + manager.state.selectedId : undefined" class="grid gap-2 rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--border-focus)]" @keydown="onKey">
    <li v-for="row in manager.state.items" :key="row.id" :id="'tpl-' + row.id" role="option" :aria-selected="row.id === manager.state.selectedId"
        class="flex cursor-pointer flex-wrap items-center gap-x-3 gap-y-1 border-b border-ui-border px-2 py-3 text-sm hover:bg-ui-hover aria-selected:bg-ui-hover"
        @click="manager.select(row.id)">
      <span class="font-medium text-[var(--text-primary)]">{{ row.name }}</span>
      <span class="text-sm text-ui-text-muted">Version {{ row.version }}</span>
      <span class="ml-auto text-sm text-ui-text-muted">{{ scopeLabels[row.scope] || 'Unbekannter Bereich' }}</span>
      <span v-if="!row.active" class="cadm-muted">Deaktiviert</span>
    </li>
  </ul>
  <div v-if="manager.state.selectedId && (!management || form.ready)" role="group" :aria-label="selected().name" :class="management ? 'cadm-card cadm-card--zones' : 'space-y-3 border-t border-ui-border pt-3'">
    <header :class="management ? 'cadm-card__head' : 'contents'"><h3 :class="management ? 'cadm-card__title' : 'cadm-subtitle'">{{ selected().name }}</h3></header>
    <div :class="management ? 'cadm-card__body' : 'contents'">
    <dl class="keyvalues" data-testid="tpl-selected-meta" aria-label="Vorlagendetails">
      <div><dt>${LABELS.displayName}</dt><dd>{{ selected().name }}</dd></div>
      <div><dt>${LABELS.scope}</dt><dd>{{ scopeLabels[selected().scope] || 'Unbekannter Bereich' }}</dd></div>
      <div><dt>${LABELS.marker}</dt><dd><code data-testid="tpl-selected-marker">{{ selected().marker || '–' }}</code></dd></div>
      <div v-if="selected().notes"><dt>${LABELS.notes}</dt><dd class="break-words" data-testid="tpl-selected-notes">{{ selected().notes }}</dd></div>
    </dl>
    <div class="cadm-inline">
      <a v-if="selected().active" class="btn btn--ghost min-h-12" :href="contentUrl(manager.state.selectedId)" download>Vorlage herunterladen</a>
      <button type="button" class="btn btn--ghost min-h-12" :disabled="form.busy || !form.ready || !selected().active" @click="deactivate">Deaktivieren</button>
    </div>
    <div class="cadm-inline">
      <button type="button" class="btn btn--ghost min-h-12" aria-haspopup="dialog" :disabled="form.busy || !form.ready || !selected().active" @click="openAssign">Vorlage zuweisen</button>
      <button type="button" class="btn btn--ghost min-h-12" aria-haspopup="dialog" @click="openPreview">${LABELS.preview}</button>
    </div>
    <details class="v8-ui">
      <summary class="button !min-h-12">${LABELS.history}</summary>
      <ul role="list" class="mt-2 divide-y divide-ui-border text-sm">
        <li v-for="row in manager.history(manager.state.selectedId)" :key="row.id" class="flex flex-wrap items-center gap-x-3 py-2 text-ui-text-muted"><span>Version {{ row.version }}</span><span>${LABELS.marker}:</span><code>{{ row.marker || '–' }}</code></li>
      </ul>
    </details>
    <ul role="alert" aria-label="Hinweise" class="space-y-2 empty:hidden">
      <li v-for="issue in manager.issues(manager.state.selectedId)" :key="issue.code" class="rounded-lg border border-[var(--border-primary)] bg-[var(--bg-tertiary)] p-3 text-sm text-[var(--text-secondary)]">{{ issue.message }}</li>
    </ul>
    </div>
  </div>
  <dialog ref="assignDialog" class="clinic-dialog" aria-labelledby="tpl-assign-title" @cancel.prevent="cancelAssign()">
    <form v-if="assignOpen && manager.state.selectedId" aria-label="Vorlage zuweisen" @submit.prevent="assign">
      <header class="clinic-dialog__head"><div class="clinic-dialog__titles"><h2 id="tpl-assign-title" class="clinic-dialog__title">Vorlage zuweisen</h2><p class="clinic-dialog__subtitle">{{ selected().name }}</p></div></header>
      <div class="clinic-dialog__body">
        <p v-if="form.message && form.error" role="alert" class="clinic-dialog__error">{{ form.message }}</p>
        <div class="clinic-dialog__field"><label for="tpl-target">Zuweisen an</label><select id="tpl-target" class="field" v-model="form.target" :disabled="form.busy" @change="form.targetId = ''"><option value="user">{{ scopeLabels.user }}</option><option value="pool">{{ scopeLabels.pool }}</option></select></div>
        <div class="clinic-dialog__field"><label for="tpl-target-id">{{ form.target === 'pool' ? 'Kennung des Autorenpools' : 'Kontokennung (leer für Ihr eigenes Konto)' }}</label><input id="tpl-target-id" class="field" v-model="form.targetId" :required="form.target === 'pool'" :disabled="form.busy"></div>
      </div>
      <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
        <button type="button" class="button" :disabled="form.busy" @click="cancelAssign()">Abbrechen</button>
        <button type="submit" class="button accent" :disabled="form.busy || !form.ready || !selected().active">${LABELS.assign}</button>
      </div></footer>
    </form>
  </dialog>
  <dialog ref="previewDialog" class="clinic-dialog clinic-dialog--wide" aria-labelledby="tpl-preview-title" @cancel.prevent="cancelPreview()">
    <template v-if="previewOpen && manager.state.selectedId">
      <header class="clinic-dialog__head"><div class="clinic-dialog__titles"><h2 id="tpl-preview-title" class="clinic-dialog__title" tabindex="-1" autofocus>${LABELS.preview}</h2><p class="clinic-dialog__subtitle">{{ selected().name }}</p></div></header>
      <div class="clinic-dialog__body">
        <div class="clinic-dialog__field"><label for="tpl-preview-sample">Beispieltext <span v-if="selected().marker">mit Einfügemarke {{ selected().marker }}</span></label><textarea id="tpl-preview-sample" class="field" v-model="form.sample" rows="3"></textarea></div>
        <div class="clinic-dialog__field"><label for="tpl-preview-text">Einzufügender Text</label><textarea id="tpl-preview-text" class="field" v-model="form.text" rows="3"></textarea></div>
        <div class="clinic-dialog__field"><label for="tpl-preview-author">Autor (%A)</label><input id="tpl-preview-author" class="field" v-model="form.author"></div>
        <div class="clinic-dialog__field"><label for="tpl-preview-title-field">Titel (%T)</label><input id="tpl-preview-title-field" class="field" v-model="form.title"></div>
        <p class="cadm-hint">Mit %% fügen Sie ein Prozentzeichen ein.</p>
        <p v-if="!preview().ok || preview().warning" role="status">{{ preview().message || reasons[preview().warning] }}</p>
        <output class="whitespace-pre-wrap break-words" aria-live="polite">{{ preview().text || '' }}</output>
      </div>
      <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
        <button type="button" class="button" @click="cancelPreview()">Schliessen</button>
      </div></footer>
    </template>
  </dialog>
</section>`,
    };
}
