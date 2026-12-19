"""PROBE 27 (visible-shape feasibility, DESCRIPTIVE ONLY): can real camera views be matched on ball location?
Targets : thinned (frame%10==0) full-view frames with ball a < 2L/3 (own + middle third; p26: the opponent third has ~3% full-view and is excluded).
Donors  : thinned in-play defending frames of OTHER matches with ball xy and a camera polygon (any defender visibility), canonical frame.
For each target: number of donors within 3/5/10 m of the target ball (Euclidean in (a, b)), distance to the 20th and 50th nearest donor,
number of distinct donor matches among the 50 nearest, and the share of targets with fewer than 20 donors within 10 m.  Nothing is applied to
any frame here; no shape is computed."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p25_defframes import *
from p26_ballzones import cell, DEPTH, LAT
if __name__ == '__main__':
    R = [load(m) for m in match_ids()]
    cat = lambda k: np.concatenate([r[k] for r in R])
    mid = cat('mid'); ba = cat('ba'); bb = cat('bb'); L = cat('L'); fvm = np.concatenate([fullview(r) for r in R]); th = np.concatenate([thin(r) for r in R])
    has = np.isfinite(cat('poly')).all(1); okb = np.isfinite(ba) & np.isfinite(bb); cl = np.concatenate([cell(r) for r in R])
    tgt = np.flatnonzero(fvm & th & okb & (ba < 2 * L / 3)); don = np.flatnonzero(th & okb & has)
    print('targets (thinned full-view, ball a < 2L/3): %d ; donors (thinned in-play defending frames with polygon and ball xy, all matches): %d' % (len(tgt), len(don)))
    Dxy = np.stack([ba[don], bb[don]], 1); Dm = mid[don]
    mids = np.unique(mid)
    ct = {3: [], 5: [], 10: []}; k20 = []; k50 = []; nm50 = []; own_removed = []
    for lo in range(0, len(tgt), 500):
        t = tgt[lo:lo + 500]
        d = np.hypot(ba[t][:, None] - Dxy[None, :, 0], bb[t][:, None] - Dxy[None, :, 1])
        d[mid[t][:, None] == Dm[None, :]] = np.inf
        for r in (3, 5, 10): ct[r].append((d <= r).sum(1))
        srt = np.sort(d, axis=1)[:, :50]; k20.append(srt[:, 19]); k50.append(srt[:, 49])
        part = np.argpartition(d, 49, axis=1)[:, :50]
        nm50.append(np.array([len(set(Dm[row])) for row in part]))
    for r in (3, 5, 10): ct[r] = np.concatenate(ct[r])
    k20 = np.concatenate(k20); k50 = np.concatenate(k50); nm50 = np.concatenate(nm50)
    q = [.05, .25, .5, .75, .95]
    for r in (3, 5, 10): print('donors within %d m: quantiles 5/25/50/75/95 %s ; share of targets with < 20 donors: %.4f ; < 50: %.4f' % (r, np.quantile(ct[r], q).astype(int), (ct[r] < 20).mean(), (ct[r] < 50).mean()))
    print('distance (m) to 20th nearest donor: quantiles %s ; max %.2f' % (np.round(np.quantile(k20, q), 2), k20.max()))
    print('distance (m) to 50th nearest donor: quantiles %s ; max %.2f' % (np.round(np.quantile(k50, q), 2), k50.max()))
    print('distinct donor matches among the 50 nearest: quantiles %s (of 19 possible)' % np.quantile(nm50, q))
    print('\nBy target cell: n targets | median donors within 5 m | median distance to 50th nearest | share with < 20 donors within 10 m')
    for c in range(9):
        s = cl[tgt] == c
        if s.sum(): print('%s/%s' % (DEPTH[c // 3], LAT[c % 3]), s.sum(), int(np.median(ct[5][s])), '%.2f' % np.median(k50[s]), '%.4f' % (ct[10][s] < 20).mean())
