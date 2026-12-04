"""Prospectively frozen sampled synthetic holdout; no deployment inference."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
from statistics import mean, variance
import time

from execution_gold import DESIGN, powerset, family_bounds
from final_comparison import METHODS, read, trial
from gcjr_graph import Event, candidate_domain

FAMILIES=('parallel_join','sequential_transform','structured_invoice')
BASE=DESIGN.parent/'sampled'


def make_case(family,index,stage):
    seed=(202612030 if stage=='pilot' else 202612031)+FAMILIES.index(family)*100000+index
    rng=random.Random(seed)
    n=3 if stage=='pilot' else rng.choice((4,5,6))
    names=[f'e{i}' for i in range(n)]
    count=rng.choices((1,2,3),weights=(5,4,1))[0]
    faults=sorted(rng.sample(names,count))
    params=[{'quantity':rng.randint(1,9),'price':rng.randint(2,13),'offset':rng.randint(1,7),
             'multiplier':rng.randint(1,3),'sku':f'item{i}'} for i in range(n)]
    edges=([(names[i],names[i+1]) for i in range(n-1)]+[(names[-1],'out')]
           if family=='sequential_transform' else [(v,'out') for v in names])
    return {'id':f'{stage}/{family}/{index:04}','source_unit':f'{stage}/{family}/{index:04}',
            'suite':'sampled_synthetic_holdout','stage':stage,'family':family,'seed':seed,
            'input_value':rng.randint(1,20),'parameters':params,'faults':faults,
            'fault_mechanism':'offset_plus_one' if stage=='pilot' else 'zero_output',
            'candidates':names+['irrelevant'],'events':[{'identity':v,'agent':('pipeline' if family=='sequential_transform' else v),'workflow_node':v} for v in names+['irrelevant','out']],
            'edges':edges,'enrollment':'enrolled_before_diagnosis','model_calls':0}


def expected_answer(case):
    """Task specification, computed without replaying event implementations."""
    params=case['parameters']
    if case['family']=='parallel_join':
        return str(sum(p['quantity']*p['price']+p['offset'] for p in params))
    if case['family']=='structured_invoice':
        return str(sum(p['quantity']*p['price'] for p in params))
    multipliers=[p['multiplier'] for p in params]
    answer=case['input_value']*math.prod(multipliers)
    answer+=sum(p['offset']*math.prod(multipliers[i+1:]) for i,p in enumerate(params))
    return str(answer)


def execute(case,subset,operator,reference=None,clean=False):
    """Full execution; no policy import, inferred faults-as-gold, or checkpoint use."""
    outputs={};tool_calls=[];n=len(case['parameters']);family=case['family']
    for i,param in enumerate(case['parameters']):
        event=f'e{i}'
        broken=not clean and event in case['faults'] and not(operator=='configuration' and event in subset)
        if family=='sequential_transform':
            value=(case['input_value'] if i==0 else outputs[f'e{i-1}'])*param['multiplier']+param['offset']
        elif family=='parallel_join':
            value=param['quantity']*param['price']+param['offset']
        else:
            catalog={p['sku']:p['price'] for p in case['parameters']}
            request=json.dumps({'sku':param['sku']},sort_keys=True)
            price=catalog[json.loads(request)['sku']]
            tool_calls.append({'request':request,'response':price})
            value={'sku':param['sku'],'subtotal':price*param['quantity']}
        if broken:
            if isinstance(value,dict):value={**value,'subtotal':value['subtotal']+1 if case['stage']=='pilot' else 0}
            else:value=value+1 if case['stage']=='pilot' else 0
        if operator=='message' and event in subset:value=reference['events'][event]
        outputs[event]=value
    outputs['irrelevant']=99
    if family=='sequential_transform':output=outputs[f'e{n-1}']
    elif family=='parallel_join':output=sum(outputs[f'e{i}'] for i in range(n))
    else:output=sum(outputs[f'e{i}']['subtotal'] for i in range(n))
    # The expected answer is the independently observed clean-reference result.
    return {'events':outputs,'output':str(output),'tool_calls':tool_calls,
            'verdict':'pass' if str(output)==expected_answer(case) else 'fail'}


def gold(case):
    reference=execute(case,[], 'configuration',clean=True)
    if reference['verdict']!='pass':raise ValueError('clean reference fails independent task specification')
    records=[];tables={};results={}
    for op in ('configuration','message'):
        table={};results[op]={}
        for subset in powerset(case['candidates']):
            value=execute(case,subset,op,reference);results[op][subset]=value
            table[subset]=value['verdict']
            records.append({'case':case['id'],'operator':op,'subset':sorted(subset),**value})
        tables[op]=table
    mismatches=[sorted(s) for s in tables['configuration'] if (results['configuration'][s]['verdict'],results['configuration'][s]['output'])!=(results['message'][s]['verdict'],results['message'][s]['output'])]
    ledger={'case':case['id'],'source_unit':case['source_unit'],'family':case['family'],'enrollment':'retained',
            'reference':reference,'shared_eligible':not mismatches,'mismatching_subsets':mismatches,
            'gold':{op:family_bounds(t) for op,t in tables.items()},'executions':len(records)+1}
    return records,tables,ledger


def freeze_assets(path,assets):
    import datetime
    (path/'freeze.json').write_text(json.dumps({'frozen_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'sha256':{str(a.relative_to(path)):hashlib.sha256(a.read_bytes()).hexdigest() for a in assets}},indent=2)+'\n')


def freeze_pilot():
    BASE.mkdir(parents=True,exist_ok=False)
    protocol='''# Sampled synthetic holdout v3

Prospective supplement; preserves fixed-census results and all prior limitations.
Population is this declared synthetic workflow generator, NOT real deployments.
Independent units are generated workflow instances. Three structurally distinct
families: parallel sums, sequential affine pipelines, structured invoice lookups.
Pilot enrolls 12 instances per family with three active events and +1 corruptions.
Confirmation holds out entire graph sizes (4/5/6 active events) AND uses zero-output
corruptions never used in the pilot. Every instance also has an irrelevant event.
Fault count probabilities: 0.5 singleton, 0.4 pair, 0.1 triple; no filtering by
outcome or performance. Inputs, per-event parameters, candidates, agents, graph,
faults and seeds are serialized before diagnosis. Candidate universe <=7.

Pilot-derived n per family = max(30, ceil(1.96^2 * max observed pilot variance /
0.10^2)), capped at 400. Variances use paired binary exact-recovery and unsupported
completeness differences for direct/GCJR, direct/production, direct/exhaustive
across all budgets, actual operators. No significance stopping. Fixed pilot
minimum cannot guarantee realized precision; report achieved interval width.
12 pilot units per family are excluded from confirmatory inference. Pilot
variance under one mechanism may underestimate holdout variance; report this.
Manifest for confirmation is frozen after size calculation, before diagnosis.

All five policies at budgets 3,10,40,full, canonical order. Both intervention
operators exhaustively executed from the beginning; exact-output equivalence
checked over every subset. Common-domain headline pools only verified equivalent
instances and repair families wholly within GCJR domain. Unequal operators get
separate truth. Raw flags audited from policy observations, no gold leakage.

Primary confirmatory contrasts at full budget: direct vs GCJR common-domain
exact recovery and queries at matched recovery; direct vs production unsupported
completeness (synthetic holdout only, fixed nonmonotone census stays separate);
direct vs exhaustive queries at matched certified recovery. Report paired mean
differences with percentile 95% intervals, 10,000 paired bootstrap draws, seed
20261203, stratified by family and resampled by source instance. One verified
operator per case in common-domain rows; aggregate both operators within source
for actual-scope contrasts. No significance tests, hence no multiplicity-adjusted
p-values. Intervals are marginal, not simultaneous. Never treat conditions as
independent samples. No natural-failure claim; no LLM calls or token cost.

G3 integration cases are pilot instance 0 from each family, selected before any
outcome. Validate all intervention subsets for both operators through production
run_g3 against full execution gold, retain errors and original-thread checks.
Measure all five policies with actual G3 calls on those cases: one warmup then
three paired serial repetitions at full budget with rotated/reversed order.
Reference and failed-run preparation logged separately from search latency.
This is a representative integration validation, not the entire holdout runtime.

Every failed attempt is retained. Rerun deterministic confirmatory experiments
in a fresh process and compare non-timing fields. Generate all tables from logs.
Use repository MIT license and locked Python environment. No new compute needed.
'''
    (BASE/'protocol.md').write_text(protocol)
    manifest=BASE/'pilot-manifest.jsonl'
    manifest.write_text(''.join(json.dumps(make_case(f,i,'pilot'),sort_keys=True)+'\n' for f in FAMILIES for i in range(12)))
    freeze_assets(BASE,[BASE/'protocol.md',manifest])


def run(manifest,out):
    out.mkdir(parents=True,exist_ok=False)
    with (out/'executions.jsonl').open('w') as executions,(out/'ledger.jsonl').open('w') as ledger,(out/'trials.jsonl').open('w') as trials:
        for case in read(manifest):
            records,tables,entry=gold(case)
            for row in records:executions.write(json.dumps(row,sort_keys=True)+'\n')
            ledger.write(json.dumps(entry,sort_keys=True)+'\n');ledger.flush()
            domain=candidate_domain([Event(**e) for e in case['events']],case['edges'],case['candidates'],'out')
            for op,table in tables.items():
                for cap in (3,10,40,'full'):
                    for method in METHODS:
                        result=trial(case,op,table,domain,entry['shared_eligible'],case['candidates'],method,cap)
                        result['source_unit']=case['source_unit'];result['family']=case['family']
                        trials.write(json.dumps(result,sort_keys=True)+'\n')
            trials.flush()
    (out/'source-sha256.json').write_text(json.dumps({Path(__file__).name:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},indent=2)+'\n')


def select_size():
    from collections import defaultdict
    rows=read(BASE/'pilot/trials.jsonl');groups=defaultdict(dict)
    for row in rows:groups[row['family'],row['case'],row['operator'],str(row['budget'])][row['method']]=row
    sizes={};details={}
    for family in FAMILIES:
        values=defaultdict(list)
        for (fam,cid,op,cap),g in groups.items():
            if fam!=family:continue
            for method in ('gcjr_reimplementation','sherlock_production','exhaustive'):
                for metric in ('exact','unsupported_complete'):
                    def get(r):return int(r['exact']) if metric=='exact' else int(r['declared_audit']['unsupported_completeness'])
                    values[method,metric,op,cap].append(get(g['sherlock_direct'])-get(g[method]))
        variances={str(k):variance(v) for k,v in values.items()}
        largest=max(variances.values());uncapped=max(30,math.ceil(1.96**2*largest/.10**2))
        sizes[family]=min(400,uncapped);details[family]={'pilot_variances':variances,'largest':largest,'uncapped_n':uncapped,'selected_n':sizes[family]}
    destination=BASE/'confirmatory-design';destination.mkdir(exist_ok=False)
    (destination/'size-selection.json').write_text(json.dumps(details,indent=2)+'\n')
    manifest=destination/'manifest.jsonl';manifest.write_text(''.join(json.dumps(make_case(f,i,'confirmatory'),sort_keys=True)+'\n' for f in FAMILIES for i in range(sizes[f])))
    freeze_assets(destination,[manifest,destination/'size-selection.json'])
    print(sizes)


def verify(path):
    for asset,digest in json.loads((path/'freeze.json').read_text())['sha256'].items():
        if hashlib.sha256((path/asset).read_bytes()).hexdigest()!=digest:raise ValueError('frozen asset modified')


def main():
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['freeze','pilot','select','confirm']);p.add_argument('--out',type=Path)
    args=p.parse_args()
    if args.stage=='freeze':freeze_pilot();return
    verify(BASE)
    if args.stage=='pilot':run(BASE/'pilot-manifest.jsonl',args.out or BASE/'pilot')
    elif args.stage=='select':select_size()
    else:verify(BASE/'confirmatory-design');run(BASE/'confirmatory-design/manifest.jsonl',args.out or BASE/'confirmatory-run1')

if __name__=='__main__':main()
