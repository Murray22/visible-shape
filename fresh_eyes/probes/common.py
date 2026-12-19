"""Shared paths/helpers for fresh-eyes probes. Data is untrusted: run with python -I."""
import os, json, glob
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repo root, from this file's location
# Overrides (optional): FOOTBALL_RAW = raw data dir, FOOTBALL_CACHE_DIR = base dir for derived caches.
RAW = os.environ.get('FOOTBALL_RAW') or os.path.join(ROOT, 'data', 'raw')
TRK = f'{RAW}/tracking'
SRC = f'{RAW}/source/data'
CACHE_BASE = os.environ.get('FOOTBALL_CACHE_DIR') or os.path.join(ROOT, 'data', 'cache')   # data/ is gitignored
CACHE = os.path.join(CACHE_BASE, 'tracking')   # per-match <mid>.npz, written by p01_cache_tracking.py
os.makedirs(CACHE, exist_ok=True)
def match_ids():
    return sorted(int(os.path.basename(p).split('_')[0]) for p in glob.glob(f'{TRK}/*_tracking_extrapolated.jsonl'))
def missing_caches():
    return [m for m in match_ids() if not os.path.exists(f'{CACHE}/{m}.npz')]

def ensure_caches(build=True):
    """Make sure every match has its per-match tracking cache (<CACHE>/<mid>.npz).  Missing ones are built by
    p01_cache_tracking.build_cache (streams one jsonl at a time) when build=True; otherwise (or if there is no raw
    data at all) exit loudly naming the exact command to run."""
    ids = match_ids()
    if not ids:
        raise SystemExit(f'No tracking data under {TRK}. Run: python scripts/acquire_data.py')
    miss = missing_caches()
    if miss and not build:
        raise SystemExit(f'{len(miss)} of {len(ids)} per-match tracking caches are missing in {CACHE}. '
                         'Run: python -I fresh_eyes/probes/p01_cache_tracking.py')
    if miss:
        import importlib
        p01 = importlib.import_module('p01_cache_tracking')
        for m in miss:
            print(f'building tracking cache for match {m} ({len(miss)} missing)', flush=True)
            p01.build_cache(m)
    return ids

def match_json(mid):
    return json.load(open(f'{SRC}/matches/{mid}/{mid}_match.json'))

def dense(mid):
    """Return dict: frames (in-period only), period, X,Y (F x P, nan if not listed), D (F x P: 1 detected,0 extrapolated,-1 not listed),
    pids, ball (F x 3), balldet, poss_group, poss_pid, corners (F x 8), onpitch (F x P bool from match.json playing_time sequences),
    team_side (P: 1 home,2 away), role (P: position_group)"""
    z=np.load(f'{CACHE}/{mid}.npz'); fr=z['fr']; pl=z['pl']
    m=match_json(mid)
    keep=fr[:,2]>0
    frames=fr[keep,0].astype(int); F=len(frames)
    idx=-np.ones(int(fr[:,0].max())+1,dtype=int); idx[frames]=np.arange(F)
    pids=np.array(sorted(set(pl[:,1].astype(int))))
    pmap={p:i for i,p in enumerate(pids)}
    P=len(pids)
    X=np.full((F,P),np.nan);Y=np.full((F,P),np.nan);D=-np.ones((F,P),dtype=int)
    fi=idx[pl[:,0].astype(int)]
    ok=fi>=0
    pj=np.array([pmap[p] for p in pl[ok,1].astype(int)])
    X[fi[ok],pj]=pl[ok,2];Y[fi[ok],pj]=pl[ok,3];D[fi[ok],pj]=pl[ok,4].astype(int)
    on=np.zeros((F,P),dtype=bool)
    info={p['id']:p for p in m['players']}
    side=np.zeros(P,dtype=int); role=[]; 
    for j,p in enumerate(pids):
        pp=info[p]
        side[j]=1 if pp['team_id']==m['home_team']['id'] else 2
        role.append((pp['player_role'] or {}).get('position_group'))
        pt=pp['playing_time'] or {}
        segs=pt.get('sequences') or [dict(start_frame=b['start_frame'],end_frame=b['end_frame']) for b in (pt.get('by_period') or [])]
        for s in segs:
            on[(frames>=s['start_frame'])&(frames<=s['end_frame']),j]=True
    return dict(frames=frames,period=fr[keep,2].astype(int),X=X,Y=Y,D=D,pids=pids,ball=fr[keep,3:6],balldet=fr[keep,6].astype(int),
                poss_group=fr[keep,7].astype(int),poss_pid=fr[keep,8].astype(int),nlisted=fr[keep,9].astype(int),corners=fr[keep,10:18],on=on,side=side,role=np.array(role,dtype=object),match=m)
