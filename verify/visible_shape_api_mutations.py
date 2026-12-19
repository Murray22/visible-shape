"""Gate-with-its-test evidence for tests/test_visible_shape_api.py: plant one bug at a time in a scratch copy of the
visible_shape package and check that some test in that file fails for every one.

Run:  python -I verify/visible_shape_api_mutations.py      (seconds; the repo itself is never edited)
"""
import shutil, subprocess, sys, tempfile
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
ROOT = Path(tempfile.mkdtemp(prefix='vs-mutations-'))
for d in ('src/visible_shape', 'docs'):
    shutil.copytree(REPO / d, ROOT / d, ignore=shutil.ignore_patterns('__pycache__'))
(ROOT / 'tests').mkdir()
for f in ('pyproject.toml', 'tests/conftest.py', 'tests/test_visible_shape_api.py'):
    shutil.copy(REPO / f, ROOT / f)
PY = sys.executable
M = [
 ('measures.py', 'line_height: average the deepest k+1', "Aw = np.sort(np.where(vis, a, np.inf), axis=1)[:, :k]", "Aw = np.sort(np.where(vis, a, np.inf), axis=1)[:, :k + 1]"),
 ('measures.py', 'line_height: 0 instead of NaN with nobody visible', "np.maximum(ok.sum(1), 1), np.nan)", "np.maximum(ok.sum(1), 1), 0.0)"),
 ('camera.py', 'in_view: closed boundary (<= instead of <)', "& (px < (xj - xi)", "& (px <= (xj - xi)"),
 ('camera.py', 'in_view: x and y swapped', "return points_in_polygons(xy[None, :, 0], xy[None, :, 1], poly)[0]", "return points_in_polygons(xy[None, :, 1], xy[None, :, 0], poly)[0]"),
 ('camera.py', 'donor_candidates: own match not excluded', "        d[target_match[sl][:, None] == dm[None, :]] = np.inf\n", ""),
 ('camera.py', 'pick_donors: seed ignores the frame number', "int(target_key[n, 1]), int(tag)", "int(target_key[n, 0]), int(tag)"),
 ('camera.py', 'donor_views: polygons not repeated per mask', "np.repeat(target_x, k, axis=0), np.repeat(target_y, k, axis=0)", "np.tile(target_x, (k, 1)), np.tile(target_y, (k, 1))"),
 ('fillin.py', 'fill table: > instead of >= min_rows', "if sc.sum() >= min_rows:", "if sc.sum() > min_rows:"),
 ('fillin.py', 'fill table: no group fallback for unseen roles', "                TA[ai, :] = ga[g]; TB[ai, :] = gb[g]", "                pass"),
 ('fillin.py', 'fill_hidden: unknown role not clipped to row 0', "acc = np.clip(role, 0, None)", "acc = role"),
 ('fillin.py', 'fill_hidden: visible and hidden swapped', "fa = np.where(visible, a, table.a[acc, cell[:, None]])", "fa = np.where(~visible, a, table.a[acc, cell[:, None]])"),
 ('harness.py', 'evaluate: truth rows tiled, not repeated per frame', "y = np.repeat(truth[k], K)", "y = np.tile(truth[k], K)"),
 ('harness.py', 'evaluate: RMSE replaced by |mean error|', "float(np.sqrt(np.mean(err[ok] ** 2)))", "float(np.abs(np.mean(err[ok])))"),
 ('harness.py', 'evaluate: n_hidden reports visible count', "n_hidden=P - nv,", "n_hidden=nv,"),
 ('frames.py', 'canonical: b not rotated', "g * np.asarray(y, float)", "np.asarray(y, float)"),
]
def run():
    out = subprocess.run([PY, '-I', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', 'tests/test_visible_shape_api.py'], cwd=ROOT, text=True, capture_output=True)
    return out.returncode, sorted({l.split('::')[1].split(' ')[0] for l in out.stdout.splitlines() if l.startswith('FAILED')}), out.stdout.strip().splitlines()[-1]
rc, failed, last = run(); print('baseline (no bug):', last)
assert rc == 0
ok = True
for f, what, a, b in M:
    p = ROOT / 'src' / 'visible_shape' / f; orig = p.read_text(); assert orig.count(a) == 1, (f, a)
    try:
        p.write_text(orig.replace(a, b)); rc, failed, last = run()
    finally:
        p.write_text(orig)
    ok &= rc != 0
    print('%-55s -> %s | %s' % (what, 'CAUGHT' if rc else 'MISSED', ', '.join(failed)))
rc, failed, last = run(); print('restored:', last)
print('ALL CAUGHT' if ok else 'SOME MISSED')
shutil.rmtree(ROOT)
sys.exit(0 if ok else 1)
