import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'eval'))
from execution_gold import powerset
from final_comparison import METHODS, trial
from gcjr_graph import Event, candidate_domain


def problem():
    names=['a','b','c']
    c={'id':'test','suite':'test','candidates':names}
    domain=candidate_domain([Event(n,n,n) for n in names+['out']],[(n,'out') for n in names],names,'out')
    table={s:'pass' if {'a','b'}<=s or {'c'}<=s else 'fail' for s in powerset(names)}
    return c,domain,table


def test_full_comparison_alternatives_and_certificates():
    c,domain,table=problem()
    for method in METHODS:
        result=trial(c,'shared_boolean',table,domain,True,c['candidates'],method,'full')
        if method!='singleton_only':
            assert result['exact'] and result['domain_exact']
        if method in ('sherlock_direct','exhaustive'):
            assert result['unrestricted_audit']['certificate_valid']
        if method=='gcjr_reimplementation':
            assert result['declared_audit']['certificate_valid']


def test_budget_and_unknown_are_explicit():
    c,domain,table=problem()
    for method in METHODS:
        r=trial(c,'shared_boolean',table,domain,True,c['candidates'],method,1)
        assert len(r['queries'])<=1
    table[frozenset('a')]='unknown'
    r=trial(c,'shared_boolean',table,domain,True,c['candidates'],'gcjr_reimplementation','full')
    assert r['status']=='unsupported' and not r['queries']


def test_nonmonotone_minimal_repair_is_not_pruned_by_failing_full():
    c,domain,table=problem()
    table={s:'pass' if s==frozenset('a') else 'fail' for s in table}
    for method in ('gcjr_reimplementation','sherlock_direct','exhaustive'):
        r=trial(c,'shared_boolean',table,domain,True,c['candidates'],method,'full')
        assert r['exact'] and not r['declared_audit']['unsupported_completeness']
