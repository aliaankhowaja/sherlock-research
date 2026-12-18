"""Validate balanced checkpoint blocks, optionally recover from saved partial files."""
import csv
import gzip
import json
import statistics
import sys
from collections import defaultdict
from run import HERE, METHODS, records, DATA

def blocks(path):
    result=defaultdict(list)
    with path.open() as f:
        for row in csv.DictReader(f):
            result[row['faults']].append(row)
    return result

path=HERE/'timing.csv'
if '--recover' in sys.argv:
    retained={k:v for k,v in blocks(HERE/'timing-interrupted.csv').items() if len(v)==16}
    resumed=blocks(HERE/'timing-resumed.csv')
    assert not retained.keys() & resumed.keys()
    cells=retained|resumed
else:
    cells=blocks(path)
q=min(records(DATA/'data/cases.jsonl','case_id'))
expected={(r['condition'],r['method']):r['queries'] for r in map(json.loads,gzip.open(HERE/'run.jsonl.gz'))
          if r['question']==q and r['cap']==40}
assert len(cells)==6 and len(expected)==24
costs=defaultdict(list)
for c,rows in cells.items():
    schedule=set()
    for r in rows:
        m=r['method']
        rep,pos=int(r['repeat']),int(r['position'])
        assert m==METHODS[(rep+pos)%4] and r['question']==q and int(r['queries'])==expected[c,m]
        assert int(r['diagnosis_ns'])>0 and int(r['setup_ns'])>0
        schedule.add((rep,pos))
        costs[m].append(int(r['diagnosis_ns'])/1e9)
    assert len(rows)==16 and schedule=={(rep,pos) for rep in range(4) for pos in range(4)}
if '--recover' in sys.argv:
    with path.open('w') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        for block in cells.values():
            writer.writerows(block)
with (HERE/'timing-summary.md').open('w') as f:
    print('# Secondary checkpoint timing\n',file=f)
    print('Question 000, all six conditions, four cyclic method orders, 96 full-budget diagnoses. Each method occupied each position once per condition. One worker used the in-memory LangGraph API over ASGI, exact-match replay and a private cassette copy. Setup includes clean and failed observations and an untimed warm diagnosis supplying candidate order and patches. Each measured interval covers policy invocation, G3 checkpoint forks, suffix execution, verdict checking and return. All timed verdicts were known. Costs describe this recording and transport only. GCJR certified the smaller graph domain.\n',file=f)
    print('| Policy | Diagnoses | Total queries | Mean diagnosis (s) |\n|---|---:|---:|---:|',file=f)
    for m in METHODS:
        print(f'| {m} | {len(costs[m])} | {4*sum(n for (c,k),n in expected.items() if k==m)} | {statistics.mean(costs[m]):.3f} |',file=f)
