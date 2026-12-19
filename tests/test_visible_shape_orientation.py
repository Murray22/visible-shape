"""Orientation guard for VISIBLE_SHAPE (spec flaw note of 2026-11-18 in VISIBLE_SHAPE_SCOPE.md).

Some phases_of_play rows labelled period 1 run into period-2 tracking frames; orienting those frames by the phase's
attacking_side mirrors them.  The fix rule drops every frame whose phase period differs from its tracking period; the
sensitivity orients them by the goalkeepers instead.  Each test feeds the guard the condition it exists to catch.
"""
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "scripts"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def guard():
    return _load("visible_shape_orientation", SCRIPTS / "visible_shape_orientation.py")


def _frames(L=105.0):
    """Four defending frames of one match: rows 1 and 3 sit in a period-1 phase row but in period-2 tracking frames."""
    return dict(
        fidx=np.array([100, 200, 300, 400]), period=np.array([1, 2, 2, 2]), phase=np.array([0, 0, 1, 0]),
        g=np.array([1, 1, -1, 1]), L=np.full(4, L),
        A=np.array([[10.0, 20.0], [30.0, 50.0], [5.0, 6.0], [40.0, np.nan]]), B=np.array([[1.0, -2.0], [3.0, 4.0], [0.0, 1.0], [2.0, 2.0]]),
        ba=np.array([20.0, 40.0, 10.0, 60.0]), bb=np.array([1.0, -5.0, 2.0, 3.0]), poly=np.arange(32, dtype=float).reshape(4, 8),
        S=np.ones((4, 2), int), team=np.array([7, 7, 8, 7]))


PHASE_PERIOD = np.array([1, 2])       # phase row 0 is labelled period 1, row 1 period 2


def test_exclude_drops_exactly_the_frames_whose_phase_period_differs(guard):
    r = _frames()
    out, info = guard.apply(r, PHASE_PERIOD[r["phase"]], "exclude")
    assert out["fidx"].tolist() == [100, 300]
    assert info["dropped"] == 2 and info["flipped"] == 0
    for k in r:                                    # every per-frame array is filtered the same way
        assert len(out[k]) == 2
    guard.assert_oriented(PHASE_PERIOD[out["phase"]], out["period"], "test")


def test_gate_fires_on_unfixed_frames(guard):
    r = _frames()
    out, _ = guard.apply(r, PHASE_PERIOD[r["phase"]], "phase")    # the original definition keeps everything
    assert out["fidx"].tolist() == [100, 200, 300, 400]
    with pytest.raises(guard.OrientationError):
        guard.assert_oriented(PHASE_PERIOD[out["phase"]], out["period"], "test")


def test_goalkeeper_mode_mirrors_mismatched_frames_and_drops_those_without_a_goalkeeper(guard):
    r = _frames()
    gk = np.array([1, -1, -1, 0])        # row 1: goalkeeper says the other end -> mirror; row 3: no goalkeeper -> drop
    out, info = guard.apply(r, PHASE_PERIOD[r["phase"]], "goalkeeper", gk=gk)
    assert out["fidx"].tolist() == [100, 200, 300]
    assert info == dict(dropped=1, flipped=1, kept_mismatch=0)
    L = 105.0
    assert out["g"].tolist() == [1, -1, -1]
    assert np.allclose(out["A"][1], [L - 30.0, L - 50.0]) and np.allclose(out["B"][1], [-3.0, -4.0])
    assert out["ba"][1] == pytest.approx(L - 40.0) and out["bb"][1] == pytest.approx(5.0)
    assert np.allclose(out["poly"][1], -np.arange(8, 16))
    assert np.allclose(out["A"][0], r["A"][0]) and np.allclose(out["A"][2], r["A"][2])   # matched rows untouched
    guard.assert_goalkeeper_oriented(out["g"], gk[[0, 1, 2]], PHASE_PERIOD[out["phase"]], out["period"], "test")
    with pytest.raises(guard.OrientationError):           # the unflipped input fails the same gate
        guard.assert_goalkeeper_oriented(r["g"][:3], gk[:3], PHASE_PERIOD[r["phase"]][:3], r["period"][:3], "test")


def test_mirroring_matches_re_deriving_from_raw_x(guard):
    """A = L/2 - g x: re-deriving with -g must equal the mirrored values."""
    L, x, y = 105.0, np.array([12.3, -40.0]), np.array([5.0, -7.5])
    g = 1
    r = dict(fidx=np.array([1, 2]), period=np.array([2, 2]), phase=np.array([0, 0]), g=np.array([g, g]), L=np.full(2, L),
             A=np.stack([L / 2 - g * x, L / 2 - g * x]), B=np.stack([g * y, g * y]), ba=L / 2 - g * x, bb=g * y,
             poly=np.zeros((2, 8)))
    out, _ = guard.apply(r, np.array([1, 1]), "goalkeeper", gk=np.array([-g, -g]))
    assert np.allclose(out["A"][0], L / 2 + g * x) and np.allclose(out["B"][0], -g * y)
    assert np.allclose(out["ba"], L / 2 + g * x) and np.allclose(out["bb"], -g * y)


def test_unknown_mode_is_refused(guard):
    r = _frames()
    with pytest.raises(ValueError):
        guard.apply(r, PHASE_PERIOD[r["phase"]], "mirror")
    with pytest.raises(ValueError):
        guard.mode_from_env({"VISIBLE_SHAPE_ORIENTATION": "Exclude"})
    assert guard.mode_from_env({}) == "exclude"


def test_blind_verifier_rule_agrees(guard):
    blind = _load("visible_shape_blind_rule", REPO / "verify" / "visible_shape_blind_orientation.py")
    for pp, tp, g, gk in [(1, 1, 1, -1), (1, 2, 1, -1), (1, 2, 1, 0), (1, 2, -1, -1), (2, 2, -1, 1)]:
        want_ex = None if pp != tp else g
        assert blind.frame_g(pp, tp, g, gk, "exclude") == want_ex
        assert blind.frame_g(pp, tp, g, gk, "phase") == g
        want_gk = g if pp == tp else (None if gk == 0 else gk)
        assert blind.frame_g(pp, tp, g, gk, "goalkeeper") == want_gk


# ---------------------------------------------------------------- the run's own frame sets, checked on the data
_CHECK = r"""
import sys, json, csv, importlib.util
sys.path.insert(0, {src!r})          # this checkout's package, installed or not
import numpy as np
from visible_shape.skillcorner import dense, source_dir
spec = importlib.util.spec_from_file_location('visible_shape_run', {scripts!r} + '/visible_shape.py')
run = importlib.util.module_from_spec(spec); spec.loader.exec_module(run)
ctx = run.load_context()
class vs: mids, SM, DN, N, ND = ctx['mids'], ctx['SM'], ctx['DN'], ctx['N'], ctx['ND']
SRC = source_dir()
def lookup(mid):
    rows = list(csv.DictReader(open(f'{{SRC}}/matches/{{mid}}/{{mid}}_phases_of_play.csv')))
    fs = np.array([int(r['frame_start']) for r in rows]); fe = np.array([int(r['frame_end']) for r in rows]); pp = np.array([int(r['period']) for r in rows])
    d = dense(mid); tp = dict(zip(d['frames'].tolist(), d['period'].tolist()))
    def f(frames):
        out = []
        for fr in frames:
            k = np.flatnonzero((fs <= fr) & (fr < fe)); k = k[-1]      # half-open; the later row wins on a shared boundary
            out.append(int(pp[k] != tp[int(fr)]))
        return out
    return f
bad = dict(truth=[], donors=[])
for mid in vs.mids:
    f = lookup(mid)
    for nm, S in (('truth', vs.SM), ('donors', vs.DN)):
        s = S['mid'] == mid
        bad[nm] += [[int(mid), int(x)] for x, b in zip(S['fidx'][s], f(S['fidx'][s])) if b]
print('RESULT' + json.dumps(dict(n_truth=int(vs.N), n_donors=int(vs.ND), bad=bad)))
"""


def _run_sample(mode):
    raw, cache = REPO / "data" / "raw", REPO / "data" / "cache"
    if not any((raw / "tracking").glob("*_tracking_extrapolated.jsonl")):
        pytest.skip("needs data/raw (scripts/acquire_data.py)")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("FOOTBALL_", "VISIBLE_SHAPE_"))}
    env.update(FOOTBALL_RAW=str(raw), FOOTBALL_CACHE_DIR=str(cache))
    if mode is not None:
        env["VISIBLE_SHAPE_ORIENTATION"] = mode
    out = subprocess.run([sys.executable, "-I", "-c", _CHECK.format(scripts=str(SCRIPTS), src=str(REPO / "src"))], cwd=REPO, env=env, text=True,
                         timeout=300, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert out.returncode == 0, out.stderr[-3000:]
    line = next(x for x in out.stdout.splitlines() if x.startswith("RESULT"))
    return json.loads(line[len("RESULT"):])


def test_default_run_uses_no_frame_across_half_time():
    res = _run_sample(None)
    assert res["bad"]["truth"] == [] and res["bad"]["donors"] == []
    assert res["n_truth"] == 9576 - 16 and res["n_donors"] == 59461 - 60      # pre-check counts (verify/..._precheck_raw.txt)


def test_original_definition_still_reproduces_the_flawed_sample():
    res = _run_sample("phase")
    assert res["n_truth"] == 9576 and res["n_donors"] == 59461
    assert len(res["bad"]["truth"]) == 16 and len(res["bad"]["donors"]) == 60
    assert [1996435, 28080] in res["bad"]["truth"] and [1953632, 29030] in res["bad"]["truth"]
