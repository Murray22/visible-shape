"""PROBE 24 (descriptive, no model): is the vendor passing_option timing different for the played (targeted) option vs the others?
For the draft's eligible decisions, all passing_option rows: (release_frame - peak_passing_option_frame) in seconds by targeted True/False,
and by first_line_break. If the played option's score is read at a different moment than unplayed options, 'top-scored line break is played 80%' can be partly mechanical."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np, pandas as pd
# ROOT (repo root, from common.py's own location) comes from `from common import *`
ep=pd.read_csv(f'{ROOT}/outputs/episodes.csv')
out=[]
for mid,g in ep.groupby('match_id'):
    ev=pd.read_csv(f'{SRC}/matches/{mid}/{mid}_dynamic_events.csv',low_memory=False,usecols=['event_type','associated_player_possession_event_id','first_line_break','targeted','peak_passing_option_frame','frame_start','frame_end','passing_option_score'])
    ev=ev[ev.event_type=='passing_option'].copy(); ev['decision_id']=f'{mid}_'+ev.associated_player_possession_event_id.astype(str)
    mg=ev.merge(g[['decision_id','release_frame']],on='decision_id')
    mg['lag']=(mg.release_frame-mg.peak_passing_option_frame)/10
    mg['targeted']=mg.targeted.astype(str).str.lower().eq('true'); mg['lb']=mg.first_line_break.astype(str).str.lower().eq('true')
    out.append(mg[['targeted','lb','lag','passing_option_score']])
d=pd.concat(out)
for (t,lb),x in d.groupby(['targeted','lb']):
    x=x.lag.dropna(); print(f'targeted={t!s:5} line_break={lb!s:5} n={len(x):6d} release-minus-peak (s): median {x.median():.2f} p25 {x.quantile(.25):.2f} p75 {x.quantile(.75):.2f}  share peak at/after release-0.5s: {(x<=0.5).mean():.3f}')
