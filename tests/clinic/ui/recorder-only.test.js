import { describe, expect, it, vi } from 'vitest';
import {
    OPEN_LIST_EMPTY, OPEN_LIST_FAILED, OPEN_LIST_LOADING, loadOpenRecordings, openListMessage, recorderOnlyView,
    watchRecorderOnly,
} from '../../../static/js/clinic/recorder-only.js';

describe('clinic recorder-only mode', () => {
    it('limits recorder-only mode to narrow viewports and coarse pointers', () => {
        const makeQuery = () => Object.assign(new EventTarget(), { matches: false });
        const narrow = makeQuery();
        const coarse = makeQuery();
        const matchMedia = vi.fn(query => ({
            '(width < 768px)': narrow,
            '(pointer: coarse)': coarse,
        })[query]);
        const update = vi.fn();
        const stop = watchRecorderOnly(matchMedia, update);
        expect(update.mock.calls).toEqual([[false]]);
        for (const query of [narrow, coarse]) {
            query.matches = true;
            query.dispatchEvent(new Event('change'));
            expect(update).toHaveBeenLastCalledWith(true);
            query.matches = false;
            query.dispatchEvent(new Event('change'));
            expect(update).toHaveBeenLastCalledWith(false);
        }
        stop();
        coarse.dispatchEvent(new Event('change'));
        expect(update).toHaveBeenCalledTimes(5);
    });

    it.each([
        ['', 'clinic-recorder-home'],
        ['#/aufnahme', 'clinic-recorder-home'],
        ['#/neu', 'clinic-recording'],
        ['#/aufnahmen', 'clinic-desktop-only'],
        ['#/live', 'clinic-desktop-only'],
        ['#/diktat/details', 'clinic-desktop-only'],
        ['#/unbekannt', 'clinic-desktop-only'],
    ])('resolves the mobile route %j', (hash, expected) => {
        expect(recorderOnlyView(true, hash)).toBe(expected);
        expect(recorderOnlyView(false, hash)).toBeNull();
    });

    it('blocks a case page even when it has no hash', () => {
        expect(recorderOnlyView(true, '', true)).toBe('clinic-desktop-only');
    });

    it.each([['created', 'Erstellt'], ['recorded', 'Aufgenommen'], ['imported', 'Importiert']])(
        'labels the list time using its %s source and preserves the title', async (time_source, prefix) => {
            const item = { dictation_id: 'mine', dictated_by: { id: 12 }, workflow_status: 'neu_angelegt',
                recording_type: 'notiz', own_title: 'Diktat 04.12.2026 08:59', day: '2026-12-04',
                sort_time: '2026-12-04T08:00:00Z', time_source };
            const request = vi.fn().mockResolvedValue({ outcome: 'ok', data: { items: [item] } });
            const [row] = await loadOpenRecordings({ request }, 12, () => true);
            expect(row.title).toBe(item.own_title);
            expect(row.label).toBe(prefix + ': Freitag, 04.12.2026 um 09:00');
            expect(row.saved).toBe(true);
            expect(row.when).toBe('09:00');
            expect(row.duration).toBe('');
            expect(row.facts).toBe('Gestartet 08:59 · ' + prefix + ' 09:00');
        });

    it('keeps one clock when the title minute and the list minute match', async () => {
        const item = { dictation_id: 'mine', dictated_by: { id: 12 }, workflow_status: 'neu_angelegt',
            recording_type: 'notiz', own_title: 'Diktat 04.12.2026 09:00', day: '2026-12-04',
            sort_time: '2026-12-04T08:00:00Z', time_source: 'created', duration_ms: 5000 };
        const request = vi.fn().mockResolvedValue({ outcome: 'ok', data: { items: [item] } });
        const [row] = await loadOpenRecordings({ request }, 12, () => true);
        expect(row.when).toBe('09:00');
        expect(row.facts).toBe('Dauer 00:05');
    });

    it('shows the loading sentence only while nothing is on screen yet', () => {
        expect(openListMessage({ phase: 'loading', count: 0, blocked: false })).toBe(OPEN_LIST_LOADING);
        expect(openListMessage({ phase: 'loading', count: 2, blocked: false })).toBe('');
        expect(openListMessage({ phase: 'loading', count: 0, blocked: true })).toBe('');
        expect(openListMessage({ phase: 'ready', count: 0, blocked: false })).toBe(OPEN_LIST_EMPTY);
        expect(openListMessage({ phase: 'ready', count: 1, blocked: false })).toBe('');
        expect(openListMessage({ phase: 'ready', count: 0, blocked: true })).toBe('');
        expect(openListMessage({ phase: 'error', count: 0, blocked: false })).toBe(OPEN_LIST_FAILED);
    });

    it('keeps an open report unsaved and shows clock and duration', async () => {
        const item = { dictation_id: 'mine', dictated_by: { id: 12 }, workflow_status: 'neu_angelegt',
            recording_type: 'bericht', day: '2026-12-04', sort_time: '2026-12-04T08:00:00Z',
            time_source: 'recorded', duration_ms: 125000 };
        const request = vi.fn()
            .mockResolvedValueOnce({ outcome: 'ok', data: { items: [item] } })
            .mockResolvedValueOnce({ outcome: 'ok', data: { recording_type: 'bericht', allowed_actions: [] } });
        const [row] = await loadOpenRecordings({ request }, 12, () => true);
        expect(row.saved).toBe(false);
        expect(row.when).toBe('09:00');
        expect(row.duration).toBe('02:05');
        expect(row.facts).toBe('Uhrzeit 09:00 · Dauer 02:05');
    });

    it('shows only the current author’s open recordings and allows sending reports only', async () => {
        const row = (dictation_id, userId, workflow_status = 'neu_angelegt', recording_type) => ({
            dictation_id, dictated_by: { id: userId }, workflow_status, recording_type,
        });
        const response = (items, next_cursor) => ({ outcome: 'ok', data: { items, next_cursor } });
        const request = vi.fn()
            .mockResolvedValueOnce(response([row('ours', 12), row('other', 13, 'neu_angelegt', 'notiz'),
                row('sent', 12, 'zu_schreiben'), row('private', 12, 'neu_angelegt', 'notiz')], 'page2'))
            .mockResolvedValueOnce({ outcome: 'ok', data: { recording_type: 'bericht', allowed_actions: ['send'] } })
            .mockResolvedValueOnce(response([row('ours', 12), row('next', 12)], null))
            .mockResolvedValueOnce({ outcome: 'permission' });
        const drafts = await loadOpenRecordings({ request }, '12', () => true);
        expect(drafts.map(({ id, canSend, recordingType, saved }) => ({ id, canSend, recordingType, saved }))).toEqual([
            { id: 'ours', canSend: true, recordingType: 'bericht', saved: false },
            { id: 'private', canSend: false, recordingType: 'notiz', saved: true },
            { id: 'next', canSend: false, recordingType: 'bericht', saved: false },
        ]);
        expect(request).toHaveBeenNthCalledWith(3, '/recordings?limit=50&cursor=page2&author_id=12&status=neu_angelegt');
    });
});
