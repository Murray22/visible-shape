# Fact sheet for Steve's own script and README (VISIBLE_SHAPE)

Written 2026-11-10, after the rules change: a 3-minute video and a README in the entrant's own words, aligned with the
video. Updated 2026-12-05 to the corrected run (2026-11-18 orientation fix); old values are in `CHANGES_2026-11-18.md`. **These are facts and an order, not sentences.** Write the script in your voice first, then the README as its
written version plus the reproduction steps.

- Every number here is a row in `CLAIMS.md`, which has the source and status. Use only these numbers.
- If you want a number that isn't here, ask first; nothing gets computed for the README.
- Post hoc numbers must be said or written as "checked afterwards" (or similar).

## 1. What I did (about 30 s)

- **The subject:** defensive line height, the average distance of the four deepest outfield defenders from their own
  goal line.
- **The data:** broadcast tracking only sees what the camera sees. 20 matches, 13 teams.
  - In play, 63.0% of player-frames are detected. Centre backs are detected 54.7% of the time.
  - All ten outfield defenders are in view together in only 16.1% of defending frames.
- **What I compared**, for estimating the line when defenders are hidden:
  - visible-only;
  - a role fill-in (hidden players go to their role's typical spot);
  - an estimator that also reads where the visible defenders are.

## 2. Why this problem (about 25 s)

- **The camera follows the ball,** so it drops the deepest defenders, and visible-only lines sit too high: +3.43 m on
  average.
- **That's a real error for analysts:** per frame, visible-only is off by 6.58 m (RMSE).
- **It distorts team comparisons:** in a visible-only league table all 13 teams' lines come out too high, by 1.7 to
  4.8 m (post hoc). The team-match shift is +3.09 m, about one between-team standard deviation (3.03 m) (post hoc).
- *(Your own reason for caring goes here, in your words. It's the part only you can write.)*

## 3. How I approached and solved it (about 60 s)

- **Ground truth:** full-view frames (101,367), with five simulated camera views per frame (ball within 3 m).
  - About 2.1 defenders are hidden on average.
  - After thinning to 9,560 frames (one per second, ball in the own or middle third).
- **Leave-one-match-out** (20 folds), with a match bootstrap for the intervals.
- **Pre-registered** (commit `c7cc961`) after feasibility probes p25 to p31, before the analysis ran. Say "before running
  the analysis", never "before running anything" or "before any analysis". The analysis has run three times: the original,
  the corrected run after the 2026-11-18 data fix (16 test frames just after half-time had the pitch flipped; frames whose
  phase period differs from the tracking period are now dropped) and a goalkeeper-orientation check, which gives the same
  results. The fix was found and the rule written **after the original results were seen**, and it moved both results the
  estimator's way (primary -1.67 to -1.77 m; real mix -0.70, under the bar, to -1.56, over it): say so. Frame numbers and
  the primary are from the re-run; post hoc checks use the independent rebuild's masks (within 0.02 m).
- **Results, frame RMSE** (visible-only / fill-in / ball-only / estimator): 6.58 / 3.52 / 5.40 / 1.76 m. Bias: +3.43 /
  +0.12 / +0.03 / +0.01.
- **The estimator against the fill-in:** -1.77 m [-1.92, -1.58], better in 20 of 20 matches.
  Before the fix it was -1.67 m [-1.83, -1.51]; same verdict.
- **Where it helps:** in the middle third, -2.34 m. In the own third, not detected: -0.01 [-0.12, +0.11].
- **Team level** (post hoc): the error of 13 team averages falls from 3.47 to 0.55 m with the fill-in (the video's team
  card shows 3.5 / 0.5 / 0.3; Table 1's team-match column, 40 team-matches, is 3.36 / 0.74 / 0.40). Visible-only
  team-match correlation with truth is 0.98, but ball position alone gives 0.945, and in the 13-team table 5 teams move one
  or two places (Spearman 0.978). Don't say the ordering survives.
- **Independent check:** a blind rebuild matched the counts and the headlines. 6 of 22 rows differed, from mask-draw
  seeding; no verdict changed. Under the fix the rebuild matches again (primary -1.765 with the run's mask seeding).
- **The video frame** (one frame, picked by a rule written in advance; under the fix the rule picks a new frame,
  match 1874553 frame 22430): truth 31.3 m; visible-only 6.8 m too high; fill-in 1.5 m too high; estimator 1.1 m too
  low. Here the fill-in does most of the work and the estimator gets a little closer.

## 4. Implications and open-source potential (about 35 s)

- **The practical advice:** with the ball in the own or middle third, don't average a visible-only line height. A
  role fill-in removes most of the bias and the team-level error. The estimator helps single middle-third frames.
- **What others can reuse:**
  - the pipeline (one command, about 7 to 25 minutes; tests pass on Python 3.12 and 3.14, full run reproduced on 3.14);
  - the interactive explorer of every held-out frame (47,800 frame-view pairs);
  - the camera-view masking approach for testing any metric on broadcast tracking.
- **Credit:** the explorer and video reuse the pitch component from your GameVibe explorer.
- **The link** to the repo and the explorer.

## Disclosures that must survive any trim

All of these are in the current README; the 10-14 check found a trim had cut two of them.

- **At the real hidden mix the estimator's edge shrinks a little,** to 1.56 m [-1.76, -1.30] (post hoc), still over the
  0.76 m bar set in advance. (Before the fix it was 0.70 m, under the bar: the README says so; never write "still over" next to the 0.70.) The fill-in does
  slightly better at the real mix (3.42 m) than under simulated views (3.52 m), so "both fixes do worse" is no longer
  true.
- **The data fix itself:** 16 test frames were flipped at half-time and are now dropped; the fix came after the
  original results were seen and moved both results the estimator's way, so say so, with the before-values; orienting by
  the goalkeepers gives the same results.
- **Post hoc checks use the rebuild's masks** (within 0.02 m of the run).
- **The estimator's ridge penalty sat at the grid minimum in every fold:** effectively least squares.
- **The ordering is largely ball depth:** ball position alone correlates 0.945 with team-match truth; 5 of 13 teams move
  one or two places in a visible-only table.
- **Ground truth is SkillCorner's own detections,** not an external measurement (no video).
- **Hidden players' roles are assumed known,** from the tracking's player IDs.
- **Masks are independent per frame.**
- **The opponent third isn't claimed** (3.3% full view, no ground truth).
- **With nobody hidden, the estimator adds about 0.5 m** (registered D2 split, +0.45 m; not post hoc).
- **The estimator only for middle-third frames with a hidden defender** is post hoc, and untested on held-out data.

## Budget

- **About 150 s of speech is roughly 330-380 words at your pace** (the 59 s cut ran at 2.5 words per second).
- **The README:** at most 1,000 words and 2 exhibits (Fig. 1 and Table 1 now), plus the reproduction block. The
  current README is under 1,000 words (see `video/RECORDING_KIT.md` for the count), so a rewrite in your voice has to
  drop something, not add.
- **The silent cut** of the 3-minute video is `video/out/silent_cut_3min.mp4` (re-rendered 2026-12-05 with the new frame
  and numbers).
