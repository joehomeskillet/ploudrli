import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const read = (file) => readFileSync(new URL('../../../' + file, import.meta.url), 'utf8');

describe('ICON-02: eine Handlung, eine Stelle', () => {
    const header = read('templates/components/header-controls.html');
    const menu = header.slice(header.indexOf('data-testid="clinic-pages-menu"'), header.indexOf('data-shortcuts-help'));

    it('führt «Neue Aufnahme» nicht zusätzlich im Benutzermenü', () => {
        expect(menu).toContain('Live-Diktat');
        expect(menu).not.toContain('Neue Aufnahme');
    });

    it('zeigt «Neue Aufnahme» auf Einstellungen und Konto nur umrandet', () => {
        expect(header).toMatch(/'clinic-activity', 'clinic-settings'\]\.includes\(currentView\)/);
        expect(header).toContain("{% if clinic_admin_header or request.endpoint == 'auth.account' %} top-action--secondary{% endif %}");
    });

    it('zeigt den Arbeitsstand im Detail mit demselben Symbol wie die Listen, ohne zusätzlichen Punkt', () => {
        expect(read('static/js/clinic/compose-detail.js'))
            .toContain(`<i :data-clinic-icon="tone(c.header().axes) === 'erledigt' ? 'completed' : 'pending'" aria-hidden="true"></i>{{ axisText(c.header().axes) }}`);
        expect(read('static/css/clinic-v8.css')).toContain('.v8-ui .record-detail-heading .status::before{content:none}');
    });
});
