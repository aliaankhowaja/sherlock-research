"""Validate retained trials against gold and verify deterministic repetitions."""
import argparse
import hashlib
import json
import platform
from pathlib import Path
import subprocess
from final_comparison import read, datasets, verify_design
from execution_gold import family_bounds, audit_certificate


def stable(rows,ignored):
    return [{k:v for k,v in r.items() if k not in ignored} for r in rows]


def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);args=p.parse_args();base=args.base
    verify_design()
    for filename,ignored in [('gold/{}/executions.jsonl',{'execution_ns'}),('gold/{}/ledger.jsonl',set()),
                             ('comparison/{}/trials.jsonl',{'elapsed_ns','oracle_ns','search_only_ns'}),
                             ('checkpoints/{}/checks.jsonl',set())]:
        if stable(read(base/filename.format('run1')),ignored)!=stable(read(base/filename.format('run2')),ignored):
            raise AssertionError('repeat mismatch: '+filename)
    cases={(c['id'],op):(table,domain) for c,op,table,domain,_ in datasets(base/'gold/run1')}
    trials=read(base/'comparison/run1/trials.jsonl')
    for r in trials:
        if r['status']!='ok':continue
        table,domain=cases[r['case'],r['operator']]
        observations={frozenset():table[frozenset()]}
        for q in r['queries']:
            subset=frozenset(q['subset'])
            assert q['verdict']==table[subset]
            observations[subset]=q['verdict']
        assert r['distinct_queries']==len({frozenset(q['subset']) for q in r['queries']})
        assert len(r['queries'])<=(2**len(r['order'])-1 if r['budget']=='full' else r['budget'])
        found=list(map(frozenset,r['returned']))
        assert r['gold']==family_bounds(table)
        assert r['unrestricted_audit']==audit_certificate(r['order'],observations,found,r['raw_complete'])
        assert r['domain_audit']==audit_certificate(r['order'],observations,found,r['raw_complete'],domain)
    timings=read(base/'timing-serial/trials.jsonl')
    for r in timings:
        assert r['repeat'] in (0,1,2)
        if r['status']=='ok':assert r['elapsed_ns']==r['oracle_ns']+r['search_only_ns']
    checks=read(base/'checkpoints/run1/checks.jsonl')
    assert all(r['match'] and r['full']==r['checkpoint']==r['gold'] for r in checks)
    root=Path(__file__).resolve().parents[3]
    sources=[*Path(__file__).parent.glob('*comparison.py'),Path(__file__),Path(__file__).parent/'execution_gold.py',
             Path(__file__).parent/'gcjr_graph.py',Path(__file__).parent/'checkpoint_validation.py',
             Path(__file__).parent/'evidence_search.py',root/'python/sherlock/src/sherlock/search.py',
             root/'scripts/prospective-experiments.sh',root/'LICENSE',root/'python/sherlock/uv.lock']
    result={'repeat_checks_passed':True,'trial_records':len(trials),'timing_records':len(timings),'checkpoint_checks':len(checks),
            'python':platform.python_version(),'platform':platform.platform(),'cpu':subprocess.check_output(['lscpu'],text=True),
            'source_sha256':{str(s.relative_to(root)):hashlib.sha256(s.read_bytes()).hexdigest() for s in sources}}
    (base/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Verified all retained queries, audits, budgets, and deterministic repetitions.')

if __name__=='__main__':main()
