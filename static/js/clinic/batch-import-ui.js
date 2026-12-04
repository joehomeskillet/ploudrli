/**
 * Mehrfachimport von Audiodateien am Computer (PAR-IMP-007-ui).
 *
 * Die Liste und die Fehler leben hier, nicht in der Aufnahmeansicht.
 * Dokumente bleiben ausgeschlossen (OSD-Q-13). Handys und Tablets hängen
 * diese Ansicht nicht ein.
 */

export const BATCH_PATH = '/imports/batch';
const MAX_FILES = 50;

const FALLBACK = {
    bad_name: 'Der Dateiname ist ungültig.',
    unsupported: 'Nur gültige Audiodateien können importiert werden.',
    type_mismatch: 'Die Datei entspricht dem Audioformat im Dateinamen nicht.',
    too_large: 'Die Datei ist zu gross.',
    batch_limit: 'Der Stapel ist zu gross.',
    duplicate: 'Diese Aufnahme ist schon in diesem Stapel enthalten.',
    invalid: 'Die Datei ist ungültig.',
    storage_failed: 'Die Datei konnte nicht gespeichert werden. Bitte erneut versuchen.',
    storage_quota_exceeded: 'Ihr Speicherplatz reicht für diese Datei nicht aus.',
};

export function createBatchImportController({ client, desktop = true } = {}) {
    const state = {
        open: false, files: [], busy: false, items: [], notice: '',
    };

    function model() {
        return {
            open: state.open,
            busy: state.busy,
            notice: state.notice,
            files: state.files.map((file) => file.name),
            items: state.items.map((item) => ({ ...item })),
            canUpload: state.open && !state.busy && state.files.length > 0,
        };
    }

    function show() {
        if (desktop !== true || state.open) return false;
        state.open = true;
        return true;
    }

    function hide() {
        if (state.busy) return false;
        Object.assign(state, { open: false, files: [], items: [], notice: '' });
        return true;
    }

    function choose(list) {
        if (!state.open || state.busy) return false;
        const files = [...(list || [])].filter((file) => file && typeof file.name === 'string');
        state.items = [];
        state.notice = '';
        if (!files.length || files.length > MAX_FILES) {
            state.files = [];
            state.notice = files.length
                ? `Wählen Sie höchstens ${MAX_FILES} Audiodateien.`
                : 'Wählen Sie mindestens eine Audiodatei.';
            return false;
        }
        state.files = files;
        return true;
    }

    async function upload() {
        if (!model().canUpload || typeof client?.request !== 'function') return false;
        const selected = state.files;
        const body = new FormData();
        for (const file of selected) body.append('files', file);
        state.busy = true;
        state.notice = '';
        state.items = [];
        let response;
        try {
            response = await client.request(BATCH_PATH, {
                method: 'POST', formData: body, idempotencyKey: globalThis.crypto.randomUUID(),
            });
        } finally {
            state.busy = false;
        }
        if (response?.outcome !== 'ok' || !Array.isArray(response.data?.items)) {
            state.notice = 'Die Dateien konnten nicht hochgeladen werden. Bitte erneut versuchen.';
            return false;
        }
        const kept = [];
        state.items = response.data.items.map((item, index) => {
            const name = typeof item?.name === 'string' && item.name ? item.name : selected[index]?.name || 'Datei';
            const stored = item?.status === 'stored' || item?.status === 'replayed';
            if (!stored) kept.push(selected[index]);
            const message = stored ? 'Hochgeladen.' : (item?.message || FALLBACK[item?.code] || 'Diese Datei wurde nicht übernommen.');
            return { name, stored, message };
        });
        state.files = kept.filter(Boolean);
        return true;
    }

    return { model, show, hide, choose, upload };
}

const BTN = 'min-height:48px;min-width:44px';

export const BatchImportPanel = {
    name: 'ClinicBatchImport',
    props: { client: { type: Object, default: null } },
    emits: ['open-change'],
    setup(props, { emit }) {
        const vue = globalThis.Vue;
        const c = createBatchImportController({ client: props.client, desktop: true });
        const picker = vue.ref(null);
        const dialog = vue.ref(null);
        const m = vue.reactive(c.model());
        const refresh = () => Object.assign(m, c.model());
        vue.watch(() => m.open, (open) => emit('open-change', open));
        vue.onBeforeUnmount(() => emit('open-change', false));
        return {
            c, m, picker, dialog, refresh,
            pick({ target }) {
                c.choose(target.files);
                target.value = '';
                refresh();
            },
            async send() {
                await c.upload();
                refresh();
            },
            close() {
                if (!c.hide()) return;
                dialog.value.close();
                refresh();
            },
            open() {
                if (!c.show()) return;
                refresh();
                dialog.value.showModal();
            },
            browse() {
                picker.value?.click();
            },
        };
    },
    template: `
<div data-testid="batch-import">
  <button type="button" class="button !min-h-12" aria-haspopup="dialog" data-testid="files-select" @click="open">Dateien auswählen</button>
  <dialog ref="dialog" class="clinic-dialog" aria-labelledby="batch-import-title" @cancel.prevent="close">
    <header class="clinic-dialog__head"><h2 id="batch-import-title" class="clinic-dialog__title">Mehrere Audiodateien</h2></header>
    <div class="clinic-dialog__body">
    <p style="margin:0">Nur Tonaufnahmen. Dokumente und Bilder werden nicht übernommen.</p>
    <input ref="picker" type="file" multiple accept="audio/*,.wav,.mp3,.m4a,.ogg,.opus,.flac,.dss,.ds2,.amr" hidden
           data-testid="batch-picker" aria-label="Audiodateien auswählen" @change="pick" />
    <ul v-if="m.files.length" data-testid="batch-names" style="margin:0;padding:0;list-style:none;display:grid;gap:var(--ui-space-2);min-width:0">
      <li v-for="(name, index) in m.files" :key="index" style="overflow-wrap:anywhere">{{ name }}</li>
    </ul>
    <ul v-if="m.items.length" data-testid="batch-results" style="margin:0;padding:0;list-style:none;display:grid;gap:var(--ui-space-2);min-width:0">
      <li v-for="(item, index) in m.items" :key="'r' + index" style="overflow-wrap:anywhere"
          :data-testid="item.stored ? 'batch-kept' : 'batch-error'">
        <span>{{ item.name }}</span>
        <span :role="item.stored ? 'status' : 'alert'"> — {{ item.message }}</span>
      </li>
    </ul>
    <p v-if="m.notice" role="alert" data-testid="batch-notice" style="margin:0">{{ m.notice }}</p>
    </div>
    <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
      <button type="button" class="button" data-testid="batch-close" :disabled="m.busy" @click="close">Schliessen</button>
      <button type="button" class="button" autofocus data-testid="batch-browse" @click="browse">Audiodateien wählen</button>
      <button type="button" class="button accent" data-testid="batch-upload"
              :disabled="!m.canUpload" @click="send">Hochladen</button>
    </div></footer>
  </dialog>
</div>`,
};
