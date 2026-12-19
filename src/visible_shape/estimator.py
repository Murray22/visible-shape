"""The estimator correction (E) and the model that fits every method of the run on training frames.

Methods, per measure (all from the same masked frames):
  V  visible only: the measure on the visible players; where it is undefined (non-finite, e.g. line height with nobody
     visible) the training mean of the true measure in the frame's ball cell.
  F  role/zone fill-in: hidden players moved to their fill-in spot (visible_shape.fillin), then the measure on all.
  B  ball only: least squares of the true measure on (1, ball a, ball b, a^2, b^2, ab).
  E  estimator: F plus a ridge regression of (truth - F) on [V, F, hidden count, hidden count per position group,
     ball a, |ball b|, mean / min / max a of the visible players], lambda chosen by leave-one-group-out CV.
"""
import numpy as np

from .fillin import fill_hidden, fit_fill_table

LAMBDAS = (1e-4, 1e-3, 1e-2, 1e-1)


def ball_features(ball_a, ball_b):
    """(n, 6) quadratic ball design: 1, a, b, a^2, b^2, ab."""
    # copied from scripts/visible_shape.py:ball_feats
    return np.stack([np.ones(len(ball_a)), ball_a, ball_b, ball_a ** 2, ball_b ** 2, ball_a * ball_b], 1)


def ridge_fit(X, y, lam):
    """Ridge on standardised columns (constant columns get scale 1), centred y.  Returns (mu, scale, y mean, beta)."""
    # copied from scripts/visible_shape.py:ridge_fit
    mu = X.mean(0); s = X.std(0); s = np.where(s < 1e-12, 1.0, s); Z = (X - mu) / s; ym = y.mean(); n = len(y)
    beta = np.linalg.solve(Z.T @ Z / n + lam * np.eye(X.shape[1]), Z.T @ (y - ym) / n)
    return mu, s, ym, beta


def ridge_predict(model, X):
    # copied from scripts/visible_shape.py:ridge_pred
    mu, s, ym, beta = model
    return ym + ((X - mu) / s) @ beta


def select_lambda(X, y, groups, lams=LAMBDAS):
    """Leave-one-group-out CV: the lambda with the smallest pooled held-out SSE (first one on ties)."""
    # copied from scripts/visible_shape.py:Model.__init__ (inner CV)
    best = None
    ug = np.unique(groups)
    for lam in lams:
        sse = 0.0
        for g in ug:
            te = groups == g; mod = ridge_fit(X[~te], y[~te], lam); sse += ((y[te] - ridge_predict(mod, X[te])) ** 2).sum()
        if best is None or sse < best[0]:
            best = (sse, lam)
    return best[1]


def estimator_features(a, visible, group, ball_a, ball_b, n_groups=5):
    """(n, 1 + n_groups + 5) features shared by every measure: hidden count, hidden count per position group, ball a,
    |ball b|, mean / min / max a of the visible players (ball a when nobody is visible)."""
    # copied from scripts/visible_shape.py:rows_for (common features)
    nv = visible.sum(1)
    gh = np.stack([((~visible) & (group == g)).sum(1) for g in range(n_groups)], 1)
    mean_a = np.where(nv > 0, (a * visible).sum(1) / np.maximum(nv, 1), ball_a)
    min_a = np.where(nv > 0, np.where(visible, a, np.inf).min(1), ball_a)
    max_a = np.where(nv > 0, np.where(visible, a, -np.inf).max(1), ball_a)
    return np.column_stack([a.shape[1] - nv, gh, ball_a, np.abs(ball_b), mean_a, min_a, max_a])


class VisibleShapeModel:
    """Fit V's fallback, the F table, B and E on masked training frames; predict all four on masked test frames.

    metrics   : dict name -> fn(a, b, visible) -> (n,)  (e.g. visible_shape.measures.METRICS).
    n_roles   : number of role indices; role_group: role -> position group (visible_shape.fillin.role_group_map).
    Frames need every field (a, b, role, group, ball_a, ball_b, cell).  views are bool (n, K, P): K masks per frame.
    """

    def __init__(self, metrics, *, n_roles, role_group, lams=LAMBDAS, n_cells=6, n_groups=5, min_rows=100):
        self.metrics = dict(metrics); self.n_roles = n_roles; self.role_group = role_group
        self.lams = list(lams); self.n_cells = n_cells; self.n_groups = n_groups; self.min_rows = min_rows

    def fit(self, frames, views, truth, groups):
        """frames: training Frames; views (n, K, P); truth: dict name -> (n,) true measure; groups (n,): CV groups for
        lambda (e.g. match).  Returns self."""
        # copied from scripts/visible_shape.py:Model.__init__, arrays passed in instead of read from globals
        self.table = fit_fill_table(frames.a, frames.b, frames.role, frames.group, frames.cell, n_roles=self.n_roles,
                                    role_group=self.role_group, n_cells=self.n_cells, n_groups=self.n_groups,
                                    min_rows=self.min_rows)
        self.cellmean = {k: np.array([truth[k][frames.cell == c].mean() for c in range(self.n_cells)]) for k in self.metrics}
        Xb = ball_features(frames.ball_a, frames.ball_b)
        self.ball_coef = {k: np.linalg.lstsq(Xb, truth[k], rcond=None)[0] for k in self.metrics}
        rw = self.rows(frames, views)
        K = views.shape[1]
        grp = np.repeat(groups, K); self.lam = {}; self.coef = {}
        for k in self.metrics:
            y_full = np.repeat(truth[k], K); Fk = rw['F'][k]
            X = np.column_stack([rw['V'][k], Fk, rw['common']]); y = y_full - Fk
            self.lam[k] = select_lambda(X, y, grp, self.lams)
            self.coef[k] = ridge_fit(X, y, self.lam[k])
        return self

    def rows(self, frames, views):
        """Per (frame, mask) rows: V and F per measure, the shared features, visible count."""
        # copied from scripts/visible_shape.py:rows_for
        n, K, P = views.shape
        A = np.repeat(frames.a, K, axis=0); B = np.repeat(frames.b, K, axis=0); v = views.reshape(n * K, P)
        AC = np.repeat(frames.role, K, axis=0); GR = np.repeat(frames.group, K, axis=0); cl = np.repeat(frames.cell, K)
        ba = np.repeat(frames.ball_a, K); bb = np.repeat(frames.ball_b, K)
        Fa, Fb = fill_hidden(A, B, v, AC, cl, self.table)
        nv = v.sum(1)
        Vm = {k: fn(A, B, v) for k, fn in self.metrics.items()}
        Fm = {k: fn(Fa, Fb, np.ones_like(v)) for k, fn in self.metrics.items()}
        for k in self.metrics:
            Vm[k] = np.where(np.isfinite(Vm[k]), Vm[k], self.cellmean[k][cl])
        common = estimator_features(A, v, GR, ba, bb, self.n_groups)
        return dict(V=Vm, F=Fm, common=common, nv=nv, ba=ba, bb=bb, n=n)

    def predict(self, frames, views):
        """Returns (pred, rows): pred[name] = dict(V=, F=, B=, E=) each (n * K,), rows as in rows()."""
        # copied from scripts/visible_shape.py:Model.predict
        rw = self.rows(frames, views); out = {}; K = views.shape[1]
        Xb = ball_features(frames.ball_a, frames.ball_b)
        for k in self.metrics:
            Fk = rw['F'][k]; X = np.column_stack([rw['V'][k], Fk, rw['common']])
            Bk = np.repeat(Xb @ self.ball_coef[k], K)
            out[k] = dict(V=rw['V'][k], F=Fk, B=Bk, E=Fk + ridge_predict(self.coef[k], X))
        return out, rw
