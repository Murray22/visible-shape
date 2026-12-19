"""PROBE 30 (visible-shape feasibility, DESCRIPTIVE ONLY): temporal dependence of full-view frames -> effective sample size.
Sample: ALL (10 Hz) full-view frames with ball a < 2L/3.  (1) contiguous full-view runs (same match, team, phase, consecutive frame numbers):
count and length distribution; share of sample frames in runs >= 1 s / 5 s.  (2) autocorrelation of each shape measure (LH, W, DP, AREA; defined in
p29) at lags 1, 2, 5, 10, 20, 30 s, pooled over pairs of full-view frames of the same team-match and phase that are exactly the lag apart, after
subtracting the team-match mean.  (3) the implied effective-sample-size ratio for a 1-per-second thinned sample, N_eff/N = 1/(1+2*sum rho(k s))
(sum over k=1..30 s, truncated at the first lag where rho < 0.05).  (4) how many distinct phases and runs the thinned sample spans.
No masks, estimators or errors are computed."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p25_defframes import *
from p29_measure_scale import measures
if __name__ == '__main__':
    X = {k: [] for k in ('LH', 'W', 'DP', 'AREA')}; meta = []
    runlens = []; thin_runs = 0; thin_phases = set(); nsamp = 0; nthin = 0
    for mid in match_ids():
        r = load(mid); f = fullview(r) & (r['ba'] < 2 * r['L'] / 3)
        s = np.flatnonzero(f)
        order = np.lexsort((r['fidx'][s], r['team'][s]))   # by team then frame
        s = s[order]
        M = measures(r['A'][s], r['B'][s])
        key = r['team'][s] * 10_000_000 + r['phase'][s]
        for k in X: X[k].append(M[k])
        meta.append(np.stack([np.full(len(s), mid), r['team'][s], r['phase'][s], r['fidx'][s], key], 1).astype(np.int64))
        # runs
        fid = r['fidx'][s]; tm = r['team'][s]; ph = r['phase'][s]
        brk = np.r_[True, (np.diff(fid) != 1) | (np.diff(tm) != 0) | (np.diff(ph) != 0)]
        st = np.flatnonzero(brk); en = np.r_[st[1:], len(s)]
        runlens.extend(en - st)
        nsamp += len(s)
        th_ = (fid % 10 == 0); nthin += th_.sum()
        thin_phases.update((mid, t, p) for t, p in zip(tm[th_], ph[th_]))
        rid = np.cumsum(brk); thin_runs += len(set(rid[th_]))
    meta = np.concatenate(meta); X = {k: np.concatenate(v) for k, v in X.items()}
    runlens = np.array(runlens) / 10.0
    print('sample: %d full-view frames at 10 Hz (ball a < 2L/3) ; thinned (frame%%10==0): %d' % (nsamp, nthin))
    print('contiguous full-view runs: n=%d ; seconds median %.1f mean %.1f p90 %.1f p99 %.1f max %.1f' % (len(runlens), np.median(runlens), runlens.mean(), np.quantile(runlens, .9), np.quantile(runlens, .99), runlens.max()))
    print('share of sample frames in runs >= 1 s: %.3f ; >= 5 s: %.3f ; >= 10 s: %.3f' % tuple(runlens[runlens >= t].sum() / runlens.sum() for t in (1, 5, 10)))
    print('thinned sample spans %d distinct (match, team, phase) units and %d distinct runs' % (len(thin_phases), thin_runs))
    tmkey = meta[:, 0] * 1_000_000 + meta[:, 1]
    # demean by team-match
    import collections
    keyf = meta[:, 4] * 1000 + 0   # unique per (team, phase) within match; combine with match
    full = meta[:, 0] * 10**13 + meta[:, 4]
    idxmap = {}
    order_all = np.argsort(meta[:, 0] * 10**13 + meta[:, 4] * 1 + 0, kind='stable')
    # direct dictionary lookup (key = match, team, phase, frame)
    lookup = {(int(a), int(b), int(c), int(d)): i for i, (a, b, c, d) in enumerate(zip(meta[:, 0], meta[:, 1], meta[:, 2], meta[:, 3]))}
    grp = {}
    for i, k in enumerate(tmkey): grp.setdefault(k, []).append(i)
    Z = {}
    for nm, v in X.items():
        z = v.copy()
        for k, ix in grp.items(): z[ix] = v[ix] - v[ix].mean()
        Z[nm] = z
    lags_s = [1, 2, 5, 10, 20, 30]
    pairs = {}
    for ls in list(range(1, 31)):
        a_ = []; b_ = []
        for i, (m_, t_, p_, f_) in enumerate(zip(meta[:, 0], meta[:, 1], meta[:, 2], meta[:, 3])):
            j = lookup.get((int(m_), int(t_), int(p_), int(f_) + 10 * ls))
            if j is not None: a_.append(i); b_.append(j)
        pairs[ls] = (np.array(a_), np.array(b_))
    print('\nPairs of full-view frames exactly k seconds apart in the same team-match phase: ' + ', '.join('%ds: %d' % (k, len(pairs[k][0])) for k in lags_s))
    print('\nAUTOCORRELATION (team-match demeaned) at lag seconds: ' + ' '.join('%5ds' % k for k in lags_s))
    for nm, z in Z.items():
        rho = {}
        for ls in range(1, 31):
            a_, b_ = pairs[ls]
            rho[ls] = (z[a_] * z[b_]).sum() / np.sqrt((z[a_] ** 2).sum() * (z[b_] ** 2).sum()) if len(a_) > 30 else np.nan
        sm = 0.0
        for ls in range(1, 31):
            if not np.isfinite(rho[ls]) or rho[ls] < 0.05: break
            sm += rho[ls]
        print('%-5s ' % nm + ' '.join('%6.2f' % rho[k] for k in lags_s) + '   | N_eff/N (1 s thinning) = %.2f -> N_eff ~ %d' % (1 / (1 + 2 * sm), nthin / (1 + 2 * sm)))
