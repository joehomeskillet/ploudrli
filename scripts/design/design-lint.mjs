/**
 * Ploudrli Diff-Lint (CC-04). Prüft nur Zeilen, die gegenüber einer ausdrücklich übergebenen
 * Basis hinzukommen: geänderte getrackte Dateien (committed und Arbeitskopie) und neue,
 * ungetrackte Dateien (ganz).
 *
 *   node scripts/design/design-lint.mjs [--config=scripts/design/lint.config.json] [--base=fork/dev]
 *
 * Basis: --base, sonst DESIGN_INTEGRATION_BASE, sonst fork/dev. Refs unter origin/ und "main"
 * werden abgewiesen (origin ist die schreibgeschützte Speakr-Quelle).
 * Ausnahmen: nur über design-exceptions.json (id, file, ruleIds, reason, sourceDecision). Im Code
 * steht lediglich "design-lint-ignore: <id>"; ein freier Begründungstext zählt nicht.
 * Exit: 0 bestanden, 1 Befunde, 2 blocked (Konfiguration/Basis/Git), 3 nichts zu prüfen
 * (nicht anwendbar, kein PASS).
 */
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { EXIT, TOKEN_FILE, matchRules, needed, option } from './design-rules.mjs';

const DEFAULT_BASE = 'fork/dev';
const DEFAULT_CONFIG = 'scripts/design/lint.config.json';
const IGNORE = /design-lint-ignore:\s*([A-Za-z0-9_-]+)(?![A-Za-z0-9_-])(.*)$/;

function git(args) {
  return execFileSync('git', args, { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024, stdio: ['ignore', 'pipe', 'pipe'] });
}

function forbiddenBase(base) {
  return /^(?:refs\/remotes\/)?origin(?:\/|$)/.test(base) || /^(?:refs\/heads\/)?(?:main|master)$/.test(base);
}

function loadConfig(argv) {
  const configPath = option(argv, 'config') || DEFAULT_CONFIG;
  needed(fs.existsSync(configPath), `Konfiguration fehlt: ${configPath}`);
  const cfg = JSON.parse(fs.readFileSync(path.resolve(configPath), 'utf8'));
  needed(cfg.version === 1 && cfg.readyForExecution === true, 'Konfiguration nicht bereit (version 1, readyForExecution).');
  needed(Array.isArray(cfg.tokenFiles) && cfg.tokenFiles.length === 1 && cfg.tokenFiles[0] === TOKEN_FILE,
    `Genau eine Tokenquelle zulässig: ${TOKEN_FILE}`);
  needed(Array.isArray(cfg.uiRoots) && cfg.uiRoots.length > 0, 'uiRoots fehlen.');
  needed(Array.isArray(cfg.extensions) && cfg.extensions.length > 0, 'extensions fehlen.');
  needed(typeof cfg.inventoryEvidence === 'string' && cfg.inventoryEvidence.trim(), 'Inventarnachweis fehlt.');
  needed(typeof cfg.exceptionsFile === 'string' && fs.existsSync(cfg.exceptionsFile),
    'Ausnahmeregister fehlt (leere Liste ist zulässig).');
  const exceptions = JSON.parse(fs.readFileSync(cfg.exceptionsFile, 'utf8'));
  needed(Array.isArray(exceptions), 'Ausnahmeregister muss eine Liste sein.');
  for (const e of exceptions) {
    needed(e.id && e.file && Array.isArray(e.ruleIds) && e.ruleIds.length && e.reason && e.sourceDecision,
      `Unvollständiger Registereintrag: ${JSON.stringify(e.id)}`);
  }
  return { cfg, exceptions, configPath };
}

function main(argv) {
  const { cfg, exceptions } = loadConfig(argv);
  const requestedBase = option(argv, 'base') || process.env.DESIGN_INTEGRATION_BASE || DEFAULT_BASE;
  needed(!forbiddenBase(requestedBase), `Basis nicht zulässig: ${requestedBase} (nie origin/*, nie main/master).`);
  const root = git(['rev-parse', '--show-toplevel']).trim();
  needed(fs.realpathSync(process.cwd()) === fs.realpathSync(root), 'Aus der Worktree-Wurzel starten.');
  let baseCommit, mergeBase;
  try {
    baseCommit = git(['rev-parse', '--verify', `${requestedBase}^{commit}`]).trim();
    mergeBase = git(['merge-base', baseCommit, 'HEAD']).trim();
  } catch { throw new Error(`Basis ${requestedBase} nicht auflösbar oder ohne Merge-Base.`); }

  const excluded = cfg.excludes || [];
  const inScope = file => cfg.uiRoots.some(p => file === p || file.startsWith(`${p.replace(/\/$/, '')}/`))
    && cfg.extensions.includes(path.extname(file))
    && !excluded.some(x => file === x || file.startsWith(x.endsWith('/') ? x : `${x}/`) || file.endsWith(x));
  const tracked = git(['diff', '--no-renames', '--name-only', '-z', '--diff-filter=ACMR', mergeBase, '--'])
    .split('\0').filter(Boolean).filter(inScope);
  const untracked = git(['ls-files', '--others', '--exclude-standard', '-z'])
    .split('\0').filter(Boolean).filter(inScope);
  const files = [...new Set([...tracked, ...untracked])].sort();
  const findings = [], suppressions = [], tokenChanges = [];
  const usedIgnores = new Set();
  let scannedAddedLines = 0;

  const scan = (file, line, text) => {
    scannedAddedLines++;
    if (cfg.tokenFiles.includes(file)) { tokenChanges.push({ file, line }); return; }
    const matches = matchRules(file, text);
    const marker = text.match(IGNORE);
    let entry;
    if (marker) {
      entry = exceptions.find(e => e.id === marker[1] && e.file === file);
      suppressions.push({ file, line, id: marker[1], registryMatched: Boolean(entry), matchedRules: matches });
      if (!entry) {
        findings.push({ file, line, rule: 'unregistered-ignore', detail: `Kein Registereintrag ${marker[1]} für ${file}.` });
      } else {
        usedIgnores.add(entry.id);
        if (!matches.some(id => entry.ruleIds.includes(id))) {
          findings.push({ file, line, rule: 'unused-ignore', detail: `${entry.id} deckt keine Regel dieser Zeile ab.` });
        }
      }
    }
    for (const rule of matches) {
      if (entry && entry.ruleIds.includes(rule)) continue;
      findings.push({ file, line, rule, text: text.trim().slice(0, 180) });
    }
  };

  for (const file of files) {
    if (untracked.includes(file)) {
      fs.readFileSync(file, 'utf8').split(/\r?\n/).forEach((text, i) => scan(file, i + 1, text));
      continue;
    }
    // Der minimale Diff hält bei grossen Löschungen mehr unveränderte Zeilen im Kontext.
    // -U0: jede Hunk-Kopfzeile nennt die erste neue Zeilennummer, "+"-Zeilen zählen fortlaufend.
    const diff = git(['diff', '--no-renames', '--no-ext-diff', '--no-color', '--diff-algorithm=minimal',
      '--unified=0', mergeBase, '--', file]);
    let newLine = 0, inHunk = false;
    for (const row of diff.split('\n')) {
      const hunk = row.match(/^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@/);
      if (hunk) { newLine = Number(hunk[1]); inHunk = true; continue; }
      if (!inHunk || row.startsWith('\\')) continue;
      if (row.startsWith('+')) { scan(file, newLine, row.replace(/\r$/, '').slice(1)); newLine++; }
    }
  }

  const status = !files.length || !scannedAddedLines ? 'not_applicable' : findings.length ? 'failed' : 'passed';
  const report = {
    status, requestedBase, baseCommit, mergeBase, files, scannedAddedLines, findings, suppressions, tokenChanges,
    inventoryEvidence: cfg.inventoryEvidence,
    scope: 'zeilenbasierte Vorprüfung neuer Zeilen; kein Kontext-/Komponentenparser, ersetzt weder design-tokens noch design_audit',
  };
  if (cfg.outFile) {
    fs.mkdirSync(path.dirname(path.resolve(cfg.outFile)), { recursive: true });
    fs.writeFileSync(cfg.outFile, JSON.stringify(report, null, 2));
  }
  for (const f of findings) console.log(`${f.file}:${f.line} ${f.rule}${f.text ? '  ' + f.text : f.detail ? '  ' + f.detail : ''}`);
  console.log(JSON.stringify({ status, base: requestedBase, mergeBase, files: files.length, scannedAddedLines,
    findings: findings.length, suppressions: suppressions.length, report: cfg.outFile || null }));
  process.exitCode = EXIT[status];
}

try { main(process.argv.slice(2)); }
catch (error) {
  console.error(JSON.stringify({ status: 'blocked', passed: false, detail: String(error.message || error) }));
  process.exitCode = EXIT.blocked;
}
