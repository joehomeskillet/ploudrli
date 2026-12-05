// useAdminFormDialog: the page state opens and closes the dialog; Escape asks the page to cancel (AWP-07 H-01).
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { describe, expect, it, vi } from 'vitest';
import { useAdminFormDialog } from '../../../static/js/clinic/admin-list.js';

const Vue = runInNewContext(
    readFileSync(new URL('../../../static/vendor/js/vue.global.js', import.meta.url), 'utf8') + '\nVue',
    { console },
);

function fakeDialog() {
    const element = { open: false, showModal: vi.fn(() => { element.open = true; }), close: vi.fn(() => { element.open = false; }) };
    return element;
}

async function flush() {
    await Vue.nextTick();
    await Vue.nextTick();
}

describe('useAdminFormDialog', () => {
    it('öffnet den Dialog modal, wenn die Seite ihr Formular öffnet, und schliesst ihn wieder', async () => {
        const open = Vue.ref(false);
        const scope = Vue.effectScope();
        const ui = scope.run(() => useAdminFormDialog(Vue, () => open.value, () => { open.value = false; }));
        const element = fakeDialog();
        ui.dialog.value = element;
        await flush();
        expect(element.showModal).not.toHaveBeenCalled();
        open.value = true;
        await flush();
        expect(element.showModal).toHaveBeenCalledOnce();
        open.value = false;
        await flush();
        expect(element.close).toHaveBeenCalledOnce();
        scope.stop();
    });

    it('Escape verwirft über die Seite, nicht am Zustand vorbei', async () => {
        const open = Vue.ref(true);
        const onCancel = vi.fn(() => { open.value = false; });
        const scope = Vue.effectScope();
        const ui = scope.run(() => useAdminFormDialog(Vue, () => open.value, onCancel));
        const element = fakeDialog();
        ui.dialog.value = element;
        await flush();
        expect(element.open).toBe(true);
        ui.cancel();
        await flush();
        expect(onCancel).toHaveBeenCalledOnce();
        expect(element.open).toBe(false);
        ui.cancel();
        expect(onCancel).toHaveBeenCalledOnce();
        scope.stop();
    });
});
