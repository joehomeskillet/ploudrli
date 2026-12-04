import { describe, expect, it, beforeEach, afterEach } from 'vitest';
import { execFileSync, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const LINT = path.resolve(HERE, '../../scripts/design/design-lint.mjs');
const RULES = path.resolve(HERE, '../../scripts/design/design-rules.mjs');

let repo;
const git = (...args) => execFileSync('git', args, { cwd: repo, encoding: 'utf8' });
const put = (rel, text) => {
    fs.mkdirSync(path.dirname(path.join(repo, rel)), { recursive: true });
    fs.writeFileSync(path.join(repo, rel), text);
};
const registry = entries => put('scripts/design/design-exceptions.json', JSON.stringify(entries));

function lint(...extra) {
    const run = spawnSync('node', [LINT, '--config=scripts/design/lint.config.json', ...extra],
        { cwd: repo, encoding: 'utf8' });
    const lines = run.stdout.trim().split('\n').filter(Boolean);
    const summary = run.stdout.trim() ? JSON.parse(lines.at(-1)) : JSON.parse(run.stderr.trim());
    return { code: run.status, summary, lines: lines.slice(0, -1), stderr: run.stderr };
}

beforeEach(() => {
    repo = fs.mkdtempSync(path.join(os.tmpdir(), 'design-lint-'));
    git('init', '-q', '-b', 'work');
    git('config', 'user.email', 't@example.invalid');
    git('config', 'user.name', 'test');
    put('scripts/design/lint.config.json', JSON.stringify({
        version: 1, readyForExecution: true, inventoryEvidence: 'test',
        tokenFiles: ['static/css/tokens.css'], uiRoots: ['templates', 'static/css'],
        extensions: ['.html', '.css'], excludes: ['static/css/tailwind.css'],
        exceptionsFile: 'scripts/design/design-exceptions.json',
    }));
    registry([]);
    put('static/css/tokens.css', ':root {\n  --ui-text: #183237;\n}\n');
    put('static/css/app.css', '.a {\n  color: var(--ui-text);\n}\n');
    put('templates/page.html', '<main>\n<p>x</p>\n</main>\n');
    git('add', '-A');
    git('commit', '-q', '-m', 'base');
    git('update-ref', 'refs/remotes/fork/dev', 'HEAD');
});
afterEach(() => fs.rmSync(repo, { recursive: true, force: true }));

describe('design-lint', () => {
    it('besteht bei sauberen neuen Zeilen mit Token-Verwendung', () => {
        put('static/css/app.css', '.a {\n  color: var(--ui-text);\n}\n.b {\n  padding: var(--ui-space-2);\n}\n');
        const r = lint('--base=fork/dev');
        expect(r.summary.status).toBe('passed');
        expect(r.code).toBe(0);
        expect(r.summary.scannedAddedLines).toBe(3);
    });

    it('findet harte Farbe mit korrekter Zeilennummer nach früherem Hunk', () => {
        put('static/css/app.css', '/* neu */\n.x { color: var(--ui-text); }\n.a {\n  color: var(--ui-text);\n}\n.b {\n  color: #A12A3A;\n}\n');
        const r = lint('--base=fork/dev');
        expect(r.code).toBe(1);
        expect(r.lines).toEqual([expect.stringMatching(/^static\/css\/app\.css:7 raw-hex/)]);
    });

    it('ändert Zeilennummern nicht durch Löschungen', () => {
        put('static/css/app.css', '.a {\n}\n.c {\n  background: rgb(1, 2, 3);\n}\n');
        const r = lint('--base=fork/dev');
        expect(r.lines).toEqual([expect.stringMatching(/^static\/css\/app\.css:4 raw-color-fn/)]);
    });

    it('behält eine unveränderte Altlast im Kontext und meldet die neue Zeile', () => {
        const repeated = '.a { margin: 0; }\n';
        const legacy = '.legacy { padding: 9px; }\n';
        const moved = '.c { margin: 0; }\n';
        put('static/css/app.css', repeated + legacy + repeated + moved);
        git('add', 'static/css/app.css');
        git('commit', '-q', '-m', 'CSS-Altbestand');
        git('update-ref', 'refs/remotes/fork/dev', 'HEAD');
        git('config', 'diff.algorithm', 'histogram');

        put('static/css/app.css', repeated + moved + legacy + repeated + '.new { margin: 5px; }\n');
        const r = lint('--base=fork/dev');
        expect(r.code).toBe(1);
        expect(r.lines).toEqual([expect.stringMatching(/^static\/css\/app\.css:5 raw-spacing/)]);
    });

    it('erfasst neue ungetrackte Dateien', () => {
        put('templates/new.html', '<div>\n<button style="border-radius: 6px">x</button>\n</div>\n');
        const r = lint('--base=fork/dev');
        expect(r.code).toBe(1);
        expect(r.summary.files).toBe(1);
        expect(r.lines.some(l => l.startsWith('templates/new.html:2 inline-style'))).toBe(true);
    });

    it('erfasst committete Änderungen seit der Basis', () => {
        put('static/css/app.css', '.a {\n  border-radius: 6px;\n}\n');
        git('add', '-A');
        git('commit', '-q', '-m', 'work');
        const r = lint('--base=fork/dev');
        expect(r.code).toBe(1);
        expect(r.lines).toEqual([expect.stringMatching(/app\.css:2 raw-radius/)]);
    });

    it('meldet harte Abstände und Radien, nicht aber var()-Verwendung', () => {
        put('static/css/app.css', '.a { padding: 12px; }\n.b { margin: var(--ui-space-2) 0; }\n.c { border-top-left-radius: 8px; }\n');
        const r = lint('--base=fork/dev');
        expect(r.lines.map(l => l.split(' ')[1]).sort()).toEqual(['raw-radius', 'raw-spacing']);
    });

    it('lässt Änderungen in tokens.css zu und zählt sie nicht als Befund', () => {
        put('static/css/tokens.css', ':root {\n  --ui-text: #183237;\n  --ui-new: #112233;\n}\n');
        const r = lint('--base=fork/dev');
        expect(r.summary.status).toBe('passed');
        expect(r.summary.files).toBe(1);
    });

    it('übergeht Anker-Hashes und Kommentarzeilen', () => {
        put('templates/page.html', '<main>\n<p>x</p>\n<a href="#abc">a</a>\n<!-- #ff0000 -->\n</main>\n');
        expect(lint('--base=fork/dev').summary.status).toBe('passed');
    });

    describe('Ausnahmen', () => {
        const hexLine = '.a { color: #A12A3A; } /* design-lint-ignore: LOGO-1 */\n';

        it('weist ein Ignore ohne Registereintrag ab (Befund bleibt zusätzlich)', () => {
            put('static/css/app.css', hexLine);
            const r = lint('--base=fork/dev');
            expect(r.code).toBe(1);
            expect(r.lines.some(l => l.includes('unregistered-ignore'))).toBe(true);
            expect(r.lines.some(l => l.includes('raw-hex'))).toBe(true);
        });

        it('nimmt ein Ignore mit freiem Begründungstext nicht als Registereintrag', () => {
            put('static/css/app.css', '.a { color: #A12A3A; } /* design-lint-ignore: weil wir wollen */\n');
            expect(lint('--base=fork/dev').code).toBe(1);
        });

        it('lässt eine registrierte Ausnahme für genau diese Datei und Regel zu', () => {
            registry([{ id: 'LOGO-1', file: 'static/css/app.css', ruleIds: ['raw-hex'],
                reason: 'Originalmarke', sourceDecision: 'Owner 2026-12-04' }]);
            put('static/css/app.css', hexLine);
            const r = lint('--base=fork/dev');
            expect(r.summary.status).toBe('passed');
            expect(r.summary.suppressions).toBe(1);
        });

        it('deckt keine anderen Regeln derselben Zeile ab', () => {
            registry([{ id: 'LOGO-1', file: 'static/css/app.css', ruleIds: ['raw-hex'],
                reason: 'Originalmarke', sourceDecision: 'Owner 2026-12-04' }]);
            put('static/css/app.css', '.a { color: #A12A3A; padding: 12px; } /* design-lint-ignore: LOGO-1 */\n');
            const r = lint('--base=fork/dev');
            expect(r.code).toBe(1);
            expect(r.lines).toEqual([expect.stringMatching(/raw-spacing/)]);
        });

        it('gilt nicht in einer anderen Datei', () => {
            registry([{ id: 'LOGO-1', file: 'static/css/other.css', ruleIds: ['raw-hex'],
                reason: 'Originalmarke', sourceDecision: 'Owner 2026-12-04' }]);
            put('static/css/app.css', hexLine);
            expect(lint('--base=fork/dev').code).toBe(1);
        });

        it('meldet ein Ignore ohne passenden Verstoss', () => {
            registry([{ id: 'LOGO-1', file: 'static/css/app.css', ruleIds: ['raw-hex'],
                reason: 'Originalmarke', sourceDecision: 'Owner 2026-12-04' }]);
            put('static/css/app.css', '.a { color: var(--ui-text); } /* design-lint-ignore: LOGO-1 */\n');
            const r = lint('--base=fork/dev');
            expect(r.code).toBe(1);
            expect(r.lines).toEqual([expect.stringMatching(/unused-ignore/)]);
        });

        it('blockiert bei unvollständigem Registereintrag', () => {
            registry([{ id: 'LOGO-1', file: 'static/css/app.css', ruleIds: ['raw-hex'] }]);
            put('static/css/app.css', hexLine);
            const r = lint('--base=fork/dev');
            expect(r.code).toBe(2);
            expect(r.summary.status).toBe('blocked');
        });
    });

    describe('blocked und nicht anwendbar', () => {
        it('weist origin/main als Basis ab', () => {
            git('update-ref', 'refs/remotes/origin/main', 'HEAD');
            for (const base of ['origin/main', 'origin/dev', 'main']) {
                const r = lint(`--base=${base}`);
                expect(r.code, base).toBe(2);
                expect(r.summary.status).toBe('blocked');
            }
        });

        it('blockiert bei nicht auflösbarer Basis', () => {
            const r = lint('--base=fork/gibt-es-nicht');
            expect(r.code).toBe(2);
            expect(r.summary.detail).toMatch(/nicht auflösbar/);
        });

        it('blockiert bei fehlender Konfiguration', () => {
            const run = spawnSync('node', [LINT, '--config=nix.json', '--base=fork/dev'], { cwd: repo, encoding: 'utf8' });
            expect(run.status).toBe(2);
        });

        it('blockiert, wenn die Konfiguration nicht bereit ist', () => {
            const p = path.join(repo, 'scripts/design/lint.config.json');
            const cfg = JSON.parse(fs.readFileSync(p, 'utf8'));
            fs.writeFileSync(p, JSON.stringify({ ...cfg, readyForExecution: false }));
            expect(lint('--base=fork/dev').code).toBe(2);
        });

        it('meldet nicht_anwendbar (Exit 3, kein PASS) ohne Änderungen im UI-Bereich', () => {
            put('docs/readme.txt', 'x');
            const r = lint('--base=fork/dev');
            expect(r.summary.status).toBe('not_applicable');
            expect(r.code).toBe(3);
        });

        it('standardisiert auf fork/dev und nie auf origin/main', () => {
            const r = lint();
            expect(r.summary.base).toBe('fork/dev');
        });
    });
});

describe('design-rules', () => {
    it('lädt als Modul', async () => {
        const rules = await import(RULES);
        expect(rules.matchRules('a.css', 'color: #fff;')).toEqual(['raw-hex']);
        expect(rules.matchRules('a.css', 'color: var(--ui-text);')).toEqual([]);
    });
});
