import { getUploadCsrfToken } from '../modules/csrf.js';
import { alertDialog, confirmDialog } from '../modules/utils/dialogs.js';
import { ClinicPlayer } from './clinic-player.js';
import { formatRecordingTime } from './compose-detail.js';
import { readAudioRevision } from './correction-editor-ui.js';
import { DictationProtectionComponent } from './dictation-protection-ui.js';
import { DictationSummary } from './dictation-summary-ui.js';
import { DictationDocument, saveTextFile } from './document-ui.js';
import { createLeaseController } from './lease-ui.js';
import { BACKGROUND_TRANSCRIPTION_HINT, TEXT_PENDING_LABEL } from './recorder-phases-ui.js';
import { isPrivateRecordingType, RECORDING_TYPES, RECORDING_TYPE_ICON_KEYS } from './recordings-ui.js';
import { postTranscription } from './repeat-transcription-ui.js';
import { formatAudioDuration } from './worklist-ui.js';

const LOAD_FAILED = 'Die Aufnahme konnte nicht geladen werden.';
const UNAVAILABLE = 'Diese Aufnahme ist nicht verfügbar.';
const START_FAILED = 'Der Text konnte nicht erstellt werden. Bitte versuchen Sie es erneut.';
const TRASH_FAILED = 'Die Aufnahme konnte nicht in den Papierkorb verschoben werden.';

export function isOwnPrivateRecording(detail, dictationId, userId) {
    return detail?.dictation_id === dictationId && userId != null
        && String(detail?.author?.user_id) === String(userId) && isPrivateRecordingType(detail?.recording_type);
}

export function createPrivateRecordingController({ client, dictationId, userId, state,
    csrf = getUploadCsrfToken, post = postTranscription, newLease = createLeaseController, confirmTrash = confirmDialog }) {
    const path = '/dictations/' + encodeURIComponent(dictationId);
    let disposed = false;
    let timer;
    let recordingId;

    function unavailable(error) {
        Object.assign(state, { detail: null, audio: null, text: '', processing: false, protected: false, loading: false, error });
        recordingId = null;
    }

    async function load() {
        clearTimeout(timer);
        state.error = '';
        if (!state.detail) state.loading = true;
        const result = await client.request(path + '/detail');
        if (disposed) return;
        const detail = result.data;
        if (result.outcome !== 'ok' || !isOwnPrivateRecording(detail, dictationId, userId)) {
            return unavailable(result.outcome === 'ok' || result.status === 404 || result.outcome === 'permission'
                ? UNAVAILABLE : LOAD_FAILED);
        }
        if (detail.protection_required) {
            unavailable('');
            state.protected = true;
            return;
        }
        const processing = ['PENDING', 'RUNNING'].includes(detail.status_axes?.processing);
        const [text, audio] = await Promise.all([
            !state.detail || !processing ? client.request(path + '/correction') : null,
            !state.audio?.src ? client.request(path + '/audio-revisions/current') : null,
        ]);
        if (disposed) return;
        if (text && (text.outcome !== 'ok' || text.data?.dictation_id !== dictationId || typeof text.data?.text !== 'string')) {
            return unavailable(text.status === 404 || text.outcome === 'permission' ? UNAVAILABLE : LOAD_FAILED);
        }
        if (text) {
            state.text = text.data.text.trim() ? text.data.text : '';
            recordingId = Number.isSafeInteger(text.data.recording_id) && text.data.recording_id > 0 ? text.data.recording_id : null;
        }
        if (audio) {
            const revision = readAudioRevision(dictationId, audio);
            const segments = audio.data?.segments;
            const duration = Array.isArray(segments)
                ? segments.reduce((sum, segment) => sum + segment.end_ms - segment.start_ms, 0) / 1000 : null;
            state.audio = { ...revision, duration };
        }
        Object.assign(state, { detail, processing, protected: false, loading: false });
        if (processing) timer = setTimeout(load, 3000);
    }

    const canCreate = () => Boolean(recordingId && !state.text && !state.processing && !state.starting && !state.trashing);

    async function createText() {
        if (disposed || !canCreate()) return;
        state.starting = true;
        state.startError = '';
        const lease = newLease({ client, dictationId });
        let queued = false;
        try {
            const token = await csrf();
            if (disposed) return;
            const proof = await lease.acquire();
            if (!disposed && proof.writable) {
                const response = await post(recordingId, proof.generation, token);
                queued = response.ok && (await response.json())?.success === true;
            }
        } catch {
            // Confirm server state before offering another attempt after an uncertain POST.
        } finally {
            try {
                await lease.release();
                if (!disposed) {
                    await load();
                    if (!queued && !state.processing && !state.text) state.startError = START_FAILED;
                }
            } finally {
                lease.dispose();
                state.starting = false;
            }
        }
    }

    function download() {
        if (disposed || !state.text || !state.detail) return;
        const date = formatRecordingTime(state.detail.recording_time).text.replace(', ', ' ').replace(':', '-');
        saveTextFile(RECORDING_TYPES[state.detail.recording_type] + ' ' + date + '.txt', state.text, 'text/plain;charset=utf-8');
    }

    async function trash() {
        if (disposed || !state.detail || state.starting || state.trashing) return false;
        state.trashing = true;
        state.trashError = '';
        try {
            const confirmed = await confirmTrash({
                title: 'Aufnahme löschen?',
                message: 'Ton und Text werden in den Papierkorb verschoben.',
                confirmLabel: 'In den Papierkorb', cancelLabel: 'Abbrechen', danger: true,
            });
            if (!confirmed || disposed || !state.detail) return false;
            const result = await client.request('/recordings/' + encodeURIComponent(dictationId) + '/trash', { method: 'POST' });
            if (disposed) return false;
            if (result?.outcome === 'ok') {
                dispose();
                unavailable('');
                return true;
            }
            state.trashError = TRASH_FAILED;
        } catch {
            if (!disposed) state.trashError = TRASH_FAILED;
        } finally {
            state.trashing = false;
        }
        return false;
    }

    function dispose() { disposed = true; clearTimeout(timer); }
    return { load, canCreate, createText, download, trash, dispose };
}

export const PrivateRecordingView = {
    name: 'ClinicPrivateRecordingView',
    props: { client: Object, dictationId: String, currentUser: Object },
    emits: ['back'],
    setup(props, { emit }) {
        const V = window.Vue;
        const state = V.reactive({ detail: null, audio: null, text: '', processing: false,
            protected: false, loading: true, error: '', starting: false, startError: '', trashing: false, trashError: '',
            exportsShown: false });
        const controller = createPrivateRecordingController({ client: props.client, dictationId: props.dictationId,
            userId: props.currentUser.id, state });
        const type = V.computed(() => RECORDING_TYPES[state.detail?.recording_type]);
        const title = V.computed(() => state.detail?.private_title?.trim() || type.value || 'Private Aufnahme');
        const icon = V.computed(() => RECORDING_TYPE_ICON_KEYS[state.detail?.recording_type]);
        const date = V.computed(() => formatRecordingTime(state.detail?.recording_time).text);
        const duration = V.computed(() => {
            const seconds = state.audio?.duration || state.detail?.duration_seconds;
            return Number.isFinite(seconds) ? formatAudioDuration(Math.round(seconds)) : '';
        });
        V.onMounted(controller.load);
        V.onBeforeUnmount(controller.dispose);
        const doc = V.ref(null);
        V.watch(() => state.startError || state.trashError, (message) => {
            if (message) void alertDialog(message);
        });
        async function trash() {
            if (await controller.trash()) emit('back');
        }
        async function back() {
            if (!doc.value || await doc.value.confirmLeave()) emit('back');
        }
        return { state, controller, type, title, icon, date, duration, trash, back, doc, Protection: DictationProtectionComponent(V) };
    },
    components: { ClinicPlayer, DictationDocument, DictationSummary },
    template: `
      <section class="v8-page space-y-4" aria-labelledby="private-recording-title" data-testid="clinic-private-recording">
        <button class="button !min-h-12" type="button" @click="back()"><i data-clinic-icon="back" aria-hidden="true"></i> Zurück zu Aufnahmen</button>
        <header>
          <h1 id="private-recording-title" class="break-words">{{ title }}</h1>
          <div v-if="state.detail" class="flex flex-wrap gap-x-4 gap-y-1">
            <span class="inline-flex items-center gap-2">
              <svg class="ui-icon" :data-clinic-icon="icon" aria-hidden="true" focusable="false"></svg>
              {{ type }}
            </span>
            <span><i data-clinic-icon="private" aria-hidden="true"></i> Nur für mich</span>
            <button type="button" class="button !min-h-12" aria-haspopup="dialog" @click="$refs.access.showModal()">Wer hat Zugriff?</button>
            <dialog ref="access" class="clinic-dialog" aria-labelledby="private-access-title">
              <header class="clinic-dialog__head"><h2 id="private-access-title" class="clinic-dialog__title">Wer hat Zugriff?</h2></header>
              <div class="clinic-dialog__body">
                <p>In Ploudrli können nur Sie diese Aufnahme anhören und den Text lesen. Das Sekretariat erhält keinen Zugriff. Die Aufnahme erscheint nicht in der Arbeitsliste.</p>
              </div>
              <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
                <button type="button" class="button" autofocus @click="$refs.access.close()">Schliessen</button>
              </div></footer>
            </dialog>
            <span>{{ date }}<template v-if="duration"> · {{ duration }}</template></span>
          </div>
        </header>
        <p v-if="state.loading" role="status">Aufnahme wird geladen …</p>
        <div v-if="state.error" class="panel">
          <p role="alert">{{ state.error }}</p>
          <button class="button !min-h-12" type="button" @click="controller.load()">Erneut versuchen</button>
        </div>
        <component v-if="state.protected" :is="Protection" :client="client" :dictation-id="dictationId"
                   unlock-only @unlocked="controller.load()" />
        <template v-if="state.detail">
          <ClinicPlayer v-if="state.audio?.src" :key="state.audio.src" :src="state.audio.src"
                        :label="type" media-label="Aufnahme anhören" />
          <p v-else class="hint">Wiedergabe momentan nicht verfügbar.</p>
          <div class="space-y-4 lg:grid lg:grid-cols-2 lg:items-start lg:gap-4 lg:space-y-0">
            <div class="min-w-0 space-y-4">
              <section class="panel space-y-3" aria-labelledby="private-transcript-title">
                <h2 id="private-transcript-title">Text</h2>
                <p v-if="state.text" class="max-h-96 overflow-y-auto whitespace-pre-wrap break-words select-text" tabindex="0"
                   aria-labelledby="private-transcript-title" data-testid="private-text" v-text="state.text"></p>
                <p v-else-if="state.processing || state.starting" class="clinic-ki-wait" role="status" aria-live="polite"
                   data-testid="private-text-pending">
                  <i class="cl-spin" data-clinic-icon="loading" aria-hidden="true"></i>
                  <span class="clinic-ki-wait__text">${TEXT_PENDING_LABEL}
                    <span class="clinic-ki-wait__hint">${BACKGROUND_TRANSCRIPTION_HINT}</span>
                  </span>
                </p>
                <template v-else>
                  <p v-if="state.detail.asr_no_speech" role="status">Keine Sprache erkannt</p>
                  <p v-else-if="state.detail.status_axes?.processing === 'FAILED'">Text konnte nicht erstellt werden.</p>
                  <p v-else>Keine automatische Textumwandlung</p>
                  <button v-if="controller.canCreate()" class="button !min-h-12" type="button"
                          @click="controller.createText()">Text jetzt erstellen</button>
                </template>
                <!-- Persona f1-08: with a saved document, «Text herunterladen» sits under «Weitere Formate» next to Word. -->
                <template v-if="!state.exportsShown">
                  <button class="button !min-h-12" type="button" :disabled="!state.text"
                          aria-describedby="private-download-hint" data-testid="private-text-download"
                          @click="controller.download()">Text herunterladen</button>
                  <p id="private-download-hint" class="hint">Erstellt eine Datei auf diesem Gerät.<template v-if="!state.text"> Der Download wird verfügbar, sobald Text vorliegt.</template></p>
                </template>
              </section>
              <DictationSummary v-if="state.text" :client="client" :dictation-id="dictationId" expanded />
            </div>
            <DictationDocument ref="doc" class="min-w-0" :client="client" :dictation-id="dictationId"
                               :recording-type="state.detail.recording_type" :recording-time="state.detail.recording_time"
                               @exports-shown="state.exportsShown = $event">
              <template #more-formats>
                <button v-if="state.text" class="button !min-h-12" type="button" data-testid="private-text-download"
                        @click="controller.download()">Text herunterladen</button>
              </template>
            </DictationDocument>
          </div>
          <button class="button !min-h-12" type="button" :disabled="state.starting || state.trashing"
                  @click="trash">Aufnahme löschen</button>
        </template>
      </section>`,
};

export function registerPrivateRecordingView(app) {
    app.component('clinic-private-recording-view', PrivateRecordingView);
}
