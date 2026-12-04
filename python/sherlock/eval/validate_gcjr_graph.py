"""Independent small-DAG specification census (no third-party dependencies)."""
from itertools import combinations
from gcjr_graph import Event, candidate_domain, search


def validate():
    # Every labeled forward DAG on four events, all agent partitions below,
    # every failed-empty Boolean outcome table on three candidate events.
    vertices = tuple('abcz')
    possible = list(combinations(vertices, 2))
    subsets = [frozenset(v for i, v in enumerate('abc') if mask >> i & 1) for mask in range(8)]
    comparisons = 0
    for graph in range(1 << len(possible)):
        edges = [edge for i, edge in enumerate(possible) if graph >> i & 1]
        # Specification uses a Boolean adjacency matrix and Floyd–Warshall,
        # independent of the implementation's per-source traversal.
        reach = {(u, v): (u, v) in edges for u in vertices for v in vertices}
        for k in vertices:
            for u in vertices:
                for v in vertices:
                    reach[u, v] |= reach[u, k] and reach[k, v]
        for agents in [('A', 'B', 'C'), ('A', 'A', 'C'), ('A', 'A', 'A')]:
            owners = dict(zip('abc', agents))
            expected = set()
            for s in subsets[1:]:
                if not all(reach[v, 'z'] for v in s):
                    continue
                if len(s) == 1:
                    expected.add(s)
                elif len(s) == 2:
                    u, v = sorted(s)
                    if owners[u] != owners[v] and not reach[u, v] and not reach[v, u]:
                        if any(reach[u, j] and reach[v, j] and (j == 'z' or reach[j, 'z'])
                               and sum(t == j for _, t in edges) >= 2 for j in vertices):
                            expected.add(s)
            events = [Event(v, owners.get(v, 'sink'), 'shared_workflow_node') for v in vertices]
            domain = candidate_domain(events, edges, 'abc', 'z')
            assert set(domain) == expected
            for outcomes in range(128):
                passing = {s for i, s in enumerate(subsets[1:]) if outcomes >> i & 1}
                gold = {s for s in passing if not any(t < s for t in passing)}
                found, complete, trace = search(domain, lambda s: 'pass' if s in passing else 'fail')
                assert set(found) == gold & expected and complete
                assert len(trace) == len({s for s, _ in trace})
                comparisons += 1
    print(f'{comparisons} graph/agent/outcome comparisons passed')


if __name__ == '__main__':
    validate()
