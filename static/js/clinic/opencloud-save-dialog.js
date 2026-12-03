import { openCloudSave, nameError } from './opencloud-save.js';

export const OpenCloudSaveDialog = {
    name: 'ClinicOpenCloudSaveDialog',
    props: {
        client: { type: Object, required: true }, dictationId: { type: String, required: true },
        version: { type: String, required: true }, suggestedName: { type: String, required: true },
        basis: String, dirty: Boolean,
    },
    emits: ['edit', 'refresh'],
    setup(props, { emit, expose }) {
        const { ref, reactive, computed, watch, onMounted, onBeforeUnmount, nextTick } = globalThis.Vue;
        const dialog = ref(null);
        const heading = ref(null);
        const listing = ref(null);
        const filename = ref(null);
        const s = reactive({});
        let trigger = null;
        const c = openCloudSave({ state: s, request: (path, options) => props.client.request(path, { timeoutMs: 60000, ...options }),
            source: () => ({ id: props.version, dictationId: props.dictationId, dirty: props.dirty, filename: props.suggestedName }),
            openWindow: () => window.open('about:blank', '_blank', 'popup') });
        const currentPath = computed(() => s.trail.map(p => p.label).join(' / '));
        const invalid = computed(() => nameError(s.filename, s.format));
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
        watch(() => [props.version, props.dirty], () => { if (dialog.value?.open) c.changed(); });
        watch(() => s.page, (page) => { if (['saved', 'checking', 'unconfirmed'].includes(page)) focusHeading(); });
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
        return { s, c, dialog, heading, listing, filename, currentPath, invalid, close, leave, move,
            kind: item => ({ personal: 'Persönliche Ablage', project: 'Gemeinsame Ablage', team: 'Gemeinsame Ablage',
                clinic: 'Gemeinsame Ablage', shared: 'Freigegeben', share: 'Freigegeben', mountpoint: 'Freigegeben' }[item.kind] || '') };
    },
    template: `
<dialog ref="dialog" class="panel oc-save-dialog" aria-labelledby="oc-save-title" @cancel.prevent="close" data-testid="opencloud-dialog">
  <header class="oc-save-head">
    <div><h2 id="oc-save-title" ref="heading" tabindex="-1">{{ s.page === 'saved' ? 'In OpenCloud gespeichert' : 'In OpenCloud speichern' }}</h2>
      <p v-if="basis" class="hint">{{ basis }}</p></div>
  </header>
  <div class="oc-save-body">
    <template v-if="s.page === 'browse'">
      <div class="oc-actions">
        <button type="button" class="button" :disabled="s.busy || !s.back" @click="move(c.back)">← Zurück</button>
        <button type="button" class="button" :disabled="s.busy || !s.here" @click="move(c.up)">↑ Eine Ebene nach oben</button>
      </div>
      <nav class="oc-path" aria-label="Pfadnavigation">
        <button type="button" class="button" :disabled="s.busy || !s.here" @click="move(() => c.navigate(null))">Arbeitsbereiche</button>
        <template v-for="(part, index) in s.trail" :key="part.id"><span aria-hidden="true"> / </span>
          <button type="button" class="button" :disabled="s.busy || index === s.trail.length - 1"
            :aria-current="index === s.trail.length - 1 ? 'location' : null" @click="move(() => c.navigate(part.id))">{{ part.label }}</button>
        </template>
      </nav>
      <section :aria-busy="s.busy" aria-labelledby="oc-list-title">
        <h3 id="oc-list-title" ref="listing" tabindex="-1">{{ s.here ? 'Unterordner' : 'Arbeitsbereiche' }}</h3>
        <p v-if="s.busy" role="status">Ablagen werden geladen …</p>
        <p v-else-if="!s.items.length" class="hint">{{ s.here ? 'Dieser Ordner enthält keine weiteren Unterordner.' : 'Für dieses Konto sind keine Ablagen sichtbar.' }}</p>
        <div v-else class="oc-save-list">
          <button v-for="item in s.items" :key="item.id" type="button" class="button oc-location" :disabled="s.busy"
            @click="move(() => c.navigate(item.id))"><span>{{ item.label }}<small v-if="item.origin_label || kind(item)">{{ item.origin_label || kind(item) }}</small></span>
            <span v-if="item.canWrite !== true" class="hint">Nur lesen</span><span aria-hidden="true">›</span></button>
        </div>
      </section>
      <div class="oc-fields">
        <label>Dateiname<input ref="filename" type="text" autocomplete="off" spellcheck="false" v-model="s.filename"
          :aria-invalid="!!invalid" aria-describedby="oc-filename-hint" data-testid="opencloud-filename"></label>
        <label>Dateiformat<select :value="s.format" @change="c.editFormat($event.target.value)" data-testid="opencloud-format">
          <option value="md">Markdown (.md)</option><option value="docx">Word (.docx)</option></select></label>
      </div>
      <p id="oc-filename-hint" v-show="invalid" class="note warning">{{ invalid }}</p>
      <div class="oc-destination"><strong>Zielordner</strong><p data-testid="opencloud-path">{{ currentPath || 'Bitte wählen Sie einen Arbeitsbereich.' }}</p></div>
      <p v-if="s.here" class="hint">{{ s.here.canWrite ? 'Für die Kopie gelten die Zugriffsrechte dieses Ordners.' : c.readOnlyText }}</p>
    </template>
    <p v-if="s.page === 'loading'" role="status">Verbindung wird geprüft …</p>
    <p v-if="s.page === 'connect' && currentPath">Ausgewähltes Ziel: {{ currentPath }} / {{ s.filename }}</p>
    <p v-if="s.message" role="status" aria-live="polite">{{ s.message }}</p>
    <div v-if="['checking','saved','unconfirmed'].includes(s.page)" class="oc-destination"><strong>{{ s.savedName }}</strong><p>{{ s.savedPath }}</p></div>
  </div>
  <footer class="oc-actions oc-save-foot">
    <button type="button" class="button" :disabled="s.busy && ['sending','checking'].includes(s.page)" @click="close">
      {{ ['sending','checking','saved','unconfirmed'].includes(s.page) ? 'Schliessen' : 'Abbrechen' }}</button>
    <button v-if="s.page === 'browse'" type="button" class="button primary" :disabled="!c.canSave()" @click="c.save()" data-testid="opencloud-save">Speichern</button>
    <button v-if="s.page === 'connect'" type="button" class="button primary" :disabled="s.busy" @click="c.connect()">Persönliches Konto verbinden</button>
    <button v-if="s.page === 'dirty'" type="button" class="button primary" @click="leave('edit')">Zur Bearbeitung</button>
    <button v-if="s.page === 'changed'" type="button" class="button primary" @click="leave('refresh')">Dokument neu laden</button>
    <button v-if="s.page === 'unavailable' || s.page === 'unconfirmed'" type="button" class="button primary" @click="move(c.fresh)">Ablagen neu laden</button>
    <button v-if="s.page === 'checking'" type="button" class="button" :class="{ primary: !s.canRepeat }" :disabled="s.busy" @click="c.check()">Status prüfen</button>
    <button v-if="s.page === 'checking' && s.canRepeat" type="button" class="button primary" :disabled="s.busy" @click="c.repeat()">Gleichen Speicherversuch wiederholen</button>
    <a v-if="s.page === 'saved' && s.openUrl" class="button primary" :href="s.openUrl" target="_blank" rel="noopener noreferrer">In OpenCloud öffnen</a>
  </footer>
</dialog>`,
};
