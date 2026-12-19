#!/usr/bin/env python3
"""Blind rebuild of VISIBLE_SHAPE from the written spec (VISIBLE_SHAPE_SCOPE.md). Importable library + main().

Everything is re-implemented from the spec text; only the loaders' conventions of fresh_eyes/probes/common.py were read
(match.json playing_time sequences, inclusive start/end frame, tracking period > 0).
Run: .venv/bin/python -I verify/visible_shape_blind.py
"""
from __future__ import annotations

import glob
import json
import os
import pickle
import sys
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # repo root, from this file's location
RAW = os.environ.get('FOOTBALL_RAW') or os.path.join(_ROOT, 'data', 'raw')
TRK = f'{RAW}/tracking'
SRC = f'{RAW}/source/data/matches'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from visible_shape_blind_orientation import mode_from_env, gk_sign, frame_g   # spec flaw note 2026-11-18
ORIENT = mode_from_env()   # exclude (default, the fix), goalkeeper (sensitivity), phase (the original; reproduces 2026-10-09)
CACHE = os.path.join(os.environ.get('FOOTBALL_CACHE_DIR') or os.path.join(_ROOT, 'data', 'cache'),
                     'visible_shape_blind' + ('' if ORIENT == 'phase' else '_' + ORIENT))
os.makedirs(CACHE, exist_ok=True)

SEED = 20261009
GROUPS = ['Central Defender', 'Full Back', 'Midfield', 'Wide Attacker', 'Center Forward']
MEASURES = ['LH', 'W', 'DP', 'AREA']
LAMBDAS = [1e-4, 1e-3, 1e-2, 1e-1]
K = 5
NB = 2000


def P(*a):
    print(*a, flush=True)


# ----------------------------------------------------------------------------------------------------------------------
# extraction: stream each tracking file once
# ----------------------------------------------------------------------------------------------------------------------
def match_ids():
    return sorted(int(os.path.basename(p).split('_')[0]) for p in glob.glob(f'{TRK}/*_tracking_extrapolated.jsonl'))


def extract_match(mid):
    m = json.load(open(f'{SRC}/{mid}/{mid}_match.json'))
    L = float(m['pitch_length'])
    home, away = m['home_team']['id'], m['away_team']['id']
    ph = pd.read_csv(f'{SRC}/{mid}/{mid}_phases_of_play.csv')
    # players
    info = {}
    for p in m['players']:
        pt = p['playing_time'] or {}
        segs = pt.get('sequences') or [dict(start_frame=b['start_frame'], end_frame=b['end_frame']) for b in (pt.get('by_period') or [])]
        info[p['id']] = dict(team=p['team_id'], grp=(p['player_role'] or {}).get('position_group'),
                             acr=(p['player_role'] or {}).get('acronym'),
                             segs=[(s['start_frame'], s['end_frame']) for s in segs])
    outfield = {t: [pid for pid, v in info.items() if v['team'] == t and v['grp'] not in (None, 'Other')] for t in (home, away)}
    # frame -> phase row (half-open)
    fs = ph.frame_start.values
    fe = ph.frame_end.values
    order = np.argsort(fs)
    phase_of = {}
    for i in order:
        for f in range(int(fs[i]), int(fe[i])):
            phase_of[f] = i
    tip = ph.team_in_possession_id.values
    side = ph.attacking_side.values
    pper = ph.period.values
    gks = {t: [pid for pid, v in info.items() if v['team'] == t and v['grp'] == 'Other'] for t in (home, away)}
    nfr_inplay = 0
    n10 = 0
    nfull = 0
    nfull_thin = 0
    recs = []
    with open(f'{TRK}/{mid}_tracking_extrapolated.jsonl') as fh:
        for line in fh:
            d = json.loads(line)
            per = d['period']
            if per is None or per <= 0:
                continue
            f = d['frame']
            pi = phase_of.get(f)
            if pi is None:
                continue
            poss = tip[pi]
            dteam = away if poss == home else home
            g = 1.0 if side[pi] == 'left_to_right' else -1.0
            if ORIENT != 'phase' and int(pper[pi]) != int(per):   # phase row of another period (spec flaw note 2026-11-18)
                pd_ = {r['player_id']: r for r in d['player_data']}
                def _gx(t):
                    return [pd_[q]['x'] for q in gks[t] if q in pd_ and any(a <= f <= b for a, b in info[q]['segs'])]
                g = frame_g(pper[pi], per, g, gk_sign(_gx(dteam), _gx(home if dteam == away else away)), ORIENT)
                if g is None:
                    continue
                g = float(g)
            nfr_inplay += 1
            onp = [pid for pid in outfield[dteam] if any(a <= f <= b for a, b in info[pid]['segs'])]
            ok10 = len(onp) == 10
            if not ok10:
                if f % 10 == 0:
                    bx, by = d['ball_data']['x'], d['ball_data']['y']
                    ic = d['image_corners_projection']
                    vals = [ic[k] for k in ['x_top_left', 'y_top_left', 'x_bottom_left', 'y_bottom_left', 'x_bottom_right', 'y_bottom_right', 'x_top_right', 'y_top_right']]
                    recs.append(dict(match=mid, frame=f, team=dteam, g=g, L=L, ok10=False,
                                     ba=(L / 2 - g * bx) if (bx is not None and by is not None) else np.nan,
                                     bb=(g * by) if (bx is not None and by is not None) else np.nan,
                                     poly=(g * np.array(vals, dtype=float)) if all(v is not None for v in vals) else np.full(8, np.nan),
                                     full=False))
                continue
            n10 += 1
            pdat = {r['player_id']: r for r in d['player_data']}
            det = []
            for pid in onp:
                r = pdat.get(pid)
                det.append(-1 if r is None else (1 if r['is_detected'] else 0))
            bx, by = d['ball_data']['x'], d['ball_data']['y']
            ballok = bx is not None and by is not None
            full = all(x == 1 for x in det) and ballok
            if full:
                nfull += 1
                if f % 10 == 0:
                    nfull_thin += 1
            if f % 10 != 0:
                continue
            ic = d['image_corners_projection']
            keys = ['x_top_left', 'y_top_left', 'x_bottom_left', 'y_bottom_left', 'x_bottom_right', 'y_bottom_right', 'x_top_right', 'y_top_right']
            vals = [ic[k] for k in keys]
            polyok = all(v is not None for v in vals)
            poly = np.full(8, np.nan)
            if polyok:
                poly = np.array(vals, dtype=float)
                poly = g * poly  # x' = g x, y' = g y
            A = np.full(10, np.nan)
            Bc = np.full(10, np.nan)
            for j, pid in enumerate(onp):
                r = pdat.get(pid)
                if r is not None and r['x'] is not None and r['y'] is not None:
                    A[j] = L / 2 - g * r['x']
                    Bc[j] = g * r['y']
            grp = d['possession']['group']
            gteam = {'home team': home, 'away team': away}.get(grp)
            recs.append(dict(match=mid, frame=f, team=dteam, g=g, L=L, ok10=True,
                             ba=(L / 2 - g * bx) if ballok else np.nan, bb=(g * by) if ballok else np.nan,
                             poly=poly, A=A, B=Bc, det=np.array(det), acr=[info[p]['acr'] for p in onp],
                             grp=[info[p]['grp'] for p in onp], trk_same=(gteam == poss) if gteam is not None else False,
                             full=full))
    # thinned in-play defending frames with <10 on pitch (for the chain "thinned in-play" count we also count them)
    return dict(match=mid, L=L, home=home, away=away, n_inplay=nfr_inplay, n10=n10, nfull=nfull, nfull_thin=nfull_thin, recs=recs,
                n_inplay_thin_all=None)


def count_thin_inplay(mid):
    return None


def load_all():
    path = f'{CACHE}/extract.pkl'
    if os.path.exists(path):
        return pickle.load(open(path, 'rb'))
    t = time.time()
    with Pool(2) as pool:
        out = pool.map(extract_match, match_ids())
    pickle.dump(out, open(path, 'wb'))
    P(f'# extraction took {time.time() - t:.0f}s')
    return out



# ----------------------------------------------------------------------------------------------------------------------
# data containers
# ----------------------------------------------------------------------------------------------------------------------
class FS:
    """A set of target frames: positions (N,10) canonical, role codes, ball, cell, and truth measures."""
    pass


def cell_of(L, ba, bb):
    depth = np.where(ba < L / 3.0, 0, 1)
    lat = np.where(bb < -11.3, 0, np.where(bb > 11.3, 2, 1))
    return depth * 3 + lat


def hull_area_list(xs, ys):
    pts = sorted(set(zip(xs, ys)))
    if len(pts) < 3:
        return 0.0

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    h = lower[:-1] + upper[:-1]
    if len(h) < 3:
        return 0.0
    a = 0.0
    for i in range(len(h)):
        x1, y1 = h[i]
        x2, y2 = h[(i + 1) % len(h)]
        a += x1 * y2 - x2 * y1
    return abs(a) / 2.0


def measures(A, B, vis, which=MEASURES):
    """Exact measures on visible players. A,B (n,10); vis (n,10) bool. LH is nan where nv==0 (caller applies fallback)."""
    n = A.shape[0]
    nv = vis.sum(1)
    out = {}
    if 'LH' in which:
        s = np.sort(np.where(vis, A, np.inf), axis=1)[:, :4]
        k = np.minimum(nv, 4)
        msk = np.arange(4)[None, :] < k[:, None]
        tot = np.where(msk, s, 0.0).sum(1)
        out['LH'] = np.where(k > 0, tot / np.maximum(k, 1), np.nan)
    if 'W' in which:
        mx = np.where(vis, B, -np.inf).max(1)
        mn = np.where(vis, B, np.inf).min(1)
        out['W'] = np.where(nv >= 2, mx - mn, 0.0)
    if 'DP' in which:
        mx = np.where(vis, A, -np.inf).max(1)
        mn = np.where(vis, A, np.inf).min(1)
        out['DP'] = np.where(nv >= 2, mx - mn, 0.0)
    if 'AREA' in which:
        ar = np.zeros(n)
        idx = np.flatnonzero(nv >= 3)
        Al = A[idx].tolist()
        Bl = B[idx].tolist()
        Vl = vis[idx].tolist()
        for q, i in enumerate(idx):
            v = Vl[q]
            xs = [Al[q][j] for j in range(10) if v[j]]
            ys = [Bl[q][j] for j in range(10) if v[j]]
            ar[i] = hull_area_list(xs, ys)
        out['AREA'] = ar
    return out


def inpoly(polys, px, py):
    """Ray casting. polys (n,4,2), px,py (m,) -> (n,m) bool."""
    n = polys.shape[0]
    inside = np.zeros((n, len(px)), dtype=bool)
    for i in range(4):
        x1 = polys[:, i, 0][:, None]
        y1 = polys[:, i, 1][:, None]
        x2 = polys[:, (i + 1) % 4, 0][:, None]
        y2 = polys[:, (i + 1) % 4, 1][:, None]
        cond = (y1 > py[None, :]) != (y2 > py[None, :])
        with np.errstate(divide='ignore', invalid='ignore'):
            xint = x1 + (py[None, :] - y1) * (x2 - x1) / (y2 - y1)
        inside ^= cond & (px[None, :] < xint)
    return inside


# ----------------------------------------------------------------------------------------------------------------------
# build tables from extraction
# ----------------------------------------------------------------------------------------------------------------------
class Tables:
    pass


def build_tables(out):
    T = Tables()
    T.out = out
    T.mids = [o['match'] for o in out]
    T.mix = {m: i for i, m in enumerate(T.mids)}
    T.L = {o['match']: o['L'] for o in out}
    recs = [r for o in out for r in o['recs']]
    T.recs = recs
    acr_all = sorted({a for r in recs if r['ok10'] for a in r['acr']})
    T.acr_code = {a: i for i, a in enumerate(acr_all)}
    T.acr_names = acr_all
    T.grp_code = {g: i for i, g in enumerate(GROUPS)}
    # donors
    dd = [r for r in recs if np.isfinite(r['ba']) and np.isfinite(r['bb']) and np.all(np.isfinite(r['poly']))]
    T.donors = dd
    D = FS()
    D.n = len(dd)
    D.match = np.array([r['match'] for r in dd])
    D.frame = np.array([r['frame'] for r in dd])
    D.ba = np.array([r['ba'] for r in dd])
    D.bb = np.array([r['bb'] for r in dd])
    D.poly = np.array([r['poly'].reshape(4, 2) for r in dd])
    D.full = np.array([r['full'] for r in dd])
    D.L = np.array([r['L'] for r in dd])
    T.D = D
    return T


def make_frameset(T, recs, ms=MEASURES):
    F = FS()
    F.n = len(recs)
    F.match = np.array([r['match'] for r in recs])
    F.frame = np.array([r['frame'] for r in recs])
    F.team = np.array([r['team'] for r in recs])
    F.L = np.array([r['L'] for r in recs])
    F.A = np.array([r['A'] for r in recs])
    F.B = np.array([r['B'] for r in recs])
    F.acr = np.array([[T.acr_code[a] for a in r['acr']] for r in recs])
    F.grp = np.array([[T.grp_code[g] for g in r['grp']] for r in recs])
    F.ba = np.array([r['ba'] for r in recs])
    F.bb = np.array([r['bb'] for r in recs])
    F.cell = cell_of(F.L, F.ba, F.bb)
    F.third = (F.ba >= F.L / 3.0).astype(int)
    F.det = np.array([r['det'] for r in recs])
    F.trk_same = np.array([r['trk_same'] for r in recs])
    F.M = measures(F.A, F.B, np.ones_like(F.A, dtype=bool), ms)
    return F


# ----------------------------------------------------------------------------------------------------------------------
# masks
# ----------------------------------------------------------------------------------------------------------------------
class Masker:
    def __init__(self, F, D, radius=3.0, seed=SEED, donor_ok=None):
        self.F, self.D, self.R, self.seed = F, D, radius, seed
        ids = np.arange(D.n) if donor_ok is None else np.flatnonzero(donor_ok)
        self.ids = ids
        self.dm, self.da, self.db, self.poly = D.match[ids], D.ba[ids], D.bb[ids], D.poly[ids]
        self.base, self.basevis = [], []
        self.nbase = np.zeros(F.n, dtype=int)
        for i in range(F.n):
            d2 = (self.da - F.ba[i]) ** 2 + (self.db - F.bb[i]) ** 2
            c = np.flatnonzero((d2 <= radius * radius) & (self.dm != F.match[i]))
            self.base.append(c)
            self.nbase[i] = len(c)
            self.basevis.append(None)
        self.nfallback = 0

    def _vis(self, i, c):
        F = self.F
        px = F.L[i] / 2.0 - F.A[i]
        py = F.B[i]
        return inpoly(self.poly[c], px, py)

    def get(self, i, excl, tag):
        """excl: tuple of match ids to exclude (including the frame's own). Returns (5,10) visibility."""
        F = self.F
        c0 = self.base[i]
        extra = [e for e in excl if e != F.match[i]]
        if extra:
            keep = ~np.isin(self.dm[c0], extra)
            c = c0[keep]
        else:
            keep = None
            c = c0
        if len(c) < 20:
            self.nfallback += 1
            elig = np.flatnonzero(~np.isin(self.dm, list(excl) + [F.match[i]]))
            d2 = (self.da[elig] - F.ba[i]) ** 2 + (self.db[elig] - F.bb[i]) ** 2
            c = np.sort(elig[np.argsort(d2, kind='stable')[:20]])
            vis = self._vis(i, c)
        else:
            if self.basevis[i] is None:
                self.basevis[i] = self._vis(i, c0)
            vis = self.basevis[i] if keep is None else self.basevis[i][keep]
        rng = np.random.default_rng([self.seed, int(F.match[i]), int(F.frame[i]), int(tag)])
        k = rng.choice(len(c), K, replace=True)
        return vis[k]

    def masks(self, idx, excl_fn, tag):
        out = np.zeros((len(idx), K, 10), dtype=bool)
        for q, i in enumerate(idx):
            out[q] = self.get(i, excl_fn(i), tag)
        return out


# ----------------------------------------------------------------------------------------------------------------------
# fitted pieces
# ----------------------------------------------------------------------------------------------------------------------
class FTab:
    def __init__(self, F, idx, T, nacr, min_rows=100):
        cell = np.repeat(F.cell[idx][:, None], 10, axis=1).ravel()
        acr = F.acr[idx].ravel()
        grp = F.grp[idx].ravel()
        a = F.A[idx].ravel()
        b = F.B[idx].ravel()
        sa = np.zeros((nacr, 6)); sb = np.zeros((nacr, 6)); cn = np.zeros((nacr, 6))
        np.add.at(sa, (acr, cell), a); np.add.at(sb, (acr, cell), b); np.add.at(cn, (acr, cell), 1)
        sga = np.zeros(5); sgb = np.zeros(5); cg = np.zeros(5)
        np.add.at(sga, grp, a); np.add.at(sgb, grp, b); np.add.at(cg, grp, 1)
        acr_grp = np.zeros(nacr, dtype=int)
        acr_grp[acr] = grp
        TA = np.zeros((nacr, 6)); TB = np.zeros((nacr, 6))
        self.n_cell_ok = 0; self.n_acr_fb = 0; self.n_grp_fb = 0
        for r in range(nacr):
            tot = cn[r].sum()
            for c in range(6):
                if cn[r, c] >= min_rows:
                    TA[r, c] = sa[r, c] / cn[r, c]; TB[r, c] = sb[r, c] / cn[r, c]; self.n_cell_ok += 1
                elif tot > 0:
                    TA[r, c] = sa[r].sum() / tot; TB[r, c] = sb[r].sum() / tot; self.n_acr_fb += 1
                else:
                    gi = acr_grp_global[r] if r < len(acr_grp_global) else 0
                    TA[r, c] = sga[gi] / cg[gi]; TB[r, c] = sgb[gi] / cg[gi]; self.n_grp_fb += 1
        self.TA, self.TB = TA, TB


acr_grp_global = []  # set in main: acronym code -> group code


def ols_design(a, b):
    return np.column_stack([np.ones_like(a), a, b, a * a, b * b, a * b])


class Model:
    """Everything fitted on a set of training frames (with their training masks)."""
    pass


def pair_block(F, fi, vis, tab, cellmean, ms=MEASURES):
    """Features and V/F measures for pairs. fi (n,) frame indices; vis (n,10) bool."""
    A, B = F.A[fi], F.B[fi]
    acr, cell = F.acr[fi], F.cell[fi]
    grp = F.grp[fi]
    nv = vis.sum(1)
    V = measures(A, B, vis, ms)
    nofix = nv == 0
    V['LH'] = np.where(nofix, cellmean[cell], V['LH'])
    TAv = tab.TA[acr, cell[:, None]]
    TBv = tab.TB[acr, cell[:, None]]
    Af = np.where(vis, A, TAv)
    Bf = np.where(vis, B, TBv)
    Fm = measures(Af, Bf, np.ones_like(vis), ms)
    hid = ~vis
    common = [10 - nv] + [((grp == g) & hid).sum(1) for g in range(5)]
    common += [F.ba[fi], np.abs(F.bb[fi])]
    big = np.where(vis, A, np.nan)
    with np.errstate(all='ignore'):
        vm = np.where(nofix, F.ba[fi], np.nanmean(np.where(vis, A, np.nan), axis=1))
        vmin = np.where(nofix, F.ba[fi], np.nanmin(np.where(vis, A, np.nan), axis=1))
        vmax = np.where(nofix, F.ba[fi], np.nanmax(np.where(vis, A, np.nan), axis=1))
    common += [vm, vmin, vmax]
    common = np.column_stack(common).astype(float)
    return dict(V=V, F=Fm, common=common, nv=nv)


def efeat(blk, m):
    return np.column_stack([blk['V'][m], blk['F'][m], blk['common']])


def ridge_fit(X, y, lam, mu=None, sd=None):
    if mu is None:
        mu = X.mean(0)
        sd = X.std(0)
        sd = np.where(sd < 1e-12, 1.0, sd)
    Xs = (X - mu) / sd
    yb = y.mean()
    n = len(y)
    beta = np.linalg.solve(Xs.T @ Xs / n + lam * np.eye(X.shape[1]), Xs.T @ (y - yb) / n)
    return mu, sd, yb, beta


def ridge_pred(mod, X):
    mu, sd, yb, beta = mod
    return yb + ((X - mu) / sd) @ beta


def select_lambda(X, y, grp_rows):
    sse = np.zeros(len(LAMBDAS))
    for j in np.unique(grp_rows):
        te = grp_rows == j
        tr = ~te
        for li, lam in enumerate(LAMBDAS):
            mod = ridge_fit(X[tr], y[tr], lam)
            sse[li] += ((ridge_pred(mod, X[te]) - y[te]) ** 2).sum()
    return int(np.argmin(sse)), sse


def fit_model(F, train_idx, vis_train, nacr, ms=MEASURES):
    """vis_train (nt,5,10). Returns Model with F table, cell means, B and E for each measure, and chosen lambdas."""
    M = Model()
    M.tab = FTab(F, train_idx, None, nacr)
    M.cellmean = np.array([F.M['LH'][train_idx][F.cell[train_idx] == c].mean() for c in range(6)])
    M.B = {}
    for m in ms:
        X = ols_design(F.ba[train_idx], F.bb[train_idx])
        M.B[m] = np.linalg.lstsq(X, F.M[m][train_idx], rcond=None)[0]
    nt = len(train_idx)
    fi = np.repeat(train_idx, K)
    vis = vis_train.reshape(nt * K, 10)
    blk = pair_block(F, fi, vis, M.tab, M.cellmean, ms)
    grp_rows = F.match[fi]
    M.E = {}
    M.lam = {}
    M.sse = {}
    for m in ms:
        X = efeat(blk, m)
        y = F.M[m][fi] - blk['F'][m]
        li, sse = select_lambda(X, y, grp_rows)
        M.lam[m] = LAMBDAS[li]
        M.sse[m] = sse
        M.E[m] = ridge_fit(X, y, LAMBDAS[li])
    return M


def predict(M, F, idx, vis_test, ms=MEASURES):
    """idx (ne,), vis_test (ne,5,10) -> dict of per-pair arrays."""
    ne = len(idx)
    fi = np.repeat(idx, K)
    vis = vis_test.reshape(ne * K, 10)
    blk = pair_block(F, fi, vis, M.tab, M.cellmean, ms)
    res = dict(fi=fi, k=np.tile(np.arange(K), ne), nv=blk['nv'])
    for m in ms:
        res['V_' + m] = blk['V'][m]
        res['F_' + m] = blk['F'][m]
        bx = ols_design(F.ba[idx], F.bb[idx]) @ M.B[m]
        res['B_' + m] = np.repeat(bx, K)
        res['E_' + m] = blk['F'][m] + ridge_pred(M.E[m], efeat(blk, m))
        res['T_' + m] = F.M[m][fi]
    return res


def run_folds(F, folds, masker, excl_fn_maker, nacr, ms=MEASURES, verbose=True, store=None):
    """folds: list of (name, test_idx, train_idx, tag). excl_fn_maker(name)->fn(i)->tuple of excluded matches."""
    allres = []
    lams = {}
    for name, te, tr, tag in folds:
        t0 = time.time()
        ex = excl_fn_maker(name)
        vtr = masker.masks(tr, ex, tag)
        vte = masker.masks(te, ex, tag)
        M = fit_model(F, tr, vtr, nacr, ms)
        res = predict(M, F, te, vte, ms)
        res['fold'] = np.full(len(res['fi']), int(name))
        if store is not None:
            store[name] = (te, vte, tr, vtr)
        allres.append(res)
        lams[name] = dict(M.lam)
        if verbose:
            P(f'#   fold {name}: test {len(te)} train {len(tr)} lam {M.lam} fb(cell_ok,acr,grp)={M.tab.n_cell_ok},{M.tab.n_acr_fb},{M.tab.n_grp_fb} {time.time() - t0:.0f}s')
    out = {k: np.concatenate([r[k] for r in allres]) for k in allres[0]}
    return out, lams


# ----------------------------------------------------------------------------------------------------------------------
# statistics
# ----------------------------------------------------------------------------------------------------------------------
def anova_sigma(F, m):
    """Unbalanced one-way ANOVA on team-match means, method of moments (n0 formula); fallback SD of team means."""
    key = pd.DataFrame(dict(team=F.team, match=F.match, v=F.M[m]))
    tm = key.groupby(['team', 'match']).v.mean().reset_index()
    teams = sorted(tm.team.unique())
    ni = np.array([(tm.team == t).sum() for t in teams], float)
    ybi = np.array([tm.v[tm.team == t].mean() for t in teams])
    N = ni.sum(); k = len(teams)
    grand = tm.v.mean()
    ssb = (ni * (ybi - grand) ** 2).sum()
    ssw = sum(((tm.v[tm.team == t] - ybi[i]) ** 2).sum() for i, t in enumerate(teams))
    msb = ssb / (k - 1); msw = ssw / (N - k)
    n0 = (N - (ni ** 2).sum() / N) / (k - 1)
    vb = (msb - msw) / n0
    sd_team_means = ybi.std(ddof=1)
    if vb > 0:
        return float(np.sqrt(vb)), dict(var_comp=vb, used='anova', sd_team_means=sd_team_means, k=k, N=int(N))
    return float(sd_team_means), dict(var_comp=vb, used='sd_team_means', sd_team_means=sd_team_means, k=k, N=int(N))


def boot_stat(mi, vals, kind, Wd, sel=None, nm=20):
    """Per-match sums bootstrap for a single statistic: 'rmse' (vals = signed errors) or 'bias'."""
    if sel is not None:
        mi, vals = mi[sel], vals[sel]
    n = np.bincount(mi, minlength=nm).astype(float)
    s = np.bincount(mi, weights=(vals ** 2 if kind == 'rmse' else vals), minlength=nm)
    f = (lambda S, N: np.sqrt(S / N)) if kind == 'rmse' else (lambda S, N: S / N)
    with np.errstate(all='ignore'):
        pt = f(s.sum(), n.sum())
        d = f(s[Wd].sum(1), n[Wd].sum(1))
    lo, hi = np.nanpercentile(d, [2.5, 97.5])
    return pt, lo, hi, np.nanstd(d, ddof=1)


def boot_diff(mi, e1, e2, Wd, sel=None, nm=20):
    """RMSE(e1) - RMSE(e2) pooled; returns dict pt, lo, hi, se, p, mde, draws."""
    if sel is not None:
        mi, e1, e2 = mi[sel], e1[sel], e2[sel]
    n = np.bincount(mi, minlength=nm).astype(float)
    s1 = np.bincount(mi, weights=e1 ** 2, minlength=nm)
    s2 = np.bincount(mi, weights=e2 ** 2, minlength=nm)
    with np.errstate(all='ignore'):
        pt = np.sqrt(s1.sum() / n.sum()) - np.sqrt(s2.sum() / n.sum())
        nn = n[Wd].sum(1)
        d = np.sqrt(s1[Wd].sum(1) / nn) - np.sqrt(s2[Wd].sum(1) / nn)
    d = d[np.isfinite(d)]
    lo, hi = np.percentile(d, [2.5, 97.5])
    se = d.std(ddof=1)
    p = 2 * min((d <= 0).mean(), (d >= 0).mean())
    p = min(1.0, max(p, 1.0 / len(Wd)))
    return dict(pt=pt, lo=lo, hi=hi, se=se, p=p, mde=2.8 * se, nd=len(d))


def bh(pvals, q=0.05):
    order = np.argsort(pvals)
    m = len(pvals)
    k = 0
    for r, i in enumerate(order, 1):
        if pvals[i] <= q * r / m:
            k = r
    rej = np.zeros(m, bool)
    rej[order[:k]] = True
    return rej


def fmt(d, nd=3):
    return f"{d['pt']:+.{nd}f} [{d['lo']:+.{nd}f}, {d['hi']:+.{nd}f}] SE {d['se']:.{nd}f} MDE {d['mde']:.{nd}f} p {d['p']:.4f}"


def verdict(d, sig):
    if d['hi'] < 0:
        return 'detected (improvement)' + (' MATERIAL' if d['hi'] < -0.25 * sig else ' (not material)')
    if d['lo'] > 0:
        return 'detected (worse)'
    return 'not detected'


def lomo_folds(F, mask=None):
    ms = sorted(set(F.match.tolist()))
    folds = []
    for h in ms:
        te = np.flatnonzero((F.match == h) & (mask if mask is not None else True))
        tr = np.flatnonzero((F.match != h) & (mask if mask is not None else True))
        folds.append((h, te, tr, h))
    return folds


def per_match_pair(res, F, mids, e1k, e2k, m='LH'):
    return None


def main():
    t00 = time.time()
    global acr_grp_global
    out = load_all()
    T = build_tables(out)
    mids = T.mids
    P('# VISIBLE_SHAPE blind verification: raw output')
    if ORIENT != 'phase':
        P(f'# orientation: {ORIENT} (spec flaw note 2026-11-18)')
    P(f'matches {len(mids)}')
    Ls = sorted(set(T.L.values()))
    P(f'pitch lengths {Ls}')

    # ---- sample chain ----
    s1 = sum(o['n_inplay'] for o in out); s2 = sum(o['n10'] for o in out)
    s3 = sum(o['nfull'] for o in out); s4 = sum(o['nfull_thin'] for o in out)
    prim = [r for r in T.recs if r['ok10'] and r['full'] and r['ba'] < 2 * r['L'] / 3.0]
    s5 = len(prim)
    dropped = s1 - s2
    exp = [630971, 630970, 101522, 10145, 9576]
    got = [s1, s2, s3, s4, s5]
    P('## sample chain and anchor check')
    for nm, g, e in zip(['1 in-play defending frames', '2 exactly 10 outfield defenders', '3 full view', '4 thinned (frame%10==0)', '5 primary region ball a < 2L/3'], got, exp):
        P(f'step {nm}: {g} (expected {e}, rel diff {100 * (g - e) / e:+.3f}%)')
    P(f'dropped at step 2: {dropped}')
    ndon_all = len(T.donors)
    ndon_ok10 = sum(1 for r in T.donors if r['ok10'])
    ndon_prim = sum(1 for r in T.donors if r['ba'] < 2 * r['L'] / 3.0)
    P(f'donor pool (thinned in-play defending, ball xy, complete polygon): all regions {ndon_all}; of which ok10 {ndon_ok10}; ball a<2L/3 only {ndon_prim}; expected 59461')
    ok_anchor = all(abs(g - e) / e <= 0.005 for g, e in zip(got, exp)) and (abs(ndon_all - 59461) / 59461 <= 0.005 or abs(ndon_prim - 59461) / 59461 <= 0.005)
    P(f'anchor check pass: {ok_anchor}')
    if not ok_anchor:
        P('STOP: anchor failed')
        return

    ng = {g: i for i, g in enumerate(GROUPS)}
    nacr = len(T.acr_names)
    acr_grp_global = np.zeros(nacr, dtype=int)
    agc = {}
    for r in T.recs:
        if r['ok10']:
            for a, g in zip(r['acr'], r['grp']):
                agc.setdefault(a, set()).add(g)
    P(f'acronyms {nacr}: {T.acr_names}; acronyms with >1 group: {[a for a, g in agc.items() if len(g) > 1]}')
    for a, g in agc.items():
        acr_grp_global[T.acr_code[a]] = T.grp_code[sorted(g)[0]]

    F = make_frameset(T, prim)
    mi = np.array([T.mix[m] for m in F.match])
    P(f'primary frames {F.n}; matches {len(set(F.match))}; teams {len(set(F.team))}')
    tmc = pd.DataFrame(dict(t=F.team, m=F.match)).groupby(['t', 'm']).size()
    P(f'team-matches {len(tmc)}; frames per team-match {tmc.min()} to {tmc.max()}')
    perm = pd.Series(F.match).value_counts()
    P(f'frames per match {perm.min()} to {perm.max()}; matches with <300 frames: {(perm < 300).sum()}')
    P(f'frames per team (13 expected): ' + str(dict(sorted(pd.Series(F.team).value_counts().items()))))

    # ---- sigma ----
    P('## sigma_M (between-team SD, unbalanced one-way ANOVA on team-match means)')
    sig = {}
    for m in MEASURES:
        sig[m], info = anova_sigma(F, m)
        P(f'sigma {m}: {sig[m]:.4f}  ({info["used"]}; var_comp {info["var_comp"]:.4f}; SD of {info["k"]} team means {info["sd_team_means"]:.4f}; N team-matches {info["N"]}); full-view mean {F.M[m].mean():.3f} SD {F.M[m].std(ddof=1):.3f}')

    # ---- masker and LOMO ----
    t0 = time.time()
    masker = Masker(F, T.D, radius=3.0, seed=SEED)
    P(f'## masks: base candidates within 3.0 m (other matches only): median {np.median(masker.nbase):.0f}, p5 {np.percentile(masker.nbase, 5):.0f}, min {masker.nbase.min()}; frames with <20: {(masker.nbase < 20).sum()} of {F.n} ({100 * (masker.nbase < 20).mean():.3f}%)  [{time.time() - t0:.0f}s]')
    P('# LOMO main run (4 measures)')
    store = {}
    Wd = np.random.default_rng(SEED).integers(0, 20, size=(NB, 20))
    folds = lomo_folds(F)
    res, lams = run_folds(F, folds, masker, lambda h: (lambda i: (int(F.match[i]), int(h))), nacr, store=store)
    P(f'# fallback-to-20-nearest events during the LOMO run (frame,fold draws): {masker.nfallback}')
    np.savez_compressed(f'{CACHE}/lomo_res.npz', **{k: v for k, v in res.items()})
    pickle.dump(dict(store=store, lams=lams), open(f'{CACHE}/lomo_store.pkl', 'wb'))
    analyse(F, T, res, lams, mi, Wd, sig, masker, store, nacr)
    P(f'# total {time.time() - t00:.0f}s')


def analyse(F, T, res, lams, mi, Wd, sig, masker, store, nacr):
    fi = res['fi']
    pm = mi[fi]
    nv = res['nv']
    nh = 10 - nv
    third = F.third[fi]
    # ---- R1 stops ----
    P('## R1 stop-rule diagnostics')
    P(f'M_full non-finite share on sample frames: ' + ', '.join(f'{m} {np.mean(~np.isfinite(F.M[m])):.4f}' for m in MEASURES))
    for m in MEASURES:
        for meth in 'VFBE':
            bad = np.mean(~np.isfinite(res[f'{meth}_{m}']))
            if bad > 0:
                P(f'  non-finite share {meth}_{m}: {bad:.5f}')
    P('  (all method outputs finite unless listed above)')
    need = dict(LH=1, W=2, DP=2, AREA=3)
    P('share of test masks with too few visible players: ' + ', '.join(f'{m} (n_v<{need[m]}) {np.mean(nv < need[m]):.4f}' for m in MEASURES))
    P(f'test pairs {len(fi)}; mean post-mask hidden {nh.mean():.3f}; hidden distribution 0..10: ' + str(np.bincount(nh, minlength=11).tolist()))
    # ---- PRIMARY ----
    err = {(meth, m): res[f'{meth}_{m}'] - res[f'T_{m}'] for meth in 'VFBE' for m in MEASURES}
    P('## PRIMARY: Delta = RMSE(E) - RMSE(F), LH, pooled held-out (frame, mask) pairs')
    d = boot_diff(pm, err['E', 'LH'], err['F', 'LH'], Wd)
    P(f'Delta = {fmt(d)}')
    P(f'Delta/sigma_LH = {d["pt"] / sig["LH"]:+.4f} (sigma_LH {sig["LH"]:.4f}); CI/sigma [{d["lo"] / sig["LH"]:+.4f}, {d["hi"] / sig["LH"]:+.4f}]; material threshold -0.25*sigma = {-0.25 * sig["LH"]:.4f}')
    P(f'verdict: {verdict(d, sig["LH"])}')
    n_m = np.bincount(pm, minlength=20).astype(float)
    r_e = np.sqrt(np.bincount(pm, weights=err['E', 'LH'] ** 2, minlength=20) / n_m)
    r_f = np.sqrt(np.bincount(pm, weights=err['F', 'LH'] ** 2, minlength=20) / n_m)
    P(f'matches where RMSE(E) < RMSE(F): {(r_e < r_f).sum()} of 20')
    primary = d
    # ---- descriptive ----
    P('## descriptive error (bias, RMSE) by method, pooled held-out pairs; units m (AREA m2); x sigma in brackets; 95% CI by the match bootstrap')
    for m in MEASURES:
        P(f'-- {m} (sigma {sig[m]:.3f})')
        for meth in 'VFBE':
            e = err[meth, m]
            b = boot_stat(pm, e, 'bias', Wd)
            r = boot_stat(pm, e, 'rmse', Wd)
            P(f'  {meth}: bias {b[0]:+.3f} [{b[1]:+.3f},{b[2]:+.3f}] ({b[0] / sig[m]:+.3f} sigma)  RMSE {r[0]:.3f} [{r[1]:.3f},{r[2]:.3f}] ({r[0] / sig[m]:.3f} sigma)')
    P('## RMSE by post-mask hidden count (0,1,2,3,4,5+): pairs and RMSE of V,F,B,E')
    strata = [(f'{k}', nh == k) for k in range(5)] + [('5+', nh >= 5)]
    for m in MEASURES:
        P(f'-- {m}')
        for nm_, sel in strata:
            P(f'  hidden {nm_}: n {sel.sum()}  ' + '  '.join(f'{meth} {np.sqrt(np.mean(err[meth, m][sel] ** 2)):.3f}' for meth in 'VFBE'))
    # ---- secondaries ----
    P('## secondaries S1-S7 (RMSE differences, same draws)')
    defs = [('S1', 'LH', 'E', 'V', None), ('S2', 'LH', 'E', 'B', None), ('S3', 'W', 'E', 'V', None), ('S4', 'DP', 'E', 'V', None),
            ('S5', 'AREA', 'E', 'V', None), ('S6', 'LH', 'E', 'F', nh >= 3), ('S7', 'LH', 'F', 'V', None)]
    sres = {}
    for nm_, m, a, b, sel in defs:
        dd = boot_diff(pm, err[a, m], err[b, m], Wd, sel=sel)
        sres[nm_] = dd
    rej = bh(np.array([sres[k]['p'] for k in sres]))
    for (nm_, m, a, b, sel), r in zip(defs, rej):
        dd = sres[nm_]
        n_sel = len(pm) if sel is None else int(sel.sum())
        P(f'{nm_} {m} RMSE({a})-RMSE({b}) n={n_sel}: {fmt(dd)}  CI-verdict: {verdict(dd, sig[m])}; BH reject: {bool(r)}')
    # ---- T1 ----
    P('## T1 transport check: simulated mean hidden on full-view targets vs observed mean hidden on real thinned in-play defending frames (ball xy, a<2L/3)')
    obs = [r for r in T.recs if r['ok10'] and np.isfinite(r['ba']) and r['ba'] < 2 * r['L'] / 3.0]
    o_m = np.array([T.mix[r['match']] for r in obs])
    o_h = np.array([(r['det'] != 1).sum() for r in obs])
    o_t = np.array([int(r['ba'] >= r['L'] / 3.0) for r in obs])
    P(f'observed frames {len(obs)}; overall mean hidden {o_h.mean():.3f}; share none hidden {np.mean(o_h == 0):.3f}; >=3 hidden {np.mean(o_h >= 3):.3f}; >=5 {np.mean(o_h >= 5):.3f}; >=7 {np.mean(o_h >= 7):.3f}')
    for t, nm_ in [(0, 'own third'), (1, 'middle third')]:
        s_n = np.bincount(pm[third == t], minlength=20).astype(float)
        s_s = np.bincount(pm[third == t], weights=nh[third == t], minlength=20)
        o_n = np.bincount(o_m[o_t == t], minlength=20).astype(float)
        o_s = np.bincount(o_m[o_t == t], weights=o_h[o_t == t], minlength=20)
        with np.errstate(all='ignore'):
            pt = s_s.sum() / s_n.sum() - o_s.sum() / o_n.sum()
            dr = s_s[Wd].sum(1) / s_n[Wd].sum(1) - o_s[Wd].sum(1) / o_n[Wd].sum(1)
        lo, hi = np.nanpercentile(dr, [2.5, 97.5])
        flag = 'LOWER BOUND label' if pt < -0.5 else ('UPPER BOUND label' if pt > 0.5 else 'no flag')
        P(f'{nm_}: simulated {s_s.sum() / s_n.sum():.3f} (pairs {int(s_n.sum())}), observed {o_s.sum() / o_n.sum():.3f} (frames {int(o_n.sum())}); diff {pt:+.3f} [{lo:+.3f}, {hi:+.3f}] -> {flag} (point estimate rule)')
    # ---- D2 ----
    P('## D2 heterogeneity')
    for t, nm_ in [(0, 'own third'), (1, 'middle third')]:
        sel = third == t
        P(f'{nm_}: pairs {sel.sum()}')
        for lab, a, b in [('primary E-F', 'E', 'F'), ('S1 E-V', 'E', 'V'), ('S7 F-V', 'F', 'V')]:
            P(f'   {lab}: {fmt(boot_diff(pm, err[a, "LH"], err[b, "LH"], Wd, sel=sel))}')
        P('   RMSE V,F,B,E: ' + ', '.join(f'{meth} {np.sqrt(np.mean(err[meth, "LH"][sel] ** 2)):.3f}' for meth in 'VFBE'))
    P('by hidden count (post-mask): primary E-F, S1 E-V, S7 F-V (point, CI)')
    for nm_, sel in strata:
        parts = []
        for lab, a, b in [('E-F', 'E', 'F'), ('E-V', 'E', 'V'), ('F-V', 'F', 'V')]:
            dd = boot_diff(pm, err[a, 'LH'], err[b, 'LH'], Wd, sel=sel)
            parts.append(f'{lab} {dd["pt"]:+.3f} [{dd["lo"]:+.3f},{dd["hi"]:+.3f}]')
        P(f'  hidden {nm_} (n {sel.sum()}): ' + '; '.join(parts))
    P('per-match primary delta (RMSE(E)-RMSE(F) within match): ' + ', '.join(f'{T.mids[i]}:{r_e[i] - r_f[i]:+.3f}' for i in range(20)))
    dr_ = []
    for j in range(20):
        keep = pm != j
        dr_.append(np.sqrt(np.mean(err['E', 'LH'][keep] ** 2)) - np.sqrt(np.mean(err['F', 'LH'][keep] ** 2)))
    P(f'drop-one-match range of primary: [{min(dr_):+.4f}, {max(dr_):+.4f}]; per dropped match: ' + ', '.join(f'{T.mids[j]}:{dr_[j]:+.3f}' for j in range(20)))
    # ---- D6 ----
    P('## D6 chosen lambda per fold (match id: LH, W, DP, AREA)')
    for h, l in lams.items():
        P(f'  {h}: ' + ', '.join(f'{m} {l[m]:g}' for m in MEASURES))
    for m in MEASURES:
        P(f'  {m} lambda counts: ' + str({lam: sum(1 for l in lams.values() if l[m] == lam) for lam in LAMBDAS}))
    # ---- D1 ----
    d1(F, T, masker, nacr, Wd)
    # ---- D3 / D4 / D5 ----
    d3(F, T, nacr, mi, Wd, sig)
    d4(F, T, store, nacr, mi, Wd, sig)
    d5(F, T, nacr, sig)


def d1(F, T, masker, nacr, Wd):
    P('## D1 vendor agreement (not accuracy)')
    allidx = np.arange(F.n)
    ex = lambda i: (int(F.match[i]),)
    vtr = masker.masks(allidx, ex, 0)
    M = fit_model(F, allidx, vtr, nacr, ['LH'])
    P(f'D1 fit on all 20 matches (tag 0): lambda {M.lam}')
    tg = [r for r in T.recs if r['ok10'] and not r['full'] and np.isfinite(r['ba']) and r['ba'] < 2 * r['L'] / 3.0 and np.all(r['det'] != -1) and np.all(np.isfinite(r['A']))]
    P(f'D1 frames: {len(tg)}')
    F1 = make_frameset(T, tg, ['LH'])
    mi1 = np.array([T.mix[m] for m in F1.match])
    vis = F1.det == 1
    blk = pair_block(F1, np.arange(F1.n), vis, M.tab, M.cellmean, ['LH'])
    eV = blk['V']['LH'] - F1.M['LH']
    eF = blk['F']['LH'] - F1.M['LH']
    eE = blk['F']['LH'] + ridge_pred(M.E['LH'], efeat(blk, 'LH')) - F1.M['LH']
    nh1 = 10 - vis.sum(1)
    P(f'D1 hidden count mean {nh1.mean():.3f}; none hidden {np.mean(nh1 == 0):.3f}')
    for nm_, e in [('V', eV), ('F', eF), ('E', eE)]:
        r = boot_stat(mi1, e, 'rmse', Wd)
        b = boot_stat(mi1, e, 'bias', Wd)
        P(f'  RMSD vs vendor LH, {nm_}: {r[0]:.3f} [{r[1]:.3f}, {r[2]:.3f}]  mean diff (method - vendor) {b[0]:+.3f} [{b[1]:+.3f},{b[2]:+.3f}]')
    P('  by hidden count (RMSD V,F,E): ' + '; '.join(f'{k}: n {int((nh1 == k).sum())} ' + ','.join(f'{np.sqrt(np.mean(e[nh1 == k] ** 2)):.3f}' for e in (eV, eF, eE)) for k in range(0, 8) if (nh1 == k).sum() > 0))


def lh_delta(res, F, T, Wd, mi_all=None, group=None, nm=20):
    fi = res['fi']
    mi_ = np.array([T.mix[m] for m in F.match[fi]]) if group is None else group
    eE = res['E_LH'] - res['T_LH']
    eF = res['F_LH'] - res['T_LH']
    return boot_diff(mi_, eE, eF, Wd, nm=nm), mi_, eE, eF


def d3(F, T, nacr, mi, Wd, sig):
    P('## D3 mask sensitivity (LH-only LOMO reruns)')
    folds = lomo_folds(F)
    variants = [('(a) mask seed 20261010', dict(radius=3.0, seed=20261010, donor_ok=None)),
                ('(b) radius 5 m', dict(radius=5.0, seed=SEED, donor_ok=None)),
                ('(c) donors not full-view', dict(radius=3.0, seed=SEED, donor_ok=~T.D.full))]
    for nm_, kw in variants:
        mk = Masker(F, T.D, **kw)
        P(f'{nm_}: base candidates median {np.median(mk.nbase):.0f}, p5 {np.percentile(mk.nbase, 5):.0f}, frames with <20 (own match excluded only): {(mk.nbase < 20).sum()}')
        res, lams = run_folds(F, folds, mk, lambda h: (lambda i: (int(F.match[i]), int(h))), nacr, ms=['LH'], verbose=False)
        d, mi_, eE, eF = lh_delta(res, F, T, Wd)
        eV = res['V_LH'] - res['T_LH']
        dv = boot_diff(mi_, eE, eV, Wd)
        P(f'   primary Delta E-F: {fmt(d)}  -> {verdict(d, sig["LH"])}; RMSE V {np.sqrt(np.mean(eV ** 2)):.3f} F {np.sqrt(np.mean(eF ** 2)):.3f} E {np.sqrt(np.mean(eE ** 2)):.3f}; S1 E-V {fmt(dv)}; mean hidden {np.mean(10 - res["nv"]):.3f}; fallbacks {mk.nfallback}')


def d4(F, T, store, nacr, mi, Wd, sig):
    P('## D4 possession definition: frames where tracking possession.group also names the same defending team')
    P(f'frames kept {int(F.trk_same.sum())} of {F.n} ({100 * F.trk_same.mean():.1f}%)')
    allres = []
    for h, (te, vte, tr, vtr) in store.items():
        kte = F.trk_same[te]
        ktr = F.trk_same[tr]
        te2, vte2, tr2, vtr2 = te[kte], vte[kte], tr[ktr], vtr[ktr]
        M = fit_model(F, tr2, vtr2, nacr, ['LH'])
        allres.append(predict(M, F, te2, vte2, ['LH']))
    res = {k: np.concatenate([r[k] for r in allres]) for k in allres[0]}
    d, mi_, eE, eF = lh_delta(res, F, T, Wd)
    eV = res['V_LH'] - res['T_LH']
    P(f'D4 primary Delta E-F: {fmt(d)}  -> {verdict(d, sig["LH"])}; RMSE V {np.sqrt(np.mean(eV ** 2)):.3f} F {np.sqrt(np.mean(eF ** 2)):.3f} E {np.sqrt(np.mean(eE ** 2)):.3f}; pairs {len(eE)}')


def d5(F, T, nacr, sig):
    P('## D5 leave-one-team-out (LH only; team-cluster bootstrap, 13 teams)')
    teams = sorted(set(F.team.tolist()))
    team_matches = {t: {o['match'] for o in T.out if t in (o['home'], o['away'])} for t in teams}
    mk = Masker(F, T.D, radius=3.0, seed=SEED)
    folds = []
    for t in teams:
        te = np.flatnonzero(F.team == t)
        tr = np.flatnonzero(~np.isin(F.match, list(team_matches[t])))
        folds.append((t, te, tr, t))
    res, lams = run_folds(F, folds, mk, lambda t: (lambda i: tuple(sorted(set([int(F.match[i])] + [int(x) for x in team_matches[t]])))), nacr, ms=['LH'], verbose=False)
    ti = np.array([teams.index(t) for t in F.team[res['fi']]])
    W5 = np.random.default_rng(SEED).integers(0, 13, size=(NB, 13))
    eE = res['E_LH'] - res['T_LH']; eF = res['F_LH'] - res['T_LH']; eV = res['V_LH'] - res['T_LH']
    d = boot_diff(ti, eE, eF, W5, nm=13)
    P(f'D5 primary Delta E-F: {fmt(d)}  -> {verdict(d, sig["LH"])}; RMSE V {np.sqrt(np.mean(eV ** 2)):.3f} F {np.sqrt(np.mean(eF ** 2)):.3f} E {np.sqrt(np.mean(eE ** 2)):.3f}; pairs {len(eE)}')
    P(f'D5 train frames per fold: ' + ', '.join(f'{t}:{len(f[2])}' for t, f in zip(teams, folds)))
    P(f'D5 lambdas: ' + ', '.join(f'{t}:{lams[t]["LH"]:g}' for t in teams))


if __name__ == '__main__':
    main()
