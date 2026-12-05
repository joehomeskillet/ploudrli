/**
 * Composed clinic review view "Prüfen und Freigeben" (V8 P07; PAR-WF-009, PAR-WF-010,
 * PAR-WF-011, W11).
 *
 * One read-only Vue view over existing building blocks: correction-editor-ui
 * (text, audio revision and review lease), correction-alignment-ui
 * (current-word mark while the audio plays), acceptance-policy-ui (rule and decision
 * history) and workflow-actions-ui (accept, reject, release, archive commands and
 * their idempotent sending). Nothing from those modules is re-implemented; this
 * module owns only the wiring, the blocker rules and the German view.
 *
 * Rules applied here (the server stays the authority and re-checks everything):
 *   - the view names the text, audio and context revision being reviewed; a decision
 *     is bound to the revisions the reviewer saw (binding from the review state);
 *   - a newer text revision than the reviewed one (autosave, UI-V8-17) or a server
 *     conflict blocks every action and shows "Wiedervorlage" until the state is reloaded;
 *   - open review markers (W11) are listed as blockers and disable "Fertigstellen";
 *   - rejection needs a reason; the form shows the field error and focuses the field;
 *   - Freigeben (acceptance), Fertigstellen (release) and Archivieren are separate
 *     buttons, each with an explicit confirmation naming the dictation and revision;
 *     no shortcut and no icon-only control decides anything;
 *   - without an allowed action (read-only user) or offline no mutation is offered;
 *   - no patient name or title (W16): the view shows the dictation id, the case
 *     binding state and staff names only. Nothing is written to browser storage.
 *
 * Review state (assumed contract of package v8-47, GET dictations/<id>/review):
 *   { etag, revision, status, asr_status, allowed_actions, transitions,
 *     binding: { text_revision_id, audio_revision_id, context_revision_id, acceptance_rule_id, release },
 *     review_markers: [{ id, label? }], author_name, pool_name, corrected_by_name,
 *     context_trusted }.
 *   Missing fields mean "not supplied": nothing is invented, and without
 *   allowed_actions no decision is offered.
 *
 * Exports:
 *   ReviewView  Vue options; props client, dictationId, currentUser, vue;
 *               emits `close`, `correct` (jump to the correction process).
 *   registerReviewView(app)  app.component('clinic-review-view', ...).
 *   createReviewViewController(options)  the controller behind the view.
 */

import { alertDialog } from '../modules/utils/dialogs.js';
import { createClinicApiClient } from './api-client.js';
import { ClinicPlayer } from './clinic-player.js';
import { FOCUS_INDICATOR, surfaceFor } from './tokens.js';
import { useCorrectionEditor } from './correction-editor-ui.js';
import { useCorrectionAlignment } from './correction-alignment-ui.js';
import { FinishOptions } from './finish-options-ui.js';
import { dispatchBinding, useKeyBindings } from './key-bindings-ui.js';
import { createAcceptancePolicyEditor } from './acceptance-policy-ui.js';
import { ACTIONS, createWorkflowActions } from './workflow-actions-ui.js';
import { createContextBinding } from './context-bind-ui.js';

export const COMPOSE_REVIEW_VERSION = 1;

// clinic-v8.css states heading, button and form-control styles with zero-specificity element selectors; the Tailwind
// base layer, loaded after it, resets those. These strings restate them where this page needs them.
const H1 = 'font-size: clamp(26px, 4vw, 30px); line-height: 1.2; font-weight: 700; letter-spacing: -.8px; margin: 0 0 9px';
const H2 = 'font-size: 16px; line-height: 1.35; font-weight: 700; letter-spacing: -.2px; margin: 0 0 14px';
const H3 = 'font-size: 14px; line-height: 1.35; font-weight: 700; margin: 0 0 10px';
const FIELD = 'display: grid; gap: 6px; margin: 0 0 16px; min-width: 0';
const LABEL = 'font-size: 12px; font-weight: 650';
const TEXTAREA = 'width: 100%; min-height: 100px; padding: 10px 11px; border: 1px solid var(--line); border-radius: 7px; background-color: var(--surface); color: var(--v8-text); font: inherit; line-height: 1.65';

export const TEXT = Object.freeze({
    title: 'Prüfen und Freigeben',
    dictation: 'Diktat',
    close: 'Schliessen',
    correct: 'Zur Korrektur',
    reload: 'Aktuellen Stand laden',
    retry: 'Erneut versuchen',
    loading: 'Wird geladen …',
    archived: 'Das Diktat wurde archiviert.',
    openArchive: 'Zum Archiv',
    noReview: 'Für dieses Diktat liegt kein Prüfauftrag vor.',
    denied: 'Keine Berechtigung für diese Ansicht.',
    failed: 'Der Prüfstand konnte nicht geladen werden.',
    head: 'Prüfstand',
    author: 'Diktiert von',
    pool: 'Sekretariat',
    correctedBy: 'Korrigiert von',
    required: 'Zusatzabnahme erforderlich',
    acceptance: 'Abnahme',
    toAccept: 'Abzunehmen',
    accepted: 'Abgenommen',
    rejected: 'Zurückgewiesen',
    noDecisionYet: 'Noch keine Entscheidung',
    acceptedRevision: 'Abgenommene Fassung',
    movedSince: 'Prüfen Sie die Fassung erneut, da sich seit der Abnahme etwas geändert hat.',
    rejectReason: 'Begründung der Zurückweisung',
    notRequired: 'Zusatzabnahme nicht erforderlich',
    decisions: 'Bisherige Entscheidungen',
    noDecisions: 'Noch keine Entscheidung.',
    contextTrusted: 'Der Fallkontext ist bestätigt.',
    contextMissing: 'Ohne bestätigten Fallkontext ist keine endgültige Ausgabe möglich.',
    textRevision: 'Text',
    audioRevision: 'Audio',
    contextRevision: 'Fallkontext',
    noValue: '–',
    text: 'Prüftext',
    audio: 'Audio zum Diktat',
    wordAria: 'Wort abspielen',
    unaligned: 'ohne Audio',
    manual: 'Kein Text vorhanden.',
    blockers: 'Offene Prüfmarken',
    blockersHint: 'Solange Prüfmarken offen sind, kann das Diktat nicht fertiggestellt werden.',
    blockerFallback: 'Prüfmarke',
    confirmMarker: 'Treffer geprüft',
    markerFailed: 'Die Prüfmarke konnte nicht bestätigt werden.',
    wiedervorlage: 'Wiedervorlage',
    newerRevision: 'Laden und prüfen Sie die neuere Fassung, bevor Sie entscheiden.',
    conflict: 'Laden Sie die aktuelle Fassung, bevor Sie entscheiden.',
    offline: 'Ohne Verbindung ist keine Entscheidung möglich.',
    beginAcceptance: 'Wählen Sie zuerst „Prüfung beginnen“, um die Fassung abzunehmen.',
    foreignAcceptance: 'Eine andere Person bearbeitet das Diktat. Wählen Sie „Prüfung beginnen“, sobald es frei ist.',
    noReviewLease: 'Für dieses Konto ist der Prüfstart gesperrt.',
    readOnly: 'Sie können diese Fassung nur lesen.',
    reason: 'Begründung',
    reasonRequired: 'Bitte eine Begründung angeben.',
    unconfirmed: 'Inhalt und Kontext müssen bestätigt werden.',
    contentChecked: 'Inhalt geprüft',
    contextChecked: 'Kontext geprüft',
    captureContext: 'Fall-Kontext erfassen',
    contextNotAllowed: 'Sie dürfen den Fall-Kontext nicht erfassen. Das erledigt eine Person, die Angaben zu diesem Diktat ändern darf. Fragen Sie Ihre Teamleitung.',
    contextUnavailable: 'Der Fall-Kontext kann hier zurzeit nicht erfasst werden. Bitte melden Sie sich bei der Administration.',
    contextNeedsStart: 'Wählen Sie dafür zuerst «Prüfung beginnen».',
    audioHelp: 'Die Aufnahme kann hier nicht ergänzt werden. Bitte melden Sie sich bei der Administration.',
    textHelp: 'Wählen Sie «Zur Korrektur», prüfen Sie den Text und speichern Sie ihn.',
    confirm: 'Bestätigen',
    cancel: 'Abbrechen',
    evidence: 'Fassungen und bisherige Entscheidungen',
    changes: 'Text und Quelle',
    keys: 'Die Wiedergabe und der Prüftext sind per Tastatur erreichbar.',
});

/** P07 button labels; the workflow module keeps its own wording for the worklist. */
export const ACTION_LABELS = Object.freeze({
    accept: 'Freigeben',
    reject: 'Zurückweisen',
    release: 'Fertigstellen',
    archive: 'Archivieren',
});

/** Actions this view offers, in order. Reopen and submit belong to other views. */
export const VIEW_ACTIONS = Object.freeze(['accept', 'reject', 'release', 'archive']);

const EFFECT = Object.freeze({
    accept: 'Sie geben diese Fassung frei. Der Export erfolgt separat.',
    reject: 'Das Diktat wird mit Ihrer Begründung zur Korrektur zurückgewiesen.',
    release: 'Sie stellen die geprüfte Fassung mit ihrem Fallkontext endgültig fertig.',
    archive: 'Das Diktat wird archiviert. Es wird nichts gelöscht.',
});

const plainRef = (init) => {
    let value = init;
    return { get value() { return value; }, set value(next) { value = next; } };
};
const PLAIN_VUE = Object.freeze({ ref: plainRef, shallowRef: plainRef, computed: (fn) => ({ get value() { return fn(); } }) });

const isNode = (n) => n !== null && typeof n === 'object';
const str = (v) => (v === undefined || v === null || v === '' ? null : String(v));
const fail = (code, message) => ({ ok: false, code, message });

/** Client handed to children. A plain unmount must not clear the context of the next dictation. */
export function scopedClient(client) {
    if (!client || typeof client.request !== 'function') throw new Error('client is required');
    return {
        request: (path, options) => client.request(path, options),
        command: (body, options) => client.command(body, options),
        switchContext(next) {
            if (next && next.dictationId !== null && next.dictationId !== undefined) client.switchContext(next);
        },
    };
}

/** Maps the review state response to the shape createWorkflowActions().load expects. */
export function toWorkflowRow(dictationId, data) {
    const d = data || {};
    const b = d.binding || {};
    return {
        dictationId,
        etag: d.etag || null,
        revision: d.revision,
        allowedActions: Array.isArray(d.allowed_actions) ? d.allowed_actions : [],
        transitions: d.transitions || {},
        asrStatus: d.asr_status || null,
        workState: d.status || null,
        binding: {
            audioRevisionId: b.audio_revision_id,
            textRevisionId: b.text_revision_id,
            contextRevisionId: b.context_revision_id,
            acceptanceRuleId: b.acceptance_rule_id,
            release: b.release || {},
        },
        releaseMissing: d.release_missing,
    };
}

export function createReviewViewController(options) {
    const opts = options || {};
    const scoped = scopedClient(opts.client || createClinicApiClient());
    const user = opts.currentUser || {};
    if (opts.dictationId === undefined || opts.dictationId === null || opts.dictationId === '') throw new Error('dictationId is required');
    if (user.id === undefined || user.id === null) throw new Error('currentUser.id is required');
    const dictationId = String(opts.dictationId);
    const V = opts.vue || globalThis.Vue || null;
    const api = V && V.ref && V.shallowRef && V.computed ? V : { ...PLAIN_VUE, ...(V || {}) };
    const ref = api.ref || plainRef;
    const shallowRef = api.shallowRef || ref;
    const reactive = (V && V.reactive) || ((v) => v);
    const isOnline = opts.isOnline || (() => typeof navigator === 'undefined' || navigator.onLine !== false);

    const path = '/dictations/' + encodeURIComponent(dictationId);
    const markerPath = path + '/correction/review-markers';
    const status = ref('idle'); // idle | loading | ready | none | denied | error
    const review = ref(null); // last review state as served
    const reviewed = ref(null); // { text, audio, context } revisions the reviewer saw
    const acceptance = ref(null); // GET acceptance-state as served (v8-74), or null when not supplied
    const newer = ref(null); // { revisionId } once a newer text revision or a conflict is known
    const confirming = ref(null);
    const reason = ref('');
    const contentChecked = ref(false);
    const contextChecked = ref(false);
    const error = ref('');
    const markerState = ref(null);
    const markerBusy = ref(false);
    const reasonInvalid = ref(false);
    const audioEl = shallowRef(null);
    let disposed = false;
    let lastCall = null;

    // The workflow module sends the commands; its client is wrapped to await the in-flight call.
    const track = (p) => { lastCall = p; return p; };
    const workflowClient = {
        request: (p, o) => o?.method === 'POST' ? track(scoped.request(p, o)) : scoped.request(p, o),
        command: (b, o) => track(scoped.command(b, o)),
        switchContext: (n) => scoped.switchContext(n),
    };
    const wf = createWorkflowActions({ client: workflowClient, reactive });
    const policy = createAcceptancePolicyEditor({ client: scoped, reactive });
    const editor = useCorrectionEditor({ client: scoped, dictationId, currentUser: user, vue: V || undefined });
    const seek = (seconds) => { if (audioEl.value) audioEl.value.currentTime = seconds; };
    const alignment = useCorrectionAlignment({ editor, client: scoped, dictationId, seek, vue: V || undefined });

    const contextBinding = createContextBinding({
        client: scoped, dictationId, reactive,
        canWrite: () => status.value === 'ready' && editor.lease.value.writable === true && !isNewer() && isOnline(),
        onBound: () => load(),
    });

    // --- derived state --------------------------------------------------------
    const markers = () => {
        if (markerState.value) return markerState.value;
        const r = review.value || {};
        if (!Array.isArray(r.review_markers)) return [];
        return r.review_markers.map((m, i) => ({
            id: m && m.id !== undefined ? String(m.id) : String(i),
            label: (m && m.label) || TEXT.blockerFallback,
        }));
    };
    const isNewer = () => newer.value !== null;

    /** Why an action is currently refused, or null. The server re-checks every decision. */
    function blockedReason(id) {
        if (status.value !== 'ready') return TEXT.loading;
        if (isNewer()) return TEXT.wiedervorlage;
        if (!isOnline()) return TEXT.offline;
        if (id === 'release' && markers().length > 0) return TEXT.blockers;
        if (wf.state.busy) return TEXT.loading;
        if (id === 'accept' && !editor.lease.value.writable) {
            const lease = editor.lease.value;
            if (lease.mayAcquire === false) return TEXT.noReviewLease;
            return lease.status === 'foreign' ? TEXT.foreignAcceptance : TEXT.beginAcceptance;
        }
        return wf.blockedReason(id);
    }

    function actions() {
        return wf.visible()
            .filter((a) => VIEW_ACTIONS.includes(a.id))
            .sort((a, b) => VIEW_ACTIONS.indexOf(a.id) - VIEW_ACTIONS.indexOf(b.id))
            .map((a) => {
                const why = blockedReason(a.id);
                return { id: a.id, label: ACTION_LABELS[a.id], group: a.group, target: a.target, disabled: why !== null, why };
            });
    }

    /**
     * Acceptance panel model from GET acceptance-state: { state: offen | angenommen | zurueckgegeben |
     * wiedervorlage, label, current, reject_reason? }. "Required" comes from the acceptance policy.
     * The accepted revision is only named when the server says the accepted stand is the current one.
     */
    function acceptanceView() {
        const a = acceptance.value;
        if (!a || typeof a.state !== 'string') return null;
        const required = Boolean(policy.state.required);
        const cur = isNode(a.current) ? a.current : {};
        const view = { state: a.state, required, label: str(a.label), tone: 'info', acceptedRevision: null, moved: false, reason: null };
        if (a.state === 'angenommen') {
            view.label = TEXT.accepted;
            view.tone = 'success';
            view.acceptedRevision = str(cur.text_revision_id);
        } else if (a.state === 'wiedervorlage') {
            view.label = TEXT.toAccept;
            view.tone = 'warn';
            view.moved = true;
        } else if (a.state === 'zurueckgegeben') {
            view.label = TEXT.rejected;
            view.tone = 'danger';
            view.reason = str(a.reject_reason);
        } else if (a.state === 'offen') {
            view.label = required ? TEXT.toAccept : TEXT.noDecisionYet;
            view.tone = required ? 'warn' : 'info';
        }
        return view;
    }

    const readOnly = () => status.value === 'ready' && actions().length === 0;

    function revisionSummary() {
        const r = reviewed.value;
        return r ? { text: r.text, audio: r.audio, context: r.context } : { text: null, audio: null, context: null };
    }

    function confirmText(id) {
        const rev = revisionSummary().text;
        return TEXT.dictation + ' ' + dictationId + '.' + (rev ? ' Textrevision ' + rev + '.' : '') + ' ' + EFFECT[id];
    }

    // --- decisions: cancel first, it is used by load ---------------------------------
    function cancel() {
        confirming.value = null;
        reason.value = '';
        contentChecked.value = false;
        contextChecked.value = false;
        reasonInvalid.value = false;
        wf.cancel();
    }

    // --- loading -----------------------------------------------------------------
    async function load() {
        if (disposed) return fail('cancelled', '');
        status.value = 'loading';
        error.value = '';
        cancel();
        contextBinding.reset();
        const [res, acc, markerRes] = await Promise.all([
            scoped.request(path + '/review'),
            scoped.request(path + '/acceptance-state'),
            scoped.request(markerPath),
            editor.load({ discard: true, loadTemplates: false }),
        ]);
        if (disposed) return fail('cancelled', '');
        acceptance.value = acc && acc.outcome === 'ok' && isNode(acc.data) ? acc.data : null;
        // The acceptance state uses the same view right; a refusal there is the neutral denied state.
        if (acc && acc.outcome === 'permission') res.outcome = 'permission';
        if (!res || res.outcome !== 'ok') {
            const denied = Boolean(res) && res.outcome === 'permission';
            const none = Boolean(res) && res.status === 404;
            status.value = denied ? 'denied' : (none ? 'none' : 'error');
            review.value = null;
            reviewed.value = null;
            acceptance.value = null;
            wf.load(null);
            return fail(denied ? 'denied' : (none ? 'none' : 'failed'), denied ? TEXT.denied : (none ? TEXT.noReview : TEXT.failed));
        }
        const data = res.data || {};
        review.value = data;
        const b = data.binding || {};
        const head = str(editor.textRevisionId.value);
        const bound = str(b.text_revision_id);
        const snapshot = markerRes?.outcome === 'ok' ? markerRes.data : null;
        markerState.value = snapshot?.text_revision_id === (bound || head) && Array.isArray(snapshot?.review_markers)
            ? snapshot.review_markers : null;
        reviewed.value = {
            text: bound || head,
            audio: str(b.audio_revision_id) || str(editor.audio.value.revisionId),
            context: str(b.context_revision_id),
        };
        // The review binds the revision the server names; a different text head is a newer revision.
        newer.value = bound && head && bound !== head ? { revisionId: head } : null;
        wf.load(toWorkflowRow(dictationId, data));
        // The existing capture offers itself only where the server has it (GET context).
        await Promise.all([alignment.refresh(), policy.load(dictationId),
            wf.releaseMissing().includes('case_context') && data.can_capture_context === true ? contextBinding.load() : null]);
        if (disposed) return fail('cancelled', '');
        status.value = 'ready';
        return { ok: true };
    }

    /** Re-reads the current text revision. A different one than reviewed is a Wiedervorlage. */
    async function checkNewer() {
        if (disposed || !reviewed.value) return isNewer();
        const res = await scoped.request(path + '/correction');
        if (disposed || !res || res.outcome !== 'ok' || !res.data) return isNewer();
        const head = str(res.data.text_revision_id);
        if (head && reviewed.value.text && head !== reviewed.value.text) newer.value = { revisionId: head };
        return isNewer();
    }

    async function confirmMarker(id) {
        const lease = editor.lease.value;
        if (disposed || markerBusy.value || !isOnline() || isNewer() || !lease.writable
                || !markerState.value?.some((marker) => marker.id === id)) return false;
        markerBusy.value = true;
        try {
            const res = await scoped.request(markerPath + '/' + encodeURIComponent(id) + '/confirm', {
                method: 'POST', idempotencyKey: id,
                body: { expected_text_revision_id: reviewed.value.text, lease_generation: lease.generation },
            });
            await load();
            if (res.outcome !== 'ok' && !disposed) {
                error.value = res.message || TEXT.markerFailed;
                opts.onMarkerError?.(error.value);
            }
            return res.outcome === 'ok';
        } finally {
            markerBusy.value = false;
        }
    }

    // --- decisions -----------------------------------------------------------------
    /** Opens the confirmation. Every action, including Freigeben, needs it. */
    async function request(id) {
        if (disposed || !VIEW_ACTIONS.includes(id)) return fail('unknown', '');
        if (!wf.state.allowed.includes(id)) return fail('permission', TEXT.denied);
        const early = blockedReason(id);
        if (early) return fail('blocked', early);
        if (await checkNewer()) return fail('newer', TEXT.newerRevision);
        confirming.value = id;
        error.value = '';
        reasonInvalid.value = false;
        return { ok: true };
    }

    async function confirm() {
        const id = confirming.value;
        if (!id) return fail('none', '');
        const early = blockedReason(id);
        if (early) { error.value = early; return fail('blocked', early); }
        if (id === 'reject' && !reason.value.trim()) {
            error.value = TEXT.reasonRequired;
            reasonInvalid.value = true;
            if (typeof opts.focusReason === 'function') opts.focusReason();
            return fail('reason', TEXT.reasonRequired);
        }
        if (id === 'release' && !(contentChecked.value && contextChecked.value)) {
            error.value = TEXT.unconfirmed;
            return fail('unconfirmed', TEXT.unconfirmed);
        }
        // A save that landed after the page was opened blocks the decision before anything is sent.
        if (await checkNewer()) { error.value = TEXT.newerRevision; return fail('newer', TEXT.newerRevision); }
        if (disposed) return fail('cancelled', '');
        lastCall = null;
        let confirmed = null;
        if (ACTIONS[id].confirm) {
            wf.request(id);
            wf.state.reason = reason.value;
            wf.state.confirmedContent = contentChecked.value;
            wf.state.confirmedContext = contextChecked.value;
            confirmed = await wf.confirm();
        } else {
            wf.request(id);
        }
        const res = ACTIONS[id].confirm ? confirmed : (lastCall ? await lastCall : null);
        await Promise.resolve();
        await Promise.resolve();
        if (disposed) return fail('cancelled', '');
        if (!res) {
            error.value = wf.state.error || '';
            return fail('not_sent', error.value);
        }
        if (res.outcome === 'ok') {
            const done = { ok: true, action: id, data: res.data };
            confirming.value = null;
            reason.value = '';
            if (id === 'archive' && res.data?.applied === true && res.data.status === 'zu_archivieren') {
                wf.load(null);
                status.value = 'archived';
                if (editor.lease.value.writable) await editor.release();
            } else {
                await load();
            }
            return done;
        }
        const conflict = wf.state.stale || res.outcome === 'conflict';
        if (conflict && !newer.value) newer.value = { revisionId: null };
        error.value = conflict ? TEXT.conflict : (res.message || TEXT.failed);
        return fail(conflict ? 'conflict' : (res.outcome || 'failed'), error.value);
    }

    // --- player ---------------------------------------------------------------------
    const audioListeners = [];
    function unbindAudio() {
        for (const [n, name, fn] of audioListeners.splice(0)) if (typeof n.removeEventListener === 'function') n.removeEventListener(name, fn);
    }
    function bindAudio(node) {
        const el = isNode(node) ? node : null;
        if (disposed || el === audioEl.value) return;
        unbindAudio();
        audioEl.value = el;
        if (el && typeof el.addEventListener === 'function') {
            const fn = () => { alignment.highlightAt(Number.isFinite(el.currentTime) ? el.currentTime : 0); };
            el.addEventListener('timeupdate', fn);
            audioListeners.push([el, 'timeupdate', fn]);
        }
    }

    const start = () => load();

    function close() {
        if (disposed) return false;
        if (typeof opts.onClose === 'function') opts.onClose({ dictationId });
        return true;
    }
    function correct() {
        if (disposed) return false;
        if (typeof opts.onCorrect === 'function') opts.onCorrect({ dictationId });
        return true;
    }

    /** Stops requests and listeners and clears all clinical data held in memory. */
    function dispose() {
        if (disposed) return;
        disposed = true;
        unbindAudio();
        audioEl.value = null;
        alignment.dispose();
        contextBinding.dispose();
        if (editor.lease.value.writable) void editor.release();
        editor.dispose();
        wf.cancel();
        wf.load(null);
        policy.reset();
        review.value = null;
        markerState.value = null;
        reviewed.value = null;
        acceptance.value = null;
        editor.text.value = '';
        reason.value = '';
        status.value = 'idle';
    }

    return {
        vue: V, api, editor, alignment, wf, policy, contextBinding,
        status, review, reviewed, acceptance, newer, confirming, reason, contentChecked, contextChecked, error, reasonInvalid, audioEl,
        dictationId, markers, isNewer, blockedReason, actions, acceptanceView, readOnly, revisionSummary, confirmText,
        start, load, checkNewer, request, confirm, confirmMarker, markerBusy, cancel, bindAudio, close, correct, dispose,
        client: scoped, text: TEXT,
    };
}

/** Presentation of the available actions. The controller still decides whether each command may run. */
export function reviewProgress({ actions, lease, review, acceptance, policy, confirming, newer, offline, capture = false }) {
    const accept = actions.find((action) => action.id === 'accept');
    const release = actions.find((action) => action.id === 'release');
    const needsLease = actions.some((action) => ['accept', 'reject', 'release'].includes(action.id));
    const canBegin = needsLease && lease.mayAcquire === true && ['idle', 'error', 'lost'].includes(lease.status);
    const finished = review?.status === 'fertiggestellt';
    const accepted = !newer && (acceptance?.state === 'angenommen' || (!acceptance && review?.status === 'abgenommen'));
    const waitingForAcceptance = review?.status === 'abzunehmen' || acceptance?.moved;
    const skipsAcceptance = !newer && !accepted && !waitingForAcceptance && (release || (policy.loaded && !policy.required));
    const started = lease.writable || (accepted && !needsLease) || finished;
    const why = (action) => ({
        [TEXT.blockers]: TEXT.blockersHint,
        [TEXT.wiedervorlage]: TEXT.newerRevision,
        [TEXT.loading]: 'Bitte warten Sie, bis der aktuelle Vorgang abgeschlossen ist.',
    }[action?.why] || action?.why);
    const releaseWhy = why(release) || (release && !lease.writable ? 'Beginnen Sie zuerst mit der Prüfung.' : null);
    const primary = newer ? 'reload'
        : confirming ? 'confirm'
        : canBegin && !offline ? 'begin'
        : accept && !accept.disabled ? 'accept'
        : release && !releaseWhy ? 'release'
        : capture && lease.writable && !offline ? 'context'
        : null;
    return {
        accept, release, primary, canBegin, started, accepted, finished,
        startMessage: started ? (finished ? 'Die Prüfung ist abgeschlossen.' : 'Die Prüfung wurde begonnen.')
            : canBegin && lease.status === 'idle' && !offline ? 'Lesen Sie den Text und hören Sie bei Bedarf das Diktat an.'
            : offline ? TEXT.offline : lease.mayAcquire === false || !needsLease ? TEXT.noReviewLease : lease.message,
        acceptanceWhy: (newer ? TEXT.newerRevision : why(accept)) || (waitingForAcceptance
            ? 'Eine berechtigte Person muss diese Fassung noch abnehmen.'
            : 'Die Fassung liegt noch nicht zur Abnahme vor.'),
        acceptanceResult: accepted ? 'Diese Fassung wurde abgenommen.'
            : skipsAcceptance ? 'Für diese Fassung ist keine Zusatzabnahme nötig.' : null,
        releaseWhy: releaseWhy || (waitingForAcceptance
            ? 'Die Fassung muss zuerst abgenommen werden.'
            : 'Fertigstellen ist für Sie in diesem Arbeitsstand nicht verfügbar.'),
    };
}

const FOCUS = { '--focus-outline': FOCUS_INDICATOR.outline, '--focus-offset': FOCUS_INDICATOR.outlineOffset };
const box = (name) => {
    const s = surfaceFor(name);
    return { background: s.background, color: s.color, border: '1px solid ' + s.border };
};

const BODY_PROPS = {
    client: { type: Object, default: null },
    dictationId: { type: String, required: true },
    currentUser: { type: Object, required: true },
    vue: { type: Object, default: null },
};

const ReviewBody = {
    name: 'ClinicReviewBody',
    components: { ClinicPlayer, FinishOptions },
    props: BODY_PROPS,
    emits: ['close', 'correct'],
    setup(props, ctx) {
        const V = props.vue || globalThis.Vue;
        if (!V) throw new Error('Vue is required to mount the review view');
        const emit = (name) => () => { if (ctx && typeof ctx.emit === 'function') ctx.emit(name); };
        const online = V.ref(globalThis.navigator?.onLine !== false);
        const updateOnline = () => { online.value = globalThis.navigator?.onLine !== false; };
        let reasonNode = null;
        const c = createReviewViewController({
            client: props.client || undefined,
            dictationId: props.dictationId,
            currentUser: props.currentUser,
            vue: props.vue || undefined,
            isOnline: () => online.value,
            onClose: emit('close'),
            onCorrect: emit('correct'),
            onMarkerError: alertDialog,
            focusReason: () => { if (reasonNode && typeof reasonNode.focus === 'function') reasonNode.focus(); },
        });
        V.onMounted(() => {
            globalThis.addEventListener('online', updateOnline);
            globalThis.addEventListener('offline', updateOnline);
            c.start();
        });
        V.onBeforeUnmount(() => {
            globalThis.removeEventListener('online', updateOnline);
            globalThis.removeEventListener('offline', updateOnline);
            c.dispose();
        });
        const a = c.alignment;
        const actions = V.computed(c.actions);
        const progress = V.computed(() => reviewProgress({
            actions: actions.value, lease: c.editor.lease.value, review: c.review.value,
            acceptance: c.acceptanceView(), policy: c.policy.state, confirming: c.confirming.value,
            newer: c.isNewer(), offline: !online.value,
            capture: c.wf.releaseMissing().includes('case_context') && c.contextBinding.state.available,
        }));
        const contextDialog = V.ref(null);
        let contextButton = null;
        function openContext(event) {
            contextButton = event.currentTarget;
            contextDialog.value.showModal();
        }
        function closeContext() {
            if (c.contextBinding.state.busy) return;
            contextDialog.value?.close();
            contextButton?.focus();
        }
        async function bindContext() {
            if (!await c.contextBinding.bind()) return;
            // Reloading the review state has replaced the dialog; continue at the next step.
            await V.nextTick();
            panel.value?.querySelector('button.primary:not(:disabled)')?.focus();
        }
        const panel = V.ref(null);
        const reloadButton = V.ref(null);
        const decisionDialog = V.ref(null);
        const deciding = V.ref(false);
        let decisionButton = null;
        async function beginReview() {
            const lease = await c.editor.acquire();
            await V.nextTick();
            if (lease.writable) panel.value?.querySelector('button.primary:not(:disabled)')?.focus();
        }
        async function openDecision(id, event) {
            decisionButton = event.currentTarget;
            const result = await c.request(id);
            await V.nextTick();
            if (result.ok) decisionDialog.value?.showModal();
            else if (c.isNewer()) reloadButton.value?.focus();
        }
        async function closeDecision() {
            if (deciding.value) return;
            decisionDialog.value?.close();
            c.cancel();
            await V.nextTick();
            if (c.isNewer()) reloadButton.value?.focus();
            else decisionButton?.focus();
        }
        async function confirmDecision() {
            if (deciding.value) return;
            deciding.value = true;
            try {
                const result = await c.confirm();
                if (result.ok) decisionDialog.value?.close();
                await V.nextTick();
                if (result.ok) panel.value?.querySelector('button.primary:not(:disabled)')?.focus();
                else if (c.isNewer()) decisionDialog.value?.querySelector('[autofocus]')?.focus();
            } finally {
                deciding.value = false;
            }
        }
        let finishOptions = null;
        const { state: keyBindings } = useKeyBindings(V, c.client, () => props.currentUser.id);
        const onFinishKeydown = (event) => {
            event.stopPropagation();
            finishOptions?.onKeydown(event);
            event.preventDefault();
        };
        const onViewKeydown = (event) => {
            const doc = event.currentTarget?.ownerDocument;
            if (!doc?.hasFocus?.()) return;
            if (event.key === 'F5' && !event.altKey && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
                onFinishKeydown(event);
                return;
            }
            // The chord only opens the dialog. Release still needs both confirmations; F5 stays the fixed path.
            if (event.target?.closest?.('dialog[open], [role="alertdialog"]')) return;
            if (dispatchBinding(event, event.currentTarget, keyBindings.bindings, {
                finish: () => { finishOptions?.open(); },
            })) event.stopPropagation();
        };
        const finishWorkflow = {
            ...c.wf,
            async confirm() {
                const why = c.blockedReason('release');
                if (why || await c.checkNewer()) {
                    c.wf.state.error = why || TEXT.newerRevision;
                    return null;
                }
                return c.wf.confirm();
            },
        };
        const styleFor = (seg) => {
            const word = a.currentWord.value;
            if (word && seg.linkId === word.id) return box('processing');
            if (seg.flagged) { const w = surfaceFor('warning'); return { background: w.background, color: w.color }; }
            return {};
        };
        return {
            c, FOCUS, styleFor, TEXT, EFFECT, wf: c.wf, finishWorkflow, onFinishKeydown, onViewKeydown,
            contextDialog, openContext, closeContext, bindContext, binding: c.contextBinding,
            actions, progress, panel, reloadButton, decisionDialog, deciding, beginReview, openDecision, closeDecision, confirmDecision,
            setFinishOptions: (view) => { finishOptions = view; },
            status: c.status, review: c.review, newer: c.newer, confirming: c.confirming, reason: c.reason, error: c.error,
            markerBusy: c.markerBusy,
            reasonInvalid: c.reasonInvalid,
            audio: c.editor.audio, manual: c.editor.manual, lease: c.editor.lease,
            segments: a.segments, currentWord: a.currentWord,
            setReasonNode: (n) => { reasonNode = n; },
        };
    },
    template: `
<section class="clinic-review-view v8-page" data-testid="clinic-review-view" aria-labelledby="crv-title" :aria-busy="status === 'loading' ? 'true' : 'false'"
         @keydown.capture="onViewKeydown">
  <nav class="breadcrumb" aria-label="Pfad"><span>Ploudrli</span><i data-clinic-icon="breadcrumb" aria-hidden="true"></i><span>Arbeitsliste</span></nav>
  <div class="pagehead">
    <h1 id="crv-title" style="${H1}">{{ TEXT.title }}</h1>
    <div class="head-actions">
      <button type="button" class="button" :style="FOCUS" data-testid="correct" @click="c.correct()">{{ TEXT.correct }}</button>
      <button type="button" class="button quiet" :style="FOCUS" data-testid="close" @click="c.close()">{{ TEXT.close }}</button>
    </div>
  </div>
  <p class="visually-hidden" id="crv-keys">{{ TEXT.keys }}</p>
  <div v-if="status === 'loading'" class="state-box" role="status" aria-live="polite" data-testid="loading-state">{{ TEXT.loading }}</div>
  <div v-if="status === 'archived'" class="state-box">
    <p role="status">{{ TEXT.archived }}</p>
    <a class="button" href="/#/archiv">{{ TEXT.openArchive }}</a>
  </div>
  <p v-if="status === 'none'" class="empty" role="note" data-testid="no-review">{{ TEXT.noReview }}</p>
  <p v-if="status === 'denied'" role="alert" class="note warning" data-testid="denied">{{ TEXT.denied }}</p>
  <div v-if="status === 'error'" role="alert" class="cl-alert" data-testid="load-error">
    <span>{{ TEXT.failed }}</span>
    <button type="button" class="button primary" :style="FOCUS" @click="c.load()">{{ TEXT.retry }}</button>
  </div>

  <template v-if="status === 'ready'">
    <div v-if="newer" role="alert" class="note warning" style="margin: 0 0 16px" data-testid="wiedervorlage">
      <strong>{{ TEXT.wiedervorlage }}</strong> {{ TEXT.newerRevision }}
      <button ref="reloadButton" type="button" class="button primary" data-testid="reload" @click="c.load()">{{ TEXT.reload }}</button>
    </div>

    <dl v-if="review.author_name || review.pool_name || review.corrected_by_name" class="metadata" :aria-label="TEXT.head" data-testid="head">
      <div v-if="review.author_name"><dt>{{ TEXT.author }}</dt><dd>{{ review.author_name }}</dd></div>
      <div v-if="review.pool_name"><dt>{{ TEXT.pool }}</dt><dd>{{ review.pool_name }}</dd></div>
      <div v-if="review.corrected_by_name"><dt>{{ TEXT.correctedBy }}</dt><dd>{{ review.corrected_by_name }}</dd></div>
    </dl>

    <section v-if="c.markers().length" class="note warning" style="margin: 0 0 16px" :aria-label="TEXT.blockers" data-testid="blockers">
      <h3 style="${H3}">{{ TEXT.blockers }} ({{ c.markers().length }})</h3>
      <p>{{ TEXT.blockersHint }}</p>
      <ul role="list" style="margin: 0; padding-left: 18px; list-style: disc">
        <li v-for="b in c.markers()" :key="b.id">
          {{ b.label }}<template v-if="b.anchor_offset != null"> · Stelle {{ b.anchor_offset + 1 }}</template>
          <button v-if="b.anchor_offset != null && lease.writable" type="button" class="button secondary"
                  :style="FOCUS" :disabled="markerBusy || !!newer"
                  :aria-label="TEXT.confirmMarker + ' ' + b.label + ', Stelle ' + (b.anchor_offset + 1)"
                  @click="c.confirmMarker(b.id)">{{ TEXT.confirmMarker }}</button>
        </li>
      </ul>
    </section>

    <div class="mb-4">
      <ClinicPlayer v-if="audio.status === 'ready' && audio.src" :key="audio.src" :src="audio.src"
                    :media-label="TEXT.audio" @media="c.bindAudio" data-testid="player" />
      <p v-else-if="audio.status !== 'ready' && audio.status !== 'idle' && audio.status !== 'loading'"
         class="hint" role="note" data-testid="player">{{ audio.message }}</p>
    </div>

    <div class="grid">
      <section class="panel" :aria-label="TEXT.changes">
        <h2 style="${H2}">{{ TEXT.text }}</h2>
        <div data-testid="review-text">
          <p v-if="manual" class="hint" role="note">{{ TEXT.manual }}</p>
          <p class="revision" role="group" :aria-label="TEXT.text" style="white-space: pre-wrap; margin: 0 0 18px">
            <template v-for="seg in segments" :key="seg.start">
              <span v-if="seg.aligned" role="button" tabindex="0" :data-start="seg.start" :aria-label="TEXT.wordAria + ': ' + seg.text"
                    :aria-current="currentWord && currentWord.id === seg.linkId ? 'true' : null" :style="{ ...FOCUS, ...styleFor(seg) }"
                    @click="c.alignment.seekToSegment(seg)" @keydown.enter.prevent="c.alignment.seekToSegment(seg)"
                    @keydown.space.prevent="c.alignment.seekToSegment(seg)">{{ seg.text }}</span>
              <span v-else :data-start="seg.start" :data-unaligned="seg.flagged || seg.unavailable ? 'true' : null"
                    :title="seg.flagged ? TEXT.unaligned : null" :style="styleFor(seg)">{{ seg.text }}</span>
            </template>
          </p>
        </div>
      </section>

      <div class="stack">
        <section ref="panel" class="panel review-progress" aria-labelledby="crv-progress" data-testid="actions">
          <h2 id="crv-progress">Schritte zur Freigabe</h2>
          <ol class="review-steps" role="list" aria-labelledby="crv-progress">
            <li :aria-current="progress.primary === 'begin' ? 'step' : null">
              <h3><span aria-hidden="true">1. </span>Prüfung beginnen</h3>
              <p v-if="progress.started"><span class="review-step-check" data-clinic-icon="success" aria-hidden="true"></span> {{ progress.startMessage }}</p>
              <p v-if="lease.writable && lease.message && !progress.finished" class="hint" role="status">{{ lease.message }}</p>
              <div v-if="!progress.started" role="group" aria-label="Bearbeitungssperre">
                <p role="status">{{ progress.startMessage }}</p>
                <button v-if="progress.canBegin" type="button" class="button" :class="{primary: progress.primary === 'begin'}"
                        :disabled="progress.primary !== 'begin'"
                        @click="beginReview" data-testid="begin-review">Prüfung beginnen</button>
              </div>
            </li>
            <li :aria-current="progress.primary === 'accept' || confirming === 'accept' ? 'step' : null">
              <h3><span aria-hidden="true">2. </span>Fassung abnehmen</h3>
              <p v-if="progress.acceptanceResult"><span v-if="progress.accepted" class="review-step-check" data-clinic-icon="success" aria-hidden="true"></span> {{ progress.acceptanceResult }}</p>
              <p v-else-if="!progress.accept || progress.accept.disabled" id="crv-why-accept">{{ progress.acceptanceWhy }}</p>
              <p v-else>Wenn der Text stimmt, geben Sie diese Fassung frei.</p>
              <button v-if="progress.accept" type="button" class="button" data-action="accept"
                      :class="{primary: progress.primary === 'accept'}" :disabled="progress.accept.disabled || !!confirming"
                      :aria-describedby="progress.accept.disabled && !progress.acceptanceResult ? 'crv-why-accept' : null"
                      @click="openDecision('accept', $event)">{{ progress.accept.label }}</button>
            </li>
            <li :aria-current="progress.primary === 'release' ? 'step' : null">
              <h3><span aria-hidden="true">3. </span>Diktat fertigstellen</h3>
              <p v-if="progress.finished"><span class="review-step-check" data-clinic-icon="completed" aria-hidden="true"></span> Das Diktat ist fertiggestellt.</p>
              <p v-else-if="!progress.release || progress.release.disabled || !lease.writable" id="crv-why-release">{{ progress.releaseWhy }}</p>
              <p v-else>Bestätigen Sie im nächsten Fenster den Inhalt und den Fallkontext.</p>
              <p v-if="wf.releaseMissing().includes('audio')" class="hint">{{ TEXT.audioHelp }}</p>
              <p v-if="wf.releaseMissing().includes('reviewed_text')" class="hint">{{ TEXT.textHelp }}</p>
              <template v-if="wf.releaseMissing().includes('case_context')">
                <p v-if="review.can_capture_context !== true" class="hint" data-testid="context-help">{{ TEXT.contextNotAllowed }}</p>
                <p v-else-if="!binding.state.available" class="hint" data-testid="context-help">{{ TEXT.contextUnavailable }}</p>
                <template v-else>
                  <p v-if="!lease.writable" class="hint" id="crv-context-start">{{ TEXT.contextNeedsStart }}</p>
                  <button type="button" class="button" :class="{primary: progress.primary === 'context'}" data-testid="capture-context"
                          :disabled="!lease.writable || !!confirming || !!newer" :aria-describedby="!lease.writable ? 'crv-context-start' : null"
                          @click="openContext">{{ TEXT.captureContext }}</button>
                </template>
              </template>
              <p v-if="binding.state.message && !binding.state.error" role="status">{{ binding.state.message }}</p>
              <FinishOptions v-if="progress.release" :ref="setFinishOptions" :workflow="finishWorkflow" :client="c.client" :vue="vue"
                             :primary="progress.primary === 'release'"
                             :disabled="progress.release.disabled || !lease.writable || !!confirming"
                             :described-by="progress.release.disabled || !lease.writable ? 'crv-why-release' : null" @finished="c.close()" />
            </li>
          </ol>
          <p v-if="c.readOnly()" class="note" role="note" data-testid="read-only">{{ TEXT.readOnly }}</p>
          <p v-if="review.context_trusted === false" class="note warning">{{ TEXT.contextMissing }}</p>
          <div class="actions" v-if="actions.some(a => a.id === 'reject' || a.id === 'archive')">
            <template v-for="a in actions" :key="a.id">
              <button v-if="a.id === 'reject' || a.id === 'archive'" type="button" class="button"
                      :disabled="a.disabled || !!confirming" :data-action="a.id" :aria-describedby="a.why ? 'crv-why-' + a.id : null"
                      @click="openDecision(a.id, $event)">{{ a.label }}</button>
              <p v-if="(a.id === 'reject' || a.id === 'archive') && a.why" :id="'crv-why-' + a.id" class="hint">{{ a.why }}</p>
            </template>
          </div>
          <dialog ref="decisionDialog" class="clinic-dialog" role="alertdialog" aria-labelledby="crv-confirm"
                  data-testid="confirm-form" @cancel.prevent="closeDecision">
            <header class="clinic-dialog__head"><h2 id="crv-confirm" class="clinic-dialog__title">
              <span aria-hidden="true">{{ EFFECT[confirming] }}</span>
              <span class="sr-only">{{ c.confirmText(confirming) }}</span>
            </h2></header>
            <form @submit.prevent="confirmDecision" :aria-busy="deciding">
            <div class="clinic-dialog__body">
            <div v-if="confirming === 'reject'" style="${FIELD}">
              <label style="${LABEL}" for="crv-reason">{{ TEXT.reason }}</label>
              <textarea style="${TEXTAREA}" id="crv-reason" :ref="setReasonNode" v-model="reason" maxlength="2000"
                        :aria-invalid="reasonInvalid ? 'true' : 'false'" aria-describedby="crv-error" data-testid="reason"></textarea>
            </div>
            <p id="crv-error" role="alert" class="clinic-dialog__error" data-testid="error">{{ error }}</p>
            </div>
            <footer class="clinic-dialog__foot"><div class="clinic-dialog__actions">
              <button type="button" class="button" autofocus :aria-disabled="deciding" data-testid="cancel" @click="closeDecision">{{ TEXT.cancel }}</button>
              <button type="submit" class="button accent" :disabled="deciding || wf.state.busy || !!newer" data-testid="confirm">{{ TEXT.confirm }}</button>
            </div></footer>
            </form>
          </dialog>
        </section>

        <dialog ref="contextDialog" class="clinic-dialog" aria-labelledby="crv-context-title" data-testid="context-dialog"
                @cancel.prevent="closeContext">
          <header class="clinic-dialog__head">
            <div class="clinic-dialog__titles"><h2 id="crv-context-title" class="clinic-dialog__title">{{ TEXT.captureContext }}</h2></div>
            <button type="button" class="button clinic-dialog__close" aria-label="Dialog schliessen" :disabled="binding.state.busy" @click="closeContext"><i data-clinic-icon="close" aria-hidden="true"></i></button>
          </header>
          <form :aria-busy="binding.state.busy" @submit.prevent="bindContext">
            <div class="clinic-dialog__body">
              <p>Simulation (MockKIS, nur Staging)</p>
              <div class="clinic-dialog__field">
                <label for="crv-case">Synthetische Fallnummer</label>
                <input id="crv-case" class="input" v-model="binding.state.input" type="text" autofocus autocomplete="off"
                       spellcheck="false" placeholder="SYN-0001" maxlength="12" :disabled="binding.state.busy">
              </div>
              <p v-if="!binding.writable() && !binding.state.blocked" role="status">Bearbeitung zuerst anfordern. Dazu «Übernehmen und bearbeiten» wählen.</p>
              <p v-if="binding.state.message && binding.state.error" class="clinic-dialog__error" role="alert">{{ binding.state.message }}</p>
            </div>
            <footer class="clinic-dialog__foot">
              <div class="clinic-dialog__actions">
                <button type="button" class="button" :disabled="binding.state.busy" @click="closeContext">{{ TEXT.cancel }}</button>
                <button v-if="binding.state.blocked" type="button" class="button accent" @click="binding.refresh()">{{ TEXT.reload }}</button>
                <button v-else type="submit" class="button accent" :disabled="binding.state.busy || !binding.writable()">Fallnummer verknüpfen</button>
              </div>
            </footer>
          </form>
        </dialog>

        <details class="panel">
          <summary class="button">{{ TEXT.evidence }}</summary>
          <dl class="keyvalues" data-testid="revisions">
            <div><dt>{{ TEXT.dictation }}</dt><dd data-testid="dictation-id">{{ c.dictationId }}</dd></div>
            <div><dt>{{ TEXT.textRevision }}</dt><dd data-testid="reviewed">{{ c.revisionSummary().text || TEXT.noValue }}</dd></div>
            <div><dt>{{ TEXT.audioRevision }}</dt><dd>{{ c.revisionSummary().audio || TEXT.noValue }}</dd></div>
            <div><dt>{{ TEXT.contextRevision }}</dt><dd>{{ c.revisionSummary().context || TEXT.noValue }}</dd></div>
            <div><dt>{{ TEXT.acceptance }}</dt><dd data-testid="rule">{{ c.policy.state.required ? TEXT.required : TEXT.notRequired }}</dd></div>
          </dl>
          <p v-if="review.context_trusted" class="hint" style="margin-top: 12px">{{ TEXT.contextTrusted }}</p>
          <div v-if="c.acceptanceView()" role="group" :aria-label="TEXT.acceptance" data-testid="acceptance">
            <p class="text-status review-acceptance-status">
              <span>{{ TEXT.acceptance }}</span>
              <span class="tag" :data-tone="c.acceptanceView().tone" data-testid="acceptance-state" :data-state="c.acceptanceView().state">{{ c.acceptanceView().label }}</span>
            </p>
            <p class="hint" data-testid="acceptance-required">{{ c.acceptanceView().required ? TEXT.required : TEXT.notRequired }}</p>
            <p v-if="c.acceptanceView().acceptedRevision" class="hint" data-testid="acceptance-revision">{{ TEXT.acceptedRevision }}: {{ TEXT.textRevision }} {{ c.acceptanceView().acceptedRevision }}</p>
            <p v-if="c.acceptanceView().moved" class="note warning" data-testid="acceptance-moved">{{ TEXT.movedSince }}</p>
            <p v-if="c.acceptanceView().reason" class="hint" data-testid="acceptance-reason"><strong>{{ TEXT.rejectReason }}:</strong> {{ c.acceptanceView().reason }}</p>
          </div>
          <h3 style="${H3}; margin-top: 16px">{{ TEXT.decisions }}</h3>
          <ul v-if="c.policy.state.decisions.length" class="timeline" role="list">
            <li v-for="(d, i) in c.policy.state.decisions" :key="i"><strong>{{ d.label }}</strong><p>{{ d.actorName }}<span v-if="d.reason"> · {{ d.reason }}</span></p></li>
          </ul>
          <p v-else class="hint">{{ TEXT.noDecisions }}</p>
        </details>
      </div>
    </div>
  </template>
</section>`,
};

export const ReviewView = {
    name: 'ClinicReviewView',
    components: { ReviewBody },
    props: BODY_PROPS,
    emits: ['close', 'correct'],
    template: `<ReviewBody :key="dictationId" :client="client" :dictation-id="dictationId" :current-user="currentUser"
        :vue="vue" @close="$emit('close')" @correct="$emit('correct')" />`,
};

export function registerReviewView(app) {
    app.component('clinic-review-view', ReviewView);
    return app;
}
