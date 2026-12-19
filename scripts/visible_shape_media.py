"""VISIBLE_SHAPE media export (MEDIA_PLAN.md step 2): the data the 1-minute video and the shape explorer read.

Run:  TMPDIR=~/.cache/football-media .venv/bin/python -I scripts/visible_shape_media.py   (needs data/raw; about 5 minutes)
Writes outputs/media/{video_frame.json, video_frame_own_third.json, team_table.json, media_summary.txt} (outputs/ is gitignored).

What is reused and how.  scripts/visible_shape.py is loaded as a module (importing it runs nothing) and its load_context()
builds the run's sample, masks and model wrappers (Model, draw_vis, candidates, meas ... over the visible_shape package), with
its own anchor check and self-tests; nothing is written to reports/.  Nothing from it is copied or edited here.
The one change from the pre-registered run: the LOMO mask tag is the held-out match id (the spec-literal R3 wording, as the blind
verifier used), not the match index the original run used.  Everything is leave-one-match-out, LH only, 20 folds.

Explorer mode (MEDIA_PLAN.md step 4, mode 1):  .venv/bin/python -I scripts/visible_shape_media.py --explorer
If outputs/media/video_frame.json is missing (a clean clone), the same run first writes the step 2 files below, so this one command is enough.
Writes explorer/public/data/{index.json, m<match id>.json} (gitignored): for every held-out (frame, mask) pair of the primary sample
the ball, the 10 true positions (role, group), the donor polygon, the visible flags, the fill-in spots of hidden players and the
four line heights (truth, V, F, E).  Same LOMO run as above; the browser only displays.  Gates (STOP on failure): the video frame
(match 1874553, frame 22430, mask 0; the rule's pick under the orientation fix, 1899585/11330 before it) equals outputs/media/video_frame.json, and the pooled RMSE of V / F / E over the exported pairs
equals the blind rebuild's 6.583 / 3.501 / 1.743 to 3 decimals (6.604 / 3.610 / 1.942 under the original orientation).
Orientation (spec flaw note 2026-11-18): the environment VISIBLE_SHAPE_ORIENTATION reaches scripts/visible_shape.py; the default
(exclude, the fix) and phase (the original) each have their own blind targets below; goalkeeper has none and stops.  Nothing is thinned (about 10 MB; the plan allowed thinning only above about 60 MB).
`--out-dir` redirects the default mode's three media files (used to prove they
are byte-identical to the committed run without overwriting them).

Frame rule (MEDIA_PLAN.md step 2, fixed before looking): among held-out test pairs (frame, mask 0) in the stratum (depth third,
ball |b| <= 11.3, exactly 3 hidden defenders), take the first in (match id, frame) order whose |V - truth| and |E - truth| are
each within 25% of that stratum's median absolute error (medians over all stratum pairs).  Middle third = video frame;
own third = companion frame.
"""
import argparse, importlib.util, os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(ROOT, 'outputs', 'media')
EXPLORER_DIR = os.path.join(ROOT, 'explorer', 'public', 'data')

B_LIMIT = 11.3          # ball |b| bound of the stratum (R6 lateral band)
N_HIDDEN = 3            # hidden defenders under mask 0
BAND = 0.25             # "within 25% of the stratum median absolute error"
ORIENT = os.environ.get('VISIBLE_SHAPE_ORIENTATION', 'exclude')
# The blind verifier's skeptic check 2, 13 team means: exclude = verify/visible_shape_blind_skeptic_raw_orient-exclude.txt
# (2026-11-18, the fix); phase = verify/visible_shape_blind_numbers.md, item 2 of the skeptic checks (the original run)
TARGETS = dict(exclude=dict(rmse=dict(V=3.47, F=0.55, E=0.31), corr=dict(V=0.985, F=0.995, E=0.996)),
               phase=dict(rmse=dict(V=3.46, F=0.56, E=0.32), corr=dict(V=0.985, F=0.995, E=0.996)))
TARGET = TARGETS.get(ORIENT)
RMSE_TOL = 0.005        # reproduce to 2 decimals
CORR_TOL = 0.0005       # reproduce to the 3 decimals the blind file gives


# ---------------------------------------------------------------- pure logic (tested on synthetic inputs)
def select_frame(mid, fidx, third, absb, nhid, errV, errE, want_third, b_limit=B_LIMIT, n_hidden=N_HIDDEN, band=BAND):
    """Apply the frame rule.  All inputs are per (frame, mask 0) pair, any order.  errV / errE are signed method-minus-truth.
    Returns a dict (selection inputs plus the chosen pair's position in the input arrays), or chosen=None if no pair qualifies."""
    mid, fidx, third = np.asarray(mid), np.asarray(fidx), np.asarray(third)
    absb, nhid = np.asarray(absb, float), np.asarray(nhid)
    eV, eE = np.abs(np.asarray(errV, float)), np.abs(np.asarray(errE, float))
    in_s = (third == want_third) & (absb <= b_limit) & (nhid == n_hidden)
    order = np.lexsort((fidx, mid))                      # (match id, frame) order
    sidx = order[in_s[order]]                            # stratum members in rule order
    if len(sidx) == 0:
        return dict(chosen=None, stratum_n=0, median_V=None, median_E=None, n_qualifying=0, rank_in_stratum=None, rank_among_qualifying=None)
    mV, mE = float(np.median(eV[sidx])), float(np.median(eE[sidx]))
    eps = 1e-12
    ok = (np.abs(eV[sidx] - mV) <= band * mV + eps) & (np.abs(eE[sidx] - mE) <= band * mE + eps)
    q = np.flatnonzero(ok)
    out = dict(stratum_n=int(len(sidx)), median_V=mV, median_E=mE, band=band, n_qualifying=int(len(q)),
               V_range=[mV * (1 - band), mV * (1 + band)], E_range=[mE * (1 - band), mE * (1 + band)])
    if len(q) == 0:
        out.update(chosen=None, rank_in_stratum=None, rank_among_qualifying=None)
    else:
        out.update(chosen=int(sidx[q[0]]), rank_in_stratum=int(q[0]) + 1, rank_among_qualifying=1)
    return out


def team_summary(team, truth, V, F, E):
    """Per-pair arrays -> per-team means (sorted team ids) and the pooled RMSE / correlation over the team means."""
    team = np.asarray(team); teams = sorted(set(team.tolist()))
    rows = {}
    tt = np.array([np.mean(np.asarray(truth)[team == t]) for t in teams])
    pooled = dict(rmse={}, corr={}, truth_sd=float(tt.std(ddof=1)))
    for nm, arr in (('V', V), ('F', F), ('E', E)):
        est = np.array([np.mean(np.asarray(arr)[team == t]) for t in teams]); rows[nm] = est
        pooled['rmse'][nm] = float(np.sqrt(np.mean((est - tt) ** 2)))
        pooled['corr'][nm] = float(np.corrcoef(est, tt)[0, 1])
    return teams, tt, rows, pooled


class TeamTableMismatch(RuntimeError):
    pass


def check_team_table(pooled, target=TARGET, rmse_tol=RMSE_TOL, corr_tol=CORR_TOL):
    """Fail loudly unless the pooled team-level numbers reproduce the blind verifier's skeptic check 2."""
    bad = []
    for m in ('V', 'F', 'E'):
        if not abs(pooled['rmse'][m] - target['rmse'][m]) <= rmse_tol:
            bad.append('RMSE %s %.4f vs target %.2f' % (m, pooled['rmse'][m], target['rmse'][m]))
        if not abs(pooled['corr'][m] - target['corr'][m]) <= corr_tol:
            bad.append('corr %s %.4f vs target %.3f' % (m, pooled['corr'][m], target['corr'][m]))
    if bad:
        raise TeamTableMismatch('team table does not reproduce the blind skeptic check 2: ' + '; '.join(bad))
    return True


# ---------------------------------------------------------------- reuse of scripts/visible_shape.py (no copy, no edit)
def load_core():
    """Load scripts/visible_shape.py by path (its file name is the package's name, so it is loaded under another module name)
    and return its load_context(): the data, the anchor check and self-tests, and the run's definitions."""
    spec = importlib.util.spec_from_file_location('visible_shape_run', os.path.join(HERE, 'visible_shape.py'))
    run = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run)
    return run.load_context()


def lomo_spec_literal(ns):
    """20 leave-one-match-out folds, LH only, mask tag = held-out match id.  Returns per-pair arrays and the fold models."""
    SM, DN, K, SEED, mids, MID_IX, ND = ns['SM'], ns['DN'], ns['K'], ns['SEED'], ns['mids'], ns['MID_IX'], ns['ND']
    eligible = np.ones(ND, bool); cands = ns['candidates'](eligible, 3.0)
    rec = {k: [] for k in ('frame', 'mask', 'nh', 'V', 'F', 'E', 'truth')}
    models = {}; folds = {}
    for h in mids:
        te = np.flatnonzero(SM['mid'] == h); tr = np.flatnonzero(SM['mid'] != h)
        mod = ns['Model'](tr, {MID_IX[h]}, int(h), SEED, cands, eligible, ['LH'])
        vis, pk, nfb = ns['draw_vis'](te, cands, eligible, set(), int(h), SEED)
        pred, rw = mod.predict(te, vis)
        rec['frame'].append(np.repeat(te, K)); rec['mask'].append(np.tile(np.arange(K), len(te)))
        rec['nh'].append(10 - rw['nv']); rec['truth'].append(np.repeat(ns['MFULL']['LH'][te], K))
        for m in 'VFE': rec[m].append(pred['LH'][m])
        models[int(h)] = mod; folds[int(h)] = (te, vis, pk)
    return {k: np.concatenate(v) for k, v in rec.items()}, models, folds


# ---------------------------------------------------------------- export
def build_frame_json(ns, rec, models, folds, sel, third_name):
    SM, DN, K, R = ns['SM'], ns['DN'], ns['K'], ns['R']
    pos = sel['chosen']; i = int(rec['frame'][pos]); m = int(SM['mid'][i]); f = int(SM['fidx'][i])
    te, vis, pk = folds[m]; n = int(np.flatnonzero(te == i)[0]); v = vis[n, 0].astype(bool); mod = models[m]
    L = float(SM['L'][i]); jm = ns['match_json'](m); W = float(jm['pitch_width'])
    A, B, AC, GR = SM['A'][i], SM['B'][i], SM['AC'][i], SM['GR'][i]
    # player ids: locate each slot among the defending side's outfield players by its exact canonical position (no re-derivation of slots)
    r = R[m]; row = int(np.flatnonzero(r['fidx'] == f)[0]); side, g = int(r['side'][row]), int(r['g'][row])
    d = ns['dense'](m)
    ri = int(np.flatnonzero(d['frames'] == f)[0]); info = {p['id']: p for p in jm['players']}
    cols = [j for j in range(len(d['pids'])) if d['side'][j] == side and d['role'][j] != 'Other' and d['on'][ri, j]]
    ca = np.array([L / 2 - d['X'][ri, j] * g for j in cols]); cb = np.array([d['Y'][ri, j] * g for j in cols])
    players = []
    cell = int(SM['cell'][i])
    TA, TB = mod.TA, mod.TB
    fa, fb = A.copy(), B.copy()
    for s in range(10):
        hit = [k for k in range(len(cols)) if abs(ca[k] - A[s]) < 1e-9 and abs(cb[k] - B[s]) < 1e-9]
        if len(hit) != 1: raise SystemExit('STOP: slot %d of match %d frame %d did not map to exactly one player (%d)' % (s, m, f, len(hit)))
        pid = int(d['pids'][cols[hit[0]]]); role = info[pid]['player_role'] or {}
        if role.get('acronym') != ns['ACR'][AC[s]]: raise SystemExit('STOP: role acronym mismatch at slot %d' % s)
        if not v[s]: fa[s] = TA[max(int(AC[s]), 0), cell]; fb[s] = TB[max(int(AC[s]), 0), cell]
        players.append(dict(player_id=pid, role_acronym=role.get('acronym'), position_group=ns['GROUPS'][GR[s]],
                            visible=bool(v[s]), a=float(A[s]), b=float(B[s]), x=float(A[s] - L / 2), y=float(B[s]),
                            fill_a=None if v[s] else float(fa[s]), fill_b=None if v[s] else float(fb[s]),
                            fill_x=None if v[s] else float(fa[s] - L / 2), fill_y=None if v[s] else float(fb[s])))
    # gates: the exported positions reproduce the model's V and F line heights; the truth is the stored full-view LH
    row_ix = pos
    Vlh = float(ns['meas'](A[None], B[None], v[None], ['LH'])['LH'][0]); Flh = float(ns['meas'](fa[None], fb[None], np.ones((1, 10), bool), ['LH'])['LH'][0])
    truth = float(rec['truth'][row_ix])
    assert abs(Vlh - rec['V'][row_ix]) < 1e-9, 'exported visible positions do not reproduce V'
    assert abs(Flh - rec['F'][row_ix]) < 1e-9, 'exported fill-in positions do not reproduce F'
    assert abs(float(ns['full_measures'](A[None], B[None])['LH'][0]) - truth) < 1e-9, 'truth line height mismatch'
    assert int((~v).sum()) == N_HIDDEN
    poly = DN['poly'][pk[n, 0]]; pa = L / 2 - poly[0::2]; pb = poly[1::2]
    heights = dict(truth=truth, V=float(rec['V'][row_ix]), F=float(rec['F'][row_ix]), E=float(rec['E'][row_ix]))
    errors = {k: heights[k] - truth for k in 'VFE'}
    team = int(SM['team'][i]); name = jm['home_team']['name'] if jm['home_team']['id'] == team else jm['away_team']['name']
    sel_out = {k: sel[k] for k in sel if k != 'chosen'}
    sel_out.update(rule=('first held-out pair (frame, mask 0) in (match id, frame) order, in the %s, ball |b| <= %.1f, exactly %d hidden, '
                         'with |V - truth| and |E - truth| each within %d%% of the stratum median absolute error' % (third_name, B_LIMIT, N_HIDDEN, int(BAND * 100))),
                   chosen_match=m, chosen_frame=f)
    return dict(
        what='VISIBLE_SHAPE media export: frame chosen by the rule in MEDIA_PLAN.md step 2', third=third_name,
        match_id=m, frame=f, defending_team_id=team, defending_team_name=name, mask_index=0,
        mask_tag='held-out match id (spec-literal), %d' % m,
        donor=dict(match_id=int(DN['mid'][pk[n, 0]]), frame=int(DN['fidx'][pk[n, 0]])),
        pitch=dict(length=L, width=W, canonical='a = metres from own goal line (larger = higher), b = lateral; display x = a - L/2 (own goal at -L/2), y = b'),
        ball=dict(a=float(SM['ba'][i]), b=float(SM['bb'][i]), x=float(SM['ba'][i] - L / 2), y=float(SM['bb'][i])),
        players=players,
        donor_polygon=dict(canonical_ab=[[float(x), float(y)] for x, y in zip(pa, pb)], display_xy=[[float(x - L / 2), float(y)] for x, y in zip(pa, pb)]),
        line_height=dict(a=heights, x={k: heights[k] - L / 2 for k in heights}),
        line_error_vs_truth=errors, hidden_count=int((~v).sum()), selection=sel_out)


# ---------------------------------------------------------------- explorer export (pure parts tested on synthetic inputs)
# pooled per-frame LOMO RMSE, spec-literal tag: exclude = verify/visible_shape_blind_raw_orient-exclude.txt (LH V/F/E RMSE),
# phase = verify/visible_shape_blind_numbers.md (the original run)
EXPLORER_TARGETS = dict(exclude=dict(V=6.583, F=3.501, E=1.743), phase=dict(V=6.604, F=3.610, E=1.942))
EXPLORER_TARGET = EXPLORER_TARGETS.get(ORIENT)
EXPLORER_VERSION = 1
VIDEO_FRAME_KEY = (1874553, 22430, 0)                 # match, frame, mask index of the step 2 video frame (rule's pick under the
                                                      # orientation fix; was (1899585, 11330, 0) in the original run, changed 2026-12-05)


class ExplorerGateError(RuntimeError):
    pass


def r1(x):
    """Coordinates are stored to 0.1 m."""
    return round(float(x), 1)


def pooled_rmse(truth, V, F, E):
    t = np.asarray(truth, float)
    return {k: float(np.sqrt(np.mean((np.asarray(a, float) - t) ** 2))) for k, a in (('V', V), ('F', F), ('E', E))}


def check_pooled_gate(rm, target=EXPLORER_TARGET, nd=3):
    """Fail loudly unless the pooled RMSE of V, F, E equals the target to nd decimals."""
    bad = ['RMSE %s %.5f vs %.*f' % (k, rm[k], nd, target[k]) for k in ('V', 'F', 'E') if round(rm[k], nd) != round(target[k], nd)]
    if bad:
        raise ExplorerGateError('pooled RMSE does not reproduce: ' + '; '.join(bad))
    return True


def explorer_pair_view(match_doc, frame_no, mask):
    """The exported (frame, mask) pair in the same shape as the step 2 video_frame.json fields it is compared with."""
    fr = next(f for f in match_doc['frames'] if f['f'] == frame_no)
    mk = fr['m'][mask]; roles, groups = match_doc['roles'], match_doc['groups']
    n_hidden = sum(1 for s in range(len(fr['p'])) if not (mk['v'] >> s) & 1)
    if n_hidden != len(mk['h']):
        raise ExplorerGateError('frame %d mask %d: %d hidden by the flags but %d fill-in spots' % (frame_no, mask, n_hidden, len(mk['h'])))
    hid = iter(mk['h']); players = []
    for s, p in enumerate(fr['p']):
        vis = bool((mk['v'] >> s) & 1)
        fill = None if vis else next(hid)
        players.append(dict(role_acronym=roles[p[2]], position_group=groups[p[3]], visible=vis, a=p[0], b=p[1],
                            fill_a=None if fill is None else fill[0], fill_b=None if fill is None else fill[1]))
    poly = match_doc['polys'][mk['poly']]
    return dict(match_id=match_doc['match'], frame=frame_no, mask_index=mask, donor=dict(match_id=mk['d'][0], frame=mk['d'][1]),
                ball=dict(a=fr['ball'][0], b=fr['ball'][1]), players=players,
                donor_polygon=[[poly[k], poly[k + 1]] for k in range(0, len(poly), 2)],
                line_height=dict(truth=fr['lh'], V=mk['V'], F=mk['F'], E=mk['E']), hidden_count=len(mk['h']))


def check_video_frame_gate(view, vf):
    """Fail loudly unless the exported pair equals the step 2 video frame: line heights exactly, coordinates equal after rounding the
    video frame's to 0.1 m (the export's stated precision), everything else equal."""
    bad = []
    def eq(name, got, want):
        if got != want: bad.append('%s: exported %r, video frame %r' % (name, got, want))
    eq('match_id', view['match_id'], vf['match_id']); eq('frame', view['frame'], vf['frame']); eq('mask_index', view['mask_index'], vf['mask_index'])
    eq('donor', view['donor'], vf['donor']); eq('hidden_count', view['hidden_count'], vf['hidden_count'])
    eq('ball', view['ball'], dict(a=r1(vf['ball']['a']), b=r1(vf['ball']['b'])))
    for k in ('truth', 'V', 'F', 'E'):
        eq('line_height.' + k, view['line_height'][k], vf['line_height']['a'][k])
    eq('n players', len(view['players']), len(vf['players']))
    for s, (g, w) in enumerate(zip(view['players'], vf['players'])):
        want = dict(role_acronym=w['role_acronym'], position_group=w['position_group'], visible=w['visible'], a=r1(w['a']), b=r1(w['b']),
                    fill_a=None if w['fill_a'] is None else r1(w['fill_a']), fill_b=None if w['fill_b'] is None else r1(w['fill_b']))
        eq('player %d' % s, g, want)
    eq('donor polygon', view['donor_polygon'], [[r1(a), r1(b)] for a, b in vf['donor_polygon']['canonical_ab']])
    if bad:
        raise ExplorerGateError('exported video frame differs from outputs/media/video_frame.json: ' + '; '.join(bad[:6]))
    return True


def build_match_doc(ns, rec, models, folds, h, pair_rows):
    """One match's explorer document from the LOMO records.  pair_rows: index of the first pair of each frame (5 masks follow)."""
    SM, DN, K = ns['SM'], ns['DN'], ns['K']
    jm = ns['match_json'](int(h)); L = float(jm['pitch_length']); W = float(jm['pitch_width'])
    te, vis, pk = folds[int(h)]; mod = models[int(h)]; TA, TB = mod.TA, mod.TB
    roles = list(ns['ACR']) + ['?']; groups = list(ns['GROUPS']) + ['?']       # index -1 (unknown) lands on the '?' entry
    names = {int(jm['home_team']['id']): jm['home_team']['name'], int(jm['away_team']['id']): jm['away_team']['name']}
    teams, team_ix, polys, poly_ix, frames = [], {}, [], {}, []
    order = sorted(range(len(te)), key=lambda n: int(SM['fidx'][te[n]]))
    for n in order:
        i = int(te[n]); t = int(SM['team'][i]); cell = int(SM['cell'][i])
        if t not in team_ix: team_ix[t] = len(teams); teams.append(dict(id=t, name=names.get(t)))
        A, B, AC, GR = SM['A'][i], SM['B'][i], SM['AC'][i], SM['GR'][i]
        if abs(float(SM['L'][i]) - L) > 1e-9: raise SystemExit('STOP: pitch length differs within match %d' % h)
        masks = []
        for k in range(K):
            v = vis[n, k].astype(bool)
            row = int(pair_rows[(i, k)])
            assert int(rec['frame'][row]) == i and int(rec['mask'][row]) == k
            hid = [[r1(TA[max(int(AC[s]), 0), cell]), r1(TB[max(int(AC[s]), 0), cell])] for s in range(10) if not v[s]]
            d = int(pk[n, k])
            if d not in poly_ix:
                poly = DN['poly'][d]; pa = L / 2 - poly[0::2]; pb = poly[1::2]
                poly_ix[d] = len(polys); polys.append([r1(x) for ab in zip(pa, pb) for x in ab])
            masks.append(dict(d=[int(DN['mid'][d]), int(DN['fidx'][d])], poly=poly_ix[d], v=int(sum(1 << s for s in range(10) if v[s])), h=hid,
                              V=float(rec['V'][row]), F=float(rec['F'][row]), E=float(rec['E'][row])))
            assert int(10 - rec['nh'][row]) == int(v.sum())
        frames.append(dict(f=int(SM['fidx'][i]), t=cell // 3, tm=team_ix[t], ball=[r1(SM['ba'][i]), r1(SM['bb'][i])], lh=float(rec['truth'][pair_rows[(i, 0)]]),
                           p=[[r1(A[s]), r1(B[s]), int(AC[s]), int(GR[s])] for s in range(10)], m=masks))
    return dict(match=int(h), L=L, W=W, teams=teams, roles=roles, groups=groups, polys=polys, frames=frames)


def explorer_pairs(doc):
    """Flat per-pair (truth, V, F, E) lists from one match document."""
    t, V, F, E = [], [], [], []
    for fr in doc['frames']:
        for mk in fr['m']:
            t.append(fr['lh']); V.append(mk['V']); F.append(mk['F']); E.append(mk['E'])
    return t, V, F, E


def write_explorer(ns, rec, models, folds, out_dir, video_frame_path):
    """Write explorer/public/data and run both gates; on a gate failure the files are removed again.  Returns the index dict."""
    try:
        return _write_explorer(ns, rec, models, folds, out_dir, video_frame_path)
    except ExplorerGateError:
        for f in os.listdir(out_dir):
            if f == 'index.json' or (f.startswith('m') and f.endswith('.json')): os.remove(os.path.join(out_dir, f))
        raise


def _write_explorer(ns, rec, models, folds, out_dir, video_frame_path):
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(out_dir):
        if f == 'index.json' or (f.startswith('m') and f.endswith('.json')): os.remove(os.path.join(out_dir, f))
    SM = ns['SM']; mids = [int(m) for m in ns['mids']]
    pair_rows = {(int(f), int(k)): r for r, (f, k) in enumerate(zip(rec['frame'], rec['mask']))}
    full = pooled_rmse(rec['truth'], rec['V'], rec['F'], rec['E'])
    check_pooled_gate(full)                                           # the underlying run reproduces the pre-registered pooled numbers
    index_m, total = [], 0
    for h in mids:
        doc = build_match_doc(ns, rec, models, folds, h, pair_rows)
        path = os.path.join(out_dir, 'm%d.json' % h)
        txt = json.dumps(doc, separators=(',', ':')); open(path, 'w').write(txt)
        total += len(txt.encode())
        index_m.append(dict(match=h, file='m%d.json' % h, n_frames=len(doc['frames']), L=doc['L'], W=doc['W'], teams=[x['name'] for x in doc['teams']], bytes=len(txt.encode())))
    # gate 1: pooled RMSE of the exported pairs (read back from the files, not from memory)
    back = [json.load(open(os.path.join(out_dir, m['file']))) for m in index_m]
    bt, bV, bF, bE = [], [], [], []
    for d in back:
        t, V, F, E = explorer_pairs(d); bt += t; bV += V; bF += F; bE += E
    rm = pooled_rmse(bt, bV, bF, bE)
    check_pooled_gate(rm)
    # gate 2: the step 2 video frame
    if not os.path.exists(video_frame_path): raise ExplorerGateError('STOP: %s is missing, the video-frame gate cannot run' % video_frame_path)
    vf = json.load(open(video_frame_path))
    key = (vf['match_id'], vf['frame'], vf['mask_index']); assert key == VIDEO_FRAME_KEY, key
    doc = next(d for d in back if d['match'] == vf['match_id'])
    check_video_frame_gate(explorer_pair_view(doc, vf['frame'], vf['mask_index']), vf)
    n_pairs = len(bt)
    if n_pairs != len(SM['mid']) * int(ns['K']): raise ExplorerGateError('exported %d pairs, expected %d' % (n_pairs, len(SM['mid']) * int(ns['K'])))
    index = dict(version=EXPLORER_VERSION, what='VISIBLE_SHAPE shape explorer, mode 1 (ground truth): held-out (frame, mask) pairs of the primary sample, leave-one-match-out, LH only',
                 mask_tag='held-out match id (spec-literal)', n_masks=int(ns['K']), n_matches=len(index_m), n_frames=sum(m['n_frames'] for m in index_m), n_pairs=n_pairs,
                 total_bytes=total, coordinate_precision_m=0.1, line_heights='full precision',
                 thinning=dict(keep_every=1, rule='none: every thinned (one per second) full-view frame of the primary sample'),
                 pooled_rmse_m={k: round(v, 3) for k, v in rm.items()}, pooled_rmse_target_m=EXPLORER_TARGET,
                 gates=dict(pooled_rmse='equal to 3 decimals', video_frame='equal'),
                 matches=index_m)
    json.dump(index, open(os.path.join(out_dir, 'index.json'), 'w'), indent=1)
    return index


def write_media(ns, rec, models, folds, out_dir, t0, t_load, t_lomo):
    """Step 2: the video frame, the own-third companion frame and the 13-team table, written to out_dir.  Returns the team-table status."""
    SM = ns['SM']; mids = ns['mids']
    fr = rec['frame']; errs = {m: rec[m] - rec['truth'] for m in 'VFE'}
    pooled_frame = {m: float(np.sqrt(np.mean(errs[m] ** 2))) for m in 'VFE'}

    m0 = rec['mask'] == 0
    P = np.flatnonzero(m0)                            # pair index of every (frame, mask 0)
    pf = fr[P]
    sel_args = dict(mid=SM['mid'][pf], fidx=SM['fidx'][pf], absb=np.abs(SM['bb'][pf]), nhid=rec['nh'][P], errV=errs['V'][P], errE=errs['E'][P])
    summary = []; chosen = {}
    for name, third in (('video_frame', 1), ('video_frame_own_third', 0)):
        tname = 'middle third' if third == 1 else 'own third'
        s = select_frame(third=SM['cell'][pf] // 3, want_third=third, **sel_args)
        if s['chosen'] is None: raise SystemExit('STOP: no frame qualifies in the %s' % tname)
        s['chosen'] = int(P[s['chosen']])                 # -> index into the full pair arrays
        js = build_frame_json(ns, rec, models, folds, s, tname)
        json.dump(js, open(os.path.join(out_dir, name + '.json'), 'w'), indent=1)
        chosen[name] = js
        lh = js['line_height']['a']; er = js['line_error_vs_truth']; sl = js['selection']
        summary.append('%s (%s): match %d frame %d, defending team %s, %d hidden, donor match %d frame %d' % (
            name, tname, js['match_id'], js['frame'], js['defending_team_name'], js['hidden_count'], js['donor']['match_id'], js['donor']['frame']))
        summary.append('  line heights a (m): truth %.3f  V %.3f  F %.3f  E %.3f ; errors V %+.3f  F %+.3f  E %+.3f' % (lh['truth'], lh['V'], lh['F'], lh['E'], er['V'], er['F'], er['E']))
        summary.append('  selection: stratum %d frames, median |V-truth| %.3f (band %.3f to %.3f), median |E-truth| %.3f (band %.3f to %.3f), %d qualify, chosen is #%d in stratum order' % (
            sl['stratum_n'], sl['median_V'], *sl['V_range'], sl['median_E'], *sl['E_range'], sl['n_qualifying'], sl['rank_in_stratum']))

    # team table: team = the frame's defending team; means over all masked test pairs (5 masks per frame)
    team = SM['team'][fr]
    teams, tt, est, pooled = team_summary(team, rec['truth'], rec['V'], rec['F'], rec['E'])
    names = {}
    for mm in mids:
        j = ns['match_json'](mm); names[int(j['home_team']['id'])] = j['home_team']['name']; names[int(j['away_team']['id'])] = j['away_team']['name']
    rows = []
    for k, t in enumerate(teams):
        sel_ = team == t
        rows.append(dict(team_id=int(t), team_name=names.get(int(t)), n_frames=int(len(set(fr[sel_].tolist()))), n_pairs=int(sel_.sum()),
                         true_mean=float(tt[k]), V_mean=float(est['V'][k]), F_mean=float(est['F'][k]), E_mean=float(est['E'][k]),
                         V_minus_truth=float(est['V'][k] - tt[k]), F_minus_truth=float(est['F'][k] - tt[k]), E_minus_truth=float(est['E'][k] - tt[k])))
    status = 'reproduces'
    try:
        check_team_table(pooled)
    except TeamTableMismatch as e:
        status = 'MISMATCH: ' + str(e)
    tj = dict(what='13-team table: mean line height (a, metres from own goal line) over masked held-out test pairs; post hoc, matches blind skeptic check 2 if status says reproduces',
              mask_tag='held-out match id (spec-literal)', teams=rows, n_teams=len(rows), pooled_over_teams=pooled,
              pooled_per_frame_rmse=pooled_frame, target=TARGET, blind_check_status=status)
    json.dump(tj, open(os.path.join(out_dir, 'team_table.json'), 'w'), indent=1)

    total = time.time() - t0
    summary.append('team table (%d teams, %d pairs): RMSE V %.4f F %.4f E %.4f ; corr V %.4f F %.4f E %.4f ; truth SD across teams %.3f' % (
        len(rows), len(fr), *[pooled['rmse'][m] for m in 'VFE'], *[pooled['corr'][m] for m in 'VFE'], pooled['truth_sd']))
    summary.append('blind skeptic check 2 target (orientation %s): RMSE V %.2f F %.2f E %.2f ; corr %.3f / %.3f / %.3f -> %s' % (
        ORIENT, *[TARGET['rmse'][m] for m in 'VFE'], *[TARGET['corr'][m] for m in 'VFE'], status))
    summary.append('pooled per-frame LOMO RMSE (spec-literal tag): V %.3f F %.3f E %.3f (blind: %.3f / %.3f / %.3f)' % (
        *[pooled_frame[m] for m in 'VFE'], *[EXPLORER_TARGET[m] for m in 'VFE']))
    for r_ in rows:
        summary.append('  %-28s id %5d n_frames %4d truth %6.2f V %6.2f F %6.2f E %6.2f' % (r_['team_name'], r_['team_id'], r_['n_frames'], r_['true_mean'], r_['V_mean'], r_['F_mean'], r_['E_mean']))
    summary.append('runtime: load %.0fs, 20 folds %.0fs, total %.0fs' % (t_load, t_lomo, total))
    text = '\n'.join(summary) + '\n'
    open(os.path.join(out_dir, 'media_summary.txt'), 'w').write(text)
    print(text)
    return status




def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--explorer', action='store_true', help='write explorer/public/data instead of the step 2 media files')
    ap.add_argument('--out-dir', default=None, help='default mode: where to write the media files (default outputs/media)')
    args = ap.parse_args(argv)
    if TARGET is None or EXPLORER_TARGET is None:
        raise SystemExit('STOP: no blind targets for VISIBLE_SHAPE_ORIENTATION=%s (media is built for exclude or phase only)' % ORIENT)
    out_dir = args.out_dir or OUT_DIR
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    ns = load_core(); t_load = time.time() - t0
    SM = ns['SM']; mids = ns['mids']; K = ns['K']
    print('core loaded in %.0fs: %d primary frames, %d matches' % (t_load, len(SM['mid']), len(mids)), flush=True)
    rec, models, folds = lomo_spec_literal(ns); t_lomo = time.time() - t0 - t_load
    print('20 LOMO folds done in %.0fs' % t_lomo, flush=True)
    if args.explorer:
        video_frame_path = os.path.join(OUT_DIR, 'video_frame.json')
        if not os.path.exists(video_frame_path):          # a clean clone: build the step 2 media files this gate compares with, from the same run
            print('%s is missing: building the step 2 media files first (same LOMO run)' % video_frame_path, flush=True)
            status = write_media(ns, rec, models, folds, OUT_DIR, t0, t_load, t_lomo)
            if status != 'reproduces':
                print('STOP: ' + status); sys.exit(2)
        try:
            index = write_explorer(ns, rec, models, folds, EXPLORER_DIR, video_frame_path)
        except ExplorerGateError as e:
            print('STOP: ' + str(e)); sys.exit(2)
        print('explorer data: %d matches, %d frames, %d (frame, mask) pairs, %.1f MB in %s' % (index['n_matches'], index['n_frames'], index['n_pairs'], index['total_bytes'] / 1e6, EXPLORER_DIR))
        print('pooled RMSE V / F / E: %s ; gates: %s ; thinning: %s' % (index['pooled_rmse_m'], index['gates'], index['thinning']['rule']))
        return
    status = write_media(ns, rec, models, folds, out_dir, t0, t_load, t_lomo)
    if status != 'reproduces':
        print('STOP: ' + status); sys.exit(2)


if __name__ == '__main__':
    main()
