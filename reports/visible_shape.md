# VISIBLE_SHAPE: report of the pre-registered run

Spec: `VISIBLE_SHAPE_SCOPE.md` at commit `c7cc961`. Script: `scripts/visible_shape.py` (all stdout in `reports/visible_shape_output.txt`; every number below is copied from that file). Figures: `reports/visible_shape_fig1.png`, `reports/visible_shape_fig2.png`. Runtime 405 s, one process.

## Resolutions (decided before looking at any result; also in the script header)
- **R1 Stop rule on "a measure cannot be computed on more than 1% of frames."** Read against the spec's own definitions, which give a value (0 or a fallback) when too few players are visible: STOP only if M_full is non-finite on more than 1% of sample frames or a method output is non-finite on more than 1% of (frame, mask) pairs. Result: 0 non-finite. For information, the share of test masks with fewer visible players than a measure needs is LH (<1) 0.33%, W (<2) 1.06%, DP (<2) 1.06%, AREA (<3) 2.66%. **Under a stricter reading (count those as "cannot be computed") the W, DP and AREA shares exceed 1%; this is flagged to the orchestrator.**
- **R2 Bootstrap:** `W = default_rng(20261009).integers(0, 20, size=(2000, 20))`, matches in sorted id order, one draw set for every LOMO statistic; SE = SD of draws (ddof 1); CI = 2.5/97.5 percentiles; p = 2 x min(share of draws <= 0, share >= 0), floored at 1/2000; BH step-up at q = 0.05 over S1 to S7.
- **R3 Mask draw:** candidates are donors within the radius (Euclidean in (a, b)) from matches other than the frame's own and the held-out match(es), sorted by (match, frame); fewer than 20 means the 20 nearest; `default_rng([seed, match, frame, tag]).choice(len(cand), 5, replace=True)`; tag = held-out match (LOMO), team id (D5), 0 (D1 final fit).
- **R4:** the F table, B fit, ball-cell mean of M_full (V fallback when nobody is visible) and E use the training matches' thinned primary full-view frames (E with their 5 masks). The inner CV (leave-one-training-match-out) only selects lambda; standardisation is recomputed on inner-training rows; F and B are not refitted inside the inner CV.
- **R5 F table chain:** (acronym, cell) mean if at least 100 training rows, else acronym mean over cells, else (acronym unseen in training) the mean of its position group.
- **R6 Ball cell:** own third if ball a < L/3 else middle third; lateral b < -11.3, |b| <= 11.3, b > 11.3.
- **R7:** B is one prediction per frame (same across its 5 masks); errors are method minus M_full per (frame, mask).
- **R8:** "matches improved" = matches where pooled RMSE of E is below that of F.
- **R9:** hidden-count strata use the post-mask count (0, 1, 2, 3, 4, 5+).
- **R10 D1:** thinned in-play defending frames, ball xy present, ball a < 2L/3, not full-view, all 10 listed; vendor LH = mean of the 4 smallest listed a (extrapolated included); V uses `is_detected == 1` players only; F table and E from all 20 matches (tag 0, donors from other matches); CI by the R2 draws.
- **R11 D3:** LH-only LOMO re-runs: (a) mask seed 20261010, (b) radius 5 m, (c) donors that are not full-view.
- **R12 D4:** both training and test frames restricted to those where tracking `possession.group` names the same defending team.
- **R13 D5:** fold = one team; test = that team's primary frames; training = primary frames of matches not involving it; donors exclude matches involving it; CI from a team-cluster bootstrap (13 teams, 2,000 draws, `default_rng(20261009)`).
- **R14 T1:** observed mean hidden = thinned in-play defending frames with ball xy and a < 2L/3 (hidden = `is_detected != 1`); the 0.5 rule applies to the point estimate.
- **R15:** sigma_M from probe p29's `anova` on the thinned primary full-view frames of all 20 matches.
- **Figure 2:** the pre-registered rule selected match 1874553, frame 4510 (first test frame in (match, frame) order in the middle third, |ball b| <= 11.3, exactly 3 hidden under mask 0). It happens to be a frame where E is close to the truth; it illustrates, it does not represent typical error.
- Deviation: none. Imports are read-only from `fresh_eyes/probes/` (`common`, `p25`, `p28`, `p29`). Two self-tests are in the script (masked-measure code equals the probe's measures with nothing hidden; V and F equal the truth on masks that hide nobody); both pass.

## Sample chain and anchor check
| step | count | expected | deviation |
|---|---|---|---|
| 1 in-play defending frames | 630,971 | 630,971 | 0.0000% |
| 2 exactly 10 outfield defenders | 630,970 | 630,970 | 0.0000% |
| 3 full view | 101,522 | 101,522 | 0.0000% |
| 4 thinned (frame % 10 == 0) | 10,145 | 10,145 | 0.0000% |
| 5 primary region (ball a < 2L/3) | 9,576 | 9,576 | 0.0000% |
| donor pool | 59,461 | 59,461 | 0.0000% |

20 matches, 40 team-matches, 13 teams. **Anchor check: PASS.** Test rows: 47,880 (9,576 frames x 5 masks). Fallback to the 20 nearest donors: 3 frames in the main run. Hidden-count distribution of the test masks (0 to 10): 0.313, 0.188, 0.146, 0.120, 0.090, 0.055, 0.036, 0.026, 0.016, 0.007, 0.003.

Scales sigma_M: LH 3.0371 m (variance component, ICC 0.415); W 1.1784 m (fallback, variance component 0); DP 1.0940 m (ICC 0.285); AREA 23.5443 m2 (ICC 0.081).

## PRIMARY (line height, held out by match)
**Delta = RMSE(E) - RMSE(F) = -1.6703 m, 95% CI [-1.8304, -1.5144], SE 0.0807, MDE (2.8 x SE) 0.2260 m, p 0.0005.** As a share of sigma_LH (3.037 m): -0.5500 [-0.6027, -0.4986]. E has a lower RMSE than F in **20 of 20** matches. **Detected (improvement), and material** (CI upper -1.5144 is below -0.25 sigma = -0.7593).

## Descriptive error (pooled held-out, all test masks; bias and RMSE with match-bootstrap CI)
| measure | method | bias | RMSE | RMSE / sigma |
|---|---|---|---|---|
| LH | V | +3.416 [+2.795, +3.996] | 6.595 [5.784, 7.261] | 2.172 |
| LH | F | +0.107 [-0.062, +0.291] | 3.631 [3.319, 3.889] | 1.195 |
| LH | B | +0.028 [-0.534, +0.581] | 5.488 [5.226, 5.739] | 1.807 |
| LH | E | +0.005 [-0.127, +0.151] | 1.960 [1.732, 2.188] | 0.645 |
| W | V | -3.618 [-4.109, -3.112] | 7.567 [6.780, 8.272] | 6.422 |
| W | F | -0.954 [-1.190, -0.663] | 3.918 [3.738, 4.092] | 3.325 |
| W | B | -0.035 [-0.862, +0.846] | 5.891 [5.626, 6.226] | 5.000 |
| W | E | -0.008 [-0.272, +0.284] | 3.306 [3.144, 3.477] | 2.806 |
| DP | V | -4.574 [-4.963, -4.069] | 7.611 [7.039, 8.044] | 6.957 |
| DP | F | -0.495 [-0.733, -0.237] | 5.203 [4.962, 5.490] | 4.756 |
| DP | B | -0.004 [-0.436, +0.471] | 4.625 [4.483, 4.766] | 4.228 |
| DP | E | -0.012 [-0.254, +0.248] | 2.763 [2.649, 2.888] | 2.525 |
| AREA (m2) | V | -173.371 [-194.257, -150.253] | 259.663 [232.307, 282.931] | 11.029 |
| AREA (m2) | F | -44.286 [-51.115, -35.471] | 142.438 [131.232, 151.095] | 6.050 |
| AREA (m2) | B | -0.639 [-18.687, +18.403] | 149.294 [141.341, 156.712] | 6.341 |
| AREA (m2) | E | -0.336 [-8.767, +8.648] | 88.175 [81.831, 94.334] | 3.745 |

Line-height RMSE by number of hidden defenders (V / F / B / E, metres; CIs in the output file and Figure 1): 0 hidden: 0.000 / 0.000 / 4.294 / 0.473 (n 14,968); 1: 1.137 / 0.941 / 4.850 / 0.854 (9,008); 2: 2.821 / 2.074 / 5.401 / 1.242 (6,992); 3: 5.638 / 3.883 / 5.844 / 1.707 (5,734); 4: 9.000 / 5.395 / 6.336 / 2.179 (4,303); 5+: 14.695 / 7.448 / 7.452 / 4.284 (6,875). The visible-only line height is biased high (deepest players hidden): +3.416 m overall, +12.822 m at 5+ hidden. The visible-only RMSE is 2.17 between-team SDs.

## Secondaries (BH at q = 0.05 across S1 to S7; all bootstrap p at the 1/2000 floor, 0.0005)
| id | contrast | estimate | 95% CI | MDE | as share of own sigma | BH |
|---|---|---|---|---|---|---|
| S1 | LH RMSE(E) - RMSE(V) | -4.6350 m | [-5.2080, -3.9586] | 0.8979 | -1.526 | reject |
| S2 | LH RMSE(E) - RMSE(B) | -3.5280 m | [-3.6841, -3.3928] | 0.2028 | -1.162 | reject |
| S3 | W RMSE(E) - RMSE(V) | -4.2606 m | [-4.8918, -3.5029] | 1.0037 | -3.616 | reject |
| S4 | DP RMSE(E) - RMSE(V) | -4.8481 m | [-5.2862, -4.3017] | 0.7013 | -4.432 | reject |
| S5 | AREA RMSE(E) - RMSE(V) | -171.4878 m2 | [-189.9497, -149.3889] | 28.4070 | -7.284 | reject |
| S6 | LH RMSE(E) - RMSE(F), 3+ hidden | -2.8146 m | [-3.0294, -2.6159] | 0.2951 | -0.927 | reject |
| S7 | LH RMSE(F) - RMSE(V) | -2.9647 m | [-3.4213, -2.4284] | 0.7136 | -0.976 | reject |

All seven are rejected by BH. Width has no between-team variance (ICC 0.00), so S3 must not be read as a team-quality claim.

## T1 transport check
Mean hidden defenders when the run's masks are applied to full-view targets minus the observed mean over all thinned in-play defending frames:
- **Own third:** simulated 1.314, observed 2.035, difference -0.721 [-0.953, -0.498]. **LOWER BOUND flag** (more than 0.5 below): every error number for the own third is a lower bound on the error a real partial view causes.
- Middle third: simulated 2.534, observed 2.457, difference +0.077 [-0.386, +0.464]. No flag.

## Diagnostics
- **D1 Vendor agreement (not accuracy)** on 34,929 real non-full-view frames (mean hidden 2.93): RMSD of line height against the vendor-listed positions: V 7.255 m [6.848, 7.643] (mean V minus vendor +3.934); F 4.819 m [4.649, 4.973] (-1.038); E 2.994 m [2.828, 3.158] (-0.243). E agrees with the vendor's filled positions much more closely than the visible-only shape does. This says nothing about who is right (vendor extrapolations carry look-ahead).
- **D2 Heterogeneity.** Primary (E - F) by depth third: own third -0.0170 [-0.1226, +0.1213] (not distinguishable from 0), middle third -2.2675 [-2.3896, -2.1461]. By hidden count: 0 hidden +0.4733 [+0.4347, +0.5118] (E is worse than F, which is exact when nothing is hidden), 1: -0.0865, 2: -0.8321, 3: -2.1766, 4: -3.2168, 5+: -3.1639. Per-match primary deltas range from -2.227 to -0.562, all 20 negative; drop-one-match range -1.6993 to -1.6165. S1 (E - V): own third -0.6976, middle third -5.9551; 20 of 20 matches negative; drop-one range -4.7219 to -4.4460. S7 (F - V): own third -0.6806, middle third -3.6876; 20 of 20 matches negative; drop-one range -3.0320 to -2.8077.
- **D3 Mask sensitivity (primary Delta, E - F):** mask seed 20261010 -1.6383 [-1.7984, -1.4828]; radius 5 m -1.6599 [-1.8160, -1.5043]; donors restricted to not-full-view frames -1.8027 [-1.9782, -1.6376]. Same sign and detection in all three. Mean hidden per mask: main 2.099, seed 2 2.111, 5 m 2.167, not-full-view donors 2.307.
- **D4 Possession agreement only** (8,220 of 9,576 frames): primary Delta -1.7272 [-1.9015, -1.5581].
- **D5 Leave-one-team-out (LH):** RMSE V 6.6573, F 3.6715, B 5.4975, E 1.9789 m; E - F -1.6926 [-1.8478, -1.5262]; E - V -4.6784 [-5.1594, -4.1901]; F - V -2.9858 [-3.3768, -2.5720] (team bootstrap).
- **D6 Chosen lambda:** identical in all 20 folds for each measure: LH 1e-4, W 1e-2, DP 1e-4, AREA 1e-3 (the smallest value for LH and DP, i.e. at the edge of the grid).

## Reading (per the spec)
- Primary detected (improvement), S1 detected (improvement) and S2 detected: **the headline claim is earned for line height in the supported region (ball a < 2L/3).** Hiding defenders with real, ball-matched camera views makes a visible-only line height wrong by 6.6 m RMSE (2.17 between-team SDs) with a +3.4 m bias (visible-only lines read too high). A role/ball-zone fill-in (F) cuts this to 3.6 m (S7 -2.96 m), and the visibility-aware estimator to 1.96 m (0.65 between-team SDs); E beats F by 1.67 m (0.55 SD), material, 20 of 20 matches. The visible players matter beyond the ball (S2: ball-only 5.49 m).
- **Where the gain sits (D2):** the E-over-F gain is concentrated where several defenders are hidden (3+ hidden, S6 -2.81 m) and in the middle third; in the own third the primary is indistinguishable from 0, and with nobody hidden E is slightly worse than F (+0.47 m).
- **T1 lower-bound flag in the own third:** the own-third errors (and the own-third part of the pooled numbers) understate what a real partial view causes, because full-view frames come from wide, compact moments. Do not quote them as typical real-world error.
- **D3 did not change sign or detection**, so nothing is "alignment-dependent" at the pre-registered controls.
- D1: E and the vendor fill agree at 3.0 m RMSD; neither supports a claim about the vendor's accuracy.
- S3 to S5: width, depth and area are improved too, with large residual errors (E RMSE 2.8 sigma for width, 2.5 for depth, 3.7 for area); these are bigger than line height relative to their between-team spread and their scales are weak (width ICC 0).

## Caveats
- Everything is conditional on the polygon-mask proxy and on full-view frames as ground truth; the opponent third is excluded because it has no ground truth (569 thinned full-view frames), and it is where the vendor extrapolates most.
- 20 match clusters (13 teams): the match bootstrap can be slightly narrow; all p-values sit at the 1/2000 floor, so BH cannot discriminate among them.
- The lambda grid's smallest value was chosen for LH and DP, so a smaller penalty might fit slightly better (not tuned further, by pre-registration).
- The R1 reading of the stop rule: 2.66% of test masks leave fewer than 3 visible defenders, so AREA falls back to 0 there; W and DP likewise on 1.06%.
- Role labels are static per match; same-acronym hidden players collapse to one point in F; the estimator and fill-in see the hidden players' roles, which a user has only if identities are tracked.
- Masks are independent per frame; real visibility persists over seconds, so run-level conclusions are not drawn.

## Corrected 2026-11-18: orientation across half-time (spec flaw note in `VISIBLE_SHAPE_SCOPE.md`)
Everything above is the original run of 2026-10-09; it is reproduced by `VISIBLE_SHAPE_ORIENTATION=phase` into
`reports/visible_shape_output_orient-phase.txt` (equal to the original output line for line, except the elapsed-time lines and the two
figure lines, since that mode writes no figures). The default run now drops every frame whose phase period differs from its tracking
period (pre-check `verify/visible_shape_phase_period_precheck_raw.txt`), and `reports/visible_shape_output.txt` and both figures are
that run. Original -> corrected:
- Sample: 630,971 / 630,970 / 101,522 / 10,145 / **9,576 -> 630,230 / 630,229 / 101,367 / 10,129 / 9,560**; donors 59,461 -> 59,401;
  anchor check PASS (largest deviation 0.17%). Test rows 47,880 -> 47,800. sigma_LH 3.0371 -> 3.0312 m.
- **Primary E - F: -1.6703 [-1.8304, -1.5144] -> -1.7653 [-1.9228, -1.5839]**, SE 0.0874, MDE 0.2448, 20 of 20 matches; detected and
  material (bar -0.758 m). Verdict unchanged.
- LH RMSE V / F / B / E: 6.595 / 3.631 / 5.488 / 1.960 -> 6.576 / 3.521 / 5.397 / 1.756; bias +3.416 / +0.107 / +0.028 / +0.005 ->
  +3.432 / +0.118 / +0.028 / +0.007.
- S1 -4.635 -> -4.820; S2 -3.528 -> -3.641; S3 -4.261 -> -4.239; S4 -4.848 -> -4.831; S5 -171.49 -> -171.21; S6 -2.815 -> -2.991;
  S7 -2.965 -> -3.055 (all still rejected by BH).
- T1 own third simulated 1.314 / observed 2.035 -> 1.305 / 2.034 (lower-bound flag stays); middle third +0.077 -> +0.076.
- D2 own third -0.0170 [-0.1226, +0.1213] -> -0.0085 [-0.1242, +0.1112]; middle third -2.2675 -> -2.3448.
- D1 RMSD V / F / E 7.255 / 4.819 / 2.994 -> 7.249 / 4.772 / 3.088 (34,929 -> 34,879 frames). D3a / b / c -1.638 / -1.660 / -1.803
  -> -1.734 / -1.767 / -1.893. D4 -1.727 -> -1.838. D5 -1.693 -> -1.756.
- Sensitivity (goalkeeper orientation, `reports/visible_shape_output_orient-goalkeeper.txt`, 9,573 frames): primary -1.7620
  [-1.9183, -1.5821], 20 of 20; RMSE V / F / B / E 6.566 / 3.513 / 5.397 / 1.751.
- Blind rebuild under the same rule (`verify/visible_shape_blind_raw_orient-exclude.txt`): same sample chain and sigmas; with its own
  spec-literal tag primary -1.758 [-1.923, -1.574]; with the run's index tag (`verify/visible_shape_blind_tagcheck_raw_orient-exclude.txt`)
  -1.765 [-1.923, -1.584] and RMSE 6.576 / 3.521 / 5.397 / 1.756, equal to the run.
Every number changed by this correction, and where the README, CLAIMS, video and explorer quote it: `CHANGES_2026-11-18.md`.
