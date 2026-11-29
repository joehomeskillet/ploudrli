import { describe, expect, it, vi } from 'vitest';
import { loadOpenRecordings, recorderOnlyView, watchRecorderOnly } from '../../../static/js/clinic/recorder-only.js';

describe('clinic recorder-only mode', () => {
    it('limits recorder-only mode to narrow viewports and short touch viewports', () => {
        const makeQuery = () => Object.assign(new EventTarget(), { matches: false });
        const narrow = makeQuery();
        const shortTouch = makeQuery();
        const matchMedia = vi.fn(query => ({
            '(width < 768px)': narrow,
            '(hover: none) and (pointer: coarse) and (max-height: 500px) and (max-width: 1023px)': shortTouch,
        })[query]);
        const update = vi.fn();
        const stop = watchRecorderOnly(matchMedia, update);
        expect(update.mock.calls).toEqual([[false]]);
        for (const query of [narrow, shortTouch]) {
            query.matches = true;
            query.dispatchEvent(new Event('change'));
            expect(update).toHaveBeenLastCalledWith(true);
            query.matches = false;
            query.dispatchEvent(new Event('change'));
            expect(update).toHaveBeenLastCalledWith(false);
        }
        stop();
        shortTouch.dispatchEvent(new Event('change'));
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

    it('shows the current author’s private takes and unsent reports across pages', async () => {
        const row = (dictation_id, userId, workflow_status = 'neu_angelegt', recording_type = 'bericht') => ({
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
        expect(drafts.map(({ id, canSend, recordingType }) => ({ id, canSend, recordingType }))).toEqual([
            { id: 'ours', canSend: true, recordingType: undefined },
            { id: 'private', canSend: false, recordingType: 'notiz' },
            { id: 'next', canSend: false, recordingType: undefined },
        ]);
        expect(request).toHaveBeenNthCalledWith(3, '/recordings?limit=50&cursor=page2&author_id=12&status=neu_angelegt');
    });
});
