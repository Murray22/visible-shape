"""The frame container the fill-in, estimator and harness take, and the canonical coordinate frame."""
from dataclasses import dataclass, fields
from typing import Optional

import numpy as np


@dataclass
class Frames:
    """n frames of one defending unit with P player slots each (P = 10 outfield players in the run).

    a, b   : (n, P) canonical positions: a = metres from the own goal line (larger = higher), b = lateral metres.
    role   : (n, P) int role index per slot (e.g. an index into a list of role acronyms; -1 = unknown).
    group  : (n, P) int position group per slot, 0 .. n_groups - 1 (-1 = unknown).
    ball_a, ball_b : (n,) ball position in the same frame.
    cell   : (n,) int ball cell (see visible_shape.fillin.ball_cell).
    Only a and b are needed for the visible-only measure; fill-in and the estimator need the rest.
    """
    a: np.ndarray
    b: np.ndarray
    role: Optional[np.ndarray] = None
    group: Optional[np.ndarray] = None
    ball_a: Optional[np.ndarray] = None
    ball_b: Optional[np.ndarray] = None
    cell: Optional[np.ndarray] = None

    def __len__(self):
        return len(self.a)

    def take(self, idx):
        """The frames at idx (fancy index or bool mask), as a new Frames."""
        return Frames(**{f.name: (None if getattr(self, f.name) is None else getattr(self, f.name)[idx]) for f in fields(self)})

    def missing(self, names):
        return [n for n in names if getattr(self, n) is None]


def canonical(x, y, own_goal_x):
    """Pitch coordinates -> canonical (a, b) for the defending team whose own goal line is at x = own_goal_x (+L/2 or
    -L/2, per frame or scalar).  The frame is rotated 180 degrees when the own goal is at -L/2, so left and right stay
    the team's own left and right.  a = |own_goal_x| - g x, b = g y with g = sign(own_goal_x)."""
    g = np.sign(np.asarray(own_goal_x, float))
    if np.ndim(g) == 1 and np.ndim(x) == 2:
        g = g[:, None]
    return np.abs(np.asarray(own_goal_x, float)).reshape(np.shape(g)) - g * np.asarray(x, float), g * np.asarray(y, float)
