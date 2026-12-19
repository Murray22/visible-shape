"""Loaders for SkillCorner's open A-League tracking (the data this entry uses).  Everything here reads files only when
called; nothing runs at import.

Paths: raw data under <repo>/data/raw (scripts/acquire_data.py), derived per-match caches under <repo>/data/cache.
Environment overrides, read at call time: FOOTBALL_RAW = raw data dir, FOOTBALL_CACHE_DIR = base dir for caches.

Definitions (copied from fresh_eyes/probes/p25_defframes.py, where the pre-registered run took them from):
  in play      : frame in [frame_start, frame_end) of a phases_of_play row (half-open), period > 0.
  defending    : the team that is NOT phases.team_in_possession_id for that phase.
  canonical    : own goal at x = g*L/2 with g = +1 if the possessing team attacks left_to_right else -1;
                 x' = g*x, y' = g*y;  a = L/2 - x' (metres from own goal line), b = y'.
  outfield def : defending-team players on pitch (match.json playing_time) with position_group != 'Other'.
  full view    : 10 outfield defenders on pitch, all is_detected == 1, ball x, y present.
"""
import collections
import csv
import glob
import json
import os

import numpy as np

_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # src/visible_shape/ -> repo root
GROUPS = ['Central Defender', 'Full Back', 'Midfield', 'Wide Attacker', 'Center Forward']
GRP_IX = {g: i for i, g in enumerate(GROUPS)}
NS = 10   # outfield slots


def raw_dir():
    return os.environ.get('FOOTBALL_RAW') or os.path.join(_REPO, 'data', 'raw')


def tracking_dir():
    return f'{raw_dir()}/tracking'


def source_dir():
    """SkillCorner opendata `data/` folder (matches/<id>/...)."""
    return f'{raw_dir()}/source/data'


def cache_base():
    return os.environ.get('FOOTBALL_CACHE_DIR') or os.path.join(_REPO, 'data', 'cache')


def tracking_cache_dir():
    return os.path.join(cache_base(), 'tracking')


# ---------------------------------------------------------------- copied from fresh_eyes/probes/common.py
def match_ids():
    return sorted(int(os.path.basename(p).split('_')[0]) for p in glob.glob(f'{tracking_dir()}/*_tracking_extrapolated.jsonl'))


def missing_caches():
    return [m for m in match_ids() if not os.path.exists(f'{tracking_cache_dir()}/{m}.npz')]


def ensure_caches(build=True):
    """Make sure every match has its per-match tracking cache; missing ones are built (one jsonl streamed at a time)
    when build=True.  Exits loudly naming the command when there is no raw data (or build=False and caches are missing)."""
    ids = match_ids()
    if not ids:
        raise SystemExit(f'No tracking data under {tracking_dir()}. Run: python scripts/acquire_data.py')
    miss = missing_caches()
    if miss and not build:
        raise SystemExit(f'{len(miss)} of {len(ids)} per-match tracking caches are missing in {tracking_cache_dir()}. '
                         'Run: python -c "from visible_shape.skillcorner import ensure_caches; ensure_caches()"')
    for m in miss:
        print(f'building tracking cache for match {m} ({len(miss)} missing)', flush=True)
        build_cache(m)
    return ids


def match_json(mid):
    with open(f'{source_dir()}/matches/{mid}/{mid}_match.json') as f:
        return json.load(f)


def dense(mid):
    """dict: frames (in-period only), period, X,Y (F x P, nan if not listed), D (F x P: 1 detected, 0 extrapolated,
    -1 not listed), pids, ball (F x 3), balldet, poss_group, poss_pid, nlisted, corners (F x 8), on (F x P bool from
    match.json playing_time sequences), side (P: 1 home, 2 away), role (P: position_group), match."""
    z = np.load(f'{tracking_cache_dir()}/{mid}.npz'); fr = z['fr']; pl = z['pl']
    m = match_json(mid)
    keep = fr[:, 2] > 0
    frames = fr[keep, 0].astype(int); F = len(frames)
    idx = -np.ones(int(fr[:, 0].max()) + 1, dtype=int); idx[frames] = np.arange(F)
    pids = np.array(sorted(set(pl[:, 1].astype(int))))
    pmap = {p: i for i, p in enumerate(pids)}
    P = len(pids)
    X = np.full((F, P), np.nan); Y = np.full((F, P), np.nan); D = -np.ones((F, P), dtype=int)
    fi = idx[pl[:, 0].astype(int)]
    ok = fi >= 0
    pj = np.array([pmap[p] for p in pl[ok, 1].astype(int)])
    X[fi[ok], pj] = pl[ok, 2]; Y[fi[ok], pj] = pl[ok, 3]; D[fi[ok], pj] = pl[ok, 4].astype(int)
    on = np.zeros((F, P), dtype=bool)
    info = {p['id']: p for p in m['players']}
    side = np.zeros(P, dtype=int); role = []
    for j, p in enumerate(pids):
        pp = info[p]
        side[j] = 1 if pp['team_id'] == m['home_team']['id'] else 2
        role.append((pp['player_role'] or {}).get('position_group'))
        pt = pp['playing_time'] or {}
        segs = pt.get('sequences') or [dict(start_frame=b['start_frame'], end_frame=b['end_frame']) for b in (pt.get('by_period') or [])]
        for s in segs:
            on[(frames >= s['start_frame']) & (frames <= s['end_frame']), j] = True
    return dict(frames=frames, period=fr[keep, 2].astype(int), X=X, Y=Y, D=D, pids=pids, ball=fr[keep, 3:6], balldet=fr[keep, 6].astype(int),
                poss_group=fr[keep, 7].astype(int), poss_pid=fr[keep, 8].astype(int), nlisted=fr[keep, 9].astype(int), corners=fr[keep, 10:18],
                on=on, side=side, role=np.array(role, dtype=object), match=m)


# ---------------------------------------------------------------- copied from fresh_eyes/probes/p01_cache_tracking.py
def build_cache(mid):
    """Stream one match's tracking jsonl into <tracking cache>/<mid>.npz (frame-level + player-level arrays)."""
    fr = []; pl = []
    keys = collections.Counter(); pkeys = collections.Counter()
    n = 0
    with open(f'{tracking_dir()}/{mid}_tracking_extrapolated.jsonl') as f:
        for line in f:
            d = json.loads(line); n += 1
            keys[tuple(sorted(d.keys()))] += 1
            b = d['ball_data']; c = d['image_corners_projection']; p = d['possession']
            fr.append((d['frame'], np.nan if d['timestamp'] is None else 1, d['period'] or 0,
                       np.nan if b['x'] is None else b['x'], np.nan if b['y'] is None else b['y'], np.nan if b['z'] is None else b['z'],
                       -1 if b['is_detected'] is None else int(b['is_detected']),
                       {'home team': 1, 'away team': 2, None: 0}.get(p['group'], -1), -1 if p['player_id'] is None else p['player_id'],
                       len(d['player_data']),
                       *[np.nan if c[k] is None else c[k] for k in ('x_top_left', 'y_top_left', 'x_bottom_left', 'y_bottom_left',
                                                                     'x_bottom_right', 'y_bottom_right', 'x_top_right', 'y_top_right')]))
            for q in d['player_data']:
                pkeys[tuple(sorted(q.keys()))] += 1
                pl.append((d['frame'], q['player_id'], np.nan if q['x'] is None else q['x'], np.nan if q['y'] is None else q['y'],
                           -1 if q['is_detected'] is None else int(q['is_detected'])))
    fr = np.array(fr, dtype=float); pl = np.array(pl, dtype=float)
    out = tracking_cache_dir(); os.makedirs(out, exist_ok=True)
    tmp = f'{out}/{mid}.tmp.npz'   # write then rename, so an interrupted run never leaves a half-written cache
    np.savez_compressed(tmp, fr=fr, pl=pl); os.replace(tmp, f'{out}/{mid}.npz')
    print(mid, 'lines', n, 'frame keys', list(keys.values()), 'player keys', dict(pkeys), flush=True)


# ---------------------------------------------------------------- copied from fresh_eyes/probes/p25_defframes.py
def all_acronyms(mids=None):
    """Sorted role acronyms over the matches' player lists (the role index used by the fill-in table)."""
    s = set()
    for mid in (match_ids() if mids is None else mids):
        for p in match_json(mid)['players']:
            s.add((p['player_role'] or {}).get('acronym'))
    s.discard(None)
    return sorted(s)


def build_defending_frames(mid, acronyms):
    """In-play defending frames of one match in the canonical frame (module docstring), 10 outfield slots each.
    Returns (dict of per-frame arrays: fidx, period, phase, side, g, nout, A, B, S, AC, GR, ba, bb, bdet, poly, pgagree, mid,
    L, team; checks dict).  S: 1 detected, 0 extrapolated, -1 not listed, -2 empty slot.  AC indexes `acronyms`."""
    acr_ix = {a: i for i, a in enumerate(acronyms)}
    d = dense(mid); m = d['match']; L = float(m['pitch_length'])
    fr = d['frames']; F = len(fr)
    pid = -np.ones(F, int); poss_side = np.zeros(F, int); gdir = np.zeros(F, int)
    home_id = m['home_team']['id']
    with open(f'{source_dir()}/matches/{mid}/{mid}_phases_of_play.csv') as f:
        for k, r in enumerate(csv.DictReader(f)):
            s = (fr >= int(r['frame_start'])) & (fr < int(r['frame_end']))
            pid[s] = k
            poss_side[s] = 1 if int(r['team_in_possession_id']) == home_id else 2
            gdir[s] = 1 if r['attacking_side'] == 'left_to_right' else -1
    inplay = pid >= 0
    side = d['side']; role = d['role']
    info = {p['id']: p for p in m['players']}
    acr = np.array([acr_ix.get((info[p]['player_role'] or {}).get('acronym'), -1) for p in d['pids']])
    grp = np.array([GRP_IX.get(r, -1) for r in role])
    out = collections.defaultdict(list)
    chk = dict(gk_agree=0, gk_n=0, pg_agree=0, pg_n=0, drop_gt10=0)
    for defside in (1, 2):
        sel = inplay & (poss_side == 3 - defside)
        if not sel.any():
            continue
        cols = np.flatnonzero((side == defside) & (role != 'Other'))
        gkc = np.flatnonzero((side == defside) & (role == 'Other'))
        on = d['on'][sel][:, cols]; nout = on.sum(1)
        g = gdir[sel]
        X = d['X'][sel][:, cols] * g[:, None]; Y = d['Y'][sel][:, cols] * g[:, None]
        Dst = d['D'][sel][:, cols]
        keep = nout <= NS
        chk['drop_gt10'] += (~keep).sum()
        gx = d['X'][sel][:, gkc] * g[:, None]
        gxm = np.nanmedian(np.where(d['D'][sel][:, gkc] >= 0, gx, np.nan), axis=1) if len(gkc) else np.full(sel.sum(), np.nan)
        ok = np.isfinite(gxm); chk['gk_n'] += ok.sum(); chk['gk_agree'] += (gxm[ok] > 0).sum()
        pg = d['poss_group'][sel]; ok2 = pg > 0
        chk['pg_n'] += ok2.sum(); chk['pg_agree'] += (pg[ok2] == 3 - defside).sum()
        idx = np.where(on, np.arange(len(cols))[None, :], 99)
        idx.sort(axis=1); idx = idx[:, :NS]
        valid = idx < 99; idc = np.where(valid, idx, 0)
        r_ = np.arange(sel.sum())[:, None]
        A = np.where(valid, L / 2 - X[r_, idc], np.nan); B = np.where(valid, Y[r_, idc], np.nan)
        S = np.where(valid, Dst[r_, idc], -2)
        AC = np.where(valid, acr[cols][idc], -1); GR = np.where(valid, grp[cols][idc], -1)
        ball = d['ball'][sel]
        pgx = (d['poss_group'][sel] == 3 - defside)
        ba = L / 2 - ball[:, 0] * g; bb = ball[:, 1] * g
        cn = d['corners'][sel] * np.repeat(g[:, None], 8, axis=1)
        for k_, v in dict(fidx=fr[sel], period=d['period'][sel], phase=pid[sel], side=np.full(sel.sum(), defside), g=g,
                          nout=nout, A=A, B=B, S=S, AC=AC, GR=GR, ba=ba, bb=bb, bdet=d['balldet'][sel], poly=cn,
                          pgagree=pgx, mid=np.full(sel.sum(), mid), L=np.full(sel.sum(), L)).items():
            out[k_].append(v[keep])
    res = {k: np.concatenate(v) for k, v in out.items()}
    res['team'] = np.where(res['side'] == 1, m['home_team']['id'], m['away_team']['id'])
    return res, chk


def fullview(r):
    """Full-view frames of a build_defending_frames dict: 10 outfield defenders, all detected, ball x, y present."""
    return (r['nout'] == 10) & (r['S'] == 1).all(1) & np.isfinite(r['ba']) & np.isfinite(r['bb'])


def thin(r):
    """One frame per second (frame % 10 == 0 at 10 fps)."""
    return (r['fidx'] % 10 == 0)
