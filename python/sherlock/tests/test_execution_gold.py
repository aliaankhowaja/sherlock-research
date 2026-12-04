import importlib.util
from pathlib import Path
from itertools import product

spec = importlib.util.spec_from_file_location('execution_gold', Path(__file__).parents[1] / 'eval/execution_gold.py')
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


def test_partial_families_against_all_completions():
    subsets = g.powerset(['a', 'b'])
    for values in product(('pass', 'fail', 'unknown'), repeat=4):
        table = dict(zip(subsets, values))
        unknown = [s for s in table if table[s] == 'unknown']
        families = []
        for bits in product(('pass', 'fail'), repeat=len(unknown)):
            completed = table | dict(zip(unknown, bits))
            passing = {s for s in completed if completed[s] == 'pass'}
            families.append({s for s in passing if not any(t < s for t in passing)})
        bounds = g.family_bounds(table)
        assert {frozenset(s) for s in bounds['guaranteed']} == set.intersection(*families)
        assert {frozenset(s) for s in bounds['possible']} == set.union(*families)
        assert bounds['identified'] == all(f == families[0] for f in families)


def fixture(family):
    return {'id': 'test', 'family': family, 'input': {'x': 2, 'y': 4, 'quantity': 2, 'sku': 'widget'},
            'candidates': ['a','b','c','irrelevant'], 'faults': ['a','b'], 'missing_request': False}


def test_sequential_operators_are_not_equivalent():
    case = fixture('sequential')
    reference = g.execute(case, [], 'configuration', clean=True)
    config = g.execute(case, ['b'], 'configuration', reference)
    message = g.execute(case, ['b'], 'message', reference)
    assert config['output'] == 12 and message['output'] == 10
    _, summary = g.collect(case)
    assert summary['mismatching_subsets'] and not summary['shared_eligible']


def test_parallel_equivalence_and_execution_gold():
    rows, summary = g.collect(fixture('parallel'))
    assert len(rows) == 32 and summary['actual_executions'] == 33
    assert summary['shared_eligible']
    assert summary['gold']['configuration']['exact_family'] == [['a','b']]


def test_missing_requests_remain_unknown():
    case = fixture('invoice'); case['missing_request'] = True
    _, summary = g.collect(case)
    assert summary['unknown_subsets'] and not summary['shared_eligible']
    assert summary['gold']['message']['exact_family'] is None


def test_unqueried_subsets_do_not_certify_completeness():
    audit = g.audit_certificate(['a','b'], {frozenset(): 'fail', frozenset('a'): 'pass'}, [['a']], True)
    assert audit['repairs_supported'] and audit['unsupported_completeness']
