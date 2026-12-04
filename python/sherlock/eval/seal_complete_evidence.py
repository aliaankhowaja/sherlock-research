"""Final artifact integrity and fresh-process runtime acceptance gate."""
import argparse
import hashlib
import json
import shutil
import tarfile
from pathlib import Path

from final_comparison import read
from execution_gold import ROOT, DESIGN
from sampled_transfer import FAMILIES


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--base',type=Path,required=True);args=parser.parse_args();base=args.base
    combined=json.loads((base/'complete-evidence.json').read_text())
    fixed=json.loads((base/'fixed/verification.json').read_text())
    sampled=json.loads((base/'sampled/report.json').read_text())
    assert fixed['repeat_checks_passed'] and sampled['fresh_process_agreement']
    repeat_checks=0
    for family in FAMILIES:
        initial=base/'sampled/g3-serial'/family;repeated=base/'sampled/g3-repeat'/family
        summary=json.loads((repeated/'summary.json').read_text())
        assert summary['fresh_process_repeat'] and summary['original_thread_unchanged']
        assert summary['mismatches']==0 and summary['network_attempts']==0
        first={(r['operator'],tuple(r['subset'])):r for r in read(initial/'checks.jsonl')}
        second=read(repeated/'checks.jsonl')
        assert len(first)==len(second)==summary['subset_checks']==30
        assert {(r['operator'],tuple(r['subset'])) for r in second}==set(first)
        for r in second:
            old=first[r['operator'],tuple(r['subset'])]
            assert r['match'] and r['verdict']==old['g3']['verdict']
            assert r['output']==old['actual_output']==old['gold_output']
            assert r['evidence']['problem'] is None
        repeat_checks+=len(second)
    # Refuse any partial/missing trial matrix or selectively removed units.
    assert combined['fixed_trials']==14060 and combined['sampled_trials']==9720
    assert combined['additional_control_trials']==180 and combined['confirmatory_instances']==243
    assert combined['g3_subset_checks']==repeat_checks==90
    pilot=read(base/'sampled/pilot-manifest.jsonl')
    confirm=read(base/'sampled/confirmatory-design/manifest.jsonl')
    assert len(pilot)==36 and len(confirm)==243
    assert {c['source_unit'] for c in pilot}.isdisjoint(c['source_unit'] for c in confirm)
    assert {len(c['parameters']) for c in pilot}.isdisjoint(len(c['parameters']) for c in confirm)
    assert {c['fault_mechanism'] for c in pilot}.isdisjoint(c['fault_mechanism'] for c in confirm)
    timing=read(base/'fixed/timing-serial/trials.jsonl')
    assert len(timing)==720
    accepted={'fixed_trial_records':14060,'confirmatory_trial_records':9720,'additional_control_records':180,
              'confirmatory_instances':243,'excluded_pilot_instances':36,'fresh_process_g3_checks':repeat_checks,
              'all_required_artifacts_present':True,'all_deterministic_repetitions_match':True,
              'held_out_sizes_and_fault_mechanisms_verified':True,'natural_failure_claim':False,
              'limitations':['All failures injected; inference limited to the specified synthetic generator.',
                             'Historical discarded-output archive mismatch remains unexplained and is retained as a limitation.']}
    (base/'ACCEPTANCE.json').write_text(json.dumps(accepted,indent=2)+'\n')
    # Copy immutable enrollment assets into the deliverable, and include a source
    # bundle so new/uncommitted experiment code is reproducible outside this VM.
    for source,destination in [(DESIGN,base/'design'),(DESIGN.parent/'implementation-audit',base/'implementation-audit')]:
        shutil.copytree(source,destination,dirs_exist_ok=True)
    files=[ROOT/'LICENSE',ROOT/'python/sherlock/pyproject.toml',ROOT/'python/sherlock/uv.lock',
           ROOT/'scripts/prospective-experiments.sh',ROOT/'scripts/complete-evidence.sh']
    files+=list((ROOT/'python/sherlock/src').rglob('*.py'))
    files+=list((ROOT/'python/sherlock/eval').glob('*.py'))
    files+=[ROOT/'python/sherlock/tests'/name for name in ('test_execution_gold.py','test_final_comparison.py','test_transfer_evidence.py')]
    files+=[path for path in DESIGN.rglob('*') if path.is_file()]
    files+=[path for path in (DESIGN.parent/'implementation-audit').rglob('*') if path.is_file()]
    files+=[DESIGN.parent/'additional-controls'/name for name in ('manifest.json','protocol.txt','freeze.json')]
    files+=[DESIGN.parent/'sampled'/name for name in ('protocol.md','pilot-manifest.jsonl','freeze.json')]
    files+=list((DESIGN.parent/'sampled/confirmatory-design').glob('*'))
    with tarfile.open(base/'SOURCE.tar.gz','w:gz') as archive:
        for source in sorted(set(files)):
            if source.is_file():archive.add(source,arcname=str(source.relative_to(ROOT)))
    lines=[]
    for path in sorted(base.rglob('*')):
        if path.is_file() and path.name!='SHA256SUMS':
            lines.append(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+str(path.relative_to(base)))
    (base/'SHA256SUMS').write_text('\n'.join(lines)+'\n')
    print(json.dumps(accepted))

if __name__=='__main__':main()
