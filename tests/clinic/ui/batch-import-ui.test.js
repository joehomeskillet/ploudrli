import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { BatchImportPanel, createBatchImportController } from '../../../static/js/clinic/batch-import-ui.js';
import { RecordingView } from '../../../static/js/clinic/compose-recording.js';

const Vue = runInNewContext(
    readFileSync(new URL('../../../static/vendor/js/vue.global.js', import.meta.url), 'utf8') + '\nVue',
    { console },
);

const node = (text = '') => ({ text, children: [], props: {} });
function remove(item) {
    item.parent?.children.splice(item.parent.children.indexOf(item), 1);
    item.parent = null;
}
function insert(item, parent, before) {
    if (item.parent) remove(item);
    item.parent = parent;
    parent.children.splice(before ? parent.children.indexOf(before) : parent.children.length, 0, item);
}
const renderer = Vue.createRenderer({
    createElement: (tag) => ({
        ...node(), tag,
        ...(tag === 'dialog' ? { open: false, showModal() { this.open = true; }, close() { this.open = false; } } : {}),
    }),
    createText: node,
    createComment: () => node(),
    setText: (item, text) => { item.text = text; },
    setElementText: (item, text) => { item.text = text; },
    patchProp: (item, name, _previous, value) => {
        item.props[name] = value;
        if (name === 'style' && value && typeof value === 'object') item.props.styleText = Object.entries(value).map(([key, part]) => key + ':' + part).join(';');
    },
    insert, remove,
    parentNode: (item) => item.parent,
    nextSibling: (item) => item.parent?.children[item.parent.children.indexOf(item) + 1] || null,
});
const findAll = (item, predicate) => [...(predicate(item) ? [item] : []), ...(item.children || []).flatMap((child) => findAll(child, predicate))];
const textOf = (item) => (item.text || '') + (item.children || []).map(textOf).join('');
const compiled = (component) => ({ ...component, render: Vue.compile(component.template, { decodeEntities: (raw) => raw }) });

const file = (name) => new File(['audio'], name, { type: 'audio/wav' });

beforeEach(() => { vi.stubGlobal('Vue', Vue); });
afterEach(() => { vi.unstubAllGlobals(); });

describe('Mehrfachimport', () => {
    it('zeigt jeden Namen und den Fehler der defekten Datei, die gute Datei bleibt', async () => {
        const request = vi.fn().mockResolvedValue({ outcome: 'ok', data: { items: [
            { name: 'alpha.wav', status: 'stored' },
            { name: 'kaputt.wav', status: 'rejected', code: 'type_mismatch', message: 'Die Datei entspricht dem Audioformat im Dateinamen nicht.' },
            { name: 'beta.dss', status: 'replayed' },
        ] } });
        const root = node();
        const app = renderer.createApp(compiled(BatchImportPanel), { client: { request } });
        app.mount(root);
        const view = app._instance.proxy;
        view.open();
        await Vue.nextTick();
        view.pick({ target: { files: [file('alpha.wav'), file('kaputt.wav'), file('beta.dss')], value: '' } });
        await Vue.nextTick();
        expect(findAll(root, (item) => item.props['data-testid'] === 'batch-names').map(textOf).join('')).toContain('alpha.wav');
        await view.send();
        await Vue.nextTick();
        const rows = findAll(root, (item) => item.props['data-testid'] === 'batch-kept' || item.props['data-testid'] === 'batch-error');
        expect(rows.map(textOf)).toEqual([
            'alpha.wav — Hochgeladen.',
            'kaputt.wav — Die Datei entspricht dem Audioformat im Dateinamen nicht.',
            'beta.dss — Hochgeladen.',
        ]);
        expect(rows[1].props['data-testid']).toBe('batch-error');
        expect(view.m.files).toEqual(['kaputt.wav']);
        expect(request).toHaveBeenCalledOnce();
        expect(request.mock.calls[0][0]).toBe('/imports/batch');
        const body = request.mock.calls[0][1].formData;
        expect([...body.getAll('files')].map((part) => part.name)).toEqual(['alpha.wav', 'kaputt.wav', 'beta.dss']);
        app.unmount();
    });

    it('zeigt am Desktop den Knopf und die Hauptaktion Hochladen', async () => {
        const root = node();
        const app = renderer.createApp(compiled(BatchImportPanel), { client: { request: vi.fn() } });
        app.mount(root);
        const button = findAll(root, (item) => item.props['data-testid'] === 'files-select')[0];
        expect(textOf(button)).toBe('Dateien auswählen');
        expect(button.props.class).toContain('button');
        expect(button.props.class).toContain('!min-h-12');
        expect(button.props['aria-haspopup']).toBe('dialog');
        const view = app._instance.proxy;
        view.open();
        await Vue.nextTick();
        const upload = findAll(root, (item) => item.props['data-testid'] === 'batch-upload')[0];
        expect(textOf(upload)).toBe('Hochladen');
        expect(upload.props.class).toContain('accent');
        expect(findAll(root, (item) => item.props.class?.includes('accent'))).toHaveLength(1);
        expect(findAll(root, (item) => item.tag === 'dialog')[0].open).toBe(true);
        app.unmount();
    });

    it('hängt den Knopf nur im Dateimodus ein, nicht auf dem Rekorder', () => {
        expect(RecordingView.components.BatchImportPanel).toBe(BatchImportPanel);
        expect(RecordingView.template).toContain('<batch-import-panel :client="client" @open-change="batchImportOpen = $event" />');
        const fileMode = RecordingView.template.slice(RecordingView.template.indexOf('v-else-if="!m.created && !recorderOnly"'));
        expect(fileMode.indexOf('batch-import-panel')).toBeLessThan(fileMode.indexOf('>Datei auswählen</button>'));
        expect(RecordingView.template).toContain('v-else-if="!m.created && !recorderOnly"');
        const recorder = RecordingView.template.slice(0, RecordingView.template.indexOf('v-else-if="!m.created && !recorderOnly"'));
        expect(recorder).not.toContain('batch-import-panel');
        expect(recorder).not.toContain('Dateien auswählen');
    });

    it('bietet WAV/DSS/DS2/AMR an und schliesst Dokumente aus', () => {
        expect(BatchImportPanel.template).toContain('.wav');
        expect(BatchImportPanel.template).toContain('.dss');
        expect(BatchImportPanel.template).toContain('.ds2');
        expect(BatchImportPanel.template).toContain('.amr');
        expect(BatchImportPanel.template).toContain('Dokumente und Bilder werden nicht übernommen');
        expect(BatchImportPanel.template).not.toMatch(/style="/);
        expect(BatchImportPanel.template).not.toContain('.pdf');
        expect(BatchImportPanel.template).not.toContain('.docx');
    });
});
