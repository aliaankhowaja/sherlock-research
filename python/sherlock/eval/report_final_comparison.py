"""Generate every release table from retained trial/checkpoint logs."""
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from final_comparison import METHODS, read
from execution_gold import DESIGN

BASE=DESIGN.parent


def canonical(rows):
    return [r for r in rows if r['order']==sorted(r['order'],key=lambda n: (n=='irrelevant',n))]


def clean(r):
    return {k:v for k,v in r.items() if k not in ('elapsed_ns','oracle_ns','search_only_ns')}


def main():
    global BASE
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument("--base",type=Path,default=BASE)
    BASE=parser.parse_args().base
    rows=read(BASE/'comparison/run1/trials.jsonl'); repeated=read(BASE/'comparison/run2/trials.jsonl')
    if len(rows)!=len(repeated) or any(clean(a)!=clean(b) for a,b in zip(rows,repeated)):
        raise AssertionError('fresh-process policy results differ')
    primary=canonical(rows)
    tables=[]
    for suite in ('executable_injected_coverage','fixed_algorithm_census'):
        for scope in ('shared_common','unrestricted_actual'):
            selected=[r for r in primary if r['suite']==suite and (scope=='unrestricted_actual' or
                r['shared_eligible'] and r['common_domain'] and r['operator']!='message')]
            for cap in (3,10,40,'full'):
                for method in METHODS:
                    group=[r for r in selected if r['budget']==cap and r['method']==method]
                    valid=[r for r in group if r['status']=='ok']
                    tables.append({'suite':suite,'scope':scope,'budget':cap,'method':method,'enrolled':len(group),
                                   'unsupported':len(group)-len(valid),'scored':len(valid),'exact':sum(r['exact'] is True for r in valid),
                                   'domain_exact':sum(r['domain_exact'] is True for r in valid),
                                   'raw_complete':sum(r['raw_complete'] for r in valid),
                                   'unsupported_complete':sum(r['declared_audit']['unsupported_completeness'] for r in valid),
                                   'unrestricted_certified':sum(r['unrestricted_audit']['certificate_valid'] for r in valid),
                                   'mean_queries':mean(r['distinct_queries'] for r in valid) if valid else None})
    pairs=[]
    for suite in ('executable_injected_coverage','fixed_algorithm_census'):
        for comparator in ('gcjr_reimplementation','sherlock_production','exhaustive'):
            for cap in (3,10,40,'full'):
                selected=[r for r in primary if r['suite']==suite and r['budget']==cap and r['status']=='ok'
                          and r['shared_eligible'] and r['operator']!='message'
                          and (comparator!='gcjr_reimplementation' or r['common_domain'])]
                by=defaultdict(dict)
                for r in selected:by[r['case']][r['method']]=r
                paired=[(d['sherlock_direct'],d[comparator]) for d in by.values() if 'sherlock_direct' in d and comparator in d]
                matched=[(a,b) for a,b in paired if a['exact'] and b['exact']]
                certified=[(a,b) for a,b in matched if a['unrestricted_audit']['certificate_valid'] and b['unrestricted_audit']['certificate_valid']]
                pairs.append({'suite':suite,'comparator':comparator,'budget':cap,'pairs':len(paired),
                              'direct_minus_comparator_exact':mean(int(a['exact'])-int(b['exact']) for a,b in paired) if paired else None,
                              'matched_exact_pairs':len(matched),
                              'query_difference_at_matched_exact':mean(a['distinct_queries']-b['distinct_queries'] for a,b in matched) if matched else None,
                              'matched_certified_pairs':len(certified),
                              'query_difference_at_matched_certified':mean(a['distinct_queries']-b['distinct_queries'] for a,b in certified) if certified else None,
                              'direct_minus_comparator_unsupported_complete':mean(int(a['declared_audit']['unsupported_completeness'])-int(b['declared_audit']['unsupported_completeness']) for a,b in paired) if paired else None})
    sensitivity=[]
    by=defaultdict(list)
    for r in rows:
        if r['suite']=='executable_injected_coverage' and r['status']=='ok':by[(r['case'],r['operator'],str(r['budget']),r['method'])].append(r)
    for key,group in sorted(by.items()):
        sensitivity.append({'case':key[0],'operator':key[1],'budget':key[2],'method':key[3],'orders':len(group),
                            'exact_orders':sum(r['exact'] is True for r in group),'min_queries':min(r['distinct_queries'] for r in group),
                            'max_queries':max(r['distinct_queries'] for r in group)})
    timing=[]
    timed=read(BASE/'timing-serial/trials.jsonl')
    for backend in ('cached','live'):
        for method in METHODS:
            group=[r for r in timed if r['backend']==backend and r['method']==method and r['status']=='ok']
            timing.append({'backend':backend,'method':method,'runs':len(group),
                           'mean_elapsed_ns':mean(r['elapsed_ns'] for r in group),
                           'mean_search_only_ns':mean(r['search_only_ns'] for r in group),
                           'executions':sum(r['executions'] for r in group)})
    checkpoints=json.loads((BASE/'checkpoints/run1/summary.json').read_text())
    ledger=read(BASE/'gold/run1/ledger.jsonl')
    summary={'deterministic_trials':len(rows),'repeat_identical_except_timing':True,'tables':tables,'paired_contrasts':pairs,
             'order_sensitivity':sensitivity,'timing':timing,'checkpoints':checkpoints,
             'eligibility':{'enrolled_cases':len(ledger),'shared_eligible':sum(r['shared_eligible'] for r in ledger),
                            'mismatch_cases':sum(bool(r['mismatching_subsets']) for r in ledger),
                            'unknown_cases':sum(bool(r['unknown_subsets']) for r in ledger)},
             'unsupported_reasons':dict(Counter(r['reason'] for r in rows if r['status']=='unsupported'))}
    (BASE/'final-report.json').write_text(json.dumps(summary,indent=2)+'\n')
    text=['# Final fixed-census experiment report','',
          'Scope: authored injected workflows and a finite Boolean census. No sampled deployment or natural-failure accuracy claim.',
          '',f"Two fresh processes agree on all {len(rows):,} trial records after excluding measured timing.",
          f"LangGraph full/checkpoint validation: {checkpoints['subset_checks']} subset checks, {checkpoints['mismatches']} mismatches.",
          '', '## Full-budget results (canonical order)', '',
          'Counts use case/operator units in actual-operator rows. Shared rows use one verified operator per case. Unknown/unsupported records are retained, not counted as successes.', '',
          '| Suite | Scope | Method | Scored | Unsupported | Exact | Domain exact | Unsupported completeness |',
          '|---|---|---|---:|---:|---:|---:|---:|']
    for r in tables:
        if r['budget']=='full':text.append(f"| {r['suite']} | {r['scope']} | {r['method']} | {r['scored']} | {r['unsupported']} | {r['exact']} | {r['domain_exact']} | {r['unsupported_complete']} |")
    text+=['','## Paired full-budget contrasts','','Differences are direct minus comparator. Query differences are reported only when both recover exactly. These are finite-census effects, not population estimates.','','| Suite | Comparator | Pairs | Exact-rate difference | Matched pairs | Mean query difference |','|---|---|---:|---:|---:|---:|']
    for r in pairs:
        if r['budget']=='full':text.append(f"| {r['suite']} | {r['comparator']} | {r['pairs']} | {r['direct_minus_comparator_exact']} | {r['matched_exact_pairs']} | {r['query_difference_at_matched_exact']} |")
    text+=['','## Timing','','One worker; one warm-up and three repetitions; alternating/rotating order. Tiny synthetic workflows: wall-clock results do not predict model-backed runtime. Live means full Python workflow execution; checkpoint validation is separate.','','| Backend | Method | Runs | Mean elapsed ns | Mean search-only ns | Executions |','|---|---|---:|---:|---:|---:|']
    for r in timing:text.append(f"| {r['backend']} | {r['method']} | {r['runs']} | {r['mean_elapsed_ns']:.0f} | {r['mean_search_only_ns']:.0f} | {r['executions']} |")
    text+=['','All budgets, order sensitivity, certification and paired effects are in `final-report.json`; complete queries and verdicts are in `comparison/run1/trials.jsonl`.','',
           '## Limitations and failed attempts','',
           '- Twelve authored workflows across three structures do not establish sampled transfer. All failures are injected. No natural-failure study was conducted.',
           '- The 127 Boolean controls are a finite algorithm census, not 127 independent applications. No bootstrap confidence intervals or significance tests are appropriate for deployment prevalence.',
           '- Three sequential cases have unequal intervention outcomes; they are not pooled. Three missing-request cases cannot establish shared equivalence and are retained as unsupported for policies requiring failed-empty evidence.',
           '- Checkpoint tests use a separately implemented LangGraph fixture backend, not production G3 integration. The existing solver corpus remains regression evidence only.',
           '- Gold enumeration and certificate audit share no search pruning, but both rely on the specified workflow semantics. The new graph comparator is a reimplementation, not original author software.',
           '- Initial timing in `timing/` overlapped a repeat process and is retained only as a failed timing attempt; reported timings come from the later isolated `timing-serial/` run.',
           '- An earlier archive check failed without saving the computed output. Its cause is unknown. The retained final full evaluation subsequently matched the archive exactly without a code/dependency change.',
           '- No superiority claim may be based solely on GCJR-out-of-domain repairs. Raw completeness is distinguished from independently supported certification.',
           '','The full unrestricted sampled-transfer program proposed originally is not established by this bounded release. Claims are restricted accordingly.','']
    (BASE/'FINAL_REPORT.md').write_text('\n'.join(text))
    print(BASE/'FINAL_REPORT.md')

if __name__=='__main__':main()
