/**
 * Personal settings view (v8-58, V8 P19 "Einstellungen"): one Vue view composed from the existing
 * modules preferences-ui (recipient default, workstation values, locked/central markers) and
 * correction-modes-ui (correction playback mode). PAR-CFG-001, PAR-ADM-011, PAR-COR-005.
 *
 * Contract for the mount package:
 *   SettingsView                   Vue options object, props client, currentUser, workstationId, t, vue (optional)
 *   registerSettingsView(app)      app.component('clinic-settings-view', SettingsView)
 *
 * The view adds only what the children do not show: the origin of each workstation value
 * (personal, centrally fixed, or centrally limited; the API sends workstation, central, ceiling). The origins are
 * read from the workstation answer the preferences child already requests (a tap on the shared client, no second
 * request). A refused child request (403) hides the whole page. The active-pool picker uses the
 * client directly so a refused selection only updates that panel. Changing users switches the client
 * context (aborting in-flight calls) and remounts the children. Leaving the view aborts in-flight calls. The server is
 * authoritative for every value; colours come from tokens.js. The only values kept in the browser are the
 * workstation pedal key settings, written exclusively through pedal-ui.js (keys and seconds, no clinical data).
 *
 * Two sections are added by this view (v8-93): the pedal key capture (PAR-OPS-001; pedal-ui createKeyCapture
 * and its settings store) and the own-voice consent (OWN-SPK-001; voice-consent-ui against /voice-consent,
 * which carries expected_consent_id; the client adds X-CSRF-Token and Idempotency-Key).
 */

import {
    createPreferencesComponent, recipientSummary, RECIPIENT_DEFAULT_PATH, WORKSTATION_FIELDS, WORKSTATION_ORIGINS,
} from './preferences-ui.js';
import { createHandmicController } from './handmic-webhid.js';
import { CorrectionModes } from './correction-modes-ui.js';
import { MarkdownEditor, TEMPLATE_TOOLS } from './markdown-toolbar-ui.js';
import { captureChord, displayChord, KEY_BINDING_LABELS, KEY_BINDING_SCOPE, useKeyBindings } from './key-bindings-ui.js';
import { surfaceFor } from './tokens.js';
import {
    CONFIGURABLE_ACTIONS as ACTIONS, TEXT as PEDAL_TEXT, createKeyCapture, loadSettings, normalizeSettings, saveSettings,
} from './pedal-ui.js';
import { getPedalWebHid } from './pedal-webhid.js';
import { createSampleRecorder, createVoiceConsentController } from './voice-consent-ui.js';
import { confirmDialog } from '../modules/utils/dialogs.js';

const WORKSTATION_PATH = /^\/preferences\/workstations\/[^/]+$/;
const EDITOR_WORKSTATION_FIELDS = ['audio_player_position', 'keyboard_shortcuts', 'show_timestamps_simple_view', 'editor_autosave'];
const ACTIVE_POOL_PATH = '/preferences/active-pool';

const ACTIVE_POOL_LABELS = Object.freeze({
    title: 'Gemeinsame Wörter und Vorlagen',
    ready: 'Hier wählen Sie, welche gemeinsamen Wörter und Vorlagen Sie verwenden.',
    loading: 'Auswahl wird geladen …',
    saving: 'Auswahl wird gespeichert …',
    saved: 'Auswahl gespeichert.',
    empty: 'Für Sie sind keine gemeinsamen Wörter und Vorlagen verfügbar. Wenn Sie eine Gruppe vermissen, wenden Sie sich an die Verwaltung.',
    reselection: 'Ihre bisherige Auswahl ist nicht mehr verfügbar. Bitte wählen Sie neu.',
    readError: 'Die Auswahl konnte nicht geladen werden.',
    writeError: 'Auswahl nicht gespeichert. Bitte versuchen Sie es erneut.',
    unavailable: 'Diese Auswahl ist nicht mehr verfügbar.',
});

function emptyActivePool() {
    return { pools: [], poolId: '', selected: '', status: 'loading' };
}

export const SessionTransportNotice = {
    props: { client: { type: Object, default: null }, vue: { type: Object, default: null }, remoteOnly: Boolean },
    setup(props) {
        const V = props.vue || globalThis.Vue;
        const message = V.ref('');
        const blocked = V.ref(false);
        V.onMounted(async () => {
            if (!props.client) return;
            const response = await props.client.request('/preferences/workstations');
            const policy = response?.outcome === 'ok' ? response.data : null;
            const mode = policy?.transport_mode;
            if (mode === 'local') {
                if (!props.remoteOnly) message.value = 'An diesem Arbeitsplatz: Angeschlossene Geräte werden hier nicht geprüft.';
            } else if (mode === 'rdp' || mode === 'ica') {
                const session = mode === 'rdp' ? 'Remotedesktop (RDP)' : 'Citrix (ICA)';
                blocked.value = policy.device_redirection_verified !== true;
                message.value = blocked.value
                    ? `${session}: Geräteweiterleitung nicht geprüft. Die Nutzung weitergeleiteter Geräte wird nicht unterstützt.`
                    : `${session}: Geräteweiterleitung geprüft.`;
            } else if (response?.outcome !== 'cancelled') {
                blocked.value = true;
                message.value = 'Der Gerätestatus dieser Sitzung konnte nicht geprüft werden.';
            }
        });
        return { message, blocked };
    },
    template: `<div role="status" aria-live="polite"><p v-if="message" class="note"
        :class="{ warning: blocked }" data-testid="session-transport-status">{{ message }}</p></div>`,
};

export const ORIGIN_LABELS = WORKSTATION_ORIGINS;

export const LABELS = Object.freeze({
    title: 'Einstellungen',
    eyebrow: 'Konto',
    subline: 'Wählen Sie, was Sie ändern möchten. Es ist immer nur ein Bereich offen.',
    denied: 'Kein Zugriff. Bitte anmelden.',
    forbidden: 'Keine Berechtigung für diese Einstellungen.',
    origins: 'Herkunft der Werte',
    empty: 'Keine eigenen Werte. Es gelten die Standardwerte.',
    unknownOrigin: 'Unbekannte Herkunft',
});

export const PEDAL_LABELS = Object.freeze({
    title: 'Fusspedal (Tastaturmodus)',
    hint: 'Drücken Sie «Pedaltaste erfassen» und dann das Pedal.',
    empty: 'Keine Pedalzuordnung.',
    key: 'Taste',
    action: 'Aktion',
    remove: 'Entfernen',
    rewindSeconds: 'Zurückspulen (Sekunden)',
    skipSeconds: 'Vorspringen (Sekunden)',
    autoRewindSeconds: 'Beim Loslassen zurückspulen (Sekunden)',
    notSaved: 'Nicht gespeichert: Der Browser-Speicher ist nicht verfügbar.',
    actions: Object.freeze({
        playPause: 'Wiedergabe / Pause',
        hold: 'Halten für Aufnahme oder Wiedergabe',
        rewind: 'Zurückspulen',
        skip: 'Vorspringen',
        recordToggle: 'Aufnahme starten / pausieren',
        stop: 'Stopp in der Aufnahmeansicht',
    }),
});

const PEDAL_WEBHID_MESSAGES = Object.freeze({
    unavailable: 'Dieser Browser kann das Fusspedal nicht direkt verbinden. Sie können den Tastaturmodus verwenden.',
    idle: 'Kein Fusspedal verbunden.',
    connecting: 'Das Fusspedal wird verbunden …',
    connected: 'Fusspedal verbunden.',
    disconnecting: 'Das Fusspedal wird getrennt …',
    disconnected: 'Fusspedal wurde getrennt. Sie können es erneut verbinden.',
    unsupported: 'Dieses Fusspedal wird nicht direkt unterstützt. Sie können den Tastaturmodus verwenden.',
    error: 'Die Verbindung ist fehlgeschlagen. Versuchen Sie es erneut oder verwenden Sie den Tastaturmodus.',
});

export const CONSENT_LABELS = Object.freeze({
    embeddings: 'Gespeicherte Stimmprofile',
    history: 'Verlauf',
    loading: 'Lädt …',
    statusGranted: 'Einwilligung erteilt',
    statusRevoked: 'Einwilligung widerrufen',
    statusNone: 'Keine Einwilligung erteilt',
    optIn: 'Ein Stimmprofil wird nur nach Ihrer Einwilligung erstellt.',
});

function userIdOf(user) {
    return user && user.id != null && String(user.id) !== '' ? String(user.id) : null;
}

export function originLabel(origin) {
    return Object.prototype.hasOwnProperty.call(ORIGIN_LABELS, origin) ? ORIGIN_LABELS[origin] : LABELS.unknownOrigin;
}

// Audio adapter for the correction mode child: this page plays nothing.
const NO_AUDIO = Object.freeze({
    play() {}, pause() {}, seek() {}, position: () => 0, isPlaying: () => false,
});

/**
 * Framework-free state: current-user scope, refusal flag and workstation origins.
 * @param {{client: {request: Function, switchContext: Function}, currentUser: object,
 *          makeState?: (o: object) => object}} deps
 */
export function createSettingsController(deps) {
    const client = deps.client;
    const state = (deps.makeState || ((o) => o))({
        userId: null, epoch: 0, denied: true, forbidden: false, origins: {},
        activePool: emptyActivePool(), recipientRevision: 0, isAuthor: false, recipientSummary: '',
    });
    let disposed = false;

    function note(path, options, res) {
        if (disposed || !res) return;
        if (res.outcome === 'permission' && res.status === 403) state.forbidden = true;
        const method = options && options.method ? String(options.method).toUpperCase() : 'GET';
        if (method === 'GET' && WORKSTATION_PATH.test(path) && res.outcome === 'ok') {
            const origins = res.data && typeof res.data.origins === 'object' ? res.data.origins : null;
            state.origins = origins ? Object.assign({}, origins) : {};
        }
        if (method === 'GET' && path === RECIPIENT_DEFAULT_PATH && res.outcome === 'ok' && res.data) {
            state.isAuthor = res.data.overrides != null;
            state.recipientSummary = recipientSummary(res.data);
        }
    }

    // Same surface as the shared client; every answer is observed once.
    const tapped = {
        request: async (path, options) => {
            const seen = state.epoch;
            const res = await client.request(path, options);
            if (disposed || seen !== state.epoch) return { outcome: 'cancelled' };
            note(path, options, res);
            return res;
        },
        command: (...args) => client.command(...args),
        switchContext: (...args) => client.switchContext(...args),
    };

    function setUser(user) {
        if (disposed) return;
        const id = userIdOf(user);
        if (id === state.userId) return;
        state.userId = id;
        state.denied = id === null;
        state.forbidden = false;
        state.origins = {};
        state.activePool = emptyActivePool();
        state.isAuthor = false;
        state.recipientSummary = '';
        state.epoch += 1;
        client.switchContext({ accountId: id, dictationId: null });
    }

    function applyActivePool(result, status) {
        const data = result?.data;
        if (result?.outcome !== 'ok' || !Array.isArray(data?.pools)) return false;
        const pool = state.activePool;
        pool.pools = data.pools;
        pool.poolId = pool.selected = data.pool_id ?? '';
        pool.status = !pool.pools.length ? 'empty' : data.reselection_required ? 'reselection' : status;
        return true;
    }

    async function loadActivePool(rejectedId = '') {
        if (disposed || state.denied || state.forbidden) return;
        const pool = state.activePool;
        pool.status = 'loading';
        const result = await client.request(ACTIVE_POOL_PATH);
        if (disposed || pool !== state.activePool) return;
        const previous = pool.poolId;
        if (!applyActivePool(result, rejectedId ? 'writeError' : 'ready')) {
            pool.pools = [];
            pool.selected = '';
            pool.status = 'readError';
            return;
        }
        const revoked = rejectedId && !pool.pools.some((entry) => entry.id === rejectedId);
        if (revoked && pool.status === 'writeError') pool.status = 'unavailable';
        if (revoked || (previous !== pool.poolId && (previous || rejectedId))) state.recipientRevision += 1;
    }

    async function saveActivePool(poolId) {
        const pool = state.activePool;
        if (disposed || state.denied || state.forbidden || pool.status === 'loading' || pool.status === 'saving'
            || poolId === pool.poolId || !pool.pools.some((entry) => entry.id === poolId)) return;
        pool.status = 'saving';
        const result = await client.request(ACTIVE_POOL_PATH, { method: 'PUT', body: { pool_id: poolId } });
        if (disposed || pool !== state.activePool) return;
        if (applyActivePool(result, 'saved')) {
            state.recipientRevision += 1;
        } else {
            pool.selected = pool.poolId;
            if (result?.status === 403) await loadActivePool(poolId);
            else pool.status = 'writeError';
        }
    }

    function originRows() {
        return EDITOR_WORKSTATION_FIELDS.filter((key) => Object.hasOwn(state.origins, key)).map((key) => ({
            key,
            origin: state.origins[key],
            label: originLabel(state.origins[key]),
            locked: state.origins[key] === 'central' || state.origins[key] === 'ceiling',
        }));
    }

    function dispose() {
        if (disposed) return;
        disposed = true;
        client.switchContext({ accountId: null, dictationId: null });
    }

    setUser(deps.currentUser);
    return { state, client: tapped, setUser, originRows, loadActivePool, saveActivePool, dispose };
}

const HISTORY_STATUS = Object.freeze({ granted: 'Einwilligung erteilt', revoked: 'Einwilligung widerrufen' });
const HISTORY_ROWS = 8;

// Newest first; the server timestamp is shown as sent (date and minute), without a timezone conversion.
function historyRows(history) {
    return history.slice().sort((a, b) => b.id - a.id).slice(0, HISTORY_ROWS).map((h) => ({
        id: h.id,
        when: typeof h.createdAt === 'string' ? h.createdAt.replace('T', ' ').slice(0, 16) : '',
        label: HISTORY_STATUS[h.status] || CONSENT_LABELS.statusNone,
    }));
}

const TAG = Object.freeze({ granted: 'neutral', revoked: 'wait', none: 'neutral' });
const PILL = Object.freeze({ granted: 'pill-status--success', revoked: 'pill-status--warn', none: 'pill-status--pending' });
const CONSENT_SUMMARY = Object.freeze({ granted: 'Einwilligung erteilt', revoked: 'Einwilligung widerrufen', none: 'keine Einwilligung' });

/**
 * Pedal section: capture a key through pedal-ui, map it to a recording or playback action, set the step seconds. Every change
 * is stored through saveSettings of pedal-ui, which drops printable keys. No key is stored when capture was refused.
 */
export function createPedalSettingsComponent(Vue, options = {}) {
    const store = options.storage;
    return {
        name: 'ClinicPedalSettings',
        props: { active: { type: Boolean, default: true } },
        template: PEDAL_TEMPLATE,
        setup(props) {
            const settings = Vue.ref(loadSettings(store));
            const saveError = Vue.ref(false);
            const webHid = options.webHid || getPedalWebHid();
            const webHidStatus = Vue.ref('unavailable');
            const unsubscribeHid = webHid.subscribe({ onStatus: (status) => { webHidStatus.value = status; } });

            function toggleWebHid(event) {
                if (!event.isTrusted) return;
                return webHidStatus.value === 'connected' ? webHid.disconnect() : webHid.connect();
            }

            function persist(next) {
                const clean = normalizeSettings(next);
                const stored = saveSettings(clean, store);
                saveError.value = stored === null;
                settings.value = clean;
                return clean;
            }
            function rows() {
                return Object.keys(settings.value.mapping).sort().map((code) => ({
                    code, action: settings.value.mapping[code], label: PEDAL_LABELS.actions[settings.value.mapping[code]],
                }));
            }
            function onCapture(code) {
                const mapping = Object.assign({}, settings.value.mapping);
                if (!mapping[code]) mapping[code] = ACTIONS[0];
                persist(Object.assign({}, settings.value, { mapping }));
            }
            const capture = createKeyCapture({ vue: Vue, target: options.target, onCapture });
            const keyboard = Vue.ref(false);
            function toggleKeyboard() {
                keyboard.value = !keyboard.value;
                if (!keyboard.value) capture.stop();
            }
            if (props) Vue.watch(() => props.active, (active) => { if (!active) capture.stop(); });
            function setAction(code, action) {
                if (!ACTIONS.includes(action)) return;
                persist(Object.assign({}, settings.value, { mapping: Object.assign({}, settings.value.mapping, { [code]: action }) }));
            }
            function removeKey(code) {
                const mapping = Object.assign({}, settings.value.mapping);
                delete mapping[code];
                persist(Object.assign({}, settings.value, { mapping }));
            }
            function setSeconds(field, raw, input) {
                persist(Object.assign({}, settings.value, { [field]: raw === '' ? NaN : Number(raw) }));
                if (input) input.value = settings.value[field]; // a refused value shows the kept one
            }
            Vue.onBeforeUnmount(() => { capture.stop(); unsubscribeHid(); });
            return {
                settings, saveError, rows, capture, capturing: capture.capturing, message: capture.message,
                setAction, removeKey, setSeconds, labels: PEDAL_LABELS, actions: ACTIONS, text: PEDAL_TEXT,
                webHidStatus, toggleWebHid, webHidMessages: PEDAL_WEBHID_MESSAGES, keyboard, toggleKeyboard,
            };
        },
    };
}

/**
 * Consent section: shows the own-voice consent state; grant and revoke (with a second confirmation step) go through
 * the voice-consent controller, which sends expected_consent_id and one Idempotency-Key per action.
 */
export function createConsentComponent(Vue, client, props = {}) {
    return {
        name: 'ClinicVoiceConsentSettings',
        template: CONSENT_TEMPLATE,
        setup() {
            const controller = createVoiceConsentController({ client, t: props.t || undefined, newKey: props.newKey });
            const view = Vue.shallowRef(controller.view());
            const unsubscribe = controller.subscribe(() => { view.value = controller.view(); });
            Vue.onMounted(async () => { await controller.load(); view.value = controller.view(); });
            Vue.onBeforeUnmount(() => unsubscribe());
            const recording = Vue.ref(false);
            const revokeDialog = Vue.ref(null);
            Vue.watch(() => view.value.confirmingRevoke, (on) => {
                const dialog = revokeDialog.value;
                if (!dialog) return;
                if (on) {
                    if (!dialog.open) dialog.showModal();
                } else if (dialog.open) dialog.close();
            });
            function dismissRevoke() {
                controller.cancel();
            }
            function onRevokeClose() {
                if (view.value.confirmingRevoke) controller.cancel();
            }
            const recorder = props.recorder !== undefined ? props.recorder : createSampleRecorder();
            const toggleRecord = async () => {
                if (!recorder) return;
                if (recording.value) {
                    recording.value = false;
                    await controller.enroll(await recorder.stop());
                } else {
                    try { await recorder.start(); recording.value = true; } catch (e) { recording.value = false; }
                }
            };
            const upload = async (event) => {
                const file = event.target.files && event.target.files[0];
                event.target.value = '';
                if (file) await controller.enroll(file);
            };
            return {
                controller, view, labels: CONSENT_LABELS, recording, canRecord: !!recorder, toggleRecord, upload, history: historyRows, pill: (s) => PILL[s] || PILL.none, tagClass: (s) => TAG[s] || TAG.none,
                revokeDialog, dismissRevoke, onRevokeClose,
                onKeydown: (event) => controller.onKeydown(event),
            };
        },
    };
}

// Class bundles for the V8 look. The app's utility reset (preflight) wins over the element rules of clinic-v8.css, so headings
// get their sizes here; the buttons of the unowned preferences child are skinned from outside.
const HEADINGS = '[&_h1]:font-sans [&_h1]:text-[length:var(--ui-font-h1)] [&_h1]:font-semibold [&_h1]:leading-[1.2] [&_h1]:tracking-[-0.8px] [&_h1]:mb-[9px] [&_h1]:text-[color:var(--v8-text)] '
    + '[&_h2]:text-[16px] [&_h2]:font-semibold [&_h2]:leading-[1.35] [&_h2]:tracking-[-0.2px] [&_h2]:mb-[14px] [&_h2]:text-[color:var(--v8-text)] [&_button]:px-[13px]';
const DANGER = 'danger [.dark_&]:!text-[color:var(--v8-text)] [.dark_&]:!border-[color:var(--burgundy)] [[data-theme=dark]_&]:!text-[color:var(--v8-text)] [[data-theme=dark]_&]:!border-[color:var(--burgundy)]';
const NOTE_BURGUNDY = 'note burgundy [.dark_&]:!text-[color:var(--v8-text)] [[data-theme=dark]_&]:!text-[color:var(--v8-text)]';
const NOTE_WARNING = 'note warning [.dark_&]:!bg-[var(--v8-s2)] [.dark_&]:!border-[color:var(--line)] [.dark_&]:!text-[color:var(--v8-text)] '
    + '[[data-theme=dark]_&]:!bg-[var(--v8-s2)] [[data-theme=dark]_&]:!border-[color:var(--line)] [[data-theme=dark]_&]:!text-[color:var(--v8-text)]';
const PRIMARY = 'primary !bg-[var(--ink)] !border-[color:var(--ink)] !text-[13px] !font-semibold !px-[13px] hover:!bg-[var(--brand2)]';
const CHILD_BUTTONS = '[&_.btn]:!min-h-12 [&_.btn]:rounded-lg [&_.btn]:border [&_.btn]:border-[color:var(--line)] [&_.btn]:bg-[var(--surface)] [&_.btn]:px-[13px] [&_.btn]:text-[13px] [&_.btn]:font-semibold [&_.btn]:text-[color:var(--v8-text)] [&_.btn:disabled]:opacity-50 '
    // A dialog's main action (.accent) keeps the dialog colour.
    + '[&_button[type=submit]:not(.accent)]:!bg-[var(--ink)] [&_button[type=submit]:not(.accent)]:!border-[color:var(--ink)] [&_button[type=submit]:not(.accent)]:!text-[color:var(--v8-on-ink,var(--ui-surface))]';
const CHOICES = '[&_legend]:mb-2 [&_legend]:text-sm [&_legend]:font-semibold [&_fieldset]:m-0 [&_fieldset]:mb-4 [&_fieldset]:min-w-0 [&_fieldset]:border-0 [&_fieldset]:p-0 '
    + '[&_label.block]:flex [&_label.block]:items-center [&_label.block]:gap-2 [&_label.block]:text-[13px] [&_label.block]:font-medium';

const PEDAL_TEMPLATE = `
<section class="panel col-span-full" aria-labelledby="clinic-settings-webhid-title">
  <h3 id="clinic-settings-webhid-title" class="font-semibold mb-2">Fusspedal</h3>
  <div class="actions">
    <button type="button" class="!min-h-12" :class="!keyboard && webHidStatus !== 'unavailable' ? '${PRIMARY}' : ''"
            :disabled="['unavailable', 'connecting', 'disconnecting'].includes(webHidStatus)"
            data-testid="clinic-settings-pedal-webhid" @click="toggleWebHid">
      {{ webHidStatus === 'connected' || webHidStatus === 'disconnecting' ? 'Fusspedal trennen' : 'Fusspedal verbinden' }}
    </button>
    <span role="status" data-testid="clinic-settings-pedal-webhid-status">{{ webHidMessages[webHidStatus] }}</span>
  </div>
  <p v-if="webHidStatus === 'connected'" class="hint mt-3 mb-0">
    Halten Sie die mittlere Pedaltaste zum Aufnehmen oder Abspielen.
    Links spulen Sie zurück, rechts springen Sie bei der Wiedergabe vor.
  </p>
  <button type="button" class="mt-4 min-h-12" :aria-expanded="keyboard" aria-controls="clinic-settings-pedal-keyboard"
          @click="toggleKeyboard">Pedal wird nicht erkannt?</button>
<div v-show="keyboard" id="clinic-settings-pedal-keyboard" class="mt-4" role="region" :aria-label="labels.title" data-testid="clinic-settings-pedal"
         style="--v8-input-line: var(--ui-text-muted)">
  <p class="hint mb-3">{{ labels.hint }}</p>
  <div class="actions">
    <button type="button" :class="capturing ? '${PRIMARY}' : ''" :aria-pressed="String(capturing)"
            data-testid="clinic-settings-pedal-capture" @click="capturing ? capture.stop() : capture.start()">
      {{ capturing ? text.capturePrompt : text.captureStart }}
    </button>
    <span class="text-status" role="status" aria-live="polite" data-testid="clinic-settings-pedal-message">{{ message }}</span>
  </div>
  <p v-if="!rows().length" class="hint mt-3" role="status" data-testid="clinic-settings-pedal-empty">{{ labels.empty }}</p>
  <div v-else class="table-wrap mt-4">
    <table :aria-label="labels.title">
      <thead><tr><th scope="col">{{ labels.key }}</th><th scope="col">{{ labels.action }}</th></tr></thead>
      <tbody>
        <tr v-for="r in rows()" :key="r.code" :data-code="r.code">
          <td><kbd class="tag neutral">{{ r.code }}</kbd></td>
          <td>
            <div class="flex flex-col sm:flex-row items-start gap-2">
              <select class="w-full min-w-0 !pl-3 !pr-8 !text-[13px]" style="border-color: var(--v8-input-line)"
                      :value="r.action" :aria-label="labels.action + ' ' + r.code" @change="setAction(r.code, $event.target.value)">
                <option v-for="a in actions" :key="a" :value="a">{{ labels.actions[a] }}</option>
              </select>
              <button type="button" :aria-label="labels.remove + ': ' + r.code" @click="removeKey(r.code)">{{ labels.remove }}</button>
            </div>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
  <div class="grid sm:grid-cols-3 gap-3 mt-4 [&_input]:min-w-0">
    <div class="flex flex-col gap-1.5 mb-4 [&_label]:text-sm [&_label]:font-semibold">
      <label for="clinic-settings-pedal-rewind">{{ labels.rewindSeconds }}</label>
      <input id="clinic-settings-pedal-rewind" class="!min-h-12" type="number" min="0" max="60" step="1" :value="settings.rewindSeconds"
             data-testid="clinic-settings-pedal-rewind" @change="setSeconds('rewindSeconds', $event.target.value, $event.target)">
    </div>
    <div class="flex flex-col gap-1.5 mb-4 [&_label]:text-sm [&_label]:font-semibold">
      <label for="clinic-settings-pedal-skip">{{ labels.skipSeconds }}</label>
      <input id="clinic-settings-pedal-skip" class="!min-h-12" type="number" min="0" max="60" step="1" :value="settings.skipSeconds"
             data-testid="clinic-settings-pedal-skip" @change="setSeconds('skipSeconds', $event.target.value, $event.target)">
    </div>
    <div class="flex flex-col gap-1.5 mb-4 [&_label]:text-sm [&_label]:font-semibold">
      <label for="clinic-settings-pedal-autorewind">{{ labels.autoRewindSeconds }}</label>
      <input id="clinic-settings-pedal-autorewind" class="!min-h-12" type="number" min="0" max="60" step="1" :value="settings.autoRewindSeconds"
             data-testid="clinic-settings-pedal-autorewind" @change="setSeconds('autoRewindSeconds', $event.target.value, $event.target)">
    </div>
  </div>
  <p class="hint">Änderungen werden sofort gespeichert.</p>
  <p v-if="saveError" class="${NOTE_WARNING}" role="alert">{{ labels.notSaved }}</p>
</div>
</section>`;

const KEY_BINDINGS_TEMPLATE = `
<section ref="panel" class="panel col-span-full" aria-labelledby="clinic-settings-shortcuts-title" data-testid="clinic-settings-key-bindings">
  <h3 id="clinic-settings-shortcuts-title" class="sr-only">Tastenkürzel bearbeiten</h3>
  <p class="hint">{{ scope }}</p>
  <p v-if="state.error && state.errorAction == null" id="clinic-shortcut-error" class="${NOTE_BURGUNDY}" role="alert">{{ state.error }}</p>
  <p v-if="state.version === null && !state.error" class="hint mt-3" role="status">Tastenkürzel werden geladen …</p>
  <button v-if="state.version === null && state.error" type="button" class="mt-3 !min-h-12" :disabled="state.busy" @click="load()">Erneut laden</button>
  <template v-if="state.version !== null">
    <p v-if="!hasOverrides" class="hint mt-3">Keine eigenen Tastenkürzel. Es gelten die Standardwerte.</p>
    <ul class="mt-3" role="list">
      <li v-for="(label, action) in actionLabels" :key="action" class="py-2" style="border-bottom: 1px solid var(--line)">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="flex flex-wrap items-center gap-2">
            <span class="font-semibold">{{ label }}</span>
            <kbd v-if="state.bindings[action]" class="tag neutral" style="white-space: normal; overflow-wrap: anywhere">{{ displayChord(state.bindings[action]) }}</kbd>
            <span v-else class="hint">Nicht zugewiesen</span>
          </div>
          <div class="flex flex-wrap gap-2">
            <button :id="'clinic-shortcut-edit-' + action" type="button" class="!min-h-12" :disabled="state.busy"
                    :aria-label="label + ': Kürzel ändern'" :aria-expanded="editing === action"
                    :aria-controls="editing === action ? 'clinic-shortcut-form-' + action : null" @click="edit(action)">Ändern</button>
            <button v-if="isCustomized(action)" type="button" class="!min-h-12" :disabled="state.busy" :aria-label="label + ': auf Standard zurücksetzen'"
                    :aria-describedby="state.error && state.errorAction === action ? 'clinic-shortcut-error-' + action : null"
                    @click="restore(action)">Zurücksetzen</button>
          </div>
        </div>
        <p v-if="places[action]" class="hint">{{ places[action] }}</p>
        <p v-if="state.error && state.errorAction === action" :id="'clinic-shortcut-error-' + action" class="${NOTE_BURGUNDY}" role="alert">{{ state.error }}</p>
        <p role="status" :class="{ 'note': state.notice && state.noticeAction === action }">{{ state.noticeAction === action ? state.notice : '' }}</p>
        <form v-if="editing === action" :id="'clinic-shortcut-form-' + action" class="mt-3" @submit.prevent="save(action)">
          <label class="block font-semibold" :for="'clinic-shortcut-input-' + action">Neues Kürzel für {{ label }}</label>
          <p id="clinic-shortcut-hint" class="hint mb-2">Kürzel eintippen (z. B. Alt+Umschalt+P) oder über «Tasten erfassen» drücken.</p>
          <div class="flex flex-wrap items-center gap-2">
            <input :id="'clinic-shortcut-input-' + action" v-model="draft" required type="text" class="!min-h-12 min-w-0 sm:!w-64" style="border: 1px solid var(--v8-text-2)"
                   autocomplete="off" autocapitalize="off" spellcheck="false" :readonly="state.busy"
                   :aria-invalid="state.error && state.errorAction === action ? 'true' : null"
                   :aria-describedby="'clinic-shortcut-hint' + (state.error && state.errorAction === action ? ' clinic-shortcut-error-' + action : '')">
            <button type="button" class="!min-h-12" :disabled="state.busy" :aria-pressed="capturing"
                    @click="toggleCapture" @keydown="capture" @blur="capturing = false">Tasten erfassen</button>
            <button type="submit" class="primary !min-h-12" :disabled="state.busy">Speichern</button>
            <button type="button" class="!min-h-12" :disabled="state.busy" @click="edit(action)">Abbrechen</button>
          </div>
          <p class="hint" role="status">{{ capturing ? 'Kürzel jetzt drücken. Mit Esc abbrechen.' : '' }}</p>
        </form>
      </li>
    </ul>
    <button type="button" class="mt-3 !min-h-12" :disabled="state.busy"
            :aria-describedby="state.error && state.errorAction == null ? 'clinic-shortcut-error' : null"
            @click="restore()">Alle Kürzel zurücksetzen</button>
  </template>
  <p class="text-status" :class="{ 'note': state.notice && state.noticeAction == null }" role="status">{{ state.noticeAction == null ? state.notice : '' }}</p>
</section>`;

const ACTION_LABELS = Object.freeze({
    ...KEY_BINDING_LABELS,
    finish: 'Aufnahme senden oder Fertigstellen öffnen',
});
const ACTION_PLACES = Object.freeze({
    finish: 'Beim Aufnehmen sendet das Kürzel die Aufnahme. Beim Korrigieren und Prüfen öffnet es Fertigstellen.',
});

function createKeyBindingsSettingsComponent(Vue, client, accountId) {
    return {
        template: KEY_BINDINGS_TEMPLATE,
        setup() {
            const { state, load, set, reset } = useKeyBindings(Vue, client, accountId);
            const editing = Vue.ref(null);
            const draft = Vue.ref('');
            const capturing = Vue.ref(false);
            const panel = Vue.ref(null);
            const isCustomized = (action) => state.bindings[action] !== state.defaults[action];
            const hasOverrides = Vue.computed(() => Object.keys(ACTION_LABELS).some(isCustomized));
            const focus = (id) => Vue.nextTick(() => panel.value?.querySelector(`#${id}`)?.focus());

            function edit(action) {
                capturing.value = false;
                const closing = editing.value === action;
                editing.value = closing ? null : action;
                if (!closing) draft.value = state.bindings[action] ?? '';
                return focus(`clinic-shortcut-${closing ? 'edit' : 'input'}-${action}`);
            }

            function toggleCapture(event) {
                capturing.value = !capturing.value;
                if (capturing.value) event.currentTarget.focus();
            }

            function capture(event) {
                if (!capturing.value || state.busy || event.isComposing || event.repeat) return;
                if (event.key === 'Tab' || event.key === 'Escape') {
                    capturing.value = false;
                    return;
                }
                const chord = captureChord(event);
                if (!chord) return;
                event.preventDefault();
                draft.value = chord;
                capturing.value = false;
                return focus(`clinic-shortcut-input-${editing.value}`);
            }

            async function save(action) {
                if (state.busy || editing.value !== action) return;
                if (await set(action, draft.value.trim())) await edit(action);
                else await focus(`clinic-shortcut-input-${action}`);
            }

            async function restore(action) {
                if (state.busy) return;
                const prompt = action == null
                    ? 'Alle Tastenkürzel auf die Standardwerte zurücksetzen?'
                    : `Tastenkürzel für «${ACTION_LABELS[action]}» auf den Standardwert zurücksetzen?`;
                if (!await confirmDialog({
                    title: 'Tastenkürzel zurücksetzen', message: prompt, confirmLabel: 'Zurücksetzen', cancelLabel: 'Abbrechen',
                    initialFocus: 'cancel',
                })) return;
                if (await reset(action)) {
                    if (editing.value !== null && (action == null || editing.value === action)) {
                        draft.value = state.bindings[editing.value] ?? '';
                    }
                    if (action != null) await focus(`clinic-shortcut-edit-${action}`);
                }
            }

            return {
                state, load, actionLabels: ACTION_LABELS, places: ACTION_PLACES, scope: KEY_BINDING_SCOPE,
                panel, editing, draft, capturing, hasOverrides, isCustomized, edit, toggleCapture, capture, save, restore, displayChord,
            };
        },
    };
}

const HANDMIC_STATUS = Object.freeze({
    disconnected: 'Kein Handmikrofon verbunden.',
    pairing: 'Verbindung wird hergestellt …',
    unsupported: 'Gerät nicht unterstützt. Kein Handmikrofon verbunden.',
    error: 'Verbindung fehlgeschlagen. Kein Handmikrofon verbunden.',
});

function createHandmicSettingsComponent(Vue, hid) {
    return {
        template: `
<section class="panel col-span-full" aria-labelledby="clinic-settings-handmic-title" data-testid="clinic-settings-handmic">
  <h3 id="clinic-settings-handmic-title" class="font-semibold mb-2">Handmikrofon</h3>
  <div class="actions">
    <button type="button" :disabled="!available || state.status === 'pairing' || state.status === 'connected'"
            @click="pair">Handmikrofon verbinden</button>
  </div>
  <div class="mt-3" role="status">
    <p>{{ state.status === 'connected' ? state.name + ' verbunden.' : messages[state.status] }}</p>
    <p v-if="!available" class="hint">Dieser Browser kann das Handmikrofon nicht direkt verbinden.</p>
    <template v-if="attempted">
      <p class="hint">Für unterstützte Geräte im HID-Modus. Alternativ den Tastaturmodus des Geräts verwenden.</p>
      <p class="hint">{{ state.ledAvailable ? 'LED-Steuerung verfügbar.' : 'LED-Rückmeldung nicht verfügbar.' }}</p>
    </template>
  </div>
</section>`,
        setup() {
            const state = Vue.ref({ status: 'disconnected', ledAvailable: false });
            const attempted = Vue.ref(false);
            const controller = createHandmicController(hid, { onState: (value) => { state.value = value; } });
            Vue.onBeforeUnmount(() => controller.dispose().catch((error) => console.warn('WebHID close failed', error)));
            function pair(event) {
                if (!event.isTrusted) return;
                attempted.value = true;
                return controller.pair(event);
            }
            return { state, messages: HANDMIC_STATUS, available: Boolean(hid), attempted, pair };
        },
    };
}

export const CONSENT_TEMPLATE = `
<section class="panel" role="region" aria-labelledby="clinic-settings-consent-title" data-testid="clinic-settings-consent"
         :aria-busy="String(view.busy)" @keydown="onKeydown">
  <div class="actions mb-3">
    <h3 id="clinic-settings-consent-title" class="font-semibold">Eigene Stimme (freiwillig)</h3>
    <span class="tag dot" :class="tagClass(view.status.value)" role="status" aria-live="polite"
          data-testid="clinic-settings-consent-state" :data-state="view.status.value">{{ view.status.label }}</span>
  </div>
  <p class="hint mb-2">{{ labels.optIn }}</p>
  <dl class="keyvalues">
    <div class="!block sm:!grid">
      <dt>{{ view.statement.label }}</dt>
      <dd class="mt-1 sm:mt-0" data-testid="clinic-settings-consent-statement">{{ view.statement.text }}</dd>
    </div>
    <div><dt>{{ labels.embeddings }}</dt><dd data-testid="clinic-settings-consent-count">{{ view.embeddingCount }}</dd></div>
  </dl>
  <ul v-if="view.history.length" role="list" class="hint mt-3" :aria-label="labels.history">
    <li v-for="h in history(view.history)" :key="h.id" class="flex gap-3">
      <time class="tabular-nums">{{ h.when }}</time><span>{{ h.label }}</span>
    </li>
  </ul>
  <div v-if="view.error" class="${NOTE_BURGUNDY}" role="alert" data-testid="clinic-settings-consent-error">
    <span>{{ view.error.message }}</span>
    <button v-if="view.error.retryable" type="button" class="ml-2" @click="controller.load()">{{ view.labels.retry }}</button>
  </div>
  <p v-if="view.notice" class="note" role="status" aria-live="polite">{{ view.notice }}</p>
  <dialog ref="revokeDialog" class="clinic-dialog" role="alertdialog" aria-labelledby="clinic-settings-consent-confirm-title" @close="onRevokeClose">
    <header class="clinic-dialog__head">
      <div class="clinic-dialog__titles">
        <h2 id="clinic-settings-consent-confirm-title" class="clinic-dialog__title">{{ view.labels.confirm }}</h2>
      </div>
    </header>
    <div class="clinic-dialog__body">
      <p>{{ view.labels.confirm }}</p>
      <p v-if="view.error" class="clinic-dialog__error" role="alert">{{ view.error.message }}</p>
    </div>
    <footer class="clinic-dialog__foot">
      <div class="clinic-dialog__actions">
        <button type="button" class="button" autofocus data-testid="clinic-settings-consent-cancel" @click="dismissRevoke">{{ view.labels.cancel }}</button>
        <button type="button" class="button accent" :disabled="view.busy" data-testid="clinic-settings-consent-confirm" @click="controller.confirmRevoke()">{{ view.labels.confirm }}</button>
      </div>
    </footer>
  </dialog>
  <div v-if="view.canEnroll && !view.confirmingRevoke" class="mt-4" data-testid="clinic-settings-consent-enroll">
    <p class="hint mb-2">{{ view.labels.enrollHint }}</p>
    <div class="actions">
      <button v-if="canRecord" type="button" :disabled="view.busy" :aria-pressed="String(recording)"
              data-testid="clinic-settings-consent-record" @click="toggleRecord()">{{ recording ? view.labels.stopRecord : view.labels.record }}</button>
      <button type="button" :disabled="view.busy" @click="$refs.sampleFile.click()">{{ view.labels.upload }}</button>
      <input ref="sampleFile" id="clinic-settings-consent-upload" type="file" accept="audio/wav,audio/x-wav,.wav" hidden
             :disabled="view.busy" data-testid="clinic-settings-consent-upload" @change="upload($event)">
    </div>
    <p v-if="!canRecord" class="hint mt-2">{{ view.labels.unsupported }}</p>
  </div>
  <div v-if="!view.confirmingRevoke" class="actions mt-4">
    <button type="button" :disabled="!view.canGrant" data-testid="clinic-settings-consent-grant"
            @click="controller.grant()">{{ view.labels.grant }}</button>
    <button type="button" :disabled="!view.canRevoke" data-testid="clinic-settings-consent-revoke"
            @click="controller.requestRevoke()">{{ view.labels.revoke }}</button>
    <button type="button" :disabled="view.busy" @click="controller.load()">{{ view.labels.reload }}</button>
  </div>
</section>`;

const NOTIFICATION_PATH = '/preferences/notifications';
const NOTIFICATION_LABELS = Object.freeze({
    acceptance_requested: 'Abnahme angefordert',
    acceptance_rejected: 'Abnahme abgelehnt',
    accepted: 'Diktat abgenommen',
    completed: 'Diktat fertiggestellt',
});

const NOTIFICATION_TEMPLATE = `
<section class="panel" aria-labelledby="clinic-settings-notifications-title" data-testid="clinic-settings-notifications">
  <h3 id="clinic-settings-notifications-title" class="font-semibold mb-2">Benachrichtigungen</h3>
  <p v-if="rows.length" class="hint">Wählen Sie, welche Hinweise Sie in Ploudrli erhalten möchten.</p>
  <label v-for="row in rows" :key="row.event" class="inline-label min-h-12">
    <input type="checkbox" class="shrink-0" :name="row.event" :checked="row.enabled" :aria-disabled="busy"
           @change="save(row, $event)">
    <span>{{ row.label }}</span>
  </label>
  <p v-if="rows.length" class="hint mt-2">Änderungen werden sofort gespeichert.</p>
  <p v-if="choices && !rows.length" class="hint">Für Sie sind keine Benachrichtigungen zur Auswahl verfügbar.</p>
  <p role="status" :class="message && (warning ? '${NOTE_WARNING}' : 'note')">{{ message }}</p>
  <button v-if="!choices && warning && !busy" class="secondary mt-ui-2 min-h-12" type="button" @click="load">
    Erneut laden
  </button>
</section>`;

function notificationChoices(res) {
    const data = res?.data;
    const channel = data?.channels?.in_app;
    if (res?.outcome !== 'ok' || !Number.isInteger(data?.version) || data.version < 0
        || !channel || typeof channel !== 'object' || Array.isArray(channel)) return null;
    return data;
}

function createNotificationSettingsComponent(Vue, client, settingsState) {
    return {
        name: 'ClinicNotificationSettings',
        template: NOTIFICATION_TEMPLATE,
        setup() {
            const epoch = settingsState.epoch;
            let disposed = false;
            const active = () => !disposed && settingsState.epoch === epoch;
            Vue.onBeforeUnmount(() => { disposed = true; });

            const choices = Vue.shallowRef(null);
            const busy = Vue.ref(false);
            const message = Vue.ref('');
            const warning = Vue.ref(false);
            const rows = Vue.computed(() => Object.entries(NOTIFICATION_LABELS).flatMap(([event, label]) => {
                const enabled = choices.value?.channels.in_app[event];
                return typeof enabled === 'boolean' ? [{ event, label, enabled }] : [];
            }));

            async function readChoices(afterConflict = false) {
                let current = null;
                try {
                    current = notificationChoices(await client.request(NOTIFICATION_PATH));
                } catch {
                    current = null;
                }
                if (!active()) return;
                choices.value = current;
                warning.value = afterConflict || !current;
                message.value = !current ? 'Benachrichtigungen konnten nicht geladen werden.'
                    : afterConflict ? 'Die Einstellungen wurden inzwischen geändert. Bitte wählen Sie erneut.' : '';
            }

            async function load() {
                if (busy.value || !active()) return;
                busy.value = true;
                warning.value = false;
                message.value = 'Benachrichtigungen werden geladen …';
                await readChoices();
                if (active()) busy.value = false;
            }

            async function save(row, change) {
                const input = change.target;
                const enabled = input.checked;
                input.checked = row.enabled;
                if (busy.value || !active() || enabled === row.enabled) return;
                busy.value = true;
                warning.value = false;
                message.value = 'Wird gespeichert …';
                try {
                    const res = await client.request(NOTIFICATION_PATH, {
                        method: 'PUT', body: { event: row.event, enabled, expected_version: choices.value.version },
                    });
                    if (!active()) return;
                    if (res?.outcome === 'conflict' || res?.status === 409 || res?.code === 'stale_version') {
                        message.value = 'Der aktuelle Stand wird geladen …';
                        await readChoices(true);
                    } else {
                        const saved = notificationChoices(res);
                        if (saved?.channels.in_app[row.event] !== enabled) throw new Error('Unconfirmed preference');
                        choices.value = saved;
                        message.value = `${row.label}: ${enabled ? 'eingeschaltet' : 'ausgeschaltet'}. Gespeichert.`;
                    }
                } catch {
                    if (!active()) return;
                    warning.value = true;
                    message.value = 'Speichern konnte nicht bestätigt werden. Bitte versuchen Sie es erneut.';
                } finally {
                    if (active()) busy.value = false;
                }
            }

            Vue.onMounted(load);
            return { choices, rows, busy, warning, message, load, save };
        },
    };
}

const SETTINGS_CARDS = Object.freeze({
    recipient: { title: 'Wohin gehen meine Berichte?', action: 'Ändern' },
    summaries: { title: 'Meine Zusammenfassungen', action: 'Anpassen' },
    devices: { title: 'Abtippen und Geräte', action: 'Einrichten' },
    shortcuts: { title: 'Tastenkürzel', action: 'Ansehen und ändern' },
    notices: { title: 'Benachrichtigungen und Stimmprofil', action: 'Ändern' },
});

const SUMMARY_PATH = '/preferences/summary-templates';
const SUMMARY_KINDS = Object.freeze({
    sitzung: 'Sitzung', patientengespraech: 'Patientengespräch', notiz: 'Eigene Notizen', bericht: 'Bericht',
});

function useSummaryTemplates(Vue, client) {
    const templates = Vue.ref(null);
    const kind = Vue.ref('sitzung');
    const busy = Vue.ref(false);
    const message = Vue.ref('');
    const failed = Vue.ref(false);
    const selected = Vue.computed(() => templates.value?.items[kind.value]);
    let epoch = 0;

    function reset() {
        epoch += 1;
        templates.value = null;
        kind.value = 'sitzung';
        busy.value = failed.value = false;
        message.value = '';
    }

    async function request(method = 'GET') {
        if (busy.value) return;
        if (method === 'DELETE' && !await confirmDialog({
            title: 'Klinik-Vorlage verwenden',
            message: 'Eigene Vorlage entfernen und wieder die Klinik-Vorlage verwenden?',
            confirmLabel: 'Eigene Vorlage entfernen', cancelLabel: 'Abbrechen', danger: true,
        })) return;
        const seen = epoch;
        const type = kind.value;
        busy.value = true;
        failed.value = false;
        message.value = method === 'GET' ? 'Vorlagen werden geladen …' : 'Wird gespeichert …';
        try {
            const result = method === 'GET' ? await client.request(SUMMARY_PATH)
                : await client.request(`${SUMMARY_PATH}/${type}`, method === 'PUT'
                    ? { method, body: { body_markdown: selected.value.draft } } : { method });
            if (epoch !== seen) return;
            if (result?.outcome !== 'ok') throw new Error('Summary template request failed');
            const data = result.data;
            if (method === 'GET') {
                const items = Object.fromEntries(data.items.map((item) => [item.recording_type, { ...item, draft: item.body_markdown }]));
                templates.value = { items, maxChars: data.max_chars };
                message.value = '';
            } else {
                templates.value.items[type] = { ...data, draft: data.body_markdown };
                message.value = method === 'PUT' ? 'Eigene Vorlage gespeichert.' : 'Sie verwenden wieder die Klinik-Vorlage.';
            }
        } catch {
            if (epoch !== seen) return;
            failed.value = true;
            message.value = method === 'GET' ? 'Vorlagen konnten nicht geladen werden.'
                : 'Die Änderung konnte nicht bestätigt werden. Bitte versuchen Sie es erneut.';
        } finally {
            if (epoch === seen) busy.value = false;
        }
    }

    Vue.onBeforeUnmount(reset);
    return { templates, kind, selected, busy, message, failed, request, reset };
}

export const SETTINGS_TEMPLATE = `
<div class="clinic-settings-view v8-page ${HEADINGS} [&_button]:!min-h-12 [&_select]:!min-h-12 [&_select]:max-w-full">
  <nav class="breadcrumb" aria-label="Brotkrumennavigation">
    <a href="#/aufnahmen">Ploudrli</a><i data-clinic-icon="breadcrumb" aria-hidden="true"></i><span>{{ labels.eyebrow }}</span><i data-clinic-icon="breadcrumb" aria-hidden="true"></i><span aria-current="page">{{ labels.title }}</span>
  </nav>
  <div class="pagehead">
    <div>
      <h1>{{ labels.title }}</h1>
      <p class="subline">{{ labels.subline }}</p>
    </div>
    <div class="head-actions"></div>
  </div>
  <p v-if="state.denied" class="${NOTE_WARNING}" role="alert">{{ labels.denied }}</p>
  <p v-else-if="state.forbidden" class="${NOTE_BURGUNDY}" role="alert" :style="errorStyle" data-testid="clinic-settings-forbidden">{{ labels.forbidden }}</p>
  <template v-else>
    <div class="space-y-3">
      <section v-for="card in cards" v-show="card !== 'recipient' || hasRecipientCard" :key="card"
               class="panel" :aria-labelledby="'clinic-settings-title-' + card" :data-settings-card="card">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div class="min-w-0 break-words">
            <h2 :id="'clinic-settings-title-' + card" class="!mb-1">{{ cardLabels[card].title }}</h2>
            <p class="!m-0 text-sm text-ui-text" aria-live="polite">{{ summaries[card] }}</p>
          </div>
          <button type="button"
                  :aria-expanded="open === card" :aria-controls="'clinic-settings-panel-' + card"
                  :aria-describedby="'clinic-settings-title-' + card"
                  :data-testid="'settings-toggle-' + card" @click="toggle(card)">
            {{ cardLabels[card].action }}
          </button>
        </div>
        <dialog :id="'clinic-settings-panel-' + card" class="clinic-dialog clinic-dialog--wide"
                :aria-labelledby="'clinic-settings-dialog-title-' + card" @close="onSettingsClose(card)">
          <header class="clinic-dialog__head">
            <div class="clinic-dialog__titles">
              <h2 :id="'clinic-settings-dialog-title-' + card" class="clinic-dialog__title" tabindex="-1" autofocus>{{ cardLabels[card].title }}</h2>
            </div>
          </header>
          <div class="clinic-dialog__body">
          <div v-if="card === 'recipient'" id="clinic-settings-recipient-content" class="clinic-settings-prefs ${CHILD_BUTTONS} ${CHOICES}"></div>
          <div v-else-if="card === 'summaries'" data-testid="summary-template-settings">
            <form v-if="summaryTemplates.selected" class="space-y-3" @submit.prevent="summaryTemplates.request('PUT')">
              <div>
                <label for="summary-template-kind" class="block font-semibold mb-1">Art der Aufnahme</label>
                <select id="summary-template-kind" v-model="summaryTemplates.kind" :disabled="summaryTemplates.busy"
                        style="border-color: var(--v8-text-2)"
                        @change="summaryTemplates.message = ''; summaryTemplates.failed = false">
                  <option v-for="(label, kind) in summaryKinds" :key="kind" :value="kind">{{ label }}</option>
                </select>
              </div>
              <div>
                <label for="summary-template-text" class="block font-semibold mb-1">Vorlage für {{ summaryKinds[summaryTemplates.kind] }}</label>
                <p v-if="summaryTemplates.kind === 'bericht'" id="summary-template-hint" class="hint mb-2">
                  Berichte, die ans Sekretariat gehen, verwenden immer die Klinik-Vorlage.
                </p>
                <markdown-editor id="summary-template-text" v-model="summaryTemplates.selected.draft" :rows="7" required
                          :maxlength="summaryTemplates.templates.maxChars" :disabled="summaryTemplates.busy"
                          :describedby="summaryTemplates.kind === 'bericht' ? 'summary-template-hint' : ''"
                          testid="summary-template" area-testid="summary-template-text" :tools="TEMPLATE_TOOLS"></markdown-editor>
              </div>
              <div class="actions">
                <button type="button" class="button" :disabled="summaryTemplates.busy || !summaryTemplates.selected.personal"
                        @click="summaryTemplates.request('DELETE')">Klinik-Vorlage verwenden</button>
                <button type="submit" class="button accent" :disabled="summaryTemplates.busy || !summaryTemplates.selected.draft.trim()
                        || summaryTemplates.selected.draft === summaryTemplates.selected.body_markdown">Speichern</button>
              </div>
            </form>
            <p role="status" :class="summaryTemplates.message && (summaryTemplates.failed ? '${NOTE_WARNING}' : 'note')">
              {{ summaryTemplates.message }}
            </p>
            <button v-if="!summaryTemplates.templates && summaryTemplates.failed" class="button" type="button"
                    @click="summaryTemplates.request()">Erneut laden</button>
          </div>
          <template v-else-if="card === 'devices'">
            <SessionTransportNotice :key="state.epoch" :client="client" :vue="vue" remote-only />
            <component :is="pedal" ref="pedalPanel" :active="open === 'devices'"></component>
            <component :is="handmic" ref="handmicPanel" :key="'hid:' + state.epoch"></component>
            <section class="panel clinic-settings-correction ${CHOICES} [&_label]:min-h-12 [&_legend]:!text-[16px] [&_legend]:!mb-[14px] [&_legend]:tracking-[-0.2px] [&_[role=alert]]:mt-3 [&_[role=alert]]:rounded-lg [&_[role=alert]]:border [&_[role=alert]]:border-[color:var(--line)] [&_[role=alert]]:bg-[var(--v8-s2)] [&_[role=alert]]:p-3 [&_[role=alert]]:text-xs [&_.clinic-correction-mode]:grid [&_.clinic-correction-mode]:grid-cols-[auto_1fr] [&_.clinic-correction-mode]:gap-x-2 [&_.clinic-correction-mode]:items-baseline [&_.clinic-correction-mode]:text-[13px] [&_.clinic-correction-mode_small]:col-start-2 [&_.clinic-correction-mode_small]:text-[color:var(--v8-muted)]">
              <component :is="correction" :audio="audio" :client="client" :vue="vue" :key="'c:' + state.epoch"
                         legend="Wiedergabe beim Abtippen"></component>
            </section>
          </template>
          <component v-else-if="card === 'shortcuts'" :is="keyBindings" :key="'keys:' + state.epoch" ref="shortcutPanel"></component>
          <template v-else>
            <component :is="notifications" ref="notificationPanel" :key="'n:' + state.epoch"></component>
            <component :is="consent" ref="consentPanel" :key="'v:' + state.epoch"></component>
          </template>
          </div>
          <footer class="clinic-dialog__foot">
            <div class="clinic-dialog__actions">
              <button type="button" class="button" @click="closeSettings(card)">Schliessen</button>
            </div>
          </footer>
        </dialog>
      </section>
    </div>
    <button type="button" data-testid="settings-toggle-display" aria-controls="clinic-settings-display"
            :aria-expanded="open === 'display'" @click="toggle('display')">Schreibplatz-Darstellung</button>
    <dialog id="clinic-settings-display" class="clinic-dialog clinic-dialog--wide" aria-labelledby="clinic-settings-display-title" @close="onSettingsClose('display')">
      <header class="clinic-dialog__head">
        <div class="clinic-dialog__titles">
          <h2 id="clinic-settings-display-title" class="clinic-dialog__title" tabindex="-1" autofocus>Schreibplatz-Darstellung</h2>
        </div>
      </header>
      <div class="clinic-dialog__body ${CHILD_BUTTONS} ${CHOICES}">
      <component :is="preferences" :key="'p:' + state.epoch" :recipient-revision="state.recipientRevision"
                 recipient-target="#clinic-settings-recipient-content">
        <section v-show="showActivePool" class="mt-4" aria-labelledby="active-pool-title" data-testid="active-pool-settings">
          <div class="space-y-2">
            <h2 id="active-pool-title"><label for="active-pool-select">{{ activePoolLabels.title }}</label></h2>
            <select v-show="canChooseActivePool" id="active-pool-select" data-testid="active-pool-select" style="min-height: 48px; border-color: var(--v8-muted)"
                    aria-describedby="active-pool-status" v-model="state.activePool.selected"
                    :disabled="!state.activePool.pools.length || ['loading', 'saving'].includes(state.activePool.status)"
                    @change="saveActivePool($event.target.value)">
              <option value="" disabled>{{ state.activePool.status === 'empty' ? 'Keine Gruppe verfügbar' : 'Bitte wählen' }}</option>
              <option v-for="pool in state.activePool.pools" :key="pool.id" :value="pool.id">{{ pool.name }}</option>
            </select>
            <p id="active-pool-status" data-testid="active-pool-status" class="hint" role="status">{{ activePoolLabels[state.activePool.status] }}</p>
            <button v-if="state.activePool.status === 'readError'" type="button" class="button"
                    @click="loadActivePool()">Erneut laden</button>
          </div>
        </section>
      </component>
        <section class="mt-4" data-testid="clinic-settings-origins" aria-labelledby="clinic-settings-origins-title">
          <h2 id="clinic-settings-origins-title">{{ labels.origins }}</h2>
          <p v-if="!rows().length" class="hint" role="status" aria-live="polite" data-testid="clinic-settings-empty">{{ labels.empty }}</p>
          <dl v-else class="keyvalues" :aria-label="labels.origins">
            <div v-for="r in rows()" :key="r.key" :data-key="r.key" :data-origin="r.origin">
              <dt>{{ fieldLabels[r.key]?.label || 'Arbeitsplatzwert' }}</dt>
              <dd><span class="tag" :class="r.locked ? 'burgundy' : 'neutral'">{{ r.label }}</span></dd>
            </div>
          </dl>
        </section>
      </div>
      <footer class="clinic-dialog__foot">
        <div class="clinic-dialog__actions">
          <button type="button" class="button" @click="closeSettings('display')">Schliessen</button>
        </div>
      </footer>
    </dialog>
  </template>
</div>`;

export const SettingsView = {
    name: 'ClinicSettingsView',
    components: { SessionTransportNotice, MarkdownEditor },
    props: {
        client: { type: Object, required: true },
        currentUser: { type: Object, default: null },
        workstationId: { type: String, default: null },
        t: { type: Function, default: null },
        vue: { type: Object, default: null },
    },
    template: SETTINGS_TEMPLATE,
    setup(props) {
        const Vue = props.vue || globalThis.Vue;
        const ctrl = createSettingsController({
            client: props.client,
            currentUser: props.currentUser,
            makeState: (o) => Vue.reactive(o),
        });
        const preferences = Vue.markRaw(createPreferencesComponent(Vue, ctrl.client, {
            workstationId: props.workstationId, issueWorkstation: true, t: props.t || undefined,
            workstationFields: EDITOR_WORKSTATION_FIELDS,
        }));
        const correction = Vue.markRaw(CorrectionModes);
        const pedal = Vue.markRaw(createPedalSettingsComponent(Vue));
        const handmic = Vue.markRaw(createHandmicSettingsComponent(Vue, globalThis.navigator?.hid));
        const consent = Vue.markRaw(createConsentComponent(Vue, ctrl.client, { t: props.t }));
        const keyBindings = Vue.markRaw(createKeyBindingsSettingsComponent(Vue, ctrl.client, () => ctrl.state.userId));
        const notifications = Vue.markRaw(createNotificationSettingsComponent(Vue, ctrl.client, ctrl.state));
        const summaryTemplates = Vue.reactive(useSummaryTemplates(Vue, props.client));
        const open = Vue.ref(null);
        const hasRecipientCard = Vue.computed(() => ctrl.state.isAuthor || ctrl.state.activePool.pools.length > 0);
        // Retain the hidden recipient target even before the role request completes.
        const cards = Vue.computed(() => hasRecipientCard.value
            ? ['recipient', 'summaries', 'notices', 'devices', 'shortcuts']
            : ['summaries', 'devices', 'shortcuts', 'notices', 'recipient']);
        const canChooseActivePool = Vue.computed(() => ctrl.state.activePool.pools.length > 1
            || ctrl.state.activePool.status === 'reselection');
        const showActivePool = Vue.computed(() => canChooseActivePool.value
            || ['saved', 'unavailable', 'readError', 'writeError'].includes(ctrl.state.activePool.status));
        const pedalPanel = Vue.ref(null);
        const handmicPanel = Vue.ref(null);
        const shortcutPanel = Vue.ref(null);
        const notificationPanel = Vue.ref(null);
        const consentPanel = Vue.ref(null);
        const summaries = Vue.computed(() => {
            const pedal = pedalPanel.value?.[0];
            const shortcuts = shortcutPanel.value?.[0];
            const notices = notificationPanel.value?.[0];
            const voice = consentPanel.value?.[0]?.view;
            const pedalStatus = pedal?.webHidStatus === 'connected' ? 'verbunden'
                : Object.keys(pedal?.settings.mapping ?? {}).length ? 'eingerichtet' : 'nicht eingerichtet';
            const handmicStatus = handmicPanel.value?.[0]?.state.status === 'connected' ? 'verbunden' : 'nicht verbunden';
            const noticeStatus = notices?.choices
                ? notices.rows.length ? `${notices.rows.filter((row) => row.enabled).length} von ${notices.rows.length} Hinweisen eingeschaltet`
                    : 'Keine Hinweise zur Auswahl'
                : notices?.warning ? 'Hinweise nicht geladen' : 'Hinweise werden geladen';
            const voiceStatus = !voice || voice.loading ? 'wird geladen' : voice.error ? 'Status nicht verfügbar'
                : CONSENT_SUMMARY[voice.status.value];
            const items = summaryTemplates.templates?.items;
            const personal = Object.entries(SUMMARY_KINDS).filter(([kind]) => items?.[kind]?.personal).map(([, label]) => label);
            return {
                recipient: ctrl.state.recipientSummary || 'Vorgabe wird geladen …',
                summaries: !items ? summaryTemplates.failed ? 'Vorlagen nicht verfügbar.' : 'Vorlagen werden geladen …'
                    : personal.length ? `Eigene Vorlage für: ${personal.join(', ')}` : 'Sie verwenden die Klinik-Vorlagen.',
                devices: `Fusspedal: ${pedalStatus} · Handmikrofon: ${handmicStatus}`,
                shortcuts: shortcuts?.state.version != null
                    ? shortcuts.hasOverrides ? 'Sie verwenden eigene Kürzel.' : 'Es gelten die Standard-Kürzel.'
                    : shortcuts?.state.error ? 'Tastenkürzel konnten nicht geladen werden.' : 'Tastenkürzel werden geladen …',
                notices: `${noticeStatus} · Stimmprofil: ${voiceStatus}`,
            };
        });
        const settingsDialogId = (card) => card === 'display' ? 'clinic-settings-display' : 'clinic-settings-panel-' + card;
        const onSettingsClose = (card) => { if (open.value === card) open.value = null; };
        const settingsDialog = (card) => globalThis.document?.getElementById(settingsDialogId(card));
        const closeSettings = (card) => {
            const dialog = settingsDialog(card);
            if (dialog?.open) dialog.close();
            if (open.value === card) open.value = null;
        };
        const toggle = (card) => {
            if (open.value && open.value !== card) closeSettings(open.value);
            if (open.value === card) {
                closeSettings(card);
                return;
            }
            open.value = card;
            const dialog = settingsDialog(card);
            if (dialog && !dialog.open) dialog.showModal();
        };
        const s = surfaceFor('error');
        const errorStyle = { background: s.background, color: s.color, borderColor: s.border };
        Vue.watch(() => userIdOf(props.currentUser), () => {
            if (open.value) closeSettings(open.value);
            ctrl.setUser(props.currentUser);
            summaryTemplates.reset();
            if (ctrl.state.denied) return;
            return Promise.all([ctrl.loadActivePool(), summaryTemplates.request()]);
        }, { immediate: true });
        Vue.onBeforeUnmount(() => ctrl.dispose());
        return {
            state: ctrl.state, labels: LABELS, rows: ctrl.originRows, client: ctrl.client, vue: props.vue,
            audio: NO_AUDIO, preferences, correction, pedal, handmic, consent, notifications, keyBindings, errorStyle,
            activePoolLabels: ACTIVE_POOL_LABELS, loadActivePool: ctrl.loadActivePool, saveActivePool: ctrl.saveActivePool,
            fieldLabels: WORKSTATION_FIELDS,
            open, toggle, closeSettings, onSettingsClose, cards, hasRecipientCard, showActivePool, canChooseActivePool, cardLabels: SETTINGS_CARDS, summaries,
            pedalPanel, handmicPanel, shortcutPanel, notificationPanel, consentPanel,
            summaryTemplates, summaryKinds: SUMMARY_KINDS, TEMPLATE_TOOLS,
        };
    },
};

export function registerSettingsView(app) {
    app.component('clinic-settings-view', SettingsView);
}
