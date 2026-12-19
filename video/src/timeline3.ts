// The 3-minute cut (composition Main3). It replays the one-minute scenes through a time map (old time = a function of
// new time: plays, holds and cuts) and inserts four new panels. All times in seconds of the 3-minute cut.
// Timed to the recorded narration by checks/retime.mjs.
import type {Segment} from './narration';

export const DURATION3_S = 158.6;

export type NewPanel = 'coverage' | 'masks' | 'tails' | 'explorer';
/** One stretch of the cut. 'old': the one-minute composition from old time x to y (x == y holds a frame).
 *  cut: true starts with a wipe from the previous stretch's panel. 'new' panels always start with a wipe. */
export type Seg = {k: 'old'; a: number; b: number; x: number; y: number; cut?: boolean} | {k: 'new'; id: NewPanel; a: number; b: number};

const old = (a: number, b: number, x: number, y: number, cut = false): Seg => ({k: 'old', a, b, x, y, cut});
const hold = (a: number, b: number, x: number): Seg => ({k: 'old', a, b, x, y: x});
const panel = (id: NewPanel, a: number, b: number): Seg => ({k: 'new', id, a, b});

export const SEGS: Seg[] = [
  // 1. What I did
  old(0, 3.6, 0, 3.0), // hook: the camera view drops, the line jumps
  panel('coverage', 3.6, 15.9),
  old(15.9, 19.7, 3.0, 9.0, true), // rewind, line height defined
  hold(19.7, 22.2, 9.0),
  old(22.2, 22.5, 9.0, 9.5),
  // 2. Why it matters
  old(22.5, 26.2, 9.5, 14.0), // the camera drops the deepest defenders; visible-only rises
  hold(26.2, 32.9, 14.0),
  old(32.9, 34.2, 37.7, 39.6, true), // team table: visible-only team means
  hold(34.2, 50.3, 39.6),
  // 3. How I tested it
  panel('masks', 50.3, 63.9),
  old(63.9, 64.1, 15.0, 15.4, true), // three ways to get the line back
  hold(64.1, 68.6, 15.4),
  old(68.6, 72.6, 15.4, 23.6), // fill-in
  old(72.6, 76.0, 23.6, 28.5), // estimator
  hold(76.0, 79.5, 28.5),
  old(79.5, 88.2, 28.5, 33.4), // bars, slowed to the narration
  old(88.2, 89.3, 33.4, 34.5),
  hold(89.3, 93.6, 34.5),
  old(93.6, 94.5, 44.3, 45.4, true), // middle third
  hold(94.5, 96.3, 45.4),
  old(96.3, 97.5, 45.4, 47.2), // own third
  hold(97.5, 99.2, 47.2),
  old(99.2, 102.2, 34.5, 36.6, true), // real hidden mix
  hold(102.2, 106.3, 36.6),
  panel('tails', 106.3, 117.2), // big misses: share off by more than 10 m (post hoc)
  // 4. What it means, and what's open
  old(117.2, 118.8, 37.7, 39.6, true), // team averages
  hold(118.8, 123.3, 39.6),
  old(123.3, 124.8, 39.6, 41.2), // the fill-in fixes them
  hold(124.8, 128.6, 41.2),
  old(128.6, 129.7, 41.2, 42.7), // the estimator's team averages ("and to 0.3 with the estimator")
  hold(129.7, 132.4, 42.7),
  old(132.4, 133.3, 48.0, 49.0, true), // no claim about the attacking third
  hold(133.3, 139.8, 49.0),
  panel('explorer', 139.8, DURATION3_S),
];

// New-panel events (seconds of the 3-minute cut)
export const T3 = {
  covBar1: [5.0, 6.0] as const,
  covBar2: [11.1, 11.9] as const,
  masksTruth: 51.8,
  statFull: 54.2,
  statFullOut: 62.8,
  cycle0: 58.9,
  cyclePer: 1.9, // per camera view: drop 0.35, hold 1.2, lift 0.35
  viewsCard: 58.9,
  statHidden: 62.9,
  masksOut: 63.7,
  tailsV: [107.2, 108.1] as const, // as the panel arrives
  tailsF: [109.1, 109.9] as const, // "the fill-in is over ten metres out"
  tailsE: [112.8, 113.6] as const, // "the estimator on zero point two percent"
  explorerZoom: [140.4, 157.4] as const,
  codeCard: 140.3,
  openCard: 143.6,
};

// Captions = the narration (the draft script, split so each fits the caption box). Steve's own line is a placeholder.
export const SEGMENTS3: Segment[] = [
  {id: 'c1', start: 0.4, end: 3.6, text: 'Broadcast tracking only sees what the camera sees.'},
  {id: 'c2', start: 4.1, end: 9.9, text: 'In twenty A-League matches, the camera catches 63% of player-frames in play.'},
  {id: 'c3', start: 10.1, end: 15.8, text: 'All ten outfield defenders are on screen in only 16% of defending frames.'},
  {id: 'c4', start: 16.2, end: 20.3, text: "So how wrong is a team's line height when defenders are off screen?"},
  {id: 'c5', start: 20.4, end: 22.3, text: 'And can you fix it?'},
  {id: 'c6', start: 22.6, end: 27.0, text: 'The camera follows the ball, so it usually drops the deepest defenders.'},
  {id: 'c7', start: 27.2, end: 32.9, text: 'Measure the line from the visible players and it sits about 3.4 metres too high on average.'},
  {id: 'c9', start: 33.1, end: 37.8, text: "Even averaged over a team's matches, it's off by about the gap between teams,"},
  {id: 'c10', start: 38.0, end: 43.1, text: 'and all thirteen teams come out too high, though their order mostly holds (checked afterwards).'},
  {id: 'c11', start: 43.2, end: 50.3, text: "I'm interested in what happens when the limitations of our tracking data become indistinguishable from the tactical behaviour we're trying to measure."},
  {id: 'c12', start: 51.0, end: 54.1, text: 'To test a fix, I needed the truth.'},
  {id: 'c13', start: 54.2, end: 58.7, text: 'Just over a hundred thousand frames have all ten defenders on screen.'},
  {id: 'c14', start: 58.8, end: 63.9, text: 'I hid players using real camera views from other matches, with the ball in the same spot.'},
  {id: 'c16', start: 64.1, end: 68.4, text: 'I compared three ways to rebuild the line: visible players only;'},
  {id: 'c17', start: 68.8, end: 72.5, text: "a fill-in that puts each hidden defender at their role's usual spot;"},
  {id: 'c18', start: 72.6, end: 75.9, text: 'and an estimator that also reads where visible defenders stand.'},
  {id: 'c19', start: 76.1, end: 79.5, text: 'I wrote the plan down before running the analysis.'},
  {id: 'c20', start: 79.6, end: 82.9, text: 'Visible-only missed by 6.6 metres.'},
  {id: 'c21', start: 83.1, end: 88.4, text: 'The fill-in cut that to 3.5, removing almost all the bias.'},
  {id: 'c22', start: 88.6, end: 93.4, text: 'The estimator got to 1.8, better than the fill-in in all twenty matches.'},
  {id: 'c23', start: 94.0, end: 96.3, text: 'But the gain is all in the middle third.'},
  {id: 'c24', start: 96.5, end: 99.1, text: "In a team's own third I can't find one."},
  {id: 'c25', start: 99.4, end: 106.0, text: 'The rest was checked afterwards. At the real mix of hidden players, the edge is still about 1.6 metres.'},
  {
    id: 'c25b',
    start: 106.6,
    end: 116.9,
    text: 'The estimator cuts the big misses: the fill-in is over ten metres out on three percent of frames, the estimator on zero point two percent.',
  },
  {id: 'c26', start: 117.6, end: 123.4, text: "With the ball in your own or middle third, don't average a visible-only line height."},
  {
    id: 'c27',
    start: 123.6,
    end: 132.4,
    text: "Place hidden players by role: a team's average line error drops from 3.5 metres to 0.5, and to 0.3 with the estimator.",
  },
  {
    id: 'c28',
    start: 132.8,
    end: 139.8,
    text: "It assumes you know each hidden player's role, and says nothing about the attacking third, where there's no truth to test against.",
  },
  {
    id: 'c29',
    start: 140.1,
    end: 151.6,
    text: "It's all open: the code rebuilds every number, an explorer shows every held-out frame, and visible-shape, a Python package, runs the masking test on any shape metric.",
  },
  {id: 'c30', start: 151.9, end: 158.4, text: 'Code and explorer: link below.'},
];

/** Windows where the layout sensor checks every frame: each cut, each new-panel card, each caption change. */
const around = (t: number, before = 0.15, after = 0.55): [number, number] => [t - before, t + after];
export const TRANSITION_WINDOWS3: [number, number][] = [
  ...SEGS.filter((s) => s.k === 'new' || s.cut).flatMap((s) => [
    [s.a - 0.8, s.a + 1.0] as [number, number],
  ]),
  ...SEGMENTS3.map((s) => around(s.start)),
  around(T3.statFull),
  around(T3.statFullOut),
  around(T3.statHidden),
  around(T3.masksOut),
  around(T3.codeCard),
  around(T3.openCard),
];
