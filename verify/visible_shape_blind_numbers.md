# VISIBLE_SHAPE blind verification: numbers

Independent rebuild from `VISIBLE_SHAPE_SCOPE.md` (spec commit c7cc961) by `verify/visible_shape_blind.py`; run in 280 s,
single process. Resolutions R1 to R15 as given by the orchestrator. One further choice of mine, not in R1 to R15:
a defender is visible iff its canonical (x', y') = (L_target/2 - a, b) is inside the donor's canonical polygon in the donor's
own x' coordinates (the spec's literal formula; pitch lengths are 104/105/106 m so a and x' differ by up to 1 m across matches).
The 20 nearest donors in the fewer-than-20 case are re-sorted by (match, frame) before the draw. Ridge ties pick the smaller lambda.

## Headline

| Quantity | Value |
|---|---|
| Sample chain 1 to 5 | 630,971 / 630,970 / 101,522 / 10,145 / 9,576 (all exact); donor pool 59,461 (all regions, ball xy and complete polygon) |
| Teams, team-matches, frames per team-match | 13, 40, 43 to 553 |
| sigma LH / W / DP / AREA | 3.037 / 1.178 (fallback) / 1.094 / 23.54 |
| PRIMARY Delta (E minus F, LH) | -1.669 m [-1.829, -1.517], SE 0.079, MDE 0.222, -0.549 sigma; detected (improvement), material; E better in 20 of 20 matches |
| LH RMSE V / F / B / E | 6.604 / 3.610 / 5.488 / 1.942 m |
| LH bias V / F / B / E | +3.442 / +0.109 / +0.028 / +0.005 m |
| S1 .. S7 (all BH-rejected) | -4.662, -3.547, -4.284 (W), -4.821 (DP), -171.9 (AREA), -2.795, -2.994 |
| T1 own / middle third | -0.724 [-0.966, -0.495] (LOWER BOUND label) / +0.083 [-0.389, +0.477] (no flag) |
| D1 RMSD vs vendor LH, V / F / E | 7.255 / 4.819 / 2.994 m (34,929 frames) |
| D2 primary by third | own -0.010 [-0.131, +0.146] (not detected); middle -2.277 [-2.398, -2.152] |
| D3 a / b / c | -1.677 / -1.704 / -1.802 (all detected, material) |
| D4 | -1.745 [-1.914, -1.579] |
| D5 | -1.693 [-1.848, -1.526] |
| lambda (D6) | LH 1e-4 and DP 1e-4 in 20/20 folds, W 1e-2, AREA 1e-3 in 20/20 (LH and DP sit on the grid's lower edge) |

## Full output (verbatim stdout of the script)

```
# VISIBLE_SHAPE blind verification: raw output
matches 20
pitch lengths [104.0, 105.0, 106.0]
## sample chain and anchor check
step 1 in-play defending frames: 630971 (expected 630971, rel diff +0.000%)
step 2 exactly 10 outfield defenders: 630970 (expected 630970, rel diff +0.000%)
step 3 full view: 101522 (expected 101522, rel diff +0.000%)
step 4 thinned (frame%10==0): 10145 (expected 10145, rel diff +0.000%)
step 5 primary region ball a < 2L/3: 9576 (expected 9576, rel diff +0.000%)
dropped at step 2: 1
donor pool (thinned in-play defending, ball xy, complete polygon): all regions 59461; of which ok10 59461; ball a<2L/3 only 43281; expected 59461
anchor check pass: True
acronyms 18: ['AM', 'CB', 'CF', 'DM', 'LB', 'LCB', 'LDM', 'LF', 'LM', 'LW', 'LWB', 'RB', 'RCB', 'RDM', 'RF', 'RM', 'RW', 'RWB']; acronyms with >1 group: []
primary frames 9576; matches 20; teams 13
team-matches 40; frames per team-match 43 to 553
frames per match 107 to 996; matches with <300 frames: 7
frames per team (13 expected): {866: 788, 867: 567, 868: 401, 869: 532, 870: 1312, 871: 573, 1802: 581, 1803: 622, 1804: 685, 1805: 424, 2380: 717, 2902: 882, 4177: 1492}
## sigma_M (between-team SD, unbalanced one-way ANOVA on team-match means)
sigma LH: 3.0371  (anova; var_comp 9.2237; SD of 13 team means 3.9106; N team-matches 40); full-view mean 26.801 SD 11.604
sigma W: 1.1784  (sd_team_means; var_comp -1.9802; SD of 13 team means 1.1784; N team-matches 40); full-view mean 33.557 SD 6.932
sigma DP: 1.0940  (anova; var_comp 1.1967; SD of 13 team means 1.7077; N team-matches 40); full-view mean 21.989 SD 5.474
sigma AREA: 23.5443  (anova; var_comp 554.3359; SD of 13 team means 58.1107; N team-matches 40); full-view mean 514.949 SD 200.762
## masks: base candidates within 3.0 m (other matches only): median 298, p5 133, min 8; frames with <20: 3 of 9576 (0.031%)  [1s]
# LOMO main run (4 measures)
#   fold 1874553: test 499 train 9077 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=102,6,0 6s
#   fold 1886347: test 590 train 8986 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=101,7,0 4s
#   fold 1899585: test 344 train 9232 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=96,12,0 4s
#   fold 1925299: test 567 train 9009 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=102,6,0 4s
#   fold 1927964: test 761 train 8815 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=99,9,0 5s
#   fold 1953632: test 758 train 8818 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=95,13,0 4s
#   fold 1959846: test 374 train 9202 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=102,6,0 4s
#   fold 1986691: test 598 train 8978 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=102,6,0 4s
#   fold 1996435: test 996 train 8580 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=102,6,0 4s
#   fold 1996436: test 487 train 9089 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=101,7,0 4s
#   fold 2006229: test 808 train 8768 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=99,9,0 4s
#   fold 2006363: test 251 train 9325 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=102,6,0 5s
#   fold 2007448: test 280 train 9296 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=102,6,0 5s
#   fold 2007721: test 979 train 8597 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=101,7,0 5s
#   fold 2010085: test 284 train 9292 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=95,13,0 6s
#   fold 2011166: test 154 train 9422 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=100,8,0 7s
#   fold 2013725: test 300 train 9276 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=102,6,0 6s
#   fold 2015213: test 224 train 9352 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=102,6,0 6s
#   fold 2016236: test 107 train 9469 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=102,6,0 6s
#   fold 2017461: test 215 train 9361 lam {'LH': 0.0001, 'W': 0.01, 'DP': 0.0001, 'AREA': 0.001} fb(cell_ok,acr,grp)=102,6,0 7s
# fallback-to-20-nearest events during the LOMO run (frame,fold draws): 60
## R1 stop-rule diagnostics
M_full non-finite share on sample frames: LH 0.0000, W 0.0000, DP 0.0000, AREA 0.0000
  (all method outputs finite unless listed above)
share of test masks with too few visible players: LH (n_v<1) 0.0035, W (n_v<2) 0.0106, DP (n_v<2) 0.0106, AREA (n_v<3) 0.0268
test pairs 47880; mean post-mask hidden 2.102; hidden distribution 0..10: [15068, 8822, 6930, 5869, 4344, 2560, 1786, 1216, 776, 341, 168]
## PRIMARY: Delta = RMSE(E) - RMSE(F), LH, pooled held-out (frame, mask) pairs
Delta = -1.669 [-1.829, -1.517] SE 0.079 MDE 0.222 p 0.0005
Delta/sigma_LH = -0.5494 (sigma_LH 3.0371); CI/sigma [-0.6021, -0.4994]; material threshold -0.25*sigma = -0.7593
verdict: detected (improvement) MATERIAL
matches where RMSE(E) < RMSE(F): 20 of 20
## descriptive error (bias, RMSE) by method, pooled held-out pairs; units m (AREA m2); x sigma in brackets; 95% CI by the match bootstrap
-- LH (sigma 3.037)
  V: bias +3.442 [+2.808,+4.037] (+1.133 sigma)  RMSE 6.604 [5.755,7.292] (2.174 sigma)
  F: bias +0.109 [-0.069,+0.293] (+0.036 sigma)  RMSE 3.610 [3.273,3.878] (1.189 sigma)
  B: bias +0.028 [-0.534,+0.581] (+0.009 sigma)  RMSE 5.488 [5.226,5.739] (1.807 sigma)
  E: bias +0.005 [-0.130,+0.155] (+0.002 sigma)  RMSE 1.942 [1.698,2.180] (0.639 sigma)
-- W (sigma 1.178)
  V: bias -3.630 [-4.133,-3.098] (-3.081 sigma)  RMSE 7.595 [6.770,8.316] (6.445 sigma)
  F: bias -0.964 [-1.215,-0.668] (-0.818 sigma)  RMSE 3.940 [3.759,4.116] (3.343 sigma)
  B: bias -0.035 [-0.862,+0.846] (-0.030 sigma)  RMSE 5.891 [5.626,6.226] (5.000 sigma)
  E: bias -0.011 [-0.272,+0.283] (-0.009 sigma)  RMSE 3.310 [3.142,3.492] (2.809 sigma)
-- DP (sigma 1.094)
  V: bias -4.553 [-4.962,-4.027] (-4.162 sigma)  RMSE 7.579 [6.984,8.049] (6.929 sigma)
  F: bias -0.460 [-0.702,-0.181] (-0.420 sigma)  RMSE 5.228 [4.974,5.554] (4.779 sigma)
  B: bias -0.004 [-0.436,+0.471] (-0.004 sigma)  RMSE 4.625 [4.483,4.766] (4.228 sigma)
  E: bias -0.003 [-0.248,+0.258] (-0.003 sigma)  RMSE 2.758 [2.642,2.882] (2.521 sigma)
-- AREA (sigma 23.544)
  V: bias -173.508 [-195.150,-149.354] (-7.369 sigma)  RMSE 260.044 [230.967,283.963] (11.045 sigma)
  F: bias -43.727 [-50.624,-34.450] (-1.857 sigma)  RMSE 142.423 [131.087,151.244] (6.049 sigma)
  B: bias -0.639 [-18.687,+18.403] (-0.027 sigma)  RMSE 149.294 [141.341,156.712] (6.341 sigma)
  E: bias -0.284 [-8.744,+9.006] (-0.012 sigma)  RMSE 88.102 [81.322,94.157] (3.742 sigma)
## RMSE by post-mask hidden count (0,1,2,3,4,5+): pairs and RMSE of V,F,B,E
-- LH
  hidden 0: n 15068  V 0.000  F 0.000  B 4.300  E 0.476
  hidden 1: n 8822  V 1.131  F 0.992  B 4.908  E 0.876
  hidden 2: n 6930  V 2.868  F 2.129  B 5.421  E 1.259
  hidden 3: n 5869  V 5.655  F 3.767  B 5.858  E 1.648
  hidden 4: n 4344  V 9.063  F 5.385  B 6.207  E 2.091
  hidden 5+: n 6847  V 14.680  F 7.398  B 7.436  E 4.263
-- W
  hidden 0: n 15068  V 0.000  F 0.000  B 5.751  E 0.690
  hidden 1: n 8822  V 3.223  F 2.823  B 5.858  E 2.456
  hidden 2: n 6930  V 4.521  F 3.829  B 5.904  E 3.261
  hidden 3: n 5869  V 5.946  F 4.837  B 6.216  E 4.148
  hidden 4: n 4344  V 8.165  F 5.496  B 5.911  E 4.656
  hidden 5+: n 6847  V 17.224  F 6.650  B 5.928  E 5.344
-- DP
  hidden 0: n 15068  V 0.000  F 0.000  B 4.194  E 1.096
  hidden 1: n 8822  V 4.920  F 5.219  B 4.557  E 2.872
  hidden 2: n 6930  V 6.429  F 6.216  B 4.821  E 3.043
  hidden 3: n 5869  V 7.568  F 6.675  B 4.929  E 3.075
  hidden 4: n 4344  V 9.776  F 7.127  B 4.800  E 3.208
  hidden 5+: n 6847  V 14.798  F 6.822  B 5.015  E 3.989
-- AREA
  hidden 0: n 15068  V 0.000  F 0.000  B 128.358  E 21.960
  hidden 1: n 8822  V 104.059  F 88.902  B 136.460  E 53.219
  hidden 2: n 6930  V 201.153  F 149.253  B 152.996  E 82.044
  hidden 3: n 5869  V 291.196  F 194.484  B 170.851  E 102.933
  hidden 4: n 4344  V 378.192  F 212.783  B 163.233  E 115.148
  hidden 5+: n 6847  V 504.526  F 219.017  B 173.186  E 158.936
## secondaries S1-S7 (RMSE differences, same draws)
S1 LH RMSE(E)-RMSE(V) n=47880: -4.662 [-5.238, -3.980] SE 0.326 MDE 0.912 p 0.0005  CI-verdict: detected (improvement) MATERIAL; BH reject: True
S2 LH RMSE(E)-RMSE(B) n=47880: -3.547 [-3.701, -3.423] SE 0.070 MDE 0.197 p 0.0005  CI-verdict: detected (improvement) MATERIAL; BH reject: True
S3 W RMSE(E)-RMSE(V) n=47880: -4.284 [-4.928, -3.511] SE 0.368 MDE 1.029 p 0.0005  CI-verdict: detected (improvement) MATERIAL; BH reject: True
S4 DP RMSE(E)-RMSE(V) n=47880: -4.821 [-5.270, -4.254] SE 0.262 MDE 0.732 p 0.0005  CI-verdict: detected (improvement) MATERIAL; BH reject: True
S5 AREA RMSE(E)-RMSE(V) n=47880: -171.943 [-191.011, -148.886] SE 10.598 MDE 29.675 p 0.0005  CI-verdict: detected (improvement) MATERIAL; BH reject: True
S6 LH RMSE(E)-RMSE(F) n=17060: -2.795 [-3.005, -2.607] SE 0.102 MDE 0.285 p 0.0005  CI-verdict: detected (improvement) MATERIAL; BH reject: True
S7 LH RMSE(F)-RMSE(V) n=47880: -2.994 [-3.464, -2.443] SE 0.262 MDE 0.735 p 0.0005  CI-verdict: detected (improvement) MATERIAL; BH reject: True
## T1 transport check: simulated mean hidden on full-view targets vs observed mean hidden on real thinned in-play defending frames (ball xy, a<2L/3)
observed frames 44505; overall mean hidden 2.301; share none hidden 0.215; >=3 hidden 0.386; >=5 0.124; >=7 0.045
own third: simulated 1.311 (pairs 17065), observed 2.035 (frames 16460); diff -0.724 [-0.966, -0.495] -> LOWER BOUND label (point estimate rule)
middle third: simulated 2.540 (pairs 30815), observed 2.457 (frames 28045); diff +0.083 [-0.389, +0.477] -> no flag (point estimate rule)
## D2 heterogeneity
own third: pairs 17065
   primary E-F: -0.010 [-0.131, +0.146] SE 0.072 MDE 0.201 p 0.8680
   S1 E-V: -0.666 [-1.019, -0.367] SE 0.167 MDE 0.468 p 0.0005
   S7 F-V: -0.656 [-1.000, -0.313] SE 0.183 MDE 0.511 p 0.0005
   RMSE V,F,B,E: V 2.460, F 1.804, B 3.848, E 1.794
middle third: pairs 30815
   primary E-F: -2.277 [-2.398, -2.152] SE 0.064 MDE 0.178 p 0.0005
   S1 E-V: -6.007 [-6.528, -5.321] SE 0.306 MDE 0.856 p 0.0005
   S7 F-V: -3.730 [-4.174, -3.126] SE 0.268 MDE 0.749 p 0.0005
   RMSE V,F,B,E: V 8.026, F 4.295, B 6.213, E 2.019
by hidden count (post-mask): primary E-F, S1 E-V, S7 F-V (point, CI)
  hidden 0 (n 15068): E-F +0.476 [+0.434,+0.516]; E-V +0.476 [+0.434,+0.516]; F-V +0.000 [+0.000,+0.000]
  hidden 1 (n 8822): E-F -0.116 [-0.165,-0.069]; E-V -0.255 [-0.331,-0.170]; F-V -0.139 [-0.187,-0.085]
  hidden 2 (n 6930): E-F -0.870 [-1.021,-0.700]; E-V -1.609 [-1.822,-1.369]; F-V -0.740 [-0.893,-0.600]
  hidden 3 (n 5869): E-F -2.119 [-2.295,-1.939]; E-V -4.007 [-4.330,-3.629]; F-V -1.887 [-2.108,-1.602]
  hidden 4 (n 4344): E-F -3.294 [-3.636,-2.902]; E-V -6.972 [-7.496,-6.245]; F-V -3.678 [-4.056,-3.192]
  hidden 5+ (n 6847): E-F -3.135 [-3.470,-2.864]; E-V -10.417 [-11.169,-9.547]; F-V -7.281 [-7.923,-6.465]
per-match primary delta (RMSE(E)-RMSE(F) within match): 1874553:-1.438, 1886347:-1.321, 1899585:-1.406, 1925299:-1.509, 1927964:-2.199, 1953632:-1.831, 1959846:-2.018, 1986691:-1.954, 1996435:-1.581, 1996436:-1.463, 2006229:-2.070, 2006363:-1.610, 2007448:-1.050, 2007721:-1.483, 2010085:-1.177, 2011166:-0.914, 2013725:-1.823, 2015213:-2.245, 2016236:-1.430, 2017461:-1.500
drop-one-match range of primary: [-1.6932, -1.6158]; per dropped match: 1874553:-1.680, 1886347:-1.689, 1899585:-1.678, 1925299:-1.678, 1927964:-1.616, 1953632:-1.655, 1959846:-1.655, 1986691:-1.650, 1996435:-1.693, 1996436:-1.679, 2006229:-1.632, 2006363:-1.670, 2007448:-1.684, 2007721:-1.688, 2010085:-1.682, 2011166:-1.679, 2013725:-1.665, 2015213:-1.656, 2016236:-1.671, 2017461:-1.672
## D6 chosen lambda per fold (match id: LH, W, DP, AREA)
  1874553: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  1886347: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  1899585: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  1925299: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  1927964: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  1953632: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  1959846: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  1986691: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  1996435: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  1996436: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  2006229: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  2006363: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  2007448: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  2007721: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  2010085: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  2011166: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  2013725: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  2015213: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  2016236: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  2017461: LH 0.0001, W 0.01, DP 0.0001, AREA 0.001
  LH lambda counts: {0.0001: 20, 0.001: 0, 0.01: 0, 0.1: 0}
  W lambda counts: {0.0001: 0, 0.001: 0, 0.01: 20, 0.1: 0}
  DP lambda counts: {0.0001: 20, 0.001: 0, 0.01: 0, 0.1: 0}
  AREA lambda counts: {0.0001: 0, 0.001: 20, 0.01: 0, 0.1: 0}
## D1 vendor agreement (not accuracy)
D1 fit on all 20 matches (tag 0): lambda {'LH': 0.0001}
D1 frames: 34929
D1 hidden count mean 2.932; none hidden 0.000
  RMSD vs vendor LH, V: 7.255 [6.848, 7.643]  mean diff (method - vendor) +3.934 [+3.576,+4.272]
  RMSD vs vendor LH, F: 4.819 [4.649, 4.973]  mean diff (method - vendor) -1.038 [-1.250,-0.862]
  RMSD vs vendor LH, E: 2.994 [2.828, 3.158]  mean diff (method - vendor) -0.243 [-0.433,-0.058]
  by hidden count (RMSD V,F,E): 1: n 9619 1.225,1.121,1.011; 2: n 8139 3.227,2.780,1.399; 3: n 6804 6.279,4.792,1.736; 4: n 4840 9.714,6.695,2.286; 5: n 2350 12.225,7.112,3.200; 6: n 1158 15.738,7.839,5.162; 7: n 570 17.133,9.327,7.049
## D3 mask sensitivity (LH-only LOMO reruns)
(a) mask seed 20261010: base candidates median 298, p5 133, frames with <20 (own match excluded only): 3
   primary Delta E-F: -1.677 [-1.837, -1.515] SE 0.082 MDE 0.229 p 0.0005  -> detected (improvement) MATERIAL; RMSE V 6.602 F 3.624 E 1.947; S1 E-V -4.655 [-5.239, -3.967] SE 0.330 MDE 0.923 p 0.0005; mean hidden 2.114; fallbacks 60
(b) radius 5 m: base candidates median 810, p5 373, frames with <20 (own match excluded only): 0
   primary Delta E-F: -1.704 [-1.855, -1.557] SE 0.076 MDE 0.212 p 0.0005  -> detected (improvement) MATERIAL; RMSE V 6.696 F 3.681 E 1.977; S1 E-V -4.719 [-5.310, -4.028] SE 0.328 MDE 0.919 p 0.0005; mean hidden 2.157; fallbacks 0
(c) donors not full-view: base candidates median 226, p5 101, frames with <20 (own match excluded only): 3
   primary Delta E-F: -1.802 [-1.985, -1.630] SE 0.090 MDE 0.253 p 0.0005  -> detected (improvement) MATERIAL; RMSE V 7.057 F 3.827 E 2.025; S1 E-V -5.032 [-5.661, -4.287] SE 0.355 MDE 0.994 p 0.0005; mean hidden 2.315; fallbacks 62
## D4 possession definition: frames where tracking possession.group also names the same defending team
frames kept 8220 of 9576 (85.8%)
D4 primary Delta E-F: -1.745 [-1.914, -1.579] SE 0.086 MDE 0.241 p 0.0005  -> detected (improvement) MATERIAL; RMSE V 6.868 F 3.668 E 1.923; pairs 41100
## D5 leave-one-team-out (LH only; team-cluster bootstrap, 13 teams)
D5 primary Delta E-F: -1.693 [-1.848, -1.526] SE 0.083 MDE 0.232 p 0.0005  -> detected (improvement) MATERIAL; RMSE V 6.657 F 3.672 E 1.979; pairs 47880
D5 train frames per fold: 866:7974, 867:8317, 868:8582, 869:8280, 870:7304, 871:8729, 1802:8230, 1803:8571, 1804:8281, 1805:8986, 2380:7726, 2902:8217, 4177:6139
D5 lambdas: 866:0.0001, 867:0.0001, 868:0.0001, 869:0.0001, 870:0.0001, 871:0.0001, 1802:0.0001, 1803:0.0001, 1804:0.0001, 1805:0.0001, 2380:0.0001, 2902:0.0001, 4177:0.0001
# total 280s
```

## Comparison with `reports/visible_shape.md` (appended after commit 60dc13d)

Tolerances: counts exact; RMSE and Delta within 0.03 m; CI bounds within 0.05 m. Format: yours (this file) / theirs (report).

| # | Item | Mine | Theirs | Verdict and cause |
|---|---|---|---|---|
| 1 | Sample chain 1 to 5, donor pool | 630,971 / 630,970 / 101,522 / 10,145 / 9,576; 59,461 | identical | MATCH (exact) |
| 2 | 20 matches, 40 team-matches, 13 teams, 43 to 553 frames per team-match | same | same | MATCH |
| 3 | sigma LH / W / DP / AREA | 3.0371 / 1.1784 (fallback) / 1.0940 / 23.5443 | 3.0371 / 1.1784 / 1.0940 / 23.5443 | MATCH (exact) |
| 4 | Test pairs; frames with <20 base candidates | 47,880; 3 | 47,880; 3 | MATCH |
| 5 | R1 non-finite; share of test masks too few visible (LH, W, DP, AREA) | 0; 0.35% / 1.06% / 1.06% / 2.68% | 0; 0.33% / 1.06% / 1.06% / 2.66% | MISMATCH, tiny. Cause: LOMO mask tag (see end of table) |
| 6 | Hidden-count distribution of test masks (n at 0,1,2,3,4,5+) | 15,068 / 8,822 / 6,930 / 5,869 / 4,344 / 6,847 | 14,968 / 9,008 / 6,992 / 5,734 / 4,303 / 6,875 | MISMATCH (100 to 190 pairs per bin). Cause: LOMO mask tag |
| 7 | PRIMARY Delta; CI; SE; MDE; share of sigma; matches improved | -1.669; [-1.829, -1.517]; 0.079; 0.222; -0.549; 20/20 | -1.6703; [-1.8304, -1.5144]; 0.0807; 0.226; -0.550; 20/20 | MATCH (within 0.002 m; CI bounds within 0.003) |
| 8 | LH RMSE V / F / B / E; bias V / F / E | 6.604 / 3.610 / 5.488 / 1.942; +3.442 / +0.109 / +0.005 | 6.595 / 3.631 / 5.488 / 1.960; +3.416 / +0.107 / +0.005 | MATCH (max gap 0.021 m) |
| 9 | W, DP, AREA RMSE (V / F / B / E) | W 7.595 / 3.940 / 5.891 / 3.310; DP 7.579 / 5.228 / 4.625 / 2.758; AREA 260.0 / 142.4 / 149.3 / 88.1 | W 7.567 / 3.918 / 5.891 / 3.306; DP 7.611 / 5.203 / 4.625 / 2.763; AREA 259.7 / 142.4 / 149.3 / 88.2 | MATCH (max gap 0.032 m on DP V; AREA within 0.3 m2) |
| 10 | LH RMSE by post-mask hidden count (V / F / E) | 1: 1.131 / 0.992 / 0.876; 3: 5.655 / 3.767 / 1.648; 5+: 14.680 / 7.398 / 4.263 | 1: 1.137 / 0.941 / 0.854; 3: 5.638 / 3.883 / 1.707; 5+: 14.695 / 7.448 / 4.284 | MISMATCH (F gaps up to 0.116 m at 3 hidden). Cause: LOMO mask tag changes which pairs fall in each stratum |
| 11 | S1 to S7 (E-V, E-B, W, DP, AREA, E-F 3+ hidden, F-V) and BH | -4.662, -3.547, -4.284, -4.821, -171.9, -2.795, -2.994; all rejected | -4.635, -3.528, -4.261, -4.848, -171.5, -2.815, -2.965; all rejected | MATCH (max gap 0.03 m on S7/S1) |
| 12 | T1 own / middle third; flag | -0.724 [-0.966, -0.495] LOWER BOUND; +0.083 [-0.389, +0.477] none | -0.721 [-0.953, -0.498] LOWER BOUND; +0.077 [-0.386, +0.464] none | MATCH |
| 13 | D1 RMSD vs vendor LH V / F / E; frames; mean hidden | 7.255 / 4.819 / 2.994; 34,929; 2.93 | 7.255 / 4.819 / 2.994; 34,929; 2.93 | MATCH (exact, CIs too) |
| 14 | D2 primary by third | own -0.010 [-0.131, +0.146]; middle -2.277 [-2.398, -2.152] | own -0.0170 [-0.1226, +0.1213]; middle -2.2675 [-2.3896, -2.1461] | MATCH |
| 15 | D2 primary by hidden count (1,2,3,4,5+); per-match range | -0.116, -0.870, -2.119, -3.294, -3.135; [-2.245, -0.914] | -0.0865, -0.8321, -2.1766, -3.2168, -3.1639; [-2.227, -0.562] | MISMATCH (up to 0.08 m by stratum; least-favourable match 0.35 m apart). Cause: LOMO mask tag; shows per-match deltas on small matches move by a few tenths of a metre with the mask draw |
| 16 | D2 drop-one-match range of primary | [-1.693, -1.616] | [-1.6993, -1.6165] | MATCH |
| 17 | D3a mask seed 20261010 | -1.677 [-1.837, -1.515] | -1.6383 [-1.7984, -1.4828] | MISMATCH (0.039 m; CI within 0.04). Cause: LOMO mask tag |
| 18 | D3b radius 5 m | -1.704 [-1.855, -1.557] | -1.6599 [-1.8160, -1.5043] | MISMATCH (0.044 m; CI within 0.05). Cause: LOMO mask tag |
| 19 | D3c donors not full-view | -1.802 [-1.985, -1.630] | -1.8027 [-1.9782, -1.6376] | MATCH |
| 20 | D4 (8,220 frames) | -1.745 [-1.914, -1.579] | -1.7272 [-1.9015, -1.5581] | MATCH |
| 21 | D5 leave-one-team-out: E-F; RMSE V / F / E | -1.693 [-1.848, -1.526]; 6.657 / 3.672 / 1.979 | -1.6926 [-1.8478, -1.5262]; 6.6573 / 3.6715 / 1.9789 | MATCH (exact) |
| 22 | D6 lambda per fold | LH 1e-4, W 1e-2, DP 1e-4, AREA 1e-3 in 20/20 | same | MATCH |

**16 MATCH, 6 MISMATCH (rows 5, 6, 10, 15, 17, 18), one cause.** The mismatches are all draw-dependent, and all are explained by one
implementation choice: R3 says the mask tag for the LOMO is the held-out match id; the run's hidden-count strata (14,968 / 9,008 / 6,992 /
5,734 / 4,303 / 6,875) are reproduced exactly when the tag is the held-out match's **index (0 to 19)** instead. I found this by trying tag
variants against the run's published strata (so it is a post hoc diagnostic, not part of the blind rebuild):
`verify/visible_shape_blind_tagcheck.py` (output `verify/visible_shape_blind_tagcheck_raw.txt`) re-runs the LOMO with the index tag and then
reproduces every number the report gives to the printed digits: primary -1.670 [-1.830, -1.514], SE 0.081, MDE 0.226; V/F/B/E 6.595 / 3.631 /
5.488 / 1.960; the W, DP and AREA tables; S1 to S7; the per-match range [-2.227, -0.562]; by-third deltas; D3a -1.638, D3b -1.660, D3c -1.803.
So the deviation (report says "Deviation: none"; the resolution wording there is "tag = held-out match") moves nothing beyond mask-draw noise
(about 0.02 m on Delta, 0.04 m on D3); it is a disclosure item, not a result changer. D1, D5 (tags 0 and team id) are unaffected, which is why
they match exactly.

## Skeptic checks (POST HOC: written and run after the numbers above were committed and compared)

Script `verify/visible_shape_blind_skeptic.py`; full output `verify/visible_shape_blind_skeptic_raw.txt` (all five checks, placebo with
scrambling inside ball cell x hidden count) and `verify/visible_shape_blind_skeptic_placebo_fine_raw.txt` (placebo only, scrambling also
inside 3 m bins of ball `a`; run with `PLACEBO_BIN=3 ONLY_PLACEBO=1`). LH only, on the spec-literal LOMO run (tag = match id); the refit
reproduces the stored predictions exactly. Not pre-registered; none of it changes a pre-registered verdict.

1. **Placebo for E** (visible players' positions shuffled across test pairs with the same ball cell and hidden count; each pair keeps
   its ball and its hidden roles; models fitted on real data, only test features changed). The gain does **not** survive. Coarse
   scramble (ball cell is a third of the pitch deep): E placebo RMSE 10.13 m against F 3.61 and E 1.94 (E placebo minus F real +6.52
   [+6.29, +6.75]); it is a harsh test because it makes visible positions inconsistent with the ball, so F itself also breaks (9.39).
   Finer scramble (also inside 3 m bins of ball `a`): E placebo 5.28 m, about the ball-only B (5.49; E placebo minus B -0.21 [-0.48, -0.02]),
   E placebo minus F real +1.67 [+1.44, +1.88]. Reading: with the visible players' positions made uninformative, E drops to roughly the
   ball-and-hidden-count level; the gain over F comes from the visible players' actual positions, not from the ball, hidden counts or
   roles alone.
2. **Team-level usefulness** (40 team-matches; mean over each team-match's masked test frames against its true full-view mean; between-team SD
   sigma_LH 3.04 m, SD of the 40 true team-match means 4.65 m). Team-match RMSE: V 3.34 m (bias +3.07; 1.1 between-team SDs), F 0.78 m (0.26 SD),
   B 1.62 m, E 0.42 m (0.14 SD). Correlation with the truth: V 0.982, F 0.990, B 0.944, E 0.996. On 13 team means: V 3.46 (r 0.985), F 0.56 (0.995),
   E 0.32 (0.996) against a true SD across teams of 3.73. So a team-level average of visible-only line height is shifted by about one between-team
   SD but keeps the ordering (the ordering is largely ball depth, which B also tracks at r 0.944); F or E remove most of the shift.
3. **Realistic hidden-count mix** (pairs reweighted so that the post-mask hidden count in each depth third, jointly with the third, equals the
   observed distribution on real thinned in-play defending frames; observed mean hidden 2.301 against simulated 2.102; share with at least one hidden
   0.785 against 0.685; weights fixed across bootstrap draws). Pooled reweighted RMSE: V 6.28, F 4.33, B 5.99, E 3.63; **E minus F -0.70 [-1.59, -0.21]**
   (SE 0.36, MDE 1.00; p 0.003) against -1.67 unweighted, so the E-over-F gain shrinks by about 58% but stays detected; E minus V -2.65 [-3.79, -2.02].
   By third (reweighted within the third): middle V 6.90, F 4.15, E 2.05, E minus F -2.10 [-2.26, -1.91]; **own third V 5.06, F 4.62, E 5.34,
   E minus F +0.72 [-0.13, +1.33], E minus V +0.28 [-1.08, +0.92]**, i.e. at the observed hidden mix the own-third E is not detectably better than F or V
   (and in the point estimate worse than both); the learned estimator is fitted on the simulated mix and has few high-hidden-count own-third rows.
4. **E against F by hidden status:** at least one hidden (n 32,812): F 4.36, E 2.32, E minus F -2.04 [-2.21, -1.88]; none hidden (n 15,068): F exact (0),
   E 0.476, E minus F +0.476 [+0.434, +0.516]. The E-over-F effect lives entirely in pairs with something hidden; where nothing is hidden E adds error.
5. **Drop-one-team range of the primary:** [-1.716, -1.614] (full -1.669); every one of the 13 teams dropped leaves it between -1.61 and -1.72.
