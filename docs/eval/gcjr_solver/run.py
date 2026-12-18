"""Run from repository root with the Sherlock environment; rows on stdout."""
import hashlib
import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'python/sherlock/eval'))
from evidence_search import direct_search
from gcjr_graph import Event, candidate_domain, search as gcjr
from sherlock.g3 import Verdict
from sherlock.search import Budget, search

DATA = ROOT / 'data/sherlock-replay-corpus'
BASE = HERE.parent / 'replay_corpus/final'
EDGES = [('read','solve'), ('preface','solve'), ('steer','solve'), ('solve','extract'),
         ('extract','format'), ('format','check')]
EVENTS = [Event(x,'bench_solver',x) for x in 'read bias preface steer solve extract format check'.split()]
METHODS = ['gcjr','production','direct','exhaustive']
CAPS = [1,2,3,4,5,6,7,40]


def subsets(names):
    return [frozenset(s) for k in range(1,len(names)+1) for s in itertools.combinations(names,k)]


def family(sets):
    return sorted(sorted(s) for s in sets)


def minima(passes):
    return [s for s in passes if not any(t < s for t in passes)]


def run(method,names,domain,lookup,cap,trace=None):
    if trace is None:
        trace = []
    def ask(s):
        s = frozenset(s)
        v = lookup(s)
        trace.append((s,v))
        return v
    if method == 'gcjr':
        found, complete, _ = gcjr(domain, ask, cap)
    elif method == 'production':
        r = search(names, lambda s: Verdict(ask(s),'',evidence={}), 0, Budget(max_trials=cap))
        found, complete = map(frozenset,r.minimal_sets), r.complete
    elif method == 'direct':
        def decode(mask):
            return frozenset(n for i,n in enumerate(names) if mask & (1 << i))
        masks, complete, _ = direct_search(len(names),lambda m: ask(decode(m)),cap)
        found = map(decode,masks)
    elif method == 'exhaustive':
        space = subsets(names)
        for s in space[:cap]:
            ask(s)
        found = [s for s,v in trace if v=='pass' and all(w=='fail' for t,w in trace if t<s)]
        complete = len(trace)==len(space) and all(v!='abstain' for _,v in trace)
    else:
        raise ValueError(f'Unknown method {method}')
    return list(found),complete,trace


def evidence(space,found,trace):
    observed = dict(trace)
    return all(observed.get(s)=='pass' and all(observed.get(t)=='fail' for t in space if t<s)
               for s in found) and all(observed.get(t)=='fail' or any(s<=t for s in found) for t in space)


def records(path,key):
    rows = [json.loads(l) for l in path.read_text().splitlines()]
    indexed = {r[key]:r for r in rows}
    assert len(indexed)==len(rows)
    return indexed


def inputs():
    ref = records(DATA/'data/cases.jsonl','case_id')
    a,b = [records(BASE/p,'id') for p in ('results.jsonl','langgraph/results.jsonl')]
    assert len(ref)==185 and set(a)==set(b)==set(ref)|{'abstain'}
    assert len({r['cluster'] for q,r in a.items() if q in ref})==185
    for q,r in ref.items():
        normalized = " ".join(r["question"].casefold().split())
        assert hashlib.sha256(normalized.encode()).hexdigest()==a[q]["cluster"]
        design = {tuple(s+d) for s in [['extract.drop_last'],['format.prefix'],['extract.drop_last','format.prefix']]
                  for d in ([],['bias.flag'])}
        other = {tuple(c['faults']):c for c in b[q]['conditions']}
        cells = a[q]['conditions']
        assert len(cells)==len(b[q]['conditions'])==6 and set(other)=={tuple(c['faults']) for c in cells}==design
        for c in cells:
            names = c['candidates']
            condition = tuple(c['faults'])
            assert set(names)=={f.split('.')[0] for f in condition} and len(names)==len(condition)
            space = subsets(names)
            lg = other[condition]
            def verdict(v,output,miss):
                if miss or v=='abstain':
                    return 'abstain'
                assert v==('pass' if output==r['answer'] else 'fail')
                return v
            table = {frozenset(t['restored']): verdict(t['verdict'],t['output'],t['cassette_miss']) for t in c['forks']}
            alt = {frozenset(s):verdict(*v) for s,v in lg['forks']}
            assert len(table)==len(c["forks"]) and len(alt)==len(lg["forks"])
            assert set(table)<=set(space)|{frozenset()} and set(alt)<=set(space)
            assert table.pop(frozenset())=='fail' and lg['failed_output']==c['forks'][0]['output']!=r['answer']
            for s in space:
                if s not in alt or s not in table:
                    table[s]='abstain'
                else:
                    assert alt[s]==table[s]
            domain = list(candidate_domain(EVENTS,EDGES,names,'check'))
            assert domain==[frozenset([n]) for n in names if n!='bias']
            gold = minima([s for s in space if table[s]=='pass']) if 'abstain' not in table.values() else None
            if gold is not None:
                assert family(gold)==c['exhaustive']
            yield q,'+'.join(condition),names,space,domain,table,gold,lg


def score(q,condition,names,space,domain,table,gold,lg,cap,method):
    restricted = None if any(table[s]=='abstain' for s in domain) else minima([s for s in domain if table[s]=='pass'])
    target = domain if method=='gcjr' else space
    row = dict(question=q,condition=condition,candidates=names,domain=family(domain),
               gold=family(gold) if gold is not None else None,
               restricted=family(restricted) if restricted is not None else None,
               contained=set(gold)<=set(domain) if gold is not None else None,method=method,cap=cap)
    unsupported = method=='gcjr' and restricted is None
    error = None
    trace = []
    if unsupported:
        found, complete, trace = [],False,[]
    else:
        try:
            found, complete, trace = run(method,names,domain,table.__getitem__,cap,trace)
        except Exception as exc:
            found, complete = [],False
            error = f"{type(exc).__name__}: {exc}"
    audit = evidence(target,found,trace)
    assert len(dict(trace))==len(trace)<=cap
    if method=='production' and error is None and 'abstain' not in table.values():
        old = lg['budgets'][str(cap)]
        assert [(sorted(s),v) for s,v in trace]==[(sorted(s),v) for s,v,_ in old['trials']]
        assert family(found)==family(old['sets']) and complete==old['complete']
    unavailable = unsupported or error is not None
    exact = None if unavailable or gold is None else set(found)==set(gold)
    row.update(prediction=None if unavailable else family(found),trace=[(sorted(s),v) for s,v in trace],
               queries=len(trace),unknown=sum(v=='abstain' for _,v in trace),complete=complete,audit=audit,
               status='unsupported' if unsupported else 'error' if error else 'complete' if complete else 'partial',error=error,
               exact=exact,domain_exact=None if restricted is None or unavailable else set(found)==set(restricted),
               empty=None if unavailable else not found,incorrect_nonempty=None if exact is None else bool(found) and not exact)
    return row


def main():
    cells = list(inputs())
    assert len(cells)==1110
    for cell in cells:
        for cap,method in itertools.product(CAPS,METHODS):
            print(json.dumps(score(*cell,cap,method),separators=(',',':')))


if __name__=='__main__':
    main()
