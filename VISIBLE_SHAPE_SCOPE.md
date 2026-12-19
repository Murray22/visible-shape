# VISIBLE_SHAPE: how wrong is a defensive shape built from what the camera shows, and does a visibility-aware estimator fix it?

Pre-registered 2026-10-09 by the orchestrator, before any analysis code exists. Drafted by a Sonnet agent from
feasibility probes p25 to p31 (commit `827c359`), reviewed, amended (primary contrast changed to E minus F, S7 added) and
committed by the orchestrator. The spec below is frozen. Results are appended later as a dated "Result" section; a flaw
found after the run goes in a "Spec flaw" note before any alternative is computed, and any alternative is labelled post hoc.

## Why
The fresh-eyes review (`fresh_eyes/review.md`, section 3.5 Q1) found that SkillCorner's broadcast tracking shows only part
of a team at any moment: in play, 63.0% of on-pitch player-frames are detected, centre backs 54.7%, and all outfield
defenders are detected together in only 15.8% of defending frames. Any defensive-shape number (line height, width, depth,
compactness) computed from the visible players is therefore a camera-coverage statistic as much as a football one. Nobody
using this data can say how large that error is, because there is no ground truth for a hidden player. The frames where
every defender is detected are the exception: there the full shape is observed. This test uses them as ground truth,
hides players the way real cameras do, and asks (1) how far a visible-only shape is from the full shape, in metres and
against the spread between teams, and (2) whether a simple estimator that uses the visible players, their roles and the
ball beats the two simple things a user would do anyway (use only visible players; fill each hidden player at a typical
position). Theme: Defensive Positioning (team shape, compactness). The deliverable that matters for the Cup is a stated,
quantified limit of the data plus a small reusable function and test; a clean "not detected" is a valid result.

## Disclosure of what has already been seen
All of the following is descriptive; **no masked-versus-full shape error, no estimator error and no comparison between
estimators has been computed by anyone.** The probes were run by the stage-1 subagent before this spec was written.
- From `fresh_eyes/review.md` (p04, p05, p07, p08, p13, p18): in play 63.0% detected; by role in play, midfield 79.1%, centre
  backs 54.7%, goalkeepers 17.7%; P(detected | inside the camera polygon) 0.984, outside 0.038; the camera polygon is
  present in 94.3% of in-play frames and covers a median 37% of the pitch; defending side: mean 6.9 of ~10 outfield players
  detected, all of them in 15.8% of 613,179 frames (poss_group definition); extrapolated stretches tie to later detections
  (jump at re-detection median 0.17-0.22 m for gaps from 1 s to over 30 s); team opponent-possession defensive-line height
  from the event data has between-team SD about 3.0 m and ICC(1) 0.46 on 12 teams (39 team-matches).
- Probes p25 to p31 (committed in the probe commit named in the hand-off), all on the scope's own definitions:
  - p25: 630,971 in-play defending frames (phases_of_play half-open intervals, defending = the team not in possession per the
    phases file); 630,970 with exactly 10 outfield defenders on the pitch (no red-card frames to handle); **101,522 full-view
    frames (16.09%)**; 10,145 after thinning to one per second. Per match 1,113 to 10,715 full-view frames (median 4,447; share
    3.4% to 33.3%, median 14.4%). 3,125 of 8,834 defending-team phases contain at least one full-view frame. Per team (13 teams,
    1 to 7 matches each) thinned full-view frames 421 to 1,576 (median 672). Canonical orientation agrees with the listed
    goalkeeper in 99.89% of 620,378 frames. The phases file's possessing team equals the tracking `possession.group` team in
    83.7% of frames where the group is known; the tracking group names the same defending team in 81.3% of all defending
    frames and 86.2% of full-view frames.
  - p26: ball xy present in 620,378 of 630,971 defending frames (ball detected 94.5%; 98.6% in full-view frames). Full-view
    share by ball distance from the defending team's own goal line `a`, in thirds of pitch length: own third 20.9%, middle
    third 21.9%, **opponent third 3.3%**. Thinned full-view frames per ball cell (3 depth thirds x left/central/right):
    own third 1,256 / 812 / 1,345; middle third 2,159 / 1,901 / 2,103; **opponent third 145 / 280 / 144** (only 3, 5 and 2
    matches have 20 or more thinned frames there; 17 to 19 matches do in the other six cells). Total-variation distance between
    the ball-cell distribution of all defending frames and of full-view frames 0.226. Camera polygon in the middle third is
    larger on full-view frames (median 2,945 to 3,026 m2) than on all defending frames (2,485 to 2,542 m2); in the own third
    the two agree (2,439 to 2,670 vs 2,459 to 2,643).
  - p27: with the primary region (ball `a` < 2L/3) there are 9,576 thinned full-view target frames and 59,461 thinned donor
    frames (in-play defending frames with ball xy and a camera polygon). Donors within 3 m of the target ball, other matches
    only: median 298 (5th percentile 133); 3 of 9,576 targets have fewer than 20; distance to the 20th nearest donor at most
    4.02 m; the 50 nearest donors come from 16 to 19 of the 19 other matches.
  - p28: observed hidden defenders per thinned in-play defending frame in the primary region: mean 2.30, none hidden in 21.5%,
    3 or more in 38.6%, 5 or more in 12.4%, 7 or more (fewer than 4 visible) in 4.5%. Hidden-row share by position group:
    ball in own third, centre backs 8.4%, full backs 12.9%, midfield 13.0%, wide attackers 27.4%, centre forwards 49.8%; ball
    in middle third, centre backs 40.9%, full backs 36.1%, midfield 11.8%, wide attackers 14.7%, centre forwards 18.4%. A
    mask-realism count (not a shape): placing five ball-matched donor polygons over each full-view target hides on average
    2.11 defenders (none 30.8%, 3 or more 35.6%, 5 or more 14.3%), 1.30 in the own third against 2.03 observed there and 2.55
    in the middle third against 2.46 observed there; share of all hidden rows by group in that placement (not comparable to the per-group rates above): centre backs 31.4%, full
    backs 27.5%, midfield 12.8%, wide attackers 14.2%, centre forwards 14.1%. (These p28 draws used seed 20261009 and are not
    the run's draws.)
  - p29: scale of the candidate measures on the 9,576 primary-region full-view frames (40 team-matches, 20 matches, 13 teams;
    43 to 553 frames per team-match): line height (LH, defined below) mean 26.8 m, pooled frame SD 11.6 m, SD of team-match means
    4.65 m, SD of the 13 team means 3.91 m, variance-component between-team SD **3.04 m**, ICC(1) team 0.41; by ball depth the
    mean LH is 15.35 m (own third, SD 6.01) vs 33.14 m (middle third, SD 8.74). Width: between-team SD 0.00 m by variance
    components (1.18 m for the SD of team means), ICC 0.00. Depth: 1.09 m, ICC 0.29. Hull area: 23.5 m2, ICC 0.08. Width equals
    the vendor's `team_out_of_possession_width_start` (r = 1.00, n = 1,004 phase starts that are full-view); our depth correlates
    0.78 with the vendor's length (levels differ: 23.3 vs 41.6 m; the vendor length is evidently not the same quantity).
    Role labels (`player_role.acronym`, one per player per match): 18 acronyms; 60.8% of frames repeat at least one acronym;
    left/right acronyms have opposite mean lateral positions (LB -13.4, RB +12.6), so the canonical frame preserves sides.
  - p30: contiguous full-view runs: 4,065 runs, median 1.4 s, p90 5.5 s, max 38.1 s; the thinned sample spans 2,466 distinct
    (match, team, phase) units and 3,230 runs. Team-match-demeaned autocorrelation at 1 / 5 / 10 / 30 s: line height
    0.99 / 0.86 / 0.79 / 0.79, width 0.96 / 0.56 / 0.42 / 0.51; a crude effective sample size for the 1-per-second sample is
    about 200 to 360 (a conservative, persistence-biased figure; the upper bound is the number of phases, 2,466).
  - p31: in-play defender rows are never unlisted; they are detected or extrapolated. Extrapolated share with the ball in the own
    third about 20%, middle third 24 to 26%, opponent third 44 to 51%; in the primary region by group: centre backs 29.0%, full
    backs 27.6%, midfield 12.2%, wide attackers 19.4%, centre forwards 30.0% (opponent third: centre backs 88.9%). **The vendor
    supplies all 10 defenders in 100% of in-play defending frames**, with at least one extrapolated in 79.1% (own third),
    78.1% (middle) and 96.7% (opponent third) of frames (mean extrapolated defenders per frame 2.03 / 2.46 / 4.72). Polygon
    fidelity for defender rows: P(detected | inside) 0.976 / 0.987 / 0.987, P(detected | outside) 0.048 / 0.052 / 0.031 (own /
    middle / opponent third).
- Nobody has fitted a model, a fill-in, or any estimator for this question, applied a mask to a defender set and measured a
  shape, or looked at any error. The orchestrator and I have no expectation for the sign or size of the primary beyond the
  review's PRIOR (a guess, not a result): partial-view line-height RMSE of 3 to 6 m.

## Data
`data/raw/source/data/matches/*/*_match.json`, `*_phases_of_play.csv`, and `data/raw/tracking/*_tracking_extrapolated.jsonl`
(20 A-League 2024/25 matches). No other data; no events file is needed. Any use of video or outside data is disqualifying.

## Shared definitions (reuse, do not re-implement unless noted)
The run may import these from `fresh_eyes/probes/` and must not edit them: `common.py` (`match_ids`, `match_json`, `dense`),
`p25_defframes.py` (`build`, `load`, `fullview`, `thin`, `ACR`, `GROUPS`), `p28_hidden_patterns.py` (`inpoly`),
`p29_measure_scale.py` (`measures`, `hull_area`, `anova`). The blind verifier re-implements all of them from this spec and may
read `common.py` only.

- **In play:** a frame in `[frame_start, frame_end)` of a `phases_of_play` row (half-open, because phase boundaries share a
  frame), period > 0.
- **Defending team:** the team that is not `team_in_possession_id` for that phase. One defending team per frame.
- **Canonical frame** (per defending team and phase): `g = +1` if the phase's `attacking_side` is `left_to_right`, else `-1`
  (the defending team's own goal is then at `x = g * L/2`, L = `pitch_length` of the match). `x' = g*x`, `y' = g*y`
  (180-degree rotation, which preserves a team's left and right). `a = L/2 - x'` is the distance from the defending team's own
  goal line (larger = higher up the pitch); `b = y'`. The camera polygon corners are transformed the same way.
- **Outfield defenders:** defending-team players on the pitch at that frame (match.json playing time sequences) whose
  `position_group` is not `Other` (`Other` is exactly the goalkeepers, p05). Their role key is `player_role.acronym`; their
  group is `position_group` (Central Defender, Full Back, Midfield, Wide Attacker, Center Forward).
- **Full view:** exactly 10 outfield defenders on the pitch, all with `is_detected == 1`, and ball x and y present.
- **Hidden / visible under a mask:** see "Mask".

## Sample with thresholds
1. In-play defending frames (expected 630,971).
2. With exactly 10 outfield defenders on the pitch (expected 630,970; any other count is dropped and counted).
3. Full-view (expected 101,522).
4. **Thinned** to one frame per second: `frame % 10 == 0` (expected 10,145).
5. **Primary region: ball `a` < 2L/3** (own and middle third of the pitch from the defending team's goal), expected **9,576
   frames** from 20 matches, 40 team-matches (43 to 553 frames each), 13 teams.
   - The opponent third (ball `a` >= 2L/3) is **excluded**: it holds 28% of defending frames, but full-view frames there are
     569 thinned frames (3.3% of the third) from a handful of matches (p26). There is no ground truth there, so no claim is made
     about it; it is also where the vendor extrapolates most (4.72 defenders per frame, p31). (Orchestrator: accepted; this
     region restriction is a consequence of the feasibility result; it narrows, not changes, the question.)
Report the count at every step. **Anchor check (must pass before the primary is computed):** steps 1 to 5 must reproduce the
expected counts within 0.5% (they come from p25/p27); the donor pool must contain 59,461 frames within 0.5%. If not, STOP and
report; do not continue.

## Mask (how the camera is simulated)
- **Donor pool:** thinned (`frame % 10 == 0`) in-play defending frames, any visibility, with ball xy and a camera polygon
  (`image_corners_projection` complete), canonical frame as above (59,461 expected over all matches).
- **Matching rule:** for a target frame in match `m` in the fold whose held-out match is `h`, candidates are donor frames from
  matches other than `m` and `h` whose ball `(a, b)` is within **3.0 m** (Euclidean) of the target ball. If fewer than 20
  candidates exist, use the 20 nearest. Draw **K = 5** donors uniformly with replacement, per frame, with
  `numpy.random.default_rng([20261009, m, frame, h])` over candidates sorted by (match id, frame). The held-out match's own test
  frames use `h = m` and donors from the other 19 matches.
- **Visibility:** an outfield defender is visible iff its `(x', y')` = `(L/2 - a, b)` lies inside the donor's canonical polygon
  (ray casting, as `inpoly` in p28/p08); otherwise hidden. Camera views do not carry identity, so no role mapping between donor
  and target players is needed. The polygon proxy matches the vendor's own flags (p31: P(detected | inside) about 0.98).
- A frame with zero visible defenders is kept; every estimator has a defined fallback (below).
- **What the mask can and cannot be:** it hides players by position relative to a real, ball-matched camera view. It does not
  reproduce the vendor's occlusion misses (about 1.6% of players inside the polygon are not detected, about 3 to 5% outside are)
  and it cannot reproduce how the vendor fills a hidden player (below).

## Exact measures
All on the 10 outfield defenders of a frame in canonical `(a, b)`, `As` = `a` sorted ascending:
- **LH, line height (PRIMARY measure):** mean of the 4 smallest `a` (the four deepest outfield defenders), in metres. For a
  visible-only set with n_v < 4 visible: the mean of the visible ones (n_v >= 1).
- **W, width:** `max b - min b` (requires n_v >= 2; else 0). Equals the vendor's out-of-possession width (p29).
- **DP, depth:** `max a - min a` (requires n_v >= 2; else 0).
- **AREA, compactness:** convex hull area of the points (monotone chain; requires n_v >= 3; else 0), m2.
The goalkeeper is never included.

**Methods compared** (all see only the visible players' positions and roles, the hidden players' roles, and the ball):
- **V, visible-only:** the measure computed on the visible players only. If n_v = 0 (LH only is then undefined): the training
  mean of the full-view measure in the frame's ball cell.
- **F, role/ball-zone fill-in:** each hidden defender is placed at the mean `(a, b)` of that role key (`acronym`) in the frame's
  ball cell, then the measure is computed on all 10. Ball cell = (depth: own third / middle third) x (lateral: b < -11.3,
  |b| <= 11.3, b > 11.3), 6 cells. The mean is taken over player-rows of the training matches' thinned full-view primary frames;
  a (role, cell) with fewer than 100 training rows falls back to the role's mean over all cells (p29: 6 of 108 cells are below
  100). Two hidden players with the same acronym are placed at the same point (acronym repeats in 60.8% of frames).
- **B, ball-only:** the training full-view measure predicted by ordinary least squares on `[1, a_ball, b_ball, a_ball^2,
  b_ball^2, a_ball*b_ball]`, using no player information. (A skeptical judge's check that the visible players add anything.)
- **E, the visibility-aware estimator:** `E = F + ridge(x)` fitted to the residual `y = M_full - F`, where `x` is
  1. `V` (the visible-only measure as defined above), 2. `F`, 3. n_hidden, 4-8. hidden counts of the five position groups,
  9. ball `a`, 10. `|b|` of the ball, 11. mean visible `a`, 12. minimum visible `a`, 13. maximum visible `a` (items 11-13 are set to
  ball `a` when n_v = 0). Features are standardised on the training rows; the intercept is unpenalised; the penalty is
  `lambda * ||beta||^2` on the mean squared loss with `lambda` in `{1e-4, 1e-3, 1e-2, 1e-1}`, **chosen by leave-one-training-
  match-out cross-validation inside the training matches** (minimum pooled squared error; the F table and the B fit are computed
  once on the training matches). One E is fitted per measure. numpy/pandas only. No other tuning, and no choice that depends on a
  held-out result.
- **Held-out design:** leave-one-match-out, 20 folds. For fold `h`: the F table, B fit and E are fitted only on the other 19
  matches' thinned primary full-view frames, each with its 5 training masks (donors from matches other than the frame's own and
  `h`); they are then scored on match `h`'s thinned primary full-view frames with their 5 test masks. All baselines are fitted
  inside the fold in the same way. Squared error per (frame, mask): `(method - M_full)^2`.
- **Scales (fixed from the full primary sample, once):** `sigma_M` = the between-team SD of `M_full` by the unbalanced one-way
  ANOVA on team-match means (probe `p29_measure_scale.anova`; method-of-moments variance component, `n0` formula; sampled team-
  match means from the thinned primary frames). If that variance component is <= 0, use the SD across the 13 team means (equal
  weight over team-matches). Probe preview: LH 3.04 m, W fallback 1.18 m, DP 1.09 m, AREA 23.5 m2.

## PRIMARY estimand and inference
- **Measure:** line height LH. **Estimand:** `Delta = RMSE(E) - RMSE(F)` on the pooled held-out (frame, mask) pairs of the
  primary sample (about 9,576 frames x 5 masks), in metres; also reported as `Delta / sigma_LH`. Negative = the visibility-aware
  estimator is closer to the full-view line height than the simple role/ball-zone fill-in. The orchestrator chose this demanding
  contrast over E minus V (now S1) because beating the visible-only shape is expected by construction; how wrong V is and how
  much F recovers are reported as S1, S7 and the descriptive table.
- **Inference:** match-clustered bootstrap: 2,000 draws, `numpy.random.default_rng(20261009)`, resample the 20 matches with
  replacement; for each draw pool the per-match sums of squared errors and counts of the drawn matches and recompute both
  RMSEs and their difference. Percentile 95% CI, bootstrap SE = SD of the 2,000 draws, **MDE = 2.8 x SE**. Also report the number
  of matches (of 20) where E's RMSE is lower. The scales `sigma_M` are held fixed across draws. Mask randomness is part of the data
  generation (fixed seed), not of the bootstrap.
- **Always reported with it (descriptive, "how wrong"), same draws, CI by the same bootstrap:** for LH, W, DP and AREA the bias
  (mean signed error) and RMSE of V, F, B and E, in metres (m2 for area) and as a multiple of `sigma_M`; and the same by number
  of hidden defenders (0, 1, 2, 3, 4, 5 or more). These are descriptive of the error; only the contrast above is the primary.

## What "detected" means
Detected (improvement): the primary's 95% bootstrap CI lies entirely below 0. Detected (worse): entirely above 0. Otherwise
**not detected**, with the MDE (the MDE bounds detectability; only CI bounds exclude). A detected improvement is called
**material** only if the CI upper bound is also below `-0.25 x sigma_LH` (about 0.76 m on the probe preview of 3.04 m);
(the 0.25 was proposed by the drafting agent and accepted by the orchestrator, fixed now so a tiny gap is not oversold). Evidence vocabulary elsewhere:
"unresolved" or "alignment-dependent" when the conclusion changes under a pre-registered control below.

## Secondaries (reported, not gating; Benjamini-Hochberg at q = 0.05 across S1 to S7)
Each is a pooled held-out RMSE difference (or the bias where stated) with the same bootstrap draws; p-value = two-sided
bootstrap p (2 x the smaller tail share of draws on either side of 0, floored at 1/2000).
- **S1** LH, `RMSE(E) - RMSE(V)`: does the learned estimator beat the visible-only shape?
- **S2** LH, `RMSE(E) - RMSE(B)`: do the visible players add anything beyond the ball?
- **S3** W, `RMSE(E) - RMSE(V)`.
- **S4** DP, `RMSE(E) - RMSE(V)`.
- **S5** AREA, `RMSE(E) - RMSE(V)`.
- **S6** LH, `RMSE(E) - RMSE(F)` on (frame, mask) pairs with 3 or more hidden defenders (post-mask stratum).
- **S7** LH, `RMSE(F) - RMSE(V)`: does the simple role/ball-zone fill-in beat the visible-only shape?
Not in the BH family (diagnostics, reported only):
- **T1 Transport check (selection of full-view frames).** Full-view frames come from wider camera views (p26) and compact
  shapes, so ball-matched donor polygons may hide fewer defenders than real frames do. For each depth third (own / middle):
  mean number hidden when the run's masks are applied to the full-view targets, minus the observed mean hidden over all thinned
  in-play defending frames in that third (p28 preview: -0.73 own third, +0.09 middle). Match-bootstrap CI. **Rule:** if the
  simulated mean is more than 0.5 defenders below the observed mean in a third, every error number for that third is labelled a
  **lower bound** on the error a real partial view causes; if it is more than 0.5 above, an upper bound.
- **D1 Vendor agreement (not accuracy):** on real thinned in-play defending frames in the primary region that are NOT full-view,
  the RMSD of LH between the vendor-listed positions (all 10 listed, extrapolated ones included) and each of V (detected players
  only), F and E (fitted on all 20 matches' masked training frames). This compares methods to the vendor's fill; there is no
  ground truth here.
- **D2 Heterogeneity:** primary, S1 and S7 by depth third (own / middle) and by hidden count; per-match deltas; drop-one-match range.
- **D3 Mask sensitivity:** primary re-run with mask seed 20261010; with matching radius 5 m; with donors restricted to frames
  that are not full-view (conditions on a real loss of view).
- **D4 Possession definition:** primary on frames where the tracking `possession.group` also names the same defending team (86.2%
  of full-view frames, p25).
- **D5 Leave-one-team-out:** test frames of one team, training on matches not involving that team (E, F, B refitted).
- **D6 Convergence of the inner CV:** the chosen `lambda` per fold.

## Reading for each outcome
- **Primary detected (improvement), S1 detected (improvement) and S2 detected:** the headline claim is earned for line height in
  the supported region: a visibility-aware estimator beats both the visible-only shape and a simple role/ball-zone fill-in, and
  the visible players carry information beyond the ball. Report `Delta` in metres and as a share of `sigma_LH`, the visible-only
  RMSE (the "how wrong" number), and say whether it is material.
- **Primary not detected, S7 detected (improvement):** the gain over the visible-only shape is available from a simple fill-in;
  no learned estimator is needed. The claim becomes "a visible-only line height is wrong by X m; a role/zone fill-in removes Y%
  of it", with E's CI against F as the bound. Report F as the recommended fix.
- **Primary not detected, S1 detected, S7 not detected:** only the learned estimator beats the visible-only shape, and not
  detectably the fill-in; report both contrasts with CIs and do not claim E is better than F.
- **S2 not detected:** the ball explains line height as well as the visible players do; the visible-only number's error is
  mostly the cost of ignoring the ball's position. Report that plainly whatever the primary says.
- **S1 and S7 both not detected:** neither fix beats the visible-only shape at the achieved precision; report V's descriptive
  error, the CIs and MDEs as the bound.
- **Primary detected (worse):** the learned estimator is worse than the fill-in; recommend F if S7 is detected, else V.
- **T1 lower-bound flag in either third:** do not state the error for that third as the typical real-world error; state it as a
  lower bound. **D3 changes the sign or the detection** (CI on the other side of 0): "alignment-dependent"; report as unresolved.
- **D1:** a large RMSD between E and the vendor fill says the vendor's fill and a model-free estimate disagree, not who is
  right; a small RMSD says they agree. Neither supports a claim about the vendor's accuracy.
- **S3 to S5:** reported with their own scales; a width or area result must not be read as a team-quality claim (width has no
  between-team variance, ICC 0.00).

## What can and cannot be claimed about SkillCorner's extrapolated positions
- The vendor lists all 10 defenders in every in-play defending frame (p31), so a "vendor shape" is always computable, with at
  least one extrapolated defender in about 78% of frames in the supported region. Extrapolated positions are tied to later
  detections (p07: re-detection jump 0.17 to 0.22 m regardless of gap length): they carry look-ahead and are unmeasured between
  anchors.
- The masks here remove players at one frame without access to the vendor's fill, which uses frames we cannot hide
  retroactively. **Cannot claim:** how accurate the vendor's extrapolated defenders are, or that E beats the vendor fill. **Can
  claim:** how wrong a shape is when it uses only players the camera sees at that moment (V), and how much an estimator that uses
  only the current visible players, their roles and the ball (F, E) can recover; plus the D1 agreement figures as description.

## Known threats
1. **Full-view frames are not a random sample** (ball-cell TV distance 0.226; larger camera polygons in the middle third;
   compact shapes where everyone fits in view). Applying ordinary donor polygons to them probably hides fewer defenders than real
   (own third: 1.30 simulated vs 2.03 observed, p28), so the error is plausibly understated. Handled by ball-matched masks, T1 and
   the lower-bound rule; not removable.
2. **The opponent third has essentially no ground truth** (569 thinned full-view frames, 3.3%), exactly where most defenders are
   hidden. The result applies to ball `a` < 2L/3 (72% of defending frames) only.
3. **Polygon masks are a proxy** for the vendor's detection; real misses inside the polygon (about 1.6%) and detections outside
   (about 3 to 5%) are ignored (D3 does not vary this).
4. **Line height is dominated by the ball's depth** (frame SD 11.6 m; own third mean 15.4 m, middle third 33.1 m) while the
   between-team SD is 3.0 m, so any ball-aware method has a big head start on RMSE and "share of the team SD" is a harsh scale.
   B and S2 are there for this reason. `sigma_LH` mixes ball-location differences into team means; the ICC(1) is 0.41.
5. **Phase possession vs tracking possession** agree in only 83.7% of frames, so "defending" is uncertain on a slice of frames
   (D4).
6. **20 matches, 13 teams (1 to 7 matches each):** match-clustered bootstrap CIs can be slightly narrow; 7 matches have fewer than
   300 thinned full-view frames (p25); team means for `sigma` are noisy (variance-component 3.04 vs raw 3.91 m).
7. **Dependence inside matches:** 1-per-second frames are highly autocorrelated (line height 0.79 at 10 s; p30 crude effective
   size about 200 to 360 against a 2,466-phase upper bound), and 5 masks per frame share a frame. The bootstrap resamples whole
   matches, which absorbs both, but the number of effective units is small.
8. **Role labels are static per match** while formations change within a match; repeated acronyms collapse in F; group labels
   (`position_group`) are the vendor's.
9. **Leave-match-out keeps the same teams in training** (D5 checks leave-team-out); a fill-in learned across teams is a league
   average, not a team-specific shape.
10. **Ball position** is extrapolated in 5.5% of defending frames (p26) and polygons are missing in 5.8% of donors.
11. **Vendor-flag circularity:** "detected" is the vendor's flag and the same tracking pipeline produces the polygon; the test
    measures sensitivity to that pipeline's coverage, not to reality (no video, no external ground truth).
12. **Mask persistence:** real visibility persists over seconds; independent per-frame masks do not. Frame-level error is
    unaffected; run-level conclusions are not drawn.

## Stop rules
- Anchor check fails (counts above): STOP and report.
- Any of the four shape measures cannot be computed on more than 1% of frames: STOP and report.
- Fewer than 20 candidate donors within 3 m for more than 1% of target frames (p27: 0.03%): STOP and report.
- If a fact this spec relies on is wrong, STOP and report. Do not redesign.

## Files
- `scripts/visible_shape.py` (writes all stdout to `reports/visible_shape_output.txt`; imports only the shared definitions above;
  numpy, pandas, matplotlib only)
- `reports/visible_shape.md` (Resolutions, sample chain, anchor check, primary with CI and MDE, descriptive error table,
  secondaries with BH, diagnostics, reading, caveats)
- At most 2 figures: `reports/visible_shape_fig1.png` (held-out line-height RMSE of V, F, B, E by number of hidden defenders,
  with `sigma_LH` marked) and `reports/visible_shape_fig2.png` (one illustrative test frame: full set, visible set under one
  mask, V line and E estimate; the frame is the first test frame in (match id, frame) order that is in the middle third, has
  ball `|b|` <= 11.3 and exactly 3 hidden defenders under its first mask, chosen by this rule now)
- Scratch: `~/.cache/football-visible_shape/` (set `TMPDIR=~/.cache/football-visible_shape/tmp`; never `/tmp`)
- Blind verification: `verify/visible_shape_blind.py`, `verify/visible_shape_blind_raw.txt`, `verify/visible_shape_blind_numbers.md`
  (the verifier reads this spec and `fresh_eyes/probes/common.py` only, not p25 to p31 or their outputs)
- Seeds: bootstrap `20261009`; masks `[20261009, match, frame, held-out match]`; sensitivity mask seed `20261010`.

## Result (verified), appended 2026-10-09
*Superseded in part (added 2026-12-05): the corrected Result at the end of this file re-reports every number under the 2026-11-18 orientation fix. The real-mix reading below ("below the material threshold", own third "not detectably better than either") no longer holds there.*
- Run: `94ea8e2` (`scripts/visible_shape.py`, `reports/visible_shape.md`, `reports/visible_shape_output.txt`, the two specified figures).
  Blind verification: `60dc13d` (numbers committed before opening the report), `6c44a55` (comparison), `3ea1b93` (skeptic checks).
  Match: 16 of 22 comparison rows; the sample chain, donor pool, all four sigmas, the primary, S1 to S7 with BH decisions, T1, D1, D4, D5
  and lambda per fold match. The 6 mismatches (hidden-count distribution and strata, D2 by hidden count and per-match range, D3a, D3b;
  largest gap 0.044 m) have one cause: **undisclosed deviation in the run**: its code seeded the leave-one-match-out masks with the held-out
  match's index (0 to 19), while the spec and the run's own Resolution R3 say the match id. Rerunning with the index reproduces every
  reported number to the printed digits; with the spec-literal id the primary is -1.669 [-1.829, -1.517], 20 of 20. Mask-draw noise only;
  no verdict changes. Seed and bootstrap construction were shared, so bootstrap agreement confirms the implementation.
- Stop-rule reading accepted: the run read "a measure cannot be computed on more than 1% of frames" against the spec's own fallbacks
  (0 non-finite outputs). Under a stricter reading W, DP and AREA would have tripped it (test masks with too few visible players for the
  measure: W and DP 1.06%, AREA 2.66%; LH 0.33%). LH, the primary measure, passes under either reading. **Spec flaw:** the stop rule and
  the fallbacks were not written to agree; W, DP and AREA results are reported with that caveat.
- Sample chain (anchor check exact): 630,971 / 630,970 / 101,522 / 10,145 / **9,576** primary-region full-view frames (20 matches, 40
  team-matches, 13 teams); 59,461 donor frames. sigma_LH 3.04 m.
- **Primary (line height, E minus F, held out by match): -1.670 m, 95% CI [-1.830, -1.514], SE 0.081, MDE 0.226 m, -0.55 sigma_LH;
  E better in 20 of 20 matches. Detected and material** (CI upper bound below -0.25 sigma = -0.76 m).
- Descriptive held-out line height (RMSE / bias, m): visible-only V 6.60 / +3.42; role/zone fill-in F 3.63 / +0.11; ball-only B 5.49 /
  +0.03; estimator E 1.96 / +0.01.
- Secondaries (BH, 7 tests, all rejected): S1 E-V -4.64 m; S2 E-B -3.53 m; S3 width E-V -4.26 m; S4 depth E-V -4.85 m; S5 area E-V
  -171.5 m2; S6 E-F with 3+ hidden -2.81 m; S7 F-V -2.96 m.
- Diagnostics: T1 own third simulated minus observed hidden -0.72 (**lower-bound flag: own-third errors are lower bounds**), middle third
  +0.08 (no flag). D1 RMSD to the vendor's filled shape on real partial-view frames (agreement, not accuracy): V 7.26, F 4.82, E 2.99 m.
  D2: primary about 0 in the own third (-0.02 [-0.12, +0.12]) and -2.27 m in the middle third; drop-one-match -1.70 to -1.62. D3 mask
  seed / 5 m radius / non-full-view donors: -1.64 / -1.66 / -1.80. D4 possession sources agree: -1.73. D5 leave-one-team-out: -1.69
  [-1.85, -1.53]. D6: lambda at the grid's smallest value for LH and DP in every fold (edge of the grid).
- Skeptic checks (post hoc, blind verifier):
  - Placebo: with the visible players' positions scrambled within ball cell, hidden count and 3 m ball-depth bins, E falls to 5.28 m,
    about the ball-only level (5.49): the gain comes from where the visible players actually are.
  - Team level (40 team-matches, mean over masked test frames vs true mean): RMSE V 3.34 m (bias +3.07, about one between-team SD), F
    0.78, B 1.62, E 0.42; correlation with truth V 0.982, F 0.990, E 0.996. Visible-only team averages are shifted by about one
    between-team SD but keep the ordering, which is largely ball depth (B r 0.944).
  - Realistic hidden-count mix (reweighted to the observed distribution by third): RMSE V 6.28, F 4.33, B 5.99, E 3.63; **E minus F
    -0.70 [-1.59, -0.21]**, detected but below the material threshold, about 58% smaller than the unweighted primary. Middle third E minus
    F -2.10 [-2.26, -1.91]; **own third E minus F +0.72 [-0.13, +1.33] and E minus V +0.28 [-1.08, +0.92]**: in the own third at the real
    hidden mix, E is not detectably better than either.
  - By hidden status: with at least one hidden, E minus F -2.04 [-2.21, -1.88]; with none hidden F is exact and E adds 0.48 m.
  - Drop-one-team range of the primary: -1.72 to -1.61.
- Reading for the paper:
  - Solid: a defensive line height computed from the defenders the camera shows is wrong by about 6.3 to 6.6 m per frame and sits about
    3.4 m too high (the deepest defenders are the ones that go missing). Averaged over a team-match it is still shifted by about one
    between-team SD (3 m). These are lower bounds in the own third (T1). A simple fill-in that puts each hidden defender at its role's
    average position for that ball zone removes most of the error (RMSE 3.6 m per frame, 0.8 m per team-match).
  - Pre-registered and detected, with a caveat: the visibility-aware estimator beats the fill-in by 1.7 m in held-out matches (20 of 20),
    and the placebo shows the gain comes from the visible players' positions. Under the real hidden-defender mix the gain is about 0.7 m
    and below the pre-set "material" bar; it lives in the middle third (about 2.1 m) and is absent in the own third, where the estimator is
    not better than the fill-in. Use the estimator only when a defender is hidden (with none hidden it adds 0.5 m); this rule is post hoc
    and untested as a held-out rule.
  - Not claimable: anything about the opponent third (no ground truth), or about the accuracy of SkillCorner's own extrapolated positions.
- Correction (2026-10-09, orchestrator): the match line above understates the mismatch sizes. "Largest gap 0.044 m" holds only for
  D3a/D3b. Under the index-versus-id mask tag, per-stratum RMSEs differ by up to 0.116 m (F at 3 hidden), D2 by hidden count by up to
  0.08 m, and the least-favourable per-match delta by 0.35 m (verify rows 10, 15). All are mask-draw dependent; the primary, S1 to S7 and
  every verdict are unchanged.

## Spec flaw (orientation across half-time), appended 2026-11-18, before any re-run
- **What was wrong.** The canonical frame takes `g` from the phase's `attacking_side`, and "in play" is any frame inside a
  `phases_of_play` row. In 14 of the 20 matches the last period-1 phase row runs past the end of period 1 into period-2 tracking
  frames (741 in-play defending frames, unthinned). After the teams switch ends those frames are mirrored: the defending
  goalkeeper stands at the far end and the defenders sit 45 to 56 m from "their own goal". Pre-check (commit `b70c35b`,
  `verify/visible_shape_phase_period_precheck.py` and `_raw.txt`): **16 of the 9,576 primary frames** (3 own third, 13 middle
  third; matches 1927964, 1953632, 1986691, 1996435, 1996436, 2006363), 60 of the 59,461 donor views, 66 of the 44,505 observed
  frames behind T1 and the real-mix weights, 50 of the 34,929 D1 frames. Wherever a goalkeeper is listed, a period mismatch and a
  goalkeeper disagreement coincide exactly; there is no goalkeeper disagreement anywhere else. The anchor counts passed because
  they do not depend on orientation; probe p25's goalkeeper cross-check (99.89%, not 100%) showed the problem and was not followed up.
- **How it was found.** By a post-results review of a sibling project (`game-lab/soccer-scouting/handoff/f4.md.review.md` in the
  GameVibe workspace, Findings item 2, 2026-11-18), after the Result above and after the README draft. Neither the run nor the
  blind rebuild could catch it: both implement this spec's own phase-based definition.
- **Fix rule (fixed now, before any re-run).** A frame is in play only if its phase row's `period` equals the tracking frame's
  `period`. Every other frame is excluded from every frame set: targets, donors, the observed frames of T1 and the real-mix
  weights, and D1. Nothing else changes, and no new definition is introduced. The anchor check keeps its registered expected counts
  and 0.5% tolerance (the fix removes at most 0.17% of any count). The run asserts that no frame in any set has a period
  mismatch, and that gate's test was committed failing first.
- **Sensitivity (not a replacement).** Orient those frames by the goalkeepers instead of dropping them: `g` = sign of the defending
  goalkeeper's listed x, else minus the sign of the attacking goalkeeper's; frames with neither goalkeeper listed are dropped.
- **Reporting.** The registered primary, every Result number and the post hoc checks are re-reported under the fix, with the
  original value beside each. The original run stays reproducible (`VISIBLE_SHAPE_ORIENTATION=phase`); the fix is the default.
  Numbers under the fix are labelled "corrected 2026-11-18": the analysis is the pre-registered one, but the correction came after
  the results were seen. If the fix changes the primary's verdict, that is reported as it stands; nothing else is adjusted.

## Result (corrected 2026-11-18), appended 2026-12-05
Under the fix rule above (frames whose phase period differs from the tracking period are dropped from every frame set). Run `d2a49a6`
(`reports/visible_shape_output.txt`; the original is reproduced by `VISIBLE_SHAPE_ORIENTATION=phase` into
`reports/visible_shape_output_orient-phase.txt`). The analysis is the pre-registered one; the correction came after the results were
seen. Original -> corrected:
- Sample chain: 630,971 / 630,970 / 101,522 / 10,145 / 9,576 -> **630,230 / 630,229 / 101,367 / 10,129 / 9,560**; donors 59,461 ->
  59,401; anchor check PASS (largest deviation 0.17%). sigma_LH 3.04 -> 3.03 m (3.0312); material bar -0.758 m.
- **Primary (E minus F): -1.670 [-1.830, -1.514] -> -1.765 [-1.923, -1.584], SE 0.087, MDE 0.245 m; E better in 20 of 20 matches.
  Detected and material; verdict unchanged.**
- Descriptive held-out line height (RMSE / bias, m): V 6.60 / +3.42 -> 6.58 / +3.43; F 3.63 / +0.11 -> 3.52 / +0.12; B 5.49 / +0.03 ->
  5.40 / +0.03; E 1.96 / +0.01 -> 1.76 / +0.01.
- Secondaries all still rejected by BH: S1 -4.64 -> -4.82; S2 -3.53 -> -3.64; S3 -4.26 -> -4.24; S4 -4.85 -> -4.83; S5 -171.5 -> -171.2;
  S6 -2.81 -> -2.99; S7 -2.96 -> -3.05.
- Diagnostics: T1 own third simulated 1.31 / observed 2.04 -> 1.31 / 2.03 (lower-bound flag stays). D1 RMSD V / F / E 7.26 / 4.82 / 2.99
  -> 7.25 / 4.77 / 3.09 m. D2 own third -0.02 [-0.12, +0.12] -> -0.01 [-0.12, +0.11] (MDE 0.17 m), middle third -2.27 -> -2.34.
  D3 -1.64 / -1.66 / -1.80 -> -1.73 / -1.77 / -1.89. D4 -1.73 -> -1.84. D5 -1.69 -> -1.76 [-1.92, -1.58].
- Blind rebuild under the same rule (`verify/visible_shape_blind_raw_orient-exclude.txt`): same sample chain and sigmas; primary -1.758
  [-1.923, -1.574] with its spec-literal mask tag; with the run's index tag it reproduces the primary and every RMSE and bias above to
  the printed digits (`verify/visible_shape_blind_tagcheck_raw_orient-exclude.txt`).
- Skeptic checks (post hoc, corrected; `verify/visible_shape_blind_skeptic_raw_orient-exclude.txt`):
  - Placebo (scrambled visible positions within 3 m ball-depth bins): E 5.28 -> 5.11 m, ball-only 5.49 -> 5.40.
  - Team level (40 team-matches): RMSE V / F / B / E 3.34 / 0.78 / 1.62 / 0.42 -> 3.36 / 0.74 / 1.59 / 0.40; visible-only bias
    +3.07 -> +3.09 m (1.02 sigma); correlation with truth V 0.982 (unchanged).
  - Realistic hidden-count mix: RMSE V / F / B / E 6.28 / 4.33 / 5.99 / 3.63 -> 5.70 / 3.42 / 5.44 / 1.86. **E minus F -0.70
    [-1.59, -0.21] -> -1.56 [-1.76, -1.30]: now beyond the material bar**, about 12% smaller than the unweighted primary. Middle third
    E minus F -2.10 -> -2.23 [-2.37, -2.08]. Own third E minus F +0.72 [-0.13, +1.33] -> +0.07 [-0.21, +0.40] (MDE 0.43 m, not
    detected); own third E minus V +0.28 [-1.08, +0.92] -> **-0.77 [-1.13, -0.42] (detected)**.
  - By hidden status: with none hidden E adds 0.48 -> 0.46 m.
- Why the real mix moved (tested by the independent review, `verify/orientation_fix_review.md` section 3): the 80 (frame, mask) pairs
  from the 16 mis-oriented frames were 0.17% of pairs but carried 76% of the estimator's weighted squared error at the real mix;
  deleting only those pairs from the original run gives E minus F -1.60. The original -0.70 also depended on the mask draws: with the
  run's own index-tag masks it was -0.49 [-1.58, +0.04], not detected.
- Sensitivity (post hoc; goalkeeper orientation, `reports/visible_shape_output_orient-goalkeeper.txt`, 9,573 frames): primary -1.762
  [-1.918, -1.582], 20 of 20; real mix E minus F -1.561 [-1.749, -1.310]. Same readings as the fix.
- Reading for the paper, corrected: visible-only is about 6.6 m wrong per frame (5.7 m at the real mix) and about 3.4 m too high; the
  fill-in cuts frame error by 46% (40% at the real mix, post hoc) and removes almost all of the bias; the estimator beats the fill-in
  by 1.77 m (1.56 m at the real mix, post hoc, still material); the gain is in the middle third, and in the own third it is not detectably
  better than the fill-in. Use the estimator only when a defender is hidden (post hoc, untested as a held-out rule).
- Wording note on the spec flaw above: "the defenders sit 45 to 56 m from their own goal" is the line height of those frames; the
  deepest single defender is 35 to 53 m away.
