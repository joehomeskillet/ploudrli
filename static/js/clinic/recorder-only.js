import { formatAudioDuration } from './worklist-ui.js';

const LIST_TIME_SOURCE = { recorded: 'Aufgenommen', created: 'Erstellt', imported: 'Importiert' };

function openRecordingFacts(item, time, title) {
    const when = time && time !== '–' ? time : '';
    const ms = Number(item.duration_ms);
    const duration = Number.isFinite(ms) ? formatAudioDuration(Math.round(ms / 1000)) : '';
    const titleClock = typeof title === 'string' ? (title.match(/(?:^|\s)(\d{2}:\d{2})\s*$/) || [])[1] : '';
    // The title clock and the list time are the same minute, or two different moments.
    // One clock stays once. Two clocks are named so 18:37 and 18:38 are not a contradiction.
    let clock = when ? 'Uhrzeit ' + when : '';
    if (when && titleClock === when) clock = '';
    else if (when && titleClock) clock = 'Gestartet ' + titleClock + ' · ' + (LIST_TIME_SOURCE[item.time_source] || 'Uhrzeit') + ' ' + when;
    const facts = [clock, duration ? 'Dauer ' + duration : ''].filter(Boolean).join(' · ');
    return { when, duration, facts };
}

export const OPEN_LIST_LOADING = 'Offene Aufnahmen werden geladen …';
export const OPEN_LIST_EMPTY = 'Keine offenen Aufnahmen.';
export const OPEN_LIST_FAILED = 'Offene Aufnahmen konnten nicht geladen werden.';

export function openListMessage({ phase, count, blocked }) {
    if (phase === 'error') return OPEN_LIST_FAILED;
    if (phase === 'loading') return count || blocked ? '' : OPEN_LIST_LOADING;
    if (!count && !blocked) return OPEN_LIST_EMPTY;
    return '';
}

export function watchRecorderOnly(matchMedia, update) {
    // Match the lower side of Tailwind's md breakpoint, including fractional widths.
    const narrow = matchMedia('(width < 768px)');
    const coarse = matchMedia('(pointer: coarse)');
    const sync = () => update(narrow.matches || coarse.matches);
    for (const query of [narrow, coarse]) query.addEventListener('change', sync);
    sync();
    return () => {
        for (const query of [narrow, coarse]) query.removeEventListener('change', sync);
    };
}

export function recorderOnlyView(enabled, hash, isCaseView = false) {
    if (!enabled) return null;
    if (!isCaseView && (!hash || hash === '#/aufnahme')) return 'clinic-recorder-home';
    if (!isCaseView && hash === '#/neu') return 'clinic-recording';
    return 'clinic-desktop-only';
}

export async function loadOpenRecordings(client, userId, isCurrent) {
    const { buildPath, formatDay, formatTime, isPrivateRecordingType, RECORDING_TYPES } = await import('./recordings-ui.js');
    const rows = new Map();
    let cursor = null;
    do {
        const result = await client.request(buildPath({ author_id: userId, status: 'neu_angelegt' }, cursor, 50));
        if (!isCurrent()) return null;
        if (result.outcome !== 'ok' || !Array.isArray(result.data?.items)) throw new Error('open_recordings_unavailable');
        const ownDrafts = result.data.items.filter(item => item.dictation_id
            && String(item.dictated_by?.id) === String(userId) && item.workflow_status === 'neu_angelegt'
            && !rows.has(item.dictation_id));
        // Keep detail requests bounded while using their existing action contract.
        for (let index = 0; index < ownDrafts.length; index += 5) {
            const batch = ownDrafts.slice(index, index + 5);
            const details = await Promise.all(batch.map(item => isPrivateRecordingType(item.recording_type) ? null
                : client.request('/dictations/' + encodeURIComponent(item.dictation_id) + '/detail')));
            if (!isCurrent()) return null;
            batch.forEach((item, offset) => {
                const detail = details[offset];
                const recordingType = detail?.data?.recording_type ?? item.recording_type ?? 'bericht';
                if (!Object.hasOwn(RECORDING_TYPES, recordingType)) return;
                const day = formatDay(item.day);
                const time = formatTime(item.sort_time);
                const source = LIST_TIME_SOURCE[item.time_source];
                const stamp = time === '–' ? day : day + ' um ' + time;
                const label = source ? source + ': ' + stamp : stamp;
                const title = isPrivateRecordingType(recordingType)
                    ? (item.own_title || RECORDING_TYPES[recordingType]) : '';
                const facts = openRecordingFacts(item, time, title);
                if (isPrivateRecordingType(recordingType)) {
                    rows.set(item.dictation_id, { id: item.dictation_id, recordingType,
                        title, label, canSend: false,
                        saved: true, ...facts });
                    return;
                }
                const canSend = detail?.outcome === 'ok' && detail.data?.allowed_actions?.includes('send') === true;
                rows.set(item.dictation_id, { id: item.dictation_id, label, canSend, recordingType,
                    saved: false, ...facts });
            });
        }
        const next = result.data.next_cursor;
        if (next === cursor) break;
        cursor = next;
    } while (cursor);
    return [...rows.values()];
}

export function continueSavedRecording(client, dictationId) {
    const controllers = Promise.all([import('./lease-ui.js'), import('./audio-edit-ui.js')])
        .then(([{ createLeaseController }, { createAudioEditController }]) => {
            const lease = createLeaseController({ client, dictationId });
            return { lease, audio: createAudioEditController({ client, dictationId, lease }) };
        });
    let file;
    let baseRevision;
    return {
        async append(recorder) {
            const { audio, lease } = await controllers;
            if (!lease.canWrite()) await lease.acquire();
            if (!lease.canWrite()) throw new Error('draft_unavailable');
            const current = audio.getState().revisionId ? audio.getState() : await audio.load();
            baseRevision ||= current.revisionId;
            if (!baseRevision || current.revisionId !== baseRevision) throw new Error('draft_changed');
            file ||= recorder.recordedFile();
            const result = await audio.applyFile('insert', file, current.durationMs);
            if (!result.applied) throw new Error('append_failed');
            await recorder.discardRecording();
            return { dictation_id: dictationId };
        },
        async dispose() {
            const { audio, lease } = await controllers;
            audio.dispose();
            if (lease.canWrite()) await lease.release();
            lease.dispose();
        },
    };
}

// The independent server-rendered pages only need the display switch.
export function mountDesktopOnlyHint(hint) {
    watchRecorderOnly(window.matchMedia.bind(window), (enabled) => {
        const focusHint = enabled && document.activeElement !== document.body;
        hint.hidden = !enabled;
        document.body.toggleAttribute('data-recorder-only', enabled);
        if (focusHint) hint.querySelector('h1').focus();
    });
}
