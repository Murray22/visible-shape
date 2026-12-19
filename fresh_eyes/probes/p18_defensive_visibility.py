"""PROBE 18: how often is a DEFENDING team's shape actually observed? In-play frames with a possession group: for the defending side,
# of outfield players detected (of the outfield players on pitch, typically 10), share of frames with >=8 / >=9 / all outfield detected;
share of frames where the defending team's deepest (own-goal-side) outfield player is detected; same for attacking side; split by whether
the ball is in the defending team's own half (by tracking x and attacking direction from event file ... use tracking only: defender's side of halves)."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import csv, numpy as np
tot=dict(n=0,ge8=0,ge9=0,all=0,ge6=0,deepest=0)
atk=dict(n=0,ge8=0,all=0)
hist=np.zeros(12); 
by_ball=[]
for mid in match_ids():
    d=dense(mid); inplay=np.zeros(len(d['frames']),bool)
    with open(f'{SRC}/matches/{mid}/{mid}_phases_of_play.csv') as f:
        for r in csv.DictReader(f): inplay[(d['frames']>=int(r['frame_start']))&(d['frames']<=int(r['frame_end']))]=True
    sel=inplay&(d['poss_group']>0)
    X,Y,D,on,side,role=d['X'][sel],d['Y'][sel],d['D'][sel],d['on'][sel],d['side'],d['role']
    pg=d['poss_group'][sel]; bx=d['ball'][sel,0]
    gk=(role=='Other')
    for defside in (1,2):
        cols=np.flatnonzero((side==defside)&~gk)
        m=pg==(3-defside)   # defending when other side has possession
        if not m.any(): continue
        det=((D[m][:,cols]==1)&on[m][:,cols]); nout=on[m][:,cols].sum(1)
        nd=det.sum(1)
        ok=nout>=9   # ignore frames w/ red-card/short
        tot['n']+=ok.sum(); tot['ge8']+=(nd[ok]>=8).sum(); tot['ge9']+=(nd[ok]>=9).sum(); tot['ge6']+=(nd[ok]>=6).sum(); tot['all']+=(nd[ok]>=nout[ok]).sum()
        hist+=np.bincount(nd[ok],minlength=12)[:12]
        # deepest outfield defender: the one nearest own goal. Own goal x sign: team defends the goal at x sign = ? estimate from mean x of its listed players in period
        # use mean x of all listed on-pitch outfield positions of that side per period: the goal they defend is on the side where their GK is
        # simpler: deepest = extreme x in direction of own GK mean x (per frame set) among LISTED players; check if that player is detected
        gkc=np.flatnonzero((side==defside)&gk)
        Xm=X[m][:,cols]; Dm=D[m][:,cols]; onm=on[m][:,cols]
        gkx=np.nanmean(X[m][:,gkc],axis=1) if len(gkc) else np.zeros(m.sum())
        sgn=np.where(np.isfinite(gkx),np.sign(gkx),1.0)
        score=np.where(onm&(Dm>=0),-sgn[:,None]*Xm*(-1),np.nan)   # larger = closer to own goal
        score=np.where(onm&(Dm>=0),sgn[:,None]*Xm,np.nan)
        allnan=np.all(np.isnan(score),axis=1)
        arg=np.nanargmax(np.where(np.isnan(score),-1e9,score),axis=1)
        dd=Dm[np.arange(len(arg)),arg]==1
        tot['deepest']+=(dd&ok&~allnan).sum()
        # attacking side
        acols=np.flatnonzero((side==3-defside)&~gk); mm=pg==(3-defside)
        adet=((D[mm][:,acols]==1)&on[mm][:,acols]); an=on[mm][:,acols].sum(1); aok=an>=9
        atk['n']+=aok.sum(); atk['ge8']+=(adet.sum(1)[aok]>=8).sum(); atk['all']+=(adet.sum(1)[aok]>=an[aok]).sum()
n=tot['n']
print('frames (defending-side, in play, >=9 outfield on pitch):',n)
print('defending outfield players detected: share frames >=6: %.3f  >=8: %.3f  >=9: %.3f  all: %.3f'%(tot['ge6']/n,tot['ge8']/n,tot['ge9']/n,tot['all']/n))
print('median # detected of ~10:', np.searchsorted(np.cumsum(hist)/hist.sum(),.5), ' mean %.2f'%((np.arange(12)*hist).sum()/hist.sum()))
print('deepest listed outfield defender is detected in %.3f of frames'%(tot['deepest']/n))
print('attacking-side comparison: >=8 detected %.3f ; all %.3f'%(atk['ge8']/atk['n'],atk['all']/atk['n']))
