"""PROBE 12: which dynamic_events columns are populated (>=50% non-empty) for each event_type (pooled over 20 matches)."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import csv, collections
fill=collections.defaultdict(collections.Counter); n=collections.Counter()
for mid in match_ids():
    with open(f'{SRC}/matches/{mid}/{mid}_dynamic_events.csv') as f:
        r=csv.DictReader(f); cols=r.fieldnames
        for row in r:
            t=row['event_type']; n[t]+=1
            for c in cols:
                if row[c]!='': fill[t][c]+=1
for t in n:
    print('==',t,n[t])
    print('  populated>=50%:',[c for c in cols if fill[t][c]/n[t]>=0.5 and not c.endswith('_id')])
