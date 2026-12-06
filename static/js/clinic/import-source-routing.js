/** Routes files from locally approved devices and dropfolders to an author and pool. */
import { useAdminFormDialog } from './admin-list.js';
import { PRIORITY_OPTIONS } from './dictation-properties-ui.js';

export const LANGUAGE_OPTIONS = Object.freeze([
    Object.freeze({ value: 1031, label: 'Deutsch' }),
    Object.freeze({ value: 2055, label: 'Deutsch (Schweiz)' }),
    Object.freeze({ value: 1033, label: 'Englisch' }),
    Object.freeze({ value: 1036, label: 'Französisch' }),
    Object.freeze({ value: 1040, label: 'Italienisch' }),
]);

const REF_PATTERN = /^[A-Za-z0-9._:@-]{1,128}$/;
const PROFILE_PATTERN = /^[A-Za-z0-9._:@-]{1,36}$/;
const CONTROL_STYLE = '!min-h-12 focus-visible:!outline-ui-text';
const FIELD_STYLE = CONTROL_STYLE + ' !border-ui-text-muted';
const SOURCES_URL = '/imports/sources';

export function priorityLabel(value) {
    return PRIORITY_OPTIONS.find((opt) => opt.value === value)?.label || String(value ?? '');
}

export function languageLabel(value) {
    return LANGUAGE_OPTIONS.find((opt) => opt.value === value)?.label || (value != null ? `Sprache ${value}` : '–');
}

export const ImportSourceRouting = {
    props: {
        client: { type: Object, required: true },
        vue: { type: Object, default: null },
        canConfigureBackup: { type: Boolean, default: false },
    },
    setup(props) {
        const V = props.vue || (typeof window !== 'undefined' ? window.Vue : null);
        const { ref, onMounted, nextTick } = V;
        const access = ref(false), sources = ref([]), authors = ref([]), pools = ref([]);
        const creating = ref(false), choice = ref(null), confirmDeleteId = ref(null);
        const form = ref({}), formElement = ref(null), addButton = ref(null);
        const notice = ref(''), error = ref(''), errorElement = ref(null), busy = ref(false);
        let retry = null, trigger = null;

        function showError(message) {
            error.value = message;
            nextTick(() => errorElement.value?.focus());
        }

        function restoreFocus() {
            const previous = trigger;
            trigger = null;
            if (previous && !error.value) nextTick(() => (previous.isConnected ? previous : addButton.value)?.focus());
        }

        function resetForm(overrides) {
            form.value = {
                source_ref: '',
                approved_root: '',
                target_author_user_id: authors.value.length === 1 ? authors.value[0].id : null,
                target_pool_id: null,
                file_pattern: '*',
                priority: 1,
                language_id: 1031,
                asr_profile_id: '',
                autosend_enabled: false,
                eol_filter_enabled: true,
                ...overrides,
            };
        }

        async function load() {
            const result = await props.client.request(SOURCES_URL);
            if (result.outcome === 'ok') {
                access.value = true;
                sources.value = result.data.items;
                authors.value = result.data.authors;
                pools.value = result.data.pools;
            } else if (result.outcome === 'permission') {
                access.value = false;
            }
        }

        function startForm(item, button) {
            creating.value = !item;
            choice.value = item;
            notice.value = '';
            error.value = '';
            retry = null;
            trigger = button;
            resetForm(item && {
                ...item,
                asr_profile_id: item.asr_profile_id ?? '',
                autosend_enabled: item.autosend_enabled === true,
                eol_filter_enabled: item.eol_filter_enabled !== false,
                allow_source_delete: item.allow_source_delete === true,
                backup_enabled: item.backup_enabled === true,
                backup_folder: item.backup_folder ?? '',
                backup_filename_template: item.backup_filename_template ?? '',
                backup_retention_days: item.backup_retention_days ?? '',
            });
            if (button) nextTick(() => formElement.value?.querySelector('input, select')?.focus());
        }

        function startCreate(button) {
            startForm(null, button);
        }

        function edit(item, button) {
            startForm(item, button);
        }

        function cancelForm() {
            creating.value = false;
            choice.value = null;
            retry = null;
            restoreFocus();
        }

        // Anlegen und Bearbeiten im Dialog (Owner 2026-12-04: keine springenden Bereiche). Ohne watch (Test-Attrappe)
        // gibt es keinen Dialog, nur den Zustand.
        const { dialog: formDialog, cancel: cancelDialog } = typeof V.watch === 'function'
            ? useAdminFormDialog(V, () => creating.value || Boolean(choice.value), () => {
                if (busy.value) return;
                error.value = '';
                cancelForm();
            })
            : { dialog: ref(null), cancel: () => {} };

        function onAuthorChange() {
            form.value.target_pool_id = null;
        }

        function askRemove(item, button) {
            if (busy.value || item.source_kind !== 'folder') return;
            confirmDeleteId.value = item.id;
            notice.value = '';
            error.value = '';
            trigger = button;
            if (button) nextTick(() => button.closest('[data-source-id]')
                ?.querySelector('[data-testid="cancel-remove-dropfolder"]')?.focus());
        }

        function cancelRemove() {
            confirmDeleteId.value = null;
            restoreFocus();
        }

        async function confirmRemove(item) {
            if (busy.value || confirmDeleteId.value !== item.id || item.source_kind !== 'folder') return;
            busy.value = true;
            notice.value = '';
            error.value = '';
            try {
                const removed = await props.client.request(SOURCES_URL + '/' + encodeURIComponent(item.id), {
                    method: 'DELETE',
                });
                if (removed.outcome === 'ok') {
                    sources.value = sources.value.filter((source) => source.id !== item.id);
                    await load();
                    notice.value = 'Ordnerkonfiguration entfernt.';
                } else if (removed.outcome === 'permission') {
                    showError('Sie dürfen diese Einstellung nicht entfernen, oder das Löschen von Quelldateien ist noch eingeschaltet.');
                } else {
                    await load();
                    showError('Das Entfernen konnte nicht bestätigt werden. Bitte prüfen Sie die Liste.');
                }
            } finally {
                busy.value = false;
                cancelRemove();
            }
        }

        async function save() {
            if (busy.value || (!creating.value && !choice.value)) return;
            notice.value = '';
            error.value = '';
            const isCreate = creating.value;
            const item = choice.value;
            const isFolder = isCreate || item?.source_kind === 'folder';
            const draft = form.value;
            const name = draft.source_ref.trim();
            const root = draft.approved_root?.trim() || '';
            const profileId = draft.asr_profile_id.trim();
            const folderOptions = {
                approved_root: root, file_pattern: draft.file_pattern?.trim() || '*',
                priority: draft.priority, language_id: draft.language_id, asr_profile_id: profileId || null,
            };
            const targetChanged = isCreate || draft.target_author_user_id !== item.target_author_user_id
                || draft.target_pool_id !== item.target_pool_id;
            const folderChanged = isFolder && (isCreate || Object.entries(folderOptions).some(([key, value]) => {
                if (key === 'asr_profile_id') return (item[key] || null) !== value;
                if (key === 'file_pattern') return (item[key] || '*') !== value;
                return item[key] !== value;
            }));
            const cleanupChanged = item?.can_set_source_delete
                && (draft.allow_source_delete === true) !== (item.allow_source_delete === true);

            if (isCreate && !REF_PATTERN.test(name)) {
                showError('Geben Sie einen Kurznamen ohne Leerzeichen ein. Erlaubt sind A–Z, a–z, Zahlen und . _ - : @');
                return;
            }
            if (folderChanged && !root) {
                showError('Bitte geben Sie einen Ordnerpfad an.');
                return;
            }
            if (targetChanged && draft.target_author_user_id == null) {
                showError('Bitte wählen Sie eine Person aus.');
                return;
            }
            if (folderChanged && profileId && !PROFILE_PATTERN.test(profileId)) {
                showError('Die Profilkennung darf höchstens 36 Zeichen (Buchstaben, Zahlen, . _ - : @) enthalten.');
                return;
            }

            const body = {};
            if (targetChanged) {
                Object.assign(body, {
                    target_author_user_id: draft.target_author_user_id, target_pool_id: draft.target_pool_id,
                });
            }
            if (folderChanged) Object.assign(body, folderOptions);
            let backupChanged = false;
            let url = SOURCES_URL;
            const options = { method: isCreate ? 'POST' : 'PUT', body };
            if (isCreate) {
                Object.assign(body, { source_kind: 'folder', source_ref: name });
            } else {
                if (cleanupChanged) body.allow_source_delete = draft.allow_source_delete === true;
                if (draft.autosend_enabled !== (item.autosend_enabled === true)) {
                    body.autosend_enabled = draft.autosend_enabled;
                }
                if (draft.eol_filter_enabled !== (item.eol_filter_enabled !== false)) {
                    body.eol_filter_enabled = draft.eol_filter_enabled;
                }
                const fieldCount = Object.keys(body).length;
                if (props.canConfigureBackup) {
                    if (draft.backup_enabled !== (item.backup_enabled === true)) body.backup_enabled = draft.backup_enabled;
                    if (draft.backup_enabled) {
                        const folder = draft.backup_folder.trim();
                        if (!item.backup_folder) {
                            if (!folder) {
                                showError('Bitte geben Sie einen freigegebenen Ordner für die Sicherungskopien ein.');
                                return;
                            }
                            body.backup_folder = folder;
                        }
                        const days = draft.backup_retention_days === '' ? null : Number(draft.backup_retention_days);
                        if (days !== null && (!Number.isInteger(days) || days < 1 || days > 36500)) {
                            showError('Bitte geben Sie eine ganze Zahl von 1 bis 36 500 Tagen ein oder lassen Sie das Feld leer.');
                            return;
                        }
                        const template = draft.backup_filename_template.trim();
                        if (template !== (item.backup_filename_template ?? '')) body.backup_filename_template = template;
                        if (days !== (item.backup_retention_days ?? null)) body.backup_retention_days = days;
                    }
                }
                backupChanged = Object.keys(body).length > fieldCount;
                if (!Object.keys(body).length) {
                    notice.value = 'Keine Änderungen zum Speichern.';
                    return;
                }
                url += '/' + encodeURIComponent(item.id);
                body.expected_version = item.policy_version;
                const signature = JSON.stringify(body);
                if (retry?.signature !== signature) retry = { signature, key: globalThis.crypto.randomUUID() };
                options.idempotencyKey = retry.key;
            }
            busy.value = true;
            let close = false;
            try {
                const saved = await props.client.request(url, options);
                if (saved.outcome === 'ok') {
                    close = true;
                    sources.value = isCreate ? [...sources.value, saved.data]
                        : sources.value.map((source) => source.id === item.id ? saved.data : source);
                    await load();
                    notice.value = backupChanged && !(targetChanged || folderChanged || cleanupChanged)
                        ? 'Sicherungseinstellungen gespeichert.' : (isCreate ? 'Ordner angelegt.'
                        : isFolder ? 'Ordnerkonfiguration gespeichert.' : 'Importzuordnung gespeichert.')
                        + (cleanupChanged ? ' Einstellung zum Löschen gespeichert.' : '');
                } else if (saved.outcome === 'conflict') {
                    if (isCreate) {
                        showError('Ein Ordner mit diesem Namen existiert bereits.');
                    } else {
                        close = true;
                        await load();
                        showError(backupChanged ? 'Die Quelle wurde inzwischen geändert. Bitte erneut auswählen.'
                            : 'Die Zuordnung wurde inzwischen geändert. Bitte erneut auswählen.');
                    }
                } else if (saved.outcome === 'permission') {
                    showError(isFolder ? 'Der Ordnerpfad ist nicht freigegeben oder Ihnen fehlt die Berechtigung.'
                        : 'Ihnen fehlt die Berechtigung.');
                } else if (saved.outcome === 'validation') {
                    showError('Bitte prüfen Sie Ihre Eingaben.');
                } else if (isCreate) {
                    await load();
                    showError('Das Anlegen konnte nicht bestätigt werden. Bitte prüfen Sie die Liste.');
                } else {
                    showError('Das Speichern konnte nicht bestätigt werden. Bitte versuchen Sie es erneut.');
                }
            } finally {
                busy.value = false;
                if (close) cancelForm();
            }
        }

        function authorName(id) {
            return authors.value.find((a) => a.id === id)?.name || 'Bestehende Zuordnung';
        }

        function poolName(id) {
            if (!id) return 'Keine Gruppe vorgegeben';
            return pools.value.find((p) => p.id === id)?.name || 'Bestehende Zuordnung';
        }

        onMounted(load);
        return {
            formDialog, cancelDialog, access, sources, authors, pools, creating, choice, confirmDeleteId, form,
            notice, error, errorElement, busy, formElement, addButton, controlStyle: CONTROL_STYLE, fieldStyle: FIELD_STYLE,
            priorityOptions: PRIORITY_OPTIONS, languageOptions: LANGUAGE_OPTIONS,
            startCreate, edit, cancelForm, onAuthorChange, askRemove, cancelRemove, confirmRemove,
            save, authorName, poolName, priorityLabel, languageLabel,
        };
    },
    template: `
    <section v-if="access" class="cadm-card cadm-card--zones" aria-labelledby="source-routing-title" data-testid="import-source-routing">
      <header class="cadm-card__head">
        <h2 id="source-routing-title" class="cadm-card__title">Importzuordnung</h2>
        <div class="cadm-card__tools">
          <button v-show="!confirmDeleteId" ref="addButton" type="button" class="primary !text-ui-surface"
                  :class="controlStyle" data-testid="add-dropfolder" :disabled="busy" @click="startCreate($event.currentTarget)">
            Ordner hinzufügen
          </button>
        </div>
      </header>

      <div class="cadm-card__body cadm-card__body--flush">
      <p v-if="notice" role="status" class="note" data-testid="source-routing-notice">{{ notice }}</p>
      <p v-if="error && !creating && !choice" ref="errorElement" role="alert" tabindex="-1" class="note warning" data-testid="source-routing-error">{{ error }}</p>

      <dialog ref="formDialog" class="clinic-dialog" aria-labelledby="isr-form-title" @cancel.prevent="cancelDialog()">
      <form v-if="creating || choice" ref="formElement" @submit.prevent="save" novalidate
            :data-testid="creating ? 'dropfolder-create-form' : 'source-edit-form'" aria-labelledby="isr-form-title">
        <header class="clinic-dialog__head"><div class="clinic-dialog__titles">
          <h2 id="isr-form-title" class="clinic-dialog__title break-words">{{ creating ? 'Neuer Eingangsordner' : choice.source_ref }}</h2>
        </div></header>
        <div class="clinic-dialog__body">
        <p v-if="error" ref="errorElement" role="alert" tabindex="-1" class="clinic-dialog__error" data-testid="source-routing-error">{{ error }}</p>
        <div class="field-grid items-start">
          <div v-if="creating" class="field min-w-0">
            <label for="isr-name">Kurzname</label>
            <input id="isr-name" v-model="form.source_ref" :disabled="busy" :class="fieldStyle"
                   maxlength="128" autocomplete="off" autocapitalize="off" spellcheck="false" aria-describedby="isr-name-hint" required>
            <small id="isr-name-hint">Zum Beispiel labor-eingang, ohne Leerzeichen.</small>
          </div>
          <div v-if="creating || choice.source_kind === 'folder'" class="field min-w-0" :class="{ full: !creating }">
            <label for="isr-root">Ordnerpfad</label>
            <input id="isr-root" v-model="form.approved_root" :disabled="busy" :class="fieldStyle"
                   maxlength="1024" autocomplete="off" autocapitalize="off" spellcheck="false" aria-describedby="isr-root-hint" required>
            <small id="isr-root-hint">Verwenden Sie einen von der Klinik freigegebenen Pfad.</small>
          </div>
          <div class="field min-w-0">
            <label for="isr-author">{{ choice?.source_kind === 'device' ? 'Importautor' : 'Diktiert von' }}</label>
            <select id="isr-author" v-model="form.target_author_user_id" :disabled="busy" :class="fieldStyle"
                    required @change="onAuthorChange">
              <option :value="null" disabled>Bitte Person wählen</option>
              <option v-if="form.target_author_user_id && !authors.some(a => a.id === form.target_author_user_id)"
                      :value="form.target_author_user_id" disabled>Bestehende Zuordnung</option>
              <option v-for="person in authors" :key="person.id" :value="person.id">{{ person.name }}</option>
            </select>
          </div>
          <div class="field min-w-0">
            <label for="isr-pool">{{ choice?.source_kind === 'device' ? 'Autorenpool' : 'Autorengruppe' }}</label>
            <select id="isr-pool" v-model="form.target_pool_id" :disabled="busy" :class="fieldStyle">
              <option :value="null">{{ choice?.source_kind === 'device' ? 'Ohne Poolvorgabe' : 'Keine Gruppe vorgeben' }}</option>
              <option v-if="form.target_pool_id && !pools.some(p => p.author_id === form.target_author_user_id && p.id === form.target_pool_id)"
                      :value="form.target_pool_id" disabled>Bestehende Zuordnung</option>
              <option v-for="p in pools.filter(p => p.author_id === form.target_author_user_id)" :key="p.id" :value="p.id">{{ p.name }}</option>
            </select>
          </div>
          <template v-if="creating || choice.source_kind === 'folder'">
            <div class="field min-w-0">
              <label for="isr-pattern">Dateimuster</label>
              <input id="isr-pattern" v-model="form.file_pattern" :disabled="busy" :class="fieldStyle"
                     maxlength="255" autocomplete="off" autocapitalize="off" spellcheck="false" aria-describedby="isr-pattern-hint">
              <small id="isr-pattern-hint">* für alle Dateien, *.ds2 für Dateien mit der Endung .ds2.</small>
            </div>
            <div class="field min-w-0">
              <label for="isr-priority">Priorität</label>
              <select id="isr-priority" v-model="form.priority" :disabled="busy" :class="fieldStyle">
                <option v-for="opt in priorityOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
              </select>
            </div>
            <div class="field min-w-0">
              <label for="isr-language">Sprache</label>
              <select id="isr-language" v-model="form.language_id" :disabled="busy" :class="fieldStyle">
                <option v-if="!languageOptions.some(l => l.value === form.language_id)" :value="form.language_id">{{ languageLabel(form.language_id) }}</option>
                <option v-for="lang in languageOptions" :key="lang.value" :value="lang.value">{{ lang.label }}</option>
              </select>
            </div>
            <div class="field min-w-0">
              <label for="isr-profile">Spracherkennungsprofil (optional)</label>
              <input id="isr-profile" v-model="form.asr_profile_id" :disabled="busy" :class="fieldStyle"
                     maxlength="36" autocomplete="off" autocapitalize="off" spellcheck="false" aria-describedby="isr-profile-hint">
              <small id="isr-profile-hint">Leer lassen für die Standardeinstellung oder Profilkennung eingeben.</small>
            </div>
          </template>
          <div v-if="choice?.can_set_source_delete" class="field full">
            <label class="inline-flex min-h-12 items-center gap-2">
              <input v-model="form.allow_source_delete" type="checkbox" class="focus-visible:outline-ui-text"
                     :disabled="busy" aria-describedby="source-delete-hint">
              Automatisches Löschen von dieser Quelle erlauben
            </label>
            <p id="source-delete-hint" class="hint">Nur wenn das Löschen beim Import gewählt wurde und Ploudrli die sichere Übernahme und Sicherung bestätigt hat.</p>
          </div>
        </div>
        <div v-if="choice" class="mt-3 flex flex-wrap gap-x-4" aria-describedby="isr-autosend-hint">
          <label class="inline-label min-h-12">
            <input id="isr-autosend" type="checkbox" class="focus-visible:!outline-ui-text"
                   v-model="form.autosend_enabled" :disabled="busy"
                   aria-describedby="isr-autosend-hint"> Automatisch versenden
          </label>
          <label class="inline-label min-h-12">
            <input id="isr-eol-filter" type="checkbox" class="focus-visible:!outline-ui-text"
                   v-model="form.eol_filter_enabled" :disabled="busy"
                   aria-describedby="isr-autosend-hint"> Nur beendete Diktate (EOL)
          </label>
          <p id="isr-autosend-hint" class="hint full">Standard: Automatisch versenden aus, Nur beendete Diktate an. Die beiden Schalter wirken unabhängig. Ohne «Nur beendete Diktate» werden auch Aufnahmen ohne Ende-Markierung übernommen. Sie gelten trotzdem nicht als beendet.</p>
        </div>
        <fieldset v-if="choice && canConfigureBackup" :disabled="busy" class="mt-3 min-w-0">
          <legend class="font-semibold">Sicherungskopien</legend>
          <label class="inline-label min-h-12">
            <input v-model="form.backup_enabled" type="checkbox" name="backup_enabled" data-testid="backup-enabled" class="focus-visible:!outline-ui-text">
            Beim Import eine Sicherungskopie erstellen
          </label>
          <div v-if="form.backup_enabled" class="field-grid items-start">
            <div v-if="!choice.backup_folder" class="field min-w-0 full">
              <label for="source-backup-folder">Freigegebener Ordner für Sicherungskopien</label>
              <input id="source-backup-folder" v-model="form.backup_folder" type="text" name="backup_folder" data-testid="backup-folder" :class="fieldStyle"
                     maxlength="1024" autocomplete="off" aria-describedby="source-backup-folder-help" required>
              <small id="source-backup-folder-help">Pfad zu einem freigegebenen Ordner ausserhalb des Importordners.</small>
            </div>
            <div class="field min-w-0">
              <label for="source-backup-template">Muster für den Dateinamen</label>
              <input id="source-backup-template" v-model="form.backup_filename_template" type="text" name="backup_filename_template" data-testid="backup-template" :class="fieldStyle"
                     maxlength="255" placeholder="%A_%T" aria-describedby="source-backup-template-help">
              <small id="source-backup-template-help">%A steht für Autor, %T für Titel. Leer lassen, um den Originalnamen als Grundlage zu verwenden.</small>
            </div>
            <div class="field min-w-0">
              <label for="source-backup-days">Aufbewahrungsfrist in Tagen</label>
              <input id="source-backup-days" v-model.number="form.backup_retention_days" type="number" name="backup_retention_days" data-testid="backup-days" :class="fieldStyle"
                     min="1" max="36500" step="1" aria-describedby="source-backup-days-help">
              <small id="source-backup-days-help">Leer lassen für keine Frist.</small>
            </div>
          </div>
        </fieldset>
        </div>
        <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
          <button type="button" class="button" :class="controlStyle" :data-testid="creating ? 'cancel-new-dropfolder' : null" :disabled="busy"
                  @click="error = ''; cancelForm()">Abbrechen</button>
          <button type="submit" class="button accent" :class="controlStyle"
                  :data-testid="creating ? 'save-new-dropfolder' : null" :disabled="busy">
            {{ creating ? 'Ordner anlegen' : 'Speichern' }}
          </button>
        </div></footer>
      </form>
      </dialog>

      <div v-if="!sources.length && !creating" class="cadm-list-state cadm-list-state--block" data-list-state="empty">
        <i class="cadm-list-state__icon" data-clinic-icon="empty" aria-hidden="true"></i>
        <p class="cadm-list-state__title" data-testid="source-routing-empty">Keine Geräte oder Ordner eingerichtet.</p>
        <p>Mit «Ordner hinzufügen» richten Sie den ersten Eingangsordner ein.</p>
      </div>

      <ul v-if="sources.length" class="cadm-rows">
      <li v-for="source in sources" :key="source.id" :data-source-id="source.id">
        <div class="cadm-row__main"><h3>{{ source.source_ref }}</h3></div>
        <span class="tag">{{ source.source_kind === 'device' ? 'Gerät' : 'Ordner' }}</span>
        <button type="button" class="btn btn--ghost cadm-icon-btn" :class="controlStyle"
                :aria-label="source.source_kind === 'device' ? 'Gerät ' + source.source_ref + ' zuordnen' : 'Ordner ' + source.source_ref + ' bearbeiten'"
                :title="source.source_kind === 'device' ? 'Gerät zuordnen' : 'Ordner bearbeiten'"
                :disabled="busy || creating || !!choice || !!confirmDeleteId" @click="edit(source, $event.currentTarget)">
          <i data-clinic-icon="edit" aria-hidden="true"></i>
        </button>
        <button v-if="source.source_kind === 'folder'" v-show="confirmDeleteId !== source.id" type="button" class="btn btn--ghost"
                :class="controlStyle" data-testid="remove-dropfolder" :disabled="busy || creating || !!choice || !!confirmDeleteId"
                @click="askRemove(source, $event.currentTarget)">
          Konfiguration entfernen
        </button>

        <div v-if="confirmDeleteId === source.id" role="region" aria-label="Entfernen bestätigen"
             class="note warning break-words cadm-row__full" data-testid="confirm-remove-box">
          <p>Import für „{{ source.source_ref }}“ beenden? Die Dateien im Ordner bleiben erhalten.</p>
          <div class="actions">
            <button type="button" :class="controlStyle" data-testid="cancel-remove-dropfolder" :disabled="busy" @click="cancelRemove">Abbrechen</button>
            <button type="button" class="!text-brand-accent" :class="controlStyle" data-testid="confirm-remove-dropfolder" :disabled="busy" @click="confirmRemove(source)">Ja, entfernen</button>
          </div>
        </div>

        <div class="cadm-row__full">
          <p class="note break-words">{{ source.source_kind === 'device' ? 'Importautor' : 'Diktiert von' }} · {{ authorName(source.target_author_user_id) }}</p>
          <p class="note" :data-testid="'autosend-state-' + source.source_ref">Automatisch versenden: {{ source.autosend_enabled === true ? 'an' : 'aus' }}</p>
          <p class="note" :data-testid="'eol-filter-state-' + source.source_ref">Nur beendete Diktate (EOL): {{ source.eol_filter_enabled !== false ? 'an' : 'aus' }}</p>
          <p v-if="source.can_set_source_delete" class="note" :data-testid="'source-delete-state-' + source.source_ref">Automatisches Löschen: {{ source.allow_source_delete === true ? 'erlaubt' : 'aus' }}</p>
          <p v-if="canConfigureBackup" class="note" data-testid="backup-expiry">
            <strong>Nächster Ablauf: </strong>
            <span v-if="!source.backup_enabled">Sicherungskopien ausgeschaltet.</span>
            <span v-else-if="source.backup_retention_days == null">Keine Aufbewahrungsfrist festgelegt.</span>
            <span v-else>Datum nicht verfügbar. Aufbewahrungsfrist: {{ source.backup_retention_days }} {{ source.backup_retention_days === 1 ? 'Tag' : 'Tage' }}.</span>
          </p>
          <dl v-if="source.source_kind === 'folder'" class="cadm-terms" :data-testid="'folder-details-' + source.source_ref">
            <div><dt>Ordnerpfad</dt><dd class="min-w-0 break-words">{{ source.approved_root }}</dd></div>
            <div><dt>Autorengruppe</dt><dd class="min-w-0 break-words">{{ poolName(source.target_pool_id) }}</dd></div>
            <div><dt>Dateimuster</dt><dd class="min-w-0 break-words">{{ source.file_pattern || '*' }}</dd></div>
            <div><dt>Priorität</dt><dd>{{ priorityLabel(source.priority) }}</dd></div>
            <div><dt>Sprache</dt><dd>{{ languageLabel(source.language_id) }}</dd></div>
            <div><dt>Sprachprofil</dt><dd class="min-w-0 break-words">{{ source.asr_profile_id || 'Standard' }}</dd></div>
          </dl>
        </div>
      </li>
      </ul>
      </div>
      <footer class="cadm-card__foot">
        <p>{{ sources.length }} {{ sources.length === 1 ? 'Quelle' : 'Quellen' }}</p>
      </footer>
    </section>`,
};
