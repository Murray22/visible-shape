"""PROBE 20: minimum detectable effects (two-sided alpha .05, power .80), normal approximations. No data read; sample sizes come from probes p10/p11/p13/p09."""
import numpy as np
za,zb=1.959964,0.841621
def rmin(n): return np.tanh((za+zb)/np.sqrt(n-3))
print('Correlation, minimum detectable |r| at 80% power:')
for lab,n in (('13 teams',13),('20 matches',20),('40 team-matches (assuming independence)',40),('98 players w>=60 possessions',98),('150 players w>=40 engagements',150),
              ('170 players w>=2 matches',170),('271 players',271),('27 players w>=300 min',27),('76 players, cross-match',76)):
    print(f'  {lab:45s} n={n:4d}  r_min={rmin(n):.2f}')
print('\nTwo-group comparison of proportions, equal n per group, baseline p; minimum detectable difference:')
def mde_p(p,n): 
    # solve n = (za*sqrt(2pq)+zb*sqrt(p1q1+p2q2))^2/delta^2 by search
    for d in np.arange(0.001,0.5,0.001):
        p2=min(p+d,0.999); q=1-p; 
        need=((za*np.sqrt(2*p*q)+zb*np.sqrt(p*q+p2*(1-p2)))**2)/d**2
        if need<=n: return d
    return np.nan
for lab,p,n in (('shot-ending possessions 526/18710 (2.8%), 9355 per group',0.028,9355),('phase leads to shot ~9.8%, 4417 per group',0.098,4417),
                ('stop_possession_danger 1.3%, 8700 engagements/group',0.013,8700),('goals: 66 goals in 40 team-matches; per-team-match goal prob ~ treat 94 goal-phases/8834 =1.1%, 4417/group',0.011,4417),
                ('per-player: 80 engagements per player, stop rate 1.3%, 2 players',0.013,80)):
    print(f'  {lab:80s} MDE abs diff = {mde_p(p,n):.4f}')
print('\nStandardised mean difference d for two independent groups:')
for lab,n in (('20 vs 20 team-matches',20),('6 vs 6 teams',6),('50 vs 50 players',50),('100 vs 100 players',100)):
    d=(za+zb)*np.sqrt(2/n); print(f'  {lab:30s} d_min={d:.2f}')
print('\nReliability ceiling: max observable r = sqrt(rel_x * rel_y). With rel 0.5 each, max r=0.50; with rel 0.09 (stop share role-demeaned) max r vs a perfect outcome = 0.30 only if outcome perfectly reliable.')

print('\nLogistic regression, per-1-SD predictor, outcome prevalence p, n events (independent): minimum detectable odds ratio')
for n in (1475,3100,18710):
    for p in (0.2,0.4):
        lo=(za+zb)/np.sqrt(n*p*(1-p)); print(f'  n={n:6d} p={p:.1f}  OR_min per SD = {np.exp(lo):.2f}  (clustering inside 20 matches makes this optimistic)')
print('\nPaired (within-team) standardised difference, minimum detectable d_z:')
for lab,n in (('40 team-matches',40),('22 team-matches (>=20 winning possessions)',22),('6 team-matches (>=20 winning AND >=20 losing)',6)):
    print(f'  {lab:50s} d_z_min={(za+zb)/np.sqrt(n):.2f}')
