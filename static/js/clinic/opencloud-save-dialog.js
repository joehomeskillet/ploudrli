import { openCloudSave, nameError } from './opencloud-save.js';

const RESULT = ['sending', 'saved', 'checking', 'unconfirmed'];
const KINDS = {
    personal: ['Persönliche Ablage', 'fa-user'],
    project: ['Gemeinsame Ablage', 'fa-building'], clinic: ['Gemeinsame Ablage', 'fa-building'],
    team: ['Gemeinsame Ablage', 'fa-users'], shared: ['Freigegeben', 'fa-share-nodes'],
    share: ['Freigegeben', 'fa-share-nodes'], mountpoint: ['Freigegeben', 'fa-share-nodes'],
};
const FORMATS = { md: 'Markdown (.md)', docx: 'Word (.docx)' };
const kindLabel = value => Object.hasOwn(KINDS, value) ? KINDS[value][0] : '';
const kindIcon = value => Object.hasOwn(KINDS, value) ? KINDS[value][1] : 'fa-folder';

export const OpenCloudSaveDialog = {
    name: 'ClinicOpenCloudSaveDialog',
    props: {
        client: { type: Object, required: true }, dictationId: { type: String, required: true },
        version: { type: String, required: true }, suggestedName: { type: String, required: true },
        basis: String, dirty: Boolean, sourceTitle: { type: String, default: '' },
    },
    emits: ['edit', 'refresh'],
    setup(props, { emit, expose }) {
        const { ref, reactive, computed, watch, onMounted, onBeforeUnmount, nextTick } = globalThis.Vue;
        const dialog = ref(null);
        const heading = ref(null);
        const listing = ref(null);
        const filename = ref(null);
        const s = reactive({});
        const uid = globalThis.Vue.useId();
        let trigger = null;
        const c = openCloudSave({ state: s, request: (path, options) => props.client.request(path, { timeoutMs: 60000, ...options }),
            source: () => ({ id: props.version, dictationId: props.dictationId, dirty: props.dirty, filename: props.suggestedName }),
            openWindow: () => window.open('about:blank', '_blank', 'popup') });
        const currentPath = computed(() => s.trail.map(p => p.label).join(' / '));
        const conflict = computed(() => s.page === 'browse' && c.hasNameConflict?.());
        const invalid = computed(() => nameError(s.filename, s.format) || (conflict.value
            ? 'In diesem Ordner gibt es bereits eine Datei mit diesem Namen. Ändern Sie den Dateinamen oder wählen Sie einen anderen Ordner.'
            : ''));
        const failedNavigation = computed(() => s.page === 'unavailable' && s.attemptedLocation != null);
        const isResult = computed(() => RESULT.includes(s.page));
        const dismissLocked = computed(() => s.busy && ['sending', 'checking'].includes(s.page));
        const dismissLabel = computed(() => (RESULT.includes(s.page) ? 'Schliessen' : 'Abbrechen'));
        const subtitle = computed(() => {
            const value = (props.sourceTitle || '').trim();
            return value && !isResult.value ? value : '';
        });
        const showSource = computed(() => !isResult.value && Boolean((props.basis || '').trim()));
        const listLabel = computed(() => (s.here ? 'Unterordner' : 'Arbeitsbereiche'));
        const emptyText = computed(() => (s.here
            ? 'Dieser Ordner enthält keine weiteren Unterordner.'
            : 'Für dieses Konto sind keine Ablagen sichtbar.'));
        const targetHint = computed(() => {
            if (!s.here) return '';
            if (s.here.canWrite === true) return 'Für die Kopie gelten die Zugriffsrechte dieses Ordners.';
            if (s.here.canWrite === false) return c.readOnlyText;
            return 'Schreibrechte für diesen Ordner sind nicht angegeben.';
        });
        const targetDescribedBy = computed(() => (targetHint.value ? uid + '-path ' + uid + '-rights' : uid + '-path'));
        const headingText = computed(() => {
            if (s.page === 'saved') return 'Kopie gespeichert';
            if (s.page === 'sending') return 'Kopie wird gespeichert …';
            if (s.page === 'checking' || s.page === 'unconfirmed') return 'Speicherstatus unklar';
            if (failedNavigation.value) return 'Ordner konnte nicht geladen werden';
            return 'Kopie in OpenCloud speichern';
        });
        const fileCaption = computed(() => FORMATS[s.savedFormat] || '');
        const markTone = computed(() => (s.page === 'saved' ? 'ok' : s.page === 'sending' ? 'busy' : 'warn'));
        const markGlyph = computed(() => (s.page === 'saved' ? 'fa-circle-check' : s.page === 'sending' ? 'fa-file' : 'fa-circle-question'));
        const shownName = computed(() => s.savedName || (s.page === 'sending' ? s.filename : ''));
        const shownPath = computed(() => s.savedPath || (s.page === 'sending' ? currentPath.value : ''));
        function rowNote(item) { return item.origin_label || (!s.here ? kindLabel(item.kind) : ''); }
        function focusHeading() { nextTick(() => (listing.value || heading.value)?.focus()); }
        function open(button) {
            if (!dialog.value || dialog.value.open) return;
            trigger = button;
            dialog.value.showModal();
            heading.value?.focus();
            void c.open();
        }
        function close() {
            if (!c.close()) return;
            dialog.value?.close();
            trigger?.focus();
        }
        function leave(action) { close(); emit(action); }
        async function move(fn) {
            await fn();
            if (dialog.value?.open) focusHeading();
        }
        watch(conflict, active => { if (active) nextTick(() => filename.value?.focus()); });
        watch(() => [props.dictationId, props.version, props.dirty], () => { if (dialog.value?.open) c.changed(); });
        watch(() => s.page, (page) => { if (page !== 'browse' && page !== 'loading') focusHeading(); });
        const returned = event => {
            if (event.origin === window.location.origin && event.data?.type === 'ploudrli-opencloud-connected')
                void c.loginReturn(event.source);
        };
        const focused = () => { if (dialog.value?.open) void c.loginReturn(null, true); };
        let watchPopup = null;
        onMounted(() => {
            window.addEventListener('message', returned);
            window.addEventListener('focus', focused);
            watchPopup = window.setInterval(() => { if (dialog.value?.open) void c.loginReturn(null); }, 1000);
        });
        onBeforeUnmount(() => {
            window.clearInterval(watchPopup);
            window.removeEventListener('message', returned);
            window.removeEventListener('focus', focused);
            c.close();
        });
        expose({ open });
        return { s, c, dialog, heading, listing, filename, currentPath, invalid, isResult, dismissLocked, dismissLabel,
            subtitle, showSource, listLabel, emptyText, kindLabel, kindIcon, targetHint, targetDescribedBy, headingText, uid, failedNavigation,
            fileCaption, markTone, markGlyph, shownName, shownPath, rowNote, close, leave, move };
    },
    template: `
<dialog ref="dialog" class="panel oc-save-dialog" :aria-labelledby="uid + '-title'" @cancel.prevent="close" data-testid="opencloud-dialog">
  <header class="oc-save-head">
    <span v-if="isResult" class="oc-mark" :data-tone="markTone" aria-hidden="true"><i class="oc-icon fa-solid" :class="markGlyph"></i></span>
    <div class="oc-save-titles"><h2 :id="uid + '-title'" ref="heading" tabindex="-1">{{ headingText }}</h2>
      <p v-if="subtitle" class="oc-save-subtitle">{{ subtitle }}</p></div>
    <button type="button" class="button oc-close" :disabled="dismissLocked" aria-label="Dialog schliessen" @click="close"><i class="oc-icon fa-solid fa-xmark" aria-hidden="true"></i></button>
  </header>
  <div class="oc-save-body">
    <template v-if="s.page === 'browse'">
      <section class="oc-place" ref="listing" tabindex="-1" :aria-busy="s.busy ? 'true' : 'false'" :aria-label="listLabel">
        <div class="oc-nav">
          <div v-if="s.back || s.here" class="oc-actions">
            <button v-if="s.back" type="button" class="button oc-nav-icon" :disabled="s.busy" aria-label="Zurück" title="Zurück" @click="move(c.back)"><i class="fa-solid fa-arrow-left" aria-hidden="true"></i></button>
            <button v-if="s.here" type="button" class="button oc-nav-icon" :disabled="s.busy" aria-label="Eine Ebene nach oben" title="Eine Ebene nach oben" @click="move(c.up)"><i class="fa-solid fa-arrow-up" aria-hidden="true"></i></button>
          </div>
          <nav class="oc-path" aria-label="Pfadnavigation">
            <button type="button" class="button" :disabled="s.busy || !s.here" :aria-current="s.here ? null : 'location'" @click="move(() => c.navigate(null))">Arbeitsbereiche</button>
            <template v-for="(part, index) in s.trail" :key="part.id">
              <i class="oc-icon oc-sep fa-solid fa-chevron-right" aria-hidden="true"></i>
              <button type="button" class="button" :disabled="s.busy || index === s.trail.length - 1" :aria-current="index === s.trail.length - 1 ? 'location' : null" @click="move(() => c.navigate(part.id))">{{ part.label }}</button>
            </template>
          </nav>
        </div>
        <p v-if="s.busy" class="oc-loading" role="status">Ordner werden geladen …</p>
        <p v-else-if="!s.items.length" class="oc-empty">{{ emptyText }}</p>
        <ul v-else class="oc-save-list">
          <li v-for="item in s.items" :key="item.id"><button type="button" class="button oc-row" :disabled="s.busy" @click="move(() => c.navigate(item.id))">
            <i class="oc-icon fa-solid" :class="s.here ? 'fa-folder' : kindIcon(item.kind)" aria-hidden="true"></i>
            <span class="oc-row-text"><span class="oc-row-name">{{ item.label }}</span><span v-if="rowNote(item)" class="oc-row-note">{{ rowNote(item) }}</span><span v-if="item.canWrite === false" class="oc-row-read">Nur lesen</span></span>
            <i class="oc-icon oc-chevron fa-solid fa-chevron-right" aria-hidden="true"></i>
          </button></li>
        </ul>
      </section>
      <div class="oc-fields">
        <div class="oc-field"><label :for="uid + '-filename'">Dateiname</label>
          <input :id="uid + '-filename'" ref="filename" type="text" autocomplete="off" spellcheck="false" v-model="s.filename" :aria-invalid="invalid ? 'true' : 'false'" :aria-describedby="invalid ? uid + '-error' : null" data-testid="opencloud-filename">
          <p :id="uid + '-error'" class="oc-field-error" role="alert" v-show="invalid">{{ invalid }}</p></div>
        <div class="oc-field"><label :for="uid + '-format'">Dateiformat</label>
          <select :id="uid + '-format'" :value="s.format" :disabled="s.busy" @change="c.editFormat($event.target.value)" data-testid="opencloud-format">
            <option value="md">Markdown (.md)</option><option value="docx">Word (.docx)</option></select></div>
      </div>
      <details v-if="showSource" class="oc-source"><summary>Details zum Ausgangsdokument</summary><p>{{ basis }}</p></details>
    </template>
    <section v-else-if="isResult" class="oc-result">
      <div class="oc-file">
        <i class="oc-icon fa-regular fa-file-lines" aria-hidden="true"></i>
        <div><p v-if="shownName" class="oc-file-name">{{ shownName }}</p><p v-if="shownPath" class="oc-file-path">{{ shownPath }}</p>
          <p v-if="fileCaption || kindLabel(s.savedKind)" class="oc-file-path">{{ [fileCaption, kindLabel(s.savedKind)].filter(Boolean).join(' · ') }}</p></div>
      </div>
      <p v-if="s.page === 'saved'" class="oc-rights">Für die Kopie gelten die Zugriffsrechte dieses Ordners.</p>
    </section>
    <p v-if="s.page === 'loading'" class="oc-loading" role="status">Verbindung wird geprüft …</p>
    <p v-if="s.page === 'connect' && currentPath" class="oc-picked">Ausgewähltes Ziel: {{ currentPath }}<template v-if="s.filename"> / {{ s.filename }}</template></p>
    <div v-if="s.page === 'unavailable'" class="oc-picked">
      <p v-if="failedNavigation">Gewünschter Ort: <strong>{{ s.attemptedLocation }}</strong></p>
      <p v-if="currentPath">{{ s.targetRejected ? 'Abgelehntes Ziel' : 'Zuletzt geöffneter Ordner' }}: <strong>{{ currentPath }}</strong></p>
    </div>
    <p v-if="s.message" class="oc-banner" role="status">{{ s.message }}</p>
  </div>
  <footer class="oc-save-foot">
    <p v-if="dismissLocked" class="oc-lock" role="status">Schliessen ist während des Vorgangs nicht möglich und bricht ihn nicht ab.</p>
    <div v-if="s.page === 'browse'" class="oc-target" aria-live="polite">
      <p class="oc-kicker">{{ s.here ? 'Kopie speichern in' : 'Speicherort' }}</p>
      <p :id="uid + '-path'" class="oc-target-name" data-testid="opencloud-path">{{ currentPath || 'Wählen Sie einen Arbeitsbereich.' }}</p>
      <p v-if="kindLabel(s.targetKind)" class="oc-target-kind"><i class="oc-icon fa-solid" :class="kindIcon(s.targetKind)" aria-hidden="true"></i>{{ kindLabel(s.targetKind) }}</p>
      <p v-if="targetHint" :id="uid + '-rights'" class="oc-rights">{{ targetHint }}</p>
    </div>
    <div class="oc-actions">
      <button type="button" class="button" :disabled="dismissLocked" @click="close">{{ dismissLabel }}</button>
      <button v-if="s.page === 'browse'" type="button" class="button accent" :disabled="!c.canSave()" @click="c.save()" data-testid="opencloud-save" :aria-describedby="targetDescribedBy">Kopie speichern</button>
      <button v-if="s.page === 'connect'" type="button" class="button accent" :disabled="s.busy" @click="c.connect()">Persönliches Konto verbinden</button>
      <button v-if="s.page === 'dirty'" type="button" class="button accent" @click="leave('edit')">Zur Bearbeitung</button>
      <button v-if="s.page === 'changed'" type="button" class="button accent" @click="leave('refresh')">Dokument neu laden</button>
      <button v-if="failedNavigation && s.here" type="button" class="button" @click="move(() => c.navigate(s.location, 'initial'))">Zurück zum geöffneten Ordner</button>
      <button v-if="failedNavigation" type="button" class="button accent" @click="move(c.retryNavigation)">Ordner erneut laden</button>
      <button v-else-if="s.page === 'unavailable' || s.page === 'unconfirmed'" type="button" class="button accent" @click="move(c.fresh)">Ablagen neu laden</button>
      <button v-if="s.page === 'checking'" type="button" class="button" :class="{ accent: !s.canRepeat }" :disabled="s.busy" @click="c.check()">Status prüfen</button>
      <button v-if="s.page === 'checking' && s.canRepeat" type="button" class="button accent" :disabled="s.busy" @click="c.repeat()">Gleichen Speicherversuch wiederholen</button>
      <a v-if="s.page === 'saved' && s.openUrl" class="button accent" :href="s.openUrl" target="_blank" rel="noopener noreferrer">In OpenCloud öffnen</a>
    </div>
  </footer>
</dialog>`,
};
