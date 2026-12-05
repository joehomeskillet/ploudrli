import { AdminCard, createAdminShellComponents, normalizeSearch } from './admin-shell.js';

/**
 * Zustand einer Liste (ADM-06). Ohne Titel eine kurze Zeile; mit Titel ein Leerzustand als Block (Muster
 * flask-tabler-starter): Symbol aus docs/design/ICON_MAP.md, Titel, Erklärung und höchstens eine Aktion im Slot.
 */
export const AdminListState = {
    props: {
        state: { type: String, required: true },
        text: { type: String, required: true },
        title: { type: String, default: '' },
        icon: { type: String, default: '' },
    },
    template: `
<div v-if="state" class="cadm-list-state" :class="{ 'cadm-list-state--block': title }" :data-list-state="state">
  <i v-if="icon" class="cadm-list-state__icon" :data-clinic-icon="icon" aria-hidden="true"></i>
  <p v-if="title" class="cadm-list-state__title" v-text="title"></p>
  <p :role="state === 'error' || state === 'denied' ? 'alert' : 'status'" v-text="text"></p>
  <slot></slot>
</div>`,
};

export function adminListComponents(Vue) {
    return { AdminPageHeader: createAdminShellComponents(Vue).AdminPageHeader, AdminListState, AdminCard };
}

/**
 * Anlage- und Bearbeitungsformulare als modaler Dialog (Owner 2026-12-04: keine springenden Bereiche;
 * Dialogstandard dialog.clinic-dialog, static/css/primitives.css). Der Zustand der Seite bleibt die Quelle:
 * isOpen() sagt, ob das Formular offen ist; der Dialog folgt ihm. Escape ruft onCancel() auf, damit die Seite
 * ihren Entwurf selbst verwirft. Beim Schliessen kehrt der Fokus zum Auslöser zurück.
 *
 * Template: <dialog ref="<name>" class="clinic-dialog" aria-labelledby="…" @cancel.prevent="<cancel>()">
 *           mit dem Formularinhalt nur bei offenem Zustand (v-if), damit der Dialog leer schliesst.
 */
export function useAdminFormDialog(Vue, isOpen, onCancel) {
    const dialog = Vue.ref(null);
    let opener = null;
    Vue.watch(() => [Boolean(isOpen()), dialog.value], ([open, element]) => {
        if (!element || typeof element.showModal !== 'function') return;
        if (open && !element.open) {
            opener = typeof document !== 'undefined' ? document.activeElement : null;
            element.showModal();
        } else if (!open && element.open) {
            element.close();
            const target = opener;
            opener = null;
            if (target && typeof target.focus === 'function' && target.isConnected !== false) target.focus();
        }
    }, { flush: 'post', immediate: true });
    const cancel = () => { if (isOpen()) onCancel(); };
    return { dialog, cancel };
}

export function useAdminListSearch(Vue) {
    const query = Vue.ref('');
    const needle = Vue.computed(() => normalizeSearch(query.value));
    const matches = (...values) => values.some((value) => normalizeSearch(value).includes(needle.value));
    return { query, matches };
}
