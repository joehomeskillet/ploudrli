/**
 * Composed clinic output view (V8 P16 Ausgabe: PAR-EXP-001, PAR-EXP-002, PAR-EXP-004, PAR-CFG-002, PAR-EXP-005).
 *
 * Lists the output targets of one dictation, requests the export of the
 * released transcript revision and shows the result per target. Clipboard
 * copy is the existing clipboard-ui module; nothing of it is re-implemented.
 * The view only offers file exports and clipboard copy. Beside the copy
 * buttons it tells the user to click in the open document and press Ctrl+V.
 * That sentence does not insert into Word or Writer and is not a success state.
 *
 * Contract (package v8-14, P-063, P-071, P-190, src/clinic/routes_output.py, src/clinic/routes_templates.py):
 *   GET  /dictations/{id}/output-targets?file_formats=all  -> { released_revision_id, targets: [{ id, channel, available, reason, status?, job_id? }] }
 *        An available clipboard target includes revision_id, binding and an optional working-copy label.
 *   GET  /templates                                        -> { items: [{ id, name, scope, version, mime_type, content_sha256 }] }
 *   GET  /templates/{template_id}                          -> { id, ..., insertion_mark }
 *   POST /dictations/{id}/exports         body { revision_id, format, template and file options? }, Idempotency-Key -> job
 *   GET  /dictations/{id}/exports/{job}   -> job
 *   GET  /dictations/{id}/exports/{job}/download  -> file attachment
 * Only the released revision is offered for file export. A browser retry after an
 * unknown result replays the same body and Idempotency-Key. Server placement
 * is blocked for that revision and format until the user can check the target.
 * A disabled KIS adapter (target unavailable, or 503) is shown
 * as "nicht verfügbar", never as success. A file job status "ready" means the
 * file was rendered, not saved. 422 template mark errors are reported on the
 * target as a German alert banner without claiming success.
 * The view shows ids only: no personal data of the case. Nothing is written to
 * browser storage. Colours come from tokens.js, requests from api-client.js.
 *
 * Exports:
 *   OutputView  Vue options; props client, dictationId, vue?; emits nothing.
 *   registerOutputView(app)  app.component('clinic-output-view', ...).
 *   createOutputViewController(options)  the controller behind the view.
 */

import { createClinicApiClient } from './api-client.js';
import { surfaceFor } from './tokens.js';
import { V8_PAGE } from './compose-import.js';
import { ClipboardCopy, createClipboardCopy } from './clipboard-ui.js';

export const COMPOSE_OUTPUT_VERSION = 1;

export const TEXT = Object.freeze({
    title: 'Ausgabe',
    eyebrow: 'Diktat',
    subline: 'Text kopieren oder Dateiformat und Ablageort für die freigegebene Version wählen.',
    sublineFiles: 'Dateiformat und Ablageort für die freigegebene Version wählen.',
    colTarget: 'Dateiformat',
    colStatus: 'Status',
    colAction: 'Aktion',
    workingCopy: 'Arbeitskopie',
    withoutRelease: 'Ohne Freigabe',
    workingCopyHint: 'Kopieren gibt den Text nicht frei.',
    releasedCopy: 'Freigegebene Version',
    wordHint: 'Für Word: Mit Formatierung kopieren.',
    pasteHint: 'Danach im geöffneten Dokument an die gewünschte Stelle klicken und Strg+V drücken.',
    saveEachFile: 'Jetzt jede Datei speichern.',
    loading: 'Laden …',
    loadFailed: 'Die Ausgabeziele konnten nicht geladen werden.',
    reload: 'Erneut laden',
    revision: 'Ausgegebene Version',
    revisionReleased: 'Ausgegeben wird die freigegebene Version.',
    technical: 'Technische Angaben',
    sublineForbidden: 'Dieses Diktat können Sie hier nicht ausgeben.',
    whoExports: 'Die Ausgabe macht das Sekretariat.',
    notReleased: 'Den vorhandenen Arbeitsstand können Sie in den Diktatdetails als Textdatei herunterladen, offizielle Ausgabedateien erst nach der Freigabe unter «Prüfen und Freigeben».',
    targets: 'Ausgabeziele',
    empty: 'Keine Ausgabeziele verfügbar.',
    export: 'Ausgabe starten',
    prepare: 'Datei vorbereiten',
    prepared: 'Datei vorbereitet',
    save: 'Ablegen',
    nameMode: 'Datei benennen',
    filename: 'Dateiname ohne Endung',
    patternHint: '%A steht für den Autor, %T für den Titel.',
    destination: 'Wohin soll die Datei?',
    browser: 'Browser-Download',
    named: 'Name eingeben',
    pattern: 'Muster verwenden',
    collisionPolicy: 'Wenn der Name schon vergeben ist',
    catalogFailed: 'Die Ablageziele sind nicht verfügbar. Sie können die Datei herunterladen.',
    placementUnknown: 'Die Ablage ist nicht bestätigt. Prüfen Sie das Ziel, bevor Sie die Datei erneut ablegen.',
    download: 'Herunterladen',
    exportSelected: 'Ausgewählte ausgeben',
    saveDefaults: 'Standardziele speichern',
    savingDefaults: 'Standardziele werden gespeichert …',
    savedDefaults: 'Standardziele gespeichert.',
    defaultsLoadFailed: 'Die Standardziele konnten nicht geladen werden. Bitte laden Sie die Seite neu.',
    defaultsSaveFailed: 'Die Standardziele konnten nicht gespeichert werden.',
    defaultsChanged: 'Die Standardziele wurden bereits geändert. Bitte laden Sie die Seite neu.',
    kisUnavailable: 'Ausgabe ans KIS nicht verfügbar.',
    downloadLabel: 'Herunterladen',
    downloadStarted: 'Download gestartet',
    downloadUnconfirmed: 'Download gestartet — der Browser bestätigt das Speichern nicht',
    downloadHint: 'Ob die Datei auf diesem Gerät gespeichert wurde, bestätigt der Browser nicht.',
    saveOnDevice: 'Auf dem Gerät speichern',
    savingOnDevice: 'Wird gespeichert …',
    savedOnDevice: 'Auf dem Gerät gespeichert',
    saveCancelled: 'Speichern abgebrochen.',
    saveCollision: 'Dieser Dateiname ist bereits vergeben. Wählen Sie einen anderen Namen.',
    savePermission: 'An diesem Ort darf die Datei nicht gespeichert werden. Wählen Sie einen anderen Ordner.',
    saveFailed: 'Die Datei konnte nicht gespeichert werden. Bitte versuchen Sie es erneut.',
    status: 'Status prüfen',
    unavailable: 'nicht verfügbar',
    clipboard: 'Zwischenablage',
    offline: 'Die Verbindung ist fehlgeschlagen. Das Ergebnis ist unbekannt; ein erneuter Klick sendet dieselbe Anfrage.',
    template: 'Vorlage',
    noTemplate: 'Ohne Vorlage',
    textMode: 'Ausgabemodus',
    modeFormatted: 'Mit Formatierung',
    modePlain: 'Nur Text',
    modePlainHint: 'Fügt den Diktattext ohne seine Formatierung ein.',
    modeFormattedDocxHint: 'Übernimmt Fett, Kursiv und Unterstreichungen aus der freigegebenen Version. Überschriften und Listen werden zu normalen Absätzen.',
    modeFormattedOdtHint: 'Übernimmt nur Fett, Kursiv, Unterstreichungen, Überschriften und Aufzählungen aus der freigegebenen Version.',
    markLabel: 'Textstelle in der Vorlage',
    markAutoHint: 'wird automatisch mit dem Diktattext ersetzt',
    noMarkHint: 'Hinweis: In dieser Vorlage ist keine Textstelle für das Diktat hinterlegt.',
    loadingDetails: 'Vorlagendetails werden geladen …',
    templatesUnavailable: 'Vorlagen konnten nicht geladen werden. Ausgabe ohne Vorlage weiterhin möglich.',
    previousDownload: 'Vorherige Datei öffnen (Stand davor)',
    reconcileFirst: 'Eine frühere Ausgabe ist noch nicht abgeschlossen. Bitte prüfen Sie diese zuerst. Danach können Sie die Datei erzeugen.',
    downloadOriginal: 'Originalaufnahme herunterladen',
    originalReady: 'Die Originalaufnahme wurde als Datei bereitgestellt.',
    originalFailed: 'Die Originalaufnahme konnte nicht heruntergeladen werden.',
    originalHint: 'Erfordert das Recht «Originalaudio exportieren». Kein Mailentwurf.',
});

export const TARGET_LABELS = Object.freeze({
    txt: 'Textdatei (TXT)',
    docx: 'Word-Dokument (DOCX)',
    rtf: 'Rich-Text-Dokument (RTF)',
    odt: 'OpenDocument-Text (ODT)',
    mht: 'OneNote (.mht)',
    kis: 'KIS',
    clipboard: 'Zwischenablage',
    original: 'Originalaufnahme',
});

export const TARGET_ICONS = Object.freeze({
    txt: 'document',
    docx: 'word-file',
    rtf: 'document',
    odt: 'document',
    mht: 'onenote',
});

export const TARGET_HINTS = Object.freeze({
    mht: 'In OneNote: Einfügen › Dateiausdruck',
});

export const TEMPLATE_MIMES = Object.freeze({
    docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    odt: 'application/vnd.oasis.opendocument.text',
});

export const REASONS = Object.freeze({
    not_released: 'Keine freigegebene Version.',
    forbidden: 'Keine Berechtigung für diese Ausgabe.',
    profile: 'Auf diesem Gerät ist die Ausgabe nicht erlaubt.',
    kis_unavailable: 'nicht verfügbar',
});

export const JOB_STATUS = Object.freeze({
    ready: { label: 'Datei erzeugt', surface: 'success' },
    failed: { label: 'Datei konnte nicht erzeugt werden.', surface: 'error' },
    stale: { label: 'Datei bitte neu erzeugen.', surface: 'warning' },
    delivered: { label: 'Zugestellt', surface: 'success' },
    pending: { label: 'In Bearbeitung', surface: 'processing' },
    unknown: { label: 'Unbekannt: Bitte Status abgleichen, nicht erneut senden.', surface: 'warning' },
    rejected: { label: 'Abgelehnt', surface: 'error' },
});

const FAILURES = Object.freeze({
    permission: { label: 'Keine Berechtigung für diese Ausgabe.', surface: 'error' },
    conflict: { label: 'Die Version ist veraltet. Bitte neu laden.', surface: 'warning' },
    validation: { label: 'Die Ausgabe wurde abgelehnt.', surface: 'error' },
    network: { label: TEXT.offline, surface: 'warning' },
    UNKNOWN: { label: 'Das Ergebnis ist unbekannt.', surface: 'warning' },
});

const TEMPLATE_ERRORS = Object.freeze({
    mark: 'Die Vorlage legt nicht eindeutig fest, wo der Diktattext eingefügt wird. Ihr freigegebener Text bleibt unverändert erhalten. Bitte eine andere Vorlage oder «Ohne Vorlage» wählen.',
    macro: 'Die Vorlage enthält ein nicht erlaubtes Makro und kann nicht verwendet werden. Ihr freigegebener Text bleibt unverändert erhalten.',
    mismatch: 'Die gewählte Vorlage passt nicht zu diesem Dateiformat.',
    notFound: 'Die gewählte Vorlage ist nicht mehr verfügbar. Bitte neu laden oder eine andere Vorlage wählen.',
    refused: 'Die Ausgabe mit dieser Vorlage ist fehlgeschlagen. Ihr freigegebener Text bleibt erhalten. Versuchen Sie es mit «Nur Text» oder wählen Sie «Ohne Vorlage».',
});

const LOCAL_CSS_ID = 'clinic-v8-output-local';
const LOCAL_CSS = `
.v8-ui .clinic-output-view :is(select,button,.button,input[type="checkbox"]){min-height:48px}
.v8-ui .clinic-output-view :is(button,.button){max-width:100%;white-space:normal;overflow-wrap:anywhere;line-height:1.25}
.v8-ui .clinic-output-view [data-target] strong{line-height:1.25}
.v8-ui .clinic-output-view [data-testid=unavailable]{white-space:normal}
.v8-ui .clinic-output-view .out-paste-hint{margin:var(--sp-2) 0 0;max-width:65ch;overflow-wrap:anywhere;font-size:var(--ui-font-body);font-weight:400}
.v8-ui .clinic-output-view .out-template-fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,9rem),1fr));gap:8px;margin-top:8px;min-width:0}
.v8-ui .clinic-output-view .out-template-fields .field{margin:0;min-width:0}
.v8-ui .clinic-output-view .out-template-fields select{padding-inline:.5rem 1.5rem;background-size:1rem 1rem;text-overflow:ellipsis}
.v8-ui .clinic-output-view .table-wrap{max-width:100%}
.v8-ui .clinic-output-view .out-alert{margin-top:8px}
@media(min-width:761px){.v8-ui .clinic-output-view td:last-child .actions{min-width:8.75rem}}
@media(max-width:760px){
    .v8-ui .clinic-output-view .table-wrap{overflow:visible}
    .v8-ui .clinic-output-view :is(table,tbody,td){display:block}
    .v8-ui .clinic-output-view thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
    .v8-ui .clinic-output-view tbody tr{display:grid;gap:var(--sp-2);padding:var(--sp-3)}
    .v8-ui .clinic-output-view tbody tr+tr{border-top:1px solid var(--line)}
    .v8-ui .clinic-output-view td{min-width:0;padding:0;border:0}
    .v8-ui .clinic-output-view td:empty{display:none}
    .v8-ui .clinic-output-view .out-template-fields{min-width:0;grid-template-columns:minmax(0,1fr)}
    .v8-ui .clinic-output-view select{max-width:100%}
}
`;

function ensureLocalCss() {
    if (typeof document === 'undefined' || !document.head || document.getElementById(LOCAL_CSS_ID)) return;
    const style = document.createElement('style');
    style.id = LOCAL_CSS_ID;
    style.textContent = LOCAL_CSS;
    document.head.appendChild(style);
}

const PLACEMENT_ERRORS = Object.freeze({
    NAME_COLLISION: { label: 'Dateiname am Ziel bereits vergeben.', surface: 'warning' },
    DESTINATION_WRITE_FAILED: { label: 'Die Ablage ist fehlgeschlagen: Die Datei konnte am Ziel nicht geschrieben werden.', surface: 'error' },
    DESTINATION_REJECTED: { label: 'Die Ablage wurde abgelehnt. Prüfen Sie Ziel und Dateinamen.', surface: 'error' },
    INVALID_FILENAME: { label: 'Der Dateiname ist ungültig. Prüfen Sie den Namen oder das Muster.', surface: 'error' },
});

const OUTPUT_PREFERENCES = '/preferences/output';
const preferenceId = (id) => id === 'kis' ? 'kis_draft' : id;

const plainRef = (init) => {
    let value = init;
    return { get value() { return value; }, set value(next) { value = next; } };
};

function newKey() {
    return globalThis.crypto.randomUUID();
}

/**
 * Display state of one target from its availability flags. `needsRelease` marks a target that only
 * waits for the release; the view explains that once above the list instead of in every row.
 */
export function targetView(target, releasedRevisionId) {
    const audio = target.channel === 'audio';
    const available = audio
        ? target.available === true
        : target.available === true && Boolean(releasedRevisionId);
    const reason = available ? null : (target.reason && REASONS[target.reason]) || TEXT.unavailable;
    return {
        id: target.id,
        channel: target.channel,
        label: TARGET_LABELS[target.id] || String(target.id),
        icon: TARGET_ICONS[target.id] || null,
        hint: audio ? TEXT.originalHint : (TARGET_HINTS[target.id] || null),
        available,
        reason,
        needsRelease: !audio && !available && !releasedRevisionId
            && (!target.reason || target.reason === 'not_released'),
    };
}

/** Plain name of the released version: date, time (Swiss time) and person. */
export function releaseLine(facts) {
    const moment = new Date(facts?.at || '');
    if (Number.isNaN(moment.getTime())) return TEXT.revisionReleased;
    const when = new Intl.DateTimeFormat('de-CH', {
        timeZone: 'Europe/Zurich', day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit',
    }).format(moment);
    return `Freigegebene Version vom ${when}` + (facts.by ? `, freigegeben von ${facts.by}` : '') + '.';
}

/**
 * Framework-neutral controller. Options: client, dictationId, vue, includeAllFileFormats,
 * includeTemplates, fileOptions, includePreferences,
 * requireRelease (binds requests to a release ID), liveClipboard (opts into live copy),
 * isCurrent (view is still mounted), newKey / clipboard / ClipboardItem (test seams).
 */
export function createOutputViewController(options) {
    const opts = options || {};
    const client = opts.client || createClinicApiClient();
    if (opts.dictationId === undefined || opts.dictationId === null || opts.dictationId === '') throw new Error('dictationId is required');
    const dictationId = String(opts.dictationId);
    const V = opts.vue || globalThis.Vue || null;
    const ref = (V && V.ref) || plainRef;
    const makeKey = opts.newKey || newKey;
    const includeTemplates = Boolean(opts.includeTemplates);
    const base = '/dictations/' + encodeURIComponent(dictationId);

    const phase = ref('loading'); // loading | ready | failed
    const releaseFacts = ref(null); // { at, by } of the released version, when the server names them
    const releasedRevisionId = ref(null);
    const clipboardTarget = ref(null);
    const originalBusy = ref(false);
    const originalNotice = ref('');
    let releaseId = null;
    let loadVersion = 0;
    const targets = ref([]);
    const results = ref({}); // format -> { phase, label, tone, surface, job, alert? }
    const templates = ref([]); // [{ id, name, scope, version, mime_type, content_sha256 }]
    const templatesFailed = ref(false);
    const templateDetails = ref({}); // templateId -> detail | { loading: true } | { error: true }
    const selectedTemplates = ref({ docx: '', odt: '' });
    const selectedModes = ref({ docx: 'formatted', odt: 'plain' });
    const previousDownloads = ref({}); // format -> { url, label }
    const keys = new Map(); // request body -> Idempotency-Key
    const readyBySelection = new Map(); // request body -> downloadable result
    const inflight = ref(new Set());
    const destination = ref('');
    const destinations = ref([]);
    const catalogFailed = ref(false);
    const nameMode = ref('manual_name');
    const filename = ref('');
    const collisionPolicy = ref('fail');
    const uncertainPlacements = new Set();
    const selected = ref([]);
    const preferences = ref(null);
    const preferenceNotice = ref('');
    const savingDefaults = ref(false);
    const exportingSelected = ref(false);
    const savingOnDevice = ref(false);
    let clipboard = null;

    const isCurrent = (version) => version === loadVersion && (!opts.isCurrent || opts.isCurrent());
    const isReady = (version = loadVersion) => isCurrent(version) && phase.value === 'ready';
    const surfaceOf = (name) => surfaceFor(name);
    const supportsTemplates = (format) => Object.hasOwn(TEMPLATE_MIMES, format);

    function placementUnconfirmed(format) {
        return Boolean(destination.value) && uncertainPlacements.has(releasedRevisionId.value + '|' + format);
    }

    function baseExportBody(format, templateId, mode) {
        const body = { revision_id: releasedRevisionId.value, format };
        if (opts.requireRelease) body.release_id = releaseId;
        if (templateId) Object.assign(body, { template_id: templateId, text_mode: mode });
        return body;
    }

    function exportBody(format) {
        const templateId = includeTemplates && supportsTemplates(format) && selectedTemplates.value[format];
        const body = baseExportBody(format, templateId, selectedModes.value[format]);
        if (!opts.fileOptions || find(format)?.channel !== 'file') return body;
        const name = filename.value.trim();
        if (name) body[nameMode.value] = name;
        if (destination.value) {
            if (!name) body.filename_pattern = '%A - %T';
            body.destination_alias = destination.value;
            body.collision_policy = collisionPolicy.value;
        } else if (name) body.browser_download = true;
        return body;
    }
    const currentSelectionKey = (format) => JSON.stringify(exportBody(format));
    const jobDownloadUrl = (jobId) => (
        '/api/clinic/v1' + base + '/exports/' + encodeURIComponent(jobId) + '/download'
    );
    const resultView = (phase, label, tone, job, extra) => ({
        phase, label, tone, surface: surfaceOf(tone), job: job || null, ...extra,
    });
    const showResult = (format, result) => {
        results.value = { ...results.value, [format]: result };
    };
    const clearResult = (format) => {
        if (!Object.hasOwn(results.value, format)) return;
        const next = { ...results.value };
        delete next[format];
        results.value = next;
    };
    const clearPrevious = (format) => {
        if (!Object.hasOwn(previousDownloads.value, format)) return;
        const next = { ...previousDownloads.value };
        delete next[format];
        previousDownloads.value = next;
    };
    const showPrevious = (format, job) => {
        previousDownloads.value = {
            ...previousDownloads.value,
            [format]: { url: jobDownloadUrl(job.id), label: TEXT.previousDownload },
        };
    };

    function templatesFor(format) {
        const mime = TEMPLATE_MIMES[format];
        if (!mime) return [];
        return templates.value.filter((tpl) => tpl && tpl.mime_type === mime);
    }

    function selectedTemplateDetail(format) {
        const id = selectedTemplates.value[format];
        return id ? (templateDetails.value[id] || null) : null;
    }

    function syncSelectionResult(format) {
        const currentKey = currentSelectionKey(format);
        const current = results.value[format];
        if (current && current.selectionKey === currentKey) return;
        const previous = readyBySelection.get(current?.selectionKey);
        if (previous) showPrevious(format, previous.job);
        const restored = readyBySelection.get(currentKey);
        if (restored) {
            showResult(format, restored);
            clearPrevious(format);
            return;
        }
        clearResult(format);
    }

    async function load({ includePreferences = true } = {}) {
        const version = ++loadVersion;
        phase.value = 'loading';
        clipboardTarget.value = null;
        inflight.value = new Set();
        const params = new URLSearchParams();
        if (opts.includeAllFileFormats) params.set('file_formats', 'all');
        if (opts.requireRelease) params.set('mode', 'accepted');
        const query = params.size ? '?' + params : '';
        const targetReq = client.request(base + '/output-targets' + query);
        const tplReq = includeTemplates ? client.request('/templates') : null;
        const [res, tplRes] = await Promise.all([targetReq, tplReq]);
        if (!isCurrent(version)) return false;
        if (res.outcome !== 'ok' || !res.data || (opts.requireRelease && res.data.dictation_id !== dictationId)) {
            phase.value = 'failed';
            return false;
        }
        if (includeTemplates) {
            if (tplRes && tplRes.outcome === 'ok' && tplRes.data && Array.isArray(tplRes.data.items)) {
                templates.value = tplRes.data.items;
                templatesFailed.value = false;
                const validIds = new Set(templates.value.map((t) => t.id));
                const nextSel = { ...selectedTemplates.value };
                for (const fmt of Object.keys(TEMPLATE_MIMES)) {
                    if (nextSel[fmt] && !validIds.has(nextSel[fmt])) nextSel[fmt] = '';
                }
                selectedTemplates.value = nextSel;
            } else {
                templates.value = [];
                templatesFailed.value = true;
            }
        }
        releaseId = res.data.release_id || null;
        releaseFacts.value = res.data.released_at ? { at: res.data.released_at, by: res.data.released_by || '' } : null;
        releasedRevisionId.value = opts.requireRelease && !releaseId ? null : res.data.released_revision_id || null;
        const offered = res.data.targets || [];
        const copy = offered.find((t) => t.id === 'clipboard' && t.available === true);
        const hasCopyBinding = typeof copy?.binding === 'string' && Boolean(copy.binding.trim());
        const hasCopyRevision = typeof copy?.revision_id === 'string' && Boolean(copy.revision_id.trim());
        let copyRevision = releasedRevisionId.value;
        if (!opts.requireRelease) {
            copyRevision = opts.includeAllFileFormats
                ? (hasCopyRevision && hasCopyBinding ? copy.revision_id : null)
                : (copy?.revision_id || releasedRevisionId.value);
        }
        if (copy && copyRevision) {
            clipboardTarget.value = { revisionId: copyRevision, binding: copy.binding, label: copy.label };
        }
        targets.value = offered.map((t) => targetView(
            t,
            t.channel === 'clipboard' ? copyRevision
                : t.channel === 'audio' ? true
                    : releasedRevisionId.value,
        ));
        originalNotice.value = '';
        if (opts.fileOptions && offered.some((t) => t.channel === 'file' && t.available)) {
            const catalog = await client.request(base + '/output-destinations');
            if (!isCurrent(version)) return false;
            catalogFailed.value = catalog.outcome !== 'ok' || !Array.isArray(catalog.data?.destinations);
            destinations.value = catalogFailed.value ? [] : catalog.data.destinations;
            if (!destinations.value.some((row) => row.name === destination.value)) destination.value = '';
        }
        results.value = {};
        readyBySelection.clear();
        previousDownloads.value = {};
        for (const target of offered) {
            if (target.channel === 'file' && target.available && target.status && target.job_id) {
                const key = JSON.stringify(baseExportBody(target.id, target.template_id, target.text_mode));
                applyJob(target.id, {
                    id: target.job_id, kind: 'file', status: target.status,
                    filename: target.filename, template_id: target.template_id,
                }, key, true);
            }
        }
        if (opts.includePreferences && includePreferences) {
            if (releasedRevisionId.value && targets.value.some((t) => t.channel === 'file') && !find('kis')) {
                targets.value.push(targetView({ id: 'kis', channel: 'kis', available: false }, releasedRevisionId.value));
            }
            const defaults = await client.request(OUTPUT_PREFERENCES);
            if (!isCurrent(version)) return false;
            preferences.value = defaults.outcome === 'ok' && Array.isArray(defaults.data?.formats) ? defaults.data : null;
            selected.value = selectableTargets().filter((t) => preferences.value?.formats.includes(preferenceId(t.id))).map((t) => t.id);
            preferenceNotice.value = preferences.value ? '' : TEXT.defaultsLoadFailed;
        }
        clipboard = null;
        phase.value = 'ready';
        return true;
    }

    function find(format) {
        return targets.value.find((t) => t.id === format) || null;
    }

    function selectableTargets() {
        return releasedRevisionId.value ? targets.value.filter((t) => t.channel === 'file' || t.id === 'kis') : [];
    }

    function toggleTarget(id, checked) {
        if (!selectableTargets().some((t) => t.id === id)) return;
        selected.value = checked ? [...new Set([...selected.value, id])] : selected.value.filter((item) => item !== id);
        if (preferenceNotice.value === TEXT.savedDefaults) preferenceNotice.value = '';
    }

    async function saveDefaults() {
        if (!preferences.value || savingDefaults.value || !selectableTargets().length) return;
        const { version, formats, open_after_export } = preferences.value;
        const visible = new Set(selectableTargets().map((t) => preferenceId(t.id)));
        savingDefaults.value = true;
        preferenceNotice.value = TEXT.savingDefaults;
        try {
            const res = await client.request(OUTPUT_PREFERENCES, {
                method: 'PUT', ifMatch: `"${version}"`,
                body: { formats: [...formats.filter((id) => !visible.has(id)), ...selected.value.map(preferenceId)], open_after_export },
            });
            if (res.outcome === 'ok' && Array.isArray(res.data?.formats)) {
                preferences.value = res.data;
                preferenceNotice.value = TEXT.savedDefaults;
            } else {
                preferenceNotice.value = res.status === 412 ? TEXT.defaultsChanged : TEXT.defaultsSaveFailed;
            }
        } finally {
            savingDefaults.value = false;
        }
    }

    async function exportSelected() {
        if (!releasedRevisionId.value || exportingSelected.value) return;
        exportingSelected.value = true;
        try {
            await Promise.all(selected.value.map(async (id) => {
                const target = find(id);
                if (id === 'kis' || !target?.available) {
                    showResult(id, resultView('unavailable', id === 'kis' ? TEXT.kisUnavailable : target?.reason || TEXT.unavailable, 'warning'));
                } else {
                    await exportTo(id);
                }
            }));
        } finally {
            exportingSelected.value = false;
        }
    }

    /** True when the export of this target may be requested now. */
    function canExport(format) {
        const t = find(format);
        if (!isReady() || !t?.available || t.channel === 'clipboard'
                || inflight.value.has(loadVersion + '|' + format)) return false;
        if (opts.fileOptions && t.channel === 'file') {
            if (!destination.value) return !downloadUrl(format);
            return !placementUnconfirmed(format)
                && destinations.value.some((row) => row.name === destination.value);
        }
        return !(t.channel === 'file' && results.value[format]?.phase === 'ready');
    }

    function downloadUrl(format) {
        const target = find(format);
        const result = results.value[format];
        if (!isReady() || !target?.available || target.channel !== 'file' || result?.phase !== 'ready'
                || result.job?.kind !== 'file' || !result.job.id || result.job.destination
                || destination.value || result.selectionKey !== currentSelectionKey(format)) return null;
        return jobDownloadUrl(result.job.id);
    }

    /** True after a batch export left ready files that still need a per-file save. */
    function needsSaveEach() {
        return targets.value.some((t) => t.channel === 'file' && results.value[t.id]?.phase === 'ready'
            && (downloadUrl(t.id) || (!destination.value && results.value[t.id]?.job?.kind === 'file')));
    }

    function markDownloadStarted(format, label = TEXT.downloadStarted) {
        if (!downloadUrl(format)) return;
        const updated = { ...results.value[format], label };
        showResult(format, updated);
        readyBySelection.set(updated.selectionKey, updated);
    }

    async function saveOnDevice(format) {
        const url = downloadUrl(format);
        if (!url || savingOnDevice.value) return;
        const version = loadVersion;
        const { job, selectionKey } = results.value[format];
        const showSaveStatus = (label, tone) => {
            if (isReady(version) && downloadUrl(format) === url) {
                showResult(format, resultView('ready', label, tone, job, { selectionKey }));
            }
        };
        savingOnDevice.value = true;
        showSaveStatus(TEXT.savingOnDevice, 'processing');
        let handle;
        let writable;
        try {
            // Open the picker while the click still grants user activation.
            handle = await globalThis.showSaveFilePicker({ suggestedName: job.filename || `diktat.${format}` });
            const response = await globalThis.fetch(url, { mode: 'same-origin', cache: 'no-store', redirect: 'error' });
            if (!response.ok || !response.headers.get('Content-Disposition')?.startsWith('attachment;')) {
                throw new Error('Expected an export attachment');
            }
            const file = await response.blob();
            writable = await handle.createWritable();
            await writable.write(file);
            await writable.close();
            showSaveStatus(TEXT.savedOnDevice, 'success');
        } catch (error) {
            await writable?.abort().catch(() => {});
            const name = error?.name;
            if (!handle && name === 'AbortError') {
                showSaveStatus(TEXT.saveCancelled, 'normal');
            } else if (name === 'InvalidStateError' || name === 'NoModificationAllowedError') {
                showSaveStatus(TEXT.saveCollision, 'warning');
            } else if (['PermissionError', 'NotAllowedError', 'SecurityError'].includes(name)) {
                showSaveStatus(TEXT.savePermission, 'error');
            } else {
                showSaveStatus(TEXT.saveFailed, 'error');
            }
        } finally {
            savingOnDevice.value = false;
        }
    }

    function applyJob(format, job, key, showFilename = false) {
        const current = currentSelectionKey(format) === key;
        if (job.destination?.outcome === 'created') {
            if (current) {
                const label = 'Abgelegt: ' + job.destination.filename + ' – ' + job.destination.label;
                showResult(format, resultView('placed', label, 'success', job, { selectionKey: key }));
            }
            return;
        }
        if (job.status === 'failed' && (job.reason === 'TEMPLATE_MARK_ERROR' || job.reason === 'TEMPLATE_MACRO')) {
            const label = job.reason === 'TEMPLATE_MACRO' ? TEMPLATE_ERRORS.macro : TEMPLATE_ERRORS.mark;
            if (current) showResult(format, resultView('failed', label, 'error', job, { alert: true, selectionKey: key }));
            return;
        }
        const known = JOB_STATUS[job.status] || JOB_STATUS.unknown;
        const labelBase = job.status === 'ready' && job.template_id ? TEXT.prepared : known.label;
        const label = opts.fileOptions && job.status === 'ready' && job.filename && showFilename
            ? labelBase + ': ' + job.filename : labelBase;
        const result = resultView(job.status, label, known.surface, job, { selectionKey: key });
        if (job.status === 'ready' && job.kind === 'file' && job.id && !job.destination) {
            readyBySelection.set(key, result);
            if (current) clearPrevious(format);
            else showPrevious(format, job);
        }
        if (current) showResult(format, result);
    }

    async function setTemplate(format, templateId) {
        if (!supportsTemplates(format)) return;
        const nextId = templateId ? String(templateId) : '';
        if (nextId !== (selectedTemplates.value[format] || '')) {
            selectedTemplates.value = { ...selectedTemplates.value, [format]: nextId };
            syncSelectionResult(format);
        }
        if (nextId && !templateDetails.value[nextId]) {
            templateDetails.value = { ...templateDetails.value, [nextId]: { loading: true } };
            const res = await client.request('/templates/' + encodeURIComponent(nextId));
            if (res.outcome === 'ok' && res.data) {
                templateDetails.value = { ...templateDetails.value, [nextId]: res.data };
            } else {
                templateDetails.value = { ...templateDetails.value, [nextId]: { error: true } };
            }
        }
    }

    function setTextMode(format, mode) {
        if (!supportsTemplates(format)) return;
        const nextMode = mode === 'plain' ? 'plain' : 'formatted';
        if (nextMode === selectedModes.value[format]) return;
        selectedModes.value = { ...selectedModes.value, [format]: nextMode };
        if (selectedTemplates.value[format]) syncSelectionResult(format);
    }

    function failureFor(res, templateId) {
        if (res.status === 422 || res.code === 'TEMPLATE_MARK_ERROR') {
            return { label: TEMPLATE_ERRORS.mark, surface: 'error', alert: true };
        }
        if (res.code === 'TEMPLATE_MACRO') return { label: TEMPLATE_ERRORS.macro, surface: 'error', alert: true };
        if (res.code === 'TEMPLATE_FORMAT_MISMATCH') return { label: TEMPLATE_ERRORS.mismatch, surface: 'error', alert: true };
        if (templateId && (res.status === 404 || res.code === 'TEMPLATE_NOT_FOUND')) {
            return { label: TEMPLATE_ERRORS.notFound, surface: 'error', alert: true };
        }
        if (templateId && res.code === 'EXPORT_REFUSED') {
            return { label: TEMPLATE_ERRORS.refused, surface: 'error', alert: true };
        }
        if (res.code === 'RECONCILE_REQUIRED') {
            return { label: TEXT.reconcileFirst, surface: 'warning', alert: true };
        }
        const f = FAILURES[res.outcome] || FAILURES.UNKNOWN;
        return { label: f.label, surface: f.surface, alert: false };
    }

    async function exportTo(format) {
        if (!canExport(format)) return results.value[format] || null;
        const version = loadVersion;
        const inflightId = version + '|' + format;
        const body = exportBody(format);
        const placing = Boolean(body.destination_alias);
        const keyId = JSON.stringify(body);
        const idempotencyKey = placing ? makeKey() : (keys.get(keyId) || makeKey());
        if (!placing) keys.set(keyId, idempotencyKey);
        inflight.value = new Set([...inflight.value, inflightId]);
        showResult(format, resultView('working', 'Wird ausgegeben …', 'processing', null, { selectionKey: keyId }));
        try {
            const res = await client.request(base + '/exports', {
                method: 'POST', body, idempotencyKey,
            });
            if (!isReady(version)) return null;
            if (res.outcome === 'ok' && res.data) {
                if (opts.fileOptions || res.data.status === 'failed') keys.delete(keyId);
                applyJob(format, res.data, keyId, body.browser_download === true);
            } else {
                let status = res.outcome;
                let failure;
                if (placing && (['network', 'UNKNOWN', 'cancelled'].includes(res.outcome)
                        || res.code === 'DESTINATION_UNCONFIRMED')) {
                    uncertainPlacements.add(body.revision_id + '|' + format);
                    status = 'unknown';
                    failure = { label: TEXT.placementUnknown, surface: 'warning' };
                } else if (Object.hasOwn(PLACEMENT_ERRORS, res.code)) {
                    keys.delete(keyId);
                    status = res.code;
                    failure = PLACEMENT_ERRORS[res.code];
                } else if (res.status === 503 || res.code === 'KIS_UNAVAILABLE') {
                    status = 'unavailable';
                    failure = { label: TEXT.unavailable, surface: 'warning' };
                } else {
                    // A stale or refused request will not be replayed with the same key.
                    if (res.outcome === 'conflict' || res.outcome === 'validation' || (body.template_id && res.status === 404)) {
                        keys.delete(keyId);
                    }
                    failure = failureFor(res, body.template_id);
                }
                if (currentSelectionKey(format) === keyId) {
                    showResult(format, resultView(status, failure.label, failure.surface, null, {
                        alert: failure.alert, selectionKey: keyId,
                    }));
                }
            }
        } catch {
            if (!isReady(version)) return null;
            if (placing) uncertainPlacements.add(body.revision_id + '|' + format);
            if (currentSelectionKey(format) === keyId) {
                showResult(format, resultView(placing ? 'unknown' : 'network',
                    placing ? TEXT.placementUnknown : FAILURES.network.label, 'warning', null, { selectionKey: keyId }));
            }
        } finally {
            if (inflight.value.has(inflightId)) {
                inflight.value = new Set([...inflight.value].filter((id) => id !== inflightId));
            }
        }
        return results.value[format];
    }

    /** Reads the status of a started export (reconciliation); never sends a new one. */
    async function refreshStatus(format) {
        const version = loadVersion;
        const result = results.value[format];
        if (!isReady() || !result?.job?.id) return null;
        const res = await client.request(base + '/exports/' + encodeURIComponent(result.job.id));
        if (!isReady(version)) return null;
        if (res.outcome === 'ok' && res.data) applyJob(format, res.data, result.selectionKey);
        return results.value[format];
    }

    /** Clipboard controller of the existing module, bound to the offered revision. */
    function clipboardCopy() {
        if (!isReady() || !clipboardTarget.value || (opts.requireRelease && !releaseId)) return null;
        if (!clipboard) {
            const version = loadVersion;
            const target = clipboardTarget.value;
            clipboard = createClipboardCopy({
                client, dictationId, revisionId: target.revisionId, ref,
                binding: opts.requireRelease ? undefined : target.binding,
                releaseId: opts.requireRelease ? releaseId : undefined,
                live: opts.liveClipboard === true,
                authorized: () => isReady(version) && clipboardTarget.value === target,
                clipboard: opts.clipboard, ClipboardItem: opts.ClipboardItem,
            });
        }
        return clipboard;
    }

    function canDownloadOriginal() {
        return isReady() && find('original')?.available === true;
    }

    async function downloadOriginal() {
        if (!canDownloadOriginal() || originalBusy.value) return;
        const version = loadVersion;
        originalBusy.value = true;
        originalNotice.value = '';
        try {
            const response = await client.request(base + '/audio/original', { responseType: 'blob' });
            if (!isReady(version)) return;
            if (response.outcome !== 'ok' || !(response.data instanceof Blob) || !response.data.size) {
                originalNotice.value = TEXT.originalFailed;
                return;
            }
            const url = URL.createObjectURL(response.data);
            const link = document.createElement('a');
            link.href = url;
            link.download = '';
            link.click();
            setTimeout(() => URL.revokeObjectURL(url), 1000);
            originalNotice.value = TEXT.originalReady;
        } finally {
            if (isCurrent(version)) originalBusy.value = false;
        }
    }

    return {
        dictationId, phase, releasedRevisionId, releaseFacts, clipboardTarget, targets, results,
        templates, templatesFailed, templateDetails, selectedTemplates, selectedModes,
        previousDownloads, includeTemplates, originalBusy, originalNotice,
        supportsTemplates, templatesFor, selectedTemplateDetail, setTemplate, setTextMode,
        selected, toggleTarget, preferences, preferenceNotice, savingDefaults, saveDefaults, exportingSelected, exportSelected,
        load, find, canExport, exportTo, downloadUrl, needsSaveEach, markDownloadStarted, saveOnDevice, savingOnDevice, refreshStatus, clipboardCopy,
        canDownloadOriginal, downloadOriginal,
        text: TEXT,
        destination, destinations, catalogFailed, nameMode, filename, collisionPolicy, placementUnconfirmed,
        busy: () => inflight.value.size > 0 || savingOnDevice.value || originalBusy.value,
    };
}

// Tag modifier of the shared V8 stylesheet per status surface name.
const TAG_CLASS = Object.freeze({ pending: 'wait', processing: 'wait', success: '', warning: 'wait', error: 'error', normal: 'neutral' });

export const OutputView = {
    name: 'ClinicOutputView',
    components: { ClipboardCopy },
    props: {
        client: { type: Object, required: true },
        dictationId: { type: String, required: true },
        vue: { type: Object, default: null },
    },
    setup(props) {
        ensureLocalCss();
        const c = createOutputViewController({
            client: props.client, dictationId: props.dictationId, vue: props.vue || undefined,
            includeAllFileFormats: true, includeTemplates: true, fileOptions: true, includePreferences: true,
        });
        c.load();
        const tagClass = (r) => TAG_CLASS[r && r.tone] || '';
        const primaryTemplateFormat = () => {
            if (c.selected.value.length) return null;
            const chosen = c.targets.value.filter((t) => t.available && c.selectedTemplates.value[t.id]);
            return chosen.length === 1 ? chosen[0].id : null;
        };
        const hasSavePicker = typeof globalThis.showSaveFilePicker === 'function';
        // Persona f1-06: the server gates all file formats alike. Without a released version the reason
        // is said once above the list instead of in every row.
        const fileTargets = () => c.targets.value.filter((t) => t.channel === 'file');
        const sharedReason = () => {
            const files = fileTargets();
            return files.length && files.every((t) => !t.available && t.reason === files[0].reason) ? files[0].reason : null;
        };
        const releaseNote = () => (sharedReason() && !fileTargets()[0].needsRelease ? sharedReason() : TEXT.notReleased);
        const reasonAbove = (t) => !c.releasedRevisionId.value && (t.needsRelease || sharedReason() !== null);
        // Owner F2 (2026-12-05): no permission for any format. Say who exports instead of showing a locked table.
        const forbidden = () => !c.clipboardTarget.value && fileTargets().length > 0 && sharedReason() === REASONS.forbidden;
        const subline = () => (forbidden() ? TEXT.sublineForbidden : c.clipboardTarget.value ? TEXT.subline : TEXT.sublineFiles);
        const hasRowStatus = (t) => (!t.available && !reasonAbove(t))
            || c.placementUnconfirmed(t.id)
            || Boolean(c.results.value[t.id] && !c.results.value[t.id].alert)
            || Boolean(!c.destination.value && c.previousDownloads.value[t.id]);
        const showStatusColumn = () => fileTargets().some(hasRowStatus);
        return { c, TEXT, tagClass, hasSavePicker, primaryTemplateFormat, releaseNote, reasonAbove, subline, showStatusColumn,
            forbidden, releaseLine };
    },
    template: `
<section class="${V8_PAGE} clinic-output-view" aria-labelledby="out-title" data-testid="output-view">
  <div class="pagehead">
    <div>
      <div class="eyebrow">{{ TEXT.eyebrow }}</div>
      <h1 id="out-title">{{ TEXT.title }}</h1>
      <p class="subline">{{ subline() }}</p>
    </div>
  </div>
  <p v-if="c.phase.value === 'loading'" class="result-count" role="status" aria-live="polite">{{ TEXT.loading }}</p>
  <div v-else-if="c.phase.value === 'failed'" class="panel" role="alert">
    <p>{{ TEXT.loadFailed }}</p>
    <button type="button" class="!min-h-12" @click="c.load()">{{ TEXT.reload }}</button>
  </div>
  <div v-else-if="forbidden()" class="panel" data-testid="who-exports"><p>{{ TEXT.whoExports }}</p></div>
  <template v-else>
    <div class="grid equal" style="grid-template-columns: minmax(0, 1fr)">
      <section v-if="c.clipboardTarget.value" class="panel" aria-labelledby="out-clip">
        <h2 id="out-clip">{{ TEXT.clipboard }}</h2>
        <div v-if="c.clipboardTarget.value.binding === 'working_copy'" class="note warning">
          <p><strong>{{ c.clipboardTarget.value.label || TEXT.workingCopy }}</strong> · {{ TEXT.withoutRelease }}</p>
          <p>{{ TEXT.workingCopyHint }}</p>
        </div>
        <p v-else class="text-status">{{ c.clipboardTarget.value.label || TEXT.releasedCopy }}</p>
        <p class="hint" data-testid="word-hint">{{ TEXT.wordHint }}</p>
        <ClipboardCopy class="actions [&>button]:min-h-12 [&>button]:min-w-12"
                       :class="{ 'out-clipboard-primary': !c.selected.value.length && !primaryTemplateFormat() }"
                       :key="JSON.stringify([c.clipboardTarget.value.revisionId, c.clipboardTarget.value.binding])"
                       :client="client" :dictation-id="dictationId"
                       :revision-id="c.clipboardTarget.value.revisionId" :binding="c.clipboardTarget.value.binding" />
        <p class="out-paste-hint" data-testid="paste-hint">{{ TEXT.pasteHint }}</p>
      </section>
      <section class="panel" aria-labelledby="out-targets" style="min-width: 0">
        <h2 id="out-targets">{{ TEXT.targets }}</h2>
        <div v-if="c.find('original')" class="actions flex flex-wrap gap-2 mb-3" data-testid="original-audio-target">
          <button type="button" class="button !min-h-12" data-testid="download-original"
                  :disabled="!c.canDownloadOriginal() || c.originalBusy.value"
                  @click="c.downloadOriginal()">{{ TEXT.downloadOriginal }}</button>
          <span v-if="!c.canDownloadOriginal()" class="hint">{{ c.find('original').reason || TEXT.originalHint }}</span>
          <p v-if="c.originalNotice.value" class="hint" role="status" data-testid="original-download-notice">{{ c.originalNotice.value }}</p>
        </div>
        <div v-if="c.releasedRevisionId.value" data-testid="revision">
          <p class="text-status break-words">{{ releaseLine(c.releaseFacts.value) }}</p>
          <details class="mb-3">
            <summary class="button !min-h-12 !inline-flex">{{ TEXT.technical }}</summary>
            <p class="break-all">{{ TEXT.revision }}: {{ c.releasedRevisionId.value }}</p>
          </details>
        </div>
        <p v-else id="out-not-released" class="note warning" data-testid="not-released">{{ releaseNote() }}</p>        <p v-if="c.templatesFailed.value" class="note warning" role="status" data-testid="templates-warning">{{ TEXT.templatesUnavailable }}</p>
        <div v-if="c.targets.value.some((t) => t.channel === 'file' && t.available)" class="field-grid" style="align-items: start">
          <label class="field">
            <span>{{ TEXT.destination }}</span>
            <select v-model="c.destination.value" :disabled="c.busy()" style="min-height: 48px">
              <option value="">{{ hasSavePicker ? TEXT.saveOnDevice : TEXT.browser }}</option>
              <option v-for="target in c.destinations.value" :key="target.name" :value="target.name">{{ target.label }}</option>
            </select>
          </label>
          <label v-if="c.destination.value" class="field">
            <span>{{ TEXT.collisionPolicy }}</span>
            <select v-model="c.collisionPolicy.value" :disabled="c.busy()" style="min-height: 48px">
              <option value="fail">Nicht ablegen</option>
              <option value="version">Nummer an den Namen anhängen</option>
              <option value="unique_name">Eindeutigen Zusatz anhängen</option>
            </select>
          </label>
          <p v-if="c.catalogFailed.value" class="note warning full" role="status">{{ TEXT.catalogFailed }}</p>
          <label class="field">
            <span>{{ TEXT.nameMode }}</span>
            <select v-model="c.nameMode.value" :disabled="c.busy()" style="min-height: 48px">
              <option value="manual_name">{{ TEXT.named }}</option>
              <option value="filename_pattern">{{ TEXT.pattern }}</option>
            </select>
          </label>
          <label class="field" style="min-width: 0">
            <span>{{ TEXT.filename }}</span>
            <input v-model="c.filename.value" type="text" autocomplete="off" :disabled="c.busy()"
                   :placeholder="c.nameMode.value === 'filename_pattern' ? '%A - %T' : 'Automatisch'"
                   :aria-describedby="c.nameMode.value === 'filename_pattern' ? 'out-pattern-hint' : null" style="min-height: 48px">
            <small v-if="c.nameMode.value === 'filename_pattern'" id="out-pattern-hint">{{ TEXT.patternHint }}</small>
          </label>
        </div>
        <div v-if="c.releasedRevisionId.value && c.targets.value.some((t) => t.channel === 'file')" class="actions" style="margin-top: var(--sp-3)">
          <button type="button" class="out-batch-action" :class="c.selected.value.length && !c.needsSaveEach() ? 'primary' : 'secondary'" :disabled="!c.selected.value.length || c.exportingSelected.value" @click="c.exportSelected()">{{ TEXT.exportSelected }}</button>
          <button type="button" class="secondary" style="min-height: 48px; padding-inline: var(--sp-3)" :disabled="!c.preferences.value || c.savingDefaults.value" @click="c.saveDefaults()">{{ TEXT.saveDefaults }}</button>
        </div>
        <p v-if="c.needsSaveEach()" class="text-status" role="status" data-testid="save-each-hint">{{ TEXT.saveEachFile }}</p>
        <p v-if="c.releasedRevisionId.value && c.preferenceNotice.value" class="text-status" role="status">{{ c.preferenceNotice.value }}</p>
        <div v-if="c.targets.value.some((t) => t.channel === 'file')" class="table-wrap" style="margin-top: 14px">
          <table role="table" :aria-label="TEXT.targets" style="white-space: normal">
            <thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">{{ TEXT.colTarget }}</th><th v-if="showStatusColumn()" scope="col" role="columnheader">{{ TEXT.colStatus }}</th><th scope="col" role="columnheader">{{ TEXT.colAction }}</th></tr></thead>
            <tbody role="rowgroup">
              <tr role="row" v-for="t in c.targets.value.filter((x) => x.channel === 'file')" :key="t.id" :data-target="t.id">
                <td role="cell">
                  <label v-if="c.releasedRevisionId.value" class="actions" style="flex-wrap: nowrap; min-height: 48px; cursor: pointer">
                    <input type="checkbox" style="flex: none" :checked="c.selected.value.includes(t.id)" @change="c.toggleTarget(t.id, $event.target.checked)">
                    <i v-if="t.icon" class="clinic-icon" :data-clinic-icon="t.icon" aria-hidden="true"></i>
                    <strong style="overflow-wrap: anywhere">{{ t.label }}</strong>
                  </label>
                  <strong v-else style="overflow-wrap: anywhere">{{ t.label }}</strong>
                  <p v-if="t.hint" class="hint" :data-testid="'format-hint-' + t.id">{{ t.hint }}</p>
                  <div v-if="c.includeTemplates && c.supportsTemplates(t.id)" class="out-template-fields">
                    <div class="field">
                      <label :for="'out-tpl-' + t.id">{{ TEXT.template }}</label>
                      <select :id="'out-tpl-' + t.id" :data-testid="'template-select-' + t.id" :disabled="!t.available || c.savingOnDevice.value || (c.destination.value !== '' && c.busy())"
                              :value="c.selectedTemplates.value[t.id] || ''" @change="c.setTemplate(t.id, $event.target.value)">
                        <option value="">{{ TEXT.noTemplate }}</option>
                        <option v-for="tpl in c.templatesFor(t.id)" :key="tpl.id" :value="tpl.id">{{ tpl.name }} (v{{ tpl.version }})</option>
                      </select>
                    </div>
                    <div v-if="c.selectedTemplates.value[t.id]" class="field">
                      <label :for="'out-mode-' + t.id">{{ TEXT.textMode }}</label>
                      <select :id="'out-mode-' + t.id" :data-testid="'mode-select-' + t.id" :disabled="!t.available || c.savingOnDevice.value || (c.destination.value !== '' && c.busy())"
                              :aria-describedby="'out-mode-hint-' + t.id"
                              :value="c.selectedModes.value[t.id]" @change="c.setTextMode(t.id, $event.target.value)">
                        <option value="formatted">{{ TEXT.modeFormatted }}</option>
                        <option value="plain">{{ TEXT.modePlain }}</option>
                      </select>
                    </div>
                  </div>
                  <p v-if="c.includeTemplates && c.supportsTemplates(t.id) && c.selectedTemplates.value[t.id]"
                     :id="'out-mode-hint-' + t.id" class="hint" style="margin: 6px 0 0">
                    {{ c.selectedModes.value[t.id] === 'plain' ? TEXT.modePlainHint : t.id === 'docx' ? TEXT.modeFormattedDocxHint : TEXT.modeFormattedOdtHint }}
                  </p>
                  <p v-if="c.includeTemplates && c.supportsTemplates(t.id) && c.selectedTemplates.value[t.id] && !c.results.value[t.id]?.alert"
                     class="hint" style="margin: 6px 0 0" :data-testid="'template-mark-' + t.id">
                    <template v-if="c.selectedTemplateDetail(t.id)?.loading">{{ TEXT.loadingDetails }}</template>
                    <template v-else-if="c.selectedTemplateDetail(t.id)?.insertion_mark">{{ TEXT.markLabel }}: {{ c.selectedTemplateDetail(t.id).insertion_mark }} ({{ TEXT.markAutoHint }})</template>
                    <template v-else-if="c.selectedTemplateDetail(t.id) && !c.selectedTemplateDetail(t.id).error">{{ TEXT.noMarkHint }}</template>
                  </p>
                </td>
                <td v-if="showStatusColumn()" role="cell">
                  <span v-if="!t.available && !reasonAbove(t)" class="tag wait" data-testid="unavailable">{{ t.reason }}</span>
                  <span v-if="c.placementUnconfirmed(t.id)" class="tag wait" role="status" style="white-space: normal">{{ TEXT.placementUnknown }}</span>
                  <span v-else-if="c.results.value[t.id] && !c.results.value[t.id].alert" class="tag dot" :class="tagClass(c.results.value[t.id])" role="status" aria-live="polite"
                        style="white-space: normal; overflow-wrap: anywhere" :data-phase="c.results.value[t.id].phase">{{ c.results.value[t.id].label }}</span>
                  <p v-if="!c.destination.value && c.previousDownloads.value[t.id]" class="hint" style="margin: 6px 0 0">
                    <a :href="c.previousDownloads.value[t.id].url" download class="button small">{{ c.previousDownloads.value[t.id].label }}</a>
                  </p>
                </td>
                <td role="cell">
                  <div class="actions">
                    <button v-if="hasSavePicker && c.downloadUrl(t.id)" type="button" class="small" :class="{ primary: primaryTemplateFormat() === t.id }" :disabled="c.savingOnDevice.value"
                            @click="c.saveOnDevice(t.id)">{{ TEXT.saveOnDevice }}</button>
                    <a v-else-if="c.downloadUrl(t.id)" :href="c.downloadUrl(t.id)" download class="button small" :aria-label="TEXT.downloadLabel"
                       :class="{ primary: primaryTemplateFormat() === t.id }"
                       @click="c.markDownloadStarted(t.id, TEXT.downloadUnconfirmed)">{{ TEXT.download }}</a>
                    <button v-else type="button" class="small" :class="{ primary: primaryTemplateFormat() === t.id }" :disabled="!c.canExport(t.id)"
                            :aria-describedby="c.results.value[t.id]?.alert ? 'out-alert-' + t.id : reasonAbove(t) ? 'out-not-released' : undefined"
                            @click="c.exportTo(t.id)">{{ c.destination.value ? TEXT.save : c.selectedTemplates.value[t.id] ? TEXT.prepare : TEXT.export }}</button>
                    <button v-if="c.results.value[t.id] && c.results.value[t.id].job && ['pending', 'unknown'].includes(c.results.value[t.id].phase)"
                            type="button" class="small" style="min-height: 48px" @click="c.refreshStatus(t.id)">{{ TEXT.status }}</button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else-if="c.releasedRevisionId.value" class="empty">{{ TEXT.empty }}</p>
        <div v-for="t in c.targets.value.filter((x) => x.channel === 'file' && c.results.value[x.id]?.alert)" :key="'alert-' + t.id"
             class="note burgundy out-alert" role="alert" data-testid="target-error" :data-target="t.id" :id="'out-alert-' + t.id"
             :data-phase="c.results.value[t.id].phase"
             :style="{ overflowWrap: 'break-word', backgroundColor: c.results.value[t.id].surface.background, color: c.results.value[t.id].surface.color, borderColor: c.results.value[t.id].surface.border }">{{ c.results.value[t.id].label }}</div>
        <div v-if="c.releasedRevisionId.value && c.targets.value.some((t) => t.id === 'kis')" class="actions" style="margin-top: 14px">
          <label class="actions" style="min-height: 48px; cursor: pointer">
            <input type="checkbox" :checked="c.selected.value.includes('kis')" @change="c.toggleTarget('kis', $event.target.checked)">
            <strong>KIS</strong>
          </label>
          <span class="tag wait" style="white-space: normal" role="status" :data-phase="c.results.value.kis?.phase">{{ c.results.value.kis?.label || TEXT.kisUnavailable }}</span>
        </div>
        <p v-if="!hasSavePicker && c.targets.value.some((t) => c.downloadUrl(t.id) && c.results.value[t.id].label !== TEXT.downloadUnconfirmed)"
           class="hint" style="margin-top: 14px">{{ TEXT.downloadHint }}</p>
      </section>
    </div>
  </template>
</section>`,
};

export function registerOutputView(app) {
    app.component('clinic-output-view', OutputView);
    return app;
}
