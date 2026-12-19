"""PROBE 06: smoothing / noise. Using raw x,y at 10 fps: step speeds between consecutive frames for
detected->detected vs extrapolated steps; fraction > 12 m/s and > 10 m/s^2; coordinate decimals; zero-displacement runs;
speed noise: ratio of 1-frame-diff speed to 5-frame-diff speed; does extrapolation look linear (constant velocity) or frozen?"""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np
S={'dd':[], 'ee':[]}; acc_dd=[]; jit=[]; zero={'dd':0,'ee':0}; n={'dd':0,'ee':0}
lin=[]; dec=[]
for mid in match_ids()[::2]:   # 10 matches (every other), probe
    d=dense(mid); X,Y,D=d['X'],d['Y'],d['D']; fr=d['frames']
    contig=np.diff(fr)==1
    same=np.r_[contig]  # F-1
    dx=np.diff(X,axis=0); dy=np.diff(Y,axis=0); sp=np.hypot(dx,dy)*10
    dd=(D[1:]==1)&(D[:-1]==1)&contig[:,None]
    ee=(D[1:]==0)&(D[:-1]==0)&contig[:,None]
    for k,msk in (('dd',dd),('ee',ee)):
        v=sp[msk]; S[k].append(v[np.isfinite(v)][::7]); zero[k]+=(v==0).sum(); n[k]+=np.isfinite(v).sum()
    # accel on dd-dd-dd
    d3=dd[1:]&dd[:-1]
    a=np.diff(sp,axis=0)*10
    a=a[d3]; acc_dd.append(a[np.isfinite(a)][::7])
    # jitter: 1-frame speed vs 5-frame (displacement over 0.5s) on detected-only windows of 6 frames
    ok=np.ones_like(D[5:],bool)
    for k in range(6): ok&=(D[k:len(D)-5+k]==1)
    ok&=(fr[5:]-fr[:-5]==5)[:,None]
    s5=np.hypot(X[5:]-X[:-5],Y[5:]-Y[:-5])*10/5
    # mean of 1-frame speeds within window
    s1=np.zeros_like(s5)
    for k in range(5): s1+=sp[k:len(sp)-4+k] if False else 0
    # simpler: path length over 5 steps / displacement
    path=sum(sp[k:len(sp)-4+k] for k in range(5))/5
    r=(path/np.maximum(s5,1e-9))[ok&(s5>1.0)]
    jit.append(r[::7])
    # extrapolation linearity: in ee runs, second difference of position (accel) ~ 0 if constant velocity
    e3=(D[2:]==0)&(D[1:-1]==0)&(D[:-2]==0)&(contig[1:]&contig[:-1])[:,None]
    sd=(X[2:]-2*X[1:-1]+X[:-2])
    sdy=(Y[2:]-2*Y[1:-1]+Y[:-2])
    v=np.hypot(sd,sdy)[e3]; lin.append(v[np.isfinite(v)][::7])
    # decimals: share of x values that are exactly 2-decimal
    xs=X[np.isfinite(X)][:200000]; dec.append(np.mean(np.abs(xs*100-np.round(xs*100))<1e-6))
for k in ('dd','ee'):
    v=np.concatenate(S[k]); 
    print(f'{k}: steps n={n[k]}, zero-displacement share {zero[k]/n[k]:.4f}; speed m/s median {np.median(v):.2f} p90 {np.quantile(v,.9):.2f} p99 {np.quantile(v,.99):.2f} p99.9 {np.quantile(v,.999):.2f}; share>12 m/s {np.mean(v>12):.5f}; share >9 m/s {np.mean(v>9):.4f}')
a=np.concatenate(acc_dd); print(f'detected 3-frame accel m/s^2: p1 {np.quantile(a,.01):.1f} p99 {np.quantile(a,.99):.1f} share |a|>10: {np.mean(np.abs(a)>10):.4f}; share |a|>20 {np.mean(np.abs(a)>20):.4f}')
j=np.concatenate(jit); print(f'path/displacement over 0.5s (1.0 = perfectly smooth) among moving detected windows: median {np.median(j):.3f} p90 {np.quantile(j,.9):.3f}')
l=np.concatenate(lin); print(f'extrapolated stretches: second difference |x(t+1)-2x(t)+x(t-1)| median {np.median(l):.4f} m  p90 {np.quantile(l,.9):.4f} m  (0 = constant velocity)')
print('share of x values with <=2 decimals', np.mean(dec))
