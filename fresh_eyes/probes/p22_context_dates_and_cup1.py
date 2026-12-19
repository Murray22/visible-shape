"""PROBE 22: match dates/rounds in the data; and keyword tally of Analytics Cup 1.0 submission titles (from the saved official CSV in fresh_eyes/rules)."""
import os,sys,csv,re,collections,io; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
ds=sorted((match_json(m)['date_time'],m,match_json(m)['competition_round']['round_number']) for m in match_ids())
print('first',ds[0],'last',ds[-1]); print('rounds',sorted(set(d[2] for d in ds)))
p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','rules','analytics_cup_1.0_submissions_list_2026-10-09.csv')
txt=''.join(l for l in open(p,encoding='utf-8') if not l.startswith('#'))
rows=list(csv.DictReader(io.StringIO(txt)))
print('Cup 1.0 submissions',len(rows),'finalists',sum(1 for r in rows if r['Finalist']),'honourable',sum(1 for r in rows if r['Honourable Mention']))
kw={'off-ball / run':r'off.?ball|run','pitch control / space':r'pitch control|space|spatial','pressure / defensive':r'pressure|defens|press','xThreat':r'xthreat|expected threat','platform/dashboard/profiling':r'platform|dashboard|profil|report|finder','passing':r'pass','physical / running demands':r'physical|running demands'}
for k,pt in kw.items(): print(' ',k,sum(1 for r in rows if re.search(pt,r['Proposal title'],re.I)))
print(' data used:',collections.Counter(r['Data Used'] for r in rows).most_common(4))
print(' uses Raw Tracking Data:',sum('Raw Tracking' in r['Data Used'] for r in rows),' uses Dynamic Events:',sum('Dynamic' in r['Data Used'] for r in rows),' uses Phases of Play:',sum('Phases' in r['Data Used'] for r in rows))
