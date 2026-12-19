"""PROBE 25 (visible-shape feasibility, stage 1; DESCRIPTIVE ONLY): define in-play DEFENDING frames in a canonical frame and count
full-view frames (every on-pitch outfield defender detected).  No shape error of any kind is computed here or in p26-p31.

Definitions used by every p25-p31 probe (importable: build()/load()):
  in play      : frame in [frame_start, frame_end) of a phases_of_play row (half-open; phase boundaries share a frame), period > 0.
  defending    : the team that is NOT phases.team_in_possession_id for that phase.  One defending team per frame.
  canonical    : own goal at x = g*L/2 with g = +1 if the possessing team attacks left_to_right (the defender's own goal is then at +x) else -1 (phases.attacking_side);
                 x' = g*x, y' = g*y (180-degree rotation, keeps left/right);  a = L/2 - x'  (metres from own goal line, larger = higher),
                 b = y'.
  outfield def : defending-team players on pitch (match.json playing_time) with position_group != 'Other' (Other = goalkeepers, p05).
  full view    : n_on_outfield == 10 and all 10 are is_detected == 1 and ball x,y present.
Caches per match to <data/cache>/visible_shape/dfr_<mid>.npz (scratch, gitignored)."""
import os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np, collections

WORK = os.path.join(CACHE_BASE, 'visible_shape')   # repo-local (data/cache/), gitignored; FOOTBALL_CACHE_DIR overrides
os.makedirs(WORK, exist_ok=True)
NS = 10   # slots

def all_acronyms():
    s = set()
    for mid in match_ids():
        for p in match_json(mid)['players']:
            s.add((p['player_role'] or {}).get('acronym'))
    s.discard(None)
    return sorted(s)
ACR = all_acronyms()
ACR_IX = {a: i for i, a in enumerate(ACR)}
GROUPS = ['Central Defender', 'Full Back', 'Midfield', 'Wide Attacker', 'Center Forward']
GRP_IX = {g: i for i, g in enumerate(GROUPS)}

def build(mid):
    d = dense(mid); m = d['match']; L = float(m['pitch_length'])
    fr = d['frames']; F = len(fr)
    pid = -np.ones(F, int); poss_side = np.zeros(F, int); gdir = np.zeros(F, int)
    home_id = m['home_team']['id']
    with open(f'{SRC}/matches/{mid}/{mid}_phases_of_play.csv') as f:
        for k, r in enumerate(csv.DictReader(f)):
            s = (fr >= int(r['frame_start'])) & (fr < int(r['frame_end']))
            pid[s] = k
            poss_side[s] = 1 if int(r['team_in_possession_id']) == home_id else 2
            gdir[s] = 1 if r['attacking_side'] == 'left_to_right' else -1
    inplay = pid >= 0
    side = d['side']; role = d['role']
    info = {p['id']: p for p in m['players']}
    acr = np.array([ACR_IX.get((info[p]['player_role'] or {}).get('acronym'), -1) for p in d['pids']])
    grp = np.array([GRP_IX.get(r, -1) for r in role])
    out = collections.defaultdict(list)
    chk = dict(gk_agree=0, gk_n=0, pg_agree=0, pg_n=0, drop_gt10=0)
    for defside in (1, 2):
        sel = inplay & (poss_side == 3 - defside)
        if not sel.any(): continue
        cols = np.flatnonzero((side == defside) & (role != 'Other'))
        gkc = np.flatnonzero((side == defside) & (role == 'Other'))
        on = d['on'][sel][:, cols]; nout = on.sum(1)
        g = gdir[sel]
        X = d['X'][sel][:, cols] * g[:, None]; Y = d['Y'][sel][:, cols] * g[:, None]
        Dst = d['D'][sel][:, cols]
        keep = nout <= NS
        chk['drop_gt10'] += (~keep).sum()
        # GK sign check (listed GK x, canonical own goal should be at +L/2 => canonical gk x > 0)
        gx = d['X'][sel][:, gkc] * g[:, None]
        gxm = np.nanmedian(np.where(d['D'][sel][:, gkc] >= 0, gx, np.nan), axis=1) if len(gkc) else np.full(sel.sum(), np.nan)
        ok = np.isfinite(gxm); chk['gk_n'] += ok.sum(); chk['gk_agree'] += (gxm[ok] > 0).sum()
        pg = d['poss_group'][sel]; ok2 = pg > 0
        chk['pg_n'] += ok2.sum(); chk['pg_agree'] += (pg[ok2] == 3 - defside).sum()
        # slots: on-pitch outfield columns in column order, padded
        idx = np.where(on, np.arange(len(cols))[None, :], 99)
        idx.sort(axis=1); idx = idx[:, :NS]
        valid = idx < 99; idc = np.where(valid, idx, 0)
        r_ = np.arange(sel.sum())[:, None]
        A = np.where(valid, L / 2 - X[r_, idc], np.nan); B = np.where(valid, Y[r_, idc], np.nan)
        S = np.where(valid, Dst[r_, idc], -2)
        AC = np.where(valid, acr[cols][idc], -1); GR = np.where(valid, grp[cols][idc], -1)
        ball = d['ball'][sel]
        pgx = (d['poss_group'][sel] == 3 - defside)
        ba = L / 2 - ball[:, 0] * g; bb = ball[:, 1] * g
        cn = d['corners'][sel] * np.repeat(g[:, None], 8, axis=1)
        for k_, v in dict(fidx=fr[sel], period=d['period'][sel], phase=pid[sel], side=np.full(sel.sum(), defside), g=g,
                          nout=nout, A=A, B=B, S=S, AC=AC, GR=GR, ba=ba, bb=bb, bdet=d['balldet'][sel], poly=cn,
                          pgagree=pgx, mid=np.full(sel.sum(), mid), L=np.full(sel.sum(), L)).items():
            out[k_].append(v[keep])
    res = {k: np.concatenate(v) for k, v in out.items()}
    # team ids per frame
    tid = np.where(res['side'] == 1, m['home_team']['id'], m['away_team']['id'])
    res['team'] = tid
    np.savez_compressed(f'{WORK}/dfr_{mid}.npz', **res)
    return res, chk

def load(mid):
    z = np.load(f'{WORK}/dfr_{mid}.npz')
    return {k: z[k] for k in z.files}

def fullview(r):
    return (r['nout'] == 10) & (r['S'] == 1).all(1) & np.isfinite(r['ba']) & np.isfinite(r['bb'])

def thin(r):
    return (r['fidx'] % 10 == 0)

if __name__ == '__main__':
    rows = []; chk_tot = collections.Counter()
    team_name = {}
    perteam = collections.defaultdict(lambda: dict(matches=set(), n=0, fv=0, fv1s=0, phases=set(), phases_all=set()))
    for mid in match_ids():
        r, chk = build(mid); chk_tot.update(chk)
        m = match_json(mid)
        team_name[m['home_team']['id']] = m['home_team']['name']; team_name[m['away_team']['id']] = m['away_team']['name']
        n = len(r['fidx']); n10 = (r['nout'] == 10).sum(); n9 = (r['nout'] >= 9).sum()
        det_all9 = ((r['S'] == 1) | (r['S'] == -2)).all(1) & (r['nout'] >= 9)
        fv = fullview(r); fv1 = fv & thin(r); chk_tot['fv_pgagree'] += (fv & r['pgagree']).sum(); chk_tot['fv_n'] += fv.sum(); chk_tot['all_pgagree'] += r['pgagree'].sum(); chk_tot['all_n'] += len(fv)
        rows.append((mid, n, n9, n10, det_all9.sum(), fv.sum(), fv1.sum(), len(set(r['phase'][fv])), len(set(r['phase']))))
        for t in set(r['team']):
            s = r['team'] == t; p = perteam[t]
            p['matches'].add(mid); p['n'] += (s & (r['nout'] == 10)).sum(); p['fv'] += (s & fv).sum(); p['fv1s'] += (s & fv1).sum()
            p['phases'].update((mid, x) for x in set(r['phase'][s & fv])); p['phases_all'].update((mid, x) for x in set(r['phase'][s]))
    print('DEFINITIONS: see module docstring (in play = phases half-open; defending = non-possessing team per phases_of_play; full view = 10 outfield on pitch, all detected, ball xy present)')
    print('\nPER MATCH: mid | in-play defending frames | with >=9 outfield | with ==10 outfield | >=9 outfield all detected | FULL-VIEW (==10, all detected, ball xy) | full-view thinned to 1 per s (frame%10==0) | phases with >=1 full-view frame | phases with defending frames')
    for r_ in rows: print(*r_)
    T = np.array([r_[1:] for r_ in rows], dtype=float)
    print('\nTOTAL: defending frames %d | >=9 outfield %d | ==10 outfield %d | >=9 all detected %d (p18 reported 15.8%% of 613,179 = 96.9k with poss_group definition) | FULL-VIEW %d | thinned %d' % tuple(T[:, :6].sum(0)))
    print('share full-view of ==10 frames: %.4f ; of >=9 frames: %.4f ; of all defending frames: %.4f' % (T[:, 3].sum() / T[:, 2].sum(), T[:, 3].sum() / T[:, 1].sum(), T[:, 3].sum() / T[:, 0].sum()))
    fvs = T[:, 4] / T[:, 2]
    print('per-match full-view share of ==10 frames: min %.3f median %.3f max %.3f ; per-match full-view frames: min %d median %d max %d ; thinned per match: min %d median %d max %d' % (
        fvs.min(), np.median(fvs), fvs.max(), T[:, 4].min(), np.median(T[:, 4]), T[:, 4].max(), T[:, 5].min(), np.median(T[:, 5]), T[:, 5].max()))
    print('matches with >= 300 thinned full-view frames: %d of 20 ; >= 100: %d ; >= 30: %d' % ((T[:, 5] >= 300).sum(), (T[:, 5] >= 100).sum(), (T[:, 5] >= 30).sum()))
    print('phases (defending-team phases) with >=1 full-view frame: %d of %d (%.3f)' % (T[:, 6].sum(), T[:, 7].sum(), T[:, 6].sum() / T[:, 7].sum()))
    print('\nPER TEAM (13): team | matches | ==10 defending frames | full-view | share | thinned full-view | phases with >=1 full-view / all phases')
    for t, p in sorted(perteam.items(), key=lambda kv: team_name[kv[0]]):
        print(team_name[t], len(p['matches']), int(p['n']), int(p['fv']), '%.3f' % (p['fv'] / p['n']), int(p['fv1s']), '%d/%d' % (len(p['phases']), len(p['phases_all'])))
    f1 = np.array([p['fv1s'] for p in perteam.values()]); print('teams: %d ; thinned full-view per team min %d median %d max %d' % (len(perteam), f1.min(), np.median(f1), f1.max()))
    print('\nCROSS-CHECKS: canonical orientation vs listed goalkeeper (share of GK-listed defending frames where GK median canonical x > 0): %.4f of %d' % (chk_tot['gk_agree'] / chk_tot['gk_n'], chk_tot['gk_n']))
    print('phases_of_play possession team vs tracking possession.group (share agree where group known): %.4f of %d' % (chk_tot['pg_agree'] / chk_tot['pg_n'], chk_tot['pg_n']))
    print('tracking possession.group also names the same defending team: %.4f of all defending frames, %.4f of full-view frames' % (chk_tot['all_pgagree'] / chk_tot['all_n'], chk_tot['fv_pgagree'] / chk_tot['fv_n']))
    print('defending frames with >10 outfield on pitch dropped: %d' % chk_tot['drop_gt10'])
