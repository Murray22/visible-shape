"""PROBE 26 (visible-shape feasibility, DESCRIPTIVE ONLY): spread of full-view defending frames across ball-location cells.
Cells: depth = ball distance from the defending team's own goal line `a` in thirds of the pitch length (own third / middle / opponent third),
lateral = ball b (canonical y) in left (< -11.3) / central (|b| <= 11.3) / right (> 11.3).  (Left/right are in the defending team's canonical
frame; the 180-degree rotation keeps team-relative sides.)  Also: do the full-view frames sit where the ball is, compared with all defending
frames (a transport descriptive), and how large the camera polygon is in full-view vs all defending frames.  No shape error is computed."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p25_defframes import *
DEPTH = ['own third', 'middle third', 'opp third']; LAT = ['left', 'central', 'right']
def cell(r):
    L = r['L']; a = r['ba']; b = r['bb']
    di = np.where(a < L / 3, 0, np.where(a < 2 * L / 3, 1, 2)); li = np.where(b < -11.3, 0, np.where(b <= 11.3, 1, 2))
    return di * 3 + li
def area(poly):
    xs = poly[:, 0::2]; ys = poly[:, 1::2]
    return 0.5 * np.abs(sum(xs[:, i] * ys[:, (i + 1) % 4] - xs[:, (i + 1) % 4] * ys[:, i] for i in range(4)))
if __name__ == '__main__':
    R = [load(m) for m in match_ids()]
    names = {}
    allc = np.concatenate([cell(r) for r in R]); ok = np.concatenate([np.isfinite(r['ba']) & np.isfinite(r['bb']) for r in R])
    fv = np.concatenate([fullview(r) for r in R]); th = np.concatenate([thin(r) for r in R])
    mids = np.concatenate([r['mid'] for r in R]); teams = np.concatenate([r['team'] for r in R])
    bdet = np.concatenate([r['bdet'] for r in R]); poly = np.concatenate([r['poly'] for r in R]); has = np.isfinite(poly).all(1)
    A = np.full(len(has), np.nan); A[has] = area(poly[has])
    print('defending frames with ball xy: %d of %d (%.4f) ; ball detected (is_detected==1) among those: %.3f ; among full-view: %.3f' % (ok.sum(), len(ok), ok.mean(), (bdet[ok] == 1).mean(), (bdet[fv] == 1).mean()))
    print('camera polygon present: all defending frames %.3f ; full-view frames %.3f' % (has.mean(), has[fv].mean()))
    print('\nCELL | all defending frames | share | full-view | share of full-view | full-view / all (within cell) | thinned full-view | matches with >=20 thinned | teams with >=20 thinned | polygon area median m2 (all) | (full-view)')
    tot_all = ok.sum(); tot_fv = (fv & ok).sum()
    tv = 0
    for c in range(9):
        m = ok & (allc == c); mf = m & fv; mt = mf & th
        nm = sum(1 for x in np.unique(mids) if (mt & (mids == x)).sum() >= 20); nt = sum(1 for x in np.unique(teams) if (mt & (teams == x)).sum() >= 20)
        pa = np.nanmedian(A[m & has]) if (m & has).any() else np.nan; pf = np.nanmedian(A[mf & has]) if (mf & has).any() else np.nan
        tv += abs(m.sum() / tot_all - mf.sum() / tot_fv) / 2
        print('%s/%s | %d | %.3f | %d | %.3f | %.3f | %d | %d | %d | %.0f | %.0f' % (DEPTH[c // 3], LAT[c % 3], m.sum(), m.sum() / tot_all, mf.sum(), mf.sum() / tot_fv, mf.sum() / max(1, m.sum()), mt.sum(), nm, nt, pa, pf))
    print('total-variation distance between the ball-cell distribution of all defending frames and of full-view frames: %.3f' % tv)
    print('\nBy depth (marginal): depth | all frames share | full-view share of cell')
    for i in range(3):
        m = ok & (allc // 3 == i); mf = m & fv; print(DEPTH[i], '%.3f %.3f' % (m.sum() / tot_all, mf.sum() / m.sum()))
    print('\nPer-match full-view thinned frames by depth third (rows = matches): own / middle / opp')
    for x in np.unique(mids):
        row = [int((ok & fv & th & (mids == x) & (allc // 3 == i)).sum()) for i in range(3)]
        print(x, *row)
    print('\nBall a (distance from own goal line, m) quantiles 5/25/50/75/95: all defending %s ; full-view %s' % (
        np.round(np.quantile(np.concatenate([r['ba'] for r in R])[ok], [.05, .25, .5, .75, .95]), 1), np.round(np.quantile(np.concatenate([r['ba'] for r in R])[ok & fv], [.05, .25, .5, .75, .95]), 1)))
    print('Polygon area m2 quantiles 10/50/90: all %s ; full-view %s' % (np.round(np.nanquantile(A[has], [.1, .5, .9])), np.round(np.nanquantile(A[has & fv], [.1, .5, .9]))))
