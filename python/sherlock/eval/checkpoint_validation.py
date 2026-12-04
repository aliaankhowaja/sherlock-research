"""Separately implemented LangGraph full and checkpoint execution validation."""
import argparse
import json
from pathlib import Path
from typing import TypedDict
from uuid import uuid4

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from execution_gold import DESIGN, powerset
from final_comparison import read, verify_design


class State(TypedDict, total=False):
    a: object
    b: object
    c: object
    irrelevant: object
    restored: list[str]
    operator: str
    clean: bool
    result: dict


def build(case, reference):
    family=case['family'];inp=case['input']
    def event(name):
        def run(state):
            broken=(name in case['faults'] and not state.get('clean',False)
                    and not (state['operator']=='configuration' and name in state['restored']))
            if name=='irrelevant':value=99
            elif family=='parallel':
                if name=='a':value=2*inp['x']
                elif name=='b':value=inp['y']+1
                else:value=inp['x']+inp['y']
                if broken:value+=1
            elif family=='sequential':
                if name=='a':value=inp['x']+1
                elif name=='b':value=2*state['a']
                else:value=state['b']+inp['y']
                if broken:value+=1
            else:
                if name=='a':value='other' if broken else inp['sku']
                elif name=='b':value=inp['quantity']+int(broken)
                else:value=2+int(broken)
            if state['operator']=='message' and name in state['restored']:
                value=reference['state'][name]
            return {name:value}
        return run
    def finish(state):
        request=json.dumps({n:state[n] for n in ('a','b','c')},sort_keys=True)
        if case['missing_request'] and not state.get('clean',False) and request!=reference['request']:
            return {'result':{'verdict':'unknown','output':None,'request':request}}
        if family=='parallel':
            output=state['a']+state['b']+state['c']
            target=3*inp['x']+2*inp['y']+1
        elif family=='sequential':
            output=state['c'];target=2*(inp['x']+1)+inp['y']
        else:
            prices={'widget':7,'other':11}
            output={'total':prices[state['a']]*state['b']+state['c']}
            target={'total':7*inp['quantity']+2}
        return {'result':{'verdict':'pass' if output==target else 'fail','output':output,'request':request}}
    graph=StateGraph(State)
    for name in case['candidates']:graph.add_node(name,event(name))
    graph.add_node('out',finish)
    if family=='sequential':
        graph.add_edge(START,'a');graph.add_edge('a','b');graph.add_edge('b','c');graph.add_edge('c','irrelevant');graph.add_edge('irrelevant','out')
    else:
        for name in case['candidates']:graph.add_edge(START,name)
        graph.add_edge(case['candidates'],'out')
    graph.add_edge('out',END)
    return graph.compile(checkpointer=InMemorySaver())


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);parser.add_argument('--gold',type=Path,default=DESIGN.parent/'gold/run1');args=parser.parse_args()
    verify_design();args.out.mkdir(parents=True,exist_ok=False)
    logs=read(args.gold/'executions.jsonl')
    ledger={r['case']:r for r in read(args.gold/'ledger.jsonl')}
    failures=0;count=0
    with (args.out/'checks.jsonl').open('w') as out:
        for case in read(DESIGN/'manifest.jsonl'):
            reference=ledger[case['id']]['reference'];graph=build(case,reference)
            clean=graph.invoke({'restored':[],'operator':'configuration','clean':True},{'configurable':{'thread_id':str(uuid4())}})
            assert clean['result']['output']==reference['output'] and clean['result']['verdict']=='pass'
            for op in ('configuration','message'):
                config={'configurable':{'thread_id':str(uuid4())}}
                baseline=graph.invoke({'restored':[],'operator':op,'clean':False},config)
                history=list(graph.get_state_history(config))
                expected={frozenset(r['subset']):r for r in logs if r['case']==case['id'] and r['operator']==op}
                for subset in powerset(case['candidates']):
                    full=graph.invoke({'restored':sorted(subset),'operator':op,'clean':False},{'configurable':{'thread_id':str(uuid4())}})['result']
                    if subset:
                        # Latest checkpoint preceding every selected event; never reuse
                        # a prefix that already executed an intervention target.
                        ranks={n:i for i,n in enumerate(case['candidates'])}
                        earliest=min(subset,key=ranks.get)
                        snap=next(s for s in history if earliest in s.next)
                        fork_config=graph.update_state(snap.config,{'restored':sorted(subset),'operator':op})
                        fork=graph.invoke(None,fork_config)['result']
                        resumed_at=list(snap.next)
                    else:
                        fork=baseline['result'];resumed_at=[]
                    gold=expected[subset]
                    compare=lambda r:(r['verdict'],r['output'],r['request'])
                    ok=compare(full)==compare(fork)==compare(gold)
                    failures+=not ok;count+=1
                    out.write(json.dumps({'case':case['id'],'operator':op,'subset':sorted(subset),
                                         'resumed_at':resumed_at,'full':full,'checkpoint':fork,
                                         'gold':{k:gold[k] for k in ('verdict','output','request')},'match':ok},sort_keys=True)+'\n')
    (args.out/'summary.json').write_text(json.dumps({'subset_checks':count,'mismatches':failures,'clean_reference_checks':12,'backend':'LangGraph in-memory checkpoint, independent event/check implementation','scope':'authored fixtures, not production Sherlock G3 or solver corpus'},indent=2)+'\n')
    print(count,'checks;',failures,'mismatches')
    if failures:raise SystemExit(1)

if __name__=='__main__':main()
