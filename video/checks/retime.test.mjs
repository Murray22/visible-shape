// Tests for checks/retime.mjs: the plan keeps one-minute times (x/y) and lengths untouched, follows the recorded caption
// starts, finds those starts from pauses in a synthetic recording, and REFUSES a recording that would push the cut over
// 180 s or whose starts are out of order. Run: npm run test:retime
import {execFileSync, spawnSync} from 'node:child_process';
import {mkdtempSync, readFileSync, rmSync} from 'node:fs';
import {homedir} from 'node:os';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';
import test from 'node:test';
import assert from 'node:assert/strict';
import {makeMap, parseLabels, pickStarts, plan, readCaptions} from './retime.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const SRC = readFileSync(join(ROOT, 'src/timeline3.ts'), 'utf8');
const caps = readCaptions(SRC);

const {SEGMENTS3, DURATION3_S} = await import('../src/timeline3.ts');

test('reads every caption, lettered ids (c25b) included', () => {
  assert.deepEqual(caps.map((c) => c.id), SEGMENTS3.map((s) => s.id));
  assert.equal(caps[0].id, 'c1');
  assert.ok(caps.some((c) => /^c\d+[a-z]$/.test(c.id)), 'a lettered caption id exists and is read');
  assert.ok(caps.every((c) => c.words > 0 && c.end > c.start));
});

test('map is linear between knots', () => {
  const f = makeMap([[0, 0], [10, 20], [20, 25]]);
  assert.equal(f(5), 10);
  assert.equal(f(15), 22.5);
});

test('identity starts leave the timeline unchanged', () => {
  const starts = caps.map((c) => c.start);
  const {out, duration} = plan(SRC, starts, caps[caps.length - 1].end - 0.2);
  assert.equal(duration.toFixed(1), DURATION3_S.toFixed(1));
  const code = (x) => x.split('\n').filter((l) => !l.startsWith('//')).join('\n');
  assert.equal(code(out), code(SRC));
  assert.match(out, /Timed to the recorded narration/);
});

test('a faster read moves captions and cut times, never one-minute times or lengths', () => {
  const starts = caps.map((c) => 0.4 + (c.start - 0.4) * 0.9);
  const {out, duration} = plan(SRC, starts, 0.4 + (caps[caps.length - 1].end - 0.2 - 0.4) * 0.9);
  assert.ok(duration < DURATION3_S);
  const re = (s) => [...s.matchAll(/\bold\([\d.]+, [\d.]+, ([\d.]+), ([\d.]+)/g)].map((m) => m[1] + ',' + m[2]);
  assert.deepEqual(re(out), re(SRC)); // x/y untouched
  assert.match(out, /cyclePer: 1\.9,/);
  const newCaps = readCaptions(out);
  newCaps.forEach((c, i) => assert.ok(Math.abs(c.start - starts[i]) < 0.051, c.id));
});

test('REFUSES a recording that would run past 180 s', () => {
  const starts = caps.map((c) => 0.4 + (c.start - 0.4) * 1.05);
  assert.throws(() => plan(SRC, starts, 0.4 + (caps[caps.length - 1].end - 0.4) * 1.05), /limit 180/);
});

test('REFUSES caption starts out of order', () => {
  const starts = caps.map((c) => c.start);
  [starts[5], starts[6]] = [starts[6], starts[5]];
  assert.throws(() => plan(SRC, starts, 170), /out of order/);
});

test('Audacity labels parse', () => {
  assert.deepEqual(parseLabels('1.25\t1.25\tc1\n3.5\t4.0\tc2\n6.0\t6.0\tc25b\nx\n'), {c1: 1.25, c2: 3.5, c25b: 6.0});
});

test('pickStarts finds caption starts from pauses in a synthetic recording', () => {
  // 30 tones, one per caption, length proportional to its words at 2.5 words/s, 0.5 s silence between
  const dir = mkdtempSync(join(homedir(), '.cache', 'retime-test-'));
  try {
    const parts = [];
    let t = 1.0;
    const truth = [];
    for (const c of caps) {
      const len = c.words / 2.5;
      truth.push(t);
      parts.push(`sine=f=220:d=${len.toFixed(2)},adelay=${Math.round(t * 1000)}|${Math.round(t * 1000)}`);
      t += len + 0.5;
    }
    const wav = join(dir, 'n.wav');
    const filter = parts.map((p, i) => `${p}[a${i}]`).join(';') + ';' + parts.map((_, i) => `[a${i}]`).join('') + `amix=inputs=${parts.length}:normalize=0[o]`;
    execFileSync('ffmpeg', ['-y', '-v', 'error', '-filter_complex', filter, '-map', '[o]', '-t', (t + 1).toFixed(2), wav]);
    const sd = spawnSync('ffmpeg', ['-hide_banner', '-nostats', '-i', wav, '-af', 'silencedetect=noise=-35dB:d=0.25', '-f', 'null', '-'], {encoding: 'utf8'}).stderr;
    const ends = [...sd.matchAll(/silence_end: ([\d.]+)/g)].map((m) => +m[1]);
    const picks = pickStarts(caps, ends, t - 0.5);
    picks.forEach((p, i) => assert.ok(Math.abs(p - truth[i]) < 0.1, `${caps[i].id}: ${p} vs ${truth[i]}`));
  } finally {
    rmSync(dir, {recursive: true, force: true});
  }
});
