/**
 * Gemeinsame Admin-Shell (ABP-00, AWP-03): Bereichsnavigation, Kontextpfad, Statusbausteine und
 * Speicherleiste als Konvention. Quelle der Gruppen und Reihenfolge ist docs/design/admin/ADMIN_REGISTRY.json;
 * tests/clinic/ui/admin-shell.test.js hält beide gleich. Die Navigation ist keine Berechtigungsquelle:
 * die Aufrufer übergeben freigegebene Ziele, und der Server prüft jede Anfrage.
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
    { id: 'integrations', label: 'Integrationen', ids: ['import', 'devices', 'services'] },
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
export function adminGroupOf(id, groupId) {
    return ADMIN_NAV_GROUPS.find((group) => groupId ? group.id === groupId : group.ids.includes(id)) || null;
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
        const group = adminGroupOf(target.id, target.groupId);
        const words = [target.label, group && group.label, ...(ADMIN_SEARCH_SYNONYMS[target.id] || [])];
        return words.some((word) => normalizeSearch(word).includes(needle));
    });
}

export const STATISTICS_DENIED = 'Der Diktatverlauf ist für dieses Konto nicht freigegeben. Freigabe erteilt die Klinik-IT.';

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

/** Hash-Führung der Verwaltungsziele (ADM-01), gemeinsam für /admin und die Teamseite: #/<slug> auf Seiten-ID oder null. */
export function adminIdFromHash(slugById, hash) {
    const matched = /^#\/([a-z-]+)$/.exec(String(hash || '').split('?')[0]);
    return (matched && Object.keys(slugById).find((id) => slugById[id] === matched[1])) || null;
}

/** Führt die Adresse auf das Ziel; eine bereits passende Adresse bleibt unverändert. */
export function showAdminHash(slugById, id, { replace = false, win = window } = {}) {
    const slug = slugById[id];
    if (!slug || win.location.hash === '#/' + slug) return;
    win.history[replace ? 'replaceState' : 'pushState'](win.history.state, '', '#/' + slug);
}

/** Rückfrage einer Seite mit ungespeicherten Eingaben (window.__ploudrliFormLeave); ohne Rückfrage wird gewechselt. */
export async function confirmFormLeave(win = window) {
    return typeof win.__ploudrliFormLeave === 'function' ? win.__ploudrliFormLeave() : true;
}

const STATUS_CLASS = Object.freeze({ info: 'banner--info', success: 'banner--success', warn: 'banner--warn', danger: 'banner--danger' });
const ALERT_SAVE_STATES = ['invalid', 'error', 'unknown', 'conflict', 'forbidden'];

/** Seitenkopf: genau ein H1, höchstens ein kurzer Zweck-Satz, eine Aktionsgruppe (Slot actions). */
export const AdminPageHeader = {
    name: 'AdminPageHeader',
    props: { title: { type: String, required: true }, lead: { type: String, default: '' }, titleId: { type: String, default: null } },
    template: `
<header class="pagehead cadm-pagehead">
  <div>
    <h1 :id="titleId" v-text="title"></h1>
    <p v-if="lead" class="subline" v-text="lead"></p>
    <slot name="details"></slot>
  </div>
  <div v-if="$slots.actions" class="head-actions"><slot name="actions"></slot></div>
</header>`,
};

/**
 * Inhaltskarte (Muster aus dem flask-tabler-starter, DM-07): weisse Fläche mit Kopf, Körper und Fusszeile.
 * Kopf nur mit Titel, Slot «head» (Suche, Filter) oder Slot «actions»; «flush» lässt Tabellen und Zeilenlisten
 * bis an den Kartenrand laufen; Slot «footer» trägt Anzahl, Seitennavigation oder die Aktionen derselben
 * Speichergrenze. Mit Titel ist die Karte ein benannter Bereich. Nur v-text, damit die Vorlage auch in einer
 * App mit eigenen Begrenzern kompiliert. Die gleichen Klassen gelten für Vorlagen ohne diese Hülle.
 */
export const AdminCard = {
    name: 'AdminCard',
    props: {
        title: { type: String, default: '' },
        titleId: { type: String, default: null },
        flush: { type: Boolean, default: false },
        tag: { type: String, default: '' },
    },
    template: `
<component :is="tag || (title ? 'section' : 'div')" class="cadm-card cadm-card--zones" :aria-labelledby="title ? titleId : null">
  <header v-if="title || $slots.head || $slots.actions" class="cadm-card__head">
    <h2 v-if="title" :id="titleId" class="cadm-card__title" v-text="title"></h2>
    <slot name="head"></slot>
    <div v-if="$slots.actions" class="cadm-card__tools"><slot name="actions"></slot></div>
  </header>
  <div class="cadm-card__body" :class="{ 'cadm-card__body--flush': flush }"><slot></slot></div>
  <footer v-if="$slots.footer" class="cadm-card__foot"><slot name="footer"></slot></footer>
</component>`,
};

/** Vue-Komponenten der Shell; Vue ist das globale window.Vue (keine Abhängigkeit beim Import). */
export function createAdminShellComponents(Vue) {
    const { computed, nextTick, ref, watch } = Vue;

    /** Kontextpfad «Administration › Bereich» über dem Seitentitel; reiner Text, keine Navigation. */
    const AdminBreadcrumb = {
        name: 'AdminBreadcrumb',
        props: { group: { type: String, default: '' } },
        template: `
<p class="cadm-crumb" data-testid="clinic-admin-crumb"><span>Administration</span> <template v-if="group"><span class="cadm-crumb__sep" aria-hidden="true">›</span> <span v-text="group"></span></template></p>`,
    };

    /** Gemeinsames Layout mit Navigation für Admin, Team und Klinik-Shell. */
    const AdminShell = {
        name: 'AdminShell',
        components: { AdminBreadcrumb },
        props: {
            targets: { type: Array, required: true },
            currentId: { type: String, default: null },
            groupId: { type: String, default: null },
            sectionLabel: { type: String, default: '' },
            probing: { type: Boolean, default: false },
            withheld: { type: Array, default: () => [] },
            // Wenige Ziele (Teamseite): alle Bereiche starten offen, damit kein Ziel hinter einem Bereich steckt.
            expandAll: { type: Boolean, default: false },
        },
        emits: ['open'],
        setup(props, { emit }) {
            const currentGroup = computed(() => adminGroupOf(props.currentId, props.groupId));
            const groups = computed(() => ADMIN_NAV_GROUPS.map((group) => ({
                ...group,
                items: [
                    ...group.ids.map((id) => props.targets.find((target) => !target.groupId && target.id === id)).filter(Boolean),
                    ...props.targets.filter((target) => target.groupId === group.id),
                ],
            })).filter((group) => group.items.length));
            const withheldText = computed(() => 'Für dieses Konto nicht freigegeben: ' + props.withheld.join(', ') + '.');
            const open = (id) => emit('open', id);
            const navExpanded = ref(false);
            const navToggle = ref(null);
            const closeNavigation = () => {
                if (!navExpanded.value) return;
                navExpanded.value = false;
                nextTick(() => navToggle.value?.focus());
            };
            // Areas fold out one by one; the area of the current page is open after a direct call, reload or
            // back/forward, areas opened on purpose stay open. The search filters admin targets only.
            const openGroups = ref(new Set());
            const query = ref('');
            const searchInput = ref(null);
            const searching = computed(() => query.value.trim() !== '');
            const matchedIds = computed(() => new Set(matchAdminTargets(query.value, groups.value.flatMap((g) => g.items)).map((d) => d.id)));
            const showItem = (d) => !searching.value || matchedIds.value.has(d.id);
            const showGroup = (g) => !searching.value || g.items.some(showItem);
            const noMatch = computed(() => searching.value && matchedIds.value.size === 0);
            const isOpen = (id) => searching.value || openGroups.value.has(id);
            const toggleGroup = (id) => {
                if (searching.value) return;
                const next = new Set(openGroups.value);
                if (!next.delete(id)) next.add(id);
                openGroups.value = next;
            };
            const searchSummary = computed(() => {
                if (!searching.value) return '';
                const count = matchedIds.value.size;
                return count === 1 ? '1 passende Seite.' : count ? count + ' passende Seiten.' : 'Keine passende Seite.';
            });
            const resetSearch = () => {
                query.value = '';
                nextTick(() => searchInput.value?.focus());
            };
            const onSearchEscape = (event) => {
                if (!query.value) return;
                event.stopPropagation();
                query.value = '';
            };
            const openFirstMatch = () => {
                const first = searching.value && groups.value.flatMap((g) => g.items).find((d) => matchedIds.value.has(d.id));
                if (!first) return;
                open(first.id);
                closeNavigation();
            };
            watch(() => props.currentId, (id, previous) => {
                const group = currentGroup.value;
                if (group && !openGroups.value.has(group.id)) openGroups.value = new Set(openGroups.value).add(group.id);
                if (previous !== undefined && id !== previous) query.value = '';
            }, { immediate: true });
            // Once, as soon as the permitted targets are known; areas closed afterwards stay closed.
            const stop = props.expandAll && watch(() => !props.probing && groups.value.length, (ready) => {
                if (!ready) return;
                openGroups.value = new Set(groups.value.map((group) => group.id));
                nextTick(() => stop && stop());
            }, { immediate: true });
            return { currentGroup, groups, withheldText, open, navExpanded, navToggle, closeNavigation,
                query, searchInput, showItem, showGroup, isOpen, toggleGroup, searchSummary, noMatch,
                resetSearch, onSearchEscape, openFirstMatch };
        },
        template: `
<section class="cadm" aria-labelledby="clinic-admin-title" data-testid="clinic-admin">
  <header class="cadm-head sr-only">
    <h2 id="clinic-admin-title" class="cadm-head__title">Verwaltung</h2>
  </header>
  <p v-if="probing" role="status" class="cadm-state" data-testid="clinic-admin-probing">Berechtigungen werden geprüft …</p>
  <div v-else class="cadm-layout">
      <div class="cadm-section-nav" :class="{ 'is-expanded': navExpanded }" @keydown.esc="closeNavigation">
        <button ref="navToggle" type="button" class="cadm-nav__item cadm-section-nav__toggle" data-testid="clinic-admin-nav-toggle"
                :aria-expanded="navExpanded" aria-controls="clinic-admin-section-list" @click="navExpanded = !navExpanded">
          <span v-text="sectionLabel ? 'Bereich: ' + sectionLabel : 'Bereich wählen'"></span>
          <i data-clinic-icon="expand-section" aria-hidden="true"></i>
        </button>
        <div id="clinic-admin-section-list" class="cadm-section-nav__panel">
          <div class="cadm-nav__search" role="search" aria-label="Admin-Seiten">
            <label for="clinic-admin-nav-search" class="cadm-nav__search-label">Seite suchen</label>
            <input id="clinic-admin-nav-search" ref="searchInput" v-model="query" type="search" class="field" data-testid="clinic-admin-nav-search"
                   autocomplete="off" spellcheck="false" :placeholder="groups[0] ? 'z. B. ' + groups[0].items[0].label : null" aria-describedby="clinic-admin-nav-search-result"
                   @keydown.esc="onSearchEscape" @keydown.enter.prevent="openFirstMatch">
            <p id="clinic-admin-nav-search-result" class="sr-only" role="status" v-text="searchSummary"></p>
          </div>
          <nav class="cadm-nav" aria-label="Verwaltung" data-testid="clinic-v8-nav"
               @click="$event.target.closest('button.cadm-nav__item, a.cadm-nav__item') && closeNavigation()">
            <div v-for="g in groups" v-show="showGroup(g)" :key="g.id" class="cadm-nav__group" role="group"
                 :aria-labelledby="'cadm-group-' + g.id" :data-testid="'clinic-admin-group-' + g.id">
              <details class="cadm-nav__fold" :open="isOpen(g.id)">
                <summary class="cadm-nav__summary" @click.prevent="toggleGroup(g.id)">
                  <span class="cadm-nav__label" :id="'cadm-group-' + g.id" v-text="g.label"></span>
                  <i class="cadm-nav__chevron" data-clinic-icon="expand-section" aria-hidden="true"></i>
                </summary>
                <div class="cadm-nav__items">
                  <template v-for="d in g.items" :key="d.id">
                    <div v-if="d.system" v-show="showItem(d)" class="cadm-nav__slot" :id="'clinic-admin-system-nav-' + d.id"></div>
                    <button v-else v-show="showItem(d)" type="button" class="cadm-nav__item" :class="{ 'is-active': d.id === currentId }"
                            :aria-current="d.id === currentId ? 'page' : null" :data-testid="(d.policy ? 'clinic-policy-panel-' : d.v8 ? 'clinic-v8-panel-' : 'clinic-panel-') + d.id"
                            @click="open(d.id)"><span v-if="d.v8 && d.id === 'users'" data-testid="admin-tab-clinic" v-text="d.label"></span><span v-else v-text="d.label"></span></button>
                  </template>
                </div>
              </details>
            </div>
            <p v-if="withheld.length" role="status" class="cadm-nav__notice" data-testid="clinic-admin-withheld" v-text="withheldText"></p>
          </nav>
          <div v-if="noMatch" class="cadm-nav__empty" data-testid="clinic-admin-nav-empty">
            <p>Keine passende Seite. Suchbegriff ändern oder Suche zurücksetzen.</p>
            <button type="button" class="btn btn--ghost" @click="resetSearch">Suche zurücksetzen</button>
          </div>
        </div>
      </div>
    <div class="cadm-main">
      <admin-breadcrumb :group="currentGroup ? currentGroup.label : ''"></admin-breadcrumb>
      <slot></slot>
    </div>
  </div>
</section>`,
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

    return { AdminShell, AdminBreadcrumb, AdminPageHeader, AdminStatus, AdminSaveBar, AdminCard };
}
