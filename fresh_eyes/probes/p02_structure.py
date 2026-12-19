"""PROBE 02: per-match structure of tracking from caches + match.json: frames with data, periods, ball fill,
players/frame, detected share, coordinate ranges, pitch size, lineup sizes."""
import os,sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np
print('mid  nframes  withdata first..last  per1(start-end) per2  ball_xy% ball_det%  nplyr/frm  det%(of listed)  xmin xmax ymin ymax  pitch  nplayers_json  lineup_minutes>0')
for mid in match_ids():
    z=np.load(f'{CACHE}/{mid}.npz'); fr=z['fr']; pl=z['pl']
    m=match_json(mid)
    has=fr[:,2]>0
    f=fr[has]
    per=[(int(fr[(fr[:,2]==p),0].min()),int(fr[(fr[:,2]==p),0].max())) for p in (1,2) if (fr[:,2]==p).any()]
    ballxy=np.isfinite(f[:,3]).mean(); balldet=(f[:,6]==1).mean()
    n_per_frame=f[:,9].mean()
    det=(pl[:,4]==1).mean()
    x=pl[:,2];y=pl[:,3]
    print(mid, len(fr), int(has.sum()), int(fr[has,0].min()),int(fr[has,0].max()), per, f'{ballxy:.3f} {balldet:.3f} {n_per_frame:.1f} {det:.3f}',
          f'{np.nanmin(x):.1f} {np.nanmax(x):.1f} {np.nanmin(y):.1f} {np.nanmax(y):.1f}', m['pitch_length'],m['pitch_width'], len(m['players']),
          sum(1 for p in m['players'] if p['playing_time'] and (p['playing_time'].get('total') or {}).get('minutes_played',0)>0) if False else '')
# non-data frame gaps
mid=match_ids()[0]; z=np.load(f'{CACHE}/{mid}.npz'); fr=z['fr']
print('frame idx contiguous?', np.all(np.diff(fr[:,0])==1))
print('example player_data entry keys: is_detected values', np.unique(z['pl'][:,4]))
print('match.json periods example', match_json(mid)['match_periods'])
print('playing_time example', match_json(mid)['players'][0]['playing_time'], match_json(mid)['players'][0]['player_role'])
