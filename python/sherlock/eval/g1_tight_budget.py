"""Replay the archived hosted G1 orderings at tight query caps (post-hoc, no model calls).

Each eligible planted case (|C| >= 2) has a full archived verdict table: the G0+G2, cap-40 run
queried every nonempty subset. We rebuild the effective order of every archived G1 pass exactly as
report_ablations.py does (G0 weight, then G1 score), rerun production search against that table at
each cap, and compare with G1 off. Writes docs/eval/final_ablations/g1_tight.csv.
Run from python/sherlock/: .venv/bin/python eval/g1_tight_budget.py
"""
import csv
import json
from pathlib import Path
from statistics import fmean

from sherlock.g3 import Verdict
from sherlock.search import Budget, search

ROOT = Path(__file__).resolve().parents[3]
planted = {r["id"]: r for r in map(json.loads, (ROOT / "docs/eval/final_ablations/planted.jsonl").read_text().splitlines())}
hosted = json.loads((ROOT / "docs/eval/pipeline_g1/pipeline_g1.json").read_text())


def table_of(row):
    run = next(r for r in row["runs"] if r["g0"] == 1 and r["g2"] == 1 and r["cap"] == 40)
    return run, {frozenset(s): v for s, v in run["trials"]}


def run(order, verdicts, cap):
    def oracle(restore):
        v = verdicts[frozenset(restore)]  # KeyError would mean the archived table is incomplete
        return Verdict(v, "archived", restored=list(restore), evidence={"cassette_miss": v == "abstain"})
    res = search(list(order), oracle, 0.0, Budget(max_trials=cap, max_size=len(order)))
    return res


rows, checks = [], 0
for case in hosted["cases"]:
    order = case["candidate_list"]
    if len(order) < 2:
        continue
    row = planted[case["id"]]
    archived, verdicts = table_of(row)
    assert len(verdicts) == 2 ** len(order) - 1, case["id"]
    gold = {frozenset(s) for s in row["gold"]}
    # Validation: replaying the archived order at cap 40 reproduces the archived run.
    ref = run(archived["order"], verdicts, 40)
    assert [frozenset(t["restored"]) for t in ref.trials] == [frozenset(s) for s, _ in archived["trials"]], case["id"]
    checks += 1
    for cap in range(1, 2 ** len(order)):
        def score(o):
            r = run(o, verdicts, cap)
            found = {frozenset(s) for s in r.minimal_sets}
            first = min((t["n"] for t in r.trials if frozenset(t["restored"]) in gold), default=None)
            return found == gold, bool(r.complete and found == gold), len(r.trials), first
        base = score(order)
        for name in ("small", "big", "full"):
            for batch in case["variants"][name]["g1"]["per_pass_scores"]:
                eff = sorted(order, key=lambda n: (-row["weights"][n], batch.get(n) is None, -(batch.get(n) or 0), n))
                got = score(eff)
                rows.append(dict(id=case["id"], size=len(order), cap=cap, variant=name, changed=int(eff != order),
                                 exact=int(got[0]), exact_off=int(base[0]), certified=int(got[1]),
                                 certified_off=int(base[1]), queries=got[2], queries_off=base[2],
                                 first_gold=got[3] or "", first_gold_off=base[3] or ""))

out = ROOT / "docs/eval/final_ablations/g1_tight.csv"
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f"{checks} archived cap-40 runs reproduced; {len(rows)} rows -> {out.relative_to(ROOT)}")
for cap in sorted({r["cap"] for r in rows}):
    for name in ("small", "big", "full"):
        rs = [r for r in rows if r["cap"] == cap and r["variant"] == name]
        print(cap, name, len(rs), "changed", sum(r["changed"] for r in rs),
              "d_exact", sum(r["exact"] - r["exact_off"] for r in rs),
              "d_cert", sum(r["certified"] - r["certified_off"] for r in rs),
              "d_queries", round(fmean(r["queries"] - r["queries_off"] for r in rs), 3))
