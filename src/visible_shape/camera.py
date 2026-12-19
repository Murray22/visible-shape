"""Camera visibility: which players fall inside a camera's ground footprint, and donor views.

A broadcast-tracking frame only "sees" the players inside the camera's projected ground polygon.  The masking trick
takes a frame where every player is known (a full-view frame) and lays over it the camera footprint of another frame
(a donor) with the ball in about the same place, so the hidden set is one a real camera would have produced.

Coordinates: whatever frame the polygons are in; points and polygons must share it.  Arrays in, arrays out; nothing
here reads data.
"""
import numpy as np


def points_in_polygons(px, py, polys):
    """Batch point-in-polygon.

    px, py : (n, P) point coordinates (row i is tested against polygon i).
    polys  : (n, 2V) one polygon per row, vertices flattened as x0, y0, x1, y1, ... (V >= 3, in order around the polygon).
    Returns bool (n, P).

    Even-odd crossing rule with a horizontal ray, half-open on the boundary: for an axis-aligned rectangle a point on the
    left or bottom edge counts as inside, a point on the right or top edge as outside.
    """
    # copied from fresh_eyes/probes/p28_hidden_patterns.py:inpoly (generalised from 4 to V vertices; identical for V = 4)
    px = np.asarray(px); py = np.asarray(py); polys = np.asarray(polys)
    x = polys[:, 0::2]; y = polys[:, 1::2]; nv = x.shape[1]; ins = np.zeros(px.shape, bool)
    for i in range(nv):
        j = (i + nv - 1) % nv
        xi, yi, xj, yj = x[:, i:i + 1], y[:, i:i + 1], x[:, j:j + 1], y[:, j:j + 1]
        ins ^= ((yi > py) != (yj > py)) & (px < (xj - xi) * (py - yi) / (yj - yi + 1e-12) + xi)
    return ins


def in_view(xy, polygon):
    """Which points lie inside one camera ground polygon.

    xy      : (m, 2) player positions.
    polygon : (V, 2) polygon vertices in order (the SkillCorner footprint has V = 4).
    Returns bool (m,).  Boundary rule as in points_in_polygons.
    """
    xy = np.asarray(xy, float)
    poly = np.asarray(polygon, float).reshape(1, -1)
    return points_in_polygons(xy[None, :, 0], xy[None, :, 1], poly)[0]


def donor_candidates(target_ball, target_match, donor_ball, donor_match, radius, eligible=None, chunk=200):
    """For each target frame: indices of eligible donors whose ball lies within `radius` (Euclidean) of the target's ball,
    from a different match than the target's own.

    target_ball (n, 2), target_match (n,), donor_ball (m, 2), donor_match (m,): ball positions and match labels (any
    comparable labels).  eligible: optional bool (m,).  Returns a list of n sorted index arrays into the donor arrays.
    """
    # copied from scripts/visible_shape.py:candidates (2026-11-18 run), arrays passed in instead of read from globals
    target_ball = np.asarray(target_ball); donor_ball = np.asarray(donor_ball)
    target_match = np.asarray(target_match); donor_match = np.asarray(donor_match)
    n = len(target_ball)
    eligible = np.ones(len(donor_ball), bool) if eligible is None else np.asarray(eligible, bool)
    ix = np.flatnonzero(eligible); da = donor_ball[ix, 0]; db = donor_ball[ix, 1]; dm = donor_match[ix]; out = []
    for lo in range(0, n, chunk):
        sl = slice(lo, min(n, lo + chunk))
        d = np.hypot(target_ball[sl, 0][:, None] - da[None, :], target_ball[sl, 1][:, None] - db[None, :])
        d[target_match[sl][:, None] == dm[None, :]] = np.inf
        for row in d:
            out.append(ix[np.flatnonzero(row <= radius)])
    return out


def pick_donors(candidates, target_ball, target_match, target_key, donor_ball, donor_match, *, k=5, seed, tag=0,
                allowed=None, min_candidates=20):
    """Draw k donors per target frame, deterministically.

    candidates : list (one per target) from donor_candidates.
    target_key : (n, 2) ints, e.g. (match id, frame number); with `seed` and `tag` it seeds each frame's own generator,
                 numpy default_rng([seed, key0, key1, tag]), so a frame's draw does not depend on which other frames are
                 drawn or in what order.
    allowed    : optional bool (m,) further restricting the donors (e.g. excluding held-out matches).
    If fewer than `min_candidates` allowed donors are within the radius, the `min_candidates` nearest allowed donors from
    other matches are used instead (sorted by index).  Draws are with replacement.
    Returns (picks (n, k) donor indices, number of frames that used the nearest-donor fallback).
    """
    # copied from scripts/visible_shape.py:draw_vis (pick part), arrays passed in instead of read from globals
    target_ball = np.asarray(target_ball); donor_ball = np.asarray(donor_ball)
    target_match = np.asarray(target_match); donor_match = np.asarray(donor_match); target_key = np.asarray(target_key)
    allowed = np.ones(len(donor_ball), bool) if allowed is None else np.asarray(allowed, bool)
    picks = np.zeros((len(candidates), k), int); nfb = 0
    for n, c in enumerate(candidates):
        c = c[allowed[c]]
        if len(c) < min_candidates:
            nfb += 1
            d = np.hypot(target_ball[n, 0] - donor_ball[:, 0], target_ball[n, 1] - donor_ball[:, 1])
            d[(~allowed) | (donor_match == target_match[n])] = np.inf
            c = np.sort(np.argsort(d, kind='stable')[:min_candidates])
        rng = np.random.default_rng([seed, int(target_key[n, 0]), int(target_key[n, 1]), int(tag)])
        picks[n] = c[rng.choice(len(c), size=k, replace=True)]
    return picks, nfb


def donor_views(target_x, target_y, donor_polys, picks):
    """Visibility of every target player under each picked donor's camera polygon.

    target_x, target_y : (n, P) player positions in the polygons' coordinate frame.
    donor_polys        : (m, 2V) donor camera polygons (flattened as in points_in_polygons).
    picks              : (n, k) donor indices (pick_donors).
    Returns bool (n, k, P): True = the player is inside that donor's view (visible).
    """
    target_x = np.asarray(target_x); target_y = np.asarray(target_y); picks = np.asarray(picks)
    n, k = picks.shape
    polys = np.asarray(donor_polys)[picks.reshape(-1)]
    ins = points_in_polygons(np.repeat(target_x, k, axis=0), np.repeat(target_y, k, axis=0), polys)
    return ins.reshape(n, k, target_x.shape[1])
