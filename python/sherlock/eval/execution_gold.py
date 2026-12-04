"""Full-execution gold independent of all evaluated search implementations."""
import argparse
from copy import deepcopy
import hashlib
from itertools import combinations
import json
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[3]
DESIGN = ROOT / 'docs/eval/prospective_extension/design'


def powerset(candidates):
    return [frozenset(s) for k in range(len(candidates) + 1)
            for s in combinations(candidates, k)]


def family_bounds(table, domain=None):
    """Intersection/union of minimal families of every compatible completion.

    All subsets must be represented; missing observations must explicitly be
    unknown. Empty is included so a passing baseline cannot produce repairs.
    """
    universe = set().union(*table) if table else set()
    if set(table) != set(powerset(sorted(universe))):
        raise ValueError('table must contain the entire subset universe')
    if any(v not in ('pass', 'fail', 'unknown') for v in table.values()):
        raise ValueError('invalid verdict')
    guaranteed, possible = [], []
    for s in table if domain is None else domain:
        children = [v for t, v in table.items() if t < s]
        if table[s] == 'pass' and all(v == 'fail' for v in children):
            guaranteed.append(sorted(s))
        if table[s] != 'fail' and 'pass' not in children:
            possible.append(sorted(s))
    guaranteed.sort(); possible.sort()
    return {'guaranteed': guaranteed, 'possible': possible,
            'identified': guaranteed == possible,
            'exact_family': guaranteed if guaranteed == possible else None}


def audit_certificate(candidates, observations, returned, raw_complete, domain=None):
    table = {s: observations.get(s, 'unknown') for s in powerset(candidates)}
    bounds = family_bounds(table, domain)
    family = sorted(sorted(s) for s in returned)
    supported = all(s in bounds['guaranteed'] for s in family)
    valid = bounds['identified'] and family == bounds['exact_family']
    return {'repairs_supported': supported, 'certificate_valid': valid,
            'unsupported_completeness': bool(raw_complete and not valid), **bounds}


def execute(case, restored, operator, reference=None, clean=False):
    """Execute from the beginning. No checkpoints, search, or authored gold."""
    if operator not in ('configuration', 'message'):
        raise ValueError('unsupported intervention operator')
    if not set(restored) <= set(case['candidates']):
        raise ValueError('unknown candidate')
    state, trace = {}, []
    family = case['family']; inputs = case['input']
    if family not in ('parallel', 'sequential', 'invoice'):
        raise ValueError('unsupported workflow family')
    for event in case['candidates']:
        faulty = not clean and event in case['faults']
        if operator == 'configuration' and event in restored:
            faulty = False
        if event == 'irrelevant':
            value = 99
        elif family == 'parallel':
            value = {'a': inputs['x'] * 2, 'b': inputs['y'] + 1,
                     'c': inputs['x'] + inputs['y']}[event] + int(faulty)
        elif family == 'sequential':
            value = (inputs['x'] + 1 if event == 'a' else
                     state['a'] * 2 if event == 'b' else state['b'] + inputs['y']) + int(faulty)
        else:
            value = ('other' if faulty else inputs['sku']) if event == 'a' else (
                inputs['quantity'] if event == 'b' else 2) + int(faulty)
        if operator == 'message' and event in restored:
            if reference is None or event not in reference['state']:
                return {'verdict': 'unknown', 'reason': 'missing_reference_event', 'output': None, 'state': state, 'trace': trace}
            value = deepcopy(reference['state'][event])
        state[event] = value
        trace.append({'event': event, 'output': deepcopy(value)})
    request = json.dumps({k: state[k] for k in ('a', 'b', 'c')}, sort_keys=True)
    if case['missing_request'] and not clean and request != reference['request']:
        return {'verdict': 'unknown', 'reason': 'missing_exact_request', 'output': None,
                'state': state, 'trace': trace, 'request': request}
    if family == 'parallel':
        output = state['a'] + state['b'] + state['c']
        target = inputs['x'] * 2 + inputs['y'] + 1 + inputs['x'] + inputs['y']
    elif family == 'sequential':
        output = state['c']; target = (inputs['x'] + 1) * 2 + inputs['y']
    else:
        # Deterministic local structured-data tool; exact request and response logged.
        price = {'widget': 7, 'other': 11}[state['a']]
        output = {'total': price * state['b'] + state['c']}
        target = {'total': 7 * inputs['quantity'] + 2}
        trace.append({'tool': 'price_lookup', 'request': {'sku': state['a']}, 'response': price})
    return {'verdict': 'pass' if output == target else 'fail', 'reason': None,
            'output': output, 'state': state, 'trace': trace, 'request': request}


def collect(case):
    reference = execute(case, set(), 'configuration', clean=True)
    records, tables = [], {}
    for operator in ('configuration', 'message'):
        table = {}
        for subset in powerset(case['candidates']):
            start = time.perf_counter_ns()
            try:
                result = execute(case, subset, operator, reference)
            except Exception as exc:
                result = {'verdict': 'unknown', 'reason': 'execution_error',
                          'error': type(exc).__name__ + ': ' + str(exc), 'output': None}
            table[subset] = result['verdict']
            records.append({'case': case['id'], 'operator': operator, 'subset': sorted(subset),
                            'execution_ns': time.perf_counter_ns() - start, **result})
        tables[operator] = table
    left, right = records[:len(records)//2], records[len(records)//2:]
    mismatches, unknown = [], []
    for a, b in zip(left, right):
        if 'unknown' in (a['verdict'], b['verdict']):
            unknown.append(a['subset'])
        elif (a['verdict'], a['output']) != (b['verdict'], b['output']):
            mismatches.append(a['subset'])
    baseline = all(t[frozenset()] == 'fail' for t in tables.values())
    shared = not mismatches and not unknown and baseline and reference['verdict'] == 'pass'
    summary = {'case': case['id'], 'enrollment': 'retained', 'shared_eligible': shared,
               'reference': reference, 'empty_failed_both': baseline,
               'mismatching_subsets': mismatches, 'unknown_subsets': unknown,
               'gold': {op: family_bounds(t) for op, t in tables.items()},
               'actual_executions': len(records) + 1, 'model_calls': 0, 'tokens': 0}
    return records, summary


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    cases = [json.loads(line) for line in (DESIGN / 'manifest.jsonl').read_text().splitlines()]
    freeze = json.loads((DESIGN / 'freeze.json').read_text())
    for name, digest in freeze['sha256'].items():
        if hashlib.sha256((DESIGN / name).read_bytes()).hexdigest() != digest:
            raise ValueError('frozen design changed: ' + name)
    cases = [json.loads(line) for line in (DESIGN / 'manifest.jsonl').read_text().splitlines()]
    if len({c['id'] for c in cases}) != len(cases):
        raise ValueError('duplicate case identity')
    if any(len(c['candidates']) > 10 for c in cases):
        raise ValueError('primary exhaustive universe exceeds frozen limit')
    freeze = json.loads((DESIGN / "freeze.json").read_text())
    for name, digest in freeze["sha256"].items():
        if hashlib.sha256((DESIGN / name).read_bytes()).hexdigest() != digest:
            raise ValueError("frozen design changed: " + name)
    cases = [json.loads(line) for line in (DESIGN / "manifest.jsonl").read_text().splitlines()]
    args.out.mkdir(parents=True, exist_ok=False)
    metadata = {'freeze': freeze, 'implementation_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (args.out / 'provenance.json').write_text(json.dumps(metadata, indent=2)+'\n')
    with (args.out / 'executions.jsonl').open('w') as log, (args.out / 'ledger.jsonl').open('w') as ledger:
        for case in cases:
            records, summary = collect(case)
            for row in records:
                log.write(json.dumps(row, sort_keys=True)+'\n')
            ledger.write(json.dumps(summary, sort_keys=True)+'\n'); ledger.flush(); log.flush()
    print(f'Wrote execution gold and enrollment ledger for {len(cases)} cases to {args.out}')


if __name__ == '__main__':
    main()
