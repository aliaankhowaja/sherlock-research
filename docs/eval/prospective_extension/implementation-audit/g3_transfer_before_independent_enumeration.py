"""Production G3 integration on prospectively selected holdout-study pilot cases."""
import argparse
import json
import os
from pathlib import Path
import time

from sampled_transfer import BASE, gold, verify
from final_comparison import read, METHODS
from execution_gold import powerset, family_bounds, audit_certificate
from evidence_search import direct_search
from gcjr_graph import Event,candidate_domain,search as gcjr
from sherlock.search import search,Budget
from sherlock.g3 import run_g3,Verdict
from sherlock.checks import Checks
from sherlock.cassette import Cassette


def policy(method,names,domain,oracle):
    if method=='gcjr_reimplementation':
        found,complete,_=gcjr(domain,lambda s:oracle(s).verdict)
    elif method=='sherlock_production':
        r=search(names,oracle,None,Budget(max_trials=2**len(names)-1,max_size=len(names)))
        found=r.minimal_sets;complete=r.complete
    elif method=='sherlock_direct':
        found,complete,_=direct_search(len(names),lambda m:oracle([v for i,v in enumerate(names) if m>>i&1]).verdict,2**len(names)-1)
        found=[[v for i,v in enumerate(names) if m>>i&1] for m in found]
    else:
        subsets=powerset(names)[1:] if method=='exhaustive' else [frozenset([v]) for v in names]
        table={s:'unknown' for s in powerset(names)};table[frozenset()]='fail'
        for s in subsets:
            v=oracle(s).verdict;table[s]='unknown' if v=='abstain' else v
        bounds=family_bounds(table);found=bounds['guaranteed'];complete=bounds['identified'] if method=='exhaustive' else False
    return sorted(sorted(s) for s in found),complete


def main():
    p=argparse.ArgumentParser();p.add_argument('--case',required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    verify(BASE)
    case=next(c for c in read(BASE/'pilot-manifest.jsonl') if c['id']==args.case)
    if not args.case.endswith('/0000'):raise ValueError('only prospectively selected integration cases')
    records,tables,ledger=gold(case);reference=ledger['reference']
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=False)
    (out/'case.json').write_text(json.dumps(case));(out/'reference.json').write_text(json.dumps(reference))
    os.environ['SHERLOCK_TRANSFER_CASE']=str(out/'case.json');os.environ['SHERLOCK_TRANSFER_REFERENCE']=str(out/'reference.json')
    team=Path(__file__).with_name('g3_transfer_team.py').resolve()
    tape_path=out/'cassette.db';tape=Cassette(tape_path)
    from replay_asgi import ReplayAPI
    client=ReplayAPI(out,tape,graphs={'transfer':str(team)+':graph'})
    checks=Checks([{'type':'equals','value':reference['output']}],'final_output',out,out/'checks.yaml')
    domain=candidate_domain([Event(**e) for e in case['events']],case['edges'],case['candidates'],'out')
    summary={'case':case['id'],'checks':0,'mismatches':0,'trials':0,'model_calls':0,'tokens':0}
    try:
        def run(context):
            tid=client.request('POST','/threads',{'metadata':{'graph_id':'transfer'}})['thread_id']
            result=client.request('POST',f'/threads/{tid}/runs/wait',{'assistant_id':'transfer','input':{'input_value':case['input_value']},'context':context,'durability':'sync'})
            return tid,result
        with (out/'checks.jsonl').open('w') as log,(out/'timing.jsonl').open('w') as timing:
            for op in ('configuration','message'):
                setup=time.perf_counter_ns()
                _,good=run({'faults':[],'restored':[],'operator':op})
                context={'faults':case['faults'],'restored':[],'operator':op}
                failed,bad=run(context);setup_ns=time.perf_counter_ns()-setup
                assert good['final_output']==reference['output'] and bad['final_output']!=reference['output']
                patches={v:({'faults':{'$remove':[v]}} if op=='configuration' else {'restored':{'$add':[v]}}) for v in case['candidates']}
                before=client.request('POST',f'/threads/{failed}/history',{'limit':1000})
                def fork(subset):return run_g3(client,failed,list(subset),patches,checks,tape_path,context)
                for subset in powerset(case['candidates'])[1:]:
                    result=fork(subset);expected=tables[op][subset]
                    actual_output=None
                    if result.fork_thread:
                        hist=client.request('POST',f'/threads/{result.fork_thread}/history',{'limit':1000})
                        actual_output=hist[0]['values'].get('final_output')
                    expected_output=next(r['output'] for r in records if r['operator']==op and frozenset(r['subset'])==subset)
                    match=result.verdict==expected and actual_output==expected_output
                    summary['checks']+=1;summary['mismatches']+=not match
                    log.write(json.dumps({'case':case['id'],'operator':op,'subset':sorted(subset),'gold_verdict':expected,'gold_output':expected_output,
                                          'actual_output':actual_output,'match':match,'g3':result.to_dict()},sort_keys=True)+'\n');log.flush()
                for method in METHODS:policy(method,case['candidates'],domain,fork)
                for repeat in range(3):
                    methods=METHODS[repeat:]+METHODS[:repeat]
                    if repeat%2:methods=list(reversed(methods))
                    for position,method in enumerate(methods):
                        observations={frozenset():'fail'};queries=[];oracle_ns=0
                        def measured(subset):
                            nonlocal oracle_ns
                            start=time.perf_counter_ns();r=fork(subset);oracle_ns+=time.perf_counter_ns()-start
                            verdict='unknown' if r.verdict=='abstain' else r.verdict
                            observations[frozenset(subset)]=verdict;queries.append({'subset':sorted(subset),'verdict':verdict,'reason':r.reason})
                            return r
                        start=time.perf_counter_ns();found,complete=policy(method,case['candidates'],domain,measured);elapsed=time.perf_counter_ns()-start
                        audit=audit_certificate(case['candidates'],observations,found,complete,domain if method=='gcjr_reimplementation' else None)
                        row={'case':case['id'],'operator':op,'method':method,'repeat':repeat,'position':position,'returned':found,
                             'raw_complete':complete,'audit':audit,'exact':found==ledger['gold'][op]['exact_family'],'queries':queries,
                             'executions':len(queries),'elapsed_ns':elapsed,'oracle_ns':oracle_ns,'search_only_ns':elapsed-oracle_ns,
                             'shared_setup_ns':setup_ns,'end_to_end_with_shared_setup_ns':elapsed+setup_ns,'model_calls':0,'tokens':0}
                        timing.write(json.dumps(row,sort_keys=True)+'\n');timing.flush();summary['trials']+=1
                after=client.request('POST',f'/threads/{failed}/history',{'limit':1000})
                assert before==after,'G3 modified original execution'
        assert not (out/'net_attempts.txt').exists()
        summary['network_attempts']=0
    finally:
        client.stop()
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if summary['mismatches']:raise SystemExit(1)
    print(json.dumps(summary))

if __name__=='__main__':main()
