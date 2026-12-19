"""PROBE 16: measurement validity of tracking-derived physical load: per player-match, in-play metres per on-pitch in-play minute from
(a) all listed frames (detected + extrapolated) and (b) detected-only steps, averaged per player across matches, vs SkillCorner's season
aggregate total_metersperminute_full_all (physical CSV). Also share of per-player sprint-class steps (>=7 m/s) detected vs extrapolated.
Cross-match split-half reliability of (a) and (b)."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import csv, collections, numpy as np
agg={}
for r in csv.DictReader(open(f'{SRC}/aggregates/aus1league_physicalaggregates_20242025.csv')):
    try: agg[int(r['player_id'])]=(float(r['total_metersperminute_full_all']),float(r['minutes_full_all']),r['position_group'],float(r['count_match']))
    except: pass
rows=collections.defaultdict(list)   # pid -> list of (mid, mpm_all, mpm_det, role, inplay_minutes, n_sprint_det, n_sprint_ext)
for mid in match_ids():
    d=dense(mid); inplay=np.zeros(len(d['frames']),bool)
    with open(f'{SRC}/matches/{mid}/{mid}_phases_of_play.csv') as f:
        for r in csv.DictReader(f): inplay[(d['frames']>=int(r['frame_start']))&(d['frames']<=int(r['frame_end']))]=True
    X,Y,D,on=d['X'],d['Y'],d['D'],d['on']
    contig=(np.diff(d['frames'])==1)&inplay[1:]&inplay[:-1]
    step=np.hypot(np.diff(X,axis=0),np.diff(Y,axis=0))
    ok_all=contig[:,None]&(D[1:]>=0)&(D[:-1]>=0)&on[1:]&on[:-1]
    ok_det=contig[:,None]&(D[1:]==1)&(D[:-1]==1)&on[1:]&on[:-1]
    for j,pid in enumerate(d['pids']):
        nmin_on=(on[:,j]&inplay).sum()/600.0
        if nmin_on<20: continue
        sa=np.nansum(step[ok_all[:,j],j]); na=ok_all[:,j].sum()
        sd=np.nansum(step[ok_det[:,j],j]); nd=ok_det[:,j].sum()
        if nd<3000: continue
        sp=step[:,j]*10
        rows[int(pid)].append((mid, sa/(na/600.0), sd/(nd/600.0), d['role'][j], nmin_on, ((sp>=7)&ok_det[:,j]).sum(), ((sp>=7)&ok_all[:,j]&~ok_det[:,j]).sum(), na/ (on[:,j]&inplay).sum()))
P=[];A=[];B=[];G=[]
for pid,L in rows.items():
    if pid in agg and agg[pid][2] not in ('Other',):
        P.append(agg[pid][0]); A.append(np.mean([x[1] for x in L])); B.append(np.mean([x[2] for x in L])); G.append(agg[pid][2])
P=np.array(P);A=np.array(A);B=np.array(B)
print(f'outfield players with tracking in-play rows and an aggregate row: {len(P)}')
print('mean m/min: aggregate (full match, all) %.1f | tracking in-play listed-all %.1f | tracking detected-only %.1f'%(P.mean(),A.mean(),B.mean()))
print('corr with aggregate: listed-all r=%.2f ; detected-only r=%.2f'%(np.corrcoef(P,A)[0,1],np.corrcoef(P,B)[0,1]))
# within position group
for g in sorted(set(G)):
    i=[k for k,x in enumerate(G) if x==g]
    if len(i)>8: print('  ',g,len(i),'r listed-all %.2f  det-only %.2f'%(np.corrcoef(P[i],A[i])[0,1],np.corrcoef(P[i],B[i])[0,1]))
sprd=sum(x[5] for L in rows.values() for x in L); spre=sum(x[6] for L in rows.values() for x in L)
print('steps >=7 m/s: in detected-detected steps %d ; in extrapolated steps (listed, not both detected) %d'%(sprd,spre))
# cross-match reliability
for nm,k in (('listed-all',1),('detected-only',2)):
    a=[];b=[]
    for pid,L in rows.items():
        if len(L)>=2:
            L=sorted(L); a.append(np.mean([x[k] for x in L[0::2]])); b.append(np.mean([x[k] for x in L[1::2]]))
    r=np.corrcoef(a,b)[0,1]; print(f'cross-match split-half {nm}: n={len(a)} r={r:.2f} SB={2*r/(1+r):.2f}')
