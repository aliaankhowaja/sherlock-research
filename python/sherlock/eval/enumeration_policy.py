"""Unpruned enumeration control, independent of gold/certificate modules."""
from itertools import combinations


def enumerate_search(candidates,oracle,cap,singleton_only=False):
    candidates=tuple(candidates)
    universe=[frozenset(c) for size in range(len(candidates)+1) for c in combinations(candidates,size)]
    observations={frozenset():'fail'}
    queries=[s for s in universe if len(s)==1] if singleton_only else universe[1:]
    for subset in queries[:cap]:
        result=oracle(subset)
        if result not in ('pass','fail','unknown'):raise ValueError(result)
        observations[subset]=result
    passing=[s for s,value in observations.items() if value=='pass']
    found=[]
    for subset in passing:
        # Check every strict subset directly. No monotonicity assumptions.
        children=(frozenset(child) for k in range(len(subset)) for child in combinations(sorted(subset),k))
        if all(observations.get(child)=='fail' for child in children):found.append(subset)
    # An unobserved/unknown subset can hide a minimal repair unless an observed
    # passing strict subset already rules out its minimality.
    unresolved=[s for s in universe if observations.get(s) not in ('pass','fail')]
    complete=not singleton_only and all(any(p < s for p in passing) for s in unresolved)
    return found,complete
