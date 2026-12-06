import { expect, it, vi } from 'vitest';
import { createFinishOptionsController } from '../../../static/js/clinic/finish-options-ui.js';
import { createWorkflowActions } from '../../../static/js/clinic/workflow-actions-ui.js';

const ok = (data) => ({ outcome: 'ok', data });
const binding = (revision) => ({ original_version_id: 'audio', transcript_revision_id: revision,
    context_revision_id: 'context', text_sha256: 'hash' });
const releasePaths = ['/api/clinic/v1/dictations/dictation/leases', '/api/clinic/v1/dictations/dictation/releases'];
const outputPaths = [...releasePaths, '/dictations/dictation/output-targets?file_formats=all', '/preferences/output'];
const fileTarget = (id) => ({ id, channel: 'file', available: true });

function setup({ active = 'reviewed', released = 'reviewed', refusal, empty = false, formats = [], targets, clipboard } = {}) {
    const listed = empty ? [] : (targets || [
        fileTarget('txt'), fileTarget('docx'), fileTarget('pdf'),
        { id: 'kis', channel: 'kis', available: true },
    ]);
    const client = { request: vi.fn(async (path, options) => {
        if (path.endsWith('/leases')) return ok({ held: true, lease_id: 'lease', generation: 1 });
        if (path.endsWith('/releases')) return refusal || ok({ transcript_revision_id: released });
        if (path.includes('/output-targets')) return ok({ released_revision_id: active, targets: listed });
        if (path === '/preferences/output') return ok({ version: 1, formats, open_after_export: false });
        if (path.includes('/clipboard/')) {
            if (path.endsWith('/outcome')) return ok({ status: 'recorded' });
            return ok({ 'text/plain': 'Text', 'text/html': '<p>Text</p>', revision_id: released });
        }
        if (options?.body.format === 'txt') return ok({ id: 'txt-job', status: 'ready' });
        if (options?.body.format === 'rtf') return { outcome: 'validation' };
        if (options?.body.format === 'docx') return { outcome: 'validation' };
        throw new Error(`Unexpected request: ${path}`);
    }) };
    const workflow = createWorkflowActions({ client });
    function load(revision, version) {
        workflow.load({ dictationId: 'dictation', etag: `"dictation:${version}"`, revision: version,
            binding: { release: binding(revision) }, allowedActions: ['release'] });
    }
    load('reviewed', 3);
    const c = createFinishOptionsController({ workflow, client, clipboard });
    const check = () => { c.state.content = c.state.context = true; };
    const paths = () => client.request.mock.calls.map(([path]) => path);
    return { c, check, client, load, paths };
}

it('cancels without a request; reopening resets confirmations and no-output only releases', async () => {
    const { c, check, paths } = setup();
    expect(c.open()).toBe(true);
    check();
    expect(c.close()).toBe(true);
    expect(paths()).toEqual([]);
    expect(c.open()).toBe(true);
    expect(c.state.content).toBe(false);
    expect(c.state.context).toBe(false);
    c.state.content = true;
    await c.release(false);
    expect(paths()).toEqual([]);
    check();
    await c.release(false);
    expect(c.state.step).toBe('done');
    expect(paths()).toEqual(releasePaths);
});

it('requires separate selections and uses the same released revision with distinct IDs and results', async () => {
    const { c, check, client, paths } = setup();
    c.open();
    check();
    await c.release(true);
    expect(c.state.targets.map(({ id }) => id)).toEqual(['txt', 'docx']);
    expect(c.state.selected).toEqual({});
    c.state.selected.kis = true;
    await c.exportSelected();
    expect(paths()).toEqual(outputPaths);
    c.state.selected.txt = c.state.selected.docx = true;
    await Promise.all([c.exportSelected(), c.exportSelected()]);
    const writes = client.request.mock.calls.filter(([, options]) => options?.method === 'POST');
    expect(new Set(writes.map(([, options]) => options.idempotencyKey)).size).toBe(3);
    expect(writes.slice(1).map(([, options]) => options.body)).toEqual([
        { revision_id: 'reviewed', format: 'txt' }, { revision_id: 'reviewed', format: 'docx' },
    ]);
    expect(c.state.step).toBe('done');
    expect(c.state.results.txt).toMatchObject({ phase: 'ready', label: 'Datei erzeugt', job: { id: 'txt-job' } });
    expect(c.state.results.docx).toMatchObject({ phase: 'validation', label: 'Die Ausgabe wurde abgelehnt.', job: null });
});

it('preselects saved formats and never offers kis, even when one target fails', async () => {
    const writeText = vi.fn(async () => {});
    const targets = [
        { id: 'clipboard', channel: 'clipboard', available: true, revision_id: 'reviewed', binding: 'released' },
        fileTarget('txt'), fileTarget('rtf'), fileTarget('docx'), fileTarget('odt'), fileTarget('mht'),
        fileTarget('pdf'),
        { id: 'kis', channel: 'kis', available: true },
        { id: 'kis_draft', channel: 'kis_draft', available: true },
    ];
    const { c, check, client, paths } = setup({
        formats: ['clipboard', 'txt', 'kis_draft'], targets, clipboard: { writeText },
    });
    c.open();
    check();
    await c.release(true);
    expect(c.state.targets.map(({ id }) => id)).toEqual(['clipboard', 'txt', 'rtf', 'docx', 'odt', 'mht']);
    expect(c.state.selected).toEqual({ clipboard: true, txt: true });
    expect(c.state.savedFormats).toEqual(['clipboard', 'txt']);
    expect(paths().some((path) => path.includes('kis'))).toBe(false);
    c.state.selected.rtf = true;
    await c.exportSelected();
    expect(writeText).toHaveBeenCalledWith('Text');
    expect(c.state.results.clipboard).toMatchObject({ phase: 'copied', label: 'In die Zwischenablage kopiert.' });
    expect(c.state.results.txt).toMatchObject({ phase: 'ready', label: 'Datei erzeugt' });
    expect(c.state.results.rtf).toMatchObject({ phase: 'validation', label: 'Die Ausgabe wurde abgelehnt.' });
    expect(c.state.results.kis).toBeUndefined();
    expect(c.state.results.kis_draft).toBeUndefined();
    expect(c.state.step).toBe('done');
    const preferenceWrites = client.request.mock.calls.filter(
        ([path, options]) => path === '/preferences/output' && options?.method === 'PUT',
    );
    expect(preferenceWrites).toHaveLength(1);
    expect(preferenceWrites[0][1].body).toEqual({
        formats: ['clipboard', 'txt', 'rtf'],
        open_after_export: false,
    });
    expect(preferenceWrites[0][1].ifMatch).toBe('"1"');
});

it('keeps independent clipboard and rtf results and restores them after reopen', async () => {
    const writeText = vi.fn(async () => {});
    let stored = ['clipboard', 'rtf'];
    const targets = [
        { id: 'clipboard', channel: 'clipboard', available: true, revision_id: 'reviewed', binding: 'released' },
        fileTarget('rtf'), fileTarget('docx'),
        { id: 'kis', channel: 'kis', available: true },
    ];
    const { c, check, client } = setup({ formats: stored, targets, clipboard: { writeText } });
    client.request.mockImplementation(async (path, options) => {
        if (path.endsWith('/leases')) return ok({ held: true, lease_id: 'lease', generation: 1 });
        if (path.endsWith('/releases')) return ok({ transcript_revision_id: 'reviewed' });
        if (path.includes('/output-targets')) return ok({ released_revision_id: 'reviewed', targets });
        if (path === '/preferences/output') {
            if (options?.method === 'PUT') {
                stored = options.body.formats;
                return ok({ version: 2, formats: stored, open_after_export: false });
            }
            return ok({ version: 1, formats: stored, open_after_export: false });
        }
        if (path.includes('/clipboard/')) {
            if (path.endsWith('/outcome')) return ok({ status: 'recorded' });
            return ok({ 'text/plain': 'Text', 'text/html': '<p>Text</p>', revision_id: 'reviewed' });
        }
        if (options?.body?.format === 'rtf') return { outcome: 'validation' };
        throw new Error(`Unexpected request: ${path}`);
    });
    c.open();
    check();
    await c.release(true);
    expect(c.state.selected).toEqual({ clipboard: true, rtf: true });
    await c.exportSelected();
    expect(c.state.results.clipboard).toMatchObject({ phase: 'copied' });
    expect(c.state.results.rtf).toMatchObject({ phase: 'validation' });
    expect(stored).toEqual(['clipboard', 'rtf']);
    expect(c.close()).toBe(true);
    c.open();
    check();
    await c.release(true);
    expect(c.state.selected).toEqual({ clipboard: true, rtf: true });
    expect(c.state.targets.some((target) => target.id === 'kis')).toBe(false);
});

it.each([{ active: 'different' }, { released: 'different' }, { empty: true }])('does not export when no bound targets are presented (%j)', async (fixture) => {
    const { c, check, paths } = setup(fixture);
    c.open();
    check();
    await c.release(true);
    expect(c.state.targets).toEqual([]);
    c.state.selected.txt = true;
    await c.exportSelected();
    expect(paths()).toEqual(outputPaths);
});

it('never loads output or exports after a release refusal', async () => {
    const { c, check, paths } = setup({ refusal: { outcome: 'conflict', message: 'Veraltet' } });
    c.open();
    check();
    await c.release(true);
    expect(c.state.step).toBe('release');
    expect(c.state.error).toBe('Veraltet');
    expect(paths()).toEqual(releasePaths);
});

it('explains a still running earlier release and lets the same button try again', async () => {
    const { c, check, paths } = setup({ refusal: { outcome: 'conflict', code: 'PREVIOUS_RELEASE_RUNNING',
        message: 'Der Stand ist veraltet.' } });
    c.open();
    check();
    await c.release(false);
    await c.release(false);
    expect(c.state.step).toBe('release');
    expect(c.state.error).toBe('Die vorherige Freigabe wird noch verarbeitet. Es wurde nichts gespeichert. '
        + 'Bitte versuchen Sie es in einer Minute erneut.');
    expect(paths()).toEqual([...releasePaths, ...releasePaths]);
});

it('does not confirm a different workflow state under an already open dialog', async () => {
    const { c, check, load, paths } = setup();
    c.open();
    check();
    load('new-text', 4);
    await c.release(true);
    expect(c.state.error).toContain('geändert');
    expect(paths()).toEqual([]);
});
