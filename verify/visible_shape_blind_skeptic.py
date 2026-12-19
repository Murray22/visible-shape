#!/usr/bin/env python3
"""Skeptic checks on VISIBLE_SHAPE (POST HOC: written and run after the numbers were committed and compared). LH only.
Uses the spec-literal LOMO run of visible_shape_blind.py (cached results and masks)."""
import sys, os, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import visible_shape_blind as v

P = v.P
out = v.load_all(); T = v.build_tables(out)
prim = [r for r in T.recs if r['ok10'] and r['full'] and r['ba'] < 2 * r['L'] / 3]
F = v.make_frameset(T, prim)
nacr = len(T.acr_names)
v.acr_grp_global = np.zeros(nacr, dtype=int)
for r in T.recs:
    if r['ok10']:
        for a, g in zip(r['acr'], r['grp']):
            v.acr_grp_global[T.acr_code[a]] = T.grp_code[g]
mi_f = np.array([T.mix[m] for m in F.match])
Wd = np.random.default_rng(v.SEED).integers(0, 20, size=(v.NB, 20))
sig = v.anova_sigma(F, 'LH')[0]
res = dict(np.load(f'{v.CACHE}/lomo_res.npz'))
store = pickle.load(open(f'{v.CACHE}/lomo_store.pkl', 'rb'))['store']
fi = res['fi']; pm = mi_f[fi]; nv = res['nv']; nh = 10 - nv
err = {a: res[f'{a}_LH'] - res[f'T_LH'] for a in 'VFBE'}
BINW = float(os.environ.get('PLACEBO_BIN', '0'))
ONLY_PLACEBO = os.environ.get('ONLY_PLACEBO') == '1'
P('# SKEPTIC CHECKS (POST HOC), LH only; sigma_LH %.4f' % sig)

# ---------------------------------------------------------------- 1 placebo
P('## 1 Placebo for E: shuffle visible players\' positions across test pairs within the same (ball cell, hidden count)' + (f' and ball-a bin of {BINW} m' if BINW > 0 else ''))
rng = np.random.default_rng(777)
pl = []
chk = 0.0
for h, (te, vte, tr, vtr) in store.items():
    M = v.fit_model(F, tr, vtr, nacr, ['LH'])
    base = v.predict(M, F, te, vte, ['LH'])
    n = len(base['fi'])
    vis = vte.reshape(n, 10)
    fiw = base['fi']
    A = F.A[fiw].copy(); B = F.B[fiw].copy()
    nhh = 10 - vis.sum(1); cell = F.cell[fiw]
    A2 = A.copy(); B2 = B.copy()
    key = cell * 11 + nhh
    if BINW > 0:
        key = key * 1000 + np.floor(F.ba[fiw] / BINW).astype(int) + 100
    for kk in np.unique(key):
        rows = np.flatnonzero(key == kk)
        if len(rows) < 2 or nhh[rows[0]] == 10:
            continue
        perm = rng.permutation(rows)
        # visible positions of row perm[j] (in its own visible order) go to the visible slots of rows[j]
        for r_dst, r_src in zip(rows, perm):
            A2[r_dst, vis[r_dst]] = A[r_src, vis[r_src]]
            B2[r_dst, vis[r_dst]] = B[r_src, vis[r_src]]
    G = v.FS()
    G.A, G.B = A2, B2
    for nm_ in ['acr', 'grp', 'cell']:
        setattr(G, nm_, getattr(F, nm_)[fiw])
    G.ba, G.bb = F.ba[fiw], F.bb[fiw]
    blk = v.pair_block(G, np.arange(n), vis, M.tab, M.cellmean, ['LH'])
    Ep = blk['F']['LH'] + v.ridge_pred(M.E['LH'], v.efeat(blk, 'LH'))
    pl.append(dict(fi=fiw, Vp=blk['V']['LH'], Fp=blk['F']['LH'], Ep=Ep, E=base['E_LH'], F=base['F_LH'], T=base['T_LH']))
    chk = max(chk, np.abs(base['E_LH'] - res['E_LH'][res['fold'] == h]).max())
pp = {k: np.concatenate([p[k] for p in pl]) for k in pl[0]}
assert np.array_equal(pp['fi'], fi) and chk < 1e-9, chk
P(f'consistency: refit predictions equal the stored run (max abs diff {chk:.2e})')
eEp = pp['Ep'] - pp['T']; eFp = pp['Fp'] - pp['T']; eVp = pp['Vp'] - pp['T']
P('RMSE LH  real: V %.3f F %.3f B %.3f E %.3f | placebo: V %.3f F %.3f E %.3f' % (
    *[np.sqrt(np.mean(err[a] ** 2)) for a in 'VFBE'], *[np.sqrt(np.mean(e ** 2)) for e in (eVp, eFp, eEp)]))
P('E_placebo minus F_real (RMSE, does the E gain over the real fill-in survive scrambled visible positions): ' + v.fmt(v.boot_diff(pm, eEp, err['F'], Wd)))
P('E_placebo minus E_real: ' + v.fmt(v.boot_diff(pm, eEp, err['E'], Wd)))
P('E_placebo minus B: ' + v.fmt(v.boot_diff(pm, eEp, err['B'], Wd)))
P('share of E\'s gain over F that remains under the placebo: %.3f (gain real %.3f m, gain placebo %.3f m)' % (
    (np.sqrt(np.mean(err['F'] ** 2)) - np.sqrt(np.mean(eEp ** 2))) / (np.sqrt(np.mean(err['F'] ** 2)) - np.sqrt(np.mean(err['E'] ** 2))),
    np.sqrt(np.mean(err['F'] ** 2)) - np.sqrt(np.mean(err['E'] ** 2)), np.sqrt(np.mean(err['F'] ** 2)) - np.sqrt(np.mean(eEp ** 2))))
for t, nm_ in [(0, 'own third'), (1, 'middle third')]:
    sel = F.third[fi] == t
    P(f'  {nm_}: RMSE F {np.sqrt(np.mean(err["F"][sel] ** 2)):.3f}, E real {np.sqrt(np.mean(err["E"][sel] ** 2)):.3f}, E placebo {np.sqrt(np.mean(eEp[sel] ** 2)):.3f}')
for k_ in (0, 1, 2, 3, 4):
    sel = nh == k_
    P(f'  hidden {k_}: RMSE F {np.sqrt(np.mean(err["F"][sel] ** 2)):.3f}, E real {np.sqrt(np.mean(err["E"][sel] ** 2)):.3f}, E placebo {np.sqrt(np.mean(eEp[sel] ** 2)):.3f}')
sel = nh >= 5
P(f'  hidden 5+: RMSE F {np.sqrt(np.mean(err["F"][sel] ** 2)):.3f}, E real {np.sqrt(np.mean(err["E"][sel] ** 2)):.3f}, E placebo {np.sqrt(np.mean(eEp[sel] ** 2)):.3f}')

if ONLY_PLACEBO:
    sys.exit(0)
# ---------------------------------------------------------------- 2 team-level
P('## 2 Team-level usefulness: per team-match mean LH over masked test frames vs the true full-view mean (40 team-matches)')
tm_key = F.team[fi].astype(np.int64) * 10**8 + F.match[fi].astype(np.int64)
keys = np.unique(tm_key)
tru = np.array([res['T_LH'][tm_key == k].mean() for k in keys])
for a in 'VFBE':
    est = np.array([res[f'{a}_LH'][tm_key == k].mean() for k in keys])
    e = est - tru
    c = np.corrcoef(est, tru)[0, 1]
    P(f'  {a}: team-match RMSE {np.sqrt(np.mean(e ** 2)):.3f} m, bias {e.mean():+.3f}, RMSE after removing bias {e.std():.3f}, correlation with truth {c:.3f}, SD of estimates {est.std(ddof=1):.3f}')
P(f'  truth: SD across team-matches {tru.std(ddof=1):.3f} m; between-team SD sigma_LH {sig:.3f} m (variance component)')
# team-level (13 teams)
teams = sorted(set(F.team.tolist()))
tt = np.array([res['T_LH'][F.team[fi] == t].mean() for t in teams])
for a in 'VFE':
    est = np.array([res[f'{a}_LH'][F.team[fi] == t].mean() for t in teams])
    P(f'  13 team means, {a}: RMSE {np.sqrt(np.mean((est - tt) ** 2)):.3f}, correlation {np.corrcoef(est, tt)[0, 1]:.3f} (truth SD across teams {tt.std(ddof=1):.3f})')

# ---------------------------------------------------------------- 3 realistic hidden mix
P('## 3 Realistic hidden-count mix: reweight pairs to the observed hidden-count distribution on real thinned in-play defending frames (ball xy, a<2L/3), by depth third')
obs = [r for r in T.recs if r['ok10'] and np.isfinite(r['ba']) and r['ba'] < 2 * r['L'] / 3.0]
o_h = np.array([(r['det'] != 1).sum() for r in obs]); o_t = np.array([int(r['ba'] >= r['L'] / 3.0) for r in obs])
third = F.third[fi]
w_joint = np.zeros(len(fi)); w_within = np.zeros(len(fi))
for t in (0, 1):
    for k_ in range(11):
        sim = (third == t) & (nh == k_)
        po_joint = np.mean((o_t == t) & (o_h == k_)); ps_joint = sim.mean()
        po_w = np.mean(o_h[o_t == t] == k_); ps_w = sim.sum() / (third == t).sum()
        if sim.any():
            w_joint[sim] = po_joint / ps_joint
            w_within[sim] = po_w / ps_w
        elif po_joint > 0:
            P(f'  note: observed mass {po_joint:.4f} for (third {t}, hidden {k_}) has no simulated support')
P('  observed share of hidden>=1: %.3f; simulated %.3f; reweighted simulated %.3f' % (np.mean(o_h >= 1), np.mean(nh >= 1), np.sum(w_joint * (nh >= 1)) / w_joint.sum()))
P('  observed mean hidden %.3f; simulated %.3f; reweighted %.3f' % (o_h.mean(), nh.mean(), np.sum(w_joint * nh) / w_joint.sum()))

def wboot(w, ea, eb, sel=None):
    if sel is None:
        sel = np.ones(len(w), bool)
    ww = w[sel]; m_ = pm[sel]
    sa = np.bincount(m_, weights=ww * ea[sel] ** 2, minlength=20); sb = np.bincount(m_, weights=ww * eb[sel] ** 2, minlength=20)
    sw = np.bincount(m_, weights=ww, minlength=20)
    f = lambda S, N: np.sqrt(S / N)
    with np.errstate(all='ignore'):
        pt = f(sa.sum(), sw.sum()) - f(sb.sum(), sw.sum())
        d = f(sa[Wd].sum(1), sw[Wd].sum(1)) - f(sb[Wd].sum(1), sw[Wd].sum(1))
    d = d[np.isfinite(d)]
    return dict(pt=pt, lo=np.percentile(d, 2.5), hi=np.percentile(d, 97.5), se=d.std(ddof=1), mde=2.8 * d.std(ddof=1), p=min(1, max(2 * min((d <= 0).mean(), (d >= 0).mean()), 1 / len(Wd))))

def wr(w, e, sel=None):
    if sel is None:
        sel = np.ones(len(w), bool)
    return np.sqrt(np.sum(w[sel] * e[sel] ** 2) / np.sum(w[sel]))
for lab, w, sel in [('joint (third, hidden) reweighting, pooled', w_joint, None), ('within-third reweighting, own third', w_within, third == 0),
                    ('within-third reweighting, middle third', w_within, third == 1)]:
    P(f'  {lab}: RMSE V {wr(w, err["V"], sel):.3f} F {wr(w, err["F"], sel):.3f} B {wr(w, err["B"], sel):.3f} E {wr(w, err["E"], sel):.3f}; E-F {v.fmt(wboot(w, err["E"], err["F"], sel))}; E-V {v.fmt(wboot(w, err["E"], err["V"], sel))}')
P('  unweighted for reference: RMSE V %.3f F %.3f E %.3f' % tuple(np.sqrt(np.mean(err[a] ** 2)) for a in 'VFE'))

# ---------------------------------------------------------------- 4 hidden vs none hidden
P('## 4 E against F by whether any defender is hidden (post-mask)')
for lab, sel in [('>=1 hidden', nh >= 1), ('none hidden', nh == 0)]:
    P(f'  {lab} (n {sel.sum()}): RMSE F {np.sqrt(np.mean(err["F"][sel] ** 2)):.3f}, E {np.sqrt(np.mean(err["E"][sel] ** 2)):.3f}; E-F {v.fmt(v.boot_diff(pm, err["E"], err["F"], Wd, sel=sel))}')

# ---------------------------------------------------------------- 5 drop-one-team
P('## 5 Drop-one-team range of the primary Delta (E-F, pooled RMSE, point estimates)')
tvals = []
for t in teams:
    keep = F.team[fi] != t
    d = np.sqrt(np.mean(err['E'][keep] ** 2)) - np.sqrt(np.mean(err['F'][keep] ** 2))
    tvals.append(d)
P(f'  range [{min(tvals):+.4f}, {max(tvals):+.4f}] (full {np.sqrt(np.mean(err["E"] ** 2)) - np.sqrt(np.mean(err["F"] ** 2)):+.4f}); ' + ', '.join(f'{t}:{d:+.3f}' for t, d in zip(teams, tvals)))
