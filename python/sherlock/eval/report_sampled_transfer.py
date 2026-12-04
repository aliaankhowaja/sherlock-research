"""Paired source-cluster bootstrap for the frozen synthetic holdout."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import random
from statistics import mean
from sampled_transfer import BASE,FAMILIES,verify
from final_comparison import read,METHODS
from execution_gold import family_bounds,audit_certificate


def bootstrap(groups,seed=20261203,draws=10000):
    groups={k:v for k,v in groups.items() if v}
    if not groups:return {'estimate':None,'ci95':None,'clusters':0,'draws':draws}
    rng=random.Random(seed);samples=[]
    for _ in range(draws):
        samples.append(mean(mean(rng.choices(values,k=len(values))) for values in groups.values()))
    samples.sort()
    low=samples[int(.025*draws)];high=samples[int(.975*draws)-1]
    return {'estimate':mean(mean(v) for v in groups.values()),'ci95':[low,high],
            'clusters':sum(map(len,groups.values())),'family_clusters':{k:len(v) for k,v in groups.items()},
            'draws':draws,'seed':seed,'weighting':'equal represented family strata, source-instance clusters',
            'half_width':(high-low)/2}


def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=BASE);args=p.parse_args();base=args.base
    verify(base);verify(base/'confirmatory-design')
    rows=read(base/'confirmatory-run1/trials.jsonl');repeat=read(base/'confirmatory-run2/trials.jsonl')
    def strip(r):return {k:v for k,v in r.items() if k not in ('elapsed_ns','oracle_ns','search_only_ns')}
    assert len(rows)==len(repeat) and all(strip(a)==strip(b) for a,b in zip(rows,repeat))
    for name in ('executions.jsonl','ledger.jsonl'):
        assert (base/'confirmatory-run1'/name).read_bytes()==(base/'confirmatory-run2'/name).read_bytes()
    manifest=read(base/'confirmatory-design/manifest.jsonl');case_by={c['id']:c for c in manifest}
    assert len(case_by)==len(manifest)
    ledger=read(base/'confirmatory-run1/ledger.jsonl');assert {r['case'] for r in ledger}==set(case_by)
    gold_tables=defaultdict(dict)
    for r in read(base/'confirmatory-run1/executions.jsonl'):gold_tables[r['case'],r['operator']][frozenset(r['subset'])]=r['verdict']
    for r in rows:
        table=gold_tables[r['case'],r['operator']];obs={frozenset():'fail'}
        for q in r['queries']:
            subset=frozenset(q['subset']);assert q['verdict']==table[subset];obs[subset]=q['verdict']
        assert r['gold']==family_bounds(table)
        assert r['unrestricted_audit']==audit_certificate(r['order'],obs,r['returned'],r['raw_complete'])
    table=[]
    for family in FAMILIES:
        for op in ('configuration','message'):
            for cap in (3,10,40,'full'):
                for method in METHODS:
                    selected=[r for r in rows if case_by[r['case']]['family']==family and r['operator']==op and r['budget']==cap and r['method']==method]
                    table.append({'family':family,'operator':op,'budget':cap,'method':method,'n':len(selected),
                                  'exact':sum(r['exact'] is True for r in selected),
                                  'domain_exact':sum(r['domain_exact'] is True for r in selected),
                                  'unsupported_complete':sum(r['declared_audit']['unsupported_completeness'] for r in selected),
                                  'mean_queries':mean(r['distinct_queries'] for r in selected)})
    grouped=defaultdict(dict)
    for r in rows:
        if r['budget']=='full':grouped[r['case'],r['operator']][r['method']]=r
    contrasts=[]
    definitions=[('direct_vs_gcjr_exact','gcjr_reimplementation','exact'),
                 ('direct_vs_gcjr_matched_queries','gcjr_reimplementation','queries'),
                 ('direct_vs_production_unsupported_complete','sherlock_production','certificate'),
                 ('direct_vs_exhaustive_matched_certified_queries','exhaustive','certified_queries')]
    for label,other,metric in definitions:
        per_case=defaultdict(list)
        for (cid,op),g in grouped.items():
            a=g['sherlock_direct'];b=g[other]
            if other=='gcjr_reimplementation' and (op!='configuration' or not a['shared_eligible'] or not a['common_domain']):continue
            if metric in ('queries','certified_queries') and not(a['exact'] and b['exact']):continue
            if metric=='certified_queries' and not(a['raw_complete'] and b['raw_complete'] and a['unrestricted_audit']['certificate_valid'] and b['unrestricted_audit']['certificate_valid']):continue
            if metric=='exact':value=int(a['exact'])-int(b['exact'])
            elif metric=='certificate':value=int(a['declared_audit']['unsupported_completeness'])-int(b['declared_audit']['unsupported_completeness'])
            else:value=a['distinct_queries']-b['distinct_queries']
            per_case[cid].append(value)
        strata=defaultdict(list)
        for cid,values in per_case.items():strata[case_by[cid]['family']].append(mean(values))
        contrasts.append({'contrast':label,**bootstrap(strata),'paired_unit_values':{cid:mean(v) for cid,v in per_case.items()}})
    summary={'confirmatory_instances':len(manifest),'pilot_instances':36,'trials':len(rows),'fresh_process_agreement':True,
             'shared_equivalent_instances':sum(r['shared_eligible'] for r in ledger),'operator_mismatch_instances':sum(not r['shared_eligible'] for r in ledger),
             'scope':'sampled synthetic generator with held-out sizes and fault mechanism; not deployment',
             'tables':table,'contrasts':contrasts,'size_selection':json.loads((base/'confirmatory-design/size-selection.json').read_text())}
    (base/'report.json').write_text(json.dumps(summary,indent=2)+'\n')
    text=['# Sampled synthetic holdout results','',f"{len(manifest)} independent generated instances; 36 pilot instances excluded. Two fresh-process runs agree on all {len(rows)} policy trials and all exhaustive execution records.",
          '',f"Shared equivalence: {summary['shared_equivalent_instances']} instances. Operator mismatches: {summary['operator_mismatch_instances']}; retained with separate gold.",
          '','The confirmatory sample holds out active graph sizes 4–6 and zero-output corruption. Pilot graphs have three active events and additive corruption. All cases are injected; inference applies only to this synthetic generator.',
          '','## Paired effects','', 'Direct minus comparator. 95% marginal percentile intervals use 10,000 paired, family-stratified source-instance bootstrap draws; repeated operators are aggregated within source. No significance tests. Query contrasts require matched recovery/certification.',
          '','| Contrast | Independent clusters | Effect | 95% CI |','|---|---:|---:|---|']
    for r in contrasts:text.append(f"| {r['contrast']} | {r['clusters']} | {r['estimate']} | {r['ci95']} |")
    text+=['','## Full-budget configuration results','','| Family | Method | N | Exact | Domain exact | Unsupported completeness | Mean queries |','|---|---|---:|---:|---:|---:|---:|']
    for r in table:
        if r['operator']=='configuration' and r['budget']=='full':text.append(f"| {r['family']} | {r['method']} | {r['n']} | {r['exact']} | {r['domain_exact']} | {r['unsupported_complete']} | {r['mean_queries']:.3f} |")
    text+=['','## Interpretation limits','',
           '- Sample sizes were determined from pilot paired variance before confirmatory diagnosis. The binary precision target is 0.10 half-width; achieved interval widths are recorded in report.json. It is not a promise of precision under changed mechanisms.',
           '- Zero-width bootstrap intervals for tied outcomes reflect no observed paired variation, not proof that the true error rate is zero.',
           '- The sample is randomly generated but the generator and corruption mechanisms are authored. This study extends structural/mechanism coverage; it does not demonstrate natural-failure prevalence or practical deployment accuracy.',
           '- The non-monotone certificate contrast is established separately by the exact fixed Boolean census, not by pretending those predicates are sampled natural applications.',
           '- Budget, actual-operator, domain-relative and source-level contrast values are all retained in report.json. No case was removed for poor method performance.','']
    (base/'REPORT.md').write_text('\n'.join(text));print(base/'REPORT.md')

if __name__=='__main__':main()
