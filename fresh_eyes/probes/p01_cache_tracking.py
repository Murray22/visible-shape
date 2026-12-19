"""PROBE 01: stream each tracking jsonl once into compact npz caches (frame-level + player-level)
and print structural facts: frame counts, null frames, period coverage, ball fill, keys seen."""
import json, sys, numpy as np, collections
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
def build_cache(mid):
    """Stream one match's tracking jsonl into <CACHE>/<mid>.npz and print its structural facts (unchanged logic)."""
    fr=[];pl=[]
    keys=collections.Counter(); pkeys=collections.Counter()
    n=0
    with open(f'{TRK}/{mid}_tracking_extrapolated.jsonl') as f:
        for line in f:
            d=json.loads(line); n+=1
            keys[tuple(sorted(d.keys()))]+=1
            b=d['ball_data']; c=d['image_corners_projection']; p=d['possession']
            fr.append((d['frame'], np.nan if d['timestamp'] is None else 1, d['period'] or 0,
                       np.nan if b['x'] is None else b['x'], np.nan if b['y'] is None else b['y'], np.nan if b['z'] is None else b['z'],
                       -1 if b['is_detected'] is None else int(b['is_detected']),
                       {'home team':1,'away team':2,None:0}.get(p['group'],-1), -1 if p['player_id'] is None else p['player_id'],
                       len(d['player_data']),
                       *[np.nan if c[k] is None else c[k] for k in ('x_top_left','y_top_left','x_bottom_left','y_bottom_left','x_bottom_right','y_bottom_right','x_top_right','y_top_right')]))
            for q in d['player_data']:
                pkeys[tuple(sorted(q.keys()))]+=1
                pl.append((d['frame'], q['player_id'], np.nan if q['x'] is None else q['x'], np.nan if q['y'] is None else q['y'], -1 if q['is_detected'] is None else int(q['is_detected'])))
    # timestamp strings kept separately
    fr=np.array(fr,dtype=float); pl=np.array(pl,dtype=float)
    tmp=f'{CACHE}/{mid}.tmp.npz'   # write then rename, so an interrupted run never leaves a half-written cache
    np.savez_compressed(tmp, fr=fr, pl=pl); os.replace(tmp, f'{CACHE}/{mid}.npz')
    print(mid, 'lines',n, 'frame keys',list(keys.values()), 'player keys',dict(pkeys), flush=True)

if __name__ == '__main__':
    for mid in match_ids():
        build_cache(mid)
