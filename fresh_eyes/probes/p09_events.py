"""PROBE 09: dynamic_events.csv structure: columns, event types/subtypes, counts per match, fill rates of key columns,
x/y ranges (README says not scaled to pitch), pressure/EPV fill, events per player."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import csv, collections, numpy as np
cols=None; ET=collections.Counter(); EST=collections.Counter(); rows_by_match={}
fill=collections.defaultdict(lambda:collections.Counter()); n_by_type=collections.Counter()
xr=[];yr=[]; per_player=collections.defaultdict(collections.Counter)
for mid in match_ids():
    n=0
    with open(f'{SRC}/matches/{mid}/{mid}_dynamic_events.csv') as f:
        r=csv.DictReader(f)
        if cols is None: cols=r.fieldnames
        assert r.fieldnames==cols, mid
        for row in r:
            n+=1; t=row['event_type']; ET[t]+=1; EST[(t,row['event_subtype'])]+=1
            n_by_type[t]+=1
            for c in cols:
                if row[c]!='': fill[t][c]+=1
            if row['x_start']!='': xr.append((float(row['x_start']),float(row['y_start'])))
            per_player[(mid,row['player_id'])][t]+=1
    rows_by_match[mid]=n
print('n columns',len(cols)); print('rows per match', rows_by_match, 'total', sum(rows_by_match.values()))
print('\nevent_type counts',dict(ET))
print('\n(type,subtype) counts'); 
for k,v in sorted(EST.items(),key=lambda kv:-kv[1]): print(' ',k,v)
xr=np.array(xr); print('\nx_start range',xr[:,0].min(),xr[:,0].max(),' y_start range',xr[:,1].min(),xr[:,1].max())
print('\nfill rate by event type for selected columns (share of rows non-empty)')
sel=['player_id','x_start','x_end','duration','overall_pressure_start','space_constraint_start','time_to_impact_start','passing_option_ease_start','possession_epv_total','pass_epv_total','pass_reception_epv_for','pass_outcome','pass_distance','speed_avg','distance_covered','n_opponents_ahead_start','lead_to_shot','lead_to_goal','xthreat','targeted_player_id','separation_end','targeted_player_name','n_opponents_overtaken','dangerous','passing_option_score']
for t in ET:
    print(' ',t,ET[t],{c:round(fill[t][c]/ET[t],2) for c in sel if c in cols and fill[t][c]>0})
print('\nall columns:'); print(cols)
# events per player-match
pm=collections.defaultdict(list)
for (mid,pid),c in per_player.items():
    if pid=='': continue
    for t,v in c.items(): pm[t].append(v)
print('\nevents per player-match (players with >=1 of that type): type n_player_matches median p90')
for t,v in pm.items(): print(' ',t,len(v),np.median(v),np.quantile(v,.9))
