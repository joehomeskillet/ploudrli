/**
 * Tokenprüfung (CC-04): Farben, Radien, Abstände und Schriftgrössen gehören nach static/css/tokens.css.
 * Gezählt wird je CSS-Datei (Zeilen mit hartem Wert, Verweise auf nicht definierte --ui-/--brand-Tokens).
 * Bestehende Abweichungen stehen in scripts/design/token-baseline.json (Altlast, dokumentiert);
 * die Prüfung scheitert, sobald eine Datei mehr Treffer hat als die Baseline oder eine neue Datei
 * Treffer enthält. Sinkende Zahlen sind kein Fehler, werden aber gemeldet (Baseline verkleinern).
 *
 *   node scripts/design/design-tokens.mjs [--config=scripts/design/token.config.json]
 *   node scripts/design/design-tokens.mjs --write-baseline     (nur bewusst, schreibt die Baseline neu)
 *
 * Exit: 0 bestanden, 1 Verstösse, 2 blocked (Konfiguration/Baseline fehlt, nichts geprüft).
 */
import fs from 'node:fs';
import path from 'node:path';
import { EXIT, TOKEN_FILE, TOKEN_RULE_IDS, definedTokens, matchRules, needed, option, undefinedTokenRefs } from './design-rules.mjs';

const DEFAULT_CONFIG = 'scripts/design/token.config.json';

function walk(dir) {
  const out = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walk(p));
    else if (entry.name.endsWith('.css')) out.push(p.split(path.sep).join('/'));
  }
  return out;
}

function count(files, defined) {
  const result = {};
  for (const file of files) {
    const counts = {};
    fs.readFileSync(file, 'utf8').split(/\r?\n/).forEach(line => {
      for (const id of matchRules(file, line, TOKEN_RULE_IDS)) counts[id] = (counts[id] || 0) + 1;
      const refs = undefinedTokenRefs(line, defined);
      if (refs.length) counts['undefined-token'] = (counts['undefined-token'] || 0) + 1;
    });
    if (Object.keys(counts).length) result[file] = counts;
  }
  return result;
}

function main(argv) {
  const configPath = option(argv, 'config') || DEFAULT_CONFIG;
  needed(fs.existsSync(configPath), `Konfiguration fehlt: ${configPath}`);
  const cfg = JSON.parse(fs.readFileSync(configPath, 'utf8'));
  needed(cfg.version === 1 && cfg.readyForExecution === true, 'Konfiguration nicht bereit.');
  needed(cfg.tokenFile === TOKEN_FILE && fs.existsSync(cfg.tokenFile), `Tokenquelle fehlt: ${TOKEN_FILE}`);
  needed(Array.isArray(cfg.cssRoots) && cfg.cssRoots.length > 0, 'cssRoots fehlen.');
  needed(typeof cfg.baselineFile === 'string' && cfg.baselineFile, 'baselineFile fehlt.');
  const defined = definedTokens(fs.readFileSync(cfg.tokenFile, 'utf8'));
  needed(defined.size > 0, 'tokens.css definiert keine Tokens.');
  const excluded = new Set([cfg.tokenFile, ...(cfg.excludes || [])]);
  const files = cfg.cssRoots.flatMap(root => {
    needed(fs.existsSync(root), `CSS-Wurzel fehlt: ${root}`);
    return walk(root);
  }).filter(f => !excluded.has(f)).sort();
  needed(files.length > 0, 'Keine CSS-Dateien gefunden; PASS ist unzulässig.');
  const actual = count(files, defined);

  if (argv.includes('--write-baseline')) {
    const doc = { version: 1, description: cfg.baselineDescription, tokenFile: cfg.tokenFile,
      scannedFiles: files.length, files: actual };
    fs.writeFileSync(cfg.baselineFile, JSON.stringify(doc, null, 2) + '\n');
    console.log(JSON.stringify({ status: 'baseline_written', baseline: cfg.baselineFile, scannedFiles: files.length,
      filesWithFindings: Object.keys(actual).length }));
    return;
  }
  needed(fs.existsSync(cfg.baselineFile), `Baseline fehlt: ${cfg.baselineFile} (bewusst mit --write-baseline erzeugen).`);
  const baseline = JSON.parse(fs.readFileSync(cfg.baselineFile, 'utf8'));
  needed(baseline.version === 1 && baseline.files && typeof baseline.files === 'object', 'Baseline ungültig.');

  const violations = [], improvements = [];
  for (const [file, counts] of Object.entries(actual)) {
    for (const [rule, n] of Object.entries(counts)) {
      const allowed = baseline.files[file]?.[rule] ?? 0;
      if (n > allowed) violations.push({ file, rule, count: n, baseline: allowed });
      else if (n < allowed) improvements.push({ file, rule, count: n, baseline: allowed });
    }
  }
  for (const [file, counts] of Object.entries(baseline.files)) {
    for (const [rule, allowed] of Object.entries(counts)) {
      if (!(actual[file]?.[rule])) improvements.push({ file, rule, count: 0, baseline: allowed });
    }
  }
  const status = violations.length ? 'failed' : 'passed';
  for (const v of violations) console.log(`${v.file} ${v.rule}: ${v.count} > Baseline ${v.baseline}`);
  console.log(JSON.stringify({ status, scannedFiles: files.length, definedTokens: defined.size,
    violations: violations.length, improvements: improvements.length, baseline: cfg.baselineFile }));
  process.exitCode = EXIT[status];
}

try { main(process.argv.slice(2)); }
catch (error) {
  console.error(JSON.stringify({ status: 'blocked', passed: false, detail: String(error.message || error) }));
  process.exitCode = EXIT.blocked;
}
