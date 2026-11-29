import { getUploadCsrfToken } from '../modules/csrf.js';
import { formatRecordingTime } from './compose-detail.js';
import { readAudioRevision } from './correction-editor-ui.js';
import { DictationProtectionComponent } from './dictation-protection-ui.js';
import { createLeaseController } from './lease-ui.js';
import { isPrivateRecordingType, RECORDING_TYPES, RECORDING_TYPE_ICONS } from './recordings-ui.js';
import { postTranscription } from './repeat-transcription-ui.js';
import { formatAudioDuration } from './worklist-ui.js';

const LOAD_FAILED = 'Die Aufnahme konnte nicht geladen werden.';
const UNAVAILABLE = 'Diese Aufnahme ist nicht verfügbar.';
const START_FAILED = 'Der Text konnte nicht erstellt werden. Bitte versuchen Sie es erneut.';

export function isOwnPrivateRecording(detail, dictationId, userId) {
    return detail?.dictation_id === dictationId && userId != null
        && String(detail?.author?.user_id) === String(userId) && isPrivateRecordingType(detail?.recording_type);
}

export function createPrivateRecordingController({ client, dictationId, userId, state,
    csrf = getUploadCsrfToken, post = postTranscription, newLease = createLeaseController }) {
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
        const url = URL.createObjectURL(new Blob([state.text], { type: 'text/plain;charset=utf-8' }));
        const link = document.createElement('a');
        link.href = url;
        link.download = RECORDING_TYPES[state.detail.recording_type] + ' ' + date + '.txt';
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
    }

    async function moveToTrash() {
        if (disposed || !state.detail || state.starting || state.trashing) return false;
        state.trashing = true;
        state.trashError = '';
        try {
            const result = await client.request('/recordings/' + encodeURIComponent(dictationId) + '/trash', { method: 'POST' });
            if (disposed) return false;
            if (result.outcome === 'ok') return true;
            state.trashError = 'Die Aufnahme konnte nicht in den Papierkorb verschoben werden.';
            return false;
        } finally {
            state.trashing = false;
        }
    }

    return { load, canCreate, createText, download, moveToTrash, dispose() { disposed = true; clearTimeout(timer); } };
}

export const PrivateRecordingView = {
    name: 'ClinicPrivateRecordingView',
    props: { client: Object, dictationId: String, currentUser: Object },
    emits: ['back'],
    setup(props, { emit }) {
        const V = window.Vue;
        const state = V.reactive({ detail: null, audio: null, text: '', processing: false,
            protected: false, loading: true, error: '', starting: false, startError: '', trashing: false, trashError: '' });
        const controller = createPrivateRecordingController({ client: props.client, dictationId: props.dictationId,
            userId: props.currentUser.id, state });
        const type = V.computed(() => RECORDING_TYPES[state.detail?.recording_type]);
        const title = V.computed(() => state.detail?.private_title?.trim() || type.value || 'Private Aufnahme');
        const icon = V.computed(() => RECORDING_TYPE_ICONS[state.detail?.recording_type]);
        const date = V.computed(() => formatRecordingTime(state.detail?.recording_time).text);
        const duration = V.computed(() => {
            const seconds = state.audio?.duration || state.detail?.duration_seconds;
            return Number.isFinite(seconds) ? formatAudioDuration(Math.round(seconds)) : '';
        });
        V.onMounted(controller.load);
        V.onBeforeUnmount(controller.dispose);
        async function moveToTrash() {
            if (await controller.moveToTrash()) emit('back');
        }
        return { state, controller, type, title, icon, date, duration, moveToTrash, Protection: DictationProtectionComponent(V) };
    },
    template: `
      <section class="v8-page mx-auto max-w-3xl space-y-4" aria-labelledby="private-recording-title" data-testid="clinic-private-recording">
        <button class="button !min-h-12" type="button" @click="$emit('back')">Zurück zu Aufnahmen</button>
        <header>
          <h1 id="private-recording-title" class="break-words">{{ title }}</h1>
          <div v-if="state.detail" class="flex flex-wrap gap-x-4 gap-y-1">
            <span class="inline-flex items-center gap-2">
              <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8"
                   stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path :d="icon" /></svg>
              {{ type }}
            </span>
            <span><i class="fa-solid fa-lock" aria-hidden="true"></i> Nur für mich</span>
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
          <audio v-if="state.audio?.src" class="w-full" controls controlslist="nodownload noremoteplayback"
                 disableremoteplayback preload="metadata" aria-label="Aufnahme anhören" :src="state.audio.src"></audio>
          <p v-else class="hint">Wiedergabe momentan nicht verfügbar.</p>
          <section class="panel space-y-3" aria-labelledby="private-transcript-title">
            <h2 id="private-transcript-title">Transkript</h2>
            <p v-if="state.text" class="whitespace-pre-wrap break-words select-text" v-text="state.text"></p>
            <p v-else-if="state.processing || state.starting" role="status">Text wird erstellt …</p>
            <template v-else>
              <p v-if="state.detail.status_axes?.processing === 'FAILED'">Text konnte nicht erstellt werden.</p>
              <p v-else>Keine automatische Textumwandlung</p>
              <button v-if="controller.canCreate()" class="button !min-h-12" type="button"
                      @click="controller.createText()">Text jetzt erstellen</button>
            </template>
            <p v-if="state.startError && !state.text && !state.processing" role="alert">{{ state.startError }}</p>
            <button class="button primary !min-h-12" type="button" :disabled="!state.text"
                    :aria-describedby="state.text ? null : 'private-download-hint'"
                    @click="controller.download()">Text herunterladen</button>
            <p v-if="!state.text" id="private-download-hint" class="hint">Der Download wird verfügbar, sobald Text vorliegt.</p>
          </section>
          <button class="button quiet !min-h-12" type="button" :disabled="state.trashing || state.starting"
                  @click="moveToTrash">In den Papierkorb</button>
          <p v-if="state.trashError" role="alert">{{ state.trashError }}</p>
        </template>
      </section>`,
};

export function registerPrivateRecordingView(app) {
    app.component('clinic-private-recording-view', PrivateRecordingView);
}
