# Fresh-eyes review: PySport x SkillCorner Analytics Cup 2.0, football stream

Reviewer: Claude subagent, 2026-10-09. Every number below comes from a script in `fresh_eyes/probes/` (output beside it as `pNN_out.txt`) or from the rules snapshots in `fresh_eyes/rules/`. Probes are feasibility checks only; no outcome analysis was run. Where I give a prior effect size it is labelled PRIOR and is a guess, not a result.

## 0. Disclosures (blindness)

- My context already contained memory-index lines about a prior SkillCorner cup entry (a "SkillCorner Analytics Cup" project line and a "cup state 2026-09-15" line describing an accepted football entry). I did not open any such file and did not use those lines.
- I read `pyproject.toml` as allowed. Its `description` field names the draft's subject (corridor clearance and nearest-defender pressure for line-break passing options). I did not open any other draft file. I cannot claim the passing-option area is free of influence from that line; none of my three candidates is that topic, and I flag it in section 6 as a crowded-ground risk.
- I listed (names only) the top-level repo directories and read `.gitignore` and the LICENSE header. I did not open README/STATUS/BRIEFING/docs/figures/outputs/src/scripts/tests/notebooks of the draft.
- I read `data/raw/source/` (the competition's own SkillCorner/opendata repo: README, LICENSE, aggregates, match files, bodypose README). I grepped its notebooks only for URLs. Those are competition-provided, not the draft.

## 1. The competition (STEP 1)

Authoritative page (given by the coordinator and confirmed): https://pysport.org/analytics-cup/editions/analytics-cup2. It is a client-rendered page, so curl/WebFetch return an empty shell; the text was extracted from the site's own JS bundle (slug `analytics-cup2`). The submission page https://pretalx.pysport.org/analytics-cup-2/cfp (reached from submissions.analytics-cup.org) was fetched as plain HTML. Snapshots with URL and date are in `fresh_eyes/rules/`:
`analytics_cup_2.0_rules_2026-10-09.txt`, `submission_page_pretalx_2026-10-09.txt`, `data_licence_MIT.txt`, `skillcorner_overview_2026-10-09.txt`, plus 1.0 context (`analytics_cup_1.0_context_2026-10-09.txt`, `analytics_cup_1.0_submissions_list_2026-10-09.csv`).

What is judged: five criteria, 20% each. Relevance (meaningful sporting question or real-world problem), Methodology (technically sound, transparent, appropriate), Originality, Communication (clear, effective evidence or visualisation), Open-source potential (can others reproduce, reuse, build on it; ideally package or PR-able). There are no fixed tracks. The suggested football theme is "Defensive Positioning" (team shape, spacing, pressure, compactness, marking, defensive decision-making); the FAQ says it is not mandatory.

Hard limits:
- Deliverables: a public YouTube video of at most one minute, presented and voiced by the entrant; a public GitHub repo with all code and a `LICENSE.md` under an open-source licence, working out of the box; a `README.md` of at most 1,000 words with at most two figures or tables in total, including instructions to reproduce in a clean environment.
- Reproducible without proprietary software. Substantial new work made for the Cup. Up to two people per entry. One region only (Europe/Paris 17 Feb 2027, or USA/Boston 24 Feb 2027); finalists must present in person (remote not accepted). Football and basketball are separate entries in the same region.
- Dates: submissions due 18 Dec 2026 (rules page); the pretalx page says submissions close 2026-12-19 00:01 UTC, which is the same moment. Finalists announced 8 Jan 2027.
- Money: six finalists per region get EUR/USD 500 each; winner gets a 1,500 grant released on delivering an agreed open-source package or PR.

Disqualifiers (explicit): rule or conduct violation; plagiarised or non-original work; false registration information; manipulating review; late submission; work that does not execute out of the box; **using additional data (video, or extra SkillCorner tracking/matches obtained outside the competition)**. Finalists may later get extra A-League data under an EULA between 8 Jan and the final.

Licence and data use: the data repo is MIT ("Copyright (c) 2020 SkillCorner"). The rules also say SkillCorner retains rights to the provided datasets and may use submissions promotionally; the repo must contain code "except for the data" (do not commit data). The pretalx page says both datasets will be released as open data after the competition.

Disagreements between the official page and `data/raw/source/` (official wins):
1. Source README: "10 matches". Official 2.0 page: "20 games of XY tracking including 10 new games; Dynamic Events for those 10 games". Measured locally: 20 tracking files, **and** dynamic events and phases-of-play files for all 20 (94,361 event rows; p09, p10, p01). The official sentence understates what ships. Both are SkillCorner's own files, so I read them as inside "the dataset provided"; worth one Discord line to confirm for the 10 older matches' events.
2. Source README says speed/acceleration "should" be smoothed. Measured: the tracks are already heavily smoothed (section 2).
3. Source README says event x/y "are not scaled to standard pitch size". Measured: event x/y equal tracking x/y exactly after flipping by `attacking_side` (slope 1.000, residual 0.0; p17), so no rescale is needed; the thing that matters is the direction flip.
4. Body pose: official page lists two full matches; locally only a 309-frame (12.3 s) sample exists (full files are 3.3 GB each on Hugging Face; the repo `data/raw/bodypose/` is empty).
5. Source tracking files are Git-LFS pointers (133 bytes; `.gitattributes` filters `*.jsonl`); the real ones sit in `data/raw/tracking/`. A "clean environment" run must handle LFS or the entry fails the "works out of the box" rule.

## 2. The data, measured (STEP 2)

Files: 20 matches, A-League 2024/25, dates 2024-11-23 to 2025-05-17, 13 teams (matches per team 1 to 7), 66 goals in total (p10, p22). Per match: `_match.json` (lineups, minutes, pitch 104-106 x 68 m), `_tracking_extrapolated.jsonl` (57.6k-72.1k lines, one per frame; ~58.5k-60k frames inside periods), `_dynamic_events.csv` (322 columns), `_phases_of_play.csv`. Season aggregates: physical 406 rows (65 cols), off-ball runs 407 (130), passing 407 (48); 232-247 of those player ids are in the tracked matches (p11).

Tracking mechanics:
- 10 fps, contiguous frame index; metres, origin at pitch centre, absolute frame (teams swap ends at half time). Coordinates have 2 decimals. Ball has x, y, z.
- IDs: tracking `player_id` = `match.json` player `id` = events `player_id` for all 20 matches (p03). 271 distinct players with minutes; 29-32 tracked per match. The "97% identity accuracy" claim cannot be tested here: wrong-ID swaps would not create speed spikes (only 0.002% of detected steps exceed 12 m/s; p06).
- Each frame lists ~16 of the 22 on-pitch players (p02). A listed player is either detected (`is_detected` 1) or extrapolated (0); unlisted players are simply absent.

Occlusion and dropout (p04, p05, p08, p18), all on players while on the pitch:
- Pooled over the whole match: 74.3% of on-pitch player-frames are listed, **42.2% detected**. Per match detected share 34.5% to 49.7%.
- Restricted to in-play frames (phases-of-play intervals, 55% of frames): 98.3% listed, **63.0% detected**; mean 13.9 of 22 players detected simultaneously. Out of play: 46.7% listed, 18.2% detected.
- By role, in play, detected share: midfield 79.1%, wide attackers 72.1%, centre-forwards 66.6%, full backs 63.7%, centre backs 54.7%, **goalkeepers 17.7%** (position group `Other`, which is exactly the two goalkeepers per match among tracked players).
- It is the camera, not the player: the visible-area polygon (`image_corners_projection`) is present in 94.3% of in-play frames, covers a median 2,641 m2 = 37% of the pitch, and its centre tracks ball x at r = 0.94. P(detected | inside polygon) = 0.984; P(detected | outside) = 0.038. P(detected) by distance to the ball: 0-5 m 0.98, 10-15 m 0.94, 20-30 m 0.66, 30-40 m 0.42, 40-60 m 0.22, over 60 m 0.01.
- Team shape specifically: for the defending side (in play, possession known) the mean number of outfield players detected is 6.9 of ~10; 46.8% of frames have at least 8; **only 15.8% have all of them**. The deepest listed defender is detected in 48.2% (approximate: uses the listed goalkeeper to find own-goal direction).
- Stretch lengths on the pitch: detected runs median 7.6 s; listed-but-extrapolated runs median 3.5 s, p90 14.8 s, p99 45.9 s; fully unlisted runs median 16.3 s, p99 129 s.
- Ball: in play, xy present 98.3%, detected 92.9%; out of play 46.7% and 21.2%.

Smoothing and extrapolation (p06 uses 10 of the 20 matches, p07 the other 10; p08's camera numbers use 10 matches; everything else uses all 20):
- Detected-to-detected steps: median 2.0 m/s, p99.9 8.2 m/s; 3-frame acceleration p1/p99 = -3.9/+3.5 m/s2, |a| > 10 in 0.02%; over 0.5 s the path is 1.001 times the displacement. This is already low-pass filtered: high accelerations and short sprint peaks are damped before you see them. (Applying more smoothing, as the README suggests, would mostly flatten the remaining signal.)
- Extrapolated stretches are not forward predictions. Position at the moment of re-detection jumps by a median 0.17-0.22 m for gaps from 1 s to over 30 s, i.e. one ordinary step; the implied net speed across the gap falls from 2.9 m/s (gaps of 1 s) to 0.5 m/s (gaps over 30 s) while within-gap speed stays near 2 m/s. These tracks are tied to later observations (interpolated or model-filled), so they carry look-ahead and are unmeasured between anchors.

Events and phases (p09, p10, p12, p14, p17, p21):
- 94,361 event rows: passing_option 48,308; player_possession 18,710; on_ball_engagement 17,445; off_ball_run 9,898. Events per player-match (median): possessions 28, engagements 27, runs 16, passing options 80. 8,834 phases.
- No shot, tackle, foul, interception or goalkeeper-action event types. Shots appear only as a possession `end_type` (526 shots, 1,475 possession losses, 222 fouls suffered).
- The `lead_to_shot` / `lead_to_goal` flags are phase-chain flags, not event counts: 1,425 possessions flagged for shot vs 526 shot endings; 181 flagged for goal vs 66 actual goals (match.json).
- Engagement outcome flags are rare: `stop_possession_danger` 226 of 17,445 (1.3%), `beaten_by_possession` 159 (0.9%), `beaten_by_movement` 187, `reduce_possession_danger` 589, `force_backward` 1,021.
- Many columns are SkillCorner model outputs on the same tracking (EPV, xthreat, xpass_completion, xshot, xloss, pressure and space labels, line-break and line-height fields). 7,398 of 48,308 passing_option rows and 276 possessions are flagged `fully_extrapolated`.
- Event x/y are in an attacking-direction frame; tracking is absolute. After flipping both axes by `attacking_side` they agree (slope 1.000 on all 20 matches; at most 1.8% of events differ by more than 2 m).
- Game state at possession events: drawing 7,787, losing 5,650, winning 5,273; only 22 of 40 team-matches have at least 20 possessions while winning, 22 while losing, and **6 have both**.

Body pose (p19): the committed sample has 309 frames at 25 fps; 50.1% of player entries carry 29 joints; the stated p90 joint error has median 11.3 cm (p90 18.9). The README's "about a third of player-frames across a full match" is not verifiable locally.

Repeatability (p13, p15, p16). Split-half Pearson r, with Spearman-Brown (SB) in the probe outputs:

| measure | split | n | r | read |
|---|---|---|---|---|
| mean pressure faced on possessions | odd/even events | 98 players | 0.96 | position-driven |
| same, role-demeaned, odd/even | | 98 | 0.86 | still within one match context |
| same, across matches, role-demeaned | disjoint matches | 91 | 0.44 | genuine but modest player signal |
| engagements per on-pitch minute, raw / role-demeaned | across matches | 114 | 0.81 / 0.25 | mostly role |
| stop_possession_danger share, odd/even | | 150 | 0.34 | |
| stop_possession_danger share, across matches, raw / role-demeaned | | 76 | 0.35 / 0.09 | not a stable player trait |
| beaten_by_possession rate, odd/even | | 150 | 0.09 | noise |
| team opponent-possession defensive-line height, period 1 vs 2 | | 40 team-matches | 0.69 | |
| same, between-team ICC(1), 12 teams | | 39 team-matches | 0.46 | between-team SD 3.0 vs within-team SD 2.8 |
| tracking in-play metres per minute, across matches | | 122 | 0.95 (0.92 detected-only) | mostly role |

Validity cross-check: per-player tracking in-play metres per minute vs SkillCorner's season `total_metersperminute_full_all` for 201 outfield players: r = 0.77 (listed frames), 0.71 (detected-only); within position group 0.46-0.83. Absolute levels differ (147 vs 116 m/min) because the tracking figure is in-play only. Steps at or above 7 m/s: 69,097 in detected-detected steps vs 8,708 in extrapolated steps.

## 3. Review (STEP 3)

### 3.1 Measurement resolution

Can resolve: the ball and the players near it, at 10 fps, with smooth tracks (position noise small relative to a metre; speeds to about 8 m/s; accelerations strongly damped). Ball-near geometry (nearest 3-5 players, within about 20 m) is observed in 86-98% of frames. Event labels (pressure, space, line breaks) are given for every possession.
Cannot resolve: the whole team at once (all defenders visible in 15.8% of frames), goalkeepers (17.7%), far-side players, anything faster than ~1 s (smoothing), peak accelerations and brief sprints, true off-camera positions (filled tracks look plausible but are anchored to later detections), body orientation outside two matches, and any identity error.

### 3.2 Sample size and detectable effects (p20; alpha 0.05 two-sided, power 0.80)

- Matches 20; team-matches 40; teams 13 (1-7 matches each); players 271 with minutes, 170 with 2 or more matches, 101 with 3 or more, 27 with 300 or more minutes.
- Smallest detectable correlation: 13 teams r = 0.71; 20 matches 0.59; 40 team-matches 0.43; 98 players (60+ possessions) 0.28; 150 players (40+ engagements) 0.23; 271 players 0.17; 27 high-minute players 0.52.
- Two-group standardised difference: 20 vs 20 team-matches d = 0.89; 6 vs 6 teams 1.62; 50 vs 50 players 0.56; 100 vs 100 0.40. Paired within-team: 40 team-matches d_z = 0.44; 22 team-matches 0.60; the 6 with both winning and losing states 1.14.
- Event level (optimistic: ignores clustering inside 20 matches and 271 players): a per-SD odds ratio of about 1.16-1.20 at 1,475 independent events and 1.04-1.05 at 18,710; shot-ending possessions can resolve a 0.7 percentage-point rate difference between two halves of the possession set; goals (66) cannot be modelled at all.
- Per-player engagement outcomes: with 80 engagements and a 1.3% base rate, two players differ detectably only if the rate gap is about 6 percentage points.

### 3.3 Missing context

No shots or xG with locations (only `end_type = shot`, plus SkillCorner's model outputs); no tackles, interceptions, fouls, clearances by defenders, or keeper actions; no formations or instructions (only position labels); no opponent quality beyond 13 teams; no referee or coach (both empty in match.json); no video; one season, one league; no injury, fitness or schedule; no tracking of the 6 hidden players per frame; no ball spin; no season-long team tables inside the allowed data; aggregates are season totals per player, not per match.

### 3.4 Answerable vs never answerable

Answerable with care:
- How good broadcast-tracking-derived team shape is, and how to correct it (the ground-truth subset exists: 15.8% of defending frames).
- Local, ball-near defensive geometry and its association with possession-level outcomes, with leave-match-out validation.
- Team-level descriptive stability of block depth/line height (13 teams, weak precision).
- Position-adjusted player descriptors with real cross-match reliability (pressure faced 0.44 role-adjusted).
- Defender body orientation in the two body-pose matches, as a case study (about 50% of entries carry joints in the one sample inspected).

Never answerable here, at any modelling skill:
- Causal effect of defensive positioning on goals conceded: 66 goals, no counterfactual, strong selection by game state and opponent.
- Defender or goalkeeper skill rankings: the outcome flags are 0.9-1.3% events with role-adjusted reliability about 0.09, and goalkeepers are visible 17.7% of the time.
- Season-ahead or match-outcome prediction: 13 teams, at most 7 matches each, one season.
- Anything that needs all 22 players at once from raw detections without imputation (offside lines, full-team compactness, pitch control with full coverage).
- Player-trajectory claims for any specific stretch of 5 s or more without checking the detected flag.
- Comparisons against other leagues or external benchmarks (external data is disqualifying).

### 3.5 Top three candidate questions

All priors below are PRIORS (my guesses, not results).

**Q1. How wrong is a broadcast-tracking defensive-shape metric, and can a visibility-aware estimator fix it?**
- Measure and outcome: take in-play frames where every outfield defender is detected (about 97k of 613k defending-side frames; p18) and compute line height, width, depth and compactness area from the full set. Re-compute each from the subset a real camera would show (sample real visibility masks from other frames with similar ball position). Outcome: estimator bias and RMSE vs the full-view value, then an estimator that conditions on visible players and the ball. Report in metres and as a share of the between-team SD (about 3.0 m for line height in the event data).
- PRIOR: partial-view line-height RMSE of several metres (3-6 m) and a downward bias in width/compactness of one or more between-team SDs when 3 of 10 defenders are hidden. Detectable: yes; the frame count is large and the target is a measurement error, not a behavioural effect; use leave-match-out folds, effective n is about 8,800 phases.
- Main confound: frames with all defenders visible are not a random sample (ball central, wide shot). Check that masks transport across ball-location bins and report the bins where it does not.
- Why judges care: it speaks to every user of broadcast tracking, directly serves the "defensive positioning" theme, scores on Methodology and Open-source potential (a reusable `visible-shape` function, packageable), and few entries will question their own inputs.

**Q2. Ball-near defensive response after a turnover: which local geometry in the first seconds predicts regaining the ball or limiting the next phase?**
- Measure and outcome: for each possession loss (1,475) and counter-press/recovery-press engagement (1,627 + 4,084; pick one definition and freeze it), take only players within 20 m of the ball (86-98% detected; 98% within 10 m): nearest-3 distances, closing speeds over the first 1-3 s, goal-side count, ball-carrier's pass-lane coverage. Outcome: regain of possession within a fixed window, secondarily whether the opponent's next phase is `chaotic`/`direct` vs `create`/`finish`. Not SkillCorner's pressure labels (they are derived from the same tracking).
- PRIOR: per-SD odds ratio about 1.3 for the closing-speed/nearest-defender feature; role- and location-adjusted. Detectable: marginally to yes; independent-event MDE is OR about 1.16-1.20 at 1,475 events, so with clustering inside 20 matches an OR of 1.3 is near the floor; say so and use match-clustered intervals.
- Main confound: turnover location and who the opponent is (the same camera that follows the ball also sets the visibility), plus game state.
- Why judges care: coach-usable, on theme, and it demonstrates the measurement boundary (use what the camera sees). Risk: pressing is a crowded area (7 of 50 Cup 1.0 titles are pressure/defence), so the differentiator must be rigour and the honest ceiling.

**Q3. Is a team's block depth a stable identity or a response to context?**
- Measure and outcome: opponent-possession `last_defensive_line_height_start` per possession; variance decomposition (team, opponent, match, ball zone, game state) in a mixed model; the team-identity share and the game-state shift in metres.
- PRIOR: team identity explains 25-45% (observed ICC 0.46 on 12 teams, wide uncertainty) and being ahead shifts the line deeper by about 1-2 m. Detectable: the team share, only coarsely (13 teams); the game-state shift only weakly (40 team-matches give d_z about 0.44; only 6 team-matches have both states, d_z about 1.14). Report intervals and treat the game-state part as exploratory.
- Main confound: game state is confounded with team strength and opponent (strong teams lead more); 13 teams, one season.
- Why judges care: relevance (the stated theme), a clear picture. It is the safest and the least powered of the three; use it as the descriptive spine or the closing section of Q1, not the headline.

### 3.6 Framing: what judges see in many entries, and what stands out

Cup 1.0 had 50 public submissions (p22): 40 used raw tracking, 34 dynamic events, 15 phases of play; titles on off-ball runs 10, pressure/defence 7, platforms/dashboards/profiling 6, pitch control/space 5, xThreat 4, physical demands 4, passing 2. The winner (positional optimisation) used tracking only and became a package. Judges will see many new indices ("X Rating", "pressure metric", pitch-control variants), many dashboards, and many models fit on 20 matches. What stands out: (a) a stated, quantified limit of the data (visibility, 15.8% full-shape frames, extrapolation look-ahead) and a method that respects it; (b) a result with leave-match-out validation and honest intervals; (c) a small, packageable function with a test that fails on bad input; (d) a one-minute video that shows one picture of the failure and the fix. The 1,000-word / two-exhibit limit rewards a single clean finding over a catalogue. The passing-option and line-break area is a SkillCorner showcase (their tutorials include cutback detection); I could not assess it independently (see section 0), so treat it as crowded.

### 3.7 Traps

1. Camera coverage read as behaviour. A detected-only statistic is a ball-proximity statistic: midfielders 79% visible vs centre backs 55% vs goalkeepers 18%; "hardly moves" or "stays deep" may be "off screen".
2. Extrapolated positions treated as measured. They connect to later detections, so predicting forward in time from them leaks the future, and speed/sprint counts from them are not observations.
3. Coordinate frames. Tracking is absolute (teams switch ends); events are attacking-direction. Mixing them flips the sign of every x-based stat; resolve the sign per period and test against an independent ground truth.
4. Role/position confounding. Raw reliability looks superb (0.81-0.96) and mostly reflects position; role-adjusted it is 0.09-0.44. Report role-adjusted numbers.
5. Chain flags as independent events. `lead_to_shot`/`lead_to_goal` mark whole chains (181 flagged for goal vs 66 goals); rows inside a phase share an outcome. Cluster by phase and match.
6. In-sample fit presented as prediction. 20 matches and 13 teams: use leave-match-out (and leave-team-out for team claims); report against the best naive baseline (location, role, game state), not raw R2 or AUC.
7. Circularity with SkillCorner's own models. EPV, xthreat, xshot, pressure and line-break labels are computed from the same tracking; regressing them on tracking features recovers their model, not football.
8. Game state and team strength are tangled (6 of 40 team-matches have both winning and losing samples).
9. Rule traps: any external data (video, other leagues, public tables) is immediate disqualification; do not commit data; README at most 1,000 words and at most two exhibits in total; video at most one minute and voiced by the entrant; the repo must run from a clean clone including the LFS-pointer problem; late (after 18 Dec 2026) is disqualifying; in-person attendance is required to present.
