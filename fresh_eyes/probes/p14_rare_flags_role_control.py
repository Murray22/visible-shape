"""PROBE 14: (a) base rates of the engagement outcome flags and possession-level shot/goal flags; (b) the 0.96 split-half for
'mean pressure faced' re-done within position group (is it just role?); (c) variance share by position group."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import csv, collections, numpy as np
flags=['stop_possession_danger','reduce_possession_danger','beaten_by_possession','beaten_by_movement','force_backward','possession_danger','lead_to_shot','lead_to_goal']
cnt=collections.defaultdict(collections.Counter)
prs=collections.defaultdict(list); role={}
for mid in match_ids():
    m=match_json(mid)
    for p in m['players']: role[str(p['id'])]=(p['player_role'] or {}).get('position_group')
    with open(f'{SRC}/matches/{mid}/{mid}_dynamic_events.csv') as f:
        for r in csv.DictReader(f):
            if r['event_type']=='on_ball_engagement':
                for c in flags: cnt['engagement'][(c,r[c])]+=1
                cnt['engagement_subtype'][r['event_subtype']]+=1
            if r['event_type']=='player_possession':
                for c in ('lead_to_shot','lead_to_goal'): cnt['possession'][(c,r[c])]+=1
                if r['overall_pressure_start_id']!='': prs[r['player_id']].append(float(r['overall_pressure_start_id']))
for k,v in cnt.items(): print(k,dict(v))
# (b) reliability within role
def corr(a,b): return np.corrcoef(a,b)[0,1]
by=collections.defaultdict(lambda:([],[]))
allA=[];allB=[]
for pid,L in prs.items():
    if len(L)<60: continue
    a=np.mean(L[0::2]);b=np.mean(L[1::2]); rg=role.get(pid)
    by[rg][0].append(a);by[rg][1].append(b); allA.append(a);allB.append(b)
print('\nmean pressure id faced, odd/even possessions split, by position group:')
for rg,(a,b) in by.items(): print(' ',rg,'n',len(a),'r=%.2f'%(corr(a,b) if len(a)>3 else float('nan')),' mean %.2f sd %.2f'%(np.mean(a),np.std(a)))
# pooled within-role: demean by role
A=[];B=[]
for rg,(a,b) in by.items():
    A+=list(np.array(a)-np.mean(a));B+=list(np.array(b)-np.mean(b))
print('  pooled within-role (role-demeaned) r=%.2f n=%d ; total-sd %.2f ; within-role sd %.2f'%(corr(A,B),len(A),np.std(allA),np.std(A)))
