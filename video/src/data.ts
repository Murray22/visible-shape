// Typed view of the exported media data (copied into public/data by `npm run data`; never committed).
import frameJson from '../public/data/video_frame.json';
import teamJson from '../public/data/team_table.json';

export interface Player {
  player_id: number;
  role_acronym: string;
  visible: boolean;
  a: number; // metres from own goal line
  b: number;
  x: number; // pitch display coordinates: x = a - 52, y = b
  y: number;
  fill_a: number | null;
  fill_b: number | null;
  fill_x: number | null;
  fill_y: number | null;
}

export const frame = frameJson as unknown as {
  match_id: number;
  frame: number;
  ball: {a: number; b: number; x: number; y: number};
  players: Player[];
  donor_polygon: {display_xy: [number, number][]};
  line_height: {a: {truth: number; V: number; F: number; E: number}};
  line_error_vs_truth: {V: number; F: number; E: number};
};

export interface Team {
  team_name: string;
  true_mean: number;
  V_mean: number;
  F_mean: number;
  E_mean: number;
}
export const teams = ([...(teamJson as unknown as {teams: Team[]}).teams]).sort(
  (p, q) => p.true_mean - q.true_mean,
);

const meanOfDeepest4 = (xs: number[]) => {
  const d = [...xs].sort((p, q) => p - q).slice(0, 4);
  return d.reduce((s, v) => s + v, 0) / 4;
};

export const players = frame.players;
export const hidden = players.filter((p) => !p.visible);
export const visibleP = players.filter((p) => p.visible);

const deepest4Ids = (items: {id: number; a: number}[]) =>
  [...items].sort((p, q) => p.a - q.a).slice(0, 4).map((i) => i.id);
export const deepTruth = deepest4Ids(players.map((p) => ({id: p.player_id, a: p.a})));
export const deepV = deepest4Ids(visibleP.map((p) => ({id: p.player_id, a: p.a})));
export const deepF = deepest4Ids(
  players.map((p) => ({id: p.player_id, a: p.visible ? p.a : (p.fill_a as number)})),
);

export const LH = frame.line_height.a;
// The line heights recomputed from the player positions must equal the export; a mismatch is a build error.
const recomputed = {
  truth: meanOfDeepest4(players.map((p) => p.a)),
  V: meanOfDeepest4(visibleP.map((p) => p.a)),
  F: meanOfDeepest4(players.map((p) => (p.visible ? p.a : (p.fill_a as number)))),
};
(['truth', 'V', 'F'] as const).forEach((k) => {
  if (Math.abs(recomputed[k] - LH[k]) > 1e-6) {
    throw new Error(`line height ${k}: export ${LH[k]} != recomputed ${recomputed[k]}`);
  }
});

// One decimal, as shown on screen. Display rounding of the export values (see CLAIMS.md media rows).
export const fmt1 = (v: number) => v.toFixed(1);
export const fmtSigned1 = (v: number) => (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(1);
