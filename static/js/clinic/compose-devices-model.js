/**
 * Reine Lesarten und die Vorlage der Diktiergeräte-Seite (DM-05).
 * Kein Kennwortfeld und kein Auftrag aus dieser Oberfläche.
 */

const DEVIATION = new Set(['drifted', 'unknown', 'unsupported', 'in_progress']);
const FAILED_OUTCOME = new Set(['failed', 'refused', 'unknown', 'partially_applied']);
const MINUTES = [5, 10, 15, 30];
const CAPTIONS = [
    ['author_list', 'Autorenliste'],
    ['recording_encryption', 'Verschlüsselung'],
    ['power_saving', 'Energiesparen'],
];

export const SYNC_LABEL = Object.freeze({
    in_sync: 'Stimmt überein',
    drifted: 'Weicht ab',
    not_read: 'Noch nicht gelesen',
    in_progress: 'Wird übertragen',
    unknown: 'Unklar',
    no_profile: 'Keine Vorgabe',
    unsupported: 'Kann dieses Gerät nicht',
});

const JOB_KIND = Object.freeze({
    read_state: 'Stand gelesen',
    apply_settings: 'Einstellungen',
    update_firmware: 'Gerätesoftware',
});

const OUTCOME_TEXT = Object.freeze({
    applied: 'übertragen',
    unchanged: 'übertragen',
    partially_applied: 'teilweise übertragen',
    refused: 'nicht übertragen',
    failed: 'nicht übertragen, der vorherige Stand bleibt',
    unknown: 'Verbindung abgebrochen',
});

const FW_LABEL = Object.freeze({
    equal: 'aktuell',
    older: 'älter',
    newer: 'neuer als vorgesehen',
    unknown: 'unbekannt',
});

export const syncLabel = (status) => SYNC_LABEL[status] || 'Unklar';

export function personLabel(device) {
    const rows = (device && device.assignments) || [];
    if (!rows.length) return 'Noch niemand zugeordnet';
    if (device.assignment_kind === 'shared' || rows.length > 1) return `Geteilt (${rows.length} Personen)`;
    return rows[0].display_name || 'Person ohne Namen';
}

/** List and detail share this reading. A failed apply job wins over a matching stand. */
export function transferLabel(device) {
    const row = device || {};
    const apply = (row.jobs || []).find((job) => job && job.kind === 'apply_settings');
    const outcome = apply && apply.result && apply.result.outcome;
    if (apply && (apply.status === 'OPEN' || apply.status === 'CLAIMED')) return 'ausstehend';
    const live = (row.active_jobs || []).some((job) => job && (job.status === 'OPEN' || job.status === 'CLAIMED'));
    if (!apply && (live || row.sync_status === 'in_progress')) return 'ausstehend';
    if (apply && (apply.status === 'FAILED' || apply.status === 'UNKNOWN' || FAILED_OUTCOME.has(outcome))) return 'fehlgeschlagen';
    if (row.sync_status === 'unknown') return 'fehlgeschlagen';
    if (row.sync_status === 'in_sync') return 'übertragen';
    return 'Noch keine Übertragung';
}

export function jobPhrase(job) {
    const kind = JOB_KIND[job && job.kind] || 'Auftrag';
    const outcome = job && job.result && job.result.outcome;
    if (!job) return 'Auftrag: unklar';
    if (job.status === 'OPEN' || job.status === 'CLAIMED') return `${kind}: ausstehend`;
    if (job.status === 'CANCELLED') return `${kind}: abgebrochen`;
    if (job.status === 'FAILED' || job.status === 'UNKNOWN' || FAILED_OUTCOME.has(outcome)) {
        return `${kind}: fehlgeschlagen. ${OUTCOME_TEXT[outcome] || 'Nicht übertragen.'}`;
    }
    if (job.status === 'DONE') return `${kind}: ${OUTCOME_TEXT[outcome] || 'übertragen'}`;
    return `${kind}: unklar`;
}

export function sortDevices(items) {
    return (items || [])
        .map((device, index) => ({ device, index }))
        .sort((a, b) => Number(!!b.device.newly_detected) - Number(!!a.device.newly_detected) || a.index - b.index)
        .map((row) => row.device);
}

export function authorMismatchText(device) {
    if (!device || !device.author_mismatch) return '';
    const assigned = device.assigned_author || 'kein Kürzel';
    return `Das Gerät meldet «${device.reported_author || ''}». Zugeordnet ist «${assigned}».`;
}

export function filterDevices(items, query, onlyDeviations) {
    const needle = String(query || '').trim().toLowerCase();
    return (items || []).filter((device) => {
        if (onlyDeviations && !DEVIATION.has(device.sync_status) && !device.author_mismatch) return false;
        if (!needle) return true;
        const parts = [device.label, device.serial, device.device_type, device.last_station_name, personLabel(device)];
        for (const row of device.assignments || []) parts.push(row.display_name);
        return parts.filter(Boolean).join('\n').toLowerCase().includes(needle);
    });
}

export function assignmentError(kind, userIds) {
    const count = (userIds || []).length;
    if (kind === 'personal' && count !== 1) return 'Wählen Sie genau eine Person.';
    if (kind === 'shared' && count === 1) return 'Ein geteiltes Gerät braucht keine Person oder mindestens zwei.';
    if (kind !== 'personal' && kind !== 'shared') return 'Wählen Sie, ob das Gerät einer Person oder mehreren gehört.';
    return '';
}

export function profileDraft(device) {
    const settings = (device && device.desired && device.desired.settings) || {};
    const authors = (settings.author_list && settings.author_list.authors) || [];
    return {
        name: (device && device.desired && device.desired.name) || '',
        authors: authors.join(', '),
        defaultAuthor: (settings.author_list && settings.author_list.default) || '',
        minutes: (settings.power_saving && settings.power_saving.standby_after_minutes) || 15,
    };
}

export function settingsFromDraft(draft) {
    const source = draft || {};
    const authors = String(source.authors || '').split(',').map((part) => part.trim()).filter(Boolean);
    if (authors.length !== new Set(authors).size) return { error: 'Ein Autorenkürzel kommt doppelt vor.' };
    if (authors.some((code) => code.length > 255)) return { error: 'Ein Autorenkürzel ist zu lang.' };
    let standard = String(source.defaultAuthor || '').trim();
    if (!authors.length) standard = '';
    else if (!standard && authors.length === 1) standard = authors[0];
    else if (!standard) return { error: 'Bei mehreren Kürzeln braucht es ein Standardkürzel.' };
    else if (!authors.includes(standard)) return { error: 'Das Standardkürzel muss in der Autorenliste stehen.' };
    const minutes = Number(source.minutes);
    if (!MINUTES.includes(minutes)) return { error: 'Wählen Sie 5, 10, 15 oder 30 Minuten.' };
    const name = String(source.name || '').trim();
    if (!name) return { error: 'Die Vorgabe braucht einen Namen.' };
    return {
        name,
        settings: {
            author_list: { authors, default: authors.length ? standard : null },
            recording_encryption: { enabled: false },
            power_saving: { standby_after_minutes: minutes },
        },
    };
}

function settingText(key, value) {
    if (!value) return '—';
    if (key === 'author_list') return (value.authors || []).join(', ') || 'Keine';
    if (key === 'recording_encryption') return value.enabled ? 'Ein' : 'Aus';
    return value.standby_after_minutes ? `${value.standby_after_minutes} Minuten` : '—';
}

function sameSetting(key, want, got) {
    if (!want && !got) return true;
    if (!want || !got) return false;
    if (key === 'author_list') {
        return JSON.stringify(want.authors || []) === JSON.stringify(got.authors || [])
            && (want.default || null) === (got.default || null);
    }
    if (key === 'recording_encryption') return !!want.enabled === !!got.enabled;
    return want.standby_after_minutes === got.standby_after_minutes;
}

export function settingRows(device) {
    const desired = (device && device.desired && device.desired.settings) || {};
    const actual = (device && device.latest_state && device.latest_state.settings) || {};
    const unsupported = new Set((device && device.unsupported_capabilities) || []);
    const unread = !(device && device.latest_state);
    return CAPTIONS.map(([key, label]) => {
        let match = 'Nein';
        if (unsupported.has(key)) match = 'Kann dieses Gerät nicht';
        else if (unread) match = 'Noch nicht gelesen';
        else if (sameSetting(key, desired[key], actual[key])) match = 'Ja';
        return { key, label, desired: settingText(key, desired[key]), actual: unread ? 'Noch nicht gelesen' : settingText(key, actual[key]), match };
    });
}

export function firmwareText(device) {
    const row = device || {};
    return {
        status: FW_LABEL[row.firmware_status] || 'unbekannt',
        have: (row.latest_state && row.latest_state.firmware_version) || 'unbekannt',
        want: row.firmware_target_version || 'keine Vorgabe',
    };
}

export const DEVICES_TEMPLATE = `
<section class="v8-page v8-admin-page clinic-devices-view min-w-0 break-words" data-testid="clinic-devices-view" data-admin-blueprint="ABP-01" aria-labelledby="devices-title">
  <template v-if="!c.state.selectedId">
    <header class="pagehead flex-wrap">
      <div class="min-w-0 break-words">
        <h1 id="devices-title">Diktiergeräte</h1>
        <p class="hint">Geräte erscheinen, sobald sie an einem Südhang-Computer angeschlossen wurden.</p>
      </div>
      <div class="head-actions">
        <button type="button" class="button" data-testid="device-refresh" @click="c.load()"><i data-clinic-icon="reload" aria-hidden="true"></i> Aktualisieren</button>
      </div>
    </header>
    <p v-if="c.state.phase === 'loading'" role="status">Geräte werden geladen …</p>
    <p v-else-if="c.state.phase === 'denied'" class="note warning" role="status" data-testid="device-denied">Dieses Konto hat keinen Zugriff auf die Diktiergeräte.</p>
    <template v-else-if="c.state.phase === 'error'">
      <p class="note warning" role="alert" data-testid="device-error">Die Geräteliste konnte nicht geladen werden. {{ c.state.error }}</p>
      <button type="button" class="button" @click="c.load()">Erneut laden</button>
    </template>
    <template v-else>
      <p v-if="c.state.readOnly" class="note" role="status">Sie können diese Geräte ansehen, aber nichts ändern.</p>
      <p v-if="c.state.notice" class="note" role="status">{{ c.state.notice }}</p>
      <admin-card flush>
        <template #head>
          <div class="filterbar">
            <label class="field search">Suche
              <input v-model="c.state.query" type="search" data-testid="device-search" autocomplete="off" placeholder="Bezeichnung, Person oder Seriennummer">
            </label>
            <button type="button" class="button" data-testid="device-deviations" :aria-pressed="c.state.deviations ? 'true' : 'false'" @click="c.state.deviations = !c.state.deviations">Nur Abweichungen</button>
          </div>
        </template>
        <admin-list-state v-if="!c.state.items.length" state="empty" icon="empty" title="Noch keine Diktiergeräte"
          text="Ein Gerät erscheint, sobald es an einem Südhang-Computer angeschlossen wurde." data-testid="device-empty"></admin-list-state>
        <admin-list-state v-else-if="!c.visible.length" state="no-results" icon="no-match" title="Keine Geräte für diese Suche"
          text="Suchbegriff ändern oder Filter zurücksetzen." data-testid="device-filter-empty">
          <button type="button" class="button" data-testid="device-reset" @click="c.resetFilters()">Filter zurücksetzen</button>
        </admin-list-state>
        <div v-else class="table-wrap w-full max-w-full overflow-x-auto">
          <table>
            <thead>
              <tr>
                <th>Bezeichnung</th><th>Modell</th><th>Seriennummer</th><th>Person</th><th>Zuletzt gesehen</th><th>Soll/Ist</th><th>Übertragung</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in c.visible" :key="row.device_id">
                <td>
                  <button type="button" class="quiet" data-testid="device-open" @click="c.openDevice(row.device_id)">{{ c.title(row) }}</button>
                  <span v-if="row.newly_detected" class="tag burgundy">Neu erkannt</span>
                </td>
                <td>{{ row.device_type }}</td>
                <td>{{ row.serial }}</td>
                <td>{{ c.personLabel(row) }}<p v-if="row.author_mismatch" class="hint" data-testid="device-author-mismatch">{{ c.authorMismatchText(row) }}</p></td>
                <td>{{ c.when(row.last_seen_at) }}</td>
                <td data-testid="device-sync">{{ c.syncLabel(row.sync_status) }}</td>
                <td data-testid="device-transfer">{{ c.transferLabel(row) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <template #footer>
          <p class="result-count" role="status">{{ c.visible.length }} von {{ c.state.items.length }} Geräten</p>
        </template>
      </admin-card>
    </template>
  </template>
  <template v-else>
    <button type="button" class="back-link" data-testid="device-back" @click="c.closeDevice()"><i data-clinic-icon="back" aria-hidden="true"></i> Zur Liste</button>
    <header class="pagehead flex-wrap">
      <div class="min-w-0 break-words">
        <h1 id="devices-title">{{ c.state.detail ? c.title(c.state.detail) : 'Gerät' }}</h1>
        <p v-if="c.state.detail" class="hint">{{ c.state.detail.device_type }} · {{ c.state.detail.serial }}</p>
      </div>
      <div v-if="c.state.detail && !c.state.readOnly" class="head-actions">
        <button type="button" class="button" data-testid="device-rename" @click="c.askLabel()"><i data-clinic-icon="edit" aria-hidden="true"></i> Bezeichnung ändern</button>
      </div>
    </header>
    <p v-if="c.state.detailPhase === 'loading'" role="status">Gerät wird geladen …</p>
    <template v-else-if="c.state.detailPhase === 'error'">
      <p class="note warning" role="alert">{{ c.state.detailError }}</p>
      <button type="button" class="button" @click="c.openDevice(c.state.selectedId)">Erneut laden</button>
    </template>
    <template v-else-if="c.state.detail">
      <p v-if="c.state.readOnly" class="note" role="status">Sie können dieses Gerät ansehen, aber nichts ändern.</p>
      <p v-if="c.state.notice" class="note" role="status">{{ c.state.notice }}</p>
      <admin-card title="Überblick" title-id="device-overview-title">
        <dl class="cadm-terms" data-testid="device-overview">
          <div><dt>Modell</dt><dd>{{ c.state.detail.device_type }}</dd></div>
          <div><dt>Seriennummer</dt><dd>{{ c.state.detail.serial }}</dd></div>
          <div><dt>Zuletzt gesehen</dt><dd>{{ c.when(c.state.detail.last_seen_at) }}<template v-if="c.state.detail.last_station_name"> · {{ c.state.detail.last_station_name }}</template></dd></div>
          <div><dt>Soll/Ist</dt><dd>{{ c.syncLabel(c.state.detail.sync_status) }}</dd></div>
          <div><dt>Übertragung</dt><dd>{{ c.transferLabel(c.state.detail) }}</dd></div>
        </dl>
        <template #footer>
          <p>Eine Übertragung ist vorgesehen, sobald das Gerät an einem Südhang-Computer angeschlossen ist und bereits ein Auftrag vorliegt. Vorher wird der Stand gesichert. Dieser Bildschirm startet keinen Auftrag.</p>
        </template>
      </admin-card>
      <nav class="tabs" aria-label="Bereiche des Geräts">
        <button type="button" class="cadm-tab" data-testid="device-tab-assign" :aria-current="c.state.tab === 'assign' ? 'true' : null" @click="c.state.tab = 'assign'">Zuordnung</button>
        <button type="button" class="cadm-tab" data-testid="device-tab-settings" :aria-current="c.state.tab === 'settings' ? 'true' : null" @click="c.state.tab = 'settings'">Einstellungen</button>
        <button type="button" class="cadm-tab" data-testid="device-tab-history" :aria-current="c.state.tab === 'history' ? 'true' : null" @click="c.state.tab = 'history'">Verlauf</button>
      </nav>
      <p v-if="c.state.formError && !c.state.dialog" class="note warning" role="alert">{{ c.state.formError }}</p>
      <admin-card v-if="c.state.tab === 'assign'" tag="section" class="cadm-card--form" aria-label="Zuordnung">
        <p class="hint">Aufnahmen von diesem Gerät gehen an die zugeordneten Personen. Die Zuordnung gibt keine zusätzlichen Rechte.</p>
        <p v-if="c.state.detail.author_mismatch" class="hint" data-testid="device-author-mismatch">{{ c.authorMismatchText(c.state.detail) }}</p>
        <label class="field"><span>Art</span>
          <select ref="deviceKind" :value="c.state.kind" data-testid="device-kind" @change="c.setKind($event.target.value)" :disabled="c.state.readOnly">
            <option value="personal">Eine Person</option>
            <option value="shared">Geteilt (mehrere Personen)</option>
          </select>
        </label>
        <div>
          <h2 id="device-selected-title" class="cadm-form-section__title">Ausgewählt</h2>
          <ul v-if="c.selectedUsers.length" class="list-none space-y-2" aria-labelledby="device-selected-title">
            <li v-for="person in c.selectedUsers" :key="person.id" class="actions">
              <strong class="min-w-0 break-words">{{ person.name }}</strong>
              <button v-if="!c.state.readOnly" type="button" class="button" :aria-label="person.name + ' entfernen'"
                @click="c.removeUser(person.id); ($refs.devicePersonSearch || $refs.deviceKind).focus()">Entfernen</button>
            </li>
          </ul>
          <p v-else class="hint">Noch niemand ausgewählt.</p>
        </div>
        <template v-if="!c.state.readOnly">
          <p v-if="c.state.usersLoading" role="status">Personen werden geladen …</p>
          <p v-else-if="c.state.usersError" class="note warning" role="status">{{ c.state.usersError }}</p>
          <p v-else-if="!c.state.users.length" class="hint">Keine Personen vorhanden.</p>
          <template v-else>
            <div class="cadm-form cadm-form--fields">
              <label class="field min-w-0 mb-0"><span>Person suchen</span>
                <input ref="devicePersonSearch" v-model="c.state.userQuery" type="search" autocomplete="off" @input="c.state.userChoice = null">
              </label>
              <label class="field min-w-0 mb-0"><span>Person</span>
                <select v-model="c.state.userChoice" class="min-w-0" :disabled="!c.userChoices.length">
                  <option :value="null" disabled>Bitte auswählen</option>
                  <option v-for="person in c.userChoices" :key="person.id" :value="person.id">{{ person.name }}</option>
                </select>
              </label>
            </div>
            <p v-if="!c.userChoices.length" class="hint" role="status">{{ c.state.userQuery.trim() ? 'Keine passende Person gefunden.' : 'Keine weiteren Personen vorhanden.' }}</p>
            <div class="actions">
              <button type="button" class="button" :disabled="c.state.userChoice === null"
                @click="c.chooseUser(); $refs.devicePersonSearch.focus()">{{ c.state.kind === 'shared' ? 'Hinzufügen' : 'Auswählen' }}</button>
            </div>
          </template>
        </template>
        <template v-if="!c.state.readOnly && c.assignDirty && !c.state.usersError" #footer>
          <div class="cadm-card__actions">
            <button type="button" class="button primary" data-testid="device-assign-save" @click="c.askAssign()">Zuordnung speichern</button>
          </div>
          <span class="cadm-card__note">Ungespeicherte Änderungen.</span>
        </template>
      </admin-card>
      <section v-else-if="c.state.tab === 'settings'" class="cadm-card-stack" aria-label="Einstellungen">
        <admin-card title="Stand des Geräts" title-id="device-state-title">
          <dl class="cadm-terms">
            <div v-for="row in c.rows" :key="row.key">
              <dt>{{ row.key === 'recording_encryption' ? 'Verschlüsselung: aus' : row.label }}</dt>
              <dd v-if="row.key === 'recording_encryption'">
                <span>Gerät: {{ row.match === 'Kann dieses Gerät nicht' ? row.match : row.actual }}</span>
                <span v-if="row.desired === 'Ein'" class="block">Gespeicherte Vorgabe: Ein</span>
              </dd>
              <dd v-else>Vorgabe {{ row.desired }} · Gerät {{ row.actual }} · {{ row.match }}</dd>
            </div>
            <div><dt>Gerätesoftware</dt><dd>Vorgabe {{ c.firmware.want }} · Gerät {{ c.firmware.have }} · {{ c.firmware.status }}</dd></div>
          </dl>
        </admin-card>
        <admin-card v-if="!c.state.readOnly" class="cadm-card--form" title="Vorgabe für dieses Gerät" title-id="device-profile-title">
          <div class="cadm-form cadm-form--fields">
            <label class="field">Name der Vorgabe<input v-model="c.state.draft.name" type="text" data-testid="device-profile-name" autocomplete="off"></label>
            <label class="field">Energiesparen
              <select v-model="c.state.draft.minutes" data-testid="device-minutes">
                <option :value="5">5 Minuten</option>
                <option :value="10">10 Minuten</option>
                <option :value="15">15 Minuten</option>
                <option :value="30">30 Minuten</option>
              </select>
            </label>
            <label class="field">Autorenkürzel<input v-model="c.state.draft.authors" type="text" data-testid="device-authors" autocomplete="off" placeholder="Zum Beispiel AB, CD"></label>
            <label class="field">Standardkürzel<input v-model="c.state.draft.defaultAuthor" type="text" autocomplete="off"></label>
          </div>
          <p class="hint">Bei einem persönlichen Gerät das Kürzel der zugeordneten Person eintragen.</p>
          <template v-if="c.profileDirty" #footer>
            <div class="cadm-card__actions">
              <button type="button" class="button primary" data-testid="device-profile-save" @click="c.askProfile()">Vorgabe speichern</button>
            </div>
            <span class="cadm-card__note">Noch nicht gespeichert.</span>
          </template>
        </admin-card>
      </section>
      <admin-card v-else tag="section" aria-label="Verlauf">
        <admin-list-state v-if="!(c.state.detail.jobs || []).length" state="empty" text="Noch keine Aufträge."></admin-list-state>
        <ul v-else class="cadm-rows cadm-rows--plain">
          <li v-for="job in c.state.detail.jobs" :key="job.job_id" data-testid="device-job">{{ c.jobPhrase(job) }} · {{ c.when(job.created_at) }}</li>
        </ul>
      </admin-card>
    </template>
  </template>
  <dialog ref="dlg" class="clinic-dialog" data-testid="device-dialog" aria-labelledby="device-dialog-title" @cancel.prevent="c.closeDialog">
    <header class="clinic-dialog__head">
      <div class="clinic-dialog__titles"><h2 id="device-dialog-title" class="clinic-dialog__title">{{ c.state.dialog && c.state.dialog.title }}</h2></div>
      <button type="button" class="button clinic-dialog__close" aria-label="Dialog schliessen" @click="c.closeDialog()"><i data-clinic-icon="close" aria-hidden="true"></i></button>
    </header>
    <form :aria-busy="c.state.busy" @submit.prevent="c.confirmDialog()">
      <div class="clinic-dialog__body">
        <p>{{ c.state.dialog && c.state.dialog.text }}</p>
        <div v-if="c.state.dialog && c.state.dialog.type === 'label'" class="clinic-dialog__field">
          <label for="device-dialog-label">Bezeichnung</label>
          <input id="device-dialog-label" class="input" v-model="c.state.labelDraft" type="text" data-testid="device-label" autofocus autocomplete="off">
        </div>
        <p v-if="c.state.formError && c.state.dialog" class="clinic-dialog__error" role="alert">{{ c.state.formError }}</p>
      </div>
      <footer class="clinic-dialog__foot">
        <div class="clinic-dialog__actions">
          <button type="button" class="button" data-testid="device-dialog-cancel" @click="c.closeDialog()">Abbrechen</button>
          <button type="submit" class="button accent" data-testid="device-dialog-confirm" :autofocus="!!c.state.dialog && c.state.dialog.type !== 'label'" :disabled="c.state.busy">{{ c.state.dialog && c.state.dialog.confirm }}</button>
        </div>
      </footer>
    </form>
  </dialog>
</section>
`;
