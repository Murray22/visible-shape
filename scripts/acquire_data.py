#!/usr/bin/env python3
"""Fetch the 20 football matches this entry uses from SkillCorner's public opendata repo.

Checks out one pinned commit of the repo (regular files: match metadata, dynamic events), verifies it, and
downloads its Git LFS tracking objects (the only large files) with a SHA-256 check against the LFS pointer, so a
corrupt or partial download is never silently accepted. Pinned because the analysis stops when its sample counts
drift, and upstream refreshes files (the pinned commit itself refreshed four matches' dynamic events). Writes nothing
outside `data/`, which is gitignored.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

REPO_URL = "https://github.com/SkillCorner/opendata.git"
# SkillCorner/opendata master as of 2026-09-14 ("Refresh four matches to dynamic events v3"): the commit every number in
# reports/ was computed on.
SOURCE_COMMIT = "4340d274572876239c154c90bc507a9b3250a656"
EXPECTED_MATCHES = 20
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
SOURCE_DIR = DATA_DIR / "raw" / "source"
TRACKING_DIR = DATA_DIR / "raw" / "tracking"


def sha256_file(path: Path, chunk_size: int = 1 << 20) -> str:
    """Chunked SHA-256 (hashlib.file_digest needs Python 3.11+; this works on 3.10)."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(chunk_size), b""):
            digest.update(block)
    return digest.hexdigest()


def run(*args: str) -> str:
    # GIT_LFS_SKIP_SMUDGE: keep the tracking files as LFS pointers even where git-lfs is installed; they are fetched below.
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1")
    return subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE, env=env).stdout.strip()


def head_commit(source: Path) -> str | None:
    out = subprocess.run(["git", "-C", str(source), "rev-parse", "--verify", "-q", "HEAD"], text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return out.stdout.strip() if out.returncode == 0 else None


def verify_source_commit(source: Path, commit: str = SOURCE_COMMIT) -> str:
    """Fail loudly unless the checkout is exactly the pinned commit."""
    head = head_commit(source)
    if head != commit:
        raise RuntimeError(f"{source} is at {head}, not the pinned SkillCorner/opendata commit {commit}")
    return head


def checkout_pinned(source: Path = SOURCE_DIR, url: str = REPO_URL, commit: str = SOURCE_COMMIT) -> Path:
    """Make `source` a checkout of exactly `commit` (shallow fetch of that one commit), then verify it.  An existing
    clone at another commit is moved to the pin if it has no local changes; with local changes this stops."""
    if not source.exists():
        source.parent.mkdir(parents=True, exist_ok=True)
        run("git", "init", "-q", str(source))
        run("git", "-C", str(source), "remote", "add", "origin", url)
    if head_commit(source) != commit:
        if run("git", "-C", str(source), "status", "--porcelain", "--untracked-files=no"):
            raise RuntimeError(f"{source} has local changes; move them away (or delete the folder) and re-run")
        run("git", "-C", str(source), "fetch", "-q", "--depth", "1", "origin", commit)
        run("git", "-C", str(source), "checkout", "-q", "--detach", commit)
    verify_source_commit(source, commit)
    return source


def lfs_pointer(path: Path) -> tuple[str, int] | None:
    prefix = path.read_bytes()[:256].decode("ascii", errors="ignore")
    if not prefix.startswith("version https://git-lfs.github.com/spec/v1"):
        return None
    fields = dict(line.split(" ", 1) for line in prefix.splitlines() if " " in line)
    return fields["oid"].removeprefix("sha256:"), int(fields["size"])


def lfs_download_url(oid: str, size: int) -> str:
    request = urllib.request.Request(
        f"{REPO_URL}/info/lfs/objects/batch",
        data=json.dumps({"operation": "download", "transfers": ["basic"], "objects": [{"oid": oid, "size": size}]}).encode(),
        headers={"Accept": "application/vnd.git-lfs+json", "Content-Type": "application/vnd.git-lfs+json"},
        method="POST",
    )
    with urllib.request.urlopen(request) as response:
        return json.load(response)["objects"][0]["actions"]["download"]["href"]


def download_tracking(source: Path, target: Path) -> str:
    pointer = lfs_pointer(source)
    if pointer is None:
        raise ValueError(f"Expected an LFS pointer at {source}")
    oid, expected_size = pointer
    if target.exists() and target.stat().st_size == expected_size:
        if sha256_file(target) == oid:
            return "verified-existing"
    target.parent.mkdir(parents=True, exist_ok=True)
    # A shared `.partial` name made concurrent invocations race: one process could rename or
    # remove it while another was still hashing it.  Each writer gets its own same-directory
    # temporary path, so `replace()` remains atomic on the destination filesystem.
    partial = target.with_suffix(target.suffix + f".{os.getpid()}.partial")
    with urllib.request.urlopen(lfs_download_url(oid, expected_size)) as response, partial.open("wb") as out:
        shutil.copyfileobj(response, out)
    actual = sha256_file(partial)
    if actual != oid or partial.stat().st_size != expected_size:
        partial.unlink(missing_ok=True)
        raise RuntimeError(f"Checksum/size mismatch for {source.name}: expected {oid}/{expected_size}, got {actual}")
    partial.replace(target)
    return "downloaded"


def main() -> None:
    repo = checkout_pinned()
    commit = verify_source_commit(repo)
    pointers = sorted((repo / "data" / "matches").glob("*/*tracking_extrapolated.jsonl"))
    if len(pointers) != EXPECTED_MATCHES:
        raise RuntimeError(f"expected {EXPECTED_MATCHES} tracking files at commit {commit}, found {len(pointers)}")
    results = []
    for pointer in pointers:
        target = TRACKING_DIR / pointer.name
        status = download_tracking(pointer, target)
        results.append({"match": pointer.parent.name, "status": status})
    print(json.dumps({"source_commit": commit, "matches": len(results), "tracking": results}, indent=2))


if __name__ == "__main__":
    main()
