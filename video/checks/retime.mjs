// Re-time the 3-minute cut (src/timeline3.ts) to a recorded narration, and put the audio in the video.
//
//   npm run retime -- path/to/narration.wav                 # finds the caption starts from the pauses in the audio
//   npm run retime -- path/to/narration.wav labels.txt      # uses caption starts you marked yourself (Audacity labels)
//
// What it does:
//   1. Gets one start time per caption (c1, c2, ... in SEGMENTS3 order) in the recording. With a labels file (Audacity:
//      Tracks > Add Label at Playback Position, name each label c1, c2, ...; File > Export > Export Labels) it reads them.
//      Without one it runs ffmpeg silencedetect and picks, for each caption, the pause end nearest the point where that
//      caption's words should start (word share of the speech span), keeping the order. It writes those picks to
//      audio/labels_auto.txt, an Audacity label file you can open over the audio, nudge and pass back as labels.txt.
//   2. Builds a piecewise-linear map from old to new time with a knot at every caption start, and applies it to every
//      time in timeline3.ts that is a time of the cut: SEGS a/b (not x/y, which are times of the one-minute composition),
//      the T3 event times (not cyclePer, a length), the caption start/end and DURATION3_S.
//   3. Copies the audio to public/narration3.wav and writes src/audio3.ts, which Video3 plays from frame 0.
//   4. Refuses (exit 1, nothing written) if the caption count does not match, the starts are not in order, or the cut
//      would run past 180.0 s. Then run `npm run check` (all three sensors) and `npm run silent3`.
import {execFileSync, spawnSync} from 'node:child_process';
import {copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {wordsOf} from './duration.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const TL = join(ROOT, 'src/timeline3.ts');
const LIMIT = 180.0;
const LEAD = 0.4; // seconds of picture before the first word, as in the provisional timing
const TAIL_MIN = 0.4; // at least this many seconds of picture after the last word

const die = (m) => {
  console.error(`retime: ${m}`);
  process.exit(1);
};

// ---- pure helpers (exported for checks/retime.test.mjs) ----

/** Captions as [{id, start, end, words}] read from the SEGMENTS3 block of timeline3.ts. Ids are c<number> with an
 *  optional letter (c25b, a line added after c25); words are spoken words (numerals read out, duration.mjs). */
export function readCaptions(src) {
  const block = src.slice(src.indexOf('export const SEGMENTS3'), src.indexOf('];', src.indexOf('export const SEGMENTS3')));
  const re = /id:\s*'(c\d+[a-z]?)',\s*start:\s*([\d.]+),\s*end:\s*([\d.]+),\s*text:\s*(['"])((?:\\.|(?!\4).)*)\4/gs;
  const out = [];
  for (const m of block.matchAll(re)) out.push({id: m[1], start: +m[2], end: +m[3], startTok: m[2], endTok: m[3], words: wordsOf(m[5])});
  return out;
}

/** Piecewise-linear map through knots [[old, new], ...] (old strictly increasing); linear past both ends. */
export function makeMap(knots) {
  return (t) => {
    let i = 0;
    while (i < knots.length - 2 && t > knots[i + 1][0]) i++;
    const [o0, n0] = knots[i];
    const [o1, n1] = knots[i + 1];
    return n0 + ((t - o0) * (n1 - n0)) / (o1 - o0);
  };
}

/** Audacity label file text -> {id: start}. Lines: start<TAB>end<TAB>label. */
export function parseLabels(text) {
  const out = {};
  for (const line of text.split(/\r?\n/)) {
    const [a, , label] = line.split('\t');
    if (label && /^c\d+[a-z]?$/.test(label.trim())) out[label.trim()] = +a;
  }
  return out;
}

/** For each caption, pick a pause end (speech onset) near where its words should start; order kept (DP). */
export function pickStarts(caps, onsets, speechEnd) {
  const total = caps.reduce((s, c) => s + c.words, 0);
  const t0 = onsets[0];
  let cum = 0;
  const expect = caps.map((c) => {
    const e = t0 + ((speechEnd - t0) * cum) / total;
    cum += c.words;
    return e;
  });
  const n = caps.length;
  const m = onsets.length;
  if (m < n) return null;
  // cost[i][j]: best cost with caption i at onset j; caption 0 is fixed at onset 0
  const INF = Infinity;
  const cost = Array.from({length: n}, () => new Array(m).fill(INF));
  const from = Array.from({length: n}, () => new Array(m).fill(-1));
  cost[0][0] = 0;
  for (let i = 1; i < n; i++) {
    let best = INF;
    let arg = -1;
    for (let j = i; j < m; j++) {
      if (cost[i - 1][j - 1] < best) {
        best = cost[i - 1][j - 1];
        arg = j - 1;
      }
      if (best < INF) {
        cost[i][j] = best + (onsets[j] - expect[i]) ** 2;
        from[i][j] = arg;
      }
    }
  }
  let j = 0;
  for (let k = 1; k < m; k++) if (cost[n - 1][k] < cost[n - 1][j]) j = k;
  const picks = new Array(n);
  for (let i = n - 1; i >= 0; i--) {
    picks[i] = onsets[j];
    j = from[i][j];
  }
  return picks;
}

/** Rewrites every cut-time number in timeline3.ts through f. */
export function rewrite(src, f, duration) {
  // a time the map leaves where it was keeps its original spelling (so an identity re-time is a no-op)
  const r = (tok) => (Math.abs(f(+tok) - +tok) < 0.005 ? String(tok) : (Math.round(f(+tok) * 10) / 10).toFixed(1));
  let out = src.replace(/export const DURATION3_S = [\d.]+;/, `export const DURATION3_S = ${duration.toFixed(1)};`);
  // SEGS: old(a, b, x, y[, cut]) / hold(a, b, x) / panel(id, a, b)
  out = out.replace(/\b(old|hold)\(([\d.]+), ([\d.]+),/g, (_, k, a, b) => `${k}(${r(a)}, ${r(b)},`);
  out = out.replace(/panel\('(\w+)', ([\d.]+), ([\d.]+|DURATION3_S)\)/g, (_, id, a, b) => `panel('${id}', ${r(a)}, ${b === 'DURATION3_S' ? b : r(b)})`);
  // T3 block: every number except cyclePer
  const t3a = out.indexOf('export const T3 = {');
  const t3b = out.indexOf('};', t3a);
  const t3 = out
    .slice(t3a, t3b)
    .split('\n')
    .map((l) => (/cyclePer/.test(l) ? l : l.replace(/(?<![\w.])(\d+\.\d+|\d+)(?![\w.])/g, (v) => r(v))))
    .join('\n');
  out = out.slice(0, t3a) + t3 + out.slice(t3b);
  return out;
}

/** The whole re-time for given recorded caption starts (seconds of the audio) and end of speech. Throws, writing
 *  nothing, if the starts are out of order or the cut would pass the 180 s limit. */
export function plan(src, newStarts, speechEnd) {
  const caps = readCaptions(src);
  if (newStarts.length !== caps.length) throw new Error(`${newStarts.length} starts for ${caps.length} captions`);
  for (let i = 1; i < newStarts.length; i++)
    if (!(newStarts[i] > newStarts[i - 1] + 0.3)) throw new Error(`caption starts out of order or under 0.3 s apart at ${caps[i].id}`);
  // video time = audio time - shift, so the first word lands at LEAD seconds
  const shift = Math.max(0, newStarts[0] - LEAD);
  const ns = newStarts.map((t) => t - shift);
  const newSpeechEnd = speechEnd - shift;
  const oldDur = +src.match(/export const DURATION3_S = ([\d.]+);/)[1];
  const lastCap = caps[caps.length - 1];
  const lastEndNew = Math.max(newSpeechEnd + 0.2, ns[ns.length - 1] + 0.8);
  const duration = Math.max(lastEndNew + (oldDur - lastCap.end), newSpeechEnd + TAIL_MIN);
  if (duration > LIMIT) throw new Error(`the cut would be ${duration.toFixed(1)} s (limit ${LIMIT}): the recording is too long by ${(duration - LIMIT).toFixed(1)} s`);
  const f = makeMap([[0, 0], ...caps.map((c, i) => [c.start, ns[i]]), [lastCap.end, lastEndNew], [oldDur, duration]]);
  let out = rewrite(src, f, duration);
  const r1 = (v) => (Math.round(v * 10) / 10).toFixed(1);
  caps.forEach((c, i) => {
    // end: the authored end carried through the map (keeps each authored gap, scaled), never within 0.1 s of the next start
    const e = i + 1 < caps.length ? Math.min(f(c.end), ns[i + 1] - 0.1) : lastEndNew;
    const keep = (tok, v) => (Math.abs(v - +tok) < 0.005 ? tok : r1(v));
    out = out.replace(new RegExp(`(id:\\s*'${c.id}',\\s*start:\\s*)[\\d.]+(,\\s*end:\\s*)[\\d.]+`), `$1${keep(c.startTok, ns[i])}$2${keep(c.endTok, e)}`);
  });
  out = out.replace(/\/\/ Provisional: timed at 2\.5 words per second[^\n]*\n(\/\/[^\n]*\n)*/, '// Timed to the recorded narration by checks/retime.mjs.\n');
  return {out, caps, ns, shift, duration, oldDur};
}

// ---- main ----

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const [wav, labelsPath] = process.argv.slice(2);
  if (!wav || !existsSync(wav)) die('usage: npm run retime -- path/to/narration.wav [labels.txt]');
  const src = readFileSync(TL, 'utf8');
  const caps = readCaptions(src);
  if (caps.length === 0) die('no captions found in timeline3.ts');
  const audioLen = +execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', wav]).toString().trim();

  // speech onsets and the end of speech, from silencedetect
  const sd = spawnSync('ffmpeg', ['-hide_banner', '-nostats', '-i', wav, '-af', 'silencedetect=noise=-35dB:d=0.25', '-f', 'null', '-'], {encoding: 'utf8'}).stderr;
  const starts = [...sd.matchAll(/silence_start: ([\d.]+)/g)].map((m) => +m[1]);
  const ends = [...sd.matchAll(/silence_end: ([\d.]+)/g)].map((m) => +m[1]);
  const onsets = (starts.length && starts[0] < 0.05 ? [] : [0]).concat(ends).filter((t) => t < audioLen - 0.2);
  const lastSilence = starts.length && starts[starts.length - 1] > (ends[ends.length - 1] ?? -1) ? starts[starts.length - 1] : audioLen;
  const speechEnd = lastSilence;

  let newStarts;
  if (labelsPath) {
    const lab = parseLabels(readFileSync(labelsPath, 'utf8'));
    const missing = caps.filter((c) => !(c.id in lab)).map((c) => c.id);
    if (missing.length) die(`labels file has no start for ${missing.join(', ')}`);
    newStarts = caps.map((c) => lab[c.id]);
  } else {
    newStarts = pickStarts(caps, onsets, speechEnd);
    if (!newStarts) die(`found ${onsets.length} pauses for ${caps.length} captions: record with a short pause between lines, or mark them by hand (labels.txt)`);
    mkdirSync(join(ROOT, 'audio'), {recursive: true});
    writeFileSync(join(ROOT, 'audio/labels_auto.txt'), caps.map((c, i) => `${newStarts[i].toFixed(3)}\t${newStarts[i].toFixed(3)}\t${c.id}`).join('\n') + '\n');
    console.log('wrote audio/labels_auto.txt (open it in Audacity over the audio to check; pass it back as labels.txt to fix any)');
  }
  let res;
  try {
    res = plan(src, newStarts, speechEnd);
  } catch (e) {
    die(e.message);
  }
  const {out, ns, shift, duration, oldDur} = res;
  // audio first: public/ holds only gitignored files, so a fresh clone has no public/ until something makes it
  mkdirSync(join(ROOT, 'public'), {recursive: true});
  copyFileSync(wav, join(ROOT, 'public/narration3.wav'));
  writeFileSync(TL, out);
  writeFileSync(
    join(ROOT, 'src/audio3.ts'),
    `// Written by checks/retime.mjs. The recorded narration and where in it the video starts (seconds).\nexport const NARRATION3: {file: string; trimBefore: number} | null = {file: 'narration3.wav', trimBefore: ${shift.toFixed(3)}};\n`,
  );
  console.log(`audio ${audioLen.toFixed(1)} s, speech ${newStarts[0].toFixed(1)}-${speechEnd.toFixed(1)} s, video starts ${shift.toFixed(2)} s into the audio`);
  console.log(`new length ${duration.toFixed(1)} s (was ${oldDur}); margin ${(LIMIT - duration).toFixed(1)} s`);
  console.log('caption  old start -> new start');
  caps.forEach((c, i) => console.log(`${c.id.padEnd(5)}  ${c.start.toFixed(1).padStart(6)} -> ${ns[i].toFixed(1).padStart(6)}`));
  console.log('next: npm run check, then npm run silent3 (the render now carries the narration)');
}
