import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it, vi } from 'vitest';

import { createLiveViewController } from '../../../static/js/clinic/compose-live.js';
import {
    LIVE_FLOAT_VERSION,
    LiveFloatControl,
    TEXT,
    createLiveFloatController,
    draftLabelForFloat,
    isDocumentPiPSupported,
    primaryFloatAction,
    statusLabelForFloat,
} from '../../../static/js/clinic/live-float-ui.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const floatSource = readFileSync(join(__dirname, '../../../static/js/clinic/live-float-ui.js'), 'utf8');

const ok = (data) => ({ outcome: 'ok', status: 200, data });
const position = (extra = {}) => ({
    session_id: 's1', dictation_id: 'd1', state: 'PAUSED', generation: 1, sequence: 0, audio_offset_ms: 0, events: [], ...extra,
});

function fakeNode(tag) {
    const attrs = new Map();
    const listeners = new Map();
    const node = {
        tagName: tag.toUpperCase(),
        children: [],
        className: '',
        textContent: '',
        hidden: false,
        disabled: false,
        lang: '',
        id: '',
        rel: '',
        href: '',
        type: '',
        classList: {
            set: new Set(),
            toggle(name, force) {
                if (force === undefined) {
                    if (this.set.has(name)) this.set.delete(name);
                    else this.set.add(name);
                } else if (force) this.set.add(name);
                else this.set.delete(name);
            },
            contains(name) { return this.set.has(name); },
        },
        append(...items) {
            for (const item of items) {
                if (item && typeof item === 'object') node.children.push(item);
            }
        },
        appendChild(item) {
            node.append(item);
            return item;
        },
        replaceChildren(...items) {
            node.children = [];
            node.append(...items);
        },
        setAttribute(k, v) { attrs.set(k, String(v)); },
        getAttribute(k) { return attrs.has(k) ? attrs.get(k) : null; },
        removeAttribute(k) { attrs.delete(k); },
        addEventListener(type, fn) {
            if (!listeners.has(type)) listeners.set(type, new Set());
            listeners.get(type).add(fn);
        },
        removeEventListener(type, fn) { listeners.get(type)?.delete(fn); },
        async click() {
            for (const fn of listeners.get('click') || []) await fn({ currentTarget: node });
        },
        findByTestId(id) {
            if (attrs.get('data-testid') === id) return node;
            for (const child of node.children) {
                const found = child.findByTestId?.(id);
                if (found) return found;
            }
            return null;
        },
        allText() {
            return [node.textContent, ...node.children.map((c) => c.allText?.() || '')].filter(Boolean).join(' ');
        },
        countByClass(cls) {
            const own = node.className.split(/\s+/).includes(cls) ? 1 : 0;
            return own + node.children.reduce((sum, c) => sum + (c.countByClass?.(cls) || 0), 0);
        },
    };
    return node;
}

function fakeDocument() {
    const html = fakeNode('html');
    const head = fakeNode('head');
    const body = fakeNode('body');
    return {
        documentElement: html,
        head,
        body,
        title: '',
        styleSheets: [],
        createElement: (tag) => fakeNode(tag),
        querySelector: () => null,
    };
}

function fakeWindow({ supported = true, rejectOpen = false, clipboard } = {}) {
    const winListeners = new Map();
    const pipWindows = [];
    const mainDoc = fakeDocument();
    const mainWin = {
        isSecureContext: true,
        document: mainDoc,
        navigator: clipboard === undefined ? {} : { clipboard },
        addEventListener(type, fn) {
            if (!winListeners.has(type)) winListeners.set(type, new Set());
            winListeners.get(type).add(fn);
        },
        removeEventListener(type, fn) { winListeners.get(type)?.delete(fn); },
        dispatch(type) {
            for (const fn of winListeners.get(type) || []) fn({ type });
        },
    };
    if (supported) {
        mainWin.documentPictureInPicture = {
            requestWindow: vi.fn(async () => {
                if (rejectOpen) throw new Error('User activation required');
                const pipListeners = new Map();
                const pipWin = {
                    closed: false,
                    document: fakeDocument(),
                    navigator: clipboard === undefined ? {} : { clipboard },
                    focus: vi.fn(),
                    addEventListener(type, fn) {
                        if (!pipListeners.has(type)) pipListeners.set(type, new Set());
                        pipListeners.get(type).add(fn);
                    },
                    removeEventListener(type, fn) { pipListeners.get(type)?.delete(fn); },
                    close() {
                        if (pipWin.closed) return;
                        pipWin.closed = true;
                        for (const fn of pipListeners.get('pagehide') || []) fn({ type: 'pagehide' });
                    },
                };
                pipWindows.push(pipWin);
                return pipWin;
            }),
        };
    }
    return { mainWin, pipWindows };
}

function fakeClient({ released = false } = {}) {
    const calls = [];
    return {
        calls,
        request: vi.fn(async (path, options) => {
            calls.push({ kind: 'request', path, options });
            if (path.endsWith('/resume')) return ok(position());
            if (path.endsWith('/pause')) return ok(position({ state: 'PAUSED' }));
            if (path.endsWith('/continue')) return ok(position({ state: 'RECORDING' }));
            if (path.endsWith('/phrases')) {
                return ok({
                    status: 'server_saved', phrase_id: 'p1', session_id: 's1',
                    generation: options.body.generation, sequence: options.body.sequence, event_id: options.body.event_id,
                });
            }
            if (path.includes('/output-targets')) {
                return ok({
                    dictation_id: 'd1',
                    release_id: released ? 'rel-1' : null,
                    released_revision_id: released ? 'r1' : null,
                    targets: [{
                        id: 'clipboard', channel: 'clipboard', available: released,
                        reason: released ? null : 'not_released',
                    }],
                });
            }
            if (path.includes('/clipboard/r1?')) {
                return ok({
                    revision_id: 'r1',
                    'text/plain': 'Geheimer Patiententext im Befund.',
                    status: 'UNKNOWN',
                    generation: 1,
                });
            }
            if (path.includes('/clipboard/r1/outcome?')) {
                return ok({
                    status: options.body.outcome === 'copied' ? 'succeeded' : 'failed',
                    generation: options.body.generation,
                });
            }
            return ok({});
        }),
        command: vi.fn(async (body) => {
            calls.push({ kind: 'command', body });
            return ok({ status: 'committed', revision: 1 });
        }),
        switchContext: vi.fn(),
    };
}

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

describe('live-float-ui contract', () => {
    it('exports version, Swiss German UI strings without ß or WG jargon, and no browser storage', () => {
        expect(LIVE_FLOAT_VERSION).toBe(1);
        for (const value of Object.values(TEXT)) {
            expect(value).not.toContain('ß');
            expect(value).not.toMatch(/\bWG-|Picture-in-Picture|Chromium|API\b/);
        }
        expect(TEXT.open).toBe('Schwebendes Fenster öffnen');
        expect(TEXT.unsupported).toBe('Dieser Browser kann kein schwebendes Fenster öffnen.');
        expect(TEXT.scopeNote).toBe('Browserfenster dieser Seite. Keine Steuerung fremder Programme.');
        expect(floatSource).not.toMatch(/localStorage|sessionStorage|indexedDB|document\.cookie|caches\./);
        expect(LiveFloatControl.template).toContain('v-if="ui.supported"');
        expect(LiveFloatControl.template).toContain('TEXT.unsupported');
        expect(LiveFloatControl.template).toContain('live-float-scope');
        expect(LiveFloatControl.template).toContain('class="button live-float-button"');
    });

    it('detects Document Picture-in-Picture only when secure context and requestWindow exist', () => {
        expect(isDocumentPiPSupported(null)).toBe(false);
        expect(isDocumentPiPSupported({ isSecureContext: true })).toBe(false);
        expect(isDocumentPiPSupported({ isSecureContext: false, documentPictureInPicture: { requestWindow: () => {} } })).toBe(false);
        expect(isDocumentPiPSupported({ isSecureContext: true, documentPictureInPicture: {} })).toBe(false);
        expect(isDocumentPiPSupported({ isSecureContext: true, documentPictureInPicture: { requestWindow: () => {} } })).toBe(true);
    });
});

describe('pure state helpers', () => {
    it('computes bound draft labels without clinical text', () => {
        expect(draftLabelForFloat({ hasDraftSession: true, draftTitle: 'Entwurf A', bound: true })).toBe('Gebunden: Entwurf A');
        expect(draftLabelForFloat({ hasDraftSession: true, draftTitle: 'Entwurf A', bound: true, uncertain: true }))
            .toBe('Bindung nicht bestätigt: Entwurf A');
        expect(draftLabelForFloat({ hasDraftSession: true, draftTitle: 'Entwurf A', bound: false })).toBe('Kein Entwurf gebunden');
        expect(draftLabelForFloat({ hasDraftSession: false, dictationId: 'd-42' })).toBe('Diktat d-42');
    });

    it('exposes exactly one primary recording action per phase (DM-06)', () => {
        expect(primaryFloatAction({ phase: 'idle', actions: [{ id: 'start', disabled: false }] }))
            .toEqual({ id: 'start', label: 'Aufnahme starten', disabled: false });
        expect(primaryFloatAction({ phase: 'idle', actions: [] }, { hasDraftSession: true, bound: false }))
            .toEqual({ id: 'start', label: 'Zum Diktieren binden', disabled: false });
        expect(primaryFloatAction({ phase: 'live', actions: [{ id: 'pause', disabled: false }, { id: 'stop', disabled: false }] }))
            .toEqual({ id: 'pause', label: 'Aufnahme pausieren', disabled: false });
        expect(primaryFloatAction({ phase: 'paused', actions: [{ id: 'continueRecording', disabled: false }] }))
            .toEqual({ id: 'continueRecording', label: 'Aufnahme fortsetzen', disabled: false });
        expect(primaryFloatAction({ phase: 'reconnecting', actions: [{ id: 'reconnect', disabled: false }] }))
            .toEqual({ id: 'reconnect', label: 'Verbindung wiederherstellen', disabled: false });
        expect(primaryFloatAction({ phase: 'stopped', actions: [] }, { submitted: true })).toBeNull();
    });

    it('maps status phases to tones and text', () => {
        expect(statusLabelForFloat({ phase: 'live', announcement: 'Live-Diktat läuft.' }).tone).toBe('live');
        expect(statusLabelForFloat({ phase: 'reconnecting', announcement: 'Verbindung unterbrochen.' }).tone).toBe('warning');
        expect(statusLabelForFloat({ phase: 'error', announcement: 'Fehler' }).tone).toBe('error');
    });
});

describe('createLiveFloatController', () => {
    let keyN = 0;
    const newKey = () => 'k-' + (++keyN);

    it('makes no network calls until opened and returns false when unsupported', async () => {
        const client = fakeClient();
        const controller = createLiveViewController({ client, dictationId: 'd1', newKey });
        const { mainWin } = fakeWindow({ supported: false });
        const floatCtrl = createLiveFloatController({ controller, client, dictationId: 'd1', win: mainWin });

        expect(floatCtrl.supported()).toBe(false);
        expect(await floatCtrl.open()).toBe(false);
        expect(client.calls).toEqual([]);
        floatCtrl.dispose();
    });

    it('opens one PiP window synchronously on click, tracks theme, never shows clinical text, and closes with tab', async () => {
        const client = fakeClient({ released: false });
        const controller = createLiveViewController({ client, dictationId: 'd1', newKey });
        const { mainWin, pipWindows } = fakeWindow({ supported: true, clipboard: { writeText: vi.fn(async () => {}) } });
        mainWin.document.documentElement.classList.toggle('dark', true);

        const floatCtrl = createLiveFloatController({
            controller,
            client,
            dictationId: 'd1',
            win: mainWin,
            getContext: () => ({ hasDraftSession: true, draftTitle: 'Aufnahme Visite', bound: true }),
        });

        await controller.start();
        await controller.continueRecording();
        await controller.finalizePhrase('Vertraulicher Diktattext darf nicht schweben.', {
            audio_start_ms: 0, audio_end_ms: 500, audio_b64: 'AAAA', audio_revision_id: 'a1', transcript_revision_id: 'r1', text_hash: 'h',
        });

        expect(await floatCtrl.open()).toBe(true);
        await flush();

        expect(mainWin.documentPictureInPicture.requestWindow).toHaveBeenCalledTimes(1);
        expect(pipWindows).toHaveLength(1);
        const pipWin = pipWindows[0];
        expect(pipWin.document.documentElement.classList.contains('dark')).toBe(true);
        expect(pipWin.document.documentElement.getAttribute('data-theme')).toBe('dark');

        const shell = pipWin.document.body.findByTestId('live-float-window');
        expect(shell.countByClass('live-float-btn-primary')).toBe(1);
        expect(pipWin.document.body.findByTestId('live-float-draft').textContent).toBe('Gebunden: Aufnahme Visite');
        expect(pipWin.document.body.findByTestId('live-float-status').allText()).toContain('Live-Diktat läuft.');
        expect(pipWin.document.body.findByTestId('live-float-primary').textContent).toBe('Aufnahme pausieren');
        expect(pipWin.document.body.findByTestId('live-float-copy').disabled).toBe(true);
        expect(pipWin.document.body.findByTestId('live-float-copy-status').textContent).toBe(TEXT.copyNotReleased);
        expect(shell.allText()).not.toContain('Vertraulicher Diktattext');

        // Second open focuses existing window without opening a second one.
        expect(await floatCtrl.open()).toBe(true);
        expect(mainWin.documentPictureInPicture.requestWindow).toHaveBeenCalledTimes(1);
        expect(pipWin.focus).toHaveBeenCalledTimes(1);

        // Clicking primary pauses recording and updates the floating UI.
        await pipWin.document.body.findByTestId('live-float-primary').click();
        await flush();
        expect(controller.getState().phase).toBe('paused');
        expect(pipWin.document.body.findByTestId('live-float-primary').textContent).toBe('Aufnahme fortsetzen');
        expect(pipWin.document.body.findByTestId('live-float-status').allText()).toContain('Live-Diktat pausiert.');

        // Main tab pagehide closes the floating window.
        mainWin.dispatch('pagehide');
        expect(pipWin.closed).toBe(true);
        expect(floatCtrl.getState().isOpen).toBe(false);
        floatCtrl.dispose();
    });

    it('copies released text via the existing clipboard path without displaying clinical text', async () => {
        const client = fakeClient({ released: true });
        const controller = createLiveViewController({ client, dictationId: 'd1', newKey });
        const clipboard = { writeText: vi.fn(async () => {}) };
        const { mainWin, pipWindows } = fakeWindow({ supported: true, clipboard });
        const floatCtrl = createLiveFloatController({
            controller,
            client,
            dictationId: 'd1',
            win: mainWin,
            clipboard,
        });

        expect(await floatCtrl.open()).toBe(true);
        await flush();

        const pipWin = pipWindows[0];
        const copyBtn = pipWin.document.body.findByTestId('live-float-copy');
        expect(copyBtn.disabled).toBe(false);

        await copyBtn.click();
        await flush();

        expect(clipboard.writeText).toHaveBeenCalledWith('Geheimer Patiententext im Befund.');
        expect(client.calls.some((c) => c.path?.includes('/clipboard/r1?'))).toBe(true);
        expect(client.calls.some((c) => c.path?.includes('/clipboard/r1/outcome?'))).toBe(true);
        expect(pipWin.document.body.findByTestId('live-float-copy-status').textContent).toBe('In die Zwischenablage kopiert.');
        expect(pipWin.document.body.findByTestId('live-float-window').allText()).not.toContain('Geheimer Patiententext');
        floatCtrl.dispose();
    });

    it('reports open failure cleanly when requestWindow rejects', async () => {
        const client = fakeClient();
        const controller = createLiveViewController({ client, dictationId: 'd1', newKey });
        const { mainWin } = fakeWindow({ supported: true, rejectOpen: true });
        const floatCtrl = createLiveFloatController({ controller, client, dictationId: 'd1', win: mainWin });

        expect(await floatCtrl.open()).toBe(false);
        expect(floatCtrl.getState().isOpen).toBe(false);
        expect(floatCtrl.getState().error).toBe(TEXT.openFailed);
        floatCtrl.dispose();
    });
});
