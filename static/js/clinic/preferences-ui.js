/**
 * Recipient defaults, self-correction and workstation overrides (w166).
 *
 * PAR-ADM-006, PAR-ADM-007, PAR-ADM-011, PAR-CFG-001. Reuses the clinic api
 * client (static/js/clinic/api-client.js) and the status tokens
 * (static/js/clinic/tokens.js). Server state lives only in memory: nothing is
 * written to browser storage. The server revalidates every save and every use,
 * so removed selections are dropped here after each reload and each context
 * switch, and the server is asked again before the default is applied.
 *
 * German labels go through the injected `t` (existing i18n mechanism, keys
 * `clinic.preferences.*`); the German default applies when a key is missing.
 */

import { surfaceFor } from './tokens.js';
import { confirmDialog } from '../modules/utils/dialogs.js';

const BASE = '/preferences';
export const RECIPIENT_DEFAULT_PATH = BASE + '/recipient-default';

export const MODES = Object.freeze(['all_eligible', 'person', 'staff_pool', 'self_correction']);
const DISPLAY_MODES = ['staff_pool', 'person', 'self_correction', 'all_eligible'];
export const CHOICES = Object.freeze(['default_only', 'staff_pools_only', 'open']);
export const LOCKED_ORIGINS = Object.freeze(['central', 'ceiling']);

export const WORKSTATION_FIELDS = {
    theme_dark_mode: { label: 'Dunkle Darstellung', default: false },
    ui_language: { label: 'Sprache der Oberfläche', default: 'de', options: [
        ['de', 'Deutsch'], ['en', 'Englisch'], ['es', 'Spanisch'], ['fr', 'Französisch'],
        ['pt-BR', 'Portugiesisch (Brasilien)'], ['ru', 'Russisch'], ['zh', 'Chinesisch'],
    ] },
    ui_theme: { label: 'Ansicht', default: 'default', options: [
        ['default', 'Standard'], ['classic', 'Klassisch'], ['workspace', 'Arbeitsbereich'],
        ['focus', 'Fokus'], ['desk', 'Schreibtisch'], ['cards', 'Karten'],
    ] },
    theme_color_scheme: { label: 'Akzentfarbe', default: 'blue', options: [
        ['blue', 'Blau'], ['emerald', 'Grün'], ['purple', 'Violett'], ['rose', 'Rosé'], ['amber', 'Bernstein'], ['teal', 'Türkis'],
    ] },
    audio_player_position: { label: 'Position der Wiedergabe', default: 'bottom', options: [['bottom', 'Unten'], ['top', 'Oben']] },
    keyboard_shortcuts: { label: 'Tastenkürzel', default: true },
    show_timestamps_simple_view: { label: 'Zeitangaben im Text anzeigen', default: false },
    editor_autosave: { label: 'Text automatisch speichern', default: false },
};

export const WORKSTATION_ORIGINS = Object.freeze({
    workstation: 'Persönlich', central: 'Zentral festgelegt', ceiling: 'Zentral begrenzt',
});

const LABELS = Object.freeze({
    'clinic.preferences.title': 'Persönliche Vorgaben',
    'clinic.preferences.mode': 'An wen gehen Ihre Berichte normalerweise?',
    'clinic.preferences.mode.all_eligible': 'Keine feste Vorgabe',
    'clinic.preferences.mode.person': 'An eine bestimmte Person',
    'clinic.preferences.mode.staff_pool': 'An ein Sekretariat',
    'clinic.preferences.mode.self_correction': 'Ich schreibe selbst (Selbstkorrektur)',
    'clinic.preferences.target': 'Empfänger auswählen',
    'clinic.preferences.target_pool': 'Sekretariat wählen',
    'clinic.preferences.target_unknown': 'Unbekannter Empfänger',
    'clinic.preferences.choice': 'Beim Diktat darf ich davon abweichen',
    'clinic.preferences.choice.default_only': 'Nein, immer an die Vorgabe',
    'clinic.preferences.choice.staff_pools_only': 'Nur an ein anderes Sekretariat',
    'clinic.preferences.choice.open': 'An Personen und Sekretariate',
    'clinic.preferences.default_missing': 'Noch kein Standardempfänger gespeichert.',
    'clinic.preferences.default_unavailable': 'Der bisherige Standardempfänger ist nicht mehr verfügbar.',
    'clinic.preferences.teams_empty': 'Es ist kein Sekretariat verfügbar.',
    'clinic.preferences.workstation': 'Arbeitsplatz',
    'clinic.preferences.save': 'Speichern',
    'clinic.preferences.cancel': 'Abbrechen',
    'clinic.preferences.retry': 'Erneut versuchen',
    'clinic.preferences.reload': 'Neu laden',
    'clinic.preferences.removed': 'Die gewählte Auswahl ist nicht mehr verfügbar.',
    'clinic.preferences.saved': 'Gespeichert.',
    'clinic.preferences.loading': 'Wird geladen …',
});

const SERVER_MESSAGES = Object.freeze({
    stale_version: 'Der Stand ist veraltet. Bitte neu laden.',
    recipient_not_eligible: 'Der Empfänger ist nicht mehr berechtigt.',
    not_author_pool: 'Kein Autorenpool zugewiesen.',
    choice_disabled: 'Diese Auswahl ist zentral gesperrt.',
});

function sameList(a, b) {
    return a.length === b.length && a.every((v, i) => v === b[i]);
}

/**
 * @param {{client: {request: Function, switchContext: Function}, workstationId?: string|null,
 *          t?: (key: string) => string}} deps
 */
export function createPreferencesController(deps) {
    const client = deps.client;
    const translate = typeof deps.t === 'function' ? deps.t : null;
    let workstationId = deps.workstationId || null;
    let inherited = {};
    let generation = 0;
    const listeners = new Set();

    function label(key) {
        const text = translate ? translate(key) : key;
        return text && text !== key ? text : (LABELS[key] || key);
    }

    const state = {
        loading: false,
        busy: false,
        error: null, // { outcome, code, message, retryable }
        notice: null,
        version: 0,
        mode: 'all_eligible',
        targetIds: [],
        choice: 'open',
        overrides: null,
        recipientChoiceGrant: null,
        defaultTargets: null,
        hasDefault: false,
        workstation: { values: {}, origins: {}, version: 0 },
        draft: { mode: 'all_eligible', targetIds: [], choice: 'open', changes: {} },
    };

    function emit() {
        for (const fn of listeners) fn(state);
    }

    function fail(res, fallbackCode) {
        const code = res.code || fallbackCode || null;
        const message = SERVER_MESSAGES[String(code).toLowerCase()] || res.message || 'Die Einstellungen konnten nicht geladen oder gespeichert werden.';
        state.error = {
            outcome: res.outcome, code, message,
            retryable: res.outcome === 'network' || res.outcome === 'UNKNOWN',
        };
        return false;
    }

    // Targets the server no longer offers are dropped from the draft.
    function revalidate() {
        const draft = state.draft;
        let removed = false;
        if (modeAllowed(draft.mode) && (draft.mode === 'person' || draft.mode === 'staff_pool')) {
            const offered = new Set(optionIds(draft.mode));
            const kept = draft.targetIds.filter((id) => offered.has(String(id)));
            if (!sameList(kept, draft.targetIds)) {
                draft.targetIds = kept;
                removed = true;
            }
        }
        if (draft.mode === 'self_correction' && state.overrides && state.overrides.self_correction === false) {
            draft.mode = 'all_eligible';
            removed = true;
        }
        for (const key of Object.keys(draft.changes)) {
            if (isLocked(key)) {
                delete draft.changes[key];
                removed = true;
            }
        }
        if (removed) state.notice = label('clinic.preferences.removed');
        return removed;
    }

    function modeAllowed(mode) {
        return state.recipientChoiceGrant !== 'default_only'
            && (state.recipientChoiceGrant !== 'staff_pools_only' || mode === 'staff_pool');
    }

    function targetOptions(mode) {
        return defaultTargets(mode, state.defaultTargets || state.overrides).map((x) => {
            const value = String(x && typeof x === 'object' ? x.id : x);
            return { value, name: x?.name || label('clinic.preferences.target_unknown') };
        });
    }

    function optionIds(mode) {
        return targetOptions(mode).map((option) => option.value);
    }

    function isLocked(key) {
        return LOCKED_ORIGINS.includes(state.workstation.origins[key]);
    }

    async function load(preserve) {
        const seen = generation;
        state.loading = true;
        state.error = null;
        state.notice = null;
        emit();
        const def = await client.request(RECIPIENT_DEFAULT_PATH);
        if (seen !== generation || def.outcome === 'cancelled') return false;
        if (def.outcome !== 'ok') {
            state.loading = false;
            fail(def);
            emit();
            return false;
        }
        const d = def.data || {};
        state.version = d.version || 0;
        state.mode = d.mode || 'all_eligible';
        state.targetIds = Array.isArray(d.target_ids) ? d.target_ids.map(String) : [];
        state.choice = d.choice || 'open';
        state.overrides = d.overrides || null;
        state.recipientChoiceGrant = CHOICES.includes(d.recipient_choice_grant) ? d.recipient_choice_grant : null;
        state.defaultTargets = d.default_targets || null;
        state.hasDefault = !!d.mode;
        if (!workstationId && deps.issueWorkstation) {
            const issued = await client.request(BASE + '/workstations', { method: 'POST', body: { reuse: true } });
            if (seen !== generation || issued.outcome === 'cancelled') return false;
            if (issued.outcome !== 'ok' || !issued.data?.workstation_id) {
                state.loading = false;
                fail(issued);
                emit();
                return false;
            }
            workstationId = issued.data.workstation_id;
            inherited = issued.data.defaults || {};
        }
        if (workstationId) {
            const ws = await client.request(BASE + '/workstations/' + encodeURIComponent(workstationId));
            if (seen !== generation || ws.outcome === 'cancelled') return false;
            if (ws.outcome !== 'ok') {
                state.loading = false;
                fail(ws);
                emit();
                return false;
            }
            const w = ws.data || {};
            state.workstation = { values: { ...inherited, ...w.values }, origins: w.origins || {}, version: w.version || 0 };
        }
        const { mode, targetIds, choice, changes } = state.draft;
        state.draft = {
            mode: preserve === 'recipient' ? mode : state.mode,
            targetIds: preserve === 'recipient' ? targetIds : state.targetIds.slice(),
            choice: preserve === 'recipient' ? choice : state.choice,
            changes: preserve === 'workstation' ? changes : {},
        };
        revalidate();
        state.loading = false;
        emit();
        return true;
    }

    function setMode(mode) {
        if (!MODES.includes(mode) || !modeAllowed(mode)) return false;
        if (state.recipientChoiceGrant && mode !== state.draft.mode) state.draft.targetIds = [];
        state.draft.mode = mode;
        if (mode !== 'person' && mode !== 'staff_pool') state.draft.targetIds = [];
        if (mode === 'self_correction' && !state.recipientChoiceGrant) state.draft.choice = 'open';
        emit();
        return true;
    }

    function setTarget(id) {
        if (!modeAllowed(state.draft.mode) || !optionIds(state.draft.mode).includes(String(id))) return false;
        state.draft.targetIds = [String(id)];
        emit();
        return true;
    }

    function setChoice(choice) {
        if (state.recipientChoiceGrant || !CHOICES.includes(choice)) return false;
        state.draft.choice = choice;
        emit();
        return true;
    }

    function setWorkstationValue(key, value) {
        if (!Object.hasOwn(state.workstation.values, key) || isLocked(key)) return false;
        if (Object.is(value, state.workstation.values[key])) delete state.draft.changes[key];
        else state.draft.changes[key] = value;
        emit();
        return true;
    }

    async function saveDefault() {
        const seen = generation;
        const d = state.draft;
        if (!modeAllowed(d.mode)) return false;
        if ((d.mode === 'person' || d.mode === 'staff_pool') && d.targetIds.length !== 1) {
            state.error = { outcome: 'validation', code: 'INVALID_PAYLOAD', message: label('clinic.preferences.target'), retryable: false };
            emit();
            return false;
        }
        state.busy = true;
        state.error = null;
        emit();
        const res = await client.request(RECIPIENT_DEFAULT_PATH, {
            method: 'PUT',
            body: {
                mode: d.mode, target_ids: d.targetIds, expected_version: state.version,
                ...(!state.recipientChoiceGrant ? { choice: d.choice } : {}),
            },
        });
        if (seen !== generation || res.outcome === 'cancelled') return false;
        state.busy = false;
        if (res.outcome !== 'ok') {
            fail(res);
            emit();
            return false;
        }
        const loaded = await load('workstation');
        if (loaded) { state.notice = label("clinic.preferences.saved"); emit(); }
        return loaded;
    }

    async function saveWorkstation() {
        if (!workstationId || !Object.keys(state.draft.changes).length) return true;
        const seen = generation;
        state.busy = true;
        state.error = null;
        emit();
        const res = await client.request(BASE + '/workstations/' + encodeURIComponent(workstationId), {
            method: 'PUT',
            body: { changes: state.draft.changes, expected_version: state.workstation.version },
        });
        if (seen !== generation || res.outcome === 'cancelled') return false;
        state.busy = false;
        if (res.outcome !== 'ok') {
            fail(res);
            emit();
            return false;
        }
        const loaded = await load('recipient');
        if (loaded) { state.notice = label("clinic.preferences.saved"); emit(); }
        return loaded;
    }

    function cancel(section) {
        const { recipientDirty, workstationDirty } = view();
        const dirty = { recipient: recipientDirty, workstation: workstationDirty };
        if (state.loading || state.busy || !(dirty[section] ?? (recipientDirty || workstationDirty))) return;
        if (section !== 'workstation') {
            Object.assign(state.draft, { mode: state.mode, targetIds: state.targetIds.slice(), choice: state.choice });
        }
        if (section !== 'recipient') state.draft.changes = {};
        state.error = null;
        state.notice = 'Ungespeicherte Änderungen verworfen.';
        emit();
    }

    // Account or workstation change: abort in-flight calls, drop all state, reload.
    async function switchContext(next) {
        const n = next || {};
        generation += 1;
        state.busy = false;
        inherited = {};
        workstationId = n.workstationId !== undefined ? n.workstationId : (deps.issueWorkstation ? null : workstationId);
        client.switchContext({ accountId: n.accountId, dictationId: n.dictationId });
        state.workstation = { values: {}, origins: {}, version: 0 };
        state.overrides = null;
        state.recipientChoiceGrant = null;
        state.defaultTargets = null;
        state.hasDefault = false;
        state.draft = { mode: 'all_eligible', targetIds: [], choice: 'open', changes: {} };
        return load();
    }

    // Use time: ask the server whether the stored default still applies.
    async function resolve(override) {
        const res = await client.request(BASE + '/recipient-default/resolve', {
            method: 'POST',
            body: { override: override === undefined ? null : override, expected_version: state.version },
        });
        if (res.outcome !== 'ok') {
            fail(res);
            emit();
            return null;
        }
        return res.data;
    }

    function view() {
        const d = state.draft;
        const errorSurface = state.error ? surfaceFor('error') : null;
        const recipientDirty = !sameDefault(d, state);
        const workstationDirty = Object.keys(d.changes).length > 0;
        const grant = state.recipientChoiceGrant;
        const namedDefault = state.mode === 'person' || state.mode === 'staff_pool';
        const defaultName = namedDefault
            ? targetOptions(state.mode).find((target) => state.targetIds.includes(target.value))?.name
            : label('clinic.preferences.mode.' + state.mode);
        const targets = !modeAllowed(d.mode) || !['person', 'staff_pool'].includes(d.mode)
            ? [] : targetOptions(d.mode).map((target) => ({ ...target, selected: d.targetIds.includes(target.value) }));
        const workstationFields = deps.workstationFields ?? Object.keys(state.workstation.values);
        return {
            title: label('clinic.preferences.title'),
            dirty: recipientDirty || workstationDirty,
            recipientDirty,
            workstationDirty,
            recipientChoiceGrant: grant && label('clinic.preferences.choice.' + grant),
            defaultOnly: grant === 'default_only',
            savedDefault: !state.hasDefault ? label('clinic.preferences.default_missing') :
                defaultName || label('clinic.preferences.default_unavailable'),
            targetMessage: grant && (!modeAllowed(d.mode) && grant !== 'default_only'
                ? label('clinic.preferences.default_unavailable') :
                (d.mode === 'staff_pool' && targets.length === 0 ? label('clinic.preferences.teams_empty') : null)),
            modes: DISPLAY_MODES.filter(modeAllowed).map((m) => ({
                value: m,
                label: label('clinic.preferences.mode.' + m),
                selected: d.mode === m,
                disabled: m === 'self_correction' && !!state.overrides && state.overrides.self_correction === false,
            })),
            targets,
            choices: CHOICES.map((c) => ({
                value: c, label: label('clinic.preferences.choice.' + c), selected: d.choice === c,
                disabled: d.mode === 'self_correction' && c !== 'open',
            })),
            settings: workstationFields.filter((key) => Object.hasOwn(state.workstation.values, key)).map((key) => ({
                key,
                label: WORKSTATION_FIELDS[key]?.label || 'Arbeitsplatzwert',
                options: WORKSTATION_FIELDS[key]?.options,
                value: key in d.changes ? d.changes[key] : state.workstation.values[key],
                origin: Object.hasOwn(WORKSTATION_ORIGINS, state.workstation.origins[key])
                    ? WORKSTATION_ORIGINS[state.workstation.origins[key]] : 'Persönlich (Konto)',
                locked: isLocked(key),
                lockedLabel: isLocked(key) ? WORKSTATION_ORIGINS[state.workstation.origins[key]] : '',
            })),
            noOverrides: deps.workstationFields
                ? !workstationFields.some((key) => Object.hasOwn(state.workstation.origins, key))
                : !Object.keys(state.workstation.origins).length,
            error: state.error,
            errorSurface,
            notice: state.notice,
            // Labels and keyboard behaviour for the markup.
            a11y: {
                role: 'form',
                modeGroup: { role: 'radiogroup', label: label('clinic.preferences.mode') },
                choiceGroup: { role: 'radiogroup', label: label('clinic.preferences.choice') },
                alert: { role: 'alert', live: 'assertive' },
                status: { role: 'status', live: 'polite' },
                keys: { select: ['Enter', ' '], move: ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'], cancel: ['Escape'] },
            },
            labels: {
                save: label('clinic.preferences.save'),
                cancel: label('clinic.preferences.cancel'),
                retry: label('clinic.preferences.retry'),
                reload: label('clinic.preferences.reload'),
                target: label(d.mode === 'staff_pool' ? 'clinic.preferences.target_pool' : 'clinic.preferences.target'),
                workstation: label('clinic.preferences.workstation'),
                loading: label('clinic.preferences.loading'),
            },
        };
    }

    // Arrow keys move within a radio group; Escape cancels; wraps around.
    function onKeydown(event, group) {
        const key = event && event.key;
        if (key === 'Escape') {
            cancel();
            return true;
        }
        if (!['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(key)) return false;
        const list = group === 'choice' ? CHOICES : MODES;
        const current = group === 'choice' ? state.draft.choice : state.draft.mode;
        const step = key === 'ArrowUp' || key === 'ArrowLeft' ? -1 : 1;
        const next = list[(list.indexOf(current) + step + list.length) % list.length];
        if (group === 'choice') return setChoice(next);
        return setMode(next);
    }

    return {
        state, view, load, setMode, setTarget, setChoice, setWorkstationValue,
        saveDefault, saveWorkstation, cancel, switchContext, resolve, onKeydown,
        subscribe(fn) {
            listeners.add(fn);
            return () => listeners.delete(fn);
        },
    };
}

function defaultTargets(mode, options) {
    const list = mode === 'person' ? (options?.person || options?.persons) : (options?.staff_pool || options?.staff_pools);
    return Array.isArray(list) ? list : [];
}

export function recipientSummary(data) {
    const { mode } = data;
    if (!mode) return LABELS['clinic.preferences.default_missing'];
    if (mode === 'person' || mode === 'staff_pool') {
        const ids = (data.target_ids ?? []).map(String);
        const name = defaultTargets(mode, data.default_targets).find((target) => ids.includes(String(target?.id)))?.name;
        return name ? `Ihre Berichte gehen an: ${name}` : LABELS['clinic.preferences.default_unavailable'];
    }
    return mode === 'self_correction' ? 'Sie schreiben Ihre Berichte selbst.' : 'Es gilt keine feste Vorgabe.';
}

/** Vue composable: reactive snapshot of the controller view (needs window.Vue). */
export function usePreferences(deps, VueArg) {
    const controller = createPreferencesController(deps);
    const Vue = VueArg || (typeof window !== 'undefined' ? window.Vue : null);
    if (!Vue) return { controller, view: null };
    const view = Vue.shallowRef(controller.view());
    const unsubscribe = controller.subscribe(() => { view.value = controller.view(); });
    return { controller, view, unsubscribe };
}

const feedback = (section) => `
<template v-if="feedbackSection === '${section}'">
  <p v-if="view.error" role="alert" aria-live="assertive" class="mb-3 p-2 border rounded" :style="errorStyle"
     ${section === 'recipient' ? 'data-testid="clinic-preferences-error"' : ''}>{{ view.error.message }}</p>
  <p v-if="view.notice" role="status" aria-live="polite" class="mb-3 p-2 border rounded" :style="noticeStyle"
     ${section === 'recipient' ? 'data-testid="clinic-preferences-notice"' : ''}>{{ view.notice }}</p>
</template>`;

const preferenceActions = (section) => {
    const dirty = `view.${section}Dirty`;
    return `<div class="actions">
      <button ${section === 'recipient' ? 'v-if="!view.defaultOnly" data-testid="clinic-preferences-save"' : 'v-if="view.settings.length"'}
              type="submit" class="btn btn--primary min-h-12" :disabled="!${dirty} || busy">{{ view.labels.save }}</button>
      <button ${section === 'recipient' ? 'v-if="!view.defaultOnly" data-testid="clinic-preferences-cancel"' : 'v-if="view.settings.length"'}
              type="button" class="btn btn--ghost min-h-12" :disabled="!${dirty} || busy" @click="onCancel('${section}')">{{ view.labels.cancel }}</button>
      <button v-if="view.error && view.error.retryable && feedbackSection === '${section}'" type="button" class="btn btn--ghost min-h-12" :disabled="busy"
              @click="${dirty} ? onSave('${section}') : onReload('${section}')">{{ view.labels.retry }}</button>
      <button v-if="view.error?.outcome === 'conflict' && feedbackSection === '${section}'" type="button"
              class="btn btn--ghost min-h-12" :disabled="busy" @click="onReload('${section}')">{{ view.labels.reload }}</button>
    </div>`;
};

const PANEL_TEMPLATE = `
<Teleport v-if="recipientTarget && recipientReady" :to="recipientTarget">
  <section class="clinic-preferences" :aria-label="view.title" data-testid="clinic-preferences">
    <p v-if="loading" role="status">{{ view.labels.loading }}</p>
    <form v-else @submit.prevent="onSave('recipient')" @keydown.esc="onCancel('recipient')" :aria-busy="busy" novalidate>
    ${feedback('recipient')}
    <div v-if="view.defaultOnly" class="mb-4">
      <h3 class="text-sm font-semibold">{{ view.a11y.modeGroup.label }}</h3>
      <p data-testid="clinic-preferences-saved-default">{{ view.savedDefault }}</p>
    </div>
    <fieldset v-else class="mb-4" :aria-label="view.a11y.modeGroup.label" role="radiogroup">
      <legend class="px-1 text-sm font-semibold text-[var(--text-primary)]">{{ view.a11y.modeGroup.label }}</legend>
      <label v-for="m in view.modes" :key="m.value" class="flex cursor-pointer items-center gap-2 min-h-12 rounded-md px-2 py-1.5 text-sm text-[var(--text-primary)] hover:bg-[var(--bg-tertiary)]">
        <input type="radio" name="clinic-preferences-mode" :value="m.value" :checked="m.selected" :disabled="m.disabled || busy"
               :data-testid="'clinic-preferences-mode-' + m.value" @change="controller.setMode(m.value)">
        {{ m.label }}
      </label>
    </fieldset>
    <div v-if="view.targets.length" class="mb-4">
      <label for="clinic-preferences-target" class="mb-1 block text-sm font-medium text-[var(--text-secondary)]">{{ view.labels.target }}</label>
      <select id="clinic-preferences-target" class="field min-h-12 !border-ui-text-muted" :disabled="busy" data-testid="clinic-preferences-target"
              v-model="selectedTarget">
        <option value="" disabled>Bitte wählen</option>
        <option v-for="x in view.targets" :key="x.value" :value="x.value">{{ x.name }}</option>
      </select>
    </div>
    <p v-if="view.targetMessage" role="status" class="mb-4 text-sm">{{ view.targetMessage }}</p>
    ${preferenceActions('recipient')}
    <p v-if="!view.defaultOnly" class="hint mt-2">Erst mit «Speichern» übernommen.</p>
    <button type="button" class="mt-4 min-h-12" :aria-expanded="more ? 'true' : 'false'" aria-controls="clinic-recipient-more"
            @click="openMore">Mehr Möglichkeiten</button>
    <dialog id="clinic-recipient-more" class="clinic-dialog" aria-labelledby="clinic-recipient-more-title" @close="closeMore" @keydown.esc.stop>
      <header class="clinic-dialog__head">
        <div class="clinic-dialog__titles">
          <h2 id="clinic-recipient-more-title" class="clinic-dialog__title" tabindex="-1" autofocus>Mehr Möglichkeiten</h2>
        </div>
      </header>
      <div class="clinic-dialog__body">
        <div v-if="view.recipientChoiceGrant" class="mb-4">
          <h3 class="text-sm font-semibold">Empfängerwahl beim Versand</h3>
          <p data-testid="clinic-preferences-recipient-limit">{{ view.recipientChoiceGrant }} (von der Verwaltung festgelegt)</p>
        </div>
        <fieldset v-else class="mb-4" :aria-label="view.a11y.choiceGroup.label" role="radiogroup">
          <legend class="px-1 text-sm font-semibold text-[var(--text-primary)]">{{ view.a11y.choiceGroup.label }}</legend>
          <label v-for="c in view.choices" :key="c.value" class="flex cursor-pointer items-center gap-2 min-h-12 rounded-md px-2 py-1.5 text-sm text-[var(--text-primary)] hover:bg-[var(--bg-tertiary)]">
            <input type="radio" name="clinic-preferences-choice" :value="c.value" :checked="c.selected" :disabled="c.disabled || busy"
                   :data-testid="'clinic-preferences-choice-' + c.value" @change="controller.setChoice(c.value)">
            {{ c.label }}
          </label>
        </fieldset>
        <slot></slot>
      </div>
      <footer class="clinic-dialog__foot">
        <div class="clinic-dialog__actions">
          <button type="button" class="button" @click="closeMore">Schliessen</button>
        </div>
      </footer>
    </dialog>
    </form>
  </section>
</Teleport>
<section :aria-label="view.labels.workstation">
  <p v-if="loading" role="status">{{ view.labels.loading }}</p>
  <form v-else @submit.prevent="onSave('workstation')" @keydown.esc="onCancel('workstation')" :aria-busy="busy" novalidate>
    ${feedback('workstation')}
    <fieldset v-if="view.settings.length" class="min-w-0" :aria-label="view.labels.workstation">
      <p v-if="view.noOverrides" class="hint mb-2">Es gelten Ihre Kontoeinstellungen.</p>
      <div v-for="s in view.settings" :key="s.key" class="py-1" :data-testid="'clinic-preferences-setting-' + s.key">
        <div class="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm">
          <label :for="'clinic-workstation-' + s.key">{{ s.label }}</label>
          <span class="text-ui-text-muted" :id="'clinic-origin-' + s.key">{{ s.origin }}</span>
        </div>
        <template v-if="s.locked">
          <output :id="'clinic-workstation-' + s.key" :data-testid="'clinic-preferences-locked-' + s.key">
            {{ s.options?.find(([v]) => v === s.value)?.[1] ?? (typeof s.value === 'boolean' ? (s.value ? 'Ein' : 'Aus') : s.value) }}
          </output>
        </template>
        <select v-else-if="s.options || typeof s.value === 'boolean'" :id="'clinic-workstation-' + s.key" :aria-describedby="'clinic-origin-' + s.key" class="field min-h-12 !border-ui-text-muted"
                :value="s.value" :disabled="busy" @change="controller.setWorkstationValue(s.key, typeof s.value === 'boolean' ? $event.target.value === 'true' : $event.target.value)">
          <option v-if="s.options && !s.options.some(([v]) => v === s.value)" :value="s.value">{{ s.value }}</option>
          <option v-for="[value, label] in s.options || [[true, 'Ein'], [false, 'Aus']]" :key="value" :value="value">{{ label }}</option>
        </select>
        <input v-else :id="'clinic-workstation-' + s.key" :aria-describedby="'clinic-origin-' + s.key" type="text" class="field min-h-12 !border-ui-text-muted" :value="s.value" :disabled="busy" @input="controller.setWorkstationValue(s.key, $event.target.value)">
      </div>
    </fieldset>
    ${preferenceActions('workstation')}
  </form>
</section>`;

function sameDefault(draft, state) {
    return draft.mode === state.mode && draft.choice === state.choice && sameList(draft.targetIds, state.targetIds);
}

/**
 * Vue options component for the admin pages. `props` carries the optional `workstationId` and `t`; the shared api
 * client is the only authority: a refused or stale save keeps the draft and shows the server message.
 */
export function createPreferencesComponent(Vue, client, props = {}) {
    return {
        name: 'ClinicPreferences',
        props: { recipientTarget: String, recipientRevision: Number },
        template: PANEL_TEMPLATE,
        setup(componentProps = {}) {
            const { controller, view, unsubscribe } = usePreferences(
                { client, workstationId: props.workstationId || null, issueWorkstation: props.issueWorkstation,
                    workstationFields: props.workstationFields, t: props.t },
                Vue,
            );
            const selectedTarget = Vue.computed({
                get: () => view.value.targets.find((target) => target.selected)?.value || '',
                set: (id) => controller.setTarget(id),
            });
            const loading = Vue.ref(true);
            const busy = Vue.ref(false);
            const more = Vue.ref(false);
            const recipientReady = Vue.ref(false);
            const feedbackSection = Vue.ref('workstation');
            const syncFlags = () => { loading.value = controller.state.loading; busy.value = controller.state.busy; };
            controller.subscribe(syncFlags);
            const errorStyle = Vue.computed(() => {
                const s = view.value.errorSurface;
                return s ? { background: s.background, color: s.color, borderColor: s.border } : {};
            });
            const success = surfaceFor('success');
            const noticeStyle = { background: success.background, color: success.color, borderColor: success.border };

            function onSave(section) {
                if (loading.value || busy.value) return;
                feedbackSection.value = section;
                if (section === 'recipient' && view.value.recipientDirty) return controller.saveDefault();
                if (section === 'workstation' && view.value.workstationDirty) return controller.saveWorkstation();
            }
            async function onReload(section) {
                const dirty = section === 'recipient' ? view.value.recipientDirty : view.value.workstationDirty;
                if (dirty && !await confirmDialog({
                    title: 'Neu laden', message: 'Neu laden und ungespeicherte Änderungen verwerfen?',
                    confirmLabel: 'Verwerfen und neu laden', cancelLabel: 'Abbrechen', danger: true,
                })) return;
                feedbackSection.value = section;
                return controller.load(section === 'recipient' ? 'workstation' : 'recipient');
            }
            function openMore() {
                more.value = true;
                const dialog = document.getElementById('clinic-recipient-more');
                if (dialog && !dialog.open) dialog.showModal();
            }
            function closeMore() {
                more.value = false;
                const dialog = document.getElementById('clinic-recipient-more');
                if (dialog?.open) dialog.close();
            }
            function onCancel(section) {
                if (section === 'recipient' ? !view.value.recipientDirty : !view.value.workstationDirty) return;
                if (!loading.value && !busy.value) feedbackSection.value = section;
                controller.cancel(section);
            }
            if (componentProps.recipientTarget) Vue.watch(() => componentProps.recipientRevision, () => controller.load('workstation'));
            Vue.onMounted(async () => {
                // The shell initially mounts the settings tree off-DOM; resolve the target once attached.
                await controller.load();
                recipientReady.value = true;
                syncFlags();
            });
            Vue.onBeforeUnmount(() => { if (unsubscribe) unsubscribe(); });
            return { controller, view, selectedTarget, loading, busy, more, recipientReady, feedbackSection, errorStyle, noticeStyle, onSave, onReload, onCancel, openMore, closeMore };
        },
    };
}

const PRESET_FIELDS = {
    language: { label: 'Diktatsprache' },
    priority: { label: 'Priorität', options: [[0, 'Niedrig'], [1, 'Normal'], [128, 'Dringend']] },
    security: { label: 'Vertraulichkeit', options: [['normal', 'Normal'], ['confidential', 'Vertraulich'], ['restricted', 'Streng vertraulich']] },
    use_speech_recognition: { label: 'Spracherkennung verwenden' },
    with_approval: { label: 'Abnahme verlangen' },
    pool: { label: 'Schreibgruppe' },
    typist: { label: 'Schreibkraft' },
};
const ON_OFF_OPTIONS = [[true, 'Ein'], [false, 'Aus']];
const PRESET_VALUE_LABELS = new Map([
    ['<Automatisch>', 'Automatisch'], ['<Voreingestellt>', 'Voreingestellt'], ['all_eligible', 'Alle berechtigten Personen'],
]);

const CENTRAL_TEMPLATE = `
<section v-if="!denied" class="mb-6" aria-labelledby="clinic-central-title" data-testid="clinic-central-preferences">
  <admin-page-header title="Vorgaben"></admin-page-header>
  <p v-if="error" role="alert" class="banner banner--danger mb-3">{{ error }}</p>
  <p v-if="notice" role="status" class="banner banner--success mb-3">{{ notice }}</p>
  <form class="cadm-card cadm-card--zones cadm-card--form" @submit.prevent="save" :aria-busy="busy">
    <header class="cadm-card__head"><h2 id="clinic-central-title" class="cadm-card__title">Zentrale Vorgaben</h2></header>
    <div class="cadm-card__body">
      <p class="hint">Jede Schaltfläche speichert nur die ausgewählte Einstellung. Persönliche Werte stehen hier nicht.</p>
      <p v-if="!data && busy" role="status">Zentrale Vorgaben werden geladen …</p>
      <div v-else-if="!data"><button type="button" class="btn btn--ghost min-h-12" @click="load">Erneut laden</button></div>
      <fieldset v-else :disabled="busy" class="min-w-0 border-0 p-0 m-0">
        <div class="cadm-form cadm-form--fields">
          <div class="cadm-field">
            <label for="clinic-central-field">Einstellung</label>
            <select id="clinic-central-field" class="field min-h-12 !border-ui-text-muted" :value="key" @change="select($event.target.value)">
              <optgroup label="Arbeitsplatz">
                <option v-for="f in workstationFields" :key="f.key" :value="f.key">{{ f.label }}</option>
              </optgroup>
              <optgroup v-if="presetFields.length" label="Diktatablauf">
                <option v-for="f in presetFields" :key="f.key" :value="f.key">{{ f.label }}</option>
              </optgroup>
            </select>
          </div>
          <div v-if="field" :key="key" class="cadm-field">
            <label for="clinic-central-value">Neuer Wert</label>
            <select v-if="options" id="clinic-central-value" class="field min-h-12 !border-ui-text-muted" v-model="draftValue">
              <option v-for="[value, label] in options" :key="value" :value="value">{{ label }}</option>
            </select>
            <input v-else id="clinic-central-value" class="field min-h-12 !border-ui-text-muted" type="text" maxlength="128"
                   :required="key !== 'typist'" v-model.trim="draftValue">
          </div>
        </div>
        <div v-if="field" class="mt-4 space-y-2">
          <h3 class="t-subhead">{{ isPreset ? 'Diktatablauf' : 'Arbeitsplatz' }}</h3>
          <p class="hint">{{ isPreset ? 'Gilt für neue Diktate der Einrichtung.' : 'Gilt für die Arbeitsplätze der Einrichtung.' }}</p>
          <p class="hint" role="status" data-testid="central-origin">Herkunft: {{ originLabel }}</p>
          <p class="hint" role="status">{{ currentStatus }}</p>
          <label v-if="isPreset" class="flex items-center gap-2 min-h-12 text-sm cursor-pointer">
            <input type="checkbox" v-model="draftLocked"> Persönliche Änderungen sperren
          </label>
        </div>
      </fieldset>
    </div>
    <footer v-if="data && field" class="cadm-card__foot">
      <div class="cadm-card__actions">
        <button type="submit" class="btn btn--primary min-h-12" :disabled="busy || !dirty">{{ isPreset ? 'Vorgabe speichern' : 'Wert festlegen und sperren' }}</button>
        <button type="button" class="btn btn--ghost min-h-12" data-testid="central-discard" :disabled="busy || !dirty" @click="discard">Änderungen verwerfen</button>
        <button v-if="hasOverride" type="button" class="btn btn--ghost min-h-12" :disabled="busy" @click="remove">
          {{ isPreset ? 'Vorgabe entfernen' : 'Sperre aufheben' }}
        </button>
      </div>
      <p v-if="dirty">Ungespeicherte Änderungen.</p>
    </footer>
  </form>
</section>`;

export function createCentralPreferencesComponent(Vue, client) {
    return {
        name: 'ClinicCentralPreferences',
        template: CENTRAL_TEMPLATE,
        setup() {
            const data = Vue.ref(null);
            const key = Vue.ref('');
            const draftValue = Vue.ref(null);
            const draftLocked = Vue.ref(false);
            const denied = Vue.ref(false);
            const busy = Vue.ref(false);
            const error = Vue.ref('');
            const notice = Vue.ref('');
            const workstationFields = Object.entries(WORKSTATION_FIELDS).map(([key, field]) => ({ key, ...field }));
            const presetFields = Vue.computed(() => Object.entries(PRESET_FIELDS)
                .filter(([id]) => Object.hasOwn(data.value?.preset_defaults ?? {}, id))
                .map(([id, field]) => ({ key: id, ...field, default: data.value.preset_defaults[id] })));
            const preset = Vue.computed(() => presetFields.value.find((f) => f.key === key.value));
            const isPreset = Vue.computed(() => Boolean(preset.value));
            const field = Vue.computed(() => preset.value ?? workstationFields.find((f) => f.key === key.value));
            const values = Vue.computed(() => isPreset.value ? data.value?.presets : data.value?.workstation_locks);
            const hasOverride = Vue.computed(() => key.value in (values.value ?? {}));
            const current = Vue.computed(() => hasOverride.value
                ? (isPreset.value ? values.value[key.value].value : values.value[key.value])
                : field.value?.default);
            const locked = Vue.computed(() => hasOverride.value && (!isPreset.value || values.value[key.value].is_locked));
            const options = Vue.computed(() => field.value?.options ?? (typeof field.value?.default === 'boolean' ? ON_OFF_OPTIONS : null));
            const currentStatus = Vue.computed(() => {
                if (!field.value) return '';
                if (!isPreset.value && !hasOverride.value) return 'Nicht zentral gesperrt: Jede Person stellt diesen Wert selbst ein.';
                const value = options.value?.find(([v]) => v === current.value)?.[1]
                    ?? PRESET_VALUE_LABELS.get(current.value) ?? current.value ?? 'Keine Schreibkraft';
                if (!hasOverride.value) return `Standardwert: ${value}`;
                return locked.value ? `Gesperrter Wert: ${value}` : `Änderbare Vorgabe: ${value}`;
            });
            // PAR-CFG-001: Admin sieht Herkunft je Vorgabe (zentral / System / lokal erlaubt).
            const originLabel = Vue.computed(() => {
                if (!field.value) return '';
                if (!isPreset.value) {
                    return hasOverride.value ? 'Zentral festgelegt' : 'Lokal erlaubt';
                }
                if (!hasOverride.value) return 'Systemvorgabe';
                return locked.value ? 'Zentrale Vorgabe (gesperrt)' : 'Zentrale Vorgabe (änderbar)';
            });
            const dirty = Vue.computed(() => Boolean(field.value) && (draftValue.value !== current.value
                || (isPreset.value && draftLocked.value !== locked.value)));

            async function select(id) {
                // AWP-07 M-05: the app dialog (dialog.clinic-dialog), not the browser's confirm.
                if (id !== key.value && dirty.value && !await confirmDialog({
                    title: 'Ungespeicherte Änderungen',
                    message: 'Die Änderungen an dieser Vorgabe sind noch nicht gespeichert. Wenn Sie wechseln, gehen sie verloren.',
                    confirmLabel: 'Änderungen verwerfen', cancelLabel: 'Weiter bearbeiten', danger: true,
                })) return;
                key.value = id;
                draftValue.value = current.value;
                draftLocked.value = locked.value;
                error.value = '';
                notice.value = '';
            }
            async function load() {
                if (busy.value) return;
                busy.value = true;
                error.value = '';
                try {
                    const result = await client.request(BASE + '/central');
                    denied.value = result.outcome === 'permission';
                    if (result.outcome === 'ok' && result.data) {
                        data.value = result.data;
                        select(workstationFields[0]?.key ?? presetFields.value[0]?.key ?? '');
                    } else {
                        error.value = result.message || 'Zentrale Vorgaben konnten nicht geladen werden.';
                    }
                } catch {
                    error.value = 'Zentrale Vorgaben konnten nicht geladen werden.';
                } finally {
                    busy.value = false;
                }
            }
            async function change(method) {
                if (!data.value || busy.value || !field.value) return false;
                const removing = method === 'DELETE';
                if (removing && (!hasOverride.value || !await confirmDialog({
                    title: isPreset.value ? 'Vorgabe entfernen' : 'Sperre aufheben',
                    message: isPreset.value
                        ? `Vorgabe für «${field.value.label}» entfernen?`
                        : `Sperre für «${field.value.label}» aufheben?`,
                    confirmLabel: isPreset.value ? 'Vorgabe entfernen' : 'Sperre aufheben', cancelLabel: 'Abbrechen',
                    initialFocus: 'cancel',
                }))) return false;
                const id = key.value;
                const value = id === 'typist' && draftValue.value === '' ? null : draftValue.value;
                const body = isPreset.value ? { value, is_locked: draftLocked.value } : { value };
                const path = BASE + (isPreset.value ? '/presets/' : '/workstation-locks/') + id;
                busy.value = true;
                error.value = '';
                notice.value = '';
                try {
                    const result = await client.request(path, removing ? { method } : { method, body });
                    if (result.outcome !== 'ok') {
                        const unclear = result.outcome === 'UNKNOWN' || result.status == null || result.status === 408;
                        error.value = result.outcome === 'conflict'
                            ? 'Die Vorgabe konnte nicht gespeichert werden. Ihre Eingabe bleibt erhalten. Bitte laden Sie den aktuellen Stand und prüfen Sie ihn.'
                            : unclear
                                ? 'Speicherstatus nicht bestätigt. Bitte den aktuellen Stand prüfen, bevor Sie erneut speichern.'
                                : (result.message || 'Die Änderung konnte nicht gespeichert werden.');
                        return false;
                    }
                    if (removing) delete values.value[id];
                    else values.value[id] = isPreset.value ? body : value;
                    select(id);
                    notice.value = removing ? 'Die zentrale Einstellung wurde entfernt.' : 'Die zentrale Einstellung wurde gespeichert.';
                    return true;
                } catch {
                    error.value = 'Die Änderung konnte nicht gespeichert werden.';
                    return false;
                } finally {
                    busy.value = false;
                }
            }
            const onLeave = (event) => {
                if (!dirty.value) return;
                event.preventDefault();
                event.returnValue = '';
            };
            const leavePage = async () => {
                if (!dirty.value) return true;
                return confirmDialog({
                    title: 'Ungespeicherte Änderungen',
                    message: 'Die Änderungen an dieser Vorgabe sind noch nicht gespeichert. Wenn Sie fortfahren, gehen sie verloren.',
                    confirmLabel: 'Änderungen verwerfen', cancelLabel: 'Weiter bearbeiten', danger: true,
                });
            };
            Vue.onMounted(() => {
                if (typeof window !== 'undefined') {
                    window.addEventListener('beforeunload', onLeave);
                    window.__ploudrliFormLeave = leavePage;
                }
                return load();
            });
            Vue.onBeforeUnmount(() => {
                if (typeof window === 'undefined') return;
                window.removeEventListener('beforeunload', onLeave);
                if (window.__ploudrliFormLeave === leavePage) delete window.__ploudrliFormLeave;
            });
            return { data, denied, busy, error, notice, key, field, options, workstationFields, presetFields,
                isPreset, hasOverride, currentStatus, originLabel, dirty, draftValue, draftLocked, select, load,
                // Entwurf zurück auf den zuletzt bestätigten Stand; sendet nichts.
                discard: () => { draftValue.value = current.value; draftLocked.value = locked.value; error.value = ''; notice.value = ''; },
                save: () => change('PUT'), remove: () => change('DELETE') };
        },
    };
}
