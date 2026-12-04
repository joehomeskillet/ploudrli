import { createAdminShellComponents, normalizeSearch } from './admin-shell.js';

const AdminListState = {
    props: {
        state: { type: String, required: true },
        text: { type: String, required: true },
    },
    template: `
<div v-if="state" class="cadm-list-state" :data-list-state="state">
  <p :role="state === 'error' || state === 'denied' ? 'alert' : 'status'" v-text="text"></p>
  <slot></slot>
</div>`,
};

export function adminListComponents(Vue) {
    return { AdminPageHeader: createAdminShellComponents(Vue).AdminPageHeader, AdminListState };
}

export function useAdminListSearch(Vue) {
    const query = Vue.ref('');
    const needle = Vue.computed(() => normalizeSearch(query.value));
    const matches = (...values) => values.some((value) => normalizeSearch(value).includes(needle.value));
    return { query, matches };
}
