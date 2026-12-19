"""PROBE 19: the committed body-pose sample (one 12.3 s phase, match 1925299): player entries with joints, detected flag, joint error."""
import os,sys,gzip,json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np
n=0; withj=0; det=0; detj=0; err=[]; frames=0; nj=[]
with gzip.open(f'{SRC}/bodypose/sample_1925299_phase406.jsonl.gz','rt') as f:
    for line in f:
        d=json.loads(line); frames+=1
        for p in d['player_data']:
            n+=1; det+= p.get('is_detected') is True or p.get('is_detected')==1
            j=p.get('joints')
            if j:
                withj+=1; detj+= bool(p.get('is_detected')); nj.append(len(j)); err+= [v['p90_mae_cm'] for v in j.values() if v and v.get('p90_mae_cm') is not None]
print('pose frames',frames,'player entries',n,'with joints',withj,'(%.3f)'%(withj/n),'detected flag true',det,'joints present & detected',detj)
print('joints per player entry (median)',np.median(nj),' p90_mae_cm median %.1f p90 %.1f p99 %.1f'%(np.median(err),np.quantile(err,.9),np.quantile(err,.99)))
