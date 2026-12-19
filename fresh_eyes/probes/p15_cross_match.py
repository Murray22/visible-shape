"""PROBE 15: cross-MATCH reliability (stricter than within-match splits): for players in >=2 matches, split their matches into two
disjoint sets (alternating by date order) and correlate (a) mean pressure faced, (b) engagements per on-pitch minute,
(c) mean 'stop_possession_danger' share. Also team-level: team defensive-line height across matches (done in p13)."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import csv, collections, numpy as np
pm=collections.defaultdict(lambda:collections.defaultdict(lambda:dict(prs=[],eng=0,stop=0,mins=0.0)))
dates={}; role={}
for mid in match_ids():
    m=match_json(mid); dates[mid]=m['date_time']
    for p in m['players']:
        mp=((p['playing_time'] or {}).get('total') or {}).get('minutes_played',0) or 0
        if mp>0: pm[str(p['id'])][mid]['mins']=mp; role[str(p['id'])]=(p['player_role'] or {}).get('position_group')
    with open(f'{SRC}/matches/{mid}/{mid}_dynamic_events.csv') as f:
        for r in csv.DictReader(f):
            pid=r['player_id']
            if r['event_type']=='player_possession' and r['overall_pressure_start_id']!='': pm[pid][mid]['prs'].append(float(r['overall_pressure_start_id']))
            if r['event_type']=='on_ball_engagement': pm[pid][mid]['eng']+=1; pm[pid][mid]['stop']+= r['stop_possession_danger']=='True'
def run(name,fn,mincount):
    A=[];B=[];R=[]
    for pid,d in pm.items():
        ms=sorted(d,key=lambda x:dates[x])
        if len(ms)<2: continue
        s1=ms[0::2]; s2=ms[1::2]
        a=fn([d[x] for x in s1]); b=fn([d[x] for x in s2])
        if a is None or b is None: continue
        A.append(a);B.append(b);R.append(role[pid])
    A=np.array(A);B=np.array(B);r=np.corrcoef(A,B)[0,1]
    # role-demeaned
    Ad=A.copy();Bd=B.copy()
    for g in set(R):
        i=[k for k,x in enumerate(R) if x==g]
        if len(i)>1: Ad[i]-=A[i].mean(); Bd[i]-=B[i].mean()
    rd=np.corrcoef(Ad,Bd)[0,1]
    print(f'{name:45s} n_players={len(A):3d} r={r:+.2f} SB={2*r/(1+r):+.2f} | role-demeaned r={rd:+.2f}')
def pr(L,mn=25):
    v=[x for e in L for x in e['prs']]; return np.mean(v) if len(v)>=mn else None
def er(L,mn=60):
    m=sum(e['mins'] for e in L); return sum(e['eng'] for e in L)/m if m>=mn else None
def sr(L,mn=30):
    n=sum(e['eng'] for e in L); return sum(e['stop'] for e in L)/n if n>=mn else None
run('mean pressure faced (>=25 poss per side)',pr,25)
run('engagements per on-pitch minute (>=60 min/side)',er,60)
run('stop_possession_danger share (>=30 eng/side)',sr,30)
