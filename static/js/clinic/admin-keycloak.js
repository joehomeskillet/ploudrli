import { useAdminListSearch } from './admin-list.js';
import { createClinicApiClient } from './api-client.js';

export const PATH = '/admin/keycloak';
export const API_PATH = '/api/clinic/v1/admin/keycloak';

// Gleiches Fensterereignis wie in admin-other-services.js: eine Hauptaktion auf «Andere Dienste».
const SECTION_EVENT = 'clinic-admin-section-dirty';

export const DIRECTORY_STATUS_LABEL = {
    ok: 'Verzeichnis lesbar',
    unavailable: 'Verzeichnis nicht erreichbar',
    unconfigured: 'Verzeichnis nicht konfiguriert',
    forbidden: 'Kein Lesezugriff auf das Verzeichnis',
};

export const KIND_LABEL = {
    author: 'Autorengruppe',
    staff: 'Sekretariat',
    lead: 'Sekretariatsleitung',
    group: 'Ploudrli-Gruppe',
};

const DIRECTORY_WARNING = {
    unavailable: 'Das Verzeichnis ist nicht erreichbar. Ändern und Speichern sind gesperrt. Die Liste kann unvollständig sein. Im Verzeichnis wurde nichts geändert.',
    unconfigured: 'Das Verzeichnis ist nicht konfiguriert. Es werden keine AD-Gruppen angezeigt.',
    forbidden: 'Das Verzeichnis darf nicht gelesen werden. Es werden keine AD-Gruppen angezeigt.',
};

const SAVED = 'Die Zuordnungen sind gespeichert.';
const RELOADED = 'Der gespeicherte Stand ist neu geladen. Nicht gespeicherte Zuordnungen sind verworfen.';
const CONFLICT_409 = 'Jemand hat die Zuordnungen inzwischen geändert (Konflikt 409). Laden Sie den Stand neu. Ungespeicherte Zuordnungen bleiben sichtbar, bis Sie neu laden.';
const CONFLICT = 'Der Stand ist veraltet. Laden Sie neu, bevor Sie speichern. Ungespeicherte Zuordnungen bleiben sichtbar.';
const ABORTED_SAVE = 'Die Anfrage wurde abgebrochen. Ob gespeichert wurde, ist offen. Laden Sie den Stand neu. Das Laden schreibt nichts.';
const ABORTED_LOAD = 'Das Laden wurde abgebrochen.';
const ABORTED_RELOAD = 'Das Laden wurde abgebrochen. Der bisherige Stand bleibt sichtbar.';
const OUTAGE_SAVE = 'Keycloak oder das Verzeichnis ist nicht erreichbar. Ob gespeichert wurde, ist offen. Laden Sie den Stand neu. Das Laden schreibt nichts.';
const OUTAGE_LOAD = 'Keycloak oder das Verzeichnis ist nicht erreichbar. Die Gruppen konnten nicht geladen werden.';
const DENIED = 'Sie haben keinen Zugriff auf Keycloak und die AD-Gruppen.';
const REJECTED = 'Die Zuordnung wurde abgelehnt. Es gelten nur bekannte Gruppen und Ziele.';
const LOAD_FAILED = 'Die Zuordnungen konnten nicht geladen werden.';
const SAVE_FAILED = 'Die Zuordnungen konnten nicht gespeichert werden. Bitte später erneut versuchen.';

export function displayValue(value) {
    return typeof value === 'string' && value ? value : 'Nicht konfiguriert';
}

export function directoryStatusLabel(view) {
    const status = view && view.directory_status;
    if (typeof status === 'string' && Object.prototype.hasOwnProperty.call(DIRECTORY_STATUS_LABEL, status)) {
        return DIRECTORY_STATUS_LABEL[status];
    }
    return 'Verzeichnisstatus unbekannt';
}

export function kindLabel(kind) {
    if (typeof kind === 'string' && Object.prototype.hasOwnProperty.call(KIND_LABEL, kind)) return KIND_LABEL[kind];
    return 'Ziel';
}

export function issuerLabel(view) {
    const issuer = view && view.issuer;
    return typeof issuer === 'string' && issuer ? 'Keycloak · ' + issuer : 'Nicht konfiguriert';
}

function isId(value) {
    if (typeof value !== 'string' || value.length < 1 || value.length > 512) return false;
    for (const char of value) {
        const code = char.codePointAt(0);
        if (code < 0x20 || code === 0x7f) return false;
    }
    return true;
}

function validRevision(value) {
    if (typeof value === 'number') return Number.isFinite(value);
    return typeof value === 'string' && isId(value) && value.length <= 128;
}

export function normaliseMappings(rows) {
    if (!Array.isArray(rows)) return null;
    const seen = new Set();
    const out = [];
    for (const row of rows) {
        if (!row || typeof row !== 'object' || !isId(row.group_id) || !isId(row.target_id)) return null;
        const key = row.group_id + '\0' + row.target_id;
        if (seen.has(key)) continue;
        seen.add(key);
        out.push({ group_id: row.group_id, target_id: row.target_id });
    }
    return out;
}

export function putBody(revision, mappings) {
    const rows = normaliseMappings(mappings);
    if (!validRevision(revision) || !rows) return null;
    return { revision, mappings: rows };
}

export function isKeycloakView(data) {
    return Boolean(data && typeof data === 'object' && !Array.isArray(data)
        && Array.isArray(data.groups) && Array.isArray(data.targets) && Array.isArray(data.mappings)
        && validRevision(data.revision) && normaliseMappings(data.mappings));
}

function denied(res) {
    return Boolean(res && (res.status === 401 || res.status === 403 || res.outcome === 'permission'));
}

function isConflict(res) {
    return Boolean(res && (res.status === 409 || res.status === 412 || res.outcome === 'conflict'));
}

function loadFailure(res) {
    if (!res || res.outcome === 'cancelled') return ABORTED_LOAD;
    if (denied(res)) return DENIED;
    if (res.outcome === 'network' || res.status === 503 || res.status === 504) return OUTAGE_LOAD;
    return LOAD_FAILED;
}

function lostSave(res) {
    if (!res || res.outcome === 'cancelled' || res.outcome === 'network') return true;
    return typeof res.status === 'number' && res.status >= 500;
}

function saveFailure(res) {
    if (!res || res.outcome === 'cancelled') return ABORTED_SAVE;
    if (isConflict(res)) return res.status === 409 ? CONFLICT_409 : CONFLICT;
    if (denied(res)) return DENIED;
    if (res.outcome === 'validation' || res.status === 400 || res.status === 422) return REJECTED;
    if (res.outcome === 'network' || (typeof res.status === 'number' && res.status >= 500)) return OUTAGE_SAVE;
    return SAVE_FAILED;
}

function groupName(group) {
    if (group && typeof group.name === 'string' && group.name) return group.name;
    if (group && isId(group.id)) return group.id;
    return 'Unbenannte Gruppe';
}

function groupPath(group) {
    return group && typeof group.path === 'string' && group.path ? group.path : 'Kein Pfad gemeldet';
}

function sameMappings(left, right) {
    if (left.length !== right.length) return false;
    const keys = (rows) => rows.map((row) => row.group_id + '\0' + row.target_id).sort();
    const a = keys(left);
    const b = keys(right);
    return a.every((key, index) => key === b[index]);
}

export const KeycloakAdmin = {
    name: 'KeycloakAdmin',
    props: { client: { type: Object, default: null } },
    setup(props) {
        const { ref, computed, onMounted, onBeforeUnmount } = globalThis.Vue;
        const ownsClient = !props.client;
        const client = props.client || createClinicApiClient();
        const loaded = ref(false);
        const busy = ref(false);
        const view = ref(null);
        const draft = ref([]);
        const baseline = ref([]);
        const groupId = ref('');
        const targetId = ref('');
        const loadError = ref('');
        const message = ref('');
        const messageAlert = ref(false);
        const conflict = ref(false);
        const uncertain = ref(false);
        const dirty = computed(() => loaded.value && !sameMappings(draft.value, baseline.value));
        const yielded = ref(false);
        const leads = computed(() => dirty.value && !yielded.value);
        const onSection = (event) => { if (event.detail.section !== 'keycloak') yielded.value = event.detail.dirty; };
        function announce() {
            yielded.value = false;
            globalThis.dispatchEvent?.(new CustomEvent(SECTION_EVENT, { detail: { section: 'keycloak', dirty: dirty.value } }));
        }
        globalThis.addEventListener?.(SECTION_EVENT, onSection);
        const directoryClosed = computed(() => loaded.value && view.value && view.value.directory_status === 'unavailable');
        const writeLocked = computed(() => busy.value || !loaded.value || directoryClosed.value || conflict.value);
        const showReload = computed(() => Boolean(loadError.value || conflict.value || uncertain.value || directoryClosed.value));
        const unread = computed(() => (loadError.value ? 'Nicht geladen' : 'Wird geladen …'));
        // A refused read (401/403) is «Kein Zugriff», not an unknown state (AWP-07 M-02).
        const unknown = computed(() => (loadError.value === DENIED ? 'Kein Zugriff' : (loadError.value ? 'Status unbekannt' : 'Wird geladen …')));
        const issuerText = computed(() => (loaded.value ? issuerLabel(view.value) : unknown.value));
        const clientText = computed(() => (loaded.value ? displayValue(view.value && view.value.client_id) : unread.value));
        const admissionText = computed(() => (loaded.value ? displayValue(view.value && view.value.admission_group) : unread.value));
        const directoryText = computed(() => (loaded.value ? directoryStatusLabel(view.value) : unknown.value));
        const directoryWarning = computed(() => {
            const status = view.value && view.value.directory_status;
            return (loaded.value && DIRECTORY_WARNING[status]) || '';
        });
        const groups = computed(() => (Array.isArray(view.value && view.value.groups) ? view.value.groups : [])
            .filter((group) => group && isId(group.id))
            .map((group) => ({ id: group.id, name: groupName(group), path: groupPath(group) })));
        const catalog = computed(() => (Array.isArray(view.value && view.value.targets) ? view.value.targets : [])
            .filter((target) => target && isId(target.id))
            .map((target) => {
                const label = typeof target.label === 'string' && target.label ? target.label : target.id;
                const known = typeof target.kind === 'string' && Object.prototype.hasOwnProperty.call(KIND_LABEL, target.kind);
                const art = known ? KIND_LABEL[target.kind] : 'Ziel';
                return { id: target.id, label, art, known, option: label + ' · ' + art };
            }));
        const targets = computed(() => catalog.value.filter((target) => target.known));
        const { query: groupQuery, matches: groupMatches } = useAdminListSearch(globalThis.Vue);
        // Die Suche grenzt nur die Anzeige der Gruppenliste ein; Auswahl und Zuordnungen bleiben vollständig.
        const shownGroups = computed(() => groups.value.filter((group) => groupMatches(group.name, group.path)));
        const resetGroupSearch = () => { groupQuery.value = ''; };
        const rows = computed(() => draft.value.map((row) => {
            const group = groups.value.find((item) => item.id === row.group_id);
            const target = catalog.value.find((item) => item.id === row.target_id);
            const groupLabel = group ? group.name : 'Unbekannte Gruppe';
            const targetLabel = target ? target.label : 'Unbekanntes Ziel';
            return {
                key: row.group_id + '\0' + row.target_id,
                group_id: row.group_id,
                target_id: row.target_id,
                groupName: groupLabel,
                targetLabel,
                kindLabel: target ? target.art : 'Ziel',
                removeLabel: 'Zuordnung entfernen: ' + groupLabel + ' und ' + targetLabel,
            };
        }));

        function applyView(data) {
            const mappings = normaliseMappings(data.mappings).map((row) => ({ ...row }));
            view.value = data;
            baseline.value = mappings;
            draft.value = mappings.map((row) => ({ ...row }));
            loaded.value = true;
            loadError.value = '';
            conflict.value = false;
            uncertain.value = false;
            announce();
        }

        function note(text, alert) {
            message.value = text;
            messageAlert.value = alert;
        }

        async function load(reason) {
            busy.value = true;
            loadError.value = '';
            try {
                const res = await client.request(PATH);
                if (!res || res.outcome === 'cancelled') {
                    if (loaded.value) note(ABORTED_RELOAD, true);
                    else loadError.value = ABORTED_LOAD;
                    return;
                }
                if (res.outcome !== 'ok' || !isKeycloakView(res.data)) {
                    const text = loadFailure(res);
                    if (loaded.value) {
                        note(text.includes('bisherige Stand') ? text : text + ' Der bisherige Stand bleibt sichtbar und ist möglicherweise veraltet.', true);
                    } else loadError.value = text;
                    return;
                }
                applyView(res.data);
                note(reason === 'reload' ? RELOADED : '', false);
            } finally {
                busy.value = false;
            }
        }

        function reload() {
            return load('reload');
        }

        function chooseGroup(event) {
            groupId.value = event && event.target ? String(event.target.value || '') : '';
        }

        function chooseTarget(event) {
            targetId.value = event && event.target ? String(event.target.value || '') : '';
        }

        function addMapping() {
            if (writeLocked.value) return;
            const knownGroup = groups.value.some((group) => group.id === groupId.value);
            const knownTarget = targets.value.some((target) => target.id === targetId.value);
            if (!knownGroup || !knownTarget) {
                note('Wählen Sie eine AD-Gruppe und ein Ziel.', true);
                return;
            }
            const next = { group_id: groupId.value, target_id: targetId.value };
            if (draft.value.some((row) => row.group_id === next.group_id && row.target_id === next.target_id)) {
                note('Diese Zuordnung ist bereits vorhanden.', true);
                return;
            }
            draft.value = [...draft.value, next];
            announce();
            note('', false);
        }

        function removeMapping(id, target) {
            if (writeLocked.value) return;
            draft.value = draft.value.filter((row) => !(row.group_id === id && row.target_id === target));
            announce();
            note('', false);
        }

        function discard() {
            if (busy.value || !dirty.value || uncertain.value) return;
            draft.value = baseline.value.map((row) => ({ ...row }));
            announce();
            note('', false);
        }

        async function save() {
            if (writeLocked.value || !dirty.value) return;
            const body = putBody(view.value && view.value.revision, draft.value);
            if (!body) {
                note('Die Zuordnung ist unvollständig und wurde nicht gesendet.', true);
                return;
            }
            busy.value = true;
            note('', false);
            try {
                const res = await client.request(PATH, { method: 'PUT', body });
                if (lostSave(res)) {
                    uncertain.value = true;
                    note(saveFailure(res), true);
                    return;
                }
                if (res.outcome !== 'ok' || !isKeycloakView(res.data)) {
                    uncertain.value = false;
                    conflict.value = isConflict(res);
                    note(saveFailure(res), true);
                    return;
                }
                applyView(res.data);
                note(SAVED, false);
            } finally {
                busy.value = false;
            }
        }

        onMounted(() => { load(); });
        onBeforeUnmount(() => {
            globalThis.removeEventListener?.(SECTION_EVENT, onSection);
            if (ownsClient) client.switchContext({ accountId: 'leave' });
        });
        return {
            loaded, busy, dirty, leads, loadError, message, messageAlert, conflict, uncertain, writeLocked, showReload,
            issuerText, clientText, admissionText, directoryText, directoryWarning,
            groups, shownGroups, groupQuery, resetGroupSearch, targets, rows, groupId, targetId,
            chooseGroup, chooseTarget, addMapping, removeMapping, discard, save, load, reload,
        };
    },
    template: `
<section class="v8-page mt-8" aria-labelledby="kc-title" data-testid="clinic-keycloak-admin">
    <h2 id="kc-title" class="cadm-subtitle mb-3">Keycloak und AD-Gruppen</h2>
    <div class="cadm-card-stack">
    <section class="cadm-card cadm-card--zones" aria-labelledby="kc-read-title">
        <header class="cadm-card__head">
            <h2 id="kc-read-title" class="cadm-card__title">Anmeldung und Verzeichnis</h2>
            <p class="tag" role="status" data-testid="kc-directory" v-text="directoryText"></p>
        </header>
        <div class="cadm-card__body">
            <p class="subline" data-testid="kc-summary">Keycloak meldet die Anmeldung. AD-Gruppen sind nur lesbar. Zuordnungen speichern Sie ausdrücklich. Passwörter und API-Tokens werden weder angezeigt noch gesendet.</p>
            <dl class="cadm-terms">
                <div><dt>Anmeldung</dt><dd data-testid="kc-issuer" v-text="issuerText"></dd></div>
                <div><dt>Client</dt><dd data-testid="kc-client" v-text="clientText"></dd></div>
                <div><dt>Zugangsgruppe</dt><dd data-testid="kc-admission" v-text="admissionText"></dd></div>
            </dl>
            <div data-testid="kc-meaning">
                <h3>AP-Ploudrli</h3>
                <p data-testid="kc-meaning-ap">AP-Ploudrli ist die Zugangsgruppe für Ploudrli. Wer nicht Mitglied ist, nutzt Ploudrli nicht. Die Gruppe vergibt keine Fachrolle, keine Administratorrolle und keine Dateirechte. Was eine Person in Ploudrli tun darf, bestimmt die zugeordnete Ploudrli-Rolle oder Ploudrli-Gruppe. Die angezeigte Zugangsgruppe ist diese lokale Schwelle.</p>
                <h3>OpenCloud-Dateirechte</h3>
                <p data-testid="kc-meaning-file">Nur OpenCloud vergibt Datei- und Ordnerrechte. Zuordnungen in Ploudrli gelten bei der verifizierten AD-Anmeldung.</p>
            </div>
            <p v-if="loadError" class="note warning" role="alert" data-testid="kc-load-error" v-text="loadError"></p>
            <p v-if="directoryWarning" class="note warning" role="status" data-testid="kc-directory-warning" v-text="directoryWarning"></p>
        </div>
    </section>
    <section class="cadm-card cadm-card--zones" aria-labelledby="kc-groups-title">
        <header class="cadm-card__head">
            <h2 id="kc-groups-title" class="cadm-card__title">Lesbare AD-Gruppen</h2>
            <div v-if="groups.length" class="cadm-card__search">
                <input type="search" class="field min-h-12" data-testid="kc-group-search" aria-label="AD-Gruppe suchen" placeholder="Gruppe suchen" autocomplete="off" v-model="groupQuery">
            </div>
        </header>
        <div class="cadm-card__body cadm-card__body--flush">
            <div class="table-wrap" v-if="shownGroups.length">
                <table data-testid="kc-groups">
                    <thead><tr><th scope="col">Gruppe</th><th scope="col">Pfad</th></tr></thead>
                    <tbody>
                        <tr v-for="group in shownGroups" :key="group.id">
                            <td class="wrap" v-text="group.name"></td>
                            <td class="wrap" v-text="group.path"></td>
                        </tr>
                    </tbody>
                </table>
            </div>
            <div v-else-if="groups.length" class="cadm-list-state cadm-list-state--block" data-list-state="no-match">
                <i class="cadm-list-state__icon" data-clinic-icon="no-match" aria-hidden="true"></i>
                <p class="cadm-list-state__title">Keine passende Gruppe</p>
                <p role="status">Ändern Sie den Suchbegriff.</p>
                <button type="button" class="btn btn--ghost min-h-12" @click="resetGroupSearch">Suche zurücksetzen</button>
            </div>
            <div v-else-if="loaded" class="cadm-list-state cadm-list-state--block" data-list-state="empty">
                <i class="cadm-list-state__icon" data-clinic-icon="empty" aria-hidden="true"></i>
                <p class="cadm-list-state__title" data-testid="kc-groups-empty">Keine AD-Gruppen gemeldet.</p>
                <p>Ohne Gruppen aus dem Verzeichnis lässt sich nichts zuordnen.</p>
            </div>
            <p v-else class="hint" v-text="directoryText"></p>
        </div>
        <footer v-if="groups.length" class="cadm-card__foot">
            <p data-testid="kc-groups-count" v-text="shownGroups.length === groups.length ? groups.length + (groups.length === 1 ? ' Gruppe' : ' Gruppen') : shownGroups.length + ' von ' + groups.length + ' Gruppen'"></p>
        </footer>
    </section>
    <section class="cadm-card cadm-card--zones" aria-labelledby="kc-mappings-title">
        <header class="cadm-card__head">
            <h2 id="kc-mappings-title" class="cadm-card__title">Zuordnungen</h2>
        </header>
        <div class="cadm-card__body cadm-card__body--flush">
            <div v-if="loaded && !rows.length" class="cadm-list-state cadm-list-state--block" data-list-state="empty">
                <i class="cadm-list-state__icon" data-clinic-icon="empty" aria-hidden="true"></i>
                <p class="cadm-list-state__title" data-testid="kc-mappings-empty">Noch keine Zuordnung.</p>
                <p>Wählen Sie darunter eine AD-Gruppe und ein Ziel.</p>
            </div>
            <div class="table-wrap" v-if="rows.length">
                <table data-testid="kc-mappings">
                    <thead><tr><th scope="col">AD-Gruppe</th><th scope="col">Ziel</th><th scope="col">Art</th><th scope="col">Aktion</th></tr></thead>
                    <tbody>
                        <tr v-for="row in rows" :key="row.key">
                            <td class="wrap" v-text="row.groupName"></td>
                            <td class="wrap" v-text="row.targetLabel"></td>
                            <td><span class="tag" v-text="row.kindLabel"></span></td>
                            <td><button type="button" class="btn btn--ghost btn--lg min-h-12" :disabled="writeLocked" :aria-label="row.removeLabel" @click="removeMapping(row.group_id, row.target_id)">Zuordnung entfernen</button></td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </div>
        <div class="cadm-card__body">
            <form @submit.prevent="addMapping">
                <div class="cadm-form cadm-form--fields">
                    <div class="cadm-field">
                        <label for="kc-group">AD-Gruppe</label>
                        <select id="kc-group" class="field min-h-12" data-testid="kc-group" :value="groupId" :disabled="writeLocked" @change="chooseGroup">
                            <option value="">Gruppe wählen</option>
                            <option v-for="group in groups" :key="group.id" :value="group.id" v-text="group.name"></option>
                        </select>
                    </div>
                    <div class="cadm-field">
                        <label for="kc-target">Ploudrli-Ziel</label>
                        <select id="kc-target" class="field min-h-12" data-testid="kc-target" :value="targetId" :disabled="writeLocked" @change="chooseTarget">
                            <option value="">Ziel wählen</option>
                            <option v-for="target in targets" :key="target.id" :value="target.id" v-text="target.option"></option>
                        </select>
                    </div>
                </div>
                <div class="mt-3"><button type="submit" class="btn btn--ghost btn--lg min-h-12" data-testid="kc-add" :disabled="writeLocked || !groupId || !targetId">Zuordnung hinzufügen</button></div>
            </form>
        </div>
        <footer class="cadm-card__foot">
            <div class="cadm-card__actions">
                <button v-if="leads" type="button" class="btn btn--primary btn--lg min-h-12" :class="{ primary: true }" data-testid="kc-save" :disabled="writeLocked || !dirty" @click="save">Zuordnungen speichern</button>
                <button v-else type="button" class="btn btn--ghost btn--lg min-h-12" data-testid="kc-save" :disabled="writeLocked || !dirty" @click="save">Zuordnungen speichern</button>
                <button type="button" class="btn btn--ghost btn--lg min-h-12" data-testid="kc-discard" :disabled="busy || !dirty || uncertain" @click="discard">Änderungen verwerfen</button>
                <button v-if="showReload" type="button" class="btn btn--ghost btn--lg min-h-12" data-testid="kc-reload" :disabled="busy" @click="reload">Stand neu laden</button>
            </div>
            <p v-if="message" class="note" :class="{ warning: messageAlert }" :role="messageAlert ? 'alert' : 'status'" data-testid="kc-message" v-text="message"></p>
            <p v-else data-testid="kc-mappings-count" v-text="rows.length + (rows.length === 1 ? ' Zuordnung' : ' Zuordnungen')"></p>
        </footer>
    </section>
    </div>
</section>`,
};

export default KeycloakAdmin;
