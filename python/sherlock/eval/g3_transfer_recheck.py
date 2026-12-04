"""Fresh-process repetition of G3 subset checks, without timing or policy changes."""
import argparse
import json
import os
from pathlib import Path

from sampled_transfer import gold
from final_comparison import read
from execution_gold import powerset
from sherlock.cassette import Cassette
from sherlock.checks import Checks
from sherlock.g3 import run_g3


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--original',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();original=args.original.resolve();out=args.out.resolve();out.mkdir(parents=True,exist_ok=False)
    case=json.loads((original/'case.json').read_text());records,tables,ledger=gold(case)
    reference=ledger['reference']
    assert reference==json.loads((original/'reference.json').read_text())
    (out/'case.json').write_text(json.dumps(case));(out/'reference.json').write_text(json.dumps(reference))
    os.environ['SHERLOCK_TRANSFER_CASE']=str(out/'case.json');os.environ['SHERLOCK_TRANSFER_REFERENCE']=str(out/'reference.json')
    from replay_asgi import ReplayAPI
    tape_path=out/'cassette.db';tape=Cassette(tape_path)
    client=ReplayAPI(out,tape,graphs={'transfer':str(Path(__file__).with_name('g3_transfer_team.py').resolve())+':graph'})
    checks=Checks([{'type':'equals','value':reference['output']}],'final_output',out,out/'checks.yaml')
    expected={(r['operator'],frozenset(r['subset'])):r for r in read(original/'checks.jsonl')}
    count=0;failures=0
    try:
        with (out/'checks.jsonl').open('w') as log:
            for op in ('configuration','message'):
                context={'faults':case['faults'],'restored':[],'operator':op}
                tid=client.request('POST','/threads',{'metadata':{'graph_id':'transfer'}})['thread_id']
                failed=client.request('POST',f'/threads/{tid}/runs/wait',{'assistant_id':'transfer','input':{'input_value':case['input_value']},'context':context,'durability':'sync'})
                assert failed['final_output']!=reference['output']
                before=client.request('POST',f'/threads/{tid}/history',{'limit':1000})
                patches={v:({'faults':{'$remove':[v]}} if op=='configuration' else {'restored':{'$add':[v]}}) for v in case['candidates']}
                for subset in powerset(case['candidates'])[1:]:
                    result=run_g3(client,tid,sorted(subset),patches,checks,tape_path,context)
                    actual=None
                    if result.fork_thread:
                        history=client.request('POST',f'/threads/{result.fork_thread}/history',{'limit':1000})
                        actual=history[0]['values'].get('final_output')
                    first=expected[op,subset]
                    matched=(result.verdict==tables[op][subset]==first['g3']['verdict'] and actual==first['actual_output']==first['gold_output'])
                    failures+=not matched;count+=1
                    log.write(json.dumps({'case':case['id'],'operator':op,'subset':sorted(subset),'match':matched,
                                          'output':actual,'verdict':result.verdict,'evidence':result.evidence},sort_keys=True)+'\n');log.flush()
                assert before==client.request('POST',f'/threads/{tid}/history',{'limit':1000})
        assert not (out/'net_attempts.txt').exists()
    finally:client.stop()
    summary={'case':case['id'],'subset_checks':count,'mismatches':failures,'fresh_process_repeat':True,'original_thread_unchanged':True,'network_attempts':0}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))
    if failures:raise SystemExit(1)

if __name__=='__main__':main()
