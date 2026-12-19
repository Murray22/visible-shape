"""PROBE 29 (visible-shape feasibility, DESCRIPTIVE ONLY): scale of the four candidate shape measures on FULL-VIEW frames (full information, no masks).
Measures on the 10 outfield defenders, canonical frame (a = distance from own goal line, b = lateral):
  LH   line height  = mean a of the 4 deepest (smallest a) outfield defenders
  W    width        = max b - min b over the 10
  DP   depth        = max a - min a over the 10 (team length)
  AREA compactness  = convex hull area of the 10 (m2)
Sample: thinned (frame%10==0) full-view frames with ball a < 2L/3.  Reports pooled SD, SD of team-match means, SD of the 13 team means,
one-way variance components (team / team-match within team / frame within team-match) and ICC(1) for team; the vendor cross-check (phases_of_play
team_out_of_possession_width/length_start vs our W/DP at the phase's first frame when that frame is full-view); the role (acronym) inventory.
No masks, no estimator and no error are computed."""
import os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p25_defframes import *
from p26_ballzones import cell, DEPTH, LAT
def hull_area(pts):
    p = sorted(map(tuple, pts))
    def half(P):
        h = []
        for q in P:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0: h.pop()
            h.append(q)
        return h
    lo = half(p); up = half(p[::-1]); hh = lo[:-1] + up[:-1]
    x = np.array([q[0] for q in hh]); y = np.array([q[1] for q in hh])
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
def measures(A, B):
    As = np.sort(A, axis=1)
    LH = As[:, :4].mean(1); W = B.max(1) - B.min(1); DP = A.max(1) - A.min(1)
    AR = np.array([hull_area(np.stack([a, b], 1)) for a, b in zip(A, B)])
    return dict(LH=LH, W=W, DP=DP, AREA=AR)
def anova(vals, grp, sub):
    """one-way unbalanced: grp = team, units = sub (team-match) means with weights; returns var_between_team, var_within_team (team-match level), icc"""
    df = {}
    for v, g, s in zip(vals, grp, sub): df.setdefault((g, s), []).append(v)
    tm = {k: np.mean(v) for k, v in df.items()}
    teams = sorted(set(k[0] for k in tm)); ng = {t: sum(1 for k in tm if k[0] == t) for t in teams}
    N = len(tm); k_ = len(teams)
    gm = np.mean(list(tm.values()))
    tmean = {t: np.mean([v for k, v in tm.items() if k[0] == t]) for t in teams}
    ssb = sum(ng[t] * (tmean[t] - gm) ** 2 for t in teams); ssw = sum((v - tmean[k[0]]) ** 2 for k, v in tm.items())
    msb = ssb / (k_ - 1); msw = ssw / (N - k_)
    n0 = (N - sum(n ** 2 for n in ng.values()) / N) / (k_ - 1)
    vb = max(0.0, (msb - msw) / n0)
    return vb, msw, vb / (vb + msw), np.array([tmean[t] for t in teams]), np.array(list(tm.values()))
if __name__ == '__main__':
    R = [load(m) for m in match_ids()]
    cat = lambda k: np.concatenate([r[k] for r in R])
    mid = cat('mid'); team = cat('team'); ba = cat('ba'); bb = cat('bb'); L = cat('L'); th = np.concatenate([thin(r) for r in R]); fv = np.concatenate([fullview(r) for r in R])
    A = cat('A'); B = cat('B'); AC = cat('AC'); fidx = cat('fidx'); ph = cat('phase')
    sel = np.flatnonzero(fv & th & (ba < 2 * L / 3))
    M = measures(A[sel], B[sel]); cl = np.concatenate([cell(r) for r in R])[sel]
    print('sample: thinned full-view frames, ball a < 2L/3: %d frames, %d team-matches, %d matches, %d teams' % (len(sel), len(set(zip(team[sel], mid[sel]))), len(set(mid[sel])), len(set(team[sel]))))
    tmn = {}
    for k in set(zip(team[sel], mid[sel])): tmn[k] = ((team[sel] == k[0]) & (mid[sel] == k[1])).sum()
    print('thinned frames per team-match: min %d median %d max %d ; team-matches with < 20 frames: %d' % (min(tmn.values()), np.median(list(tmn.values())), max(tmn.values()), sum(v < 20 for v in tmn.values())))
    print('\nMEASURE | mean | pooled frame SD | SD of team-match means | SD of 13 team means (equal-weight over team-matches) | var-comp SD: between-team | between team-match within team | frame within team-match | ICC(1) team (on team-match means)')
    for nm, v in M.items():
        vb, msw, icc, tmeans, tmm = anova(v, team[sel], mid[sel])
        # frame within team-match
        wv = np.mean([np.var(v[(team[sel] == k[0]) & (mid[sel] == k[1])], ddof=1) for k in tmn if tmn[k] >= 2])
        print('%s | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f' % (nm, v.mean(), v.std(ddof=1), tmm.std(ddof=1), tmeans.std(ddof=1), np.sqrt(vb), np.sqrt(msw), np.sqrt(wv), icc))
    print('\nLH by ball depth third: mean LH, pooled SD (full-view frames)')
    for dd in (0, 1): s = (cl // 3) == dd; print(DEPTH[dd], s.sum(), '%.2f %.2f' % (M['LH'][s].mean(), M['LH'][s].std(ddof=1)))
    print('Correlation matrix of the four measures (frame level):'); mm = np.corrcoef(np.stack(list(M.values())))
    print(np.round(mm, 2))
    # vendor cross-check
    vx = []
    for mid_ in match_ids():
        r = load(mid_); rows = list(csv.DictReader(open(f'{SRC}/matches/{mid_}/{mid_}_phases_of_play.csv')))
        f = fullview(r)
        for k, row in enumerate(rows):
            s = np.flatnonzero(f & (r['phase'] == k) & (r['fidx'] == int(row['frame_start'])))
            if len(s) and row['team_out_of_possession_width_start'] != '' and row['team_out_of_possession_length_start'] != '':
                m_ = measures(r['A'][s[:1]], r['B'][s[:1]])
                vx.append((m_['W'][0], m_['DP'][0], float(row['team_out_of_possession_width_start']), float(row['team_out_of_possession_length_start'])))
    vx = np.array(vx)
    print('\nVENDOR CROSS-CHECK (phases_of_play team_out_of_possession_*_start vs our measure at the same first frame, full-view only): n=%d' % len(vx))
    print(' r(W, vendor width) = %.2f ; mean ours %.1f vendor %.1f ; r(DP, vendor length) = %.2f ; mean ours %.1f vendor %.1f' % (
        np.corrcoef(vx[:, 0], vx[:, 2])[0, 1], vx[:, 0].mean(), vx[:, 2].mean(), np.corrcoef(vx[:, 1], vx[:, 3])[0, 1], vx[:, 1].mean(), vx[:, 3].mean()))
    # role inventory
    print('\nROLE INVENTORY on the %d sample frames (10 slots each)' % len(sel))
    acs = AC[sel]; AA = A[sel]; BB = B[sel]
    dup = np.mean([len(set(row)) < 10 for row in acs]); print('share of frames with a repeated acronym among the 10: %.3f' % dup)
    print('acronym | player-rows | mean a | mean b | sd b')
    for ai, a in enumerate(ACR):
        m = acs == ai
        if m.sum(): print('%s | %d | %.1f | %.1f | %.1f' % (a, m.sum(), AA[m].mean(), BB[m].mean(), BB[m].std()))
    # acronym x cell counts (training-set cell sizes for a role/ball-zone average)
    cnt = np.array([[ (acs[cl == c] == ai).sum() for c in range(6)] for ai in range(len(ACR))])
    nz = cnt[cnt.sum(1) > 0]
    print('acronym x ball-cell player-row counts: cells with 0 rows %d, < 100 rows %d, >= 100 rows %d (of %d non-empty-acronym cells)' % ((nz == 0).sum(), ((nz > 0) & (nz < 100)).sum(), (nz >= 100).sum(), nz.size))
