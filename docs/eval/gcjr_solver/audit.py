"""Independent evidence audit over every Boolean completion of the observed trace."""
import ast
import gzip
import hashlib
import itertools
import json
from collections import Counter
from functools import lru_cache
from run import BASE, DATA, EDGES, HERE

manifest=json.loads((BASE/'inputs.json').read_text())
for name,digest in manifest.items():
    assert hashlib.sha256((DATA/name).read_bytes()).hexdigest()==digest, name
print(len(manifest),'original export hashes verified')

# Read actual per-function input and output fields from the exported team.
tree=ast.parse((DATA/'team/bench_solver.py').read_text())
reads={}
writes={}
for n in tree.body:
    if not isinstance(n,ast.FunctionDef) or not n.args.args or n.args.args[0].arg!='state':
        continue
    stage='format' if n.name=='format_answer' else n.name
    reads[stage]={x.slice.value for x in ast.walk(n) if isinstance(x,ast.Subscript)
                  and isinstance(x.value,ast.Name) and x.value.id=='state'}
    result,=[x for x in ast.walk(n) if isinstance(x,ast.Return)]
    writes[stage]={k.value for k in result.value.keys}
reads['check']={'final_output'}
assert set(EDGES)=={(a,b) for a in writes for b in reads if writes[a]&reads[b]}
print('exported state-field dependencies match policy graph')

@lru_cache(None)
def compatible(space,trace):
    obs=dict(trace)
    missing=[s for s in space if obs.get(s) not in ('pass','fail')]
    families=set()
    for bits in itertools.product((False,True),repeat=len(missing)):
        passes=[s for s in space if obs.get(s)=='pass']+[s for s,b in zip(missing,bits) if b]
        families.add(frozenset(s for s in passes if not any(t<s for t in passes)))
    return families

counts=Counter()
for r in map(json.loads,gzip.open(HERE/'run.jsonl.gz')):
    names=r['candidates']
    if r['method']=='gcjr':
        space=tuple(map(frozenset,r['domain']))
    else:
        space=tuple(frozenset(s) for k in range(1,len(names)+1) for s in itertools.combinations(names,k))
    trace=tuple((frozenset(s),v) for s,v in r['trace'])
    assert all(s in space for s,_ in trace)
    families=compatible(space,trace)
    prediction=frozenset(map(frozenset,r['prediction']))
    assert r['audit']==(families=={prediction})
    assert not r['complete'] or families=={prediction}
    counts[r['method'],r['complete'],r['audit']]+=1
print('Trace-only compatible-family audit passed on',sum(counts.values()),'rows')
for key,n in sorted(counts.items()):
    print(*key,n)
