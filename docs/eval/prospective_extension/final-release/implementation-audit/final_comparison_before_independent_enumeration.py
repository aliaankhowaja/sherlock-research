"""Frozen finite-census policy comparison; never modifies historical artifacts."""
import argparse
from collections import defaultdict
import hashlib
from itertools import permutations
import json
from pathlib import Path
import time

from execution_gold import DESIGN, ROOT, powerset, family_bounds, audit_certificate, execute
from gcjr_graph import Event, candidate_domain, search as gcjr
from evidence_search import direct_search
from sherlock.search import search, Budget
from sherlock.g3 import Verdict

METHODS = ['gcjr_reimplementation','sherlock_production','sherlock_direct','exhaustive','singleton_only']


def read(path):
    return [json.loads(s) for s in Path(path).read_text().splitlines()]


def verify_design():
    for name in ('freeze.json','freeze-v2.json'):
        freeze = json.loads((DESIGN/name).read_text())
        for asset,digest in freeze['sha256'].items():
            if hashlib.sha256((DESIGN/asset).read_bytes()).hexdigest()!=digest:
                raise ValueError('modified frozen asset: '+asset)


def datasets(gold_dir=None):
    gold_dir = Path(gold_dir) if gold_dir else DESIGN.parent/"gold/run1"
    cases = {c['id']:c for c in read(DESIGN/'manifest.jsonl')}
    logs = read(gold_dir/'executions.jsonl')
    ledger = {r['case']:r for r in read(gold_dir/'ledger.jsonl')}
    for cid,c in cases.items():
        domain = candidate_domain([Event(**e) for e in c['events']],c['edges'],c['candidates'],'out')
        for op in ('configuration','message'):
            table = {frozenset(r['subset']):r['verdict'] for r in logs if r['case']==cid and r['operator']==op}
            yield c,op,table,domain,ledger[cid]['shared_eligible']
    for c in read(DESIGN/'controlled-manifest-v2.jsonl'):
        names=c['candidates']
        domain=candidate_domain([Event(v,v,v) for v in names+['out']],[(v,'out') for v in names],names,'out')
        passing=set(c['passing_active_masks'])
        table={s:('pass' if sum(1<<i for i,v in enumerate(names[:3]) if v in s) in passing else 'fail') for s in powerset(names)}
        yield c,'shared_boolean',table,domain,True


def trial(c,op,table,domain,shared,order,method,cap_label,backend='cached',repeat=0,position=0):
    cap=2**len(order)-1 if cap_label=='full' else cap_label
    gold=family_bounds(table); domain_gold=family_bounds(table,domain)
    base={'case':c['id'],'suite':c['suite'],'operator':op,'method':method,'budget':cap_label,
          'order':list(order),'backend':backend,'repeat':repeat,'position':position,
          'shared_eligible':shared,'common_domain':gold['identified'] and all(frozenset(s) in domain for s in gold['guaranteed']),
          'domain':[sorted(s) for s in domain],'model_calls':0,'tokens':0}
    reason = ('empty_not_observed_fail' if table[frozenset()]!='fail' else
              'published_gcjr_requires_fully_observed_outcomes' if method=='gcjr_reimplementation' and 'unknown' in table.values() else None)
    if reason:
        return {**base,'status':'unsupported','reason':reason,'queries':[],'returned':[],
                'raw_complete':False,'executions':0,'distinct_queries':0}
    reference=execute(c,[],'configuration',clean=True) if backend=='live' else None
    observations={frozenset():'fail'}; queries=[]; execution_ns=0
    def oracle(subset):
        nonlocal execution_ns
        subset=frozenset(subset); start=time.perf_counter_ns()
        verdict=(execute(c,subset,op,reference)['verdict'] if backend=='live' else table[subset])
        execution_ns+=time.perf_counter_ns()-start
        if verdict!=table[subset]:raise AssertionError('live/table disagreement')
        observations[subset]=verdict
        queries.append({'subset':sorted(subset),'verdict':verdict})
        return verdict
    start=time.perf_counter_ns()
    if method=='gcjr_reimplementation':
        # Preserve the same candidate order for singleton and pair enumeration.
        ranked=sorted(domain,key=lambda s:(len(s),tuple(order.index(v) for v in order if v in s)))
        found,complete,_=gcjr(ranked,oracle,cap)
    elif method=='sherlock_direct':
        def query_mask(m):
            v=oracle([v for i,v in enumerate(order) if m>>i&1])
            return 'abstain' if v=='unknown' else v
        masks,complete,_=direct_search(len(order),query_mask,cap)
        found=[frozenset(v for i,v in enumerate(order) if m>>i&1) for m in masks]
    elif method=='sherlock_production':
        def production_oracle(nodes):
            v=oracle(nodes);return Verdict('abstain' if v=='unknown' else v,'')
        result=search(list(order),production_oracle,None,Budget(max_trials=cap,max_size=len(order)))
        found=list(map(frozenset,result.minimal_sets));complete=result.complete
    else:
        candidates=powerset(order)[1:] if method=='exhaustive' else [frozenset([v]) for v in order]
        for s in candidates[:cap]:oracle(s)
        observed={s:observations.get(s,'unknown') for s in table}
        bounds=family_bounds(observed)
        found=list(map(frozenset,bounds['guaranteed']))
        complete=bounds['identified'] if method=='exhaustive' else False
    elapsed=time.perf_counter_ns()-start
    audit=audit_certificate(order,observations,found,complete)
    daudit=audit_certificate(order,observations,found,complete,domain)
    family=sorted(sorted(s) for s in found)
    exact=family==gold['exact_family'] if gold['identified'] else None
    valid_possible=set(map(frozenset,gold['possible'])); returned=set(found)
    declared=daudit if method=='gcjr_reimplementation' else audit
    return {**base,'status':'ok','reason':None,'queries':queries,'returned':family,'raw_complete':complete,
            'exact':exact,'domain_exact':sorted(sorted(s) for s in found if s in domain)==domain_gold['exact_family'] if domain_gold['identified'] else None,
            'gold':gold,'invalid_repairs':[sorted(s) for s in returned-valid_possible],
            'omitted_guaranteed':[s for s in gold['guaranteed'] if frozenset(s) not in returned],
            'unrestricted_audit':audit,'domain_audit':daudit,'declared_audit':declared,
            'distinct_queries':len({frozenset(q['subset']) for q in queries}),
            'executions':len(queries) if backend=='live' else 0,
            'elapsed_ns':elapsed,'oracle_ns':execution_ns,'search_only_ns':elapsed-execution_ns,
            'reference_setup_executions':1 if backend=='live' else 0}


def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--timing',action='store_true')
    p.add_argument('--gold',type=Path);args=p.parse_args();verify_design();args.out.mkdir(parents=True,exist_ok=False)
    with (args.out/'trials.jsonl').open('w') as f:
        for c,op,table,domain,shared in datasets(args.gold):
            if args.timing and op=='shared_boolean':continue
            if args.timing:
                for backend in ('cached','live'):
                    for method in METHODS:trial(c,op,table,domain,shared,c['candidates'],method,'full',backend,-1)
                    for repeat in range(3):
                        methods=METHODS[repeat:]+METHODS[:repeat]
                        if repeat%2:methods=list(reversed(methods))
                        for position,method in enumerate(methods):
                            f.write(json.dumps(trial(c,op,table,domain,shared,c['candidates'],method,'full',backend,repeat,position),sort_keys=True)+'\n')
            else:
                orders=[tuple(c['candidates'])] if op=='shared_boolean' else permutations(c['candidates'])
                for order in orders:
                    for cap in (3,10,40,'full'):
                        for method in METHODS:
                            f.write(json.dumps(trial(c,op,table,domain,shared,order,method,cap),sort_keys=True)+'\n')
            f.flush()
    sources=['final_comparison.py','execution_gold.py','gcjr_graph.py','evidence_search.py']
    (args.out/'provenance.json').write_text(json.dumps({'source_sha256':{s:hashlib.sha256((Path(__file__).parent/s).read_bytes()).hexdigest() for s in sources},'frozen_design':json.loads((DESIGN/'freeze-v2.json').read_text())},indent=2)+'\n')
    print(args.out)

if __name__=='__main__':main()
