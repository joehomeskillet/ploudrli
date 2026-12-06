/**
 * Personal text-block create form for the Befehle/Vorlagen Bausteine tab (PAR-VOC-008).
 * Posts to /resources/text-blocks; graphics stay out of this form (server-provisioned only).
 */

export const TEXT_BLOCKS_LABELS = Object.freeze({
    title: 'Textbaustein anlegen',
    name: 'Titel',
    body: 'Text',
    save: 'Speichern',
    cancel: 'Abbrechen',
    saved: 'Textbaustein gespeichert.',
    failed: 'Textbaustein konnte nicht gespeichert werden.',
    invalid: 'Titel und Text sind erforderlich.',
});

/**
 * @param {{client: {request: Function}, makeState?: (o: object) => object}} deps
 */
export function createTextBlocksController(deps) {
    const client = deps.client;
    const state = (deps.makeState || ((o) => o))({
        status: 'idle',
        message: '',
    });

    async function createPersonal({ title, text }) {
        const trimmedTitle = (title || '').trim();
        const body = typeof text === 'string' ? text : '';
        if (!trimmedTitle || !body.trim()) {
            state.status = 'invalid';
            state.message = TEXT_BLOCKS_LABELS.invalid;
            return { outcome: 'validation' };
        }
        state.status = 'saving';
        state.message = '';
        const res = await client.request('/resources/text-blocks', {
            method: 'POST',
            body: { scope: 'personal', title: trimmedTitle, text: body, graphics: [] },
        });
        if (res.outcome !== 'ok') {
            state.status = 'error';
            state.message = res.message || TEXT_BLOCKS_LABELS.failed;
            return res;
        }
        state.status = 'ready';
        state.message = TEXT_BLOCKS_LABELS.saved;
        return res;
    }

    function reset() {
        state.status = 'idle';
        state.message = '';
    }

    return { state, createPersonal, reset };
}

/** Vue component: title + text, Speichern posts a personal block. */
export function createTextBlocksComponent(vue) {
    const V = vue || globalThis.Vue;
    return {
        name: 'ClinicTextBlocksUi',
        props: { client: { type: Object, required: true } },
        emits: ['saved'],
        setup(props, context) {
            const ctrl = createTextBlocksController({
                client: props.client,
                makeState: (o) => V.reactive(o),
            });
            const form = V.reactive({ title: '', text: '' });
            const busy = V.computed(() => ctrl.state.status === 'saving');
            async function save() {
                const result = await ctrl.createPersonal(form);
                if (result.outcome === 'ok') {
                    form.title = '';
                    form.text = '';
                    context?.emit('saved');
                }
                return result;
            }
            function reset() {
                form.title = '';
                form.text = '';
                ctrl.reset();
            }
            return { c: ctrl, form, busy, save, reset, LABELS: TEXT_BLOCKS_LABELS };
        },
        template: `
<section class="stack" aria-labelledby="tb-title">
  <h3 id="tb-title" class="cadm-card__title">{{ LABELS.title }}</h3>
  <p v-if="c.state.message" class="note" :class="{ burgundy: c.state.status === 'error' || c.state.status === 'invalid' }" role="status" aria-live="polite">{{ c.state.message }}</p>
  <form class="stack" @submit.prevent="save">
    <div class="field">
      <label for="tb-name">{{ LABELS.name }}</label>
      <input id="tb-name" v-model="form.title" type="text" maxlength="120" autocomplete="off" required :disabled="busy">
    </div>
    <div class="field">
      <label for="tb-body">{{ LABELS.body }}</label>
      <textarea id="tb-body" v-model="form.text" rows="4" maxlength="4000" required :disabled="busy"></textarea>
    </div>
    <div class="actions">
      <button type="submit" class="btn btn--primary" :disabled="busy">{{ LABELS.save }}</button>
      <button type="button" class="btn btn--ghost" :disabled="busy" @click="reset">{{ LABELS.cancel }}</button>
    </div>
  </form>
</section>`,
    };
}
