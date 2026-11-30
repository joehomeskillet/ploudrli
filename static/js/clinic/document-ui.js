/**
 * Tab «Dokument» of a dictation (PLAN-templates section 5, TPL-06, owner decision Q-V3).
 *
 * The document is its own artefact next to the transcript: the word-aligned
 * correction editor is not touched (Q-EDITOR). View and preview render only
 * through SummaryText (marked.lexer tokens as fixed Vue elements, text nodes
 * only; never raw HTML), so HTML and links appear as plain text.
 *
 * Exports:
 *   saveTextFile(name, text, type)  saves text as a file on this device (Blob, no server call).
 *   DictationDocument  props client, dictationId, recordingType, recordingTime; emits `dirty` (boolean).
 *   DocumentTabs  tab bar «<firstLabel>» / «Dokument»; the default slot is the unchanged first tab.
 *                 Exposes `confirmLeave()` and `select(id)` for the parent's back control.
 */

import { confirmDialog } from '../modules/utils/dialogs.js';
import { SummaryText } from './dictation-summary-ui.js';
import { RECORDING_TYPES } from './recordings-ui.js';

const ROOT = '/api/clinic/v1';
const NO_PATIENT_DATA = 'Nur für Sie sichtbar. Bitte keine Patientendaten.';
const LEAVE = {
    title: 'Änderungen verwerfen?',
    message: 'Das Dokument hat ungespeicherte Änderungen. Wenn Sie weitergehen, gehen sie verloren.',
    confirmLabel: 'Verwerfen', cancelLabel: 'Weiter bearbeiten', danger: true,
};
const SAVE_ERRORS = {
    409: 'Das Dokument wurde inzwischen geändert. Ihre Fassung wurde nicht gespeichert.',
    413: 'Das Dokument ist zu lang und wurde nicht gespeichert.',
    422: 'Das Dokument enthält etwas, das nicht erlaubt ist (zum Beispiel HTML, Links, Tabellen oder Code). Es wurde nicht gespeichert.',
    403: 'Sie dürfen dieses Dokument nicht ändern.',
};
const GENERATE_ERRORS = {
    409: 'Das Dokument kann gerade nicht mit KI ausgefüllt werden. Es wird ein aktueller Diktattext benötigt.',
    503: 'Der lokale KI-Dienst ist derzeit nicht verfügbar. Sie können das Dokument selbst ausfüllen.',
    403: 'Sie dürfen dieses Dokument nicht ändern.',
};
const STATUSES = ['empty', 'queued', 'processing', 'failed', 'ready', 'stale'];
const pending = (status) => status === 'queued' || status === 'processing';

/** Saves text as a file on this device. Shared by «Text herunterladen» and «Markdown herunterladen». */
export function saveTextFile(name, text, type) {
    const url = URL.createObjectURL(new Blob([text], { type }));
    const link = document.createElement('a');
    link.href = url;
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function dateText(at, withTime) {
    const date = at ? new Date(at) : null;
    if (!date || Number.isNaN(date.getTime())) return '';
    return date.toLocaleString('de-CH', { timeZone: 'Europe/Zurich', day: '2-digit', month: '2-digit', year: 'numeric',
        ...(withTime ? { hour: '2-digit', minute: '2-digit' } : {}) });
}

/** «<Aufnahmeart> <dd.mm.yyyy HH-MM>.<ext>», the same pattern as «Text herunterladen». */
export function documentFileName(recordingType, recordingTime, ext) {
    const date = dateText(recordingTime?.at, true).replace(', ', ' ').replace(':', '-');
    return [RECORDING_TYPES[recordingType] || 'Dokument', date].filter(Boolean).join(' ') + '.' + ext;
}

/** Heading texts of the template, for the empty state. */
export function templateHeadings(markdown) {
    return String(markdown || '').split('\n')
        .map((line) => /^#{1,3}\s+(.+?)\s*$/.exec(line)?.[1]).filter(Boolean);
}

export const DictationDocument = {
    name: 'ClinicDictationDocument',
    components: { SummaryText },
    props: {
        client: { type: Object, required: true },
        dictationId: { type: String, required: true },
        recordingType: { type: String, default: '' },
        recordingTime: { type: Object, default: null },
    },
    emits: ['dirty'],
    setup(props, { emit }) {
        const { ref, computed, watch, onMounted, onBeforeUnmount } = globalThis.Vue;
        const path = '/dictations/' + encodeURIComponent(props.dictationId) + '/document';
        const data = ref(null);
        const loading = ref(true);
        const loadError = ref('');
        const busy = ref(false);
        const editing = ref(false);
        const draft = ref('');
        const original = ref('');
        const actionError = ref('');
        const conflict = ref(false);
        const notice = ref('');
        let disposed = false;
        let timer;

        const label = computed(() => RECORDING_TYPES[props.recordingType] || 'Dokument');
        const doc = computed(() => data.value?.document || null);
        const status = computed(() => data.value?.status);
        const headings = computed(() => templateHeadings(data.value?.template?.markdown));
        const dirty = computed(() => editing.value && draft.value !== original.value);
        const wordHref = computed(() => (doc.value
            ? ROOT + path + '/' + encodeURIComponent(doc.value.id) + '/docx' : null));
        const basis = computed(() => {
            if (!doc.value) return '';
            const parts = ['Gespeichert am ' + dateText(doc.value.created_at, true)];
            if (doc.value.author?.name) parts.push('von ' + doc.value.author.name);
            return parts.join(' ') + ' · Vorlage Version ' + doc.value.template_version;
        });

        watch(dirty, (value) => emit('dirty', value));
        const onUnload = (event) => {
            if (!dirty.value) return;
            event.preventDefault();
            event.returnValue = '';
        };

        async function load() {
            clearTimeout(timer);
            if (disposed) return;
            loadError.value = '';
            const result = await props.client.request(path);
            if (disposed) return;
            loading.value = false;
            if (result?.outcome === 'ok' && STATUSES.includes(result.data?.status)) {
                data.value = result.data;
                if (pending(result.data.status)) timer = setTimeout(load, 2500);
                return;
            }
            data.value = null;
            loadError.value = result?.status === 404 || result?.outcome === 'permission'
                ? 'Für diese Aufnahme ist kein Dokument verfügbar.'
                : 'Das Dokument konnte nicht geladen werden.';
        }

        function edit() {
            if (!data.value?.may_edit) return;
            const text = doc.value ? doc.value.markdown : (data.value.template?.markdown || '');
            draft.value = text;
            original.value = text;
            actionError.value = '';
            conflict.value = false;
            notice.value = '';
            editing.value = true;
        }

        async function confirmLeave() {
            return !dirty.value || await confirmDialog(LEAVE);
        }

        async function cancel() {
            if (!(await confirmLeave())) return;
            editing.value = false;
            conflict.value = false;
            actionError.value = '';
        }

        async function save() {
            if (busy.value || !editing.value || disposed) return;
            busy.value = true;
            actionError.value = '';
            notice.value = '';
            try {
                const result = await props.client.request(path, { method: 'POST',
                    body: { parent_document_id: doc.value?.id || null, markdown: draft.value } });
                if (disposed) return;
                if (result?.outcome === 'ok' && STATUSES.includes(result.data?.status)) {
                    data.value = result.data;
                    editing.value = false;
                    notice.value = 'Das Dokument wurde gespeichert.';
                    return;
                }
                conflict.value = result?.status === 409;
                actionError.value = SAVE_ERRORS[result?.status] || 'Das Dokument konnte nicht gespeichert werden. Bitte versuchen Sie es erneut.';
            } catch {
                if (!disposed) actionError.value = 'Das Dokument konnte nicht gespeichert werden. Bitte versuchen Sie es erneut.';
            } finally {
                busy.value = false;
            }
        }

        async function reload() {
            editing.value = false;
            conflict.value = false;
            actionError.value = '';
            await load();
        }

        async function generate() {
            if (busy.value || !data.value?.may_generate || editing.value || disposed) return;
            busy.value = true;
            actionError.value = '';
            notice.value = '';
            try {
                const result = await props.client.request(path + '/generate', { method: 'POST',
                    body: { parent_document_id: doc.value?.id || null } });
                if (disposed) return;
                if (result?.outcome === 'ok' && STATUSES.includes(result.data?.status)) {
                    data.value = result.data;
                    if (pending(result.data.status)) timer = setTimeout(load, 2500);
                    return;
                }
                actionError.value = GENERATE_ERRORS[result?.status] || 'Das Ausfüllen konnte nicht gestartet werden. Bitte versuchen Sie es erneut.';
            } catch {
                if (!disposed) actionError.value = 'Das Ausfüllen konnte nicht gestartet werden. Bitte versuchen Sie es erneut.';
            } finally {
                busy.value = false;
            }
        }

        function downloadMarkdown() {
            if (!doc.value) return;
            saveTextFile(documentFileName(props.recordingType, props.recordingTime, 'md'), doc.value.markdown,
                'text/markdown;charset=utf-8');
        }

        onMounted(() => {
            window.addEventListener('beforeunload', onUnload);
            load();
        });
        onBeforeUnmount(() => {
            disposed = true;
            clearTimeout(timer);
            window.removeEventListener('beforeunload', onUnload);
            emit('dirty', false);
        });
        return { data, doc, status, loading, loadError, busy, editing, draft, actionError, conflict, notice, label,
            headings, dirty, wordHref, basis, load, edit, cancel, save, reload, generate, downloadMarkdown,
            confirmLeave, pending, NO_PATIENT_DATA, isNote: computed(() => props.recordingType === 'notiz') };
    },
    template: `
<section class="panel clinic-document space-y-3" data-testid="dictation-document" aria-labelledby="cdoc-title">
  <h2 id="cdoc-title">Dokument</h2>
  <p v-if="isNote" class="note warning" role="note" data-testid="document-no-patient-data">{{ NO_PATIENT_DATA }}</p>
  <p v-if="loading" role="status">Dokument wird geladen …</p>
  <div v-else-if="loadError">
    <p role="alert">{{ loadError }}</p>
    <button type="button" class="button !min-h-12" @click="load()">Erneut versuchen</button>
  </div>
  <template v-else-if="data">
    <p v-if="notice" role="status" class="hint" data-testid="document-notice">{{ notice }}</p>
    <p v-if="actionError" role="alert" data-testid="document-error">{{ actionError }}</p>
    <button v-if="conflict" type="button" class="button !min-h-12" @click="reload()">Neu laden</button>

    <template v-if="editing">
      <div class="grid gap-4 lg:grid-cols-2">
        <div class="space-y-2 min-w-0">
          <label for="cdoc-markdown" class="font-semibold">Text des Dokuments</label>
          <p id="cdoc-help" class="hint">## Überschrift, - Aufzählung, **fett**</p>
          <textarea id="cdoc-markdown" :value="draft" @input="draft = $event.target.value" aria-describedby="cdoc-help" rows="14" spellcheck="true"
                    class="w-full font-mono" data-testid="document-textarea"></textarea>
        </div>
        <div class="space-y-2 min-w-0" aria-labelledby="cdoc-preview-title" role="region">
          <p id="cdoc-preview-title" class="font-semibold">Vorschau</p>
          <div class="panel" data-testid="document-preview"><SummaryText :text="draft" /></div>
        </div>
      </div>
      <div class="flex flex-wrap gap-3">
        <button type="button" class="button primary !min-h-12" :disabled="busy" @click="save()">Speichern</button>
        <button type="button" class="button !min-h-12" :disabled="busy" @click="cancel()">Abbrechen</button>
      </div>
    </template>

    <template v-else-if="pending(status)">
      <p role="status">Das Dokument wird erstellt …</p>
    </template>

    <template v-else-if="doc">
      <p class="hint" data-testid="document-basis">{{ basis }}</p>
      <p v-if="status === 'stale'" class="note warning" data-testid="document-stale">Der Diktattext wurde seither geändert.</p>
      <div data-testid="document-view"><SummaryText :text="doc.markdown" /></div>
      <div class="flex flex-wrap gap-3">
        <a class="button primary !min-h-12" :href="wordHref" download data-testid="document-word">Word herunterladen</a>
        <button v-if="data.may_edit" type="button" class="button !min-h-12" :disabled="busy" @click="edit()">Bearbeiten</button>
        <button type="button" class="button !min-h-12" @click="downloadMarkdown()">Markdown herunterladen</button>
        <button v-if="status === 'stale' && data.may_generate" type="button" class="button !min-h-12" :disabled="busy"
                @click="generate()">Neu ausfüllen</button>
      </div>
    </template>

    <template v-else>
      <p v-if="status === 'failed'">Das Dokument konnte nicht erstellt werden.</p>
      <p v-else-if="data.may_generate">Noch kein Dokument. Die Vorlage «{{ label }}» hat die Abschnitte: {{ headings.join(', ') }}.</p>
      <template v-else>
        <p>Noch kein Dokument. So sieht die Vorlage «{{ label }}» aus:</p>
        <div class="panel" data-testid="document-template"><SummaryText :text="data.template?.markdown || ''" /></div>
      </template>
      <div class="flex flex-wrap gap-3">
        <button v-if="data.may_generate" type="button" class="button primary !min-h-12" :disabled="busy"
                data-testid="document-generate" @click="generate()">{{ status === 'failed' ? 'Erneut versuchen' : 'Mit KI ausfüllen' }}</button>
        <button v-if="data.may_edit" type="button" class="button !min-h-12" :class="data.may_generate ? 'quiet' : 'primary'"
                data-testid="document-fill" @click="edit()">{{ data.may_generate ? 'Selbst ausfüllen' : 'Ausfüllen' }}</button>
      </div>
    </template>
  </template>
</section>`,
};

/** Tab bar «<firstLabel>» / «Dokument». The first tab keeps its content mounted (unchanged, keeps playback state). */
export const DocumentTabs = {
    name: 'ClinicDocumentTabs',
    components: { DictationDocument },
    props: {
        client: { type: Object, required: true },
        dictationId: { type: String, required: true },
        recordingType: { type: String, default: '' },
        recordingTime: { type: Object, default: null },
        firstLabel: { type: String, required: true },
        idPrefix: { type: String, default: 'cdoc' },
    },
    setup(props, { expose }) {
        const { ref, nextTick } = globalThis.Vue;
        const active = ref('first');
        const dirty = ref(false);
        const tabs = [{ id: 'first', label: props.firstLabel }, { id: 'document', label: 'Dokument' }];
        const tabRefs = {};

        async function confirmLeave() {
            if (!dirty.value) return true;
            if (!(await confirmDialog(LEAVE))) return false;
            dirty.value = false;
            return true;
        }

        async function select(id, focus = false) {
            if (id === active.value || !tabs.some((t) => t.id === id)) return active.value === id;
            if (active.value === 'document' && !(await confirmLeave())) return false;
            active.value = id;
            if (focus) {
                await nextTick();
                tabRefs[id]?.focus?.();
            }
            return true;
        }

        function onKey(event) {
            const at = tabs.findIndex((t) => t.id === active.value);
            let next = -1;
            if (event.key === 'ArrowRight' || event.key === 'ArrowDown') next = (at + 1) % tabs.length;
            else if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') next = (at - 1 + tabs.length) % tabs.length;
            else if (event.key === 'Home') next = 0;
            else if (event.key === 'End') next = tabs.length - 1;
            if (next < 0) return;
            event.preventDefault();
            select(tabs[next].id, true);
        }

        const setTabRef = (id) => (el) => { tabRefs[id] = el; };
        expose({ confirmLeave, select, active });
        return { active, dirty, tabs, select, onKey, setTabRef, confirmLeave };
    },
    template: `
<div class="clinic-document-tabs space-y-4">
  <div class="tabs" role="tablist" aria-label="Ansicht" @keydown="onKey"
       style="display: grid; grid-template-columns: repeat(2, minmax(0, 9rem)); max-width: 19rem">
    <button v-for="t in tabs" :key="t.id" :ref="setTabRef(t.id)" type="button" role="tab" class="tab justify-center !min-h-12"
            :id="idPrefix + '-tab-' + t.id" :class="{ 'is-active': active === t.id }"
            :aria-selected="active === t.id ? 'true' : 'false'" :aria-controls="idPrefix + '-panel-' + t.id"
            :tabindex="active === t.id ? 0 : -1" :data-testid="'document-tab-' + t.id" @click="select(t.id)">{{ t.label }}</button>
  </div>
  <div role="tabpanel" :id="idPrefix + '-panel-first'" :aria-labelledby="idPrefix + '-tab-first'"
       :hidden="active !== 'first'" class="space-y-4">
    <slot />
  </div>
  <div role="tabpanel" :id="idPrefix + '-panel-document'" :aria-labelledby="idPrefix + '-tab-document'"
       :hidden="active !== 'document'">
    <DictationDocument v-if="active === 'document'" :client="client" :dictation-id="dictationId"
                       :recording-type="recordingType" :recording-time="recordingTime" @dirty="dirty = $event" />
  </div>
</div>`,
};
