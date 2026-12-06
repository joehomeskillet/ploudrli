import { SPEEDS, TEMPO_DEFAULT } from './playback-tempo-ui.js';

export function selection(input, text) {
    if (!input?.closest('details')?.open || input.value !== text) return null;
    const codePointAt = (offset) => {
        // The stored text is already canonical. Textarea offsets count UTF-16 units.
        if (/[\uD800-\uDBFF][\uDC00-\uDFFF]/.test(text.slice(Math.max(0, offset - 1), offset + 1))) return null;
        return Array.from(text.slice(0, offset)).length;
    };
    const { selectionStart, selectionEnd } = input;
    const first = codePointAt(selectionStart);
    if (first === null) return null;
    if (selectionStart === selectionEnd) return { cursor: first };
    const last = codePointAt(selectionEnd);
    return last === null ? null : { start: first, end: last };
}

const NO_VOICE = 'Keine lokale Stimme verfügbar.';
const FAILED = 'Vorlesen nicht möglich. Bitte erneut versuchen.';
const LOAD_FAILED = 'Der gespeicherte Text konnte nicht geladen werden. Bitte laden Sie die Seite neu.';

export const ReadAloud = {
    name: 'ClinicReadAloud',
    props: {
        client: { type: Object, required: true },
        dictationId: { type: String, required: true },
        checkpoint: { type: Number, required: true },
    },
    setup(props) {
        const { ref, shallowRef, computed, onMounted, onBeforeUnmount, watch } = globalThis.Vue;
        const audio = ref(null);
        const selectionField = ref(null);
        const selectionOpen = ref(false);
        const snapshot = shallowRef(null);
        const loadFailed = ref(false);
        const voice = ref('');
        const available = ref('');
        const speed = ref(TEMPO_DEFAULT);
        const active = ref(false);
        const message = ref('Lokale Stimme wird geprüft …');
        const text = computed(() => snapshot.value?.text ?? '');
        const hasText = computed(() => Boolean(text.value.trim()));
        let generation = 0;
        let snapshotRequest = 0;
        let url;
        let disposed = false;

        function stop(note) {
            generation += 1;
            active.value = false;
            if (url) {
                audio.value.pause();
                audio.value.removeAttribute('src');
                audio.value.load();
                URL.revokeObjectURL(url);
                url = null;
            }
            if (note) message.value = note;
        }
        async function loadText() {
            const request = ++snapshotRequest;
            if (active.value) stop('Vorlesen gestoppt. Der Text wird aktualisiert.');
            snapshot.value = null;
            loadFailed.value = false;
            selectionOpen.value = false;
            try {
                const res = await props.client.request('/dictations/' + encodeURIComponent(props.dictationId) + '/correction');
                if (disposed || request !== snapshotRequest) return;
                if (res.outcome === 'ok' && typeof res.data?.text === 'string') {
                    snapshot.value = { text: res.data.text, revision: res.data.text_revision_id };
                } else loadFailed.value = true;
            } catch {
                if (!disposed && request === snapshotRequest) loadFailed.value = true;
            }
        }
        watch(() => props.checkpoint, loadText, { immediate: true });
        onMounted(async () => {
            try {
                const res = await props.client.request('/tts/capability?details=1');
                if (disposed) return;
                available.value = res.outcome === 'ok' && res.data?.available ? res.data.voice || '' : '';
                voice.value = available.value;
                message.value = available.value ? '' : res.outcome === 'ok' ? NO_VOICE
                    : 'Die lokale Stimme konnte nicht geprüft werden.';
            } catch {
                if (!disposed) message.value = 'Die lokale Stimme konnte nicht geprüft werden.';
            }
        });
        onBeforeUnmount(() => { disposed = true; stop(); });
        async function toggle() {
            if (active.value) { stop('Vorlesen gestoppt.'); return; }
            if (!voice.value || !hasText.value) return;
            const saved = snapshot.value;
            if (!saved?.revision) { message.value = LOAD_FAILED; return; }
            const range = selection(selectionField.value, saved.text);
            if (!range) { message.value = 'Bitte Text markieren oder den Cursor in den Text setzen.'; return; }
            const spoken = Array.from(saved.text).slice(range.start ?? range.cursor, range.end);
            if (spoken.length > 2000) { message.value = 'Bitte einen kürzeren Text markieren.'; return; }
            if (!spoken.join('').trim()) { message.value = 'Ab hier gibt es keinen Text zum Vorlesen.'; return; }
            const request = ++generation;
            active.value = true;
            message.value = 'Vorlesen wird vorbereitet …';
            try {
                const res = await props.client.request('/tts/speak', { method: 'POST', wav: true, body: {
                    dictation_id: props.dictationId, text_revision_id: saved.revision, voice: voice.value, ...range,
                } });
                if (request !== generation) return;
                if (res.code === 'REVISION_CONFLICT') {
                    stop('Der Text hat sich geändert. Bitte wählen Sie die Stelle erneut.');
                    void loadText();
                    return;
                }
                if (res.outcome !== 'ok' || !(res.data instanceof Blob)) {
                    stop(res.code === 'CAPABILITY_UNAVAILABLE' ? NO_VOICE : FAILED);
                    return;
                }
                url = URL.createObjectURL(res.data);
                audio.value.src = url;
                audio.value.playbackRate = Number(speed.value);
                await audio.value.play();
                if (request === generation) message.value = 'Text wird vorgelesen.';
            } catch {
                if (request === generation) stop(FAILED);
            }
        }

        function changeVoice() {
            if (!voice.value) selectionOpen.value = false;
            stop(voice.value ? 'Deutsche Stimme eingeschaltet.' : 'Stimme ausgeschaltet.');
        }
        function changeSpeed() {
            audio.value.playbackRate = Number(speed.value);
            message.value = 'Geschwindigkeit: ' + speedLabel(speed.value) + '.';
        }
        const speedLabel = (rate) => Number(rate).toLocaleString('de-DE') + '×';
        return { audio, selectionField, selectionOpen, snapshot, loadFailed, available, voice, speed, active, message,
            text, hasText, LOAD_FAILED,
            toggle, stop, changeVoice, changeSpeed, speedLabel, SPEEDS };
    },
    template: `
<div class="clinic-live-read-aloud" role="group" aria-label="Text vorlesen" data-testid="live-read-aloud">
  <details v-if="voice && hasText" class="clinic-live-read-aloud__selection"
    @toggle="selectionOpen = $event.currentTarget.open">
    <summary class="clinic-live-read-aloud__summary">Text zum Vorlesen markieren</summary>
    <textarea v-if="selectionOpen" ref="selectionField" class="clinic-live-read-aloud__text"
      data-read-aloud-text aria-readonly="true"
      rows="3" inputmode="none" spellcheck="false" aria-label="Gespeicherter Text" :value="text"
      @beforeinput.prevent @input="$event.target.value = text"></textarea>
  </details>
  <button type="button" class="button" :disabled="!active && (!voice || !hasText)" @click="toggle">
    {{ active ? 'Vorlesen stoppen' : 'Vorlesen' }}
  </button>
  <label class="clinic-live-read-aloud__field">Stimme
    <select v-model="voice" class="clinic-live-read-aloud__control" aria-label="Stimme" :disabled="!available" @change="changeVoice">
      <option v-if="available" :value="available">Deutsch</option><option value="">Aus</option>
    </select>
  </label>
  <label class="clinic-live-read-aloud__field">Geschwindigkeit
    <select v-model="speed" class="clinic-live-read-aloud__control" aria-label="Geschwindigkeit" :disabled="!available" @change="changeSpeed">
      <option v-for="rate in SPEEDS" :key="rate" :value="rate">{{ speedLabel(rate) }}</option>
    </select>
  </label>
  <audio ref="audio" preload="none" @ended="stop('Vorlesen beendet.')" @error="active && stop('Die Stimme konnte nicht abgespielt werden.')"></audio>
  <p role="status" class="clinic-live-read-aloud__status">
    {{ loadFailed && voice ? LOAD_FAILED : message || (hasText ? 'Text markieren oder den Cursor setzen.'
        : snapshot ? 'Noch kein Text zum Vorlesen.' : 'Gespeicherter Text wird geladen …') }}
  </p>
</div>`,
};
