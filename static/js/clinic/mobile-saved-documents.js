import { DictationDocument } from './document-ui.js';
import { buildPath, formatDay, formatTime, RECORDING_TYPES } from './recordings-ui.js';

// The mobile recorder opens an existing document by explicit row selection. Editing stays on desktop.
export const MobileSavedDocuments = {
    components: { DictationDocument },
    props: { client: { type: Object, required: true }, userId: { type: [String, Number], required: true } },
    setup(props) {
        const { ref, nextTick, onBeforeUnmount } = globalThis.Vue;
        const visible = ref(false), busy = ref(false), message = ref(''), rows = ref([]), cursor = ref(null);
        const selected = ref(null), title = ref(null), trigger = ref(null);
        const rowButtons = ref([]);
        let generation = 0;
        function focusTitle() { nextTick(() => title.value?.focus()); }
        async function load(more = false) {
            if (busy.value || (more && !cursor.value)) return;
            visible.value = true;
            if (!more) { rows.value = []; cursor.value = null; }
            message.value = '';
            busy.value = true;
            const turn = ++generation;
            const result = await props.client.request(buildPath({ author_id: props.userId }, cursor.value, 20))
                .catch(() => null);
            if (turn !== generation) return;
            busy.value = false;
            if (result?.outcome !== 'ok' || !Array.isArray(result.data?.items)) {
                message.value = 'Die Aufnahmen konnten nicht geladen werden.';
                return;
            }
            const known = new Set(rows.value.map(row => row.id));
            for (const item of result.data.items) {
                if (!item.dictation_id || known.has(item.dictation_id) || String(item.dictated_by?.id) !== String(props.userId)) continue;
                known.add(item.dictation_id);
                rows.value.push({ id: item.dictation_id, type: item.recording_type, time: item.sort_time,
                    label: item.own_title || RECORDING_TYPES[item.recording_type] || 'Aufnahme',
                    date: [formatDay(item.day), formatTime(item.sort_time)].filter(Boolean).join(' · ') });
            }
            cursor.value = result.data.next_cursor || null;
            if (!more) focusTitle();
        }
        function back() {
            if (selected.value) {
                const id = selected.value.id;
                selected.value = null;
                nextTick(() => (rowButtons.value.find(button => button.dataset.documentFor === id) || title.value)?.focus());
                return;
            }
            ++generation; busy.value = false; visible.value = false;
            nextTick(() => trigger.value?.focus());
        }
        onBeforeUnmount(() => { ++generation; });
        return { visible, busy, message, rows, cursor, selected, title, trigger, rowButtons, load, back, focusTitle };
    },
    template: `<section class="panel mt-4">
      <button v-if="!visible" ref="trigger" type="button" class="button !min-h-12" @click="load()">Gespeichertes Dokument öffnen</button>
      <template v-else>
        <button type="button" class="button !min-h-12 !min-w-12"
                :aria-label="selected ? 'Zurück zur Auswahl' : 'Auswahl schliessen'"
                :title="selected ? 'Zurück zur Auswahl' : 'Auswahl schliessen'" @click="back">
          <i class="fas" :class="selected ? 'fa-arrow-left' : 'fa-times'" aria-hidden="true"></i>
          <span v-if="!selected">Schliessen</span>
        </button>
        <h2 ref="title" class="mt-2 text-xl font-semibold" tabindex="-1">{{ selected?.label || 'Dokument einer eigenen Aufnahme öffnen' }}</h2>
        <DictationDocument v-if="selected" :key="selected.id" :client="client" :dictation-id="selected.id" :recording-type="selected.type"
          :recording-time="{ at: selected.time }" read-only export-only />
        <template v-else>
          <p v-if="busy" role="status">Aufnahmen werden geladen …</p>
          <p v-if="message" role="alert">{{ message }}</p>
          <button v-if="message" type="button" class="button !min-h-12" @click="load(!!cursor)">Erneut versuchen</button>
          <p v-if="!busy && !message && !rows.length">Keine eigenen Aufnahmen vorhanden.</p>
          <ul class="space-y-2 mt-2"><li v-for="row in rows" :key="row.id">
            <button type="button" class="button !min-h-12" ref="rowButtons" :data-document-for="row.id" @click="selected = row; focusTitle()">{{ row.label }} {{ row.date }}</button>
          </li></ul>
          <button v-if="cursor" type="button" class="button !min-h-12 mt-2" :disabled="busy" @click="load(true)">Weitere Aufnahmen</button>
        </template>
      </template>
    </section>`,
};
