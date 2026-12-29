import fs from 'node:fs';
import path from 'node:path';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const ROOT = path.resolve(import.meta.dirname, '../../../..');

function installMockGlobals({ activeElement = null } = {}) {
    const listeners = {};
    const body = { tagName: 'BODY' };
    const doc = {
        body,
        documentElement: { tagName: 'HTML' },
        activeElement: activeElement || body,
        addEventListener(type, fn) {
            (listeners[type] ||= []).push(fn);
        },
        removeEventListener(type, fn) {
            listeners[type] = (listeners[type] || []).filter((f) => f !== fn);
        },
        querySelector: () => null,
        querySelectorAll: () => [],
        getElementById: () => null,
    };
    const win = {
        speakrShortcuts: { enabled: true, admin: false },
        location: { href: '/', hash: '#/aufnahmen' },
        matchMedia: () => ({ matches: false }),
    };
    globalThis.document = doc;
    globalThis.window = win;
    globalThis.Vue = {
        ref: (v) => ({ value: v }),
        watch: () => {},
        nextTick: () => Promise.resolve(),
    };
    return {
        doc,
        win,
        fireKey(key, target = body, extra = {}) {
            const event = {
                key,
                target,
                shiftKey: false,
                ctrlKey: false,
                metaKey: false,
                altKey: false,
                isComposing: false,
                repeat: false,
                defaultPrevented: false,
                preventDefault() {
                    this.defaultPrevented = true;
                },
                ...extra,
            };
            (listeners.keydown || []).forEach((fn) => fn(event));
            return event;
        },
    };
}

describe('clinic new-recording shortcut and deep-link behaviour', () => {
    let origDoc;
    let origWin;
    let origVue;

    beforeEach(() => {
        origDoc = globalThis.document;
        origWin = globalThis.window;
        origVue = globalThis.Vue;
    });

    afterEach(() => {
        globalThis.document = origDoc;
        globalThis.window = origWin;
        globalThis.Vue = origVue;
        vi.resetModules();
    });

    it('matches the "Neue Aufnahme" button permissions across views and roles', async () => {
        installMockGlobals();
        const { canOpenClinicNewRecording } = await import('./shortcuts.js');

        // Worklist: only non-typists have Neue Aufnahme
        expect(canOpenClinicNewRecording({ currentView: 'clinic-worklist', role: 'author' })).toBe(true);
        expect(canOpenClinicNewRecording({ currentView: 'clinic-worklist', role: 'admin' })).toBe(true);
        expect(canOpenClinicNewRecording({ currentView: 'clinic-worklist', role: 'typist' })).toBe(false);

        // Recordings overview & other desktop clinic views: allowed
        expect(canOpenClinicNewRecording({ currentView: 'clinic-recordings', role: 'typist' })).toBe(true);
        expect(canOpenClinicNewRecording({ currentView: 'clinic-detail', role: 'typist' })).toBe(true);
        expect(canOpenClinicNewRecording({ currentView: 'clinic-correction', role: 'author' })).toBe(true);

        // Already on #/neu: no-op
        expect(canOpenClinicNewRecording({ currentView: 'clinic-recording', role: 'author' })).toBe(false);

        // Mobile / recorder-only checks
        expect(canOpenClinicNewRecording({ currentView: 'clinic-desktop-only', role: 'author', recorderOnly: true })).toBe(false);
        expect(canOpenClinicNewRecording({ currentView: 'clinic-recorder-home', role: 'author', recorderOnly: true })).toBe(true);
        expect(canOpenClinicNewRecording({
            currentView: 'clinic-recorder-home', role: 'author', recorderOnly: true, recorderBusy: true,
        })).toBe(false);
        expect(canOpenClinicNewRecording({
            currentView: 'clinic-recorder-home', role: 'author', recorderOnly: true, caseView: true,
        })).toBe(false);
    });

    it('runs "n" when allowed, skips when forbidden, and never triggers inside inputs or text editors', async () => {
        const env = installMockGlobals();
        const { useAppShortcuts } = await import('./shortcuts.js');

        let allowed = true;
        let opened = 0;
        useAppShortcuts({
            t: (k) => k,
            currentView: { value: 'clinic-worklist' },
            selectedRecording: { value: null },
            recordings: { value: [] },
            visibleRecordingIds: { value: [] },
            selectedTab: { value: 'summary' },
            isSidebarCollapsed: { value: true },
            showAdvancedFilters: { value: false },
            selectionMode: { value: false },
            queuePopupShown: { value: false },
            queuePanelOpen: { value: false },
            videoFullscreen: { value: false },
            hasRecordingStats: { value: false },
            processedTranscription: { value: { hasDialogue: false } },
            viewingTranslation: { value: false },
            editingSummary: { value: false },
            editingNotes: { value: false },
            transcriptFind: { open: false },
            playbackRate: { value: 1 },
            playbackSpeeds: [1],
            canDeleteRecordings: { value: false },
            menus: [],
            canStartNewRecording: () => allowed,
            switchToUploadView: () => { opened += 1; },
        });

        // Typing targets including text editor textarea and contenteditable / role=textbox never trigger 'n'
        const editorTargets = [
            { tagName: 'INPUT', type: 'text' },
            { tagName: 'TEXTAREA', className: 'editor' },
            { tagName: 'SELECT' },
            { tagName: 'DIV', isContentEditable: true },
            { tagName: 'DIV', getAttribute: (attr) => (attr === 'role' ? 'textbox' : null) },
        ];
        for (const target of editorTargets) {
            const ev = env.fireKey('n', target);
            expect(ev.defaultPrevented).toBe(false);
        }
        expect(opened).toBe(0);

        // Forbidden (e.g. typist on worklist) -> no action
        allowed = false;
        const blocked = env.fireKey('n');
        expect(blocked.defaultPrevented).toBe(false);
        expect(opened).toBe(0);

        // Allowed -> opens new recording
        allowed = true;
        const triggered = env.fireKey('n');
        expect(triggered.defaultPrevented).toBe(true);
        expect(opened).toBe(1);
    });

    it('routes global-header switchToUploadView to #/neu only when "Neue Aufnahme" is available', async () => {
        installMockGlobals();
        const { switchToNewRecording } = await import('../../global-header.js');

        const win = { location: { href: '/account' } };
        const visibleBtn = { hidden: false, disabled: false, getAttribute: (a) => (a === 'href' ? '/#/neu' : null) };
        expect(switchToNewRecording({
            doc: { querySelector: (sel) => (sel === '[data-testid="nav-clinic-new"]' ? visibleBtn : null) },
            win,
        })).toBe(true);
        expect(win.location.href).toBe('/#/neu');

        const hiddenWin = { location: { href: '/account' } };
        expect(switchToNewRecording({
            doc: { querySelector: () => ({ hidden: true, disabled: false, getAttribute: () => '/#/neu' }) },
            win: hiddenWin,
        })).toBe(false);
        expect(hiddenWin.location.href).toBe('/account');

        const missingWin = { location: { href: '/account' } };
        expect(switchToNewRecording({ doc: { querySelector: () => null }, win: missingWin })).toBe(false);
        expect(missingWin.location.href).toBe('/account');
    });

    it('routes ?upload=1 and shortcut "n" in app.modular.js and global-header.js to #/neu without removing the legacy dialog', () => {
        const appSrc = fs.readFileSync(path.join(ROOT, 'static/js/app.modular.js'), 'utf8');
        const headerSrc = fs.readFileSync(path.join(ROOT, 'static/js/global-header.js'), 'utf8');
        const uploadTemplate = path.join(ROOT, 'templates/components/upload-view.html');

        expect(headerSrc).not.toContain("openInMainApp('upload=1')");
        expect(appSrc).not.toMatch(/if\s*\(wantUploadDeepLink\)\s*\{\s*await\s+nextTick\(\);\s*uiComposable\.switchToUploadView\(\);/s);
        expect(appSrc).toContain('canStartNewRecording:');
        expect(appSrc).not.toMatch(/useAppShortcuts\(\{[\s\S]*?switchToUploadView:\s*uiComposable\.switchToUploadView/);
        expect(fs.existsSync(uploadTemplate)).toBe(true);
    });
});
