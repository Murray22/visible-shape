#!/usr/bin/env python3
"""How big are the big misses? Error tails of the four line-height methods (POST HOC, descriptive, 2026-12-11).

Written after the results, to answer "is the estimator making wild errors that the averages hide?". Reruns the main
leave-one-match-out fit of scripts/visible_shape.py exactly (same seed, donors, masks, orientation fix), checks that
it reproduces the reported line-height RMSEs, then reports for each method the size of the miss on the worst 10% and
1% of (frame, camera view) pairs, the share off by more than 5 m and 10 m, and, on pairs with a defender hidden, how
often the estimator or the fill-in is the one that misses by more than 2 m extra. Per-match counts show the pattern
is not one match's doing.

Run: python -I verify/visible_shape_error_tails.py  (writes reports/visible_shape_error_tails_output.txt)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
import importlib.util  # noqa: E402
import numpy as np  # noqa: E402

# load the run driver by file path (its name matches the visible_shape package); importing it runs nothing
_spec = importlib.util.spec_from_file_location('visible_shape_run', os.path.join(ROOT, 'scripts', 'visible_shape.py'))
vs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vs)
ORIENT = vs.orient.mode_from_env()
SUFFIX = '' if ORIENT == 'exclude' else '_orient-' + ORIENT
vs.ensure_caches()
CTX = vs.load_context(ORIENT)

OUT = os.path.join(ROOT, 'reports', 'visible_shape_error_tails_output%s.txt' % SUFFIX)
lines = []


def P(s=''):
    print(s, flush=True)
    lines.append(s)


res = vs.run_lomo(CTX, 'tails', vs.MEAS)
j = vs.MEAS.index('LH')
err = res['err'][:, j, :]                      # (pairs, method) predicted minus true line height, metres
nh = res['nh']; rm = res['row_match']
ok = np.isfinite(err).all(1)
err, nh, rm = err[ok], nh[ok], rm[ok]
M = {m: i for i, m in enumerate(vs.METH)}

P('# VISIBLE_SHAPE error tails (POST HOC, descriptive), orientation %s' % ORIENT)
P('held-out (frame, camera view) pairs: %d ; with a defender hidden: %d' % (len(err), int((nh > 0).sum())))

# self-check: this rerun must reproduce the reported pooled RMSEs (reports/visible_shape_output.txt, LH rows)
REPORTED = {'V': 6.576, 'F': 3.521, 'B': 5.397, 'E': 1.756} if ORIENT == 'exclude' else None
for m, i in M.items():
    r = float(np.sqrt(np.mean(err[:, i] ** 2)))
    P('pooled RMSE %s %.3f m' % (m, r) + ('' if REPORTED is None else ' (reported %.3f)' % REPORTED[m]))
    if REPORTED is not None:
        assert abs(r - REPORTED[m]) < 5e-4, 'rerun does not reproduce the reported RMSE for %s' % m
if REPORTED is not None:
    P('SELF-CHECK: reproduces the reported RMSEs: PASS')

P('\n## size of miss, all pairs (|predicted - true| line height, m)')
P('method | median | worst 10% beyond | worst 1% beyond | max | share > 5 m | share > 10 m')
for m, i in M.items():
    a = np.abs(err[:, i])
    p50, p90, p99 = np.percentile(a, [50, 90, 99])
    P('%s | %.2f | %.2f | %.2f | %.1f | %.4f | %.4f' % (m, p50, p90, p99, a.max(), (a > 5).mean(), (a > 10).mean()))

P('\n## same, pairs with a defender hidden')
h = nh > 0
for m, i in M.items():
    a = np.abs(err[h, i])
    p50, p90, p99 = np.percentile(a, [50, 90, 99])
    P('%s | %.2f | %.2f | %.2f | %.1f | %.4f | %.4f' % (m, p50, p90, p99, a.max(), (a > 5).mean(), (a > 10).mean()))

P('\n## estimator vs fill-in, pairs with a defender hidden')
d = np.abs(err[h, M['E']]) - np.abs(err[h, M['F']])
P('estimator closer: %.4f ; tie (|diff| < 1 cm): %.4f ; fill-in closer: %.4f' % ((d < -0.01).mean(), (np.abs(d) <= 0.01).mean(), (d > 0.01).mean()))
P('estimator worse by > 2 m: %.4f ; fill-in worse by > 2 m: %.4f' % ((d > 2).mean(), (d < -2).mean()))

P('\n## per held-out match (20): worst-10% miss, estimator vs fill-in, and share off by > 10 m')
p90_win = 0; ten_win = 0
for mid in np.unique(rm):
    s = rm == mid
    e90 = np.percentile(np.abs(err[s, M['E']]), 90); f90 = np.percentile(np.abs(err[s, M['F']]), 90)
    e10 = (np.abs(err[s, M['E']]) > 10).mean(); f10 = (np.abs(err[s, M['F']]) > 10).mean()
    p90_win += e90 < f90; ten_win += e10 <= f10
    P('match %d | pairs %d | worst-10%% E %.2f F %.2f | > 10 m E %.4f F %.4f' % (mid, s.sum(), e90, f90, e10, f10))
P('matches where the estimator worst-10%% miss is smaller: %d of %d ; > 10 m share no larger: %d of %d'
  % (p90_win, len(np.unique(rm)), ten_win, len(np.unique(rm))))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w') as fh:
    fh.write('\n'.join(lines) + '\n')
print('wrote', OUT)
