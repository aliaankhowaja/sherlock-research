"""Combined acceptance audit and source-level G3 timing report."""
import argparse
from collections import defaultdict,Counter
import hashlib
import json
from pathlib import Path
import platform
from statistics import mean
import subprocess

from final_comparison import METHODS,read
from execution_gold import ROOT
from sampled_transfer import FAMILIES,gold


def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--fixed',type=Path);p.add_argument('--sampled',type=Path)
    args=p.parse_args();fixed=args.fixed or args.base/'fixed';sampled=args.sampled or args.base/'sampled'
    controls=args.base/'additional-controls'
    control_rows=read(controls/'run1/trials.jsonl')
    repeated_controls=read(controls/'run2/trials.jsonl')
    def stable(row):return {k:v for k,v in row.items() if k not in ('elapsed_ns','oracle_ns','search_only_ns')}
    assert list(map(stable,control_rows))==list(map(stable,repeated_controls))
    assert (controls/'run1/outcomes.jsonl').read_bytes()==(controls/'run2/outcomes.jsonl').read_bytes()
    fixed_report=json.loads((fixed/'final-report.json').read_text());sample_report=json.loads((sampled/'report.json').read_text())
    assert fixed_report['repeat_identical_except_timing'] and sample_report['fresh_process_agreement']
    summaries=[];timed=[];check_count=0
    for family in FAMILIES:
        directory=sampled/'g3-serial'/family
        summary=json.loads((directory/'summary.json').read_text())
        assert summary['mismatches']==0 and summary['network_attempts']==0 and summary['trials']==30
        checks=read(directory/'checks.jsonl');assert len(checks)==30
        assert all(r['match'] and r['g3']['verdict']==r['gold_verdict'] and r['actual_output']==r['gold_output'] for r in checks)
        assert all(r['g3']['evidence']['problem'] is None for r in checks)
        case=json.loads((directory/'case.json').read_text());_,tables,ledger=gold(case)
        rows=read(directory/'timing.jsonl');assert len(rows)==30
        for row in rows:
            assert row['repeat'] in (0,1,2)
            assert row['elapsed_ns']==row['oracle_ns']+row['search_only_ns']
            for q in row['queries']:assert q['verdict']==tables[row['operator']][frozenset(q['subset'])]
            assert row['exact']==(row['returned']==ledger['gold'][row['operator']]['exact_family'])
        summaries.append(summary);timed+=rows;check_count+=len(checks)
    timing_tables=[]
    for method in METHODS:
        rows=[r for r in timed if r['method']==method]
        timing_tables.append({'method':method,'runs':len(rows),'mean_search_elapsed_s':mean(r['elapsed_ns']/1e9 for r in rows),
                              'mean_policy_only_s':mean(r['search_only_ns']/1e9 for r in rows),
                              'mean_with_shared_setup_s':mean(r['end_to_end_with_shared_setup_ns']/1e9 for r in rows),
                              'replay_executions':sum(r['executions'] for r in rows),
                              'unsupported_completeness':sum(r['audit']['unsupported_completeness'] for r in rows)})
    paired=[]
    groups=defaultdict(dict)
    for r in timed:groups[r['case'],r['operator'],r['repeat']][r['method']]=r
    for other in ('gcjr_reimplementation','sherlock_production','exhaustive'):
        bysource=defaultdict(list)
        for (cid,op,repeat),methods in groups.items():
            a=methods['sherlock_direct'];b=methods[other]
            if a['exact'] and b['exact']:bysource[cid].append((a['elapsed_ns']-b['elapsed_ns'])/1e9)
        values={cid:mean(v) for cid,v in bysource.items()}
        paired.append({'comparison':'direct_minus_'+other,'matched_source_count':len(values),'source_mean_seconds':values,
                       'mean_seconds':mean(values.values()) if values else None,
                       'range_seconds':[min(values.values()),max(values.values())] if values else None})
    fixed_rows=read(fixed/'comparison/run1/trials.jsonl');sample_rows=read(sampled/'confirmatory-run1/trials.jsonl')
    certificate_counts={}
    for label,rows in [('fixed',fixed_rows),('sampled',sample_rows)]:
        complete=[r for r in rows if r['status']=='ok' and r['raw_complete']]
        certificate_counts[label]={'raw_complete_trials':len(complete),
            'unsupported_by_observations':sum(r['declared_audit']['unsupported_completeness'] for r in complete),
            'contradicted_by_gold':sum((r['domain_exact'] if r['method']=='gcjr_reimplementation' else r['exact']) is False for r in complete)}
    result={'fixed_trials':fixed_report['deterministic_trials'],'sampled_trials':sample_report['trials'],
            'additional_control_trials':len(control_rows),'additional_control_cases':len({r['case'] for r in control_rows}),
            'confirmatory_instances':sample_report['confirmatory_instances'],'pilot_instances':sample_report['pilot_instances'],
            'g3_subset_checks':check_count,'g3_summaries':summaries,'g3_timing':timing_tables,'g3_paired_fixed_case_timing':paired,
            'certificate_counts_across_all_logged_orders_budgets':certificate_counts,
            'claim_scope':'injected controlled and sampled synthetic workflows; no natural-failure or deployment prevalence claim',
            'python':platform.python_version(),'hardware':subprocess.check_output(['lscpu'],text=True),
            'source_sha256':{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((ROOT/'python/sherlock/eval').glob('*.py'))},
            'lock_sha256':hashlib.sha256((ROOT/'python/sherlock/uv.lock').read_bytes()).hexdigest(),
            'license_sha256':hashlib.sha256((ROOT/'LICENSE').read_bytes()).hexdigest()}
    (args.base/'complete-evidence.json').write_text(json.dumps(result,indent=2)+'\n')
    text=['# Completed experimental evidence package','',
          f"The package contains {result['fixed_trials']:,} fixed-census policy trials and {result['sampled_trials']:,} confirmatory policy trials, each repeated in a fresh process. The sampled holdout has {result['confirmatory_instances']} independent synthetic workflow instances; {result['pilot_instances']} pilot instances are excluded from confirmatory estimates.",
          '',f"Production G3 passes all {check_count} exhaustive nonempty-subset checks across the three prospectively selected integration cases and both intervention operators. Clean references, failed empty runs, original-thread immutability, applied context and downstream reruns are verified. There are no network/model calls.",
          '','## Main findings','',
          '- GCJR and direct search tie in common-domain exact recovery. GCJR uses fewer queries there; no Sherlock query-superiority claim is supported.',
          '- Direct search covers repairs outside GCJR’s domain and provides stronger observed-evidence completeness guarantees than production search on the non-monotone controls.',
          '- The sampled holdout extends the test to new graph sizes and a held-out corruption mechanism. It remains a synthetic-generator study, not evidence of natural-failure or deployment accuracy.',
          '','## Confirmatory paired effects','',
          '| Direct minus comparator | Source clusters | Effect | 95% paired CI |','|---|---:|---:|---|']
    for r in sample_report['contrasts']:text.append(f"| {r['contrast']} | {r['clusters']} | {r['estimate']:.6g} | {r['ci95']} |")
    text+=['','Intervals use 10,000 paired, stratified bootstrap draws with source-instance clustering. Multiple operators are aggregated within source. Intervals are marginal; no significance tests are performed. A zero-width bootstrap interval does not prove zero population error.',
           '','## Actual production G3 timing','',
           'One worker, serial runs, one warm-up per policy/operator and three measured repetitions. Server startup is excluded; reference/failed-run setup is shared and reported separately. These three prospectively selected cases are fixed integration checks, not a timing-population sample.',
           '','| Method | Runs | Mean search including replay (s) | Mean policy-only (s) | Mean including shared setup (s) | Actual forks |','|---|---:|---:|---:|---:|---:|']
    for r in timing_tables:text.append(f"| {r['method']} | {r['runs']} | {r['mean_search_elapsed_s']:.4f} | {r['mean_policy_only_s']:.6f} | {r['mean_with_shared_setup_s']:.4f} | {r['replay_executions']} |")
    text+=['','Paired matched-recovery timing differences, aggregated within source, are retained in complete-evidence.json. Repeated timings are not independent failures.',
           '','## Additional boundary and missing-response controls','',
           '| Case | Method | Exact family (null = unidentified) | Raw complete | Unsupported completeness | Status |',
           '|---|---|---|---|---|---|']
    for r in control_rows:
        if r['budget']=='full':text.append(f"| {r['case']} | {r['method']} | {r.get('exact')} | {r['raw_complete']} | {r.get('declared_audit',{}).get('unsupported_completeness')} | {r['status']} |")
    text+=['','## Acceptance audit','',
           '| Requirement | Evidence/status |','|---|---|',
           '| Existing reproduction | Shared CSV matches twice; final 86-case evaluation matches archive. Earlier unexplained mismatch retained. |',
           '| General GCJR fidelity | Graph slicing, owner/reachability/join domain; independent 24,576-case specification and explicit multiple-join tests. |',
           '| Intervention fairness | All-subset output/verdict checks; mismatches retained under separate gold. |',
           '| Controlled correctness | Complete Boolean census, partial-table completion specification, larger alternative and boundary controls. |',
           '| Fresh executable coverage | Three families; frozen pilot and 243-case holdout across new sizes and fault mechanism. |',
           '| Independent gold | Exhaustive full executions and independently calculated task answers; no search pruning. |',
           '| Actual runtime | Production run_g3, real LangGraph API forks, context and unchanged-origin verification. |',
           '| Five-method matrix | All methods, budgets 3/10/40/full; scope-relative scoring and separate policy variants. |',
           '| Accuracy/evidence/cost | Per-query verdicts, raw and audited certificates, invalid/omitted repairs, executions, timings, zero inference tokens. |',
           '| Uncertainty | Paired 10,000-draw source-cluster bootstrap for sampled effects; exact counts for fixed censuses. |',
           '| Reproducibility | Frozen manifests, source/environment hashes, fresh-process repeats, generated reports, one-command runner. |',
           '| Natural failures | Not conducted; natural-failure/deployment claims explicitly excluded, as permitted by the original scope condition. |',
           '','## Limitations and retained failures','',
           '- All failures are injected. Randomized generation does not turn authored mechanisms into natural failures. No practical prevalence, LLM repair effectiveness, or conference acceptance claim is made.',
           '- The pilot variance rule selected 79 parallel, 105 sequential, and 59 structured instances before confirmation. Mechanism shift may change variance; achieved intervals and their widths are reported.',
           '- The first G3 timing run overlapped other computation; retained as an integration attempt but excluded from reported timings. Only g3-serial logs are reported.',
           '- The initial sampled implementation treated clean-reference success as given. Independent task-answer checks were added; verified reruns are retained separately and checked against earlier results. No cases or policies were changed.',
           '- An older archive mismatch cannot be explained retrospectively because that attempt discarded its computed output. The failure log is retained; subsequent full reproduction succeeded without a code/dependency change.',
           '- Completeness unsupported by observations is different from completeness contradicted by gold. Both counts are retained separately in complete-evidence.json.',
           '- GCJR is a reimplementation, not original author code. Graphs encode declared data influence, not every runtime scheduler barrier. Its completeness is conditional on that graph being faithful. Search/gold share workflow specifications and dependencies; independent implementations cannot eliminate common specification errors.',
           '- The initial exhaustive control reused a gold-family helper. Final runs use enumeration_policy.py, an independent unpruned implementation validated on all 2,187 partial three-candidate tables. Earlier sources and outputs are retained in implementation-audit/.',
           '','See the fixed and sampled generated reports for every budget, scope and retained case. This concludes the requested injected-failure comparison; natural-failure conclusions remain deliberately outside its claims.','']
    (args.base/'COMPLETE_REPORT.md').write_text('\n'.join(text));print(args.base/'COMPLETE_REPORT.md')

if __name__=='__main__':main()
