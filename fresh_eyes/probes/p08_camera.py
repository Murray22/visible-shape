"""PROBE 08: camera coverage (image_corners_projection polygon) vs detection. In-play frames only.
(a) polygon present share, area (m^2) and share of pitch; (b) P(detected | inside polygon) and P(detected | outside) for on-pitch players;
(c) P(detected) by distance to ball bin and by distance-behind-ball in the attacking direction (needs no sign: use |dx| to ball);
(d) polygon centre vs ball x correlation."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np, csv
def inpoly(px,py,poly):
    # poly: F x 4 vertices order TL,BL,BR,TR ; ray casting vectorised over frames (px,py: F x P)
    x=poly[:,0::2]; y=poly[:,1::2]   # F x 4
    inside=np.zeros(px.shape,bool)
    for i in range(4):
        j=(i+3)%4
        xi,yi,xj,yj=x[:,i:i+1],y[:,i:i+1],x[:,j:j+1],y[:,j:j+1]
        cond=((yi>py)!=(yj>py))&(px<(xj-xi)*(py-yi)/(yj-yi+1e-12)+xi)
        inside^=cond
    return inside
T=np.zeros((2,2)); dist_bins=[0,5,10,15,20,30,40,60,200]; DB=np.zeros((len(dist_bins)-1,3))
area=[]; polyshare=[]; cx_ball=[]
for mid in match_ids()[::2]:
    d=dense(mid); inplay=np.zeros(len(d['frames']),bool)
    with open(f'{SRC}/matches/{mid}/{mid}_phases_of_play.csv') as f:
        for r in csv.DictReader(f): inplay[(d['frames']>=int(r['frame_start']))&(d['frames']<=int(r['frame_end']))]=True
    c=d['corners'][inplay]; has=np.isfinite(c).all(1); polyshare.append(has.mean())
    X=d['X'][inplay][has];Y=d['Y'][inplay][has];D=d['D'][inplay][has];on=d['on'][inplay][has];c=c[has]
    # shoelace area
    xs=c[:,0::2];ys=c[:,1::2]
    A=0.5*np.abs(sum(xs[:,i]*ys[:,(i+1)%4]-xs[:,(i+1)%4]*ys[:,i] for i in range(4)))
    area.append(A[::20])
    ins=inpoly(X,Y,c)
    ok=on&(D>=0)&np.isfinite(X)
    for a in (0,1):
        for b in (0,1):
            T[a,b]+=(ok&(ins==bool(a))&(D==b)).sum()
    ball=d['ball'][inplay][has]
    bd=np.hypot(X-ball[:,0:1],Y-ball[:,1:2])
    okb=ok&np.isfinite(bd)
    for k in range(len(dist_bins)-1):
        m=okb&(bd>=dist_bins[k])&(bd<dist_bins[k+1])
        DB[k]+=[m.sum(),(m&(D==1)).sum(),(m&ins).sum()]
    bx=ball[:,0]; ctr=xs.mean(1); g=np.isfinite(bx)
    cx_ball.append(np.corrcoef(bx[g],ctr[g])[0,1])
A=np.concatenate(area)
print('polygon present share of in-play frames: mean %.3f'%np.mean(polyshare))
print('visible polygon area m^2: median %.0f p10 %.0f p90 %.0f  (pitch 7140 m^2) -> share of pitch median %.2f'%(np.median(A),np.quantile(A,.1),np.quantile(A,.9),np.median(A)/7140))
print('corr(ball x, polygon centre x) per match, mean: %.3f'%np.mean(cx_ball))
print('on-pitch listed player-frames in play: rows=outside/inside polygon, cols=extrapolated/detected'); print(T.astype(int))
print('P(detected | inside polygon) = %.3f ; P(detected | outside polygon) = %.3f'%(T[1,1]/T[1].sum(),T[0,1]/T[0].sum()))
print('P(inside polygon | detected)=%.3f ; P(inside | extrapolated)=%.3f'%(T[1,1]/T[:,1].sum(),T[1,0]/T[:,0].sum()))
print('\ndistance to ball bin (m): n, P(detected), P(inside polygon)')
for k in range(len(dist_bins)-1): print(dist_bins[k],dist_bins[k+1],int(DB[k,0]),'%.3f %.3f'%(DB[k,1]/DB[k,0],DB[k,2]/DB[k,0]))
