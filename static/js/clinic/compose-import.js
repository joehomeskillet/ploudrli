/**
 * Composed import view (V8 P09): import list with status per item, device
 * inventory reported by the import agent, and the clarification list
 * (Klärliste) for admins and pool leads only (owner decision W13).
 *
 * No UI module for the import list, the device inventory or the clarification
 * list existed before this package, so this file is the thin view over the
 * shared api-client.js; colours come from tokens.js. Server state is
 * authoritative: this view only hides what the actor may not see, the server
 * still decides. Nothing is written to browser storage; clinical data stays in
 * memory. Patients are not shown at all (W16): rows carry file names, source
 * references, status and author ids only.
 *
 * Contract for the mount package:
 *   ImportView                 Vue options object, props client, currentUser, vue (optional)
 *   registerImportView(app)    app.component('clinic-import-view', ImportView)
 *
 * Endpoints are relative to /api/clinic/v1 (see ENDPOINTS).
 * The agent HTTP routes belong to package v8-13.
 */

import { AdminListState, useAdminFormDialog, useAdminListSearch } from './admin-list.js';
import { AdminPageHeader } from './admin-shell.js';
import { surfaceFor } from './tokens.js';
import { ImportSourceRouting } from './import-source-routing.js';

import { formatMoment } from './compose-archive.js';

export const COMPOSE_IMPORT_VERSION = 1;

/** Byte count as "182 KB" / "18.4 MB"; anything that is not a number is shown as received. */
export function formatSize(value) {
    const n = Number(value);
    if (value === null || value === undefined || value === '' || !Number.isFinite(n) || n < 0) return value === null || value === undefined || value === '' ? '–' : String(value);
    if (n < 1024) return n + ' B';
    if (n < 1024 * 1024) return Math.round(n / 1024) + ' KB';
    return (n / (1024 * 1024)).toFixed(1) + ' MB';
}

/** UTC instant as "dd.mm.yyyy hh:mm" in Europe/Zurich; missing or unparsable input is shown as received. */
export function formatWhen(value) {
    if (value === null || value === undefined || value === '') return '–';
    return formatMoment(value) || String(value);
}

/**
 * Root classes of every V8 operations page. The element rules of static/css/clinic-v8.css sit in :where()
 * and load before tailwind.css, so the Tailwind base reset wins over them (headings, buttons) and the shell's
 * .primary (burgundy, 11px) wins over the page button. These variants restore the prototype values at the
 * view root; they can go once the stylesheet outranks the reset.
 */
export const V8_PAGE = 'v8-page text-sm [&_.stack]:grid-cols-[minmax(0,1fr)] [&_.field]:border-0 [&_.field]:bg-transparent [&_.field]:rounded-none [&_.field]:p-0 [&_h1]:text-[30px] [&_h1]:leading-[1.2] [&_h1]:font-bold [&_h1]:tracking-[-0.8px] [&_h1]:mb-[9px] [&_h2]:text-base [&_h2]:leading-[1.35] [&_h2]:font-bold [&_h2]:tracking-[-0.2px] [&_h2]:mb-[14px] [&_h3]:text-sm [&_h3]:font-bold [&_h3]:mb-[10px] [&_button]:text-sm [&_button]:font-semibold [&_button]:px-[13px] [&_button]:py-[9px] [&_p]:mb-3 [&_.subline]:mb-0 [&_.subline]:text-[var(--muted)] [&_.panel_.empty]:min-h-0 [&_.panel_.empty]:block [&_.primary]:bg-[var(--ink)] [&_.primary]:border-[var(--ink)] [&_.primary]:text-white [&_.primary]:text-sm [&_.primary]:font-semibold [&_.primary]:px-[13px] [&_.primary]:py-[9px] [&_.small]:text-xs [&_.small]:px-[9px] [&_.small]:py-[5px]';

export const ENDPOINTS = Object.freeze({
    intents: '/imports/intents',
    inventory: '/imports/inventory',
    deviceSend: '/imports/device-send',
    firmware: '/imports/firmware',
    devices: '/imports/devices',
    agents: '/admin/agents',
    agent: (id) => '/admin/agents/' + encodeURIComponent(id),
    unassigned: '/imports/unassigned',
    candidates: (id) => '/imports/unassigned/' + encodeURIComponent(id) + '/candidates',
    assign: (id) => '/imports/unassigned/' + encodeURIComponent(id) + '/assign',
    suggestion: (id) => '/imports/unassigned/' + encodeURIComponent(id) + '/suggestion',
    retry: (id) => '/imports/intents/' + encodeURIComponent(id) + '/retry',
    cleanup: '/imports/source-cleanup',
});

// Keep the action column readable on narrow screens, even with long source IDs or error codes.

export const TEXT = Object.freeze({
    title: 'Import',
    colSource: 'Quelle',
    colFiles: 'Dateien',
    colStatus: 'Status',
    colCreated: 'Erstellt',
    colFile: 'Datei',
    colAction: 'Aktion',
    refresh: 'Aktualisieren',
    loading: 'Laden …',
    list: 'Importaufträge',
    listEmpty: 'Keine Importaufträge vorhanden.',
    listFailed: 'Die Importaufträge konnten nicht geladen werden.',
    inventory: 'Dateien auf Geräten',
    inventoryEmpty: 'Es wurden keine Gerätedateien gemeldet.',
    inventoryFailed: 'Die Gerätedateien konnten nicht geladen werden.',
    instructionUnsupported: 'Separate Instruktionen (gesprochene Anweisungen neben dem Diktat): nicht unterstützt. Ploudrli übernimmt sie nicht. Geben Sie Anweisungen bitte auf anderem Weg weiter.',
    eolRevokedHint: 'Das Aufnahmeende wurde wieder entfernt. Die Datei wird nicht mehr automatisch übernommen.',
    followUp: 'Geänderte Datei. Es gibt ein früheres Diktat vom',
    openPredecessor: 'Früheres Diktat öffnen',
    sendQueued: 'Zur Übernahme vorgemerkt.',
    sendFailed: 'Vormerkung nicht bestätigt. Sie können es erneut versuchen.',
    firmware: 'Gerätesoftware',
    firmwareBlocked: 'Die Gerätesoftware kann hier nicht aktualisiert werden.',
    firmwareOlderHint: 'Gerätesoftware ist älter als die Vorgabe. Bitte der IT melden – die Aktualisierung über Ploudrli folgt, sobald sie freigegeben ist.',
    firmwareDevices: 'Zu den Diktiergeräten',
    firmwareFailed: 'Die Angaben zur Gerätesoftware konnten nicht geladen werden.',
    firmwareCatalog: 'Vorgesehene Versionen',
    firmwareCatalogEmpty: 'Keine Versionen hinterlegt.',
    firmwareReports: 'Gemeldete Versionen',
    firmwareReportsEmpty: 'Keine Versionen gemeldet.',
    deviceType: 'Gerätetyp',
    catalogVersion: 'Vorgesehen',
    reportedVersion: 'Gemeldet',
    firmwareVersions: 'Versionen',
    firmwareComparison: 'Vergleich',
    notReported: 'Keine Angabe',
    noCatalogVersion: 'Nicht hinterlegt',
    devicesEmpty: 'Noch keine Gerätemeldung vorhanden. Ohne Meldung ist keine Geräteerkennung sichtbar.',
    clarification: 'Klärliste',
    clarificationEmpty: 'Keine Dateien in Klärung.',
    clarificationFailed: 'Die Klärliste konnte nicht geladen werden.',
    assign: 'Zuweisen',
    closePicker: 'Schliessen',
    confirm: 'Zuweisung bestätigen',
    cancel: 'Abbrechen',
    retry: 'Erneut versuchen',
    denied: 'Keine Berechtigung für diese Aktion.',
    assigned: 'Die Datei wurde zugewiesen.',
    assignFailed: 'Die Zuweisung ist fehlgeschlagen.',
    retryFailed: 'Der Import konnte nicht wiederholt werden. Bitte versuchen Sie es erneut.',
    assignmentTarget: 'Person und Team',
    chooseTarget: 'Bitte auswählen',
    noTargets: 'Keine verfügbaren Zuordnungen',
    cleanup: 'Von Quelle löschen',
    cleanupTitle: 'Löschen von der Quelle bestätigen?',
    cleanupHint: 'Sie geben das Löschen auf dem Gerät frei. Die Kopie in Ploudrli bleibt erhalten.',
    cleanupConfirm: 'Löschen bestätigen',
    cleanupAccepted: 'Freigabe gespeichert. Auf dem Gerät wurde noch nichts gelöscht.',
    cleanupFailed: 'Die Bestätigung konnte nicht gespeichert werden. Bitte versuchen Sie es erneut.',
    cleanupChanged: 'Die Datei oder die Freigabe hat sich geändert. Bitte aktualisieren Sie die Liste.',
    candidatesFailed: 'Die verfügbaren Personen konnten nicht geladen werden. Schliessen Sie die Auswahl und versuchen Sie es erneut.',
    requestHint: 'Stimmhinweis anzeigen',
    hintLoading: 'Stimmhinweis wird gesucht …',
    hintNone: 'Kein Stimmhinweis verfügbar.',
    hintFound: 'Mögliche Person laut Stimme (bitte prüfen):',
    hintAmbiguous: 'Stimme nicht eindeutig. Mögliche Personen:',
});

// Intent states of import_centre.py plus FAILED for a delivery that did not complete.
export const STATUS = Object.freeze({
    OPEN: { label: 'Ausstehend', surface: 'pending' },
    FULFILLED: { label: 'Übernommen', surface: 'success' },
    EXPIRED: { label: 'Abgelaufen', surface: 'warning' },
    CANCELLED: { label: 'Abgebrochen', surface: 'normal' },
    FAILED: { label: 'Fehlgeschlagen', surface: 'error' },
});
// Tag modifier of the shared V8 stylesheet per status surface.
const TAG_CLASS = Object.freeze({ pending: 'wait', success: '', warning: 'wait', error: 'error', normal: 'neutral' });
const CAPABILITIES = Object.freeze({
    author_list: 'Autorenliste', pin_lock: 'PIN-Sperre',
    recording_encryption: 'Verschlüsselung', power_saving: 'Energiesparen',
});
const DEVICE_MODELS = ['Philips LFH9600', 'Philips LFH9620', 'Modell nicht gemeldet'];
function deviceModel({ device_id }) {
    // shortcut: only explicit model IDs resolve until reports include a model field.
    const match = /^(?:philips-?(?:lfh)?|lfh)(9600|9620)$/i.exec(device_id);
    return match ? `Philips LFH${match[1]}` : DEVICE_MODELS[2];
}
const DRIVER = new Map([['missing', 'Treiber fehlt'], ['available', 'Treiber verfügbar']]);
const CONTROL = '!min-h-12 !border-[color:var(--v8-text-2)]';
const AGENT_BUTTON = 'min-h-12 disabled:!cursor-not-allowed disabled:!bg-[var(--v8-s1)] disabled:!text-[var(--v8-text-2)]';

const RETRYABLE = new Set(['FAILED', 'EXPIRED']);
const FIRMWARE_COMPARISON = new Map([
    ['equal', { label: 'Gleich', surface: 'success' }],
    ['older', { label: 'Älter', surface: 'warning' }],
    ['newer', { label: 'Neuer', surface: 'normal' }],
]);
const FIRMWARE_UNKNOWN = { label: 'Unbekannt', surface: 'normal' };

export function statusView(status) {
    const known = STATUS[String(status || '').toUpperCase()];
    const entry = known || { label: status ? 'Unbekannt' : '–', surface: 'normal' };
    return badgeView(entry);
}

function firmwareStatusView(status) {
    return badgeView(FIRMWARE_COMPARISON.get(status) ?? FIRMWARE_UNKNOWN);
}

/** Devices whose reported software is older than the catalog version. One source counts once. */
export function countOlderDevices(reports) {
    if (!Array.isArray(reports)) return 0;
    const named = new Set();
    let unnamed = 0;
    for (const row of reports) {
        if (!row || row.comparison_status !== 'older') continue;
        const id = row.source_id;
        if (id == null || String(id).trim() === '') unnamed += 1;
        else named.add(String(id));
    }
    return named.size + unnamed;
}

export function olderDeviceLabel(count) {
    if (!count) return '';
    return count === 1 ? '1 Gerät betroffen.' : count + ' Geräte betroffen.';
}

export function completionView(source, revokedAt) {
    if (revokedAt) return badgeView({ label: 'Zurückgenommen', surface: 'warning' });
    if (source === 'philips_eol') return badgeView({ label: 'Bestätigt', surface: 'success' });
    const label = source === 'file_stability' ? 'Nicht bestätigt' : 'Unbekannt';
    return badgeView({ label, surface: 'normal' });
}

function badgeView({ label, surface }) {
    const s = surfaceFor(surface);
    return {
        label,
        tag: TAG_CLASS[surface] ?? 'neutral',
        style: { background: s.background, color: s.color, border: '1px solid ' + s.border },
    };
}

/** W13: only active admins and pool leads see the clarification list. */
export function mayClarify(user) {
    return isImportAdmin(user) || user?.isPoolLead === true;
}

function isImportAdmin(user) {
    return user?.role === 'admin' || user?.isAdmin === true || user?.is_admin === true;
}

const idOf = (user) => (user && user.id != null && String(user.id) !== '' ? String(user.id) : null);

let keyCounter = 0;
function defaultKey(prefix) {
    const c = typeof globalThis !== 'undefined' ? globalThis.crypto : null;
    if (c && typeof c.randomUUID === 'function') return prefix + '-' + c.randomUUID();
    keyCounter += 1;
    return prefix + '-' + Date.now().toString(36) + '-' + keyCounter;
}

const plain = (o) => o;
const rows = (res) => (res && res.data && Array.isArray(res.data.items) ? res.data.items : []);
const deviceForm = () => ({ title: '', priority: '', recipient: '', asr: 'keep' });
const canSendDevice = (item) => Boolean(item.agent_id && item.snapshot_id && Array.isArray(item.device_recipient_ids));
const keepOrSet = (value) => value === '' ? { op: 'keep' } : { op: 'set', value };
const DEVICE_ERRORS = new Map([
    ['CONFLICT', 'Datei wurde bereits angefordert.'],
    ['NOT_FOUND', 'Datei nicht mehr verfügbar.'],
    ['FORBIDDEN', 'Datei darf so nicht gesendet werden.'],
    ['INVALID', 'Vormerkung abgelehnt. Prüfen Sie Empfänger und Einstellungen.'],
]);

/**
 * Framework-free controller.
 * @param {{client: object, currentUser: object, makeState?: Function, newKey?: Function}} deps
 */
export function createImportController(deps) {
    const client = deps && deps.client;
    if (!client || typeof client.request !== 'function') throw new Error('client is required');
    const user = deps.currentUser || {};
    const userId = idOf(user);
    if (userId === null) throw new Error('currentUser.id is required');
    const makeState = deps.makeState || plain;
    const newKey = deps.newKey || defaultKey;
    const state = makeState({
        loading: false,
        devices: [], deviceCount: null, lastReport: null, devicesError: null, model: '',
        agents: [], agentsError: null, canManageAgents: user.is_admin === true,
        enrollmentOpen: false, enrollment: null, agentBusy: false, agentNotice: '', agentError: '',
        intents: [], intentsError: null,
        inventory: [], inventoryError: null, inventoryLoaded: false, instructionAudio: null,
        recipients: [], selectedSnapshots: [], deviceForm: deviceForm(), deviceResults: {},
        sending: false, deviceNotice: '',
        firmware: null, firmwareError: null,
        unassigned: [], unassignedError: null, clarificationDenied: false,
        canClarify: mayClarify(user), candidates: null, candidatesError: false, target: null, hint: null,
        pending: null, // delivery id awaiting confirmation
        busy: {}, // item id -> true while a write is in flight
        notice: null,
        cleanupTarget: null,
        cleanupNotice: null,
    });
    const keys = new Map(); // item id -> Idempotency-Key reused until the write succeeds
    let disposed = false;
    let pickerVersion = 0;
    const isAssigning = () => Boolean(state.busy['assign:' + state.pending]);
    client.switchContext({ accountId: userId, dictationId: null });

    const keyFor = (action, id) => {
        const k = action + ':' + id;
        if (!keys.has(k)) keys.set(k, newKey(action));
        return keys.get(k);
    };

    const selectedDevices = () => state.inventory.filter((item) => canSendDevice(item) &&
        state.selectedSnapshots.includes(item.snapshot_id));
    const sharedRecipients = () => {
        const selected = selectedDevices();
        return selected.length ? state.recipients.filter((person) =>
            selected.every((item) => item.device_recipient_ids.includes(person.id))) : [];
    };
    function reconcileRecipient() {
        if (!sharedRecipients().some((person) => person.id === state.deviceForm.recipient)) {
            state.deviceForm.recipient = '';
        }
    }

    function selectDevice(item, checked) {
        if (state.sending || !canSendDevice(item) || state.deviceResults[item.snapshot_id] === TEXT.sendQueued) return;
        const id = item.snapshot_id;
        state.selectedSnapshots = state.selectedSnapshots.filter((snapshotId) => snapshotId !== id);
        if (checked) state.selectedSnapshots.push(id);
        state.deviceNotice = '';
        reconcileRecipient();
    }

    async function loadIntents() {
        const res = await client.request(ENDPOINTS.intents);
        if (disposed) return res;
        if (res.outcome === 'ok') { state.intents = rows(res); state.intentsError = null; }
        else if (res.outcome === 'permission') { state.intents = []; state.intentsError = TEXT.denied; }
        else state.intentsError = state.intents.length
            ? TEXT.listFailed + ' Angezeigt ist der letzte geladene Stand; er ist möglicherweise veraltet.'
            : TEXT.listFailed;
        return res;
    }

    async function loadInventory() {
        const res = await client.request(ENDPOINTS.inventory);
        if (disposed) return res;
        if (res.outcome === 'ok') {
            state.inventory = rows(res); state.inventoryError = null; state.inventoryLoaded = true;
            state.recipients = Array.isArray(res.data?.recipients) ? res.data.recipients : [];
            state.instructionAudio = res.data?.instruction_audio ?? null;
            state.selectedSnapshots = selectedDevices().map((item) => item.snapshot_id);
            reconcileRecipient();
            state.canClarify = res.data?.can_clarify ?? mayClarify(user);
            if (!state.canClarify) {
                resetPicker();
                state.unassigned = [];
            }
        }
        else if (res.outcome === 'permission') { state.inventory = []; state.inventoryError = TEXT.denied; }
        else state.inventoryError = state.inventory.length
            ? TEXT.inventoryFailed + ' Angezeigt ist der letzte geladene Stand; er ist möglicherweise veraltet.'
            : TEXT.inventoryFailed;
        return res;
    }

    async function loadFirmware() {
        const res = await client.request(ENDPOINTS.firmware, { method: 'GET' });
        if (disposed) return;
        if (res.outcome === 'ok' && Array.isArray(res.data?.catalog) && Array.isArray(res.data?.items)) {
            state.firmware = { catalog: res.data.catalog, reports: res.data.items };
            state.firmwareError = null;
        } else if (res.outcome !== 'permission' && state.firmware) {
            state.firmwareError = TEXT.firmwareFailed + ' Angezeigt ist der letzte geladene Stand; er ist möglicherweise veraltet.';
        } else {
            state.firmware = null;
            state.firmwareError = res.outcome === 'permission' ? TEXT.denied : TEXT.firmwareFailed;
        }
    }

    async function loadDevices() {
        const res = await client.request(ENDPOINTS.devices);
        if (disposed) return;
        const ok = res.outcome === 'ok';
        state.devices = ok ? rows(res) : [];
        state.deviceCount = ok ? res.data?.device_count ?? null : null;
        state.lastReport = ok ? res.data?.last_report_at ?? null : null;
        state.devicesError = ok ? null : res.outcome === 'permission' ? TEXT.denied : 'Die Gerätemeldungen konnten nicht geladen werden.';
    }

    async function loadAgents() {
        if (!state.canManageAgents) return;
        const res = await client.request(ENDPOINTS.agents);
        if (disposed) return;
        if (res.outcome === 'permission') { revokeAgentAccess(); return; }
        if (res.outcome === 'ok') { state.agents = rows(res); state.agentsError = null; return; }
        state.agentsError = state.agents.length
            ? 'Die Importstationen konnten nicht geladen werden. Angezeigt ist der letzte Stand; er ist möglicherweise veraltet.'
            : 'Die Importstationen konnten nicht geladen werden.';
    }

    function revokeAgentAccess() {
        Object.assign(state, { canManageAgents: false, agents: [], enrollment: null, agentsError: TEXT.denied });
    }

    const agentReport = (id) => state.devices.reduce((latest, row) =>
        row.agent_id === id && row.last_report_at > (latest || '') ? row.last_report_at : latest, null);

    async function changeAgent(path, method, body) {
        if (disposed || !state.canManageAgents || state.agentBusy || state.loading || state.enrollment) return;
        const registering = method === 'POST';
        state.agentBusy = true;
        state.agentNotice = '';
        state.agentError = '';
        try {
            const res = await client.request(path, { method, body });
            if (disposed || !state.canManageAgents) return;
            if (res.outcome === 'permission') { revokeAgentAccess(); return; }
            if (res.outcome === 'ok' && registering) {
                if (res.data?.agent_id && res.data?.intent_signing_key_hex) {
                    state.enrollment = { id: res.data.agent_id, key: res.data.intent_signing_key_hex };
                    state.enrollmentOpen = false;
                    state.agentNotice = 'Die Importstation wurde registriert.';
                } else {
                    state.agentError = 'Der Schlüssel fehlt. Prüfen Sie die Liste der Importstationen vor einem neuen Versuch.';
                }
            } else if (res.outcome === 'ok') {
                state.agentNotice = 'Die Importstation wurde aktiviert.';
            } else if (registering && res.outcome === 'validation') {
                state.agentError = 'Prüfen Sie den Namen, die Quellen und den Fingerabdruck der Station.';
            } else if (registering && res.outcome === 'conflict') {
                state.agentError = 'Dieser Fingerabdruck ist bereits registriert. Prüfen Sie die Liste der Importstationen.';
            } else {
                state.agentError = registering
                    ? 'Registrierung nicht bestätigt. Prüfen Sie die Liste der Importstationen vor einem neuen Versuch.'
                    : 'Aktivierung nicht bestätigt. Prüfen Sie den aktuellen Status vor einem neuen Versuch.';
            }
            await Promise.all([loadAgents(), loadDevices()]);
        } finally {
            state.agentBusy = false;
        }
    }

    function registerAgent(event) {
        const fields = new FormData(event.currentTarget);
        return changeAgent(ENDPOINTS.agents, 'POST', {
            display_name: fields.get('display_name').trim(),
            allowed_sources: fields.get('allowed_sources').trim().split(/\s+/),
            credential_fingerprint: fields.get('credential_fingerprint').trim(),
        });
    }

    // An ordinary actor never requests the clarification list.
    async function loadUnassigned() {
        if (!state.canClarify) return null;
        const res = await client.request(ENDPOINTS.unassigned);
        if (disposed) return res;
        if (res.outcome === 'ok') { state.unassigned = rows(res); state.unassignedError = null; state.clarificationDenied = false; }
        else if (res.outcome === 'permission') {
            resetPicker();
            state.unassigned = []; state.clarificationDenied = true; state.unassignedError = null;
        }
        else state.unassignedError = TEXT.clarificationFailed;
        return res;
    }

    async function load() {
        if (disposed || state.loading || state.agentBusy) return;
        state.loading = true;
        try {
            await Promise.all([loadIntents(), loadInventory().then(loadUnassigned), loadFirmware(), loadDevices(), loadAgents()]);
        } finally {
            if (!disposed) state.loading = false;
        }
    }

    function resetPicker() {
        pickerVersion += 1;
        state.pending = null;
        state.candidates = null;
        state.candidatesError = false;
        state.target = null;
        state.hint = null;
    }

    function askAssign(deliveryId) {
        if (disposed || !state.canClarify || state.clarificationDenied || isAssigning()) return false;
        resetPicker();
        state.pending = String(deliveryId);
        state.notice = null;
        return true;
    }
    const cancelAssign = () => { if (!isAssigning()) resetPicker(); };

    async function loadCandidates(deliveryId) {
        const id = String(deliveryId);
        if (state.pending !== id) return;
        const version = pickerVersion;
        const res = await client.request(ENDPOINTS.candidates(id));
        if (disposed || pickerVersion !== version) return;
        state.candidates = res.outcome === 'ok' ? rows(res) : [];
        state.candidatesError = res.outcome !== 'ok';
    }

    async function loadSuggestion(deliveryId) {
        const id = String(deliveryId);
        if (state.pending !== id || !state.candidates?.length || state.hint || isAssigning()) return;
        const version = pickerVersion;
        state.hint = { message: TEXT.hintLoading, names: [] };
        const res = await client.request(ENDPOINTS.suggestion(id));
        if (disposed || pickerVersion !== version) return;
        const { band, candidates } = res.outcome === 'ok' ? (res.data || {}) : {};
        const names = (band === 'single' || band === 'choice') && Array.isArray(candidates)
            ? [...new Set(candidates.map((uid) => state.candidates.find((target) =>
                target.target_author_user_id === uid)?.author_name).filter(Boolean))]
            : [];
        state.hint = { message: names.length ? (band === 'single' ? TEXT.hintFound : TEXT.hintAmbiguous) : TEXT.hintNone, names };
    }

    // One request per call; a second call for the same item while one is in flight is ignored.
    async function write(action, id, path, body) {
        if (disposed || state.busy[action + ':' + id]) return null;
        state.busy[action + ':' + id] = true;
        try {
            const requestId = action === 'assign' ? JSON.stringify([id, body]) : id;
            const res = await client.request(path, { method: 'POST', body, idempotencyKey: keyFor(action, requestId) });
            if (res.outcome === 'ok') keys.delete(action + ':' + requestId);
            return res;
        } finally {
            delete state.busy[action + ':' + id];
        }
    }

    async function sendSelected() {
        if (disposed || state.sending || state.loading || state.inventoryError) return;
        const selected = selectedDevices();
        if (!selected.length) return;
        reconcileRecipient();
        const { title, priority, recipient, asr } = state.deviceForm;
        const overrides = { title: keepOrSet(title.trim()), priority: keepOrSet(priority),
            recipient_user_id: keepOrSet(recipient), asr };
        const batches = new Map();
        for (const { agent_id, snapshot_id } of selected) {
            if (!batches.has(agent_id)) batches.set(agent_id, []);
            batches.get(agent_id).push(snapshot_id);
        }
        const queued = new Set();
        state.sending = true;
        state.deviceNotice = '';
        try {
            for (const [agent_id, ids] of batches) {
                for (let offset = 0; offset < ids.length; offset += 1000) {
                    const source_snapshot_ids = ids.slice(offset, offset + 1000);
                    const body = { agent_id, source_snapshot_ids, overrides };
                    // A retry after a lost response must match the original receipt's body and key.
                    const res = await write('device-send', JSON.stringify(body), ENDPOINTS.deviceSend, body);
                    if (disposed) return;
                    const results = new Map(rows(res).map((row) => [row.snapshot_id, row]));
                    for (const id of source_snapshot_ids) {
                        const result = results.get(id);
                        if (res?.outcome === 'ok' && result?.status === 'OPEN') {
                            queued.add(id);
                            state.deviceResults[id] = TEXT.sendQueued;
                        } else {
                            state.deviceResults[id] = DEVICE_ERRORS.get(result?.code) || TEXT.sendFailed;
                        }
                    }
                }
            }
            state.selectedSnapshots = state.selectedSnapshots.filter((id) => !queued.has(id));
            if (queued.size === selected.length) state.deviceForm = deviceForm();
            else reconcileRecipient();
            state.deviceNotice = queued.size
                ? queued.size + ' von ' + selected.length + ' zur Übernahme vorgemerkt.'
                : 'Keine Vormerkung bestätigt. Prüfen Sie die Meldungen bei den Dateien.';
            if (queued.size) await loadIntents();
        } finally {
            if (!disposed) state.sending = false;
        }
    }

    /** Assigns the confirmed delivery to a candidate or to an existing import intent. */
    async function confirmAssign(deliveryId, target, snapshotVersion) {
        const id = String(deliveryId);
        if (!state.canClarify || state.clarificationDenied || state.pending !== id || target == null) return null;
        if (typeof target === 'object' && !state.candidates?.some((candidate) =>
            candidate.target_author_user_id === target.target_author_user_id
            && candidate.target_pool_id === target.target_pool_id)) return null;
        const selection = typeof target === 'object'
            ? { target_author_user_id: target.target_author_user_id, target_pool_id: target.target_pool_id }
            : { intent_id: String(target) };
        const res = await write('assign', id, ENDPOINTS.assign(id), {
            ...selection, expected_snapshot_version: snapshotVersion == null ? null : String(snapshotVersion),
        });
        if (!res || disposed) return res;
        if (res.outcome === 'ok') {
            resetPicker();
            state.unassigned = state.unassigned.filter((item) => String(item.id) !== id);
            state.notice = TEXT.assigned;
            await Promise.all([loadUnassigned(), loadIntents()]);
        } else if (res.outcome === 'permission') {
            resetPicker();
            state.unassigned = [];
            state.clarificationDenied = true;
        } else {
            state.notice = TEXT.assignFailed;
        }
        return res;
    }

    /** Retry of one failed or expired item; every click sends one request with the item's stored key. */
    async function retry(intentId) {
        const id = String(intentId);
        const row = state.intents.find((r) => String(r.id) === id);
        if (!row || !RETRYABLE.has(String(row.status).toUpperCase())) return null;
        const res = await write('retry', id, ENDPOINTS.retry(id), {});
        if (!res || disposed) return res;
        if (res.outcome === 'ok') { state.notice = null; await loadIntents(); }
        else state.notice = TEXT.retryFailed;
        return res;
    }

    function canClean(row) {
        return !state.inventoryError && Boolean(row?.agent_id && row.snapshot_id && row.cleanup?.receipt_id
            && Number.isInteger(row.cleanup.policy_version) && row.cleanup.policy_version > 0);
    }

    function askCleanup(row) {
        if (disposed || state.cleanupTarget || !canClean(row) || !state.inventory.includes(row)) return false;
        state.cleanupTarget = row;
        state.cleanupNotice = null;
        return true;
    }

    function cancelCleanup() {
        if (state.busy.cleanup) return false;
        state.cleanupTarget = null;
        return true;
    }

    async function confirmCleanup() {
        const row = state.cleanupTarget;
        if (disposed || !row || state.busy.cleanup) return false;
        if (!state.inventory.includes(row) || !canClean(row)) {
            cancelCleanup();
            state.cleanupNotice = TEXT.cleanupChanged;
            return true;
        }
        const body = { agent_id: row.agent_id, source_snapshot_id: row.snapshot_id,
            receipt_id: row.cleanup.receipt_id, expected_revision: row.cleanup.policy_version, confirmation: true };
        const binding = JSON.stringify(body);
        state.busy.cleanup = true;
        try {
            const res = await write('cleanup', binding, ENDPOINTS.cleanup, body);
            if (!res || disposed) return false;
            const accepted = res.outcome === 'ok' && res.data?.status === 'ACCEPTED';
            if (accepted || res.outcome === 'conflict' || res.outcome === 'permission') {
                state.inventory = state.inventory.map((item) => item === row ? { ...item, cleanup: null } : item);
            }
            state.cleanupTarget = null;
            state.cleanupNotice = accepted ? TEXT.cleanupAccepted : res.outcome === 'conflict' ? TEXT.cleanupChanged
                : res.outcome === 'permission' ? TEXT.denied : TEXT.cleanupFailed;
            return true;
        } finally {
            delete state.busy.cleanup;
        }
    }

    function dispose() {
        if (disposed) return;
        disposed = true;
        keys.clear();
        state.intents = []; state.inventory = []; state.unassigned = [];
        resetPicker();
        state.cleanupTarget = null;
        state.cleanupNotice = null;
        state.recipients = []; state.selectedSnapshots = []; state.deviceForm = deviceForm();
        state.deviceResults = {}; state.deviceNotice = '';
        state.firmware = null;
        state.devices = []; state.agents = []; state.enrollment = null;
        client.switchContext({ accountId: null, dictationId: null });
    }

    return {
        state, get canClarify() { return state.canClarify; }, load, loadIntents, loadInventory, loadUnassigned,
        askAssign, loadCandidates, loadSuggestion, cancelAssign, confirmAssign, isAssigning, retry, dispose,
        canSendDevice, selectDevice, sendSelected,
        canClean, askCleanup, cancelCleanup, confirmCleanup,
        get sharedRecipients() { return sharedRecipients(); },
        agentReport, registerAgent,
        hideEnrollment() {
            state.enrollment = null;
            state.agentNotice = 'Der Schlüssel wurde ausgeblendet.';
        },
        enableAgent: (row) => !row.enabled && changeAgent(ENDPOINTS.agent(row.agent_id), 'PATCH', { enabled: true }),
        models: DEVICE_MODELS, deviceModel, capabilities: CAPABILITIES,
        get visibleDevices() { return state.devices.filter((row) => !state.model || deviceModel(row) === state.model); },
        driverLabel: (row) => DRIVER.get(row.driver_status) || 'Treiberstatus unbekannt',
        isBusy: (action, id) => Boolean(state.busy[action + ':' + id]),
        retryable: (row) => RETRYABLE.has(String(row && row.status).toUpperCase()),
        statusView, completionView, firmwareStatusView, text: TEXT, size: formatSize, when: formatWhen,
        importStatus() {
            const failed = Boolean(state.devicesError || state.intentsError || state.inventoryError || state.firmwareError || state.agentsError);
            const known = Boolean(state.lastReport || state.inventoryLoaded || state.intents.length
                || state.agents.length || (state.firmware && (state.firmware.catalog.length || state.firmware.reports.length)));
            if (state.loading && !known && !failed) return { kind: 'info', label: 'Wird geprüft' };
            if (failed && !known) return { kind: 'danger', label: 'Fehler' };
            if (failed && known) return { kind: 'warn', label: 'Eingeschränkt' };
            if (known) return { kind: 'info', label: 'Verfügbar' };
            if (!state.loading && state.deviceCount === 0 && state.inventoryLoaded) return { kind: 'info', label: 'Keine Meldungen' };
            return { kind: 'warn', label: 'Status unbekannt' };
        },
        get olderFirmwareCount() { return countOlderDevices(state.firmware && state.firmware.reports); },
        get olderFirmwareLabel() { return olderDeviceLabel(this.olderFirmwareCount); },
        get isAdmin() { return isImportAdmin(user); },
    };
}

export const IMPORT_TEMPLATE = `
<section class="${V8_PAGE} clinic-import-view" data-testid="clinic-import-view" aria-labelledby="civ-title">
  <admin-page-header :title="c.text.title" title-id="civ-title">
    <template #actions>
      <button type="button" data-testid="reload" class="btn btn--ghost" :disabled="c.state.loading || c.state.sending || c.state.agentBusy || c.isAssigning()" @click="c.load()"><i data-clinic-icon="reload" aria-hidden="true"></i> {{ c.text.refresh }}</button>
    </template>
  </admin-page-header>
  <p class="cadm-availability" data-testid="import-availability"><span class="cadm-availability__label">Status</span> <strong class="cadm-availability__state" :data-kind="c.importStatus().kind">{{ c.importStatus().label }}</strong></p>
  <p v-if="c.state.notice === c.text.retryFailed" class="note" role="status" data-testid="notice">{{ c.state.notice }}</p>
  <p v-if="c.state.loading" class="result-count" role="status" aria-live="polite">{{ c.text.loading }}</p>

  <div class="stack">
    <section class="cadm-card cadm-card--zones" aria-labelledby="civ-devices">
      <header class="cadm-card__head">
        <h2 id="civ-devices" class="cadm-card__title">Diktiergeräte <span v-if="c.state.deviceCount !== null" class="count-pill" data-testid="device-count">{{ c.state.deviceCount }}</span></h2>
        <div v-if="c.state.devices.length" class="cadm-card__search">
          <label class="block">Nach Modell filtern
            <select v-model="c.state.model" class="mt-1 ${CONTROL}" data-testid="device-model-filter">
              <option value="">Alle Modelle</option>
              <option v-for="model in c.models" :key="model" :value="model">{{ model }}</option>
            </select>
          </label>
        </div>
      </header>
      <div class="cadm-card__body cadm-card__body--flush">
        <p v-if="c.state.devicesError" class="note warning" role="alert">{{ c.state.devicesError }}</p>
        <p v-if="c.state.devicesError && !c.state.devices.length" class="hint" data-testid="devices-unknown">Datenstand unbekannt. Es wird keine leere Liste angezeigt.</p>
        <template v-else-if="!c.state.loading">
          <admin-list-state v-if="!c.state.lastReport && !c.state.devices.length" state="empty" icon="empty" title="Keine Geräte gemeldet" :text="c.text.devicesEmpty"></admin-list-state>
          <p v-else-if="!c.state.lastReport" class="empty">{{ c.text.devicesEmpty }}</p>
          <p v-else class="hint">Zuletzt gemeldet: {{ c.when(c.state.lastReport) }}. Keine Live-Anzeige.</p>
          <p v-if="c.state.deviceCount === 0" class="empty">In den letzten Meldungen wurden keine Geräte gefunden.</p>
          <ul v-if="c.state.devices.length" class="cadm-rows">
            <li v-for="row in c.visibleDevices" :key="JSON.stringify([row.agent_id, row.root_id, row.device_id])" data-testid="device-card">
              <div class="cadm-row__main">
                <h3>{{ c.deviceModel(row) }}</h3>
                <p>{{ row.device_id }} · {{ row.root_id }}</p>
                <p class="hint">Gemeldet: {{ c.when(row.last_report_at) }}</p>
              </div>
              <p class="tag dot" :class="row.driver_status === 'missing' ? 'error' : 'neutral'">{{ c.driverLabel(row) }}</p>
              <ul v-if="row.capabilities" class="cadm-row__full">
                <li v-for="(label, key) in c.capabilities" :key="key">{{ label }}: {{ row.capabilities[key] === true ? 'unterstützt' : row.capabilities[key] === false ? 'nicht unterstützt' : 'nicht gemeldet' }}</li>
              </ul>
              <p v-else class="hint cadm-row__full">Gerätefunktionen nicht gemeldet.</p>
            </li>
          </ul>
        </template>
      </div>
      <div class="cadm-card__body">
        <p v-if="c.state.canManageAgents" class="hint">Der Modellfilter ändert nur diese Ansicht. Welche Gerätetypen die Station überwacht, lässt sich hier nicht ändern.</p>
        <p class="hint">Geräteeinstellungen sind hier nur lesbar. Autorenlisten, Verschlüsselung und Energiesparen ändern Sie auf der Seite Diktiergeräte. Die Gerätesoftware bleibt hier nur zum Lesen.</p>
      </div>
      <footer class="cadm-card__foot">
        <a class="button" href="/admin#/diktiergeraete">Diktiergeräte öffnen</a>
        <p v-if="c.state.devices.length" role="status">Angezeigte Geräte: {{ c.visibleDevices.length }}.</p>
      </footer>
    </section>

    <section v-if="c.state.canManageAgents || c.state.agentsError" class="cadm-card cadm-card--zones" aria-labelledby="civ-agents">
      <header class="cadm-card__head"><h2 id="civ-agents" class="cadm-card__title">Importstationen</h2></header>
      <div class="cadm-card__body cadm-card__body--flush">
        <p v-if="c.state.agentsError" class="note warning" role="alert">{{ c.state.agentsError }}</p>
        <p v-if="c.state.agentError && c.state.canManageAgents && !c.state.enrollmentOpen" class="note warning" role="alert">{{ c.state.agentError }}</p>
        <p v-if="c.state.agentNotice && c.state.canManageAgents" class="note" role="status">{{ c.state.agentNotice }}</p>
        <template v-if="c.state.canManageAgents">
          <admin-list-state v-if="!c.state.loading && !c.state.agentsError && !c.state.agents.length" state="empty" icon="empty"
              title="Keine Importstation registriert." text="Registrieren Sie unten die erste Station."></admin-list-state>
          <ul v-if="c.state.agents.length" class="cadm-rows">
            <li v-for="agent in c.state.agents" :key="agent.agent_id">
              <div class="cadm-row__main">
                <h3>{{ agent.display_name }}</h3>
                <template v-if="agent.enabled">
                  <p v-if="c.agentReport(agent.agent_id)" class="hint">Letzter Geräteeintrag: {{ c.when(c.agentReport(agent.agent_id)) }}</p>
                  <p v-else class="hint">Verbindung unbekannt.</p>
                </template>
              </div>
              <p class="tag dot neutral whitespace-normal" data-testid="agent-status">{{ agent.enabled ? 'Aktiviert' : 'Deaktiviert' }}</p>
              <button v-if="!agent.enabled" type="button" class="${AGENT_BUTTON}" :aria-label="'Aktivieren: ' + agent.display_name"
                      :disabled="c.state.agentBusy || c.state.loading || !!c.state.enrollment" @click="c.enableAgent(agent)">Aktivieren</button>
            </li>
          </ul>
        </template>
      </div>
      <div v-if="c.state.canManageAgents && c.state.enrollment" class="cadm-card__body break-words">
        <p>Stations-ID: {{ c.state.enrollment.id }}</p>
        <label class="block">Einmal angezeigter Schlüssel
          <input class="${CONTROL}" type="text" :value="c.state.enrollment.key" readonly autocomplete="off" spellcheck="false">
        </label>
        <p>Hinterlegen Sie den Schlüssel im geschützten Schlüsselspeicher der Station. Nach dem Ausblenden wird er hier nicht mehr angezeigt.</p>
        <div><button type="button" class="min-h-12" @click="c.hideEnrollment()">Schlüssel gesichert, ausblenden</button></div>
      </div>
      <footer v-if="c.state.canManageAgents" class="cadm-card__foot">
        <button v-if="!c.state.enrollment" type="button" class="${AGENT_BUTTON}" aria-haspopup="dialog" aria-controls="civ-enroll"
                :disabled="c.state.agentBusy || c.state.loading" @click="c.state.enrollmentOpen = true">Importstation registrieren</button>
        <p>{{ c.state.agents.length }} {{ c.state.agents.length === 1 ? 'Station' : 'Stationen' }}</p>
      </footer>
    </section>

    <section class="cadm-card cadm-card--zones" aria-labelledby="civ-list">
      <header class="cadm-card__head">
        <h2 id="civ-list" class="cadm-card__title">{{ c.text.list }}</h2>
        <div v-if="c.state.intents.length" class="cadm-card__search">
          <input type="search" class="${CONTROL}" data-testid="intent-search" aria-label="Importauftrag suchen" placeholder="Quelle oder Status suchen" autocomplete="off" v-model="intentQuery">
        </div>
      </header>
      <div class="cadm-card__body cadm-card__body--flush">
        <p v-if="c.state.intentsError" class="note warning" role="alert" data-testid="intents-error">{{ c.state.intentsError }}</p>
        <admin-list-state v-if="!c.state.intents.length && !c.state.intentsError" state="empty" icon="empty" data-testid="intents-empty"
            :title="c.text.listEmpty" text="Neue Aufträge erscheinen hier, sobald eine Station Dateien meldet."></admin-list-state>
        <p v-else-if="!c.state.intents.length" class="hint" data-testid="intents-unknown">Datenstand unbekannt. Es wird keine leere Liste angezeigt.</p>
        <admin-list-state v-if="c.state.intents.length && !shownIntents().length" state="no-match" icon="no-match" title="Kein passender Auftrag" text="Ändern Sie den Suchbegriff.">
          <button type="button" class="btn btn--ghost min-h-12" @click="intentQuery = ''">Suche zurücksetzen</button>
        </admin-list-state>
        <div v-if="shownIntents().length" class="table-wrap">
          <table aria-label="Importaufträge" data-testid="intent-list">
            <thead><tr><th scope="col">{{ c.text.colSource }}</th><th scope="col">{{ c.text.colFiles }}</th><th scope="col">{{ c.text.colStatus }}</th><th scope="col">{{ c.text.colCreated }}</th><th scope="col" :aria-label="c.text.colAction"></th></tr></thead>
            <tbody>
              <tr v-for="row in shownIntents()" :key="row.id" data-intent :data-id="row.id">
                <td><strong>{{ row.source_ref }}</strong></td>
                <td>{{ (row.expected_files || []).length }}</td>
                <td><span class="tag" :class="c.statusView(row.status).tag">{{ c.statusView(row.status).label }}</span></td>
                <td :title="row.created_at">{{ c.when(row.created_at) }}</td>
                <td>
                  <button v-if="c.retryable(row)" type="button" class="small" data-testid="retry"
                          :disabled="c.isBusy('retry', row.id)" @click="c.retry(row.id)">{{ c.text.retry }}</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
      <footer class="cadm-card__foot">
        <p><span data-testid="intent-count">{{ c.state.intents.length }}</span> {{ c.state.intents.length === 1 ? 'Auftrag' : 'Aufträge' }}<span v-if="shownIntents().length !== c.state.intents.length"> · {{ shownIntents().length }} angezeigt</span></p>
      </footer>
    </section>

    <section class="cadm-card cadm-card--zones" aria-labelledby="civ-inv">
      <header class="cadm-card__head"><h2 id="civ-inv" class="cadm-card__title">{{ c.text.inventory }}</h2></header>
      <div class="cadm-card__body cadm-card__body--flush">
      <p v-if="c.state.cleanupNotice" class="note" role="status" aria-live="polite"
         data-testid="cleanup-notice">{{ c.state.cleanupNotice }}</p>
      <p v-if="c.state.instructionAudio === 'unsupported'" class="note" data-testid="instruction-unsupported">{{ c.text.instructionUnsupported }}</p>
      <p v-if="c.state.inventoryError" class="note warning" role="alert" data-testid="inventory-error">{{ c.state.inventoryError }}</p>
      <admin-list-state v-if="!c.state.inventory.length && !c.state.inventoryError" state="empty" icon="empty" data-testid="inventory-empty"
          :title="c.text.inventoryEmpty" text="Gefundene Dateien erscheinen hier nach der nächsten Meldung einer Station."></admin-list-state>
      <p v-else-if="!c.state.inventory.length" class="hint" data-testid="inventory-unknown">Datenstand unbekannt. Es wird keine leere Liste angezeigt.</p>
      <template v-if="c.state.inventory.length">
      <div class="table-wrap focus-visible:outline-ui-text" role="region" aria-labelledby="civ-inv" tabindex="0">
        <table aria-labelledby="civ-inv" data-testid="inventory-list">
          <thead><tr><th scope="col">Datei</th><th scope="col">Aufnahmeende</th><th scope="col">Quelle</th><th scope="col">Grösse</th><th scope="col">Aufnahmedatum</th><th scope="col">Dateistand</th></tr></thead>
          <tbody>
            <tr v-for="(item, i) in c.state.inventory" :key="item.snapshot_id || (item.source_id + '|' + item.snapshot_version + '|' + i)">
              <td class="whitespace-normal break-words">
                <label v-if="c.canSendDevice(item)" class="flex min-h-12 items-center gap-3">
                  <input type="checkbox" class="shrink-0 focus-visible:outline-ui-text" :checked="c.state.selectedSnapshots.includes(item.snapshot_id)"
                         :disabled="c.state.loading || c.state.sending || c.state.deviceResults[item.snapshot_id] === c.text.sendQueued"
                         @change="c.selectDevice(item, $event.target.checked)">
                  <strong class="min-w-0">{{ item.relative_path }}</strong>
                </label>
                <strong v-else>{{ item.relative_path }}</strong>
                <div v-if="item.predecessor_dictation_id" class="mt-2" data-testid="follow-up">
                  <p class="!mb-2">{{ c.text.followUp }} {{ c.when(item.predecessor_created_at) }}.</p>
                  <a class="button inline-flex min-h-12 items-center focus-visible:outline focus-visible:outline-2 focus-visible:outline-ui-text"
                     :href="'#/diktat/' + encodeURIComponent(item.predecessor_dictation_id)">{{ c.text.openPredecessor }}</a>
                </div>
                <div v-if="c.canSendDevice(item)" role="status" data-testid="device-result">{{ c.state.deviceResults[item.snapshot_id] }}</div>
                <button v-if="c.canClean(item)" type="button" class="mt-2 min-h-12 focus-visible:outline-ui-text"
                        aria-haspopup="dialog" aria-controls="civ-cleanup" @click="openCleanup(item)">{{ c.text.cleanup }}</button>
              </td>
              <td class="whitespace-normal"><span class="tag" :class="c.completionView(item.completion_source, item.eol_revoked_at).tag" :style="c.completionView(item.completion_source, item.eol_revoked_at).style">{{ c.completionView(item.completion_source, item.eol_revoked_at).label }}</span>
                <p v-if="item.eol_revoked_at" class="hint mt-1 min-w-48" data-testid="eol-revoked">{{ c.when(item.eol_revoked_at) }}: {{ c.text.eolRevokedHint }}</p></td>
              <td>{{ item.source_id }}</td><td :title="item.size">{{ c.size(item.size) }}</td>
              <td>{{ c.when(item.mtime_utc) }}</td><td>{{ item.snapshot_version }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      </template>
      </div>
      <div v-if="c.state.inventory.some(c.canSendDevice)" class="cadm-card__body">
      <form @submit.prevent="c.sendSelected()">
        <fieldset :disabled="c.state.loading || c.state.sending || !c.state.selectedSnapshots.length">
          <legend class="sr-only">Ausgewählte Dateien senden</legend>
          <details class="mb-3">
            <summary class="button !min-h-12">Weitere Einstellungen</summary>
          <div class="grid gap-x-4 grid-cols-2">
            <label class="field"><span>Gemeinsamer Titel</span>
              <input v-model="c.state.deviceForm.title" class="!min-h-12 !border-ui-text-muted placeholder:text-ui-text-muted focus-visible:outline-ui-text" maxlength="200" placeholder="Beibehalten">
            </label>
            <label class="field"><span>Priorität</span>
              <select v-model="c.state.deviceForm.priority" class="!min-h-12 !border-ui-text-muted focus-visible:outline-ui-text">
                <option value="">Beibehalten</option><option :value="0">Bei Gelegenheit</option>
                <option :value="1">Normal</option><option :value="128">Dringend</option>
              </select>
            </label>
            <label class="field"><span>Empfänger</span>
              <select v-model="c.state.deviceForm.recipient" class="!min-h-12 !border-ui-text-muted focus-visible:outline-ui-text" :disabled="!c.sharedRecipients.length">
                <option value="">Beibehalten</option>
                <option v-for="person in c.sharedRecipients" :key="person.id" :value="person.id">{{ person.name }}</option>
              </select>
              <small v-if="c.state.selectedSnapshots.length && !c.sharedRecipients.length">Kein gemeinsamer Empfänger verfügbar.</small>
            </label>
            <label class="field"><span>Automatische Texterstellung</span>
              <select v-model="c.state.deviceForm.asr" class="!min-h-12 !border-ui-text-muted focus-visible:outline-ui-text">
                <option value="keep">Beibehalten</option><option value="enable">Ein</option>
                <option value="disable">Aus</option>
              </select>
            </label>
          </div>
          </details>
          <button type="submit" class="primary !min-h-12 w-auto focus-visible:outline-ui-text disabled:!bg-ui-surface disabled:!border-ui-border disabled:!text-ui-text-muted disabled:!opacity-100">Ausgewählte senden</button>
        </fieldset>
        <div class="mt-2" role="status">
          {{ c.state.sending ? 'Dateien werden vorgemerkt …' : c.state.deviceNotice || c.state.selectedSnapshots.length + ' ausgewählt' }}
        </div>
      </form>
      </div>
      <footer v-if="c.state.inventory.length" class="cadm-card__foot">
        <p>{{ c.state.inventory.length }} {{ c.state.inventory.length === 1 ? 'Datei' : 'Dateien' }}</p>
      </footer>
    </section>

    <dialog id="civ-assign" ref="assignDialog" class="clinic-dialog" aria-labelledby="civ-assign-title" @cancel.prevent="cancelAssignDialog()">
      <form v-if="pendingItem" @submit.prevent>
        <header class="clinic-dialog__head"><div class="clinic-dialog__titles"><h2 class="clinic-dialog__title" id="civ-assign-title">{{ c.text.assign }}</h2><p class="clinic-dialog__subtitle">{{ pendingItem.relative_path }}</p></div></header>
        <div class="clinic-dialog__body">
          <p v-if="c.state.notice === c.text.assignFailed" class="clinic-dialog__error" role="alert">{{ c.state.notice }}</p>
          <p v-if="c.state.candidatesError" class="clinic-dialog__error" role="alert">{{ c.text.candidatesFailed }}</p>
          <div v-else class="clinic-dialog__field"><label for="civ-assign-target">{{ c.text.assignmentTarget }}</label>
            <select id="civ-assign-target" v-model="c.state.target" :disabled="!c.state.candidates?.length || c.isAssigning()">
              <option :value="null" disabled>{{ c.state.candidates === null ? c.text.loading : c.state.candidates.length ? c.text.chooseTarget : c.text.noTargets }}</option>
              <option v-for="target in c.state.candidates" :key="target.target_author_user_id + ':' + target.target_pool_id" :value="target">{{ target.author_name }} ({{ target.pool_name }})</option>
            </select>
          </div>
          <div v-if="c.state.candidates?.length">
            <button type="button" class="button" :disabled="!!c.state.hint || c.isAssigning()" @click="c.loadSuggestion(pendingItem.id)">{{ c.text.requestHint }}</button>
            <div v-if="c.state.hint" class="hint mt-2 break-words" role="status">{{ c.state.hint.message }} {{ c.state.hint.names.join(', ') }}</div>
          </div>
        </div>
        <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
          <button type="button" class="button" :disabled="c.isAssigning()" @click="cancelAssignDialog()">{{ c.text.cancel }}</button>
          <button type="button" class="button accent" data-testid="confirm-assign" :disabled="c.isAssigning() || !c.state.target"
                  @click="c.confirmAssign(pendingItem.id, c.state.target, pendingItem.snapshot_version)">{{ c.text.confirm }}</button>
        </div></footer>
      </form>
    </dialog>

    <dialog id="civ-enroll" ref="enrollDialog" class="clinic-dialog" aria-labelledby="civ-enroll-title" @cancel.prevent="cancelEnroll()">
      <form v-if="c.state.enrollmentOpen" autocomplete="off" @submit.prevent="c.registerAgent($event)">
        <header class="clinic-dialog__head"><div class="clinic-dialog__titles"><h2 class="clinic-dialog__title" id="civ-enroll-title">Importstation registrieren</h2></div></header>
        <div class="clinic-dialog__body">
          <p v-if="c.state.agentError" class="clinic-dialog__error" role="alert">{{ c.state.agentError }}</p>
          <div class="clinic-dialog__field"><label for="civ-enroll-name">Name der Station</label><input id="civ-enroll-name" name="display_name" type="text" required maxlength="120"></div>
          <div class="clinic-dialog__field"><label for="civ-enroll-sources">Kennungen der erlaubten Quellen (durch Leerzeichen getrennt)</label><input id="civ-enroll-sources" name="allowed_sources" type="text" required></div>
          <div class="clinic-dialog__field"><label for="civ-enroll-fingerprint">Fingerabdruck des Stationszertifikats</label><input id="civ-enroll-fingerprint" name="credential_fingerprint" type="text" required></div>
        </div>
        <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
          <button type="button" class="button" :disabled="c.state.agentBusy" @click="cancelEnroll()">Abbrechen</button>
          <button type="submit" class="button accent" :disabled="c.state.agentBusy || c.state.loading">Station registrieren</button>
        </div></footer>
      </form>
    </dialog>

    <dialog id="civ-cleanup" ref="cleanupDialog" class="clinic-dialog" aria-labelledby="civ-cleanup-title"
            aria-describedby="civ-cleanup-hint" @cancel.prevent="closeCleanup">
      <header class="clinic-dialog__head"><div class="clinic-dialog__titles"><h2 class="clinic-dialog__title" id="civ-cleanup-title">{{ c.text.cleanupTitle }}</h2></div></header>
      <div class="clinic-dialog__body">
        <p v-if="c.state.cleanupTarget"><strong>{{ c.state.cleanupTarget.relative_path }}</strong><br>{{ c.state.cleanupTarget.source_id }}</p>
        <p id="civ-cleanup-hint">{{ c.text.cleanupHint }}</p>
      </div>
      <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
        <button type="button" class="button" autofocus :disabled="c.state.busy.cleanup" @click="closeCleanup">{{ c.text.cancel }}</button>
        <button type="button" class="button accent" :disabled="c.state.busy.cleanup" @click="submitCleanup">{{ c.text.cleanupConfirm }}</button>
      </div></footer>
    </dialog>

    <section class="cadm-card cadm-card--zones" aria-labelledby="civ-firmware" data-testid="firmware-panel">
      <header class="cadm-card__head"><h2 id="civ-firmware" class="cadm-card__title">{{ c.text.firmware }}</h2></header>
      <div class="cadm-card__body">
      <template v-if="c.olderFirmwareCount">
        <p class="note warning" role="status" data-testid="firmware-older">
          <strong data-testid="firmware-older-count">{{ c.olderFirmwareLabel }}</strong>
          {{ c.text.firmwareOlderHint }}
        </p>
        <a v-if="c.isAdmin" class="button inline-flex min-h-12 items-center focus-visible:outline focus-visible:outline-2 focus-visible:outline-ui-text"
           href="/admin#/diktiergeraete" data-testid="firmware-devices">{{ c.text.firmwareDevices }}</a>
      </template>
      <p class="note warning" data-testid="firmware-blocked">{{ c.text.firmwareBlocked }}</p>
      <p v-if="c.state.loading" class="hint">{{ c.text.loading }}</p>
      <p v-if="c.state.firmwareError" class="note warning" role="alert">{{ c.state.firmwareError }}</p>
      <p v-if="!c.state.loading && c.state.firmwareError && !c.state.firmware" class="hint" data-testid="firmware-unknown">Datenstand unbekannt. Es wird keine leere Liste angezeigt.</p>
      <template v-if="!c.state.loading && c.state.firmware">
        <h3 id="civ-firmware-catalog" class="mt-4">{{ c.text.firmwareCatalog }}</h3>
        <p v-if="!c.state.firmware.catalog.length" class="empty" data-testid="firmware-catalog-empty">{{ c.text.firmwareCatalogEmpty }}</p>
        <div v-else class="table-wrap">
          <table class="table-fixed whitespace-normal" aria-labelledby="civ-firmware-catalog" data-testid="firmware-catalog">
            <thead><tr><th scope="col">{{ c.text.deviceType }}</th><th scope="col">{{ c.text.catalogVersion }}</th></tr></thead>
            <tbody>
              <tr v-for="entry in c.state.firmware.catalog" :key="entry.device_type">
                <td class="break-words"><strong>{{ entry.device_type }}</strong></td>
                <td class="break-words tabular-nums">{{ entry.target_version }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <h3 id="civ-firmware-reports" class="mt-4">{{ c.text.firmwareReports }}</h3>
        <p v-if="!c.state.firmware.reports.length" class="empty" data-testid="firmware-reports-empty">{{ c.text.firmwareReportsEmpty }}</p>
        <div v-else class="table-wrap">
          <table class="table-fixed whitespace-normal" aria-labelledby="civ-firmware-reports" data-testid="firmware-comparison">
            <thead><tr><th scope="col">{{ c.text.colSource }}</th><th scope="col">{{ c.text.firmwareVersions }}</th><th scope="col">{{ c.text.firmwareComparison }}</th></tr></thead>
            <tbody>
              <tr v-for="(item, i) in c.state.firmware.reports" :key="i">
                <td class="break-words"><strong>{{ item.source_id ?? c.text.notReported }}</strong><small v-if="item.device_type">{{ item.device_type }}</small></td>
                <td class="break-words tabular-nums">
                  <div>{{ c.text.reportedVersion }}: {{ item.firmware_version ?? c.text.notReported }}</div>
                  <div>{{ c.text.catalogVersion }}: {{ item.target_version ?? c.text.noCatalogVersion }}</div>
                </td>
                <td><span class="tag !whitespace-normal break-words max-w-full" :class="c.firmwareStatusView(item.comparison_status).tag" :style="c.firmwareStatusView(item.comparison_status).style">{{ c.firmwareStatusView(item.comparison_status).label }}</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>
      </div>
    </section>

    <import-source-routing :client="client" :can-configure-backup="canConfigureBackup"></import-source-routing>
    <details class="panel">
      <summary class="button !min-h-12 max-w-full whitespace-normal">Geräteautor am Philips LFH9600 oder LFH9620</summary>
      <p>Wählen Sie am Aufnahmegerät unter «KEYWORD» den Namen im Feld «Author», damit Ploudrli das Diktat zuordnen kann.</p>
      <p>Die Namen richten Sie in Philips SpeechExec ein.</p>
      <a href="https://www.dictation.philips.com/fileadmin/Products/lfh9600/ifu/lfh96x0_ifu_en.pdf#page=22"
         target="_blank" rel="noopener noreferrer">Philips-Handbuch, Seite 22 (PDF, Englisch)</a>
    </details>
    <section v-if="c.canClarify" class="cadm-card cadm-card--zones" aria-labelledby="civ-clar" data-testid="clarification">
      <header class="cadm-card__head"><h2 id="civ-clar" class="cadm-card__title">{{ c.text.clarification }}</h2></header>
      <div class="cadm-card__body cadm-card__body--flush">
      <p v-if="c.state.notice === c.text.assigned" class="note" role="status" data-testid="notice">{{ c.state.notice }}</p>
      <p v-if="c.state.clarificationDenied" class="note warning" role="alert" data-testid="clarification-denied">{{ c.text.denied }}</p>
      <p v-else-if="c.state.unassignedError" class="note warning" role="alert">{{ c.state.unassignedError }}</p>
      <admin-list-state v-else-if="!c.state.unassigned.length" state="empty" icon="empty" data-testid="clarification-empty"
          :title="c.text.clarificationEmpty" text="Dateien ohne eindeutige Zuordnung erscheinen hier."></admin-list-state>
      <div v-else class="table-wrap">
        <table aria-label="Klärliste">
          <thead><tr><th scope="col">{{ c.text.colFile }}</th><th scope="col">{{ c.text.colAction }}</th></tr></thead>
          <tbody>
            <template v-for="item in c.state.unassigned" :key="item.id">
              <tr data-unassigned :data-id="item.id">
                <td><strong>{{ item.relative_path }}</strong><small>{{ item.source_id }}</small></td>
                <td>
                  <button type="button" class="min-h-12" data-testid="assign" aria-haspopup="dialog" aria-controls="civ-assign"
                          :aria-label="c.text.assign + ': ' + item.relative_path" :disabled="c.isAssigning()"
                          @click="c.askAssign(item.id) && c.loadCandidates(item.id)">{{ c.text.assign }}</button>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>
      </div>
      <footer v-if="c.state.unassigned.length" class="cadm-card__foot">
        <p>{{ c.state.unassigned.length }} {{ c.state.unassigned.length === 1 ? 'Datei' : 'Dateien' }}</p>
      </footer>
    </section>
  </div>
</section>`;

export const ImportView = {
    name: 'ClinicImportView',
    components: { ImportSourceRouting, AdminPageHeader, AdminListState },
    props: {
        client: { type: Object, required: true },
        currentUser: { type: Object, required: true },
        vue: { type: Object, default: null },
    },
    setup(props) {
        const V = props.vue || (typeof window !== 'undefined' ? window.Vue : null);
        if (!V) throw new Error('Vue is required to mount the import view');
        const c = createImportController({ client: props.client, currentUser: props.currentUser, makeState: V.reactive });
        if (typeof V.onMounted === 'function') V.onMounted(() => c.load());
        if (typeof V.onBeforeUnmount === 'function') V.onBeforeUnmount(() => c.dispose());
        const cleanupDialog = V.ref(null);
        function openCleanup(row) {
            if (c.askCleanup(row)) cleanupDialog.value.showModal();
        }
        function closeCleanup() {
            if (c.cancelCleanup()) cleanupDialog.value.close();
        }
        async function submitCleanup() {
            if (await c.confirmCleanup()) cleanupDialog.value.close();
        }
        const { dialog: enrollDialog, cancel: cancelEnroll } = useAdminFormDialog(V, () => c.state.enrollmentOpen,
            () => { if (!c.state.agentBusy) c.state.enrollmentOpen = false; });
        const pendingItem = V.computed(() => c.state.pending == null ? null : c.state.unassigned.find((item) => String(item.id) === c.state.pending) || null);
        const { dialog: assignDialog, cancel: cancelAssignDialog } = useAdminFormDialog(V, () => pendingItem.value !== null, () => c.cancelAssign());
        // Die Suche grenzt nur die Anzeige der Aufträge ein (Quelle oder Status).
        const { query: intentQuery, matches } = useAdminListSearch(V);
        const shownIntents = () => c.state.intents.filter((row) => matches(row.source_ref, c.statusView(row.status).label));
        const canConfigureBackup = V.computed(() => isImportAdmin(props.currentUser));
        return { c, intentQuery, shownIntents, canConfigureBackup, cleanupDialog, openCleanup, closeCleanup, submitCleanup, enrollDialog, cancelEnroll, pendingItem, assignDialog, cancelAssignDialog };
    },
    template: IMPORT_TEMPLATE,
};

export function registerImportView(app) {
    app.component('clinic-import-view', ImportView);
    return app;
}
