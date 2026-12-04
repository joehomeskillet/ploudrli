/** Local state for the «Speichern unter» dialog. All resources come from the clinic API. */
const CONNECTION = '/opencloud/connection';
const REAUTH = 'Verbinden Sie Ihr persönliches OpenCloud-Konto, um Ihre Ablagen zu sehen. Sie melden sich einmal an und kommen hierher zurück.';
const SOURCE = 'Die gespeicherte Fassung hat sich geändert. Öffnen Sie das Dokument erneut.';
const READONLY = 'Sie können diesen Ordner ansehen. Wählen Sie zum Speichern einen beschreibbaren Ordner.';
const UNRELEASED = ' (nicht freigegeben)';

export function nameError(name, format) {
    if (!name || !name.trim()) return 'Geben Sie einen Dateinamen ein.';
    if (name.trim() !== name || /[<>:"/\\|?*\u0000-\u001f\u007f]/.test(name) || name === '.' || name === '..')
        return 'Verwenden Sie einen Dateinamen ohne Pfad oder Sonderzeichen.';
    if (new TextEncoder().encode(name).length > 255) return 'Der Dateiname ist zu lang.';
    if (!name.toLowerCase().endsWith('.' + format) || name.length <= format.length + 1)
        return 'Der Dateiname braucht einen Namen vor der Endung .' + format + '.';
    return '';
}

function wordName(name) {
    return typeof name === 'string' && name.toLowerCase().endsWith('.md') ? name.slice(0, -3) + '.docx' : name;
}

/** Only a suggestion: the person may change or remove the addition. */
function unreleasedName(name) {
    const dot = name.lastIndexOf('.');
    return dot > 0 ? name.slice(0, dot) + UNRELEASED + name.slice(dot) : name + UNRELEASED;
}

function webLink(value) {
    try {
        const link = new URL(value);
        return link.protocol === 'https:' && !link.username && !link.password ? link.href : '';
    } catch { return ''; }
}

export function openCloudSave({ state, request, source, uuid = () => crypto.randomUUID(), openWindow }) {
    let generation = 0;
    let version = '';
    let dictationId = '';
    let operation = null;
    let history = [];
    let loginWindow = null;
    let failedNav = null;
    const labels = new Map();
    const rootKinds = new Map();
    const defaults = () => ({ page: 'loading', busy: false, message: '', format: 'docx', filename: '',
        here: null, trail: [], items: [], back: false, location: null, attemptedLocation: null, nameConflicts: new Set(),
        targetKind: null, targetRejected: false, unreleased: false,
        savedName: '', savedPath: '', savedKind: null, savedFormat: '', openUrl: '', canRepeat: false });
    Object.assign(state, defaults());

    function conflictKey(folderId, filename) { return JSON.stringify([folderId, filename]); }
    function hasNameConflict() {
        return !!state.here && state.nameConflicts.has(conflictKey(state.here.id, state.filename));
    }
    function showOperation() {
        state.savedPath = operation.path;
        state.savedName = operation.filename;
        state.savedKind = operation.kind;
        state.savedFormat = operation.format;
    }
    function labelFor(id) {
        if (id === null) return 'Arbeitsbereiche';
        return state.items.find(i => i.id === id)?.label
            || state.trail.find(p => p.id === id)?.label
            || labels.get(id)
            || 'Gewählter Ordner';
    }
    function resolveTargetKind(trail) {
        const root = trail[0];
        if (!root) return null;
        if (rootKinds.has(root.id)) return rootKinds.get(root.id);
        return typeof root.kind === 'string' && root.kind ? root.kind : null;
    }

    async function call(path, options) {
        try { return await request(path, options); } catch { return { outcome: 'network' }; }
    }
    function show(page, message = '') { state.page = page; state.message = message; }
    function currentSource() {
        const doc = source();
        return doc.dictationId === dictationId && doc.id === version && !doc.dirty;
    }
    function editFormat(format) {
        if (!['md', 'docx'].includes(format) || state.busy || state.page !== 'browse') return;
        const previous = state.format;
        state.format = format;
        const previousEnd = '.' + previous;
        const base = state.filename.toLowerCase().endsWith(previousEnd)
            ? state.filename.slice(0, -previousEnd.length) : state.filename;
        state.filename = base + '.' + format;
        state.message = '';
    }
    function loadProblem(response) {
        if (response?.code?.toLowerCase() === 'integration_disabled') return show('disabled', 'OpenCloud ist derzeit nicht freigegeben.');
        if (response?.status === 401 || response?.code?.toLowerCase() === 'cloud_reauth') return show('connect', REAUTH);
        if (response?.status === 403 || response?.status === 404)
            return show('unavailable', 'Diese Ablage ist für Sie nicht mehr verfügbar. Wählen Sie eine andere Ablage.');
        show('unavailable', 'Die Ablagen konnten nicht geladen werden. Prüfen Sie Ihre Verbindung und versuchen Sie es erneut.');
    }
    async function navigate(id, way = 'forward') {
        const turn = ++generation;
        const previous = state.location;
        const attempted = labelFor(id);
        state.busy = true;
        show('browse');
        const isRoot = id === null;
        let cursor = null;
        let here = null;
        let trail = [];
        const items = new Map();
        const cursors = new Set();
        const fail = response => {
            failedNav = { id, way };
            state.attemptedLocation = attempted;
            state.busy = false;
            loadProblem(response);
        };
        do {
            const query = new URLSearchParams();
            if (!isRoot) query.set('parent', id);
            if (cursor) query.set('cursor', cursor);
            const params = query.toString();
            const path = (isRoot ? '/opencloud/targets' : '/opencloud/folders') + (params ? '?' + params : '');
            const response = await call(path);
            if (turn !== generation) return;
            if (response?.outcome !== 'ok' || !Array.isArray(response.data?.items)) return fail(response);
            const page = response.data;
            if (!isRoot && !cursor) {
                here = page.here;
                if (!here?.id || !here?.label || !Array.isArray(page.trail)) return fail();
                trail = [...page.trail];
                if (trail.at(-1)?.id !== here.id) trail.push(here);
            }
            for (const item of page.items) {
                if (typeof item.id === 'string' && typeof item.label === 'string') items.set(item.id, item);
            }
            cursor = page.cursor;
            if (cursor && (typeof cursor !== 'string' || cursors.has(cursor))) return fail();
            if (cursor) cursors.add(cursor);
        } while (cursor);
        for (const part of trail) if (part?.id && part?.label) labels.set(part.id, part.label);
        if (isRoot) {
            rootKinds.clear();
            for (const item of items.values()) {
                rootKinds.set(item.id, typeof item.kind === 'string' && item.kind ? item.kind : null);
            }
        }
        if (way === 'overview') history = [];
        else if (way === 'back') history.pop();
        else if (way === 'forward' && previous !== id) history.push(previous);
        state.location = id;
        state.back = history.length > 0;
        state.items = [...items.values()];
        state.here = here;
        state.trail = trail;
        state.targetKind = isRoot ? null : resolveTargetKind(trail);
        state.targetRejected = false;
        state.attemptedLocation = null;
        failedNav = null;
        state.busy = false;
    }
    async function checkConnection(toOverview = false) {
        const turn = ++generation;
        state.busy = true;
        show('loading');
        const response = await call(CONNECTION);
        if (turn !== generation) return;
        state.busy = false;
        if (response?.outcome !== 'ok') return loadProblem(response);
        if (!response.data?.enabled) return show('disabled', 'OpenCloud ist derzeit nicht freigegeben.');
        if (!response.data.connected || response.data.needs_reauth) return show('connect', REAUTH);
        if (operation) {
            show('checking', 'Die Verbindung steht. Prüfen Sie den offenen Speichervorgang.');
            return;
        }
        return navigate(toOverview ? null : state.location, toOverview ? 'overview' : 'initial');
    }
    async function open() {
        ++generation;
        Object.assign(state, defaults());
        const doc = source();
        version = doc.id;
        dictationId = doc.dictationId;
        history = [];
        failedNav = null;
        labels.clear();
        rootKinds.clear();
        if (operation) {
            showOperation();
            show('checking', 'Der Speicherstatus ist offen. Prüfen Sie, ob die Datei in OpenCloud angekommen ist.');
            return;
        }
        // The server reports the release state of this exact version; null means a type without release.
        state.unreleased = doc.released === false;
        state.filename = wordName(doc.filename);
        if (state.unreleased && typeof state.filename === 'string') state.filename = unreleasedName(state.filename);
        if (doc.dirty) return show('dirty', 'Das Dokument enthält ungespeicherte Änderungen. Speichern Sie Ihre Bearbeitung zuerst.');
        if (!version) return show('changed', SOURCE);
        return checkConnection();
    }
    function close() {
        if (state.busy && ['sending', 'checking'].includes(state.page)) return false;
        ++generation;
        if (loginWindow) { loginWindow.close(); loginWindow = null; }
        state.busy = false;
        return true;
    }
    async function connect() {
        if (state.busy || state.page !== 'connect') return;
        if (loginWindow && !loginWindow.closed) { loginWindow.focus(); return; }
        loginWindow = openWindow();
        if (!loginWindow) return show('connect', 'Das Anmeldefenster wurde blockiert. Erlauben Sie für Ploudrli Popups und versuchen Sie es erneut.');
        const turn = ++generation;
        state.busy = true;
        const response = await call(CONNECTION, { method: 'POST', body: {} });
        if (turn !== generation) return;
        state.busy = false;
        const url = webLink(response?.data?.authorization_url);
        if (response?.outcome === 'ok' && url && loginWindow && !loginWindow.closed) {
            loginWindow.location.href = url;
            show('connect', 'Schliessen Sie die persönliche Anmeldung im geöffneten Fenster ab.');
        } else {
            loginWindow?.close(); loginWindow = null;
            show('connect', 'Die persönliche Anmeldung konnte nicht gestartet werden. Versuchen Sie es erneut.');
        }
    }
    function loginReturn(sender, onFocus = false) {
        if (!loginWindow || (sender && sender !== loginWindow) || (!sender && !onFocus && !loginWindow.closed) || state.busy) return;
        if (!onFocus || loginWindow.closed) loginWindow = null;
        return checkConnection();
    }
    function received(response) {
        const data = response?.data;
        const error = (response?.code || data?.error || '').toLowerCase();
        const polling = state.page === 'checking';
        state.canRepeat = false;
        if (response?.outcome === 'ok' && data?.state === 'saved') {
            if (typeof data.filename === 'string' && data.filename) state.savedName = data.filename;
            state.openUrl = webLink(data.open_url);
            operation = null;
            return show('saved');
        }
        if (data?.state === 'unconfirmed' || error === 'upload_unconfirmed') {
            showOperation();
            operation = null;
            return show('unconfirmed', 'OpenCloud konnte das Speichern nicht bestätigen. Prüfen Sie den Zielordner und die Datei, bevor Sie erneut speichern.');
        }
        if (error === 'integration_disabled') return show('disabled', 'OpenCloud ist derzeit nicht freigegeben.');
        if (error === 'letterhead_invalid') {
            operation = null;
            return show('browse', 'Die Word-Vorlage ist nicht verfügbar. Wählen Sie Markdown oder wenden Sie sich an die Administration.');
        }
        if (['stale_document', 'case_metadata_conflict'].includes(error)) {
            operation = null;
            return show('changed', error === 'case_metadata_conflict' ? 'Die bestätigten Fallangaben widersprechen sich. Prüfen Sie das Dokument.' : SOURCE);
        }
        if (response?.status === 401 || error === 'cloud_reauth') {
            if (!polling) operation = null;
            return show('connect', REAUTH);
        }
        if (polling && response?.status === 404 && ['', 'unknown', 'not_found'].includes(error)) {
            state.canRepeat = currentSource() && operation.version === version && operation.dictationId === source().dictationId;
            return show('checking', 'Für diesen Speicherversuch ist kein Status verfügbar. Ein erneuter Versuch verwendet dieselbe Anfrage und denselben Dateinamen.');
        }
        if (polling && [403, 404].includes(response?.status)) {
            return show('checking', 'Der Speicherstatus lässt sich mit Ihren aktuellen Rechten nicht prüfen.');
        }
        if (!polling && ([403, 404].includes(response?.status) || ['read_only', 'target_unavailable'].includes(error))) {
            operation = null;
            if (['read_only', 'target_unavailable'].includes(error)) state.targetRejected = true;
            return show('unavailable', 'Für dieses Dokument oder Ziel fehlt die Berechtigung. Es wurde kein Speichern bestätigt.');
        }
        const nameTaken = data?.state === 'conflict' || error === 'name_conflict';
        if (error === 'target_busy' || error === 'operation_mismatch' || (response?.status === 409 && !nameTaken)) {
            operation = null;
            return show('browse', 'Ein anderer Speichervorgang betrifft dieses Ziel. Prüfen Sie die vorhandenen Dateien oder wählen Sie einen anderen Namen.');
        }
        if (nameTaken) {
            state.nameConflicts.add(conflictKey(operation.body.folder_id, operation.filename));
            operation = null;
            if (!state.here) return show('unavailable', 'Eine Datei mit diesem Namen ist bereits vorhanden. Laden Sie die Ablagen erneut und wählen Sie einen anderen Namen.');
            return show('browse');
        }
        if (data?.state === 'failed' || error === 'cloud_offline' || [400, 422].includes(response?.status)) {
            operation = null;
            if (!state.here) return show('unavailable', 'Die Datei wurde nicht gespeichert. Laden Sie die Ablagen erneut.');
            return show('browse', error === 'cloud_offline' ? 'OpenCloud ist nicht erreichbar. Versuchen Sie es später erneut.'
                : 'Die Datei wurde nicht gespeichert. Prüfen Sie Dateinamen, Dokument und Zielordner.');
        }
        showOperation();
        show('checking', 'Der Speicherstatus ist offen. Prüfen Sie, ob die Datei angekommen ist. Es wird keine weitere Kopie gesendet.');
    }
    function canSave() {
        return state.page === 'browse' && !state.busy && state.here?.canWrite === true && !state.targetRejected
            && !nameError(state.filename, state.format) && currentSource()
            && !hasNameConflict();
    }
    async function save() {
        if (state.page !== 'browse' || state.busy) return;
        if (!currentSource()) return show('changed', SOURCE);
        if (!canSave()) return;
        const doc = source();
        const id = uuid();
        operation = { id, version, dictationId: doc.dictationId, filename: state.filename,
            path: state.trail.map(p => p.label).join(' / '), kind: state.targetKind ?? null, format: state.format,
            body: { folder_id: state.here.id, filename: state.filename, format: state.format, operation_id: id } };
        return send();
    }
    async function send() {
        const turn = ++generation;
        state.busy = true;
        showOperation();
        show('sending', 'Die Datei wird in OpenCloud gespeichert …');
        const result = await call('/dictations/' + encodeURIComponent(operation.dictationId) + '/document/' + encodeURIComponent(operation.version) + '/opencloud',
            { method: 'POST', body: operation.body });
        if (turn !== generation) return;
        state.busy = false;
        received(result);
    }
    async function check() {
        if (!operation || state.busy || state.page !== 'checking') return;
        const turn = ++generation;
        state.busy = true;
        const result = await call('/opencloud/operations/' + encodeURIComponent(operation.id));
        if (turn !== generation) return;
        state.busy = false;
        received(result);
    }
    function fresh() {
        if (!state.busy) return checkConnection(true);
    }
    function retryNavigation() {
        if (state.busy || !failedNav) return;
        const { id, way } = failedNav;
        return navigate(id, way);
    }
    return { open, close, connect, loginReturn, navigate, retryNavigation, editFormat, save, check, canSave, hasNameConflict, fresh, readOnlyText: READONLY,
        repeat() {
            if (!state.busy && state.page === 'checking' && state.canRepeat && currentSource()
                && operation?.version === version && operation.dictationId === source().dictationId) return send();
        },
        back() { if (!state.busy && history.length) return navigate(history.at(-1), 'back'); },
        up() { if (!state.busy && state.here) return navigate(state.trail.at(-2)?.id ?? null); },
        changed() {
            if (state.page === 'checking' && !currentSource()) state.canRepeat = false;
            if (['browse', 'connect', 'loading'].includes(state.page) && !currentSource()) {
                ++generation; state.busy = false; show('changed', SOURCE);
            }
        },
    };
}
