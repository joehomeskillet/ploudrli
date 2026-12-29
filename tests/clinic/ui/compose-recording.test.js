import { readFileSync } from 'node:fs';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { createClinicRecorder, UPLOAD_PROGRESS } from '../../../static/js/clinic/recorder-phases-ui.js';
import {
    RECORDING_TEMPLATE, RECORDING_TYPES, RecordingView, ReportSend, TEXT, createRecordingViewController, isAudioFile, receiptDictationId,
    registerRecordingView, secretariatName, stopActionLabel,
} from '../../../static/js/clinic/compose-recording.js';
import { acquireMicrophoneStream } from '../../../static/js/modules/composables/audio.js';
import { CorrectionBody, resolveClinicOpenTarget } from '../../../static/js/clinic/compose-correction.js';

function recorder(upload) {
    return {
        startRecording: vi.fn(async () => {}),
        pauseRecording: vi.fn(),
        resumeRecording: vi.fn(),
        stopRecording: vi.fn(async () => {}),
        discardRecording: vi.fn(async () => {}),
        uploadRecordedAudio: vi.fn(upload || (async () => ({ id: 'rec-1' }))),
    };
}

const audio = (name = 'diktat.wav') => ({ name, size: 1200, type: 'audio/wav' });

function make(extra) {
    const rec = (extra && extra.recorder) || recorder();
    const uploadFile = (extra && extra.uploadFile) || vi.fn(async () => ({ dictation_id: 'd-9' }));
    const onOpen = vi.fn();
    const onWorklist = vi.fn();
    const client = { switchContext: vi.fn() };
    const c = createRecordingViewController({
        client, currentUser: { id: 4, display_name: 'Dr. Muster' }, recorder: rec, uploadFile, onOpen, onWorklist,
        ...(extra && extra.options),
    });
    return { c, rec, uploadFile, onOpen, onWorklist, client };
}

const privateTypes = ['notiz', 'sitzung', 'patientengespraech'];
const recordingTypes = ['bericht', ...privateTypes];

async function toReview(c, type = 'bericht') {
    c.setTitle('Bericht');
    await c.start(type);
    c.pause();
    c.resume();
    await c.stop();
}

const serviceAudience = [{ name: 'Schreibkraft', teams: ['Sekretariat Bern'], audio: true, text: false }];

describe('stop and secretariat labels', () => {
    it('names the stop consequence and hides trailing account names', () => {
        const sends = 'Geht nach dem Speichern automatisch an: Alle berechtigten Schreibkräfte (lead-v860, typist-v860)';
        expect(stopActionLabel({ privateTake: true, mobileDestination: sends })).toBe('Beenden und speichern');
        expect(stopActionLabel({ privateTake: false, mobileDestination: sends })).toBe('Beenden und senden');
        expect(stopActionLabel({
            privateTake: false,
            mobileDestination: 'Kein Sekretariat hinterlegt – wird nur als Entwurf gespeichert. Nichts wird gesendet.',
        })).toBe('Beenden und speichern');
        expect(stopActionLabel({})).toBe('Aufnahme beenden');
        expect(secretariatName(sends)).toBe('Geht nach dem Speichern automatisch an: Alle berechtigten Schreibkräfte');
        expect(secretariatName('Schreibdienst V860')).toBe('Schreibdienst V860');
        expect(RECORDING_TEMPLATE).toContain("recorderOnly ? 'geht ans Sekretariat' : 'Ans Sekretariat'");
        expect(RECORDING_TEMPLATE).toContain('{{ stopLabel }}');
        expect(source()).toContain("canSend: stopActionLabel(model) === 'Beenden und senden'");
        const home = readFileSync(new URL('../../../templates/index.html', import.meta.url), 'utf8');
        const openers = [...home.matchAll(/<button v-if="row\.canSend"[\s\S]*?<\/button>/g)].map(([button]) => button);
        expect(openers).toHaveLength(2);
        for (const button of openers) {
            expect(button).toContain('>Aufnahme öffnen</button>');
            expect(button).toContain('openRecorderOnly({ id: row.id })');
            expect(button).not.toContain('/send');
        }
        expect(home).toContain('v-if="!clinicServerRecovery && (!clinicRecorderTake || clinicRecorderCanSend)"');
        expect(home).toContain("clinicOpenRecordingMessage === 'Offene Aufnahmen werden geladen …' && !clinicOpenRecordings.length && !clinicRecorderTake && !clinicInterrupted && !(clinicOffline && clinicOffline.controller.state.drafts.length)");
    });
});

function reportClient({ defaultLabel = 'Sekretariat Bern', defaultVersion = 1, send } = {}) {
    return {
        switchContext: vi.fn(),
        command: vi.fn(),
        request: vi.fn(async (path, options) => {
            if (path.endsWith('/send') && send) return send(options);
            const data = {
                '/categories': { sets: [] },
                '/dictations/report/detail': {
                    dictation_id: 'report', recording_type: 'bericht', etag: 'draft', allowed_actions: ['send'],
                    draft_edit_actions: ['rename', 'priority'], draft_metadata: { title: 'Bericht', deadline_date: '2026-12-03' },
                },
                '/dictations/report/acceptance-policy': { acceptance_required: false },
                '/dictations/report/send-preview': {
                    dictation_id: 'report', etag: 'draft', default_version: defaultVersion, default_label: defaultLabel,
                    default_audience: defaultLabel ? serviceAudience : null, options: [],
                },
                '/dictations/report/send': {
                    dictation_id: 'report', status: 'zu_schreiben', routing_target: { label: defaultLabel },
                },
                '/dictations/report/leases': {},
                '/dictations/report/metadata': { etag: 'next' },
            }[path];
            return { outcome: 'ok', data };
        }),
    };
}

describe('post-recording review and mobile delivery', () => {
    it('waits for the authoritative receipt before sending a phone report', async () => {
        let confirmUpload;
        const rec = recorder(() => new Promise((resolve) => { confirmUpload = resolve; }));
        const client = reportClient();
        const { c } = make({ recorder: rec, options: {
            client, draftMetadata: true, inlineReview: true, isPhone: () => true, preflightOnMount: true,
            fetchPreflight: async () => ({ ok: true, json: async () => ({
                routable: true, default_secretariat: { names: ['Sekretariat Bern'], version: 1 },
            }) }),
        } });
        await c.checkRouting();
        expect(c.model().mobileDestination).toBe('Geht nach dem Speichern automatisch an: Sekretariat Bern');
        c.setTitle('Bericht');
        await c.start('bericht');
        const stop = c.stop();
        await vi.waitFor(() => expect(rec.uploadRecordedAudio).toHaveBeenCalledOnce());
        expect(c.model()).toMatchObject({ created: null, saveConfirmed: false, saveStatus: 'Wird gespeichert …' });
        expect(client.request).not.toHaveBeenCalled();
        confirmUpload({ dictation_id: 'report', recording_type: 'bericht' });
        expect((await stop).ok).toBe(true);
        expect(c.model()).toMatchObject({ saveConfirmed: true, targetAudience: null,
            phase: 'submitted', confirmedTarget: 'Sekretariat Bern', savedRouting: 'Beim Sekretariat eingegangen' });
        expect(client.request.mock.calls.filter(([path]) => path.endsWith('/send'))).toHaveLength(1);
        await c.dispose();
    });

    it.each([
        [{ routable: false, can_save_report: true },
            'Kein Sekretariat hinterlegt – wird nur als Entwurf gespeichert. Nichts wird gesendet.'],
        [{ routable: true, default_secretariat: { names: ['Sekretariat Bern'], version: 1 } },
            'Geht nach dem Speichern automatisch an: Sekretariat Bern'],
    ])('saves a phone report without sending to a default not shown at the start (%j)', async (preflight, notice) => {
        const client = reportClient({ defaultLabel: 'Sekretariat Nord', defaultVersion: 2 });
        const rec = recorder(async () => ({ dictation_id: 'report', recording_type: 'bericht' }));
        const { c } = make({ recorder: rec, options: {
            client, draftMetadata: true, inlineReview: true, isPhone: () => true, preflightOnMount: true,
            fetchPreflight: async () => ({ ok: true, json: async () => preflight }),
        } });
        try {
            await c.checkRouting();
            expect(c.model().mobileDestination).toBe(notice);
            await toReview(c);
            expect(c.model()).toMatchObject({ saveConfirmed: true, canStartAnother: true,
                savedRouting: preflight.routable ? 'Noch nicht gesendet: Das Sekretariat hat sich seit dem Aufnahmestart geändert.'
                    : 'Noch nicht gesendet: kein Sekretariat hinterlegt.' });
            expect(client.request.mock.calls.some(([path]) => path.endsWith('/send'))).toBe(false);
        } finally {
            await c.dispose();
        }
    });

    // Owner Q-PC-AUTOSEND changed the desktop Bericht (see the auto-send test below); private takes still open the editor.
    it.each(privateTypes)('opens a saved desktop %s in the editor after showing confirmation', async (type) => {
        vi.useFakeTimers();
        const rec = recorder(async () => ({ dictation_id: 'recorded', recording_type: type }));
        const { c, onOpen } = make({ recorder: rec, options: {
            client: reportClient(), draftMetadata: true, inlineReview: true, isPhone: () => false,
        } });
        await toReview(c, type);
        expect(c.model()).toMatchObject({ saveConfirmed: true, canConfirm: false,
            savedRouting: 'Nur für mich sichtbar · nicht gesendet' });
        await vi.advanceTimersByTimeAsync(1499);
        expect(onOpen).not.toHaveBeenCalled();
        await vi.advanceTimersByTimeAsync(1);
        expect(onOpen).toHaveBeenCalledOnce();
        expect(onOpen).toHaveBeenCalledWith({
            dictationId: 'recorded', mode: 'author_case', authorUserId: 4,
        });
        expect(resolveClinicOpenTarget(onOpen.mock.calls[0][0], { view: 'clinic-recording', user: { id: 4 } }))
            .toEqual({ surface: 'correction', dictationId: 'recorded', openMode: 'correction' });
        await c.dispose();
    });

    // Owner Q-SUMMARY: the result stays until «Weitere Aufnahme vorbereiten» (was: automatic return after 3 s).
    it.each(privateTypes)('automatically saves %s privately and keeps the result until the author taps', async (type) => {
        vi.useFakeTimers();
        const rec = recorder(async () => ({ dictation_id: 'private', recording_type: type }));
        const client = reportClient();
        const { c } = make({ recorder: rec, options: {
            client, draftMetadata: true, inlineReview: true, isPhone: () => true,
            oneButton: true, preflightOnMount: true, fetchPreflight: async () => ({ ok: true, json: async () => ({ routable: true }) }),
        } });
        await toReview(c, type);
        expect(c.model()).toMatchObject({ saveConfirmed: true, privateSaved: true, canConfirm: false,
            // owner 2026-11-30: every recording type starts with recognition on
            savedRouting: 'Nur für mich sichtbar · nicht gesendet', savedText: 'Text wird erstellt …' });
        expect(await c.sendReviewed()).toMatchObject({ ok: false });
        await vi.advanceTimersByTimeAsync(30_000);
        expect(c.model()).toMatchObject({ saveConfirmed: true, privateSaved: true, canStartAnother: true });
        expect(c.another()).not.toMatchObject({ ok: false });
        expect(c.model()).toMatchObject({ phase: 'title', created: null, canStart: true });
        expect(rec.startRecording).toHaveBeenCalledOnce();
        expect(client.request).not.toHaveBeenCalled();
    });

    it.each([[null, 1], ['Selbst korrigieren (Dr. Muster)', 1], ['Alle berechtigten Schreibkräfte', 0]])(
        'keeps the mobile report as a draft when the default is %s (version %s)', async (defaultLabel, defaultVersion) => {
        const client = reportClient({ defaultLabel, defaultVersion });
        const rec = recorder(async () => ({ dictation_id: 'report', recording_type: 'bericht' }));
        const { c } = make({ recorder: rec, options: {
            client, draftMetadata: true, inlineReview: true, isPhone: () => true,
        } });
        await toReview(c);
        expect(c.model()).toMatchObject({ saveConfirmed: true, mobileStatus: 'Noch nicht gesendet: kein Sekretariat hinterlegt.' });
        expect(client.request.mock.calls.some(([path]) => path.endsWith('/send'))).toBe(false);
        await c.dispose();
    });

    // Persona b9: the same secretariat name before and after the automatic send.
    it.each([['all_eligible', 'Sekretariat Bern'], ['staff_pool', 'Alle berechtigten Schreibkräfte']])(
        'names the destination of a %s send consistently', async (mode, shown) => {
        const send = vi.fn(() => ({ outcome: 'ok', data: {
            dictation_id: 'report', status: 'zu_schreiben',
            routing_target: { mode, label: 'Alle berechtigten Schreibkräfte (Mira, Noah)' },
        } }));
        const client = reportClient({ defaultLabel: 'Alle berechtigten Schreibkräfte', defaultVersion: 0, send });
        const rec = recorder(async () => ({ dictation_id: 'report', recording_type: 'bericht' }));
        const { c } = make({ recorder: rec, options: {
            client, draftMetadata: true, inlineReview: true, isPhone: () => true, preflightOnMount: true,
            fetchPreflight: async () => ({ ok: true, json: async () => ({
                routable: true, pool_route: { names: ['Sekretariat Bern'], version: 0 },
            }) }),
        } });
        try {
            await c.checkRouting();
            await toReview(c);
            expect(c.model()).toMatchObject({ phase: 'submitted', destinationName: shown });
        } finally {
            await c.dispose();
        }
    });

    // Q-PHONE-FALLBACK (owner 2026-11-30): no stored default, the phone sends to the author-pool route.
    it('sends a phone report without a stored default to the pool route shown at the start', async () => {
        const send = vi.fn(() => ({ outcome: 'ok', data: {
            dictation_id: 'report', status: 'zu_schreiben', routing_target: { label: 'Alle berechtigten Schreibkräfte' },
        } }));
        const client = reportClient({ defaultLabel: 'Alle berechtigten Schreibkräfte', defaultVersion: 0, send });
        const rec = recorder(async () => ({ dictation_id: 'report', recording_type: 'bericht' }));
        const { c } = make({ recorder: rec, options: {
            client, draftMetadata: true, inlineReview: true, isPhone: () => true, preflightOnMount: true,
            fetchPreflight: async () => ({ ok: true, json: async () => ({
                routable: true, staff_service_names: ['Sekretariat Bern'],
                pool_route: { names: ['Sekretariat Bern'], version: 0 },
            }) }),
        } });
        try {
            await c.checkRouting();
            expect(c.model().mobileDestination).toBe('Geht nach dem Speichern automatisch an: Sekretariat Bern');
            await toReview(c);
            expect(c.model()).toMatchObject({ saveConfirmed: true, phase: 'submitted',
                savedRouting: 'Beim Sekretariat eingegangen', mobileStatus: 'Ans Sekretariat gesendet' });
            expect(send).toHaveBeenCalledOnce();
            expect(send.mock.calls[0][0].body).toMatchObject({ expected_version: 0 });
            expect(send.mock.calls[0][0].body.override).toBeUndefined();
        } finally {
            await c.dispose();
        }
    });

    it('keeps a phone report as a draft when a default was stored after the pool route was shown', async () => {
        const client = reportClient({ defaultLabel: 'Sekretariat Nord', defaultVersion: 1 });
        const rec = recorder(async () => ({ dictation_id: 'report', recording_type: 'bericht' }));
        const { c } = make({ recorder: rec, options: {
            client, draftMetadata: true, inlineReview: true, isPhone: () => true, preflightOnMount: true,
            fetchPreflight: async () => ({ ok: true, json: async () => ({
                routable: true, pool_route: { names: ['Sekretariat Bern'], version: 0 },
            }) }),
        } });
        try {
            await c.checkRouting();
            await toReview(c);
            expect(c.model()).toMatchObject({ saveConfirmed: true,
                savedRouting: 'Noch nicht gesendet: Das Sekretariat hat sich seit dem Aufnahmestart geändert.' });
            expect(client.request.mock.calls.some(([path]) => path.endsWith('/send'))).toBe(false);
        } finally {
            await c.dispose();
        }
    });

    it('keeps the no-route draft hint on the phone until the author taps for another recording', async () => {
        vi.useFakeTimers();
        const client = reportClient({ defaultLabel: null, defaultVersion: 0 });
        const rec = recorder(async () => ({ dictation_id: 'report', recording_type: 'bericht' }));
        const { c } = make({ recorder: rec, options: {
            client, draftMetadata: true, inlineReview: true, isPhone: () => true, preflightOnMount: true,
            fetchPreflight: async () => ({ ok: true, json: async () => ({ routable: false, can_save_report: true }) }),
        } });
        try {
            await c.checkRouting();
            expect(c.model().mobileDestination)
                .toBe('Kein Sekretariat hinterlegt – wird nur als Entwurf gespeichert. Nichts wird gesendet.');
            await toReview(c);
            const held = { saveConfirmed: true, canStartAnother: true,
                mobileStatus: 'Noch nicht gesendet: kein Sekretariat hinterlegt.' };
            expect(c.model()).toMatchObject(held);
            await vi.advanceTimersByTimeAsync(30_000);
            expect(c.model()).toMatchObject(held);
            expect(client.request.mock.calls.some(([path]) => path.endsWith('/send'))).toBe(false);
            expect(c.another()).not.toMatchObject({ ok: false });
            expect(c.model()).toMatchObject({ saveConfirmed: false, mobileStatus: '' });
        } finally {
            await c.dispose();
        }
    });

    it('keeps the verified take when the server refuses to send a phone report', async () => {
        const client = reportClient({ send: () => ({ outcome: 'conflict', code: 'NO_STAFF_POOL' }) });
        const rec = recorder(async () => ({ dictation_id: 'report', recording_type: 'bericht' }));
        const { c, onOpen } = make({ recorder: rec, options: {
            client, draftMetadata: true, inlineReview: true, isPhone: () => true,
        } });
        await toReview(c);
        expect(c.model()).toMatchObject({ saveConfirmed: true, mobileStatus: 'Noch nicht gesendet: kein Sekretariat hinterlegt.' });
        expect(c.openCreated()).toBe(false);
        expect(onOpen).not.toHaveBeenCalled();
        expect(rec.uploadRecordedAudio).toHaveBeenCalledOnce();
        await c.dispose();
    });

    it('keeps «Noch nicht gesendet» on the phone until the author taps (owner Q-UX-PANEL B3)', async () => {
        vi.useFakeTimers();
        const client = reportClient({ defaultLabel: null, defaultVersion: 1 });
        const rec = recorder(async () => ({ dictation_id: 'report', recording_type: 'bericht' }));
        const { c } = make({ recorder: rec, options: {
            client, draftMetadata: true, inlineReview: true, isPhone: () => true,
        } });
        try {
            await toReview(c);
            await vi.advanceTimersByTimeAsync(10000);
            expect(c.model()).toMatchObject({ saveConfirmed: true, canStartAnother: true,
                mobileStatus: 'Noch nicht gesendet: kein Sekretariat hinterlegt.' });
            expect(rec.startRecording).toHaveBeenCalledOnce();
        } finally {
            await c.dispose();
        }
    });

    // C8-M38 / owner Q-PC-AUTOSEND: on the PC a Bericht is announced before recording and sent after «Aufnahme beenden».
    it('sends a desktop report automatically after stop and keeps the result until the author taps', async () => {
        vi.useFakeTimers();
        const client = reportClient();
        const rec = recorder(async () => ({ dictation_id: 'report', recording_type: 'bericht' }));
        const { c, onOpen } = make({ recorder: rec, options: {
            client, draftMetadata: true, inlineReview: true, isPhone: () => false, oneButton: true, preflightOnMount: true,
            fetchPreflight: async () => ({ ok: true, json: async () => ({
                routable: true, default_secretariat: { names: ['Sekretariat Bern'], version: 1 },
            }) }),
        } });
        try {
            await c.checkRouting();
            expect(c.model().mobileDestination).toBe('Geht nach dem Speichern automatisch an: Sekretariat Bern');
            await toReview(c);
            const sent = { saveConfirmed: true, mobileCompletion: true, phase: 'submitted', canStartAnother: true,
                savedRouting: 'Beim Sekretariat eingegangen', mobileStatus: 'Ans Sekretariat gesendet' };
            expect(c.model()).toMatchObject(sent);
            expect(client.request.mock.calls.filter(([path]) => path.endsWith('/send'))).toHaveLength(1);
            await vi.advanceTimersByTimeAsync(30_000);
            expect(c.model()).toMatchObject(sent);
            expect(onOpen).not.toHaveBeenCalled();
            expect(c.another()).not.toMatchObject({ ok: false });
            expect(c.model()).toMatchObject({ saveConfirmed: false, created: null });
        } finally {
            await c.dispose();
        }
    });

    it('keeps the sent phone report on screen instead of returning after a few seconds (Q-SUMMARY)', async () => {
        vi.useFakeTimers();
        const client = reportClient();
        const rec = recorder(async () => ({ dictation_id: 'report', recording_type: 'bericht' }));
        const { c } = make({ recorder: rec, options: {
            client, draftMetadata: true, inlineReview: true, isPhone: () => true, oneButton: true, preflightOnMount: true,
            fetchPreflight: async () => ({ ok: true, json: async () => ({
                routable: true, default_secretariat: { names: ['Sekretariat Bern'], version: 1 },
            }) }),
        } });
        try {
            await c.checkRouting();
            await toReview(c);
            await vi.advanceTimersByTimeAsync(60_000);
            expect(c.model()).toMatchObject({ saveConfirmed: true, phase: 'submitted', mobileStatus: 'Ans Sekretariat gesendet' });
            expect(rec.startRecording).toHaveBeenCalledOnce();
        } finally {
            await c.dispose();
        }
    });

    it('lists the routed Sekretariat with «Ton und Text» because the pool rule lets it play the audio (Q-F3)', async () => {
        const client = reportClient();
        const { c } = make({ options: { client, draftId: 'report', draftMetadata: true, inlineReview: true, reportEditor: true } });
        try {
            await c.loadDraft();
            await c.prepareSubmit();
            expect(c.model().targetAudience).toEqual(serviceAudience);
            expect(c.fullAccess(serviceAudience[0])).toBe(true);
            expect(c.fullAccess({ name: 'Andere', teams: ['Sekretariat Nord'], audio: false, text: true })).toBe(false);
            expect(source()).toContain("c.fullAccess(entry) ? 'Ton und Text' : entry.audio ? 'Nur Ton' : 'Nur Text'");
        } finally {
            await c.dispose();
        }
    });

    it('shows the destination, the summary and «Weitere Aufnahme vorbereiten» on the PC too', () => {
        expect(source()).not.toContain('Ans Sekretariat senden Sie am Schreibplatz.');
        expect(source()).not.toContain("'Versand am Schreibplatz'");
        expect(source()).toContain('<SavedSummary v-if="client && m.created && (recorderOnly || !m.privateTake)"');
        expect(source()).toContain('<div v-if="recorderOnly || !m.privateTake" class="recorder-complete-actions">');
    });

    it('labels the send button the same before and after the target loads (owner Q-UX-PANEL B9)', () => {
        expect(source()).toContain('@click="sendReviewed">Ans Sekretariat senden</button>');
        expect(source()).not.toContain("'An ' + m.targetTeam + ' senden'");
    });

    it.each([
        ['SUCCEEDED', 'Text erstellt'],
        ['FAILED', 'Text konnte nicht erstellt werden · Aufnahme gespeichert'],
    ])('uses the server processing result %s for a saved private take', async (processing, savedText) => {
        vi.useFakeTimers();
        const detail = (status) => ({ outcome: 'ok', data: {
            dictation_id: 'private', status_axes: { processing: status },
        } });
        const request = vi.fn().mockResolvedValueOnce(detail('RUNNING')).mockResolvedValueOnce(detail(processing));
        const rec = recorder(async () => ({ dictation_id: 'private', recording_type: 'notiz', use_speech_recognition: true }));
        const { c } = make({ recorder: rec, options: { client: { request }, inlineReview: true, isPhone: () => true } });
        c.selectRecordingType('notiz');
        c.setSpeechRecognition(true);
        await toReview(c, 'notiz');
        expect(c.model()).toMatchObject({ saveConfirmed: true, savedText: 'Text wird erstellt …', textPending: true });
        await vi.advanceTimersByTimeAsync(1000);
        expect(c.model()).toMatchObject({ saveConfirmed: true, savedText, textPending: false });
        expect(request.mock.calls.map(([path]) => path)).toEqual(Array(2).fill('/dictations/private/detail'));
        await c.dispose();
    });

    it('does not open an editor or confirm save using a legacy recording ID alone', async () => {
        const { c, onOpen } = make({ options: { inlineReview: true } });
        await toReview(c);
        expect(c.model()).toMatchObject({ saveConfirmed: false, phase: 'failed' });
        expect(c.openCreated()).toBe(false);
        expect(onOpen).not.toHaveBeenCalled();
    });
});

const source = () => readFileSync(new URL('../../../static/js/clinic/compose-recording.js', import.meta.url), 'utf8')
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .replace(/^\s*\/\/.*$/gm, '');

afterEach(() => {
    vi.unstubAllGlobals();
    vi.useRealTimers();
});

it('requires one of four templates and saves private recordings without sending them', async () => {
    expect(RECORDING_TYPES.map(type => type.label)).toEqual([
        'Sitzung', 'Patientengespräch', 'Bericht', 'Persönliche Notizen',
    ]);
    expect(RECORDING_TYPES[1].hint).toContain('Einwilligung');
    expect(RECORDING_TYPES[3].hint).toBe('Nur für Sie sichtbar. Bitte keine Patientendaten.');
    const request = vi.fn();
    const fetchPreflight = async () => ({ ok: true, json: async () => ({
        routable: true, staff_service_names: ['Süd'],
    }) });
    for (const kind of ['sitzung', 'patientengespraech', 'notiz']) {
        const privateRecorder = recorder(async () => ({ dictation_id: 'private', recording_type: kind }));
        privateRecorder.canUseLocalFiles = () => true;
        const { c, rec, onOpen } = make({
            recorder: privateRecorder,
            options: { oneButton: true, preflightOnMount: true, fetchPreflight, client: { request } },
        });
        await c.checkRouting();
        expect(c.model().recordingType).toBeNull();
        expect((await c.start()).code).toBe('recording_type_required');
        expect(rec.startRecording).not.toHaveBeenCalled();
        expect(c.toggleSpeechRecognition().ok).toBe(true);
        await c.checkRouting();
        expect((await c.start(kind)).ok).toBe(true);
        await c.stop();
        // owner 2026-11-30: choosing a type resets recognition to on for every type
        expect(c.model()).toMatchObject({ canOpenLocal: false, canSaveLocal: false,
            useSpeechRecognition: true, canChangeSpeechRecognition: false,
            plannedDestination: '' });
        expect((await c.sendRecording()).ok).toBe(true);
        expect(rec.uploadRecordedAudio).toHaveBeenCalledWith(expect.objectContaining({
            recordingType: kind, useSpeechRecognition: true,
        }));
        expect(c.model()).toMatchObject({ phase: 'sent', canSubmit: false, recordingReceipt: null });
        expect((await c.submit()).ok).toBe(false);
        expect(c.openCreated()).toBe(true);
        expect(onOpen).toHaveBeenCalledWith({ dictationId: 'private', mode: 'author_case', authorUserId: 4 });
        expect(c.another().ok).toBe(true);
        expect(c.model().recordingType).toBeNull();
    }
    expect(request).not.toHaveBeenCalled();
});

it('resets the start choice by type and locks the chosen setting through a paused take', async () => {
    const { c, rec } = make({ recorder: recorder(async () => ({ dictation_id: 'd', recording_type: 'sitzung' })),
        options: { oneButton: true, preflightOnMount: true } });
    expect(c.model()).toMatchObject({ selectedRecordingType: 'bericht', useSpeechRecognition: true });
    c.setSpeechRecognition(false);
    c.selectRecordingType('sitzung');
    // owner 2026-11-30: a type change resets the choice to on for every type
    expect(c.model()).toMatchObject({ selectedRecordingType: 'sitzung', useSpeechRecognition: true });
    c.setSpeechRecognition(false);
    c.selectRecordingType('patientengespraech');
    expect(c.model().useSpeechRecognition).toBe(true);
    c.selectRecordingType('bericht');
    expect(c.model().useSpeechRecognition).toBe(true);
    c.selectRecordingType('sitzung');
    c.setSpeechRecognition(true);
    expect((await c.start('sitzung')).ok).toBe(true);
    expect(c.pause().ok).toBe(true);
    expect(c.model()).toMatchObject({ phase: 'paused', recordingType: 'sitzung', useSpeechRecognition: true });
    expect(c.setSpeechRecognition(false).ok).toBe(false);
    expect(c.selectRecordingType('notiz').ok).toBe(false);
    await c.stop();
    expect((await c.sendRecording()).ok).toBe(true);
    expect(rec.uploadRecordedAudio).toHaveBeenCalledWith(expect.objectContaining({
        recordingType: 'sitzung', useSpeechRecognition: true,
    }));
    expect(c.another().ok).toBe(true);
    expect(c.model()).toMatchObject({ selectedRecordingType: 'bericht', useSpeechRecognition: true });
});

it('keeps the recording type fixed when appending to a saved draft', async () => {
    const { c, rec } = make({
        options: { appendDraftId: 'd-9', oneButton: true, preflightOnMount: true },
    });
    expect(await c.start('notiz')).toMatchObject({ ok: false });
    expect(rec.startRecording).not.toHaveBeenCalled();
    expect((await c.start('bericht')).ok).toBe(true);
});

describe('recording view controller', () => {
    it('locks both save buttons while the microphone is opening', () => {
        const source = readFileSync(new URL('../../../static/js/clinic/compose-recording.js', import.meta.url), 'utf8');
        expect(source).toContain('data-testid="rec-send" :disabled="!m.authorized || m.starting"');
        expect(source).toContain('data-testid="rec-save-draft" :disabled="m.starting"');
    });

    it('saves a recovered report as a report without starting capture again', async () => {
        const rec = recorder(async () => ({ dictation_id: 'recovered' }));
        rec.restoreRecoveredFile = vi.fn();
        const fetchPreflight = async () => ({ ok: true, json: async () => ({ routable: true }) });
        const { c } = make({ recorder: rec, options: { oneButton: true, fetchPreflight } });
        await c.checkRouting();
        const take = { title: 'Synthetischer Entwurf', file: audio(), useSpeechRecognition: false };
        expect(c.restoreTake(take)).toEqual({ ok: true });
        expect(rec.restoreRecoveredFile).toHaveBeenCalledWith(take);
        expect(c.model()).toMatchObject({ phase: 'review', recordingType: 'bericht' });
        expect((await c.saveRecording()).ok).toBe(true);
        expect(rec.uploadRecordedAudio).toHaveBeenCalledWith(expect.objectContaining({ useSpeechRecognition: false }));
        expect(rec.startRecording).not.toHaveBeenCalled();
    });

    it('requires an explicit recording type and clears it after cancelling', async () => {
        const { c, rec } = make({ options: { oneButton: true, preflightOnMount: true } });
        c.setTitle('Bericht');
        expect(c.model()).toMatchObject({ recordingType: null, isPrivate: false, starting: false });
        expect((await c.start()).ok).toBe(false);
        expect((await c.start('unknown')).ok).toBe(false);
        expect(rec.startRecording).not.toHaveBeenCalled();
        expect((await c.start('sitzung')).ok).toBe(true);
        expect(c.model()).toMatchObject({ recordingType: 'sitzung', isPrivate: true });
        expect((await c.cancel()).ok).toBe(true);
        expect(c.model()).toMatchObject({ recordingType: null, isPrivate: false, starting: false });
    });

    it.each(recordingTypes)('transfers the chosen %s type and submits only Bericht', async (type) => {
        vi.useFakeTimers();
        const rec = recorder(async () => ({ dictation_id: 'd-7', recording_type: type }));
        const request = vi.fn()
            .mockResolvedValueOnce({ outcome: 'ok', data: { dictation_id: 'd-7', etag: 'draft', default_version: 0, default_label: 'Schreibdienst Süd', options: [] } })
            .mockResolvedValueOnce({ outcome: 'ok', data: { dictation_id: 'd-7', status: 'zu_schreiben', routing_target: { label: 'Schreibdienst Süd' } } });
        const fetchPreflight = async () => ({ ok: true, json: async () => ({
            routable: true, staff_service_names: ['Süd'],
        }) });
        const { c } = make({ recorder: rec, options: { client: { request }, fetchPreflight, oneButton: true } });
        const isPrivate = type !== 'bericht';
        await c.checkRouting();
        await toReview(c, type);
        expect(c.model()).toMatchObject({ phase: 'review', recordingType: type, isPrivate, privateSaved: false,
            recordActionLabel: isPrivate ? 'Aufnahme speichern' : 'Entwurf sichern',
            plannedDestination: '', localVisibility: TEXT.localVisibility, submittedVisibility: '' });
        expect((await c.submit()).ok).toBe(false);
        expect((await c.sendRecording()).ok).toBe(true);
        expect(rec.startRecording).toHaveBeenCalledOnce();
        expect(rec.uploadRecordedAudio.mock.calls).toEqual([[{ title: 'Bericht', recordingType: type,
            useSpeechRecognition: true, clientUploadId: expect.any(String) }]]); // owner 2026-11-30: on for every type
        if (isPrivate) {
            expect(c.model()).toMatchObject({ canSubmit: false, privateSaved: true, plannedDestination: '', localVisibility: '', submittedVisibility: '' });
            expect((await c.submit()).ok).toBe(false);
            await vi.runAllTimersAsync();
            expect(request).not.toHaveBeenCalled();
        } else {
            expect(request).not.toHaveBeenCalled();
            expect((await c.prepareSubmit()).ok).toBe(true);
            expect((await c.submit()).ok).toBe(true);
            expect(c.model().phase).toBe('submitted');
            expect(request).toHaveBeenCalledWith('/dictations/d-7/send', expect.objectContaining({ method: 'POST' }));
        }
        expect(c.another().ok).toBe(true);
        expect(c.model()).toMatchObject({ recordingType: null, isPrivate: false, privateSaved: false });
    });

    it.each([
        ['legacy', { id: 7 }],
        ['wrong-type', { dictation_id: 'd-7', recording_type: 'bericht' }],
    ])('does not claim privacy from a %s receipt', async (_kind, receipt) => {
        const rec = recorder(async () => receipt);
        const request = vi.fn();
        const { c } = make({ recorder: rec, options: { client: { request } } });
        await toReview(c, 'notiz');
        expect((await c.sendRecording()).code).toBe('no_receipt');
        expect(c.model()).toMatchObject({ phase: 'failed', privateSaved: false, canSubmit: false, created: null });
        expect(c.openCreated()).toBe(false);
        expect((await c.submit()).ok).toBe(false);
        rec.uploadRecordedAudio.mockResolvedValueOnce({ dictation_id: 'd-7', recording_type: 'notiz' });
        expect((await c.sendRecording()).ok).toBe(true);
        expect(c.model().privateSaved).toBe(true);
        expect(request).not.toHaveBeenCalled();
    });

    it('retries only an explicitly sent take, once automatically, then offers one manual retry', async () => {
        vi.useFakeTimers();
        const takeId = '05d0e36d-64bb-41ec-bfd3-52c278e75ca5';
        const rec = recorder(async () => ({ dictation_id: 'd-7', take_id: takeId }));
        const client = { request: vi.fn()
            .mockResolvedValueOnce({ outcome: 'ok', data: { dictation_id: 'd-7', etag: 'draft', default_version: 0, default_label: 'Schreibdienst Süd', options: [] } })
            .mockResolvedValueOnce({ outcome: 'network' })
            .mockResolvedValueOnce({ outcome: 'UNKNOWN' })
            .mockResolvedValueOnce({ outcome: 'ok', data: { dictation_id: 'd-7', status: 'zu_schreiben', routing_target: { label: 'Schreibdienst Süd' } } }) };
        const fetchPreflight = async () => ({ ok: true, json: async () => ({
            routable: true, staff_service_names: ['Süd'],
        }) });
        const { c } = make({ recorder: rec, options: { client, fetchPreflight, oneButton: true } });
        await c.checkRouting();
        await toReview(c);
        await vi.runAllTimersAsync();
        expect(client.request).not.toHaveBeenCalled();
        expect(rec.uploadRecordedAudio).not.toHaveBeenCalled();

        expect((await c.sendRecording()).ok).toBe(true);
        expect((await c.prepareSubmit()).ok).toBe(true);
        expect((await c.submit()).ok).toBe(false);
        expect(c.model().message).toBe('Sie müssen nichts tun – es wird automatisch erneut gesendet.');
        expect((await c.sendRecording()).ok).toBe(false);
        await vi.runAllTimersAsync();
        expect(c.model()).toMatchObject({ phase: 'sent', canSubmit: true,
            message: 'Aufnahme gespeichert. Einreichung nicht bestätigt.', plannedDestination: 'Vorgesehen: Süd' });
        expect(await c.submit()).toEqual({ ok: true });
        expect(rec.uploadRecordedAudio).toHaveBeenCalledOnce();
        expect(client.request.mock.calls.slice(1)).toEqual(Array(3).fill([
            '/dictations/d-7/send',
            { method: 'POST', body: { expected_version: 0, take_id: takeId }, idempotencyKey: takeId, ifMatch: 'draft', timeoutMs: 20_000 },
        ]));
    });

    it('cancels a pending automatic retry when the view is left', async () => {
        vi.useFakeTimers();
        const rec = recorder(async () => ({ dictation_id: 'd-7', take_id: 'test-take' }));
        const client = { request: vi.fn()
            .mockResolvedValueOnce({ outcome: 'ok', data: { dictation_id: 'd-7', etag: 'draft', default_version: 0, default_label: 'Schreibdienst Süd', options: [] } })
            .mockResolvedValueOnce({ outcome: 'network' }) };
        const fetchPreflight = async () => ({ ok: true, json: async () => ({ routable: true }) });
        const { c } = make({ recorder: rec, options: { client, fetchPreflight, oneButton: true } });
        await c.checkRouting();
        await toReview(c);
        expect((await c.sendRecording()).ok).toBe(true);
        expect((await c.prepareSubmit()).ok).toBe(true);
        expect((await c.submit()).ok).toBe(false);
        expect(c.model().phase).toBe('retryPending');
        await c.dispose();
        await vi.runAllTimersAsync();
        expect(client.request).toHaveBeenCalledTimes(2);
    });

    it.each(['network', 'throw'])('offers a manual retry when loading the saved take fails (%s)', async (failure) => {
        vi.useFakeTimers();
        const takeId = '05d0e36d-64bb-41ec-bfd3-52c278e75ca5';
        const rec = recorder(async () => ({ dictation_id: 'd-7', take_id: takeId }));
        const request = vi.fn();
        if (failure === 'throw') request.mockRejectedValueOnce(new TypeError('offline'));
        else request.mockResolvedValueOnce({ outcome: 'network', message: 'Verbindung unterbrochen.' });
        request.mockResolvedValueOnce({ outcome: 'ok', data: {
            dictation_id: 'd-7', etag: 'draft', default_version: 0, default_label: 'Schreibdienst Süd', options: [],
        } }).mockResolvedValueOnce({ outcome: 'ok', data: {
            dictation_id: 'd-7', status: 'zu_schreiben', routing_target: { label: 'Schreibdienst Süd' },
        } });
        const fetchPreflight = async () => ({ ok: true, json: async () => ({
            routable: true, staff_service_names: ['Süd'],
        }) });
        const { c } = make({ recorder: rec, options: { client: { request }, fetchPreflight, oneButton: true } });
        await c.checkRouting();
        await toReview(c);

        expect((await c.sendRecording()).ok).toBe(true);
        expect((await c.prepareSubmit()).ok).toBe(false);
        expect(c.model()).toMatchObject({ canSubmit: true, sendPreview: null });
        expect(c.model().message).not.toBe('');
        await vi.runAllTimersAsync();
        expect(request).toHaveBeenCalledTimes(1);

        expect((await c.prepareSubmit()).ok).toBe(true);
        expect(await c.submit()).toEqual({ ok: true });
        expect(rec.uploadRecordedAudio).toHaveBeenCalledOnce();
        expect(request).toHaveBeenLastCalledWith('/dictations/d-7/send', {
            method: 'POST', body: { expected_version: 0, take_id: takeId }, idempotencyKey: takeId, ifMatch: 'draft', timeoutMs: 20_000,
        });
    });

    it('reports the saved recording separately from the confirmed destination and visibility', async () => {
        const saved = { dictation_id: 'd-7', title: 'Diktat 27.11.2026 09:05', audio_duration: 65.8 };
        const audience = [{ name: 'Mira Schreib', teams: ['Nord'], audio: false, text: true }];
        const rec = recorder(async () => saved);
        rec.uploadRecordedAudio.mockRejectedValueOnce(new Error('offline'));
        const client = { request: vi.fn()
            .mockResolvedValueOnce({ outcome: 'ok', data: { dictation_id: 'd-7', etag: 'draft', default_version: 0, default_label: 'Schreibdienst Süd', options: [] } })
            .mockResolvedValueOnce({ outcome: 'conflict', code: 'NO_STAFF_POOL' })
            .mockResolvedValueOnce({ outcome: 'ok', data: { dictation_id: 'd-7', etag: 'draft', default_version: 0, default_label: 'Schreibdienst Süd', options: [] } })
            .mockResolvedValueOnce({ outcome: 'ok', data: {
                dictation_id: 'd-7', status: 'zu_schreiben', staff_service_names: ['Nord'],
                routing_target: { label: 'Schreibdienst Nord' }, audience,
            } }) };
        const fetchPreflight = async () => ({ ok: true, json: async () => ({
            routable: true, staff_service_names: ['Süd'],
        }) });
        const { c } = make({ recorder: rec, options: { client, fetchPreflight, oneButton: true } });
        await c.checkRouting();
        expect(c.model()).toMatchObject({ localVisibility: '', submittedVisibility: '' });
        c.setTitle('Bericht');
        await c.start('bericht');
        expect(c.model()).toMatchObject({ phase: 'recording', localVisibility: '', submittedVisibility: '' });
        c.pause();
        c.resume();
        await c.stop();
        expect(c.model().plannedDestination).toBe('');
        expect(c.model().recordingReceipt).toBeNull();
        expect(c.model()).toMatchObject({
            localVisibility: 'Noch nicht gesendet. Die Aufnahme ist nur auf diesem Gerät.',
            submittedVisibility: '',
        });

        const sending = c.sendRecording();
        expect(c.model()).toMatchObject({ phase: 'sending', localVisibility: '', submittedVisibility: '' });
        expect(await sending).toEqual({ ok: false, code: 'no_receipt' });
        expect(c.model().recordingReceipt).toBeNull();
        expect(client.request).not.toHaveBeenCalled();
        expect(c.model()).toMatchObject({ phase: 'failed', localVisibility: '', submittedVisibility: '' });

        expect((await c.sendRecording()).ok).toBe(true);
        expect((await c.prepareSubmit()).ok).toBe(true);
        expect(c.model().sendPreview.default_label).toBe('Schreibdienst Süd');
        expect(await c.submit()).toEqual({ ok: false, code: 'NO_STAFF_POOL' });
        expect(c.model().recordingReceipt).toEqual({ title: saved.title, duration: '01:05', availableServices: '' });
        expect(c.model()).toMatchObject({
            localVisibility: '', submittedVisibility: '', showStatusBySend: true, plannedDestination: '',
        });

        expect((await c.prepareSubmit()).ok).toBe(true);
        const retry = c.submit();
        expect(c.model()).toMatchObject({ phase: 'submitting', localVisibility: '', submittedVisibility: '' });
        expect(await retry).toEqual({ ok: true });
        expect(c.model().recordingReceipt).toEqual({
            title: saved.title, duration: '01:05', availableServices: 'Für diesen Bericht verfügbar: Nord',
        });
        expect(c.model()).toMatchObject({ showStatusBySend: false, plannedDestination: '' });
        expect(c.model()).toMatchObject({
            localVisibility: '', submittedVisibility: TEXT.submittedVisibility, audience, confirmedTarget: 'Schreibdienst Nord',
        });
        expect(RECORDING_TEMPLATE).not.toContain('angekommen');
        expect(rec.uploadRecordedAudio).toHaveBeenCalledTimes(2);
        c.another();
        expect(c.model().recordingReceipt).toBeNull();
        expect(c.model()).toMatchObject({ localVisibility: '', submittedVisibility: '', audience: null });
    });

    it('does not claim confirmed visibility when sending returns NOT_DRAFT', async () => {
        const rec = recorder(async () => ({ dictation_id: 'd-7' }));
        const client = { request: vi.fn()
            .mockResolvedValueOnce({ outcome: 'ok', data: { dictation_id: 'd-7', etag: 'draft', default_version: 0, default_label: 'Schreibdienst Süd', options: [] } })
            .mockResolvedValueOnce({ outcome: 'conflict', code: 'NOT_DRAFT' }) };
        const fetchPreflight = async () => ({ ok: true, json: async () => ({ routable: true }) });
        const { c } = make({ recorder: rec, options: { client, fetchPreflight, oneButton: true } });
        await c.checkRouting();
        await toReview(c);
        expect((await c.sendRecording()).ok).toBe(true);
        expect((await c.prepareSubmit()).ok).toBe(true);
        expect(await c.submit()).toEqual({ ok: false, code: 'NOT_DRAFT' });
        expect(c.model()).toMatchObject({ phase: 'notDraft', localVisibility: '', submittedVisibility: '' });
    });

    it('distinguishes a saved draft from a confirmed submission on Neue Aufnahme', async () => {
        const id = 'draft-7';
        const rec = recorder(async () => ({ dictation_id: id }));
        const request = vi.fn().mockResolvedValueOnce({ outcome: 'ok', data: {
            dictation_id: id, etag: 'version', draft_metadata: { title: 'Bericht' }, allowed_actions: ['send'],
        } }).mockResolvedValueOnce({ outcome: 'ok', data: { acceptance_required: false } })
            .mockResolvedValueOnce({ outcome: 'ok', data: {
                dictation_id: id, etag: 'version', default_version: 0, default_label: 'Schreibdienst Süd', options: [],
            } }).mockResolvedValueOnce({ outcome: 'ok', data: {
                dictation_id: id, status: 'zu_schreiben', routing_target: { label: 'Schreibdienst Süd' },
            } });
        const fetchPreflight = async () => ({ ok: true, json: async () => ({
            routable: true, staff_service_names: ['Süd'],
        }) });
        const { c } = make({ recorder: rec, options: { client: { request }, fetchPreflight, draftMetadata: true, oneButton: true } });
        await c.checkRouting();
        await toReview(c, 'bericht');
        expect(c.model()).toMatchObject({
            recordActionLabel: 'Entwurf sichern', canSaveRecording: false,
            plannedDestination: '',
            localVisibility: TEXT.localVisibility, submittedVisibility: '',
        });

        expect(await c.sendRecording()).toEqual({ ok: true, receipt: { dictation_id: id } });
        expect(c.model()).toMatchObject({
            phase: 'sent', localVisibility: '', submittedVisibility: '',
            draftVisibility: 'Entwurf gespeichert. Noch nicht eingereicht.', audience: null,
            plannedDestination: 'Für diesen Bericht verfügbar: Süd',
        });
        expect(request.mock.calls.map(([path]) => path)).toEqual([
            '/dictations/draft-7/detail', '/dictations/draft-7/acceptance-policy',
        ]);

        expect((await c.submit()).ok).toBe(false);
        expect((await c.prepareSubmit()).ok).toBe(true);
        expect(await c.submit()).toEqual({ ok: true });
        expect(request.mock.calls.map(([path]) => path)).toEqual([
            '/dictations/draft-7/detail', '/dictations/draft-7/acceptance-policy',
            '/dictations/draft-7/send-preview', '/dictations/draft-7/send',
        ]);
        expect(c.model()).toMatchObject({ phase: 'submitted', localVisibility: '', submittedVisibility: '',
            draftVisibility: '', audience: null });
        expect(RECORDING_TEMPLATE).toContain('c.text.audienceUnknown');
    });

    it.each(['ok', 'conflict', 'permission'])('saves the default separately from sending (%s)', async (outcome) => {
        const north = { name: 'Mira', teams: ['Nord'], audio: false, text: true };
        const target = { mode: 'staff_pool', target_ids: ['team-north'], label: 'Nord', audience: [north] };
        const id = 'draft-7';
        const preview = { dictation_id: id, etag: 'version', default_version: 1, default_label: 'Süd', options: [target] };
        let finishSave;
        const saved = new Promise(resolve => { finishSave = resolve; });
        const request = vi.fn().mockResolvedValueOnce({ outcome: 'ok', data: preview })
            .mockReturnValueOnce(saved)
            .mockResolvedValueOnce({ outcome: 'ok', data: { ...preview, default_version: 2,
                default_label: outcome === 'ok' ? 'Nord' : 'West', options: [] } });
        const rec = recorder();
        const { c, uploadFile } = make({ recorder: rec, options: { draftId: id, client: { request } } });
        expect((await c.prepareSubmit()).ok).toBe(true);
        expect(c.model()).toMatchObject({ audience: null, canSaveDefault: false });
        c.selectTarget(0);
        expect(c.model()).toMatchObject({ audience: [north], canSaveDefault: true });
        c.selectTarget(-1);
        expect(c.model().audience).toBeNull();
        c.selectTarget(0);
        const saving = c.saveRecipientDefault();
        expect(c.model().canConfirm).toBe(false);
        expect(await c.submit()).toEqual({ ok: false, code: 'invalid_phase' });
        finishSave({ outcome, data: outcome === 'ok' ? { version: 2, mode: target.mode, target_ids: target.target_ids } : null });
        expect((await saving).ok).toBe(outcome === 'ok');
        expect(request.mock.calls).toEqual([
            ['/dictations/draft-7/send-preview'],
            ['/preferences/recipient-default', { method: 'PUT', body: { mode: 'staff_pool', target_ids: ['team-north'], expected_version: 1 } }],
            ['/dictations/draft-7/send-preview'],
        ]);
        expect(c.model()).toMatchObject({ audience: null, selectedTarget: -1, sendPreview: { default_version: 2 } });
        expect(c.model().defaultNotice).toContain(outcome === 'ok' ? 'gespeichert' : 'nicht');
        expect(uploadFile).not.toHaveBeenCalled();
        expect(rec.uploadRecordedAudio).not.toHaveBeenCalled();
    });

    it('clears the saved-default notice when the account switches', async () => {
        const target = { mode: 'staff_pool', target_ids: ['team-north'], label: 'Nord', audience: [] };
        const preview = { dictation_id: 'draft-7', etag: 'version', default_version: 1, default_label: 'Süd', options: [target] };
        const request = vi.fn().mockResolvedValueOnce({ outcome: 'ok', data: preview })
            .mockResolvedValueOnce({ outcome: 'ok', data: { version: 2, mode: target.mode, target_ids: target.target_ids } })
            .mockResolvedValueOnce({ outcome: 'ok', data: { ...preview, default_version: 2, default_label: 'Nord' } });
        const { c } = make({ recorder: recorder(), options: { draftId: 'draft-7', client: { request } } });
        expect((await c.prepareSubmit()).ok).toBe(true);
        c.selectTarget(0);
        expect((await c.saveRecipientDefault()).ok).toBe(true);
        expect(c.model().defaultNotice).toContain('gespeichert');
        expect(await c.prepare('discard')).toBe(true);
        expect(c.model()).toMatchObject({ defaultNotice: '', audience: null });
    });

    it('clears a saved report receipt when leaving for the account switch', async () => {
        const rec = recorder(async () => ({ dictation_id: 'd-7', recording_type: 'bericht' }));
        const fetchPreflight = async () => ({ ok: true, json: async () => ({
            routable: true, staff_service_names: ['Süd'],
        }) });
        const { c } = make({ recorder: rec, options: { oneButton: true, fetchPreflight } });
        await c.checkRouting();
        await toReview(c);
        expect((await c.sendRecording()).ok).toBe(true);
        expect(c.model().recordingReceipt).not.toBeNull();
        expect(await c.prepare('leave')).toBe(true);
        expect(c.model()).toMatchObject({ recordingReceipt: null, plannedDestination: '', audience: null });
    });

    it.each(['ok', 'permission'])('restores only confirmed audience data on reload (%s)', async (outcome) => {
        const dictation_id = 'draft-7';
        const result = { audience: [{ name: 'Mira', teams: ['Nord'], audio: false, text: true }],
            routing_target: { label: 'Nord' } };
        const request = vi.fn().mockResolvedValueOnce({ outcome, data: {
            dictation_id, etag: 'v2', status_axes: { workflow: 'zu_schreiben' }, ...result,
        } }).mockResolvedValueOnce({ outcome: 'ok', data: { acceptance_required: false } });
        const { c } = make({ options: { draftId: dictation_id, client: { request } } });
        await c.loadDraft();
        expect(c.model()).toMatchObject(outcome === 'ok'
            ? { phase: 'submitted', confirmedTarget: 'Nord', audience: result.audience }
            : { confirmedTarget: '', audience: null });
    });

    it('requires a user id, a recorder and an upload function', () => {
        expect(() => createRecordingViewController({ currentUser: {}, recorder: recorder(), uploadFile() {} })).toThrow('currentUser.id');
        expect(() => createRecordingViewController({ currentUser: { id: 1 }, uploadFile() {} })).toThrow('recorder');
        expect(() => createRecordingViewController({ currentUser: { id: 1 }, recorder: recorder() })).toThrow('uploadFile');
    });

    it('uses the logged-in user as author without showing author controls', () => {
        const { c } = make();
        const m = c.model();
        expect(m.author).toBe('Dr. Muster');
        expect(m.authorId).toBe('4');
        expect(Object.keys(c)).not.toContain('setAuthor');
        expect(Object.keys(c)).not.toContain('setPool');
        const sendTarget = /<select id="crv-send-target"[^>]*>[\s\S]*?<\/select>/;
        const draftForm = RECORDING_TEMPLATE.match(/<form\b[^>]*data-testid="draft-metadata"[^>]*>[\s\S]*?<\/form>/)?.[0] || '';
        const recordingControls = RECORDING_TEMPLATE.replace(draftForm, '').replace(sendTarget, '');
        expect(Array.from(recordingControls.matchAll(/<select id="([^"]+)"/g), ([, id]) => id)).toEqual([
            'crv-output', 'crv-microphone', 'crv-capture-format', 'crv-active-microphone',
        ]);
        expect(recordingControls).not.toMatch(/author-picker|pool/i);
        expect(draftForm.match(/<select\b[^>]*>/gi) || []).toEqual(draftForm ? [
            expect.stringContaining(':value="m.draft.fields.priority"'),
        ] : []);
        expect(RECORDING_TEMPLATE).not.toMatch(/author-picker|pool/i);
        expect(RECORDING_TEMPLATE).not.toContain('c.text.author');
        expect(TEXT.author).toBe('Diktiert von');
    });

    it('moves through prepare, record, pause, review, upload', async () => {
        const { c, rec } = make();
        expect(c.model().phase).toBe('title');
        expect(c.model().message).toBe('Ein Titel ist erforderlich.');
        c.setTitle('Bericht');
        expect(c.model().phase).toBe('ready');
        await c.start('bericht');
        expect(c.model().phase).toBe('recording');
        expect(c.model().titleLocked).toBe(true);
        c.pause();
        expect(c.model().phase).toBe('paused');
        c.resume();
        expect(c.model().phase).toBe('recording');
        await c.stop();
        expect(c.model().phase).toBe('review');
        expect(c.model().controls.find((b) => b.id === 'send').disabled).toBe(false);
        const out = await c.send();
        expect(out.ok).toBe(true);
        expect(rec.uploadRecordedAudio).toHaveBeenCalledWith({ title: 'Bericht', recordingType: 'bericht' });
        expect(c.model().phase).toBe('sent');
        expect(c.model().created).toEqual({ dictationId: 'rec-1' });
        expect(c.model().message).toBe(TEXT.sent);
    });

    it('keeps the title editable after stop, blocks empty titles on start/send, and uploads the edited title', async () => {
        let release;
        const rec = recorder(() => new Promise((resolve) => { release = resolve; }));
        const { c } = make({ recorder: rec });

        // Empty or whitespace-only title cannot start recording.
        expect(c.model().titleLocked).toBe(false);
        expect(c.model().controls.find((b) => b.id === 'start').disabled).toBe(true);
        c.setTitle('   ');
        expect(c.model().phase).toBe('title');
        expect((await c.start('bericht')).code).toBe('invalid_phase');
        expect(rec.startRecording).not.toHaveBeenCalled();

        // Start with initial title; locked during recording and pause.
        c.setTitle('Erster Titel');
        await c.start('bericht');
        expect(c.model().titleLocked).toBe(true);
        expect(c.setTitle('Zwischentitel').code).toBe('invalid_phase');
        c.pause();
        expect(c.model().titleLocked).toBe(true);
        expect(c.setTitle('Zwischentitel').code).toBe('invalid_phase');

        // Stop unlocks the title in review; clearing blocks send until a new title is entered.
        await c.stop();
        expect(c.model().phase).toBe('review');
        expect(c.model().titleLocked).toBe(false);
        expect(c.setTitle('').ok).toBe(true);
        expect(c.model().phase).toBe('review');
        expect(c.model().controls.find((b) => b.id === 'send').disabled).toBe(true);
        expect(c.model().message).toBe('Ein Titel ist erforderlich.');
        expect((await c.send()).code).toBe('missing_title');
        expect(rec.uploadRecordedAudio).not.toHaveBeenCalled();

        // Editing the title in review enables send and sends the trimmed new title.
        expect(c.setTitle('  Geänderter Titel  ').ok).toBe(true);
        expect(c.model().controls.find((b) => b.id === 'send').disabled).toBe(false);
        const pending = c.send();
        expect(c.model().phase).toBe('sending');
        expect(c.model().titleLocked).toBe(true);
        expect(c.setTitle('Zu spät').code).toBe('invalid_phase');
        release({ dictation_id: 'd-42' });
        expect((await pending).ok).toBe(true);
        expect(rec.uploadRecordedAudio).toHaveBeenCalledWith({ title: 'Geänderter Titel', recordingType: 'bericht' });
        expect(c.model().phase).toBe('sent');
        expect(c.model().titleLocked).toBe(true);
        expect(c.setTitle('Nach Speichern').code).toBe('invalid_phase');
    });

    it('keeps the title editable after an upload failure so the edited title is sent on retry', async () => {
        let calls = 0;
        const rec = recorder(async () => {
            calls += 1;
            if (calls === 1) throw new Error('offline');
            return { dictation_id: 'd-7' };
        });
        const { c } = make({ recorder: rec });
        await toReview(c);
        expect((await c.send()).code).toBe('no_receipt');
        expect(c.model().phase).toBe('failed');
        expect(c.model().titleLocked).toBe(false);
        expect(c.setTitle('Korrigierter Titel').ok).toBe(true);
        expect((await c.send()).ok).toBe(true);
        expect(rec.uploadRecordedAudio).toHaveBeenNthCalledWith(1, { title: 'Bericht', recordingType: 'bericht' });
        expect(rec.uploadRecordedAudio).toHaveBeenNthCalledWith(2, { title: 'Korrigierter Titel', recordingType: 'bericht' });
    });

    it('refuses invalid transitions and a second start', async () => {
        const { c, rec } = make();
        expect((await c.start('bericht')).code).toBe('invalid_phase');
        c.setTitle('x');
        await c.start('bericht');
        expect((await c.start('bericht')).code).toBe('invalid_phase');
        expect(rec.startRecording).toHaveBeenCalledOnce();
        expect((await c.send()).code).toBe('invalid_phase');
        expect(c.resume().code).toBe('invalid_phase');
    });

    it('reports an upload failure without claiming the audio is stored locally, then retries', async () => {
        let calls = 0;
        const { c } = make({ recorder: recorder(async () => { calls += 1; if (calls === 1) throw new Error('offline'); return { id: 3 }; }) });
        await toReview(c);
        expect((await c.send()).code).toBe('no_receipt');
        const m = c.model();
        expect(m.phase).toBe('failed');
        expect(m.created).toBeNull();
        expect(m.message).toBe(TEXT.recordFailed);
        expect(m.message).toContain('nicht gesendet');
        expect(m.message).toContain('nicht lokal gespeichert');
        expect(m.controls.find((b) => b.id === 'send').label).toBe('Erneut senden');
        expect((await c.send()).ok).toBe(true);
        expect(c.model().created).toEqual({ dictationId: '3' });
    });

    it('treats an upload without receipt as failed', async () => {
        const { c } = make({ recorder: recorder(async () => ({})) });
        await toReview(c);
        await c.send();
        expect(c.model().phase).toBe('failed');
        expect(c.model().created).toBeNull();
    });

    it('explains a failed start and points to the file upload', async () => {
        const rec = recorder();
        rec.startRecording = vi.fn(async () => { throw new Error('NotAllowedError'); });
        const { c } = make({ recorder: rec });
        c.setTitle('x');
        expect((await c.start('bericht')).code).toBe('start_failed');
        expect(c.model().phase).toBe('ready');
        expect(c.model().message).toBe(TEXT.startFailed);
        expect(c.model().message).toContain('Datei hochladen');
    });

    it.each(['NotFoundError', 'OverconstrainedError'])('names an unplugged microphone (%s) without starting or saving', async (name) => {
        const microphone = { deviceId: 'desk', inputs: [
            { deviceId: 'desk', label: 'Diktiermikrofon' },
            { deviceId: 'laptop', label: 'Notebook' },
        ] };
        const rec = recorder();
        const error = new DOMException('Device unavailable', name);
        const getUserMedia = vi.fn().mockRejectedValue(error);
        rec.startRecording.mockImplementation(() => acquireMicrophoneStream({ getUserMedia }, {
            deviceId: microphone.deviceId, requireDevice: true,
        }));
        const { c } = make({ recorder: rec, options: { microphone } });
        c.setTitle('Bericht');
        expect(c.model().microphoneOptions).toEqual(microphone.inputs);
        expect(c.model()).toMatchObject({ selectedMicrophoneId: 'desk', needsMicrophoneAccess: false });
        microphone.inputs = [{ deviceId: 'laptop', label: 'Notebook' }];
        expect(await c.start('bericht')).toEqual({ ok: false, code: 'microphone_unavailable' });
        expect(getUserMedia).toHaveBeenCalledOnce();
        expect(getUserMedia).toHaveBeenCalledWith({ audio: expect.objectContaining({ deviceId: { exact: 'desk' } }) });
        expect(c.model()).toMatchObject({ phase: 'ready', created: null });
        expect(c.model().message).toContain('„Diktiermikrofon“ ist nicht verfügbar');
        expect(c.model().message).not.toContain('Gespeichert');
        expect((await c.sendRecording()).ok).toBe(false);
        expect(rec.uploadRecordedAudio).not.toHaveBeenCalled();
    });

    it('marks the default when no named inputs have been exposed', () => {
        const microphone = { deviceId: 'default', inputs: [{ deviceId: 'default', label: 'System' }, { deviceId: 'desk', label: '' }] };
        const { c } = make({ options: { microphone } });
        expect(c.model()).toMatchObject({
            selectedMicrophoneId: '', needsMicrophoneAccess: true,
            microphoneOptions: [{ deviceId: 'desk', label: 'Mikrofon 1' }],
        });
    });

    it('offers Zur Arbeitsliste and Diktat öffnen only after success', async () => {
        const { c, onOpen, onWorklist } = make();
        expect(c.openCreated()).toBe(false);
        expect(c.toWorklist()).toBe(false);
        await toReview(c);
        await c.send();
        expect(c.toWorklist()).toBe(true);
        expect(onWorklist).toHaveBeenCalledOnce();
        expect(c.openCreated()).toBe(true);
        expect(onOpen).toHaveBeenCalledWith({ dictationId: 'rec-1' });
        expect(TEXT.toWorklist).toBe('Zur Arbeitsliste');
        expect(TEXT.open).toBe('Diktat öffnen');
    });

    it('exposes the clinic ID after saving a take without submitting it', async () => {
        const request = vi.fn();
        const rec = recorder(async () => ({ id: 7, dictation_id: 'draft-7' }));
        const { c } = make({ recorder: rec, options: { client: { request } } });
        await toReview(c);
        expect(c.model().editableDraftId).toBeNull();
        expect((await c.saveRecording()).ok).toBe(true);
        expect(c.model()).toMatchObject({ editableDraftId: 'draft-7', canSubmit: true, message: TEXT.sent });
        expect(request).not.toHaveBeenCalled();
        request.mockResolvedValueOnce({ outcome: 'ok', data: {
            dictation_id: 'draft-7', etag: 'version', default_version: 1, default_label: 'Schreibdienst', options: [],
        } }).mockResolvedValueOnce({ outcome: 'ok', data: {
            dictation_id: 'draft-7', status: 'vorbereitung_online', routing_target: { label: 'Schreibdienst' },
        } });
        expect((await c.prepareSubmit()).ok).toBe(true);
        expect((await c.submit()).ok).toBe(true);
        expect(c.model().editableDraftId).toBeNull();
        expect(rec.uploadRecordedAudio).toHaveBeenCalledOnce();
    });

    it('reuses the category flow’s save action and allows editing before category selection', async () => {
        const set = { id: 's1', name: 'Testbereich', version: 1, categories: ['Rot'], required: true };
        const request = vi.fn().mockResolvedValueOnce({ outcome: 'ok', data: { sets: [set] } });
        const rec = recorder(async () => ({ id: 7, dictation_id: 'draft-7' }));
        const { c } = make({ recorder: rec, options: { client: { request } } });
        await c.loadCategories();
        await toReview(c);
        expect(c.model()).toMatchObject({ recordActionLabel: 'Entwurf sichern', canSaveRecording: false });
        expect((await c.sendRecording()).ok).toBe(true);
        expect(c.model()).toMatchObject({
            recordActionLabel: TEXT.submit,
            editableDraftId: 'draft-7',
            categories: [{ ...set, value: '' }],
        });
        expect((await c.prepareSubmit()).code).toBe('missing_category');
        expect(request.mock.calls).toEqual([['/categories']]);
    });

    it('offers audio editing before the draft metadata is saved for submission', async () => {
        const id = 'draft-7';
        const request = vi.fn().mockResolvedValueOnce({
            outcome: 'ok', data: {
                dictation_id: id, etag: 'version', status_axes: { workflow: 'neu_angelegt' },
                draft_metadata: { title: 'Bericht', recording_type: 'bericht' }, draft_edit_actions: ['rename'], allowed_actions: ['send'],
            },
        }).mockResolvedValueOnce({ outcome: 'ok', data: { acceptance_required: false } });
        const rec = recorder(async () => ({ id: 7, dictation_id: id }));
        const fetchPreflight = async () => ({ ok: true, json: async () => ({
            routable: true, staff_service_names: ['Süd'],
        }) });
        const { c } = make({ recorder: rec, options: { client: { request }, draftMetadata: true, fetchPreflight } });
        await c.checkRouting();
        await toReview(c);
        expect(c.model()).toMatchObject({
            recordActionLabel: 'Entwurf sichern', canSaveRecording: false, editableDraftId: null,
            plannedDestination: '',
        });
        expect((await c.sendRecording()).ok).toBe(true);
        expect(c.model()).toMatchObject({ editableDraftId: id, canEditDraft: true, canSubmit: false });
        expect(rec.uploadRecordedAudio).toHaveBeenCalledOnce();
        expect((await c.submit()).code).toBe('invalid_phase');
    });

    it('does not open the audio editor with a legacy recording-only receipt', async () => {
        const { c } = make({ options: { client: { request: vi.fn() } } });
        await toReview(c);
        expect((await c.saveRecording()).ok).toBe(true);
        expect(c.model().created).toEqual({ dictationId: 'rec-1' });
        expect(c.model().editableDraftId).toBeNull();
    });

    it('starts the next dictation clean after success', async () => {
        const { c, client } = make();
        expect(c.another().code).toBe('invalid_phase');
        await toReview(c);
        await c.send();
        expect(c.another().ok).toBe(true);
        expect(client.switchContext).toHaveBeenCalledWith({});
        expect(c.model().phase).toBe('title');
        expect(c.model().created).toBeNull();
        expect(c.model().title).toBe('');
    });

    it('cancel discards the recording and returns to the title phase', async () => {
        const { c, rec } = make();
        await toReview(c);
        expect((await c.cancel()).ok).toBe(true);
        expect(rec.discardRecording).toHaveBeenCalledOnce();
        expect(c.model().phase).toBe('title');
    });

    it('refuses every action when unauthorized', async () => {
        const { c, rec, uploadFile } = make({ options: { authorized: () => false } });
        expect(c.model().message).toBe(TEXT.denied);
        c.setTitle('x');
        expect((await c.start('bericht')).code).toBe('unauthorized');
        expect(c.setMode('file').code).toBe('unauthorized');
        expect(c.selectFile(audio()).code).toBe('unauthorized');
        expect((await c.sendFile()).code).toBe('unauthorized');
        expect(rec.startRecording).not.toHaveBeenCalled();
        expect(uploadFile).not.toHaveBeenCalled();
    });

    it('notifies subscribers on every change and stops after unsubscribe', async () => {
        const { c } = make();
        const seen = vi.fn();
        const off = c.subscribe(seen);
        c.setTitle('x');
        expect(seen).toHaveBeenCalled();
        const n = seen.mock.calls.length;
        off();
        c.setTitle('xy');
        expect(seen.mock.calls.length).toBe(n);
    });
    it('defaults Stimmsteuerung off and applies a pause change only to the next take', async () => {
        const rec = recorder();
        const { c } = make({ recorder: rec });
        expect(c.model().voxEnabled).toBe(false);
        expect(c.model().voxStatus).toContain('Sprachpausen bleiben erhalten');
        c.setTitle('erste');
        await c.start('bericht');
        c.pause();
        expect(c.toggleVox()).toEqual({ ok: true, enabled: true });
        expect(rec.startRecording.mock.calls).toEqual([[{ voxEnabled: false }]]);
        expect(c.model().voxEnabled).toBe(true);
        expect(c.model().voxStatus).toBe('Ein ab der nächsten Aufnahme.');
        c.resume();
        await c.stop();
        expect(rec.discardRecording).not.toHaveBeenCalled();
        await c.send();
        c.another();
        c.setTitle('zweite');
        await c.start('bericht');
        expect(rec.startRecording).toHaveBeenLastCalledWith({ voxEnabled: true });
        expect(c.model().voxStatus).toBe('Diese Aufnahme wird stimmgesteuert.');
        c.pause();
        c.toggleVox();
        expect(c.model().voxStatus).toContain('Diese Aufnahme bleibt stimmgesteuert');
        expect(rec.discardRecording).not.toHaveBeenCalled();
    });

    it('exposes a keyboard-native switch without adding an input or clearing audio on toggle', () => {
        expect(RECORDING_TEMPLATE).toContain('data-testid="vox-toggle"');
        expect(RECORDING_TEMPLATE).toContain('role="switch"');
        expect(RECORDING_TEMPLATE).toContain(':aria-checked="m.voxEnabled"');
        expect(RECORDING_TEMPLATE).toContain('Stimmsteuerung');
        expect(RECORDING_TEMPLATE).not.toContain('type="checkbox"');
    });
});

describe('file upload path', () => {
    it('validates audio files', () => {
        expect(isAudioFile(audio())).toBe(true);
        expect(isAudioFile({ name: 'a.DS2', size: 5, type: '' })).toBe(true);
        expect(isAudioFile({ name: 'a.pdf', size: 5, type: 'application/pdf' })).toBe(false);
        expect(isAudioFile({ name: 'a.wav', size: 0, type: 'audio/wav' })).toBe(false);
        expect(isAudioFile(null)).toBe(false);
    });

    it.each(recordingTypes)('requires a file type choice and transfers the chosen %s type', async (type) => {
        const request = vi.fn();
        const uploadFile = vi.fn(async () => ({ dictation_id: 'd-9', recording_type: type }));
        const { c } = make({ uploadFile, options: { client: { request } } });
        const file = audio();
        c.setMode('file');
        expect(c.model()).toMatchObject({ recordingType: null, canUpload: false });
        expect(c.selectFile(file).ok).toBe(false);
        expect(c.model().canUpload).toBe(false);
        expect((await c.sendFile()).ok).toBe(false);
        expect(uploadFile).not.toHaveBeenCalled();
        expect(c.selectFileType(type).ok).toBe(true);
        expect(c.selectFile(file).ok).toBe(true);
        expect(c.model()).toMatchObject({ recordingType: type, canUpload: true, isPrivate: type !== 'bericht' });
        expect((await c.sendFile()).ok).toBe(true);
        expect(uploadFile.mock.calls).toEqual([[file, undefined, {
            recordingType: type, useSpeechRecognition: true, clientUploadId: expect.any(String),
        }]]);
        if (type !== 'bericht') {
            expect(c.model()).toMatchObject({ privateSaved: true, canSubmit: false });
            expect((await c.submit()).ok).toBe(false);
            expect(request).not.toHaveBeenCalled();
        }
        expect(c.another().ok).toBe(true);
        expect(c.model()).toMatchObject({ recordingType: null, canUpload: false });
    });

    it('selects, uploads and shows the created dictation', async () => {
        const { c, uploadFile, onOpen } = make();
        expect(c.selectFile(audio()).code).toBe('invalid_phase');
        expect(c.setMode('file').ok).toBe(true);
        expect(c.selectFileType('bericht').ok).toBe(true);
        expect(c.selectFile({ name: 'x.txt', size: 3, type: 'text/plain' }).code).toBe('invalid_file');
        expect(c.model().message).toBe(TEXT.fileInvalid);
        expect(c.selectFile(audio()).ok).toBe(true);
        expect(c.model().file).toEqual({ name: 'diktat.wav', size: 1200 });
        expect(c.model().canUpload).toBe(true);
        expect(c.model()).toMatchObject({ localVisibility: '', submittedVisibility: '' });
        const out = await c.sendFile();
        expect(out.ok).toBe(true);
        expect(uploadFile).toHaveBeenCalledOnce();
        expect(c.model().phase).toBe('sent');
        expect(c.model().created).toEqual({ dictationId: 'd-9' });
        expect(c.model().message).toBe(TEXT.sent);
        expect(c.model()).toMatchObject({ localVisibility: '', submittedVisibility: '' });
        c.openCreated();
        expect(onOpen).toHaveBeenCalledWith({ dictationId: 'd-9' });
        expect(c.another().ok).toBe(true);
        expect(c.model().phase).toBe('idle');
    });

    it('blocks a double upload while sending', async () => {
        let release;
        const uploadFile = vi.fn(() => new Promise((resolve) => { release = resolve; }));
        const { c } = make({ uploadFile });
        c.setMode('file');
        c.selectFileType('bericht');
        c.selectFile(audio());
        const first = c.sendFile();
        expect(c.model().phase).toBe('sending');
        expect(c.model().message).toBe(TEXT.uploading);
        expect((await c.sendFile()).code).toBe('invalid_phase');
        expect(c.cancelFile().code).toBe('invalid_phase');
        expect(c.setMode('record').code).toBe('invalid_phase');
        release({ id: 11 });
        expect((await first).ok).toBe(true);
        expect(uploadFile).toHaveBeenCalledOnce();
    });

    it('says the audio is not stored locally when the upload fails, and allows a retry', async () => {
        let calls = 0;
        const uploadFile = vi.fn(async () => { calls += 1; if (calls === 1) throw new Error('boom'); return { id: 'd-2' }; });
        const { c } = make({ uploadFile });
        c.setMode('file');
        c.selectFileType('bericht');
        c.selectFile(audio());
        expect((await c.sendFile()).code).toBe('no_receipt');
        const m = c.model();
        expect(m.phase).toBe('failed');
        expect(m.created).toBeNull();
        expect(m.message).toBe(TEXT.fileFailed);
        expect(m.message).toContain('nicht gesendet');
        expect(m.message).toContain('nicht lokal gespeichert');
        expect(m.uploadLabel).toBe('Erneut hochladen');
        expect(m.canUpload).toBe(true);
        expect((await c.sendFile()).ok).toBe(true);
        expect(c.model().created).toEqual({ dictationId: 'd-2' });
    });

    it('treats a receipt without id as failed', async () => {
        const { c } = make({ uploadFile: vi.fn(async () => ({ ok: true })) });
        c.setMode('file');
        c.selectFileType('bericht');
        c.selectFile(audio());
        await c.sendFile();
        expect(c.model().phase).toBe('failed');
        expect(receiptDictationId({ ok: true })).toBeNull();
        expect(receiptDictationId({ dictation_id: 5 })).toBe('5');
    });

    it('cancelFile clears the selection', () => {
        const { c, uploadFile } = make();
        c.setMode('file');
        c.selectFileType('bericht');
        c.selectFile(audio());
        expect(c.cancelFile().ok).toBe(true);
        expect(c.model().file).toBeNull();
        expect(c.model().phase).toBe('idle');
        expect(c.model().fileDestination).toBe('');
        expect(uploadFile).not.toHaveBeenCalled();
        expect(c.selectFile(audio()).ok).toBe(true);
        expect(uploadFile).not.toHaveBeenCalled();
    });

    it.each([
        ['bericht', { mode: 'staff_pool', label: 'Sekretariat Bern' }, 'Ziel beim Einreichen: Sekretariat Bern'],
        ['bericht', { mode: 'self_correction', label: 'Eigene Korrektur' }, 'Sie korrigieren den Bericht selbst.'],
        ['bericht', null, 'Das Sekretariat konnte noch nicht bestätigt werden.'],
        ['sitzung', { mode: 'staff_pool', label: 'Sekretariat Bern' }, 'Die Aufnahme bleibt bei Ihnen.'],
        ['patientengespraech', null, 'Die Aufnahme bleibt bei Ihnen.'],
        ['notiz', null, 'Nur für Sie sichtbar. Bitte keine Patientendaten.'],
    ])('uses the matching confirmation copy for %s and target %j', async (type, target, copy) => {
        const { c, uploadFile } = make({ options: {
            fetchPreflight: async () => new Response(JSON.stringify({ routable: true, file_target: target })),
        } });
        await c.checkRouting();
        c.setMode('file');
        c.selectFileType(type);
        expect(c.selectFile(audio()).ok).toBe(true);
        expect(c.model().fileDestination).toBe(copy);
        expect(uploadFile).not.toHaveBeenCalled();
    });

    it('drops stale preflight results without restoring a cancelled file', async () => {
        const preflight = vi.fn();
        const { c, uploadFile } = make({ options: { fetchPreflight: preflight } });
        const response = label => new Response(JSON.stringify({ routable: true, file_target: { mode: 'staff_pool', label } }));
        let stale;
        preflight.mockResolvedValueOnce(response('Bern'))
            .mockImplementationOnce(() => new Promise(resolve => { stale = resolve; }))
            .mockResolvedValueOnce(response('Thun'));
        await c.checkRouting();
        c.setMode('file');
        c.selectFileType('bericht');
        c.selectFile(audio());
        const pending = c.checkRouting();
        expect(c.cancelFile().ok).toBe(true);
        await c.checkRouting();
        stale(response('Bern'));
        await pending;
        expect(c.model().file).toBeNull();
        expect(c.selectFile(audio()).ok).toBe(true);
        expect(c.model().fileDestination).toBe('Ziel beim Einreichen: Thun');
        expect(uploadFile).not.toHaveBeenCalled();
    });

    it('does not switch source while a recording is running', async () => {
        const { c } = make();
        c.setTitle('x');
        await c.start('bericht');
        expect(c.setMode('file').code).toBe('invalid_phase');
        expect(c.setMode('nope').code).toBe('invalid_mode');
    });
});

describe('dispose', () => {
    it('discards an unsent recording and ignores a late file result', async () => {
        const a = make();
        await toReview(a.c);
        await a.c.dispose();
        expect(a.rec.discardRecording).toHaveBeenCalledOnce();

        let release;
        const uploadFile = vi.fn(() => new Promise((resolve) => { release = resolve; }));
        const b = make({ uploadFile });
        b.c.setMode('file');
        b.c.selectFileType('bericht');
        b.c.selectFile(audio());
        const pending = b.c.sendFile();
        await b.c.dispose();
        release({ id: 1 });
        expect((await pending).code).toBe('stale');
    });

    it('does not discard a recording that is being sent', async () => {
        let release;
        const rec = recorder(() => new Promise((resolve) => { release = resolve; }));
        const { c } = make({ recorder: rec });
        await toReview(c);
        const pending = c.send();
        await c.dispose();
        expect(rec.discardRecording).not.toHaveBeenCalled();
        release({ id: 1 });
        await pending;
    });
});

describe('managed take files', () => {
    it('explicitly downloads, reopens and plays offline, then retries through the workflow once', async () => {
        const take = new File(['synthetic take'], 'aufnahme.webm', { type: 'audio/webm' });
        const link = { click: vi.fn() };
        const player = { paused: true, currentTime: 0, duration: 2, play: vi.fn(), pause: vi.fn() };
        let grant = true;
        const rec = {
            ...recorder(), canUseLocalFiles: () => grant, recordedFile: () => take,
            reviewSource: () => 'blob:synthetic', openRecordedFile: vi.fn(),
        };
        rec.uploadRecordedAudio.mockRejectedValueOnce(new TypeError('offline')).mockResolvedValueOnce({ dictation_id: 'd-9' });
        const request = vi.fn()
            .mockResolvedValueOnce({ outcome: 'ok', data: {
                dictation_id: 'd-9', etag: 'v1', default_version: 1, default_label: 'Schreibdienst', options: [],
            } })
            .mockResolvedValueOnce({ outcome: 'ok', data: {
                dictation_id: 'd-9', status: 'submitted', routing_target: { label: 'Schreibdienst' },
            } });
        vi.stubGlobal('document', { createElement: vi.fn(() => link) });
        vi.stubGlobal('crypto', { randomUUID: () => 'send-key' });
        const { c } = make({ recorder: rec, options: { player, client: { request } } });
        await toReview(c);
        expect(c.model().canSaveLocal).toBe(true);
        expect(c.saveLocal().ok).toBe(true);
        expect(link).toMatchObject({ href: 'blob:synthetic', download: 'aufnahme.webm' });
        expect(link.click).toHaveBeenCalledOnce();
        expect(c.model().message).toBe(TEXT.localSaveStarted);
        await c.cancel();
        expect(c.openLocal(new File([], 'empty.webm')).code).toBe('invalid_file');
        expect(c.openLocal(take).ok).toBe(true);
        expect(rec.openRecordedFile.mock.calls).toEqual([[take]]);
        expect(c.model()).toMatchObject({ phase: 'review', message: TEXT.localOpened, created: null, localVisibility: '' });
        expect((await c.play()).ok).toBe(true);
        expect(player.play).toHaveBeenCalledOnce();
        expect((await c.sendRecording()).ok).toBe(false);
        expect(c.model()).toMatchObject({ phase: 'failed', message: TEXT.recordRetry, created: null });
        expect(request).not.toHaveBeenCalled();
        grant = false;
        expect(c.openLocal(take).code).toBe('local_denied');
        expect(c.saveLocal().code).toBe('local_denied');
        const retry = c.sendRecording();
        expect((await c.sendRecording()).ok).toBe(false);
        expect((await retry).ok).toBe(true);
        expect(rec.uploadRecordedAudio).toHaveBeenCalledTimes(2);
        expect(request).not.toHaveBeenCalled();
        expect((await c.prepareSubmit()).ok).toBe(true);
        expect(request.mock.calls.map(([path]) => path)).toEqual(['/dictations/d-9/send-preview']);
        expect((await c.submit()).ok).toBe(true);
        expect(request.mock.calls.map(([path]) => path)).toEqual(['/dictations/d-9/send-preview', '/dictations/d-9/send']);
        expect(c.model()).toMatchObject({ phase: 'submitted', confirmedTarget: 'Schreibdienst' });
    });

    it('reuses the upload ID on retry but not when a different local take replaces it', async () => {
        const rec = {
            ...recorder(async () => { throw new TypeError('offline'); }),
            canUseLocalFiles: () => true,
            openRecordedFile: vi.fn(),
        };
        const uuid = vi.fn().mockReturnValueOnce('first-take').mockReturnValueOnce('replacement-take');
        vi.stubGlobal('crypto', { randomUUID: uuid });
        const { c } = make({ recorder: rec });
        expect(c.toggleSpeechRecognition().ok).toBe(true);
        expect(c.openLocal(audio()).ok).toBe(true);
        expect((await c.saveRecording()).ok).toBe(false);
        expect((await c.saveRecording()).ok).toBe(false);
        expect(c.openLocal(audio('replacement.wav')).ok).toBe(true);
        expect((await c.saveRecording()).ok).toBe(false);
        expect(rec.uploadRecordedAudio.mock.calls.map(([{ useSpeechRecognition, clientUploadId }]) =>
            [useSpeechRecognition, clientUploadId])).toEqual([
            [false, 'first-take'], [false, 'first-take'], [false, 'replacement-take'],
        ]);
    });

    it('does not access a take or start a download without explicit approval', async () => {
        const rec = { ...recorder(), canUseLocalFiles: () => 'managed', recordedFile: vi.fn(), openRecordedFile: vi.fn() };
        const createElement = vi.fn();
        vi.stubGlobal('document', { createElement });
        const { c } = make({ recorder: rec });
        await toReview(c);
        expect(c.model()).toMatchObject({ canOpenLocal: false, canSaveLocal: false });
        expect(RECORDING_TEMPLATE).toContain('controlslist="nodownload"');
        expect(RECORDING_TEMPLATE).toContain('@contextmenu.prevent');
        expect(c.saveLocal().code).toBe('local_denied');
        expect(c.openLocal(audio()).code).toBe('local_denied');
        expect(createElement).not.toHaveBeenCalled();
        expect(rec.recordedFile).not.toHaveBeenCalled();
        expect(rec.openRecordedFile).not.toHaveBeenCalled();
    });

    it('blocks local file actions after switching to recorder-only even with a managed grant', async () => {
        let recorderOnly = false;
        const rec = { ...recorder(), canUseLocalFiles: () => true, recordedFile: vi.fn(), openRecordedFile: vi.fn() };
        const { c } = make({ recorder: rec, options: { recorderOnly: () => recorderOnly } });
        await toReview(c);
        expect(c.model()).toMatchObject({ canOpenLocal: true, canSaveLocal: true });

        recorderOnly = true;
        expect(c.model()).toMatchObject({ canOpenLocal: false, canSaveLocal: false });
        expect(c.openLocal(audio()).code).toBe('local_denied');
        expect(c.saveLocal().code).toBe('local_denied');
        expect(rec.openRecordedFile).not.toHaveBeenCalled();
        expect(rec.recordedFile).not.toHaveBeenCalled();
    });

    it('replaces only the in-memory preview and retries the actual reopened bytes', async () => {
        const state = { audioBlobURL: { value: 'blob:original' }, audioChunks: { value: [] } };
        const createObjectURL = vi.fn(() => 'blob:reopened');
        const revokeObjectURL = vi.fn();
        vi.stubGlobal('URL', { createObjectURL, revokeObjectURL });
        vi.stubGlobal('navigator', { onLine: true });
        const take = new File(['chosen bytes'], 'chosen.wav', { type: 'audio/wav' });
        vi.stubGlobal('crypto', { randomUUID: () => 'reopened-take-id' });
        const upload = vi.fn().mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce({ dictation_id: 'd-9' });
        const rec = createClinicRecorder({ clearRecording: vi.fn() }, state, upload, () => ({ canUseLocalFiles: true }));
        rec.openRecordedFile(take);
        expect(createObjectURL.mock.calls).toEqual([[take]]);
        expect(revokeObjectURL.mock.calls).toEqual([['blob:original']]);
        expect(rec.previewUrl).toBe('blob:reopened');
        await expect(rec.uploadRecordedAudio({ title: 'Test' })).rejects.toThrow('offline');
        expect(rec.recordedFile()).toBe(take);
        await expect(rec.uploadRecordedAudio({ title: 'Test' })).resolves.toEqual({ dictation_id: 'd-9' });
        expect(upload.mock.calls).toEqual([
            [take, 'Test', { id: 'reopened-take-id', clientUploadId: 'reopened-take-id', retry: false }],
            [take, 'Test', { id: 'reopened-take-id', clientUploadId: 'reopened-take-id', retry: true }],
        ]);
    });
});

describe('no browser storage', () => {
    it('never touches IndexedDB, localStorage or sessionStorage', async () => {
        const store = () => ({ getItem: vi.fn(), setItem: vi.fn(), removeItem: vi.fn(), clear: vi.fn(), key: vi.fn() });
        const local = store();
        const session = store();
        const idb = { open: vi.fn(), deleteDatabase: vi.fn() };
        vi.stubGlobal('localStorage', local);
        vi.stubGlobal('sessionStorage', session);
        vi.stubGlobal('indexedDB', idb);
        const { c } = make();
        await toReview(c);
        await c.send();
        c.another();
        c.setMode('file');
        c.selectFileType('bericht');
        c.selectFile(audio());
        await c.sendFile();
        await c.dispose();
        for (const spy of [...Object.values(local), ...Object.values(session), ...Object.values(idb)]) {
            expect(spy).not.toHaveBeenCalled();
        }
        expect(source()).not.toMatch(/indexedDB|localStorage|sessionStorage|RecordingDB/);
    });
});

function installDisplay({ narrow, coarse }) {
    const query = (matches) => Object.assign(new EventTarget(), { matches });
    const queries = {
        '(width < 768px)': query(narrow),
        '(pointer: coarse)': query(coarse),
    };
    vi.stubGlobal('window', {
        history: { state: null, replaceState() {} },
        matchMedia(spec) { return queries[spec]; },
    });
}

function fakeVue() {
    const hooks = { mount: [], unmount: [] };
    return {
        hooks,
        ref: (v) => ({ value: v }),
        shallowRef: (v) => ({ value: v }),
        nextTick: () => Promise.resolve(),
        reactive: (v) => v,
        computed: (fn) => ({ get value() { return fn(); } }),
        watch: (source, fn, options) => { if (options?.immediate) void fn(source()); },
        onMounted: (fn) => hooks.mount.push(fn),
        onBeforeUnmount: (fn) => hooks.unmount.push(fn),
    };
}

describe('view registration and setup', () => {
    it('hides the keyboard hint on a narrow screen even with a fine pointer', async () => {
        installDisplay({ narrow: true, coarse: false });
        const vue = fakeVue();
        const view = RecordingView.setup({ currentUser: { id: 2 }, recorder: recorder(), uploadFile: vi.fn(), vue }, {});
        try {
            expect(view.m.value.handmic.message).toBe('');
        } finally {
            for (const unmount of vue.hooks.unmount) await unmount();
        }
    });

    it('keeps the keyboard hint on a wide screen with a fine pointer', async () => {
        installDisplay({ narrow: false, coarse: false });
        const vue = fakeVue();
        const view = RecordingView.setup({ currentUser: { id: 2 }, recorder: recorder(), uploadFile: vi.fn(), vue }, {});
        try {
            expect(view.m.value.handmic.message).toBe(
                'Handmikrofon inaktiv. Handmikrofon hier nicht verfügbar. Verwenden Sie die Tastatur.');
        } finally {
            for (const unmount of vue.hooks.unmount) await unmount();
        }
    });

    it('registers the component with its props and events', () => {
        const app = { component: vi.fn() };
        registerRecordingView(app);
        expect(app.component).toHaveBeenCalledWith('clinic-recording-view', RecordingView);
        expect(Object.keys(RecordingView.props)).toEqual([
            'client', 'currentUser', 'recorder', 'uploadFile', 'player', 'authorized', 'vue', 'microphone',
            'iosWakeLockWarning', 'recorderOnly', 'active', 'target',
        ]);
        expect(RecordingView.emits).toEqual(['open', 'worklist', 'overview', 'take']);
    });

    it('has german labels, status live region and touch targets', () => {
        expect(RECORDING_TEMPLATE).toContain('<label for="crv-microphone">Mikrofon</label>');
        expect(RECORDING_TEMPLATE).toContain('<select id="crv-microphone" :value="m.selectedMicrophoneId"');
        expect(RECORDING_TEMPLATE).toContain('<option value="">Standardmikrofon</option>');
        expect(RECORDING_TEMPLATE).toContain('@change="c.chooseMicrophone($event.target.value)"');
        expect(RECORDING_TEMPLATE).toContain('v-if="microphone && m.needsMicrophoneAccess"');
        expect(RECORDING_TEMPLATE).toContain('role="status"');
        expect(RECORDING_TEMPLATE).toContain('aria-live="polite"');
        expect(RECORDING_TEMPLATE).toContain('min-height: 2.75rem');
        expect(RECORDING_TEMPLATE).toContain('c.text.toWorklist');
        expect(RECORDING_TEMPLATE).toContain('c.text.open');
    });

    it('expands the shared record level meter with its plain-language caption', () => {
        expect(RECORDING_TEMPLATE).toContain('data-testid="record-level"');
        expect(RECORDING_TEMPLATE).toContain('role="meter"');
        expect(RECORDING_TEMPLATE).toContain('Bewegen sich die Balken, nimmt das Mikrofon Ihre Stimme auf.');
        expect(RECORDING_TEMPLATE).toContain('Standardmikrofon');
    });

    it('keeps local file controls available while routing blocks report uploads but not private uploads', () => {
        expect(RECORDING_TEMPLATE).toContain('<template v-if="m.mode === \'record\' && !m.created">');
        expect(RECORDING_TEMPLATE).toContain('<div v-if="!recorderOnly && (m.canOpenLocal || m.canSaveLocal)"');
        expect(RECORDING_TEMPLATE).toMatch(/:data-testid="'file-type-' \+ type\.id" :disabled="!m\.canSelectFile \|\| \(type\.id === 'bericht' && !!m\.routing\)"/);
        expect(RECORDING_TEMPLATE).toMatch(/data-testid="file-upload"\s+:disabled="!selectedType \|\| !m\.canUpload"/);
    });

    it('samples the injected recorder level only while recording and stops on unmount', async () => {
        const vue = fakeVue();
        const readLevel = vi.fn(() => 0.4);
        const rec = { ...recorder(), readLevel };
        const fetchSpy = vi.fn();
        let frameCallback;
        const requestFrame = vi.fn((callback) => { frameCallback = callback; return 23; });
        const cancelFrame = vi.fn();
        vi.stubGlobal('fetch', fetchSpy);
        vi.stubGlobal('requestAnimationFrame', requestFrame);
        vi.stubGlobal('cancelAnimationFrame', cancelFrame);
        const view = RecordingView.setup({ currentUser: { id: 2 }, recorder: rec, uploadFile: vi.fn(), vue }, {});

        view.c.setTitle('Bericht');
        await view.c.start('bericht');
        expect(view.m.value.phase).toBe('recording');
        expect(readLevel).toHaveBeenCalled();
        expect(view.level.value).toBe(0.4);
        expect(requestFrame).toHaveBeenCalled();

        readLevel.mockReturnValue(0.7);
        frameCallback();
        expect(view.level.value).toBe(0.7);
        view.c.pause();
        expect(view.m.value.phase).toBe('paused');
        expect(view.level.value).toBe(0);
        expect(cancelFrame).toHaveBeenCalledWith(23);

        const pausedSamples = readLevel.mock.calls.length;
        view.c.resume();
        expect(view.m.value.phase).toBe('recording');
        expect(readLevel.mock.calls.length).toBeGreaterThan(pausedSamples);
        const pauses = cancelFrame.mock.calls.length;
        for (const unmount of vue.hooks.unmount) await unmount();
        expect(cancelFrame.mock.calls.length).toBeGreaterThan(pauses);
        expect(fetchSpy).not.toHaveBeenCalled();
    });

    it('keeps recorders without readLevel safe when Node has no RAF', async () => {
        const vue = fakeVue();
        vi.stubGlobal('requestAnimationFrame', undefined);
        vi.stubGlobal('cancelAnimationFrame', undefined);
        const view = RecordingView.setup({ currentUser: { id: 2 }, recorder: recorder(), uploadFile: vi.fn(), vue }, {});
        view.c.setTitle('Bericht');
        await view.c.start('bericht');
        expect(view.m.value.phase).toBe('recording');
        expect(view.level.value).toBe(0);
        view.c.pause();
        for (const unmount of vue.hooks.unmount) await unmount();
    });
    it('binds the local and submitted visibility notes in the template', () => {
        expect(RECORDING_TEMPLATE).toContain('data-testid="local-visibility"');
        expect(RECORDING_TEMPLATE).toContain('{{ m.localVisibility }}');
        expect(RECORDING_TEMPLATE).toContain('data-testid="submitted-visibility"');
        expect(RECORDING_TEMPLATE).toContain('{{ m.submittedVisibility }}');
    });

    it.each(recordingTypes)('prepares the %s tile and keeps its type when the recorder starts', async (type) => {
        const rec = recorder();
        const view = RecordingView.setup({ currentUser: { id: 2 }, recorder: rec, uploadFile: vi.fn(), vue: fakeVue() }, {});
        expect(view.m.value.recordingType).toBeNull();
        expect(view.selectedType.value.id).toBe('bericht');
        expect(view.purposeTypes.map(({ id }) => id)).toEqual(['bericht', 'sitzung', 'patientengespraech', 'notiz']);
        view.chooseType(type);
        expect(view.selectedType.value.id).toBe(type);
        expect(view.recorderTitle.value).toBe('Neue Aufnahme');
        expect(rec.startRecording).not.toHaveBeenCalled();
        const start = view.beginRecording();
        expect(view.m.value.starting).toBe(true);
        expect(view.selectedType.value.id).toBe(type);
        await vi.waitFor(() => expect(view.m.value.phase).toBe('recording'));
        await start;
        expect(view.m.value.recordingType).toBe(type);
        expect(rec.startRecording).toHaveBeenCalledOnce();
    });

    it('shows consent and privacy hints for the selected recording purpose and the file tiles', () => {
        const view = RecordingView.setup({ currentUser: { id: 2 }, recorder: recorder(), uploadFile: vi.fn(), vue: fakeVue() }, {});
        const hints = Object.fromEntries(view.recordingTypes.map(({ id, hint }) => [id, hint]));
        expect(hints.patientengespraech).toBe('Bitte informieren Sie die Patientin oder den Patienten und holen Sie die Einwilligung ein.');
        expect(hints.notiz).toBe('Nur für Sie sichtbar. Bitte keine Patientendaten.');
        expect(RECORDING_TEMPLATE).toContain('{{ type.hint }}');
        expect(RECORDING_TEMPLATE).toContain('{{ selectedType.recordingNote }}');
        expect(RECORDING_TEMPLATE).toContain(':aria-pressed="m.recordingType === type.id"');
        expect(RECORDING_TEMPLATE).toContain('@click="c.selectFileType(type.id)"');
        expect(RECORDING_TEMPLATE).toMatch(/<input [^>]*id="crv-file"[^>]*:disabled="!selectedType \|\| !m.canSelectFile"/);
    });

    it('starts the default report only after an explicit start', async () => {
        const rec = recorder();
        const view = RecordingView.setup({ currentUser: { id: 2 }, recorder: rec, uploadFile: vi.fn(), vue: fakeVue() }, {});
        expect(view.m.value.recordingType).toBeNull();
        expect(view.selectedType.value.id).toBe('bericht');
        expect(rec.startRecording).not.toHaveBeenCalled();
        await view.beginRecording();
        expect(view.m.value.phase).toBe('recording');
        expect(view.m.value.recordingType).toBe('bericht');
        expect(rec.startRecording).toHaveBeenCalledOnce();
    });

    it('emits open and worklist and disposes on unmount', async () => {
        const Vue = fakeVue();
        const emit = vi.fn();
        const rec = recorder(async () => ({ dictation_id: 'recorded', recording_type: 'bericht' }));
        vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('{"routable":true}')));
        const view = RecordingView.setup({
            client: { switchContext: vi.fn() }, currentUser: { id: 2 }, recorder: rec, uploadFile: vi.fn(), vue: Vue,
        }, { emit });
        view.c.setTitle('x');
        await view.c.checkRouting();
        await view.c.start('bericht');
        await view.c.stop();
        await view.c.send();
        view.c.toWorklist();
        view.c.openCreated();
        expect(emit).toHaveBeenCalledWith('worklist', undefined);
        expect(emit).toHaveBeenCalledWith('open', { dictationId: 'recorded', mode: 'author_case', authorUserId: 2 });
        expect(view.m.value.created).toEqual({ dictationId: 'recorded' });
        view.act('nope');
        for (const unmount of Vue.hooks.unmount) await unmount();
    });

    it('reviews an attached take without restarting capture and exposes playback errors', async () => {
        const rec = { ...recorder(async () => null), reviewSource: () => 'blob:take' };
        const view = RecordingView.setup({ currentUser: { id: 2 }, recorder: rec, uploadFile: vi.fn(), vue: fakeVue() }, {});
        const media = { duration: Infinity, currentTime: 0, paused: true, play: vi.fn(), pause: vi.fn() };
        const disabled = (id) => view.m.value.controls.find(b => b.id === id).disabled;
        await toReview(view.c, 'bericht');
        expect(view.reviewSource()).toBe('blob:take');
        expect(disabled('play')).toBe(true);
        view.loadReview({ currentTarget: media });
        expect(media.currentTime).toBeGreaterThan(0);
        expect(disabled('end')).toBe(true);
        media.duration = 12;
        view.finishDurationProbe({ currentTarget: media });
        expect(media.currentTime).toBe(0);
        expect(disabled('end')).toBe(false);
        view.act('end');
        expect(media.currentTime).toBe(12);
        await view.c.play();
        expect(media.play).not.toHaveBeenCalled();
        view.act('beginning');
        expect(media.currentTime).toBe(0);
        media.play.mockRejectedValueOnce(new Error('unavailable'));
        expect((await view.c.play()).code).toBe('playback_failed');
        expect(view.m.value.message).toMatch(/nicht abgespielt/);
        expect((await view.c.play()).ok).toBe(true);
        expect(view.m.value.message).toBe(TEXT.recordFailed);
        media.currentTime = 8;
        view.act('rewind');
        expect(media.currentTime).toBe(0);
        expect(rec.startRecording).toHaveBeenCalledOnce();
        await view.c.cancel();
        expect(media.pause).toHaveBeenCalledOnce();
        view.bindReview(null);
        expect(disabled('play')).toBe(true);
    });

    it('plays the review take on the chosen output device where setSinkId exists', async () => {
        const devices = [
            { kind: 'audiooutput', deviceId: 'default', label: 'Default' },
            { kind: 'audiooutput', deviceId: 'spk-2', label: 'Lautsprecher 2' },
            { kind: 'audioinput', deviceId: 'mic', label: 'Mikrofon' },
        ];
        vi.stubGlobal('navigator', { mediaDevices: { enumerateDevices: vi.fn(async () => devices) } });
        const view = RecordingView.setup({ currentUser: { id: 2 }, recorder: recorder(), uploadFile: vi.fn(), vue: fakeVue() }, {});
        const media = { sinkId: '', setSinkId: vi.fn(async (id) => { media.sinkId = id; }) };
        view.bindReview(media);
        expect(view.outputSupported.value).toBe(true);
        await Promise.resolve();
        await Promise.resolve();
        expect(view.outputs.value.map((d) => d.deviceId)).toEqual(['spk-2']);
        await view.chooseOutput('spk-2');
        expect(media.setSinkId).toHaveBeenLastCalledWith('spk-2');
        view.bindReview(media); // Vue calls function refs again on view updates.
        expect(navigator.mediaDevices.enumerateDevices).toHaveBeenCalledTimes(1);
        media.setSinkId.mockRejectedValueOnce(new Error('gone'));
        await view.chooseOutput('spk-3');
        expect(view.outputId.value).toBe('');
        expect(media.sinkId).toBe('');
        expect(RECORDING_TEMPLATE).toContain('data-testid="rec-output"');
    });

    it('disables the output control and says so where setSinkId is missing, without touching pedal chords', () => {
        const view = RecordingView.setup({ currentUser: { id: 2 }, recorder: recorder(), uploadFile: vi.fn(), vue: fakeVue() }, {});
        const shortcuts = { ...view.shortcuts.value };
        view.bindReview({});
        expect(view.outputSupported.value).toBe(false);
        expect(RECORDING_TEMPLATE).toContain(':disabled="!outputSupported"');
        expect(RECORDING_TEMPLATE).toContain('Systemausgang');
        view.bindReview(null);
        expect(view.shortcuts.value).toEqual(shortcuts);
    });

    it('dispatches only the enabled recorder chords in the mounted view', async () => {
        const rec = recorder(async () => null);
        const vue = fakeVue();
        const player = { duration: 12, currentTime: 0, paused: true,
            play: vi.fn(() => { player.paused = false; }), pause: vi.fn(() => { player.paused = true; }) };
        const view = RecordingView.setup({ currentUser: { id: 2 }, recorder: rec, uploadFile: vi.fn(), vue, player }, {});
        const doc = { body: {}, hasFocus: () => true, addEventListener: vi.fn(), removeEventListener: vi.fn() };
        const inside = { closest: () => ({ dataset: { recordingType: 'bericht' } }) };
        view.root.value = { ownerDocument: doc, contains: (target) => target === inside };
        vi.stubGlobal('fetch', vi.fn(async () => new Response('{"routable":true}')));
        for (const mount of vue.hooks.mount) await mount();
        await view.c.checkRouting();
        const [type, dispatch] = doc.addEventListener.mock.calls[0];
        expect(type).toBe('keydown');
        const press = (key, extra) => dispatch({ key, altKey: true, shiftKey: true, target: inside, preventDefault: vi.fn(), ...extra });
        view.c.setTitle('Bericht');
        await press(' ');
        await press('R', { target: { tagName: 'TEXTAREA' } });
        await press('R', { ctrlKey: true });
        await press('R', { repeat: true });
        expect(rec.startRecording).not.toHaveBeenCalled();
        expect(view.m.value.phase).toBe('ready');
        await press('R', { target: doc.body });
        expect(view.m.value.phase).toBe('recording');
        await press('R', { target: doc.body });
        expect(view.m.value.phase).toBe('paused');
        await press('R');
        expect(view.m.value.phase).toBe('recording');
        await press('S');
        expect(rec.stopRecording).toHaveBeenCalledOnce();
        expect(view.m.value.phase).toBe('failed');
        await press('ArrowRight');
        expect(player.currentTime).toBe(5);
        await press('ArrowLeft');
        await press('ArrowLeft');
        expect(player.currentTime).toBe(0);
        await press(' ', { target: { tagName: 'INPUT' } });
        expect(player.play).not.toHaveBeenCalled();
        await press(' ');
        await press(' ');
        await press(' ');
        await press('S');
        expect(player.play).toHaveBeenCalledTimes(2);
        expect(player.pause).toHaveBeenCalledTimes(3);
        expect(rec.startRecording).toHaveBeenCalledOnce();
        for (const unmount of vue.hooks.unmount) await unmount();
        expect(doc.removeEventListener).toHaveBeenCalledWith('keydown', dispatch);
    });

    it('uses an override only when focused and does not fall back to reassigned Space', async () => {
        const rec = recorder();
        const vue = fakeVue();
        const defaults = { record_toggle: 'Alt+Shift+R', play_pause: 'Alt+Shift+Space' };
        const client = { request: vi.fn(async () => ({ outcome: 'ok', data: {
            defaults, bindings: { ...defaults, record_toggle: 'Ctrl+K', play_pause: 'Space' }, version: 1,
        } })) };
        const view = RecordingView.setup({ client, currentUser: { id: 2 }, recorder: rec, uploadFile: vi.fn(), vue }, {});
        const doc = { body: {}, hasFocus: vi.fn(() => false), addEventListener: vi.fn(), removeEventListener: vi.fn() };
        const report = { tagName: 'INPUT', type: 'radio' };
        const note = { tagName: 'INPUT', type: 'radio' };
        view.root.value = { ownerDocument: doc, contains: (target) => target === report || target === note };
        vi.stubGlobal('fetch', vi.fn(async () => new Response('{"routable":false}')));
        for (const mount of vue.hooks.mount) await mount();
        await view.c.checkRouting();
        const [, dispatch] = doc.addEventListener.mock.calls[0];
        const preventDefault = vi.fn();
        const press = (key, extra) => dispatch({ key, target: doc.body, preventDefault, ...extra });
        expect(view.shortcuts.value.start).toBeNull();
        await press('k', { ctrlKey: true, target: note });
        doc.hasFocus.mockReturnValue(true);
        await press('R', { altKey: true, shiftKey: true, target: note });
        await press('k', { ctrlKey: true, target: report });
        await press('k', { ctrlKey: true });
        await press(' ', { code: 'Space' });
        expect(preventDefault).not.toHaveBeenCalled();
        expect(rec.startRecording).not.toHaveBeenCalled();
        view.chooseType('notiz');
        expect(view.selectedType.value.id).toBe('notiz');
        expect(view.shortcuts.value.start).toBe('Control+K');
        expect(rec.startRecording).not.toHaveBeenCalled();
        await press('k', { ctrlKey: true });
        expect(preventDefault).toHaveBeenCalledOnce();
        expect(rec.startRecording).toHaveBeenCalledOnce();
        expect(view.m.value.phase).toBe('recording');
        expect(view.m.value.recordingType).toBe('notiz');
        for (const unmount of vue.hooks.unmount) await unmount();
    });

    it('uses the editor finish key only when the verified report can be sent', async () => {
        const vue = fakeVue();
        const user = { id: 4 };
        const client = reportClient();
        const emit = vi.fn();
        const exposed = {};
        const reportProps = { client, currentUser: user, dictationId: 'report', active: true, vue };
        const report = ReportSend.setup(reportProps, { emit, expose: (value) => Object.assign(exposed, value) });
        const editorVue = fakeVue();
        const editor = CorrectionBody.setup({ client, currentUser: user, dictationId: 'report', active: true, vue: editorVue });
        editor.reportSend.value = exposed;
        try {
            for (const mount of vue.hooks.mount) await mount();
            await vi.waitFor(() => expect(report.m.value.targetAudience).toEqual(serviceAudience));
            expect(report.m.value.targetTeam).toBe('Sekretariat Bern');
            expect(report.m.value.draft.deadlineText).toBe('03.12.2026');
            const target = { tagName: 'TEXTAREA' };
            const currentTarget = { ownerDocument: { hasFocus: () => true }, contains: (node) => node === target };
            const press = () => {
                const preventDefault = vi.fn();
                editor.onSectionKeydown({ key: 'Enter', altKey: true, shiftKey: true,
                    target, currentTarget, preventDefault, stopPropagation: vi.fn() });
                return preventDefault;
            };
            reportProps.editorBusy = true;
            expect(press()).not.toHaveBeenCalled();
            reportProps.editorBusy = false;
            report.protection.value = { model: { state: { status: 'busy' } } };
            expect(press()).not.toHaveBeenCalled();
            report.protection.value = null;
            expect(client.request.mock.calls.some(([path]) => path.endsWith('/send'))).toBe(false);
            expect(editor.sendShortcut.value).toBe('Alt+Shift+Enter');
            expect(press()).toHaveBeenCalledOnce();
            await vi.waitFor(() => expect(emit).toHaveBeenCalledWith('sent'));
            expect(report.m.value).toMatchObject({ phase: 'submitted', confirmedTarget: 'Sekretariat Bern' });
            expect(client.request).toHaveBeenCalledWith('/dictations/report/send',
                expect.objectContaining({ method: 'POST', ifMatch: 'draft', body: { expected_version: 1 } }));
        } finally {
            for (const unmount of vue.hooks.unmount) await unmount();
            await editor.c.dispose();
        }
    });

    it('throws without Vue', () => {
        expect(() => RecordingView.setup({ currentUser: { id: 1 }, recorder: recorder(), uploadFile() {} }, {}))
            .toThrow('Vue is required');
    });
});

describe('upload progress (PB-02)', () => {
    const emit = (type, detail = {}) => UPLOAD_PROGRESS.dispatchEvent(new CustomEvent(type, { detail }));

    function pendingUploads() {
        const attempts = [];
        const uploadFile = vi.fn(() => new Promise((resolve, reject) => { attempts.push({ resolve, reject }); }));
        return { attempts, uploadFile };
    }

    async function fileSending(uploadFile) {
        const made = make({ uploadFile });
        made.c.setMode('file');
        made.c.selectFileType('bericht');
        made.c.selectFile(audio());
        return { ...made, sending: made.c.sendFile() };
    }

    it('shows the real percentage and the calm note only after 10 s without new bytes', async () => {
        vi.useFakeTimers();
        const { attempts, uploadFile } = pendingUploads();
        const { c, sending } = await fileSending(uploadFile);
        expect(c.model()).toMatchObject({ message: TEXT.uploading, uploadPercent: null, slowUpload: '' });
        emit('loadstart', { loaded: 0, total: 100, lengthComputable: true });
        emit('progress', { loaded: 60, total: 100, lengthComputable: true });
        expect(c.model()).toMatchObject({ message: 'Aufnahme wird hochgeladen …', uploadPercent: 60, slowUpload: '', waitKind: 'uploading' });
        vi.advanceTimersByTime(9_999);
        emit('progress', { loaded: 60, total: 100, lengthComputable: true });
        expect(c.model().slowUpload).toBe('');
        vi.advanceTimersByTime(1);
        expect(c.model()).toMatchObject({
            uploadPercent: 60, slowUpload: 'Die Verbindung ist langsam. Es geht weiter – Sie müssen nichts tun.',
        });
        emit('progress', { loaded: 61, total: 100, lengthComputable: true });
        expect(c.model()).toMatchObject({ uploadPercent: 61, slowUpload: '' });
        emit('load', { loaded: 100, total: 100, lengthComputable: true });
        expect(c.model()).toMatchObject({ message: 'Wird gespeichert …', uploadPercent: null, slowUpload: '', waitKind: 'confirming' });
        vi.advanceTimersByTime(30_000);
        expect(c.model().slowUpload).toBe('');
        attempts[0].resolve({ dictation_id: 'd-9' });
        expect((await sending).ok).toBe(true);
        expect(c.model()).toMatchObject({ uploadPercent: null, slowUpload: '' });
        expect(vi.getTimerCount()).toBe(0);
    });

    it('shows the calm note when no progress event arrives at all, without a percentage for unknown sizes', async () => {
        vi.useFakeTimers();
        const { attempts, uploadFile } = pendingUploads();
        const { c, sending } = await fileSending(uploadFile);
        vi.advanceTimersByTime(9_999);
        expect(c.model().slowUpload).toBe('');
        vi.advanceTimersByTime(1);
        expect(c.model().slowUpload).toBe(TEXT.slowUpload);
        emit('progress', { loaded: 10, total: 0, lengthComputable: false });
        expect(c.model()).toMatchObject({ message: 'Aufnahme wird hochgeladen …', uploadPercent: null, slowUpload: '' });
        attempts[0].reject(new Error('timeout'));
        expect((await sending).code).toBe('no_receipt');
        expect(c.model()).toMatchObject({ message: TEXT.fileFailed, uploadPercent: null, slowUpload: '' });
        expect(vi.getTimerCount()).toBe(0);
    });

    it('starts each retry fresh and drops progress after leaving the view', async () => {
        vi.useFakeTimers();
        const { attempts, uploadFile } = pendingUploads();
        const { c, sending } = await fileSending(uploadFile);
        emit('progress', { loaded: 90, total: 100, lengthComputable: true });
        attempts[0].reject(new Error('error'));
        expect((await sending).code).toBe('no_receipt');
        const retry = c.sendFile();
        expect(c.model()).toMatchObject({ message: TEXT.uploading, uploadPercent: null });
        emit('progress', { loaded: 20, total: 100, lengthComputable: true });
        expect(c.model().uploadPercent).toBe(20);
        await c.dispose();
        emit('progress', { loaded: 75, total: 100, lengthComputable: true });
        vi.advanceTimersByTime(10_000);
        expect(c.model()).toMatchObject({ uploadPercent: null, slowUpload: '' });
        expect(vi.getTimerCount()).toBe(0);
        attempts[1].resolve({ dictation_id: 'd-9' });
        expect((await retry).code).toBe('stale');
    });

    it('tracks the microphone take upload the same way', async () => {
        vi.useFakeTimers();
        let finish;
        const rec = recorder(() => new Promise((resolve) => { finish = resolve; }));
        const { c } = make({ recorder: rec });
        await toReview(c);
        const sending = c.send();
        emit('loadstart', { loaded: 0, total: 200, lengthComputable: true });
        emit('progress', { loaded: 120, total: 200, lengthComputable: true });
        expect(c.model()).toMatchObject({ phase: 'sending', message: 'Aufnahme wird hochgeladen …', uploadPercent: 60, waitKind: 'uploading' });
        expect(await c.send()).toEqual({ ok: false, code: 'invalid_phase' });
        expect(c.model().uploadPercent).toBe(60);
        vi.advanceTimersByTime(10_000);
        expect(c.model().slowUpload).toBe(TEXT.slowUpload);
        finish({ id: 'rec-1' });
        expect((await sending).ok).toBe(true);
        expect(c.model()).toMatchObject({ uploadPercent: null, slowUpload: '' });
        expect(vi.getTimerCount()).toBe(0);
    });

    it('shows the percentage and the note in the status line, with the calm clinic wait spinner', () => {
        expect(RECORDING_TEMPLATE).toContain('data-testid="upload-percent"');
        expect(RECORDING_TEMPLATE).toContain('data-testid="upload-slow"');
        expect(RECORDING_TEMPLATE).toContain('clinic-ki-wait--recorder');
        expect(RECORDING_TEMPLATE).toContain('data-clinic-icon="loading"');
        expect(RECORDING_TEMPLATE).toContain('class="cl-spin"');
        expect(RECORDING_TEMPLATE).not.toMatch(/animate-spin|fa-circle-notch|fa-spinner/);
    });
});
