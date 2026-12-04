/**
 * Card «Word-Dokument «<Aufnahmeart>»» of a dictation (PLAN-templates section 5, TPL-06, owner decisions Q-V3
 * and Q-VIEW-CARDS: one page of cards, no tabs).
 *
 * The document is its own artefact next to the transcript: the word-aligned
 * correction editor is not touched (Q-EDITOR). View and preview render only
 * through SummaryText (marked.lexer tokens as fixed Vue elements, text nodes
 * only; never raw HTML), so HTML and links appear as plain text.
 *
 * Exports:
 *   saveTextFile(name, text, type)  saves text as a file on this device (Blob, no server call).
 *   DictationDocument  props client, dictationId, recordingType, recordingTime; emits `dirty` (boolean),
 *                      `has-document` (boolean, for the parent's primary action) and `exports-shown` (boolean,
 *                      true while the download group is on screen). `confirmLeave()` is reachable
 *                      through a template ref for the parent's back control. Slot `more-formats`: further
 *                      downloads of the parent, shown with «Markdown herunterladen» under «Weitere Formate».
 */

import { confirmDialog } from '../modules/utils/dialogs.js';
import { SummaryText } from './dictation-summary-ui.js';
import { RECORDING_TYPES } from './recordings-ui.js';
import { OpenCloudSaveDialog } from './opencloud-save-dialog.js';

const ROOT = '/api/clinic/v1';
const NO_PATIENT_DATA = 'Nur für Sie. Bitte keine Patientendaten.';
const LOCAL_AI = 'Die KI läuft lokal, ohne Cloud-Dienst.';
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

const HEADING_MARK = '## ';
const LIST_MARK = '- ';

function clampIndex(value, length) {
    const index = Number(value);
    if (!Number.isFinite(index)) return 0;
    return Math.max(0, Math.min(length, index));
}

function lineStartAt(text, index) {
    return text.lastIndexOf('\n', index - 1) + 1;
}

function lineEndAt(text, index) {
    const nl = text.indexOf('\n', index);
    return nl === -1 ? text.length : nl;
}

/** One line. A heading or list mark that is already there is not doubled. */
function formatLine(line, kind) {
    if (kind === 'heading') {
        const match = /^(#{1,3})([ \t]+)/.exec(line);
        if (match && match[1] === '##' && match[2].length > 0) {
            return { line, delta: 0, prefix: match[0].length };
        }
        if (match) {
            const next = HEADING_MARK + line.slice(match[0].length);
            return { line: next, delta: HEADING_MARK.length - match[0].length, prefix: HEADING_MARK.length };
        }
        return { line: HEADING_MARK + line, delta: HEADING_MARK.length, prefix: HEADING_MARK.length };
    }
    const match = /^(- |\* |\d+\. )/.exec(line);
    if (match) return { line, delta: 0, prefix: match[0].length };
    return { line: LIST_MARK + line, delta: LIST_MARK.length, prefix: LIST_MARK.length };
}

function applyBold(text, from, to) {
    if (from !== to) {
        const selected = text.slice(from, to);
        if (selected.startsWith('**') && selected.endsWith('**') && selected.length >= 4) {
            const inner = selected.slice(2, -2);
            return { text: text.slice(0, from) + inner + text.slice(to), start: from, end: from + inner.length };
        }
        if (from >= 2 && text.startsWith('**', from - 2) && text.startsWith('**', to)) {
            return {
                text: text.slice(0, from - 2) + selected + text.slice(to + 2),
                start: from - 2,
                end: to - 2,
            };
        }
        return {
            text: text.slice(0, from) + '**' + selected + '**' + text.slice(to),
            start: from + 2,
            end: to + 2,
        };
    }
    return { text: text.slice(0, from) + '****' + text.slice(to), start: from + 2, end: from + 2 };
}

function applyLines(text, from, to, kind) {
    const blockStart = lineStartAt(text, from);
    const anchor = to > from && text.charAt(to - 1) === '\n' ? to - 1 : (to > from ? to - 1 : from);
    const blockEnd = lineEndAt(text, anchor);
    const formatted = text.slice(blockStart, blockEnd).split('\n').map((line) => formatLine(line, kind));
    const nextChunk = formatted.map((item) => item.line).join('\n');
    const next = text.slice(0, blockStart) + nextChunk + text.slice(blockEnd);
    if (from !== to) return { text: next, start: blockStart, end: blockStart + nextChunk.length };
    const lineIndex = text.slice(blockStart, from).split('\n').length - 1;
    const col = from - lineStartAt(text, from);
    const item = formatted[lineIndex];
    const colNext = Math.min(item.line.length, Math.max(item.prefix, col + item.delta));
    let offset = blockStart;
    for (let i = 0; i < lineIndex; i += 1) offset += formatted[i].line.length + 1;
    const caret = offset + colNext;
    return { text: next, start: caret, end: caret };
}

/**
 * Put the existing markdown marks at the selection (bold) or the touched lines
 * (heading, list). The marks stay in the text. Returns the next text and caret.
 */
export function applyDocumentFormat(text, start, end, kind) {
    const value = String(text ?? '');
    const from = clampIndex(Math.min(start, end), value.length);
    const to = clampIndex(Math.max(start, end), value.length);
    if (kind === 'bold') return applyBold(value, from, to);
    if (kind !== 'heading' && kind !== 'list') return { text: value, start: from, end: to };
    return applyLines(value, from, to, kind);
}

export const DictationDocument = {
    name: 'ClinicDictationDocument',
    components: { SummaryText, OpenCloudSaveDialog },
    props: {
        client: { type: Object, required: true },
        dictationId: { type: String, required: true },
        recordingType: { type: String, default: '' },
        recordingTime: { type: Object, default: null },
        readOnly: Boolean,
        exportOnly: Boolean,
    },
    emits: ['dirty', 'has-document', 'exports-shown'],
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
        const title = computed(() => (RECORDING_TYPES[props.recordingType]
            ? 'Word-Dokument «' + RECORDING_TYPES[props.recordingType] + '»' : 'Word-Dokument'));
        const doc = computed(() => data.value?.document || null);
        const cloudDialog = ref(null);
        const cloudReady = ref(false);
        const editor = ref(null);
        const editDialog = ref(null);
        async function openCloud(button) {
            if (data.value?.may_export === false) return;
            cloudReady.value = true;
            await globalThis.Vue.nextTick();
            cloudDialog.value?.open(button);
        }
        const cloudFilename = computed(() => documentFileName(props.recordingType, props.recordingTime, 'md'));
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

        // The document and its download group stay in place behind the editor.
        const exportsShown = computed(() => Boolean(data.value && doc.value && !pending(status.value)));
        watch(editing, (open) => {
            const dialog = editDialog.value;
            if (open && dialog && !dialog.open) dialog.showModal();
            else if (!open && dialog?.open) dialog.close();
        }, { flush: 'post' });
        watch(dirty, (value) => emit('dirty', value));
        watch(doc, (value) => emit('has-document', Boolean(value)), { immediate: true });
        watch(exportsShown, (value) => emit('exports-shown', value), { immediate: true });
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
            if (props.readOnly || !data.value?.may_edit) return;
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
            if (busy.value) return;
            if (!(await confirmLeave())) return;
            editing.value = false;
            conflict.value = false;
            actionError.value = '';
        }

        async function save() {
            if (props.readOnly || busy.value || !editing.value || disposed) return;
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
            if (props.readOnly || busy.value || !data.value?.may_generate || editing.value || disposed) return;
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

        function applyFormat(kind) {
            const area = editor.value;
            if (!area || typeof area.setRangeText !== 'function') return;
            const next = applyDocumentFormat(area.value, area.selectionStart, area.selectionEnd, kind);
            area.focus();
            if (next.text !== area.value) {
                // shortcut: Chromium clears the textarea undo stack on setRangeText and does not
                // record this edit. Keystrokes afterwards can still be undone. Upgrade when
                // setRangeText writes an undo entry. execCommand is not used.
                area.setRangeText(next.text, 0, area.value.length, 'end');
            }
            area.setSelectionRange(next.start, next.end);
            if (draft.value !== area.value) draft.value = area.value;
        }

        function onEditorKeydown(event) {
            // Recorder bindings are Alt+Shift (key_bindings.DEFAULTS). Ctrl+B is not among them.
            if (event.defaultPrevented || event.isComposing || event.repeat) return;
            if (!event.ctrlKey || event.altKey || event.metaKey || event.shiftKey) return;
            if (String(event.key).toLowerCase() !== 'b') return;
            event.preventDefault();
            applyFormat('bold');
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
        return { data, doc, status, loading, loadError, busy, editing, editDialog, draft, actionError, conflict, notice, label, title,
            headings, dirty, wordHref, basis, cloudDialog, cloudReady, cloudFilename, editor, openCloud, load, edit, cancel, save, reload, generate, downloadMarkdown,
            applyFormat, onEditorKeydown, confirmLeave, pending, NO_PATIENT_DATA, LOCAL_AI, isNote: computed(() => props.recordingType === 'notiz') };
    },
    template: `
<section class="panel clinic-document space-y-3" data-testid="dictation-document" aria-labelledby="cdoc-title">
  <h2 id="cdoc-title">{{ title }}</h2>
  <p class="hint" data-testid="document-role">Bearbeitbare Fassung. Der Diktattext (Quelle) und die Zusammenfassung bleiben unverändert.</p>
  <p v-if="isNote" class="hint" role="note" data-testid="document-no-patient-data">{{ NO_PATIENT_DATA }}</p>
  <p v-if="loading" role="status">Dokument wird geladen …</p>
  <div v-else-if="loadError">
    <p role="alert">{{ loadError }}</p>
    <button type="button" class="button !min-h-12" @click="load()">Erneut versuchen</button>
  </div>
  <template v-else-if="data">
    <p v-if="notice" role="status" class="hint" data-testid="document-notice">{{ notice }}</p>
    <p v-if="actionError && !editing" role="alert" data-testid="document-error">{{ actionError }}</p>

    <dialog ref="editDialog" class="clinic-dialog clinic-dialog--wide" aria-labelledby="cdoc-edit-title" @cancel.prevent="cancel()">
      <header class="clinic-dialog__head"><h2 id="cdoc-edit-title" class="clinic-dialog__title">{{ doc ? 'Dokument bearbeiten' : 'Ausfüllen' }}</h2></header>
      <div v-if="editing" class="clinic-dialog__body">
      <div class="grid gap-4 lg:grid-cols-2">
        <div class="space-y-2 min-w-0">
          <label for="cdoc-markdown" class="font-semibold">Text des Dokuments</label>
          <div class="flex flex-wrap gap-3" role="group" aria-label="Text gestalten">
            <button type="button" class="button !min-h-12" data-testid="document-format-heading" :disabled="busy" @mousedown.prevent @click="applyFormat('heading')">Überschrift</button>
            <button type="button" class="button !min-h-12" data-testid="document-format-list" :disabled="busy" @mousedown.prevent @click="applyFormat('list')">Aufzählung</button>
            <button type="button" class="button !min-h-12" data-testid="document-format-bold" :disabled="busy" aria-keyshortcuts="Control+B" @mousedown.prevent @click="applyFormat('bold')">Fett</button>
          </div>
          <p id="cdoc-help" class="hint">Die Knöpfe setzen eine Überschrift, eine Aufzählung oder fetten Text an die gewählte Stelle.</p>
          <textarea id="cdoc-markdown" ref="editor" autofocus :value="draft" @input="draft = $event.target.value" @keydown="onEditorKeydown" aria-describedby="cdoc-help" rows="14" spellcheck="true"
                    class="w-full font-mono" data-testid="document-textarea"></textarea>
        </div>
        <div class="space-y-2 min-w-0" aria-labelledby="cdoc-preview-title" role="region">
          <p id="cdoc-preview-title" class="font-semibold">Vorschau</p>
          <div data-testid="document-preview" style="max-inline-size: var(--ui-read-max); font-size: var(--ui-font-body)"><SummaryText :text="draft" cls="clinic-document-text" /></div>
        </div>
      </div>
      <p v-if="actionError" class="clinic-dialog__error" role="alert" data-testid="document-error">{{ actionError }}</p>
      <button v-if="conflict" type="button" class="button" @click="reload()">Neu laden</button>
      </div>
      <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
        <button type="button" class="button" :disabled="busy" @click="cancel()">Abbrechen</button>
        <button v-if="doc && !readOnly" type="button" class="button !min-h-12" :disabled="busy || data.may_export === false"
                @click="openCloud($event.currentTarget)">In OpenCloud speichern…</button>
        <button type="button" class="button accent" :disabled="busy" @click="save()">Speichern</button>
      </div></footer>
    </dialog>

    <template v-if="pending(status)">
      <p role="status">Das Dokument wird erstellt … Das dauert bis zu 2 Minuten.</p>
    </template>

    <template v-else-if="doc">
      <p class="hint" data-testid="document-basis">{{ basis }}</p>
      <p v-if="status === 'stale'" class="note warning" data-testid="document-stale">Der Diktattext wurde seither geändert.</p>
      <div data-testid="document-view" style="max-inline-size: var(--ui-read-max); font-size: var(--ui-font-body)"><SummaryText :text="doc.markdown" cls="clinic-document-text" /></div>
      <div v-if="!readOnly && data.may_edit" class="flex flex-wrap gap-3">
        <button type="button" class="button primary !min-h-12" :disabled="busy" @click="edit()">Dokument bearbeiten</button>
      </div>
      <p id="cdoc-export-title" class="hint">Dokument herunterladen oder speichern</p>
      <div class="space-y-3" role="group" aria-labelledby="cdoc-export-title">
        <div class="flex flex-wrap gap-3">
          <a class="button !min-h-12" :class="{ primary: !readOnly && !data.may_edit }" :href="wordHref" download data-testid="document-word">Word herunterladen</a>
          <button v-if="!readOnly || exportOnly || data.may_export != null" type="button" class="button !min-h-12"
                  :disabled="busy || data.may_export === false" data-testid="document-opencloud" :aria-describedby="data.may_export === false ? 'oc-source-rights' : null"
                  @click="openCloud($event.currentTarget)">In OpenCloud speichern…</button>
          <button v-if="!readOnly && status === 'stale' && data.may_generate" type="button" class="button !min-h-12" :disabled="busy"
                  @click="generate()">Neu ausfüllen</button>
        </div>
        <template v-if="!readOnly || $slots['more-formats']">
          <button type="button" class="button !min-h-12" aria-haspopup="dialog" @click="$refs.formats.showModal()">Weitere Formate</button>
          <dialog ref="formats" class="clinic-dialog" aria-labelledby="cdoc-formats-title" data-testid="document-more-formats">
          <header class="clinic-dialog__head"><h2 id="cdoc-formats-title" class="clinic-dialog__title">Weitere Formate</h2></header>
          <div class="clinic-dialog__body clinic-dialog__actions clinic-dialog__actions--start">
            <slot name="more-formats" />
            <button v-if="!readOnly" type="button" class="button !min-h-12" @click="downloadMarkdown()">Markdown herunterladen</button>
          </div>
          <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
            <button type="button" class="button" autofocus @click="$refs.formats.close()">Schliessen</button>
          </div></footer>
          </dialog>
        </template>
      </div>
    </template>

    <template v-else>
      <p v-if="status === 'failed'">Das Dokument konnte nicht erstellt werden.</p>
      <p v-else-if="exportOnly">Für diese Aufnahme wurde noch kein Dokument gespeichert.</p>
      <p v-else-if="readOnly">Für diesen Bericht liegt noch kein Word-Dokument vor.</p>
      <p v-else-if="data.may_generate">Noch kein Dokument. Die Vorlage «{{ label }}» hat die Abschnitte: {{ headings.join(', ') }}.</p>
      <template v-else>
        <p>Noch kein Dokument. So sieht die Vorlage «{{ label }}» aus:</p>
        <div data-testid="document-template" style="max-inline-size: var(--ui-read-max); font-size: var(--ui-font-body)"><SummaryText :text="data.template?.markdown || ''" cls="clinic-document-text" /></div>
      </template>
      <div v-if="!readOnly" class="flex flex-wrap gap-3">
        <button v-if="data.may_generate" type="button" class="button primary !min-h-12" :disabled="busy"
                data-testid="document-generate" @click="generate()">{{ status === 'failed' ? 'Erneut versuchen' : 'Mit KI ausfüllen' }}</button>
        <button v-if="data.may_edit" type="button" class="button !min-h-12" :class="{ primary: !data.may_generate }"
                data-testid="document-fill" @click="edit()">{{ data.may_generate ? 'Selbst ausfüllen' : 'Ausfüllen' }}</button>
      </div>
      <p v-if="!readOnly && data.may_generate" class="hint" data-testid="document-local-ai">{{ LOCAL_AI }}</p>
    </template>
    <p v-if="doc && data.may_export === false" id="oc-source-rights" class="hint">Sie dürfen dieses Dokument ansehen. Das Exportieren ist für Ihr Konto nicht freigegeben.</p>
    <OpenCloudSaveDialog v-if="doc && cloudReady && data.may_export !== false" ref="cloudDialog" :client="client" :dictation-id="dictationId"
      :version="doc.id" :source-title="label" :basis="basis" :suggested-name="cloudFilename" :dirty="dirty" :released="doc.released"
      @edit="$nextTick(() => $el.querySelector('textarea')?.focus())" @refresh="reload()" />
  </template>
</section>`,
};
