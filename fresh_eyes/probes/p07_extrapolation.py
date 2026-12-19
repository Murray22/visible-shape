"""PROBE 07: how good is extrapolation? For each listed-but-undetected run (D==0) bounded by detected frames on both sides
(within one period, contiguous frames): speed in the run vs time since last detection; and the position discontinuity at
re-detection (distance between last extrapolated position and first detected position, minus one step of normal motion),
binned by run length. Gives an empirical extrapolation error."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np, collections
bins=[(1,10),(11,30),(31,100),(101,300),(301,10000)]
jump=collections.defaultdict(list); pre_sp=collections.defaultdict(list); sp_t=collections.defaultdict(list)
detspeed=[]
for mid in match_ids()[1::2]:
    d=dense(mid); X,Y,D=d['X'],d['Y'],d['D']; fr=d['frames']; per=d['period']
    F,P=D.shape
    for j in range(P):
        s=D[:,j]
        ch=np.flatnonzero(np.diff(s)!=0)+1; st=np.r_[0,ch]; en=np.r_[ch,F]
        for a,b in zip(st,en):
            if s[a]!=0 or a==0 or b>=F: continue
            if s[a-1]!=1 or s[b]!=1: continue
            if per[a-1]!=per[b] or fr[b]-fr[a-1]!=b-a+1: continue
            L=b-a
            # jump: position at b (detected) vs position at b-1 (extrapolated), compared with typical step at that speed
            dj=np.hypot(X[b,j]-X[b-1,j],Y[b,j]-Y[b-1,j])
            # expected step from extrapolated velocity
            exp=np.hypot(X[b-1,j]-X[b-2,j],Y[b-1,j]-Y[b-2,j]) if L>=2 else 0
            for lo,hi in bins:
                if lo<=L<=hi:
                    jump[(lo,hi)].append(max(dj-exp,0) if False else dj)
                    # also straight-line distance between last detected pos (a-1) and first redetected (b), vs path implied
                    pre_sp[(lo,hi)].append(np.hypot(X[b,j]-X[a-1,j],Y[b,j]-Y[a-1,j])/L*10)
            # speed vs time since loss
            if L>=100:
                v=np.hypot(np.diff(X[a-1:b,j]),np.diff(Y[a-1:b,j]))*10
                for k,(t0,t1) in enumerate([(0,5),(5,15),(15,30),(30,60),(60,100)]):
                    sp_t[(t0,t1)].append(v[t0:t1].mean())
print('Re-detection jump (m) = |pos(first detected) - pos(last extrapolated)| by run length (frames=0.1s)')
for b in bins:
    v=np.array(jump[b]); print(b,'n',len(v),'median %.2f p75 %.2f p90 %.2f'%(np.median(v),np.quantile(v,.75),np.quantile(v,.9)),
        '| mean speed implied by displacement across the gap (m/s): %.2f'%np.mean(pre_sp[b]))
print('\nMean speed (m/s) in extrapolated runs >=10s by seconds since loss:')
for k,v in sp_t.items(): print(k, 'n',len(v),'mean %.2f'%np.mean(v))
