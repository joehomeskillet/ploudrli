import { formatAudioDuration } from './worklist-ui.js';

const SPEEDS = [0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2];
const SEEK_STEP = 5;
const clock = (seconds) => formatAudioDuration(seconds).replace(/^0(?=\d:)/, '');

/** Read-only player. Consumers that need the media element receive it via the media event. */
export const ClinicPlayer = {
    name: 'ClinicPlayer',
    props: {
        src: { type: String, required: true },
        label: { type: String, default: 'Diktat' },
        mediaLabel: { type: String, default: 'Diktat anhören' },
    },
    emits: ['media', 'error'],
    setup(props, { emit }) {
        const V = globalThis.Vue;
        const duration = V.ref(0);
        const position = V.ref(0);
        const playing = V.ref(false);
        const rate = V.ref(1);
        const volume = V.ref(1);
        const muted = V.ref(false);
        const volumeOpen = V.ref(false);
        const volumeButton = V.ref(null);
        const error = V.ref('');
        const unavailable = V.ref(false);
        const speed = V.computed(() => String(rate.value).replace('.', ',') + '×');
        let media = null;

        function sync() {
            if (!media) return;
            duration.value = Number.isFinite(media.duration) ? media.duration : 0;
            position.value = media.currentTime;
            playing.value = !media.paused && !media.ended;
            rate.value = media.playbackRate;
            volume.value = media.volume;
            muted.value = media.muted;
        }

        function bindMedia(node) {
            if (node === media) return;
            media = node;
            sync();
            emit('media', node);
        }

        async function toggle() {
            if (!media.paused) {
                media.pause();
                return;
            }
            error.value = '';
            try {
                await media.play();
            } catch (err) {
                if (err.name !== 'AbortError') error.value = 'Die Wiedergabe konnte nicht gestartet werden.';
            }
        }

        function mediaError(event) {
            unavailable.value = true;
            error.value = 'Die Audiodatei lässt sich nicht abspielen.';
            emit('error', event);
        }

        function seek(seconds) {
            if (!duration.value || !Number.isFinite(seconds)) return;
            media.currentTime = Math.max(0, Math.min(seconds, duration.value));
            sync();
        }

        function changeSpeed() {
            const index = SPEEDS.indexOf(media.playbackRate);
            media.playbackRate = SPEEDS[(index + 1) % SPEEDS.length];
        }

        function setVolume(value) {
            media.volume = value;
            media.muted = false;
        }

        function closeVolume() {
            volumeOpen.value = false;
            volumeButton.value?.focus();
        }

        V.onBeforeUnmount(() => {
            media?.pause();
            bindMedia(null);
        });
        return { bindMedia, sync, toggle, mediaError, seek, changeSpeed, setVolume, closeVolume,
            toggleMute: () => { media.muted = !media.muted; }, clock, seekStep: SEEK_STEP,
            duration, position, playing, speed, volume, muted, volumeOpen, volumeButton, error, unavailable };
    },
    template: `
      <div class="clinic-player" role="group" aria-label="Wiedergabe">
        <audio :ref="bindMedia" :src="src" :aria-label="mediaLabel" hidden preload="metadata"
               controlslist="nodownload noremoteplayback" disableremoteplayback
               @loadedmetadata="sync" @durationchange="sync" @timeupdate="sync" @seeked="sync"
               @play="sync" @pause="sync" @ended="sync" @ratechange="sync" @volumechange="sync" @error="mediaError"></audio>
        <button type="button" class="clinic-player-play" :disabled="unavailable" @click="toggle"
                :aria-label="playing ? 'Wiedergabe pausieren' : 'Wiedergabe starten'"
                :title="playing ? 'Wiedergabe pausieren' : 'Wiedergabe starten'">
          <svg :data-clinic-icon="playing ? 'pause-playback' : 'play'" aria-hidden="true" focusable="false"></svg>
        </button>
        <span class="clinic-player-time">{{ clock(position) }} / {{ duration ? clock(duration) : '–:––' }}</span>
        <input type="range" :disabled="!duration || unavailable" aria-label="Abspielposition"
               :aria-valuetext="clock(position) + ' von ' + clock(duration)"
               min="0" :max="duration" step="0.01" :value="position" @input="seek($event.currentTarget.valueAsNumber)"
               @keydown.left.prevent="seek(position - seekStep)" @keydown.right.prevent="seek(position + seekStep)">
        <button type="button" :disabled="unavailable" @click="changeSpeed"
                :aria-label="'Wiedergabegeschwindigkeit ändern (' + speed + ')'"
                title="Wiedergabegeschwindigkeit ändern">{{ speed }}</button>
        <span class="clinic-player-label">{{ label }}</span>
        <button ref="volumeButton" type="button" :disabled="unavailable" :aria-expanded="volumeOpen"
                aria-label="Lautstärke einstellen" title="Lautstärke einstellen" @click="volumeOpen = !volumeOpen">
          <svg :data-clinic-icon="muted || !volume ? 'mute' : 'volume-high'" aria-hidden="true" focusable="false"></svg>
        </button>
        <div v-if="volumeOpen && !unavailable" class="clinic-player-volume" role="group" aria-label="Lautstärke"
             @keydown.esc.stop="closeVolume">
          <button type="button" @click="toggleMute">{{ muted ? 'Ton einschalten' : 'Ton ausschalten' }}</button>
          <input type="range" min="0" max="1" step="0.01" :value="volume" aria-label="Lautstärke"
                 :aria-valuetext="Math.round(volume * 100) + ' Prozent'" @input="setVolume($event.currentTarget.valueAsNumber)">
        </div>
        <slot :position="position" :duration="duration"></slot>
        <p v-if="error" class="clinic-player-error" role="status">{{ error }}</p>
      </div>`,
};
