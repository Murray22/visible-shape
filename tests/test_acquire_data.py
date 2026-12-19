import hashlib
import importlib.util
import multiprocessing
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "acquire_data.py"
SPEC = importlib.util.spec_from_file_location("acquire_data", SCRIPT)
acquire = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(acquire)


def _writer(target_name: str, payload: bytes, expected_hash: str, pid: int) -> None:
    target = Path(target_name)
    partial = target.with_suffix(target.suffix + f".{pid}.partial")
    partial.write_bytes(payload)
    assert hashlib.sha256(partial.read_bytes()).hexdigest() == expected_hash
    partial.replace(target)


def test_two_simulated_writers_atomically_install_verified_object(tmp_path):
    target = tmp_path / "tracking.jsonl"
    payload = b"verified tracking bytes\n"
    digest = hashlib.sha256(payload).hexdigest()
    left = multiprocessing.Process(target=_writer, args=(str(target), payload, digest, 1001))
    right = multiprocessing.Process(target=_writer, args=(str(target), payload, digest, 1002))
    left.start(); right.start(); left.join(); right.join()
    assert left.exitcode == right.exitcode == 0
    assert target.read_bytes() == payload
    assert not list(tmp_path.glob("*.partial"))


# ---------------------------------------------------------------- the data source is pinned to one commit
import subprocess  # noqa: E402

import pytest  # noqa: E402


def _git(*args, cwd=None):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "init.defaultBranch=master",
                           *args], cwd=cwd, check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.strip()


def _upstream(tmp_path):
    """A local 'opendata' with two commits; returns (path, first commit, second commit)."""
    up = tmp_path / "upstream"; (up / "data").mkdir(parents=True)
    _git("init", "-q", str(up))
    (up / "data" / "m.txt").write_text("first\n"); _git("add", "data/m.txt", cwd=up); _git("commit", "-q", "-m", "one", cwd=up)
    first = _git("rev-parse", "HEAD", cwd=up)
    (up / "data" / "m.txt").write_text("second\n"); _git("commit", "-q", "-am", "two", cwd=up)
    return up, first, _git("rev-parse", "HEAD", cwd=up)


def test_pinned_commit_is_checked_out_not_the_upstream_head(tmp_path):
    up, first, second = _upstream(tmp_path)
    src = tmp_path / "raw" / "source"
    assert acquire.checkout_pinned(src, url=str(up), commit=first) == src
    assert acquire.head_commit(src) == first and (src / "data" / "m.txt").read_text() == "first\n"
    assert acquire.verify_source_commit(src, first) == first
    with pytest.raises(RuntimeError, match="not the pinned"):
        acquire.verify_source_commit(src, second)


def test_an_existing_clone_at_another_commit_is_moved_to_the_pin_or_stops_if_edited(tmp_path):
    up, first, second = _upstream(tmp_path)
    src = tmp_path / "source"
    _git("clone", "-q", str(up), str(src))                        # an unpinned clone: upstream HEAD
    assert acquire.head_commit(src) == second
    (src / "data" / "m.txt").write_text("local edit\n")
    with pytest.raises(RuntimeError, match="local changes"):
        acquire.checkout_pinned(src, url=str(up), commit=first)
    _git("checkout", "-q", "--", "data/m.txt", cwd=src)
    acquire.checkout_pinned(src, url=str(up), commit=first)
    assert acquire.head_commit(src) == first and (src / "data" / "m.txt").read_text() == "first\n"


def test_the_pin_is_a_full_commit_hash():
    assert len(acquire.SOURCE_COMMIT) == 40 and int(acquire.SOURCE_COMMIT, 16) >= 0
    assert "clone_if_missing" not in SCRIPT.read_text()           # the old unpinned clone of upstream HEAD is gone
