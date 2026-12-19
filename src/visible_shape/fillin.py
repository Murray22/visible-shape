"""Role / ball-zone fill-in: put each hidden player at the average spot of their role, given where the ball is.

The table is fitted on training frames where everyone is visible.  For role r and ball cell c the spot is:
  1. the mean (a, b) of role r in cell c, if the training frames have at least `min_rows` rows of r in c;
  2. else the mean (a, b) of role r over all cells;
  3. else (role r never seen in training) the mean (a, b) of r's position group over all cells (role_group maps r to
     its group); if the role has no group either, the spot stays NaN.
"""
from dataclasses import dataclass

import numpy as np


def ball_cell(ball_a, ball_b, pitch_length, lateral=11.3):
    """Ball cell 0..5: depth (0 = own third, ball_a < L/3; 1 = beyond) x 3 + lateral (0: b < -lateral, 1: |b| <= lateral,
    2: b > lateral).  The run's sample has ball_a < 2L/3, so 'beyond' is the middle third."""
    # copied from scripts/visible_shape.py:cell_of (rule R6)
    di = np.where(ball_a < pitch_length / 3, 0, 1)
    li = np.where(ball_b < -lateral, 0, np.where(ball_b <= lateral, 1, 2))
    return di * 3 + li


def role_group_map(role, group, n_roles):
    """role index -> its most frequent position group (ignoring unknown groups) over the given rows; roles never seen
    are left out."""
    # copied from scripts/visible_shape.py (ACR_GROUP)
    out = {}
    for ai in range(n_roles):
        g = group[role == ai]
        if len(g):
            out[ai] = int(np.bincount(g[g >= 0]).argmax())
    return out


@dataclass
class FillTable:
    a: np.ndarray   # (n_roles, n_cells) fill-in a per role and ball cell
    b: np.ndarray   # (n_roles, n_cells) fill-in b


def fit_fill_table(a, b, role, group, cell, *, n_roles, role_group, n_cells=6, n_groups=5, min_rows=100):
    """Fit the fill-in table on training frames.  a, b, role, group: (n, P); cell: (n,).  See the module docstring."""
    # copied from scripts/visible_shape.py:fill_table, arrays passed in instead of read from globals
    TA = np.full((n_roles, n_cells), np.nan); TB = np.full((n_roles, n_cells), np.nan)
    A = a; B = b; AC = role; GR = group; cl = cell
    CL = np.repeat(cl[:, None], A.shape[1], axis=1)
    ga = {}; gb = {}
    for g in range(n_groups):
        s = GR == g
        ga[g] = A[s].mean() if s.any() else np.nan; gb[g] = B[s].mean() if s.any() else np.nan
    for ai in range(n_roles):
        s = AC == ai
        if not s.any():
            g = role_group.get(ai)
            if g is not None:
                TA[ai, :] = ga[g]; TB[ai, :] = gb[g]
            continue
        ma, mb = A[s].mean(), B[s].mean()
        for c in range(n_cells):
            sc = s & (CL == c)
            if sc.sum() >= min_rows:
                TA[ai, c] = A[sc].mean(); TB[ai, c] = B[sc].mean()
            else:
                TA[ai, c] = ma; TB[ai, c] = mb
    return FillTable(TA, TB)


def fill_hidden(a, b, visible, role, cell, table):
    """Positions with every hidden player moved to the table's spot for (role, ball cell); visible players unchanged.
    a, b, visible, role: (n, P); cell: (n,).  A role of -1 (unknown) takes row 0 of the table, as the run did."""
    # copied from scripts/visible_shape.py:rows_for (fill-in part)
    acc = np.clip(role, 0, None)
    fa = np.where(visible, a, table.a[acc, cell[:, None]]); fb = np.where(visible, b, table.b[acc, cell[:, None]])
    return fa, fb
