#!/usr/bin/env python3
"""README claim check, POST HOC probe (read-only on data): the README says a visible-only league table puts "every team's line about
3 m higher than it is". Per-team and per-team-match bias of V (visible-only) and F, E on the spec-literal LOMO run of
verify/visible_shape_blind.py (cached results). Run: FOOTBALL_CACHE_DIR=<dir holding visible_shape_blind/lomo_res.npz etc.>
python -I verify/visible_shape_readme_probe_teambias.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import visible_shape_blind as v

out = v.load_all(); T = v.build_tables(out)
prim = [r for r in T.recs if r['ok10'] and r['full'] and r['ba'] < 2 * r['L'] / 3]
F = v.make_frameset(T, prim)
res = dict(np.load(f'{v.CACHE}/lomo_res.npz'))
fi = res['fi']
tm = F.team[fi].astype(np.int64) * 10**8 + F.match[fi].astype(np.int64)
tt = F.team[fi].astype(np.int64)
print('# per-team-match bias (estimate minus truth, mean over masked test pairs), 40 team-matches')
for a in 'VFE':
    e = np.array([(res[f'{a}_LH'][tm == k] - res['T_LH'][tm == k]).mean() for k in np.unique(tm)])
    print(f'{a}: n {len(e)} min {e.min():+.2f} median {np.median(e):+.2f} max {e.max():+.2f} mean {e.mean():+.2f} share>0 {np.mean(e>0):.3f} share>=+2 {np.mean(e>=2):.3f}')
print('# per-team bias (pooled over the team\'s masked test pairs), 13 teams')
for a in 'VFE':
    e = np.array([(res[f'{a}_LH'][tt == k] - res['T_LH'][tt == k]).mean() for k in np.unique(tt)])
    print(f'{a}: n {len(e)} min {e.min():+.2f} median {np.median(e):+.2f} max {e.max():+.2f} mean {e.mean():+.2f} share>0 {np.mean(e>0):.3f}')
e = np.array([(res['V_LH'][tt == k] - res['T_LH'][tt == k]).mean() for k in np.unique(tt)])
print('V per team (id: bias):', ', '.join(f'{k}:{x:+.2f}' for k, x in zip(np.unique(tt), e)))
