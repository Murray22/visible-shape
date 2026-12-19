"""PROBE 23 (phase 2, checks of draft numbers; descriptive only, no model fit):
(a) at the draft's snapshot frame (release_frame - 5) re-derive passer/receiver/ball detected counts and, for the opponent that
    DEFINES corridor clearance and the nearest defender to the passer, whether that opponent is detected or extrapolated;
    detected opponents per snapshot.
(b) timing of the vendor score: peak_passing_option_frame relative to release_frame for the line-break options in the draft's episodes.
(c) confound existence: corr(clearance, lane length) and mean lane length, selected vs rejected (descriptive means, not a model).
Inputs: draft's outputs/episodes.csv and outputs/corridor.csv (gitignored derived files), raw tracking via fresh_eyes caches."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import csv, numpy as np, pandas as pd
# ROOT (repo root, from common.py's own location) comes from `from common import *`
ep=pd.read_csv(f'{ROOT}/outputs/episodes.csv'); co=pd.read_csv(f'{ROOT}/outputs/corridor.csv')
print('episodes',len(ep),'corridor rows',len(co))
def seg(px,py,ax,ay,bx,by):
    vx,vy=bx-ax,by-ay; L=vx*vx+vy*vy
    t=np.clip(((px-ax)*vx+(py-ay)*vy)/L,0,1) if L>0 else 0
    return np.hypot(px-(ax+t*vx),py-(ay+t*vy))
res=dict(n=0,passer=0,receiver=0,ball=0,lane_def_det=0,near_def_det=0,ndet_opp=[],lane_def_nodet=0,both=0,clear_ext=[],clear_det=[])
rows=[]
for mid,g in ep.groupby('match_id'):
    d=dense(mid); idx={f:i for i,f in enumerate(d['frames'])}; pc={p:j for j,p in enumerate(d['pids'])}
    m=match_json(mid); team={p['id']:p['team_id'] for p in m['players']}
    for r in g.itertuples():
        if pd.isna(r.release_frame): continue
        f=int(r.release_frame)-5
        if f not in idx or int(r.passer_id) not in pc or int(r.receiver_id) not in pc: continue
        i=idx[f]; pj=pc[int(r.passer_id)]; rj=pc[int(r.receiver_id)]
        if d['D'][i,pj]<0 or d['D'][i,rj]<0: continue
        atk=team[int(r.passer_id)]
        opp=[j for j,p in enumerate(d['pids']) if team[int(p)]!=atk and d['D'][i,j]>=0 and np.isfinite(d['X'][i,j])]
        if len(opp)<8: continue
        px,py=d['X'][i,pj],d['Y'][i,pj]; rx,ry=d['X'][i,rj],d['Y'][i,rj]
        dl=[seg(d['X'][i,j],d['Y'][i,j],px,py,rx,ry) for j in opp]; dn=[np.hypot(d['X'][i,j]-px,d['Y'][i,j]-py) for j in opp]
        jl=opp[int(np.argmin(dl))]; jn=opp[int(np.argmin(dn))]
        res['n']+=1; res['passer']+=d['D'][i,pj]==1; res['receiver']+=d['D'][i,rj]==1; res['ball']+=d['balldet'][i]==1
        res['lane_def_det']+=d['D'][i,jl]==1; res['near_def_det']+=d['D'][i,jn]==1; res['ndet_opp'].append(sum(d['D'][i,j]==1 for j in opp))
        (res['clear_det'] if d['D'][i,jl]==1 else res['clear_ext']).append((r.decision_id,min(dl),bool(r.selected_line_break)))
        rows.append((r.decision_id,int(d['D'][i,jl]==1),int(d['D'][i,pj]==1 and d['D'][i,rj]==1)))
n=res['n']
print(f'(a) snapshots re-derived n={n}: passer detected {res["passer"]/n:.3f} ({res["passer"]}), receiver detected {res["receiver"]/n:.3f} ({res["receiver"]}), ball detected {res["ball"]/n:.3f}')
print(f'    lane-defining opponent detected {res["lane_def_det"]/n:.3f}; nearest-to-passer opponent detected {res["near_def_det"]/n:.3f}; detected opponents per snapshot mean {np.mean(res["ndet_opp"]):.1f} (of ~10 listed), share of snapshots with all passer+receiver+lane-defender detected {np.mean([r[1]*r[2] for r in rows]):.3f}')
ce=np.array([x[1] for x in res['clear_ext']]); cd=np.array([x[1] for x in res['clear_det']])
print(f'    clearance when lane-defining opponent is extrapolated: n={len(ce)} mean {ce.mean():.2f} m ; when detected: n={len(cd)} mean {cd.mean():.2f} m')
# (b) timing of vendor score
tot=[];
for mid,g in ep.groupby('match_id'):
    ev=pd.read_csv(f'{SRC}/matches/{mid}/{mid}_dynamic_events.csv',low_memory=False,usecols=['event_type','associated_player_possession_event_id','first_line_break','peak_passing_option_frame','frame_start','frame_end','passing_option_score'])
    ev=ev[ev.event_type=='passing_option'].copy(); ev['decision_id']=f'{mid}_'+ev.associated_player_possession_event_id.astype(str)
    ev=ev[ev.first_line_break.astype(str).str.lower()=='true']
    mg=ev.merge(g[['decision_id','release_frame']],on='decision_id')
    tot.append((mg.release_frame-mg.peak_passing_option_frame).dropna().to_numpy())
t=np.concatenate(tot)/10
print(f'(b) release minus vendor peak_passing_option_frame (s), line-break options: n={len(t)} median {np.median(t):.2f} p10 {np.quantile(t,.1):.2f} p90 {np.quantile(t,.9):.2f}; share where peak is later than the -0.5 s snapshot: {np.mean(t<0.5):.3f}')
# (c)
print(f'(c) corr(corridor_clearance_m, lane_length_m) = {co.corridor_clearance_m.corr(co.lane_length_m):.2f}; corr(clearance, receiver_separation_m) = {co.corridor_clearance_m.corr(co.receiver_separation_m):.2f}')
print('    mean lane_length_m: selected %.1f rejected %.1f'%(co[co.selected_line_break].lane_length_m.mean(),co[~co.selected_line_break].lane_length_m.mean()))
print('    mean corridor_clearance_m by lane-length tercile:',co.groupby(pd.qcut(co.lane_length_m,3)).corridor_clearance_m.mean().round(2).tolist())
