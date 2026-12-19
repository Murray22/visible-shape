# VISIBLE_SHAPE README claims check (blind, Part 1)

Checked: `candidates/visible_shape/README.md` (999 words by `wc -w`; draft file, 74 lines). Method: every number and factual statement
traced by me to committed sources, without opening `candidates/visible_shape/CLAIMS.md` and without reading any commit message that touches
`candidates/`. Sources: `VISIBLE_SHAPE_SCOPE.md` (Result section lines 306-358, spec lines 1-305), `reports/visible_shape.md`,
`reports/visible_shape_output.txt` ("OUT"), `verify/visible_shape_blind_numbers.md` ("BN"), `verify/visible_shape_blind_*_raw.txt`,
`fresh_eyes/review.md`, `fresh_eyes/probes/*`, `explorer/README.md`, `scripts/*.py`. House rules: `~/projects/ANALYTICS_CUP_ORCHESTRATOR_PLAN.md`.

Disclosure of what entered my context from the writer: only the README itself (the object of the check). I did not see CLAIMS.md. I read
`git show --stat` subjects for two non-candidates commits (`b3b6e61`, `5724e91`: packaging and refactor of `scripts/visible_shape.py`). A third
`git show --stat` I ran (`18abd3a`) printed only the file list, which includes `candidates/visible_shape/README.md`, but no subject (I
suppressed it). No claim values from the writer's map reached me.

One read-only post hoc probe of mine, because a README sentence had no source: `verify/visible_shape_readme_probe_teambias.py`
(output `verify/visible_shape_readme_probe_teambias_raw.txt`; cached spec-literal LOMO results of the blind rebuild, no data written).

Status key: MATCH; ROUNDING (how); MISMATCH; UNSOURCED; POST-HOC-NOT-LABELLED; OVERSTATED. README line numbers are the draft's.

## A. Claim table

| # | README text (line) | Value | Source (file:line) | Status |
|---|---|---|---|---|
| 1 | "wrong by about 6.3 to 6.6 m per frame" (3) | 6.595 pre-registered descriptive; 6.28 real-mix | OUT:32; `verify/visible_shape_blind_skeptic_raw.txt`:35, BN:280 | ROUNDING (6.595 to 6.6). The 6.3 end is the post hoc real-mix number and the lead paragraph does not label it: POST-HOC-NOT-LABELLED |
| 2 | "sits about 3.4 m too high" (3) | +3.416 | OUT:32 | ROUNDING (+3.416 to 3.4). Unweighted masks only; own-third part is a lower bound (T1), not said in the lead |
| 3 | "because the deepest defenders are the ones the camera misses" (3) | V bias +0.67 / +1.89 / +4.25 / +7.40 / +12.82 m at 1/2/3/4/5+ hidden | OUT:50-55; SCOPE:347-348; hidden-row shares by group SCOPE:51-55 | MATCH (mechanism is read off the mask-simulated bias growth with hidden count and p28's hidden-row shares, not tested separately) |
| 4 | "A simple fill-in ... removes most of that error" (3) | F 3.63 vs V 6.60 frame RMSE (-45%); bias 3.42 to 0.11 (-97%); team-match RMSE 3.34 to 0.78 (-77%) | OUT:32-33; skeptic_raw:24-25; SCOPE:347-348 uses the same words | OVERSTATED for frame RMSE (it falls 45%; MSE 70%). True for bias and for team-match error |
| 5 | "A learned estimator beats the fill-in in held-out matches, by a modest and uneven margin" (3) | E-F -1.67 (20/20), own third -0.02, middle -2.27 | OUT:26-28, 104-105 | MATCH. "Modest" is the writer's downgrade from the pre-registered "material" (SCOPE:321-322); consistent with the real-mix result (BN:280) |
| 6 | "63.0% of on-pitch player-frames are detected, centre backs 54.7%" (7) | 0.630, 0.547 (in play) | `fresh_eyes/review.md`:47-48; `probes/p05_out.txt`:26,28; SCOPE:24 | MATCH |
| 7 | "All ten outfield defenders are detected together in 15.8% of defending frames" (7) | 0.158 (613,179 frames, poss_group definition) | review.md:50; `p18_out.txt`:4; `p25_out.txt`:25 | MISMATCH (minor, internal): the same README (line 11) gives 101,522 of 630,970 = 16.09% under the phases definition (`p25_out.txt`:26). Two figures, two definitions, no note |
| 8 | "every frame lists all ten defenders" (7) | 1.000 in own / middle / opponent third | `p31_out.txt`:22-25; SCOPE:76-77 | MATCH (in-play defending frames) |
| 9 | "hidden ones get extrapolated positions anchored to later detections" (7) | re-detection jump 0.17-0.22 m for gaps 1 s to >30 s | review.md:56; `p07_out.txt` | MATCH |
| 10 | "they carry look-ahead" (7) | | review.md:56, 151; SCOPE:249-251 | MATCH |
| 11 | "Careful users drop those rows" (7) | | none in repo | UNSOURCED (a claim about what other users do) |
| 12 | "other broadcast tracking ships no fill at all" (7) | | none in repo (grep of `fresh_eyes/rules/`, data docs, review.md) | UNSOURCED (claim about other vendors' products) |
| 13 | "its error is hard to measure without ground truth for hidden ones" (7) | | SCOPE:11-14 | MATCH |
| 14 | "Whether SkillCorner's own fill is accurate cannot be tested with this data" (7) | | SCOPE:247-255 | MATCH |
| 15 | "on real partial-view frames the estimator ... agrees with it to 2.99 m RMSD, against 7.26 m for visible-only. That is agreement, not accuracy" (7) | E 2.994, V 7.255 (n 34,929) | OUT:191-192; report:82; BN:197-199 | ROUNDING (7.255 to 7.26, 2.994 to 2.99). Wording matches SCOPE:242-243. Not labelled "line height" in the sentence |
| 16 | "20 A-League 2024/25 matches, 13 teams" (11) | 20, 13 | review.md:38; OUT:10 | MATCH |
| 17 | "Of 630,970 in-play defending frames ... 101,522 ... full view ... 9,576 frames remain" (11) | 630,970 / 101,522 / 10,145 / 9,576 | OUT:4-8; BN:224 (blind rebuild exact) | MATCH |
| 18 | "Thinned to one per second, with the ball in the defending team's own or middle third" (11) | `frame % 10 == 0`, ball a < 2L/3 | SCOPE:111-117; OUT:7-8 | MATCH |
| 19 | "five camera views from other matches with the ball within 3 m" (13) | K = 5, radius 3.0 m; 20 nearest if fewer | SCOPE:122-129; report:8 | MATCH. Omits the 20-nearest fallback (3 frames, OUT:19); immaterial |
| 20 | "2.1 are hidden on average" (13) | 2.099 | OUT:171; BN:80 (2.102) | ROUNDING (2.099 to 2.1) |
| 21 | "mean distance from the own goal line of the four deepest outfield defenders" (13) | | SCOPE:140-141 | MATCH |
| 22 | Methods: visible-only, fill-in, ball-only, estimator (16-20) | role/cell mean; quadratic OLS on ball; ridge on F residual | SCOPE:147-164; report:9-11 | MATCH. "depth range of visible players" = mean, min, max visible a (features 11-13): ROUNDING in wording |
| 23 | "All fits are leave-one-match-out; intervals come from a match bootstrap" (22) | | SCOPE:165-168, 181-184 | MATCH (D5 uses a team bootstrap, a secondary) |
| 24 | "Hidden players' roles are assumed known" (22) | | SCOPE:147; report:102 | MATCH |
| 25 | Figure 1 caption: RMSE by number hidden; 95% match-bootstrap bars; dashed line 3.04 m (26) | points: V 0.00/1.14/2.82/5.64/9.00/14.7; F 0.00/0.94/2.07/3.88/5.40/7.45; B 4.29/4.85/5.40/5.84/6.34/7.45; E 0.47/0.85/1.24/1.71/2.18/4.28; line at sigma 3.0371 | OUT:50-55, 13; I opened `reports/visible_shape_fig1.png` and read each point and bar | MATCH. Labels, axis (0..5+, "defenders hidden by the mask"), legend and the dashed line agree. The figure labels the line "between-team SD" without the value (caption gives 3.04: ROUNDING of 3.0371) |
| 26 | Table 1 Visible only: 6.60 / +3.42 / 3.34 / 6.28 (30) | 6.595, +3.416, 3.339, 6.280 | OUT:32; skeptic_raw:24, 35 | ROUNDING (all by 2-dp rounding). Columns 4-5 labelled post hoc: correct |
| 27 | Table 1 Fill-in: 3.63 / +0.11 / 0.78 / 4.33 (31) | 3.631, +0.107, 0.783, 4.330 | OUT:33; skeptic_raw:25, 35 | ROUNDING |
| 28 | Table 1 Ball only: 5.49 / +0.03 / 1.62 / 5.99 (32) | 5.488, +0.028, 1.615, 5.989 | OUT:34; skeptic_raw:26, 35 | ROUNDING (1.615 to 1.62) |
| 29 | Table 1 Estimator: 1.96 / +0.01 / 0.42 / 3.63 (33) | 1.960, +0.005, 0.419, 3.633 | OUT:35; skeptic_raw:27, 35 | ROUNDING (+0.005 to +0.01) |
| 30 | Table caption: "'Real mix' reweights frames to real hidden-defender counts" (35) | weights on (frame, mask) pairs by post-mask hidden count jointly with depth third, fixed across bootstrap draws | skeptic_raw:32-35; BN:278-281 | MATCH (pairs, not frames; and by third as well as count) |
| 31 | "The visible-only error is 2.17 between-team SDs per frame" (37) | 2.172 | OUT:32 | ROUNDING |
| 32 | "shifted by +3.07 m, about one between-team SD (post hoc)" (37) | bias +3.070; 3.07 / 3.037 = 1.01 | skeptic_raw:24; BN:274 | MATCH. Labelled post hoc |
| 33 | "Rankings survive (correlation with truth 0.98)" (37) | 0.982 (40 team-matches); 0.985 on 13 team means | skeptic_raw:24, 29 | ROUNDING. Unit (team-match) not stated; sentence is adjacent to "post hoc" |
| 34 | "largely because ball depth drives them" (37) | ball-only B has r = 0.944 with the truth | BN:276-277 | OVERSTATED (mild): B's correlation shows the ball predicts true line height; it does not test what drives V's ranking. A "because" from a correlation |
| 35 | "a visible-only league table puts every team's line about 3 m higher than it is" (37) | mine: per-team V bias, 13 teams, +1.74 to +4.78 (median +3.56); per team-match +1.08 to +5.68 | no prior source; my probe `verify/visible_shape_readme_probe_teambias_raw.txt` | OVERSTATED: every one of 13 teams is biased high (13/13), so "every" holds, but "about 3 m" spans 1.7 to 4.8 m. Written source gives only the mean (+3.07 per team-match). Post hoc, not labelled in this sentence |
| 36 | "which misleads any comparison with a target height or with another data source" (37) | | none | UNSOURCED (inference; no comparison against a target or another source was run) |
| 37 | "Pre-registered primary ... RMSE difference -1.67 m, 95% CI [-1.83, -1.51], better in 20 of 20 matches" (39) | -1.6703 [-1.8304, -1.5144], 20/20 | OUT:26-28; SCOPE:321-322; blind -1.669 [-1.829, -1.517] BN:230 | ROUNDING (-1.6703 to -1.67; -1.8304 to -1.83; -1.5144 to -1.51). Pre-registered label correct (scope c7cc961, E minus F set before the run, SCOPE:174-179) |
| 38 | "'Detected' means the interval lies wholly below zero" (39) | | SCOPE:190-191 | MATCH (for an improvement) |
| 39 | "At the real hidden mix the difference is -0.70 m [-1.59, -0.21] (post hoc), below the pre-set 'material' bar of 0.76 m" (41) | -0.697 [-1.590, -0.210]; bar 0.25 x 3.0371 = 0.7593; material needs CI upper < -0.76 | skeptic_raw:35; BN:280; SCOPE:193, 338-339 | MATCH. Labelled post hoc; placed under "Caveats" directly after the pre-registered number, so the pre-registered number does not stand alone for the realistic case. Wording "below the bar" is true of the point (0.70 < 0.76) and of the CI upper bound (-0.21 > -0.76) |
| 40 | "The gain is in the middle third (-2.27 m)" (42) | -2.2675 [-2.3896, -2.1461] | OUT:105 | ROUNDING |
| 41 | "In the own third the difference is -0.02 m [-0.12, +0.12]" (42) | -0.0170 [-0.1226, +0.1213] | OUT:104 | ROUNDING |
| 42 | "and at the real mix +0.72 m [-0.13, +1.33] (post hoc)" (42) | +0.720 [-0.134, +1.330] | skeptic_raw:36; BN:283 | ROUNDING. Labelled post hoc |
| 43 | "not better than the fill-in" (own third, 42) | pre-registered CI [-0.12, +0.12], MDE 0.178 (tagcheck_raw:21; BN:150 gives 0.201); real mix CI spans 0, MDE 1.058 | skeptic_raw:36; tagcheck_raw:21 | OVERSTATED against the plan's vocabulary: both results are "not detected" and the plan requires the MDE with it (ORCHESTRATOR_PLAN lines 33-37). The README gives no MDE anywhere. At the real mix the point estimate is worse (+0.72), the CI does not exclude a 1.3 m improvement |
| 44 | "With nobody hidden the fill-in is exact and the estimator adds about 0.5 m" (43) | +0.4733 [+0.4347, +0.5118] | OUT:106; skeptic_raw:41 | ROUNDING |
| 45 | "Scrambling ... sends the estimator to 5.28 m, near ball-only (post hoc)" (44) | placebo (ball cell x hidden count x 3 m ball-a bin) 5.280; ball-only 5.488; E placebo minus B -0.21 [-0.48, -0.02] | `verify/visible_shape_blind_skeptic_placebo_fine_raw.txt`:4, 7; BN:269-270 | MATCH, labelled post hoc. Note: the coarser scramble (ball cell x hidden count) gives 10.13 m (skeptic_raw:10), reported in BN:267-269 and not in the README. The README quotes the milder placebo |
| 46 | "The gain comes from where the visible players are" (44) | | BN:270-272 | MATCH (source: "the gain over F comes from the visible players' actual positions"). A causal verb from a placebo, a post hoc check |
| 47 | "Fill hidden defenders ...: team-match error falls from 3.34 to 0.78 m" (48) | 3.339 to 0.783 | skeptic_raw:24-25; BN:274-275 | POST-HOC-NOT-LABELLED in this sentence (the table column is labelled, this paragraph is not) |
| 48 | "It needs hidden players' roles, which the tracking's player IDs provide" (48) | | SCOPE:101-103 (role from `match.json`, one per player per match); `p31_out.txt` (all ten listed); report:102 | MATCH |
| 49 | "Use the estimator only in the middle third when a defender is hidden (a post hoc rule, untested on held-out data)" (48) | | SCOPE:351-353 (rule: only when a defender is hidden); BN:282-286 | MATCH, labelled post hoc. The "middle third" clause is derived from D2 and the real-mix own-third result, not a rule in the scope |
| 50 | "Do not average a visible-only line height." (48) | | SCOPE:354, README line 52 | OVERSTATED: unqualified, but the result applies only to ball a < 2L/3 (opponent third has no ground truth) and own-third numbers are lower bounds |
| 51 | "Only 3.3% of frames there are full view, so there is no ground truth" (52) | 0.033 | `p26_out.txt`:11-13; SCOPE:42, 115 | MATCH |
| 52 | "Nothing is claimed about the accuracy of SkillCorner's own extrapolated positions" (53) | | SCOPE:247-255 | MATCH |
| 53 | "Own-third numbers are lower bounds. The masks hide 1.31 defenders on average there against 2.04 in real frames" (54) | 1.314 vs 2.035; diff -0.721 [-0.953, -0.498] | OUT:100; SCOPE:327-328 | ROUNDING (1.314 to 1.31; 2.035 to 2.04). Rule SCOPE:211-212 |
| 54 | "The view polygon stands in for the detection flag; masks are independent per frame" (55) | | SCOPE:130-136; report:103 | MATCH |
| 55 | "20 matches, 13 teams. Leave-one-team-out gives the same primary (-1.69 m)" (56) | -1.6926 [-1.8478, -1.5262] | OUT:183 | ROUNDING |
| 56 | "pre-registered ... (commit `c7cc961`) before any analysis code existed" (60) | scope c7cc961 06:45:29; probes p25-p31 `827c359` 06:42:25 (before); run `94ea8e2` 06:57:28; spec lines 1-304 unchanged since c7cc961 (diff) | git history; SCOPE:21-82 (probes disclosed) | OVERSTATED (mild): feasibility-probe code existed before the scope; it is disclosed there and computed no error. "before the analysis code" is true; "any analysis code" is not |
| 57 | "and run once" (60) | one committed run | `94ea8e2`; report:3 (405 s) | MATCH. The script was refactored after the run (`b3b6e61`, `5724e91`); the committed output was not regenerated. Part 3 tests whether it still reproduces |
| 58 | "An independent rebuild from the spec alone matched the counts and headline numbers" (60) | 16 of 22 rows match; counts, sigmas, primary match | BN:247; SCOPE:308-311 | OVERSTATED (mild): the verifier was given the run's resolutions R1-R15 (BN:4), which are the run's choices, so "from the spec alone" is not exact |
| 59 | "Six secondary rows differed slightly" (60) | rows 5, 6, 10, 15, 17, 18 of 22; two of them are mask hidden-count tables, not secondaries | BN:228-241, 247 | OVERSTATED (mild): rows 5-6 are not secondaries, and "slightly" understates what SCOPE:355-358 later records (per-stratum F up to 0.116 m, per-match delta up to 0.35 m) |
| 60 | "the run seeded masks with the held-out match's index, not its id, a deviation it did not disclose" (60) | LOMO tag = MID_IX[h] (0-19) | SCOPE:312-314, 355-358; BN:247-255; `scripts/visible_shape.py`:283-284; report:22 ("Deviation: none") | MATCH. Disclosed in the README: yes |
| 61 | "the effect is draw noise" (60) | about 0.02 m on the primary, 0.04 m on D3 | BN:254-255; tagcheck_raw:2-25 | MATCH |
| 62 | "Checks marked post hoc came after the comparison" (60) | | BN:258 | MATCH |
| 63 | "Needs git and network access." (64) | `git clone` and an LFS download over HTTPS | `scripts/acquire_data.py`:1-60 | MATCH (tested in Part 3) |
| 64 | `pip install numpy pandas matplotlib` (68) | `pyproject.toml` lists pandas>=2.0, numpy>=1.24, matplotlib>=3.7 | `pyproject.toml` | MATCH on its face (tested in Part 3). pyproject's name/description still describe the old corridor entry |
| 65 | "Tested on Python 3.14." (73) | `python3 --version` 3.14.4 is the only interpreter on this machine; `requires-python >= 3.10` | `pyproject.toml`; Part 3 | MATCH (Part 3 runs it) |
| 66 | "Download about 2 minutes; the run builds its caches in `data/cache/` and takes about 7" (73) | report runtime 405 s = 6.75 min | report:3; OUT:199 | ROUNDING for the run (405 s to about 7). Timings of this machine in `verify/visible_shape_clean_clone.md` |
| 67 | "An interactive explorer of every test frame is in `explorer/`" (73) | all 9,576 frames x 5 views | `explorer/README.md`:5-12 | MATCH on its face. Caveats below: its data are gitignored and need an extra step and Node; its pooled gate numbers (V/F/E 6.604 / 3.610 / 1.942) are the spec-literal-id run, not Table 1's 6.595 / 3.631 / 1.960 |

Counts of rows by primary status (67 rows; figure and table cells are grouped per row): MATCH 36, ROUNDING 18, OVERSTATED 8 (rows 4, 34, 35, 43, 50,
56, 58, 59), UNSOURCED 3 (rows 11, 12, 36), MISMATCH 1 (row 7), POST-HOC-NOT-LABELLED 1 (row 47). Row 1 is ROUNDING with a second flag,
POST-HOC-NOT-LABELLED, and row 35 is OVERSTATED with a post hoc label missing.

## B. The seven items you asked about

1. **Pre-registered primary vs the real mix.** Row 37 vs rows 39, 42. The pre-registered number is labelled "Pre-registered primary" and the post hoc one is
   labelled "(post hoc)" and placed first in the caveats. The README does not let -1.67 stand for the realistic case. Residual: the lead
   paragraph quotes "6.3 to 6.6 m" with the 6.3 being post hoc and unlabelled (row 1), and the real-mix result is never labelled "detected but below
   material" (README says only "below the pre-set bar"). PASS with the two small flags.
2. **Middle third only, own third not better, own-third errors lower bounds.** All three are disclosed (rows 40-43, 53). Gaps: no MDE for the two
   not-detected own-third results (row 43), and the lead paragraph says "modest and uneven" without saying where (row 5); "uneven" hides a null in one third.
3. **Mask-tag deviation.** Disclosed in the README (row 60). Wording understates it ("slightly", "six secondary rows", rows 58-59). A consequence not in the README:
   Table 1 uses the run's index-tag draws (F 3.631, E 1.960), while the explorer and its gate use the spec-literal id tag (F 3.610, E 1.942, `scripts/visible_shape_media.py`:10, 185).
   A judge who opens the explorer sees 3.61 / 1.94 against Table 1's 3.63 / 1.96. The README should say which one the explorer shows.
4. **Evidence vocabulary.** "Detected" is defined as the plan defines it (row 38). "Not detected" is never written, "MDE" appears nowhere, and "not better" replaces it (row 43).
   "Unresolved" and "alignment-dependent" are not used (the D3 controls did not flip; fine). Nothing that failed held-out is described as predictive; the word "predict" does not appear.
5. **Wording added by trims that says more than the source.** Rows 4 ("removes most of that error"), 34 ("largely because ball depth drives them"),
   35 ("every team's line about 3 m"), 36 ("misleads any comparison"), 46 ("comes from"), 50 ("Do not average"), 56 ("any analysis code"), 58 ("from the spec alone"), 59 ("slightly"). No "always"/"never"/"shows that" found.
6. **Reuse of GameVibe's `Pitch.tsx`.** Disclosed in the source-file headers (`explorer/src/Pitch.tsx`:1-11, `video/src/Pitch.tsx`:1-11) and in `explorer/README.md` ("Reused code")
   and `candidates/visible_shape/MEDIA_PLAN.md`:13 ("credited in the README as reused code"), but **not in the 999-word README**, which a judge reads first. A one-line credit is needed; the README has a 1-word margin.
7. **Agent/model names.** See section C.

## C. Internal agent/model names in files the public repo will ship

Searched README.md, STATUS.md, scripts/, src/, tests/, docs/, explorer/ (README, src, checks), video/ (src, checks, RULES.md, NARRATION.md, REVIEW_*.md),
candidates/visible_shape/ (README, MEDIA_PLAN; CLAIMS.md not opened in Part 1), candidates/closing_lane/, pyproject.toml, LICENSE.md, reports/. Patterns:
Fable, Agy, Antigravity, Codex, Sonnet, Opus, Claude, Gemini, orchestrator, Lead Full-Stack, subagent, Anthropic, GPT, OpenAI, Copilot, case-insensitive "agent".
Exempt: fresh_eyes/, verify/, *_SCOPE.md.

| File:line | Hit |
|---|---|
| `STATUS.md`:9 | "Fable: rewrite the README openings." |
| `STATUS.md`:10 | "Integrate the gallery and data product from Agy's staging folder." |
| `scripts/closing_lane_numbers.py`:378 | "seen by Steve, the orchestrator and another session" (string printed into a report) |
| `reports/closing_lane_numbers.md`:4 | same sentence (output of the above) |
| `reports/visible_shape.md`:6 | "flagged to the orchestrator" (R1) |
| `candidates/closing_lane/NUMBERS_SPEC.md`:9, 154 | "the orchestrator" (not a *_SCOPE.md filename) |
| `candidates/visible_shape/MEDIA_PLAN.md`:41, 49 | "The agent writes the narration script"; "a different agent from the builder" |
| `BRIEFING.md`:3, 47, 89 | mentions ORCHESTRATOR_PLAN and "STATUS.md names internal agents, scrub" (BRIEFING is a handoff file; not in your list, listed for completeness) |

No hits for "Lead Full-Stack", Claude, Codex, Sonnet, Gemini in the listed shipped paths. `explorer/`, `video/src`, `src/`, `tests/`, `docs/` are clean.
(`scripts/visible_shape.py` has the substring "ai" as a variable name only.)

## D. Rules compliance against `fresh_eyes/rules/analytics_cup_2.0_rules_2026-10-09.txt` and the pretalx submission page

| Requirement (source line) | Result |
|---|---|
| README at most 1,000 words (rules:233, pretalx:64-66) | `wc -w candidates/visible_shape/README.md` = 999. PASS with a 1-word margin; any added line (e.g. a reuse credit) needs cuts. The count includes table pipes, the alt text and the code block |
| At most two figures or tables in total | PASS: one image (Figure 1) and one table (Table 1) |
| LICENSE.md present | PASS: `LICENSE.md`, MIT, "Copyright (c) 2026 Steve Murray" |
| Open-source licence (MIT, Apache-2.0 or similar) | PASS |
| README documents a clean-environment run | PASS on its face (venv, pip, acquire, run); no `pytest` line, no Node/explorer how-to. Tested in Part 3 |
| "Work out of the box" | Part 3 |
| README image/link paths resolve once the file sits at the repo root | **FAIL**: line 26 is `../../reports/visible_shape_fig1.png`, which resolves from `candidates/visible_shape/` but points outside the repository from the root. It must become `reports/visible_shape_fig1.png`. Other paths (`VISIBLE_SHAPE_SCOPE.md`, `scripts/acquire_data.py`, `scripts/visible_shape.py`, `explorer/`, `data/cache/`) are written repo-root-relative and resolve; the scope and explorer are named in backticks, not links |
| Only the competition data (no video, no outside data) | PASS on its face (SCOPE:84-86, `acquire_data.py` pulls only SkillCorner/opendata); the entry uses no video as data |
| Substantial new work; reused code disclosed | Reuse of `Pitch.tsx` not disclosed in the README (row above, B6). Video and the README's explorer are new work otherwise |
| Repo hygiene a judge will see | `pyproject.toml` still names the project `football-corridor` ("Corridor clearance and nearest-defender pressure ..."), and the repo root still carries the older corridor entry (`src/football_corridor`, `scripts/build.py`, `figures/`, `docs/`, root `README.md`, closing-lag and fair-baseline scripts) beside the VISIBLE_SHAPE entry |

## E. Other findings (not tied to one README sentence)

- **Explorer needs an undocumented step.** `explorer/public/data/` is gitignored and built by `python scripts/visible_shape_media.py --explorer` (about 2 minutes) then `npm install`; the README says only "is in `explorer/`".
- **Table 1 vs explorer numbers** (see B3).
- **The README never states the sample's unit for Table 1's "Frame RMSE"** (it is a (frame, mask) pair, 47,880 of them from 9,576 frames, five masks each). Minor.
- **The "5 masks per frame" and "independent masks per frame" design** means 47,880 rows are not independent samples; the README's "20 matches, 13 teams" limit covers this implicitly.

## F. Part 1 summary

67 rows: MATCH 36, ROUNDING 18, OVERSTATED 8, UNSOURCED 3, MISMATCH 1, POST-HOC-NOT-LABELLED 1 (plus the second flag on row 1).
Non-MATCH, non-ROUNDING items, one line each:
- row 4 OVERSTATED: "removes most of that error" (frame RMSE falls 45%).
- row 7 MISMATCH: 15.8% (line 7) vs 16.09% (line 11 counts) for the same concept, no definition note.
- row 11 UNSOURCED: "Careful users drop those rows".
- row 12 UNSOURCED: "other broadcast tracking ships no fill at all".
- row 34 OVERSTATED: "largely because ball depth drives them".
- row 35 OVERSTATED: "every team's line about 3 m higher" (13/13 are high, but +1.7 to +4.8 m).
- row 36 UNSOURCED: "misleads any comparison with a target height or another data source".
- row 43 OVERSTATED: "not better than the fill-in" where the plan's vocabulary is "not detected" plus the MDE, which the README never gives.
- row 47 POST-HOC-NOT-LABELLED: team-match 3.34 to 0.78 in the "What to do" paragraph.
- row 50 OVERSTATED: "Do not average a visible-only line height" is not scoped to ball a < 2L/3.
- row 56 OVERSTATED: "before any analysis code existed" (feasibility probes existed, disclosed in the scope).
- row 58 OVERSTATED: "from the spec alone" (verifier was given the run's R1-R15).
- row 59 OVERSTATED: "Six secondary rows differed slightly" (two are not secondaries; the scope's own correction records up to 0.35 m).
Structural: Pitch.tsx reuse not in the README; image path breaks at the repo root; Table 1 (index-tag run) differs by 0.02 m from the explorer (id-tag run);
placebo quoted is the milder of two (5.28 vs 10.13 m); agent-name hits in STATUS.md (Fable, Agy) and MEDIA_PLAN.md ("agent").

---

# Part 2: comparison with the writer's map (`candidates/visible_shape/CLAIMS.md`, opened only after the Part 1 commit `a7d1b91`)

CLAIMS.md has 52 README rows (its lines 15-66), a media table of 23 rows (lines 80-102) and reproduction notes (lines 70-72).
(Correction made in the third commit of this file: the Part 2 commit `75d45a9` said "66 README rows" and numbered rows by an ad hoc count; the
table below uses CLAIMS.md line numbers, and the counts are redone. No other content changed.) My row numbers are Part 1's.

## P2.1 Row-by-row (CLAIMS.md line numbers)

Source agreement: for 45 of the 52 README rows the writer's source (file and line, within about 1 line) is the quantity I traced and the value
agrees. Seven rows disagree, in status or wording, never in a number.

| CLAIMS.md line | Writer's claim and status | My row | Agree? | Cause |
|---|---|---|---|---|
| 15-17 | wrong per frame 6.60 / 6.28; too high +3.42; deepest missed | 1, 2, 3 | AGREE | |
| 18 | "Fill-in removes most of the error": verified (row 8) for per-frame | 4 | **DISAGREE (status)** | The source is the scope's reading (SCOPE:347-349), not a computed share. Blind row 8 verifies V/F/E RMSE, which give a 45% fall in frame RMSE (3.63 vs 6.60); only bias (-97%) and team-match error (-77%) support "most" |
| 19-20 | 63.0%, 54.7%: descriptive | 6 | AGREE | |
| 21 | 15.8% of defending frames: descriptive | 7 | **DISAGREE (reconciliation)** | Writer takes 15.8% from REVIEW:50 without noting that README line 11 gives 101,522 of 630,970 = 16.09% by the phases definition (`p25_out.txt`:25-26); I flag the inconsistency (MISMATCH, minor) |
| 22-25 | 20 matches/13 teams; 630,970; 101,522; 9,576: verified | 16-18 | AGREE | |
| 26-30 | 3 m views; 2.1 hidden; four-deepest definition; LOMO; match bootstrap | 19-23 | AGREE | |
| 31 | Fig. 1 values by hidden count, "verified in pattern, not to the digit" | 25 | AGREE, mine is stronger | I matched every plotted point to OUT:50-55, and `verify/visible_shape_blind_tagcheck_raw.txt`:8-12 reproduces the strata to the digit |
| 32 | Dashed line 3.04: verified | 25 | AGREE | |
| 33-34 | Table frame RMSE and bias "verified (row 8)" | 26-29 | AGREE on source; **caveat on "verified"** | Blind row 8 (BN:231) is a within-tolerance match (gap up to 0.021 m). The blind's own values are F 3.610, E 1.942, V bias +3.442; the README's 3.63 / 1.96 / +3.42 are the run's. Only the post hoc tag check reproduces the README's digits |
| 35-36 | Team-match RMSE, real-mix RMSE: post hoc | 26-30 | AGREE | |
| 37 | 2.17 between-team SDs: verified | 31 | AGREE | |
| 38 | Team-match shift +3.07, "1.1 SD": post hoc | 32 | **DISAGREE (value)** | BN:274 attaches "1.1 between-team SDs" to the team-match RMSE 3.34 m, not to the +3.07 bias; 3.07 / 3.037 = 1.01. The README's "about one" is right either way |
| 39 | Correlation 0.98: post hoc | 33 | AGREE | |
| 40 | "Ordering largely driven by ball depth": post hoc | 34 | **DISAGREE (status)** | Source (SCOPE:337, BN:276-277) does say "largely ball depth (B r 0.944)", so the trace is right; I rate the README's "because ... drives" OVERSTATED, since B's correlation with truth does not test what drives V's ordering |
| 41-43 | Primary -1.67, CI, 20/20: verified (row 7) | 37 | AGREE | |
| 44 | "Detected" definition | 38 | AGREE | |
| 45-46 | Real-mix -0.70 [-1.59, -0.21]; material bar 0.76 | 39 | AGREE | |
| 47-48 | Middle third -2.27; own third -0.02: verified (row 14) | 40, 41 | AGREE, within tolerance (blind -2.277 and -0.010) | |
| 49 | Own third at real mix +0.72: post hoc | 42 | AGREE | |
| 50 | Nobody hidden adds about 0.5: **post hoc** | 44 | **DISAGREE (classification)** | The by-hidden-count D2 split is a pre-registered diagnostic (SCOPE:217; OUT:106); the same result is repeated in post hoc skeptic check 4 (BN:285-286). No consequence: the README gives no label |
| 51 | Placebo 5.28 vs ball-only 5.49: post hoc | 45 | AGREE | Map and README both omit the coarse placebo (10.13 m, BN:267-269) |
| 52-54 | Team-match 3.34 to 0.78; roles needed; middle-third rule post hoc | 47-49 | AGREE | |
| 55-59 | 3.3% opponent third; no claim on vendor; 2.99 vs 7.26; 1.31 vs 2.04; leave-one-team-out -1.69 | 51-53, 15, 55 | AGREE | |
| 60 | Spec `c7cc961`, "written before analysis code": descriptive | 56 | **DISAGREE (status)** | Probe code `p25`-`p31` (`827c359`, 06:42) predates the scope (`c7cc961`, 06:45); disclosed in SCOPE:21-82 and computes no error, so the claim is true of the error code only. OVERSTATED (mild) |
| 61 | Run once: descriptive | 57 | AGREE | |
| 62 | Blind rebuild matched headline | 58 | AGREE on the match; **map silent on "from the spec alone"** | BN:4 lists the run's R1-R15 given to the verifier |
| 63 | "Six secondary rows differed": verified | 59 | **DISAGREE (wording and range)** | The header (CLAIMS.md line 4) calls SCOPE lines 306-354 "the authority"; the file runs to 358, and lines 355-358 are the orchestrator's **Correction** that the match line "understates the mismatch sizes" (up to 0.116 m per stratum, 0.35 m per-match). The README's "slightly" follows the pre-correction text. Blind rows 5-6 are not secondaries |
| 64-66 | Index vs id, draw noise; post hoc after comparison; 405 s | 60-62, 66 | AGREE | |
| 70-72 | Clean-room: 437 s run, 118 s download, output identical except elapsed lines; not tested on 3.10 | Part 3 | See `verify/visible_shape_clean_clone.md` | |

DISAGREE count: **7** (CLAIMS.md lines 18, 21, 38, 40, 50, 60, 63). By kind: four status/wording (18, 40, 60, 63), one unreconciled
definition (21), one value cited for the wrong quantity (38), one classification with no consequence (50). No number in the README is
contradicted by a source in the writer's map.

## P2.2 README claims with no row in the writer's map

These I traced in Part 1; the writer's map does not cover them:
- "SkillCorner fills the gaps: every frame lists all ten defenders", "anchored to later detections", "they carry look-ahead" (my rows 8-10; sources `p31_out.txt`:22-25, review.md:56).
- "Careful users drop those rows" and "other broadcast tracking ships no fill at all" (rows 11-12): UNSOURCED in my trace and absent from the map.
- "a visible-only league table puts every team's line about 3 m higher" and "misleads any comparison with a target height or with another data source" (rows 35-36).
- Method description (fill-in, ball-only, estimator inputs), "the view polygon stands in for the detection flag", "Competition data only", "explorer of every test frame", "Tested on Python 3.14" (rows 22-24, 54, 67, 65).
- "Not better than the fill-in" (own third) and the missing MDE (row 43).

## P2.3 Marked verified by the writer that I could not trace

None untraceable. Writer lines 16, 33, 34, 47, 48 marked "verified" are verified only within the verification tolerances, not at the digits the README shows:
README Table 1 F 3.63 and E 1.96 (blind 3.610 and 1.942), V bias +3.42 (blind +3.442), middle-third -2.27 (blind -2.277), own-third -0.02 (blind -0.010).
The tag-check diagnostic (post hoc) reproduces the README's digits exactly, so the values are right; the "verified" label rests on tolerance plus that diagnostic.

## P2.4 Media section of the map (not README claims)

I traced these against local gitignored files and my own probe:
- The 13 team-table rows: visible-only minus true gives per-team bias 3.51, 3.71, 1.98, 4.18, 3.55, 2.53, 2.37, 3.73, 3.90, 1.74, 4.78, 4.31, 3.10, equal to my independent probe
  (`verify/visible_shape_readme_probe_teambias_raw.txt`: 3.52, 3.71, 1.98, 4.17, 3.56, 2.53, 2.37, 3.73, 3.90, 1.74, 4.78, 4.31, 3.10) within rounding. Pooled 3.46 / 0.56 / 0.32 and r 0.985 / 0.995 / 0.996 equal `visible_shape_blind_skeptic_raw.txt`:29-31.
- Video frame (`outputs/media/video_frame.json`, gitignored): truth 23.155, V 28.0475, F 27.7675, E 22.2755; errors +4.89 / +4.61 / -0.88 follow by subtraction. Own-third frame: 28.855 / 28.855 / 24.4118 / 27.3861; errors 0.00 / -4.44 / -1.47 follow. Selection counts (256, 12, 22nd; 49, 10, 1st) not re-derived by me.
- Explorer pooled RMSE 6.604 / 3.610 / 1.942 equals BN:231 (the spec-literal tag), and differs from Table 1 for the reason in Part 1 B3.
Those values live only in gitignored files; none is in the README.
