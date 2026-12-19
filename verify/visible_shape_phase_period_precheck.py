#!/usr/bin/env python3
"""VISIBLE_SHAPE orientation pre-check (2026-11-18, before any fix; DESCRIPTIVE ONLY, no shape error is computed).

A post-results review (game-lab/soccer-scouting/handoff/f4.md.review.md, Findings item 2) found phases_of_play rows labelled
period 1 that run into period-2 tracking frames.  The study orients each frame by its phase's attacking_side, so frames after
the teams switch ends are mirrored.  This script lists, for every frame set the study uses, the frames where
  P  the phase row's period differs from the tracking frame's period, or
  G  the phase's attacking_side disagrees with the side given by the goalkeepers in that frame
     (defending goalkeeper's listed x has the sign of the defending team's own goal, g; if that goalkeeper is not listed,
     the attacking goalkeeper's x has sign -g; undefined if neither goalkeeper is listed).
Frame sets (definitions as in scripts/visible_shape.py and verify/visible_shape_blind_skeptic.py):
  inplay     all in-play defending frames (sample chain step 1)
  fullview   full-view frames, unthinned (step 3)
  truth      thinned full-view frames with ball a < 2L/3: the primary sample, also the 13-team / team-match / placebo tables
  donors     thinned in-play defending frames with ball xy and a complete camera polygon (the camera views)
  observed   thinned in-play defending frames, ball xy, a < 2L/3 (T1 observed hidden mean, R14)
  realmix    observed with exactly 10 outfield defenders (the blind skeptic's real-mix weights)
  d1         observed, not full view, all 10 listed (D1 vendor agreement)
Thirds are by the ball's a as the study oriented it (own < L/3 <= middle < 2L/3 <= opponent).
Run: .venv/bin/python -I verify/visible_shape_phase_period_precheck.py > verify/visible_shape_phase_period_precheck_raw.txt
"""
import os, sys, csv, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'fresh_eyes', 'probes'))
import numpy as np
from common import match_ids, dense, SRC, ensure_caches
ensure_caches()
from p25_defframes import build, fullview, thin


def phase_periods(mid):
    with open(f'{SRC}/matches/{mid}/{mid}_phases_of_play.csv') as f:
        return np.array([int(r['period']) for r in csv.DictReader(f)])


def gk_side(mid, r):
    """per defending frame of r: +1/-1 from the goalkeepers' listed x, 0 if neither goalkeeper is listed."""
    d = dense(mid)
    row = np.searchsorted(d['frames'], r['fidx']); assert (d['frames'][row] == r['fidx']).all()
    out = np.zeros(len(row), int)
    for defside in (1, 2):
        s = r['side'] == defside
        if not s.any(): continue
        rr = row[s]
        def gx(team):
            cols = np.flatnonzero((d['side'] == team) & (d['role'] == 'Other'))
            X = d['X'][rr][:, cols]; listed = (d['D'][rr][:, cols] >= 0) & d['on'][rr][:, cols] & np.isfinite(X)
            with np.errstate(invalid='ignore'):
                return np.where(listed.any(1), np.nanmedian(np.where(listed, X, np.nan), axis=1) if cols.size else np.nan, np.nan)
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            xd = gx(defside); xa = gx(3 - defside)
        g = np.where(np.isfinite(xd), np.sign(xd), np.where(np.isfinite(xa), -np.sign(xa), 0))
        out[s] = g.astype(int)
    return out


SETS = ['inplay', 'fullview', 'truth', 'donors', 'observed', 'realmix', 'd1']
cnt = {s: collections.Counter() for s in SETS}             # (kind) totals
by_match = {s: collections.defaultdict(collections.Counter) for s in SETS}
by_third = {s: collections.defaultdict(collections.Counter) for s in SETS}
listing = []
spans = []
print(__doc__.split('\n')[0])
for mid in match_ids():
    r, _ = build(mid)
    pp = phase_periods(mid)[r['phase']]
    P = pp != r['period']
    gg = gk_side(mid, r)
    G = (gg != 0) & (gg != r['g'])
    nogk = gg == 0
    L = r['L']; ba = r['ba']; okb = np.isfinite(ba) & np.isfinite(r['bb'])
    third = np.where(~okb, 3, np.where(ba < L / 3, 0, np.where(ba < 2 * L / 3, 1, 2)))
    th = thin(r); fv = fullview(r); prim = okb & (ba < 2 * L / 3)
    sel = dict(inplay=np.ones(len(P), bool), fullview=fv, truth=fv & th & prim,
               donors=th & okb & np.isfinite(r['poly']).all(1), observed=th & prim,
               realmix=th & prim & (r['nout'] == 10), d1=th & prim & ~fv & (r['S'] >= 0).all(1))
    for s, m in sel.items():
        for k, v in [('frames', m), ('P', m & P), ('G', m & G), ('P&G', m & P & G), ('P|G', m & (P | G)), ('G not P', m & G & ~P),
                     ('P not G', m & P & ~G), ('no GK listed', m & nogk)]:
            n = int(v.sum()); cnt[s][k] += n
            if k in ('P', 'G', 'P|G') and n: by_match[s][mid][k] += n
            if k in ('frames', 'P', 'G', 'P|G'):
                for t in range(4):
                    by_third[s][('own', 'middle', 'opponent', 'no ball')[t]][k] += int((v & (third == t)).sum())
    # contiguous spans of period-mismatch frames (unthinned), per match
    if P.any():
        f = np.sort(np.unique(r['fidx'][P]))
        br = np.flatnonzero(np.diff(f) > 1)
        for a, b in zip(np.r_[0, br + 1], np.r_[br, len(f) - 1]):
            m = (r['fidx'] >= f[a]) & (r['fidx'] <= f[b]) & P
            spans.append((mid, int(f[a]), int(f[b]), sorted(set(pp[m].tolist())), sorted(set(r['period'][m].tolist())),
                          int(m.sum()), int((m & G).sum()), int((m & (gg == 0)).sum())))
    t = sel['truth']
    for i in np.flatnonzero(t & (P | G)):
        listing.append((mid, int(r['fidx'][i]), int(r['team'][i]), int(pp[i]), int(r['period'][i]), int(r['g'][i]), int(gg[i]),
                        ('own', 'middle', 'opponent')[third[i]], float(ba[i]), float(np.sort(r['A'][i])[:4].mean())))

print('\n## Totals by frame set (P = phase period differs from tracking period; G = phase attacking_side disagrees with the goalkeepers)')
print('%-9s %8s %6s %6s %6s %6s %8s %8s %13s' % ('set', 'frames', 'P', 'G', 'P&G', 'P|G', 'G not P', 'P not G', 'no GK listed'))
for s in SETS:
    c = cnt[s]
    print('%-9s %8d %6d %6d %6d %6d %8d %8d %13d' % (s, c['frames'], c['P'], c['G'], c['P&G'], c['P|G'], c['G not P'], c['P not G'], c['no GK listed']))
print('\n## By third (ball a as oriented by the phase; frames / P / G / P|G)')
for s in SETS:
    print(s + ': ' + ' ; '.join('%s %d / %d / %d / %d' % (t, by_third[s][t]['frames'], by_third[s][t]['P'], by_third[s][t]['G'], by_third[s][t]['P|G'])
                                for t in ('own', 'middle', 'opponent', 'no ball')))
print('\n## By match (P / G / P|G), matches with any')
for s in SETS:
    print(s + ': ' + (' ; '.join('%d %d/%d/%d' % (m, c['P'], c['G'], c['P|G']) for m, c in sorted(by_match[s].items())) or 'none'))
print('\n## Period-mismatch spans (unthinned in-play defending frames): match, first-last frame, phase period(s), tracking period(s), frames, of which G, of which no GK listed')
for sp in spans: print('%d %d-%d phase %s tracking %s n %d G %d noGK %d' % sp)
print('\n## Truth-sample frames with P or G: match, frame, defending team, phase period, tracking period, phase g, goalkeeper g, third (as oriented), ball a, line height (as oriented)')
for row in listing: print('%d %d team %d phase-period %d tracking-period %d g %+d gk %+d %s ball_a %.1f LH %.2f' % row)
