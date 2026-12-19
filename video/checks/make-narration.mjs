// Generates NARRATION.md from src/narration.ts (the single source for captions and script).
// `npm run narration` writes the file; the numbers check fails if the committed file is stale.
import {readFileSync, writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {dirname, join} from 'node:path';
import {SEGMENTS, wordCount} from '../src/narration.ts';
import {SEGMENTS3, DURATION3_S} from '../src/timeline3.ts';
import {wordsOf, writtenWords, evaluateSpokenLength, SPOKEN} from './duration.mjs';

const here = dirname(fileURLToPath(import.meta.url));
export const NARRATION_PATH = join(here, '..', 'NARRATION.md');
export const NARRATION3_PATH = join(here, '..', 'NARRATION_3MIN.md');
export const RECORDING_KIT_PATH = join(here, '..', 'RECORDING_KIT.md');

const mmss = (s) => {
  const m = Math.floor(s / 60);
  const r = (s - m * 60).toFixed(1).padStart(4, '0');
  return `${String(m).padStart(2, '0')}:${r}`;
};

export const narrationText = () => SEGMENTS.map((s) => s.text);
export const narrationText3 = () => SEGMENTS3.map((s) => s.text);

// The 3-minute script counts spoken words: numerals as they are read ("101,367" is nine words), checks/duration.mjs.
const isSteve = (s) => s.text.trim().startsWith('[');
export function renderNarration3Md() {
  const total = SEGMENTS3.filter((s) => !isSteve(s)).reduce((n, s) => n + wordsOf(s.text), 0);
  const lines = [];
  lines.push('# Narration script: VISIBLE_SHAPE three-minute video (provisional timing)');
  lines.push('');
  lines.push('Generated from `src/timeline3.ts` by `npm run narration`; do not edit by hand. The on-screen captions show exactly');
  lines.push('this text. It is the first draft from `candidates/visible_shape/SCRIPT_DRAFT.md`, timed at about 2.5 words per second;');
  lines.push('once Steve has edited and recorded it, the captions and the cut are re-timed to the recording.');
  lines.push('');
  lines.push(`Total: ${total} spoken words (numerals counted as read aloud) plus Steve's line, ${SEGMENTS3.length} lines, composition length ${DURATION3_S.toFixed(1)} s.`);
  lines.push('');
  lines.push('| Time | Words | Words per second | Line |');
  lines.push('|---|---|---|---|');
  for (const s of SEGMENTS3) {
    const w = isSteve(s) ? SPOKEN.steveWords : wordsOf(s.text);
    lines.push(`| ${mmss(s.start)} to ${mmss(s.end)} | ${w} | ${(w / (s.end - s.start)).toFixed(1)} | ${s.text} |`);
  }
  lines.push('');
  return lines.join('\n');
}

// ---------------------------------------------------------------- RECORDING_KIT.md (generated since 2026-12-11)
// The fixed how-to part of the kit (unchanged prose from the hand-written kit of 2026-12-05).
const KIT_FIXED = "## Before you record: changing words\n\n- Your line goes in `src/timeline3.ts` as the text of caption `c11` (replace the bracketed placeholder), and in\n  `candidates/visible_shape/SCRIPT_DRAFT.md`. Then `npm run narration`.\n- Any other wording change: edit the caption text in `src/timeline3.ts`, then `npm run narration`. Every number you\n  say must be in `docs/CLAIMS.md`; `npm run check` fails on one that is not.\n- To cut a line: delete its caption entry from `SEGMENTS3` in `src/timeline3.ts`, then `npm run narration`. The re-time\n  works with whatever captions are left.\n\n## Recording\n\n- One continuous take is easiest (re-record a fluffed line by pausing and saying it again, then cut the bad one in\n  Audacity before export). Mono WAV, 48 kHz, quiet room, about a hand's width from the mic.\n- **Leave a clear pause (half a second is plenty) between captions.** The re-time finds caption starts from those\n  pauses. Short pauses inside a caption are fine.\n- Optional level clean-up: `ffmpeg -i raw.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 48000 -ac 1 narration.wav`\n\n## After recording: one command\n\nFrom `video/`:\n\n```\nnpm run retime -- /path/to/narration.wav\n```\n\nIt finds the start of each caption in the recording, re-times `src/timeline3.ts` to your voice (scenes stretch or\nshrink with the speech; the one-minute composition's own timings and every length stay as they are), puts the audio\nin the 3-minute cut, and prints old and new start per caption plus the new length and margin. It writes nothing and\nexits 1 if the cut would pass 180.0 s or the caption starts come out of order.\n\nThen:\n\n```\nnpm run check     # layout, numbers and duration sensors, about 5 minutes\nnpm run final3    # renders out/final_3min.mp4 with your voice\n```\n\nIf a caption lands at the wrong place (for example a pause in the middle of a line was taken as a caption start):\nopen the audio in Audacity, File > Import > Labels > `audio/labels_auto.txt` (the re-time writes it), drag the wrong\nlabel to where that caption really starts, File > Export > Export Labels to `audio/labels.txt`, and run\n\n```\ngit checkout src/timeline3.ts\nnpm run retime -- /path/to/narration.wav audio/labels.txt\n```\n\n(The `git checkout` restores the provisional timing first, since the re-time maps from the timing it finds in the file.\nCommit your wording changes to `src/timeline3.ts` before the first re-time, or the checkout drops them too.) The re-time's own tests: `npm run test:retime` (including the two refusals).\n\n## Cuts already made (2026-12-05)\n\nTo fit a 2.3 words/s read with a 20-word line of yours (26 words out, 407 to 381, counted by the old whitespace split):\n\n- c4 \"So I asked: if you measure how high a team's back line sits, how wrong is it when defenders are off screen?\" ->\n  \"So I asked: how wrong is a team's line height when defenders are off screen?\" (7 words)\n- c8 \"On a single frame it's off by 6.6 metres.\" deleted (9 words); c20 says it (\"Visible-only missed by 6.6 metres\").\n- c14 \"...the way a real camera would, using camera views from other matches...\" -> \"...using real camera views from\n  other matches...\" (5 words)\n- c15 \"About two defenders disappear per frame.\" deleted (6 words); the masks panel shows 2.1 on screen.\n- c9 reworded to the quantity on the card it plays over (the 13-team-average error): \"Averaged over a match, the shift is\n  about the gap between two teams,\" -> \"Averaged over each team's matches it's still off by about the spread between teams,\"\n  (+1 word)\n\n";
const SECTIONS = [
  {title: '1. What I did', from: 'c1', to: 'c5'},
  {title: '2. Why it matters', from: 'c6', to: 'c11'},
  {title: '3. How I tested it', from: 'c12', to: 'c25b'},
  {title: "4. What it means, and what's open", from: 'c26', to: 'c30'},
];
// Script changes of 2026-12-11 (old -> new), kept here so the kit says what moved and why.
const CHANGES_20261211 = [
  ['c2', 'In twenty A-League matches from SkillCorner, the camera catches 63% of player-frames in play.', 'In twenty A-League matches, the camera catches 63% of player-frames in play.', 'trim: the source is on screen'],
  ['c3', 'All ten outfield defenders are on screen together in only 16% of defending frames.', 'All ten outfield defenders are on screen in only 16% of defending frames.', 'trim'],
  ['c4', "So I asked: how wrong is a team's line height when defenders are off screen?", "So how wrong is a team's line height when defenders are off screen?", 'trim'],
  ['c6', 'The camera follows the ball. So the defenders it drops are the deepest ones.', 'The camera follows the ball, so it usually drops the deepest defenders.', 'writing pass S1 ("usually", as the README), then trimmed'],
  ['c7', 'Measure the line from the players you can see and it sits too high, by about 3.4 metres on average.', 'Measure the line from the visible players and it sits about 3.4 metres too high on average.', 'trim'],
  ['c9', "Averaged over each team's matches it's still off by about the spread between teams,", "Even averaged over a team's matches, it's off by about the gap between teams,", 'writing pass S2, then "about": 3.47 m lies between the between-team SD 3.03 m and the SD of true team means 3.72 m'],
  ['c10', 'and in a league table built that way all thirteen teams come out too high (both checked afterwards).', 'and all thirteen teams come out too high, though their order mostly holds (checked afterwards).', 'writing pass S3 (5 of 13 teams move); spoken post hoc label kept'],
  ['c12', 'To test a fix, I needed frames where I know the truth.', 'To test a fix, I needed the truth.', 'trim'],
  ['c13', '101,367 frames show all ten defenders.', 'Just over a hundred thousand frames have all ten defenders on screen.', 'writing pass S5: a number you can say (101,367 stays on screen)'],
  ['c14', 'I hid players in those using real camera views from other matches with the ball in the same spot.', 'I hid players using real camera views from other matches, with the ball in the same spot.', 'trim'],
  ['c16', 'Then I compared three ways to get the line back: visible players only;', 'I compared three ways to rebuild the line: visible players only;', 'trim'],
  ['c18', 'and an estimator that also reads where the visible defenders stand.', 'and an estimator that also reads where visible defenders stand.', 'trim'],
  ['c19', 'I wrote the plan down before running the analysis, and held out each match in turn.', 'I wrote the plan down before running the analysis.', 'trim: "each of the 20 matches is held out in turn" is on screen under the bars'],
  ['c21', 'The fill-in cut that to 3.5 and took out almost all the bias.', 'The fill-in cut that to 3.5, removing almost all the bias.', 'trim'],
  ['c25', "At the real mix of hidden players, the estimator's edge shrinks only a little, to about 1.6 metres (checked afterwards).", 'The rest was checked afterwards. At the real mix of hidden players, the edge is still about 1.6 metres.', 'one spoken post hoc marker for c25, c25b and c27'],
  ['c25b', null, 'The estimator cuts the big misses: the fill-in is over ten metres out on three percent of frames, the estimator on zero point two percent.', 'new (CLAIMS "Big misses (error tails)", post hoc); writing pass S8; card "Off by more than 10 m"'],
  ['c26', "So the advice is plain. If the ball is in your own or the middle third, don't average a visible-only line height.", "With the ball in your own or middle third, don't average a visible-only line height.", 'writing pass S6 (stock opener gone), shorter form'],
  ['c27', "Fill the hidden defenders in at their role's usual spot, and the error in a team's average line drops from 3.5 metres to 0.5 (checked afterwards).", "Place hidden players by role: a team's average line error drops from 3.5 metres to 0.5, and to 0.3 with the estimator.", 'aside covered by c25; round-3 judges: names the estimator as the README does (team averages 0.55 fill-in, 0.31 estimator, CLAIMS team table)'],
  ['c28', "It assumes you know each hidden player's role, and it says nothing about the attacking third, where there's no truth to test against.", "It assumes you know each hidden player's role, and says nothing about the attacking third, where there's no truth to test against.", 'trim (round-3 time budget)'],
  ['c29', 'Everything is open: one command rebuilds the analysis, an explorer shows every held-out frame, and the masking trick can test any metric on broadcast tracking.', "It's all open: the code rebuilds every number, an explorer shows every held-out frame, and visible-shape, a Python package, runs the masking test on any shape metric.", 'writing pass S7, package named as in pyproject.toml'],
];

export function renderRecordingKit() {
  const ids = SEGMENTS3.map((s) => s.id);
  const words = (s) => (isSteve(s) ? 0 : wordsOf(s.text));
  const total = SEGMENTS3.reduce((n, s) => n + words(s), 0);
  const written = SEGMENTS3.filter((s) => !isSteve(s)).reduce((n, s) => n + writtenWords(s.text), 0);
  const at = (rate) => evaluateSpokenLength(SEGMENTS3, {...SPOKEN, rate}).seconds;
  const s23 = at(2.3);
  const s25 = at(2.5);
  const room = Math.floor((SPOKEN.limit - SPOKEN.lead - SPOKEN.tail) * SPOKEN.rate) - (total + SPOKEN.steveWords);
  const L = [];
  L.push('# Recording kit, 3-minute video (generated)');
  L.push('');
  L.push('Generated from `src/timeline3.ts` by `npm run narration`; do not edit by hand (`npm run check` fails if it is stale).');
  L.push('Everything needed to record the narration and drop it into the 3-minute cut with one command. The script below is the');
  L.push('caption text (the captions are the narration, word for word; `NARRATION_3MIN.md` is the same text with its timing).');
  L.push('Numbers are from the corrected run (2026-11-18 orientation fix) and the frame match 1874553, frame 22430.');
  L.push('');
  L.push('## Budget');
  L.push('');
  L.push('- Limit: 3:00 (180.0 s). The render is refused above that (sensor 3, and `npm run retime` refuses before writing).');
  L.push(`- Words are spoken words: numerals count as read aloud ("101,367" is nine words, "3.4" three, "63%" two). Until`);
  L.push('  2026-12-11 the counter split on spaces and undercounted them (the 12-10 script was 405 spoken words, not 381).');
  L.push(`- Script: ${total} spoken words (${written} written) plus your own line, counted as ${SPOKEN.steveWords} words. With the ${SPOKEN.lead + SPOKEN.tail} s lead-in`);
  L.push(`  and tail that is ${s25.toFixed(1)} s at 2.5 words a second and ${s23.toFixed(1)} s at 2.3 (margin ${(SPOKEN.limit - s23).toFixed(1)} s at the slow read).`);
  L.push(`- \`npm run check\` fails if the script would pass 180 s at ${SPOKEN.rate} words a second (sensor 3, "spoken length", with planted`);
  L.push(`  tests). About ${room} spoken words can be added before it fails.`);
  L.push('- Time one read-through with a stopwatch before recording. If it is over 175 s, use the cut list at the end.');
  L.push('');
  L.push('## The script, by section');
  L.push('');
  L.push('Seconds are speaking time at 2.5 and 2.3 words a second. "Slot" is where the provisional cut puts the section now; the');
  L.push('re-time replaces it with your recording.');
  for (const sec of SECTIONS) {
    const segs = SEGMENTS3.slice(ids.indexOf(sec.from), ids.indexOf(sec.to) + 1);
    const w = segs.reduce((n, s) => n + words(s), 0);
    const steve = segs.some(isSteve);
    const sw = w + (steve ? SPOKEN.steveWords : 0);
    L.push('');
    L.push(`### ${sec.title}: ${w} words${steve ? ' plus your line' : ''}, ${(sw / 2.5).toFixed(0)} s at 2.5 words/s, ${(sw / 2.3).toFixed(0)} s at 2.3${steve ? ` (your line counted as ${SPOKEN.steveWords} words)` : ''} (slot ${segs[0].start.toFixed(1)} to ${segs[segs.length - 1].end.toFixed(1)} s)`);
    L.push('');
    L.push('| id | words | line |');
    L.push('|---|---|---|');
    for (const s of segs)
      L.push(isSteve(s) ? `| ${s.id} | yours | **Your line: why you care about this, in your own words.** Up to ${SPOKEN.steveWords + room} words keeps the 2.3 words/s check green. |` : `| ${s.id} | ${words(s)} | ${s.text} |`);
  }
  L.push('');
  L.push('Post hoc labels: c10 says "(checked afterwards)" for c9 and c10; c25 says "The rest was checked afterwards" once, for');
  L.push('c25, c25b and c27. On screen the same lines carry a tag ("post hoc", "checked afterwards", "check added afterwards").');
  L.push('Numbers said in words are checked too: "a hundred thousand" for 101,367 and "three percent" for 3.1% are printed by');
  L.push('`npm run check` as the only rounded numbers besides "16%".');
  L.push('');
  L.push(KIT_FIXED);
  L.push('## Changes on 2026-12-11 (old -> new)');
  L.push('');
  for (const [id, o, n, why] of CHANGES_20261211) L.push(`- ${id} (${why}): ${o === null ? '(new line)' : `"${o}"`} -> "${n}"`);
  L.push('');
  L.push('## Cut list, if the read-through is still long');
  L.push('');
  L.push('1. c30 "Code and explorer: link below." can go (5 words, 2 s); the closing card says "Link below".');
  L.push('2. c14 "..., with the ball in the same spot." -> "I hid players using real camera views from other matches." (7 words);');
  L.push('   the card on screen says "ball within 3 m of the same spot".');
  L.push('');
  L.push('Do not cut c10\'s or c25\'s "checked afterwards", c25 and c25b (the real-mix result and the big misses), or c28 (the');
  L.push('limits): they are the disclosures.');
  L.push('');
  return L.join('\n');
}

export function renderNarrationMd() {
  const total = SEGMENTS.reduce((n, s) => n + wordCount(s.text), 0);
  const lines = [];
  lines.push('# Narration script: VISIBLE_SHAPE one-minute video');
  lines.push('');
  lines.push('Generated from `src/narration.ts` by `npm run narration`; do not edit by hand. The on-screen captions show');
  lines.push('exactly this text. Steve records the voice (competition rule: voiced by the entrant); the times are where each');
  lines.push('line is on screen in the silent cut, so the recording should follow them. First person, plain, no hype.');
  lines.push('');
  lines.push(`Total: ${total} words, ${SEGMENTS.length} lines, composition length 59.0 s.`);
  lines.push('');
  lines.push('| Time (s) | Words | Words per second | Line |');
  lines.push('|---|---|---|---|');
  for (const s of SEGMENTS) {
    const w = wordCount(s.text);
    lines.push(`| ${mmss(s.start)} to ${mmss(s.end)} | ${w} | ${(w / (s.end - s.start)).toFixed(1)} | ${s.text} |`);
  }
  lines.push('');
  lines.push('## Script, to read aloud');
  lines.push('');
  for (const s of SEGMENTS) lines.push(`${s.text}`, '');
  lines.push('## Numbers in the script');
  lines.push('');
  lines.push('Every number is in `docs/CLAIMS.md` (checked by `npm run check`): 31.3, 6.8, 1.5 and 1.1 m are');
  lines.push('the chosen frame\'s line height and errors (media rows); 6.6 / 3.5 / 1.8 m are Table 1 frame RMSE under simulated camera');
  lines.push('views, shown beside the real-hidden-count values 5.7 / 3.4 / 1.9 m (5.70 / 3.42 / 1.86, post hoc); 3.5 and 0.5 m are the RMSE of');
  lines.push('the 13 team averages (3.47 and 0.55 m, post hoc), the same quantity on screen and aloud. "A check added afterwards" is the');
  lines.push('plain-words version of post hoc; an on-screen tag carries the term. All numbers are from the corrected run (2026-11-18 orientation');
  lines.push('fix). The frame is the rule\'s pick under that run (1874553/22430): the fill-in does most of the work and the estimator gets a little closer. The takeaway is at the paper\'s strength: the');
  lines.push('role fill-in removes most of the error in team averages; the estimator helps single middle-third frames. The closing card');
  lines.push('points to the video description for the link; the URL is one constant in `src/config.ts` for the final render.');
  lines.push('');
  return lines.join('\n');
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  writeFileSync(NARRATION_PATH, renderNarrationMd());
  writeFileSync(NARRATION3_PATH, renderNarration3Md());
  writeFileSync(RECORDING_KIT_PATH, renderRecordingKit());
  console.log(`wrote ${NARRATION_PATH}, ${NARRATION3_PATH} and ${RECORDING_KIT_PATH}`);
}
export const readNarrationMd = () => readFileSync(NARRATION_PATH, 'utf8');
