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
        const message = ref('');
        const statusText = computed(() => (loaded.value ? statusLabel(view.value) : 'Wird geladen …'));
        const originText = computed(() => displayValue(view.value && view.value.origin));
        const loginText = computed(() => issuerLabel(view.value));
        const clientText = computed(() => displayValue(view.value && view.value.client_id));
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
            loadError.value = '';
            try {
                const res = await client.request(PATH);
                if (res.outcome === 'cancelled') return;
                if (res.outcome !== 'ok' || !res.data || typeof res.data.enabled !== 'boolean') {
                    loadError.value = res.status === 401 || res.status === 403
                        ? 'Sie haben keinen Zugriff auf diese Einstellung.'
                        : 'Die Einstellung konnte nicht geladen werden.';
                    return;
                }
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
            loaded, busy, draft, dirty, leads, loadError, message, statusText, originText, loginText, clientText, edit, save, load,
        };
    },
    template: `
<section class="v8-page" aria-labelledby="oc-title" data-testid="clinic-other-services">
    <header class="pagehead"><div>
        <p class="subline">Administration</p>
        <h1 id="oc-title">Andere Dienste</h1>
    </div></header>
    <section class="panel" aria-labelledby="oc-opencloud-title">
        <div class="panel-header">
            <h2 id="oc-opencloud-title">OpenCloud</h2>
            <p class="hint" role="status" data-testid="oc-status" v-text="statusText"></p>
        </div>
        <p class="subline" data-testid="oc-summary">Die Administration gibt den Dienst für Ploudrli frei. Jede Person verbindet danach ihr eigenes Konto. Die Instanzadresse hinterlegt die technische Betreuung.</p>
        <dl>
            <div><dt>Registrierte Instanz</dt><dd data-testid="oc-origin" v-text="originText"></dd></div>
            <div><dt>Anmeldung</dt><dd data-testid="oc-issuer" v-text="loginText"></dd></div>
            <div><dt>Client</dt><dd data-testid="oc-client" v-text="clientText"></dd></div>
        </dl>
        <p v-if="loadError" class="note warning" role="alert" data-testid="oc-load-error" v-text="loadError"></p>
        <form v-else @submit.prevent="save">
            <div class="field">
                <label class="min-h-12" for="oc-enabled">
                    <input id="oc-enabled" type="checkbox" data-testid="oc-enabled" :checked="draft" :disabled="busy || !loaded" @change="edit">
                    OpenCloud in Ploudrli anbieten
                </label>
            </div>
            <div class="actions">
                <button type="submit" class="btn btn--lg min-h-12" :class="leads ? 'btn--primary primary' : 'btn--ghost'" data-testid="oc-save" :disabled="busy || !dirty">Einstellung übernehmen</button>
                <p v-if="message" class="note" role="status" data-testid="oc-message" v-text="message"></p>
            </div>
        </form>
    </section>
</section>`,
};
