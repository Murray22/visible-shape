// Writes public/data/video_masks.json: the five camera views (masks) of the video frame, for the 3-minute cut's
// "hiding players" beat. Read from the explorer export (explorer/public/data/m<match>.json, built by
// scripts/visible_shape_media.py --explorer), never committed. Gate: mask 0 must equal the step 2 export
// (video_frame.json): same donor polygon (to the explorer's 0.1 m rounding) and the same hidden players.
import {readFileSync, writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {dirname, join} from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const pub = join(here, '..', 'public', 'data');

export function buildMasks(videoFrame, matchDoc) {
  const fr = matchDoc.frames.find((f) => f.f === videoFrame.frame);
  if (!fr) throw new Error(`frame ${videoFrame.frame} not in the explorer export of match ${matchDoc.match}`);
  const L = matchDoc.L;
  // explorer slots -> video players, by position (both are the same tracking rounded to 0.1 m)
  const slotToId = fr.p.map(([a, b]) => {
    let best = null;
    let bd = Infinity;
    for (const p of videoFrame.players) {
      const d = Math.hypot(p.a - a, p.b - b);
      if (d < bd) {
        bd = d;
        best = p.player_id;
      }
    }
    if (bd > 0.11) throw new Error(`slot at (${a}, ${b}) matches no video player (nearest ${bd.toFixed(3)} m)`);
    return best;
  });
  if (new Set(slotToId).size !== 10) throw new Error('slots do not map one-to-one onto the ten players');
  const masks = fr.m.map((mk) => {
    const flat = matchDoc.polys[mk.poly];
    const display_xy = [];
    for (let k = 0; k < flat.length; k += 2) display_xy.push([flat[k] - L / 2, flat[k + 1]]);
    const hidden_ids = slotToId.filter((_, s) => !((mk.v >> s) & 1));
    return {donor: mk.d, display_xy, hidden_ids};
  });
  // gate: mask 0 is the step 2 frame's mask
  const m0 = masks[0];
  const vfPoly = videoFrame.donor_polygon.display_xy;
  if (m0.display_xy.length !== vfPoly.length) throw new Error('mask 0 polygon length differs from video_frame.json');
  m0.display_xy.forEach(([x, y], i) => {
    if (Math.abs(x - vfPoly[i][0]) > 0.051 || Math.abs(y - vfPoly[i][1]) > 0.051) throw new Error(`mask 0 vertex ${i} differs from video_frame.json`);
  });
  const vfHidden = videoFrame.players.filter((p) => !p.visible).map((p) => p.player_id).sort();
  if (JSON.stringify([...m0.hidden_ids].sort()) !== JSON.stringify(vfHidden)) throw new Error('mask 0 hidden players differ from video_frame.json');
  return {match_id: videoFrame.match_id, frame: videoFrame.frame, masks};
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const vf = JSON.parse(readFileSync(join(pub, 'video_frame.json'), 'utf8'));
  const doc = JSON.parse(readFileSync(join(here, '..', '..', 'explorer', 'public', 'data', `m${vf.match_id}.json`), 'utf8'));
  const out = buildMasks(vf, doc);
  writeFileSync(join(pub, 'video_masks.json'), JSON.stringify(out));
  console.log(`video_masks.json: ${out.masks.length} masks, hidden per mask ${out.masks.map((m) => m.hidden_ids.length).join(' ')}; mask 0 matches video_frame.json`);
}
