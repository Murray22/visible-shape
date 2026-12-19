"""Shape measures of a defending unit, on the visible players only or on all of them.

Coordinates are the canonical frame (see visible_shape.frames.canonical): `a` = metres from the defending team's own goal
line (larger = higher up the pitch), `b` = lateral metres.  Arrays are (n frames, P players); `visible` is a bool mask
of the same shape (None = everyone visible).  Every measure here has the metric signature the harness expects,
fn(a, b, visible) -> (n,), through METRICS.
"""
import numpy as np


def _vis(a, visible):
    return np.ones(np.shape(a), bool) if visible is None else np.asarray(visible, bool)


def line_height(a, visible=None, k=4):
    """Mean distance from the own goal line of the deepest k visible players (k = 4: the back line of the ten outfield
    players).  Uses the visible players only: with fewer than k visible it averages those there are; NaN if none."""
    # copied from scripts/visible_shape.py:meas, 'LH' branch
    vis = _vis(a, visible); nv = vis.sum(1)
    Aw = np.sort(np.where(vis, a, np.inf), axis=1)[:, :k]; ok = np.isfinite(Aw)
    return np.where(nv > 0, np.where(ok, Aw, 0).sum(1) / np.maximum(ok.sum(1), 1), np.nan)


def width(b, visible=None):
    """Lateral spread, max b - min b over the visible players; 0 with fewer than two visible."""
    # copied from scripts/visible_shape.py:meas, 'W' branch
    vis = _vis(b, visible); nv = vis.sum(1)
    return np.where(nv >= 2, np.where(vis, b, -np.inf).max(1) - np.where(vis, b, np.inf).min(1), 0.0)


def depth(a, visible=None):
    """Team length, max a - min a over the visible players; 0 with fewer than two visible."""
    # copied from scripts/visible_shape.py:meas, 'DP' branch
    vis = _vis(a, visible); nv = vis.sum(1)
    return np.where(nv >= 2, np.where(vis, a, -np.inf).max(1) - np.where(vis, a, np.inf).min(1), 0.0)


def hull_area(pts):
    """Convex hull area of a (m, 2) point set (monotone chain + shoelace); 0 for collinear points."""
    # copied from fresh_eyes/probes/p29_measure_scale.py:hull_area
    p = sorted(map(tuple, pts))

    def half(P):
        h = []
        for q in P:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(q)
        return h
    lo = half(p); up = half(p[::-1]); hh = lo[:-1] + up[:-1]
    x = np.array([q[0] for q in hh]); y = np.array([q[1] for q in hh])
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def area(a, b, visible=None):
    """Convex hull area (m2) of the visible players; 0 with fewer than three visible."""
    # copied from scripts/visible_shape.py:meas, 'AREA' branch
    vis = _vis(a, visible); nv = vis.sum(1)
    ar = np.zeros(len(a))
    for i in np.flatnonzero(nv >= 3):
        v = vis[i]; ar[i] = hull_area(np.stack([a[i][v], b[i][v]], 1))
    return ar


# name -> metric fn(a, b, visible) -> (n,).  The run's four measures.
METRICS = {
    'LH': lambda a, b, visible=None: line_height(a, visible),
    'W': lambda a, b, visible=None: width(b, visible),
    'DP': lambda a, b, visible=None: depth(a, visible),
    'AREA': lambda a, b, visible=None: area(a, b, visible),
}


def shape_measures(a, b, visible, which=('LH', 'W', 'DP', 'AREA')):
    """The named measures of the visible set: dict name -> (n,)."""
    return {k: METRICS[k](a, b, visible) for k in which}


def full_measures(a, b):
    """The four measures with every player visible (the truth on a full-view frame)."""
    # copied from fresh_eyes/probes/p29_measure_scale.py:measures
    As = np.sort(a, axis=1)
    LH = As[:, :4].mean(1); W = b.max(1) - b.min(1); DP = a.max(1) - a.min(1)
    AR = np.array([hull_area(np.stack([x, y], 1)) for x, y in zip(a, b)])
    return dict(LH=LH, W=W, DP=DP, AREA=AR)


def variance_components(vals, grp, sub):
    """One-way unbalanced variance components on unit means: grp = team, units = sub (team-match) means.
    Returns (var between teams, var within team at the team-match level, ICC(1), team means, team-match means)."""
    # copied from fresh_eyes/probes/p29_measure_scale.py:anova
    df = {}
    for v, g, s in zip(vals, grp, sub):
        df.setdefault((g, s), []).append(v)
    tm = {k: np.mean(v) for k, v in df.items()}
    teams = sorted(set(k[0] for k in tm)); ng = {t: sum(1 for k in tm if k[0] == t) for t in teams}
    N = len(tm); k_ = len(teams)
    gm = np.mean(list(tm.values()))
    tmean = {t: np.mean([v for k, v in tm.items() if k[0] == t]) for t in teams}
    ssb = sum(ng[t] * (tmean[t] - gm) ** 2 for t in teams); ssw = sum((v - tmean[k[0]]) ** 2 for k, v in tm.items())
    msb = ssb / (k_ - 1); msw = ssw / (N - k_)
    n0 = (N - sum(n ** 2 for n in ng.values()) / N) / (k_ - 1)
    vb = max(0.0, (msb - msw) / n0)
    return vb, msw, vb / (vb + msw), np.array([tmean[t] for t in teams]), np.array(list(tm.values()))
