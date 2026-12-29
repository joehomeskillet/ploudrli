/**
 * Composed clinic worklist view (PAR-WF-001, PAR-REC-006).
 *
 * List area: worklist-ui (rows, selection), worklist-refresh-ui (refresh and
 * change polling), worklist-filters-ui (named filters, metadata search) and
 * worklist-layout-ui (columns, sort, grouping). Detail area for the selected
 * dictation: lease, workflow actions, protection, acceptance policy and
 * history. Nothing from those modules is re-implemented here.
 *
 * The primary label uses the current authorized case reference when available (W16).
 * The dictation-properties-ui panel is not mounted: it is a validate-only form with
 * title and recipient inputs and is not bound to the selected dictation.
 * Role separation (V8 P02): "Diktiert von", "Sekretariat" and "Übernommen
 * von" are three separate columns fed by the additive row fields dictated_by,
 * staff_pools and lease_holder (staff display names only). The detail panel is
 * rendered only while a row is selected; without a selection no column is reserved.
 * Clinical data stays in memory; the only browser storage is the last filter
 * id kept by worklist-filters-ui. Colours come from tokens.js, requests from
 * api-client.js.
 */

import { TOKEN_CONTRACT_VERSION, TokenContractError, surfaceFor } from './tokens.js';
import { ROLE_AUTHOR, STATUS_LABELS, formatAudioDuration, formatDictationReference, formatPriority, getOpenMode, resolveStatusSurface } from './worklist-ui.js';
import { useWorklistRefresh } from './worklist-refresh-ui.js';
import { WorklistFiltersPanel, createWorklistFilters } from './worklist-filters-ui.js';
import { WorklistLayoutControls, useWorklistLayout } from './worklist-layout-ui.js';
import { DISPLAY_TYPES, formatXmlCellDisplay } from './columns-ui.js';
import { DictationProtectionComponent } from './dictation-protection-ui.js';
import { ClinicWorkflowPanel, createWorkflowActions } from './workflow-actions-ui.js';
import { acceptancePolicyComponent } from './acceptance-policy-ui.js';
import { createHistoryComponent, isHistoryShortcut } from './history-ui.js';
import { createLeaseController, createLeaseStatusComponent } from './lease-ui.js';
import { AssignmentPanel } from './assign-ui.js';
import { MetadataEdit } from './metadata-edit-ui.js';
import { formatTime, groupByDay, statusTone, zurichToday } from './recordings-ui.js';

export { statusTone };


/** Page-specific additions to the shared V8 styles for the worklist and dictation detail. */
export const HOSTED_CSS = [
    '.v8-ui .v8-hosted{display:grid;gap:var(--ui-space-3);min-width:0}',
    '.v8-ui .v8-hosted .clinic-lease{display:grid;gap:var(--ui-space-2);padding:var(--ui-space-3) 14px;border:1px solid var(--line);background:var(--v8-s1);border-radius:var(--ui-radius-sm);font-size:var(--ui-font-meta);line-height:1.6}',
    '.v8-ui .v8-hosted .clinic-lease p{margin:0}',
    '.v8-ui .v8-hosted .clinic-lease button{justify-self:start}',
    '.v8-ui .detail .v8-hosted .clinic-lease button{justify-self:stretch}',
    '.v8-ui .record-metadata .metadata-pair dd{margin-left:auto;text-align:right}',
    '.v8-ui .v8-hosted .clinic-lease button,.v8-ui .v8-hosted .clinic-workflow-actions button{background:var(--surface);color:var(--v8-text-2);border:1px solid var(--line);border-radius:var(--ui-radius-sm);padding:9px 11px;font-size:var(--ui-font-control);font-weight:var(--ui-weight-semibold);min-height:var(--ui-touch-min);cursor:pointer}',
    '.v8-ui .v8-hosted .clinic-lease button:hover:not(:disabled),.v8-ui .v8-hosted .clinic-workflow-actions button:hover:not(:disabled){background:var(--v8-s1)}',
    '.v8-ui .v8-hosted .clinic-lease button:disabled,.v8-ui .v8-hosted .clinic-workflow-actions button:disabled{opacity:.55;cursor:not-allowed}',
    '.v8-ui .v8-hosted .clinic-workflow-actions{display:grid;gap:10px}',
    '.v8-ui .v8-hosted .clinic-workflow-actions h2{margin:0;font-size:var(--ui-font-control);font-weight:var(--ui-weight-semibold);color:var(--v8-text);text-wrap:balance}',
    '.v8-ui .v8-hosted .clinic-workflow-actions [role="group"]{display:flex;flex-wrap:wrap;gap:var(--ui-space-2);margin:0}',
    '.v8-ui .v8-hosted .clinic-workflow-actions h3{flex:1 0 100%;margin:0;font-size:var(--ui-font-control);text-wrap:balance}',
    '.v8-ui .v8-hosted .clinic-workflow-actions form{display:grid;gap:var(--ui-space-2);margin:0}',
    '.v8-ui .viewcontrols select,.v8-ui .toolbar-right select{font-weight:var(--ui-weight-semibold);min-height:var(--ui-control-min)}',
    '.v8-ui .viewcontrols select,.v8-ui .toolbar-right select{font-size:var(--ui-font-control)}',
    '.v8-ui .searchwrap input{font-weight:400}',
    '.v8-ui .clinic-worklist-view :is(.page-actions > .icon-btn,.cl-load-action){min-width:var(--ui-touch-min);min-height:var(--ui-touch-min)}',
    '.v8-ui .clinic-worklist-view .page-actions > .icon-btn:not(:disabled){cursor:pointer;color:var(--v8-text);border-color:var(--v8-muted)}',
    '.v8-ui .clinic-worklist-view .page-actions > .icon-btn:hover:not(:disabled){background:var(--v8-s1)}',
    '.v8-ui .clinic-worklist-view .page-actions > .icon-btn:disabled{opacity:.55;cursor:not-allowed}',
    '.v8-ui .clinic-worklist-view [data-testid="load-error"]{color:var(--v8-text)}',
    '.v8-ui .clinic-worklist-view .cl-load-error{display:flex;flex-wrap:wrap;align-items:center;gap:var(--ui-space-3);margin:0 0 var(--ui-space-4)}',
    '.v8-ui .clinic-worklist-view .cl-permission-note{margin:0 0 var(--ui-space-4)}',
    '.v8-ui .clinic-worklist-view .worktable .group-row th{text-align:left;background:var(--ui-hover);color:var(--ui-text)}',
    '.v8-ui .clinic-worklist-view .worktable thead th:not(.check):not(.titlecol):not(.cl-scoped-metadata){cursor:pointer}',
    '.v8-ui .clinic-worklist-view .worktable :is(th,td).check label{display:inline-flex;align-items:center;justify-content:center;min-width:var(--ui-control-min);min-height:var(--ui-control-min);cursor:pointer}',
    '.v8-ui .clinic-worklist-view .worktable :is(th,td).check input{width:var(--ui-control-min);height:var(--ui-control-min);margin:0;cursor:pointer}',
    '.v8-ui .clinic-worklist-view .cl-detail-actions{margin-top:var(--ui-space-4)}',
    '.v8-ui .clinic-worklist-view .cl-detail-actions .detail-bottom{margin-top:0}',
    '.v8-ui .clinic-worklist-view .cl-detail-section{border-top:1px solid var(--ui-border);padding-top:var(--ui-space-1)}',
    '.v8-ui .clinic-worklist-view .cl-detail-actions + .cl-detail-section{margin-top:var(--ui-space-4)}',
    '.v8-ui .clinic-worklist-view .cl-detail-section>summary{cursor:pointer;min-height:var(--ui-touch-min);display:flex;align-items:center;font-size:var(--ui-font-control);font-weight:var(--ui-weight-semibold)}',
    '.v8-ui .clinic-worklist-view .cl-detail-section>summary:focus-visible{outline:2px solid var(--v8-text);outline-offset:-2px}',
    '.v8-ui .cl-empty-notice{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--sp-3);margin:0 0 var(--sp-4);color:var(--v8-text);overflow-wrap:anywhere}',
    '.v8-ui .cl-empty-notice h2{margin:0;font-size:var(--fs-body);font-weight:var(--ui-weight-semibold)}',
    '.v8-ui .cl-empty-notice p{margin:0}',
    '.v8-ui .clinic-worklist-view .filter-pill.active:hover{background:var(--v8-s1);color:var(--v8-text)}',
    '.v8-ui .clinic-worklist-view .status{white-space:normal;overflow-wrap:break-word;word-break:normal;hyphens:manual;max-width:100%}',
    '.v8-ui .clinic-worklist-view .worktable .statuscol{width:auto;min-width:12rem}',
    '.v8-ui .clinic-worklist-view .worktable td:has(.cl-workflow-status){white-space:normal}',
    '.v8-ui .clinic-worklist-view .worktable .cl-workflow-status{display:inline-block;max-width:14rem;line-height:1.35;overflow-wrap:break-word;word-break:normal}',
    '.v8-ui .clinic-worklist-view .worktable .status::before{flex:none}',
    '.v8-ui .clinic-worklist-view .cl-next-actor{display:block;margin-block-start:var(--sp-1);color:var(--v8-text-2);font-size:var(--fs-meta);overflow-wrap:anywhere}',
    '.v8-ui .clinic-worklist-view .worktable{table-layout:auto}',
    '.v8-ui .worktable .prio{max-width:100%;vertical-align:middle}',
    '.v8-ui .worktable .prio::before{flex-shrink:0}',
    '.v8-ui .worktable .prio span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}',
    '.v8-ui .worktable th,.v8-ui .listhead span,.v8-ui .worktable .titletext small,.v8-ui .tablefooter span{color:var(--v8-text-2)}',
    '.v8-ui .v8-empty{border:0;border-radius:0;min-height:260px}',
    '.v8-ui .v8-empty h2{font-weight:var(--ui-weight-semibold)}',
    '.v8-ui .v8-empty p{color:var(--v8-muted)}',
    '.v8-ui .worktable .titletext .cl-search-metadata{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.6}',
    '.v8-ui .cl-search-metadata mark{border-radius:2px;padding:0;font:inherit}',
    '.v8-ui .worktable .cl-xml-column{white-space:normal;overflow-wrap:anywhere}',
    '.v8-ui .worktable th.cl-xml-column{height:var(--ui-touch-min)}',
    '.v8-ui .worktable th.cl-xml-column:focus-visible{outline:2px solid var(--border-focus);outline-offset:-2px}',
    '.v8-ui .cl-xml-option :is(label,button),.v8-ui .cl-layout-actions > button{min-height:var(--ui-touch-min)}',
    '.v8-ui .cl-xml-option button{min-width:var(--ui-touch-min)}',
    '@media (min-width:768px){.v8-ui .clinic-worklist-view .worktable{min-width:calc(1120px + var(--worklist-xml-width, 0px))}}',
    '.v8-ui .clinic-worklist-view .worktable [data-row]{cursor:pointer}',
    '.v8-ui .clinic-worklist-view .worktable :is(.cl-preview,.cl-id-disclosure>summary){box-sizing:border-box;min-height:48px;border:1px solid var(--line);background:var(--surface);border-radius:var(--ui-radius-sm);padding:0 var(--ui-space-3);text-decoration:none;cursor:pointer}',
    '.v8-ui .clinic-worklist-view .worktable .cl-open-title{box-sizing:border-box;min-height:48px;border:0;background:transparent;border-radius:var(--ui-radius-sm);padding:0;text-decoration:none;cursor:pointer;font-weight:var(--ui-weight-semibold)}',
    '.v8-ui .clinic-worklist-view .worktable .cl-open-title:hover{background:var(--ui-hover)}',
    '.v8-ui .clinic-worklist-view .worktable .cl-open-title{display:flex;align-items:center;justify-content:flex-start;width:100%;min-width:0;text-align:start;color:var(--v8-text)}',
    '.v8-ui .clinic-worklist-view .worktable .cl-open-title strong{min-width:0}',
    '.v8-ui .clinic-worklist-view .worktable :is(.cl-preview,.cl-id-disclosure>summary){display:inline-flex;align-items:center;justify-content:center;min-width:var(--ui-touch-min);color:var(--v8-text-2);font-size:var(--fs-meta);font-weight:600}',
    '.v8-ui .clinic-worklist-view .worktable .cl-id-disclosure>summary{list-style:none;line-height:1.3}',
    '.v8-ui .clinic-worklist-view .worktable .cl-id-disclosure>summary::-webkit-details-marker{display:none}',
    '.v8-ui .clinic-worklist-view .worktable .titlecell{display:grid;grid-template-columns:auto minmax(0,1fr);gap:var(--sp-2)}',
    '.v8-ui .clinic-worklist-view .worktable .cl-row-actions{grid-column:1/-1;display:flex;align-items:flex-start;flex-wrap:wrap;gap:var(--sp-2)}',
    '.v8-ui .clinic-worklist-view .worktable .cl-row-actions .cl-id-disclosure[open]{flex-basis:100%}',
    '.v8-ui .clinic-worklist-view .worktable :is([data-row],.cl-open-title,.cl-preview,.cl-id-disclosure>summary):focus-visible{outline:2px solid var(--v8-text);outline-offset:-2px}',
    '.v8-ui .clinic-worklist-view .worktable td.cl-scoped-metadata{white-space:pre-wrap;overflow-wrap:break-word}',
    '.v8-ui .clinic-worklist-view .worktable :is(th.timecol,td[data-label="Dauer"]){text-align:end;font-variant-numeric:tabular-nums;white-space:nowrap}',
    '.v8-ui .clinic-worklist-view .worktable :is(th.datecol,td[data-label="Erstellt"]){font-variant-numeric:tabular-nums;white-space:nowrap}',
    '@container (min-width:1201px){',
    '  .v8-ui .clinic-worklist-view .worktable{table-layout:auto;min-width:var(--worklist-xml-width, 0px)}',
    '  .v8-ui .clinic-worklist-view .worktable :is(th,td){padding-inline:var(--sp-1)}',
    '  .v8-ui .clinic-worklist-view .worktable td{padding-block:var(--sp-2)}',
    '  .v8-ui .clinic-worklist-view .worktable th:not(.check){width:auto;white-space:normal}',
    '  .v8-ui .clinic-worklist-view .worktable th.titlecol{width:auto;min-width:19rem}',
    '  .v8-ui .clinic-worklist-view .table-container .worktable .statuscol{min-width:7rem}',
    '  .v8-ui .clinic-worklist-view .worktable th.cl-scoped-metadata{min-width:7ch;hyphens:auto;overflow-wrap:anywhere}',
    '  .v8-ui .clinic-worklist-view .worktable th.poolcol{white-space:nowrap}',
    '  .v8-ui .clinic-worklist-view .worktable .titlecell:not(:has(.cl-id-disclosure[open])){grid-template-columns:auto minmax(0,1fr) max-content}',
    '  .v8-ui .clinic-worklist-view .worktable .titlecell:not(:has(.cl-id-disclosure[open])) .cl-row-actions{grid-column:auto;display:grid;gap:var(--sp-1);justify-items:start;align-self:start}',
    '  .v8-ui .clinic-worklist-view .worktable:has(th.sourcecol) .titlecell{grid-template-columns:minmax(0,1fr)}',
    '  .v8-ui .clinic-worklist-view .worktable:has(th.sourcecol) .titlecell:not(:has(.cl-id-disclosure[open])){grid-template-columns:minmax(0,1fr) max-content}',
    '  .v8-ui .clinic-worklist-view .worktable:has(th.sourcecol) .titlecell .mini-rec{display:none}',
    '  .v8-ui .clinic-worklist-view .worktable .cl-open-title strong{white-space:normal;overflow-wrap:anywhere}',
    '  .v8-ui .clinic-worklist-view .worktable .cl-row-reference{white-space:normal;overflow-wrap:anywhere}',
    '  .v8-ui .clinic-worklist-view .worktable td[data-label]{white-space:normal}',
    '  .v8-ui .clinic-worklist-view .worktable :is(td[data-label="Übernommen von"],td[data-label="Zugewiesen an"]){overflow-wrap:normal}',
    '  .v8-ui .clinic-worklist-view .worktable td[data-label="Zuständig"]{min-width:11ch;overflow-wrap:anywhere}',
    '  .v8-ui .clinic-worklist-view .worktable td[data-label="Diktiert von"] .entity-name{white-space:nowrap}',
    '  .v8-ui .clinic-worklist-view .worktable :is(td[data-label="Dauer"],td[data-label="Erstellt"],td[data-label="Fällig bis"]){white-space:nowrap;overflow-wrap:normal}',
    '}',
    '.v8-ui .clinic-metadata-dialog{background:var(--surface)}',
    '.v8-ui .clinic-metadata-dialog .field{min-width:0}',
    '.v8-ui .clinic-metadata-edit button,.v8-ui .clinic-metadata-dialog .field :is(input,select,textarea){min-height:var(--ui-touch-min);font-size:1rem}',
    '.v8-ui .clinic-metadata-dialog .field :is(input,select,textarea){border-color:var(--v8-text-2)}',
    '.v8-ui .clinic-metadata-dialog .secondary{width:auto}',
    '.v8-ui .clinic-metadata-edit :focus-visible{outline:2px solid var(--border-focus,var(--v8-text));outline-offset:2px}',
    '.v8-ui .clinic-metadata-edit dd{white-space:pre-wrap;overflow-wrap:anywhere;min-width:0}',
    '.v8-ui .clinic-metadata-edit p:not(:empty){margin-top:var(--ui-space-2)}',
    '.v8-ui .clinic-assignment-followup{display:inline-flex;align-items:center;min-height:var(--ui-touch-min)}',
    '.v8-ui .clinic-assignment button,.v8-ui .clinic-assignment .pool-dialog :is(input,select){min-height:var(--ui-touch-min)}',
    '.v8-ui .clinic-assignment .pool-dialog :is(input,select){border-color:var(--v8-text-2)}',
].join('\n');

/** Adds the stylesheet above once per document. */
export function ensureHostedStyles(doc) {
    const d = doc || (typeof document !== 'undefined' ? document : null);
    if (!d || !d.head || typeof d.createElement !== 'function' || d.getElementById('clinic-v8-hosted-css')) return;
    const el = d.createElement('style');
    el.id = 'clinic-v8-hosted-css';
    el.textContent = HOSTED_CSS;
    d.head.appendChild(el);
}
export const PAGE_SIZE = 20;

export const TEXT = Object.freeze({
    title: 'Arbeitsliste',
    refresh: 'Aktualisieren',
    retry: 'Erneut versuchen',
    releaseFailed: 'Die Bearbeitung konnte nicht freigegeben werden:',
    releaseRetry: 'Erneut freigeben',
    loading: 'Wird geladen …',
    loadFailed: 'Laden fehlgeschlagen',
    empty: 'Keine Diktate vorhanden.',
    emptyInTeams: 'Keine offenen Diktate in Ihren Sekretariaten',
    recordings: 'Aufnahmen',
    noMatch: 'Keine Treffer für den gewählten Filter oder die Suche.',
    denied: 'Keine Berechtigung für diese Aktion.',
    prev: 'Vorherige Seite',
    next: 'Nächste Seite',
    keys: 'Tastatur: Eingabetaste öffnet das Diktat. Pfeiltasten und Leertaste wählen die Vorschau. Strg+I zeigt den Verlauf, Esc schliesst die Vorschau, F5 aktualisiert die Liste.',
    open: 'Öffnen',
    detail: 'Diktat',
    protection: 'Schutz',
    acceptance: 'Pflichtfreigabe',
    history: 'Verlauf',
    close: 'Details schliessen',
    noPool: 'Kein Sekretariat zugeordnet',
    subline: 'Diktate nach Sekretariat und diktierender Person bearbeiten.',
    kpiAll: 'Alle Diktate',
    kpiOpen: 'Neu, Vorbereitung & Zu schreiben',
    kpiWorking: 'Zu korrigieren, in Arbeit, Abnahme',
    kpiDone: 'Abgenommen & abgeschlossen',
    summary: 'Zusammenfassung',
    listTitle: 'Diktate',
    sortLabel: 'Sortierung',
    sortNone: 'Standardreihenfolge',
    sortBy: 'Sortiert nach',
    dictation: 'Diktat / Aufnahme',
    recording: 'Aufnahme',
    selectAll: 'Alle sichtbaren Einträge auswählen',
    selectRow: 'Eintrag auswählen',
    selected: 'ausgewählt',
    clearSelection: 'Auswahl aufheben',
    pagerFor: 'Seite',
    hintSelect: 'Ein Klick öffnet das Diktat. Vorschau zeigt die Angaben zur Zeile.',
    updated: 'Zuletzt aktualisiert:',
    refreshing: 'Aktualisiere …',
    chips: 'Statusfilter',
    detailInfo: 'Eckdaten',
});

// Columns the saved layout may order, sort and group.
// The order is the default column order of the V8 worklist (Status, Priorität, Pool, Diktiert von, Quelle, Dauer, ...).
export const LIST_COLUMNS = Object.freeze([
    { key: 'status', label: 'Status' },
    { key: 'priority', label: 'Priorität' },
    { key: 'staff_pools', label: 'Sekretariat' },
    { key: 'dictated_by', label: 'Diktiert von' },
    { key: 'source_kind', label: 'Quelle' },
    { key: 'duration_seconds', label: 'Dauer' },
    { key: 'created_at', label: 'Erstellt' },
    { key: 'deadline_at', label: 'Fällig bis' },
    { key: 'lease_holder', label: 'Übernommen von' },
    { key: 'assignee_user_id', label: 'Zugewiesen an' },
    { key: 'assigned_at', label: 'Zugewiesen' },
].map((c) => Object.freeze(c)));

// Q-01 fixed columns consume only metadata from scoped worklist rows.
const SCOPED_METADATA_COLUMNS = [
    { key: 'title', label: 'Titel' },
    { key: 'notes', label: 'Anmerkung' },
    { key: 'recipient', label: 'Empfänger' },
];

const assigneeId = (row) => row.assignee_user_id ?? row.assignee?.id;
const assigneeName = (row) => row.assignee?.display_name || row.recipient;

// A staff team name does not identify the site.
const siteName = (row) => row.site_label || (row.site && typeof row.site === 'object' ? row.site.name : row.site);

const RESPONSIBILITY_COLUMNS = Object.freeze([
    { key: 'assignee_name', label: 'Zuständig', text: (row) => assigneeName(row) || (assigneeId(row) == null ? 'Nicht zugewiesen' : 'Nicht angegeben') },
    { key: 'site', label: 'Standort', text: (row) => String(siteName(row) || 'Nicht angegeben') },
    { key: 'deadline_at', label: 'Fällig bis' },
]);

/** Next actor from the workflow state and the current assignment. */
export function nextActorText(row, userId = null) {
    const isViewer = (id) => userId != null && id != null && String(userId) === String(id);
    const isAuthor = isViewer(row.author_user_id ?? row.dictated_by?.id);
    if (row.status === 'abzunehmen') {
        if (isAuthor) return 'Bitte nehmen Sie das Diktat ab';
        const author = row.dictated_by?.display_name;
        return author ? 'Abnahme durch ' + author : 'Abnahme durch diktierende Person';
    }
    if (row.status === 'abgenommen' || row.status === 'fertiggestellt') return 'Nichts mehr offen';
    if (row.status === 'in_bearbeitung') {
        const holder = row.lease_holder?.display_name;
        return holder ? 'In Bearbeitung bei ' + holder : '';
    }
    const correcting = row.status === 'zu_korrigieren';
    if (!correcting && row.status !== 'zu_schreiben') return '';
    const assigned = assigneeId(row);
    const name = assigneeName(row);
    if (assigned == null && !name) return 'Noch nicht zugeteilt';
    if (isViewer(assigned)) return correcting ? 'Ihnen zugeteilt – bitte korrigieren' : 'Ihnen zugeteilt – bitte schreiben';
    if (isAuthor && correcting) return 'Sekretariat korrigiert – Sie müssen nichts tun';
    if (!name) return 'Dem Sekretariat zugeteilt';
    return (correcting ? 'Korrektur durch ' : 'Schreibt: ') + name;
}

// Column key to the width class of the V8 worklist table (clinic-v8.css).
const COL_CLASS = Object.freeze({
    status: 'statuscol', priority: 'priocol', staff_pools: 'poolcol', dictated_by: 'dictatorcol',
    source_kind: 'sourcecol', duration_seconds: 'timecol', created_at: 'datecol',
});

// Columns shown by default (the V8 prototype table).
const V8_COLUMNS = Object.freeze(['status', 'priority', 'staff_pools', 'dictated_by', 'source_kind', 'duration_seconds', 'created_at']);
const STANDARD_LAYOUT = {
    version: 1, sort: [['created_at', 'desc']], group_by: [],
    columns: LIST_COLUMNS.map(({ key }) => ({ key, width: 140, visible: V8_COLUMNS.includes(key) })),
};

// Mirrors the worklist projection's reserved keys, including fields kept out of the V8 table.
const RESERVED_XML_COLUMNS = new Set([...LIST_COLUMNS.map(({ key }) => key),
    'dictation_id', 'title', 'author_user_id', 'notes', 'recipient', 'open_mode', 'revision',
    'source_label', 'asr_state', 'assignee', 'case_display', 'metadata_xml', 'constructor', 'prototype']);

async function loadXmlColumns(client) {
    const res = await client.request('/metadata-fields');
    if (res.outcome !== 'ok') return res;
    const fields = Array.isArray(res.data?.fields) ? res.data.fields : [];
    return { ...res, data: fields.filter((field) => field?.is_active && field.xml_path
        && typeof field.name === 'string' && /^[A-Za-z][A-Za-z0-9_]{0,63}$/.test(field.name)
        && !RESERVED_XML_COLUMNS.has(field.name) && DISPLAY_TYPES.includes(field.field_type))
        .map(({ name, label, field_type, display_format }) => ({
            key: name, label, type: field_type, format: display_format, visible: false,
        })) };
}

// Contract enum of the recording source (WorklistRow.source_kind) as German labels.
export const SOURCE_LABELS = Object.freeze({
    device: 'Diktiergerät', browser: 'Mikrofon', manual_file: 'Upload', simulator: 'Simulator', audio: 'Audio', document: 'Dokument',
});

export function sourceLabel(value) {
    if (value === null || value === undefined || value === '') return '–';
    return Object.prototype.hasOwnProperty.call(SOURCE_LABELS, value) ? SOURCE_LABELS[value] : String(value);
}

const OPEN_STATUSES = Object.freeze(['aufgabe', 'neu_angelegt', 'vorbereitung_offline', 'vorbereitung_online', 'zu_schreiben']);
const WORKING_STATUSES = Object.freeze(['in_bearbeitung', 'zu_korrigieren', 'abzunehmen']);
const DONE_STATUSES = Object.freeze(['abgenommen', 'fertiggestellt', 'zu_archivieren', 'zu_loeschen']);

/** KPI and chip bucket of a workflow status: open, working or done. An unknown status counts as open. */
export function statusBucket(status) {
    const key = String(status || '').trim().toLowerCase();
    if (WORKING_STATUSES.includes(key)) return 'working';
    if (DONE_STATUSES.includes(key)) return 'done';
    return 'open';
}

/** Per-bucket counts of the loaded rows. */
export function countBuckets(rows) {
    const out = { all: 0, open: 0, working: 0, done: 0 };
    for (const row of rows || []) {
        if (!row) continue;
        out.all += 1;
        out[statusBucket(row.status)] += 1;
    }
    return out;
}

// Sort choices of the toolbar select: value is "key:direction" (priority ascending puts Dringend first).
export const SORT_CHOICES = Object.freeze([
    { value: '', label: 'Standardreihenfolge' },
    { value: 'created_at:desc', label: 'Neueste zuerst' },
    { value: 'created_at:asc', label: 'Älteste zuerst' },
    { value: 'priority:asc', label: 'Priorität' },
    { value: 'deadline_at:asc', label: 'Fälligkeit' },
    { value: 'duration_seconds:desc', label: 'Längste zuerst' },
]);

export const ROLE_KEYS = Object.freeze(['dictated_by', 'staff_pools', 'lease_holder']);

/** Text of a role value: a person shows the staff display name (else the ID), pools show their names. */
export function roleText(key, value) {
    if (key === 'staff_pools') {
        const names = Array.isArray(value) ? value.map((p) => (p && (p.name || p.id)) || '').filter(Boolean) : [];
        return names.length ? names.join(', ') : TEXT.noPool;
    }
    if (value === null || value === undefined || value === '') return '–';
    if (typeof value === 'object') return String(value.display_name || value.id || '–');
    return String(value);
}

export function rowKey(row) {
    const id = row && (row.dictation_id != null ? row.dictation_id : row.id);
    return id == null ? null : String(id);
}

/** Next row in display order; no wrap-around. An unknown current row gives the first row. */
export function neighborRow(rows, current, delta) {
    if (!rows.length) return null;
    const at = rows.findIndex((r) => rowKey(r) === rowKey(current));
    return at === -1 ? rows[0] : rows[at + delta] || null;
}

function groupLabel(key, value) {
    if (key === 'assignee_user_id' && value == null) return 'Klärliste';
    const name = (LIST_COLUMNS.find((c) => c.key === key) || {}).label || key;
    if (ROLE_KEYS.includes(key)) return name + ': ' + roleText(key, value);
    if (value === null || value === undefined || value === '') return name + ': –';
    if (key === 'status') return name + ': ' + (STATUS_LABELS[value] || value);
    return name + ': ' + (key === 'priority' ? formatPriority(value) : value);
}

/** Flattens layout groups into display items: group headings and rows in order. */
export function flattenGroups(groups, groupBy, labelFor = groupLabel) {
    const items = [];
    const walk = (list) => {
        for (const group of list) {
            const level = group.path.length - 1;
            if (level >= 0) {
                items.push({ kind: 'group', depth: level, key: 'g:' + JSON.stringify(group.path), label: labelFor(groupBy[level], group.path[level]) });
            }
            if (group.children.length) walk(group.children);
            else for (const row of group.rows) items.push({ kind: 'row', key: 'r:' + rowKey(row), row });
        }
    };
    walk(groups);
    return items;
}

export function statusBadge(row) {
    const processing = ({ PENDING: 'Transkription wartet', RUNNING: 'Transkription läuft',
        FAILED: 'Transkription fehlgeschlagen', SUCCEEDED: 'Transkription abgeschlossen' })[row.asr_state];
    const suffix = processing ? ' · ' + processing : '';
    try {
        const s = resolveStatusSurface(row.status, { version: TOKEN_CONTRACT_VERSION });
        return { label: s.label + suffix, workflow: s.label, processing, style: { background: s.background, color: s.color, border: '1px solid ' + s.border } };
    } catch (error) {
        if (!(error instanceof TokenContractError)) throw error;
        const s = surfaceFor('normal');
        const key = String(row.status || '').toLowerCase();
        return { label: (STATUS_LABELS[key] || key || '–') + suffix, workflow: STATUS_LABELS[key] || key || '–', processing, style: { background: s.background, color: s.color, border: '1px solid ' + s.border } };
    }
}

const DATE_COLUMNS = Object.freeze(['deadline_at', 'created_at', 'assigned_at']);
const dateTimeFormat = typeof Intl !== 'undefined'
    ? new Intl.DateTimeFormat('de-CH', { timeZone: 'Europe/Zurich', day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false })
    : null;

/** UTC instant to "20.11.2026, 07:21" in Europe/Zurich; unparsable input is shown as received. */
export function formatDateTime(value) {
    const at = new Date(value);
    if (!dateTimeFormat || Number.isNaN(at.getTime())) return String(value);
    return dateTimeFormat.format(at);
}

export function dictationLabel(row) {
    if (row?.case_display) return 'Fallnummer ' + row.case_display;
    return row?.created_at ? 'Diktat vom ' + formatDateTime(row.created_at) : 'Diktat';
}

/** Literal search terms become text segments, never HTML. Keep original glyphs for sharp-s matches. */
export function searchSegments(value, query) {
    const text = String(value ?? '').normalize('NFC');
    const fold = (s) => s.toLowerCase().replace(/ß/g, 'ss').replace(/ς/g, 'σ');
    const terms = fold(String(query ?? '').normalize('NFC')).split(/\s+/u).filter(Boolean);
    const chars = Array.from(text);
    const offsets = [];
    const folded = chars.map((char, index) => {
        const part = fold(char);
        for (let i = 0; i < part.length; i++) offsets.push(index);
        return part;
    }).join('');
    const marked = new Set();
    for (const term of terms) {
        for (let at = folded.indexOf(term); at !== -1; at = folded.indexOf(term, at + 1)) {
            for (let i = offsets[at]; i <= offsets[at + term.length - 1]; i++) marked.add(i);
        }
    }
    const segments = [];
    chars.forEach((char, index) => {
        const match = marked.has(index);
        const previous = segments[segments.length - 1];
        if (previous && previous.match === match) previous.text += char;
        else segments.push({ text: char, match });
    });
    return segments;
}

/** Only searched fields from the already authorized response; no additional detail fetch. */
export function searchMetadata(row, query) {
    if (!String(query ?? '').trim()) return [];
    return SCOPED_METADATA_COLUMNS
        .map(({ key, label }) => ({ key, label, segments: searchSegments(row[key], query) }))
        .filter((field) => field.segments.some((part) => part.match));
}

function entryCount(count) {
    return count + (count === 1 ? ' Eintrag' : ' Einträge');
}

/** Cell text for one layout column. */
export function cellText(row, key) {
    const value = row[key];
    if (DATE_COLUMNS.includes(key) && value !== null && value !== undefined && value !== '') return formatDateTime(value);
    if (key === 'status') return statusBadge(row).label;
    if (key === 'priority') return formatPriority(value);
    if (key === 'duration_seconds') return formatAudioDuration(value);
    if (key === 'source_kind') return row.source_label || sourceLabel(value);
    if (key === 'assignee_user_id' && row.assignee?.display_name) return row.assignee.display_name;
    if (ROLE_KEYS.includes(key)) return roleText(key, value);
    return value === null || value === undefined || value === '' ? '–' : String(value);
}

/**
 * Client for the detail modules. Context switches are ignored so a detail
 * module cannot abort the list requests that share the real client, and a
 * successful write is reported to `onWrite`, with its path for requests.
 */
export function createDetailClient(client, onWrite) {
    const after = (res, isWrite, path) => {
        if (isWrite && res && res.outcome === 'ok' && typeof onWrite === 'function') onWrite(res, path);
        return res;
    };
    return {
        async request(path, options) {
            const method = String((options && options.method) || 'GET').toUpperCase();
            return after(await client.request(path, options), method !== 'GET' && method !== 'HEAD', path);
        },
        async command(body, options) {
            return after(await client.command(body, options), true);
        },
        switchContext() {},
    };
}

const plainRef = (init) => {
    let value = init;
    return { get value() { return value; }, set value(next) { value = next; } };
};

/**
 * Controller behind WorklistView. `vue` supplies ref, reactive, shallowRef,
 * computed and optionally watch; without it plain (non-reactive) holders are
 * used, which is what the unit tests rely on.
 */
export function createWorklistViewController(options) {
    const client = options && options.client;
    const user = (options && options.currentUser) || {};
    if (!client || typeof client.request !== 'function') throw new Error('client is required');
    if (user.id === undefined || user.id === null) throw new Error('currentUser.id is required');
    const V = options.vue || (typeof window !== 'undefined' ? window.Vue : null) || null;
    const ref = (V && V.ref) || plainRef;
    const shallowRef = (V && V.shallowRef) || ref;
    const reactive = (V && V.reactive) || ((o) => o);
    const computed = (V && V.computed) || ((fn) => ({ get value() { return fn(); } }));

    const view = reactive({ page: 1, filterId: null, search: '', total: null, chip: 'all', assignmentNotice: '', assignmentTarget: '', metadataNotice: '', openNotice: '' });
    const checked = reactive({}); // dictation id -> true; only the bulk-selection checkboxes, no clinical data
    const panels = reactive({ protection: false, acceptance: false, history: false });
    const historyVersion = ref(0);
    const previewId = ref(null);
    const activatedId = ref(null);
    const selectedId = computed(() => activatedId.value ?? previewId.value);
    const leaseState = shallowRef(null);
    const metadataAllowed = ref(false);
    const assignmentVersion = ref(0);
    let started = false;
    let disposed = false;
    let detailId = null;
    let pendingDetail;
    let detailKey = null; // `${id}|${revision}|${etag}` of the loaded detail
    let lease = null; // { ctrl, unsubscribe, inspected }
    const stuckLeases = shallowRef([]); // { id, label, ctrl, busy }: releases the server did not confirm
    let loadedRevision = client.dictationChanges;

    // --- list modules -------------------------------------------------------
    function rowsPath() {
        if (options.exactId) return '/worklist/rows?dictation_id=' + encodeURIComponent(options.exactId);
        if (view.page === 1 && !view.filterId && !view.search) return '/worklist/rows';
        const query = new URLSearchParams({ page: String(view.page), page_size: String(PAGE_SIZE) });
        if (view.filterId) query.set('filter_id', view.filterId);
        if (view.search) query.set('search', view.search);
        return '/worklist/rows?' + query;
    }

    const refresh = useWorklistRefresh({
        apiClient: client,
        role: user.role || ROLE_AUTHOR,
        userId: user.id,
        serverScopedRows: true, // Search and paging use the same authorized rows as refresh.
        tokenVersion: TOKEN_CONTRACT_VERSION,
        intervalMs: options.intervalMs,
        fetchChanges: options.fetchChanges || null, // v8-148: poll the clinic worklist rows by default.
        rowsPath,
        onSnapshot(data) {
            view.total = Number.isInteger(data?.total) ? data.total : null;
            syncDetail();
        },
        now: options.now,
        Vue: V || undefined,
        ref,
        computed,
    });
    const worklist = refresh; // the refresh controller spreads the worklist state and actions

    const filters = createWorklistFilters({
        client,
        userId: user.id,
        reactive,
        ...(options.storage !== undefined ? { storage: options.storage } : {}),
        onApply: ({ filterId, query }) => applyFilter(filterId, query),
    });
    const layout = useWorklistLayout({ client, columns: LIST_COLUMNS, reactive, defaults: STANDARD_LAYOUT,
        loadColumns: () => loadXmlColumns(client),
        onRestore: () => { view.page = 1; return reload(); },
    });
    const cell = (row, key) => {
        const definition = layout.columnOf(key);
        return definition?.type ? formatXmlCellDisplay(Object.hasOwn(row, key) ? row[key] : null, definition) : cellText(row, key);
    };

    // --- loading ------------------------------------------------------------
    async function reload() {
        if (disposed) return null;
        const revision = client.dictationChanges;
        const response = await (started && !refresh.isRunning.value ? refresh.start() : refresh.refresh());
        if (response?.outcome === 'ok') loadedRevision = revision;
        return response;
    }

    function onRefreshKey(event) {
        event.preventDefault();
        if (!event.repeat) return reload();
    }

    function applyFilter(filterId, query) {
        const id = filterId || null;
        const search = String(query || '');
        if (id === view.filterId && search === view.search) return null;
        Object.assign(view, { filterId: id, search, page: 1 });
        layout.setFilters({ filter_id: id, search });
        return reload();
    }

    function goto(page) {
        if (!Number.isInteger(page) || page < 1 || page === view.page) return null;
        view.page = page;
        layout.setPage(page);
        return reload();
    }

    const pages = () => (Number.isInteger(view.total) ? Math.max(1, Math.ceil(view.total / PAGE_SIZE)) : null);
    const hasNext = () => (pages() !== null ? view.page < pages() : worklist.rows.value.length >= PAGE_SIZE);

    // --- display ------------------------------------------------------------
    const counts = computed(() => countBuckets(worklist.rows.value));
    const loadFailed = computed(() => !refresh.isRefreshing.value && !worklist.isPermissionLost.value
        && Boolean(refresh.refreshError.value || worklist.errorMessage.value));
    const emptyWorklist = computed(() => view.page === 1 && !view.filterId && !view.search
        && !worklist.rows.value.length && !(view.total > 0));
    // The status chips narrow the loaded page of rows; the KPI cards always count all loaded rows.
    const chipRows = computed(() => (view.chip === 'all'
        ? worklist.rows.value
        : worklist.rows.value.filter((r) => statusBucket(r.status) === view.chip)));
    const displayed = computed(() => flattenGroups(
        layout.applyToRows(chipRows.value),
        layout.state.layout.group_by,
        (key, value) => {
            const definition = layout.columnOf(key);
            return definition?.type
                ? `${definition.label}: ${formatXmlCellDisplay(value, definition) || 'keine Angabe'}` : groupLabel(key, value);
        },
    ));
    const shownRows = () => displayed.value.filter((i) => i.kind === 'row').map((i) => i.row);

    function setChip(chip) {
        view.chip = ['open', 'working', 'done'].includes(chip) ? chip : 'all';
        if (previewId.value && !chipRows.value.some((row) => rowKey(row) === previewId.value)) select(null);
    }

    // Bulk selection by checkbox is independent of the preview.
    const isChecked = (row) => Boolean(checked[rowKey(row)]);
    function toggleChecked(row) {
        const id = rowKey(row);
        if (id === null) return;
        if (checked[id]) delete checked[id]; else checked[id] = true;
    }
    const allChecked = () => { const list = shownRows(); return list.length > 0 && list.every(isChecked); };
    function toggleAll() {
        const list = shownRows();
        const every = list.length > 0 && list.every(isChecked);
        for (const row of list) {
            const id = rowKey(row);
            if (every) delete checked[id]; else checked[id] = true;
        }
    }
    function clearChecked() { for (const id of Object.keys(checked)) delete checked[id]; }
    const checkedCount = () => worklist.rows.value.filter(isChecked).length;

    // Toolbar sort select over the layout module's sort state.
    const sortValue = () => {
        const first = layout.state.layout.sort[0];
        return first ? first[0] + ':' + first[1] : '';
    };
    function setSort(value) {
        const [key, dir] = String(value || '').split(':');
        layout.setSort(key || null, dir);
    }
    const sortNote = () => {
        if (layout.state.layout.sort[0]?.[0] === 'deadline_at') return 'Sortiert nach Fälligkeit';
        const choice = SORT_CHOICES.find((c) => c.value === sortValue());
        if (choice) return choice.value ? TEXT.sortBy + ': ' + choice.label : TEXT.sortNone;
        const first = layout.state.layout.sort[0];
        return TEXT.sortBy + ': ' + layout.labelOf(first[0]);
    };
    const sortMark = (key) => {
        const s = layout.state.layout.sort.find((e) => e[0] === key);
        return s ? (s[1] === 'asc' ? 'sort-up' : 'sort-down') : null;
    };
    // The legacy author column is replaced by the three role columns; a layout that
    // does not list them yet gets them at the author column's place.
    const columns = () => {
        const stored = new Set(layout.state.layout.columns.map((c) => c.key));
        const roles = () => ROLE_KEYS.filter((k) => !stored.has(k))
            .map((key) => ({ key, width: 140, visible: true, label: layout.labelOf(key) }));
        const out = [];
        let placed = false;
        for (const col of layout.orderedColumns()) {
            if (col.key !== 'author_user_id') { out.push(col); continue; }
            out.push(...roles());
            placed = true;
        }
        if (!placed) out.push(...roles());
        return out;
    };
    const headerAttrs = (key) => {
        const { style, ...rest } = layout.headerProps(key); // drop outline:none, the global :focus-visible ring stays
        return rest;
    };

    // --- selection and detail ----------------------------------------------
    function assignmentDone(data) {
        view.assignmentNotice = 'Zugewiesen an: ' + data.display_name;
        view.assignmentTarget = data.dictation_id ? '/?open=clinic-dictation&dictation=' + encodeURIComponent(data.dictation_id) : '';
        return reload();
    }

    async function metadataDone(notice) {
        assignmentVersion.value += 1;
        await reload();
        if (!previewId.value) view.metadataNotice = notice;
    }

    function select(row) {
        activatedId.value = null;
        view.openNotice = '';
        if (row) view.assignmentNotice = view.assignmentTarget = view.metadataNotice = '';
        worklist.selectRow(row || null);
        syncDetail();
    }

    // A confirmed listening capability allows the player to open behind another writer's lease.
    const listenOnly = computed(() => leaseState.value?.status === 'foreign' && leaseState.value.mayListen === true);
    const leaseBlocksOpen = () => {
        const status = leaseState.value && leaseState.value.status;
        return status === 'lost' || (status === 'foreign' && !listenOnly.value);
    };
    const canOpen = computed(() => Boolean(rowKey(worklist.selectedRow.value)) && !leaseBlocksOpen());

    const rowById = (id) => id ? worklist.rows.value.find((row) => rowKey(row) === id) : null;

    function canActivateRow(row) {
        return Boolean(rowKey(row)) && row.denied !== true && row.permitted !== false && getOpenMode(row, user.role) !== 'denied';
    }

    /** Direct activation leaves the preview selection alone. The shell checks current access. */
    function open(row) {
        if (disposed) return false;
        const target = row ? rowById(rowKey(row)) : worklist.selectedRow.value;
        if (!rowKey(target) || (!row && leaseBlocksOpen())) return false;
        view.openNotice = '';
        if (!canActivateRow(target)) {
            view.openNotice = TEXT.denied;
            return false;
        }
        activatedId.value = rowKey(target);
        if (typeof options.onOpen === 'function') {
            let mode = getOpenMode(target, user.role);
            if (mode === 'player' && target.source_kind === 'document') mode = 'correction';
            const payload = { dictationId: activatedId.value, mode };
            if (row) payload.readOnly = true;
            if (mode === 'author_case' && target.author_user_id != null) {
                payload.author_user_id = target.author_user_id;
            }
            options.onOpen(payload);
        }
        return true;
    }

    function showOpenDenied(id, foreign) {
        const row = foreign && rowById(id);
        if (row) select(row);
        else view.openNotice = 'Das Diktat konnte nicht geöffnet werden.';
    }

    /** Same Verlauf section as the menu. Without a selection there is nothing to open. */
    function openHistory() {
        if (disposed || !previewId.value) return false;
        historyVersion.value += 1;
        panels.history = true;
        return true;
    }

    function onHistoryKey(event) {
        if (!isHistoryShortcut(event) || !openHistory()) return false;
        if (typeof event.preventDefault === 'function') event.preventDefault();
        return true;
    }

    function onRowKey(event, row, activate = open) {
        if (!event) return;
        if (onHistoryKey(event)) return;
        const list = displayed.value.filter((i) => i.kind === 'row').map((i) => i.row);
        const stop = () => { if (typeof event.preventDefault === 'function') event.preventDefault(); };
        let target;
        if (event.key === 'ArrowDown') target = neighborRow(list, row, 1) || row;
        else if (event.key === 'ArrowUp') target = neighborRow(list, row, -1) || row;
        else if (event.key === ' ') { stop(); select(row); return; }
        else if (event.key === 'Enter') { stop(); if (!event.repeat) activate(row); return; }
        else if (event.key === 'Escape') { stop(); select(null); return; }
        else return;
        stop();
        select(target);
        const body = event.currentTarget?.closest?.('[data-testid=clinic-worklist-view]') || event.currentTarget?.parentElement;
        const node = body && typeof body.querySelectorAll === 'function'
            ? Array.from(body.querySelectorAll('[data-row]')).find((n) => n.getAttribute('data-id') === rowKey(target)) : null;
        if (node && typeof node.focus === 'function') node.focus();
    }

    const workflow = createWorkflowActions({
        client: createDetailClient(client, () => { if (!disposed) reload(); }),
        reactive,
    });
    const detailClient = createDetailClient(client);

    function loadWorkflow(row) {
        // Only what the API supplies is shown; a row without capabilities offers no action.
        const timeText = row.recording_time?.at ? formatDateTime(row.recording_time.at) : (row.created_at ? formatDateTime(row.created_at) : null);
        const labelParts = [row.case_display ? 'Fallnummer ' + row.case_display : null, timeText ? 'Erstellt ' + timeText : null].filter(Boolean);
        workflow.load({
            dictationId: rowKey(row),
            etag: row.etag || null,
            revision: Number.isInteger(row.revision) ? row.revision : null,
            allowedActions: Array.isArray(row.allowed_actions) ? row.allowed_actions : [],
            transitions: row.transitions || {},
            asrStatus: row.asr_status || null,
            workState: row.status || null,
            binding: row.binding || {},
            deletionRequested: Boolean(row.deletion_requested),
            deletionRequestedAt: row.deletion_requested_at || null,
            dictationLabel: labelParts.join(' · ') || null,
        });
    }

    async function loadWorkflowDetail(id, key) {
        pendingDetail = detailClient.request('/api/clinic/v1/dictations/' + encodeURIComponent(id) + '/detail');
        const result = await pendingDetail;
        if (disposed || detailId !== id || detailKey !== key) return;
        metadataAllowed.value = result?.outcome === 'ok' && result.data?.can_edit_metadata === true;
        if (result?.outcome === 'ok' && Array.isArray(result.data?.allowed_actions)) {
            loadWorkflow({ ...result.data, dictation_id: id,
                asr_status: result.data.status_axes?.processing, status: result.data.status_axes?.workflow });
        }
    }

    function openLease(id) {
        let inspected;
        // An unreleased lease of this dictation comes back with its own «Erneut freigeben».
        const stuck = stuckLeases.value.find((entry) => entry.id === id && !entry.busy);
        if (stuck) dropStuck(id);
        const ctrl = stuck?.ctrl || createLeaseController({
            client: {
                ...detailClient,
                request(path, options) {
                    const response = detailClient.request(path, options);
                    if (!options?.method || options.method === 'GET') inspected = response;
                    return response;
                },
            },
            dictationId: id,
            mayTakeOver: user.mayTakeOver === true,
            heartbeatMs: options.heartbeatMs,
        });
        leaseState.value = ctrl.getState();
        const unsubscribe = ctrl.subscribe((snap) => { leaseState.value = snap; });
        lease = { ctrl, unsubscribe, inspected };
    }

    function closeLease() {
        if (!lease) return;
        const { ctrl, unsubscribe } = lease;
        const id = detailId;
        const label = workflow.state.dictationLabel || 'Diktat ' + formatDictationReference(id);
        lease = null;
        unsubscribe();
        leaseState.value = null;
        // release() stops writes and the heartbeat first, then tells the server.
        ctrl.release({ confirm: true }).catch(() => null).then(() => {
            if (disposed || !ctrl.getState().releaseUnconfirmed) { ctrl.dispose(); return; }
            stuckLeases.value = [...stuckLeases.value, { id, label, ctrl, busy: false }];
            if (detailId !== id || !lease) return;
            // The row was selected again meanwhile: an unused new controller gives way to the unreleased one.
            if (lease.ctrl.getState().status !== 'idle') { dropStuck(id); ctrl.dispose(); return; }
            lease.unsubscribe();
            lease.ctrl.dispose();
            openLease(id);
        });
    }

    function dropStuck(id) {
        stuckLeases.value = stuckLeases.value.filter((entry) => entry.id !== id);
    }

    async function retryRelease(id) {
        const entry = stuckLeases.value.find((item) => item.id === id);
        if (!entry || entry.busy) return;
        const mark = (busy) => { stuckLeases.value = stuckLeases.value.map((item) => (item.id === id ? { ...item, busy } : item)); };
        mark(true);
        await entry.ctrl.release({ confirm: true }).catch(() => null);
        if (entry.ctrl.getState().releaseUnconfirmed) { mark(false); return; }
        entry.ctrl.dispose();
        dropStuck(id);
    }

    function syncDetail() {
        if (disposed) return;
        const row = worklist.selectedRow.value;
        const id = row ? rowKey(row) : null;
        const key = row ? [id, row.revision, row.etag].join('|') : null;
        if (id !== detailId) {
            closeLease();
            workflow.cancel();
            detailId = id;
            previewId.value = id;
            metadataAllowed.value = false;
            detailKey = key;
            if (row) { loadWorkflow(row); openLease(id); loadWorkflowDetail(id, key); } else workflow.load(null);
        } else if (row && key !== detailKey) {
            detailKey = key;
            loadWorkflow(row);
            loadWorkflowDetail(id, key);
        }
    }
    if (V && typeof V.watch === 'function') V.watch(() => worklist.selectedRow.value, syncDetail);

    const leaseRun = {
        acquire: () => (lease ? lease.ctrl.acquire() : null),
        release: () => (lease ? lease.ctrl.release({ confirm: true }) : null),
        takeOver: () => (lease ? lease.ctrl.takeOver() : null),
        discard: () => (lease ? lease.ctrl.resolveConflict('discard') : null),
        reapply: () => (lease ? lease.ctrl.resolveConflict('reapply') : null),
    };

    // --- lifecycle ----------------------------------------------------------
    async function start() {
        if (started || disposed) return;
        started = true;
        loadedRevision = client.dictationChanges;
        ensureHostedStyles();
        const [, response] = await Promise.all([layout.load(), refresh.start()]);
        syncDetail();
        return response;
    }

    async function restoreRows(snapshot, canRestore) {
        if (!canRestore()) return null;
        const { query, filterId, page, chip } = snapshot;
        const search = String(query ?? '');
        // Refresh the saved filters without reading or overwriting the user's preference.
        const loaded = (!filterId && filters.state.loaded) || await filters.load({ restorePreference: false });
        if (!canRestore()) return null;
        const id = filterId && (!loaded || filters.state.filters.some((filter) => filter.id === filterId))
            ? filterId : null;
        filters.state.query = search;
        void filters.select(id, true, { persist: false, apply: false });
        setChip(chip);
        if (snapshot.checkedIds) {
            clearChecked();
            for (const id of snapshot.checkedIds) checked[id] = true;
        }
        Object.assign(view, { filterId: id, search, page: Number.isSafeInteger(page) && page > 0 ? page : 1 });
        layout.setFilters({ filter_id: id, search });
        layout.setPage(view.page);

        let response = await (started ? reload() : start());
        if (!canRestore()) return null;
        if (id && response?.status === 404) {
            // The filter can disappear between loading the filter list and fetching rows.
            filters.state.filters = filters.state.filters.filter((filter) => filter.id !== id);
            await filters.select(null, true, { persist: false, apply: false });
            if (!canRestore()) return null;
            view.filterId = null;
            layout.setFilters({ filter_id: null, search });
            layout.setPage(view.page);
            response = await reload();
        }
        if (!canRestore()) return null;
        const lastPage = pages();
        if (response?.outcome === 'ok' && lastPage !== null && view.page > lastPage) {
            response = await goto(lastPage);
        }
        if (!canRestore() || response?.outcome === 'discarded') return null;
        const preview = response?.outcome === 'ok' && shownRows().find((row) => rowKey(row) === snapshot.previewId);
        if (!canActivateRow(preview)) {
            if (previewId.value) select(null);
        } else {
            select(preview);
            if (snapshot.source === 'preview') await lease?.inspected;
        }
        return response;
    }

    /** Releases timers, lease heartbeat, requests and all clinical data held in memory. */
    function dispose() {
        if (disposed) return;
        disposed = true;
        closeLease();
        for (const entry of stuckLeases.value) entry.ctrl.dispose();
        stuckLeases.value = [];
        workflow.cancel();
        refresh.logout();
        view.assignmentNotice = '';
        view.assignmentTarget = '';
        view.metadataNotice = '';
        clearChecked();
        activatedId.value = null;
        previewId.value = null;
        detailId = null;
    }

    const priorityToneOf = (row) => (Number(row.priority) === 128 ? 'high' : Number(row.priority) === 0 && row.priority !== '' && row.priority != null ? 'low' : 'normal');

    const surfaceStyle = (name, extra) => {
        const s = surfaceFor(name);
        return { background: s.background, color: s.color, ...extra(s) };
    };

    return {
        vue: V, view, panels, selectedId, previewId, selectedRow: worklist.selectedRow, leaseState, leaseRun, stuckLeases, retryRelease,
        metadataAllowed, assignmentVersion, metadataDone, hasMetadataLease: () => lease?.ctrl.canWrite() === true,
        worklist, refresh, filters, layout, workflow, detailClient, displayed, columns, headerAttrs,
        // The fixed due-date column steps aside when the layout already shows deadline_at.
        // Standort appears only when the loaded response carries a site (Q-41).
        get scopedMetadataColumns() {
            const hasDeadlineColumn = columns().some((col) => col.key === 'deadline_at');
            const hasSite = worklist.rows.value.some(siteName);
            return [...SCOPED_METADATA_COLUMNS, ...RESPONSIBILITY_COLUMNS.filter(({ key }) =>
                !(hasDeadlineColumn && key === 'deadline_at') && (hasSite || key !== 'site'))];
        },
        detailRequest: (id) => id === detailId ? pendingDetail : null,
        refreshIfChanged: () => loadedRevision !== client.dictationChanges ? reload() : null,
        start, dispose, reload, onRefreshKey, assignmentDone, select, open, canOpen, listenOnly, onRowKey,
        openHistory, onHistoryKey, historyVersion, showOpenDenied, rowById,
        goto, pages, hasNext, applyFilter, restoreRows, canActivateRow, checkedIds: () => Object.keys(checked),
        key: rowKey, cell, badge: statusBadge, dictationLabel, entryCount, text: TEXT,
        searchMetadata: (row) => searchMetadata(row, view.search),
        searchMarkStyle: surfaceStyle('warning', () => ({})),
        referenceLabel: (row) => 'Diktat ' + formatDictationReference(rowKey(row)),
        emptyCell: (row, key) => !ROLE_KEYS.includes(key) && key !== 'status' && cell(row, key) === '–',
        nextActor: (row) => nextActorText(row, user.id),
        xmlCellLabel: (row, col) => layout.columnOf(col.key)?.type && cell(row, col.key) === ''
            ? `${col.label}: keine Angabe` : null,
        priorityTone: priorityToneOf,
        pageLabel: () => 'Seite ' + view.page + (pages() === null ? '' : ' von ' + pages()),
        errorStyle: surfaceStyle('error', (s) => ({ border: '1px solid ' + s.border })),
        selectedStyle: surfaceStyle('normal', () => ({ borderLeft: '4px solid var(--border-focus)' })),
        counts, loadFailed, emptyWorklist, chipRows, setChip, isChecked, toggleChecked, allChecked, toggleAll, clearChecked, checkedCount,
        sortChoices: SORT_CHOICES, sortValue, setSort, sortNote, sortMark, shownRows,
        colClass: (key) => layout.columnOf(key)?.type ? 'cl-xml-column' : COL_CLASS[key] || '',
        tableStyle: () => {
            const width = columns().reduce((sum, col) => sum + (layout.columnOf(col.key)?.type ? col.width : 0), 0);
            return width ? { '--worklist-xml-width': `${width}px` } : null;
        },
        // Columns the stylesheet has no width class for (Frist, Übernommen von, ...) keep the layout width.
        colStyle: (col) => {
            if (Object.hasOwn(COL_CLASS, col.key)) return null;
            const width = (Number(col.width) || 140) + 'px';
            return layout.columnOf(col.key)?.type ? { width, minWidth: width } : { width };
        },
        statusTone: (row) => statusTone(row.status),
        prioClass: (row) => ({ high: 'hoch', low: 'niedrig', normal: 'mittel' })[priorityToneOf(row)],
        sourceText: (row) => cellText(row, 'source_kind'),
        updatedLabel: () => {
            const at = refresh.lastUpdate.value;
            return at instanceof Date && !Number.isNaN(at.getTime())
                ? TEXT.updated + ' ' + String(at.getHours()).padStart(2, '0') + ':' + String(at.getMinutes()).padStart(2, '0')
                : refresh.lastUpdateLabel.value;
        },
        pagerInfo: () => 'Seite ' + view.page + (pages() === null ? '' : ' von ' + pages()) + ' · '
            + (view.chip === 'all' ? entryCount(view.total ?? worklist.rows.value.length)
                : chipRows.value.length + ' sichtbar'),
    };
}

function buildParts(V, detailClient) {
    return {
        Assignment: AssignmentPanel,
        Metadata: MetadataEdit,
        Layout: WorklistLayoutControls(V),
        Lease: createLeaseStatusComponent(V),
        Workflow: ClinicWorkflowPanel,
        Protection: { ...DictationProtectionComponent(V), mounted() { this.model.load(); } },
        Acceptance: acceptancePolicyComponent(V, { client: detailClient }),
        History: createHistoryComponent(V),
    };
}

export const WorklistView = {
    name: 'ClinicWorklistView',
    components: { WorklistFiltersPanel },
    emits: ['open', 'show-recordings', 'show-worklist'],
    props: {
        client: { type: Object, required: true },
        currentUser: { type: Object, required: true },
        caseView: { type: String, default: '' },
        worklistUrl: { type: String, default: '' },
        vue: { type: Object, default: null },
        fetchChanges: { type: Function, default: null },
        intervalMs: { type: Number, default: undefined },
        autoStart: { type: Boolean, default: true },
        returnContext: { type: Object, default: null },
        exactTarget: { type: Object, default: null },
    },
    setup(props, ctx) {
        const exact = props.exactTarget;
        const client = props.caseView || exact ? {
            ...props.client,
            get dictationChanges() { return props.client.dictationChanges; },
            async request(path, options) {
                if (!/^\/worklist\/rows(?:\?|$)/.test(path)) return props.client.request(path, options);
                const response = await props.client.request(path, props.caseView ? { ...options, caseView: props.caseView } : options);
                if (!exact) return response;
                // A scoped miss clears the displayed row, including on refresh.
                if (response.status === 404) return { outcome: 'ok', data: { items: [], total: 0 } };
                if (response.outcome !== 'ok') return response;
                const items = response.data.items.filter(row => rowKey(row) === exact.id);
                return { ...response, data: { items, total: items.length } };
            },
        } : props.client;
        const snapshots = new WeakMap();
        let opener = null;
        const c = createWorklistViewController({
            onOpen(payload) {
                if (opener) snapshots.set(payload, snapshotFor(payload, opener));
                ctx?.emit?.('open', payload);
            },
            client,
            exactId: exact?.id,
            currentUser: props.currentUser,
            vue: props.vue || undefined,
            fetchChanges: props.fetchChanges || undefined,
            intervalMs: props.intervalMs,
        });
        const V = c.vue;
        if (!V) throw new Error('Vue is required to mount the worklist view');
        const parts = buildParts(V, c.detailClient);
        const teamNames = V.ref('');
        const showEmptyNotice = V.computed(() => !exact && !props.caseView && c.refresh.hasLoaded.value && !c.loadFailed.value
            && c.emptyWorklist.value);
        V.watch?.(showEmptyNotice,
            async (showTeams, _previous, onCleanup) => {
                teamNames.value = '';
                if (!showTeams) return;
                let active = true;
                onCleanup(() => { active = false; });
                const response = await client.request('/pools').catch(() => null);
                if (!active || response?.outcome !== 'ok' || !Array.isArray(response.data?.staff_pools)) return;
                teamNames.value = response.data.staff_pools
                    .filter((pool) => pool.member_user_ids?.some((id) => String(id) === String(props.currentUser.id)))
                    .map((pool) => pool.name).filter(Boolean).join(', ');
            });
        const root = V.ref(null);
        const tableScroll = V.ref(null);
        const tableView = V.ref(Boolean(props.returnContext?.tableView));
        const dateGroups = V.computed(() => {
            const groups = groupByDay(c.shownRows().map(row => {
                const instant = new Date(row.created_at);
                const day = row.created_at && Number.isFinite(instant.getTime()) ? zurichToday(instant) : null;
                return { day, row };
            }));
            const occurrences = new Map();
            return groups.map((group) => {
                const occurrence = (occurrences.get(group.day) ?? 0) + 1;
                occurrences.set(group.day, occurrence);
                return { ...group, key: group.day + ':' + occurrence };
            });
        });
        const rowTitle = (row) => row.title || dictationLabel({ created_at: row.created_at });
        const resultCount = () => c.view.chip === 'all' ? c.view.total ?? c.counts.value.all : c.chipRows.value.length;
        const resetFilters = () => {
            c.setChip('all');
            c.filters.state.query = '';
            return c.filters.select(null);
        };
        const shellScroll = () => root.value?.closest('[data-clinic-shell-view]');

        const captureList = () => ({
            page: c.view.page, filterId: c.view.filterId, query: c.view.search, chip: c.view.chip, checkedIds: c.checkedIds(),
            tableView: tableView.value,
            scrollTop: shellScroll()?.scrollTop ?? 0,
            scrollLeft: tableScroll.value?.scrollLeft ?? 0,
        });

        function snapshotFor(payload, source) {
            return {
                ...captureList(), dictationId: payload.dictationId, source, previewId: c.previewId.value,
            };
        }

        const captureReturn = (payload) => snapshots.get(payload) ?? null;
        function openFrom(source, row) {
            opener = source;
            try { return c.open(row); } finally { opener = null; }
        }
        const openRow = (row) => openFrom('row', row);
        const openTitle = (row) => openFrom('title', row);
        const openPreview = () => openFrom('preview');
        const onRowKey = (event, row) => c.onRowKey(event, row, openRow);

        const historySummary = V.ref(null);
        if (typeof V.watch === 'function') {
            V.watch(c.historyVersion, () => historySummary.value?.focus(), { flush: 'post' });
        }
        // Ctrl+I also works when the preview is open and focus is on the page body.
        const doc = typeof document !== 'undefined' ? document : null;
        const onDocKey = (event) => {
            if (!root.value?.isConnected) return;
            const active = doc.activeElement;
            if (active && active !== doc.body && !root.value.contains(active)) return;
            c.onHistoryKey(event);
        };
        let active = false;
        let restoring = null;
        const currentReturn = (snapshot) => active && props.returnContext === snapshot && snapshot?.canRestore?.();
        const enabled = (node) => node?.isConnected && !node.matches(':disabled, [aria-disabled="true"]')
            && node.getClientRects().length > 0;

        function restorePosition(snapshot, restoredRows) {
            const section = root.value;
            if (!section?.isConnected) return;
            const scroll = shellScroll();
            if (scroll) scroll.scrollTop = snapshot.scrollTop ?? 0;
            if (tableScroll.value) tableScroll.value.scrollLeft = snapshot.scrollLeft ?? 0;

            const heading = section.querySelector('#cwv-title');
            const focused = doc?.activeElement;
            if (focused && ![doc.body, doc.documentElement, scroll, heading].includes(focused)) return;
            const row = restoredRows && c.canActivateRow(c.rowById(snapshot.dictationId))
                ? Array.from(section.querySelectorAll('[data-row]')).find((node) => node.dataset.id === snapshot.dictationId)
                : null;
            const exact = snapshot.source === 'preview' && row && c.previewId.value === snapshot.dictationId
                ? section.querySelector('[data-testid="open-dictation"]')
                : snapshot.source === 'title' ? row?.querySelector('[data-testid="open-row-title"]')
                    : snapshot.source === 'row' ? row : null;
            const fallback = snapshot.source === 'preview' ? row?.querySelector('[data-testid="preview-row"]') : row;
            const target = [exact, fallback, heading].find(enabled);
            target?.focus({ preventScroll: true });
            if (target === heading) target.scrollIntoView({ block: 'nearest', behavior: 'instant' });
        }

        function restoreReturn() {
            const snapshot = props.returnContext;
            if (!currentReturn(snapshot)) return null;
            if (restoring?.snapshot === snapshot) return restoring.done;
            const attempt = { snapshot, done: null };
            restoring = attempt;
            const canRestore = () => restoring === attempt && currentReturn(snapshot);
            attempt.done = (async () => {
                const response = await (exact ? c.start() : c.restoreRows(snapshot, canRestore));
                await V.nextTick?.();
                if (canRestore() && response) restorePosition(snapshot, response.outcome === 'ok');
                // Input can invalidate a return before initial list loading has started.
                if (active && restoring === attempt) await c.start();
            })();
            return attempt.done;
        }

        function activate() {
            if (!active) doc?.addEventListener('keydown', onDocKey);
            active = true;
        }
        function deactivate() {
            active = false;
            restoring = null;
            doc?.removeEventListener('keydown', onDocKey);
        }
        V.onMounted?.(() => {
            activate();
            if (!props.autoStart) return;
            const returning = restoreReturn();
            if (returning) return returning;
            const started = c.start();
            if (!exact) return started;
            return started.then(async () => {
                await V.nextTick();
                if (!active || !exact.canFocus()) return;
                const row = Array.from(root.value?.querySelectorAll('[data-row]') || [])
                    .find(node => node.dataset.id === exact.id);
                row?.focus();
            });
        });
        V.onActivated?.(() => {
            activate();
            if (props.autoStart) return restoreReturn() ?? c.refreshIfChanged();
        });
        V.onDeactivated?.(deactivate);
        V.onBeforeUnmount?.(() => {
            deactivate();
            c.dispose();
        });
        function rowContext(id) {
            const row = c.rowById(id);
            if (!row) return null;
            const visible = c.columns().map((col) => col.key);
            const context = V.reactive({
                dictator: visible.includes('dictated_by') && row.dictated_by ? cellText(row, 'dictated_by') : null,
                pool: visible.includes('staff_pools') ? cellText(row, 'staff_pools') : null,
            });
            // An unavailable detail cannot confirm this row's current staff assignment.
            c.detailRequest(id)?.then(result => {
                if (result?.status >= 500 || result?.outcome === 'permission') {
                    context.dictator = 'Nicht verfügbar';
                    context.pool = 'Nicht verfügbar';
                }
            });
            return context;
        }
        return { c, parts, rowContext, showOpenDenied: c.showOpenDenied, root, historySummary, showEmptyNotice, teamNames,
            tableScroll, tableView, dateGroups, formatTime, rowTitle, resultCount, resetFilters,
            captureList, captureReturn, openRow, openTitle, openPreview, onRowKey };
    },
    template: `
<section ref="root" class="v8-page clinic-list-page clinic-worklist-view" data-testid="clinic-worklist-view" aria-labelledby="cwv-title"
         @keydown.f5.exact.capture="c.onRefreshKey" @keydown="c.onHistoryKey($event)">
  <div class="page-head">
    <div>
      <div class="hline">
        <h1 id="cwv-title" tabindex="-1">{{ caseView ? 'Diktate zum Fall' : c.text.title }}</h1>
        <span v-if="c.refresh.hasLoaded.value" role="status" class="count-pill" data-testid="result-count"
              :aria-label="c.entryCount(resultCount())">{{ resultCount() }}</span>
      </div>
      <a v-if="caseView" class="subtitle underline" :href="worklistUrl">Alle Diktate</a>
      <p v-else-if="exactTarget" class="subtitle">Ausgewähltes Diktat</p>
    </div>
    <div v-if="exactTarget" class="page-actions">
      <button type="button" class="btn btn--quiet cl-load-action" @click="$emit('show-recordings')"><i data-clinic-icon="back" aria-hidden="true"></i> Zurück zu Aufnahmen</button>
      <button type="button" class="btn btn--quiet cl-load-action" @click="$emit('show-worklist')">Alle Einträge anzeigen</button>
    </div>
    <a v-else-if="!caseView && currentUser.role !== 'typist'" href="/#/neu" data-testid="start-recording" class="button" :class="{ primary: !c.loadFailed.value && !c.previewId.value }">
      <i data-clinic-icon="new-recording" aria-hidden="true"></i> Neue Aufnahme
    </a>
  </div>
  <div v-if="c.loadFailed.value" class="note burgundy cl-load-error" data-testid="load-error">
    <span role="alert">{{ c.text.loadFailed }}</span>
    <button type="button" class="btn primary cl-load-action" @click="c.reload()">{{ c.text.retry }}</button>
  </div>
  <div v-if="c.worklist.isPermissionLost.value" role="alert" class="note burgundy cl-permission-note" data-testid="permission-loss-state">
    {{ c.worklist.errorMessage.value || c.text.denied }}
  </div>
  <template v-else>
    <div v-if="c.view.assignmentNotice && !c.previewId.value">
      <p role="status" aria-live="polite">{{ c.view.assignmentNotice }}</p>
      <a v-if="c.view.assignmentTarget" class="secondary clinic-assignment-followup" :href="c.view.assignmentTarget">Diktatdetails öffnen</a>
    </div>
    <p v-if="c.view.metadataNotice && !c.previewId.value" role="status">{{ c.view.metadataNotice }}</p>
    <p v-if="c.view.openNotice" class="note" role="alert" data-testid="open-error">{{ c.view.openNotice }}</p>
    <div v-for="s in c.stuckLeases.value" :key="s.id" class="note burgundy cl-load-error" data-testid="release-failed">
      <span role="alert">{{ c.text.releaseFailed }} {{ s.label }}</span>
      <button type="button" class="btn cl-load-action" :disabled="s.busy" @click="c.retryRelease(s.id)">{{ c.text.releaseRetry }}</button>
    </div>
    <section :aria-label="c.text.title">
      <WorklistFiltersPanel v-if="!exactTarget" :controller="c.filters" :auto-load="!returnContext">
        <template #status>
          <label><span>Status</span>
            <select class="record-select" data-testid="worklist-status-filter" :value="c.view.chip" @change="c.setChip($event.target.value)">
              <option value="all">Alle Status</option>
              <option value="open">{{ c.text.kpiOpen }}</option>
              <option value="working">{{ c.text.kpiWorking }}</option>
              <option value="done">{{ c.text.kpiDone }}</option>
            </select>
          </label>
        </template>
      </WorklistFiltersPanel>
      <div class="record-list-actions">
        <div class="record-filter-actions" v-if="!exactTarget">
          <button v-if="c.view.filterId || c.view.search || c.view.chip !== 'all'" type="button" class="record-list-link"
                  @click="resetFilters">Filter zurücksetzen</button>
          <button type="button" class="record-list-link" :aria-pressed="tableView"
                  data-testid="worklist-table-toggle" @click="tableView = !tableView">Tabellenansicht</button>
          <component v-if="tableView" :is="parts.Layout" :layout="c.layout" />
        </div>
        <label v-if="!exactTarget" class="record-sort">
          <i data-clinic-icon="sort" aria-hidden="true"></i>
          <span class="cl-sr-only">{{ c.text.sortLabel }}</span>
          <select data-testid="worklist-sort" :disabled="!c.layout.state.canEdit || c.layout.busy()"
                  :value="c.sortValue()" @change="c.setSort($event.target.value)">
            <option v-for="o in c.sortChoices" :key="o.value" :value="o.value">{{ o.label }}</option>
            <option v-if="!c.sortChoices.some((o) => o.value === c.sortValue())" :value="c.sortValue()">{{ c.sortNote() }}</option>
          </select>
        </label>
        <span v-if="c.refresh.hasLoaded.value" role="status" aria-live="polite" class="cl-sr-only" data-testid="last-update">{{ c.updatedLabel() }}</span>
        <button v-if="!c.loadFailed.value" type="button" class="record-refresh" data-testid="refresh-button" aria-keyshortcuts="F5"
                :aria-label="c.text.refresh" :title="c.text.refresh" :disabled="c.refresh.isRefreshing.value" @click="c.reload()">
          <i data-clinic-icon="reload" aria-hidden="true"></i>
        </button>
      </div>
      <p class="sr-only cl-sr-only" id="cwv-keys">{{ c.text.keys }}</p>
      <div class="cl-body" :class="c.previewId.value ? 'lg:grid-cols-2' : ''" style="display: block">
        <div class="listbody" :class="c.previewId.value ? 'has-detail' : ''">
          <div ref="tableScroll" class="table-container">
            <div v-if="!tableView && c.refresh.hasLoaded.value" class="record-column-head record-row-grid" aria-hidden="true">
              <span class="record-time">Zeit</span><span class="record-text">Aufnahme</span>
              <span class="record-author">Diktiert von</span><span class="record-team">Sekretariat</span>
              <span class="record-workflow">Status</span><span class="record-duration">Dauer</span>
            </div>
            <div v-if="showEmptyNotice" class="record-empty" data-testid="empty-state">
              <i class="record-empty-icon" data-clinic-icon="empty" aria-hidden="true"></i>
              <div role="status">
                <h2>{{ teamNames ? c.text.emptyInTeams : c.text.empty }}</h2>
                <p v-if="teamNames">{{ teamNames }}</p>
              </div>
              <a href="/#/aufnahmen" class="cl-load-action" :class="'btn btn--quiet'">{{ c.text.recordings }}</a>
            </div>
            <div v-else-if="!c.refresh.hasLoaded.value && !c.loadFailed.value" class="record-empty" data-layout="cl-state" role="status" aria-live="polite" data-testid="loading-state">
              <div class="empty-icon" aria-hidden="true"><svg class="cl-spin" width="24" height="24" data-clinic-icon="loading" aria-hidden="true" focusable="false"></svg></div>
              <h2>{{ c.text.loading }}</h2>
            </div>
            <div v-else-if="c.refresh.hasLoaded.value && !c.chipRows.value.length && !c.loadFailed.value" class="record-empty" data-layout="cl-state" data-testid="empty-state">
              <div class="empty-icon" aria-hidden="true"><svg width="26" height="26" data-clinic-icon="empty" aria-hidden="true" focusable="false"></svg></div>
              <h2 v-if="exactTarget" role="status">Dieses Diktat ist in Ihrer Arbeitsliste nicht verfügbar.</h2>
              <h2 v-else>{{ c.view.filterId || c.view.search || c.worklist.rows.value.length ? c.text.noMatch : c.text.empty }}</h2>
              <button v-if="!exactTarget && (c.view.filterId || c.view.search || c.view.chip !== 'all')" type="button"
                      class="button" @click="resetFilters">Filter zurücksetzen</button>
            </div>
            <div v-else-if="c.chipRows.value.length && !tableView" class="record-timeline" data-testid="worklist-timeline">
              <section v-for="(g, index) in dateGroups" :key="g.key" class="date-group" :aria-labelledby="'cwv-day-' + index">
                <div class="date-heading">
                  <h2 :id="'cwv-day-' + index">{{ g.title }}</h2>
                  <span v-if="g.caption" class="date-caption">{{ g.caption }}</span>
                  <span class="group-count">{{ g.countText }}</span>
                </div>
                <div class="record-group-list">
                  <button v-for="{ row } in g.rows" :key="c.key(row)" type="button" class="recording-row record-row-grid"
                          data-row :data-id="c.key(row)" aria-describedby="cwv-keys"
                          @click="openRow(row)" @keydown="onRowKey($event, row)">
                    <time class="record-time" :datetime="row.created_at || null"><span class="cl-sr-only">Zeit: </span>{{ formatTime(row.created_at) }}</time>
                    <span class="record-text">
                      <span class="record-title">{{ rowTitle(row) }}</span>
                      <span class="record-subtitle">
                        <span class="record-processing" :class="{ 'is-active': ['PENDING', 'RUNNING'].includes(row.asr_state) }"
                              :role="['PENDING', 'RUNNING'].includes(row.asr_state) ? 'status' : null"
                              :aria-live="['PENDING', 'RUNNING'].includes(row.asr_state) ? 'polite' : null">
                          <i :class="{ 'cl-spin': ['PENDING', 'RUNNING'].includes(row.asr_state) }"
                             :data-clinic-icon="row.asr_state === 'SUCCEEDED' ? 'source-text' : row.asr_state === 'FAILED' ? 'error' : ['PENDING', 'RUNNING'].includes(row.asr_state) ? 'loading' : 'no-text'"
                             aria-hidden="true"></i>
                          <span class="cl-sr-only">Spracherkennung: </span>
                          {{ row.asr_state === 'SUCCEEDED' ? 'Text erstellt' : c.badge(row).processing || 'Noch kein Text' }}
                        </span>
                        <span class="record-tablet-team"><span class="cl-sr-only">Sekretariat: </span>{{ c.cell(row, 'staff_pools') }}</span>
                      </span>
                    </span>
                    <span class="record-author" data-cell="author"><span class="cl-sr-only">Diktiert von: </span>{{ c.cell(row, 'dictated_by') }}</span>
                    <span class="record-team" data-cell="pool"><span class="cl-sr-only">Sekretariat: </span>{{ c.cell(row, 'staff_pools') }}</span>
                    <span class="record-workflow">
                      <span class="status record-status" :class="c.statusTone(row)">
                        <i :data-clinic-icon="c.statusTone(row) === 'erledigt' ? 'completed' : 'pending'" aria-hidden="true"></i>
                        {{ c.badge(row).workflow }}
                      </span>
                    </span>
                    <span class="record-duration"><span class="cl-sr-only">Dauer: </span>{{ c.cell(row, 'duration_seconds') }}</span>
                  </button>
                </div>
              </section>
            </div>
            <table v-else-if="c.chipRows.value.length" class="worktable" data-layout="cl-table" role="grid" aria-label="Arbeitsliste" aria-describedby="cwv-keys" :style="c.tableStyle()">
              <thead>
                <tr>
                  <th class="check"><label><input type="checkbox" :checked="c.allChecked()" :aria-label="c.text.selectAll" @change="c.toggleAll()"></label></th>
                  <th class="titlecol" scope="col">{{ c.text.dictation }}</th>
                  <th v-for="col in c.scopedMetadataColumns" :key="col.key" scope="col" class="cl-scoped-metadata">{{ col.label }}</th>
                  <th v-for="col in c.columns()" :key="col.key" scope="col" v-bind="c.headerAttrs(col.key)"
                      :class="c.colClass(col.key)" :style="c.colStyle(col)"
                      @keydown="c.layout.onKeydown(col.key, $event)" @click="c.layout.cycleSort(col.key)">{{ col.label }} <i :data-clinic-icon="c.sortMark(col.key)" aria-hidden="true"></i></th>
                </tr>
              </thead>
              <tbody>
                <template v-for="item in c.displayed.value" :key="item.key">
                  <tr v-if="item.kind === 'group'" class="group-row">
                    <th scope="rowgroup" :colspan="c.columns().length + c.scopedMetadataColumns.length + 2"
                        :style="{ paddingLeft: (0.75 + item.depth) + 'rem' }">{{ item.label }}</th>
                  </tr>
                  <tr v-else tabindex="0" :class="c.previewId.value === c.key(item.row) ? 'selected' : ''" data-row :data-id="c.key(item.row)"
                      :aria-selected="c.previewId.value === c.key(item.row) ? 'true' : 'false'"
                      @click="openRow(item.row)" @keydown.self="onRowKey($event, item.row)">
                    <td class="check" @click.stop><label><input type="checkbox" class="rowcheck" :checked="c.isChecked(item.row)" :aria-label="c.text.selectRow + ': ' + c.dictationLabel(item.row)" @change="c.toggleChecked(item.row)" @keydown.stop></label></td>
                    <td>
                      <div class="titlecell">
                        <span class="mini-rec" aria-hidden="true">
                          <svg v-if="item.row.source_kind === 'manual_file' || item.row.source_kind === 'document'" width="17" height="17" data-clinic-icon="document" aria-hidden="true" focusable="false"></svg>
                          <svg v-else width="17" height="17" data-clinic-icon="microphone" aria-hidden="true" focusable="false"></svg>
                        </span>
                        <div class="titletext">
                          <button type="button" class="cl-open-title" data-testid="open-row-title" :aria-label="c.dictationLabel(item.row) + ' öffnen'"
                                  @click.stop="openTitle(item.row)"><strong>{{ c.dictationLabel(item.row) }}</strong></button>
                          <small class="cl-row-reference">{{ c.referenceLabel(item.row) }}</small>
                          <small v-for="field in c.searchMetadata(item.row)" :key="field.key" class="cl-search-metadata" :data-search-field="field.key">
                            {{ field.label }}: <template v-for="(part, index) in field.segments" :key="index"><mark v-if="part.match" :style="c.searchMarkStyle">{{ part.text }}</mark><template v-else>{{ part.text }}</template></template>
                          </small>
                          <span v-if="c.badge(item.row).processing" class="cl-processing"
                                :class="{ 'is-active': ['PENDING', 'RUNNING'].includes(item.row.asr_state) }"
                                :role="['PENDING', 'RUNNING'].includes(item.row.asr_state) ? 'status' : null"
                                :aria-live="['PENDING', 'RUNNING'].includes(item.row.asr_state) ? 'polite' : null">
                            <i v-if="['PENDING', 'RUNNING'].includes(item.row.asr_state)" class="cl-spin"
                               data-clinic-icon="loading" aria-hidden="true"></i>
                            Spracherkennung: {{ c.badge(item.row).processing }}
                          </span>
                        </div>
                        <div class="cl-row-actions">
                          <button type="button" class="cl-preview" data-testid="preview-row" :aria-label="'Vorschau: ' + c.dictationLabel(item.row)"
                                  :aria-expanded="c.previewId.value === c.key(item.row)" @click.stop="c.select(item.row)">Vorschau</button>
                          <details v-if="c.key(item.row)" class="cl-id-disclosure" @click.stop @keydown.stop
                                   @keydown.esc.prevent="$event.currentTarget.open = false; $event.currentTarget.querySelector('summary').focus()">
                            <summary :aria-label="'Kennung anzeigen: ' + c.referenceLabel(item.row)">Kennung</summary>
                            <label class="cl-id-value">Vollständige Diktatkennung
                              <textarea readonly rows="2" :value="c.key(item.row)" @focus="$event.target.select()" aria-label="Vollständige Diktatkennung"></textarea>
                              <span>Zum Kopieren markieren.</span>
                            </label>
                          </details>
                        </div>
                      </div>
                    </td>
                    <td v-for="col in c.scopedMetadataColumns" :key="col.key" :data-label="col.label" class="cl-scoped-metadata"
                        :class="!col.text && c.emptyCell(item.row, col.key) ? 'cl-empty' : ''">{{ col.text ? col.text(item.row) : c.cell(item.row, col.key) }}</td>
                    <td v-for="col in c.columns()" :key="col.key" :data-label="col.label"
                        :aria-label="c.xmlCellLabel(item.row, col)"
                        :class="[{ 'cl-empty': c.emptyCell(item.row, col.key) }, c.layout.columnOf(col.key)?.type ? 'cl-xml-column' : '']">
                      <div v-if="col.key === 'status'">
                        <span class="status cl-workflow-status" data-layout="pill-status" :class="c.statusTone(item.row)"><span class="cl-sr-only">Arbeitsstand: </span>{{ c.badge(item.row).workflow }}</span>
                        <small v-if="c.nextActor(item.row)" class="cl-next-actor" data-testid="next-actor">{{ c.nextActor(item.row) }}</small>
                      </div>
                      <span v-else-if="col.key === 'priority'" class="prio" :class="c.prioClass(item.row)" :title="c.cell(item.row, col.key)"><span>{{ c.cell(item.row, col.key) }}</span></span>
                      <span v-else-if="col.key === 'staff_pools'" class="pool-pill" :title="c.cell(item.row, col.key)">{{ c.cell(item.row, col.key) }}</span>
                      <span v-else-if="col.key === 'dictated_by'" class="entity-name" :title="c.cell(item.row, col.key)">{{ c.cell(item.row, col.key) }}</span>
                      <template v-else>{{ c.cell(item.row, col.key) }}</template>
                    </td>
                  </tr>
                </template>
              </tbody>
            </table>
          </div>
          <aside v-if="c.previewId.value" class="detail" aria-labelledby="cwv-detail-title" data-testid="detail-panel"
                 @keydown.esc="c.select(null)">
            <div :key="c.previewId.value">
              <div class="detailhead">
                <div><strong id="cwv-detail-title">{{ c.dictationLabel(c.selectedRow.value) }}</strong><small>{{ c.text.detailInfo }}</small></div>
                <button type="button" class="icon-button closebtn" data-testid="close-detail" :aria-label="c.text.close" :title="c.text.close"
                        @click="c.select(null)"><svg class="ui-icon" data-clinic-icon="close" aria-hidden="true" focusable="false"></svg></button>
              </div>
              <div class="detailcontent">
                <div class="detailbadges" v-if="c.selectedRow.value">
                  <span class="status" :class="c.statusTone(c.selectedRow.value)">{{ c.badge(c.selectedRow.value).label }}</span>
                  <span class="prio" :class="c.prioClass(c.selectedRow.value)">{{ c.cell(c.selectedRow.value, 'priority') }}</span>
                </div>
                <div class="detail-info" v-if="c.selectedRow.value">
                  <div class="detail-line"><span>Diktiert von</span><span>{{ c.cell(c.selectedRow.value, 'dictated_by') }}</span></div>
                  <div class="detail-line"><span>Sekretariat</span><span>{{ c.cell(c.selectedRow.value, 'staff_pools') }}</span></div>
                  <div class="detail-line"><span>Übernommen von</span><span>{{ c.cell(c.selectedRow.value, 'lease_holder') }}</span></div>
                  <div class="detail-line"><span>Quelle</span><span>{{ c.cell(c.selectedRow.value, 'source_kind') }}</span></div>
                  <div class="detail-line"><span>Dauer</span><span>{{ c.cell(c.selectedRow.value, 'duration_seconds') }}</span></div>
                  <div class="detail-line"><span>Erstellt</span><span>{{ c.cell(c.selectedRow.value, 'created_at') }}</span></div>
                </div>
                <div class="v8-hosted cl-detail-actions">
                  <div class="detail-bottom">
                    <button type="button" :class="c.loadFailed.value ? 'secondary' : 'primary'" data-testid="open-dictation"
                            :disabled="!c.canOpen.value" @click="openPreview()">{{ c.listenOnly.value ? 'Anhören' : c.text.open }}</button>
                  </div>
                  <component :is="parts.Lease" v-if="c.leaseState.value" :state="c.leaseState.value" :run="c.leaseRun" />
                  <component :is="parts.Workflow" :wf="c.workflow" />
                  <component :is="parts.Metadata" :client="c.detailClient" :vue="c.vue" :dictation-id="c.previewId.value"
                    :allowed="c.metadataAllowed.value" :has-lease="c.hasMetadataLease" @saved="c.metadataDone" />
                  <component :is="parts.Assignment" :key="c.assignmentVersion.value" :client="c.detailClient" :vue="c.vue" :current-user="currentUser"
                    :dictation-id="c.previewId.value" :label="c.dictationLabel(c.selectedRow.value)"
                    :author="c.cell(c.selectedRow.value, 'dictated_by')" :assignee="c.selectedRow.value.assignee?.display_name"
                    @assigned="c.assignmentDone" />
                </div>
                <details class="cl-detail-section" :open="c.panels.protection" @toggle="c.panels.protection = $event.target.open">
                  <summary>{{ c.text.protection }}</summary>
                  <component :is="parts.Protection" v-if="c.panels.protection" :client="c.detailClient" :dictation-id="c.previewId.value" />
                </details>
                <details class="cl-detail-section" :open="c.panels.acceptance" @toggle="c.panels.acceptance = $event.target.open">
                  <summary>{{ c.text.acceptance }}</summary>
                  <component :is="parts.Acceptance" v-if="c.panels.acceptance" :dictation-id="c.previewId.value" />
                </details>
                <details class="cl-detail-section" :open="c.panels.history" data-testid="history-panel" @toggle="c.panels.history = $event.target.open">
                  <summary ref="historySummary" aria-keyshortcuts="Control+I Meta+I">{{ c.text.history }}</summary>
                  <component :is="parts.History" v-if="c.panels.history" :key="c.historyVersion.value"
                    :client="c.detailClient" :dictation-id="c.previewId.value" />
                </details>
              </div>
            </div>
          </aside>
        </div>
      </div>
      <div v-if="tableView && c.checkedCount()" class="quick-actions show" data-testid="bulk-bar">
        <strong>{{ c.checkedCount() }} {{ c.text.selected }}</strong>
        <button type="button" class="secondary" @click="c.clearChecked()">{{ c.text.clearSelection }}</button>
      </div>
      <nav v-if="!exactTarget && c.refresh.hasLoaded.value" class="tablefooter" data-layout="cl-pager" aria-label="Seiten">
        <span aria-live="polite">{{ c.pagerInfo() }}</span>
        <div class="pagination">
          <button type="button" class="icon-button page-icon" :aria-label="c.text.prev" :title="c.text.prev" :disabled="c.view.page <= 1" @click="c.goto(c.view.page - 1)"><svg class="ui-icon" data-clinic-icon="previous" aria-hidden="true" focusable="false"></svg></button>
          <button type="button" class="icon-button page-icon" :aria-label="c.text.next" :title="c.text.next" :disabled="!c.hasNext()" @click="c.goto(c.view.page + 1)"><svg class="ui-icon" data-clinic-icon="next" aria-hidden="true" focusable="false"></svg></button>
        </div>
      </nav>
    </section>
  </template>
</section>`,
};

export function registerWorklistView(app) {
    app.component('clinic-worklist-view', WorklistView);
    return app;
}
