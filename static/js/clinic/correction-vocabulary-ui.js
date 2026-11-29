const MESSAGES = Object.freeze({
    saving: 'Speichern Sie zuerst den Text. Markieren Sie dann die gewünschte Stelle.',
    selection: 'Markieren Sie zuerst die gewünschte Stelle im Text.',
    changed: 'Der gespeicherte Text stimmt nicht überein. Laden Sie ihn neu und markieren Sie die Stelle erneut.',
    success: 'Für die Vokabelprüfung vorgemerkt.',
    failed: 'Die Stelle konnte nicht vorgemerkt werden. Versuchen Sie es erneut.',
});

function savedSelection(savedText, text, start, end) {
    if (savedText === text) return { start, end };
    const normalize = (part) => part.normalize('NFC').replace(/\r\n?/g, '\n');
    const before = normalize(text.slice(0, start));
    const phrase = normalize(text.slice(start, end));
    const after = normalize(text.slice(end));
    // Composition across a selection boundary would change which characters are selected.
    if (before + phrase + after !== savedText) return null;
    return { start: before.length, end: before.length + phrase.length };
}

export function useCorrectionVocabulary({ vue, client, dictationId, editor, saver, loadGeneration, isActive }) {
    const feedback = vue.ref(null);
    const pending = vue.ref(false);
    const path = `/dictations/${dictationId}/correction`;
    let retry;

    function announce(message, error = false) {
        feedback.value = { message, error };
    }

    const saved = () => !editor.dirty.value && saver.state.value === 'saved';

    async function propose({ text, start, end }) {
        if (pending.value || !isActive() || !editor.canEdit.value) return;
        const revision = editor.textRevisionId.value;
        const generation = editor.lease.value.generation;
        if (!saved() || !revision) return announce(MESSAGES.saving, true);
        if (!Number.isInteger(start) || !Number.isInteger(end) || start < 0 || start >= end
            || end > text.length || !text.slice(start, end).trim()) return announce(MESSAGES.selection, true);
        const loaded = loadGeneration.value;
        const sameView = () => isActive() && loadGeneration.value === loaded;
        feedback.value = null;
        pending.value = true;
        try {
            const confirmed = await client.request(path);
            if (!sameView()) return;
            if (!editor.canEdit.value || editor.lease.value.generation !== generation
                || editor.textRevisionId.value !== revision || !saved()) return announce(MESSAGES.changed, true);
            if (confirmed.outcome !== 'ok') return announce(MESSAGES.failed, true);
            if (confirmed.data?.text_revision_id !== revision) return announce(MESSAGES.changed, true);
            const range = savedSelection(confirmed.data.text, text, start, end);
            if (!range) return announce(MESSAGES.changed, true);
            const body = {
                expected_text_revision_id: revision,
                selection_start: range.start,
                selection_end: range.end,
                lease_generation: generation,
            };
            const signature = JSON.stringify(body);
            if (retry?.signature !== signature) retry = { signature, key: globalThis.crypto.randomUUID() };
            const res = await client.request(`${path}/vocabulary-proposal`, {
                method: 'POST', body, idempotencyKey: retry.key,
            });
            if (!sameView()) return;
            if (res.outcome === 'ok' && res.data?.status === 'PENDING' && res.data.text_revision_id === revision) {
                retry = undefined;
                announce(MESSAGES.success);
            } else {
                announce(MESSAGES.failed, true);
            }
        } catch {
            if (sameView()) announce(MESSAGES.failed, true);
        } finally {
            pending.value = false;
        }
    }

    return { feedback, pending, propose };
}
