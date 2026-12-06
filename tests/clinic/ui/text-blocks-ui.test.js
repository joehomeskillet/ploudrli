import { describe, expect, it, vi } from 'vitest';
import {
    TEXT_BLOCKS_LABELS,
    createTextBlocksComponent,
    createTextBlocksController,
} from '../../../static/js/clinic/text-blocks-ui.js';

const ok = (data) => ({ outcome: 'ok', status: 201, data, message: '' });
const bad = (outcome, message) => ({ outcome, status: 400, message: message || outcome });

describe('text-blocks-ui', () => {
    it('exports Swiss High German labels without sharp s', () => {
        expect(TEXT_BLOCKS_LABELS.title).toBe('Textbaustein anlegen');
        expect(TEXT_BLOCKS_LABELS.save).toBe('Speichern');
        expect(JSON.stringify(TEXT_BLOCKS_LABELS)).not.toMatch(/ß/);
    });

    it('creates a personal text block through the resource API', async () => {
        const request = vi.fn(async () => ok({ id: 'b1', title: 'Schluss', scope: 'personal' }));
        const ctrl = createTextBlocksController({ client: { request } });
        const res = await ctrl.createPersonal({ title: '  Schluss ', text: 'Mit freundlichen Grüssen' });
        expect(res.outcome).toBe('ok');
        expect(request).toHaveBeenCalledWith('/resources/text-blocks', {
            method: 'POST',
            body: {
                scope: 'personal',
                title: 'Schluss',
                text: 'Mit freundlichen Grüssen',
                graphics: [],
            },
        });
        expect(ctrl.state.message).toBe(TEXT_BLOCKS_LABELS.saved);
    });

    it('rejects empty title or text before calling the API', async () => {
        const request = vi.fn();
        const ctrl = createTextBlocksController({ client: { request } });
        const res = await ctrl.createPersonal({ title: ' ', text: '' });
        expect(res.outcome).toBe('validation');
        expect(ctrl.state.status).toBe('invalid');
        expect(request).not.toHaveBeenCalled();
    });

    it('surfaces API failures without inventing success', async () => {
        const request = vi.fn(async () => bad('permission', 'Kein Zugriff'));
        const ctrl = createTextBlocksController({ client: { request } });
        const res = await ctrl.createPersonal({ title: 'X', text: 'Y' });
        expect(res.outcome).toBe('permission');
        expect(ctrl.state.status).toBe('error');
        expect(ctrl.state.message).toBe('Kein Zugriff');
    });

    it('exports a Vue component with labelled save and cancel buttons', () => {
        const Vue = {
            reactive: (o) => o,
            computed: (fn) => ({ get value() { return fn(); } }),
        };
        const component = createTextBlocksComponent(Vue);
        expect(component.name).toBe('ClinicTextBlocksUi');
        expect(component.template).toContain('id="tb-name"');
        expect(component.template).toContain('id="tb-body"');
        expect(component.template).toMatch(/class="btn btn--primary"[^>]*>\{\{ LABELS\.save \}\}/);
        expect(component.template).toMatch(/class="btn btn--ghost"[^>]*>\{\{ LABELS\.cancel \}\}/);
        expect(component.template).not.toMatch(/style=/);
    });
});
