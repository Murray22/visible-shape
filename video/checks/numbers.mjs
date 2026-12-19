// Sensor 2: numbers. Every numeric token in the rendered text, the captions and the narration must map to a
// value in docs/CLAIMS.md, allowing display rounding (6.60 shown as 6.6). Number words
// (two ... twenty, hundred) are checked the same way. "one" is treated as a pronoun and ignored, except inside a
// spoken decimal ("one point six" is 1.6). A spoken decimal ("zero point two") and "a hundred thousand" are one number each.
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {dirname, join} from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
export const CLAIMS_PATH = join(here, '..', '..', 'docs', 'CLAIMS.md');

// The explicit, minimal allow-list of numbers that are not claims. Printed on every run.
export const ALLOW_STRINGS = [
  {text: '2024/25', why: 'season label in the source stamp ("A-League 2024/25"), not a result'},
];
// Whole numbers shown as a rounded version of a claim (none now: "about 3 m" is gone). Everything else must match to its shown decimals.
export const ROUNDED_INTEGERS = [
  {shown: 16, claim: '3-minute narration says "16%" for the 16.1% of defending frames with all ten defenders detected (on screen: 16.1%)'},
  {shown: 3, claim: '3-minute narration (c25b) says "three percent" for the fill-in\'s 3.1% of held-out pairs off by more than 10 m (on screen: 3.1%)'},
  {shown: 100000, claim: '3-minute narration (c13) says "just over a hundred thousand" for the 101,367 full-view frames (on screen: 101,367)'},
];

const WORDS = {two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, thirteen: 13, fourteen: 14, fifteen: 15, twenty: 20, hundred: 100, thousand: 1000};
const WORD_RE = new RegExp(`\\b(${Object.keys(WORDS).join('|')})\\b`, 'gi');
const NUM_RE = /\d[\d,]*(?:\.\d+)?/g;
// Numbers said in words the way a script spells them out: "zero point two" (a decimal, digits read one by one) and
// "a hundred thousand" (a round scale). Read as one number each, so "zero point two" is checked as 0.2, not as "two".
const DIGITS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine'];
const INT_WORDS = {...Object.fromEntries(DIGITS.map((d, i) => [d, i])), ...WORDS};
const SPOKEN_DECIMAL_RE = new RegExp(`\\b(${Object.keys(INT_WORDS).join('|')})\\s+point((?:\\s+(?:${DIGITS.join('|')}))+)\\b`, 'gi');
const SPOKEN_SCALE_RE = new RegExp(`\\b(a|${DIGITS.slice(1).join('|')})\\s+hundred\\s+thousand\\b`, 'gi');

const decimalsOf = (tok) => (tok.includes('.') ? tok.split('.')[1].length : 0);
const toNumber = (tok) => Number(tok.replace(/,/g, ''));

/** Numeric tokens of a string: {raw, value, decimals, kind}. Allow-listed strings are removed first. */
export function tokens(text) {
  let t = text;
  for (const a of ALLOW_STRINGS) t = t.split(a.text).join(' ');
  const out = [];
  t = t.replace(SPOKEN_DECIMAL_RE, (raw, int, frac) => {
    const ds = frac.trim().split(/\s+/).map((d) => DIGITS.indexOf(d.toLowerCase()));
    out.push({raw, value: Number(`${INT_WORDS[int.toLowerCase()]}.${ds.join('')}`), decimals: ds.length, kind: 'spoken decimal'});
    return ' ';
  });
  t = t.replace(SPOKEN_SCALE_RE, (raw, k) => {
    out.push({raw, value: (k.toLowerCase() === 'a' ? 1 : DIGITS.indexOf(k.toLowerCase())) * 100000, decimals: 0, kind: 'spoken scale'});
    return ' ';
  });
  for (const m of t.matchAll(NUM_RE)) {
    const raw = m[0].replace(/,$/, '');
    out.push({raw, value: toNumber(raw), decimals: decimalsOf(raw), kind: 'digits'});
  }
  for (const m of t.matchAll(WORD_RE)) out.push({raw: m[0], value: WORDS[m[0].toLowerCase()], decimals: 0, kind: 'word'});
  return out;
}

// Only the claim and value columns of the CLAIMS.md tables count. The source and status columns hold line numbers,
// row numbers and commit ids, which would let almost any small integer through.
export function claimValues(claimsMd) {
  const out = [];
  for (const line of claimsMd.split('\n')) {
    if (!line.startsWith('|')) continue;
    const cells = line.split('|').slice(1, -1);
    if (cells.length < 4) continue;
    for (const t of tokens(`${cells[0]} ${cells[1]}`)) out.push({value: t.value, decimals: t.decimals});
  }
  return out;
}

// round half up at d decimals, on the decimal string of the claim (not on its float)
function roundHalfUp(value, d) {
  const f = 10 ** d;
  return Math.floor(value * f + 0.5 + 1e-9) / f;
}

export function maps(token, claims) {
  const v = token.value;
  if (token.decimals === 0) {
    if (claims.some((c) => c.value === v)) return true;
    return ROUNDED_INTEGERS.some((r) => r.shown === v);
  }
  return claims.some((c) => Math.abs(roundHalfUp(c.value, token.decimals) - v) < 1e-9);
}

/** inputs: {texts: {where: string}[] , claimsMd} -> violations */
export function evaluateNumbers({sources, claimsMd}) {
  const claims = claimValues(claimsMd);
  const bad = [];
  let checked = 0;
  for (const {where, text} of sources) {
    for (const tok of tokens(text)) {
      checked++;
      if (!maps(tok, claims)) bad.push({where, token: tok.raw, in: text.slice(0, 80)});
    }
  }
  return {checked, total: bad.length, bad, claimCount: claims.length};
}

export const readClaims = () => readFileSync(CLAIMS_PATH, 'utf8');
