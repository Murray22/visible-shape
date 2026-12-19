// `npm run check`: runs the three sensors on the real composition, then proves each one fires on a planted defect.
// Exit code is non-zero if any real count is above zero or any planted defect goes undetected.
import {join, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {readFileSync} from 'node:fs';
import {RECORDING_KIT_PATH, renderRecordingKit} from './make-narration.mjs';
import {useScratch, bundleEntry, serveDir, listCompositions, launch, probeComposition} from './probe.mjs';
import {evaluateLayout} from './layout.mjs';
import {evaluateNumbers, readClaims, ALLOW_STRINGS, ROUNDED_INTEGERS} from './numbers.mjs';
import {evaluateDuration, evaluateSpokenLength, wordsOf, writtenWords, SPOKEN, MAX_SECONDS} from './duration.mjs';
import {TRANSITION_WINDOWS} from '../src/timeline.ts';
import {TRANSITION_WINDOWS3, SEGMENTS3} from '../src/timeline3.ts';
import {renderNarrationMd, renderNarration3Md, narrationText, narrationText3, NARRATION_PATH, NARRATION3_PATH} from './make-narration.mjs';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
useScratch();
const t0 = Date.now();
const problems = [];
const say = (s = '') => console.log(s);

const note = (ok, msg) => {
  say(`  ${ok ? 'ok  ' : 'FAIL'} ${msg}`);
  if (!ok) problems.push(msg);
};

say('Bundling the composition and the sensor fixtures ...');
const mainDir = await bundleEntry(join(root, 'src', 'index.ts'), 'main');
const fixDir = await bundleEntry(join(root, 'checks', 'fixtures', 'index.ts'), 'fixtures');
const main = await serveDir(mainDir);
const fix = await serveDir(fixDir);

// ------------------------------------------------------------------ sensor 3 data (needs no page of ours)
const mainComps = await listCompositions(main.url);
const fixComps = await listCompositions(fix.url);

const browser = await launch();
const domTexts = (probe) => {
  const seen = new Set();
  for (const f of probe.frames) for (const b of f.boxes) seen.add(b.text);
  return [...seen].map((text) => ({where: 'rendered text', text}));
};

try {
  // ---------------------------------------------------------------- sensor 1: layout
  say('\nSENSOR 1  layout (every 5th frame, and EVERY frame inside each transition window: text-on-text overlaps, text outside 1920x1080, text partly clipped, runtime errors)');
  const windows = TRANSITION_WINDOWS.map(([a, b]) => [Math.floor(a * 30), Math.ceil(b * 30)]);
  const mainProbe = await probeComposition(browser, main.url, 'Main', 5, windows);
  const L = evaluateLayout(mainProbe);
  say(`  Main: ${L.frames} frames sampled (${windows.length} transition windows, every frame inside them); overlaps ${L.overlaps}, outside ${L.outside}, clipped ${L.clipped}, runtime errors ${L.errors}  =>  ${L.total}`);
  for (const k of Object.keys(L.detail)) for (const d of L.detail[k]) say(`    ${k}: ${JSON.stringify(d)}`);
  note(L.total === 0, `layout reads zero (${L.total})`);
  const windows3 = TRANSITION_WINDOWS3.map(([a, b]) => [Math.floor(a * 30), Math.ceil(b * 30)]);
  const main3Probe = await probeComposition(browser, main.url, 'Main3', 5, windows3);
  const L3 = evaluateLayout(main3Probe);
  say(`  Main3: ${L3.frames} frames sampled (${windows3.length} transition windows); overlaps ${L3.overlaps}, outside ${L3.outside}, clipped ${L3.clipped}, runtime errors ${L3.errors}  =>  ${L3.total}`);
  for (const k of Object.keys(L3.detail)) for (const d of L3.detail[k].slice(0, 12)) say(`    ${k}: ${JSON.stringify(d)}`);
  note(L3.total === 0, `Main3 layout reads zero (${L3.total})`);
  const fx = {};
  for (const id of ['Clean', 'Overlap', 'Outside', 'Boom', 'Covered', 'FakeNumber', 'ClippedCard', 'ClippedOverflow', 'WholeCard']) fx[id] = await probeComposition(browser, fix.url, id, 5);
  const briefStep5 = await probeComposition(browser, fix.url, 'BriefClip', 5, []);
  const briefWindow = await probeComposition(browser, fix.url, 'BriefClip', 5, [[5, 10]]);
  const lay = Object.fromEntries(Object.entries(fx).map(([k, v]) => [k, evaluateLayout(v)]));
  say('  tests (planted defects):');
  note(lay.Overlap.overlaps > 0, `planted overlapping label is caught (${lay.Overlap.overlaps} overlaps)`);
  note(lay.Outside.outside > 0, `planted label past the frame edge is caught (${lay.Outside.outside})`);
  note(lay.Boom.errors > 0, `planted runtime error is caught (${lay.Boom.errors})`);
  note(lay.ClippedCard.clipped > 0, `planted card clipped mid-wipe (28.0 m cut by a clip-path) is caught (${lay.ClippedCard.clipped})`);
  note(lay.ClippedOverflow.clipped > 0, `planted label cut by an overflow-hidden container is caught (${lay.ClippedOverflow.clipped})`);
  note(evaluateLayout(briefStep5).clipped === 0 && evaluateLayout(briefWindow).clipped > 0, `a clip that lasts one frame is missed at every 5th frame (${evaluateLayout(briefStep5).clipped}) and caught by the per-frame window (${evaluateLayout(briefWindow).clipped})`);
  note(lay.WholeCard.total === 0, `a whole card fading out is not flagged (${lay.WholeCard.total})`);
  note(lay.Clean.total === 0, `clean fixture reads zero (${lay.Clean.total})`);
  note(lay.Covered.total === 0, `text hidden under an opaque panel is not counted (${lay.Covered.total})`);

  // ---------------------------------------------------------------- sensor 2: numbers
  say('\nSENSOR 2  numbers (every numeric token in rendered text, captions and narration maps to CLAIMS.md)');
  const claimsMd = readClaims();
  say('  allow-list (non-claim numbers):');
  for (const a of ALLOW_STRINGS) say(`    "${a.text}": ${a.why}`);
  for (const r of ROUNDED_INTEGERS) say(`    integer ${r.shown}: ${r.claim}`);
  const fresh = renderNarrationMd() === readFileSync(NARRATION_PATH, 'utf8');
  note(fresh, 'NARRATION.md matches src/narration.ts (captions and script are the same text)');
  note(renderNarration3Md() === readFileSync(NARRATION3_PATH, 'utf8'), 'NARRATION_3MIN.md matches src/timeline3.ts');
  note(renderRecordingKit() === readFileSync(RECORDING_KIT_PATH, 'utf8'), 'RECORDING_KIT.md matches src/timeline3.ts (npm run narration)');
  const sources = [
    ...domTexts(mainProbe),
    ...narrationText().map((text) => ({where: 'narration/caption', text})),
    ...domTexts(main3Probe).map((x) => ({...x, where: 'Main3 rendered text'})),
    ...narrationText3().map((text) => ({where: 'Main3 narration/caption', text})),
  ];
  const N = evaluateNumbers({sources, claimsMd});
  say(`  Main: ${N.checked} numeric tokens in ${sources.length} text strings checked against ${N.claimCount} CLAIMS.md numbers  =>  ${N.bad.length}`);
  for (const b of N.bad.slice(0, 10)) say(`    unmapped ${b.token} in [${b.where}] "${b.in}"`);
  note(N.total === 0, `numbers read zero (${N.total})`);
  say('  tests (planted defects):');
  const t1 = evaluateNumbers({sources: [{where: 'test', text: 'The line is off by 4.37 m'}], claimsMd});
  note(t1.total === 1, `planted fake number 4.37 in text is caught (${t1.total})`);
  const t2 = evaluateNumbers({sources: domTexts(fx.FakeNumber), claimsMd});
  note(t2.total === 1, `planted fake number rendered in a composition is caught (${t2.total})`);
  const t3 = evaluateNumbers({sources: domTexts(fx.Clean), claimsMd});
  note(t3.total === 0 && t3.checked >= 2, `clean fixture numbers (6.6, 3.6) map (${t3.total} unmapped of ${t3.checked})`);
  // CLAIMS.md grows: by 2026-12-11 it held 11 (so "eleven" mapped) and 6.67 (so 6.7 mapped), and both planted tests
  // below had stopped firing. The planted values are now ones no claim rounds to: "hundred" (100) and 6.9.
  const t4 = evaluateNumbers({sources: [{where: 'test', text: 'a hundred defenders were hidden'}], claimsMd});
  note(t4.total === 1, `planted number word "hundred" is caught (${t4.total})`);
  const t5 = evaluateNumbers({sources: [{where: 'test', text: 'a 23 m line and 6.9 m'}], claimsMd});
  note(t5.total === 2, `a number that only matches by integer rounding is caught (23 for 23.155) (${t5.total})`);
  note(renderNarrationMd().replace('Total:', 'Total!') !== readFileSync(NARRATION_PATH, 'utf8'), 'a stale NARRATION.md would be detected');
  const t6 = evaluateNumbers({sources: [{where: 'test', text: 'off by four point three seven metres'}], claimsMd});
  note(t6.total === 1, `planted spoken decimal "four point three seven" (4.37) is caught (${t6.total})`);
  const t7 = evaluateNumbers({sources: [{where: 'test', text: 'two hundred thousand frames'}], claimsMd});
  note(t7.total === 1, `planted "two hundred thousand" is caught (${t7.total})`);
  const t8 = evaluateNumbers({sources: [{where: 'test', text: 'the estimator on zero point two percent'}], claimsMd});
  note(t8.total === 0 && t8.checked === 1, `"zero point two" is read as one number, 0.2, and maps (${t8.checked} token, ${t8.total} unmapped)`);

  // ---------------------------------------------------------------- sensor 3: duration
  say(`\nSENSOR 3  duration (every composition <= ${MAX_SECONDS.toFixed(1)} s; Main3 <= 180.0 s)`);
  const D = evaluateDuration(mainComps);
  for (const r of D.rows) say(`  ${r.id}: ${r.seconds.toFixed(2)} s (limit ${r.max.toFixed(1)})`);
  note(D.total === 0, `duration reads zero (${D.total} over)`);
  const DF = evaluateDuration(fixComps);
  say('  tests (planted defect):');
  note(DF.total === 1 && DF.rows.find((r) => r.id === 'TooLong').seconds === 61, `a 61 s composition is caught (${DF.total} over: ${DF.rows.filter((r) => r.seconds > r.max).map((r) => r.id)})`);
  const D3 = evaluateDuration([{id: 'Main3', durationInFrames: 181 * 30, fps: 30}]);
  note(D3.total === 1, `a 181 s three-minute cut is caught (${D3.total} over)`);
  const S = evaluateSpokenLength(SEGMENTS3);
  say(`  Main3 script at a slow read (${SPOKEN.rate} words/s): ${S.words} words + Steve's line ${S.steve} = ${(S.seconds).toFixed(1)} s with lead-in and tail (limit ${S.limit.toFixed(1)})`);
  note(S.total === 0, `spoken length reads zero (${S.total} over)`);
  const padded = [...SEGMENTS3, {id: 'planted', start: 0, end: 0, text: Array(30).fill('word').join(' ')}];
  const SP = evaluateSpokenLength(padded);
  note(SP.total === 1, `a script 30 words longer is caught (${SP.seconds.toFixed(1)} s: ${SP.total} over)`);
  // numerals are counted as spoken: "101,367" is nine words, "3.4" three, "63%" two
  const planted = '101,367 frames, 3.4 m, 63%.';
  note(wordsOf('101,367') === 9 && wordsOf('3.4') === 3 && wordsOf('63%') === 2 && wordsOf(planted) === 16,
    `numerals count as spoken words: "101,367" ${wordsOf('101,367')}, "3.4" ${wordsOf('3.4')}, "63%" ${wordsOf('63%')}; "${planted}" ${wordsOf(planted)} (expected 9, 3, 2, 16; a whitespace split gives ${writtenWords(planted)})`);
  const numeric = Array.from({length: 40}, (_, i) => ({id: `n${i}`, start: 0, end: 0, text: 'Off by 101,367 frames, 3.4 m on 63%.'}));
  const NO = evaluateSpokenLength(numeric, SPOKEN, writtenWords);
  const NN = evaluateSpokenLength(numeric);
  note(NO.total === 0 && NN.total === 1, `a numeral-heavy script under 180 s by a whitespace count (${NO.seconds.toFixed(1)} s) but over when spoken (${NN.seconds.toFixed(1)} s) is caught`);
  const old3 = JSON.parse(readFileSync(join(root, 'checks', 'fixtures', 'script_3min_2026-12-10.json'), 'utf8')).captions;
  const OO = evaluateSpokenLength(old3, SPOKEN, writtenWords);
  const ON = evaluateSpokenLength(old3);
  note(OO.total === 0 && ON.total === 1, `the 2026-12-10 script, which the whitespace count passed (${OO.seconds.toFixed(1)} s), is caught (${ON.seconds.toFixed(1)} s spoken)`);
} finally {
  await browser.close();
  main.server.close();
  fix.server.close();
}

say(`\n${problems.length === 0 ? 'ALL CHECKS PASS' : `FAILED: ${problems.length}`} (${((Date.now() - t0) / 1000).toFixed(0)} s)`);
process.exit(problems.length === 0 ? 0 : 1);
