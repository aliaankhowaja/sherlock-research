"""GCJR reimplementation of Li et al. (2608.29228v2), equations 3–4.

Event dependencies, not workflow-node adjacency, define reachability. The caller
supplies the declared intervenable events and an observed failed empty replay.
No inference about unrestricted completeness is made.
"""
from dataclasses import dataclass
from itertools import combinations


@dataclass(frozen=True)
class Event:
    identity: str
    agent: str
    workflow_node: str


def candidate_domain(events, edges, candidates, sink):
    events = tuple(events)
    ids = {e.identity for e in events}
    if len(ids) != len(events):
        raise ValueError('duplicate event identity')
    candidates = tuple(candidates)
    if len(set(candidates)) != len(candidates) or not set(candidates) <= ids or sink not in ids:
        raise ValueError('invalid candidates or sink')
    successors = {v: set() for v in ids}
    predecessors = {v: set() for v in ids}
    for u, v in edges:
        if u not in ids or v not in ids:
            raise ValueError('unknown edge endpoint')
        successors[u].add(v)
        predecessors[v].add(u)
    reach = {}
    for u in ids:
        seen, pending = set(), list(successors[u])
        while pending:
            v = pending.pop()
            if v not in seen:
                seen.add(v)
                pending.extend(successors[v])
        if u in seen:
            raise ValueError('execution graph must be acyclic')
        reach[u] = seen
    sliced = {v for v in ids if v == sink or sink in reach[v]}
    eligible = [v for v in candidates if v in sliced]
    joins = {v for v in sliced if len(predecessors[v]) >= 2}
    agents = {e.identity: e.agent for e in events}
    pairs = [frozenset((u, v)) for u, v in combinations(eligible, 2)
             if agents[u] != agents[v] and v not in reach[u] and u not in reach[v]
             and reach[u] & reach[v] & joins]
    return tuple([frozenset((v,)) for v in eligible] + pairs)


def search(domain, oracle, cap=None, empty_verdict='fail'):
    """Fully observed published rule; budget caps are an evaluation adaptation.

    Returns family, domain-completeness, and complete queried verdict trace.
    Unknown outcomes are rejected, never silently treated as failures.
    """
    if empty_verdict != 'fail':
        raise ValueError('requires observed failed empty intervention')
    domain = tuple(domain)
    if any(len(s) not in (1, 2) for s in domain):
        raise ValueError('only singleton/pair domain supported')
    if any(frozenset((v,)) not in domain for s in domain for v in s):
        raise ValueError('domain must contain constituent singletons')
    found, trace = [], []
    for subset in sorted(dict.fromkeys(domain), key=len):
        if any(child <= subset for child in found):
            continue
        if cap is not None and len(trace) >= cap:
            return found, False, trace
        verdict = oracle(subset)
        if verdict not in ('pass', 'fail'):
            raise ValueError('published-rule comparison requires fully observed outcomes')
        trace.append((subset, verdict))
        if verdict == 'pass':
            found.append(subset)
    return found, True, trace
