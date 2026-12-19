"""Orientation guard for VISIBLE_SHAPE (spec flaw note of 2026-11-18 in VISIBLE_SHAPE_SCOPE.md).

Moved into the package as visible_shape.orientation; this file re-exports it so existing imports by path keep working.
"""
import os
import sys

try:
    from visible_shape import orientation as _orientation
except ImportError:      # not pip-installed: use this checkout's src/ (`pip install -e .` makes this unnecessary)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))
    from visible_shape import orientation as _orientation

MODES = _orientation.MODES
ENV = _orientation.ENV
OrientationError = _orientation.OrientationError
mode_from_env = _orientation.mode_from_env
phase_periods = _orientation.phase_periods
goalkeeper_side = _orientation.goalkeeper_side
apply = _orientation.apply
assert_oriented = _orientation.assert_oriented
assert_goalkeeper_oriented = _orientation.assert_goalkeeper_oriented
