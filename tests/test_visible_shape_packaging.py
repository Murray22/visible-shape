"""Packaging gates for the VISIBLE_SHAPE entry: repo-relative paths, loud/self-building caches, 3.10-safe checksum.
None of this touches an analysis number; it proves the gates fire when they should."""
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
PROBES = REPO / "fresh_eyes" / "probes"


def _run(code, tmp_path, env_extra=None, cwd=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("FOOTBALL_")}
    env.update(env_extra or {})
    return subprocess.run([sys.executable, "-I", "-c", code], cwd=cwd or tmp_path, env=env, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def _probe(body):
    return f"import sys; sys.path.insert(0, {str(PROBES)!r})\n" + body


def test_raw_and_caches_resolve_inside_repo_whatever_the_cwd(tmp_path):
    other = tmp_path / "elsewhere"
    other.mkdir()
    out = _run(_probe("import common; print(common.RAW); print(common.CACHE); print(common.ROOT)"), tmp_path,
               env_extra={"FOOTBALL_CACHE_DIR": ""}, cwd=other)
    assert out.returncode == 0, out.stderr
    raw, cache, root = (Path(x).resolve() for x in out.stdout.split())
    assert root == REPO
    assert raw == REPO / "data" / "raw"
    assert REPO in cache.parents                      # caches land in the repo (data/cache), not under the home directory


def test_env_override_wins(tmp_path):
    out = _run(_probe("import common; print(common.RAW); print(common.CACHE)"), tmp_path,
               env_extra={"FOOTBALL_RAW": str(tmp_path / "r"), "FOOTBALL_CACHE_DIR": str(tmp_path / "c")})
    assert out.returncode == 0, out.stderr
    raw, cache = out.stdout.split()
    assert raw == str(tmp_path / "r") and cache.startswith(str(tmp_path / "c"))


def _fake_raw(tmp_path):
    trk = tmp_path / "raw" / "tracking"
    trk.mkdir(parents=True)
    frame = dict(frame=0, timestamp="00:00:00.00", period=1,
                 ball_data=dict(x=1.0, y=2.0, z=0.1, is_detected=True),
                 image_corners_projection={k: 0.0 for k in ("x_top_left", "y_top_left", "x_bottom_left", "y_bottom_left",
                                                            "x_bottom_right", "y_bottom_right", "x_top_right", "y_top_right")},
                 possession=dict(group="home team", player_id=7),
                 player_data=[dict(player_id=7, x=1.0, y=2.0, is_detected=True)])
    (trk / "123_tracking_extrapolated.jsonl").write_text(json.dumps(frame) + "\n")
    return tmp_path / "raw", tmp_path / "cache"


def test_missing_cache_fails_loudly_naming_the_command(tmp_path):
    raw, cache = _fake_raw(tmp_path)
    env = {"FOOTBALL_RAW": str(raw), "FOOTBALL_CACHE_DIR": str(cache)}
    out = _run(_probe("import common; common.ensure_caches(build=False)"), tmp_path, env)
    assert out.returncode != 0
    assert "p01_cache_tracking.py" in out.stderr and "missing" in out.stderr
    assert not (cache / "tracking" / "123.npz").exists()


def test_missing_cache_is_built_automatically(tmp_path):
    raw, cache = _fake_raw(tmp_path)
    env = {"FOOTBALL_RAW": str(raw), "FOOTBALL_CACHE_DIR": str(cache)}
    out = _run(_probe("import common; common.ensure_caches(); assert common.missing_caches() == []"), tmp_path, env)
    assert out.returncode == 0, out.stderr
    assert (cache / "tracking" / "123.npz").exists()
    assert not list((cache / "tracking").glob("*.tmp.npz"))


def test_script_exits_naming_acquire_when_there_is_no_raw_data(tmp_path):
    """With no data the run stops naming the download command and leaves reports/ alone (a copy of the script runs
    under a scratch root, so a regression cannot truncate the real committed report)."""
    (tmp_path / "empty").mkdir()
    root = tmp_path / "root"
    (root / "scripts").mkdir(parents=True)
    (root / "src").symlink_to(REPO / "src")
    shutil.copy(REPO / "scripts" / "visible_shape.py", root / "scripts" / "visible_shape.py")
    env = {k: v for k, v in os.environ.items() if not k.startswith("FOOTBALL_")}
    env.update(FOOTBALL_RAW=str(tmp_path / "empty"), FOOTBALL_CACHE_DIR=str(tmp_path / "c"))
    out = subprocess.run([sys.executable, "-I", str(root / "scripts" / "visible_shape.py")], cwd=tmp_path, env=env,
                         text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert out.returncode != 0
    assert "scripts/acquire_data.py" in out.stderr
    assert not (root / "reports").exists()          # no report opened (and so none truncated)


def test_sha256_helper_matches_hashlib(tmp_path):
    spec = importlib.util.spec_from_file_location("acquire_data", REPO / "scripts" / "acquire_data.py")
    acquire = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(acquire)
    path = tmp_path / "blob.bin"
    payload = os.urandom(10_000) + b"tail"
    path.write_bytes(payload)
    expected = hashlib.sha256(payload).hexdigest()
    assert acquire.sha256_file(path) == expected
    assert acquire.sha256_file(path, chunk_size=7) == expected   # many chunks, same digest
    assert "file_digest(" not in (REPO / "scripts" / "acquire_data.py").read_text()


def test_importing_visible_shape_does_not_run_the_analysis(tmp_path):
    """The analysis lives in main() and the data loading in load_context(), so importing the driver (as
    visible_shape_media.py does) reads no data and writes nothing, even with no data at all.  Runs a copy of the script
    under a scratch root so a regression cannot clobber the real reports/."""
    root = tmp_path / "root"
    (root / "scripts").mkdir(parents=True)
    (root / "src").symlink_to(REPO / "src")                        # the driver's fallback when the package is not installed
    shutil.copy(REPO / "scripts" / "visible_shape.py", root / "scripts" / "visible_shape.py")
    before = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if "__pycache__" not in p.parts)
    code = "import importlib.util, time; t = time.time()\n" \
           f"spec = importlib.util.spec_from_file_location('visible_shape_run', {str(root / 'scripts' / 'visible_shape.py')!r})\n" \
           "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n" \
           "print('IMPORTED', callable(m.main), callable(m.load_context), round(time.time() - t, 1))\n"
    env = {k: v for k, v in os.environ.items() if not k.startswith("FOOTBALL_")}
    env.update(FOOTBALL_RAW=str(tmp_path / "no_raw"), FOOTBALL_CACHE_DIR=str(tmp_path / "no_cache"))
    try:
        out = subprocess.run([sys.executable, "-I", "-c", code], cwd=tmp_path, env=env, text=True, timeout=150,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        pytest.fail("importing visible_shape.py took > 150 s: it is running the analysis")
    assert out.returncode == 0, out.stderr
    assert "IMPORTED True True" in out.stdout
    assert "VISIBLE_SHAPE run" not in out.stdout and "MAIN LOMO RUN" not in out.stdout and "TOTAL RUNTIME" not in out.stdout
    after = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if "__pycache__" not in p.parts)
    assert before == after      # no reports/ dir, no output file, no figure
    assert not (tmp_path / "no_cache").exists()                     # and no cache dir: nothing was loaded


def test_driver_does_not_reach_into_fresh_eyes():
    """The method lives in the visible_shape package now; the driver and the media export import nothing from the
    numbered probe files."""
    for name in ("visible_shape.py", "visible_shape_media.py"):
        text = (REPO / "scripts" / name).read_text()
        assert "fresh_eyes" not in text.split('"""', 2)[-1], name   # outside the module docstring
        assert "from common import" not in text and "p25_defframes" not in text, name
