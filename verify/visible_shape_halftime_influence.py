#!/usr/bin/env python3
"""Why did 16 half-time frames move the real-mix result so much? (POST HOC, 2026-12-11, written after the results and the
orientation fix; answers a reviewer note on the README's correction paragraph.)

For one orientation run (VISIBLE_SHAPE_ORIENTATION = phase for the original run, goalkeeper for the same frames correctly
oriented), takes the cached spec-literal LOMO results of verify/visible_shape_blind.py and the same real-mix weights as
verify/visible_shape_blind_skeptic.py section 3, and reports:
  - the (frame, view) pairs built on the 16 truth frames listed in verify/visible_shape_phase_period_precheck_raw.txt;
  - their share of the weights and of each method's weighted squared error;
  - the real-mix and unweighted RMSE and E - F with and without those pairs.
Run: VISIBLE_SHAPE_ORIENTATION=phase FOOTBALL_CACHE_DIR=<cache> python -I verify/visible_shape_halftime_influence.py
"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import visible_shape_blind as v

P = v.P
HERE = os.path.dirname(os.path.abspath(__file__))

# the 16 truth frames (match, frame) from the pre-check's listing
flagged = set()
with open(os.path.join(HERE, 'visible_shape_phase_period_precheck_raw.txt')) as fh:
    on = False
    for line in fh:
        if line.startswith('## Truth-sample frames with P or G'):
            on = True
            continue
        if on:
            m = re.match(r'^(\d+) (\d+) team ', line)
            if not m:
                if line.strip() == '' or line.startswith('#'):
                    break
                continue
            flagged.add((int(m.group(1)), int(m.group(2))))
assert len(flagged) == 16, len(flagged)

out = v.load_all(); T = v.build_tables(out)
prim = [r for r in T.recs if r['ok10'] and r['full'] and r['ba'] < 2 * r['L'] / 3]
F = v.make_frameset(T, prim)
mi_f = np.array([T.mix[m] for m in F.match])
Wd = np.random.default_rng(v.SEED).integers(0, 20, size=(v.NB, 20))
res = dict(np.load(f'{v.CACHE}/lomo_res.npz'))
fi = res['fi']; pm = mi_f[fi]; nv = res['nv']; nh = 10 - nv
err = {a: res[f'{a}_LH'] - res['T_LH'] for a in 'VFBE'}
P(f'# HALF-TIME INFLUENCE (POST HOC), orientation {v.ORIENT}, cache {v.CACHE}')
P(f'primary frames {len(F.match)}, pairs {len(fi)}')

key = set(zip(F.match.astype(int).tolist(), F.frame.astype(int).tolist()))
P(f'flagged truth frames present in this run: {len(flagged & key)} of 16')
isf = np.array([(int(F.match[i]), int(F.frame[i])) in flagged for i in fi])
P(f'pairs built on them: {isf.sum()}')

# real-mix weights, exactly as verify/visible_shape_blind_skeptic.py section 3 (joint third x hidden reweighting)
obs = [r for r in T.recs if r['ok10'] and np.isfinite(r['ba']) and r['ba'] < 2 * r['L'] / 3.0]
o_h = np.array([(r['det'] != 1).sum() for r in obs]); o_t = np.array([int(r['ba'] >= r['L'] / 3.0) for r in obs])
third = F.third[fi]
w = np.zeros(len(fi))
for t in (0, 1):
    for k_ in range(11):
        sim = (third == t) & (nh == k_)
        if sim.any():
            w[sim] = np.mean((o_t == t) & (o_h == k_)) / sim.mean()


def wboot(w, ea, eb, sel):
    ww = w[sel]; m_ = pm[sel]
    sa = np.bincount(m_, weights=ww * ea[sel] ** 2, minlength=20); sb = np.bincount(m_, weights=ww * eb[sel] ** 2, minlength=20)
    sw = np.bincount(m_, weights=ww, minlength=20)
    f = lambda S, N: np.sqrt(S / N)
    with np.errstate(all='ignore'):
        pt = f(sa.sum(), sw.sum()) - f(sb.sum(), sw.sum())
        d = f(sa[Wd].sum(1), sw[Wd].sum(1)) - f(sb[Wd].sum(1), sw[Wd].sum(1))
    d = d[np.isfinite(d)]
    return '%+.3f [%+.3f, %+.3f]' % (pt, np.percentile(d, 2.5), np.percentile(d, 97.5))


def wr(e, sel, ww):
    return np.sqrt(np.sum(ww[sel] * e[sel] ** 2) / np.sum(ww[sel]))


allp = np.ones(len(fi), bool)
ones = np.ones(len(fi))
P('## the flagged pairs')
P(f'  third (0 own, 1 middle): {np.bincount(third[isf], minlength=2).tolist()}; hidden counts: {np.bincount(nh[isf], minlength=11).tolist()}')
P(f'  real-mix weight: flagged mean {w[isf].mean():.3f} (max {w[isf].max():.3f}); all pairs mean {w.mean():.3f}; flagged share of total weight {w[isf].sum() / w.sum():.4f} (share of pairs {isf.mean():.4f})')
for a in 'VFBE':
    e = err[a]
    P(f'  {a}: flagged |error| median {np.median(np.abs(e[isf])):.2f} m, max {np.abs(e[isf]).max():.2f}; all pairs median {np.median(np.abs(e)):.2f}; '
      f'flagged share of squared error: unweighted {np.sum(e[isf] ** 2) / np.sum(e ** 2):.3f}, real-mix {np.sum(w[isf] * e[isf] ** 2) / np.sum(w * e ** 2):.3f}')
P('## RMSE and E - F, with and without the flagged pairs (E - F as point [95% match-bootstrap CI])')
for lab, ww in [('unweighted', ones), ('real mix', w)]:
    for sl, sel in [('all pairs', allp), ('without flagged', ~isf)]:
        P(f'  {lab}, {sl}: RMSE V {wr(err["V"], sel, ww):.3f} F {wr(err["F"], sel, ww):.3f} B {wr(err["B"], sel, ww):.3f} E {wr(err["E"], sel, ww):.3f}; '
          f'E-F {wboot(ww, err["E"], err["F"], sel)}')
