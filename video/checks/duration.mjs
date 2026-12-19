// Sensor 3: duration. Every composition must be 60.0 s or shorter, except the 3-minute cut (competition rule from
// 2026-11-10: a video of up to 3 minutes), which must be 180.0 s or shorter.
export const MAX_SECONDS = 60.0;
export const LIMITS = {Main3: 180.0};
const limitOf = (id) => LIMITS[id] ?? MAX_SECONDS;

export function evaluateDuration(comps) {
  const rows = comps.map((c) => ({id: c.id, seconds: c.durationInFrames / c.fps, max: limitOf(c.id)}));
  const over = rows.filter((r) => r.seconds > r.max + 1e-9);
  return {rows, over: over.length, total: over.length, max: MAX_SECONDS};
}

// Sensor 3b: spoken length of the 3-minute script. The cut is re-timed to Steve's recording, so the picture cannot be
// shorter than his read. At a slow read (2.3 words a second) the captions (the narration, word for word), plus his own
// line (the placeholder caption counts as STEVE_WORDS until he writes it), plus the lead-in and tail, must fit in 180 s.
// Words are spoken words: numerals count as the words they are read as (wordsOf below).
export const SPOKEN = {rate: 2.3, steveWords: 20, lead: 0.4, tail: 0.4, limit: 180.0};

// Numerals are spoken as several words ("101,367" is "one hundred and one thousand, three hundred and sixty-seven",
// nine words), so a whitespace split undercounts them. spokenText writes each number out the way it is read, then the
// words are counted: integers (with or without thousands commas) in British English ("and" after hundred, and before a
// last part under a hundred), a hyphenated compound such as "sixty-seven" being one word; decimals as "X point Y" with
// the digits after the point read one by one; "%" adds "percent"; a bare "m" after a number is "metres".
const ONES = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen'];
const TENS = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety'];
const SCALES = [[1e9, 'billion'], [1e6, 'million'], [1e3, 'thousand']];
function under1000(n) {
  const out = [];
  if (n >= 100) {
    out.push(ONES[Math.floor(n / 100)], 'hundred');
    n %= 100;
    if (n) out.push('and');
  }
  if (n >= 20) out.push(TENS[Math.floor(n / 10)] + (n % 10 ? `-${ONES[n % 10]}` : ''));
  else if (n > 0) out.push(ONES[n]);
  return out;
}
/** An integer in English words, British style: 101367 -> "one hundred and one thousand three hundred and sixty-seven". */
export function integerWords(n) {
  if (!Number.isSafeInteger(n) || n < 0) throw new Error(`integerWords: ${n}`);
  if (n === 0) return 'zero';
  const out = [];
  for (const [v, name] of SCALES) {
    if (n >= v) {
      out.push(...under1000(Math.floor(n / v)), name);
      n %= v;
    }
  }
  if (n > 0 && n < 100 && out.length) out.push('and');
  out.push(...under1000(n));
  return out.join(' ');
}
const NUMERAL_RE = /(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(?:\s*(%)|\s*(m)\b)?/g;
/** The text as it is read aloud: every numeral written out in words. */
export const spokenText = (text) =>
  text.replace(NUMERAL_RE, (_, int, frac, pct, m) => {
    let s = integerWords(Number(int.replace(/,/g, '')));
    if (frac !== undefined) s += ` point ${[...frac].map((d) => ONES[+d]).join(' ')}`;
    if (pct) s += ' percent';
    if (m) s += ' metres';
    return ` ${s} `;
  });
/** Written words: whitespace-separated tokens holding a letter or digit (a lone "(" or "," is not a word). Used on its
 *  own this is the old count, which undercounted numerals; the planted test keeps it to show that. */
export const writtenWords = (text) => text.split(/\s+/).filter((w) => /[\p{L}\p{N}]/u.test(w)).length;
/** Spoken words in a caption: numerals expanded first. */
export const wordsOf = (text) => writtenWords(spokenText(text));
export function evaluateSpokenLength(captions, o = SPOKEN, count = wordsOf) {
  let words = 0;
  let steve = 0;
  for (const c of captions) {
    if (c.text.trim().startsWith('[')) steve += o.steveWords;
    else words += count(c.text);
  }
  const seconds = (words + steve) / o.rate + o.lead + o.tail;
  return {words, steve, seconds, limit: o.limit, over: seconds > o.limit + 1e-9 ? 1 : 0, total: seconds > o.limit + 1e-9 ? 1 : 0};
}
