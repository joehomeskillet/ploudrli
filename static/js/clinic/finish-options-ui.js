import { createOutputViewController } from './compose-output.js';

// OSD-Q-05: KIS stays out of finish, even when the server lists it.
const OFFERED_IDS = ['clipboard', 'txt', 'rtf', 'docx'];
const BLOCKED_IDS = new Set(['kis', 'kis_draft']);
const unknownResult = () => ({
    phase: 'unknown', label: 'Das Ergebnis ist unbekannt. Bitte den Ausgabestatus prüfen.', job: null,
});

function offeredTargets(targets) {
    return (targets || []).filter((target) => OFFERED_IDS.includes(target.id) && !BLOCKED_IDS.has(target.id));
}

function preselect(targets, formats) {
    const saved = new Set((formats || []).filter((id) => typeof id === 'string' && !BLOCKED_IDS.has(id)));
    // ponytail: «formatted» shares the one Zwischenablage checkbox. Two checkboxes if plain and formatted must diverge.
    if (saved.has('formatted')) saved.add('clipboard');
    const selected = {};
    for (const target of targets) {
        if (saved.has(target.id)) selected[target.id] = true;
    }
    return selected;
}

async function readSavedFormats(client) {
    try {
        const response = await client.request('/preferences/output');
        const formats = response?.outcome === 'ok' ? response.data?.formats : null;
        return Array.isArray(formats) ? formats : [];
    } catch {
        return [];
    }
}

export function createFinishOptionsController({ workflow, client, vue, newKey, clipboard }) {
    const state = (vue?.reactive || ((value) => value))({
        step: null, busy: false, content: false, context: false,
        revision: null, targets: [], selected: {}, results: {}, error: '', savedFormats: [],
    });
    let binding;
    let output;

    function open() {
        if (state.step || state.busy || !workflow.request('release')) return false;
        const { dictationId, etag } = workflow.state;
        const revision = workflow.state.binding.release.transcript_revision_id;
        binding = { dictationId, etag, revision };
        Object.assign(state, { step: 'release', content: false, context: false, revision,
            targets: [], selected: {}, results: {}, error: '', savedFormats: [] });
        return true;
    }

    function close() {
        if (!state.step || state.busy) return false;
        if (state.step === 'release') workflow.cancel();
        state.step = null;
        output = null;
        binding = null;
        return true;
    }

    async function release(withOutput) {
        if (state.step !== 'release' || state.busy || !state.content || !state.context) return;
        state.error = '';
        const { dictationId, etag, revision } = binding;
        if (workflow.state.dictationId !== dictationId || workflow.state.etag !== etag
                || workflow.state.binding.release?.transcript_revision_id !== revision
                || workflow.state.confirming !== 'release') {
            state.error = 'Der Arbeitsstand hat sich geändert. Bitte neu öffnen.';
            return;
        }
        state.busy = true;
        try {
            workflow.state.confirmedContent = state.content;
            workflow.state.confirmedContext = state.context;
            const result = await workflow.confirm();
            if (result?.outcome !== 'ok') {
                state.error = workflow.state.error || 'Fertigstellen konnte nicht bestätigt werden.';
                return;
            }
            state.step = 'done';
            if (!withOutput) return;
            state.step = 'output';
            output = createOutputViewController({
                client, dictationId, vue, newKey, clipboard, includeAllFileFormats: true,
            });
            if (!await output.load({ includePreferences: false })) {
                state.error = 'Die Ausgabeziele konnten nicht geladen werden.';
            } else {
                const formats = await readSavedFormats(client);
                if (result.data?.transcript_revision_id !== revision || output.releasedRevisionId.value !== revision) {
                    state.error = 'Die freigegebene Textrevision konnte für die Ausgabe nicht bestätigt werden.';
                } else {
                    state.savedFormats = formats;
                    state.targets = offeredTargets(output.targets.value);
                    state.selected = preselect(state.targets, formats);
                }
            }
        } catch {
            state.error = state.step === 'release' ? 'Fertigstellen konnte nicht bestätigt werden.'
                : 'Die Ausgabeziele konnten nicht geladen werden.';
        } finally {
            state.busy = false;
        }
    }

    const selectedTargets = () => state.targets.filter((target) => target.available && state.selected[target.id] === true);

    async function copyClipboard() {
        const copier = output.clipboardCopy();
        if (!copier) return { phase: 'unavailable', label: 'Die Zwischenablage ist nicht verfügbar.', job: null };
        const saved = state.savedFormats || [];
        const format = saved.includes('formatted') && !saved.includes('clipboard') ? 'formatted' : 'plain';
        try {
            const copied = await copier.copy(format);
            return { phase: copied?.phase || 'unknown', label: copied?.message || 'Das Kopieren ist fehlgeschlagen.', job: null };
        } catch {
            return { phase: 'failed', label: 'Das Kopieren ist fehlgeschlagen.', job: null };
        }
    }

    async function exportSelected() {
        if (state.step !== 'output' || state.busy || !output || output.releasedRevisionId.value !== binding.revision) return;
        const targets = selectedTargets();
        if (!targets.length) return;
        state.busy = true;
        try {
            const results = new Map();
            for (const target of targets.filter((item) => item.id === 'clipboard')) {
                results.set(target.id, await copyClipboard());
            }
            const files = targets.filter((item) => item.id !== 'clipboard');
            const settled = await Promise.allSettled(files.map((target) => output.exportTo(target.id)));
            files.forEach((target, index) => {
                const result = settled[index];
                results.set(target.id, (result.status === 'fulfilled' && result.value) || unknownResult());
            });
            state.results = Object.fromEntries(targets.map((target) => [target.id, results.get(target.id)]));
            state.step = 'done';
        } finally {
            state.busy = false;
        }
    }

    return { state, open, close, release, exportSelected, selectedTargets };
}

export const FinishOptions = {
    name: 'ClinicFinishOptions',
    props: {
        workflow: { type: Object, required: true },
        client: { type: Object, required: true },
        disabled: Boolean,
        primary: { type: Boolean, default: true },
        describedBy: { type: String, default: null },
        active: { type: Boolean, default: true },
        vue: { type: Object, default: null },
    },
    emits: ['finished'],
    setup(props, { emit, expose }) {
        const vue = props.vue || globalThis.Vue;
        const c = createFinishOptionsController({ ...props, vue });
        const dialog = vue.ref(null);
        const title = vue.ref(null);
        const isActive = () => props.active !== false;
        function open() {
            if (!isActive() || props.disabled || !c.open()) return false;
            dialog.value.showModal();
            return true;
        }
        function onKeydown(event) {
            if (!isActive() || event.key !== 'F5' || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey || props.disabled) return;
            if (event.repeat || c.state.step || open()) event.preventDefault();
        }
        function close() {
            const finished = c.state.step !== 'release';
            const receipt = { revision: c.state.revision, results: c.state.results };
            if (!c.close()) return;
            dialog.value.close();
            if (finished) emit('finished', receipt);
        }
        vue.watch(() => [c.state.step, c.state.busy], ([step, busy], [previous]) => {
            if (!isActive()) return;
            if (step && !busy && previous !== step) title.value?.focus();
            else if (step && !busy && !dialog.value?.contains(document.activeElement)) title.value?.focus();
        }, { flush: 'post' });
        vue.watch(isActive, (active) => {
            if (!active && dialog.value?.open) dialog.value.close();
            else if (active && c.state.step && dialog.value) dialog.value.showModal();
        }, { flush: 'post' });
        expose({ open, onKeydown });
        return { c, dialog, title, open, close, onKeydown };
    },
    template: `
<div class="v8-page" @keydown="onKeydown">
  <button type="button" class="button finish-options-trigger" :class="{ primary: primary && !c.state.step }" data-action="release" :disabled="disabled" :aria-describedby="describedBy" @click="open">Fertigstellen</button>
  <dialog ref="dialog" class="panel" aria-label="Fertigstellen" style="position:fixed;inset:auto;top:16px;left:50%;right:auto;bottom:auto;transform:translateX(-50%);box-sizing:border-box;width:min(560px,calc(100vw - 32px));max-width:min(560px,calc(100vw - 32px));height:fit-content;max-height:calc(100dvh - 32px);margin:0;overflow:auto;overflow-wrap:break-word" @cancel.prevent="close">
    <div class="dialoghead"><h2 ref="title" tabindex="-1">Fertigstellen</h2></div>
    <template v-if="c.state.step === 'release'">
      <p class="hint">Der geprüfte Text und der Fallkontext werden abgeschlossen.</p>
      <fieldset :disabled="c.state.busy">
        <legend>1. Freigabe bestätigen</legend>
        <p><label style="display:flex;align-items:flex-start;gap:8px;min-height:48px;max-width:100%"><input v-model="c.state.content" type="checkbox" style="flex:none;margin-top:0.35em"> Inhalt geprüft</label></p>
        <p><label style="display:flex;align-items:flex-start;gap:8px;min-height:48px;max-width:100%"><input v-model="c.state.context" type="checkbox" style="flex:none;margin-top:0.35em"> Fallkontext geprüft</label></p>
      </fieldset>
      <div class="actions">
        <button type="button" style="min-height:48px;max-width:100%;white-space:normal;overflow-wrap:break-word" :disabled="c.state.busy" @click="close">Abbrechen</button>
        <button type="button" style="min-height:48px;max-width:100%;white-space:normal;overflow-wrap:break-word" :disabled="c.state.busy || !c.state.content || !c.state.context" @click="c.release(true)">Fertigstellen und Ausgabe wählen</button>
        <button type="button" class="primary" style="min-height:48px;max-width:100%;white-space:normal;overflow-wrap:break-word" :disabled="c.state.busy || !c.state.content || !c.state.context" @click="c.release(false)">Ohne Ausgabe fertigstellen</button>
      </div>
    </template>
    <template v-else-if="c.state.step">
      <p role="status">Das Diktat ist fertiggestellt.</p>
      <fieldset v-if="c.state.step === 'output'" :disabled="c.state.busy">
        <legend>2. Ausgabeziele bestätigen</legend>
        <p v-if="!c.state.targets.length && !c.state.busy && !c.state.error" class="hint">Keine Ausgabeziele verfügbar.</p>
        <p v-for="target in c.state.targets" :key="target.id">
          <label style="display:flex;align-items:flex-start;gap:8px;min-height:48px;max-width:100%"><input v-model="c.state.selected[target.id]" type="checkbox" style="flex:none;margin-top:0.35em" :disabled="!target.available"> {{ target.label }} bestätigen</label>
          <span v-if="!target.available" class="hint"> — {{ target.reason }}</span>
        </p>
      </fieldset>
      <p v-for="target in c.state.targets.filter(t => c.state.results[t.id])" :key="target.id" role="status">
        <strong>{{ target.label }}:</strong> {{ c.state.results[target.id].label }}
      </p>
      <div class="actions">
        <button type="button" style="min-height:48px;max-width:100%;white-space:normal;overflow-wrap:break-word" :class="{ primary: c.state.step !== 'output' || !c.state.targets.length }" :disabled="c.state.busy" @click="close">Schliessen</button>
        <button v-if="c.state.step === 'output' && c.state.targets.length" type="button" class="primary"
                style="min-height:48px;max-width:100%;white-space:normal;overflow-wrap:break-word"
                :disabled="c.state.busy || !c.selectedTargets().length" @click="c.exportSelected">Bestätigte Ziele ausgeben</button>
      </div>
    </template>
    <p v-if="c.state.busy" class="hint" role="status">Wird verarbeitet …</p>
    <p v-if="c.state.error" class="text-status error" role="alert">{{ c.state.error }}</p>
  </dialog>
</div>`,
};
