"""VISIBLE_SHAPE pre-registered run (spec: VISIBLE_SHAPE_SCOPE.md at commit c7cc961).

Run:  python -I scripts/visible_shape.py   (needs data/raw from scripts/acquire_data.py; uses the installed package after
      `pip install -e .`, else this checkout's src/)
A thin driver over the visible_shape package (src/visible_shape): the package holds the method (camera views, measures,
fill-in, estimator, harness, SkillCorner loaders); this file holds the pre-registered experiment (sample, folds,
bootstrap, report).  Importing it loads nothing; load_context() builds the sample, main() runs the analysis.
Per-match caches (data/cache/, gitignored) are built on demand by visible_shape.skillcorner.ensure_caches if missing.
Writes all stdout to reports/visible_shape_output.txt, plus reports/visible_shape_fig1.png and _fig2.png.

RESOLUTIONS (decided before looking at any result; also copied into reports/visible_shape.md):
 R1  Stop rule "a shape measure cannot be computed on > 1% of frames": read literally against the spec's own definitions
     (which give a value, 0 or a fallback, when too few players are visible): STOP only if M_full is non-finite on > 1% of
     sample frames or any method output is non-finite on > 1% of (frame, mask) pairs. Shares of masks with fewer visible
     players than a measure needs are printed as information, not as a stop.
 R2  Bootstrap: draws W = rng.integers(0, 20, size=(2000, 20)) from default_rng(20261009), matches in sorted id order, one
     draw set used for every LOMO statistic. Bootstrap SE = SD of draws (ddof=1). CI = 2.5/97.5 percentiles. p = 2 x min(share of
     draws <= 0, share of draws >= 0), floored at 1/2000, capped at 1. BH step-up at q = 0.05 over S1..S7.
 R3  Mask draw: candidates = donors within radius (Euclidean in (a, b)) of the target ball, from matches other than the frame's own
     and the held-out set, sorted by (match id, frame); if < 20, the 20 nearest (same exclusions) re-sorted by (match, frame).
     picks = default_rng([seed, match, frame, tag]).choice(len(cand), size=5, replace=True). tag = held-out match (LOMO),
     held-out team id (D5), 0 (D1 final fit).
 R4  Outer fold: F table, B fit, ball-cell mean of M_full (V fallback when no player is visible) and E all use the thinned primary
     full-view frames of the training matches (E with their 5 masks each). Inner CV (leave-one-training-match-out) only selects
     lambda; standardisation is recomputed on the inner-training rows; F table / B are not refitted inside the inner CV.
 R5  F table chain: (acronym, ball cell) mean if >= 100 training rows, else the acronym mean over all cells, else (acronym unseen
     in the training matches) the mean of the acronym's position group. Acronym -> group map from the primary sample.
 R6  Ball cell: depth own third if ball a < L/3 else middle third; lateral b < -11.3 / |b| <= 11.3 / b > 11.3 (as probe p26).
 R7  B is one prediction per frame (identical across its 5 masks). Errors are method minus M_full per (frame, mask).
 R8  "Matches improved" = matches whose pooled RMSE of E is below that of F (primary), per match.
 R9  Hidden-count strata use the post-mask count of hidden defenders (0,1,2,3,4,5+).
 R10 D1: frames = thinned, ball xy present, ball a < 2L/3, in-play defending, not full-view, all 10 listed; vendor LH = mean of the
     4 smallest vendor-listed a (extrapolated included); V uses is_detected==1 players only; F table, E from all 20 matches'
     masked frames (tag 0, donors from other matches). RMSD with match-bootstrap CI (the R2 draws).
 R11 D3: LOMO re-runs for LH only: (a) mask seed 20261010, (b) radius 5 m, (c) donor pool = donors that are not full-view.
 R12 D4: both training and test frames restricted to those where tracking possession.group names the same defending team.
 R13 D5: fold = one team; test = that team's primary frames; training = primary frames of matches not involving that team; donors
     exclude matches involving that team and the frame's own match; CI by a team-cluster bootstrap (13 teams, 2000 draws,
     default_rng(20261009), integers(0,13,(2000,13))).
 R14 T1 observed mean hidden: thinned in-play defending frames with ball xy and ball a < 2L/3 (all visibility, hidden = is_detected != 1)
     per depth third; rule applied to the point estimate (simulated minus observed < -0.5 lower bound, > +0.5 upper bound).
 R15 sigma_M from the anova() of probe p29 on the thinned primary full-view frames of all 20 matches (variance component, else SD of
     the 13 team means).
ORIENTATION (spec flaw note of 2026-11-18 in VISIBLE_SHAPE_SCOPE.md; visible_shape.orientation): environment
VISIBLE_SHAPE_ORIENTATION = exclude (default, the fix rule: frames whose phase period differs from the tracking period are dropped
from every frame set), goalkeeper (sensitivity: those frames oriented by the goalkeepers; writes *_orient-goalkeeper.txt, no figures)
or phase (the original definition, reproduces the 2026-10-09 run; writes *_orient-phase.txt, no figures).
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# This file shares its name with the package it drives; without -I Python puts this folder first on the path, where
# `import visible_shape` would find this file instead of the package.
sys.path[:] = [p for p in sys.path if os.path.abspath(p or os.curdir) != HERE]
try:
    import visible_shape  # noqa: F401  (installed by `pip install -e .`)
except ImportError:       # not installed: use this checkout's src/
    sys.path.insert(0, os.path.join(ROOT, 'src'))

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from visible_shape import (METRICS, Frames, ball_cell, donor_candidates, donor_views, evaluate, full_measures,
                           pick_donors, role_group_map, shape_measures, variance_components, VisibleShapeModel)
from visible_shape import orientation as orient
from visible_shape.skillcorner import (GROUPS, all_acronyms, build_defending_frames, dense, ensure_caches, fullview,
                                       match_ids, match_json, source_dir, thin)

OUT = os.path.join(ROOT, 'reports')
SEED = 20261009
K = 5
NB = 2000
LAMS = [1e-4, 1e-3, 1e-2, 1e-1]
MEAS = ['LH', 'W', 'DP', 'AREA']
METH = ['V', 'F', 'B', 'E']
MIN_V = {'LH': 1, 'W': 2, 'DP': 2, 'AREA': 3}
EXP = dict(defending=630971, ten=630970, fullview=101522, fv_thin=10145, primary=9576, donors=59461)   # anchor counts


class Tee:
    def __init__(self, path):
        self.f = open(path, 'w'); self.o = sys.stdout

    def write(self, s):
        self.f.write(s); self.o.write(s)

    def flush(self):
        self.f.flush(); self.o.flush()


def log(*a):
    print(*a, flush=True)


def stop(msg):
    log('STOP: ' + msg); sys.exit(2)


meas = shape_measures            # measures of the visible set (name kept for scripts/visible_shape_media.py)


def load_context(orient_mode=None):
    """Load the 20 matches, build the frame sets (primary sample SM, donor pool DN), run the anchor check and self-tests,
    and return everything the analysis and scripts/visible_shape_media.py use, as a dict."""
    ORIENT = orient.mode_from_env() if orient_mode is None else orient_mode
    ensure_caches()   # builds any missing per-match tracking cache (or exits naming the command if there is no raw data)
    ACR = all_acronyms()
    SRC = source_dir()
    log('VISIBLE_SHAPE run; spec commit c7cc961' + ('' if ORIENT == 'phase' else '; orientation: %s (spec flaw note 2026-11-18)' % ORIENT))
    mids = match_ids()
    R = {}
    chain = dict(defending=0, ten=0, fullview=0, fv_thin=0)
    OINFO = dict(dropped=0, flipped=0, kept_mismatch=0)
    for m in mids:
        r, _ = build_defending_frames(m, ACR)
        pp = orient.phase_periods(SRC, m)[r['phase']]
        r, oi = orient.apply(r, pp, ORIENT, gk=orient.goalkeeper_side(dense(m), r) if ORIENT == 'goalkeeper' else None)
        pp = orient.phase_periods(SRC, m)[r['phase']]
        if ORIENT == 'exclude': orient.assert_oriented(pp, r['period'], 'match %d' % m)                  # gate: the fix rule holds
        if ORIENT == 'goalkeeper': orient.assert_goalkeeper_oriented(r['g'], orient.goalkeeper_side(dense(m), r), pp, r['period'], 'match %d' % m)
        for k in OINFO: OINFO[k] += oi[k]
        r['fv'] = fullview(r); R[m] = r
        chain['defending'] += len(r['fidx']); chain['ten'] += int((r['nout'] == 10).sum())
        f = fullview(r); chain['fullview'] += int(f.sum()); chain['fv_thin'] += int((f & thin(r)).sum())

    def cat_sel(selfun, keys):
        out = {k: [] for k in keys}
        for m in mids:
            r = R[m]; s = selfun(r)
            for k in keys: out[k].append(r[k][s])
        out = {k: np.concatenate(v) for k, v in out.items()}
        o = np.lexsort((out['fidx'], out['mid'])); return {k: v[o] for k, v in out.items()}
    KEYS = ['mid', 'fidx', 'team', 'A', 'B', 'S', 'AC', 'GR', 'ba', 'bb', 'L', 'poly', 'pgagree']
    SM = cat_sel(lambda r: fullview(r) & thin(r) & (r['ba'] < 2 * r['L'] / 3), KEYS)
    DN = cat_sel(lambda r: thin(r) & np.isfinite(r['ba']) & np.isfinite(r['bb']) & np.isfinite(r['poly']).all(1), KEYS + ['nout', 'fv'])
    N = len(SM['mid']); ND = len(DN['mid'])
    log('\n== SAMPLE CHAIN ==')
    if ORIENT != 'phase':
        log('orientation %s: in-play defending frames whose phase period differs from the tracking period: dropped %d, oriented by the goalkeepers %d, kept as the phase says %d' % (
            ORIENT, OINFO['dropped'], OINFO['flipped'], OINFO['kept_mismatch']))
    got = dict(chain, primary=N, donors=ND)
    bad = []
    for k, lab in [('defending', '1 in-play defending frames'), ('ten', '2 with exactly 10 outfield defenders'), ('fullview', '3 full view'),
                   ('fv_thin', '4 thinned (frame%10==0)'), ('primary', '5 primary region (ball a < 2L/3)'), ('donors', 'donor pool')]:
        dev = abs(got[k] - EXP[k]) / EXP[k]
        log('%-42s %8d  expected %8d  dev %.4f%%' % (lab, got[k], EXP[k], 100 * dev))
        if dev > 0.005: bad.append(k)
    log('matches %d ; team-matches %d ; teams %d' % (len(set(SM['mid'])), len(set(zip(SM['team'], SM['mid']))), len(set(SM['team']))))
    if bad: stop('anchor check failed for ' + ','.join(bad))
    log('ANCHOR CHECK: PASS (all within 0.5%)')

    MID_IX = {m: i for i, m in enumerate(mids)}
    smi = np.array([MID_IX[m] for m in SM['mid']])   # match index per sample frame
    dmi = np.array([MID_IX[m] for m in DN['mid']])
    SM['cell'] = ball_cell(SM['ba'], SM['bb'], SM['L'])
    ACR_GROUP = role_group_map(SM['AC'], SM['GR'], len(ACR))

    # self-tests (gate with its test): masked-measure code equals the probe's full-view measures when nothing is hidden
    _t = slice(0, 400)
    _ref = full_measures(SM['A'][_t], SM['B'][_t]); _mine = meas(SM['A'][_t], SM['B'][_t], np.ones((400, 10), bool), MEAS)
    for k in MEAS: assert np.allclose(_ref[k], _mine[k]), 'measure self-test failed: ' + k
    _hid = np.ones((400, 10), bool); _hid[:, :3] = False
    assert np.isfinite(meas(SM['A'][_t], SM['B'][_t], _hid, ['LH'])['LH']).all()
    log('SELF-TESTS: masked-measure code equals probe measures with nothing hidden (LH, W, DP, AREA): PASS')

    MFULL = full_measures(SM['A'], SM['B'])
    SIG = {}
    for k in MEAS:
        vb, msw, icc, tmeans, tmm = variance_components(MFULL[k], SM['team'], SM['mid'])
        SIG[k] = float(np.sqrt(vb)) if vb > 0 else float(tmeans.std(ddof=1))
        log('sigma_%s = %.4f (%s) ; variance-component between-team SD %.4f ; ICC(1) %.3f ; SD of team means %.4f' % (
            k, SIG[k], 'variance component' if vb > 0 else 'FALLBACK: SD of 13 team means', np.sqrt(vb), icc, tmeans.std(ddof=1)))
    if not np.isfinite(np.array([MFULL[k] for k in MEAS])).all(): stop('M_full not finite')

    FR = Frames(a=SM['A'], b=SM['B'], role=SM['AC'], group=SM['GR'], ball_a=SM['ba'], ball_b=SM['bb'], cell=SM['cell'])
    SBALL = np.stack([SM['ba'], SM['bb']], 1); DBALL = np.stack([DN['ba'], DN['bb']], 1)
    SKEY = np.stack([SM['mid'], SM['fidx']], 1)

    def candidates(eligible, radius):
        """per sample frame: indices (into donor arrays, sorted order) of eligible donors within radius, other match than the frame's own."""
        return donor_candidates(SBALL, smi, DBALL, dmi, radius, eligible)

    def draw_vis(idx, cands, eligible, held, tag, seed):
        """idx: sample frame indices; returns vis (len(idx),K,10), donor index (len(idx),K), fallback count"""
        allowed = ~np.isin(dmi, list(held)) if len(held) else np.ones(ND, bool)
        allowed &= eligible
        pk, nfb = pick_donors([cands[i] for i in idx], SBALL[idx], smi[idx], SKEY[idx], DBALL, dmi, k=K, seed=seed, tag=tag, allowed=allowed)
        vis = donor_views(SM['L'][idx][:, None] / 2 - SM['A'][idx], SM['B'][idx], DN['poly'], pk)
        return vis, pk, nfb

    def fit_kwargs():
        return dict(n_roles=len(ACR), role_group=ACR_GROUP, lams=LAMS)

    class Model:
        """Index-based wrapper of visible_shape.VisibleShapeModel: fit on sample frames `tr` with masks drawn from donors
        excluding the frame's own match and `held`."""
        def __init__(self, tr, held, tag, seed, cands, eligible, which):
            vis, _, _ = draw_vis(tr, cands, eligible, held, tag, seed)
            self.which = which
            self.m = VisibleShapeModel({k: METRICS[k] for k in which}, **fit_kwargs()).fit(
                FR.take(tr), vis, {k: MFULL[k][tr] for k in which}, smi[tr])
            self.TA, self.TB = self.m.table.a, self.m.table.b
            self.cellmean, self.lam, self.E = self.m.cellmean, self.m.lam, self.m.coef

        def predict(self, idx, vis):
            return self.m.predict(FR.take(idx), vis)

    return dict(ORIENT=ORIENT, ACR=ACR, GROUPS=GROUPS, SRC=SRC, mids=mids, R=R, SM=SM, DN=DN, N=N, ND=ND, MID_IX=MID_IX,
                smi=smi, dmi=dmi, ACR_GROUP=ACR_GROUP, MFULL=MFULL, SIG=SIG, FR=FR, K=K, SEED=SEED, LAMS=LAMS,
                candidates=candidates, draw_vis=draw_vis, Model=Model, fit_kwargs=fit_kwargs,
                meas=meas, full_measures=full_measures, match_json=match_json, dense=dense, cell_of=ball_cell)


# ------------------------------------------------------------------ MAIN RUN
def run_lomo(ctx, label, which, seed=SEED, radius=3.0, donor_ok=None, frame_ok=None, keep=False):
    """20 leave-one-match-out folds through the harness (visible_shape.evaluate), masks drawn per fold. ctx is load_context()'s
    result; module level so verify/ scripts can rerun the exact fit."""
    mids, SM, N, ND, MID_IX, smi, MFULL, FR = ctx['mids'], ctx['SM'], ctx['N'], ctx['ND'], ctx['MID_IX'], ctx['smi'], ctx['MFULL'], ctx['FR']
    candidates, draw_vis, fit_kwargs = ctx['candidates'], ctx['draw_vis'], ctx['fit_kwargs']
    t = time.time()
    eligible = np.ones(ND, bool) if donor_ok is None else donor_ok
    cands = candidates(eligible, radius)
    fo = np.ones(N, bool) if frame_ok is None else frame_ok
    res = {k: [] for k in ['row_match', 'row_frame', 'nh', 'err']}
    lams = []; nfb_tot = 0; extra = []
    fns = {k: METRICS[k] for k in which}
    for h in mids:
        te = np.flatnonzero((SM['mid'] == h) & fo); tr = np.flatnonzero((SM['mid'] != h) & fo)
        vis_tr, _, _ = draw_vis(tr, cands, eligible, {MID_IX[h]}, MID_IX[h], seed)
        vis, pk, nfb = draw_vis(te, cands, eligible, set(), MID_IX[h], seed)
        nfb_tot += nfb
        ev = evaluate(fns, FR.take(te), vis, truth={k: MFULL[k][te] for k in which}, train_frames=FR.take(tr), train_views=vis_tr,
                      train_truth={k: MFULL[k][tr] for k in which}, train_groups=smi[tr], **fit_kwargs())
        err = np.stack([np.stack([ev[k]['err'][m] for m in METH], 1) for k in which], 1)   # (rows, meas, meth)
        res['row_match'].append(np.repeat(smi[te], K)); res['row_frame'].append(np.repeat(te, K)); res['nh'].append(ev[which[0]]['n_hidden']); res['err'].append(err)
        lams.append((h, {k: ev[k]['lam'] for k in which}))
        if keep: extra.append((te, vis, pk, {k: ev[k]['pred'] for k in which}))
    out = {k: np.concatenate(v) for k, v in res.items()}
    out['lams'] = lams; out['nfb'] = nfb_tot; out['extra'] = extra; out['which'] = which
    log('[%s] done in %.0fs ; test rows %d ; fallback (<20 donors) frames %d' % (label, time.time() - t, len(out['nh']), nfb_tot))
    return out


def main():
    ORIENT = orient.mode_from_env()
    SUFFIX = '' if ORIENT == 'exclude' else '_orient-' + ORIENT     # the fix writes the main outputs; the others write beside them
    ensure_caches()   # before the report is opened: with no data this exits naming the command and leaves reports/ untouched
    os.makedirs(OUT, exist_ok=True)
    sys.stdout = Tee(os.path.join(OUT, 'visible_shape_output%s.txt' % SUFFIX))
    T0 = time.time()
    ctx = load_context(ORIENT)
    mids, R, SM, DN, N, ND, MID_IX = ctx['mids'], ctx['R'], ctx['SM'], ctx['DN'], ctx['N'], ctx['ND'], ctx['MID_IX']
    smi, MFULL, SIG, FR = ctx['smi'], ctx['MFULL'], ctx['SIG'], ctx['FR']
    candidates, draw_vis, Model, cell_of = ctx['candidates'], ctx['draw_vis'], ctx['Model'], ctx['cell_of']
    fit_kwargs = ctx['fit_kwargs']

    def run_lomo_(label, which, **kw):
        return run_lomo(ctx, label, which, **kw)

    # ------------------------------------------------------------------ bootstrap helpers
    rngb = np.random.default_rng(SEED)
    W = np.zeros((NB, len(mids)))
    _draw = rngb.integers(0, len(mids), size=(NB, len(mids)))
    for b in range(NB): W[b] = np.bincount(_draw[b], minlength=len(mids))

    def msums(rm, vals, sel):
        s = np.bincount(rm[sel], weights=vals[sel], minlength=len(mids)); n = np.bincount(rm[sel], minlength=len(mids)).astype(float); return s, n
    def rmse_stat(S, Nn):
        pt = np.sqrt(S.sum() / Nn.sum()) if Nn.sum() > 0 else np.nan
        with np.errstate(invalid='ignore', divide='ignore'): dr = np.sqrt((W @ S) / (W @ Nn))
        return pt, dr
    def ci(dr):
        d = dr[np.isfinite(dr)]; return np.percentile(d, 2.5), np.percentile(d, 97.5), d.std(ddof=1), len(dr) - len(d)
    def pval(dr):
        d = dr[np.isfinite(dr)]; p = 2 * min((d <= 0).mean(), (d >= 0).mean()); return min(1.0, max(p, 1.0 / NB))

    def per_match_sse(res, j, mth, sel=None):
        e = res['err'][:, j, mth]; sel = np.ones(len(e), bool) if sel is None else sel
        return msums(res['row_match'], e ** 2, sel)
    def per_match_bias(res, j, mth, sel=None):
        e = res['err'][:, j, mth]; sel = np.ones(len(e), bool) if sel is None else sel
        return msums(res['row_match'], e, sel)

    def contrast(res, j, m1, m2, sel=None):
        S1, N1 = per_match_sse(res, j, m1, sel); S2, N2 = per_match_sse(res, j, m2, sel)
        p1, d1 = rmse_stat(S1, N1); p2, d2 = rmse_stat(S2, N2)
        return p1 - p2, d1 - d2, (S1, S2, N1)
    def fmt_contrast(name, pt, dr, unit='m'):
        lo, hi, se, nn = ci(dr)
        return '%s: %+.4f %s  95%% CI [%+.4f, %+.4f]  SE %.4f  MDE(2.8xSE) %.4f  p %.4f%s' % (name, pt, unit, lo, hi, se, 2.8 * se, pval(dr), '' if nn == 0 else ' (%d draws undefined)' % nn)

    log('\n== MAIN LOMO RUN (20 folds, 4 measures) ==')
    main = run_lomo_('main', MEAS, keep=True)
    E_ = main['err']; nh = main['nh']; rm = main['row_match']; rf = main['row_frame']
    if not np.isfinite(E_).all(axis=(1, 2)).mean() > 0.99: stop('non-finite method outputs on > 1% of (frame, mask) pairs')
    log('non-finite (frame, mask) rows: %d of %d' % ((~np.isfinite(E_).all(axis=(1, 2))).sum(), len(E_)))
    # information: mask rows with too few visible players
    nv_all = 10 - nh
    log('share of test masks with fewer visible than the measure needs: ' + ', '.join('%s (<%d visible) %.4f' % (k, MIN_V[k], (nv_all < MIN_V[k]).mean()) for k in MEAS))
    log('hidden-count distribution of test masks (0..10): ' + ' '.join('%.3f' % (nh == c).mean() for c in range(11)))
    # V=F=truth when nothing hidden
    z = nh == 0
    for j, k in enumerate(MEAS):
        assert np.abs(E_[z, j, 0]).max() < 1e-9 and np.abs(E_[z, j, 1]).max() < 1e-9, 'V/F must equal truth with nothing hidden'
    log('SELF-TEST: V and F equal the full-view value on masks hiding nobody (all 4 measures): PASS')

    JL = {k: j for j, k in enumerate(MEAS)}; MI = {m: i for i, m in enumerate(METH)}
    log('\n== PRIMARY ==')
    pt, dr, _ = contrast(main, JL['LH'], MI['E'], MI['F'])
    lo, hi, se, _ = ci(dr)
    mS = per_match_sse(main, 0, 3); fS = per_match_sse(main, 0, 1)
    pm_E = np.sqrt(mS[0] / mS[1]); pm_F = np.sqrt(fS[0] / fS[1])
    log(fmt_contrast('PRIMARY Delta = RMSE(E) - RMSE(F), line height', pt, dr))
    log('  as share of sigma_LH (%.3f m): Delta/sigma = %+.4f ; CI [%+.4f, %+.4f]' % (SIG['LH'], pt / SIG['LH'], lo / SIG['LH'], hi / SIG['LH']))
    log('  matches where RMSE(E) < RMSE(F): %d of 20' % int((pm_E < pm_F).sum()))
    if hi < 0: log('  DETECTED (improvement)' + (' ; MATERIAL (CI upper %.4f < -0.25 sigma = %.4f)' % (hi, -0.25 * SIG['LH']) if hi < -0.25 * SIG['LH'] else ' ; not material (CI upper %.4f is not below -0.25 sigma = %.4f)' % (hi, -0.25 * SIG['LH'])))
    elif lo > 0: log('  DETECTED (worse)')
    else: log('  NOT DETECTED ; MDE = %.4f m' % (2.8 * se))
    PRIMARY = dict(pt=pt, lo=lo, hi=hi, se=se)

    log('\n== DESCRIPTIVE ERROR TABLE (pooled held-out, all test masks): measure | method | bias [CI] | RMSE [CI] | RMSE / sigma ==')
    for k in MEAS:
        j = JL[k]; unit = 'm2' if k == 'AREA' else 'm'
        for m in METH:
            S, Nn = per_match_sse(main, j, MI[m]); pr, dr_ = rmse_stat(S, Nn); a, b, _, _ = ci(dr_)
            Sb, _ = per_match_bias(main, j, MI[m])
            with np.errstate(invalid='ignore'): bd = (W @ Sb) / (W @ Nn)
            bp = Sb.sum() / Nn.sum(); ba_, bb_, _, _ = ci(bd)
            log('%-4s %s | bias %+.3f [%+.3f, %+.3f] %s | RMSE %.3f [%.3f, %.3f] %s | RMSE/sigma %.3f' % (k, m, bp, ba_, bb_, unit, pr, a, b, unit, pr / SIG[k]))
    log('\nDESCRIPTIVE BY HIDDEN COUNT (RMSE [CI]; n masks) -- per measure and method')
    BUCK = [(c, nh == c) for c in range(5)] + [('5+', nh >= 5)]
    for k in MEAS:
        j = JL[k]
        for lab, sel in BUCK:
            parts = []
            for m in METH:
                S, Nn = per_match_sse(main, j, MI[m], sel); pr, dr_ = rmse_stat(S, Nn); a, b, _, _ = ci(dr_)
                Sb, _ = per_match_bias(main, j, MI[m], sel)
                parts.append('%s %.3f [%.3f,%.3f] bias %+.3f' % (m, pr, a, b, Sb.sum() / max(Nn.sum(), 1)))
            log('%-4s hidden=%s n=%d | %s' % (k, lab, sel.sum(), ' | '.join(parts)))

    # ------------------------------------------------------------------ secondaries
    log('\n== SECONDARIES (BH, q = 0.05, across S1..S7) ==')
    sec = []
    def add_sec(name, j, m1, m2, sel=None, unit='m'):
        pt_, dr_, _ = contrast(main, j, m1, m2, sel); sec.append((name, pt_, dr_, pval(dr_), unit)); log(fmt_contrast(name, pt_, dr_, unit))
    add_sec('S1 LH RMSE(E) - RMSE(V)', 0, 3, 0)
    add_sec('S2 LH RMSE(E) - RMSE(B)', 0, 3, 2)
    add_sec('S3 W RMSE(E) - RMSE(V)', 1, 3, 0)
    add_sec('S4 DP RMSE(E) - RMSE(V)', 2, 3, 0)
    add_sec('S5 AREA RMSE(E) - RMSE(V)', 3, 3, 0, unit='m2')
    add_sec('S6 LH RMSE(E) - RMSE(F), >=3 hidden', 0, 3, 1, nh >= 3)
    add_sec('S7 LH RMSE(F) - RMSE(V)', 0, 1, 0)
    ps = np.array([s[3] for s in sec]); order = np.argsort(ps); mq = len(ps); thr = 0; 
    for rank, i in enumerate(order, 1):
        if ps[i] <= 0.05 * rank / mq: thr = rank
    log('BH step-up at q=0.05: largest rank with p <= 0.05*rank/7 is %d' % thr)
    for rank, i in enumerate(order, 1):
        log('  %-34s p %.4f  BH threshold %.4f  %s' % (sec[i][0], ps[i], 0.05 * rank / mq, 'REJECT (detected)' if rank <= thr else 'not rejected'))
    sec_pt = {s[0].split()[0]: s for s in sec}
    for s in sec:
        sc = SIG[{'S3': 'W', 'S4': 'DP', 'S5': 'AREA'}.get(s[0].split()[0], 'LH')]
        log('  %s: as share of its sigma (%.3f): %+.4f' % (s[0], sc, s[1] / sc))

    # ------------------------------------------------------------------ T1
    log('\n== T1 TRANSPORT CHECK: mean hidden defenders, masks on full-view targets minus observed over all thinned in-play defending frames ==')
    obs_h = []; obs_m = []; obs_d = []
    for m in mids:
        r = R[m]; s = thin(r) & np.isfinite(r['ba']) & np.isfinite(r['bb']) & (r['ba'] < 2 * r['L'] / 3)
        obs_h.append((r['S'][s] != 1).sum(1)); obs_m.append(np.full(s.sum(), MID_IX[m])); obs_d.append(np.where(r['ba'][s] < r['L'][s] / 3, 0, 1))
    obs_h = np.concatenate(obs_h); obs_m = np.concatenate(obs_m); obs_d = np.concatenate(obs_d)
    dep_rows = (SM['cell'][rf] // 3)
    T1 = {}
    for d, lab in [(0, 'own third'), (1, 'middle third')]:
        ss, ns = msums(rm, nh.astype(float), dep_rows == d); so, no = msums(obs_m, obs_h.astype(float), obs_d == d)
        pt_ = ss.sum() / ns.sum() - so.sum() / no.sum()
        with np.errstate(invalid='ignore'): dr_ = (W @ ss) / (W @ ns) - (W @ so) / (W @ no)
        a, b, _, _ = ci(dr_); flag = 'LOWER BOUND (simulated more than 0.5 below observed)' if pt_ < -0.5 else ('UPPER BOUND (more than 0.5 above)' if pt_ > 0.5 else 'within 0.5: no flag')
        T1[lab] = pt_
        log('%s: simulated %.3f ; observed %.3f ; diff %+.3f [%+.3f, %+.3f] -> %s' % (lab, ss.sum() / ns.sum(), so.sum() / no.sum(), pt_, a, b, flag))

    # ------------------------------------------------------------------ D2
    log('\n== D2 HETEROGENEITY (primary = E-F, S1 = E-V, S7 = F-V; LH) ==')
    for nm, m1, m2 in [('PRIMARY E-F', 3, 1), ('S1 E-V', 3, 0), ('S7 F-V', 1, 0)]:
        for lab, sel in [('own third', dep_rows == 0), ('middle third', dep_rows == 1)] + [('hidden=%s' % c, s) for c, s in BUCK]:
            pt_, dr_, _ = contrast(main, 0, m1, m2, sel); a, b, _, nn = ci(dr_)
            log('%-12s %-14s n=%-6d %+.4f [%+.4f, %+.4f]' % (nm, lab, sel.sum(), pt_, a, b))
        S1_, S2_, N1_ = contrast(main, 0, m1, m2)[2]
        pm = np.sqrt(S1_ / N1_) - np.sqrt(S2_ / N1_)
        log('%-12s per-match deltas (match id: delta): %s' % (nm, ' '.join('%d:%+.3f' % (mids[i], pm[i]) for i in range(20))))
        log('%-12s matches with delta < 0: %d of 20' % (nm, int((pm < 0).sum())))
        loo = [np.sqrt(np.delete(S1_, i).sum() / np.delete(N1_, i).sum()) - np.sqrt(np.delete(S2_, i).sum() / np.delete(N1_, i).sum()) for i in range(20)]
        log('%-12s drop-one-match range: %+.4f to %+.4f' % (nm, min(loo), max(loo)))

    # ------------------------------------------------------------------ D6
    log('\n== D6 chosen lambda per fold (held-out match: LH W DP AREA) ==')
    for h, l in main['lams']: log('%d: %s' % (h, ' '.join('%g' % l[k] for k in MEAS)))
    for k in MEAS: log('lambda counts %s: %s' % (k, {g: sum(1 for _, l in main['lams'] if l[k] == g) for g in LAMS}))

    # ------------------------------------------------------------------ D3 / D4
    def d3_report(name, res):
        pt_, dr_, _ = contrast(res, 0, 3, 1)
        log(fmt_contrast(name + ' primary Delta = RMSE(E) - RMSE(F)', pt_, dr_) + ' ; S1-type E-V %+.4f' % contrast(res, 0, 3, 0)[0])
        return pt_, ci(dr_)
    log('\n== D3 MASK SENSITIVITY (LH only) ==')
    r_a = run_lomo_('D3a seed 20261010', ['LH'], seed=20261010); d3_report('D3a seed 20261010', r_a)
    r_b = run_lomo_('D3b radius 5 m', ['LH'], radius=5.0); d3_report('D3b radius 5 m', r_b)
    r_c = run_lomo_('D3c donors not full-view', ['LH'], donor_ok=~DN['fv']); d3_report('D3c donors not full-view', r_c)
    log('  D3 hidden-count mean: main %.3f ; seed2 %.3f ; 5 m %.3f ; not-full-view donors %.3f' % (nh.mean(), r_a['nh'].mean(), r_b['nh'].mean(), r_c['nh'].mean()))
    log('\n== D4 POSSESSION DEFINITION: sample restricted to frames where tracking possession.group agrees (LH only) ==')
    r_d = run_lomo_('D4', ['LH'], frame_ok=SM['pgagree']); log('D4 frames kept: %d of %d' % (SM['pgagree'].sum(), N)); d3_report('D4 agree-only', r_d)

    # ------------------------------------------------------------------ D5
    log('\n== D5 LEAVE-ONE-TEAM-OUT (LH only) ==')
    t5 = time.time(); teams = sorted(set(SM['team'])); cands3 = candidates(np.ones(ND, bool), 3.0); elig_all = np.ones(ND, bool)
    tm_sse = {m: np.zeros(len(teams)) for m in METH}; tm_n = np.zeros(len(teams))
    for ti, t in enumerate(teams):
        held = sorted(set(smi[SM['team'] == t])); te = np.flatnonzero(SM['team'] == t); tr = np.flatnonzero(~np.isin(smi, held))
        mod = Model(tr, set(held), int(t), SEED, cands3, elig_all, ['LH'])
        vis, _, _ = draw_vis(te, cands3, elig_all, set(held), int(t), SEED)
        pred, _ = mod.predict(te, vis); y = np.repeat(MFULL['LH'][te], K)
        for m in METH: tm_sse[m][ti] = ((pred['LH'][m] - y) ** 2).sum()
        tm_n[ti] = len(y)
    rng5 = np.random.default_rng(SEED); d5 = rng5.integers(0, len(teams), size=(NB, len(teams))); W5 = np.stack([np.bincount(d5[b], minlength=len(teams)) for b in range(NB)]).astype(float)
    def rm5(m): return np.sqrt(tm_sse[m].sum() / tm_n.sum()), np.sqrt((W5 @ tm_sse[m]) / (W5 @ tm_n))
    for m in METH: log('D5 RMSE %s: %.4f m' % (m, rm5(m)[0]))
    for nm, a, b in [('E-F', 'E', 'F'), ('E-V', 'E', 'V'), ('F-V', 'F', 'V')]:
        p5 = rm5(a)[0] - rm5(b)[0]; d_ = rm5(a)[1] - rm5(b)[1]
        log('D5 %s: %+.4f m  95%% CI (team bootstrap) [%+.4f, %+.4f]' % (nm, p5, np.percentile(d_, 2.5), np.percentile(d_, 97.5)))
    log('D5 done in %.0fs' % (time.time() - t5))

    # ------------------------------------------------------------------ D1
    log('\n== D1 VENDOR AGREEMENT (RMSD of LH vs the vendor-listed positions, real non-full-view frames, primary region) ==')
    t1 = time.time()
    tr_all = np.arange(N); cands_all = candidates(np.ones(ND, bool), 3.0)
    mod1 = Model(tr_all, set(), 0, SEED, cands_all, np.ones(ND, bool), ['LH'])
    obs = dict(A=[], B=[], S=[], AC=[], GR=[], ba=[], bb=[], L=[], mi=[])
    for m in mids:
        r = R[m]; s = thin(r) & np.isfinite(r['ba']) & np.isfinite(r['bb']) & (r['ba'] < 2 * r['L'] / 3) & ~fullview(r) & (r['S'] >= 0).all(1)
        for k in obs:
            if k == 'mi': obs[k].append(np.full(s.sum(), MID_IX[m]))
            else: obs[k].append(r[k][s])
    obs = {k: np.concatenate(v) for k, v in obs.items()}
    nO = len(obs['mi']); vis1 = (obs['S'] == 1)
    vendor = np.sort(obs['A'], axis=1)[:, :4].mean(1)
    cl1 = cell_of(obs['ba'], obs['bb'], obs['L']); nv1 = vis1.sum(1)
    pr1, _ = mod1.m.predict(Frames(a=obs['A'], b=obs['B'], role=obs['AC'], group=obs['GR'], ball_a=obs['ba'], ball_b=obs['bb'], cell=cl1), vis1[:, None, :])
    Vm, Fm, Em = pr1['LH']['V'], pr1['LH']['F'], pr1['LH']['E']
    log('real non-full-view thinned primary-region frames: %d ; mean hidden (is_detected != 1) %.2f ; lambda used %g' % (nO, 10 - nv1.mean(), mod1.lam['LH']))
    for nm, v in [('V', Vm), ('F', Fm), ('E', Em)]:
        ssum = np.bincount(obs['mi'], weights=(v - vendor) ** 2, minlength=20); nn_ = np.bincount(obs['mi'], minlength=20).astype(float)
        pr, dr_ = rmse_stat(ssum, nn_); a, b, _, _ = ci(dr_)
        log('D1 RMSD(%s, vendor) = %.3f m [%.3f, %.3f] ; mean (%s - vendor) = %+.3f m' % (nm, pr, a, b, nm, (v - vendor).mean()))
    log('D1 done in %.0fs' % (time.time() - t1))

    # ------------------------------------------------------------------ figures
    if ORIENT != 'exclude':
        log('\nfigures not written (orientation %s is not the main run)' % ORIENT); log('\nTOTAL RUNTIME %.0fs' % (time.time() - T0)); return
    log('\n== FIGURES ==')
    fig, ax = plt.subplots(figsize=(6.4, 4.0), dpi=150)
    cols = {'V': '#888888', 'F': '#d95f02', 'B': '#7570b3', 'E': '#1b9e77'}
    labs = ['0', '1', '2', '3', '4', '5+']
    for m in METH:
        ys = []; lo_ = []; hi_ = []
        for lab, sel in BUCK:
            S, Nn = per_match_sse(main, 0, MI[m], sel); pr, dr_ = rmse_stat(S, Nn); a, b, _, _ = ci(dr_); ys.append(pr); lo_.append(a); hi_.append(b)
        ax.errorbar(np.arange(6) + {'V': -.15, 'F': -.05, 'B': .05, 'E': .15}[m], ys, yerr=[np.array(ys) - np.array(lo_), np.array(hi_) - np.array(ys)], marker='o', ms=4, capsize=2, color=cols[m], label={'V': 'visible only', 'F': 'role/zone fill-in', 'B': 'ball only', 'E': 'estimator'}[m], lw=1.2)
    ax.axhline(SIG['LH'], color='k', ls='--', lw=0.8); ax.text(5.4, SIG['LH'] + 0.1, 'between-team SD', ha='right', fontsize=7)
    ax.set_xticks(range(6)); ax.set_xticklabels(labs); ax.set_xlabel('defenders hidden by the mask'); ax.set_ylabel('held-out RMSE of line height (m)')
    ax.legend(fontsize=7, frameon=False); ax.spines[['top', 'right']].set_visible(False); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'visible_shape_fig1.png')); plt.close(fig)
    log('wrote reports/visible_shape_fig1.png')
    # fig 2: first test frame (match id, frame order) in the middle third, |ball b| <= 11.3, exactly 3 hidden under mask 0
    found = None
    for (te, vis, pk, pred) in main['extra']:
        for n, i in enumerate(te):
            if SM['cell'][i] // 3 == 1 and abs(SM['bb'][i]) <= 11.3 and (~vis[n, 0]).sum() == 3: found = (i, n, vis, pk, pred); break
        if found: break
    if found is None: log('Figure 2: no frame matches the pre-registered rule'); 
    else:
        i, n, vis, pk, pred = found; v = vis[n, 0]; L = SM['L'][i]
        fig, ax = plt.subplots(figsize=(6.4, 4.0), dpi=150)
        poly = DN['poly'][pk[n, 0]]; pa = L / 2 - poly[0::2]; pb = poly[1::2]
        ax.fill(pa, pb, color='#cfe8f3', alpha=0.6, zorder=0, label='camera view (donor)')
        ax.scatter(SM['A'][i][~v], SM['B'][i][~v], facecolors='none', edgecolors='k', s=40, label='hidden defender', zorder=3)
        ax.scatter(SM['A'][i][v], SM['B'][i][v], color='k', s=40, label='visible defender', zorder=3)
        ax.scatter([SM['ba'][i]], [SM['bb'][i]], color='gold', edgecolors='k', s=60, marker='o', zorder=4, label='ball')
        k0 = n * K
        ax.axvline(MFULL['LH'][i], color='#1b9e77', lw=2, label='true line height %.1f m' % MFULL['LH'][i])
        ax.axvline(pred['LH']['V'][k0], color='#888888', lw=1.5, ls='--', label='visible only %.1f m' % pred['LH']['V'][k0])
        ax.axvline(pred['LH']['E'][k0], color='#d95f02', lw=1.5, ls=':', label='estimator %.1f m' % pred['LH']['E'][k0])
        ax.set_xlim(0, L * 0.85); ax.set_ylim(-34, 34); ax.set_xlabel('distance from own goal line a (m)'); ax.set_ylabel('lateral b (m)')
        ax.legend(fontsize=6, frameon=False, loc='upper right'); ax.spines[['top', 'right']].set_visible(False)
        ax.set_title('match %d frame %d (held-out)' % (SM['mid'][i], SM['fidx'][i]), fontsize=8); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'visible_shape_fig2.png')); plt.close(fig)
        log('wrote reports/visible_shape_fig2.png (match %d frame %d)' % (SM['mid'][i], SM['fidx'][i]))
    log('\nTOTAL RUNTIME %.0fs' % (time.time() - T0))

if __name__ == '__main__':
    main()
