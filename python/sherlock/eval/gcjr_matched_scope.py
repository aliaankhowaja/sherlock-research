"""Matched-scope check on the synthetic holdout (post-hoc, archived verdicts only).

Direct search (Algorithm 3) is restricted to GCJR's declared domain: visit the domain sets by size,
then candidate order, skip any set containing an observed pass, and query the rest. On these fully
observed tables this certifies exactly GCJR's domain-relative family. We compare its query count with
the archived GCJR reimplementation at full budget for every source and operator.
Writes docs/eval/final_ablations/gcjr_matched_scope.csv.
Run from the repository root: python3 python/sherlock/eval/gcjr_matched_scope.py
"""
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "docs/eval/prospective_extension/sampled/confirmatory-run1"

verdict = {}
for line in (RUN / "executions.jsonl").read_text().splitlines():
    e = json.loads(line)
    verdict[e["case"], e["operator"], frozenset(e["subset"])] = e["verdict"]

rows = []
for line in (RUN / "trials.jsonl").read_text().splitlines():
    t = json.loads(line)
    if t["method"] != "gcjr_reimplementation" or t["budget"] != "full":
        continue
    rank = {n: i for i, n in enumerate(t["order"])}
    domain = sorted((frozenset(s) for s in t["domain"]), key=lambda s: (len(s), sorted(rank[n] for n in s)))
    passes, queried = [], 0
    for s in domain:
        if any(p <= s for p in passes):
            continue
        queried += 1
        v = verdict[t["case"], t["operator"], s]
        assert v in ("pass", "fail"), (t["case"], v)  # holdout tables have no unknown verdicts
        if v == "pass":
            passes.append(s)
    found = {frozenset(s) for s in t["returned"]}
    rows.append(dict(case=t["case"], family=t["family"], operator=t["operator"],
                     common_domain=int(bool(t["shared_eligible"] and t["common_domain"])),
                     domain_size=len(domain), restricted_direct_queries=queried,
                     gcjr_queries=t["distinct_queries"], same_family=int(found == set(passes))))

out = ROOT / "docs/eval/final_ablations/gcjr_matched_scope.csv"
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
diff = [r for r in rows if r["restricted_direct_queries"] != r["gcjr_queries"] or not r["same_family"]]
print(f"{len(rows)} source/operator rows; {len(diff)} differ in queries or family -> {out.relative_to(ROOT)}")
common = [r for r in rows if r["common_domain"] and r["operator"] == "configuration"]
by = defaultdict(list)
for r in common:
    by[r["family"]].append(r["restricted_direct_queries"] - r["gcjr_queries"])
print("common-domain sources:", len(common), "family-balanced mean difference:",
      round(fmean(fmean(v) for v in by.values()), 3))
