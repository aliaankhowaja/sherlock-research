For the complete package, including sampled transfer and actual G3 integration, use [COMPLETE_REPRODUCTION.md](COMPLETE_REPRODUCTION.md). The commands below reproduce the earlier fixed-census stage.

# Reproduce the fixed-census release

From the repository root, after installing the locked Python 3.13 environment:

```sh
bash scripts/prospective-experiments.sh /tmp/sherlock-complete-reproduction
```

The destination must not exist. This runs meaningful unit/specification tests,
independent execution gold twice, all policy comparisons twice, LangGraph
checkpoint/full-run comparisons twice, isolated serial timing, record validation,
and report generation. The command refuses to overwrite previous experiments.
No network, model calls or paid inference is needed after dependency setup.
CPU and interpreter metadata, source hashes, lock hash and MIT license hash are
saved in verification.json. The protocol seeds and enrollment freezes are in
`design/`; the original lockfile is python/sherlock/uv.lock.

Small smoke test:

```sh
python/sherlock/.venv/bin/python -m pytest python/sherlock/tests/test_execution_gold.py python/sherlock/tests/test_final_comparison.py -q
python/sherlock/.venv/bin/python python/sherlock/eval/validate_gcjr_graph.py
```

The finalized retained run is `release/`. Its FINAL_REPORT.md and
final-report.json are generated entirely from retained trial logs. verification.json
records complete repeat equality and the runtime environment. Gold logs include
reference and empty executions, unknown outcomes and per-subset outputs. Trial
logs include all methods, budgets, candidate orders, returned families, verdicts,
raw completeness and independent evidence audits. Checkpoint logs include full,
forked and gold results per subset. Timings separate cached lookup from live
full execution and record three repetitions. Costs exclude reference collection
from search latency and record reference setup executions separately.

To regenerate only the report:

```sh
python/sherlock/.venv/bin/python python/sherlock/eval/report_final_comparison.py --base docs/eval/prospective_extension/release
```

To independently revalidate retained logs:

```sh
python/sherlock/.venv/bin/python python/sherlock/eval/verify_experiment_release.py --base docs/eval/prospective_extension/release
```

This release completes the explicitly bounded fixed-census protocol v2. It does
not establish sampled transfer, natural-failure performance, or fresh production
G3 integration. Those claims are withheld, not inferred from the controlled
cases. The earlier 185-question corpus and 86-case final evaluation remain
separate regression evidence. Read the generated limitations before citing any
comparison. GCJR is not penalized for an unrestricted completeness claim it did
not make. No confidence interval treats the fixed census as sampled applications.
