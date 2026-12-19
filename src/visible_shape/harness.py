"""The masking harness: how wrong is a shape metric when the camera hides players, and how much do fill-in and the
estimator recover?  Any metric fn(a, b, visible) -> (n,) can be scored, not just line height."""
import numpy as np

from .estimator import LAMBDAS, VisibleShapeModel
from .fillin import role_group_map

METHODS = ('V', 'F', 'B', 'E')


def _summary(err):
    ok = np.isfinite(err)
    return (float(np.sqrt(np.mean(err[ok] ** 2))) if ok.any() else float('nan'),
            float(np.mean(err[ok])) if ok.any() else float('nan'), int((~ok).sum()))


def evaluate(metric_fn, truth_frames, views, *, truth=None, train_frames=None, train_views=None, train_truth=None,
             train_groups=None, n_roles=None, role_group=None, lams=LAMBDAS, n_cells=6, n_groups=5, min_rows=100):
    """Mask full-view frames with camera views and score a metric's error under each method.

    metric_fn    : fn(a, b, visible) -> (n,), or a dict name -> fn to score several metrics on the same masks.
    truth_frames : visible_shape.Frames of the test frames (only a and b are needed without training frames).
    views        : bool (n, K, P) or (n, P): which players each mask leaves visible (e.g. donor_views, in_view).
    truth        : optional true value per frame (array, or dict per metric); default metric_fn with everyone visible.
    train_frames, train_views, train_truth, train_groups : training frames with their own masks.  Given, the role/zone
                   fill-in (F), ball-only (B) and estimator (E) methods are fitted on them (VisibleShapeModel), and V's
                   undefined values take the training cell mean.  train_groups labels the leave-one-group-out folds that
                   choose the ridge lambda (e.g. match ids); default five folds by frame position.
    n_roles, role_group : role inventory for the fill-in fallback; default from the training frames.

    Returns, per metric (a dict of these when metric_fn is a dict): truth and n_hidden per (frame, mask) row (frame-major,
    K rows per frame), pred[method] and err[method] = pred - truth per row, rmse / bias / n_undefined per method
    (over rows with a finite error), lam (the chosen lambda, with training frames) and model.

    What it assumes:
      * truth_frames are full-view frames: every player's true position is known, so the metric on all players is
        the truth.  The error measured is the error of the masked frames, not of frames that really lost players.
      * A mask hides players by position only (inside or outside a camera polygon).  Whether the result transports to
        real broadcast frames depends on the masks: real camera footprints drawn from other frames with the ball in the
        same place (donor_views) reproduce the camera, not the game state that made it point there; check the hidden
        count of the masks against the real frames you care about.
      * Training and test frames should come from different matches (or teams) for an honest held-out error; this
        function fits on whatever it is given.
      * Positions are canonical (a = distance from own goal line, b = lateral) if the metric or the estimator's
        features rely on that; the estimator's features use a.
    """
    single = callable(metric_fn)
    metrics = {'metric': metric_fn} if single else dict(metric_fn)
    views = np.asarray(views, bool)
    if views.ndim == 2:
        views = views[:, None, :]
    n, K, P = views.shape
    a = np.asarray(truth_frames.a, float); b = np.asarray(truth_frames.b, float)
    if a.shape != (n, P):
        raise ValueError('views are %s but positions are %s' % (views.shape, a.shape))
    if truth is None:
        everyone = np.ones((n, P), bool)
        truth = {k: np.asarray(fn(a, b, everyone), float) for k, fn in metrics.items()}
    elif single:
        truth = {'metric': np.asarray(truth, float)}
    model = None
    if train_frames is None:
        A = np.repeat(a, K, axis=0); B = np.repeat(b, K, axis=0); v = views.reshape(n * K, P)
        pred = {k: dict(V=np.asarray(fn(A, B, v), float)) for k, fn in metrics.items()}
        nv = v.sum(1)
    else:
        need = ['role', 'group', 'ball_a', 'ball_b', 'cell']
        miss = train_frames.missing(need) + truth_frames.missing(need)
        if miss:
            raise ValueError('fill-in and the estimator need Frames fields %s' % sorted(set(miss)))
        tv = np.asarray(train_views, bool)
        if tv.ndim == 2:
            tv = tv[:, None, :]
        if train_truth is None:
            everyone = np.ones(np.shape(train_frames.a), bool)
            train_truth = {k: np.asarray(fn(train_frames.a, train_frames.b, everyone), float) for k, fn in metrics.items()}
        elif single:
            train_truth = {'metric': np.asarray(train_truth, float)}
        if train_groups is None:
            train_groups = np.arange(len(train_frames)) % 5
        if n_roles is None:
            n_roles = int(max(np.max(train_frames.role), np.max(truth_frames.role))) + 1
        if role_group is None:
            role_group = role_group_map(train_frames.role, train_frames.group, n_roles)
        model = VisibleShapeModel(metrics, n_roles=n_roles, role_group=role_group, lams=lams, n_cells=n_cells,
                                  n_groups=n_groups, min_rows=min_rows).fit(train_frames, tv, train_truth, train_groups)
        pred, rw = model.predict(truth_frames, views)
        nv = rw['nv']
    out = {}
    for k in metrics:
        y = np.repeat(truth[k], K)
        err = {m: pred[k][m] - y for m in pred[k]}
        s = {m: _summary(e) for m, e in err.items()}
        out[k] = dict(truth=y, n_hidden=P - nv, pred=pred[k], err=err, rmse={m: s[m][0] for m in s},
                      bias={m: s[m][1] for m in s}, n_undefined={m: s[m][2] for m in s},
                      lam=None if model is None else model.lam[k], model=model)
    return out['metric'] if single else out
