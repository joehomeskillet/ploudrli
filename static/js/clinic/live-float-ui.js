/**
 * Floating dictation control window (Webalternative zu WG-LIVE-007, WG-LIVE-002, WG-EXP-007).
 *
 * Uses the browser's Document Picture-in-Picture API (`window.documentPictureInPicture`)
 * on desktop to keep a compact control window above other applications.
 *
 * Privacy and scope rules:
 * - Never displays clinical dictation text, phrases or partial transcripts.
 * - Shows only the bound draft/dictation label, recording status, one primary
 *   recording action (DM-06) and «Text kopieren» via the existing clipboard path
 *   (compose-output.js + clipboard-ui.js).
 * - Opens only on explicit user click; one floating window per tab; closes with
 *   the tab or view.
 * - No new server endpoint; no browser extension, native messaging or localhost bridge.
 */

import { capabilities } from './clipboard-ui.js';
import { createOutputViewController } from './compose-output.js';

export const LIVE_FLOAT_VERSION = 1;

export const TEXT = Object.freeze({
    open: 'Schwebendes Fenster öffnen',
    close: 'Schwebendes Fenster schliessen',
    title: 'Live-Diktat',
    unsupported: 'Dieser Browser kann kein schwebendes Fenster öffnen.',
    openFailed: 'Das schwebende Fenster konnte nicht geöffnet werden.',
    scopeNote: 'Browserfenster dieser Seite. Keine Steuerung fremder Programme.',
    dictation: 'Diktat',
    boundPrefix: 'Gebunden: ',
    boundUncertainPrefix: 'Bindung nicht bestätigt: ',
    unbound: 'Kein Entwurf gebunden',
    statusLabel: 'Aufnahmestatus',
    ready: 'Bereit zum Diktieren',
    start: 'Aufnahme starten',
    bindAndStart: 'Zum Diktieren binden',
    pause: 'Aufnahme pausieren',
    continueRecording: 'Aufnahme fortsetzen',
    reconnect: 'Verbindung wiederherstellen',
    copy: 'Text kopieren',
    copying: 'Wird kopiert …',
    copyRetry: 'Ergebnis erneut melden',
    copyReload: 'Erneut prüfen',
    copyChecking: 'Kopiermöglichkeit wird geprüft …',
    copyLoadFailed: 'Kopiermöglichkeit konnte nicht geladen werden.',
    copyNotReleased: 'Text kopieren steht bereit, sobald eine freigegebene Fassung vorliegt. Freigeben: «Prüfen und Freigeben», dann «Fertigstellen».',
    copyForbidden: 'Keine Berechtigung zum Kopieren.',
    copyUnavailable: 'Dieser Browser unterstützt das Kopieren in dieser Form nicht.',
    readOnly: 'Nur ansehen',
    busy: 'Bitte warten …',
});

const LOCAL_CSS_ID = 'clinic-v8-live-float-local';
const LOCAL_CSS = `
.v8-ui .clinic-live-view .live-float-control {
  display: inline-flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--ui-space-2);
}
.v8-ui .clinic-live-view .live-float-button {
  min-width: var(--ui-touch-min);
  min-height: var(--ui-touch-min);
}
.v8-ui .clinic-live-view .live-float-note {
  margin: 0;
  font-size: var(--ui-font-meta);
  line-height: var(--ui-line-body);
  color: var(--v8-text-2);
}
.v8-ui .clinic-live-view .live-float-error {
  margin: 0;
  font-size: var(--ui-font-meta);
  line-height: var(--ui-line-body);
  color: var(--ui-danger);
}
`;

const PIP_CSS = `
*, *::before, *::after {
  box-sizing: border-box;
}
body {
  margin: 0;
  padding: var(--ui-space-2);
  background: var(--brand-canvas);
  color: var(--ui-text);
  font-family: var(--ui-font-sans);
  font-size: var(--ui-font-control);
  font-weight: var(--ui-weight-body);
  line-height: var(--ui-line-body);
}
/* All buttons stay visible without scrolling in 340×320: compact head and status, messages last. */
.live-float-shell {
  display: grid;
  gap: var(--ui-space-2);
}
.live-float-header {
  display: grid;
  padding-bottom: var(--ui-space-1);
  border-bottom: var(--ui-border-width) solid var(--ui-border);
}
.live-float-title {
  margin: 0;
  font-size: var(--ui-font-h2);
  line-height: var(--ui-line-subheading);
  font-weight: var(--ui-weight-semibold);
  color: var(--ui-text);
}
.live-float-draft {
  margin: 0;
  font-size: var(--ui-font-meta);
  font-weight: var(--ui-weight-semibold);
  color: var(--ui-text);
  overflow: hidden;
  overflow-wrap: anywhere;
  white-space: nowrap;
  text-overflow: ellipsis;
}
.live-float-status-box {
  display: grid;
  gap: var(--ui-space-1);
  padding: var(--ui-space-2);
  border: var(--ui-border-width) solid var(--ui-border);
  border-radius: var(--ui-radius-sm);
  background: var(--ui-surface);
}
.live-float-status-box[data-tone="live"] {
  border-color: var(--brand-accent);
}
.live-float-status-box[data-tone="warning"] {
  background: var(--ui-warning-bg);
  color: var(--ui-warning);
}
.live-float-status-box[data-tone="error"] {
  background: var(--ui-danger-bg);
  color: var(--ui-danger);
}
.live-float-status-label {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}
.live-float-status-text {
  margin: 0;
  font-size: var(--ui-font-control);
  font-weight: var(--ui-weight-semibold);
}
.live-float-status-note {
  margin: 0;
  font-size: var(--ui-font-meta);
}
.live-float-actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--ui-space-2);
}
.live-float-actions > :not([data-testid="live-float-copy"], [data-testid="live-float-close"]) {
  grid-column: 1 / -1;
}
.live-float-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  min-width: var(--ui-touch-min);
  min-height: var(--ui-touch-min);
  padding: var(--ui-space-2) var(--ui-space-3);
  border: var(--ui-border-width) solid var(--ui-input-border-strong);
  border-radius: var(--ui-radius-sm);
  background: var(--ui-surface);
  color: var(--ui-text);
  font-family: inherit;
  font-size: var(--ui-font-control);
  font-weight: var(--ui-weight-semibold);
  line-height: 1.25;
  text-align: center;
  cursor: pointer;
}
.live-float-btn:hover:not(:disabled) {
  background: var(--ui-hover);
}
.live-float-btn:focus-visible {
  outline: var(--ui-focus-width) solid var(--ui-focus);
  outline-offset: var(--ui-focus-offset);
}
.live-float-btn:disabled {
  cursor: not-allowed;
  background: var(--ui-hover);
  color: var(--ui-text-muted);
  border-color: var(--ui-border);
}
.live-float-btn[hidden],
.live-float-status-note[hidden],
.live-float-copy-msg[hidden] {
  display: none;
}
.live-float-btn-primary {
  background: var(--brand-accent);
  border-color: var(--brand-accent);
  color: var(--ui-on-accent);
}
.live-float-btn-primary:hover:not(:disabled) {
  background: var(--ui-primary);
  border-color: var(--ui-primary);
  color: var(--ui-on-primary);
}
.live-float-copy-msg {
  margin: 0;
  font-size: var(--ui-font-meta);
  color: var(--ui-text-muted);
  overflow-wrap: anywhere;
}
.live-float-copy-msg[data-tone="success"] {
  color: var(--ui-success);
  font-weight: var(--ui-weight-semibold);
}
.live-float-copy-msg[data-tone="error"] {
  color: var(--ui-danger);
  font-weight: var(--ui-weight-semibold);
}
.live-float-copy-msg[data-tone="warning"] {
  color: var(--ui-warning);
  font-weight: var(--ui-weight-semibold);
}
`;

function ensureLocalCss(doc) {
    if (!doc?.head || doc.getElementById(LOCAL_CSS_ID)) return;
    const style = doc.createElement('style');
    style.id = LOCAL_CSS_ID;
    style.textContent = LOCAL_CSS;
    doc.head.appendChild(style);
}

/** Detect browser support for Document Picture-in-Picture without side effects. */
export function isDocumentPiPSupported(win = globalThis.window) {
    return Boolean(
        win
        && win.isSecureContext !== false
        && win.documentPictureInPicture
        && typeof win.documentPictureInPicture.requestWindow === 'function',
    );
}

/** Build the bound draft / dictation heading text without any clinical content. */
export function draftLabelForFloat(context = {}) {
    if (context.hasDraftSession) {
        const name = context.draftTitle ? String(context.draftTitle) : '';
        if (context.uncertain || (context.bound && context.phase === 'stale')) {
            return name ? TEXT.boundUncertainPrefix + name : TEXT.unbound;
        }
        if (context.bound && name) return TEXT.boundPrefix + name;
        return TEXT.unbound;
    }
    if (context.draftTitle) return String(context.draftTitle);
    return context.dictationId ? `${TEXT.dictation} ${context.dictationId}` : TEXT.title;
}

/** Map live view state to a single status announcement and semantic tone. */
export function statusLabelForFloat(state) {
    const phase = state?.phase || 'idle';
    const text = state?.announcement || TEXT.ready;
    const note = state?.note || '';
    let tone = 'normal';
    if (phase === 'live') tone = 'live';
    else if (phase === 'reconnecting' || phase === 'stale') tone = 'warning';
    else if (phase === 'error') tone = 'error';
    return { phase, text, note, tone };
}

/** Return the single primary recording action for the floating window (DM-06). */
export function primaryFloatAction(state, context = {}) {
    if (context.submitted) return null;
    if (context.hasDraftSession && context.uncertain && context.bound) return null;
    const phase = state?.phase || 'idle';
    const blocked = Boolean(
        state?.busy
        || context.pending
        || context.handoffLocked
        || context.reviewOpen
        || context.draftBusy
        || (state?.actions || []).every((a) => a.disabled),
    );
    if (context.hasDraftSession && (phase === 'stale' || (!context.bound && ['idle', 'stopped', 'error'].includes(phase)))) {
        return { id: 'start', label: TEXT.bindAndStart, disabled: Boolean(context.draftBusy || context.pending) };
    }
    const actions = state?.actions || [];
    const byId = (id) => actions.find((a) => a.id === id);
    if (byId('start')) return { id: 'start', label: TEXT.start, disabled: blocked || byId('start').disabled };
    if (byId('pause')) return { id: 'pause', label: TEXT.pause, disabled: blocked || byId('pause').disabled };
    if (byId('continueRecording')) {
        return { id: 'continueRecording', label: TEXT.continueRecording, disabled: blocked || byId('continueRecording').disabled };
    }
    if (byId('reconnect')) {
        return { id: 'reconnect', label: TEXT.reconnect, disabled: blocked || byId('reconnect').disabled };
    }
    if (phase === 'read_only') return { id: 'read_only', label: TEXT.readOnly, disabled: true };
    if (['recovering', 'starting', 'stopping'].includes(phase)) {
        return { id: phase, label: TEXT.busy, disabled: true };
    }
    return null;
}

function copyTokensCss(mainDoc, pipDoc) {
    if (!pipDoc?.head) return;
    let cssText = '';
    try {
        for (const sheet of mainDoc?.styleSheets || []) {
            if (!sheet.href || !/\/tokens\.css(?:$|\?)/.test(sheet.href)) continue;
            cssText += [...sheet.cssRules].map((rule) => rule.cssText).join('\n') + '\n';
        }
    } catch {
        // Cross-origin or synthetic stylesheet; fall back to linking tokens.css below.
    }
    if (cssText) {
        const tokens = pipDoc.createElement('style');
        tokens.textContent = cssText;
        pipDoc.head.appendChild(tokens);
    } else {
        const link = mainDoc?.querySelector?.('link[href*="tokens.css"]');
        if (link?.href) {
            const copyLink = pipDoc.createElement('link');
            copyLink.rel = 'stylesheet';
            copyLink.href = link.href;
            pipDoc.head.appendChild(copyLink);
        }
    }
    const style = pipDoc.createElement('style');
    style.textContent = PIP_CSS;
    pipDoc.head.appendChild(style);
}

function syncTheme(mainDoc, pipDoc) {
    const src = mainDoc?.documentElement;
    const dst = pipDoc?.documentElement;
    if (!src || !dst) return;
    const dark = src.classList?.contains('dark') || src.getAttribute?.('data-theme') === 'dark';
    if (Boolean(dst.classList?.contains('dark')) !== Boolean(dark)) {
        dst.classList?.toggle('dark', Boolean(dark));
    }
    const hasAttr = dst.getAttribute?.('data-theme') === 'dark';
    if (dark && !hasAttr) dst.setAttribute?.('data-theme', 'dark');
    else if (!dark && hasAttr) dst.removeAttribute?.('data-theme');
}

function resolveCopyState(output, clipApi) {
    if (!output) {
        return { ready: false, busy: false, canCopy: false, canRetryReport: false, canReload: false, message: '', tone: 'normal' };
    }
    const loadPhase = output.phase.value;
    if (loadPhase === 'loading') {
        return { ready: false, busy: false, canCopy: false, canRetryReport: false, canReload: false, message: TEXT.copyChecking, tone: 'normal' };
    }
    if (loadPhase === 'failed') {
        return { ready: false, busy: false, canCopy: false, canRetryReport: false, canReload: true, message: TEXT.copyLoadFailed, tone: 'error' };
    }
    const copier = output.clipboardCopy();
    const clipSupported = capabilities({ clipboard: clipApi }).plain;
    if (!copier) {
        const target = output.targets.value.find((t) => t.id === 'clipboard');
        let message = TEXT.copyNotReleased;
        if (target?.reason === 'forbidden') message = TEXT.copyForbidden;
        else if (target?.reason === 'profile') message = TEXT.copyUnavailable;
        return { ready: true, busy: false, canCopy: false, canRetryReport: false, canReload: false, message, tone: 'normal' };
    }
    if (!clipSupported) {
        return { ready: true, busy: false, canCopy: false, canRetryReport: false, canReload: false, message: TEXT.copyUnavailable, tone: 'warning' };
    }
    const cs = copier.state.value || { phase: 'idle', message: '', busy: false, canRetryReport: false, retryFormat: null };
    const canCopy = !cs.busy && (!cs.canRetryReport || Boolean(cs.retryFormat));
    let tone = 'normal';
    if (cs.phase === 'copied') tone = 'success';
    else if (['denied', 'unauthorized', 'failed'].includes(cs.phase)) tone = 'error';
    else if (['aborted', 'unavailable', 'stale', 'unreported'].includes(cs.phase)) tone = 'warning';
    return {
        ready: true,
        busy: Boolean(cs.busy),
        canCopy,
        canRetryReport: Boolean(cs.canRetryReport),
        canReload: cs.phase === 'stale' && !cs.busy && !cs.canRetryReport,
        message: cs.message || '',
        tone,
    };
}

/**
 * Controller for the Document Picture-in-Picture live control window.
 * Owns at most one floating window per LiveView/tab and synchronizes its DOM
 * with the live view controller and existing clipboard output path.
 */
export function createLiveFloatController(options) {
    const opts = options || {};
    if (!opts.controller || typeof opts.controller.getState !== 'function') {
        throw new Error('controller is required');
    }
    if (!opts.client || typeof opts.client.request !== 'function') {
        throw new Error('client is required');
    }
    if (opts.dictationId === undefined || opts.dictationId === null || opts.dictationId === '') {
        throw new Error('dictationId is required');
    }

    const dictationId = String(opts.dictationId);
    const win = opts.win || (typeof window !== 'undefined' ? window : null);
    const getContext = opts.getContext || (() => ({}));
    let pipWin = null;
    let output = null;
    let clipApi = opts.clipboard;
    let themeObserver = null;
    let disposed = false;
    let opening = false;
    let lastError = '';
    let lastPhase = opts.controller.getState().phase;
    let nodes = null;

    const isOpen = () => Boolean(pipWin && !pipWin.closed);

    function currentSnapshot() {
        const liveState = opts.controller.getState();
        const context = { ...getContext(), dictationId, phase: liveState.phase };
        return {
            supported: isDocumentPiPSupported(win),
            isOpen: isOpen(),
            error: lastError,
            draftLabel: draftLabelForFloat(context),
            status: statusLabelForFloat(liveState),
            primaryAction: primaryFloatAction(liveState, context),
            copy: resolveCopyState(output, clipApi),
        };
    }

    function notify() {
        opts.onStateChange?.(currentSnapshot());
    }

    function renderWindow() {
        if (!isOpen() || !nodes) return;
        const snap = currentSnapshot();
        nodes.draft.textContent = snap.draftLabel;
        nodes.draft.title = snap.draftLabel;
        nodes.statusBox.setAttribute('data-tone', snap.status.tone);
        nodes.statusText.textContent = snap.status.text;
        nodes.statusNote.textContent = snap.status.note;
        nodes.statusNote.hidden = !snap.status.note;

        if (snap.primaryAction) {
            nodes.primaryBtn.hidden = false;
            nodes.primaryBtn.textContent = snap.primaryAction.label;
            nodes.primaryBtn.disabled = Boolean(snap.primaryAction.disabled);
            nodes.primaryBtn.setAttribute('data-action', snap.primaryAction.id);
        } else {
            nodes.primaryBtn.hidden = true;
            nodes.primaryBtn.disabled = true;
            nodes.primaryBtn.removeAttribute('data-action');
        }

        nodes.copyBtn.disabled = !snap.copy.canCopy;
        nodes.copyBtn.textContent = snap.copy.busy ? TEXT.copying : TEXT.copy;
        nodes.retryBtn.hidden = !snap.copy.canRetryReport;
        nodes.retryBtn.disabled = snap.copy.busy;
        nodes.reloadBtn.hidden = !snap.copy.canReload;
        nodes.reloadBtn.disabled = snap.copy.busy;
        nodes.copyMsg.textContent = snap.copy.message;
        nodes.copyMsg.hidden = !snap.copy.message;
        nodes.copyMsg.setAttribute('data-tone', snap.copy.tone);
    }

    function teardownWindow() {
        const closedWin = pipWin;
        pipWin = null;
        nodes = null;
        output = null;
        themeObserver?.disconnect();
        themeObserver = null;
        if (closedWin) {
            try { closedWin.removeEventListener?.('pagehide', onPipPageHide); } catch {}
            try { if (!closedWin.closed) closedWin.close?.(); } catch {}
        }
    }

    function onPipPageHide() {
        teardownWindow();
        opts.onClosed?.();
        notify();
    }

    function buildWindowDom(targetWin) {
        const doc = targetWin.document;
        const mainDoc = win?.document;
        if (doc.documentElement) doc.documentElement.lang = 'de';
        if (doc.title !== undefined) doc.title = TEXT.title;
        syncTheme(mainDoc, doc);
        copyTokensCss(mainDoc, doc);

        if (typeof MutationObserver === 'function' && mainDoc?.documentElement) {
            themeObserver = new MutationObserver(() => syncTheme(mainDoc, doc));
            themeObserver.observe(mainDoc.documentElement, { attributes: true, attributeFilter: ['class', 'data-theme'] });
        }

        const shell = doc.createElement('main');
        shell.className = 'live-float-shell';
        shell.setAttribute('data-testid', 'live-float-window');

        const header = doc.createElement('header');
        header.className = 'live-float-header';
        const heading = doc.createElement('h1');
        heading.className = 'live-float-title';
        heading.textContent = TEXT.title;
        const draft = doc.createElement('p');
        draft.className = 'live-float-draft';
        draft.setAttribute('data-testid', 'live-float-draft');
        header.append(heading, draft);

        const statusBox = doc.createElement('section');
        statusBox.className = 'live-float-status-box';
        statusBox.setAttribute('role', 'status');
        statusBox.setAttribute('aria-live', 'polite');
        statusBox.setAttribute('data-testid', 'live-float-status');
        const statusLabel = doc.createElement('span');
        statusLabel.className = 'live-float-status-label';
        statusLabel.textContent = TEXT.statusLabel;
        const statusText = doc.createElement('p');
        statusText.className = 'live-float-status-text';
        const statusNote = doc.createElement('p');
        statusNote.className = 'live-float-status-note';
        statusNote.hidden = true;
        statusBox.append(statusLabel, statusText, statusNote);

        const actions = doc.createElement('div');
        actions.className = 'live-float-actions';

        const primaryBtn = doc.createElement('button');
        primaryBtn.type = 'button';
        primaryBtn.className = 'live-float-btn live-float-btn-primary';
        primaryBtn.setAttribute('data-testid', 'live-float-primary');
        primaryBtn.addEventListener('click', () => {
            const action = currentSnapshot().primaryAction;
            if (!action || action.disabled || typeof opts.controller[action.id] !== 'function') return;
            void opts.controller[action.id]();
        });

        const copyBtn = doc.createElement('button');
        copyBtn.type = 'button';
        copyBtn.className = 'live-float-btn';
        copyBtn.setAttribute('data-testid', 'live-float-copy');
        copyBtn.textContent = TEXT.copy;
        copyBtn.addEventListener('click', async () => {
            const copier = output?.clipboardCopy();
            if (!copier) return;
            const promise = copier.copy('plain');
            renderWindow();
            notify();
            await promise;
            renderWindow();
            notify();
        });

        const retryBtn = doc.createElement('button');
        retryBtn.type = 'button';
        retryBtn.className = 'live-float-btn';
        retryBtn.setAttribute('data-testid', 'live-float-copy-retry');
        retryBtn.textContent = TEXT.copyRetry;
        retryBtn.hidden = true;
        retryBtn.addEventListener('click', async () => {
            const copier = output?.clipboardCopy();
            if (!copier) return;
            const promise = copier.retryReport();
            renderWindow();
            notify();
            await promise;
            renderWindow();
            notify();
        });

        const reloadBtn = doc.createElement('button');
        reloadBtn.type = 'button';
        reloadBtn.className = 'live-float-btn';
        reloadBtn.setAttribute('data-testid', 'live-float-copy-reload');
        reloadBtn.textContent = TEXT.copyReload;
        reloadBtn.hidden = true;
        reloadBtn.addEventListener('click', () => {
            void loadClipboardTarget();
        });

        const copyMsg = doc.createElement('p');
        copyMsg.className = 'live-float-copy-msg';
        copyMsg.setAttribute('role', 'status');
        copyMsg.setAttribute('data-testid', 'live-float-copy-status');
        copyMsg.hidden = true;

        const closeBtn = doc.createElement('button');
        closeBtn.type = 'button';
        closeBtn.className = 'live-float-btn';
        closeBtn.setAttribute('data-testid', 'live-float-close');
        closeBtn.textContent = TEXT.close;
        closeBtn.addEventListener('click', () => close());

        actions.append(primaryBtn, copyBtn, closeBtn, retryBtn, reloadBtn, copyMsg);
        shell.append(header, statusBox, actions);
        doc.body.replaceChildren(shell);
        nodes = { draft, statusBox, statusText, statusNote, primaryBtn, copyBtn, retryBtn, reloadBtn, copyMsg, closeBtn };
    }

    async function loadClipboardTarget() {
        if (!output || !isOpen()) return false;
        const promise = output.load();
        renderWindow();
        notify();
        const ok = await promise;
        renderWindow();
        notify();
        return ok;
    }

    /**
     * Open the floating Document Picture-in-Picture window.
     * Calls requestWindow() synchronously inside the click turn so transient
     * user activation is preserved.
     */
    async function open() {
        if (disposed || !isDocumentPiPSupported(win) || opening) return false;
        if (isOpen()) {
            try { pipWin.focus?.(); } catch {}
            return true;
        }
        lastError = '';
        opening = true;
        let requested;
        try {
            requested = win.documentPictureInPicture.requestWindow({ width: 340, height: 420 });
        } catch {
            opening = false;
            lastError = TEXT.openFailed;
            notify();
            return false;
        }
        let nextWin;
        try {
            nextWin = await requested;
        } catch {
            opening = false;
            lastError = TEXT.openFailed;
            notify();
            return false;
        }
        opening = false;
        if (!nextWin || !nextWin.document?.body) {
            lastError = TEXT.openFailed;
            notify();
            return false;
        }
        if (disposed) {
            try { nextWin.close?.(); } catch {}
            return false;
        }
        pipWin = nextWin;
        clipApi = opts.clipboard !== undefined
            ? opts.clipboard
            : (nextWin.navigator?.clipboard || win?.navigator?.clipboard);
        output = createOutputViewController({
            client: opts.client,
            dictationId,
            vue: opts.vue || null,
            includeAllFileFormats: true,
            requireRelease: true,
            liveClipboard: true,
            isCurrent: () => !disposed && isOpen(),
            clipboard: clipApi,
            ClipboardItem: opts.ClipboardItem,
        });
        pipWin.addEventListener?.('pagehide', onPipPageHide);
        buildWindowDom(pipWin);
        renderWindow();
        notify();
        void loadClipboardTarget();
        return true;
    }

    function close() {
        if (!isOpen() && !pipWin) return;
        teardownWindow();
        opts.onClosed?.();
        notify();
    }

    function toggle() {
        if (isOpen()) {
            close();
            return Promise.resolve(false);
        }
        return open();
    }

    function refresh() {
        renderWindow();
        notify();
    }

    const unsubscribe = opts.controller.subscribe((snap) => {
        if (disposed) return;
        const becameStopped = snap.phase === 'stopped' && lastPhase !== 'stopped';
        lastPhase = snap.phase;
        renderWindow();
        notify();
        if (becameStopped && isOpen() && output && !output.clipboardCopy()?.state.value?.busy) {
            void loadClipboardTarget();
        }
    });

    const onMainPageHide = () => close();
    win?.addEventListener?.('pagehide', onMainPageHide);

    function dispose() {
        if (disposed) return;
        disposed = true;
        win?.removeEventListener?.('pagehide', onMainPageHide);
        unsubscribe?.();
        teardownWindow();
    }

    return {
        supported: () => isDocumentPiPSupported(win),
        getState: currentSnapshot,
        open,
        close,
        toggle,
        refresh,
        dispose,
    };
}

/** Vue button + unsupported explanation mounted inside LiveView's recorder controls. */
export const LiveFloatControl = {
    name: 'ClinicLiveFloatControl',
    props: {
        controller: { type: Object, required: true },
        client: { type: Object, required: true },
        dictationId: { type: String, required: true },
        vue: { type: Object, default: null },
        draftTitle: { type: String, default: '' },
        draftSession: { type: Object, default: null },
        bound: { type: Boolean, default: false },
        uncertain: { type: Boolean, default: false },
        hasDraftSession: { type: Boolean, default: false },
        pending: { type: Boolean, default: false },
        handoffLocked: { type: Boolean, default: false },
        reviewOpen: { type: Boolean, default: false },
        draftBusy: { type: Boolean, default: false },
        submitted: { type: Boolean, default: false },
    },
    setup(props) {
        const V = props.vue || globalThis.Vue;
        if (!V) throw new Error('Vue is required to mount LiveFloatControl');
        if (typeof document !== 'undefined') ensureLocalCss(document);
        const trigger = V.ref(null);
        const ui = V.shallowRef({
            supported: isDocumentPiPSupported(),
            isOpen: false,
            error: '',
        });
        const floatCtrl = createLiveFloatController({
            controller: props.controller,
            client: props.client,
            dictationId: props.dictationId,
            vue: V,
            getContext: () => ({
                draftTitle: props.draftTitle,
                bound: props.draftSession ? Boolean(props.draftSession.position) : props.bound,
                uncertain: props.draftSession ? Boolean(props.draftSession.uncertain) : props.uncertain,
                hasDraftSession: props.hasDraftSession || Boolean(props.draftSession),
                pending: props.pending,
                handoffLocked: props.handoffLocked,
                reviewOpen: props.reviewOpen,
                draftBusy: props.draftBusy,
                submitted: props.submitted,
            }),
            onStateChange: (snap) => {
                ui.value = { supported: snap.supported, isOpen: snap.isOpen, error: snap.error };
            },
            onClosed: () => {
                if (typeof document !== 'undefined' && document.hasFocus?.()) {
                    trigger.value?.focus?.();
                }
            },
        });
        V.watch?.(
            () => [
                props.draftTitle, props.draftSession?.position, props.draftSession?.uncertain,
                props.bound, props.uncertain, props.hasDraftSession,
                props.pending, props.handoffLocked, props.reviewOpen, props.draftBusy, props.submitted,
            ],
            () => floatCtrl.refresh(),
        );
        V.onBeforeUnmount?.(() => floatCtrl.dispose());
        return {
            trigger,
            ui,
            TEXT,
            toggle: () => floatCtrl.toggle(),
        };
    },
    template: `
<span class="live-float-control" data-testid="live-float-control">
  <button v-if="ui.supported" ref="trigger" type="button" class="button live-float-button"
          data-testid="live-float-toggle" :aria-pressed="ui.isOpen" @click="toggle">
    {{ ui.isOpen ? TEXT.close : TEXT.open }}
  </button>
  <p v-if="ui.supported" class="live-float-note" role="note" data-testid="live-float-scope">{{ TEXT.scopeNote }}</p>
  <p v-else class="live-float-note" role="note" data-testid="live-float-unsupported">{{ TEXT.unsupported }}</p>
  <p v-if="ui.error" class="live-float-error" role="alert" data-testid="live-float-error">{{ ui.error }}</p>
</span>`,
};
