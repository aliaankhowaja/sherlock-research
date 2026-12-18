import pytest
from run import EVENTS, EDGES, METHODS, candidate_domain, evidence, run, subsets

def test_sequential_scope_and_accounting():
    names=['bias','extract','format']
    domain=candidate_domain(EVENTS,EDGES,names,'check')
    e,f=map(lambda n:frozenset([n]),names[1:])
    assert list(domain)==[e,f]
    oracle=lambda s:'pass' if e|f<=s else 'fail'
    for method in METHODS:
        target=domain if method=='gcjr' else subsets(names)
        for cap in (1,2,3,7,40):
            found,complete,trace=run(method,names,domain,oracle,cap)
            assert len(dict(trace))==len(trace)<=cap and all(s for s,v in trace)
            assert not complete or evidence(target,found,trace)
            if cap>=7:
                assert complete and found==([] if method=='gcjr' else [e|f])

def test_unknown_and_unsupported():
    names=['extract','format']
    domain=candidate_domain(EVENTS,EDGES,names,'check')
    ambiguous=lambda s:'pass' if len(s)==2 else 'abstain'
    with pytest.raises(ValueError):
        run('gcjr',names,domain,ambiguous,40)
    for m in METHODS[1:]:
        found,complete,trace=run(m,names,domain,ambiguous,40)
        assert found==[] and not complete and not evidence(subsets(names),found,trace)

def test_incorrect_partial_family():
    e,f=subsets(['extract','format'])[:2]
    found,complete,trace=run('direct',['extract','format'],[e,f],lambda s:'pass',1)
    assert found and set(found)!={e,f} and not complete and not evidence([e,f],found,trace)

def test_missing_domain_verdict_and_empty_family_have_distinct_records():
    from run import score
    names=['extract','format']
    space=subsets(names)
    domain=space[:2]
    table=dict.fromkeys(space,'abstain')
    row=score('id','test',names,space,domain,table,None,{},40,'gcjr')
    assert row['status']=='unsupported' and row['prediction'] is None
    assert row['empty'] is None and row['exact'] is None and row['queries']==0
    known=dict.fromkeys(space,'fail')
    known[space[-1]]='pass'
    row=score('id','test',names,space,domain,known,space[-1:],{},40,'gcjr')
    assert row['status']=='complete' and row['prediction']==[] and row['empty']
    assert row['domain_exact'] and not row['exact'] and not row['incorrect_nonempty']
