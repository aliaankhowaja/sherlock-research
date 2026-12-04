"""Explicit larger-alternative and partial-observation fixed controls."""
import argparse,hashlib,json
from pathlib import Path
from execution_gold import DESIGN,powerset
from final_comparison import METHODS,trial,read
from gcjr_graph import Event,candidate_domain

PATH=DESIGN.parent/'additional-controls'
SPECS=[
 ('disjoint_pairs', [['a','b'],['c','d']], [],None,None),
 ('shared_pairs',[['a','b'],['a','c']],[],None,None),
 ('mixed_alternatives',[['a'],['b','c']],[],None,None),
 ('same_agent_pair',[['a','b']],[], 'same_agent',None),
 ('sequential_pair',[['a','b']],[], 'sequential',None),
 ('necessary_triple',[['a','b','c']],[],None,None),
 ('nonmonotone_alternative',[['a'],['c','d']],['b'],None,None),
 ('missing_singleton',[['a','b']],[],None,['a']),
 ('dominated_unknown',[['a']],[],None,['a','b']),
]


def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['freeze','run']);p.add_argument('--out',type=Path);args=p.parse_args()
    if args.action=='freeze':
        PATH.mkdir(exist_ok=False)
        (PATH/'manifest.json').write_text(json.dumps(SPECS,indent=2)+'\n')
        (PATH/'protocol.txt').write_text('Fixed finite algorithm controls, not workflow applications. Four active candidates plus one irrelevant. All subsets, both budgets 3/10/40/full, all five policies in canonical order. No significance tests. In nonmonotone_alternative, b blocks only the a branch; c+d remain an alternative. Missing verdicts stay unknown. GCJR published-rule comparison marks partial tables unsupported. Unknown superset a+b dominated by observed passing a does not prevent exact identification. Run twice; retain every result. Frozen before new control diagnosis.\n')
        import datetime
        (PATH/'freeze.json').write_text(json.dumps({'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sha256':{name:hashlib.sha256((PATH/name).read_bytes()).hexdigest() for name in ('manifest.json','protocol.txt')}},indent=2)+'\n');return
    for name,h in json.loads((PATH/'freeze.json').read_text())['sha256'].items():assert hashlib.sha256((PATH/name).read_bytes()).hexdigest()==h
    args.out.mkdir(parents=True,exist_ok=False)
    with (args.out/'trials.jsonl').open('w') as f,(args.out/'outcomes.jsonl').open('w') as outcomes:
        for name,branches,block,graph,missing in json.loads((PATH/'manifest.json').read_text()):
            names=['a','b','c','d','irrelevant']
            events=[Event(v,'same' if graph=='same_agent' and v in ('a','b') else v,v) for v in names+['out']]
            edges=[(v,'out') for v in names[:-1]]+([('a','b')] if graph=='sequential' else [])
            domain=candidate_domain(events,edges,names,'out')
            table={}
            for s in powerset(names):
                passing=any(set(b)<=s and not(i==0 and set(block)&s) for i,b in enumerate(branches))
                verdict='unknown' if missing is not None and s==frozenset(missing) else 'pass' if passing else 'fail'
                table[s]=verdict;outcomes.write(json.dumps({'case':name,'subset':sorted(s),'verdict':verdict})+'\n')
            case={'id':name,'suite':'additional_algorithm_controls','candidates':names}
            for cap in (3,10,40,'full'):
                for method in METHODS:
                    r=trial(case,'shared_boolean',table,domain,'unknown' not in table.values(),names,method,cap)
                    f.write(json.dumps(r,sort_keys=True)+'\n')

if __name__=='__main__':main()
