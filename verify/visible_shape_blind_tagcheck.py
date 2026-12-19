#!/usr/bin/env python3
"""Post-comparison diagnostic (labelled post hoc): the run's reported hidden-count strata are reproduced exactly when the LOMO
mask tag is the held-out match's index (0..19) instead of its match id. Re-run the LOMO with that tag and compare."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import visible_shape_blind as v

out = v.load_all(); T = v.build_tables(out)
prim = [r for r in T.recs if r['ok10'] and r['full'] and r['ba'] < 2 * r['L'] / 3]
F = v.make_frameset(T, prim)
v.acr_grp_global = np.zeros(len(T.acr_names), dtype=int)
for r in T.recs:
    if r['ok10']:
        for a, g in zip(r['acr'], r['grp']):
            v.acr_grp_global[T.acr_code[a]] = T.grp_code[g]
mi = np.array([T.mix[m] for m in F.match])
ms = sorted(set(F.match.tolist()))
Wd = np.random.default_rng(v.SEED).integers(0, 20, size=(v.NB, 20))
sig = {m: v.anova_sigma(F, m)[0] for m in v.MEASURES}
nacr = len(T.acr_names)
v.P('# tag-index diagnostic (POST HOC)')
for label, kw, ms_ in [('main (seed 20261009, r 3 m, 4 measures)', {}, v.MEASURES),
                       ('D3a seed 20261010', dict(seed=20261010), ['LH']),
                       ('D3b radius 5 m', dict(radius=5.0), ['LH']),
                       ('D3c donors not full-view', dict(donor_ok=~T.D.full), ['LH'])]:
    mk = v.Masker(F, T.D, **kw)
    folds = [(h, te, tr, ms.index(h)) for (h, te, tr, _) in v.lomo_folds(F)]
    res, lams = v.run_folds(F, folds, mk, lambda h: (lambda i: (int(F.match[i]), int(h))), nacr, ms=ms_, verbose=False)
    fi = res['fi']; pm = mi[fi]; nh = 10 - res['nv']
    err = {(a, m): res[f'{a}_{m}'] - res[f'T_{m}'] for a in 'VFBE' for m in ms_}
    d = v.boot_diff(pm, err['E', 'LH'], err['F', 'LH'], Wd)
    v.P(f'{label}: Delta {v.fmt(d)}; RMSE ' + ' '.join(f'{a} {np.sqrt(np.mean(err[a, "LH"] ** 2)):.3f}' for a in 'VFBE') + f'; mean hidden {nh.mean():.3f}')
    if not kw:
        v.P('  hidden strata counts 0,1,2,3,4,5+: ' + str([int((nh == k).sum()) for k in range(5)] + [int((nh >= 5).sum())]))
        for m in v.MEASURES:
            v.P(f'  {m} RMSE V/F/B/E: ' + ' / '.join(f'{np.sqrt(np.mean(err[a, m] ** 2)):.3f}' for a in 'VFBE') + '  bias ' + ' / '.join(f'{np.mean(err[a, m]):+.3f}' for a in 'VFBE'))
        for nm_, sel in [('1', nh == 1), ('2', nh == 2), ('3', nh == 3), ('4', nh == 4), ('5+', nh >= 5)]:
            v.P(f'  LH hidden {nm_}: ' + ' '.join(f'{a} {np.sqrt(np.mean(err[a, "LH"][sel] ** 2)):.3f}' for a in 'VFE'))
        n_m = np.bincount(pm, minlength=20).astype(float)
        r_e = np.sqrt(np.bincount(pm, weights=err['E', 'LH'] ** 2, minlength=20) / n_m)
        r_f = np.sqrt(np.bincount(pm, weights=err['F', 'LH'] ** 2, minlength=20) / n_m)
        v.P(f'  per-match primary delta range [{(r_e - r_f).min():+.3f}, {(r_e - r_f).max():+.3f}]; matches improved {(r_e < r_f).sum()}')
        S = {'S1': ('LH', 'E', 'V', None), 'S2': ('LH', 'E', 'B', None), 'S3': ('W', 'E', 'V', None), 'S4': ('DP', 'E', 'V', None), 'S5': ('AREA', 'E', 'V', None), 'S6': ('LH', 'E', 'F', nh >= 3), 'S7': ('LH', 'F', 'V', None)}
        for k, (m, a, b, sel) in S.items():
            v.P(f'  {k}: {v.fmt(v.boot_diff(pm, err[a, m], err[b, m], Wd, sel=sel))}')
        for t, nm_ in [(0, 'own'), (1, 'middle')]:
            sel = F.third[fi] == t
            v.P(f'  {nm_} third primary: {v.fmt(v.boot_diff(pm, err["E", "LH"], err["F", "LH"], Wd, sel=sel))}')
