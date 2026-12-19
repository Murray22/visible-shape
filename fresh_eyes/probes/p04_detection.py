"""PROBE 04: occlusion / dropout. Per player-frame while on pitch (match.json playing_time sequences):
listed share, detected share; by position group, by side, by team-in-possession; run lengths of undetected stretches;
share of on-pitch player-frames that are detected, by player (spread), and by match."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np, collections
agg=collections.defaultdict(lambda:[0,0,0])  # key -> [n on-pitch frames, listed, detected]
runs=[]; permatch=[]; perplayer=[]; gk_unlisted=[]
nondet_listed_runs=[]; unlisted_runs=[]
for mid in match_ids():
    d=dense(mid); on=d['on']; D=d['D']
    listed=D>=0; det=D==1
    permatch.append((mid,on.sum(),(listed&on).sum()/on.sum(),(det&on).sum()/on.sum(), (listed&~on).sum()))
    for j in range(len(d['pids'])):
        o=on[:,j]
        if o.sum()<3000: continue   # >=5 minutes
        perplayer.append((mid,int(d['pids'][j]),d['role'][j],d['side'][j],int(o.sum()),(listed[o,j]).mean(),(det[o,j]).mean()))
        key=(d['role'][j],)
        a=agg[('role',d['role'][j])]; a[0]+=o.sum();a[1]+=listed[o,j].sum();a[2]+=det[o,j].sum()
        poss=d['poss_group'][o]
        tip=(poss==d['side'][j]); otip=(poss>0)&(poss!=d['side'][j])
        for nm,msk in (('TIP',tip),('OTIP',otip),('no_poss',poss==0)):
            a=agg[('state',nm)]; a[0]+=msk.sum();a[1]+=listed[o,j][msk].sum();a[2]+=det[o,j][msk].sum()
        a=agg[('side',d['side'][j])]; a[0]+=o.sum();a[1]+=listed[o,j].sum();a[2]+=det[o,j].sum()
        # run lengths within on-pitch frames: state sequence 1=det 0=listed-extrap -1=unlisted
        s=D[o,j]
        ch=np.flatnonzero(np.diff(s)!=0)+1; st=np.r_[0,ch]; en=np.r_[ch,len(s)]
        for a_,b_ in zip(st,en):
            if s[a_]==0: nondet_listed_runs.append(b_-a_)
            elif s[a_]==-1: unlisted_runs.append(b_-a_)
            else: runs.append(b_-a_)
print('PER MATCH: mid, on-pitch player-frames, listed share, detected share, listed-but-not-on-pitch frames')
for r in permatch: print(r[0],r[1],f'{r[2]:.3f} {r[3]:.3f}',r[4])
tot=np.array([r[1] for r in permatch]);
print('POOLED listed %.3f detected %.3f'%(sum(r[1]*r[2] for r in permatch)/tot.sum(), sum(r[1]*r[3] for r in permatch)/tot.sum()))
print('\nBY KEY (on-pitch player-frames, listed share, detected share)')
for k,v in sorted(agg.items(),key=lambda kv:str(kv[0])): print(k, v[0], f'{v[1]/v[0]:.3f} {v[2]/v[0]:.3f}')
pp=np.array([(r[5],r[6],r[4]) for r in perplayer])
print('\nPER PLAYER-MATCH (>=5min on pitch) n=%d'%len(pp))
print(' detected share quantiles 5/25/50/75/95:', np.round(np.quantile(pp[:,1],[.05,.25,.5,.75,.95]),3))
print(' listed share quantiles 5/25/50/75/95:', np.round(np.quantile(pp[:,0],[.05,.25,.5,.75,.95]),3))
for nm,r in (('detected run',runs),('listed-but-extrapolated run',nondet_listed_runs),('unlisted run',unlisted_runs)):
    r=np.array(r)/10.0
    print(f'{nm}: n={len(r)} seconds median {np.median(r):.1f} mean {r.mean():.1f} p90 {np.quantile(r,.9):.1f} p99 {np.quantile(r,.99):.1f}; share of total time in runs >5s: {r[r>5].sum()/r.sum():.3f}, >30s: {r[r>30].sum()/r.sum():.3f}')
import pickle; pickle.dump(perplayer,open(f'{CACHE}/perplayer_det.pkl','wb'))
