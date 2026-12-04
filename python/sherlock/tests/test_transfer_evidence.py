import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'eval'))
from sampled_transfer import make_case,execute,gold,FAMILIES,expected_answer
from execution_gold import powerset
from gcjr_graph import Event,candidate_domain,search
from report_sampled_transfer import bootstrap


def test_holdout_contract_and_execution_baselines():
    for family in FAMILIES:
        pilot=make_case(family,99,'pilot');held=make_case(family,99,'confirmatory')
        assert len(pilot['parameters'])==3 and len(held['parameters']) in (4,5,6)
        assert pilot['fault_mechanism']!=held['fault_mechanism']
        records,tables,ledger=gold(held)
        for op,table in tables.items():
            assert table[frozenset()]=='fail'
            assert table[frozenset(held['candidates'])]=='pass'
            assert len(table)==2**len(held['candidates'])
        assert ledger['enrollment']=='retained'


def test_structured_tool_uses_declared_exact_sku():
    case=make_case('structured_invoice',100,'confirmatory')
    reference=execute(case,[],'configuration',clean=True)
    assert len(reference['tool_calls'])==len(case['parameters'])
    assert reference['output']==str(sum(p['price']*p['quantity'] for p in case['parameters']))


def test_multiple_joins_transitive_slice_and_agent_identity():
    ids=['a','b','c','j1','j2','out','irrelevant']
    events=[Event(v,'same' if v in ('a','c') else v,'shared_node') for v in ids]
    edges=[('a','j1'),('b','j1'),('j1','j2'),('c','j2'),('j2','out')]
    domain=candidate_domain(events,edges,['a','b','c','j1','irrelevant'],'out')
    assert frozenset(['a','b']) in domain
    assert frozenset(['b','c']) in domain
    assert frozenset(['c','j1']) in domain
    assert frozenset(['a','c']) not in domain
    assert frozenset(['a','j1']) not in domain
    assert frozenset(['irrelevant']) not in domain
    passing={frozenset(['c']),frozenset(['a','b'])}
    found,complete,trace=search(domain,lambda s:'pass' if s in passing else 'fail')
    assert set(found)==passing and complete
    assert all(s!=frozenset(['b','c']) for s,_ in trace)


def test_bootstrap_paired_stratified_mean():
    result=bootstrap({'a':[1,1,1],'b':[-1,-1]},draws=100)
    assert result['estimate']==0 and result['ci95']==[0,0] and result['clusters']==5


def test_reference_is_not_accepted_by_construction():
    case=make_case('sequential_transform',101,'confirmatory')
    reference=execute(case,[],'configuration',clean=True)
    assert reference['output']==expected_answer(case)
    bogus={**reference,'output':'not an answer'}
    result=execute(case,[],'configuration',bogus)
    assert result['verdict']=='fail'
    repaired=execute(case,case['candidates'],'configuration',bogus)
    assert repaired['verdict']=='pass'  # task checker does not trust reference's answer


def test_independent_enumerator_against_compatible_completions():
    from itertools import product
    from enumeration_policy import enumerate_search
    from execution_gold import family_bounds
    subsets=powerset(['a','b','c'])
    for values in product(('pass','fail','unknown'),repeat=7):
        table={frozenset():'fail',**dict(zip(subsets[1:],values))}
        found,complete=enumerate_search(['a','b','c'],table.__getitem__,7)
        expected=family_bounds(table)
        assert sorted(sorted(s) for s in found)==expected['guaranteed']
        assert complete==expected['identified']
