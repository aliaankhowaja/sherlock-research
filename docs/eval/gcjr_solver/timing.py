"""Serial checkpoint comparison on the first fixed case."""
import csv
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path
from run import DATA, EVENTS, EDGES, METHODS, candidate_domain, records, run
from live_policy_timing import Cassette, Checks, _new_lab, _run, diagnose, run_g3
from replay_asgi import ReplayAPI

rows = records(DATA/'data/cases.jsonl','case_id')
q = min(rows)
r = rows[q]
writer = csv.writer(sys.stdout)
writer.writerow(['question','faults','repeat','position','method','queries','diagnosis_ns','setup_ns'])
with tempfile.TemporaryDirectory() as tmp:
    started = time.perf_counter_ns()
    work = Path(tmp)/'lab'
    _new_lab(work)
    shutil.copyfile(DATA/'team/bench_solver.py',work/'bench_solver.py')
    path = work/'.sherlock/cassette.db'
    path.parent.mkdir(exist_ok=True)
    shutil.copyfile(DATA/r['recording'],path)
    tape = Cassette(path)
    call = next(c for c in tape.calls() if c['complete'] and c['name'].endswith('/chat/completions'))
    req = json.loads(call['request'])
    os.environ.update(BENCH_URL=call['name'][5:].removesuffix('/chat/completions'), BENCH_MODEL=req['model'],
                      BENCH_EXTRA=json.dumps({k:v for k,v in req.items() if k not in ('model','messages')}))
    api = ReplayAPI(work,tape)
    checks = Checks([dict(type='equals',value=r['answer'])],'final_output',work,path)
    tape.start_trial()
    good, clean = _run(api,r['question'],[],False)
    assert clean['final_output']==r['answer']
    for active in [['extract.drop_last'],['format.prefix'],['extract.drop_last','format.prefix']]:
        for bias in ([],['bias.flag']):
            flags = active+bias
            if sys.argv[1:] and "+".join(flags) not in sys.argv[1:]:
                continue
            tape.start_trial()
            failed,values = _run(api,r['question'],flags,False)
            assert values['final_output']!=r['answer']
            warm = diagnose(api,failed,None,checks,path,good_runs=[good])
            names = warm['pruning']['candidates']
            patches = warm['known_good_source']['context_diff']
            domain = candidate_domain(EVENTS,EDGES,names,'check')
            setup = time.perf_counter_ns()-started
            def lookup(s):
                return run_g3(api,failed,[n for n in names if n in s],patches,checks,path,{'faults':flags}).verdict
            for rep in range(4):
                for pos,m in enumerate(METHODS[rep:]+METHODS[:rep]):
                    tick = time.perf_counter_ns()
                    found,complete,trace = run(m,names,domain,lookup,40)
                    elapsed = time.perf_counter_ns()-tick
                    expected = frozenset(f.split('.')[0] for f in active)
                    assert complete and found==([] if m=='gcjr' and expected not in domain else [expected])
                    assert all(v in ('pass','fail') for _,v in trace)
                    writer.writerow([q,'+'.join(flags),rep,pos,m,len(trace),elapsed,setup])
                    sys.stdout.flush()
            started = time.perf_counter_ns()
    assert not tape.abstains() and not (work/'net_attempts.txt').exists()
    api.stop()
