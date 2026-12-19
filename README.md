# How high is the line when you can't see the defenders?

Broadcast tracking only sees what the camera sees. How wrong is a team's defensive line height when defenders are off
screen, and can a simple fix get it back?

From the defenders the camera catches, the line sits about 3.4 m too high, with a frame error of 6.6 m.
Filling each hidden defender in at their role's usual spot cuts the frame error by 46% and almost all the bias. A
learned estimator does better again, but only in the middle third. The masking test behind these numbers is a small
Python package you can point at any shape metric.

I'm interested in what happens when the limitations of our tracking data become indistinguishable from the tactical
behaviour we're trying to measure.

## Why it matters

The camera follows the ball, so the players it drops are usually the deepest ones. In play, 63.0% of on-pitch
player-frames are detected. All ten are detected together in 16.1% of defending frames. Keep only the
players the data marks as detected and you get the visible-only line.

## What I did

Competition data: 20 A-League 2024/25 matches, 13 teams.

**The truth.** Of 630,229 in-play defending frames with ten on the pitch, 101,367 show all ten. Thinned to one a
second, ball in the defending team's own or middle third: 9,560. Ground truth here is SkillCorner's own
detections.

**Hiding players.** Each frame gets five camera views from other matches with the ball within 3 m of the same spot.
A player outside the view is hidden, about 2.1 defenders per frame. "Defenders" means the defending team's ten outfield
players, and line height is the mean distance from their own goal line of the deepest four.

**Four methods:**
- **Visible only:** the defenders the camera sees.
- **Fill-in:** each hidden defender at their role's usual spot for the ball zone.
- **Ball only:** ball position alone.
- **Estimator:** the fill-in plus a ridge-regression correction from the visible-only value, hidden counts, ball position
  and the visible players' depth range.

Every fit leaves one match out; intervals use a match bootstrap. Hidden players' roles come from
player IDs.

## What I found

![Figure 1. Held-out line-height RMSE by defenders hidden, 95% intervals; dashed: between-team SD.](reports/visible_shape_fig1.png)

| Method | Frame RMSE (m) | Frame bias (m) | Real-mix frame RMSE (m) |
|---|---|---|---|
| Visible only | 6.58 | +3.43 | 5.70 |
| Fill-in | 3.52 | +0.12 | 3.42 |
| Ball only | 5.40 | +0.03 | 5.44 |
| Estimator | 1.76 | +0.01 | 1.86 |

*Table 1. Line height, held out; "real mix" (post hoc) reweights to real hidden counts.*

**The test I wrote down first.** The estimator beats the fill-in by 1.77 m (95% CI 1.58 to 1.92), in 20 of 20
matches, clearing the 0.76 m bar (a quarter of the between-team spread) I'd set in advance.

- The gain is all in the middle third (2.34 m). In the own third I can't detect one: −0.01 m (CI −0.12 to +0.11).
- With nobody hidden, the fill-in is exact and the estimator is about 0.5 m worse.

Everything below was checked afterwards.

- At the real hidden mix the gap is 1.56 m (CI 1.30 to 1.76); in the own third, still nothing.
- Averaged over each team, visible-only is 3.47 m out, more than the 3.03 m between-team spread; all 13 come out 1.7
  to 4.8 m too high, though the order mostly holds.
- **Big misses:** off by over 10 m on 0.2% of frames (estimator), 3.1% (fill-in), 14.6% (visible
  only).
- **Against SkillCorner's fill** (34,879 real frames with someone hidden; agreement, not accuracy): the estimator's
  line averages 0.31 m deeper (RMSD 3.09 m), visible-only 3.95 m higher (RMSD 7.25 m).

## What to do with it

With the ball in the own or middle third, don't average a visible-only line height. Fill hidden defenders at
their role's usual spot: the error of 13 team averages falls from 3.47 to 0.55 m (post hoc). Use the estimator in the middle
third with a defender hidden (chosen after the results). To test your own metric:

```python
import numpy as np
from visible_shape import Frames, in_view, evaluate
views = np.stack([in_view(np.c_[a[i], b[i]], cams[i]) for i in range(len(a))])
res = evaluate(my_metric, Frames(a=a, b=b), views)   # my_metric(a, b, visible)
print(res['rmse']['V'], res['bias']['V'])            # full example: docs/USAGE_SNIPPET.md
```

## What I'm not claiming

- **Nothing about the attacking third.** Only 3.3% of frames there show every defender.
- **Nothing about how accurate SkillCorner's own fill is.**
- **The test frames aren't typical:** mostly compact shapes or wide shots. Reweighting fixes hidden
  counts, not that, so real errors are probably larger, especially in the own third.
- A player inside the camera's footprint counts as seen, though some go undetected; each frame's mask is
  independent.
- Only 20 matches and 13 teams (with each team left out in turn, the gain is still 1.76 m).

## How I checked it

I pre-registered the plan (`VISIBLE_SHAPE_SCOPE.md`, written 2026-10-09) before the analysis. A separate AI agent, given only the plan and its recorded
resolutions, rebuilt the analysis and matched the headline numbers.

**One correction after the results.** 741 frames just after half-time had the pitch flipped (16 test frames); a rule
written before re-running now drops them. The registered result barely moved (1.67 to 1.77 m); the real-mix gap
went from 0.70 m, under the bar, to 1.56 m, mostly from 80 flipped test pairs the reweighting counts about
four times. Sources and the full correction:
[docs/CLAIMS.md](docs/CLAIMS.md).

## Reproduce

```
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
python scripts/acquire_data.py
python -I scripts/visible_shape.py
python -m pytest -q
python scripts/visible_shape_media.py --explorer && cd explorer && npm install && npm run dev
```

Python 3.12 and 3.14; download 2 minutes, run 7 to 25 minutes. The explorer (`explorer/`, every held-out frame) and
video reuse my GameVibe pitch drawing (MIT), credited in source headers.
