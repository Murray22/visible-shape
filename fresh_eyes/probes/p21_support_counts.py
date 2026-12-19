"""PROBE 21: supporting counts for candidate designs: game_state distribution of possession events (and team-matches with >=20 events in each of
winning/losing), xshot/xloss fill on engagements, possession_loss counts & counter_press/recovery_press counts, turnovers by third."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import csv, collections, numpy as np
gs=collections.Counter(); tm=collections.defaultdict(collections.Counter); fill=collections.Counter(); neng=0; endt=collections.Counter(); sub=collections.Counter()
for mid in match_ids():
    m=match_json(mid)
    with open(f'{SRC}/matches/{mid}/{mid}_dynamic_events.csv') as f:
        for r in csv.DictReader(f):
            t=r['event_type']
            if t=='player_possession':
                gs[r['game_state']]+=1; tm[(mid,r['team_id'])][r['game_state']]+=1
                if r['end_type']=='possession_loss': endt[r['third_start']]+=1
            if t=='on_ball_engagement':
                neng+=1
                for c in ('xshot_player_possession_max','xloss_player_possession_max','xshot_player_possession_end'):
                    fill[c]+= r[c]!=''
                sub[r['event_subtype']]+=1
print('game_state of possession events',dict(gs))
both=sum(1 for c in tm.values() if c['winning']>=20 and c['losing']>=20); lead=sum(1 for c in tm.values() if c['winning']>=20); trail=sum(1 for c in tm.values() if c['losing']>=20)
print('team-matches',len(tm),' with >=20 possessions leading:',lead,' trailing:',trail,' both:',both)
print('engagements',neng,'fill',{k:round(v/neng,3) for k,v in fill.items()})
print('possession_loss by third where possession started',dict(endt))
