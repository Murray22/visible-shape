"""PROBE 17: do event x/y line up with tracking x/y? For player_possession events, compare event (x_start,y_start) with the tracking
position of that same player at frame_start (only where detected). Per match: slope of event x on tracking x, with and without a sign flip by
attacking_side, residual SD; plus end_type value counts (for whether shots are identifiable)."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import csv, collections, numpy as np
endtypes=collections.Counter(); out=[]
for mid in match_ids():
    d=dense(mid); fr=d['frames']; idx={f:i for i,f in enumerate(fr)}; pcol={p:j for j,p in enumerate(d['pids'])}
    ex=[];tx=[];ey=[];ty=[];side=[]
    with open(f'{SRC}/matches/{mid}/{mid}_dynamic_events.csv') as f:
        for r in csv.DictReader(f):
            if r['event_type']!='player_possession': continue
            endtypes[r['end_type']]+=1
            fs=int(r['frame_start']); pid=int(r['player_id']) if r['player_id'] else None
            if pid not in pcol or fs not in idx or r['x_start']=='' or r['y_start']=='': continue
            i=idx[fs]; j=pcol[pid]
            if d['D'][i,j]!=1: continue
            ex.append(float(r['x_start']));ey.append(float(r['y_start']));tx.append(d['X'][i,j]);ty.append(d['Y'][i,j]);side.append(r['attacking_side'])
    ex,ey,tx,ty=map(np.array,(ex,ey,tx,ty)); side=np.array(side)
    s=np.where(side=='left_to_right',1,-1)
    # event coords in attacking frame? test x_event vs s*tx and vs tx
    res={}
    for nm,t in (('raw',tx),('flipped_by_attacking_side',tx*s)):
        A=np.vstack([t,np.ones_like(t)]).T; coef=np.linalg.lstsq(A,ex,rcond=None)[0]; resid=ex-A@coef
        res[nm]=(coef[0],resid.std(),np.corrcoef(t,ex)[0,1])
    ty2=ty*s; ycoef=np.polyfit(ty2,ey,1)
    err=np.hypot(ex-tx*s, ey-ty2)
    out.append((mid,len(ex),float(np.mean(err>2)),float(ycoef[0])))
    print(mid,'n',len(ex),'x slope(flipped) %.3f  y slope(flipped) %.3f  share of events with |event xy - tracking xy (both flipped by attacking side)| > 2 m: %.3f'%(res['flipped_by_attacking_side'][0],ycoef[0],np.mean(err>2)))
print('possession end_type counts',dict(endtypes))
