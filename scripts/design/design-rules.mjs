/**
 * Gemeinsame Regeln von design-lint.mjs und design-tokens.mjs.
 * Zeilenbasierte Vorprüfung, kein Parser: Kommentarzeilen werden übersprungen,
 * Anker-/Referenz-Hashes (href="#abc", url(#id)) zählen nicht als Hexfarbe.
 * Einzige Tokenquelle: static/css/tokens.css.
 */
import path from 'node:path';

export const TOKEN_FILE = 'static/css/tokens.css';

const HUES = 'slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose';
const PREFIXES = 'bg|text|border|ring|fill|stroke|from|via|to|divide|outline|shadow|decoration|accent|caret|placeholder';
const LAYOUT_PROP = '(?:padding|margin)(?:-(?:top|right|bottom|left|inline|block)(?:-start|-end)?)?|gap|row-gap|column-gap';
const RADIUS_PROP = 'border-(?:(?:top|bottom|start|end)-(?:left|right|start|end)-)?radius';
const UNIT = '(?<![\\w.])\\d*\\.?\\d+(?:px|rem|em)\\b';

const CSS = ['.css'];
const MARKUP = ['.html', '.vue', '.js', '.mjs'];
const ALL = [...CSS, ...MARKUP];

/** id, Muster, Dateiendungen, in denen die Regel gilt. */
export const RULES = [
  { id: 'raw-hex', re: /(?<![\w&])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b/, ext: ALL },
  { id: 'raw-color-fn', re: /\b(?:rgba?|hsla?|oklch|oklab|lab|lch|color-mix)\(/, ext: ALL },
  { id: 'tailwind-palette', re: new RegExp(`\\b(?:${PREFIXES})-(?:${HUES})-\\d{2,3}\\b`), ext: MARKUP },
  { id: 'tailwind-arbitrary', re: /\b[a-z-]+-\[[^\]]*(?:#|px|rem|em|rgb|hsl)[^\]]*\]/, ext: MARKUP },
  { id: 'important', re: /!important/, ext: ALL },
  { id: 'inline-style', re: /\bstyle\s*=\s*["'{]/, ext: MARKUP },
  { id: 'gradient', re: /\b(?:linear|radial|conic)-gradient\(|\bbg-gradient-to-/, ext: ALL },
  { id: 'backdrop-blur', re: /backdrop-filter|\bbackdrop-blur/, ext: ALL },
  { id: 'raw-radius', re: new RegExp(`(?:^|[\\s;{])(?:${RADIUS_PROP})\\s*:[^;}]*${UNIT}`), ext: CSS },
  { id: 'raw-spacing', re: new RegExp(`(?:^|[\\s;{])(?:${LAYOUT_PROP})\\s*:[^;}]*${UNIT}`), ext: CSS },
  { id: 'raw-font-size', re: new RegExp(`(?:^|[\\s;{])font-size\\s*:[^;}]*${UNIT}`), ext: CSS },
];

/** Regeln, die design-tokens.mjs je Datei zählt (nur Werte, die in tokens.css gehören). */
export const TOKEN_RULE_IDS = ['raw-hex', 'raw-color-fn', 'raw-radius', 'raw-spacing', 'raw-font-size'];

export function isCommentOnly(line) {
  const t = line.trim();
  return t.startsWith('/*') || t.startsWith('*') || t.startsWith('//') || t.startsWith('<!--');
}

function neutralise(line) {
  return line
    .replace(/\b(?:href|src|action|formaction|for|id|xlink:href|data-[\w-]+|aria-[\w-]+)\s*=\s*(["'])#[^"']*\1/g, '')
    .replace(/url\(\s*["']?#[^)]*\)/g, '');
}

export function matchRules(file, line, only) {
  if (isCommentOnly(line)) return [];
  const ext = path.extname(file);
  const text = neutralise(line);
  return RULES.filter(r => (!only || only.includes(r.id)) && r.ext.includes(ext) && r.re.test(text)).map(r => r.id);
}

/** Verweise auf Tokens (--ui-*, --brand-*), die tokens.css nicht definiert. */
export function undefinedTokenRefs(line, defined) {
  if (isCommentOnly(line)) return [];
  const refs = [...line.matchAll(/var\(\s*(--(?:ui|brand)-[\w-]+)/g)].map(m => m[1]);
  return refs.filter(name => !defined.has(name));
}

export function definedTokens(cssText) {
  return new Set([...cssText.matchAll(/^\s*(--[\w-]+)\s*:/gm)].map(m => m[1]));
}

export function option(argv, name) {
  const values = argv.filter(v => v.startsWith(`--${name}=`));
  if (values.length > 1) throw new Error(`Option mehrfach angegeben: ${name}`);
  return values.length ? values[0].slice(name.length + 3) : undefined;
}

export function needed(test, message) { if (!test) throw new Error(message); }

export const EXIT = { passed: 0, failed: 1, blocked: 2, not_applicable: 3 };
