// Administration «Diktatvorlagen» (PLAN-templates section 9): one Markdown
// template per recording type, saved as a new version every time.
// The preview renders fixed Vue elements; template text only becomes text
// nodes (no v-html, no innerHTML). checkTemplate mirrors the server rule in
// src/clinic/document_markdown.py, so a refused line is named before saving
// (the API client keeps only the status of a refusal, not its line number).
import { createClinicApiClient } from './api-client.js';
import { confirmDialog } from '../modules/utils/dialogs.js';
import { AdminListState } from './admin-list.js';
import { MarkdownEditor, TEMPLATE_TOOLS } from './markdown-toolbar-ui.js';

export const PATH = '/admin/recording-templates';
export const PRIVACY_HINT = 'Bitte keine Patientendaten';
const TYPE_ORDER = ['bericht', 'sitzung', 'patientengespraech', 'notiz'];
const MAX_CHARS = 8000;
const MAX_HEADINGS = 40;

const REASONS = {
    control_character: 'Die Zeile enthält ein unsichtbares Steuerzeichen.',
    html: 'HTML ist nicht erlaubt.',
    javascript: 'Programmcode («javascript:») ist nicht erlaubt.',
    link: 'Links und Bilder sind nicht erlaubt.',
    table: 'Tabellen und das Zeichen | sind nicht erlaubt.',
    code: 'Code, das Zeichen ` und Zeilen mit vier Leerzeichen am Anfang sind nicht erlaubt.',
    unsupported_block: 'Trennlinien und verschachtelte Hinweise sind nicht erlaubt.',
    heading_level: 'Eine Überschrift hat höchstens drei #.',
    empty_heading: 'Die Überschrift hat keinen Text.',
    unsupported_list: 'Aufzählungen beginnen mit «- » oder «1. ».',
    unclosed_emphasis: 'Ein * für fett oder kursiv ist nicht geschlossen.',
    too_many_headings: 'Die Vorlage hat mehr als 40 Überschriften.',
};
const TOO_LONG = 'Die Vorlage ist zu lang (höchstens 8000 Zeichen).';

const MARKUP = /<(?:\/?[a-zA-Z][^<>]*>|[!?])/;
const JAVASCRIPT = /javascript\s*:/i;
const LINK = /!?\[[^\]\n]*\][([]/;
const LINK_DEFINITION = /^ {0,3}\[[^\]\n]+\]:/;
const FENCE = /^ {0,3}(```|~~~)/;
const INDENTED = /^(?:\t| {4})/;
const THEMATIC_BREAK = /^([-*_])(?:[ \t]*\1){2,}[ \t]*$/;
const SETEXT = /^=+[ \t]*$/;
const HEADING = /^(#{1,6})(?:[ \t]+(.*?))?[ \t]*#*[ \t]*$/;
const BULLET = /^[-*][ \t]+(\S.*)$/;
const NUMBER = /^(\d{1,9})\.[ \t]+(\S.*)$/;
const OTHER_LIST = /^(?:\+[ \t]|\d{1,9}\)[ \t]|[-*+]$|\d{1,9}[.)]$)/;
const BIDI = '‪‫‬‭‮⁦⁧⁨⁩';
const PUNCTUATION = '!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~';
const space = (char) => /\s/.test(char);

class Refusal extends Error {
    constructor(reason, line) {
        super(reason);
        this.reason = reason;
        this.line = line;
    }
}

function normalise(text) {
    return String(text).replace(/\r\n?/g, '\n').split('\n').map((line) => line.replace(/[ \t]+$/, '')).join('\n');
}

function checkLine(raw, number) {
    for (const char of raw) {
        const code = char.codePointAt(0);
        if ((char !== '\t' && (code < 0x20 || (code >= 0x7F && code <= 0x9F)))
            || BIDI.includes(char) || (code >= 0xD800 && code <= 0xDFFF)) throw new Refusal('control_character', number);
    }
    if (MARKUP.test(raw)) throw new Refusal('html', number);
    if (JAVASCRIPT.test(raw)) throw new Refusal('javascript', number);
    if (LINK.test(raw) || LINK_DEFINITION.test(raw)) throw new Refusal('link', number);
    if (raw.includes('|')) throw new Refusal('table', number);
    if (raw.includes('`') || FENCE.test(raw) || (raw.trim() && INDENTED.test(raw))) throw new Refusal('code', number);
}

function inline(source, line) {
    const runs = [];
    let buffer = '';
    let bold = false;
    let italic = false;
    const flush = () => {
        if (!buffer) return;
        const last = runs[runs.length - 1];
        if (last && last.bold === bold && last.italic === italic) last.text += buffer;
        else runs.push({ text: buffer, bold, italic });
        buffer = '';
    };
    let index = 0;
    while (index < source.length) {
        const char = source[index];
        if (char === '\\' && index + 1 < source.length && PUNCTUATION.includes(source[index + 1])) {
            buffer += source[index + 1];
            index += 2;
            continue;
        }
        if (char === '*') {
            const width = source.startsWith('**', index) ? 2 : 1;
            const before = index ? source[index - 1] : ' ';
            const after = index + width < source.length ? source[index + width] : ' ';
            const open = width === 2 ? bold : italic;
            if ((open && !space(before)) || (!open && !space(after))) {
                flush();
                if (width === 2) bold = !bold;
                else italic = !italic;
                index += width;
                continue;
            }
        }
        buffer += char;
        index += 1;
    }
    if (bold || italic) throw new Refusal('unclosed_emphasis', line);
    flush();
    return runs;
}

function scan(text) {
    const blocks = [];
    let current = null;
    const close = () => {
        if (!current) return;
        blocks.push({ kind: current.kind, level: current.level, line: current.line, number: current.number,
            runs: inline(current.lines.join(' '), current.line) });
        current = null;
    };
    text.split('\n').forEach((raw, i) => {
        const number = i + 1;
        checkLine(raw, number);
        const line = raw.replace(/^ +/, '');
        if (!line) { close(); return; }
        if (THEMATIC_BREAK.test(line) || SETEXT.test(line)) throw new Refusal('unsupported_block', number);
        const heading = line.startsWith('#') ? HEADING.exec(line) : null;
        if (heading) {
            if (heading[1].length > 3) throw new Refusal('heading_level', number);
            if (!heading[2]) throw new Refusal('empty_heading', number);
            close();
            blocks.push({ kind: 'heading', level: heading[1].length, line: number, number: null, runs: inline(heading[2], number) });
            return;
        }
        if (line.startsWith('>')) {
            const content = line.slice(1).replace(/^ +/, '');
            if (content.startsWith('>') || content.startsWith('#') || BULLET.test(content) || NUMBER.test(content)) {
                throw new Refusal('unsupported_block', number);
            }
            if (!content) close();
            else if (current && current.kind === 'quote') current.lines.push(content);
            else { close(); current = { kind: 'quote', level: 0, line: number, number: null, lines: [content] }; }
            return;
        }
        if (OTHER_LIST.test(line)) throw new Refusal('unsupported_list', number);
        const bullet = BULLET.exec(line);
        const item = NUMBER.exec(line);
        if (bullet || item) {
            close();
            current = bullet ? { kind: 'bullet', level: 0, line: number, number: null, lines: [bullet[1]] }
                : { kind: 'number', level: 0, line: number, number: Number(item[1]), lines: [item[2]] };
            return;
        }
        if (current) current.lines.push(line);
        else current = { kind: 'paragraph', level: 0, line: number, number: null, lines: [line] };
    });
    close();
    return blocks;
}

/** { blocks, issue }: issue is null or { line, text } in plain German, e.g. «Zeile 4: HTML ist nicht erlaubt.» */
export function checkTemplate(markdown) {
    const text = normalise(markdown || '');
    if ([...text].length > MAX_CHARS) return { blocks: [], issue: { line: null, text: TOO_LONG } };
    try {
        const blocks = scan(text);
        const heads = blocks.filter((b) => b.kind === 'heading');
        if (heads.length > MAX_HEADINGS) {
            const line = heads[MAX_HEADINGS].line;
            return { blocks, issue: { line, text: 'Zeile ' + line + ': ' + REASONS.too_many_headings } };
        }
        return { blocks, issue: null };
    } catch (error) {
        if (!(error instanceof Refusal)) throw error;
        return { blocks: [], issue: { line: error.line, text: 'Zeile ' + error.line + ': ' + (REASONS[error.reason] || 'Diese Zeile ist nicht erlaubt.') } };
    }
}

/** Renders checked blocks as fixed elements; every string is a text node. */
export const TemplatePreview = {
    name: 'TemplatePreview',
    props: { blocks: { type: Array, required: true } },
    render() {
        const h = globalThis.Vue.h;
        const runs = (list) => list.map((r) => {
            const text = r.italic ? h('em', r.text) : r.text;
            return r.bold ? h('strong', [text]) : text;
        });
        const out = [];
        for (const block of this.blocks) {
            const listTag = block.kind === 'bullet' ? 'ul' : block.kind === 'number' ? 'ol' : null;
            const last = out[out.length - 1];
            if (listTag && last && last.tag === listTag) { last.items.push(block); continue; }
            out.push(listTag ? { tag: listTag, items: [block], start: block.number } : { tag: null, block });
        }
        const nodes = out.map((entry) => {
            if (entry.tag) {
                const attrs = entry.tag === 'ol' && entry.start !== 1 ? { start: entry.start } : null;
                return h(entry.tag, attrs, entry.items.map((b) => h('li', runs(b.runs))));
            }
            const b = entry.block;
            if (b.kind === 'heading') return h('h' + (2 + b.level), runs(b.runs));
            if (b.kind === 'quote') return h('blockquote', [h('p', runs(b.runs))]);
            return h('p', runs(b.runs));
        });
        return h('div', { class: 'clinic-summary-text rt-preview', 'data-testid': 'rt-preview' },
            nodes.length ? nodes : [h('p', { class: 'hint' }, 'Die Vorlage ist leer.')]);
    },
};

function when(iso) {
    if (!iso) return '';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return '';
    const two = (n) => String(n).padStart(2, '0');
    return two(d.getDate()) + '.' + two(d.getMonth() + 1) + '.' + d.getFullYear() + ', ' + two(d.getHours()) + ':' + two(d.getMinutes());
}

export function changedText(row) {
    if (!row || !row.updated_at) return 'Startvorlage';
    return 'Geändert am ' + when(row.updated_at) + (row.updated_by ? ' von ' + row.updated_by : '');
}

export default {
    name: 'ClinicRecordingTemplates',
    components: { TemplatePreview, MarkdownEditor, AdminListState },
    props: { client: { type: Object, default: null }, ask: { type: Function, default: confirmDialog } },
    setup(props) {
        const { ref, computed, nextTick, onMounted, onBeforeUnmount } = globalThis.Vue;
        const client = props.client || createClinicApiClient();
        const items = ref([]);
        const letterheads = ref([]);
        const selectedType = ref(null);
        const draft = ref({ markdown: '', summaryMarkdown: null, letterheadId: null });
        const busy = ref(false);
        const loaded = ref(false);
        const loadError = ref('');
        const loadState = ref('');
        const error = ref('');
        const conflict = ref(false);
        const saved = ref('');
        const versions = ref(null);
        const viewing = ref(null);
        const agentDefault = ref('');
        const agentCurrent = ref('');
        const agentDraft = ref('');
        const agentInput = ref(null);
        const agentBusy = ref(false);
        const agentError = ref('');
        const agentSaved = ref('');
        const agentKnown = ref(false);
        const pane = ref('types');
        const part = ref('document');
        const agentDirty = computed(() => agentDraft.value.trim() !== agentCurrent.value);
        const selected = computed(() => items.value.find((row) => row.recording_type === selectedType.value) || null);
        const summaryText = computed(() => draft.value.summaryMarkdown ?? selected.value?.default_summary_markdown ?? '');
        const summaryBlank = computed(() => draft.value.summaryMarkdown !== null && !summaryText.value.trim());
        const dirty = computed(() => !!selected.value && (draft.value.markdown !== selected.value.markdown
            || draft.value.summaryMarkdown !== (selected.value.summary_markdown ?? null)
            || draft.value.letterheadId !== (selected.value.letterhead_template_id || null)));
        const check = computed(() => checkTemplate(draft.value.markdown));
        const viewingCheck = computed(() => viewing.value ? checkTemplate(viewing.value.markdown) : null);
        const privacyMissing = computed(() => selectedType.value === 'notiz' && !draft.value.markdown.includes(PRIVACY_HINT));
        const letterheadChoices = computed(() => {
            const id = selected.value && selected.value.letterhead_template_id;
            const list = letterheads.value.map((row) => ({ id: row.id, name: row.name + ' (Version ' + row.version + ')', gone: false }));
            if (id && !list.some((row) => row.id === id)) {
                list.push({ id, name: (selected.value.letterhead_name || 'Briefkopf') + ' (nicht mehr verfügbar)', gone: true });
            }
            return list;
        });
        const letterheadName = (row) => row && row.letterhead_template_id ? (row.letterhead_name || 'Briefkopf') : 'Kein Briefkopf';

        function take(row) {
            selectedType.value = row.recording_type;
            draft.value = { markdown: row.markdown || '', summaryMarkdown: row.summary_markdown ?? null,
                letterheadId: row.letterhead_template_id || null };
            versions.value = null;
            viewing.value = null;
        }

        async function load() {
            busy.value = true;
            loadError.value = '';
            loadState.value = '';
            try {
                const res = await client.request(PATH);
                if (res.outcome === 'cancelled') return;
                if (res.outcome !== 'ok') {
                    const denied = res.status === 403 || res.status === 401;
                    loadState.value = denied ? 'denied' : 'error';
                    loadError.value = denied
                        ? 'Sie haben keinen Zugriff auf die Diktatvorlagen.'
                        : 'Die Diktatvorlagen konnten nicht geladen werden.';
                    return;
                }
                const rank = (row) => (TYPE_ORDER.indexOf(row.recording_type) + 5) % 5;
                items.value = [...(res.data.items || [])].sort((a, b) => rank(a) - rank(b));
                agentKnown.value = Object.prototype.hasOwnProperty.call(res.data, 'default_summary_agent_prompt')
                    || Object.prototype.hasOwnProperty.call(res.data, 'summary_agent_prompt');
                agentDefault.value = res.data.default_summary_agent_prompt ?? '';
                agentDraft.value = res.data.summary_agent_prompt ?? '';
                agentCurrent.value = agentDraft.value;
                loaded.value = true;
                letterheads.value = res.data.letterheads || [];
                const keep = items.value.find((row) => row.recording_type === selectedType.value) || items.value[0];
                if (keep) take(keep);
                conflict.value = false;
                error.value = '';
            } finally {
                busy.value = false;
            }
        }

        async function saveAgent(restore = false) {
            if (agentBusy.value || busy.value) return;
            if (restore && !(await props.ask({
                title: 'Standard wiederherstellen?',
                message: 'Die aktuelle Anweisung und ungespeicherte Änderungen werden durch den Standard ersetzt.',
                confirmLabel: 'Standard wiederherstellen', cancelLabel: 'Abbrechen', danger: true,
            }))) return;
            if (agentBusy.value || busy.value) return;
            agentBusy.value = true;
            try {
                agentSaved.value = '';
                agentError.value = '';
                const res = await client.request(PATH + '/summary-agent-prompt', {
                    method: 'PUT', body: { prompt: restore ? null : agentDraft.value },
                });
                if (res.outcome === 'cancelled') return;
                if (res.outcome !== 'ok') {
                    const unclear = res.outcome === 'UNKNOWN' || res.status === 408 || res.status == null;
                    agentError.value = unclear ? 'Speicherstatus nicht bestätigt. Bitte den aktuellen Stand prüfen, bevor Sie erneut speichern.'
                        : res.status === 413 ? 'Die Anweisung ist zu lang (höchstens 8000 Zeichen).'
                        : res.status === 422 ? 'Bitte prüfen Sie den Text der Anweisung.'
                        : 'Die Anweisung konnte nicht gespeichert werden. Bitte erneut versuchen.';
                    return;
                }
                agentDraft.value = agentCurrent.value = res.data.summary_agent_prompt;
                agentSaved.value = restore ? 'Die Standardanweisung ist wieder aktiv.' : 'Die Anweisung wurde gespeichert.';
            } finally {
                agentBusy.value = false;
                await nextTick();
                if (typeof document !== 'undefined' && document.activeElement === document.body) agentInput.value?.focus({ preventScroll: true });
            }
        }

        function edit(markdown) {
            draft.value = { ...draft.value, markdown };
            saved.value = '';
        }

        function editSummary(text) {
            draft.value.summaryMarkdown = text === selected.value.default_summary_markdown ? null : text;
            saved.value = '';
        }

        async function restoreSummary() {
            const row = selected.value;
            const text = draft.value.summaryMarkdown;
            if (busy.value || text === null) return;
            if (text !== row.summary_markdown && !(await props.ask({
                title: 'Standard wiederherstellen?',
                message: 'Ihre ungespeicherten Änderungen an der Zusammenfassungsvorlage gehen verloren.',
                confirmLabel: 'Standard wiederherstellen', cancelLabel: 'Weiter bearbeiten', danger: true,
            }))) return;
            if (selected.value !== row || busy.value || draft.value.summaryMarkdown !== text) return;
            draft.value.summaryMarkdown = null;
            saved.value = row.summary_markdown == null ? 'Die Standardvorlage ist wieder im Feld.'
                : 'Die Standardvorlage ist im Feld. Speichern Sie die Änderung als neue Version.';
        }

        function pickLetterhead(id) {
            draft.value = { ...draft.value, letterheadId: id || null };
            saved.value = '';
        }

        async function leaveDraft() {
            if (!dirty.value) return true;
            return !!(await props.ask({
                title: 'Änderungen verwerfen?',
                message: 'Ihre Änderungen an der Vorlage «' + selected.value.label + '» sind noch nicht gespeichert. Wenn Sie fortfahren, gehen sie verloren.',
                confirmLabel: 'Änderungen verwerfen', cancelLabel: 'Weiter bearbeiten', danger: true,
            }));
        }

        async function leaveAgent() {
            if (!agentDirty.value) return true;
            return !!(await props.ask({
                title: 'Änderungen verwerfen?',
                message: 'Ihre Änderungen an der globalen Anweisung sind noch nicht gespeichert. Wenn Sie fortfahren, gehen sie verloren.',
                confirmLabel: 'Änderungen verwerfen', cancelLabel: 'Weiter bearbeiten', danger: true,
            }));
        }

        function onLeave(event) {
            if (!dirty.value && !agentDirty.value) return;
            event.preventDefault();
            event.returnValue = '';
        }

        async function choose(row) {
            if (busy.value || row.recording_type === selectedType.value || !(await leaveDraft())) return;
            saved.value = '';
            error.value = '';
            conflict.value = false;
            take(row);
        }

        async function reload() {
            if (agentBusy.value || !(await leaveDraft()) || !(await leaveAgent())) return;
            saved.value = '';
            await load();
        }

        async function save(markdown, letterheadId, summaryMarkdown, fromVersion) {
            if (busy.value || conflict.value) return;
            const result = checkTemplate(markdown);
            saved.value = '';
            if (result.issue) { error.value = result.issue.text; return; }
            busy.value = true;
            error.value = '';
            const kind = selectedType.value;
            try {
                const res = await client.request(PATH + '/' + encodeURIComponent(kind), {
                    method: 'PUT',
                    body: { expected_version: selected.value.version, markdown, letterhead_template_id: letterheadId,
                        summary_markdown: summaryMarkdown },
                });
                if (res.outcome === 'cancelled') return;
                if (res.outcome !== 'ok') {
                    conflict.value = res.status === 409;
                    const unclear = res.outcome === 'UNKNOWN' || res.status === 408 || res.status == null;
                    error.value = conflict.value ? 'Jemand hat die Vorlage inzwischen geändert. Ihre Fassung wurde nicht gespeichert. Bitte neu laden.'
                        : unclear ? 'Speicherstatus nicht bestätigt. Bitte den aktuellen Stand prüfen, bevor Sie erneut speichern.'
                        : res.code === 'summary_markdown_too_large' ? 'Die Vorlage für die Zusammenfassung ist zu lang (höchstens 8000 Zeichen).'
                        : res.code === 'invalid_summary_markdown' ? 'Bitte prüfen Sie den Text der Vorlage für die Zusammenfassung.'
                        : res.status === 413 ? TOO_LONG
                        : res.status === 422 && letterheadId ? 'Der gewählte Briefkopf ist nicht mehr verfügbar. Bitte einen anderen Briefkopf wählen oder «Kein Briefkopf».'
                        : res.status === 422 ? 'Die Vorlage enthält eine nicht erlaubte Zeile. Bitte HTML, Links, Tabellen und Code entfernen.'
                        : res.status === 403 || res.status === 401 ? 'Sie haben keinen Zugriff auf die Diktatvorlagen.'
                        : 'Die Vorlage konnte nicht gespeichert werden. Bitte später erneut versuchen.';
                    return;
                }
                items.value = items.value.map((row) => row.recording_type === kind ? res.data : row);
                take(res.data);
                saved.value = fromVersion
                    ? 'Version ' + fromVersion + ' wurde als neue Version ' + res.data.version + ' übernommen.'
                    : 'Gespeichert als Version ' + res.data.version + '.';
            } finally {
                busy.value = false;
            }
        }

        async function showVersions() {
            if (busy.value) return;
            busy.value = true;
            error.value = '';
            try {
                const res = await client.request(PATH + '/' + encodeURIComponent(selectedType.value) + '/versions');
                if (res.outcome === 'cancelled') return;
                if (res.outcome !== 'ok') { error.value = 'Die früheren Versionen konnten nicht geladen werden.'; return; }
                versions.value = [...(res.data.items || [])].sort((a, b) => b.version - a.version);
            } finally {
                busy.value = false;
            }
        }

        async function view(version) {
            if (busy.value) return;
            busy.value = true;
            error.value = '';
            try {
                const res = await client.request(PATH + '/' + encodeURIComponent(selectedType.value) + '/versions/' + version);
                if (res.outcome === 'cancelled') return;
                if (res.outcome !== 'ok') { error.value = 'Version ' + version + ' konnte nicht geladen werden.'; return; }
                viewing.value = res.data;
            } finally {
                busy.value = false;
            }
        }

        async function adopt() {
            const old = viewing.value;
            if (!old || !(await leaveDraft())) return;
            await save(old.markdown, old.letterhead_template_id || null, old.summary_markdown ?? null, old.version);
        }

        const leavePage = async () => (await leaveDraft()) && (await leaveAgent());
        onMounted(() => {
            if (typeof window !== 'undefined') {
                window.addEventListener('beforeunload', onLeave);
                window.__ploudrliFormLeave = leavePage;
            }
            load();
        });
        onBeforeUnmount(() => {
            if (typeof window !== 'undefined') {
                window.removeEventListener('beforeunload', onLeave);
                if (window.__ploudrliFormLeave === leavePage) delete window.__ploudrliFormLeave;
            }
            if (!props.client) client.switchContext({ accountId: 'leave' });
        });
        return { items, loaded, letterheads, selectedType, selected, draft, busy, loadError, loadState, error, conflict, saved, versions, viewing,
            dirty, check, viewingCheck, privacyMissing, letterheadChoices, letterheadName, changedText, when, PRIVACY_HINT,
            summaryText, summaryBlank, MAX_CHARS, TEMPLATE_TOOLS, edit, editSummary, restoreSummary, pickLetterhead, choose, reload,
            agentKnown, pane, part, agentDefault, agentCurrent, agentDraft, agentInput, agentDirty, agentBusy, agentError, agentSaved, saveAgent,
            save, showVersions, view, adopt };
    },
    template: `
<section class="v8-page clinic-recording-templates" aria-labelledby="rt-title" data-testid="clinic-recording-templates">
    <header class="pagehead"><div>
        <h1 id="rt-title">Diktatvorlagen</h1>
        <p class="subline">Für jede Aufnahmeart gibt es eine Vorlage für das Dokument und eine für die Zusammenfassung. Beim Speichern entsteht eine neue Version; frühere Versionen bleiben erhalten.</p>
    </div></header>
    <admin-list-state v-if="busy && !items.length && !loadError" state="loading" text="Diktatvorlagen werden geladen …"></admin-list-state>
    <admin-list-state v-if="loadState" :state="loadState" :text="loadError" data-testid="rt-load-error">
        <button v-if="loadState === 'error'" type="button" class="btn btn--ghost" :disabled="busy" @click="reload">Erneut laden</button>
    </admin-list-state>
    <div v-if="agentKnown && !loadError" class="tabs" role="tablist" aria-label="Was Sie bearbeiten">
        <button type="button" class="tab" role="tab" :aria-selected="pane === 'types' ? 'true' : 'false'" @click="pane = 'types'">Aufnahmearten</button>
        <button type="button" class="tab" role="tab" data-testid="rt-pane-agent" :aria-selected="pane === 'agent' ? 'true' : 'false'" @click="pane = 'agent'">Globale Anweisung</button>
    </div>
    <section v-if="agentKnown && !loadError" :hidden="pane !== 'agent'" class="cadm-card cadm-card--zones cadm-card--form" aria-labelledby="rt-agent-title" data-testid="rt-agent">
        <header class="cadm-card__head"><h2 id="rt-agent-title" class="cadm-card__title">Globale Anweisung</h2></header>
        <form @submit.prevent="saveAgent()">
          <div class="cadm-card__body">
            <div class="field">
                <label for="rt-agent-prompt">Anweisung für Zusammenfassungen</label>
                <small id="rt-agent-help">Gilt für alle Zusammenfassungen. Sie wird nicht zusammen mit einer Aufnahmeart gespeichert.</small>
                <textarea id="rt-agent-prompt" ref="agentInput" rows="4" class="w-full" :maxlength="MAX_CHARS" required
                    aria-describedby="rt-agent-help" :disabled="busy || agentBusy" :value="agentDraft"
                    data-testid="rt-agent-prompt" @input="agentDraft = $event.target.value; agentSaved = ''; agentError = ''"></textarea>
            </div>
            <p v-if="agentError" class="note warning" role="alert" data-testid="rt-agent-error" v-text="agentError"></p>
          </div>
            <div class="cadm-card__foot"><div class="cadm-card__actions">
                <button type="submit" class="!min-h-12" data-testid="rt-agent-save"
                    :disabled="busy || agentBusy || !agentDirty || !agentDraft.trim()">Anweisung speichern</button>
                <button type="button" class="btn btn--ghost min-h-12" data-testid="rt-agent-restore" @click="saveAgent(true)"
                    :disabled="busy || agentBusy || (agentCurrent === agentDefault && !agentDirty)">Standard wiederherstellen</button>
                <span v-if="agentSaved" role="status" data-testid="rt-agent-saved" v-text="agentSaved"></span>
            </div></div>
        </form>
    </section>
    <admin-list-state v-if="loaded && !items.length && !loadError" state="empty" icon="empty" title="Keine Aufnahmearten"
        text="Es sind keine Aufnahmearten eingerichtet. Bitte die technische Betreuung informieren." data-testid="rt-empty"></admin-list-state>
    <template v-if="items.length">
      <div :hidden="agentKnown && pane !== 'types'">
        <div class="tabs rt-types" role="tablist" aria-label="Aufnahmearten">
            <button v-for="row in items" :key="row.recording_type" type="button" class="tab rt-type" role="tab"
                :aria-pressed="row.recording_type === selectedType ? 'true' : 'false'"
                :aria-selected="row.recording_type === selectedType ? 'true' : 'false'"
                :data-testid="'rt-type-' + row.recording_type" @click="choose(row)"
                v-text="row.label"></button>
        </div>
        <div class="rt-type-pick">
            <label for="rt-type-select">Aufnahmeart</label>
            <select id="rt-type-select" class="min-h-12" :value="selectedType" :disabled="busy"
                @change="choose(items.find((row) => row.recording_type === $event.target.value))">
                <option v-for="row in items" :key="row.recording_type" :value="row.recording_type" v-text="row.label"></option>
            </select>
        </div>
        <section v-if="selected" class="cadm-card cadm-card--zones" aria-labelledby="rt-edit-title" data-testid="rt-editor">
            <header class="cadm-card__head">
                <h2 id="rt-edit-title" class="cadm-card__title" v-text="'Vorlage «' + selected.label + '»'"></h2>
                <p class="hint" v-text="'Aktuell Version ' + selected.version + ' · ' + changedText(selected)"></p>
            </header>
            <div class="cadm-card__body">
            <p v-if="privacyMissing" class="note warning !mt-0" role="status" data-testid="rt-privacy-warning">
                Der Hinweis «{{ PRIVACY_HINT }}» fehlt. Bitte diese Zeile wieder an den Anfang setzen:
                <strong>&gt; Nur für Sie sichtbar. {{ PRIVACY_HINT }}.</strong>
            </p>
            <div class="tabs" role="tablist" aria-label="Entwurf dieser Aufnahmeart">
                <button type="button" class="tab" role="tab" data-testid="rt-pane-document"
                    :aria-selected="part === 'document' ? 'true' : 'false'" @click="part = 'document'">Dokument</button>
                <button type="button" class="tab" role="tab" data-testid="rt-pane-summary"
                    :aria-selected="part === 'summary' ? 'true' : 'false'" @click="part = 'summary'">Zusammenfassung</button>
            </div>
            <div :hidden="part !== 'document'" class="grid grid-cols-1 gap-5 lg:grid-cols-2">
                <div class="field !mb-0">
                    <label for="rt-markdown">Text der Vorlage</label>
                    <markdown-editor id="rt-markdown" :model-value="draft.markdown" :rows="16" describedby="rt-markdown-help" :disabled="busy"
                        testid="rt-document" area-testid="rt-markdown" :tools="TEMPLATE_TOOLS" @update:model-value="edit"></markdown-editor>
                    <small id="rt-markdown-help">So schreiben Sie: «## Überschrift», «- Aufzählung», «1. Nummer», «**fett**», «*kursiv*», «&gt; Hinweis».</small>
                </div>
                <div class="min-w-0" aria-labelledby="rt-preview-title" role="region">
                    <h3 id="rt-preview-title">So sieht die Vorlage aus</h3>
                    <p class="hint">Vorschau des Entwurfs, noch nicht gespeichert.</p>
                    <p v-if="check.issue" class="note warning !mt-0" data-testid="rt-issue" v-text="check.issue.text"></p>
                    <template-preview v-else :blocks="check.blocks"></template-preview>
                </div>
            </div>
            <div :hidden="part !== 'summary'" class="field">
                <label for="rt-summary-markdown">Vorlage für die Zusammenfassung</label>
                <small id="rt-summary-help">Überschriften und Regeln für die automatische Zusammenfassung dieser Aufnahmeart. Der Dokumenttext bleibt erhalten.</small>
                <markdown-editor id="rt-summary-markdown" :model-value="summaryText" :rows="8" :maxlength="MAX_CHARS" :disabled="busy"
                    :describedby="summaryBlank ? 'rt-summary-help rt-summary-blank' : 'rt-summary-help'" :invalid="summaryBlank"
                    testid="rt-summary" area-testid="rt-summary-markdown" :tools="TEMPLATE_TOOLS" @update:model-value="editSummary"></markdown-editor>
                <small v-if="summaryBlank" id="rt-summary-blank" role="status">Geben Sie eine Vorlage ein oder stellen Sie den Standard wieder her.</small>
                <div class="actions mt-2">
                    <button type="button" class="btn btn--ghost min-h-12" :disabled="busy || draft.summaryMarkdown === null"
                        data-testid="rt-summary-restore" @click="restoreSummary">Standard wiederherstellen</button>
                </div>
            </div>
            <div class="field mt-5 max-w-xl">
                <label for="rt-letterhead">Briefkopf für Word</label>
                <select id="rt-letterhead" :value="draft.letterheadId || ''" class="!min-h-12" :disabled="busy"
                    data-testid="rt-letterhead" @change="pickLetterhead($event.target.value)">
                    <option value="" :selected="!draft.letterheadId">Kein Briefkopf</option>
                    <option v-for="lh in letterheadChoices" :key="lh.id" :value="lh.id" :disabled="lh.gone"
                        :selected="draft.letterheadId === lh.id" v-text="lh.name"></option>
                </select>
                <small>Briefköpfe werden unter «Befehle und Vorlagen» hochgeladen. Hier stehen nur Word-Briefköpfe für alle.</small>
            </div>
            <div v-if="error" class="note warning" role="alert" data-testid="rt-error">
                <span v-text="error"></span>
                <button v-if="conflict" type="button" class="btn btn--ghost !min-h-12 ml-2" :disabled="busy" @click="reload">Erneut laden</button>
            </div>
            </div>
            <div class="cadm-card__foot"><div class="cadm-card__actions">
                <button type="button" class="primary min-h-12" data-testid="rt-save"
                    :disabled="busy || !dirty || conflict || !!check.issue || summaryBlank"
                    @click="save(draft.markdown, draft.letterheadId, draft.summaryMarkdown)">{{ busy ? 'Wird gespeichert …' : 'Als neue Version speichern' }}</button>
                <button type="button" class="btn btn--ghost min-h-12" data-testid="rt-versions" :disabled="busy" @click="showVersions">Frühere Versionen</button>
                <span v-if="saved" role="status" data-testid="rt-saved" v-text="saved"></span>
            </div></div>
            <section v-if="versions" class="cadm-card__body cadm-card__extra" aria-labelledby="rt-versions-title" data-testid="rt-version-list">
                <h3 id="rt-versions-title">Frühere Versionen</h3>
                <ul class="flex flex-col gap-2">
                    <li v-for="v in versions" :key="v.version" class="flex flex-wrap items-center gap-3">
                        <span><strong v-text="'Version ' + v.version"></strong>
                            <span class="hint" v-text="', ' + (v.created_at ? when(v.created_at) : 'Startvorlage') + (v.created_by ? ', ' + v.created_by : '')"></span></span>
                        <span v-if="v.version === selected.version" class="tag neutral">aktuell</span>
                        <button v-else type="button" class="btn btn--ghost min-h-12" :data-testid="'rt-view-' + v.version" :disabled="busy" @click="view(v.version)">Ansehen</button>
                    </li>
                </ul>
            </section>
            <section v-if="viewing" class="note cadm-card__extra-note" aria-labelledby="rt-old-title" data-testid="rt-old-version">
                <h3 id="rt-old-title" v-text="'Version ' + viewing.version + ' (nur ansehen)'"></h3>
                <p class="hint" v-text="'Briefkopf: ' + letterheadName(viewing)"></p>
                <p v-if="viewingCheck.issue" class="hint" v-text="viewingCheck.issue.text"></p>
                <template-preview v-else :blocks="viewingCheck.blocks"></template-preview>
                <h4 class="mt-3">Vorlage für die Zusammenfassung</h4>
                <p class="whitespace-pre-wrap break-words" v-text="viewing.summary_markdown ?? viewing.default_summary_markdown"></p>
                <div class="actions mt-3">
                    <button type="button" class="btn btn--ghost min-h-12" data-testid="rt-adopt" :disabled="busy || conflict" @click="adopt">Als neue Version übernehmen</button>
                    <button type="button" class="btn btn--ghost min-h-12" :disabled="busy" @click="viewing = null">Schliessen</button>
                </div>
            </section>
        </section>
      </div>
    </template>
</section>`,
};
