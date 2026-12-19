"""Orientation rule for the blind rebuild (spec flaw note of 2026-11-18 in VISIBLE_SHAPE_SCOPE.md), written for
verify/visible_shape_blind.py from the note's text.  Environment VISIBLE_SHAPE_ORIENTATION: exclude (default, the fix rule),
goalkeeper (sensitivity), phase (the original definition; reproduces the committed 2026-10-09 blind outputs)."""
import os

MODES = ('exclude', 'goalkeeper', 'phase')


def mode_from_env(environ=None):
    environ = os.environ if environ is None else environ
    mode = environ.get('VISIBLE_SHAPE_ORIENTATION', 'exclude')
    if mode not in MODES:
        raise ValueError(f'VISIBLE_SHAPE_ORIENTATION={mode!r}; expected one of {MODES}')
    return mode


def gk_sign(def_xs, att_xs):
    """+1 / -1: the end (sign of x) of the defending team's own goal from listed goalkeeper x values; 0 if none listed."""
    def med(xs):
        xs = sorted(x for x in xs if x is not None)
        if not xs:
            return None
        n = len(xs)
        return xs[n // 2] if n % 2 else 0.5 * (xs[n // 2 - 1] + xs[n // 2])
    xd, xa = med(def_xs), med(att_xs)
    if xd is not None:
        return (xd > 0) - (xd < 0)
    if xa is not None:
        return -((xa > 0) - (xa < 0))
    return 0


def frame_g(phase_period, tracking_period, g, gk, mode):
    """The g to use for one frame, or None to drop the frame."""
    if mode == 'phase' or int(phase_period) == int(tracking_period):
        return g
    if mode == 'exclude':
        return None
    if mode == 'goalkeeper':
        return None if gk == 0 else gk
    raise ValueError(mode)
