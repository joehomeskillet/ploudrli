export function liveDraftFence(position, draftId, tabId) {
    if (position?.state !== 'PAUSED' || position.dictation_id !== draftId || position.draft_id !== draftId
            || typeof position.session_id !== 'string' || !position.session_id
            || !Number.isInteger(position.generation) || position.generation < 1) return null;
    return { session_id: position.session_id, client_id: tabId, generation: position.generation };
}

export const LiveBindingStatus = {
    props: {
        draftTitle: String, speakerName: String, phase: String,
        bound: Boolean, uncertain: Boolean, busy: Boolean,
    },
    emits: ['release'],
    template: `
    <div class="live-binding-status document-context">
      <p role="status" data-testid="live-binding-status" class="live-binding-status__text">
        <strong v-if="uncertain || (bound && phase === 'stale')">Bindung nicht bestätigt: {{ draftTitle }}</strong>
        <strong v-else-if="bound">Gebunden: {{ draftTitle }}</strong>
        <strong v-else>Kein Entwurf gebunden</strong>
        <br>
        <span v-if="bound && !uncertain && phase === 'live' && !busy">Aktiv spricht: {{ speakerName || 'Sie' }}</span>
        <span v-else>Niemand spricht in diesem Browserfenster.</span>
        <br>
        <span class="live-binding-status__scope">Nur dieser Webentwurf. Andere Programme werden nicht gesteuert.</span>
      </p>
      <button v-if="bound" type="button" class="button live-binding-status__release"
              :disabled="busy" @click="$emit('release')">Bindung lösen</button>
    </div>`,
};

export const LiveBindingRule = {
    props: { draftTitle: String, ruleTitle: String, busy: Boolean, claiming: Boolean, uncertain: Boolean, stopping: Boolean },
    emits: ['change'],
    template: `
    <section class="panel live-binding-rule" aria-label="Automatisch verbinden">
        <p role="status" class="live-binding-rule__text">
            <strong>Automatisch verbinden: {{ stopping ? 'Wird ausgeschaltet …' : ruleTitle ? 'An' : 'Aus' }}</strong><br>
            <span v-if="ruleTitle">Nur für «{{ ruleTitle }}» in dieser Ansicht. Die Aufnahme startet nicht von selbst.</span>
            <span v-else-if="draftTitle && !stopping">Nur für «{{ draftTitle }}» einschalten. Die Aufnahme startet nicht von selbst.</span>
            <br>
            <span class="live-binding-rule__scope">Gilt nur für diesen Webentwurf, nicht für Fenster anderer Programme.</span>
        </p>
        <button type="button" class="button live-binding-rule__toggle" data-testid="live-automatic-binding"
                :aria-pressed="!!ruleTitle" :aria-disabled="stopping || (busy && !claiming) || (!ruleTitle && uncertain)"
                @click="!(stopping || (busy && !claiming) || (!ruleTitle && uncertain)) && $emit('change', !ruleTitle)">
            {{ ruleTitle ? 'Automatik ausschalten' : 'Automatik einschalten' }}
        </button>
    </section>`,
};
