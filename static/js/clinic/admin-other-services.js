// Administration «Andere Dienste». OpenCloud is the first integration.
// The page only reads and stores the on/off flag. The instance address and
// the Keycloak reference come from the server and are not edited here.
import { createClinicApiClient } from './api-client.js';

export const PATH = '/admin/opencloud';

// «Andere Dienste» zeigt mehrere Abschnitte: nur der zuletzt geänderte führt die Hauptaktion.
// Ein Fensterereignis, weil admin.html jeden Abschnitt als eigenes Modul lädt.
const SECTION_EVENT = 'clinic-admin-section-dirty';

export const STATUS_LABEL = {
    ready: 'Aktiviert',
    off: 'Deaktiviert',
    origin_missing: 'Instanz nicht konfiguriert',
    origin_invalid: 'Instanz ungültig',
    ca_missing: 'Zertifikat fehlt',
};

const SAVE_MESSAGE = {
    ready: 'OpenCloud ist für Ploudrli freigegeben.',
    off: 'OpenCloud ist deaktiviert.',
};

export function statusLabel(view) {
    if (!view || !Object.prototype.hasOwnProperty.call(STATUS_LABEL, view.status)) return 'Status unbekannt';
    return STATUS_LABEL[view.status];
}

export function displayValue(value) {
    return typeof value === 'string' && value ? value : 'Nicht konfiguriert';
}

export function issuerLabel(view) {
    const issuer = view && view.issuer;
    return typeof issuer === 'string' && issuer ? 'Keycloak · ' + issuer : 'Nicht konfiguriert';
}

function failureText(res) {
    if (!res || res.outcome === 'cancelled') return '';
    if (res.code === 'origin_required') {
        return 'OpenCloud kann erst freigegeben werden, wenn die Instanz als https-Adresse ohne Pfad hinterlegt ist.';
    }
    if (res.code === 'ca_missing') return 'Das hinterlegte Zertifikat ist nicht vorhanden. OpenCloud bleibt aus.';
    if (res.status === 401 || res.status === 403) return 'Sie haben keinen Zugriff auf diese Einstellung.';
    return 'Die Einstellung konnte nicht gespeichert werden. Bitte später erneut versuchen.';
}

export default {
    name: 'ClinicOtherServices',
    props: { client: { type: Object, default: null } },
    setup(props) {
        const { ref, computed, onMounted, onBeforeUnmount } = globalThis.Vue;
        const ownsClient = !props.client;
        const client = props.client || createClinicApiClient();
        const loaded = ref(false);
        const busy = ref(false);
        const enabled = ref(false);
        const draft = ref(false);
        const view = ref(null);
        const loadError = ref('');
        const loadDenied = ref(false);
        const message = ref('');
        // ABP-04: a failed read is no state of the service; it stays «Status unbekannt», not «Wird geladen».
        // A refused read (401/403) is named as such (AWP-07 M-02).
        const statusText = computed(() => (loaded.value ? statusLabel(view.value)
            : (loadDenied.value ? 'Kein Zugriff' : (loadError.value ? 'Status unbekannt' : 'Wird geladen …'))));
        const unread = computed(() => (loadError.value ? 'Nicht geladen' : 'Wird geladen …'));
        const originText = computed(() => (loaded.value ? displayValue(view.value && view.value.origin) : unread.value));
        const loginText = computed(() => (loaded.value ? issuerLabel(view.value) : (loadError.value ? 'Status unbekannt' : 'Wird geladen …')));
        const clientText = computed(() => (loaded.value ? displayValue(view.value && view.value.client_id) : unread.value));
        const dirty = computed(() => loaded.value && draft.value !== enabled.value);
        const yielded = ref(false);
        const leads = computed(() => dirty.value && !yielded.value);
        const onSection = (event) => { if (event.detail.section !== 'opencloud') yielded.value = event.detail.dirty; };
        function announce() {
            yielded.value = false;
            globalThis.dispatchEvent?.(new CustomEvent(SECTION_EVENT, { detail: { section: 'opencloud', dirty: dirty.value } }));
        }
        globalThis.addEventListener?.(SECTION_EVENT, onSection);

        async function load() {
            busy.value = true;
            const had = loaded.value;
            if (!had) loadError.value = '';
            try {
                const res = await client.request(PATH);
                if (res.outcome === 'cancelled') return;
                if (res.outcome !== 'ok' || !res.data || typeof res.data.enabled !== 'boolean') {
                    const refused = res.status === 401 || res.status === 403 || res.outcome === 'permission';
                    const text = refused
                        ? 'Sie haben keinen Zugriff auf diese Einstellung.'
                        : 'Die Einstellung konnte nicht geladen werden.';
                    // A failed refresh keeps the last confirmed setting. It is not a new empty configuration.
                    if (had) message.value = text + ' Angezeigt ist der letzte bekannte Stand; er ist möglicherweise veraltet.';
                    else {
                        loadError.value = text;
                        loadDenied.value = refused;
                    }
                    return;
                }
                loadError.value = '';
                loadDenied.value = false;
                view.value = res.data;
                enabled.value = res.data.enabled;
                draft.value = res.data.enabled;
                loaded.value = true;
                announce();
            } finally {
                busy.value = false;
            }
        }

        function edit(event) {
            draft.value = event.target.checked;
            announce();
            message.value = '';
        }

        // Entwurf zurück auf den zuletzt bestätigten Stand; sendet nichts.
        function discard() {
            if (busy.value || !dirty.value) return;
            draft.value = enabled.value;
            announce();
            message.value = '';
        }

        async function save() {
            if (busy.value || !dirty.value) return;
            const wanted = draft.value;
            busy.value = true;
            message.value = '';
            try {
                const res = await client.request(PATH, { method: 'PATCH', body: { enabled: wanted } });
                if (res.outcome === 'cancelled') return;
                if (res.outcome !== 'ok' || !res.data || typeof res.data.enabled !== 'boolean') {
                    message.value = failureText(res);
                    return;
                }
                view.value = res.data;
                enabled.value = res.data.enabled;
                draft.value = res.data.enabled;
                announce();
                message.value = SAVE_MESSAGE[res.data.status] || statusLabel(res.data);
            } finally {
                busy.value = false;
            }
        }

        onMounted(load);
        onBeforeUnmount(() => {
            globalThis.removeEventListener?.(SECTION_EVENT, onSection);
            if (ownsClient) client.switchContext({ accountId: 'leave' });
        });
        return {
            loaded, busy, draft, dirty, leads, loadError, message, statusText, originText, loginText, clientText, edit, discard, save, load,
        };
    },
    template: `
<section class="v8-page" aria-labelledby="oc-title" data-testid="clinic-other-services">
    <header class="pagehead"><div>
        <h1 id="oc-title">Andere Dienste</h1>
        <p class="subline">Jeder Dienst hat eine eigene Einstellung und wird für sich gespeichert.</p>
    </div></header>
    <section class="cadm-card cadm-card--zones" aria-labelledby="oc-opencloud-title">
        <header class="cadm-card__head">
            <h2 id="oc-opencloud-title" class="cadm-card__title">OpenCloud</h2>
            <p class="tag" role="status" data-testid="oc-status" v-text="statusText"></p>
        </header>
        <div class="cadm-card__body">
            <p class="subline" data-testid="oc-summary">Die Administration gibt den Dienst für Ploudrli frei. Jede Person verbindet danach ihr eigenes Konto. Die Instanzadresse hinterlegt die technische Betreuung.</p>
            <dl class="cadm-terms">
                <div><dt>Registrierte Instanz</dt><dd data-testid="oc-origin" v-text="originText"></dd></div>
                <div><dt>Anmeldung</dt><dd data-testid="oc-issuer" v-text="loginText"></dd></div>
                <div><dt>Client</dt><dd data-testid="oc-client" v-text="clientText"></dd></div>
            </dl>
            <template v-if="loadError">
                <p class="note warning" role="alert" data-testid="oc-load-error" v-text="loadError"></p>
                <div><button type="button" class="btn btn--ghost min-h-12" data-testid="oc-reload" :disabled="busy" @click="load">Erneut laden</button></div>
            </template>
            <form v-else id="oc-form" @submit.prevent="save">
                <label class="inline-label min-h-12 cursor-pointer" for="oc-enabled">
                    <input id="oc-enabled" type="checkbox" data-testid="oc-enabled" :checked="draft" :disabled="busy || !loaded" @change="edit">
                    OpenCloud in Ploudrli anbieten
                </label>
            </form>
        </div>
        <footer v-if="!loadError" class="cadm-card__foot">
            <div class="cadm-card__actions">
                <button type="submit" form="oc-form" class="btn btn--lg min-h-12" :class="leads ? 'btn--primary primary' : 'btn--ghost'" data-testid="oc-save" :disabled="busy || !dirty">Einstellung übernehmen</button>
                <button type="button" class="btn btn--ghost btn--lg min-h-12" data-testid="oc-discard" :disabled="busy || !dirty" @click="discard">Änderungen verwerfen</button>
            </div>
            <p v-if="message" class="note" role="status" data-testid="oc-message" v-text="message"></p>
        </footer>
    </section>
</section>`,
};
