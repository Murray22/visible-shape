"""PROBE 05: define in-play frames from phases_of_play.csv (frame_start..frame_end); compare with tracking 'possession.group';
detection share restricted to in-play; GK vs outfield; simultaneous detected-player counts per in-play frame; ball detection in-play."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np, csv, collections
roles=collections.Counter()
tot=collections.defaultdict(lambda:np.zeros(4))
ndet_hist=np.zeros(23); nlist_hist=np.zeros(23)
res=[]
for mid in match_ids():
    d=dense(mid)
    inplay=np.zeros(len(d['frames']),bool)
    with open(f'{SRC}/matches/{mid}/{mid}_phases_of_play.csv') as f:
        for r in csv.DictReader(f):
            a,b=int(r['frame_start']),int(r['frame_end'])
            inplay[(d['frames']>=a)&(d['frames']<=b)]=True
    pg=d['poss_group']>0
    # agreement
    res.append((mid,inplay.mean(),pg.mean(),(inplay&pg).sum()/max(1,pg.sum()),(inplay&~pg).sum()/max(1,inplay.sum())))
    on=d['on']; D=d['D']
    for j in range(len(d['pids'])):
        roles[d['role'][j]]+=1
    for state,msk in (('inplay',inplay),('outofplay',~inplay)):
        for rg in set(d['role']):
            cols=np.flatnonzero(d['role']==rg)
            sub=(on[msk][:,cols])
            n=sub.sum(); lst=((D[msk][:,cols]>=0)&sub).sum(); dt=((D[msk][:,cols]==1)&sub).sum()
            tot[(state,rg)]+=np.array([n,lst,dt,0])
        tot[(state,'ALL')]+=np.array([ (on[msk]).sum(), ((D[msk]>=0)&on[msk]).sum(), ((D[msk]==1)&on[msk]).sum(),0])
    # simultaneous detected counts in play
    nd=((D==1)&on)[inplay].sum(1); nl=((D>=0)&on)[inplay].sum(1)
    ndet_hist+=np.bincount(nd,minlength=23)[:23]; nlist_hist+=np.bincount(nl,minlength=23)[:23]
    bd=d['balldet'][inplay]; bxy=np.isfinite(d['ball'][inplay,0])
    tot[('ball','inplay')]+=np.array([inplay.sum(),bxy.sum(),(bd==1).sum(),0])
    tot[('ball','outofplay')]+=np.array([(~inplay).sum(),np.isfinite(d['ball'][~inplay,0]).sum(),(d['balldet'][~inplay]==1).sum(),0])
print('mid inplay_share(phases) poss_group_share share_of_possframes_in_phases share_of_inplay_without_possgroup')
for r in res: print(r[0],*[f'{v:.3f}' for v in r[1:]])
print('\nstate,role: n on-pitch player-frames, listed share, detected share')
for k,v in sorted(tot.items(),key=lambda kv:str(kv[0])):
    if k[0]=='ball': print(k,'frames',int(v[0]),'ball xy share %.3f detected share %.3f'%(v[1]/v[0],v[2]/v[0]))
    else: print(k,int(v[0]),'%.3f %.3f'%(v[1]/v[0],v[2]/v[0]))
cum=np.cumsum(ndet_hist)/ndet_hist.sum()
print('\nIN-PLAY frames: distribution of # detected players simultaneously (all 22 on pitch):')
print(' mean detected', (np.arange(23)*ndet_hist).sum()/ndet_hist.sum(), ' median', np.searchsorted(cum,.5),' P(>=10 detected)', 1-cum[9], 'P(<=5)', cum[5])
cum=np.cumsum(nlist_hist)/nlist_hist.sum()
print(' listed (incl extrapolated) mean', (np.arange(23)*nlist_hist).sum()/nlist_hist.sum(), 'P(listed==full on-pitch)', None)
print('role label counts across player-matches',dict(roles))
