"""PROBE 33 (closing-lag feasibility, DESCRIPTIVE ONLY): the MARGINAL distribution of lane clearance and, separately, of forward-window closing
speed at each candidate anchor t0. Nothing here relates the two: no correlation, no regression, no cross-tabulation of one on the other, no
played-versus-unplayed split of either quantity. The only joint object is a sample filter (which rows count), never a pairing of values.
Clearance = CorridorSnapshot.corridor_clearance_m at t0 (draft definition). Closing = football_corridor.corridor.closing_speed over the
one-sided window [t0, t0 + 0.5 s] for a defender fixed by id at t0 (nearest-to-passer, as the draft; and the lane-defining opponent).
Also reports a crude design-effect-free standard error scale for a unit-variance exposure: SD(closing) / sqrt(n), and 2.8 x that.
Reads the table cached by p32 (~/.cache/football-closing_lag/lag_table.pkl)."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
LAGS = [-3.0, -2.5, -2.0, -1.5, -1.0, -0.5]
PKL = os.path.expanduser('~/.cache/football-closing_lag/lag_table.pkl')
Q = [.01, .05, .25, .5, .75, .95, .99]

def line(name, x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    q = np.quantile(x, Q)
    return f'{name:34s} n={len(x):5d} mean {x.mean():6.2f} sd {x.std(ddof=1):5.2f} | q01 {q[0]:6.2f} q05 {q[1]:6.2f} q25 {q[2]:6.2f} q50 {q[3]:6.2f} q75 {q[4]:6.2f} q95 {q[5]:6.2f} q99 {q[6]:6.2f}'

if __name__ == '__main__':
    T = pickle.load(open(PKL, 'rb'))
    print('Sample filter for every row below: valid snapshot and passer already in possession at t0 (poss_age_s >= 0). Marginals only.')
    print('\n(1) CLEARANCE (m) at t0, valid in-possession snapshots')
    for lag in LAGS:
        x = T[(T.lag == lag) & T.valid & (T.poss_age_s >= 0)]; print(f'{lag:+.1f}  ' + line('clearance', x.clearance))
    print('\n    same, only rows where the lane-defining opponent is detected at t0 (and extrapolated rows listed separately)')
    for lag in LAGS:
        x = T[(T.lag == lag) & T.valid & (T.poss_age_s >= 0)]
        print(f'{lag:+.1f}  ' + line('clearance, lane-def detected', x[x.lane_det0 == True].clearance) + '\n      ' + line('clearance, lane-def extrapolated', x[x.lane_det0 == False].clearance))
    for role, ccol, dcols in (('NEAREST-to-passer', 'closing_near', ('near_det0', 'near_det1')), ('LANE-defining', 'closing_lane', ('lane_det0', 'lane_det1'))):
        print(f'\n(2) FORWARD CLOSING SPEED (m/s) over [t0, t0+0.5 s], {role} defender fixed at t0; positive = closing on the passer')
        for lag in LAGS:
            x = T[(T.lag == lag) & T.valid & (T.poss_age_s >= 0) & T[ccol].notna()]
            det = x[(x[dcols[0]] == True) & (x[dcols[1]] == True) & (x.pass_det0 == True) & (x.pass_det1 == True)]
            ext = x.drop(det.index)
            print(f'{lag:+.1f}  ' + line('all computable', x[ccol]))
            print('      ' + line('  passer+defender detected t0&t1', det[ccol]))
            print('      ' + line('  any of the four extrapolated', ext[ccol]))
            y = x[ccol].to_numpy(); print(f'      share closing < 0 (opening): {100*(y<0).mean():.1f}%; |closing| > 8 m/s: {100*(np.abs(y)>8).mean():.2f}%')
    print('\n(3) PRECISION SCALE (marginal only; no association computed). For a standardised exposure, SE of a slope is about SD(y)/sqrt(n) before clustering.')
    print('    Clustering inflation across 20 matches is not estimated here. Rows: nearest-defender closing, in-possession valid snapshots.')
    for lag in LAGS:
        x = T[(T.lag == lag) & T.valid & (T.poss_age_s >= 0) & T.closing_near.notna()].closing_near
        se = x.std(ddof=1) / np.sqrt(len(x)); print(f'{lag:+.1f}  n={len(x):5d}  SD(closing) {x.std(ddof=1):.2f} m/s  SD/sqrt(n) {se:.3f}  2.8x {2.8*se:.3f} m/s per SD of clearance (design effect 1)')
    print('\n(4) TIMING MARGINAL (no association): how long the passer has held the ball at each anchor, valid snapshots, all rows')
    for lag in LAGS:
        x = T[(T.lag == lag) & T.valid]; print(f'{lag:+.1f}  ' + line('possession age at t0 (s)', x.poss_age_s))
