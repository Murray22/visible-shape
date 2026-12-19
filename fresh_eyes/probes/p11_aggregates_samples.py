"""PROBE 11: season aggregate CSVs (schema, rows, linkage to tracked players) and sample sizes: distinct players, matches per player, matches per team."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import csv, collections, numpy as np
agg={}
for nm in ('physical','obr','passing'):
    p=f'{SRC}/aggregates/aus1league_{nm}aggregates_20242025.csv'
    rows=list(csv.DictReader(open(p)))
    agg[nm]=rows
    print(nm,'rows',len(rows),'cols',len(rows[0]))
    print('  columns:',list(rows[0].keys()))
    print('  first row:',{k:v for k,v in list(rows[0].items())[:14]})
ids=collections.Counter(); pm=collections.defaultdict(set); tm=collections.defaultdict(set); minutes=collections.defaultdict(float)
for mid in match_ids():
    m=match_json(mid)
    for p in m['players']:
        mp=((p['playing_time'] or {}).get('total') or {}).get('minutes_played',0) or 0
        if mp>0: pm[p['id']].add(mid); minutes[p['id']]+=mp
    tm[m['home_team']['id']].add(mid); tm[m['away_team']['id']].add(mid)
c=collections.Counter(len(v) for v in pm.values())
print('\ndistinct players with minutes>0:',len(pm),' matches-per-player histogram:',dict(sorted(c.items())))
print('players with >=2 matches:',sum(1 for v in pm.values() if len(v)>=2),' >=3:',sum(1 for v in pm.values() if len(v)>=3),'>=5:',sum(1 for v in pm.values() if len(v)>=5))
print('players with >=60 min total:',sum(1 for v in minutes.values() if v>=60),' >=180:',sum(1 for v in minutes.values() if v>=180),' >=300:',sum(1 for v in minutes.values() if v>=300))
print('team matches histogram (13 teams):',sorted(len(v) for v in tm.values()))
# linkage
for nm,rows in agg.items():
    keys=[k for k in rows[0] if 'player' in k.lower() and 'id' in k.lower()]
    print(nm,'id-like cols',keys)
    if keys:
        a=set(); 
        for r in rows:
            try: a.add(int(float(r[keys[0]])))
            except: pass
        print('   distinct ids',len(a),'overlap with tracked players',len(a&set(pm)))
