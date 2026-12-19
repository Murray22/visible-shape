"""Unit tests of the visible_shape package on small synthetic frames with hand-computed answers (no data needed).
Each test feeds the case its function exists to get right; the handoff report lists the planted bugs each one caught."""
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from visible_shape import (Frames, METRICS, area, canonical, depth, donor_candidates, donor_views, evaluate,
                           fill_hidden, fit_fill_table, in_view, line_height, pick_donors, role_group_map, width)

REPO = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------- measures
def test_line_height_on_a_hand_built_back_line():
    a = np.array([[30., 5., 45., 12., 20., 10., 25., 15., 40., 35.]])      # deepest four: 5, 10, 12, 15
    assert line_height(a)[0] == pytest.approx(10.5)
    vis = np.ones_like(a, bool); vis[0, 1] = False                          # hide the deepest (5): 10, 12, 15, 20
    assert line_height(a, vis)[0] == pytest.approx(14.25)
    two = np.zeros_like(a, bool); two[0, [2, 8]] = True                     # only 45 and 40 visible: their mean
    assert line_height(a, two)[0] == pytest.approx(42.5)
    assert np.isnan(line_height(a, np.zeros_like(a, bool))[0])              # nobody visible: undefined
    assert line_height(a, k=2)[0] == pytest.approx(7.5)


def test_width_depth_area_and_their_too_few_rules():
    a = np.array([[0., 1., 1., 0.]]); b = np.array([[0., 0., 1., 1.]])     # unit square
    assert width(b)[0] == 1.0 and depth(a)[0] == 1.0 and area(a, b)[0] == pytest.approx(1.0)
    one = np.array([[True, False, False, False]])
    assert width(b, one)[0] == 0.0 and depth(a, one)[0] == 0.0
    three = np.array([[True, True, True, False]])
    assert area(a, b, three)[0] == pytest.approx(0.5) and area(a, b, np.array([[True, True, False, False]]))[0] == 0.0
    assert set(METRICS) == {'LH', 'W', 'DP', 'AREA'}


def test_canonical_puts_the_own_goal_line_at_a_zero_from_either_end():
    a, b = canonical(np.array([50.0, 40.0]), np.array([3.0, -3.0]), 52.5)          # own goal at +52.5
    assert np.allclose(a, [2.5, 12.5]) and np.allclose(b, [3.0, -3.0])
    a, b = canonical(np.array([-50.0, -40.0]), np.array([3.0, -3.0]), -52.5)        # own goal at -52.5: rotated 180 degrees
    assert np.allclose(a, [2.5, 12.5]) and np.allclose(b, [-3.0, 3.0])


# ---------------------------------------------------------------- camera
SQUARE = np.array([[0., 0.], [10., 0.], [10., 10.], [0., 10.]])


def test_in_view_square_inside_outside_and_edges():
    pts = np.array([[5, 5], [11, 5], [-1, 5], [5, 11], [5, -1],     # inside, then outside on every side
                    [0, 5], [5, 0],                                  # left and bottom edges: inside (half-open rule)
                    [10, 5], [5, 10]], float)                        # right and top edges: outside
    want = [True, False, False, False, False, True, True, False, False]
    assert in_view(pts, SQUARE).tolist() == want
    assert in_view(pts, SQUARE[::-1]).tolist() == want              # vertex order does not matter
    wide = np.array([[0., 0.], [20., 0.], [20., 10.], [0., 10.]])
    assert in_view(np.array([[15., 5.], [5., 15.]]), wide).tolist() == [True, False]   # x is x, y is y


def test_donor_candidates_respect_radius_and_exclude_the_own_match():
    target_ball = np.array([[0., 0.]]); target_match = np.array([1])
    donor_ball = np.array([[1., 0.], [0., 2.9], [3.1, 0.], [0.5, 0.5]]); donor_match = np.array([2, 3, 2, 1])
    c = donor_candidates(target_ball, target_match, donor_ball, donor_match, 3.0)
    assert c[0].tolist() == [0, 1]                                   # 2 is too far, 3 is the frame's own match
    c = donor_candidates(target_ball, target_match, donor_ball, donor_match, 3.0, eligible=np.array([False, True, True, True]))
    assert c[0].tolist() == [1]


def test_pick_donors_is_seeded_per_frame_and_falls_back_to_the_nearest():
    donor_ball = np.c_[np.arange(30.0), np.zeros(30)]; donor_match = np.repeat([7, 8, 9], 10)
    tb = np.array([[0., 0.], [20., 0.]]); tm = np.array([1, 1]); key = np.array([[1, 100], [1, 200]])
    cands = donor_candidates(tb, tm, donor_ball, donor_match, 30.0)
    p, nfb = pick_donors(cands, tb, tm, key, donor_ball, donor_match, k=5, seed=42, tag=3)
    q, _ = pick_donors(cands[::-1], tb[::-1], tm[::-1], key[::-1], donor_ball, donor_match, k=5, seed=42, tag=3)
    assert nfb == 0 and np.array_equal(p, q[::-1])                   # a frame's draw does not depend on the others
    want = cands[0][np.random.default_rng([42, 1, 100, 3]).choice(len(cands[0]), size=5, replace=True)]
    assert p[0].tolist() == want.tolist()
    # only 2 donors within 1 m of ball 0, both from match 7, which is not allowed: the 20 nearest allowed donors instead
    cands = donor_candidates(tb[:1], tm[:1], donor_ball, donor_match, 1.0)
    allowed = donor_match != 7
    p, nfb = pick_donors(cands, tb[:1], tm[:1], key[:1], donor_ball, donor_match, k=50, seed=1, allowed=allowed)
    assert nfb == 1 and set(p[0].tolist()) <= set(range(10, 30)) and not (donor_match[p[0]] == 7).any()


def test_donor_views_apply_each_picked_polygon():
    polys = np.array([SQUARE.ravel(), (SQUARE + 20).ravel()])
    x = np.array([[5., 25.], [25., 5.]]); y = x.copy()              # two frames, two players each
    vis = donor_views(x, y, polys, np.array([[0, 1, 0], [1, 1, 0]]))
    assert vis.shape == (2, 3, 2)
    assert vis[0].tolist() == [[True, False], [False, True], [True, False]]
    assert vis[1].tolist() == [[True, False], [True, False], [False, True]]


# ---------------------------------------------------------------- fill-in
def _fill_training():
    # slot 0: role 0 (group 0), a = 1, 2, 3 in cell 0 and 10 in cell 1; slot 1: role 1 (group 1) at a = 20 throughout
    a = np.array([[1., 20.], [2., 20.], [3., 20.], [10., 20.]]); b = a / 10
    role = np.array([[0, 1]] * 4); group = np.array([[0, 1]] * 4); cell = np.array([0, 0, 0, 1])
    return a, b, role, group, cell


def test_fill_table_value_and_its_fallback_chain():
    a, b, role, group, cell = _fill_training()
    t = fit_fill_table(a, b, role, group, cell, n_roles=4, role_group={0: 0, 1: 1, 2: 1}, n_cells=2, min_rows=3)
    assert t.a[0, 0] == pytest.approx(2.0) and t.b[0, 0] == pytest.approx(0.2)   # (role, cell) mean: 3 rows >= min_rows
    assert t.a[0, 1] == pytest.approx(4.0)                                      # 1 row < min_rows: role mean (1+2+3+10)/4
    assert t.a[1].tolist() == [20.0, 20.0]
    assert t.a[2].tolist() == [20.0, 20.0]                                      # role unseen: its group's mean
    assert np.isnan(t.a[3]).all()                                               # unseen and no group: no spot
    fa, fb = fill_hidden(np.array([[99., 7.], [99., 7.]]), np.array([[9., .7], [9., .7]]),
                         np.array([[False, True], [False, True]]), np.array([[2, 0], [-1, 0]]), np.array([1, 0]), t)
    assert fa.tolist() == [[20.0, 7.0], [2.0, 7.0]] and np.allclose(fb, [[2.0, 0.7], [0.2, 0.7]])   # role -1 takes row 0
    assert role_group_map(role, group, 4) == {0: 0, 1: 1}


# ---------------------------------------------------------------- harness
def centroid_depth(a, b, visible):
    n = visible.sum(1)
    return np.where(n > 0, (a * visible).sum(1) / np.maximum(n, 1), np.nan)


def test_harness_reproduces_a_hand_computed_error():
    a = np.array([[10., 20., 30.], [5., 15., 70.]]); b = np.zeros_like(a)           # true centroid depths 20 and 30
    views = np.array([[[1, 1, 0], [0, 1, 1]], [[1, 0, 0], [0, 0, 0]]], bool)      # 2 frames x 2 masks x 3 players
    res = evaluate(centroid_depth, Frames(a=a, b=b), views)
    assert res['truth'].tolist() == [20, 20, 30, 30]                                # frame-major rows
    assert res['pred']['V'][:3].tolist() == [15, 25, 5] and np.isnan(res['pred']['V'][3])
    assert res['err']['V'][:3].tolist() == [-5, 5, -25]
    assert res['n_hidden'].tolist() == [1, 1, 2, 3]
    assert res['rmse']['V'] == pytest.approx(15.0)                                  # sqrt((25 + 25 + 625) / 3)
    assert res['bias']['V'] == pytest.approx(-25 / 3) and res['n_undefined']['V'] == 1
    two = evaluate({'c': centroid_depth, 'lh2': lambda a, b, v: line_height(a, v, k=2)}, Frames(a=a, b=b), views)
    assert two['c']['rmse']['V'] == pytest.approx(15.0)
    assert two['lh2']['err']['V'][:3].tolist() == [0, 10, -5]                       # truths 15, 15, 10


def test_harness_with_training_frames_scores_fill_in_by_hand():
    a, b, role, group, cell = _fill_training()
    ba = np.array([30., 32., 34., 36.]); bb = np.array([0., 1., -1., 2.])
    train = Frames(a=a, b=b, role=role, group=group, ball_a=ba, ball_b=bb, cell=np.zeros(4, int))
    tv = np.array([[[1, 1], [0, 1]]] * 4, bool)
    test = Frames(a=np.array([[11., 31.]]), b=np.array([[1.1, 3.1]]), role=np.array([[0, 1]]), group=np.array([[0, 1]]),
                  ball_a=np.array([33.]), ball_b=np.array([0.]), cell=np.array([0]))
    res = evaluate(centroid_depth, test, np.array([[[0, 1]]], bool), train_frames=train, train_views=tv,
                   train_groups=np.array([0, 0, 1, 1]), n_cells=1)
    # truth (11 + 31) / 2 = 21; V sees only 31; F puts the hidden role-0 player at its training mean 4 (1, 2, 3, 10:
    # under 100 rows in the cell, so the role mean) -> (4 + 31) / 2 = 17.5
    assert res['truth'].tolist() == [21.0]
    assert res['err']['V'].tolist() == [10.0] and res['err']['F'].tolist() == [pytest.approx(-3.5)]
    assert np.isfinite(res['err']['B']).all() and np.isfinite(res['err']['E']).all() and res['lam'] in (1e-4, 1e-3, 1e-2, 1e-1)
    with pytest.raises(ValueError):
        evaluate(centroid_depth, Frames(a=test.a, b=test.b), np.array([[[0, 1]]], bool), train_frames=train, train_views=tv)


# ---------------------------------------------------------------- docs/USAGE_SNIPPET.md runs as written
def test_usage_snippet_runs_on_synthetic_frames(capsys):
    text = (REPO / 'docs' / 'USAGE_SNIPPET.md').read_text()
    code = re.search(r'```python\n(.*?)```', text, re.S).group(1)
    a = np.array([[10., 20., 30., 40.], [5., 15., 25., 35.], [12., 22., 32., 42.]]); b = np.zeros_like(a)
    sq = lambda lo, hi: np.array([[lo, -5.], [hi, -5.], [hi, 5.], [lo, 5.]])
    cams = np.stack([sq(0, 25), sq(0, 100), sq(50, 60)])           # sees 10, 20 / everyone / nobody
    ns = dict(a=a, b=b, cams=cams)
    exec(compile(code, 'USAGE_SNIPPET.md', 'exec'), ns)
    res = ns['res']                                                 # errors -10, 0, undefined
    assert res['rmse']['V'] == pytest.approx(np.sqrt(50)) and res['bias']['V'] == pytest.approx(-5.0)
    assert res['n_undefined']['V'] == 1
    assert capsys.readouterr().out.split()[:3] == [str(float(np.sqrt(50.0))), '-5.0', '1']


# ---------------------------------------------------------------- importing loads nothing
def test_importing_the_package_reads_no_data(tmp_path):
    env = {k: v for k, v in os.environ.items() if not k.startswith('FOOTBALL_')}
    env.update(FOOTBALL_RAW=str(tmp_path / 'none'), FOOTBALL_CACHE_DIR=str(tmp_path / 'cache'),
               PYTHONPATH=str(REPO / 'src'))
    out = subprocess.run([sys.executable, '-c', 'import visible_shape, visible_shape.skillcorner, visible_shape.orientation; '
                          'print(visible_shape.__file__)'], cwd=tmp_path, env=env, text=True, capture_output=True)
    assert out.returncode == 0, out.stderr
    assert Path(out.stdout.strip()).resolve().is_relative_to((REPO / 'src').resolve())
    assert sorted(p.name for p in tmp_path.iterdir()) == []          # no cache dir created, nothing read
