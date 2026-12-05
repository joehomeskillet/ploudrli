/**
 * Preview and explicit confirmation of bounded metadata assignment rules
 * (PAR-CFG-004, R-039).
 *
 * The model talks to /api/clinic/v1/regex/preview and /regex/apply through the
 * clinic API client. Apply always sends the rule set, text, rule version and
 * input digest of the preview that was shown, so the server can refuse a stale
 * preview. Any edit after a preview discards it and requires a new preview.
 * Rules, dictation text and results stay in memory only: nothing is written to
 * browser storage. Validation failures are shown from the server's safe codes;
 * the engine in src/clinic/presets.py stays the single source of the target and
 * pattern policy.
 */

import { surfaceFor } from './tokens.js';
import { createAdminShellComponents } from './admin-shell.js';
import { AdminIconAction, useAdminFormDialog } from './admin-list.js';
import { confirmDialog } from '../modules/utils/dialogs.js';

const PREVIEW_PATH = '/regex/preview';
const APPLY_PATH = '/regex/apply';
const RULES_PATH = '/regex/rules';
const MAX_TEXT_LENGTH = 10000;
const TARGET_LABELS = Object.freeze({
    title: 'Titel', dictation_name: 'Diktatname', notes: 'Anmerkungen', remarks: 'Bemerkungen',
    priority: 'Dringlichkeit', urgency: 'Dringlichkeit (alternatives Feld)', deadline: 'Frist', due_date: 'Fälligkeit',
});
const EDIT_TARGETS = ['title', 'notes', 'priority', 'deadline'];
// Flat sub-views of the admin page (ABP-05): managing rules and testing them are separate tabs.
const VIEWS = Object.freeze([{ id: 'rules', label: 'Regeln' }, { id: 'test', label: 'Testen' }]);
export const MANAGE_TEXT = Object.freeze({
    lead: 'Regeln schlagen aus dem Diktattext Werte für Diktatangaben vor; übernommen wird nur auf Bestätigung.',
    empty: 'Noch keine Regeln vorhanden. Mit «Regel hinzufügen» legen Sie die erste Regel an.',
    range: 'Geprüfter Textbereich',
    testScope: 'Die Vorschau wendet die Regeln auf einen Beispieltext an und braucht ein Diktat, auf das Sie zugreifen dürfen. Zum Ausprobieren ein Testdiktat verwenden.',
    testEmpty: 'Noch keine Regeln vorhanden. Legen Sie zuerst unter «Regeln» eine Regel an.',
    preview: 'Vorschau erstellen',
    previewOnly: 'Nur Vorschau: Am Diktat wurde nichts geändert.',
    caption: 'Vorgeschlagene Werte',
    stale: 'Regeln, Text oder Diktat wurden geändert. Die bisherige Vorschau ist veraltet und kann nicht übernommen werden. Erstellen Sie die Vorschau neu.',
});

export const LABELS = Object.freeze({
    title: 'Regeln für Diktatangaben',
    rulesLegend: 'Regeln',
    rule: 'Regel',
    name: 'Name',
    pattern: 'Muster',
    target: 'Zielfeld',
    replacement: 'Ersetzung',
    addRule: 'Regel hinzufügen',
    removeRule: 'Regel entfernen',
    text: 'Eingabetext',
    preview: 'Vorschau',
    apply: 'Übernehmen',
    discard: 'Vorschau verwerfen',
    retry: 'Erneut versuchen',
    field: 'Feld',
    oldValue: 'Bisheriger Wert',
    newValue: 'Neuer Wert',
    noMatch: 'Keine passende Regel gefunden.',
    truncated: 'Der Text wurde für die Vorschau gekürzt.',
    ruleVersion: 'Regelversion',
    inputDigest: 'Eingabe-Prüfsumme',
    applyHint: 'Es wird nur übernommen, was die Vorschau zeigt.',
    previewing: 'Vorschau wird berechnet.',
    applying: 'Werte werden übernommen.',
    applied: 'Die Werte wurden übernommen.',
    invalidPattern: 'Ungültiges oder zu aufwendiges Muster.',
    // POLICY_DENIED covers both an actor denial and a forbidden target; the server does not separate them.
    forbiddenTarget: 'Keine Berechtigung oder Zielfeld nicht erlaubt.',
    stale: 'Regeln oder Text haben sich geändert. Erstellen Sie die Vorschau erneut.',
    denied: 'Keine Berechtigung für diese Aktion.',
    failed: 'Die Aktion ist fehlgeschlagen.',
    invalidRule: 'Die Regel wurde nicht gespeichert. Prüfen Sie das Suchmuster und den eingesetzten Text.',
    applyConflict: 'Die Werte wurden nicht übernommen. Öffnen Sie das Diktat zur Bearbeitung und berechnen Sie die Vorschau erneut.',
});

const FAILURE = Object.freeze({
    INVALID_PAYLOAD: 'invalidPattern',
    POLICY_DENIED: 'forbiddenTarget',
    REVISION_CONFLICT: 'stale',
});

function failureKey(outcome, code) {
    if (FAILURE[code]) return FAILURE[code];
    if (outcome === 'permission') return 'denied';
    if (outcome === 'conflict') return 'stale';
    return 'failed';
}

function emptyRule() {
    return { name: '', pattern: '', target_field: '', replacement: '', priority_order: 100, max_input_length: MAX_TEXT_LENGTH };
}

function cleanRule(rule) {
    const out = {
        name: rule.name || 'rule',
        pattern: rule.pattern,
        target_field: rule.target_field,
        priority_order: Number.isInteger(rule.priority_order) ? rule.priority_order : 100,
    };
    if (rule.replacement) out.replacement = rule.replacement;
    if (rule.max_input_length !== undefined && rule.max_input_length !== MAX_TEXT_LENGTH) {
        out.max_input_length = Number(rule.max_input_length);
    }
    return out;
}

/**
 * @param {{request: Function}} client  createClinicApiClient() instance
 * @param {{dictationId: string, currentFields?: object, t?: (key: string) => string}} options
 *   currentFields holds the present metadata values that the preview compares against.
 */
export function createRegexRulesModel(client, options) {
    const opts = options || {};
    const translate = typeof opts.t === 'function' ? opts.t : null;
    const label = (key) => {
        const own = LABELS[key] || key;
        if (!translate) return own;
        const text = translate('clinic.regex.' + key);
        return text && text !== 'clinic.regex.' + key ? text : own;
    };

    const reactive = opts.reactive || ((value) => value);
    const state = reactive({
        rules: opts.manageRules ? [] : [emptyRule()],
        rulesLoaded: !opts.manageRules,
        reloadRequired: false,
        savedRules: [],
        notice: '',
        text: '',
        phase: 'idle', // idle | previewing | preview | applying | applied | failed
        preview: null, // { snapshot, rows, matches, truncated, ruleVersion, inputDigest }
        stale: false, // a shown preview was dropped because rules, text or dictation changed (ABP-05)
        failure: null, // { key, message, code, correlationId, retryable }
        lastAction: null,
    });
    let draftKey = 0;
    const busy = () => ['loading', 'saving', 'previewing', 'applying'].includes(state.phase);
    const limitValid = (rule) => Number.isInteger(rule.max_input_length)
        && rule.max_input_length >= 1 && rule.max_input_length <= MAX_TEXT_LENGTH;
    const validRule = (rule) => limitValid(rule) && Boolean(rule.pattern && rule.target_field);
    const fromSaved = (rule) => ({ ...emptyRule(), ...rule, replacement: rule.replacement ?? '' });
    const isSaved = (rule) => {
        const saved = state.savedRules.find((entry) => entry.id === rule.id);
        return Boolean(saved) && JSON.stringify(cleanRule(rule)) === JSON.stringify(cleanRule(saved));
    };

    function invalidate() {
        if (busy() || state.reloadRequired) return;
        if (state.preview) state.stale = true;
        state.preview = null;
        state.failure = null;
        state.notice = '';
        state.phase = 'idle';
    }

    function fail(action, res) {
        let key = failureKey(res.outcome, res.code);
        if (action === 'save' && res.outcome === 'validation') key = 'invalidRule';
        state.failure = {
            key: key,
            message: label(opts.manageRules && action === 'apply' && key === 'stale' ? 'applyConflict' : key),
            code: res.code || null,
            correlationId: res.correlationId || null,
            retryable: action === 'load' || (action !== 'save' && (res.outcome === 'network' || res.outcome === 'UNKNOWN')),
        };
        state.lastAction = action;
        state.phase = 'failed';
        return state.failure;
    }

    async function loadRules() {
        if (!opts.manageRules || state.rulesLoaded || state.reloadRequired || busy()) return;
        invalidate();
        state.phase = 'loading';
        const res = await client.request(RULES_PATH);
        if (res.outcome !== 'ok' || !Array.isArray(res.data?.rules)) {
            fail('load', res);
            state.failure.message = 'Die gespeicherten Regeln konnten nicht geladen werden.';
            return;
        }
        state.savedRules = res.data.rules.map(fromSaved);
        state.rules = state.savedRules.map((rule) => ({ ...rule, key: ++draftKey }));
        state.rulesLoaded = true;
        state.phase = 'idle';
    }

    function canSave(index) {
        const rule = state.rules[index];
        return opts.manageRules && state.rulesLoaded && !busy() && rule && rule.name.trim()
            && validRule(rule) && !isSaved(rule);
    }

    async function saveRule(index) {
        if (!canSave(index)) return;
        const rule = state.rules[index];
        const body = { ...cleanRule(rule), replacement: rule.replacement || null, max_input_length: rule.max_input_length };
        if (rule.id) body.id = rule.id;
        invalidate();
        state.phase = 'saving';
        const res = await client.request(RULES_PATH, { method: 'POST', body });
        if (res.outcome !== 'ok' || !res.data?.id) {
            fail('save', res);
            state.failure.ruleKey = rule.key;
            if (['ok', 'network', 'UNKNOWN', 'cancelled'].includes(res.outcome)) {
                state.failure.message = 'Das Speichern konnte nicht bestätigt werden. Laden Sie die Seite neu, bevor Sie erneut speichern.';
                state.rulesLoaded = false;
                state.reloadRequired = true;
            }
            return;
        }
        const saved = fromSaved(res.data);
        state.savedRules = [...state.savedRules.filter((entry) => entry.id !== saved.id), saved];
        state.rules[index] = { ...saved, key: rule.key };
        state.phase = 'idle';
        state.notice = 'Regel gespeichert.';
    }

    function canPreview() {
        return state.rulesLoaded && !busy() && Boolean(opts.dictationId) && state.text !== ''
            && state.rules.length > 0 && state.rules.length <= 20 && state.rules.every(validRule);
    }

    function body() {
        const rules = opts.manageRules && state.rules.every(isSaved)
            ? { rule_ids: state.rules.slice().sort((a, b) => a.priority_order - b.priority_order || a.id.localeCompare(b.id)).map((rule) => rule.id) }
            : { rules: state.rules.map(cleanRule) };
        return { dictation_id: String(opts.dictationId), ...rules, text: state.text };
    }

    function rowsFor(fields) {
        const current = opts.currentFields || {};
        return Object.keys(fields).sort().map((field) => ({
            field: field,
            oldValue: String(current[field === 'dictation_name' ? 'title' : field] ?? ''),
            newValue: String(fields[field]),
        }));
    }

    async function runPreview() {
        if (!canPreview()) return null;
        invalidate();
        state.phase = 'previewing';
        const sent = body();
        const res = await client.request(PREVIEW_PATH, { method: 'POST', body: sent });
        if (sent.dictation_id !== String(opts.dictationId)) {
            state.phase = 'idle';
            invalidate();
            return null;
        }
        if (res.outcome !== 'ok' || !res.data) {
            fail('preview', res.outcome === 'ok' ? { outcome: 'UNKNOWN', code: 'UNKNOWN' } : res);
            return null;
        }
        const data = res.data;
        state.stale = false;
        state.preview = {
            snapshot: sent,
            rows: rowsFor(data.resulting_fields || {}),
            matches: Array.isArray(data.matches) ? data.matches : [],
            truncated: data.truncated === true,
            ruleVersion: data.rule_version,
            inputDigest: data.input_digest,
        };
        state.phase = 'preview';
        state.lastAction = null;
        return state.preview;
    }

    // Explicit apply only: sends the exact previewed snapshot with its version and digest.
    async function apply() {
        const shown = state.preview;
        if (state.phase !== 'preview' || !shown || shown.snapshot.dictation_id !== String(opts.dictationId)
            || (opts.manageRules && (!shown.snapshot.rule_ids || !shown.rows.length))) return null;
        state.phase = 'applying';
        state.failure = null;
        const sent = Object.assign({}, shown.snapshot, {
            rule_version: shown.ruleVersion,
            input_digest: shown.inputDigest,
        });
        const res = await client.request(APPLY_PATH, { method: 'POST', body: sent });
        if (res.outcome !== 'ok') {
            const failure = fail('apply', res);
            if (failure.key === 'stale') state.preview = null;
            return null;
        }
        state.phase = 'applied';
        state.lastAction = null;
        return res.data;
    }

    // Retry repeats the failed step; a failed apply returns to the still-valid preview first.
    function retry() {
        if (state.phase !== 'failed' || !state.failure || !state.failure.retryable) return Promise.resolve(null);
        if (state.lastAction === 'load') return loadRules();
        if (state.lastAction === 'apply' && state.preview) {
            state.phase = 'preview';
            return apply();
        }
        return runPreview();
    }

    function discard() {
        invalidate();
        state.stale = false;
    }

    return {
        state: state,
        label: label,
        busy,
        isSaved,
        loadRules,
        canSave,
        saveRule,
        addRule() {
            if (busy() || !state.rulesLoaded || state.rules.length >= 20) return;
            state.rules.push({ ...emptyRule(), key: ++draftKey });
            invalidate();
        },
        removeRule(index) {
            if (busy() || !state.rules[index]) return;
            if (opts.manageRules ? !state.rules[index].id : state.rules.length > 1) {
                state.rules.splice(index, 1);
                invalidate();
                if (opts.manageRules) state.notice = 'Entwurf verworfen.';
            }
        },
        setRule(index, field, value) {
            if (!busy() && state.rules[index] && field in state.rules[index]) {
                state.rules[index][field] = ['priority_order', 'max_input_length'].includes(field) ? Number(value) : value;
                invalidate();
            }
        },
        setText(value) {
            if (busy()) return;
            state.text = String(value);
            invalidate();
        },
        canPreview,
        canApply() {
            return state.phase === 'preview' && state.preview?.rows.length > 0
                && (!opts.manageRules || Boolean(state.preview.snapshot.rule_ids));
        },
        preview: runPreview,
        apply: apply,
        retry: retry,
        discard: discard,
        failureSurface() {
            return state.failure ? surfaceFor('error') : null;
        },
        previewSurface() {
            return surfaceFor(state.phase === 'applied' ? 'success' : 'normal');
        },
    };
}

function style(surface) {
    return {
        background: surface.background,
        color: surface.color,
        border: '1px solid ' + surface.border,
    };
}

const RegexRuleFields = {
    name: 'RegexRuleFields',
    props: { model: { type: Object, required: true }, rule: { type: Object, required: true }, i: { type: Number, required: true }, manageRules: Boolean },
    setup() {
        return { MANAGE_TEXT, TARGET_LABELS, EDIT_TARGETS };
    },
    template: `
    <div class="regex-rule-fields grid gap-3 sm:grid-cols-2">
      <label>
        <span class="mb-1 block text-sm font-medium text-ui-text">{{ model.label('name') }}</span>
        <input type="text" class="field" maxlength="128" :value="rule.name" @input="model.setRule(i, 'name', $event.target.value)">
      </label>
      <label>
        <span class="mb-1 block text-sm font-medium text-ui-text">{{ manageRules ? 'Suchmuster' : model.label('pattern') }}</span>
        <input type="text" class="field font-mono" required maxlength="256" spellcheck="false" :aria-invalid="model.state.failure?.ruleKey === rule.key && model.state.failure?.key === 'invalidRule' ? 'true' : null" :aria-describedby="model.state.failure?.ruleKey === rule.key && model.state.failure?.key === 'invalidRule' ? 'clinic-regex-failure' : null" :value="rule.pattern" @input="model.setRule(i, 'pattern', $event.target.value)">
      </label>
      <label>
        <span class="mb-1 block text-sm font-medium text-ui-text">{{ model.label('target') }}</span>
        <select class="field" required :value="rule.target_field" @change="model.setRule(i, 'target_field', $event.target.value)">
          <option value="" disabled>Feld auswählen</option>
          <option v-if="rule.target_field && !EDIT_TARGETS.includes(rule.target_field)" :value="rule.target_field">{{ TARGET_LABELS[rule.target_field] }}</option>
          <option v-for="target in EDIT_TARGETS" :key="target" :value="target">{{ TARGET_LABELS[target] }}</option>
        </select>
      </label>
      <label>
        <span class="mb-1 block text-sm font-medium text-ui-text">{{ manageRules ? 'Text einsetzen (optional)' : model.label('replacement') }}</span>
        <input type="text" class="field font-mono" maxlength="256" :value="rule.replacement" @input="model.setRule(i, 'replacement', $event.target.value)">
      </label>
    </div>
    <details v-if="manageRules" class="mt-3">
      <summary class="cursor-pointer">{{ MANAGE_TEXT.range }}</summary>
      <label class="mt-2">
        <span class="mb-1 block text-sm font-medium text-ui-text">Zeichen ab Textanfang (1 bis 10’000)</span>
        <input type="number" class="field" min="1" max="10000" step="1" required :value="rule.max_input_length || ''" @input="model.setRule(i, 'max_input_length', $event.target.value)">
      </label>
    </details>`,
};

/**
 * Vue component factory (Vue 3 global build or module passed in).
 * Props: client, dictationId, currentFields, t. Emits "applied" with the server result.
 */
export function createRegexRulesComponent(Vue) {
    return {
        name: 'ClinicRegexRules',
        props: {
            client: { type: Object, required: true },
            dictationId: { type: String, required: true },
            currentFields: { type: Object, default: () => ({}) },
            manageRules: { type: Boolean, default: false },
            t: { type: Function, default: null },
        },
        emits: ['applied'],
        components: { AdminPageHeader: createAdminShellComponents(Vue).AdminPageHeader, AdminIconAction, RegexRuleFields },
        setup(props, ctx) {
            const model = createRegexRulesModel(props.client, {
                get dictationId() { return props.dictationId; },
                get currentFields() { return props.currentFields; },
                manageRules: props.manageRules,
                reactive: Vue.reactive,
                t: props.t,
            });
            Vue.watch(() => props.dictationId, () => model.setText(''));
            if (props.manageRules) Vue.onMounted(model.loadRules);
            // ABP-05: two flat sub-views of the same rule set. Switching keeps every draft and the preview.
            const view = Vue.ref('rules');
            function selectView(id) {
                if (VIEWS.some((entry) => entry.id === id)) view.value = id;
            }
            function onTabKey(event) {
                const at = VIEWS.findIndex((entry) => entry.id === view.value);
                let next = -1;
                if (event.key === 'ArrowRight' || event.key === 'ArrowDown') next = (at + 1) % VIEWS.length;
                else if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') next = (at - 1 + VIEWS.length) % VIEWS.length;
                else if (event.key === 'Home') next = 0;
                else if (event.key === 'End') next = VIEWS.length - 1;
                if (next < 0) return;
                event.preventDefault();
                selectView(VIEWS[next].id);
                Vue.nextTick(() => document.getElementById('clinic-regex-tab-' + VIEWS[next].id)?.focus());
            }
            async function discardDraft(index) {
                const rule = model.state.rules[index];
                const empty = !rule.name && !rule.pattern && !rule.target_field && !rule.replacement
                    && rule.max_input_length === MAX_TEXT_LENGTH;
                if (!empty && !await confirmDialog({
                    title: 'Entwurf verwerfen', message: 'Diesen ungespeicherten Entwurf verwerfen?',
                    confirmLabel: 'Verwerfen', cancelLabel: 'Abbrechen', danger: true,
                })) return;
                // The list may have changed while the question was open
                const at = model.state.rules.indexOf(rule);
                if (at >= 0) model.removeRule(at);
            }
            // Rule form as dialog (Owner 2026-12-04): editKey names the rule shown in the dialog.
            const editKey = Vue.ref(null);
            const editIndex = () => model.state.rules.findIndex((rule) => rule.key === editKey.value);
            const dialogOpen = () => props.manageRules && editKey.value !== null && editIndex() >= 0;
            const editRule = Vue.computed(() => model.state.rules[editIndex()] || null);
            async function cancelEdit() {
                const at = editIndex();
                if (at < 0) { editKey.value = null; return; }
                const rule = model.state.rules[at];
                if (!rule.id) {
                    await discardDraft(at);
                    if (editIndex() < 0) editKey.value = null;
                    return;
                }
                if (!model.isSaved(rule)) {
                    if (!await confirmDialog({
                        title: 'Änderungen verwerfen', message: 'Die ungespeicherten Änderungen an dieser Regel verwerfen?',
                        confirmLabel: 'Verwerfen', cancelLabel: 'Abbrechen', danger: true,
                    })) return;
                    const now = model.state.rules.indexOf(rule);
                    const saved = model.state.savedRules.find((entry) => entry.id === rule.id);
                    if (now >= 0 && saved) model.state.rules[now] = { ...saved, key: rule.key };
                }
                editKey.value = null;
            }
            const { dialog: ruleDialog, cancel: cancelRuleDialog } = useAdminFormDialog(Vue, dialogOpen, cancelEdit);
            function onAdd() {
                const before = model.state.rules.length;
                model.addRule();
                if (model.state.rules.length > before) editKey.value = model.state.rules[model.state.rules.length - 1].key;
            }
            function openEdit(rule) { editKey.value = rule.key; }
            // A new rule that only exists in the open dialog is not listed yet, so the page behind it stays still.
            const listedRules = Vue.computed(() => model.state.rules.filter((rule) => rule.id || rule.key !== editKey.value));
            async function saveEdit() {
                const at = editIndex();
                if (at < 0) return;
                await model.saveRule(at);
                const now = model.state.rules.find((rule) => rule.key === editKey.value);
                if (now && now.id && model.isSaved(now)) editKey.value = null;
            }
            async function onApply() {
                const data = await model.apply();
                if (data !== null) ctx.emit('applied', data);
            }
            function onKeydown(event) {
                if (event.key === 'Escape') model.discard();
            }
            return { model, style, onApply, onKeydown, discardDraft, editKey, editRule, editIndex, ruleDialog, cancelRuleDialog, cancelEdit, onAdd, openEdit, saveEdit, listedRules, view, views: VIEWS, selectView, onTabKey, MANAGE_TEXT, TARGET_LABELS, EDIT_TARGETS };
        },
        template: `
<section class="clinic-regex space-y-4" :aria-label="manageRules ? null : model.label('title')" @keydown="onKeydown">
  <admin-page-header v-if="manageRules" title="Regeln" title-id="cadm-rules-title" :lead="MANAGE_TEXT.lead">
    <template v-if="view === 'rules'" #actions>
      <button type="button" class="btn btn--primary" data-testid="regex-add-rule"
        :disabled="model.busy() || !model.state.rulesLoaded || model.state.rules.length >= 20" aria-haspopup="dialog" @click="onAdd()">{{ model.label('addRule') }}</button>
    </template>
  </admin-page-header>
  <div v-if="manageRules" class="tabs" role="tablist" aria-label="Ansicht der Regeln" data-testid="regex-views" @keydown="onTabKey">
    <button v-for="entry in views" :key="entry.id" type="button" class="tab" role="tab" :id="'clinic-regex-tab-' + entry.id"
      :aria-selected="view === entry.id ? 'true' : 'false'" :aria-controls="'clinic-regex-panel-' + entry.id"
      :tabindex="view === entry.id ? 0 : -1" @click="selectView(entry.id)">{{ entry.label }}</button>
  </div>
  <h2 v-if="!manageRules" class="text-lg font-semibold text-ui-text">{{ model.label('title') }}</h2>
  <button v-if="!manageRules && model.state.rulesLoaded && model.state.rules.length < 20" type="button" class="btn btn--ghost" :disabled="model.busy()" @click="model.addRule()">{{ model.label('addRule') }}</button>
  <div v-show="!manageRules || view === 'rules'" class="space-y-4" :id="manageRules ? 'clinic-regex-panel-rules' : null"
    :role="manageRules ? 'tabpanel' : null" :aria-labelledby="manageRules ? 'clinic-regex-tab-rules' : null" data-testid="regex-panel-rules">
  <div v-if="manageRules && model.state.rulesLoaded" class="cadm-card cadm-card--zones">
    <div class="cadm-card__body cadm-card__body--flush">
      <div v-if="!listedRules.length" class="cadm-list-state cadm-list-state--block" data-list-state="empty">
        <i class="cadm-list-state__icon" data-clinic-icon="empty" aria-hidden="true"></i>
        <p class="cadm-list-state__title">Noch keine Regel</p>
        <p data-testid="regex-empty">{{ MANAGE_TEXT.empty }}</p>
      </div>
      <ul v-else role="list" class="cadm-rows" data-testid="regex-rule-list">
        <li v-for="(rule, i) in listedRules" :key="rule.key" class="cadm-row">
          <span class="cadm-row__main"><strong>{{ rule.name || model.label('rule') + ' ' + (i + 1) }}</strong>
            <span class="cadm-row__meta">{{ TARGET_LABELS[rule.target_field] || '' }}</span></span>
          <span class="cadm-row__side">
            <span v-if="!rule.id" class="pill-status pill-status--pending">Entwurf</span>
            <span v-else-if="model.isSaved(rule)" class="pill-status pill-status--success">Gespeichert</span>
            <admin-icon-action icon="edit" label="Bearbeiten" :aria-label="'Regel ' + (rule.name || (i + 1)) + ' bearbeiten'" :disabled="model.busy() || model.state.reloadRequired" aria-haspopup="dialog" @click="openEdit(rule)"></admin-icon-action>
          </span>
        </li>
      </ul>
    </div>
    <div v-if="listedRules.length" class="cadm-card__foot"><p class="hint">{{ listedRules.length }} {{ listedRules.length === 1 ? 'Regel' : 'Regeln' }}</p></div>
  </div>
  <fieldset v-for="(rule, i) in (manageRules ? [] : model.state.rules)" :key="rule.key || 0" :disabled="model.busy() || model.state.reloadRequired" class="min-w-0 border-b border-ui-border pb-4">
    <legend class="text-sm font-semibold text-ui-text">{{ rule.name || model.label('rule') + ' ' + (i + 1) }}</legend>
    <regex-rule-fields :model="model" :rule="rule" :i="i" :manage-rules="manageRules"></regex-rule-fields>
    <button type="button" class="btn btn--sm btn--ghost mt-3" :disabled="model.state.rules.length < 2" @click="model.removeRule(i)">
      {{ model.label('removeRule') }}
    </button>
  </fieldset>
  <p v-if="manageRules && listedRules.length >= 20" class="text-sm text-ui-text-muted">Die Vorschau prüft höchstens 20 Regeln.</p>
  </div>
  <div v-show="!manageRules || view === 'test'" class="space-y-4" :id="manageRules ? 'clinic-regex-panel-test' : null"
    :role="manageRules ? 'tabpanel' : null" :aria-labelledby="manageRules ? 'clinic-regex-tab-test' : null" data-testid="regex-panel-test">
  <p v-if="manageRules" class="text-sm text-ui-text-muted" data-testid="regex-test-scope">{{ MANAGE_TEXT.testScope }}</p>
  <div v-if="manageRules && model.state.rulesLoaded && !model.state.rules.length" class="cadm-card cadm-card--zones"><div class="cadm-card__body"><p class="text-sm text-ui-text-muted" data-testid="regex-test-empty">{{ MANAGE_TEXT.testEmpty }}</p></div></div>
  <div v-if="!manageRules || model.state.rules.length" :class="manageRules ? 'cadm-card cadm-card--zones cadm-card--form' : 'contents'">
  <div :class="manageRules ? 'cadm-card__body' : 'contents'">
  <fieldset class="regex-test min-w-0 space-y-3" :disabled="model.busy() || model.state.reloadRequired">
    <legend v-if="manageRules" class="text-sm font-semibold text-ui-text">Regeln prüfen</legend>
    <slot name="dictation"></slot>
    <label class="block">
      <span class="mb-1 block text-sm font-medium text-ui-text">{{ manageRules ? 'Beispieltext' : model.label('text') }}</span>
      <textarea rows="4" class="field" maxlength="10000" :value="model.state.text" @input="model.setText($event.target.value)"></textarea>
    </label>
    <button type="button" class="btn" :class="manageRules || !model.state.preview ? 'btn--primary' : 'btn--ghost'" :disabled="!model.canPreview()" @click="model.preview()">{{ manageRules ? MANAGE_TEXT.preview : model.label('preview') }}</button>
  </fieldset>
  </div>
  </div>
  <p v-if="manageRules && model.state.stale && !model.state.preview && model.state.phase !== 'previewing'" role="status" class="text-sm text-ui-text-muted" data-testid="regex-stale">{{ MANAGE_TEXT.stale }}</p>
  </div>
  <dialog v-if="manageRules" ref="ruleDialog" class="clinic-dialog clinic-dialog--wide" aria-labelledby="clinic-regex-dialog-title" data-testid="popup-regex-create"
    @cancel.prevent="cancelRuleDialog()" @keydown.escape.stop>
    <div v-if="editRule">
      <header class="clinic-dialog__head"><h2 id="clinic-regex-dialog-title" class="clinic-dialog__title">{{ editRule.id ? 'Regel bearbeiten' : model.label('addRule') }}</h2></header>
      <div class="clinic-dialog__body">
        <fieldset :disabled="model.busy() || model.state.reloadRequired" class="min-w-0 border-0 p-0">
          <regex-rule-fields :model="model" :rule="editRule" :i="editIndex()" :manage-rules="true"></regex-rule-fields>
        </fieldset>
        <p v-if="model.state.failure?.ruleKey === editRule.key && model.state.lastAction === 'save'" id="clinic-regex-failure" role="alert" class="banner banner--danger">{{ model.state.failure.message }}</p>
      </div>
      <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
        <button type="button" class="button" @click="cancelEdit()">Abbrechen</button>
        <button type="button" class="button accent" :disabled="!model.canSave(editIndex())" @click="saveEdit()">Regel speichern</button>
      </div></footer>
    </div>
  </dialog>
  <div role="status" aria-live="polite">
    <p v-if="model.state.phase === 'loading'">Gespeicherte Regeln werden geladen …</p>
    <p v-if="model.state.phase === 'saving'">Regel wird gespeichert …</p>
    <p v-if="model.state.notice">{{ model.state.notice }}</p>
    <p v-if="model.state.phase === 'previewing'" class="text-sm text-[var(--text-muted)]">{{ model.label('previewing') }}</p>
    <p v-if="model.state.phase === 'applying'" class="text-sm text-[var(--text-muted)]">{{ model.label('applying') }}</p>
    <p v-if="model.state.phase === 'applied'" :style="style(model.previewSurface())" class="rounded-lg border p-3 text-sm">{{ model.label('applied') }}</p>
  </div>
  <template v-if="!manageRules || model.state.lastAction === 'load' || view === 'test'">
  <div v-if="model.state.failure && model.state.lastAction !== 'save'" role="alert" class="banner banner--danger">
    <p>{{ model.state.failure.message }}</p>
    <button v-if="model.state.failure.retryable" type="button" class="btn btn--sm btn--ghost mt-2" @click="model.retry()">{{ model.label('retry') }}</button>
  </div>
  </template>
  <div v-if="model.state.preview" v-show="!manageRules || view === 'test'" role="region" :aria-label="model.label('preview')" class="space-y-3" data-testid="regex-preview">
    <p v-if="manageRules && model.state.phase !== 'applied'" class="text-sm text-ui-text-muted" data-testid="regex-preview-only">{{ MANAGE_TEXT.previewOnly }}</p>
    <div class="overflow-x-auto rounded-lg border border-[var(--border-primary)]">
      <table class="min-w-full divide-y divide-[var(--border-primary)] text-sm">
        <caption class="bg-[var(--bg-tertiary)] px-4 py-2 text-left text-sm font-semibold text-[var(--text-primary)]">{{ manageRules ? MANAGE_TEXT.caption : model.label('preview') }}</caption>
        <thead class="bg-[var(--bg-tertiary)]"><tr>
          <th scope="col" class="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-[var(--text-muted)]">{{ model.label('field') }}</th>
          <th scope="col" class="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-[var(--text-muted)]">{{ model.label('oldValue') }}</th>
          <th scope="col" class="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-[var(--text-muted)]">{{ model.label('newValue') }}</th>
        </tr></thead>
        <tbody class="divide-y divide-[var(--border-primary)] bg-[var(--bg-secondary)]">
          <tr v-for="row in model.state.preview.rows" :key="row.field">
            <th scope="row" class="px-4 py-3 text-left text-sm font-medium text-[var(--text-primary)]">{{ manageRules ? TARGET_LABELS[row.field] : row.field }}</th><td class="px-4 py-3 text-sm text-[var(--text-secondary)]">{{ row.oldValue || (manageRules ? 'Nicht angezeigt' : '–') }}</td><td class="px-4 py-3 text-sm text-[var(--text-secondary)]">{{ row.newValue }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-if="!model.state.preview.rows.length" class="rounded-lg border border-dashed border-[var(--border-primary)] p-4 text-sm text-[var(--text-muted)]">{{ model.label('noMatch') }}</p>
    <p v-if="model.state.preview.truncated" class="text-sm text-[var(--text-muted)]">{{ model.label('truncated') }}</p>
    <details v-if="!manageRules" class="text-sm text-ui-text-muted">
      <summary class="cursor-pointer">Weitere Angaben</summary>
      <p>{{ model.label('ruleVersion') }}: <code>{{ model.state.preview.ruleVersion }}</code></p>
      <p class="break-all">{{ model.label('inputDigest') }}: <code>{{ model.state.preview.inputDigest }}</code></p>
    </details>
    <p v-if="manageRules && !model.state.preview.snapshot.rule_ids" class="text-sm text-ui-text-muted">Speichern Sie die Regeln und erstellen Sie die Vorschau erneut, bevor Sie Werte übernehmen.</p>
    <p v-else-if="manageRules" class="text-sm text-ui-text-muted">Öffnen Sie das Diktat zur Bearbeitung, bevor Sie die angezeigten Werte übernehmen.</p>
    <p v-else class="text-sm text-ui-text-muted">{{ model.label('applyHint') }}</p>
    <div class="flex flex-wrap gap-2">
      <button type="button" class="btn" :class="manageRules ? 'btn--ghost' : 'btn--primary'" :disabled="!model.canApply()" @click="onApply">{{ manageRules ? 'Werte im Diktat übernehmen' : model.label('apply') }}</button>
      <button type="button" class="btn btn--ghost" @click="model.discard()">{{ model.label('discard') }}</button>
    </div>
  </div>
</section>`,
    };
}
