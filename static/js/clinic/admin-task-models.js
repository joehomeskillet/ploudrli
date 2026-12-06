import { createClinicApiClient } from './api-client.js';
import { confirmDialog } from '../modules/utils/dialogs.js';
import { AdminCard, AdminPageHeader } from './admin-shell.js';

const PATH = '/admin/task-models';
const sections = [
    { title: 'Transkription', rows: [
        { id: 'asr_gpu', label: 'Modell für die Grafikkarte' }, { id: 'asr_cpu', label: 'Modell für den Prozessor' },
    ] },
    { title: 'Zusammenfassung', rows: [
        { id: 'summary', label: 'Textmodell' },
    ] },
];
const sources = {
    override: 'Hier festgelegt', deployment: 'Systemvorgabe', service: 'Vorgabe des lokalen Dienstes',
    existing_default: 'Standardmodell', unset: 'Keine Vorgabe',
};
const keys = sections.flatMap(section => section.rows.map(row => row.id));

/** Entwurf aus dem bestätigten Serverstand: die gespeicherte eigene Vorgabe je Modell oder leer. */
export function draftFrom(config) {
    return Object.fromEntries(keys.map(key => [key, config?.models?.[key]?.override || '']));
}

export default {
    name: 'ClinicModelSelection',
    components: { AdminCard, AdminPageHeader },
    setup() {
        const { ref, computed, onMounted, onBeforeUnmount } = window.Vue;
        const client = createClinicApiClient();
        const config = ref(null);
        const draft = ref({});
        const busy = ref(false);
        const error = ref('');
        const saved = ref(false);
        const conflict = ref(false);
        const forbidden = ref(false);
        const overrides = computed(() => Object.fromEntries(keys.map(key => [key, draft.value[key]?.trim() || null])));
        const changed = computed(() => config.value && keys.some(key => overrides.value[key] !== config.value.models[key].override));
        function onLeave(event) {
            if (!changed.value) return;
            event.preventDefault();
            event.returnValue = '';
        }
        async function request(save = false) {
            if (busy.value || forbidden.value || (save && (!changed.value || conflict.value))) return;
            busy.value = true;
            error.value = '';
            saved.value = false;
            try {
                const res = await client.request(PATH, save ? {
                    method: 'PUT', body: { revision: config.value.revision, models: overrides.value },
                } : undefined);
                if (res.outcome === 'cancelled') return;
                if (res.outcome !== 'ok') {
                    conflict.value = res.status === 409;
                    forbidden.value = res.status === 403;
                    const unclear = save && (res.outcome === 'UNKNOWN' || res.status === 408 || res.status == null);
                    error.value = conflict.value ? 'Die Modellwahl wurde zwischenzeitlich geändert. Bitte laden Sie den aktuellen Stand neu.'
                        : forbidden.value ? 'Sie haben keinen Zugriff auf die Modellwahl.'
                        : res.status === 400 ? 'Der lokale Dienst akzeptiert mindestens eines der Modelle nicht.'
                        : unclear ? 'Speicherstatus nicht bestätigt. Bitte den aktuellen Stand prüfen, bevor Sie erneut speichern.'
                        : save ? 'Die Modellwahl konnte nicht gespeichert werden.' : 'Die Modellwahl konnte nicht geladen werden.';
                    return;
                }
                config.value = res.data;
                draft.value = draftFrom(res.data);
                conflict.value = false;
                forbidden.value = false;
                saved.value = save;
            } finally {
                busy.value = false;
            }
        }
        // The summary service may offer no model list; say so instead of showing an empty choice.
        const unlisted = key => {
            const model = config.value.models[key];
            return key === 'summary' && model.active && !model.choices_strict && !!model.effective;
        };
        const leave = async () => {
            if (!changed.value) return true;
            return !!(await confirmDialog({
                title: 'Ungespeicherte Änderungen',
                message: 'Die Modellwahl ist noch nicht gespeichert. Wenn Sie fortfahren, geht die Eingabe verloren.',
                confirmLabel: 'Änderungen verwerfen', cancelLabel: 'Weiter bearbeiten', danger: true,
            }));
        };
        onMounted(() => {
            if (typeof window !== 'undefined') {
                window.addEventListener('beforeunload', onLeave);
                window.__ploudrliFormLeave = leave;
            }
            request();
        });
        onBeforeUnmount(() => {
            if (typeof window !== 'undefined') {
                window.removeEventListener('beforeunload', onLeave);
                if (window.__ploudrliFormLeave === leave) delete window.__ploudrliFormLeave;
            }
            client.switchContext();
        });
        // Verwirft nur den Entwurf dieser Seite; gespeichert ist weiterhin der zuletzt bestätigte Serverstand.
        const discard = () => {
            if (busy.value || !config.value) return;
            draft.value = draftFrom(config.value);
            saved.value = false;
        };
        return { sections, sources, config, draft, changed, busy, error, saved, conflict, forbidden, request, unlisted, discard };
    },
    template: `
<section class="v8-page clinic-model-selection" aria-labelledby="model-title" data-admin-blueprint="ABP-02">
    <admin-page-header title="Modellwahl" title-id="model-title" lead="Gilt für die ganze Einrichtung. Eine gespeicherte Vorgabe ist noch kein Modell, das gerade arbeitet."></admin-page-header>
    <p v-if="busy && !config" role="status" class="note">Modellwahl wird geladen …</p>
    <div v-if="error" class="note warning" role="alert">
        <span v-text="error"></span> <button v-if="!config || conflict" type="button" class="button" :disabled="busy" @click="request()">Erneut laden</button>
    </div>
    <admin-card v-if="config" tag="form" class="cadm-card--form" @submit.prevent="request(true)">
            <section v-for="section in sections" :key="section.title" class="cadm-form-section" :aria-label="section.title">
                <h2 class="cadm-form-section__title" v-text="section.title"></h2>
                <div class="cadm-form cadm-form--fields">
                <div v-for="row in section.rows" :key="row.id" class="model-setting">
                    <div class="model-input">
                        <label :for="'model-' + row.id" v-text="row.label"></label>
                        <select v-if="config.models[row.id].choices_strict && config.models[row.id].choices.length"
                            :id="'model-' + row.id" v-model="draft[row.id]" :disabled="busy || forbidden"
                            :aria-describedby="'saved-' + row.id + ' effective-' + row.id" @change="saved = false">
                            <option value="">Vorgabe übernehmen</option>
                            <option v-if="config.models[row.id].override && !config.models[row.id].choices.includes(config.models[row.id].override)"
                                :value="config.models[row.id].override" disabled v-text="config.models[row.id].override"></option>
                            <option v-for="name in config.models[row.id].choices" :key="name" :value="name" v-text="name"></option>
                        </select>
                        <template v-else>
                            <input :id="'model-' + row.id" v-model="draft[row.id]" type="text"
                                :list="'known-' + row.id"
                                :aria-describedby="'saved-' + row.id + ' effective-' + row.id + (unlisted(row.id) ? ' nolist-' + row.id : '')"
                                :disabled="busy || forbidden" :readonly="forbidden"
                                autocomplete="off" spellcheck="false" placeholder="Vorgabe übernehmen" @input="saved = false">
                            <datalist :id="'known-' + row.id">
                                <option v-for="name in config.models[row.id].choices" :key="name" :value="name"></option>
                            </datalist>
                        </template>
                    </div>
                    <p :id="'saved-' + row.id" class="model-saved">
                        <span>Gespeicherte Vorgabe:</span>
                        <strong v-text="config.models[row.id].override || 'Keine eigene Vorgabe'"></strong>
                    </p>
                    <p :id="'effective-' + row.id" class="model-effective">
                        <span>{{ config.models[row.id].active ? 'In Gebrauch:' : 'Nicht in Gebrauch:' }}</span>
                        <strong v-text="config.models[row.id].effective || (config.models[row.id].active ? 'Modell unbekannt' : 'Kein Modell aktiv')"></strong>
                        <span v-text="sources[config.models[row.id].source]"></span>
                    </p>
                    <p v-if="unlisted(row.id)" :id="'nolist-' + row.id" class="note model-nolist">
                        Der Modelldienst meldet keine Liste; verwendet wird das konfigurierte Modell {{ config.models[row.id].effective }}.
                    </p>
                </div>
                </div>
            </section>
        <template #footer>
            <div class="cadm-card__actions model-save">
                <button type="submit" class="primary" :disabled="busy || forbidden || !changed || conflict">
                    {{ busy ? 'Wird gespeichert …' : 'Modellwahl speichern' }}
                </button>
                <button type="button" class="button" :disabled="busy || !changed" @click="discard">Änderungen verwerfen</button>
            </div>
            <span v-if="saved" role="status">Modellwahl gespeichert.</span>
            <span v-else-if="changed && !busy" class="cadm-card__note">Ungespeicherte Änderungen.</span>
        </template>
    </admin-card>
</section>`,
};
