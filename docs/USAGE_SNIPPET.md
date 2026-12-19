# Score your own shape metric with the masking harness

Install with `pip install -e .` from the repo root. You bring full-view frames (every defender's position known) as `a`, `b`
arrays of shape (frames, players): `a` = metres from the defending team's own goal line, `b` = lateral metres
(`visible_shape.canonical` converts pitch x, y). `cams` holds one camera ground polygon per frame, shape
(frames, corners, 2), taken from *other* frames with the ball in about the same place (in the repo's run that is
`donor_candidates` + `pick_donors`). The harness hides the players outside each polygon and scores the metric on the
visible players against the truth.

```python
import numpy as np
from visible_shape import Frames, in_view, evaluate

def centroid_depth(a, b, visible):          # your metric: mean depth of the visible players (NaN if none)
    n = visible.sum(1)
    return np.where(n > 0, (a * visible).sum(1) / np.maximum(n, 1), np.nan)

views = np.stack([in_view(np.c_[a[i], b[i]], cams[i]) for i in range(len(a))])   # (frames, players) visible?
res = evaluate(centroid_depth, Frames(a=a, b=b), views)
print(res['rmse']['V'], res['bias']['V'], res['n_undefined']['V'])   # error of the visible-only metric
```

With training frames (`train_frames=`, `train_views=`, and per-slot `role`, `group`, `ball_a`, `ball_b`, `cell` in
`Frames`) the same call also fits and scores the role/zone fill-in (`F`), ball-only (`B`) and estimator (`E`) methods.
`tests/test_visible_shape_api.py` runs the block above on synthetic frames, so it stays runnable.
