/**
 * Composed clinic view "Befehle und Vorlagen" (V8 P14, PAR-VOC-008, PAR-CFG-002).
 *
 * One Vue view under Verwaltung with three resource kinds: Befehle, Bausteine,
 * Vorlagen. It owns only the kind switch and the permission/empty/error states;
 * the editing surfaces are the existing modules:
 *   - Befehle:   createVoiceCommandsComponent (voice-commands-ui.js)
 *   - Vorlagen:  templatesComponent (templates-ui.js; versions, marker, preview)
 *   - Bausteine: createTextBlocksComponent (text-blocks-ui.js); list from
 *                /resources/text-blocks (personal/pool/global, insert in editor)
 * Requests go through the injected api-client.js client, colours through
 * tokens.js. Nothing is written to browser storage. Foreign resources are never
 * loaded: without a current user nothing is requested, a 401/403 answer shows
 * the "no rights" state and mounts no editor.
 *
 * Editor hook (UI-ED-18): the view exposes the named slot "editor-toolbar"
 * (EDITOR_HOOK.slot) above the resource editor. The consumer package that
 * reuses the correction editor toolbar fills it; this module builds no editor.
 *
 * Contract for the mount package:
 *   CommandsTemplatesView           Vue options; props client, currentUser, vue (optional)
 *   registerCommandsTemplatesView(app)  app.component('clinic-commands-templates-view', ...)
 */

import { adminListComponents, useAdminFormDialog, useAdminListSearch } from './admin-list.js';
import { createVoiceCommandsComponent } from './voice-commands-ui.js';
import { createTextBlocksComponent } from './text-blocks-ui.js';
import { templatesComponent } from './templates-ui.js';

export const COMMANDS_TEMPLATES_VERSION = 1;

export const KINDS = Object.freeze([
    Object.freeze({ id: 'commands', label: 'Befehle', path: '/resources/commands' }),
    Object.freeze({ id: 'blocks', label: 'Bausteine', path: '/resources/text-blocks' }),
    Object.freeze({ id: 'templates', label: 'Vorlagen', path: '/templates' }),
]);

export const TEXT = Object.freeze({
    title: 'Befehle und Vorlagen',
    kinds: 'Befehle und Vorlagen',
    reload: 'Aktualisieren',
    retry: 'Erneut versuchen',
    loading: 'Wird geladen.',
    denied: 'Kein Zugriff. Bitte anmelden.',
    forbidden: 'Sie haben keinen Zugriff auf diesen Bereich.',
    failed: 'Dieser Bereich konnte nicht geladen werden.',
    empty: Object.freeze({
        commands: 'Noch keine Sprachbefehle vorhanden.',
        blocks: 'Noch keine Textbausteine vorhanden.',
        templates: 'Keine Vorlagen vorhanden.',
    }),
});

/** Documented hook for the shared correction-editor toolbar (UI-ED-18). */
export const EDITOR_HOOK = Object.freeze({ slot: 'editor-toolbar', consumer: 'UI-ED-18' });

function userIdOf(user) {
    return user && user.id != null && String(user.id) !== '' ? String(user.id) : null;
}

function kindOf(id) {
    return KINDS.find((k) => k.id === id) || null;
}

/**
 * Framework-free state: kind switch, per-kind load status, current-user scope.
 * status: idle | loading | ready | empty | forbidden | unavailable | error
 * @param {{client: {request: Function, switchContext: Function}, currentUser: object, makeState?: (o: object) => object}} deps
 */
export function createCommandsTemplatesController(deps) {
    const client = deps.client;
    const state = (deps.makeState || ((o) => o))({
        kind: KINDS[0].id, userId: null, epoch: 0, denied: true, status: 'idle', message: '',
        commands: [], blocks: [], selectedId: null,
    });
    let disposed = false;
    let loadVersion = 0;

    function clearLists() {
        state.commands = [];
        state.blocks = [];
        state.selectedId = null;
    }

    function setUser(user) {
        if (disposed) return;
        const id = userIdOf(user);
        if (id === state.userId) return;
        state.userId = id;
        state.denied = id === null;
        state.kind = KINDS[0].id;
        state.status = 'idle';
        clearLists();
        state.message = '';
        state.epoch += 1;
        client.switchContext({ accountId: id, dictationId: null });
    }

    async function load() {
        if (disposed || state.denied) return { outcome: 'denied' };
        const kind = kindOf(state.kind);
        const epoch = state.epoch;
        const version = ++loadVersion;
        state.status = 'loading';
        state.message = TEXT.loading;
        const res = await client.request(kind.path);
        if (disposed || epoch !== state.epoch || version !== loadVersion || kind.id !== state.kind) return { outcome: 'stale' };
        if (res.outcome === 'ok') {
            const items = (res.data && res.data.items) || [];
            state.commands = kind.id === 'commands' ? items : [];
            state.blocks = kind.id === 'blocks' ? items : [];
            const selectedPool = kind.id === 'commands' ? state.commands : state.blocks;
            if (!selectedPool.some((item) => item.id === state.selectedId)) state.selectedId = null;
            state.status = items.length ? 'ready' : 'empty';
            state.message = items.length ? '' : TEXT.empty[kind.id];
        } else {
            if (res.outcome === 'permission') clearLists();
            state.status = res.outcome === 'permission' ? 'forbidden' : 'error';
            state.message = state.status === 'forbidden' ? TEXT.forbidden : TEXT.failed;
        }
        return res;
    }

    function select(id) {
        if (disposed || state.denied || !kindOf(id)) return false;
        state.kind = id;
        state.status = 'idle';
        clearLists();
        state.message = '';
        state.epoch += 1;
        return true;
    }

    // Kind keys: arrows wrap, Home/End jump. Returns the newly active id or null.
    function onKeydown(event) {
        const key = event && event.key;
        const at = KINDS.findIndex((k) => k.id === state.kind);
        let next = -1;
        if (key === 'ArrowRight' || key === 'ArrowDown') next = (at + 1) % KINDS.length;
        else if (key === 'ArrowLeft' || key === 'ArrowUp') next = (at - 1 + KINDS.length) % KINDS.length;
        else if (key === 'Home') next = 0;
        else if (key === 'End') next = KINDS.length - 1;
        if (next < 0) return null;
        return select(KINDS[next].id) ? KINDS[next].id : null;
    }

    function scope() {
        return { type: 'user', id: state.userId };
    }

    // Navigation away: no further selection, in-flight calls aborted.
    function dispose() {
        if (disposed) return;
        disposed = true;
        client.switchContext({ accountId: null, dictationId: null });
    }

    setUser(deps.currentUser);
    return { state, setUser, load, select, onKeydown, scope, dispose };
}

export const COMMANDS_TEMPLATES_TEMPLATE = `
<section class="v8-page v8-admin-page clinic-commands-templates-view cadm-list" data-admin-blueprint="ABP-01" data-testid="clinic-commands-templates-view" aria-labelledby="cct-title">
  <admin-page-header title="${TEXT.title}" title-id="cct-title">
    <template #details>
      <p v-if="state.status === 'loading'" class="subline" role="status" data-testid="state-message">{{ state.message }}</p>
    </template>
    <template #actions>
      <button type="button" v-if="!state.denied" class="btn btn--ghost" data-testid="reload" @click="reload">
        <svg width="16" height="16" data-clinic-icon="reload" aria-hidden="true" focusable="false"></svg>
        ${TEXT.reload}
      </button>
      <button v-if="showChild && state.kind === 'commands'" type="button" class="btn btn--primary" aria-haspopup="dialog" aria-controls="cct-command-editor" @click="openCommandEditor">Befehl anlegen</button>
      <button v-if="showChild && state.kind === 'blocks'" type="button" class="btn btn--primary" aria-haspopup="dialog" aria-controls="cct-block-editor" @click="openBlockEditor">Baustein anlegen</button>
      <button v-if="showChild && state.kind === 'templates' && child?.form.ready" type="button" class="btn btn--primary" aria-haspopup="dialog" @click="child.openUpload()">Vorlage hochladen</button>
    </template>
  </admin-page-header>
  <p v-if="state.denied" role="alert" class="note burgundy">${TEXT.denied}</p>
  <template v-else>
    <div class="tabs" role="tablist" aria-label="${TEXT.kinds}" @keydown="onKey">
      <button v-for="k in kinds" :key="k.id" type="button" role="tab" :id="'cct-tab-' + k.id"
        :aria-selected="state.kind === k.id ? 'true' : 'false'" :aria-controls="'cct-panel-' + k.id"
        :tabindex="state.kind === k.id ? 0 : -1" @click="choose(k.id)">{{ k.label }}</button>
    </div>
    <div role="tabpanel" :id="'cct-panel-' + state.kind" :aria-labelledby="'cct-tab-' + state.kind">
      <slot name="${EDITOR_HOOK.slot}"></slot>
      <admin-list-state v-if="state.status === 'error' || state.status === 'forbidden'"
        :state="state.status === 'forbidden' ? 'denied' : 'error'" :text="state.message" data-testid="state-message">
        <button type="button" class="btn btn--ghost" v-if="state.status === 'error'" data-testid="retry" @click="reload">${TEXT.retry}</button>
      </admin-list-state>
      <section v-if="showChild && state.kind === 'commands'" class="command-catalog cadm-card cadm-card--zones" aria-labelledby="cct-overview">
        <header class="cadm-card__head">
          <h2 id="cct-overview" class="cadm-card__title">Gespeicherte Befehle</h2>
          <div class="cadm-list-filters">
            <label for="cct-search" class="field search">Befehle suchen<input id="cct-search" type="search" v-model="query"></label>
            <button v-if="query && commands.length" type="button" class="btn btn--ghost" @click="query = ''">Filter zurücksetzen</button>
          </div>
        </header>
        <div class="cadm-card__body cadm-card__body--flush">
          <admin-list-state v-if="!state.commands.length" state="empty" icon="empty" title="Noch keine Befehle" :text="state.message"></admin-list-state>
          <admin-list-state v-else-if="!commands.length" state="no-results" icon="no-match" title="Keine Treffer" text="Keine Befehle für diese Suche.">
            <button type="button" class="btn btn--ghost" @click="query = ''">Filter zurücksetzen</button>
          </admin-list-state>
          <div v-else class="table-wrap">
            <table class="cadm-list-table" aria-labelledby="cct-overview">
              <thead><tr><th scope="col">Gesprochener Befehl</th><th scope="col">Aktion</th></tr></thead>
              <tbody>
                <template v-for="item in commands" :key="item.id">
                  <tr>
                    <th scope="row"><button type="button" class="btn btn--ghost command-phrase" :aria-expanded="state.selectedId === item.id"
                      @click="state.selectedId = state.selectedId === item.id ? null : item.id">{{ item.trigger_phrase }}</button></th>
                    <td>{{ actionLabel(item.action_type) }}</td>
                  </tr>
                  <tr v-if="state.selectedId === item.id"><td colspan="2" class="command-description">{{ item.description || 'Keine Beschreibung hinterlegt.' }}</td></tr>
                </template>
              </tbody>
            </table>
          </div>
        </div>
        <footer v-if="state.commands.length" class="cadm-card__foot"><p role="status" class="hint">{{ commands.length }} von {{ state.commands.length }} Befehlen</p></footer>
      </section>
      <section v-if="showChild && state.kind === 'blocks'" class="block-catalog cadm-card cadm-card--zones" aria-labelledby="cct-blocks" data-testid="block-catalog">
        <header class="cadm-card__head">
          <h2 id="cct-blocks" class="cadm-card__title">Gespeicherte Textbausteine</h2>
          <div class="cadm-list-filters">
            <label for="cct-block-search" class="field search">Bausteine suchen<input id="cct-block-search" type="search" v-model="query"></label>
            <button v-if="query && blocks.length" type="button" class="btn btn--ghost" @click="query = ''">Filter zurücksetzen</button>
          </div>
        </header>
        <div class="cadm-card__body cadm-card__body--flush">
          <admin-list-state v-if="!state.blocks.length" state="empty" icon="empty" title="Noch keine Textbausteine" :text="state.message"></admin-list-state>
          <admin-list-state v-else-if="!blocks.length" state="no-results" icon="no-match" title="Keine Treffer" text="Keine Bausteine für diese Suche.">
            <button type="button" class="btn btn--ghost" @click="query = ''">Filter zurücksetzen</button>
          </admin-list-state>
          <div v-else class="table-wrap">
            <table class="cadm-list-table" aria-labelledby="cct-blocks">
              <thead><tr><th scope="col">Titel</th><th scope="col">Geltung</th></tr></thead>
              <tbody>
                <tr v-for="item in blocks" :key="item.id">
                  <th scope="row">{{ item.title }}</th>
                  <td>{{ scopeLabel(item.scope) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
        <footer v-if="state.blocks.length" class="cadm-card__foot"><p role="status" class="hint">{{ blocks.length }} von {{ state.blocks.length }} Bausteinen</p></footer>
      </section>
      <dialog id="cct-command-editor" ref="commandDialog" class="clinic-dialog clinic-dialog--wide command-editor" aria-labelledby="cct-command-title" @cancel.prevent="cancelCommand()">
        <header class="clinic-dialog__head"><div class="clinic-dialog__titles"><h2 id="cct-command-title" class="clinic-dialog__title">Befehl anlegen</h2></div></header>
        <div class="clinic-dialog__body">
          <component v-if="commandOpen && visited.commands" :is="components.commands" :client="client" :scope="scope" @saved="onCommandSaved"></component>
        </div>
        <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
          <button type="button" class="button" @click="cancelCommand()">Abbrechen</button>
        </div></footer>
      </dialog>
      <dialog id="cct-block-editor" ref="blockDialog" class="clinic-dialog clinic-dialog--wide block-editor" aria-labelledby="cct-block-title" @cancel.prevent="cancelBlock()">
        <header class="clinic-dialog__head"><div class="clinic-dialog__titles"><h2 id="cct-block-title" class="clinic-dialog__title">Baustein anlegen</h2></div></header>
        <div class="clinic-dialog__body">
          <component v-if="blockOpen && visited.blocks" :is="components.blocks" :client="client" @saved="onBlockSaved"></component>
        </div>
        <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
          <button type="button" class="button" @click="cancelBlock()">Abbrechen</button>
        </div></footer>
      </dialog>
      <div v-if="visited.templates" v-show="showChild && state.kind === 'templates'" class="panel cadm-list-panel" data-bare>
        <component :is="components.templates" ref="child"></component>
      </div>
    </div>
  </template>
</section>`;

export const CommandsTemplatesView = {
    name: 'ClinicCommandsTemplatesView',
    props: {
        client: { type: Object, required: true },
        currentUser: { type: Object, default: null },
        vue: { type: Object, default: null },
    },
    components: adminListComponents(globalThis.Vue || {}),
    template: COMMANDS_TEMPLATES_TEMPLATE,
    setup(props) {
        const Vue = props.vue || globalThis.Vue;
        if (!Vue) throw new Error('Vue is required to mount the commands and templates view');
        const ctrl = createCommandsTemplatesController({
            client: props.client,
            currentUser: props.currentUser,
            makeState: (o) => Vue.reactive(o),
        });
        const components = {
            commands: Vue.markRaw(createVoiceCommandsComponent(Vue)),
            blocks: Vue.markRaw(createTextBlocksComponent(Vue)),
            templates: Vue.markRaw(templatesComponent(Vue, { client: props.client, listQuery: '?scope=management' })),
        };
        const visited = Vue.reactive({ commands: false, blocks: false, templates: false });
        const commandOpen = Vue.ref(false);
        const blockOpen = Vue.ref(false);
        const child = Vue.ref(null);
        const { query, matches } = useAdminListSearch(Vue);
        const commands = Vue.computed(() => ctrl.state.commands.filter((item) => matches(item.trigger_phrase, item.description)));
        const blocks = Vue.computed(() => ctrl.state.blocks.filter((item) => matches(item.title, item.scope)));
        const showChild = Vue.computed(() => !ctrl.state.denied && (ctrl.state.status === 'ready' || ctrl.state.status === 'empty'));
        const scope = Vue.computed(() => ctrl.scope());
        Vue.watch(showChild, (ready) => {
            if (ready) visited[ctrl.state.kind] = true;
            else if (ctrl.state.status === 'forbidden') visited[ctrl.state.kind] = false;
        });
        const { dialog: commandDialog, cancel: cancelCommand } = useAdminFormDialog(Vue, () => commandOpen.value, () => { commandOpen.value = false; });
        const { dialog: blockDialog, cancel: cancelBlock } = useAdminFormDialog(Vue, () => blockOpen.value, () => { blockOpen.value = false; });
        function openCommandEditor() { commandOpen.value = true; }
        function openBlockEditor() { blockOpen.value = true; }
        function onCommandSaved() {
            commandOpen.value = false;
            return reload();
        }
        function onBlockSaved() {
            blockOpen.value = false;
            return reload();
        }
        const actionLabels = { app_command: 'Programm bedienen', insert_text: 'Text einfügen', macro: 'Aktionsfolge' };
        const actionLabel = (type) => actionLabels[type] || 'Weitere Aktion';
        const scopeLabels = { personal: 'Persönlich', pool: 'Autorenpool', global: 'Global' };
        const scopeLabel = (value) => scopeLabels[value] || value || '—';
        async function reload() {
            const result = await ctrl.load();
            if (result.outcome === 'ok' && ctrl.state.kind === 'templates') await child.value?.reload();
            return result;
        }
        const choose = (id) => { if (ctrl.select(id)) ctrl.load(); };
        Vue.watch(() => userIdOf(props.currentUser), () => {
            visited.commands = false;
            visited.blocks = false;
            visited.templates = false;
            query.value = '';
            ctrl.setUser(props.currentUser);
            ctrl.load();
        });
        Vue.onMounted(() => ctrl.load());
        Vue.onBeforeUnmount(() => ctrl.dispose());
        function onKey(e) {
            const next = ctrl.onKeydown(e);
            if (!next) return;
            if (e.preventDefault) e.preventDefault();
            ctrl.load();
            const tab = e.currentTarget && e.currentTarget.querySelector ? e.currentTarget.querySelector('#cct-tab-' + next) : null;
            if (tab) tab.focus();
        }
        return {
            state: ctrl.state, kinds: KINDS, choose, reload, onKey, actionLabel, scopeLabel, showChild,
            commands, blocks, query, visited, components, commandOpen, commandDialog, cancelCommand,
            blockOpen, blockDialog, cancelBlock, child, scope,
            openCommandEditor, onCommandSaved, openBlockEditor, onBlockSaved,
        };
    },
};

export function registerCommandsTemplatesView(app) {
    app.component('clinic-commands-templates-view', CommandsTemplatesView);
    return app;
}
