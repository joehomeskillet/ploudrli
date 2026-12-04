import { describe, expect, it, beforeEach, afterEach } from 'vitest';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const TOKENS = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../scripts/design/design-tokens.mjs');
let dir;
const put = (rel, text) => {
    fs.mkdirSync(path.dirname(path.join(dir, rel)), { recursive: true });
    fs.writeFileSync(path.join(dir, rel), text);
};
function run(...args) {
    const r = spawnSync('node', [TOKENS, '--config=scripts/design/token.config.json', ...args], { cwd: dir, encoding: 'utf8' });
    const out = (r.stdout.trim() || r.stderr.trim()).split('\n');
    return { code: r.status, summary: JSON.parse(out.at(-1)), lines: out.slice(0, -1) };
}
const baseline = files => put('scripts/design/token-baseline.json', JSON.stringify({ version: 1, files }));

beforeEach(() => {
    dir = fs.mkdtempSync(path.join(os.tmpdir(), 'design-tokens-'));
    put('scripts/design/token.config.json', JSON.stringify({
        version: 1, readyForExecution: true, tokenFile: 'static/css/tokens.css', cssRoots: ['static/css'],
        excludes: ['static/css/tailwind.css'], baselineFile: 'scripts/design/token-baseline.json' }));
    put('static/css/tokens.css', ':root {\n  --ui-text: #183237;\n  --ui-radius-sm: 8px;\n  --ui-space-2: 8px;\n}\n');
    put('static/css/tailwind.css', '.x { color: #fff; }\n');
});
afterEach(() => fs.rmSync(dir, { recursive: true, force: true }));

describe('design-tokens', () => {
    it('besteht bei sauberem CSS ohne Baseline-Einträge', () => {
        put('static/css/app.css', '.a { color: var(--ui-text); padding: var(--ui-space-2); }\n');
        baseline({});
        const r = run();
        expect(r.code).toBe(0);
        expect(r.summary.status).toBe('passed');
    });

    it('akzeptiert dokumentierte Altlast bis zur Baseline-Zahl', () => {
        put('static/css/app.css', '.a { color: #112233; }\n.b { border-radius: 8px; }\n');
        baseline({ 'static/css/app.css': { 'raw-hex': 1, 'raw-radius': 1 } });
        expect(run().code).toBe(0);
    });

    it('scheitert bei einem zusätzlichen harten Wert über der Baseline', () => {
        put('static/css/app.css', '.a { color: #112233; }\n.b { color: #445566; }\n');
        baseline({ 'static/css/app.css': { 'raw-hex': 1 } });
        const r = run();
        expect(r.code).toBe(1);
        expect(r.lines).toEqual(['static/css/app.css raw-hex: 2 > Baseline 1']);
    });

    it('scheitert bei neuer Datei mit hartem Wert', () => {
        put('static/css/app.css', '.a { color: var(--ui-text); }\n');
        put('static/css/new.css', '.a { padding: 12px; }\n');
        baseline({});
        const r = run();
        expect(r.code).toBe(1);
        expect(r.lines[0]).toMatch(/new\.css raw-spacing/);
    });

    it('scheitert bei Verweis auf ein nicht definiertes Token', () => {
        put('static/css/app.css', '.a { color: var(--ui-gibt-es-nicht); }\n');
        baseline({});
        const r = run();
        expect(r.code).toBe(1);
        expect(r.lines[0]).toMatch(/undefined-token/);
    });

    it('nimmt tokens.css und tailwind.css aus der Prüfung', () => {
        put('static/css/app.css', '.a { color: var(--ui-text); }\n');
        baseline({});
        expect(run().summary.scannedFiles).toBe(1);
    });

    it('meldet sinkende Zahlen als Verbesserung, nicht als Fehler', () => {
        put('static/css/app.css', '.a { color: var(--ui-text); }\n');
        baseline({ 'static/css/app.css': { 'raw-hex': 3 } });
        const r = run();
        expect(r.code).toBe(0);
        expect(r.summary.improvements).toBe(1);
    });

    it('blockiert ohne Baseline', () => {
        put('static/css/app.css', '.a { color: var(--ui-text); }\n');
        const r = run();
        expect(r.code).toBe(2);
        expect(r.summary.status).toBe('blocked');
    });

    it('blockiert ohne Tokenquelle', () => {
        fs.rmSync(path.join(dir, 'static/css/tokens.css'));
        baseline({});
        expect(run().code).toBe(2);
    });

    it('blockiert, wenn keine CSS-Datei geprüft wurde (kein leeres PASS)', () => {
        baseline({});
        const r = run();
        expect(r.code).toBe(2);
        expect(r.summary.detail).toMatch(/Keine CSS-Dateien/);
    });

    it('blockiert ohne Konfiguration', () => {
        const r = spawnSync('node', [TOKENS, '--config=nix.json'], { cwd: dir, encoding: 'utf8' });
        expect(r.status).toBe(2);
    });
});
