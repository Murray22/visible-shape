"""PROBE 03: ID linkage tracking <-> match.json <-> dynamic_events; unlisted ids; ball id; counts of players per match."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np, csv
tot_unmatched=0
for mid in match_ids()[:20]:
    z=np.load(f'{CACHE}/{mid}.npz'); pl=z['pl']
    ids=set(pl[:,1].astype(int))
    m=match_json(mid)
    pid={p['id'] for p in m['players']}; tid={p['trackable_object'] for p in m['players']}
    ev=set()
    with open(f'{SRC}/matches/{mid}/{mid}_dynamic_events.csv') as f:
        r=csv.DictReader(f)
        for row in r:
            for k in ('player_id','player_in_possession_id'):
                if row[k]: ev.add(int(float(row[k])))
    print(mid,'track ids',len(ids),'in match.id',len(ids&pid),'in trackable_object',len(ids&tid),'match players',len(pid),'(started/played>0:',sum(1 for p in m['players'] if (p['playing_time'] or {}).get('total') and p['playing_time']['total']['minutes_played']>0),')','event player ids',len(ev),'ev in match.id',len(ev&pid), 'ev in trackable', len(ev&tid), 'ball id in tracking?', 55 in ids)
