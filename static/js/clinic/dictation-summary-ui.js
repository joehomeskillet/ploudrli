import { SUMMARY_PENDING_LABEL } from './recorder-phases-ui.js';

// Marked is already shipped with Ploudrli. Render its tokens as fixed Vue elements;
// model-provided strings only become text nodes, including raw HTML and link labels.
export const SummaryText = {
    // cls: the Word-document card renders the same Markdown under its own class, so the summary stays unique on a page.
    props: { text: { type: String, required: true }, cls: { type: String, default: 'clinic-summary-text' } },
    render() {
        const h = globalThis.Vue.h;
        const lexer = globalThis.marked?.lexer;
        const blocks = lexer ? lexer(this.text) : [];
        const headingBase = blocks.reduce((level, t) => t.type === 'heading' ? Math.min(level, t.depth) : level, 6);
        // The Word document (cls clinic-document-text) also shows what its editor writes and its Word export renders:
        // ~~strikethrough~~ (two tildes, as on the server), check items, quotes and the rule. The summary keeps its rendering.
        const extended = this.cls === 'clinic-document-text';
        function renderItem(i) {
            const content = i.tokens.map(renderToken);
            if (!extended || !i.task) return h('li', content);
            const box = h('span', { role: 'img', 'aria-label': i.checked ? 'erledigt' : 'offen' }, i.checked ? '☑' : '☐');
            return h('li', { class: 'task' }, [box, ' ', ...content]);
        }
        function renderExtended(t, children) {
            if (t.type === 'del' && String(t.raw).startsWith('~~')) return h('del', children());
            if (t.type === 'blockquote') return h('blockquote', children());
            if (t.type === 'hr') return h('hr');
            return t.raw || '';
        }
        function renderToken(t) {
            const children = () => t.tokens ? t.tokens.map(renderToken) : t.text;
            switch (t.type) {
            case 'heading': return h('h' + Math.min(6, 3 + t.depth - headingBase), children());
            case 'list': return h(t.ordered ? 'ol' : 'ul', t.items.map(renderItem));
            case 'paragraph': return h('p', children());
            case 'strong': return h('strong', children());
            case 'em': return h('em', children());
            case 'br': return h('br');
            case 'text':
            case 'link': return children();
            case 'image':
            case 'codespan': return t.text;
            case 'space': return '\n';
            default: return extended ? renderExtended(t, children) : t.raw || '';
            }
        }
        return h('div', { class: this.cls }, blocks.length ? blocks.map(renderToken) : this.text);
    },
};

const PROPS = {
    client: { type: Object, required: true },
    dictationId: { type: String, required: true },
    expanded: { type: Boolean, default: false },
    textRevisionId: { type: String, default: null },
    dirty: { type: Boolean, default: false },
    readOnly: Boolean,
};

// Plain note under every summary: where it comes from and that the dictation text stays as it is.
export const SUMMARY_NOTE = 'Automatisch erstellt vom lokalen Sprachmodell der Klinik. Ihr Diktattext bleibt unverändert.';

// Display only. Stored summary, transcript revision, audio and document downloads stay as written.
// Exact empty markers, after case, wrapping quotes and trailing punctuation are folded.
const EMPTY_RUBRIC = new Set(['nicht genannt', 'keine angaben', '—', '–', '-']);
const RUBRIC_HEADING = /^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$/;
const ALL_EMPTY = 'In der Quelle wurden zu diesen Rubriken keine Angaben genannt.';

function emptyRubric(body) {
    const flat = body.replace(/[*_`]/g, '').replace(/\s+/g, ' ').trim();
    const unquoted = flat.replace(/^[«"“„']+|[»"”']+$/g, '').replace(/[.!?:;,…]+$/u, '').trim();
    const bare = unquoted.replace(/^[«"“„']+|[»"”']+$/g, '').trim().toLocaleLowerCase('de-CH');
    return EMPTY_RUBRIC.has(bare);
}

// Collapse rubric sections whose whole text is an empty marker. Other text stays, including
// negations and uncertainty. A summary without headings is returned unchanged.
export function displaySummary(text) {
    if (typeof text !== 'string' || !text.includes('#')) return text;
    const lines = text.replace(/\r\n?/g, '\n').split('\n');
    const sections = [];
    const preamble = [];
    let current = null;
    for (const line of lines) {
        const heading = line.match(RUBRIC_HEADING);
        if (heading) {
            if (current) sections.push(current);
            current = { title: heading[2].trim(), lines: [line] };
        } else if (current) {
            current.lines.push(line);
        } else {
            preamble.push(line);
        }
    }
    if (current) sections.push(current);
    if (!sections.length) return text;
    const omitted = [];
    const kept = [];
    for (const section of sections) {
        if (emptyRubric(section.lines.slice(1).join('\n'))) omitted.push(section.title);
        else kept.push(section.lines.join('\n').replace(/\n+$/, ''));
    }
    if (!omitted.length) return text;
    const lead = preamble.join('\n').trim();
    const sentence = omitted.length === sections.length ? ALL_EMPTY : 'In der Quelle nicht genannt: ' + omitted.join(', ');
    return [lead, kept.join('\n\n'), sentence].filter(Boolean).join('\n\n');
}

const isPending = (status) => ['waiting_for_transcription', 'queued', 'processing'].includes(status);

const SummaryBody = {
    components: { SummaryText },
    props: PROPS,
    setup(props) {
        const { ref, watch, onBeforeUnmount, computed } = globalThis.Vue;
        const data = ref(null);
        const busy = ref(false);
        const error = ref('');
        const path = '/dictations/' + encodeURIComponent(props.dictationId) + '/summary';
        const submitting = ref(false);
        let open = false;
        let disposed = false;
        let timer;
        const messages = {
            empty: 'Für dieses Diktat liegt noch keine Zusammenfassung vor.',
            waiting_for_transcription: 'Die Zusammenfassung wird nach der Transkription automatisch erstellt.',
            queued: SUMMARY_PENDING_LABEL,
            processing: SUMMARY_PENDING_LABEL,
            failed: 'Die Erstellung ist fehlgeschlagen.',
            stale: 'Der Bezug zur aktuellen Textfassung ist nicht bestätigt.',
            ready: '',
        };

        async function refresh(generate = false) {
            if (disposed || !open || busy.value) return;
            const active = isPending(data.value?.status);
            if (generate && (props.readOnly || data.value?.may_generate !== true || active || error.value)) return;
            const revision = props.textRevisionId;
            clearTimeout(timer);
            busy.value = true;
            submitting.value = generate;
            error.value = '';
            try {
                const result = await props.client.request(path, generate ? { method: 'POST', body: {} } : {});
                if (disposed || revision !== props.textRevisionId) return;
                if (result.outcome === 'ok' && Object.hasOwn(messages, result.data?.status)) {
                    data.value = result.data;
                    if (open && isPending(data.value.status)) {
                        timer = setTimeout(() => refresh(), 2500);
                    }
                } else {
                    if (!generate || [401, 403, 404].includes(result.status)) data.value = null;
                    const errors = {
                        403: 'Für diese Aktion fehlt die Berechtigung.',
                        404: 'Für dieses Diktat ist keine Zusammenfassung verfügbar.',
                        409: 'Zum Erstellen wird ein aktueller Diktattext benötigt.',
                        503: 'Der lokale KI-Dienst ist derzeit nicht verfügbar.',
                    };
                    error.value = errors[result.status] || 'Der Stand der Zusammenfassung konnte nicht geladen werden.';
                }
            } catch {
                if (disposed || revision !== props.textRevisionId) return;
                if (!generate) data.value = null;
                error.value = 'Der Stand der Zusammenfassung konnte nicht geladen werden.';
            } finally {
                // A newer GET owns the busy state. An in-flight POST must settle before reading its outcome.
                if (!disposed && (generate || revision === props.textRevisionId)) {
                    busy.value = false;
                    submitting.value = false;
                    if (revision !== props.textRevisionId) refresh();
                }
            }
        }

        watch(() => props.textRevisionId, () => {
            clearTimeout(timer);
            data.value = null;
            error.value = '';
            if (!submitting.value) {
                busy.value = false;
                refresh();
            }
        });

        function toggle(event) {
            open = event.currentTarget.open;
            clearTimeout(timer);
            if (open) refresh();
        }
        onBeforeUnmount(() => { disposed = true; clearTimeout(timer); });
        const shown = computed(() => displaySummary(data.value?.text || ''));
        return { data, error, busy, submitting, messages, toggle, refresh, isPending, shown };
    },
    template: `
<details class="panel clinic-dictation-summary" :open="expanded" @toggle="toggle">
  <summary class="button">Zusammenfassung</summary>
  <div class="clinic-summary-body">
    <p class="hint">${SUMMARY_NOTE}</p>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-if="submitting || (data && isPending(data.status)) || (!data && busy)"
       class="clinic-ki-wait" role="status" aria-live="polite" data-testid="summary-pending">
      <i class="cl-spin" data-clinic-icon="loading" aria-hidden="true"></i>
      <span class="clinic-ki-wait__text">{{ submitting ? 'Erstellung wird angefordert …' : (data ? messages[data.status] : 'Stand wird geladen …') }}</span>
    </p>
    <p v-else-if="data && messages[data.status]" role="status" class="hint" aria-live="polite">{{ messages[data.status] }}</p>
    <div v-if="data?.text" style="max-inline-size: var(--ui-read-max); font-size: var(--ui-font-body)"><SummaryText :text="shown" /></div>
    <p v-if="data?.status === 'stale'" class="hint" data-testid="summary-stale-hint">Der Text wurde seither vielleicht geändert. {{ !readOnly && data.may_generate
      ? 'Mit «Zusammenfassung neu erstellen» passt sie wieder zum Text.' : 'Neu erstellen kann sie, wer den Text bearbeiten darf.' }}</p>
    <p v-if="dirty" class="hint">Die Zusammenfassung verwendet die zuletzt gespeicherte Textfassung.</p>
    <button v-if="error" type="button" class="button" :disabled="busy" @click="refresh()">Stand erneut laden</button>
    <button v-else-if="!readOnly && data?.may_generate && !isPending(data.status)"
            type="button" class="button" :disabled="busy" @click="refresh(true)">
      {{ data.text ? 'Zusammenfassung neu erstellen' : 'Zusammenfassung erstellen' }}
    </button>
  </div>
</details>`,
};


// Replacing the inner instance cancels its poll and discards pending responses for the old dictation.
export const DictationSummary = {
    name: 'ClinicDictationSummary',
    props: PROPS,
    components: { SummaryBody },
    template: `<SummaryBody :key="dictationId" v-bind="$props" />`,
};

// Phone saved screen (Q-SUMMARY): read-only, polls the summary API until the automatic
// summary is ready. A short grace period covers the moment before recognition is queued.
const SAVED_POLL_MS = 4000;
const SAVED_EMPTY_POLLS = 8;
const SAVED_MAX_POLLS = 225;

export const SavedSummary = {
    name: 'ClinicSavedSummary',
    components: { SummaryText },
    props: { client: { type: Object, required: true }, dictationId: { type: String, required: true } },
    setup(props) {
        const { ref, onMounted, onBeforeUnmount, computed } = globalThis.Vue;
        // 'checking' renders nothing until the server reports a running summary.
        const state = ref('checking');
        const text = ref('');
        const path = '/dictations/' + encodeURIComponent(props.dictationId) + '/summary';
        let polls = 0;
        let disposed = false;
        let timer;

        async function poll() {
            if (disposed) return;
            polls += 1;
            let result = null;
            try {
                result = await props.client.request(path);
            } catch {
                result = null;
            }
            if (disposed) return;
            const data = result?.outcome === 'ok' ? result.data : null;
            if (data && typeof data.text === 'string' && data.text.trim() && ['ready', 'stale'].includes(data.status)) {
                text.value = data.text;
                state.value = 'ready';
                return;
            }
            if (data?.status === 'failed') {
                state.value = 'failed';
                return;
            }
            if ([401, 403, 404].includes(result?.status)) {
                state.value = 'hidden';
                return;
            }
            const waiting = isPending(data?.status);
            if (waiting) state.value = 'pending';
            if (polls < (waiting || !data ? SAVED_MAX_POLLS : SAVED_EMPTY_POLLS)) {
                timer = setTimeout(poll, SAVED_POLL_MS);
            } else {
                state.value = 'hidden';
            }
        }
        onMounted(poll);
        onBeforeUnmount(() => { disposed = true; clearTimeout(timer); });
        const shown = computed(() => displaySummary(text.value));
        return { state, text, shown };
    },
    template: `
<section v-if="!['checking', 'hidden'].includes(state)" class="panel clinic-saved-summary" aria-labelledby="clinic-saved-summary-title"
         data-testid="saved-summary" style="display: grid; gap: var(--ui-space-2); box-sizing: border-box; inline-size: min(100%, 27.5rem); text-align: start">
  <h2 id="clinic-saved-summary-title" style="font-size: 1.125rem; font-weight: 650">Zusammenfassung</h2>
  <p v-if="state === 'pending'" class="clinic-ki-wait" role="status" aria-live="polite" data-testid="saved-summary-pending">
    <i class="cl-spin" data-clinic-icon="loading" aria-hidden="true"></i>
    <span class="clinic-ki-wait__text">${SUMMARY_PENDING_LABEL}</span>
  </p>
  <p v-else-if="state === 'failed'" role="status">Die Zusammenfassung konnte nicht erstellt werden. Die Aufnahme ist gespeichert.</p>
  <SummaryText v-else :text="shown" />
  <p class="hint">${SUMMARY_NOTE}</p>
</section>`,
};
