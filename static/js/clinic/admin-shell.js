/**
 * Gemeinsame Admin-Shell (ABP-00, AWP-03): Bereichsnavigation, Kontextpfad, Statusbausteine und
 * Speicherleiste als Konvention. Quelle der Gruppen und Reihenfolge ist docs/design/admin/ADMIN_REGISTRY.json;
 * tests/clinic/ui/admin-shell.test.js hält beide gleich. Die Navigation ist keine Berechtigungsquelle:
 * sichtbar ist nur, was die bestehende Probe in templates/admin.html freigibt, und der Server prüft jede Anfrage.
 *
 * Die Speicherleiste ist keine globale SaveBar. Jede Seite bindet sie an genau eine eigene Speichergrenze
 * und meldet «Gespeichert» erst nach bestätigter Antwort (saveStateFor).
 */

/** Sechs Bereiche in Registerreihenfolge; ids sind die Seiten-IDs aus templates/admin.html. */
export const ADMIN_NAV_GROUPS = Object.freeze([
    { id: 'people', label: 'Personen & Zugriff', ids: ['users', 'admin-pools', 'authors', 'directory'] },
    { id: 'workflow', label: 'Diktat & Workflow', ids: ['categories', 'regex', 'columns', 'acceptance'] },
    { id: 'language', label: 'Sprache & Vorlagen', ids: ['vocabulary', 'commands-templates', 'recording-templates', 'asr-profiles'] },
    { id: 'system', label: 'System & Verarbeitung', ids: ['jobs', 'settings', 'models', 'preferences'] },
    { id: 'integrations', label: 'Integrationen', ids: ['import', 'services'] },
    { id: 'reports', label: 'Protokolle & Auswertungen', ids: ['stats', 'activity', 'audit'] },
].map((group) => Object.freeze({ ...group, ids: Object.freeze(group.ids) })));

/**
 * Suchsynonyme nur aus belegten Quellen: frühere Navigationsbeschriftungen (Register currentLabel, R-05)
 * und die Titel der Klinik-Shell-Ansichten #/verwaltung/<slug> (Register additionalMounts, R-01).
 */
export const ADMIN_SEARCH_SYNONYMS = Object.freeze({
    users: ['Benutzer und Rollen'],
    authors: ['Diktierende und Autorenpools'],
    directory: ['Verzeichnis'],
    acceptance: ['Abnahme'],
    'commands-templates': ['Sprachbefehle und Vorlagen'],
    'asr-profiles': ['ASR und Sprachprofile'],
    import: ['Dateien und Geräteimport'],
    activity: ['Diktatverlauf und Statistik', 'Aktivität und Audit'],
});

/** Bereich einer Seite oder null. */
export function adminGroupOf(id) {
    return ADMIN_NAV_GROUPS.find((group) => group.ids.includes(id)) || null;
}

/** Vergleichsform: Kleinschrift, ohne Akzente, ß als ss, Leerraum vereinheitlicht. */
export function normalizeSearch(text) {
    return String(text || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '')
        .toLocaleLowerCase('de-CH').replace(/ß/g, 'ss').replace(/\s+/g, ' ').trim();
}

/**
 * Filtert Admin-Ziele (keine klinischen Daten) nach Beschriftung, Bereich und Synonym.
 * targets: [{ id, label }] – nur die für dieses Konto sichtbaren Ziele. Rückgabe in Eingabereihenfolge.
 */
export function matchAdminTargets(query, targets) {
    const needle = normalizeSearch(query);
    const list = Array.isArray(targets) ? targets : [];
    if (!needle) return list.slice();
    return list.filter((target) => {
        const group = adminGroupOf(target.id);
        const words = [target.label, group && group.label, ...(ADMIN_SEARCH_SYNONYMS[target.id] || [])];
        return words.some((word) => normalizeSearch(word).includes(needle));
    });
}

/** Zustände der Speicherleiste (ADM-05). */
export const SAVE_STATES = Object.freeze(['clean', 'dirty', 'invalid', 'saving', 'saved', 'error', 'unknown', 'conflict', 'forbidden', 'readonly']);

const SAVE_TEXT = Object.freeze({
    clean: 'Keine ungespeicherten Änderungen.',
    dirty: 'Ungespeicherte Änderungen.',
    invalid: 'Bitte die markierten Angaben prüfen. Es wurde nichts gespeichert.',
    saving: 'Wird gespeichert …',
    saved: 'Gespeichert.',
    error: 'Speichern fehlgeschlagen. Ihre Eingaben sind erhalten.',
    unknown: 'Speicherstatus nicht bestätigt. Bitte den aktuellen Stand prüfen, bevor Sie erneut speichern.',
    conflict: 'Inzwischen von anderer Seite geändert. Ihre Eingaben sind erhalten und wurden nicht gespeichert.',
    forbidden: 'Keine Berechtigung zum Speichern. Ihre Eingaben sind erhalten, wurden aber nicht gespeichert.',
    readonly: 'Nur lesen. Änderungen sind hier nicht möglich.',
});

/** Text eines Speicherzustands; «Gespeichert» nennt die bestätigte Version, sofern vorhanden. */
export function saveStateText(state, version) {
    if (state === 'saved' && version !== undefined && version !== null && version !== '') return 'Gespeichert. Version ' + version + '.';
    return SAVE_TEXT[state] || SAVE_TEXT.clean;
}

/**
 * Speicherzustand aus dem Ergebnis einer Mutation (api-client.js beziehungsweise der Admin-Client).
 * Erfolg nur bei bestätigter Antwort; ohne Antwort, bei 408 oder unbekanntem Ergebnis ist der Ausgang unklar.
 */
export function saveStateFor(result) {
    const outcome = result && result.outcome;
    const status = result && Number.isInteger(result.status) ? result.status : null;
    if (outcome === 'ok') return 'saved';
    if (outcome === 'validation') return 'invalid';
    if (outcome === 'conflict') return 'conflict';
    if (outcome === 'permission') return 'forbidden';
    if (outcome === 'network' && status !== null && status !== 408) return 'error';
    return 'unknown';
}

/**
 * Datenstand eines Monitors (ABP-06, ADM-06): Zeitpunkt der letzten bestätigten Antwort. Nach einem Abruffehler
 * bleibt der bisherige Stand sichtbar und ist ausdrücklich als möglicherweise veraltet benannt; ohne früheren
 * Stand gibt es keinen Datenstand (die Seite zeigt dann ihren Ladefehler, keine leere Liste).
 */
export function formatDataStand(at) {
    const date = at instanceof Date ? at : (at ? new Date(at) : null);
    if (!date || Number.isNaN(date.getTime())) return '';
    return date.toLocaleString('de-CH', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

export function dataStandText(at, failed) {
    const when = formatDataStand(at);
    if (!when) return '';
    return failed
        ? 'Aktualisierung fehlgeschlagen. Angezeigt ist der Stand vom ' + when + '; er ist möglicherweise veraltet.'
        : 'Stand: ' + when;
}

const STATUS_CLASS = Object.freeze({ info: 'banner--info', success: 'banner--success', warn: 'banner--warn', danger: 'banner--danger' });
const ALERT_SAVE_STATES = ['invalid', 'error', 'unknown', 'conflict', 'forbidden'];

/** Vue-Komponenten der Shell; Vue ist das globale window.Vue (keine Abhängigkeit beim Import). */
export function createAdminShellComponents(Vue) {
    const { computed } = Vue;

    /** Kontextpfad «Administration › Bereich» über dem Seitentitel; reiner Text, keine Navigation. */
    const AdminBreadcrumb = {
        name: 'AdminBreadcrumb',
        props: { group: { type: String, default: '' } },
        template: `
<p class="cadm-crumb" data-testid="clinic-admin-crumb"><span>Administration</span> <template v-if="group"><span class="cadm-crumb__sep" aria-hidden="true">›</span> <span v-text="group"></span></template></p>`,
    };

    /** Seitenkopf: genau ein H1, höchstens ein kurzer Zweck-Satz, eine Aktionsgruppe (Slot actions). */
    const AdminPageHeader = {
        name: 'AdminPageHeader',
        props: { title: { type: String, required: true }, lead: { type: String, default: '' }, titleId: { type: String, default: null } },
        template: `
<header class="pagehead cadm-pagehead">
  <div>
    <h1 :id="titleId" v-text="title"></h1>
    <p v-if="lead" class="subline" v-text="lead"></p>
  </div>
  <div v-if="$slots.actions" class="head-actions"><slot name="actions"></slot></div>
</header>`,
    };

    /** Statusbaustein: Bedeutung im Text, Farbe nur zusätzlich; Fehler als alert, sonst status. */
    const AdminStatus = {
        name: 'AdminStatus',
        props: { kind: { type: String, default: 'info' }, text: { type: String, default: '' } },
        setup(props) {
            const variant = computed(() => STATUS_CLASS[props.kind] || '');
            const role = computed(() => (props.kind === 'danger' ? 'alert' : 'status'));
            return { variant, role };
        },
        template: `
<p :role="role" :class="variant ? ['banner', variant, 'cadm-status-note'] : 'cadm-state'" :data-kind="kind">
  <span v-if="text" v-text="text"></span><slot></slot>
</p>`,
    };

    /**
     * Speicherleiste einer einzelnen Speichergrenze. Die Seite setzt state; die Leiste speichert nichts selbst.
     * Ereignisse: save, discard, reload (bei unklarem Ausgang oder Konflikt den aktuellen Stand holen).
     */
    const AdminSaveBar = {
        name: 'AdminSaveBar',
        props: {
            state: { type: String, default: 'clean', validator: (value) => SAVE_STATES.includes(value) },
            version: { type: [String, Number], default: null },
            saveLabel: { type: String, default: 'Änderungen speichern' },
            discardLabel: { type: String, default: 'Änderungen verwerfen' },
            reloadLabel: { type: String, default: 'Aktuellen Stand laden' },
        },
        emits: ['save', 'discard', 'reload'],
        setup(props) {
            const text = computed(() => saveStateText(props.state, props.version));
            const alert = computed(() => ALERT_SAVE_STATES.includes(props.state));
            const canSave = computed(() => props.state === 'dirty' || props.state === 'error');
            const canDiscard = computed(() => ['dirty', 'invalid', 'error', 'unknown', 'conflict', 'forbidden'].includes(props.state));
            const canReload = computed(() => props.state === 'unknown' || props.state === 'conflict');
            return { text, alert, canSave, canDiscard, canReload };
        },
        template: `
<div class="cadm-savebar" :data-state="state" data-testid="admin-savebar">
  <p class="cadm-savebar__state" :role="alert ? 'alert' : 'status'" v-text="text"></p>
  <div v-if="state !== 'readonly'" class="cadm-savebar__actions">
    <button v-if="canReload" type="button" class="btn btn--ghost" @click="$emit('reload')" v-text="reloadLabel"></button>
    <button type="button" class="btn btn--ghost" :disabled="!canDiscard" @click="$emit('discard')" v-text="discardLabel"></button>
    <button type="button" class="btn btn--primary" :disabled="!canSave" :aria-busy="state === 'saving' ? 'true' : null"
            @click="$emit('save')" v-text="saveLabel"></button>
  </div>
</div>`,
    };

    return { AdminBreadcrumb, AdminPageHeader, AdminStatus, AdminSaveBar };
}
