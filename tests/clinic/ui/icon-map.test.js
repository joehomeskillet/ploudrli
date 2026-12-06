import { readFileSync, readdirSync } from 'node:fs';
import { join, relative } from 'node:path';
import { describe, expect, it } from 'vitest';

const root = new URL('../../../', import.meta.url);
const read = (file) => readFileSync(new URL(file, root), 'utf8');
const css = 'static/css/clinic-icons.css';

function* sources(directory) {
    for (const entry of readdirSync(new URL(directory, root), { recursive: true, withFileTypes: true })) {
        if (!entry.isFile() || !/\.(?:js|html|css)$/.test(entry.name) || entry.name === 'tailwind.css') continue;
        const path = relative(root.pathname, join(entry.parentPath ?? entry.path, entry.name));
        yield [path, read(path)];
    }
}

function registry() {
    return [...read(css).matchAll(/^\/\* Lucide: ([\w-]+) \*\/\s*\[data-clinic-icon="([\w-]+)"\] \{ --clinic-glyph: url\("([^"]+)"\); \}/gm)]
        .map(([, lucide, meaning, glyph]) => ({ meaning, lucide, glyph }));
}

const indirect = {
    'compose-correction.js': ['name'],
    'compose-live.js': ['LIVE_ICON_KEYS[a.id]'],
    'compose-output.js': ['t.icon'],
    'compose-recording.js': ['purposeIcons[type.id]', 'icons.pause', 'icons.resume', 'icons.stop'],
    'compose-recordings.js': ['r.typeIcon', 'r.processingIcon'],
    'compose-worklist.js': ['c.sortMark(col.key)'],
    'private-recording-view.js': ['icon'],
    // AdminListState: the caller passes a literal key (compose-devices-model.js: empty, no-match).
    'admin-list.js': ['icon'],
    'opencloud-save-dialog.js': ['markGlyph', 'kindIcon(s.targetKind)', "s.here ? 'folder' : kindIcon(item.kind)"],
    '_queue.html': ['item.view.mark.icon'],
    'asr-editor-pane.html': ['item.icon'],
};
const marks = {
    'account.html': ['fa-github'],
    'system-audio-help-modal.html': ['fa-apple', 'fa-windows', 'fa-linux'],
    'recording-sheets.html': ['fa-history'], // Legacy metadata identifier, not a rendered class.
    'classic.css': ['fa-exclamation-circle', 'fa-star', 'fa-inbox'], // Legacy row selectors.
    'focus.css': ['fa-calendar-alt', 'fa-users'], // Legacy row selectors.
};
const diagrams = {
    'detail-playback-ui.js': /:viewBox="'0 ' \+ \(-extent/,
    'correction-waveform-ui.js': /role="img" :aria-label="LABELS.waveform"/,
};
const additionalSources = [
    'static/js/modules/utils/queue-view.js',
    'static/js/modules/asr-editor/pane.js',
];

function literalChoices(binding) {
    return [...binding.matchAll(/(?:\?|:|\|\|)\s*'([\w-]+)'/g)].map(([, key]) => key);
}

describe('Klinik-Icon-Karte', () => {
    it('weist jeder Bedeutung genau ein Lucide-Symbol zu und dokumentiert die Zuordnung', () => {
        const entries = registry();
        expect(entries.length).toBeGreaterThan(0);
        for (const field of ['meaning', 'lucide', 'glyph']) {
            expect(new Set(entries.map((entry) => entry[field])).size, field).toBe(entries.length);
        }
        expect([...read(css).matchAll(/^\[data-clinic-icon="/gm)]).toHaveLength(entries.length);
        const document = read('docs/design/ICON_MAP.md');
        const documented = [...document.matchAll(/^\| `([\w-]+)` \| `([\w-]+)` \| [^|]+ \|$/gm)]
            .map(([, meaning, lucide]) => [meaning, lucide]);
        expect(documented.sort()).toEqual(entries.map(({ meaning, lucide }) => [meaning, lucide]).sort());
    });

    it('erkennt unbekannte semantische Schlüssel in JavaScript, Templates und CSS', () => {
        const icons = new Set(registry().map(({ meaning }) => meaning));
        const invalid = [];
        const input = ['static/js/clinic', 'templates', 'static/css'].flatMap((directory) => [...sources(directory)])
            .concat(additionalSources.map((path) => [path, read(path)]));
        for (const [path, original] of input) {
            if (path === css) continue;
            const name = path.split('/').at(-1);
            const source = original.replace(/\/\*[\s\S]*?\*\/|<!--[\s\S]*?-->|\{#[\s\S]*?#\}/g, '');
            const check = (key) => { if (!icons.has(key)) invalid.push(`${path}: ${key}`); };
            for (const [, , value] of source.matchAll(/(?<!:)\bdata-clinic-icon\s*=\s*(["'])(.*?)\1/g)) {
                if (value === '{{ icon }}' && name === '_empty.html') continue;
                if (value.startsWith('${') && name === 'account.html') {
                    for (const key of literalChoices(value)) check(key);
                } else {
                    check(value);
                }
            }
            for (const [, , key] of source.matchAll(/<ClinicUiIcon\s+name\s*=\s*(["'])(.*?)\1/g)) check(key);
            for (const [, , binding] of source.matchAll(/(?::data-clinic-icon|<ClinicUiIcon\s+:name)\s*=\s*(["'])(.*?)\1/g)) {
                const choices = literalChoices(binding);
                if (!choices.length && !indirect[name]?.includes(binding)) invalid.push(`${path}: unaufgelöstes Icon ${binding}`);
                for (const key of choices) check(key);
            }
            for (const [, key] of source.matchAll(/\bicon:\s*'([\w-]+)'/g)) check(key);
            for (const [, key] of source.matchAll(/\bicon='([\w-]+)'/g)) check(key);
            for (const [, key] of source.matchAll(/\b(fa-[a-z-]+)\b/g)) {
                if (key !== 'fa-spin' && !marks[name]?.includes(key)) invalid.push(`${path}: ${key}`);
            }
            if (path.endsWith('.css')) continue;
            for (const [tag] of source.matchAll(/<svg\b(?:[^>"']|"[^"]*"|'[^']*')+>/g)) {
                if (!tag.includes('data-clinic-icon=') && !diagrams[name]?.test(tag)) invalid.push(`${path}: freies SVG`);
            }
        }
        for (const [name, block] of [['recordings-ui.js', 'RECORDING_TYPE_ICON_KEYS'], ['recordings-ui.js', 'RECORDER_ICON_KEYS']]) {
            const map = read(`static/js/clinic/${name}`).match(new RegExp(`${block} = Object\\.freeze\\(\\{([^}]+)\\}`));
            expect(map, block).not.toBeNull();
            for (const key of literalChoices(map[1])) if (!icons.has(key)) invalid.push(`${name}: ${key}`);
        }
        const cloud = read('static/js/clinic/opencloud-save-dialog.js');
        const kinds = cloud.match(/const KINDS = \{([^}]+)\}/)?.[1];
        expect(kinds).toBeDefined();
        for (const [, key] of kinds.matchAll(/\['[^']+', '([\w-]+)'\]/g)) {
            if (!icons.has(key)) invalid.push(`opencloud-save-dialog.js: ${key}`);
        }
        for (const [file, pattern] of [
            ['opencloud-save-dialog.js', /const (?:kindIcon|markGlyph) = ([^\n]+)/g],
            ['login-ui.js', /icon\.dataset\.clinicIcon = ([^\n]+)/g],
            ['recordings-ui.js', /processingIcon: ([\s\S]+?),\s*processingDetail/g],
            ['compose-worklist.js', /const sortMark =([^}]+)\}/g],
        ]) {
            for (const [, expression] of read(`static/js/clinic/${file}`).matchAll(pattern)) {
                for (const key of literalChoices(expression)) if (!icons.has(key)) invalid.push(`${file}: ${key}`);
            }
        }
        expect(invalid).toEqual([]);
    });
});
