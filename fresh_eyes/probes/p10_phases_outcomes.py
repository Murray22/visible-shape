"""PROBE 10: phases_of_play: counts, phase types, shot/goal base rates per possession phase; goals from match.json;
teams and team-matches; flags in events (fully_extrapolated, is_*_matched)."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import csv, collections, numpy as np
ph=collections.Counter(); shot=collections.Counter(); goal=collections.Counter(); dur=collections.defaultdict(list)
nph=0; teams=collections.Counter(); goals=0; tm=[]
ntp=0
for mid in match_ids():
    m=match_json(mid); goals+=m['home_team_score']+m['away_team_score']
    teams[m['home_team']['name']]+=1; teams[m['away_team']['name']]+=1
    with open(f'{SRC}/matches/{mid}/{mid}_phases_of_play.csv') as f:
        for r in csv.DictReader(f):
            nph+=1; t=r['team_in_possession_phase_type']; ph[t]+=1
            shot[t]+= r['team_possession_lead_to_shot']=='True'; goal[t]+= r['team_possession_lead_to_goal']=='True'
            dur[t].append(float(r['duration']))
print('matches',len(match_ids()),'goals total',goals,'(per match %.2f)'%(goals/len(match_ids())))
print('teams',len(teams), dict(teams))
print('n phases',nph)
print('phase_type: n, shot_rate, goal_rate, median duration s, out-of-possession counterpart')
for t,n in ph.most_common(): print(' ',t,n,'%.3f %.4f %.1f'%(shot[t]/n,goal[t]/n,np.median(dur[t])))
tot_shots=sum(shot.values()); tot_goal=sum(goal.values()); print('phases leading to shot',tot_shots,'goal',tot_goal)
# defending view: out of possession phase type -> shots conceded
sc=collections.Counter(); n_=collections.Counter(); gc=collections.Counter()
ex=collections.Counter(); N=0; matched=collections.Counter()
for mid in match_ids():
    with open(f'{SRC}/matches/{mid}/{mid}_phases_of_play.csv') as f:
        for r in csv.DictReader(f):
            t=r['team_out_of_possession_phase_type']; n_[t]+=1; sc[t]+=r['team_possession_lead_to_shot']=='True'; gc[t]+=r['team_possession_lead_to_goal']=='True'
    with open(f'{SRC}/matches/{mid}/{mid}_dynamic_events.csv') as f:
        for r in csv.DictReader(f):
            N+=1; ex[r['event_type'],r['fully_extrapolated']]+=1
            if r['event_type']=='player_possession':
                matched[('start',r['is_player_possession_start_matched'])]+=1; matched[('end',r['is_player_possession_end_matched'])]+=1
print('\nDEFENDING phase type (team out of possession): n phases, shots conceded rate, goals conceded rate')
for t,n in n_.most_common(): print(' ',t,n,'%.3f %.4f'%(sc[t]/n,gc[t]/n))
print('\nevents fully_extrapolated by type:',dict(ex))
print('player_possession start/end matched flags:',dict(matched))
