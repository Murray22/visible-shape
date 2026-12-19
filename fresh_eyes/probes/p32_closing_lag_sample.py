"""PROBE 32 (closing-lag feasibility, DESCRIPTIVE ONLY; no association of clearance with closing is computed anywhere).
For the draft's 2,663 decisions (build_episodes) and candidate pre-release anchors t0 in {-3.0,-2.5,-2.0,-1.5,-1.0,-0.5} s:
 * snapshot validity: corridor_snapshot(...) not None (target frame present, passer+receiver listed, >= 8 listed per side);
 * in-possession: frame at t0 is at or after the passer's possession start;
 * the lane-defining opponent (argmin segment_distance to the passer-receiver segment, as FAIR_BASELINE S3 defines it) and the
   draft's closing defender (snapshot.nearest_defender_id, nearest to the passer): present at t0 and t0+0.5 s (closing_speed not None
   for a one-sided window [t0, t0+0.5 s]), detected at t0 and at t0+0.5 s;
 * identity stability vs the -0.5 s anchor, and overlap of the two defender roles;
 * counts for the control options (possession age, non-line-break option lanes).
Counts and shares only. Per-row marginals are cached to ~/.cache/football-closing_lag/lag_table.pkl for p33 (marginal distributions).
Run: python -I fresh_eyes/probes/p32_closing_lag_sample.py   (streams each tracking file once; a few minutes)."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, SRC, TRK
sys.path.insert(0, os.path.join(ROOT, 'src'))
import numpy as np, pandas as pd
from football_corridor.corridor import corridor_snapshot, closing_speed, player_positions, segment_distance
from football_corridor.episodes import build_episodes, team_of, _load_all, _eligible
from football_corridor.tracking import extract_frames
from pathlib import Path

LAGS = [-3.0, -2.5, -2.0, -1.5, -1.0, -0.5]
CACHE = os.path.expanduser('~/.cache/football-closing_lag'); os.makedirs(CACHE, exist_ok=True)
PKL = f'{CACHE}/lag_table.pkl'

def lane_defender(frame, passer_id, receiver_id, teams):
    """Opponent attaining corridor clearance at this frame (argmin segment_distance), same opponent set as corridor_snapshot."""
    pos = player_positions(frame); atk = teams[passer_id]
    opp = {p: xy[:2] for p, xy in pos.items() if teams.get(p) != atk}
    pxy, rxy = pos[passer_id][:2], pos[receiver_id][:2]
    return min(opp, key=lambda p: segment_distance(opp[p], pxy, rxy))

def best_nonlb_receivers(source_dir):
    """decision_id -> player_id of the highest-scored non-line-break option (None if there is none). Probe-only helper."""
    allo, _ = _load_all(source_dir); o = _eligible(allo)
    o = o[~o.line_break].sort_values(['decision_id', 'passing_option_score'], ascending=[True, False]).drop_duplicates('decision_id')
    return dict(zip(o.decision_id, o.player_id.astype(int)))

def build_lag_table():
    src = Path(SRC).parent  # data/raw/source
    ep = build_episodes(src); nonlb = best_nonlb_receivers(src)
    rows = []
    for mid, g in ep.groupby('match_id'):
        rel = g.release_frame.dropna().astype(int).tolist()
        wanted = {r - k for r in rel for k in range(0, 36)}
        frames = extract_frames(Path(TRK) / f'{mid}_tracking_extrapolated.jsonl', wanted)
        teams = team_of(src, mid)
        for r in g.itertuples():
            if pd.isna(r.release_frame): continue
            R = int(r.release_frame); pid = int(r.passer_id); rid = int(r.receiver_id)
            for lag in LAGS:
                k = int(round(-lag * 10)); f0, f1 = R - k, R - k + 5
                row = dict(decision_id=r.decision_id, match_id=mid, lag=lag, selected=bool(r.selected_line_break), poss_age_s=(f0 - r.possession_frame_start) / 10,
                           has_nonlb=bool(r.choice_set_size > r.n_line_break), valid=False)
                snap = corridor_snapshot(frames, R, k, 2, 0.2, pid, rid, teams, r.attacking_side, int(r.selected_receiver_id))
                if snap is not None:
                    fr0, fr1 = frames[f0], frames.get(f1)
                    P0 = player_positions(fr0); P1 = player_positions(fr1) if fr1 is not None else {}
                    lane_id = lane_defender(fr0, pid, rid, teams); near_id = snap.nearest_defender_id
                    cn = closing_speed(fr0, fr1, pid, near_id, 0.5); cl = closing_speed(fr0, fr1, pid, lane_id, 0.5)
                    row.update(valid=True, clearance=snap.corridor_clearance_m, lane_id=lane_id, near_id=near_id,
                               pass_det0=P0[pid][2], rec_det0=P0[rid][2], lane_det0=P0[lane_id][2], near_det0=P0[near_id][2],
                               pass_det1=P1.get(pid, (0, 0, None))[2] if pid in P1 else None, near_det1=P1[near_id][2] if near_id in P1 else None,
                               lane_det1=P1[lane_id][2] if lane_id in P1 else None,
                               near_present1=near_id in P1, lane_present1=lane_id in P1,
                               closing_near=cn, closing_lane=cl)
                    # non-line-break option lane (control candidate): snapshot validity only
                    if r.decision_id in nonlb:
                        s2 = corridor_snapshot(frames, R, k, 2, 0.2, pid, nonlb[r.decision_id], teams, r.attacking_side, int(r.selected_receiver_id))
                        row['nonlb_valid'] = s2 is not None
                rows.append(row)
        print('match', mid, 'done', flush=True)
    return pd.DataFrame(rows)

def pct(a, b): return f'{a:6d} / {b:6d} = {100 * a / b:5.1f}%' if b else f'{a:6d} / {b:6d}'

if __name__ == '__main__':
    if os.path.exists(PKL):
        T = pickle.load(open(PKL, 'rb'))
    else:
        T = build_lag_table(); pickle.dump(T, open(PKL, 'wb'))
    ep = build_episodes(Path(SRC).parent)
    print(f'decisions (build_episodes) {len(ep)}; rows {len(T)} (decisions x {len(LAGS)} anchors)')
    d = (ep.release_frame - ep.possession_frame_start) / 10
    print('\n(0) possession age at release (s), all decisions: quantiles 10/25/50/75/90 =', np.round(d.quantile([.1, .25, .5, .75, .9]).to_numpy(), 2))
    print('    decisions with possession age >= x s (so the passer already holds the ball at release - x):')
    for x in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0): print(f'      >= {x:3.1f} s: {pct(int((d >= x).sum()), len(d))}')
    n_nonlb = int((ep.choice_set_size > ep.n_line_break).sum())
    print(f'    decisions with at least one non-line-break option (control lanes exist): {pct(n_nonlb, len(ep))}')
    print('\n(1) SAMPLE BY ANCHOR t0 (closing window = [t0, t0 + 0.5 s], one-sided; defender fixed by id at t0)')
    hdr = 'lag    valid_snapshot  in_possession  | NEAREST-to-passer defender (draft closing): closing_ok  detected_t0&t1 | LANE-defining defender: closing_ok  detected_t0&t1 | non-LB lane valid'
    print(hdr)
    for lag in LAGS:
        x = T[T.lag == lag]; v = x[x.valid]; vp = v[v.poss_age_s >= 0]
        n = len(x)
        nn = vp[vp.closing_near.notna()]; nl = vp[vp.closing_lane.notna()]
        nnd = nn[(nn.near_det0 == True) & (nn.near_det1 == True) & (nn.pass_det0 == True) & (nn.pass_det1 == True)]
        nld = nl[(nl.lane_det0 == True) & (nl.lane_det1 == True) & (nl.pass_det0 == True) & (nl.pass_det1 == True)]
        nlb = vp[vp.get('nonlb_valid', pd.Series(False, index=vp.index)) == True]
        print(f'{lag:+.1f}   {pct(len(v), n)}  {pct(len(vp), n)} | {pct(len(nn), n)}  {pct(len(nnd), n)} | {pct(len(nl), n)}  {pct(len(nld), n)} | {pct(len(nlb), n)}')
    print('\n    (all pre-possession rows are excluded above; the share of VALID snapshots that fall before the passer\'s possession start:)')
    for lag in LAGS:
        v = T[(T.lag == lag) & T.valid]; print(f'      {lag:+.1f} s: {pct(int((v.poss_age_s < 0).sum()), len(v))}')
    print('      anchor: the draft disclosed 228 of 2,656 valid snapshots before possession start at -0.5 s')
    print('\n(2) DETECTION at t0 and at t0+0.5 s, among valid in-possession snapshots')
    for lag in LAGS:
        vp = T[(T.lag == lag) & T.valid & (T.poss_age_s >= 0)]
        n = len(vp)
        f = lambda c: 100 * (vp[c] == True).mean()
        print(f'{lag:+.1f} n={n:5d}  passer det t0 {f("pass_det0"):5.1f}%  receiver det t0 {f("rec_det0"):5.1f}%  lane-defender det t0 {f("lane_det0"):5.1f}% t0+.5 {f("lane_det1"):5.1f}% (present t0+.5 {100*vp.lane_present1.mean():5.1f}%)  nearest det t0 {f("near_det0"):5.1f}% t0+.5 {f("near_det1"):5.1f}% (present t0+.5 {100*vp.near_present1.mean():5.1f}%)  passer det t0+.5 {f("pass_det1"):5.1f}%')
    print('\n(3) IDENTITY: same player as at the -0.5 s anchor? (decisions valid and in possession at both anchors; the -0.5 s anchor defender vs the t0 defender)')
    ref = T[(T.lag == -0.5) & T.valid & (T.poss_age_s >= 0)].set_index('decision_id')
    for lag in LAGS[:-1]:
        x = T[(T.lag == lag) & T.valid & (T.poss_age_s >= 0)].set_index('decision_id'); j = x.join(ref[['lane_id', 'near_id']], rsuffix='_ref', how='inner')
        print(f'{lag:+.1f} n={len(j):5d}  lane-defender differs from -0.5 s lane-defender: {100*(j.lane_id != j.lane_id_ref).mean():5.1f}%   nearest-to-passer differs: {100*(j.near_id != j.near_id_ref).mean():5.1f}%')
    print('    overlap of the two roles at the same anchor (valid in-possession): share where the lane-defining opponent IS the nearest-to-passer opponent')
    for lag in LAGS:
        vp = T[(T.lag == lag) & T.valid & (T.poss_age_s >= 0)]; print(f'      {lag:+.1f} s: {100*(vp.lane_id == vp.near_id).mean():5.1f}% of {len(vp)}')
    print('\n(4) COMMON SAMPLES (valid snapshot + in possession + closing computable at every listed anchor) for each defender role')
    for role, ccol in (('nearest', 'closing_near'), ('lane', 'closing_lane')):
        for lags in ([-1.0, -0.5], [-1.5, -1.0, -0.5], [-2.0, -1.5, -1.0, -0.5], [-2.0, -1.5], [-3.0, -2.5, -2.0, -1.5, -1.0, -0.5]):
            ids = None
            for lag in lags:
                x = T[(T.lag == lag) & T.valid & (T.poss_age_s >= 0) & T[ccol].notna()]
                s = set(x.decision_id); ids = s if ids is None else ids & s
            m = ep.set_index('decision_id').loc[sorted(ids)].match_id
            print(f'    {role:8s} anchors {lags}: n={len(ids):5d} decisions in {m.nunique()} matches (min/median per match {m.value_counts().min()}/{int(m.value_counts().median())})')
    print('\n(5) FULL DETECTED STRATUM for the nearest-defender closing (passer + nearest defender detected at t0 and t0+.5, receiver and lane-defender detected at t0), in-possession:')
    for lag in LAGS:
        vp = T[(T.lag == lag) & T.valid & (T.poss_age_s >= 0) & T.closing_near.notna()]
        m = vp[(vp.near_det0 == True) & (vp.near_det1 == True) & (vp.pass_det0 == True) & (vp.pass_det1 == True) & (vp.rec_det0 == True) & (vp.lane_det0 == True)]
        print(f'      {lag:+.1f} s: {pct(len(m), len(vp))}   matches {m.match_id.nunique()}')
    print('\n(6) PROPOSED ANALYSIS SAMPLES (counts only): common sample over the listed anchors = valid + in possession + nearest-defender closing computable at each;')
    print('    DETECTED version additionally needs, at EVERY listed anchor, passer and nearest defender detected at t0 and t0+0.5 s and receiver and lane-defender detected at t0.')
    for lags in ([-1.0, -0.5], [-1.5, -1.0, -0.5], [-2.0, -1.5], [-2.0, -1.5, -1.0, -0.5]):
        ids_all = None; ids_det = None
        for lag in lags:
            x = T[(T.lag == lag) & T.valid & (T.poss_age_s >= 0) & T.closing_near.notna()]
            xd = x[(x.near_det0 == True) & (x.near_det1 == True) & (x.pass_det0 == True) & (x.pass_det1 == True) & (x.rec_det0 == True) & (x.lane_det0 == True)]
            a, b = set(x.decision_id), set(xd.decision_id)
            ids_all = a if ids_all is None else ids_all & a; ids_det = b if ids_det is None else ids_det & b
        mm = ep.set_index('decision_id').loc[sorted(ids_det)].match_id.value_counts()
        sel = ep.set_index('decision_id').loc[sorted(ids_all)].selected_line_break
        print(f'    anchors {lags}: common n={len(ids_all)} (played line break {int(sel.sum())}, not played {int((~sel).sum())}); detected n={len(ids_det)} in {mm.size} matches (min/median per match {mm.min()}/{int(mm.median())})')
