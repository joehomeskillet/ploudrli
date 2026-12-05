/** Read-only transport for the current P03 audio revision. Optional peaks never gate playback. */
import { parsePeaks } from '../modules/asr-editor/timeline-peaks.js';
import { barsFor } from './correction-waveform-ui.js';
import { ClinicPlayer } from './clinic-player.js';

export const DetailPlayback = {
    name: 'ClinicDetailPlayback',
    components: { ClinicPlayer },
    props: {
        audio: { type: Object, required: true },
        dictationId: { type: String, required: true },
        vue: { type: Object, required: true },
        label: String,
    },
    emits: ['error'],
    setup(props) {
        const V = props.vue;
        const sizes = V.shallowRef({ compact: [], wide: [] });
        const viewport = window.matchMedia('(max-width: 640px)');
        const compact = V.ref(viewport.matches);
        const resize = () => { compact.value = viewport.matches; };
        const bars = V.computed(() => compact.value ? sizes.value.compact : sizes.value.wide);
        const controller = new AbortController();
        const extent = V.computed(() => Math.max(.01, ...bars.value.map(b => Math.max(-b.y1, b.y2))));

        async function loadWave() {
            const rev = props.audio.revisionId;
            const url = '/api/clinic/v1/dictations/' + encodeURIComponent(props.dictationId)
                + '/audio-revisions/' + encodeURIComponent(rev) + '/peaks';
            try {
                const response = await fetch(url, { signal: controller.signal, credentials: 'same-origin' });
                if (!response.ok || response.headers.get('X-Audio-Revision') !== rev) return;
                const parsed = parsePeaks(await response.arrayBuffer());
                if (!controller.signal.aborted) {
                    sizes.value = { compact: barsFor(parsed, 50), wide: barsFor(parsed, 105) };
                }
            } catch {
                // Decode, network and cancellation failures leave the player available.
            }
        }
        V.onMounted(() => {
            viewport.addEventListener('change', resize);
            loadWave();
        });
        V.onBeforeUnmount(() => {
            controller.abort();
            viewport.removeEventListener('change', resize);
        });
        return { bars, extent };
    },
    template: `
      <ClinicPlayer :src="audio.src" :label="label" @error="$emit('error', $event)">
        <template #default="{ position, duration }">
          <svg v-if="bars.length && duration > 0" class="p03-wave"
               :viewBox="'0 ' + (-extent * 1.22) + ' 1000 ' + (extent * 2.44)"
               preserveAspectRatio="none" aria-hidden="true" focusable="false">
            <line v-for="bar in bars" :key="bar.x" :x1="bar.x" :x2="bar.x"
                  :y1="bar.y1" :y2="bar.y2" :class="{ played: bar.x < 1000 * position / duration }"
                  vector-effect="non-scaling-stroke" stroke-linecap="round" />
          </svg>
        </template>
      </ClinicPlayer>`,
};
