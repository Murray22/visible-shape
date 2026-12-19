# Review: orientation fix 2026-11-18 (VISIBLE_SHAPE)

Reviewer: a new agent, 2026-11-18. Stakes: full. The fix touches a submitted paper's registered result and its headline numbers.
Scope: commits b70c35b, 4e8b850, aefeeba, 797242a, d2a49a6, 3c5d9b9 and 70e3ab6.
Read: `CHANGES_2026-11-18.md`, the spec-flaw note in `VISIBLE_SHAPE_SCOPE.md`, the pre-check and its raw output, `reports/visible_shape_output*.txt`, the skeptic raw files, `reports/visible_shape.md` (the corrected section), and the original finding (`GameVibe/game-lab/soccer-scouting/handoff/f4.md.review.md`, Findings item 2).

How I checked:
- My code is in `~/.cache/cup-fix-review/` (`parse.py`, `build.py`, `item1.py`, `pipeline.py`, `analyze.py`, `item35.py`). It parses the raw jsonl, `match.json` and `phases_of_play.csv` itself.
- It imports nothing from the cup repo, `fresh_eyes/probes` included. It was written from the spec text.
- Only two things were taken from the run: the RNG call convention (`default_rng([...]).choice(n, 5, replace=True)`, bootstrap `integers(0, 20, (2000, 20))`) and the real-mix weighting definition from the skeptic script. The real-mix check is post hoc, so the spec does not define it.
- I ran 6 configurations: orientation phase / exclude / goalkeeper, each with mask tag index (the run's draws) and id (the blind rebuild's, the skeptic's and the explorer's draws).
- I ran `tests/test_visible_shape_orientation.py`: 8 passed. I did not re-run the whole suite.

## Verdict: ACCEPT WITH NOTES

The fix is correct and complete. Every recomputed number in CHANGES reproduces from independent code, to the printed digits.
The notes concern presentation and decisions that are still open:
- the scope has no corrected Result section;
- the README and narration sentences that now read the wrong way;
- the video frame;
- one finding the builder did not have: the old real-mix number was already fragile to the mask draws.

## 1. Which frames are mis-oriented (independent)

On all 630,971 in-play defending frames I flagged three things:
- **P**: the phase row's period differs from the tracking period.
- **G**: the phase's `attacking_side` disagrees with the goalkeepers. The defending goalkeeper's listed x gives the side; if he is not listed, the attacking goalkeeper's x with the sign reversed.
- **H**: a third source the pre-check did not use. `match.json` `home_team_side` for the tracking period gives the orientation without any phase row.

| Set | Frames | P | G | H | P or G or H | Own / middle / opp / no ball (P) |
|---|---|---|---|---|---|---|
| In play | 630,971 | 741 | 712 | 741 | 741 | 194 / 406 / 112 / 29 |
| Full view | 101,522 | 155 | 155 | 155 | 155 | 29 / 126 / 0 / 0 |
| Truth (primary) | 9,576 | **16** | 16 | 16 | 16 | **3 / 13** / 0 / 0 |
| Donors | 59,461 | 60 | 60 | 60 | 60 | 19 / 31 / 10 / 0 |
| Observed (T1, real mix) | 44,505 | 66 | 66 | 66 | 66 | 19 / 47 / 0 / 0 |
| D1 | 34,929 | 50 | 50 | 50 | 50 | 16 / 34 / 0 / 0 |

- **No frame is missed and none is wrongly flagged.**
  - G without P: 0.
  - P without G: 29. These are exactly the 29 frames with no goalkeeper listed.
  - H differs from P on 0 frames. The 29 frames without a goalkeeper are therefore mis-oriented too, so dropping them in goalkeeper mode is right.
  - The two goalkeepers are never on the same side.
  - The same 16 truth frames, frame by frame, as the pre-check listing. All 14 matches and every per-match count also agree.
- Phase period vs tracking period: (1,1) 326,755; (2,2) 303,475; (1,2) 741. No other combination occurs.
- One wording point in the SCOPE note: "the defenders sit 45 to 56 m from their own goal". That range (45.6 to 56.0) is the line height. The deepest single defender is 35.4 to 53.2 m away. Say "their line sits 45 to 56 m from …".

## 2. Registered primary and headline numbers (independent)

Mask tag index, i.e. the run's draws:

| | Original (phase) | Corrected (exclude) | Run says (corrected) |
|---|---|---|---|
| Frames / pairs | 9,576 / 47,880 | 9,560 / 47,800 | 9,560 / 47,800 |
| V RMSE / bias | 6.595 / +3.416 | 6.576 / +3.432 | 6.576 / +3.432 |
| F RMSE / bias | 3.631 / +0.107 | 3.521 / +0.118 | 3.521 / +0.118 |
| B RMSE / bias | 5.488 / +0.028 | 5.397 / +0.028 | 5.397 / +0.028 |
| E RMSE / bias | 1.960 / +0.005 | 1.756 / +0.007 | 1.756 / +0.007 |
| **Primary E - F** | -1.670 [-1.830, -1.514], 20/20 | **-1.765 [-1.923, -1.584], 20/20** | -1.7653 [-1.9228, -1.5839], 20/20 |
| Own third E - F | -0.017 [-0.123, +0.121] | -0.009 [-0.124, +0.111] | -0.0085 [-0.1242, +0.1112] |
| Middle third E - F | -2.267 | -2.345 | -2.3448 |

- The sample chain also reproduces: 630,230 / 630,229 / 101,367 / 10,129 / 9,560, and 59,401 donors. So does lambda = 1e-4 in every fold.
- Mask tag id (blind, explorer): exclude gives V/F/E 6.583 / 3.501 / 1.743 and primary -1.758 [-1.923, -1.574]. Phase gives -1.669 [-1.829, -1.517]. Both equal the blind files.
- Goalkeeper mode (9,573 frames) reproduces too:
  - index: -1.762 [-1.918, -1.582], RMSE 6.566 / 3.513 / 5.397 / 1.751;
  - id: -1.754 [-1.917, -1.576].
- **The verdict holds: detected and material**, with the CI upper bound -1.58 against the bar of -0.758.
- Headlines: visible-only bias +3.42 -> +3.43, and the fill-in cut 45% -> 46% ((6.576 - 3.521) / 6.576 = 46.5%).

## 3. Why the real mix moved so much, and whether the new value holds

**The cause: 80 pairs carried most of the weighted error.**

| Original run, id tag (the quoted numbers) | Flipped pairs |
|---|---|
| Pairs | 80 of 47,880 (0.17%), all from the 16 frames |
| Share of the joint real-mix weight | 0.69% (mean weight 4.1 vs 1.0) |
| Hidden counts | spread to 5 to 10 (13 pairs hide all 10) |
| Median abs error V / F / E | 1.0 / 19.8 / 14.6 m |
| Share of weighted squared error V / F / E | 18% / **38%** / **76%** |
| Share of own-third within-weighted squared error V / F / E | 74% / 87% / 91% |

What these numbers show:
- The truth in these frames is itself mirrored (line height about 53 m). Visible-only is mirrored the same way, so it "agrees" with the wrong truth. The fill-in and the estimator put hidden defenders at their real role positions and miss by 15 to 40 m.
- The masks hide many defenders in these frames, because the defenders stand far from a camera view matched to the mirrored ball. That puts them in the (third, hidden-count) cells the reweighting inflates.
- So a fifth of a percent of pairs carried three quarters of the estimator's weighted error, and the estimator was penalised most. Its ridge correction reads visible-defender depth, which is mirrored.

Tested, not just read (the CHANGES text calls it "a reading … not tested separately"):
- Take the *original* run, delete only the 80 flipped pairs, and keep every mask and fit. Real-mix E - F becomes -1.60 [-1.77, -1.37] (id) or -1.60 [-1.75, -1.44] (index).
- Own third E - F becomes -0.03, and E - V -0.88.
- So almost the whole move comes from those pairs' errors, not from the 60 donors or the refit.

**A finding the builder did not have: the old -0.70 was itself fragile to the mask draws.**
- Under the run's own masks (index tag), the original real-mix E - F is **-0.49 [-1.58, +0.04]**. That interval includes 0: not detected.
- The paper's -0.70 [-1.59, -0.21] came from the blind rebuild's id-tag masks (the skeptic). The difference is only which donor views were drawn.
- Corrected, the two tags agree: -1.566 [-1.717, -1.388] (index) and -1.562 [-1.757, -1.299] (id).

**The corrected values hold up:**

| Check (corrected, id tag unless noted) | Real-mix E - F | Own third, real mix, E - F | Own third, real mix, E - V |
|---|---|---|---|
| As reported | -1.562 [-1.757, -1.299] | +0.070 [-0.206, +0.399] | -0.771 [-1.125, -0.417] |
| Index tag | -1.566 [-1.717, -1.388] | +0.046 [-0.123, +0.225] | -0.835 [-1.136, -0.505] |
| Goalkeeper mode (id / index) | -1.561 / -1.555 | +0.088 / +0.072 | -0.763 / -0.818 |
| Drop one match: pairs and observed frames, weights recomputed (range over 20) | -1.598 to -1.524 | -0.014 to +0.175 | -0.845 to -0.706 |
| Weights on hidden 0 to 4, 5+ (coarser cells) | -1.617 [-1.790, -1.428] | | |

- One sparse cell remains: own third with all 10 hidden holds 5 pairs at weight 78 (2 pairs at weight 196 with the index tag). It carries 10% of the weighted estimator error.
- Coarsening the cells moves the contrast by only 0.06 m, so it does not drive the result. If the paper ever quotes the real-mix own-third numbers, say once that the cells are (third, 0 to 10 hidden).

## 4. The spec-flaw note

What it does right:
- **Style:** it is dated, appended after the Result and titled like the scope's earlier spec-flaw remark. It gives what was wrong, how it was found, the fix rule, the sensitivity and the reporting.
- **Timing:** it was committed (4e8b850, 21:25) before the fix (797242a, 21:31) and before the re-run (d2a49a6, 22:29), as the scope's own header requires.
- **Credit:** it names the review that found the problem. It also admits that p25's 99.89% goalkeeper agreement showed the problem and nobody followed it up.
- **Honesty:** honest throughout.

What is missing:
- **No corrected Result section.** The note promises "re-reported … with the original value beside each". That old-beside-new account exists in `reports/visible_shape.md` (the corrected section) and in CHANGES, not in the scope.
- **The scope still reads as current.** Its Result section still says, without a pointer, "under the real hidden-defender mix the gain is about 0.7 m and below the pre-set material bar … absent in the own third". That reading is now reversed.
  - Fix: append a short `## Result (corrected 2026-11-18)` with primary, Table 1, D2, the real-mix lines old -> new, and one sentence saying the real-mix reading flipped.
  - Add one line before the original Result: "superseded in part, see below".
- **Labels:** the scope header says "any alternative is labelled post hoc", while the note labels corrected numbers "corrected 2026-11-18". That is defensible: the corrected run is the registered analysis with a data error removed.
  - The goalkeeper sensitivity should be called post hoc in so many words.
  - The real-mix numbers should be called "post hoc, corrected".
- Wording: the "45 to 56 m" line, as in section 1.

## 5. The video frame

**The old frame (1899585 / 11330) is not mis-oriented.** It is in period 1, about 18,000 frames before half-time. Under the corrected data, id tag, mask 0, it has the same donor view, 3 hidden and the same truth:

| 1899585/11330, mask 0 | Truth | V | F | E |
|---|---|---|---|---|
| Original | 23.16 | +4.89 | +4.61 | -0.88 |
| Corrected | 23.16 | +4.89 | **+4.57** | **-0.89** |

- **It still passes the rule's filter.** Corrected stratum: 261 pairs, medians 5.698 / 1.169, 13 pairs qualify. The old frame is the second of them.
- The rule's first pick is now 1874553/22430 (truth 31.30, V +6.85, F +1.53, E -1.06, as CHANGES says). The reason is a change in that frame's own mask-0 draw: under the original it hid 1 defender, now 3.
  - The 60 dropped donors changed its candidate list, so the same seed picks a different view.
  - That is a draw artefact, not an orientation effect.
- **The narration is still literally true of the old frame:** "23.2 m", "4.9 m too high", "barely helps, 4.6 m too high" (4.57), "within 0.9 m" (0.89).
- So the explorer and video can keep the old frame with no change to any claim, provided one thing is disclosed:
  - Suggested line in CLAIMS: "chosen by the frame rule on the original run; under the corrected data it still qualifies (second in rule order; values change by at most 0.04 m)."
  - The explorer gate (`VIDEO_FRAME_KEY`, `outputs/media/video_frame.json`) would then compare against the corrected values for that frame.
- The other option is to take the rule's new frame and rewrite three narration sentences, because "barely helps" becomes false.
- The own-third companion frame (1874553/6060) no longer qualifies: E error -1.72 against the band [1.01, 1.68]. It appears only in CLAIMS and the media JSON; neither video nor explorer draws it. Take the rule's new companion (1886347/18130) or drop the row.

## 6. Spot-check of CHANGES_2026-11-18.md (16 items)

All of the following agree with my independent values or with the files:
1. Primary -1.77 [-1.92, -1.58], 20/20.
2. V/F/B/E RMSE and bias.
3. 46% (46.5).
4. Own third -0.01 [-0.12, +0.11] and middle third -2.34.
5. Real mix 5.70 / 3.42 / 5.44 / 1.86 and E - F -1.56 [-1.76, -1.30].
6. Own-third real-mix +0.07 [-0.21, +0.40] and -0.77 [-1.13, -0.42].
7. The old real-mix values (my phase/id run: -0.697 [-1.590, -0.210], +0.720, +0.277).
8. Counts 630,229 / 101,367 / 9,560 / 47,800 and mean hidden 2.093 / 2.095.
9. Goalkeeper mode: 712 re-oriented, 29 dropped, 9,573 frames, -1.762, real mix -1.561.
10. Explorer pooled 6.583 / 3.501 / 1.743.
11. New video and companion frames with their values.
12. "14 of 20 matches"; "at most 0.17%" (16 / 9,576).
13. The file:line references below.

File:line references checked against the files: README :3, :7, :11, :26, :39, :41, :42, :48, :54, :56; FACT_SHEET :25, :27, :29, :39-43, :65; CLAIMS rows 17-72 and 103-109; `narration.ts` :16-46; `Charts.tsx` :42-47, :223; `timeline3.ts` :87-99; SCRIPT_DRAFT :43-47; README_DRAFT_STEVE_VOICE :60-65; `App.tsx` :178; explorer README :13, :26-28.

Errors: none found. Gaps:
- "its values under the fix were not computed" (video frame): now computed, see section 5.
- "The mechanism was not tested separately": now tested, see section 3. That sentence can become a measured one.
- Not mentioned: under the run's own masks the original real-mix contrast was -0.49 and not detected (section 3). Worth one line in the correction note, because it explains why the number moved so far.
- README :7 "63.0% / 54.7%" (probe values) are not listed. Excluding 741 of 630,971 frames (0.12%) cannot plausibly move them; no action needed.

## Fixes (none applied; Steve's and the builder's)
1. SCOPE: append the corrected Result section, a pointer from the old Result, the post hoc labels and the 45-56 m wording (section 4).
2. README, CLAIMS, FACT_SHEET, video and explorer: apply the CHANGES table once the video frame is decided. Rewrite four sentences that now read the wrong way:
   - "modest and uneven margin" (README :3);
   - "below the material bar" (README :41, STEVE_VOICE :62-63);
   - "both fixes do worse" (`narration.ts` :40, FACT_SHEET :65);
   - "edge shrinks to about 0.7" (SCRIPT_DRAFT :47, `timeline3.ts` :99).
3. Optionally, in the correction note: the old real-mix value depended on the mask draws (-0.49 under the run's own masks), and the flipped-pair share (0.17% of pairs, 76% of the weighted estimator error).

## For Steve, in plain words
- **What changed.** Sixteen of the 9,576 test frames come from just after half-time but were labelled with the first half's direction, so the pitch was flipped for them. Dropping them barely moves the main results:
  - The registered result gets slightly stronger: the estimator beats the fill-in by 1.77 m instead of 1.67, still in all 20 matches.
  - Visible-only is still 3.4 m too high, and the fill-in now cuts the error by 46% instead of 45%.
- **What flipped.** The "real mix of hidden defenders" check (added afterwards). Those 16 flipped frames, a fifth of a percent of the data, had been loading most of the error onto the fill-in and the estimator there.
  - Without them, the estimator's edge at the real mix is 1.56 m. That is above your 0.76 m "worth having" bar, not below it. It is stable whichever match is left out.
  - In the own third at the real mix, the estimator now beats visible-only, though still not the fill-in.
  - The old 0.70 was shakier than it looked: with the run's own camera draws it was 0.49 and not even detected.
- **What you decide.**
  1. README, voice draft and script wording: drop "modest", "below the bar", "both fixes do worse" and "shrinks to about 0.7"; the estimator's edge shrinks only from 1.77 to 1.56.
  2. The video frame: keep the current one with a one-line disclosure (my recommendation; every narrated number is still true of it), or switch to the rule's new frame and rewrite three narration lines.
