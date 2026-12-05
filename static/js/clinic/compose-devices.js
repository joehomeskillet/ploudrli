/**
 * Diktiergeräte in der Verwaltung (DM-05).
 *
 * Liste und Detail gegen /api/admin/clinic/devices. Kein Kennwortfeld,
 * kein Auftrag aus dieser Oberfläche: die Übertragung läuft erst, wenn bereits ein
 * Auftrag vorliegt und das Gerät an einem Südhang-Computer angeschlossen wird.
 *
 *   DevicesView               props client, adminClient, currentUser, vue
 *   registerDevicesView(app)  app.component('clinic-devices-view', DevicesView)
 */

import { readDirectory } from './account-pages.js';
import { adminListComponents } from './admin-list.js';
import { formatMoment } from './compose-archive.js';
import {
    assignmentError, authorMismatchText, filterDevices, firmwareText, jobPhrase, personLabel, profileDraft,
    settingRows, settingsFromDraft, sortDevices, syncLabel, transferLabel, DEVICES_TEMPLATE,
} from './compose-devices-model.js';

export {
    assignmentError, authorMismatchText, DEVICES_TEMPLATE, filterDevices, firmwareText, jobPhrase, personLabel,
    profileDraft, settingRows, settingsFromDraft, sortDevices, SYNC_LABEL, syncLabel, transferLabel,
} from './compose-devices-model.js';

function message(res) {
    if (res && res.code === 'revision_conflict') return 'Jemand hat die Vorgabe inzwischen geändert. Laden Sie das Gerät neu.';
    return (res && res.message) || 'Das hat nicht geklappt.';
}

const UNNAMED_PERSON = 'Person ohne Anzeigenamen';

/**
 * @param {{client: object, adminClient?: object, reactive?: Function}} deps
 */
export function createDevicesController(deps) {
    const reactive = (deps && deps.reactive) || ((value) => value);
    const client = deps.client;
    const state = reactive({
        phase: 'loading', error: '', items: [], readOnly: false, query: '', deviations: false,
        selectedId: null, detail: null, detailPhase: '', detailError: '', tab: 'assign',
        kind: 'personal', userIds: [], users: [], usersError: '', usersLoading: false, labelDraft: '',
        userQuery: '', userChoice: null,
        draft: profileDraft(null), dialog: null, formError: '', notice: '', busy: false,
    });

    async function reload(quiet) {
        const res = await client.request('/admin/clinic/devices');
        if (res.outcome === 'permission') {
            state.phase = 'denied';
            return;
        }
        if (res.outcome !== 'ok') {
            if (quiet && state.phase === 'ready') state.notice = message(res);
            else {
                state.phase = 'error';
                state.error = message(res);
            }
            return;
        }
        state.items = sortDevices((res.data && res.data.items) || []);
        state.readOnly = !!(res.data && res.data.read_only);
        state.phase = 'ready';
    }

    async function loadUsers() {
        if (!deps.adminClient) {
            state.usersError = 'Die Personenliste ist hier nicht verfügbar.';
            return;
        }
        state.usersLoading = true;
        const res = await readDirectory(deps.adminClient);
        state.usersLoading = false;
        if (res.outcome !== 'ok') {
            state.usersError = 'Die Personenliste konnte nicht geladen werden.';
            return;
        }
        state.users = res.data.users
            .filter((user) => user && user.status !== 'disabled' && user.status !== 'locked')
            .map((user) => ({ id: user.id, name: user.name?.trim() || UNNAMED_PERSON }))
            .sort((a, b) => a.name.localeCompare(b.name, 'de-CH'));
    }

    function fill(detail) {
        const ids = (detail.assignments || []).map((row) => row.user_id);
        state.kind = detail.assignment_kind || (ids.length > 1 ? 'shared' : 'personal');
        state.userIds = ids;
        state.userQuery = '';
        state.userChoice = null;
        state.labelDraft = detail.label || '';
        state.draft = profileDraft(detail);
    }

    async function openDevice(id) {
        state.selectedId = id;
        state.detailPhase = 'loading';
        state.detailError = '';
        state.formError = '';
        state.notice = '';
        const res = await client.request(`/admin/clinic/devices/${encodeURIComponent(id)}`);
        if (state.selectedId !== id) return;
        if (res.outcome !== 'ok') {
            state.detail = null;
            state.detailPhase = 'error';
            state.detailError = res.outcome === 'permission'
                ? 'Dieses Konto hat keinen Zugriff auf dieses Gerät.'
                : message(res);
            return;
        }
        state.detail = res.data;
        state.detailPhase = 'ready';
        state.tab = 'assign';
        fill(res.data);
        if (!state.readOnly && !state.users.length && !state.usersError && !state.usersLoading) await loadUsers();
    }

    function closeDevice() {
        state.selectedId = null;
        state.detail = null;
        state.detailPhase = '';
        state.dialog = null;
        state.formError = '';
    }

    function setKind(kind) {
        state.kind = kind;
        if (kind === 'personal' && state.userIds.length > 1) state.userIds = state.userIds.slice(0, 1);
        state.formError = '';
    }

    function userChoices() {
        const query = state.userQuery.trim().toLocaleLowerCase('de-CH');
        return state.users.filter(({ id, name }) => !state.userIds.includes(id)
            && name.toLocaleLowerCase('de-CH').includes(query));
    }

    function selectedUsers() {
        return state.userIds.map((id) => {
            const entry = state.users.find((user) => user.id === id);
            const assigned = state.detail?.assignments?.find((row) => row.user_id === id);
            return { id, name: entry?.name || assigned?.display_name || UNNAMED_PERSON };
        });
    }

    function chooseUser() {
        const id = state.userChoice;
        if (!userChoices().some((user) => user.id === id)) return;
        state.userIds = state.kind === 'personal' ? [id] : [...state.userIds, id];
        state.userChoice = null;
        state.userQuery = '';
        state.formError = '';
    }

    function removeUser(id) {
        state.userIds = state.userIds.filter((userId) => userId !== id);
        state.formError = '';
    }

    function askAssign() {
        const error = assignmentError(state.kind, state.userIds);
        state.formError = error;
        if (error || state.readOnly) return;
        const who = state.kind === 'personal'
            ? selectedUsers()[0].name
            : (state.userIds.length ? `diese ${state.userIds.length} Personen` : 'niemanden');
        state.dialog = {
            type: 'assign',
            title: 'Zuordnung speichern',
            confirm: 'Zuordnung speichern',
            text: `Aufnahmen von diesem Gerät gehen an ${who}. Die Zuordnung gibt keine zusätzlichen Rechte.`,
        };
    }

    function askLabel() {
        if (state.readOnly) return;
        state.formError = '';
        state.dialog = {
            type: 'label',
            title: 'Bezeichnung ändern',
            confirm: 'Bezeichnung speichern',
            text: 'Der Name erscheint in der Liste. Die Zuordnung bleibt gleich.',
        };
    }

    function askProfile() {
        const built = settingsFromDraft(state.draft);
        state.formError = built.error || '';
        if (built.error || state.readOnly) return;
        state.dialog = {
            type: 'profile',
            title: 'Vorgabe speichern',
            confirm: 'Vorgabe speichern',
            text: 'Die Vorgabe wird für dieses Gerät gespeichert. Eine Übertragung startet hier nicht.',
        };
    }

    function closeDialog() {
        state.dialog = null;
        state.formError = '';
    }

    async function saveAssignment() {
        const id = state.detail.device_id;
        const res = await client.request(`/admin/clinic/devices/${encodeURIComponent(id)}/assignments`, {
            method: 'PUT', body: { kind: state.kind, user_ids: state.userIds.slice() },
        });
        if (res.outcome !== 'ok') {
            state.formError = message(res);
            return;
        }
        state.dialog = null;
        await openDevice(id);
        await reload(true);
        state.notice = 'Die Zuordnung ist gespeichert.';
    }

    async function saveLabel() {
        const id = state.detail.device_id;
        const label = state.labelDraft.trim();
        const res = await client.request(`/admin/clinic/devices/${encodeURIComponent(id)}`, {
            method: 'PATCH', body: { label: label || null },
        });
        if (res.outcome !== 'ok') {
            state.formError = message(res);
            return;
        }
        state.dialog = null;
        await openDevice(id);
        await reload(true);
        state.notice = 'Die Bezeichnung ist gespeichert.';
    }

    async function saveProfile() {
        const built = settingsFromDraft(state.draft);
        if (built.error) {
            state.formError = built.error;
            return;
        }
        const detail = state.detail;
        const id = detail.device_id;
        if (!detail.profile_id) {
            const created = await client.request('/admin/clinic/devices/profiles', {
                method: 'POST', body: { name: built.name, device_type: detail.device_type, settings: built.settings },
            });
            if (created.outcome !== 'ok') {
                state.formError = message(created);
                return;
            }
            const linked = await client.request(`/admin/clinic/devices/${encodeURIComponent(id)}`, {
                method: 'PATCH', body: { profile_id: created.data.profile_id },
            });
            if (linked.outcome !== 'ok') {
                state.formError = message(linked);
                return;
            }
        } else {
            const updated = await client.request(`/admin/clinic/devices/profiles/${encodeURIComponent(detail.profile_id)}`, {
                method: 'PUT',
                body: { expected_revision: detail.desired.revision, name: built.name, settings: built.settings },
            });
            if (updated.outcome !== 'ok') {
                state.formError = message(updated);
                return;
            }
        }
        state.dialog = null;
        await openDevice(id);
        await reload(true);
        state.notice = 'Die Vorgabe ist gespeichert.';
    }

    async function confirmDialog() {
        if (!state.dialog || state.busy || state.readOnly) return;
        state.busy = true;
        state.formError = '';
        try {
            if (state.dialog.type === 'assign') await saveAssignment();
            else if (state.dialog.type === 'label') await saveLabel();
            else if (state.dialog.type === 'profile') await saveProfile();
        } finally {
            state.busy = false;
        }
    }

    const assignDirty = () => {
        const detail = state.detail;
        if (!detail) return false;
        const current = (detail.assignments || []).map((row) => row.user_id).slice().sort((a, b) => a - b);
        const next = state.userIds.slice().sort((a, b) => a - b);
        const kind = detail.assignment_kind || (current.length > 1 ? 'shared' : 'personal');
        return state.kind !== kind || current.join() !== next.join();
    };

    const profileDirty = () => {
        if (!state.detail) return false;
        if (!state.detail.desired) return true;
        const saved = profileDraft(state.detail);
        const draft = state.draft;
        return saved.name !== draft.name || saved.authors !== draft.authors || saved.defaultAuthor !== draft.defaultAuthor
            || state.detail.desired.settings?.recording_encryption?.enabled === true
            || Number(saved.minutes) !== Number(draft.minutes);
    };

    return {
        state,
        load: () => reload(false),
        reload,
        openDevice,
        closeDevice,
        setKind,
        chooseUser,
        removeUser,
        askAssign,
        askLabel,
        askProfile,
        closeDialog,
        confirmDialog,
        resetFilters() {
            state.query = '';
            state.deviations = false;
        },
        get visible() { return filterDevices(state.items, state.query, state.deviations); },
        get userChoices() { return userChoices(); },
        get selectedUsers() { return selectedUsers(); },
        get rows() { return state.detail ? settingRows(state.detail) : []; },
        get firmware() { return firmwareText(state.detail); },
        get assignDirty() { return assignDirty(); },
        get profileDirty() { return profileDirty(); },
        personLabel,
        authorMismatchText,
        syncLabel,
        transferLabel,
        jobPhrase,
        when: (value) => formatMoment(value) || '—',
        title: (device) => (device && (device.label || device.serial || device.device_type)) || 'Gerät',
    };
}

export const DevicesView = {
    components: adminListComponents(globalThis.Vue || {}),
    props: {
        client: { type: Object, required: true },
        adminClient: { type: Object, default: null },
        currentUser: { type: Object, default: null },
        vue: { type: Object, default: null },
    },
    setup(props) {
        const Vue = props.vue || (typeof window !== 'undefined' ? window.Vue : null);
        const c = createDevicesController({
            client: props.client,
            adminClient: props.adminClient,
            reactive: Vue.reactive,
        });
        const dlg = Vue.ref(null);
        Vue.watch(() => c.state.dialog, (dialog) => {
            Vue.nextTick(() => {
                const el = dlg.value;
                if (!el) return;
                if (dialog && !el.open && typeof el.showModal === 'function') el.showModal();
                if (!dialog && el.open) el.close();
            });
        });
        Vue.onMounted(() => { void c.load(); });
        return { c, dlg };
    },
    template: DEVICES_TEMPLATE,
};

export function registerDevicesView(app) {
    app.component('clinic-devices-view', DevicesView);
}
