import { describe, expect, it, vi } from 'vitest';
import { nameError, openCloudSave } from '../../../static/js/clinic/opencloud-save.js';

const ok = data => ({ outcome: 'ok', data });
const allowed = ok({ enabled: true, connected: true });
const row = (id, canWrite = true) => ({ id, label: id.toUpperCase(), canWrite });
const targets = ok({ items: [row('a'), row('b', false)], cursor: null });
const folder = (ids, canWrite = true) => ok({ trail: ids.map(id => row(id)), here: row(ids.at(-1), canWrite), items: [], cursor: null });
function setup() {
    const state = {}, doc = { id: 'v1', dictationId: 'd1', filename: 'Bericht.md', dirty: false };
    const request = vi.fn(), openWindow = vi.fn();
    const c = openCloudSave({ state, request, source: () => doc, uuid: () => 'op-1', openWindow });
    return { state, doc, c, request, openWindow };
}
async function browse(t, id = 'a') {
    t.request.mockResolvedValueOnce(allowed).mockResolvedValueOnce(targets);
    await t.c.open();
    t.request.mockResolvedValueOnce(folder([id]));
    await t.c.navigate(id);
}
describe('freiwilliger OpenCloud-Export', () => {
    it('lädt alle Vault- und Ordnerseiten und verwechselt Verlauf und Elternordner nicht', async () => {
        const { request, state, c } = setup();
        const nested = ['klinik', ...Array.from({ length: 22 }, (_, i) => 'ebene' + i)];
        request.mockResolvedValueOnce(allowed).mockResolvedValueOnce(ok({ items: [row('privat')], cursor: 'weiter' }))
            .mockResolvedValueOnce(ok({ items: [row('team1'), row('team2'), row('klinik', false)], cursor: null }));
        await c.open();
        expect(state.items.map(i => i.id)).toEqual(['privat', 'team1', 'team2', 'klinik']);
        request.mockResolvedValueOnce(ok({ ...folder(['klinik'], false).data, items: [row('lesbar', false)], cursor: '2' }))
            .mockResolvedValueOnce(ok({ items: [row('ebene0')], cursor: null }));
        await c.navigate('klinik');
        expect(state.items).toHaveLength(2);
        expect(c.canSave()).toBe(false);
        await c.save();
        request.mockResolvedValueOnce(folder(nested));
        await c.navigate(nested.at(-1));
        expect(c.canSave()).toBe(true);
        request.mockResolvedValueOnce(folder(nested.slice(0, -1)));
        await c.up();
        expect(state.location).toBe(nested.at(-2));
        request.mockResolvedValueOnce(folder(nested));
        await c.back();
        expect(state.location).toBe(nested.at(-1));
        c.close();
        expect(request.mock.calls.every(([, opts]) => !opts?.method)).toBe(true);
    });
    it('bricht ohne Transfer ab und zeigt nur vollständig geladene Ziele', async () => {
        const { request, state, c } = setup();
        let finish;
        request.mockResolvedValueOnce(allowed).mockResolvedValueOnce(ok({ items: [row('a')], cursor: 'next' }))
            .mockImplementationOnce(() => new Promise(resolve => { finish = resolve; }));
        const loading = c.open();
        await vi.waitFor(() => expect(finish).toBeTypeOf('function'));
        c.close();
        finish(targets);
        await loading;
        expect(state.items).toEqual([]);
        expect(request.mock.calls.every(([, opts]) => !opts?.method)).toBe(true);
    });
    it('sperrt ungespeicherte und geänderte Fassungen vor dem Upload', async () => {
        const t = setup();
        t.doc.dirty = true;
        await t.c.open();
        expect(t.state.page).toBe('dirty');
        expect(t.request).not.toHaveBeenCalled();
        t.doc.dirty = false;
        await browse(t);
        t.doc.id = 'v2';
        await t.c.save();
        expect(t.state.page).toBe('changed');
        expect(t.request).toHaveBeenCalledTimes(3);
    });
    it('wählt Word voraus und übernimmt einen Markdown-Vorschlag als .docx', async () => {
        const t = setup();
        await browse(t);
        expect(t.state).toMatchObject({ format: 'docx', filename: 'Bericht.docx' });
        t.state.filename = 'Notiz.docx';
        t.c.editFormat('md');
        expect(t.state).toMatchObject({ format: 'md', filename: 'Notiz.md' });
    });
    it('schlägt für eine nicht freigegebene Fassung einen Namenszusatz vor und speichert trotzdem', async () => {
        const t = setup();
        t.doc.released = false;
        await browse(t);
        expect(t.state).toMatchObject({ unreleased: true, format: 'docx', filename: 'Bericht (nicht freigegeben).docx' });
        expect(t.c.canSave()).toBe(true);
        t.c.editFormat('md');
        expect(t.state.filename).toBe('Bericht (nicht freigegeben).md');
        t.state.filename = 'Bericht.md';
        expect(t.c.canSave()).toBe(true);
        t.request.mockResolvedValueOnce(ok({ state: 'saved', filename: 'Bericht.md', open_url: 'https://cloud.example/f/1' }));
        await t.c.save();
        expect(t.request).toHaveBeenLastCalledWith('/dictations/d1/document/v1/opencloud', { method: 'POST',
            body: { folder_id: 'a', filename: 'Bericht.md', format: 'md', operation_id: 'op-1' } });
        expect(t.state.page).toBe('saved');
    });
    it('lässt freigegebene Fassungen und Arten ohne Freigabe ohne Zusatz', async () => {
        for (const released of [true, null, undefined]) {
            const t = setup();
            t.doc.released = released;
            await browse(t);
            expect(t.state).toMatchObject({ unreleased: false, filename: 'Bericht.docx' });
        }
    });
    it('sendet bei Doppelklick genau die bestätigte Version und das gewählte Format einmal', async () => {
        const t = setup();
        await browse(t);
        expect(t.state).toMatchObject({ format: 'docx', filename: 'Bericht.docx' });
        t.state.filename = 'Fall 00142.docx';
        let finish;
        t.request.mockImplementationOnce(() => new Promise(resolve => { finish = resolve; }));
        const first = t.c.save();
        await t.c.save();
        expect(t.c.close()).toBe(false);
        expect(t.request).toHaveBeenLastCalledWith('/dictations/d1/document/v1/opencloud', { method: 'POST',
            body: { folder_id: 'a', filename: 'Fall 00142.docx', format: 'docx', operation_id: 'op-1' } });
        finish(ok({ state: 'saved', filename: 'Fall 00142.docx', open_url: 'https://cloud.example/f/1' }));
        await first;
        expect(t.state).toMatchObject({ page: 'saved', savedName: 'Fall 00142.docx', savedPath: 'A', openUrl: 'https://cloud.example/f/1' });
        expect(t.request).toHaveBeenCalledTimes(4);
    });
    it('liest nach Netzunterbruch und erneutem Öffnen den Status derselben Operation', async () => {
        const t = setup();
        await browse(t);
        t.request.mockRejectedValueOnce(new Error('offline'));
        await t.c.save();
        expect(t.state.page).toBe('checking');
        t.c.close();
        await t.c.open();
        t.request.mockResolvedValueOnce(ok({ state: 'saved', open_url: 'javascript:alert(1)' }));
        await t.c.check();
        expect(t.request).toHaveBeenLastCalledWith('/opencloud/operations/op-1', undefined);
        expect(t.state.page).toBe('saved');
        expect(t.state.openUrl).toBe('');
        expect(t.request.mock.calls.filter(([, o]) => o?.method === 'POST')).toHaveLength(1);
    });
    it('beendet einen unbestätigten Vorgang ohne Wiederholung oder Erfolgsmeldung', async () => {
        const t = setup();
        await browse(t);
        t.request.mockResolvedValueOnce(ok({ state: 'checking' }));
        await t.c.save();
        t.request.mockResolvedValueOnce(ok({ state: 'unconfirmed', error: 'upload_unconfirmed' }));
        await t.c.check();
        expect(t.state.page).toBe('unconfirmed');
        expect(t.state.savedName).toBeTruthy();
        expect(t.state.message).toMatch(/Prüfen Sie den Zielordner/);
        expect(t.state.openUrl).toBe('');
        await t.c.repeat();
        expect(t.request.mock.calls.filter(([, opts]) => opts?.method === 'POST')).toHaveLength(1);
    });
    it('wiederholt bei fehlender Quittung nur auf Klick mit demselben Ziel, Namen und Auftragskennzeichen', async () => {
        const t = setup();
        await browse(t);
        t.request.mockRejectedValueOnce(new Error('offline'));
        await t.c.save();
        const first = t.request.mock.calls.at(-1);
        t.request.mockResolvedValueOnce({ status: 404, code: 'UNKNOWN' });
        await t.c.check();
        expect(t.state.canRepeat).toBe(true);
        t.request.mockResolvedValueOnce(ok({ state: 'saved', open_url: 'https://cloud.example/f/1' }));
        await t.c.repeat();
        expect(t.request.mock.calls.at(-1)).toEqual(first);
        expect(t.state.page).toBe('saved');
    });
    it.each([[409, 'NAME_CONFLICT', 'browse'], [403, 'READ_ONLY', 'unavailable'], [409, 'stale_document', 'changed'],
        [404, 'TARGET_UNAVAILABLE', 'unavailable'], [503, 'UPLOAD_UNCERTAIN', 'checking']])(
        'zeigt bei HTTP %s / %s keinen Erfolg', async (status, code, page) => {
            const t = setup();
            await browse(t);
            t.request.mockResolvedValueOnce({ outcome: 'error', status, code });
            await t.c.save();
            expect(t.state.page).toBe(page);
            expect(t.state.openUrl).toBe('');
        });
    it('öffnet OIDC nur auf Klick, erhält die Auswahl und prüft nach der Rückkehr lesend', async () => {
        const t = setup();
        await browse(t);
        t.state.filename = 'Wunsch.docx';
        t.request.mockResolvedValueOnce({ status: 401, code: 'CLOUD_REAUTH' });
        await t.c.save();
        expect(t.state.page).toBe('connect');
        expect(t.state.message).toMatch(/Sie melden sich einmal an und kommen hierher zurück/);
        const popup = { closed: false, location: {}, close: vi.fn(), focus: vi.fn() };
        t.openWindow.mockReturnValueOnce(null).mockReturnValueOnce(popup);
        await t.c.connect();
        expect(t.state.message).toMatch(/blockiert/);
        t.request.mockResolvedValueOnce(ok({ authorization_url: 'https://sso.example/oidc' }));
        await t.c.connect();
        expect(popup.location.href).toBe('https://sso.example/oidc');
        await t.c.loginReturn({});
        expect(t.request).toHaveBeenCalledTimes(5);
        t.request.mockResolvedValueOnce(allowed).mockResolvedValueOnce(folder(['a']));
        await t.c.loginReturn(popup);
        expect(t.state).toMatchObject({ page: 'browse', location: 'a', filename: 'Wunsch.docx', format: 'docx' });
        expect(t.request.mock.calls.slice(-2).every(([, o]) => !o)).toBe(true);
    });
    it.each(['../a.md', 'a/b.md', 'a.docx', '.md', 'a .md ', 'a'.repeat(256) + '.md'])('weist %s als Markdown-Dateiname ab', name => {
        expect(nameError(name, 'md')).not.toBe('');
    });
    it('ignoriert verspätete Antworten beim Navigationswechsel A→B vollständig', async () => {
        const t = setup();
        t.request.mockResolvedValueOnce(allowed).mockResolvedValueOnce(targets);
        await t.c.open();
        let resolveA;
        t.request.mockImplementationOnce(() => new Promise(r => { resolveA = r; }));
        const navA = t.c.navigate('a');
        await vi.waitFor(() => expect(resolveA).toBeTypeOf('function'));
        t.request.mockResolvedValueOnce(ok({ trail: [row('b')], here: row('b'), items: [row('b1')], cursor: null }));
        await t.c.navigate('b');
        expect(t.state).toMatchObject({ page: 'browse', location: 'b', busy: false });
        expect(t.state.items.map(i => i.id)).toEqual(['b1']);
        resolveA(ok({ trail: [row('a')], here: row('a'), items: [row('a1')], cursor: null }));
        await navA;
        expect(t.state).toMatchObject({ page: 'browse', location: 'b', busy: false, attemptedLocation: null });
        expect(t.state.items.map(i => i.id)).toEqual(['b1']);
    });
    it('bewahrt bei fehlgeschlagenem navigierendem GET letzten bestätigten Kontext und wiederholt exakt via retryNavigation', async () => {
        const t = setup();
        t.request.mockResolvedValueOnce(allowed).mockResolvedValueOnce(targets);
        await t.c.open();
        t.request.mockResolvedValueOnce(ok({ trail: [row('a')], here: row('a'), items: [row('sub')], cursor: null }));
        await t.c.navigate('a');
        t.request.mockRejectedValueOnce(new Error('offline'));
        await t.c.navigate('sub');
        expect(t.state.page).toBe('unavailable');
        expect(t.c.canSave()).toBe(false);
        expect(t.state.location).toBe('a');
        expect(t.state.here.id).toBe('a');
        expect(t.state.trail.map(p => p.id)).toEqual(['a']);
        expect(t.state.items.map(i => i.id)).toEqual(['sub']);
        expect(t.state.attemptedLocation).toBe('SUB');
        t.request.mockResolvedValueOnce(ok({ trail: [row('a'), row('sub')], here: row('sub'), items: [row('leaf')], cursor: null }));
        await t.c.retryNavigation();
        expect(t.request).toHaveBeenLastCalledWith('/opencloud/folders?parent=sub', undefined);
        expect(t.state).toMatchObject({ page: 'browse', location: 'sub', attemptedLocation: null });
        t.request.mockRejectedValueOnce(new Error('offline'));
        await t.c.back();
        expect(t.state.page).toBe('unavailable');
        expect(t.state.location).toBe('sub');
        expect(t.state.attemptedLocation).toBe('A');
        t.request.mockResolvedValueOnce(folder(['a']));
        await t.c.retryNavigation();
        expect(t.state).toMatchObject({ page: 'browse', location: 'a', back: true, attemptedLocation: null });
        t.request.mockRejectedValueOnce(new Error('offline'));
        await t.c.navigate(null);
        expect(t.state.page).toBe('unavailable');
        expect(t.state.attemptedLocation).toBe('Arbeitsbereiche');
        t.request.mockResolvedValueOnce(allowed).mockResolvedValueOnce(targets);
        await t.c.fresh();
        expect(t.state).toMatchObject({ page: 'browse', location: null, here: null, attemptedLocation: null });
    });
    it('führt s.targetKind über root-id fort ohne Ableitung aus Namen', async () => {
        const t = setup();
        const roots = ok({ items: [
            { id: 'p1', label: 'Privat', canWrite: true, kind: 'personal' },
            { id: 'k1', label: 'Klinik', canWrite: true, kind: 'clinic' },
            { id: 'u1', label: 'Privatbereich ohne Kind', canWrite: true },
        ], cursor: null });
        t.request.mockResolvedValueOnce(allowed).mockResolvedValueOnce(roots);
        await t.c.open();
        expect(t.state.targetKind).toBeNull();
        t.request.mockResolvedValueOnce(folder(['p1', 'sub1', 'sub2']));
        await t.c.navigate('sub2');
        expect(t.state.targetKind).toBe('personal');
        t.request.mockResolvedValueOnce(folder(['k1']));
        await t.c.navigate('k1');
        expect(t.state.targetKind).toBe('clinic');
        t.request.mockResolvedValueOnce(folder(['u1']));
        await t.c.navigate('u1');
        expect(t.state.targetKind).toBeNull();
    });
    it('bindet savedKind, savedFormat, savedPath und savedName vor POST, bei ungewissem Ausgang, Wiederöffnen und Erfolg', async () => {
        const t = setup();
        t.request.mockResolvedValueOnce(allowed).mockResolvedValueOnce(ok({
            items: [{ id: 'p1', label: 'Privat', canWrite: true, kind: 'personal' }], cursor: null,
        }));
        await t.c.open();
        t.request.mockResolvedValueOnce(ok({
            trail: [{ id: 'p1', label: 'Privat' }], here: { id: 'p1', label: 'Privat', canWrite: true }, items: [], cursor: null,
        }));
        await t.c.navigate('p1');
        expect(t.state.format).toBe('docx');
        let finishPost;
        t.request.mockImplementationOnce(() => new Promise(r => { finishPost = r; }));
        const saving = t.c.save();
        await vi.waitFor(() => expect(finishPost).toBeTypeOf('function'));
        expect(t.state).toMatchObject({
            page: 'sending', savedKind: 'personal', savedFormat: 'docx', savedPath: 'Privat', savedName: 'Bericht.docx',
        });
        finishPost({ outcome: 'network' });
        await saving;
        expect(t.state).toMatchObject({
            page: 'checking', savedKind: 'personal', savedFormat: 'docx', savedPath: 'Privat', savedName: 'Bericht.docx',
        });
        t.c.close();
        t.doc.id = '';
        t.doc.dirty = true;
        await t.c.open();
        expect(t.state).toMatchObject({
            page: 'checking', savedKind: 'personal', savedFormat: 'docx', savedPath: 'Privat', savedName: 'Bericht.docx',
        });
        t.request.mockResolvedValueOnce(ok({
            state: 'saved', filename: 'Bericht_final.docx', open_url: 'https://cloud.example/f/2',
        }));
        await t.c.check();
        expect(t.state).toMatchObject({
            page: 'saved', savedKind: 'personal', savedFormat: 'docx', savedPath: 'Privat', savedName: 'Bericht_final.docx',
        });
    });
    it('sperrt NAME_CONFLICT exakt für Ordner+Dateiname auch bei Rückkehr vor und nach Namensänderung', async () => {
        const t = setup();
        await browse(t, 'a');
        t.request.mockResolvedValueOnce({ outcome: 'error', status: 409, code: 'NAME_CONFLICT' });
        await t.c.save();
        expect(t.state.page).toBe('browse');
        expect(t.c.canSave()).toBe(false);
        expect(t.c.hasNameConflict()).toBe(true);
        t.state.filename = 'Bericht-neu.docx';
        expect(t.c.hasNameConflict()).toBe(false);
        expect(t.c.canSave()).toBe(true);
        t.state.filename = 'Bericht.docx';
        expect(t.c.canSave()).toBe(false);
        t.request.mockResolvedValueOnce(folder(['b']));
        await t.c.navigate('b');
        expect(t.c.canSave()).toBe(true);
        t.request.mockResolvedValueOnce(folder(['a']));
        await t.c.navigate('a');
        expect(t.c.canSave()).toBe(false);
    });
    it('unterscheidet read_only/target_unavailable von generischem 403 und erlaubt explizite Navigation', async () => {
        const t = setup();
        await browse(t, 'a');
        t.state.filename = 'Entwurf.docx';
        t.request.mockResolvedValueOnce({ outcome: 'error', status: 403, code: 'READ_ONLY' });
        await t.c.save();
        expect(t.state).toMatchObject({ page: 'unavailable', targetRejected: true, filename: 'Entwurf.docx', format: 'docx', openUrl: '' });
        expect(t.c.canSave()).toBe(false);
        t.request.mockResolvedValueOnce(folder(['b']));
        await t.c.navigate('b');
        expect(t.state).toMatchObject({ page: 'browse', location: 'b', targetRejected: false, filename: 'Entwurf.docx', format: 'docx' });
        t.request.mockResolvedValueOnce({ outcome: 'error', status: 403 });
        await t.c.save();
        expect(t.state).toMatchObject({ page: 'unavailable', targetRejected: false, openUrl: '' });
    });
    it('verhindert bei sehr spätem 404-Statusabgleich Wiederholung nach Dokumentänderung', async () => {
        const t = setup();
        await browse(t, 'a');
        t.request.mockRejectedValueOnce(new Error('offline'));
        await t.c.save();
        let finishCheck;
        t.request.mockImplementationOnce(() => new Promise(r => { finishCheck = r; }));
        const checking = t.c.check();
        await vi.waitFor(() => expect(finishCheck).toBeTypeOf('function'));
        t.doc.id = 'v2';
        t.c.changed();
        finishCheck({ status: 404, code: 'UNKNOWN' });
        await checking;
        expect(t.state.canRepeat).toBe(false);
        await t.c.repeat();
        expect(t.request.mock.calls.filter(([, o]) => o?.method === 'POST')).toHaveLength(1);
    });
});
