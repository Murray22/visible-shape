"""Orientation guard for VISIBLE_SHAPE (spec flaw note of 2026-11-18 in VISIBLE_SHAPE_SCOPE.md).

Some phases_of_play rows labelled period 1 run into period-2 tracking frames.  The canonical frame takes g from the phase's
attacking_side, so those frames are mirrored after the teams switch ends.  Modes (environment VISIBLE_SHAPE_ORIENTATION):
  exclude     (default, the fix rule) drop every frame whose phase period differs from its tracking period
  goalkeeper  (sensitivity) keep those frames, oriented by the goalkeepers: g = sign of the defending goalkeeper's listed x,
              else minus the sign of the attacking goalkeeper's; frames with neither goalkeeper listed are dropped
  phase       the original, pre-registered definition (reproduces the 2026-10-09 run)
Works on the per-match frame dicts of visible_shape.skillcorner.build_defending_frames.
"""
# copied from scripts/visible_shape_orientation.py (2026-11-18), which now re-exports this module
import csv
import os
import warnings

import numpy as np

MODES = ('exclude', 'goalkeeper', 'phase')
ENV = 'VISIBLE_SHAPE_ORIENTATION'


class OrientationError(AssertionError):
    pass


def mode_from_env(environ=None):
    environ = os.environ if environ is None else environ
    mode = environ.get(ENV, 'exclude')
    if mode not in MODES:
        raise ValueError('%s=%r; expected one of %s' % (ENV, mode, ', '.join(MODES)))
    return mode


def phase_periods(src, mid):
    """period of every phases_of_play row, in file order (the row index p25 stores as 'phase')."""
    with open(f'{src}/matches/{mid}/{mid}_phases_of_play.csv') as f:
        return np.array([int(r['period']) for r in csv.DictReader(f)])


def goalkeeper_side(d, r):
    """Per frame of r: +1 / -1 for the end the defending team's own goal is at (sign of x), from the goalkeepers' listed x;
    0 if neither goalkeeper is listed.  d is visible_shape.skillcorner.dense(mid) for the same match."""
    row = np.searchsorted(d['frames'], r['fidx'])
    if not (d['frames'][row] == r['fidx']).all():
        raise OrientationError('frame lookup failed')
    out = np.zeros(len(row), int)
    for defside in (1, 2):
        s = r['side'] == defside
        if not s.any():
            continue
        rr = row[s]

        def gx(team):
            cols = np.flatnonzero((d['side'] == team) & (d['role'] == 'Other'))
            if cols.size == 0:
                return np.full(len(rr), np.nan)
            X = d['X'][rr][:, cols]
            listed = (d['D'][rr][:, cols] >= 0) & d['on'][rr][:, cols] & np.isfinite(X)
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                return np.nanmedian(np.where(listed, X, np.nan), axis=1)
        xd, xa = gx(defside), gx(3 - defside)
        out[s] = np.where(np.isfinite(xd), np.sign(xd), np.where(np.isfinite(xa), -np.sign(xa), 0)).astype(int)
    return out


def apply(r, phase_period, mode, gk=None):
    """Return (r', info).  phase_period: the phase row's period per frame of r; r['period'] is the tracking period."""
    if mode not in MODES:
        raise ValueError('unknown orientation mode %r' % mode)
    n = len(r['fidx'])
    mis = np.asarray(phase_period) != np.asarray(r['period'])
    if mode == 'phase':
        return {k: v for k, v in r.items()}, dict(dropped=0, flipped=0, kept_mismatch=int(mis.sum()))
    if mode == 'exclude':
        keep = ~mis
        out = {k: (v[keep] if hasattr(v, '__len__') and len(v) == n else v) for k, v in r.items()}
        return out, dict(dropped=int(mis.sum()), flipped=0, kept_mismatch=0)
    gk = np.asarray(gk)
    drop = mis & (gk == 0)
    flip = mis & (gk != 0) & (gk != r['g'])
    keep = ~drop
    out = {}
    for k, v in r.items():
        out[k] = np.array(v, copy=True) if hasattr(v, '__len__') and len(v) == n else v
    L = np.asarray(r['L'], float)
    if flip.any():
        out['A'][flip] = L[flip][:, None] - out['A'][flip]
        out['B'][flip] = -out['B'][flip]
        out['ba'][flip] = L[flip] - out['ba'][flip]
        out['bb'][flip] = -out['bb'][flip]
        if 'poly' in out:
            out['poly'][flip] = -out['poly'][flip]
        out['g'][flip] = -out['g'][flip]
    out = {k: (v[keep] if hasattr(v, '__len__') and len(v) == n else v) for k, v in out.items()}
    return out, dict(dropped=int(drop.sum()), flipped=int(flip.sum()), kept_mismatch=int((mis & keep & ~flip).sum()))


def assert_oriented(phase_period, tracking_period, label):
    """Gate for the fix rule: no frame may sit in a phase row of another period."""
    bad = int((np.asarray(phase_period) != np.asarray(tracking_period)).sum())
    if bad:
        raise OrientationError('%s: %d frames whose phase period differs from the tracking period' % (label, bad))


def assert_goalkeeper_oriented(g, gk, phase_period, tracking_period, label):
    """Gate for the sensitivity: every frame across half-time is oriented as its goalkeepers say."""
    mis = np.asarray(phase_period) != np.asarray(tracking_period)
    bad = int((mis & ((np.asarray(gk) == 0) | (np.asarray(gk) != np.asarray(g)))).sum())
    if bad:
        raise OrientationError('%s: %d frames across half-time not oriented by the goalkeepers' % (label, bad))
