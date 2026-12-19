"""Gates for scripts/visible_shape_media.py (MEDIA_PLAN.md step 2): the frame rule and the team-table reproduction check.
Synthetic inputs only, no data dependency; each test feeds the condition the gate exists to catch."""
import copy
import importlib.util
from pathlib import Path

import numpy as np
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "visible_shape_media.py"
spec = importlib.util.spec_from_file_location("visible_shape_media", SCRIPT)
vsm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vsm)


def _rule(rows, want_third=1):
    """rows: list of (mid, fidx, third, |b|, n_hidden, errV, errE); returns (result, index of chosen row or None)."""
    c = list(zip(*rows))
    r = vsm.select_frame(mid=c[0], fidx=c[1], third=c[2], absb=c[3], nhid=c[4], errV=c[5], errE=c[6], want_third=want_third)
    return r


# stratum members with |errV| = 4, 5, 6, 7, 8 and |errE| = 1, 2, 3, 4, 5: medians 6 and 3, bands [4.5, 7.5] and [2.25, 3.75]
def _stratum():
    return [(1, 10 * k, 1, 5.0, 3, e, f) for k, (e, f) in enumerate(zip([4, 5, 6, 7, 8], [1, 2, 3, 4, 5]), start=1)]


def test_rule_picks_first_qualifying_in_match_frame_order():
    rows = _stratum()                      # only the third member (6, 3) is inside both bands
    r = _rule(rows)
    assert (r["median_V"], r["median_E"], r["stratum_n"]) == (6.0, 3.0, 5)
    assert r["chosen"] == 2 and r["rank_in_stratum"] == 3 and r["n_qualifying"] == 1
    # two qualifying frames, handed over out of order: the earlier (match, frame) wins, not the earlier row
    rows = [(2, 5, 1, 0.0, 3, 6.0, 3.0), (1, 99, 1, 0.0, 3, 6.5, 3.2), (1, 7, 1, 0.0, 3, 5.5, 2.8), (3, 1, 1, 0.0, 3, 1.0, 1.0), (3, 2, 1, 0.0, 3, 20.0, 9.0)]
    r = _rule(rows)
    assert r["chosen"] == 2 and r["n_qualifying"] == 3
    assert rows[r["chosen"]][:2] == (1, 7)


def test_rule_rejects_frames_outside_the_stratum_even_if_perfect_and_first():
    inside = _stratum()
    for bad in [(0, 1, 0, 5.0, 3, 6.0, 3.0),      # own third, not the middle third
                (0, 1, 1, 11.31, 3, 6.0, 3.0),    # ball just outside |b| <= 11.3
                (0, 1, 1, 5.0, 2, 6.0, 3.0),      # 2 hidden
                (0, 1, 1, 5.0, 4, 6.0, 3.0)]:     # 4 hidden
        rows = [bad] + inside
        r = _rule(rows)
        assert r["stratum_n"] == 5, bad
        assert r["chosen"] == 3, bad          # index 3 = third stratum member after the planted first row
        assert r["median_V"] == 6.0 and r["median_E"] == 3.0
    # boundary of |b| is inclusive
    r = _rule([(0, 1, 1, 11.3, 3, 6.0, 3.0)] + inside)
    assert r["stratum_n"] == 6 and r["chosen"] == 0


def _filler(n=41):
    """n identical stratum frames (V error 6, E error 3) later in order: they pin both medians at 6 and 3 whatever one probe row does."""
    return [(9, k, 1, 0.0, 3, 6.0, 3.0) for k in range(n)]


def test_rule_rejects_frames_outside_the_25_percent_band():
    for probe, passes in [((1, 1, 1, 0.0, 3, 6.0, 3.9), False),        # V in band, E above its band (3 * 1.25 = 3.75)
                          ((1, 1, 1, 0.0, 3, 7.6, 3.0), False),        # V above its band (6 * 1.25 = 7.5), E in band
                          ((1, 1, 1, 0.0, 3, 4.4, 3.0), False),        # V below its band (4.5)
                          ((1, 1, 1, 0.0, 3, 6.0, 2.2), False),        # E below its band (2.25)
                          ((1, 1, 1, 0.0, 3, -6.0, -3.0), True),       # signs do not matter
                          ((1, 1, 1, 0.0, 3, 4.5, 2.25), True),        # band edges are inclusive
                          ((1, 1, 1, 0.0, 3, 7.5, 3.75), True)]:
        r = _rule([probe] + _filler())
        assert (r["median_V"], r["median_E"]) == (6.0, 3.0)
        assert (r["chosen"] == 0) is passes, probe
        if not passes:
            assert r["chosen"] == 1 and r["rank_in_stratum"] == 2         # the first filler frame, after the rejected probe


def test_rule_own_third_and_empty_cases():
    own = [(1, 1, 0, 0.0, 3, 2.0, 1.0), (1, 2, 0, 0.0, 3, 2.0, 1.0), (1, 3, 1, 0.0, 3, 2.0, 1.0)]
    r = _rule(own, want_third=0)
    assert r["stratum_n"] == 2 and r["chosen"] == 0
    r = _rule(own[2:], want_third=0)
    assert r["chosen"] is None and r["stratum_n"] == 0


def _pooled(delta=0.0):
    p = dict(rmse=dict(vsm.TARGET["rmse"]), corr=dict(vsm.TARGET["corr"]))
    p["rmse"]["F"] += delta
    return p


def test_team_table_check_passes_on_the_target_and_fails_loudly_when_perturbed():
    assert vsm.check_team_table(_pooled()) is True
    assert vsm.check_team_table(_pooled(0.004)) is True          # inside 2-decimal rounding
    with pytest.raises(vsm.TeamTableMismatch, match="RMSE F"):
        vsm.check_team_table(_pooled(0.02))
    p = _pooled(); p["corr"]["E"] -= 0.002
    with pytest.raises(vsm.TeamTableMismatch, match="corr E"):
        vsm.check_team_table(p)
    p = _pooled(); p["rmse"]["V"] = 3.9; p["corr"]["V"] = 0.9
    with pytest.raises(vsm.TeamTableMismatch) as e:
        vsm.check_team_table(p)
    assert "RMSE V" in str(e.value) and "corr V" in str(e.value)


def test_team_summary_feeds_the_check_and_a_perturbed_team_value_trips_it():
    rng = np.random.default_rng(0)
    teams = np.repeat(np.arange(13), 20)
    truth = np.repeat(rng.normal(27, 3.7, 13), 20)
    V = truth + 3.4; F = truth + 0.5 * rng.normal(size=truth.size) / 10; E = truth.copy()
    _, tt, est, pooled = vsm.team_summary(teams, truth, V, F, E)
    assert pooled["rmse"]["V"] == pytest.approx(3.4) and pooled["rmse"]["E"] == pytest.approx(0.0, abs=1e-9)
    assert pooled["corr"]["E"] == pytest.approx(1.0)
    target = dict(rmse=dict(V=3.4, F=pooled["rmse"]["F"], E=0.0), corr=pooled["corr"])
    assert vsm.check_team_table(pooled, target=target) is True
    E2 = E.copy(); E2[teams == 4] += 0.5              # perturb one team's estimate
    _, _, _, pooled2 = vsm.team_summary(teams, truth, V, F, E2)
    with pytest.raises(vsm.TeamTableMismatch):
        vsm.check_team_table(pooled2, target=target)


# ---------------------------------------------------------------- explorer export gates (MEDIA_PLAN.md step 4, mode 1)
def _vf():
    """A synthetic stand-in for outputs/media/video_frame.json (same fields the gate reads)."""
    players = []
    for s in range(10):
        hidden = s in (2, 5, 7)
        players.append(dict(role_acronym="CB" if s % 2 else "LB", position_group="Central Defender", visible=not hidden,
                            a=20.04 + 3.1 * s, b=-30.06 + 6.0 * s,
                            fill_a=(21.26 + s) if hidden else None, fill_b=(4.44 - s) if hidden else None))
    return dict(match_id=1899585, frame=11330, mask_index=0, donor=dict(match_id=1925299, frame=35590), hidden_count=3,
                ball=dict(a=39.35, b=-10.4),
                players=players, donor_polygon=dict(canonical_ab=[[10.04, -20.06], [10.04, 20.04], [60.06, 20.04], [60.06, -20.06]]),
                line_height=dict(a=dict(truth=23.155, V=28.0475, F=27.7675, E=22.2755)))


def _doc_from(vf):
    """The explorer match document the exporter would write for that video frame (coordinates rounded to 0.1 m, heights exact)."""
    r = vsm.r1
    roles = ["CB", "LB"]; groups = ["Central Defender"]
    v = sum(1 << s for s, p in enumerate(vf["players"]) if p["visible"])
    hid = [[r(p["fill_a"]), r(p["fill_b"])] for p in vf["players"] if not p["visible"]]
    poly = [r(x) for ab in vf["donor_polygon"]["canonical_ab"] for x in ab]
    lh = vf["line_height"]["a"]
    fr = dict(f=vf["frame"], t=1, tm=0, ball=[r(vf["ball"]["a"]), r(vf["ball"]["b"])], lh=lh["truth"],
              p=[[r(p["a"]), r(p["b"]), roles.index(p["role_acronym"]), 0] for p in vf["players"]],
              m=[dict(d=[vf["donor"]["match_id"], vf["donor"]["frame"]], poly=0, v=v, h=hid, V=lh["V"], F=lh["F"], E=lh["E"])])
    return dict(match=vf["match_id"], L=104.0, W=68.0, teams=[], roles=roles, groups=groups, polys=[poly], frames=[fr])


def _gate(doc, vf):
    return vsm.check_video_frame_gate(vsm.explorer_pair_view(doc, vf["frame"], vf["mask_index"]), vf)


def test_video_frame_gate_passes_on_a_faithful_export_and_fires_on_each_kind_of_difference():
    vf = _vf()
    assert _gate(_doc_from(vf), vf) is True
    def broken(edit):
        d = _doc_from(vf); edit(d["frames"][0], d); return d
    cases = {
        "line height off by 1e-9 (exact equality)": lambda f, d: f["m"][0].__setitem__("V", f["m"][0]["V"] + 1e-9),
        "truth line height": lambda f, d: f.__setitem__("lh", f["lh"] + 0.001),
        "estimate line height": lambda f, d: f["m"][0].__setitem__("E", f["m"][0]["E"] - 0.01),
        "a defender moved 0.2 m": lambda f, d: f["p"][3].__setitem__(0, f["p"][3][0] + 0.2),
        "a visible flag flipped": lambda f, d: f["m"][0].__setitem__("v", f["m"][0]["v"] ^ 1),
        "a fill-in spot moved": lambda f, d: f["m"][0]["h"][1].__setitem__(1, f["m"][0]["h"][1][1] + 0.3),
        "the ball moved": lambda f, d: f["ball"].__setitem__(1, f["ball"][1] + 0.1),
        "the polygon changed": lambda f, d: d["polys"][0].__setitem__(2, d["polys"][0][2] + 0.5),
        "the donor changed": lambda f, d: f["m"][0].__setitem__("d", [1, 2]),
        "a role swapped": lambda f, d: f["p"][0].__setitem__(2, 1 - f["p"][0][2]),
    }
    for name, edit in cases.items():
        with pytest.raises(vsm.ExplorerGateError, match="."):
            try:
                _gate(broken(edit), vf)
            except vsm.ExplorerGateError:
                raise
            except Exception as e:                       # a crash is not a gate failure
                pytest.fail("%s: %r" % (name, e))
            pytest.fail("gate did not fire for: " + name)


def test_video_frame_gate_accepts_coordinate_rounding_only_to_one_decimal():
    vf = _vf()
    vf["players"][0]["a"] = 20.04            # stored as 20.0; the gate rounds the video frame's value the same way
    assert _gate(_doc_from(vf), vf) is True
    d = _doc_from(vf); d["frames"][0]["p"][0][0] = 20.1
    with pytest.raises(vsm.ExplorerGateError):
        _gate(d, vf)


def test_pooled_rmse_gate_matches_to_three_decimals_and_fires_when_one_value_is_off():
    t = np.zeros(4)
    # per-pair errors with RMSE exactly the target (constant magnitude)
    good = {k: t + v for k, v in vsm.EXPLORER_TARGET.items()}
    rm = vsm.pooled_rmse(t, good["V"], good["F"], good["E"])
    assert vsm.check_pooled_gate(rm) is True
    for k, bump in (("V", 0.001), ("F", -0.001), ("E", 0.004)):
        bad = dict(good); bad[k] = good[k] + bump
        with pytest.raises(vsm.ExplorerGateError, match="RMSE " + k):
            vsm.check_pooled_gate(vsm.pooled_rmse(t, bad["V"], bad["F"], bad["E"]))
    # a truth that is wrong in one pair moves the pooled number off the target
    t2 = t.copy(); t2[0] = 1.0
    with pytest.raises(vsm.ExplorerGateError):
        vsm.check_pooled_gate(vsm.pooled_rmse(t2, good["V"], good["F"], good["E"]))


def test_explorer_pairs_flattens_every_mask():
    doc = _doc_from(_vf()); doc["frames"][0]["m"].append(dict(doc["frames"][0]["m"][0], V=1.0, F=2.0, E=3.0))
    t, V, F, E = vsm.explorer_pairs(doc)
    assert (t, V, F, E) == ([23.155, 23.155], [28.0475, 1.0], [27.7675, 2.0], [22.2755, 3.0])


EXPLORER_DATA = Path(__file__).resolve().parents[1] / "explorer" / "public" / "data"
VIDEO_FRAME = Path(__file__).resolve().parents[1] / "outputs" / "media" / "video_frame.json"


@pytest.mark.skipif(not (EXPLORER_DATA / "index.json").exists() or not VIDEO_FRAME.exists(), reason="explorer data not built (scripts/visible_shape_media.py --explorer)")
def test_built_explorer_data_passes_both_gates_and_a_perturbed_copy_fails():
    import json
    index = json.load(open(EXPLORER_DATA / "index.json"))
    docs = [json.load(open(EXPLORER_DATA / m["file"])) for m in index["matches"]]
    assert index["total_bytes"] == sum((EXPLORER_DATA / m["file"]).stat().st_size for m in index["matches"])
    assert index["n_pairs"] == sum(len(f["m"]) for d in docs for f in d["frames"])
    vf = json.load(open(VIDEO_FRAME))
    assert (vf["match_id"], vf["frame"], vf["mask_index"]) == vsm.VIDEO_FRAME_KEY   # the pinned key is the frame the rule picked
    doc = next(d for d in docs if d["match"] == vf["match_id"])
    assert vsm.check_video_frame_gate(vsm.explorer_pair_view(doc, vf["frame"], vf["mask_index"]), vf) is True
    if index["thinning"]["keep_every"] == 1:
        t, V, F, E = [], [], [], []
        for d in docs:
            a, b, c, e = vsm.explorer_pairs(d); t += a; V += b; F += c; E += e
        assert len(t) == dict(exclude=9560, phase=9576)[vsm.ORIENT] * 5
        assert vsm.check_pooled_gate(vsm.pooled_rmse(t, V, F, E)) is True
        V = [x + 0.1 for x in V]                       # every visible-only height 0.1 m high moves the pooled V off its target
        with pytest.raises(vsm.ExplorerGateError):
            vsm.check_pooled_gate(vsm.pooled_rmse(t, V, F, E))
    fr = next(f for f in doc["frames"] if f["f"] == vf["frame"]); fr["m"][vf["mask_index"]]["F"] += 1e-6
    with pytest.raises(vsm.ExplorerGateError):
        vsm.check_video_frame_gate(vsm.explorer_pair_view(doc, vf["frame"], vf["mask_index"]), vf)


# ---------------------------------------------------------------- `--explorer` builds the step 2 files its video-frame gate needs
def _fake_run(monkeypatch, tmp_path, media_status="reproduces"):
    """main() with the heavy parts replaced; returns the call log.  The step 2 files live in tmp_path / 'media'."""
    calls = []
    monkeypatch.setattr(vsm, "OUT_DIR", str(tmp_path / "media"))
    monkeypatch.setattr(vsm, "EXPLORER_DIR", str(tmp_path / "explorer"))
    monkeypatch.setattr(vsm, "load_core", lambda: dict(SM={"mid": [1, 2]}, mids=[1], K=5))
    monkeypatch.setattr(vsm, "lomo_spec_literal", lambda ns: ("rec", "models", "folds"))

    def fake_media(ns, rec, models, folds, out_dir, t0, t_load, t_lomo):
        calls.append(("media", out_dir))
        Path(out_dir, "video_frame.json").write_text("{}")
        return media_status

    def fake_explorer(ns, rec, models, folds, out_dir, video_frame_path):
        calls.append(("explorer", video_frame_path))
        return dict(n_matches=1, n_frames=1, n_pairs=5, total_bytes=1, pooled_rmse_m={}, gates={}, thinning={"rule": "none"})

    monkeypatch.setattr(vsm, "write_media", fake_media)
    monkeypatch.setattr(vsm, "write_explorer", fake_explorer)
    return calls


def test_explorer_mode_builds_the_missing_step2_files_first(monkeypatch, tmp_path):
    calls = _fake_run(monkeypatch, tmp_path)
    vsm.main(["--explorer"])
    assert [c[0] for c in calls] == ["media", "explorer"]
    assert calls[0][1] == str(tmp_path / "media")
    assert (tmp_path / "media" / "video_frame.json").exists()


def test_explorer_mode_does_not_redo_step2_when_the_files_exist(monkeypatch, tmp_path):
    calls = _fake_run(monkeypatch, tmp_path)
    (tmp_path / "media").mkdir()
    (tmp_path / "media" / "video_frame.json").write_text("{}")
    vsm.main(["--explorer"])
    assert [c[0] for c in calls] == ["explorer"]


def test_explorer_mode_stops_when_the_step2_team_table_does_not_reproduce(monkeypatch, tmp_path):
    calls = _fake_run(monkeypatch, tmp_path, media_status="MISMATCH: V off")
    with pytest.raises(SystemExit) as e:
        vsm.main(["--explorer"])
    assert e.value.code == 2
    assert [c[0] for c in calls] == ["media"]
