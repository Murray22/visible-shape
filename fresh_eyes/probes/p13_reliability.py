"""PROBE 13: split-half reliability (r and Spearman-Brown) of likely per-player / per-team measures. NOT an outcome analysis.
Player measures pooled over all 20 matches, split by alternating event order within player (odd/even) and, separately, by period.
Team measure: opponent-possession defensive line height per team-match, period 1 vs period 2 (n=40 team-matches), plus ICC across teams."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import csv, collections, numpy as np
def sb(r): return 2*r/(1+r) if r>-1 else np.nan
def corr(a,b):
    a=np.array(a);b=np.array(b); return np.corrcoef(a,b)[0,1] if len(a)>3 else np.nan
eng=collections.defaultdict(list)   # pid -> list of (period, stop, beaten_poss, beaten_mov, force_back)
prs=collections.defaultdict(list)   # pid -> (period, pressure_id)
dl=collections.defaultdict(lambda:collections.defaultdict(list))  # (mid,def_team)-> period -> line height values
val=collections.Counter()
for mid in match_ids():
    m=match_json(mid); teams={m['home_team']['id'],m['away_team']['id']}
    with open(f'{SRC}/matches/{mid}/{mid}_dynamic_events.csv') as f:
        for r in csv.DictReader(f):
            t=r['event_type']
            if t=='on_ball_engagement':
                val[('stop',r['stop_possession_danger'])]+=1; val[('beaten',r['beaten_by_possession'])]+=1
                eng[(r['player_id'])].append((int(r['period']), r['stop_possession_danger']=='True', r['beaten_by_possession']=='True', r['beaten_by_movement']=='True', r['force_backward']=='True', mid))
            if t=='player_possession' and r['overall_pressure_start_id']!='':
                prs[r['player_id']].append((int(r['period']), float(r['overall_pressure_start_id'])))
            if t=='player_possession' and r['last_defensive_line_height_start']!='':
                att=int(r['team_id']); de=(teams-{att}).pop()
                dl[(mid,de)][int(r['period'])].append(float(r['last_defensive_line_height_start']))
print('value counts',{k:v for k,v in val.items()})
def split_report(name,data,fn,minn=20,bymode='alt'):
    A=[];B=[];ns=[]
    for pid,L in data.items():
        if len(L)<2*minn: continue
        if bymode=='alt': h1=L[0::2];h2=L[1::2]
        else:
            h1=[x for x in L if x[0]==1]; h2=[x for x in L if x[0]==2]
            if len(h1)<minn or len(h2)<minn: continue
        A.append(fn(h1));B.append(fn(h2));ns.append(len(L))
    r=corr(A,B)
    print(f'{name:55s} split={bymode:6s} n_players={len(A):3d} median events={np.median(ns) if ns else 0:5.0f}  r={r:+.2f}  Spearman-Brown={sb(r):+.2f}')
for mode in ('alt','period'):
    split_report('engagements: stop_possession_danger rate (players>=40 eng)',eng,lambda L:np.mean([x[1] for x in L]),minn=20,bymode=mode)
    split_report('engagements: beaten_by_possession rate',eng,lambda L:np.mean([x[2] for x in L]),minn=20,bymode=mode)
    split_report('engagements: force_backward rate',eng,lambda L:np.mean([x[4] for x in L]),minn=20,bymode=mode)
    split_report('possession: mean overall_pressure_id faced (players>=60 poss)',prs,lambda L:np.mean([x[1] for x in L]),minn=30,bymode=mode)
# how many players have >=40 engagements / >=60 possessions
print('players with >=40 engagements:',sum(1 for L in eng.values() if len(L)>=40),' >=80:',sum(1 for L in eng.values() if len(L)>=80),'; with >=60 possessions:',sum(1 for L in prs.values() if len(L)>=60))
# team-match defensive line height
A=[];B=[];tm_team=[];vals=[]
for (mid,de),d in dl.items():
    if len(d[1])>=20 and len(d[2])>=20:
        A.append(np.mean(d[1]));B.append(np.mean(d[2]))
print(f'\nteam-match opponent-possession last_defensive_line_height_start: period1 vs period2  n={len(A)}  r={corr(A,B):+.2f}  SB={sb(corr(A,B)):+.2f}')
# across-match consistency for the same team: teams with >=2 matches; ICC(1) one-way on match means
by_team=collections.defaultdict(list)
for (mid,de),d in dl.items():
    allv=d[1]+d[2]
    if len(allv)>=40: by_team[de].append(np.mean(allv))
groups=[v for v in by_team.values() if len(v)>=2]
k=len(groups); N=sum(len(g) for g in groups); gm=np.mean(np.concatenate(groups))
ssb=sum(len(g)*(np.mean(g)-gm)**2 for g in groups); ssw=sum(((np.array(g)-np.mean(g))**2).sum() for g in groups)
msb=ssb/(k-1); msw=ssw/(N-k); n0=(N-sum(len(g)**2 for g in groups)/N)/(k-1)
icc=(msb-msw)/(msb+(n0-1)*msw)
print(f'teams with >=2 matches: {k}, team-matches {N}; between-team SD of match means {np.std([np.mean(g) for g in groups]):.2f}, within-team SD {np.sqrt(msw):.2f}; ICC(1)={icc:.2f}')
vals=np.array([np.mean(d[1]+d[2]) for d in dl.values() if len(d[1]+d[2])>=40]); print('line height (event col) mean %.1f sd across team-matches %.1f  (units as in file; col describes height of last defensive line)'%(vals.mean(),vals.std()))
