"""Dialog standard (owner 2026-12-04): every popup looks like the OpenCloud save dialog.

Each dialog of the clinic templates is rendered in Chromium with the real
stylesheets, from the real template text of its module (templates/index.html
for the two dialogs of the page). Only the data behind a template is made up
here, with synthetic values; the OpenCloud dialog itself runs as the real
component with simulated OpenCloud replies. For every dialog the test checks

- the shared building block: a modal dialog.clinic-dialog with head, title,
  body, foot and a row of buttons, and an accessible name;
- the same frame as the OpenCloud dialog (width, border, radius, surface,
  shadow, backdrop, padding, foot band), light and dark;
- the buttons: boxed .button, at least 48 px high, at most one filled main
  action in the foot, and that one last in its row;
- focus: inside the dialog when it opens, a visible focus ring on Tab;
- the first focus: on the safe choice (Cancel, Keep editing) in a dialog that
  discards, deletes or signs out, so that Enter does not do it (owner
  2026-12-04); in a harmless dialog on its field, title or main action;
- Escape: closes the dialog without calling its main action, and the focus
  goes back to the button that opened it;
- no horizontal overflow on a phone (390 x 844 at 100 % and 200 % text, 320 x 640).

The app's own confirm dialog (static/js/app-dialog.js, in place of the
browser's confirm()) is checked the same way, and as a running dialog: Tab
stays inside, Escape answers no, the main action answers yes, a danger
question and a question with a serious consequence start on Cancel, a
harmless one on its main action.

With DIALOG_STANDARD_SHOTS=<directory> the dialogs are photographed at
1440 x 900 light and dark, beside the OpenCloud dialog, and on the phone sizes.
"""

from __future__ import annotations

import base64
import functools
import json
import os
import re
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from playwright.sync_api import expect

ROOT = Path(__file__).resolve().parents[3]
SHOTS = os.environ.get("DIALOG_STANDARD_SHOTS")
PAGE = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")


def _page_dialog(pattern: str) -> str:
    found = re.search(pattern + r"[\s\S]*?</dialog>", PAGE)
    assert found, pattern
    return found.group(0)


USER_SWITCH = _page_dialog(r'<dialog id="clinic-user-switch"')
DEPARTURE = _page_dialog(r'<dialog ref="clinicDepartureDialog"')

HARNESS = """<!DOCTYPE html>
<html lang="de-CH">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="/static/vendor/css/fontawesome.min.css">
<link rel="stylesheet" href="/static/css/tokens.css">
<link rel="stylesheet" href="/static/css/styles.css">
<link rel="stylesheet" href="/static/css/primitives.css">
<link rel="stylesheet" href="/static/css/clinic-v8.css">
<link rel="stylesheet" href="/static/css/clinic-admin.css">
<link rel="stylesheet" href="/static/css/clinic-lists.css">
<link rel="stylesheet" href="/static/css/tailwind.css">
<script src="/static/vendor/js/vue.global.js"></script>
<script src="/static/js/app-dialog.js"></script>
</head>
<body>
<div id="app" class="h-full flex flex-col v8-ui">
  <main class="v8-page" style="padding: 24px">
    <h1>Dialogstandard</h1>
    <button type="button" id="trigger" class="button">Dialog öffnen</button>
    <div id="stage"></div>
    <p id="layout-reference">Synthetischer Hauptinhalt</p>
  </main>
</div>
<script type="module" src="/harness.js"></script>
</body>
</html>"""

# The data behind each template; the template text comes from its module.
HARNESS_JS = r"""
const Vue = window.Vue;
const load = (name) => import(`/static/js/clinic/${name}`);
const pick = (template, index = 0) => [...template.matchAll(/<dialog[\s\S]*?<\/dialog>/g)][index][0];
const calls = [];
const warnings = [];
const main = (name) => () => { calls.push(name); };
const shut = () => { for (const node of document.querySelectorAll('#stage dialog[open]')) node.close(); };
const ok = (data) => ({ outcome: 'ok', status: 200, data });
async function sample(module, component, ref, scope) {
  const exported = (await load(module))[component];
  const markup = exported.template || exported;
  const template = [...markup.matchAll(/<dialog[\s\S]*?<\/dialog>/g)]
    .find(([text]) => text.slice(0, text.indexOf('>')).includes('ref="' + ref + '"'))?.[0];
  if (!template) throw new Error('Dialog fehlt: ' + ref);
  return { template, refs: [ref], scope: () => scope, components: exported.components || {}, directives: exported.directives || {} };
}
const DIALOGS = {
  'recordings-trash': () => sample('compose-recordings.js', 'RecordingsView', 'trashDialog', {
    trashBusy: false, trashItems: [], trashError: '', types: {}, restore: main('restore'),
  }),
  'recordings-filters': () => sample('compose-recordings.js', 'RecordingsView', 'moreFilters', {
    t: { periodLabel: 'Zeitraum', typeLabel: 'Aufnahmeart', poolId: 'Sekretariat', authorId: 'Diktiert von', apply: 'Filter anwenden' },
    c: { picker: { period: 'all' }, state: { draft: {} }, options: {}, hasDraftChanges: () => true },
    periods: [{ key: 'all', label: 'Alle' }], types: {},
  }),
  'recordings-error': () => sample('compose-recordings.js', 'RecordingsView', 'loadErrorDialog', {
    c: { state: { error: 'Die Aufnahmen konnten nicht geladen werden.', stale: true }, retry: main('retry') },
    t: { retry: 'Erneut versuchen', stale: 'Angezeigt wird der zuletzt geladene Stand.' },
  }),
  'recorder-settings': () => sample('compose-recording.js', 'RecordingView', 'recorderSetupDialog', {
    m: {}, microphone: null, captureFormat: 'Automatisch', c: { text: {} },
  }),
  'recording-file': () => sample('compose-recording.js', 'RecordingView', 'fileDialog', {
    m: { file: { name: 'Aufnahme.wav' }, isPrivate: true, canUpload: true, canCancelFile: true, uploadLabel: 'Hochladen', uploadPercent: null },
    selectedType: { label: 'Sitzung' }, status: '', c: { text: {}, sendFile: main('sendFile') }, cancelSelection: shut,
  }),
  'recording-submit': () => sample('compose-recording.js', 'RecordingView', 'previewDialog', {
    m: { sendPreview: { default_label: 'Schreibdienst Bern', options: [] }, canConfirm: true },
    shortcuts: {}, recorderOnly: true, c: { text: { cancel: 'Abbrechen' }, cancelSubmit: shut, submit: main('send') },
  }),
  'report-target': () => sample('compose-recording.js', 'ReportSend', 'targetDialog', {
    m: { sendPreview: { default_label: 'Schreibdienst Bern', options: [{ label: 'Schreibdienst Thun' }] }, selectedTarget: -1 },
    c: { selectTarget() {} }, rememberTarget: Vue.ref(false),
  }),
  'recording-batch': () => sample('batch-import-ui.js', 'BatchImportPanel', 'dialog', {
    m: { files: [], items: [], canUpload: true }, close: shut, pick() {}, browse: main('browse'), send: main('upload'),
  }),
  'private-access': () => sample('private-recording-view.js', 'PrivateRecordingView', 'access', {}),
  'document-edit': async () => {
    const { MARKDOWN_TOOLS, moveToolbarFocus } = await load('markdown-toolbar-ui.js');
    return sample('document-ui.js', 'DictationDocument', 'editDialog', {
      doc: null, editing: true, draft: Vue.ref('Synthetischer Text.'), busy: false, conflict: false, actionError: '',
      cancel: shut, save: main('save'), applyFormat() {}, onEditorKeydown() {}, MARKDOWN_TOOLS, moveToolbarFocus,
    });
  },
  'document-formats': () => sample('document-ui.js', 'DictationDocument', 'formats', {
    readOnly: false, downloadMarkdown: main('download'),
  }),
  'workflow-decision': () => sample('workflow-actions-ui.js', 'WORKFLOW_ACTIONS_TEMPLATE', 'dialog', {
    wf: { state: { confirming: 'archive', busy: false, error: '' }, confirmText: () => 'Diktat archivieren?',
          confirmButtonLabel: () => 'Archivieren', cancel: shut, confirm: main('archive') },
  }),
  'review-decision': async () => {
    const { ReviewView, TEXT } = await load('compose-review.js');
    return { template: pick(ReviewView.components.ReviewBody.template), refs: ['decisionDialog'], scope: () => ({
      TEXT, EFFECT: { archive: 'Diktat archivieren?' }, confirming: 'archive', deciding: false, newer: false, error: '',
      c: { confirmText: () => 'Synthetisches Diktat archivieren?' }, wf: { state: { busy: false } },
      closeDecision: shut, confirmDecision: main('archive'),
    }) };
  },
  async 'assign'() {
    const { AssignmentPanel } = await load('assign-ui.js');
    return { template: pick(AssignmentPanel.template), refs: ['dialog'], scope: () => ({
      dictationId: 'syn-1', label: 'Synthetisches Diktat 00142', author: 'Dr. med. Muster Testperson',
      c: { state: Vue.reactive({ query: '', selected: '', busy: false, etag: 'e1', allowed: true, error: '' }),
           choices: () => [{ id: 1, display_name: 'Schreibkraft Bern' }, { id: 2, display_name: 'Schreibkraft Thun' }],
           search() {}, load() {} },
      submit: main('submit'), keepFocus() {},
    }) };
  },
  async 'archive'() {
    const { ArchiveView } = await load('compose-archive.js');
    const action = Object.values(ArchiveView.components).find((c) => /<dialog/.test(c.template || ''));
    return { template: pick(action.template), refs: ['dialog'], scope: () => ({
      state: Vue.reactive({ busy: false, stale: false, reason: '', error: '' }), error: '', close: shut, confirm: main('confirm'),
    }) };
  },
  async 'correction-reload'() {
    const { CorrectionBody } = await load('compose-correction.js');
    return { template: pick(CorrectionBody.template), refs: ['reloadDialog'], scope: () => ({ finishReloadPrompt() {} }) };
  },
  async 'case-context'() {
    const { ReviewView, TEXT } = await load('compose-review.js');
    return { template: pick(ReviewView.components.ReviewBody.template, 1), refs: ['contextDialog'], scope: () => ({
      TEXT, binding: { state: Vue.reactive({ busy: false, blocked: false, input: 'SYN-0107' }), writable: () => true },
      closeContext: shut, bindContext: main('bindContext'),
    }) };
  },
  async 'vocabulary-entry'() {
    const { VOCABULARY_ENTRY_DIALOG } = await load('vocabulary-ui.js');
    return { template: pick(VOCABULARY_ENTRY_DIALOG), refs: ['entryDialog', 'entryWritten'], scope: () => ({
      entryDialogPrefix: 'voc', entryListName: 'Persönliche Wortliste', maxWordLength: 100,
      entryDraft: Vue.reactive({ entry: null, written: '', spoken: '' }), entryBusy: false, entryBlocked: false,
      entryCanWrite: true, entryError: '', entryErrorStyle: {}, closeEntry: shut, saveEntry: main('saveEntry'),
    }) };
  },
  async 'vocabulary-delete'() {
    const { VOCABULARY_TEMPLATE } = await load('vocabulary-ui.js');
    return { template: pick(VOCABULARY_TEMPLATE, 1), refs: ['deleteDialog'], scope: () => ({
      deleteDraft: [{ id: 1, written: 'Synthetikum' }, { id: 2, written: 'Testwortbeispiel' }],
      entryListName: 'Persönliche Wortliste', deleteBusy: false, closeDelete: shut, confirmDelete: main('confirmDelete'),
    }) };
  },
  async 'import-cleanup'() {
    const { IMPORT_TEMPLATE, TEXT } = await load('compose-import.js');
    return { template: pick(IMPORT_TEMPLATE), refs: ['cleanupDialog'], scope: () => ({
      c: { text: TEXT, state: Vue.reactive({ cleanupTarget: { relative_path: 'DICT/2026/SYN00142.DS2', source_id: 'Testgerät Bern 1' },
                                             busy: { cleanup: false } }) },
      closeCleanup: shut, submitCleanup: main('submitCleanup'),
    }) };
  },
  async 'device'() {
    const { DEVICES_TEMPLATE } = await load('compose-devices-model.js');
    return { template: pick(DEVICES_TEMPLATE), refs: ['dlg'], scope: () => ({
      c: { state: Vue.reactive({ dialog: { type: 'label', title: 'Bezeichnung ändern', confirm: 'Bezeichnung speichern',
             text: 'Der Name erscheint in der Liste. Die Zuordnung bleibt gleich.' }, labelDraft: 'Sprechzimmer Nord', formError: '', busy: false }),
           closeDialog: shut, confirmDialog: main('confirmDialog') },
    }) };
  },
  async 'directory'() {
    const { DirectoryReview, LABELS } = await load('directory-ui.js');
    return { template: pick(DirectoryReview.template), refs: ['confirmDialog'], scope: () => ({
      state: Vue.reactive({ confirming: true, linking: null, status: 'idle', message: '' }), labels: LABELS,
      ctrl: { selection: () => ({ actions: [{ id: 'a1', text: 'Konto «test.bern» anlegen' }], memberships: [{ id: 'm1', text: '«test.thun» aus dem Sekretariat Thun entfernen' }] }),
              lastMemberships: () => [] },
      key: { a: (a) => a.id, m: (m) => m.id }, actionText: (a) => a.text, membershipText: (m) => m.text, poolKind: () => 'Gruppe',
      closeConfirmation: shut, submitConfirmation: main('submitConfirmation'),
    }) };
  },
  async 'finish'() {
    const { FinishOptions } = await load('finish-options-ui.js');
    return { template: pick(FinishOptions.template), refs: ['dialog', 'title'], scope: () => ({
      c: { state: Vue.reactive({ step: 'release', busy: false, content: true, context: false, targets: [], selected: {}, results: {}, error: '' }),
           release: main('release'), selectedTargets: () => [], exportSelected: main('exportSelected') },
      close: shut,
    }) };
  },
  async 'live-draft'() {
    let picker;
    (await load('live-drafts-ui.js')).registerLiveDraftPicker({ component: (name, definition) => { picker = definition; } });
    return { template: pick(picker.template), refs: ['dialog', 'cancelButton'], scope: () => ({
      mode: Vue.ref('dirty'), active: { title: 'Synthetische Sitzung 00142' }, error: '', busy: false,
      closeDialog: shut, saveAndLeave: main('saveAndLeave'), discardAndLeave: main('discardAndLeave'),
    }) };
  },
  async 'metadata'() {
    const { MetadataEdit } = await load('metadata-edit-ui.js');
    return { template: pick(MetadataEdit.template), refs: ['dialog'], scope: () => ({
      editor: { state: Vue.reactive({ draft: { title: 'Synthetisches Diktat 00142', notes: '', priority: 'normal', deadline_date: '', deadline_time: '' },
                                      busy: false, error: '' }), canSave: () => true },
      editable: () => true, priorities: [{ value: 'normal', label: 'Normal' }, { value: 'high', label: 'Hoch' }],
      formatDate: (value) => value, trigger: null, cancel: shut, save: main('save'),
    }) };
  },
  async 'vocabulary-review'() {
    const { SessionVocabularyReview } = await load('vocabulary-review-ui.js');
    const action = { enabled: true };
    return { template: pick(SessionVocabularyReview.template), refs: ['dialog', 'title'], scope: () => ({
      view: { loading: false, busy: false, error: null, stale: false, ready: true, empty: false, items: [
        { id: 'r1', resourceType: 'word', operation: 'ADD', writtenForm: 'Synthetikum', spokenForm: 'Sün-te-ti-kum', status: 'PENDING',
          canAcceptPool: true, teamName: 'Sekretariat Bern', stale: false, notice: false,
          actions: { acceptUser: action, acceptPool: action, defer: action } }] },
      retryingWrite: false, results: new Map(), firstOpen: 'r1', changeLabel: () => 'Neu', errorText: () => '',
      run: main('run'), dismiss: shut, onClose() {},
    }) };
  },
  async 'filter'() {
    const { WorklistFiltersPanel, LABELS, FIELDS, OPERATORS } = await load('worklist-filters-ui.js');
    return { template: pick(WorklistFiltersPanel.template), refs: ['editorDialog'], scope: () => ({
      labels: LABELS, fields: FIELDS, operators: OPERATORS, open: Vue.ref(true),
      countLabel: '1 von 20 Filtern', nameError: false, invalidConditionIndex: -1,
      s: Vue.reactive({ specLoaded: true, busy: false, limitReached: false, selectedId: 'syn', error: '', message: '',
        draft: { name: 'Synthetisch', conditions: [] } }),
      controller: { addCondition() {}, removeCondition() {}, remove() {} },
      saveDraft() {}, removeFilter() {}, closeEditor: shut,
    }) };
  },
  async 'settings-card'() {
    const { SETTINGS_TEMPLATE } = await load('compose-settings.js');
    return { template: pick(SETTINGS_TEMPLATE, 0), refs: [], components: { SessionTransportNotice: { template: '<div></div>' } }, scope: () => ({
      card: 'recipient', cardLabels: { recipient: { title: 'Wohin gehen meine Berichte?' } },
      open: null, onSettingsClose() {}, closeSettings: shut,
    }) };
  },
  async 'settings-display'() {
    const { SETTINGS_TEMPLATE } = await load('compose-settings.js');
    return { template: pick(SETTINGS_TEMPLATE, 1), refs: [], scope: () => ({
      preferences: { template: '<div></div>' },
      state: { epoch: 1, recipientRevision: 0, activePool: { selected: '', pools: [], status: 'saved' } },
      showActivePool: false, canChooseActivePool: false,
      activePoolLabels: { title: 'Aktive Gruppe', saved: 'Auswahl gespeichert.' },
      saveActivePool() {}, loadActivePool() {},
      labels: { origins: 'Herkunft der Werte', empty: 'Keine Werte' },
      rows: () => [], fieldLabels: {}, onSettingsClose() {}, closeSettings: shut,
    }) };
  },
  async 'consent-revoke'() {
    const { CONSENT_TEMPLATE } = await load('compose-settings.js');
    return { template: pick(CONSENT_TEMPLATE), refs: ['revokeDialog'], scope: () => ({
      view: { labels: { confirm: 'Widerruf bestätigen', cancel: 'Abbrechen' }, error: null, busy: false },
      controller: { confirmRevoke: main('confirmRevoke'), cancel() {} },
      dismissRevoke: shut, onRevokeClose() {},
    }) };
  },
  async 'preferences-more'() {
    const { createPreferencesComponent } = await load('preferences-ui.js');
    const panel = createPreferencesComponent(Vue, { request: async () => ({ outcome: 'ok', data: {} }) });
    return { template: pick(panel.template), refs: [], scope: () => ({
      view: { recipientChoiceGrant: 'Von der Verwaltung festgelegt', a11y: { choiceGroup: { label: 'Empfängerwahl' } }, choices: [] },
      closeMore: shut,
    }) };
  },
  async 'template-upload'() {
    const { templatesComponent } = await load('templates-ui.js');
    const panel = templatesComponent(Vue, {});
    return { template: pick(panel.template, 0), refs: [], scope: () => ({
      form: Vue.reactive({ name: 'Synthetische Vorlage', notes: '', marker: '', scope: 'system', scopeId: '', file: null, busy: false, ready: true }),
      scopeLabels: { user: 'Benutzerkonto', pool: 'Autorenpool', system: 'Für alle' },
      upload() {}, closeDialog: shut,
    }) };
  },
  async 'template-assign'() {
    const { templatesComponent } = await load('templates-ui.js');
    const panel = templatesComponent(Vue, {});
    return { template: pick(panel.template, 1), refs: [], scope: () => ({
      form: Vue.reactive({ target: 'user', targetId: '', busy: false, ready: true }),
      scopeLabels: { user: 'Benutzerkonto', pool: 'Autorenpool', system: 'Für alle' },
      selected: () => ({ active: true, name: 'Synthetische Vorlage', marker: '' }),
      assign() {}, closeDialog: shut,
    }) };
  },
  async 'template-preview'() {
    const { templatesComponent } = await load('templates-ui.js');
    const panel = templatesComponent(Vue, {});
    return { template: pick(panel.template, 2), refs: [], scope: () => ({
      form: Vue.reactive({ sample: 'Beispiel', text: 'Text', author: 'Bern', title: 'Bericht' }),
      selected: () => ({ active: true, name: 'Synthetische Vorlage', marker: '' }),
      preview: () => ({ ok: true, warning: '', message: '', text: 'Beispiel' }),
      reasons: {}, closeDialog: shut,
    }) };
  },
  async 'account-editor'() {
    const { AccountsAdminPanel, LABELS } = await load('accounts-ui.js');
    return { template: pick(AccountsAdminPanel.template), refs: ['editorDialog', 'username'], scope: () => ({
      labels: LABELS, embedded: false, limits: [], policies: [], selectable: [],
      s: Vue.reactive({ busy: false, error: '', draft: { mode: 'create', username: '', email: '', name: '' } }),
      controller: { confirm() {}, cancel() {}, apply() {} },
    }) };
  },
};
const PAGE_DIALOGS = { 'user-switch': window.USER_SWITCH, 'departure': window.DEPARTURE };
const stage = () => document.getElementById('stage');
let app = null;

async function mountOpenCloud() {
  const { OpenCloudSaveDialog } = await load('opencloud-save-dialog.js');
  const root = { id: 'syn-root', label: 'Klinik', kind: 'project', canWrite: false };
  const child = { id: 'syn-child', label: 'Synthetische Ablage', kind: 'team', canWrite: true };
  const client = { request: async (path) => {
    if (path.includes('/opencloud/connection')) return ok({ enabled: true, connected: true });
    if (path.includes('/opencloud/targets')) return ok({ items: [root, child], cursor: null });
    if (path.includes('/opencloud/folders')) return ok({ here: root, trail: [root], items: [child], cursor: null });
    return ok({});
  } };
  const component = Vue.ref(null);
  app = Vue.createApp({
    components: { OpenCloudSaveDialog },
    setup: () => ({ client, component }),
    template: `<open-cloud-save-dialog ref="component" :client="client" dictation-id="syn-1" version="v1"
      suggested-name="Synthetischer Bericht 00142.docx" source-title="Synthetischer Bericht 00142" :released="true" />`,
  });
  app.config.warnHandler = (message) => warnings.push(message);
  app.mount(stage());
  component.value.open(document.getElementById('trigger'));
}

window.harness = {
  names: ['opencloud', ...Object.keys(DIALOGS), ...Object.keys(PAGE_DIALOGS)],
  calls, warnings,
  async show(name) {
    this.hide();
    calls.length = 0;
    warnings.length = 0;
    const trigger = document.getElementById('trigger');
    trigger.focus();
    if (name === 'opencloud') return mountOpenCloud();
    if (PAGE_DIALOGS[name]) {
      stage().innerHTML = PAGE_DIALOGS[name];
      const dialog = stage().querySelector('dialog');
      if (name === 'user-switch') {
        dialog.querySelector('[data-switch-message]').textContent = 'Das geöffnete Diktat hat ungespeicherte Änderungen. '
          + 'Wenn Sie speichern, bleiben die Änderungen beim Diktat. Die nächste Anmeldung öffnet es nicht automatisch.';
        for (const button of dialog.querySelectorAll('button[value]')) button.hidden = !['cancel', 'save', 'discard'].includes(button.value);
      }
      dialog.showModal();
      if (name === 'user-switch') dialog.querySelector('button[value]').focus();
      return;
    }
    const spec = await DIALOGS[name]();
    const refs = Object.fromEntries(spec.refs.map((ref) => [ref, Vue.ref(null)]));
    app = Vue.createApp({ template: spec.template, components: spec.components || {}, directives: spec.directives || {}, setup: () => ({ ...refs, ...spec.scope() }) });
    app.config.warnHandler = (message) => warnings.push(message);
    app.mount(stage());
    // A method=dialog form with an autofocus submit button can queue a close that
    // lands on the next dialog at a phone width. Let that task finish first.
    await new Promise((resolve) => setTimeout(resolve, 200));
    stage().querySelector('dialog').showModal();
  },
  hide() {
    shut();
    if (app) app.unmount();
    app = null;
    stage().innerHTML = '';
  },
};
window.harnessReady = true;
"""

# Measured on an open dialog: the frame, the parts, the buttons, the overflow.
MEASURE = """(dialog) => {
  const css = (node, pseudo) => getComputedStyle(node, pseudo || null);
  const box = dialog.getBoundingClientRect();
  const visible = (node) => node.getClientRects().length > 0 && css(node).visibility !== 'hidden';
  const part = (name) => dialog.querySelector('.clinic-dialog__' + name);
  const frame = css(dialog);
  const named = dialog.getAttribute('aria-label')
    || (dialog.getAttribute('aria-labelledby') || '').split(' ').map((id) => document.getElementById(id)?.textContent.trim() || '').join(' ').trim();
  // The icon toolbar of the Markdown editor (owner 2026-12-04) has its own compact buttons.
  const all = [...dialog.querySelectorAll('button')].filter(visible);
  const isTool = (b) => b.matches('[role=toolbar] button.md-tool');
  const buttons = all.filter((b) => !isTool(b));
  const foot = part('foot');
  const row = foot && [...foot.querySelectorAll(':scope > .clinic-dialog__actions, :scope > div.clinic-dialog__actions')].pop();
  const rowButtons = row ? [...row.querySelectorAll(':scope > button')].filter(visible) : [];
  const accents = rowButtons.filter((b) => b.classList.contains('accent'));
  return {
    modal: dialog.matches('dialog.clinic-dialog:modal'),
    name: named,
    parts: ['head', 'title', 'body', 'foot', 'actions'].filter((p) => part(p)),
    frame: {
      border: frame.borderTopWidth + ' ' + frame.borderTopStyle + ' ' + frame.borderTopColor,
      radius: frame.borderTopLeftRadius, background: frame.backgroundColor, color: frame.color,
      shadow: frame.boxShadow, padding: frame.padding,
      backdrop: css(dialog, '::backdrop').backgroundColor + ' ' + css(dialog, '::backdrop').opacity,
      head: part('head') && css(part('head')).padding, body: part('body') && css(part('body')).padding,
      foot: foot && css(foot).padding + ' ' + css(foot).backgroundColor + ' ' + css(foot).borderTopWidth,
      title: part('title') && css(part('title')).fontSize + ' ' + css(part('title')).fontWeight,
    },
    width: box.width, left: box.left, right: innerWidth - box.right, top: box.top, bottom: innerHeight - box.bottom,
    sideways: dialog.scrollWidth - dialog.clientWidth,
    buttons: buttons.map((b) => ({ text: b.textContent.trim(), boxed: b.classList.contains('button'),
      height: b.getBoundingClientRect().height, width: b.getBoundingClientRect().width,
      border: css(b).borderTopStyle !== 'none' && parseFloat(css(b).borderTopWidth) > 0 })),
    tools: all.filter(isTool).map((b) => ({ name: b.getAttribute('aria-label'), height: b.getBoundingClientRect().height,
      width: b.getBoundingClientRect().width })),
    rowCount: rowButtons.length, accents: accents.length, lastIsAccent: accents.length ? rowButtons.at(-1) === accents[0] : null,
    focusInside: dialog.contains(document.activeElement),
  };
}"""


@pytest.fixture(scope="module")
def harness_base():
    files = {"/harness.html": HARNESS.encode(), "/harness.js": HARNESS_JS.encode()}

    class Handler(SimpleHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - the http.server name
            path = self.path.split("?", 1)[0]
            if path in files:
                body = files[path]
                self.send_response(200)
                self.send_header("Content-Type", "text/javascript" if path.endswith(".js") else "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if not path.startswith("/static/"):
                self.send_error(404)
                return
            super().do_GET()

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(ROOT)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def page(browser, harness_base):
    context = browser.new_context(viewport={"width": 1440, "height": 900}, locale="de-CH")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("dialog", lambda dialog: (errors.append("browser dialog: " + dialog.message), dialog.dismiss()))
    page.add_init_script(f"window.USER_SWITCH = {json.dumps(USER_SWITCH)}; window.DEPARTURE = {json.dumps(DEPARTURE)};")
    page.goto(harness_base + "/harness.html")
    page.wait_for_function("window.harnessReady === true")
    page.errors = errors
    yield page
    context.close()


def _theme(page, dark: bool) -> None:
    page.evaluate("dark => document.documentElement.classList.toggle('dark', dark)", dark)


def _open(page, name: str):
    page.evaluate("name => window.harness.show(name)", name)
    dialog = page.locator("#stage dialog[open]")
    expect(dialog).to_have_count(1)
    expect(dialog.locator("button:visible").first).to_be_visible()
    return dialog


def _measure(dialog) -> dict:
    return dialog.evaluate(MEASURE)


def _shot(page, name: str) -> Path | None:
    if not SHOTS:
        return None
    out = Path(SHOTS)
    out.mkdir(parents=True, exist_ok=True)
    page.wait_for_timeout(100)
    path = out / f"{name}.png"
    page.screenshot(path=str(path), animations="disabled")
    return path


def _side_by_side(page, left: Path, right: Path, name: str) -> None:
    images = [base64.b64encode(p.read_bytes()).decode() for p in (left, right)]
    view = page.context.new_page()
    view.set_viewport_size({"width": 1440, "height": 470})
    view.set_content("<body style='margin:0;display:flex;gap:8px;background:#888'>" + "".join(
        f"<img style='width:716px' src='data:image/png;base64,{data}'>" for data in images) + "</body>")
    view.screenshot(path=str(Path(SHOTS) / f"{name}.png"))
    view.close()


NAMES = ["opencloud", "assign", "archive", "correction-reload", "vocabulary-entry", "vocabulary-delete", "import-cleanup",
         "device", "directory", "finish", "live-draft", "metadata", "vocabulary-review", "case-context", "user-switch", "departure",
         "filter", "settings-card", "settings-display", "consent-revoke", "preferences-more",
         "template-upload", "template-assign", "template-preview", "account-editor",
         "recordings-trash", "recordings-filters", "recordings-error", "recorder-settings", "recording-file", "recording-submit",
         "report-target", "recording-batch", "private-access", "document-edit", "document-formats", "workflow-decision", "review-decision"]


def test_every_dialog_is_listed(page):
    assert sorted(page.evaluate("window.harness.names")) == sorted(NAMES)


@pytest.mark.parametrize("dark", [False, True], ids=["light", "dark"])
def test_every_dialog_has_the_frame_of_the_opencloud_dialog(page, dark):
    _theme(page, dark)
    reference = _measure(_open(page, "opencloud"))
    assert reference["modal"] and reference["parts"] == ["head", "title", "body", "foot", "actions"]
    base = _shot(page, f"opencloud-1440x900-{'dark' if dark else 'light'}")
    for name in NAMES[1:]:
        dialog = _open(page, name)
        seen = _measure(dialog)
        assert seen["modal"], name
        assert seen["name"], name
        assert seen["parts"] == ["head", "title", "body", "foot", "actions"], (name, seen["parts"])
        assert seen["frame"] == reference["frame"], (name, seen["frame"], reference["frame"])
        assert seen["width"] <= 760 and abs(seen["left"] - seen["right"]) <= 1, (name, seen)
        assert seen["sideways"] <= 0, name
        assert seen["focusInside"], name
        for button in seen["buttons"]:
            assert button["boxed"] and button["border"] and button["height"] >= 48, (name, button)
        assert bool(seen["tools"]) == (name == "document-edit"), (name, seen["tools"])
        for tool in seen["tools"]:
            assert tool["name"] and tool["height"] >= 24 and tool["width"] >= 24, (name, tool)
        assert seen["rowCount"] >= 1 and seen["accents"] <= 1, (name, seen)
        if seen["accents"]:
            assert seen["lastIsAccent"], (name, seen)
        assert not page.evaluate("window.harness.warnings"), (name, page.evaluate("window.harness.warnings"))
        shot = _shot(page, f"{name}-1440x900-{'dark' if dark else 'light'}")
        if shot and base:
            _side_by_side(page, base, shot, f"compare-{name}-{'dark' if dark else 'light'}")
    assert not page.errors, page.errors


@pytest.mark.parametrize("name", NAMES)
def test_focus_ring_and_escape(page, name):
    reference = page.locator("#layout-reference")
    before = reference.bounding_box()
    dialog = _open(page, name)
    assert reference.bounding_box() == before, name
    assert page.evaluate("!!document.activeElement.closest('#stage dialog[open]')"), name
    # Tab reaches every enabled button, and each shows the focus ring
    wanted = set(dialog.evaluate("""(dialog) => [...dialog.querySelectorAll('button')]
        .filter((b) => b.getClientRects().length && !b.disabled).map((b) => b.textContent.trim())"""))
    rings = {}
    for _ in range(4 * len(wanted) + 12):
        page.keyboard.press("Tab")
        ring = page.evaluate("""() => { const a = document.activeElement; if (a.tagName !== 'BUTTON' || !a.closest('#stage dialog[open]')) return null;
            const s = getComputedStyle(a); return { text: a.textContent.trim(), outline: s.outlineStyle, width: parseFloat(s.outlineWidth) }; }""")
        if ring:
            rings[ring["text"]] = ring
        if wanted <= set(rings):
            break
    assert wanted and wanted <= set(rings), (name, wanted, rings)
    for ring in rings.values():
        assert ring["outline"] != "none" and ring["width"] >= 2, (name, ring)
    tooltip = page.locator("#stage .tooltip[data-visible]")
    if name == "document-edit" and tooltip.count():
        # The first Escape closes only the tooltip of the focused toolbar button.
        page.keyboard.press("Escape")
        expect(tooltip).to_have_count(0)
        expect(dialog).to_have_count(1)
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    assert page.evaluate("window.harness.calls") == [], name
    assert page.evaluate("document.activeElement.id") == "trigger", name
    assert not page.errors, page.errors


# Where the focus is when a dialog opens. A dialog that discards, deletes or
# signs out starts on its safe choice. Directory and Finish set the focus to
# their title in code, which this page does not run; their own browser tests
# check it in the app (test_adm_directory_confirmation.py, test_wfb_finish_dialog.py).
START_FOCUS = {
    "opencloud": "title", "assign": "field", "archive": "field", "correction-reload": "button:Weiter bearbeiten",
    "vocabulary-entry": "field", "vocabulary-delete": "button:Abbrechen", "import-cleanup": "button:Abbrechen",
    "device": "field", "directory": None, "finish": None, "live-draft": "button:Abbrechen", "metadata": "field",
    "vocabulary-review": "title", "case-context": "field", "user-switch": "button:Abbrechen", "departure": "button:Weiter bearbeiten",
    "filter": "field", "settings-card": "title", "settings-display": "title",
    "consent-revoke": "button:Abbrechen", "preferences-more": "title", "template-upload": "field", "template-assign": "field",
    "template-preview": "title", "account-editor": "field",
    "recordings-trash": "button:Schliessen", "recordings-filters": "field", "recordings-error": "button:Erneut versuchen",
    "recorder-settings": "button:Schliessen", "recording-file": "button:Abbrechen", "recording-submit": "button:Abbrechen",
    "report-target": "field", "recording-batch": "button:Audiodateien wählen", "private-access": "button:Schliessen",
    "document-edit": "field", "document-formats": "button:Schliessen", "workflow-decision": "button:Abbrechen",
    "review-decision": "button:Abbrechen",
}
DESTRUCTIVE = ["correction-reload", "vocabulary-delete", "import-cleanup", "live-draft", "user-switch", "departure",
               "consent-revoke", "recording-file", "recording-submit", "workflow-decision", "review-decision"]
FOCUSED = """() => { const a = document.activeElement; if (!a || !a.closest('dialog[open]')) return null;
    if (a.matches('.clinic-dialog__title, h2, h3')) return 'title';
    if (a.matches('input, textarea, select')) return 'field';
    return a.tagName === 'BUTTON' ? 'button:' + a.textContent.trim() : a.tagName.toLowerCase(); }"""


def test_every_dialog_has_a_first_focus():
    assert sorted(START_FOCUS) == sorted(NAMES) and set(DESTRUCTIVE) <= set(START_FOCUS)


@pytest.mark.parametrize("name", [name for name in NAMES if START_FOCUS[name]])
def test_first_focus(page, name):
    _open(page, name)
    expect(page.locator("#stage dialog[open]")).to_have_count(1)
    page.wait_for_function("() => !!document.activeElement.closest('#stage dialog[open]')")
    assert page.evaluate(FOCUSED) == START_FOCUS[name], name
    assert not page.errors, page.errors


@pytest.mark.parametrize("name", DESTRUCTIVE)
def test_enter_on_the_first_focus_keeps_everything(page, name):
    dialog = _open(page, name).element_handle()
    page.wait_for_function("() => !!document.activeElement.closest('#stage dialog[open]')")
    start = page.evaluate(FOCUSED)
    assert start in ("button:Abbrechen", "button:Weiter bearbeiten"), (name, start)
    page.keyboard.press("Enter")
    # The safe choice closes the dialog; nothing is discarded, deleted or saved
    page.wait_for_function("dialog => !dialog.open", arg=dialog)
    assert page.evaluate("window.harness.calls") == [], name
    assert dialog.evaluate("dialog => dialog.returnValue") in ("", "cancel"), name
    assert not page.errors, page.errors


def test_the_apps_confirm_dialog_starts_on_the_safe_choice(page):
    """Danger and serious questions start on Cancel; Enter there and Escape answer no."""
    page.evaluate("""() => { window.answers = []; window.ask = (options) => { document.getElementById('trigger').onclick = () =>
        window.confirmDialog(options).then((yes) => window.answers.push(yes)); }; }""")
    trigger = page.locator("#trigger")
    question = page.locator("dialog[data-app-dialog]")
    cases = [
        # (options, role, first focus, answer to Enter on the first focus)
        ({"title": "Änderungen verwerfen?", "message": "Ihre Änderungen gehen verloren.", "confirmLabel": "Änderungen verwerfen",
          "cancelLabel": "Zurück zur Vorlage", "danger": True}, "alertdialog", "Zurück zur Vorlage", False),
        ({"title": "Neues Passwort", "message": "Neuen Einmalcode für «Synthetisch» ausstellen? Die Person wird abgemeldet.",
          "confirmLabel": "Einmalcode ausstellen", "cancelLabel": "Abbrechen", "initialFocus": "cancel"},
         "dialog", "Abbrechen", False),
        ({"title": "Bearbeitung übernehmen", "message": "Die Bearbeitung von der anderen Person übernehmen?",
          "confirmLabel": "Übernehmen", "cancelLabel": "Abbrechen", "initialFocus": "cancel"}, "dialog", "Abbrechen", False),
        ({"title": "Text kopieren", "message": "Text kopieren und die Ansicht leeren?", "confirmLabel": "Kopieren",
          "cancelLabel": "Abbrechen"}, "dialog", "Kopieren", True),
    ]
    for options, role, first, answer in cases:
        page.evaluate("options => window.ask(options)", options)
        trigger.click()
        expect(question).to_be_visible()
        assert question.get_attribute("role") == role, options["title"]
        assert page.evaluate("document.activeElement.textContent.trim()") == first, options["title"]
        assert all(b["height"] >= 48 for b in _measure(question)["buttons"]), options["title"]
        page.keyboard.press("Enter")
        expect(question).to_have_count(0)
        assert page.evaluate("document.activeElement.id") == "trigger"
        trigger.click()
        expect(question).to_be_visible()
        page.keyboard.press("Escape")
        expect(question).to_have_count(0)
        assert page.evaluate("window.answers.splice(0)") == [answer, False], options["title"]
    # The page under the dialog cannot take the focus from the first focus
    page.evaluate("options => window.ask(options)", cases[1][0])
    trigger.click()
    expect(question).to_be_visible()
    page.evaluate("document.getElementById('trigger').focus()")
    assert page.evaluate("document.activeElement.hasAttribute('data-app-dialog-cancel')")
    page.keyboard.press("Escape")
    expect(question).to_have_count(0)
    assert not page.errors, page.errors


@pytest.mark.parametrize("size", [(390, 844, "100%"), (390, 844, "200%"), (320, 640, "100%")],
                         ids=["390x844", "390x844-200", "320x640"])
def test_dialogs_fit_a_phone(page, size):
    width, height, text = size
    page.set_viewport_size({"width": width, "height": height})
    page.evaluate("size => { document.documentElement.style.fontSize = size; }", text)
    for name in NAMES:
        dialog = _open(page, name)
        seen = _measure(dialog)
        assert seen["sideways"] <= 0 and seen["left"] >= 0 and seen["right"] >= 0, (name, seen)
        for button in seen["buttons"]:
            assert button["height"] >= 48 and button["width"] <= width, (name, button)
        _shot(page, f"{name}-{width}x{height}-{text.rstrip('%')}")
    assert not page.errors, page.errors


def test_the_apps_confirm_dialog_is_the_standard(page):
    page.evaluate("""() => { window.answers = []; document.getElementById('trigger').onclick = () =>
        window.confirmDialog({ title: 'Änderungen verwerfen?',
            message: 'Das Dokument hat ungespeicherte Änderungen. Wenn Sie weitergehen, gehen sie verloren.',
            confirmLabel: 'Verwerfen', cancelLabel: 'Weiter bearbeiten', danger: true }).then((yes) => window.answers.push(yes)); }""")
    trigger = page.locator("#trigger")
    question = page.locator("dialog[data-app-dialog]")
    for dark in (False, True):
        _theme(page, dark)
        page.evaluate("name => window.harness.show(name)", "opencloud")
        reference = _measure(page.locator("#stage dialog[open]"))
        page.evaluate("window.harness.hide()")
        trigger.click()
        expect(question).to_be_visible()
        seen = _measure(question)
        assert seen["modal"] and seen["name"] == "Änderungen verwerfen?"
        assert seen["parts"] == ["head", "title", "body", "foot", "actions"]
        assert seen["frame"] == reference["frame"], (seen["frame"], reference["frame"])
        assert question.get_attribute("role") == "alertdialog" and question.get_attribute("aria-modal") == "true"
        assert [b["text"] for b in seen["buttons"]] == ["Weiter bearbeiten", "Verwerfen"] and seen["lastIsAccent"]
        assert all(b["boxed"] and b["height"] >= 48 for b in seen["buttons"])
        # A danger question starts on the safe choice; Tab stays inside
        assert page.evaluate("document.activeElement.hasAttribute('data-app-dialog-cancel')")
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.hasAttribute('data-app-dialog-confirm')")
        ring = page.evaluate("parseFloat(getComputedStyle(document.activeElement).outlineWidth)")
        assert ring >= 2
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.hasAttribute('data-app-dialog-cancel')")
        ring = page.evaluate("parseFloat(getComputedStyle(document.activeElement).outlineWidth)")
        assert ring >= 2
        _shot(page, f"app-confirm-1440x900-{'dark' if dark else 'light'}")
        # Escape answers no and gives the focus back
        page.keyboard.press("Escape")
        expect(question).to_have_count(0)
        assert page.evaluate("document.activeElement.id") == "trigger"
    trigger.click()
    question.locator("[data-app-dialog-confirm]").click()
    expect(question).to_have_count(0)
    assert page.evaluate("window.answers") == [False, False, True]
    for width, height, text in ((390, 844, "100%"), (390, 844, "200%"), (320, 640, "100%")):
        page.set_viewport_size({"width": width, "height": height})
        page.evaluate("size => { document.documentElement.style.fontSize = size; }", text)
        trigger.click()
        seen = _measure(question)
        assert seen["sideways"] <= 0 and seen["left"] >= 0 and seen["right"] >= 0, seen
        assert all(b["height"] >= 48 and b["width"] <= width for b in seen["buttons"])
        _shot(page, f"app-confirm-{width}x{height}-{text.rstrip('%')}")
        page.keyboard.press("Escape")
        expect(question).to_have_count(0)
    assert not page.errors, page.errors
