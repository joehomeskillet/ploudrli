import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it, vi } from 'vitest';

import * as correctionSave from '../../../static/js/clinic/correction-save-ui.js';
import {
    CorrectionBody,
    CorrectionView,
    STEP_SECONDS,
    TEXT,
    createCorrectionViewController,
    createLeaseAdapter,
    registerCorrectionView,
    scopedClient,
} from '../../../static/js/clinic/compose-correction.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const source = readFileSync(join(__dirname, '../../../static/js/clinic/compose-correction.js'), 'utf8');

const ok = (data) => ({ outcome: 'ok', status: 200, data });
const fail = (outcome, status, message) => ({ outcome, status, code: null, message });

const correction = (extra = {}) => ({
    dictation_id: 'd1',
    text_revision_id: 'r1',
    text: 'Hallo Welt heute',
    state: { version: 1, audio_position_ms: 4000 },
    links: [
        { id: 'l1', text_start: 0, text_end: 5, audio_start_ms: 0, audio_end_ms: 900 },
        { id: 'l2', text_start: 6, text_end: 10, audio_start_ms: 1000, audio_end_ms: 1800 },
    ],
    markers: [],
    ...extra,
});

const lease = (generation = 1) => ok({
    lease_id: 'lease-1', generation, expires_at: new Date(Date.now() + 600000).toISOString(),
});

/** Fake clinic client: `routes` maps "METHOD path-suffix" to a handler or a fixed result. */
function fakeClient(routes = {}) {
    const calls = [];
    const find = (method, path) => {
        const key = Object.keys(routes).find((k) => {
            const [m, p] = k.split(' ');
            return m === method && path.endsWith(p);
        });
        return key ? routes[key] : null;
    };
    return {
        calls,
        request: vi.fn(async (path, options) => {
            const method = String((options && options.method) || 'GET').toUpperCase();
            calls.push({ method, path, options });
            const hit = find(method, path);
            if (hit === null) return ok({ items: [] });
            return typeof hit === 'function' ? hit(path, options) : hit;
        }),
        command: vi.fn(),
        switchContext: vi.fn(),
    };
}

const base = (extra = {}) => ({
    'GET /dictations/d1/correction': ok(correction()),
    'GET /dictations/d1/audio-revisions/current': ok({ revision_id: 'a1', segments: [] }),
    'GET /preferences/correction-mode': fail('http', 404, 'nicht gefunden'),
    'PUT /preferences/correction-mode': fail('http', 404, 'nicht gefunden'),
    'POST /dictations/d1/leases': lease(),
    'POST /dictations/d1/leases/release': ok({}),
    'POST /dictations/d1/leases/renew': lease(),
    'POST /dictations/d1/correction/save': ok({ text_revision_id: 'r2', state_version: 2, audio_position_ms: 5000 }),
    ...extra,
});

class FakeAudio extends EventTarget {
    constructor() {
        super();
        this.currentTime = 0;
        this.duration = 60;
        this.playbackRate = 1;
        this.paused = true;
        this.preservesPitch = true;
    }

    play() { this.paused = false; return Promise.resolve(); }
    pause() { this.paused = true; }
}

const user = { id: 7 };

function controllerFor(client, extra = {}) {
    return createCorrectionViewController({
        client, dictationId: 'd1', currentUser: user, heartbeatMs: 600000, autosaveMs: 0, ...extra,
    });
}

const count = (client, method, suffix) => client.calls.filter((c) => c.method === method && c.path.endsWith(suffix)).length;

it.each([['bericht', true], ['notiz', false]])('shows the saved %s in the editor with its recognition state', async (type, recognition) => {
    const client = fakeClient(base({
        'GET /dictations/d1/correction': ok(correction({ text: '', text_revision_id: null, links: [] })),
        'GET /dictations/d1/detail': ok({ dictation_id: 'd1', author: { user_id: user.id }, recording_type: type,
            use_speech_recognition: recognition, status_axes: { processing: 'PENDING', workflow: 'neu_angelegt' } }),
    }));
    const onClose = vi.fn();
    const view = controllerFor(client, { contract: 'v8', openMode: 'correction', onClose });
    try {
        await view.start();
        expect(view.editor.text.value).toBe('');
        expect(view.ownReportDraft.value).toBe(type === 'bericht');
        expect(view.asrWait.value?.asr_wait_message).toBe(recognition ? 'Text wird erstellt …' : undefined);
        if (type === 'bericht') {
            expect(await view.finishReport()).toBe(true);
            expect(onClose).not.toHaveBeenCalled();
            expect(await view.finishReport(true)).toBe(true);
            expect(onClose).toHaveBeenCalledWith({ dictationId: 'd1' });
        }
    } finally {
        await view.dispose();
    }
});

it('inserts an eligible text block at the selection as one undoable edit', async () => {
    let eligible = true;
    const client = fakeClient(base({
        'GET /dictations/d1/correction': ok(correction({ document: { schema_version: 1, nodes: [
            { id: 'g1', kind: 'graphic', object_id: 'a'.repeat(64), alt_text: 'Logo' },
        ] } })),
        'GET /resources/text-blocks': ok({ items: [{ id: 'block-1', title: 'Testbaustein' }], next_cursor: null }),
        'GET /resources/text-blocks/block-1': () => eligible
            ? ok({ insert_text: 'Praxis' }) : fail('http', 404, 'nicht gefunden'),
    }));
    const ref = (value) => ({ value });
    const vue = { ref, shallowRef: ref, computed: (read) => ({ get value() { return read(); } }) };
    const view = CorrectionBody.setup({ client, dictationId: 'd1', currentUser: user, vue });
    try {
        await view.c.start();
        await view.c.editor.acquire();
        expect(view.documentMode.value).toBe(false);
        expect(view.canEdit.value).toBe(true);
        const editor = { selectionStart: 6, selectionEnd: 10, setSelectionRange: vi.fn(), focus: vi.fn() };
        view.setTextEl(editor);
        await view.toggleChoice({});
        expect(view.blocks.value.items).toEqual([{ id: 'block-1', title: 'Testbaustein' }]);
        await view.pickBlock('block-1');
        expect(view.choice.value.preview).toBe('Praxis');
        expect(view.text.value).toBe('Hallo Welt heute');
        view.insertChoice();
        await new Promise((resolve) => setTimeout(resolve, 0));
        expect(view.text.value).toBe('Hallo Praxis heute');
        expect(editor.setSelectionRange).toHaveBeenCalledWith(12, 12);
        expect(editor.focus).toHaveBeenCalled();
        expect(view.tb.undo()).toBe(true);
        expect(view.text.value).toBe('Hallo Welt heute');
        eligible = false;
        await view.toggleChoice({});
        await view.pickBlock('block-1');
        expect(view.text.value).toBe('Hallo Welt heute');
        expect(view.blocksError.value).toBe(TEXT.blocksFailed);
    } finally {
        view.c.dispose();
    }
});

async function openForEdit(client, extra = {}) {
    const c = controllerFor(client, extra);
    await c.start();
    await c.editor.acquire();
    return c;
}

describe('dictation files', () => {
    const snapshot = (extra = {}) => ok(correction({ bundle_version: 3, audio_revision_id: 'a1', ...extra }));

    it.each([['sdict', 'application/zip'], ['rtf', 'application/rtf'], ['txt', 'text/plain;charset=utf-8']])(
        'downloads %s from the versioned export route', async (format, type) => {
            const path = `/bundles/d1/export?format=${format}&version=3`;
            const blob = new Blob(['test'], { type });
            const client = fakeClient(base({ 'GET /dictations/d1/correction': snapshot(), ['GET ' + path]: ok(blob) }));
            const downloadSession = vi.fn();
            const c = controllerFor(client, { downloadSession });
            await c.start();
            try {
                expect(await c.saveSession(format)).toBe(true);
                expect(client.request).toHaveBeenCalledWith(path, { responseType: 'blob' });
                expect(downloadSession).toHaveBeenCalledWith(blob, format);
                expect(c.fileMessage.value).toContain(`diktat.${format}`);
            } finally { c.dispose(); }
        },
    );

    it.each(['sdict', 'rtf', 'txt'])('reloads only after a committed %s import', async (format) => {
        const synced = format === 'sdict';
        const revision = synced ? 'a2' : 'a1';
        const confirm = vi.fn(() => true);
        const file = Object.assign(new Blob(['test']), { name: `test.${format}` });
        let committed = false;
        const path = `/bundles/d1/import?format=${format}`;
        const client = fakeClient(base({
            'GET /dictations/d1/correction': () => committed ? snapshot({ text: 'Geöffnet', text_revision_id: 'r2',
                bundle_version: 4, audio_revision_id: revision, audio_synced: synced }) : snapshot(),
            'GET /dictations/d1/audio-revisions/current': () => ok({ revision_id: committed ? revision : 'a1', segments: [] }),
            ['POST ' + path]: () => { committed = true; return ok({ status: 'committed', audio_synced: synced }); },
        }));
        const c = await openForEdit(client, { contract: 'v8', confirm });
        try {
            c.setText('Nicht gespeicherte Änderung');
            expect(await c.openSession(file)).toBe(true);
            expect(confirm).toHaveBeenCalledWith(expect.stringContaining('Nicht gespeicherte Änderungen gehen verloren'));
            expect(client.request).toHaveBeenCalledWith(path, { method: 'POST', rawBody: file, ifMatch: '"3"', idempotencyKey: expect.any(String) });
            expect(c.editor.text.value).toBe('Geöffnet');
            expect(c.editor.dirty.value).toBe(false);
            expect(c.editor.audio.value.revisionId).toBe(revision);
            expect(c.editor.audioSynced.value).toBe(synced);
            expect(c.fileMessage.value).toContain(synced ? 'mit Text und Ton' : 'Die Datei enthielt keinen Ton');
        } finally { c.dispose(); }
    });

    it('preserves local edits and the playing audio on cancellation and refusal', async () => {
        const confirm = vi.fn().mockReturnValueOnce(false).mockReturnValueOnce(true);
        const path = '/bundles/d1/import?format=sdict';
        const client = fakeClient(base({ 'GET /dictations/d1/correction': snapshot(), ['POST ' + path]: fail('validation', 400, '') }));
        const c = await openForEdit(client, { confirm });
        const file = { name: 'test.sdict' };
        try {
            c.setText('Meine Änderungen');
            const audio = new FakeAudio();
            c.bindAudio(audio);
            audio.currentTime = 3;
            await audio.play();
            const previous = c.editor.audio.value;
            await c.openSession(file);
            expect(count(client, 'POST', path)).toBe(0);
            expect(await c.openSession(file)).toBe(false);
            expect(count(client, 'POST', path)).toBe(1);
            expect(c.editor.text.value).toBe('Meine Änderungen');
            expect(c.editor.dirty.value).toBe(true);
            expect(c.editor.audio.value).toBe(previous);
            expect(audio.currentTime).toBe(3);
            expect(audio.paused).toBe(false);
            expect(c.fileError.value).toBe(true);
            expect(c.fileMessage.value).toContain('nicht geöffnet');
        } finally { c.dispose(); }
    });

    it('pauses review confirmations while a file is being opened', async () => {
        const importPath = '/bundles/d1/import?format=txt';
        const markerPath = '/dictations/d1/correction/review-markers';
        const confirmPath = markerPath + '/m1/confirm';
        let finishImport;
        const pendingImport = new Promise((resolve) => { finishImport = resolve; });
        const client = fakeClient(base({
            'GET /dictations/d1/correction': snapshot(),
            ['GET ' + markerPath]: ok({ text_revision_id: 'r1', review_markers: [{ id: 'm1', label: 'Hallo', anchor_offset: 0 }] }),
            ['POST ' + importPath]: () => pendingImport,
            ['POST ' + confirmPath]: ok({ id: 'm1', text_revision_id: 'r1', confirmed: true }),
        }));
        const onSessionEnd = vi.fn();
        const c = await openForEdit(client, { confirm: () => true, onSessionEnd });
        const opening = c.openSession({ name: 'test.txt' });
        try {
            await vi.waitFor(() => expect(count(client, 'POST', importPath)).toBe(1));
            expect(c.setText('Änderung während des Ladens')).toBe(false);
            expect(await c.close()).toBe(false);
            expect(await c.leaseRun.release()).toBe(false);
            expect(count(client, 'POST', '/leases/release')).toBe(0);
            expect(onSessionEnd).not.toHaveBeenCalled();
            expect(await c.confirmReview('m1')).toMatchObject({ ok: false, code: 'readOnly' });
            expect(count(client, 'POST', confirmPath)).toBe(0);

            finishImport(fail('validation', 400, ''));
            expect(await opening).toBe(false);
            expect(await c.confirmReview('m1')).toEqual({ ok: true });
            expect(await c.leaseRun.release()).toBe(true);
            expect(count(client, 'POST', '/leases/release')).toBe(1);
            expect(onSessionEnd.mock.calls).toEqual([[false]]);
        } finally {
            finishImport(fail('validation', 400, ''));
            c.dispose();
        }
    });

    it('keeps file import locked during recognition and serializes exports with the manual switch', async () => {
        const exportPath = '/bundles/d1/export?format=txt&version=3';
        const skipPath = '/dictations/d1/asr/skip';
        const confirm = vi.fn(() => true);
        let finishExport;
        const pendingExport = new Promise((resolve) => { finishExport = resolve; });
        const exportResult = ok(new Blob(['test'], { type: 'text/plain' }));
        const client = fakeClient(base({
            'GET /dictations/d1/correction': snapshot(),
            'GET /dictations/d1/detail': ok({ asr_wait_message: 'Spracherkennung läuft …', can_start_manual: true, etag: '"1"' }),
            ['GET ' + exportPath]: () => pendingExport,
            ['POST ' + skipPath]: fail('network', 0, ''),
        }));
        const c = await openForEdit(client, { contract: 'v8', confirm, downloadSession: vi.fn() });
        try {
            expect(c.editor.canEdit.value).toBe(true);
            expect(c.setText('Zu früh')).toBe(false);
            expect(await c.openSession({ name: 'test.txt' })).toBe(false);
            expect(confirm).not.toHaveBeenCalled();

            const exporting = c.saveSession('txt');
            expect(await c.skipAsr()).toBe(false);
            expect(count(client, 'POST', skipPath)).toBe(0);
            finishExport(exportResult);
            expect(await exporting).toBe(true);

            const skipping = c.skipAsr();
            expect(await c.saveSession('txt')).toBe(false);
            expect(await skipping).toBe(false);
            expect(count(client, 'GET', exportPath)).toBe(1);
            expect(count(client, 'POST', skipPath)).toBe(1);
        } finally {
            finishExport(exportResult);
            c.dispose();
        }
    });
});

describe('compose-correction contract', () => {
    it.each([
        [null, '', false], [null, 'Erste Zeile\n', false], ['graphic', '', false], ['paragraph', '', false],
        [null, 'Erste Zeile\n', true],
    ])('opens an editable draft from the hotkey and writes only on submit (%s, prefix: %j, structured: %s)', async (documentPayload, prefix, structured) => {
        const text = prefix + 'Hallo   Welt heute';
        const nodes = documentPayload === 'paragraph' ? [{ id: 'p1', kind: 'paragraph', level: 0, runs: [
            { id: 'r1', text, bold: false, italic: false, underline: false, audio_anchor_id: null },
        ] }] : [{ kind: 'graphic' }];
        const client = fakeClient(base({
            'GET /dictations/d1/correction': ok(correction({
                text, links: [], ...(documentPayload && { document: { schema_version: 1, nodes } }),
            })),
        }));
        const vue = {
            ref: (value) => ({ value }), shallowRef: (value) => ({ value }),
            computed: (fn) => ({ get value() { return fn(); } }), nextTick: async () => {},
            defineAsyncComponent: (loader) => loader,
        };
        // Exercise the retained document handler without enabling it in the mounted editor.
        const useSave = correctionSave.useCorrectionSave;
        const documentFixture = structured && vi.spyOn(correctionSave, 'useCorrectionSave')
            .mockImplementationOnce((options) => useSave({ ...options, document: true }));
        let ui;
        try {
            ui = CorrectionBody.setup({ client, vue, dictationId: 'd1', currentUser: { id: 9 } });
        } finally {
            if (documentFixture) documentFixture.mockRestore();
        }
        await ui.c.start();
        await ui.c.editor.acquire();
        // Owner 2026-11-28 (emergency): the mounted editor stays on the word-aligned text view even when the
        // correction carries a document (P-085 rich-text mode dropped), unless the retained handler is exercised.
        expect(ui.documentMode.value).toBe(structured);
        const offset = structured ? 0 : prefix.length;
        const area = { selectionStart: offset, selectionEnd: offset, focus: vi.fn() };
        const ownerDocument = { hasFocus: vi.fn(() => true) };
        const currentTarget = { ownerDocument, contains: (target) => target === area };
        if (structured) {
            const node = ui.doc.doc.value.nodes.at(-1);
            area.dataset = { runId: node.runs[0].id };
            ui.setRunRoot({ querySelector: (selector) => (selector === '[data-run-id="' + node.runs[0].id + '"]' ? area : null), contains: (target) => target === area });
            ui.onRunSelection({ type: 'focus' }, node.id, node.runs[0].id);
        } else {
            ui.setTextEl(area);
        }
        const press = (extra = {}) => ui.onSectionKeydown({
            target: area, currentTarget, ctrlKey: true, altKey: true, key: 'p', preventDefault: vi.fn(), ...extra,
        });
        press();
        expect(ui.entryDraft.value).toBeNull();
        area.selectionEnd += 'Hallo   Welt'.length;
        press({ repeat: true });
        press({ isComposing: true });
        press({ getModifierState: (key) => key === 'AltGraph' });
        press({ target: {} });
        ownerDocument.hasFocus.mockReturnValueOnce(false);
        press();
        ui.entryDialog.value = { contains: (target) => target === area };
        press();
        ui.entryDialog.value = null;
        expect(ui.entryDraft.value).toBeNull();
        press({ ctrlKey: false, metaKey: true, key: 'π', code: 'KeyP' });
        expect(ui.entryDraft.value).toMatchObject({ entry: null, written: 'Hallo Welt', spoken: '' });
        expect(client.calls.some(({ path }) => path === '/vocabulary/additions')).toBe(false);
        ui.entryDraft.value.written = 'Hallo Erde';
        ui.entryDraft.value.spoken = 'hallo er de';
        await ui.saveEntry();
        expect(client.calls.find(({ path }) => path === '/vocabulary/additions').options.body).toEqual({
            scope: 'user', create_only: true, written: 'Hallo Erde', spoken: 'hallo er de',
        });
        expect(ui.c.editor.text.value).toBe(text);
        expect(area.focus).toHaveBeenCalledOnce();
        await ui.c.dispose();
    });

    it('exports the view and registers it as clinic-correction-view', () => {
        const app = { component: vi.fn() };
        expect(registerCorrectionView(app)).toBe(app);
        expect(app.component).toHaveBeenCalledWith('clinic-correction-view', CorrectionView);
        expect(Object.keys(CorrectionView.props)).toEqual(expect.arrayContaining(['client', 'dictationId', 'currentUser', 'vue']));
        expect(CorrectionView.emits).toContain('close');
    });

    it('composes the editor and finish building blocks and reuses tokens, api-client and key bindings', () => {
        const expected = [
            'correction-editor-ui', 'correction-alignment-ui', 'correction-waveform-ui', 'playback-tempo-ui',
            'correction-modes-ui', 'correction-save-ui', 'audio-markers-ui', 'playback-gain-ui',
            'correction-toolbar-ui', 'richtext-editor-ui', 'finish-options-ui', 'workflow-actions-ui',
            'correction-player-position', 'worklist-ui', 'tokens', 'api-client', 'recorder-phases-ui', 'handmic-webhid',
            'key-bindings-ui', 'vocabulary-ui', 'recordings-ui', 'correction-vocabulary-ui',
        ].map((mod) => `./${mod}.js`).sort();
        const imports = [...source.matchAll(/from '(\.\/[^']+)'/g)].map((m) => m[1]);
        expect(imports).toHaveLength(new Set(imports).size);
        expect(imports).toContain('./vocabulary-ui.js');
        expect(imports).toHaveLength(22);
        expect(imports.sort()).toEqual(expected);
    });

    it('keeps the fixed finish command in the focused section alongside personal shortcuts', () => {
        const ref = (value) => ({ value });
        const vue = { ref, shallowRef: ref, reactive: (value) => value, computed: (fn) => ({ get value() { return fn(); } }) };
        const view = CorrectionBody.setup({ client: fakeClient(), dictationId: 'd1', currentUser: user, vue, active: true });
        const finish = vi.fn();
        view.finishOptions.value = { onKeydown: finish };
        const hasFocus = vi.fn(() => false);
        const event = { key: 'F5', currentTarget: { ownerDocument: { hasFocus } },
            stopPropagation: vi.fn(), preventDefault: vi.fn() };

        view.onSectionKeydown(event);
        expect(finish).not.toHaveBeenCalled();
        hasFocus.mockReturnValue(true);
        view.onSectionKeydown(event);
        expect(finish).toHaveBeenCalledOnce();
        expect(finish).toHaveBeenCalledWith(event);
        expect(event.stopPropagation).toHaveBeenCalledOnce();
        expect(event.preventDefault).toHaveBeenCalledOnce();
        expect(view.SHORTCUTS.value).toContainEqual(['Fertigstellen (wenn verfügbar)', 'F5']);
        const chords = view.SHORTCUTS.value.map((row) => row[1]);
        expect(chords).toContain('Strg/Cmd+Eingabe');
        expect(chords.join('\n')).not.toMatch(/(?:^|[+/ ])(?:Enter|Shift)(?:$|[+/ ])/m);
        view.c.dispose();
    });

    it('does not propose from a different saved body or after its view has closed', async () => {
        const client = fakeClient(base());
        const c = await openForEdit(client);
        const text = c.editor.text.value;
        await c.vocabulary.propose({ text: text + 'ä', start: 0, end: 2 });
        expect(c.vocabulary.feedback.value).toMatchObject({ error: true });
        expect(count(client, 'POST', '/vocabulary-proposal')).toBe(0);

        let confirm;
        client.request.mockImplementationOnce(() => new Promise((resolve) => { confirm = resolve; }));
        const marking = c.vocabulary.propose({ text, start: 0, end: 2 });
        c.dispose();
        confirm(ok(correction()));
        await marking;
        expect(count(client, 'POST', '/vocabulary-proposal')).toBe(0);
        expect(c.vocabulary.pending.value).toBe(false);
    });

    it('ignores repeated activation and drops a selection when the editor reloads during confirmation', async () => {
        const client = fakeClient(base());
        const c = await openForEdit(client);
        try {
            let confirm;
            client.request.mockImplementationOnce(() => new Promise((resolve) => { confirm = resolve; }));
            const selection = { text: c.editor.text.value, start: 0, end: 5 };
            const marking = c.vocabulary.propose(selection);
            const requests = client.request.mock.calls.length;
            await c.vocabulary.propose(selection);
            expect(client.request).toHaveBeenCalledTimes(requests);
            const loaded = c.loadGeneration.value;
            expect((await c.load()).ok).toBe(true);
            expect(c.loadGeneration.value).toBeGreaterThan(loaded);
            expect(c.editor.canEdit.value).toBe(true);
            confirm(ok(correction()));
            await marking;
            expect(count(client, 'POST', '/vocabulary-proposal')).toBe(0);
            expect(c.vocabulary.pending.value).toBe(false);
            expect(c.vocabulary.feedback.value).toBeNull();
        } finally {
            c.dispose();
        }
    });

    it.each([
        ['further edits', (c) => c.setText('Hallo neue Welt')],
        ['release of the edit lock', (c) => c.editor.release()],
    ])('does not propose if confirmation is overtaken by %s', async (_, change) => {
        const client = fakeClient(base());
        const c = await openForEdit(client);
        try {
            let confirm;
            client.request.mockImplementationOnce(() => new Promise((resolve) => { confirm = resolve; }));
            const marking = c.vocabulary.propose({ text: c.editor.text.value, start: 0, end: 5 });
            await change(c);
            confirm(ok(correction()));
            await marking;
            expect(count(client, 'POST', '/vocabulary-proposal')).toBe(0);
        } finally {
            c.dispose();
        }
    });

    it('maps both ends into the saved NFC text only when normalization preserves the selection boundaries', async () => {
        const client = fakeClient(base({
            'GET /dictations/d1/correction': ok(correction({ text: 'Ä 🩺 Übung heute' })),
            'POST /dictations/d1/correction/vocabulary-proposal': ok({
                id: 'v1', status: 'PENDING', text_revision_id: 'r1', written: 'Übung', published: false,
            }),
        }));
        const c = await openForEdit(client);
        try {
            const text = 'A\u0308 🩺 U\u0308bung heute';
            await c.vocabulary.propose({ text, start: 7, end: 12 });
            expect(c.vocabulary.feedback.value).toMatchObject({ error: true });
            expect(count(client, 'POST', '/vocabulary-proposal')).toBe(0);
            await c.vocabulary.propose({ text, start: 6, end: 12 });
            expect(client.calls.find(({ path }) => path.endsWith('/vocabulary-proposal'))?.options.body).toEqual({
                expected_text_revision_id: 'r1', selection_start: 5, selection_end: 10, lease_generation: 1,
            });
            expect(c.vocabulary.feedback.value).toMatchObject({ error: false });
        } finally {
            c.dispose();
        }
    });

    it('uses German labels, tokens only, keyboard-operable native controls and no browser storage', () => {
        const template = JSON.stringify(Object.values(CorrectionView.components || {}).map((c) => c.template));
        expect(template).toContain('ccv-title');
        expect(template).toContain('aria-labelledby');
        expect(template).toContain('role=\\"toolbar\\"');
        expect(template).toContain('role=\\"radiogroup\\"');
        expect(template).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
        expect(source).not.toMatch(/localStorage|sessionStorage|indexedDB/);
        expect(TEXT.title).toBe('Korrektur');
        expect(TEXT.close).toBe('Schliessen');
    });

    it('shows no patient data (W16): the view carries the dictation id only', () => {
        const template = JSON.stringify(Object.values(CorrectionView.components).map((c) => c.template));
        expect(template).not.toMatch(/patient|Patient|Fall-ID|Titel|Empf/);
    });

    it('re-keys the inner body on account, dictation and mode changes', () => {
        expect(CorrectionView.template).toContain(':key="JSON.stringify([currentUser?.id, dictationId, openMode])"');
    });

    it('requires a dictation id and a current user id', () => {
        expect(() => createCorrectionViewController({ client: fakeClient(), currentUser: user })).toThrow(/dictationId/);
        expect(() => createCorrectionViewController({ client: fakeClient(), dictationId: 'd1' })).toThrow(/currentUser/);
    });

    it('uses the 3 second skip step of the tempo block', () => {
        expect(STEP_SECONDS).toBe(3);
        expect(createCorrectionViewController({ client: fakeClient(base()), dictationId: 'd1', currentUser: user }).stepSeconds).toBe(3);
    });
});

describe('session-end review', () => {
    it('defers a pending automatic lease until the editor is visible again', async () => {
        let allowLease;
        const permission = new Promise((resolve) => { allowLease = resolve; });
        const canAcquire = ok({ may_acquire: true });
        const lookup = vi.fn().mockReturnValueOnce(permission).mockResolvedValue(canAcquire);
        const client = fakeClient(base({ 'GET /dictations/d1/leases': lookup }));
        const c = controllerFor(client, { openMode: 'correction', contract: 'v8', pedal: false });
        try {
            const opened = c.start();
            await vi.waitFor(() => expect(lookup).toHaveBeenCalledOnce());
            c.setActive(false);
            allowLease(canAcquire);
            await opened;
            expect(count(client, 'POST', '/leases')).toBe(0);

            c.setActive(true);
            await vi.waitFor(() => expect(c.editor.lease.value.status).toBe('held'));
            expect(count(client, 'POST', '/leases')).toBe(1);
        } finally {
            await c.dispose();
        }
    });

    it('waits for an opening edit lease before releasing it and reviewing', async () => {
        let allowOpen;
        const opening = new Promise((resolve) => { allowOpen = resolve; });
        const onSessionEnd = vi.fn();
        const onClose = vi.fn();
        const client = fakeClient(base({ 'GET /dictations/d1/leases': () => opening }));
        const c = controllerFor(client, { openMode: 'correction', contract: 'v8', onSessionEnd, onClose, pedal: false });
        try {
            const started = c.start();
            const closed = c.close();
            expect(onClose).not.toHaveBeenCalled();
            allowOpen(ok({ may_acquire: true }));
            await started;
            expect(await closed).toBe(true);
            const writes = client.calls.filter((call) => call.method === 'POST');
            expect(writes.map((call) => call.path)).toEqual(['/dictations/d1/leases', '/dictations/d1/leases/release']);
            expect(onSessionEnd.mock.calls).toEqual([[true]]);
            expect(onSessionEnd.mock.invocationCallOrder[0]).toBeLessThan(onClose.mock.invocationCallOrder[0]);
        } finally {
            c.dispose();
        }
    });

    it('waits for save and verified release, replays an unknown release, then waits for dismissal', async () => {
        let dismiss;
        const dialog = new Promise((resolve) => { dismiss = resolve; });
        const onSessionEnd = vi.fn(() => dialog);
        const onClose = vi.fn();
        const release = vi.fn().mockResolvedValueOnce(fail('network', 0, 'Verbindung unterbrochen'))
            .mockResolvedValueOnce(ok({}));
        const client = fakeClient(base({ 'POST /dictations/d1/leases/release': release }));
        const c = await openForEdit(client, { onSessionEnd, onClose, contract: 'v8', pedal: false });
        try {
            c.setText('Ein weiteres Wort');
            expect(await c.close()).toBe(false);
            expect(onSessionEnd).not.toHaveBeenCalled();
            expect(onClose).not.toHaveBeenCalled();
            expect(c.closeMessage.value).toBe(TEXT.closeReleaseFailed);
            const closing = c.close();
            await vi.waitFor(() => expect(onSessionEnd).toHaveBeenCalledOnce());
            const writes = client.calls.filter((x) => x.method === 'POST').slice(-3);
            expect(writes.map((x) => x.path.split('/d1')[1])).toEqual(['/correction/save', '/leases/release', '/leases/release']);
            expect(writes[2].options).toEqual(writes[1].options);
            expect(await c.close()).toBe(false);
            expect(onClose).not.toHaveBeenCalled();
            dismiss();
            expect(await closing).toBe(true);
            expect(onClose).toHaveBeenCalledOnce();
        } finally {
            c.dispose();
        }
    });

    it('ends editing without leaving the editor', async () => {
        const onSessionEnd = vi.fn();
        const onClose = vi.fn();
        const c = await openForEdit(fakeClient(base()), { onSessionEnd, onClose, pedal: false });
        try {
            expect(await c.leaseRun.release()).toBe(true);
            expect(onSessionEnd).toHaveBeenCalledOnce();
            expect(onClose).not.toHaveBeenCalled();
            expect(await c.close()).toBe(true);
            expect(onSessionEnd).toHaveBeenCalledOnce();
        } finally {
            c.dispose();
        }
    });

    it('offers a quiet hint after editing ends and keeps the proposals when dismissed', async () => {
        const proposal = { id: '11111111-1111-4111-8111-111111111111', written_form: 'Pruefwort',
            operation: 'ADD', status: 'PENDING', revision: 3, resource_type: 'vocabulary' };
        let respond;
        const reviews = vi.fn(() => new Promise(resolve => { respond = resolve; }));
        const client = fakeClient(base({
            'GET /resources/vocabulary/reviews?scope_type=user&scope_id=7&status=OPEN': reviews,
            'GET /dictations/d2/correction': ok(correction({ dictation_id: 'd2' })),
            'POST /dictations/d2/leases': lease(),
            'POST /dictations/d2/leases/release': ok({}),
        }));
        const ref = (value) => ({ value });
        const vue = { ref, shallowRef: ref, computed: (read) => ({ get value() { return read(); } }),
            nextTick: (fn) => Promise.resolve().then(fn) };
        const props = { client, dictationId: 'd1', currentUser: user, vue, active: true };
        const view = CorrectionBody.setup(props);
        try {
            await view.c.start();
            await view.c.editor.acquire();
            expect(view.c.editor.lease.value.status).toBe('held');
            expect(view.vocabHint.value).toBe(0);
            expect(await view.c.leaseRun.release()).toBe(true);
            await vi.waitFor(() => expect(reviews).toHaveBeenCalledOnce());
            expect(view.vocabHint.value).toBe(0);
            respond(ok({ items: [proposal], revision: 3, next_cursor: null }));
            await vi.waitFor(() => expect(view.vocabHint.value).toBe(1));
            expect(view.sessionReviewOpen.value).toBe(false);
            const requests = client.request.mock.calls.length;
            view.hideVocabHint();
            expect(view.vocabHint.value).toBe(0);
            expect(client.request).toHaveBeenCalledTimes(requests);
            expect(client.command).not.toHaveBeenCalled();
            const reopened = CorrectionBody.setup(props);
            try {
                await reopened.c.start();
                await reopened.c.editor.acquire();
                expect(await reopened.c.leaseRun.release()).toBe(true);
                expect(reopened.vocabHint.value).toBe(0);
                expect(reviews).toHaveBeenCalledOnce();
            } finally {
                reopened.c.dispose();
            }
            const other = CorrectionBody.setup({ ...props, dictationId: 'd2' });
            try {
                await other.c.start();
                await other.c.editor.acquire();
                expect(await other.c.leaseRun.release()).toBe(true);
                await vi.waitFor(() => expect(reviews).toHaveBeenCalledTimes(2));
                respond(ok({ items: [proposal], revision: 3, next_cursor: null }));
                await vi.waitFor(() => expect(other.vocabHint.value).toBe(1));
            } finally {
                other.c.dispose();
            }
        } finally {
            view.c.dispose();
        }
    });

    it('closes a read-only view without a review or a release request', async () => {
        const onSessionEnd = vi.fn();
        const client = fakeClient(base());
        const c = controllerFor(client, { onSessionEnd, pedal: false });
        try {
            await c.start();
            expect(await c.close()).toBe(true);
            expect(onSessionEnd).not.toHaveBeenCalled();
            expect(count(client, 'POST', '/leases/release')).toBe(0);
        } finally {
            c.dispose();
        }
    });
});

describe('loading and shared state', () => {
    it('requests missing word alignment once the current audio is playable', async () => {
        const client = fakeClient(base({
            'GET /dictations/d1/leases': ok({ may_acquire: true }),
            'GET /transcript-revisions/r1/document': ok({ document_hash: 'synthetic-hash' }),
            'GET /alignment?audio_revision_id=a1&transcript_revision_id=r1': {
                ...fail('http', 404, 'Keine Ausrichtung'), code: 'ALIGNMENT_NOT_FOUND',
            },
            'POST /alignment': ok({ state: 'failed' }),
        }));
        const c = controllerFor(client, { openMode: 'correction' });
        const audio = new FakeAudio();
        audio.readyState = 0;
        c.bindAudio(audio);
        try {
            await c.start();
            expect(c.editor.canEdit.value).toBe(true);
            expect(count(client, 'POST', '/alignment')).toBe(0);

            await c.load();
            expect(count(client, 'POST', '/alignment')).toBe(0);
            audio.src = new URL(c.editor.audio.value.src, 'http://localhost').href;
            audio.getAttribute = () => c.editor.audio.value.src;
            audio.readyState = 1;
            audio.currentSrc = 'http://localhost/previous-audio-revision';
            audio.dispatchEvent(new Event('loadedmetadata'));
            expect(count(client, 'POST', '/alignment')).toBe(0);

            audio.currentSrc = audio.src;
            audio.dispatchEvent(new Event('loadedmetadata'));
            audio.dispatchEvent(new Event('loadedmetadata'));
            expect(count(client, 'POST', '/alignment')).toBe(1);
        } finally {
            c.dispose();
        }
    });

    it('loads text, audio revision, links, resume position and defaults to the W6 mode', async () => {
        const client = fakeClient(base());
        const c = controllerFor(client);
        const res = await c.start();
        expect(res.ok).toBe(true);
        expect(c.ready.value).toBe(true);
        expect(c.editor.text.value).toBe('Hallo Welt heute');
        expect(c.editor.audio.value.revisionId).toBe('a1');
        expect(c.alignment.status.value).toBe('ready');
        expect(c.alignment.segments.value.some((s) => s.aligned)).toBe(true);
        expect(c.saver.resumePosition.value).toBe(4000);
        expect(c.resumeLabel.value).toBe('Letzte gespeicherte Position: 00:04');
        expect(c.modes.mode.value).toBe('stop_on_typing');
        expect(c.modes.status.value).toBe('local'); // preference route is missing: session-only, no storage
        expect(client.switchContext).toHaveBeenCalledWith({ accountId: 7, dictationId: 'd1' });
        c.dispose();
    });

    it('is read-only until the edit lease is held and refuses text changes', async () => {
        const c = controllerFor(fakeClient(base()));
        await c.start();
        expect(c.editor.canEdit.value).toBe(false);
        expect(c.setText('x')).toBe(false);
        expect(c.editor.dirty.value).toBe(false);
        c.dispose();
    });

    it('reports a 403 on load, mounts nothing and recovers on retry', async () => {
        let allow = false;
        const client = fakeClient(base({
            'GET /dictations/d1/correction': () => (allow ? ok(correction()) : fail('permission', 403, 'verboten')),
        }));
        const c = controllerFor(client);
        const res = await c.start();
        expect(res.ok).toBe(false);
        expect(c.ready.value).toBe(false);
        expect(c.editor.error.value.code).toBe('denied');
        expect(c.editor.error.value.message).toBe('Keine Berechtigung für dieses Diktat.');
        allow = true;
        expect((await c.load()).ok).toBe(true);
        expect(c.ready.value).toBe(true);
        expect(c.editor.error.value).toBeNull();
        c.dispose();
    });

    it('passes the recording id for the peaks only from the caller or the audio response', async () => {
        const c = controllerFor(fakeClient(base()), { recordingId: 'rec-9' });
        expect(c.recordingId()).toBe('rec-9');
        const bare = controllerFor(fakeClient(base()));
        expect(bare.recordingId()).toBeNull();
        c.dispose();
        bare.dispose();
    });
});

describe('document preview', () => {
    it('ignores a cancelled response after another template opens and rejects a changed revision', async () => {
        let finishOld;
        const old = new Promise((resolve) => { finishOld = resolve; });
        const client = fakeClient(base({
            'GET /dictations/d1/correction': ok(correction({ links: [] })),
            'GET /templates/old/preview': () => old,
            'GET /templates/current/preview': ok({ text: 'Aktuelle Vorlage', text_revision_id: 'r1' }),
            'GET /templates/stale/preview': ok({ text: 'Veraltete Vorlage', text_revision_id: 'r2' }),
        }));
        const vue = {
            ref: (value) => ({ value }), shallowRef: (value) => ({ value }),
            computed: (fn) => ({ get value() { return fn(); } }),
        };
        const view = CorrectionView.components.CorrectionBody.setup(
            { client, dictationId: 'd1', currentUser: user, vue }, { emit() {} },
        );
        const field = { value: 'Hallo Welt heute', selectionStart: 0, selectionEnd: 0, selectionDirection: 'none' };
        view.setRunRoot({ querySelector: () => field });
        const opener = {};
        try {
            view.setTextEl(field);
            await view.c.start();
            await view.c.editor.acquire();
            await view.toggleChoice(opener);
            const pending = view.pickTemplate('old');
            view.closeChoice();
            await view.toggleChoice(opener);
            await view.pickTemplate('current');
            finishOld(ok({ text: 'Überholte Antwort', text_revision_id: 'r1' }));
            await pending;
            expect(view.choice.value.preview).toBe('Aktuelle Vorlage');

            await view.pickTemplate('stale');
            expect(view.choice.value).toBeNull();
            expect(view.text.value).toBe('Hallo Welt heute');
            expect(view.dirty.value).toBe(false);
        } finally {
            view.c.dispose();
        }
    });
});

describe('save, W10 follow-up, stale revision and retry', () => {
    it('saves with the lease generation, adopts the new revision and reloads the alignment', async () => {
        const client = fakeClient(base());
        const c = await openForEdit(client);
        expect(c.editor.canEdit.value).toBe(true);
        const before = count(client, 'GET', '/dictations/d1/correction');
        const markersKey = c.revisionGeneration.value;
        expect(c.setText('Hallo Welt heute morgen')).toBe(true);
        expect(c.editor.dirty.value).toBe(true);
        const res = await c.save();
        expect(res.ok).toBe(true);
        const post = client.calls.find((x) => x.path.endsWith('/correction/save'));
        expect(post.options.body).toMatchObject({
            text: 'Hallo Welt heute morgen', lease_generation: 1, expected_text_revision_id: 'r1', audio_position_ms: 4000,
        });
        expect(post.options.ifMatch).toBe('"r1"');
        expect(c.editor.textRevisionId.value).toBe('r2');
        expect(c.editor.dirty.value).toBe(false);
        expect(c.saver.state.value).toBe('saved');
        expect(count(client, 'GET', '/dictations/d1/correction')).toBeGreaterThan(before);
        expect(c.revisionGeneration.value).toBe(markersKey + 1);
        c.dispose();
    });

    it('sends the audio position of the player with the save', async () => {
        const client = fakeClient(base());
        const c = await openForEdit(client);
        const audio = new FakeAudio();
        c.bindAudio(audio);
        audio.currentTime = 12.5;
        c.setText('Neu');
        await c.save();
        const post = client.calls.find((x) => x.path.endsWith('/correction/save'));
        expect(post.options.body.audio_position_ms).toBe(12500);
        c.dispose();
    });

    it('Ctrl+S saves from anywhere in the view', async () => {
        const client = fakeClient(base());
        const c = await openForEdit(client);
        c.setText('Anders');
        const prevent = vi.fn();
        expect(c.onShortcut({ ctrlKey: true, key: 'S', preventDefault: prevent })).toBe(true);
        expect(prevent).toHaveBeenCalled();
        await vi.waitFor(() => expect(count(client, 'POST', '/correction/save')).toBe(1));
        expect(c.onShortcut({ key: 's' })).toBe(false);
        c.dispose();
    });

    it('handles a 409 stale revision: conflict state, then reload of the latest text', async () => {
        let stale = true;
        const client = fakeClient(base({
            'POST /dictations/d1/correction/save': fail('conflict', 409, 'veraltet'),
            'GET /dictations/d1/correction': () => ok(stale ? correction() : correction({ text: 'Server', text_revision_id: 'r9' })),
        }));
        const c = await openForEdit(client);
        c.setText('Lokal');
        const res = await c.save();
        expect(res.ok).toBe(false);
        expect(c.saver.state.value).toBe('conflict');
        stale = false;
        const reloaded = await c.reloadLatest();
        expect(reloaded.ok).toBe(true);
        expect(c.editor.text.value).toBe('Server');
        expect(c.editor.dirty.value).toBe(false);
        expect(c.saver.state.value).toBe('saved');
        expect(c.loadGeneration.value).toBeGreaterThan(1);
        c.dispose();
    });

    it.each(['network', 'http', 'audio'])('preserves the draft and conflict on a failed %s reload', async (kind) => {
        let broken = false;
        const client = fakeClient(base({
            'POST /dictations/d1/correction/save': fail('conflict', 409, 'veraltet'),
            'GET /dictations/d1/correction': () => broken && kind !== 'audio' ? fail(kind, 500, '') : ok(correction()),
            'GET /dictations/d1/audio-revisions/current': () => broken && kind === 'audio'
                ? fail('network', 0, '') : ok({ revision_id: 'a1' }),
        }));
        const c = await openForEdit(client);
        const draft = '  Lokaler Text\nZweite Zeile.  ';
        c.setText(draft);
        await c.save();
        const { editor, saver } = c;
        const before = [editor.etag.value, editor.textRevisionId.value, editor.audio.value, saver.conflict.value];
        broken = true;
        expect((await c.reloadLatest()).ok).toBe(false);
        expect(editor.text.value).toBe(draft);
        expect(editor.dirty.value).toBe(true);
        expect(editor.canEdit.value).toBe(true);
        expect(saver.state.value).toBe('conflict');
        expect([editor.etag.value, editor.textRevisionId.value, editor.audio.value, saver.conflict.value]).toEqual(before);
        c.dispose();
    });

    it('waits for the running save and blocks overlapping saves and reloads', async () => {
        let complete;
        const client = fakeClient(base({
            'POST /dictations/d1/correction/save': () => new Promise(resolve => { complete = resolve; }),
        }));
        const c = await openForEdit(client);
        c.setText('Lokaler Text');
        const save = c.save();
        const before = count(client, 'GET', '/correction');
        const reload = c.reloadLatest();
        expect(await c.reloadLatest()).toMatchObject({ ok: false });
        expect(await c.save()).toMatchObject({ ok: false });
        expect(c.setText('Später')).toBe(false);
        expect(count(client, 'GET', '/correction')).toBe(before);
        complete(ok({ text_revision_id: 'r2' }));
        await save;
        expect((await reload).ok).toBe(true);
        expect(c.loadGeneration.value).toBe(2);
        expect(count(client, 'POST', '/correction/save')).toBe(1);
        expect(c.editor.text.value).toBe(correction().text);
        expect(c.editor.dirty.value).toBe(false);
        c.dispose();
    });

    it('keeps the idempotency key when a network failure is retried', async () => {
        let attempt = 0;
        const client = fakeClient(base({
            'POST /dictations/d1/correction/save': () => {
                attempt += 1;
                return attempt === 1 ? fail('network', 0, 'offline') : ok({ text_revision_id: 'r2', state_version: 2 });
            },
        }));
        const c = await openForEdit(client);
        c.setText('Retry');
        const first = await c.save();
        expect(first.ok).toBe(false);
        expect(first.retryable).toBe(true);
        expect(c.saver.state.value).toBe('unsaved');
        const second = await c.save();
        expect(second.ok).toBe(true);
        const posts = client.calls.filter((x) => x.path.endsWith('/correction/save'));
        expect(posts).toHaveLength(2);
        expect(posts[1].options.idempotencyKey).toBe(posts[0].options.idempotencyKey);
        c.dispose();
    });

    it('reports a lost lease (423) and a refused save (403) without claiming success', async () => {
        const client = fakeClient(base({ 'POST /dictations/d1/correction/save': fail('http', 423, 'gesperrt') }));
        const c = await openForEdit(client);
        c.setText('Weg');
        expect((await c.save()).state).toBe('lost');
        c.dispose();

        const denied = fakeClient(base({ 'POST /dictations/d1/correction/save': fail('permission', 403, 'verboten') }));
        const d = await openForEdit(denied);
        d.setText('Nein');
        const res = await d.save();
        expect(res.ok).toBe(false);
        expect(d.saver.state.value).toBe('lost');
        expect(d.saver.message.value).toBe('Keine Berechtigung zum Speichern.');
        expect(d.editor.dirty.value).toBe(true);
        d.dispose();
    });

    it('close saves unsaved edits first and stays open when the save fails', async () => {
        const onClose = vi.fn();
        const failing = fakeClient(base({ 'POST /dictations/d1/correction/save': fail('http', 500, 'kaputt') }));
        const c = await openForEdit(failing, { onClose });
        c.setText('Offen');
        expect(await c.close()).toBe(false);
        expect(onClose).not.toHaveBeenCalled();
        expect(c.closeMessage.value).toBe(TEXT.closeFailed);
        c.dispose();

        const good = await openForEdit(fakeClient(base()), { onClose });
        good.setText('Fertig');
        expect(await good.close()).toBe(true);
        expect(onClose).toHaveBeenCalledWith({ dictationId: 'd1' });
        good.dispose();
    });

    it('the lease adapter exposes the authoritative editor lease and ignores controller-only calls', async () => {
        const c = await openForEdit(fakeClient(base()));
        const adapter = createLeaseAdapter(c.editor, null);
        expect(adapter.getState().generation).toBe(1);
        expect(adapter.setUnsaved(null)).toBe(false);
        expect(typeof adapter.subscribe(() => {})).toBe('function');
        const own = { getState: () => ({}) };
        expect(createLeaseAdapter({ leaseController: own }, null)).toBe(own);
        c.dispose();
    });
});

describe('shared audio element', () => {
    it('feeds the current word, the save position and the modes from one element', async () => {
        const c = await openForEdit(fakeClient(base()));
        const audio = new FakeAudio();
        c.bindAudio(audio);
        expect(c.audioEl.value).toBe(audio);
        audio.currentTime = 1.2;
        audio.dispatchEvent(new Event('timeupdate'));
        expect(c.alignment.currentWord.value).toMatchObject({ id: 'l2' });
        expect(c.getPositionMs()).toBe(1200);
        c.seek(3);
        expect(audio.currentTime).toBe(3);
        expect(c.seekToResume()).toBe(true);
        expect(audio.currentTime).toBe(4);
        c.dispose();
    });

    it('stop-on-typing pauses at the first key and resumes before the pause position after the idle time', async () => {
        let now = 0;
        const c = await openForEdit(fakeClient(base()), { modesOptions: { now: () => now, resumeIdleMs: 1500, rewindMs: 2000 } });
        const audio = new FakeAudio();
        c.bindAudio(audio);
        audio.currentTime = 10;
        audio.play();
        c.onKeydown({ key: 'a' });
        expect(audio.paused).toBe(true);
        now = 1600;
        c.modes.tick();
        expect(audio.paused).toBe(false);
        expect(audio.currentTime).toBe(8);
        c.onKeydown({ key: 'Shift' });
        c.onKeydown({ key: 's', ctrlKey: true });
        expect(c.modes.waiting.value).toBe(false);
        c.dispose();
    });

    it('type-while-playing never touches playback', async () => {
        const c = await openForEdit(fakeClient(base()));
        const audio = new FakeAudio();
        c.bindAudio(audio);
        await c.modes.setMode('type_while_playing');
        audio.currentTime = 5;
        audio.play();
        c.onKeydown({ key: 'a' });
        expect(audio.paused).toBe(false);
        c.dispose();
    });

    it('does not attach a late pedal or resume playback while the editor is hidden', async () => {
        const stopPedal = vi.fn();
        const subscribe = vi.fn(() => stopPedal);
        const c = controllerFor(fakeClient(base()), {
            pedalOptions: { target: new EventTarget(), webHid: { subscribe }, settings: { mapping: { F9: 'playPause' } } },
        });
        try {
            const opening = c.start();
            c.setActive(false);
            await opening;
            const pedal = await c.pedalReady();
            expect(pedal.active.value).toBe(false);
            expect(subscribe).not.toHaveBeenCalled();

            c.setActive(true);
            expect(pedal.active.value).toBe(true);
            const audio = new FakeAudio();
            c.bindAudio(audio);
            await audio.play();
            c.onKeydown({ key: 'a' });
            expect(c.modes.waiting.value).toBe(true);
            c.setActive(false);
            expect(stopPedal).toHaveBeenCalledOnce();
            expect(c.modes.waiting.value).toBe(false);
            expect(c.onShortcut({ key: 's', ctrlKey: true })).toBe(false);
            c.setActive(true);
            c.modes.tick();
            expect(audio.paused).toBe(true);
            expect(subscribe).toHaveBeenCalledTimes(2);
        } finally {
            c.dispose();
        }
    });

    it('forwards the text area selection to the alignment and the tempo sync to the current word', async () => {
        const c = await openForEdit(fakeClient(base()));
        c.onSelect({ target: { selectionStart: 0, selectionEnd: 5 } });
        expect(c.alignment.selection.value).toEqual({ start: 0, end: 5 });
        c.onSync({ reason: 'seeked', positionMs: 100, rate: 1 });
        expect(c.alignment.currentWord.value).toMatchObject({ id: 'l1' });
        c.dispose();
    });

    it('gain falls back to "nicht verfügbar" without an AudioContext and uses an injected factory', async () => {
        const plain = await openForEdit(fakeClient(base()));
        plain.bindAudio(new FakeAudio());
        expect(plain.gainState.value.value.available).toBe(false);
        expect(plain.gainState.value.value.message).toBe('Wiedergabeverstärkung ist in diesem Browser nicht verfügbar.');
        plain.dispose();

        const ctx = {
            destination: {},
            resume: vi.fn(async () => {}),
            close: vi.fn(async () => {}),
            createMediaElementSource: () => ({ connect() {} }),
            createGain: () => ({ gain: { value: 1 }, connect() {}, disconnect() {} }),
            createAnalyser: () => ({ fftSize: 32, connect() {}, disconnect() {}, getFloatTimeDomainData() {} }),
        };
        const factory = vi.fn(() => ctx);
        const c = await openForEdit(fakeClient(base()), { createAudioContext: factory });
        const audio = new FakeAudio();
        c.bindAudio(audio);
        expect(factory).toHaveBeenCalledTimes(1);
        expect(c.gainState.value.value.available).toBe(true);
        audio.dispatchEvent(new Event('play'));
        expect(ctx.resume).toHaveBeenCalled();
        c.dispose();
        expect(ctx.close).toHaveBeenCalled();
    });
});

describe('dispose on navigation and dictation switch', () => {
    it('releases the held lease, drops listeners, clears clinical data and never clears the shared client context', async () => {
        const client = fakeClient(base());
        const c = await openForEdit(client);
        const audio = new FakeAudio();
        c.bindAudio(audio);
        c.setText('Vertraulich');
        c.dispose();
        expect(count(client, 'POST', '/leases/release')).toBe(1);
        expect(c.ready.value).toBe(false);
        expect(c.editor.text.value).toBe('');
        expect(c.audioEl.value).toBeNull();
        audio.currentTime = 1.2;
        audio.dispatchEvent(new Event('timeupdate'));
        expect(c.alignment.currentWord.value).toBeNull();
        expect(client.switchContext).not.toHaveBeenCalledWith({ accountId: null, dictationId: null });
        expect((await c.load()).code).toBe('cancelled');
        expect(c.setText('mehr')).toBe(false);
        c.dispose(); // idempotent
        expect(count(client, 'POST', '/leases/release')).toBe(1);
    });

    it('a view that never held the lease sends no release', async () => {
        const client = fakeClient(base());
        const c = controllerFor(client);
        await c.start();
        c.dispose();
        expect(count(client, 'POST', '/leases/release')).toBe(0);
    });

    it('switching to another dictation disposes the first controller and scopes the next to its id', async () => {
        const client = fakeClient({
            ...base(),
            'GET /dictations/d2/correction': ok(correction({ dictation_id: 'd2', text: 'Zwei', text_revision_id: 'q1', links: [] })),
            'GET /dictations/d2/audio-revisions/current': ok({ revision_id: 'b1', segments: [] }),
        });
        const first = await openForEdit(client);
        first.dispose();
        const second = createCorrectionViewController({ client, dictationId: 'd2', currentUser: user, autosaveMs: 0 });
        await second.start();
        expect(second.editor.text.value).toBe('Zwei');
        expect(client.switchContext).toHaveBeenLastCalledWith({ accountId: 7, dictationId: 'd2' });
        expect(first.editor.text.value).toBe('');
        second.dispose();
    });

    it('scopedClient forwards requests and only real context switches', async () => {
        const raw = fakeClient(base());
        const scoped = scopedClient(raw);
        await scoped.request('/x', { method: 'GET' });
        expect(raw.request).toHaveBeenCalledWith('/x', { method: 'GET' });
        scoped.switchContext({ accountId: null, dictationId: null });
        expect(raw.switchContext).not.toHaveBeenCalled();
        scoped.switchContext({ accountId: 1, dictationId: 'd1' });
        expect(raw.switchContext).toHaveBeenCalledWith({ accountId: 1, dictationId: 'd1' });
        expect(() => scopedClient(null)).toThrow(/client/);
    });
});
