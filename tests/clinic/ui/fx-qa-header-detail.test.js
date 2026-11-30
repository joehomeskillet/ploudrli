// FX-QA-HEADER (QA-01 finding 2): opened without a list row (right after saving a recording),
// the Schreibplatz header reads «Diktiert von» and «Schreibdienst» from the dictation detail.
import { afterEach, expect, it, vi } from 'vitest';
import { CorrectionView, createCorrectionViewController } from '../../../static/js/clinic/compose-correction.js';

const ok = (data) => ({ outcome: 'ok', data });
let controller;

function mount(detail) {
    const request = vi.fn(async (path, options) => {
        if (path.endsWith('/detail')) return detail;
        if (path.endsWith('/leases')) return options?.method === 'POST' ? { outcome: 'permission', status: 403 } : ok({ may_acquire: false });
        if (path.endsWith('/correction')) return ok({ text_revision_id: null, text: '' });
        return ok({ items: [] });
    });
    controller = createCorrectionViewController({
        client: { request, switchContext() {} }, dictationId: 'd1', currentUser: { id: 7 }, contract: 'v8', openMode: 'correction',
    });
    return controller;
}

afterEach(() => controller?.dispose());

it('takes the author and the Schreibdienst names from the detail payload', async () => {
    const c = mount(ok({
        etag: '"d1:1"', recording_type: 'bericht', author: { user_id: 3, display_name: 'Dr. Synthetisch' },
        staff_pools: [{ id: 'p1', name: 'Schreibdienst Bern' }, { id: 'p2', name: 'Schreibdienst Thun' }],
    }));
    await c.start();
    expect(c.detailPeople.value).toEqual({ dictator: 'Dr. Synthetisch', pool: 'Schreibdienst Bern, Schreibdienst Thun' });
});

it('leaves the fallback texts when the detail has no names', async () => {
    const c = mount(ok({ etag: '"d1:1"', recording_type: 'bericht', author: null, staff_pools: [] }));
    await c.start();
    expect(c.detailPeople.value).toEqual({ dictator: null, pool: null });
});

it('keeps a list row name first and uses the detail only as fallback, in both header locations', () => {
    const t = CorrectionView.components.CorrectionBody.template;
    expect(t.split('{{ dictator || detailPeople?.dictator || TEXT.openAssignment }}')).toHaveLength(3);
    expect(t.split('{{ pool || detailPeople?.pool || TEXT.noPool }}')).toHaveLength(3);
});
