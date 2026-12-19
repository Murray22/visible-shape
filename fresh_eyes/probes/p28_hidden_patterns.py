"""PROBE 28 (visible-shape feasibility, DESCRIPTIVE ONLY): how many defenders are hidden, and which roles, by ball location.
(a) OBSERVED: in all thinned in-play defending frames with ball xy and ball a < 2L/3, hidden = outfield defender not detected (extrapolated or
    unlisted).  Hidden count distribution and role mix per ball cell.
(b) POLYGON-IMPLIED (mask realism, no shape): for each thinned full-view target frame, draw 5 donor camera polygons (seed 20261009) from donors
    within 3 m of the target ball in OTHER matches, and count how many of the target's 10 defenders fall outside the polygon (hidden count) and
    which roles.  Compare with (a) per depth third.  NOTHING about shape (line height, width, depth, area) is computed from either set."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p25_defframes import *
from p26_ballzones import cell, DEPTH, LAT
def inpoly(px, py, poly):
    x = poly[:, 0::2]; y = poly[:, 1::2]; ins = np.zeros(px.shape, bool)
    for i in range(4):
        j = (i + 3) % 4
        xi, yi, xj, yj = x[:, i:i + 1], y[:, i:i + 1], x[:, j:j + 1], y[:, j:j + 1]
        ins ^= ((yi > py) != (yj > py)) & (px < (xj - xi) * (py - yi) / (yj - yi + 1e-12) + xi)
    return ins
def hist_row(h, lab):
    n = len(h); return '%s | n=%d | mean hidden %.2f | P(0) %.3f | P(>=1) %.3f | P(>=3) %.3f | P(>=5) %.3f | P(visible<4, i.e. hidden>=7) %.3f' % (lab, n, h.mean(), (h == 0).mean(), (h >= 1).mean(), (h >= 3).mean(), (h >= 5).mean(), (h >= 7).mean())
if __name__ == '__main__':
    R = [load(m) for m in match_ids()]
    cat = lambda k: np.concatenate([r[k] for r in R])
    mid = cat('mid'); ba = cat('ba'); bb = cat('bb'); L = cat('L'); th = np.concatenate([thin(r) for r in R]); fv = np.concatenate([fullview(r) for r in R])
    S = cat('S'); GR = cat('GR'); AC = cat('AC'); A = cat('A'); B = cat('B'); poly = cat('poly'); has = np.isfinite(poly).all(1)
    okb = np.isfinite(ba) & np.isfinite(bb); cl = np.concatenate([cell(r) for r in R]); dep = cl // 3
    obs = th & okb & (ba < 2 * L / 3)
    hid = (S != 1).sum(1)   # nout==10 always here
    print('(a) OBSERVED hidden defenders per thinned in-play defending frame (ball a < 2L/3)')
    print(hist_row(hid[obs], 'all'))
    for c in range(6): print(hist_row(hid[obs & (cl == c)], '%s/%s' % (DEPTH[c // 3], LAT[c % 3])))
    print('\n    OBSERVED hidden-row share by position group, by depth third (rows: hidden / on-pitch outfield rows of that group)')
    for dd in (0, 1):
        m = obs & (dep == dd)
        print(DEPTH[dd], {GROUPS[g]: round(float(((S[m] != 1) & (GR[m] == g)).sum() / (GR[m] == g).sum()), 3) for g in range(5)})
    print('    OBSERVED share of all hidden rows by group (ball a < 2L/3): ', {GROUPS[g]: round(float(((S[obs] != 1) & (GR[obs] == g)).sum() / (S[obs] != 1).sum()), 3) for g in range(5)})
    print('    OBSERVED hidden-row share by acronym (hidden / rows; n rows >= 2000 only):')
    for ai, a in enumerate(ACR):
        n = (AC[obs] == ai).sum()
        if n >= 2000: print('      %s rows %d hidden %.3f' % (a, n, ((S[obs] != 1) & (AC[obs] == ai)).sum() / n))
    # (b) polygon-implied
    rng = np.random.default_rng(20261009)
    tgt = np.flatnonzero(fv & th & okb & (ba < 2 * L / 3)); don = np.flatnonzero(th & okb & has)
    Dxy = np.stack([ba[don], bb[don]], 1); Dm = mid[don]
    hb = []; hb_t = []; grp_h = np.zeros(5); grp_n = np.zeros(5)
    for lo in range(0, len(tgt), 500):
        t = tgt[lo:lo + 500]
        d = np.hypot(ba[t][:, None] - Dxy[None, :, 0], bb[t][:, None] - Dxy[None, :, 1]); d[mid[t][:, None] == Dm[None, :]] = np.inf
        for i, ti in enumerate(t):
            cand = np.flatnonzero(d[i] <= 3.0)
            pick = rng.choice(cand, size=5, replace=True)
            px = (L[ti] / 2 - A[ti])[None, :].repeat(5, 0); py = B[ti][None, :].repeat(5, 0)
            ins = inpoly(px, py, poly[don[pick]])
            hb.append((~ins).sum(1)); hb_t.append(ti)
            for g in range(5): grp_h[g] += ((~ins) & (GR[ti] == g)[None, :]).sum(); grp_n[g] += 5 * (GR[ti] == g).sum()
    hb = np.array(hb); hb_t = np.array(hb_t)
    print('\n(b) POLYGON-IMPLIED hidden defenders when 5 ball-matched donor polygons (<= 3 m, other matches) are placed over each full-view target (targets %d, masks %d)' % (len(hb_t), hb.size))
    print(hist_row(hb.ravel(), 'all'))
    for c in range(6):
        s = cl[hb_t] == c; print(hist_row(hb[s].ravel(), '%s/%s' % (DEPTH[c // 3], LAT[c % 3])))
    print('    POLYGON-IMPLIED hidden-row share by position group:', {GROUPS[g]: round(float(grp_h[g] / grp_n[g]), 3) for g in range(5)})
    print('    POLYGON-IMPLIED share of all hidden rows by group:', {GROUPS[g]: round(float(grp_h[g] / grp_h.sum()), 3) for g in range(5)})
    print('\n(a) vs (b) by depth third: mean hidden observed (all defending frames) | mean hidden polygon-implied on full-view targets | observed among NON-full-view frames')
    for dd in (0, 1):
        print(DEPTH[dd], '%.2f | %.2f | %.2f' % (hid[obs & (dep == dd)].mean(), hb[dep[hb_t] == dd].mean(), hid[obs & (dep == dd) & ~fv].mean()))
