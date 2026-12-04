# Sherlock experimental evidence

**Current completed package:** [combined report](final-release/COMPLETE_REPORT.md),
[acceptance checks](final-release/ACCEPTANCE.json),
[one-command reproduction](COMPLETE_REPRODUCTION.md), and
[source bundle](final-release/SOURCE.tar.gz).

It includes the fixed controls, a pilot-sized 243-instance synthetic holdout,
independent execution gold, actual production G3 validation and fresh-process
rechecks, paired uncertainty estimates, and serial runtime measurements. All
failures are injected; natural-failure and deployment claims are excluded.
The historical notes below are preserved for provenance and are superseded by
this completed package.

## Historical audit and implementation status

**Earlier fixed-census release:** [report](release/FINAL_REPORT.md),
[reproduction commands](REPRODUCE.md), and [verification](release/verification.json).
The historical notes below preserve intermediate states; current completion scope
is protocol v2. No sampled-transfer or natural-failure claim is made.


This work extends earlier exploratory experiments. It is not preregistration of
the project. No new workflow results have been collected. The initial finite-coverage design and 12-case manifest are now frozen in
`design/`, with SHA256 hashes recorded before execution. This is not yet the
full sampled transfer study. No diagnosis results were used for enrollment.

## Reproduction audit

Baseline commit: `eebde1444bcc140d4d03adf76b74f9bfac229979`.
The two fresh-process outputs in `audit/` match the archived
`../policy_comparison/shared_gcjr.csv` byte for byte (384 data rows each).
`audit/environment.json` records hashes, installed dependency versions and host
information. The local interpreter is Python 3.10.12, outside the project's
>=3.12,<3.14 requirement; neither the locked virtual environment nor uv is
available. This is a successful symbolic output reproduction in a different
environment, not a locked-environment or live-runtime reproduction. Archived
results have not been modified. Live timing reproduction is pending.

## Claim-to-evidence inventory

| Claim | Existing evidence | Scope and limitation |
| --- | --- | --- |
| Shared-policy correctness | policy_comparison/shared_gcjr.csv | Finite census on two authored graphs; not independent applications |
| Query efficiency | Same CSV, query_masks | Deterministic oracle queries; compare only at matched recovery |
| Direct certificate correctness | evidence_search.py validate() | Exhaustive three-candidate partial tables; not runtime validation |
| Production completeness | final_ablations/evidence_search.csv | Raw flags require independent auditing; non-monotone counterexamples prevent an unrestricted claim |
| Live execution cost | policy_comparison/live_timing.csv | Selected 12-question ASGI sample, two repeats; new protocol requires three |
| Transfer | Existing 185-question solver regression | Authored fault conditions; not fresh structures or natural failures |

## General graph implementation

`python/sherlock/eval/gcjr_graph.py` implements equations 3–4 and the search
sequence of [Li et al., Section II](https://arxiv.org/html/2608.29228v2).
This is a reimplementation, not original author code. Event identity, owner
agent, and workflow node are separate fields. Edges express event dependencies.
Eligible joins are sliced events with original-graph indegree at least two;
reachability is transitive. The sink is included in the backward slice. The
caller supplies intervenable events and the observed failed-empty verdict.
Unknown outcomes are rejected by this published-rule implementation. Budget
truncation is an explicitly added evaluation adapter; completeness refers only
to the constructed domain. Empty-reference execution must be accounted for by
an experiment runner even when it is reused by all policies.

Potential modeling ambiguity: mapping runtime messages/actions to dependency
edges and declared intervention candidates is backend-specific. Workflow-node
adjacency is not sufficient when a node emits multiple events. This module does
not claim to construct that mapping from a trace.

The independent specification uses Floyd–Warshall reachability, independently
constructs the domain, and computes global minimal families from all subsets.
It checks 24,576 combinations of four-event DAGs, agent ownership, and arbitrary
outcome tables. These are algorithm tests, not naturally occurring failures.
They cover irrelevant candidates, transitive paths, sequential and same-agent
exclusions, alternative repairs, necessary pairs/triples, and non-monotonicity.
The census does not replace larger multiple-join fixtures or backend tests.

From the repository root, the dependency-free smoke command is:

```sh
python3 python/sherlock/eval/validate_gcjr_graph.py
```

The existing shared runner remains unchanged to preserve its archival contract.
The general implementation has not yet been integrated into a new trial runner.

## Remaining acceptance gates

1. Identify and access the existing GCP CPU server; reproduce using lockfiles.
2. Freeze prospective protocol, executable case manifest, enrollment ledger,
   pilot precision rule and analysis plan before diagnosis of new cases.
3. Implement independent execution gold and partial-evidence certificate audit.
4. Implement and verify both intervention operators on fresh workflow families;
   retain mismatches and unsupported cases rather than pooling them.
5. Run all five methods with budgets 3, 10, 40 and full; preserve full traces,
   domain-specific scoring, costs and reasons for abstention.
6. Generate tables from logs; run paired timing repetitions and sampling-based
   analyses only where independent sampling units justify them.
7. Enroll natural failures prospectively or explicitly restrict practical claims.

No natural failures, fresh workflow comparisons, confidence intervals, or timing
improvements are claimed by this extension yet. No additional compute requested.

## Experiment VM provisioned (2026-12-03)

The user confirmed this workspace is the final experiment VM. Installed uv
0.13.12, managed CPython 3.13.18, and both project environments with
`uv sync --locked --python 3.13`. Lockfiles were unchanged. DVC 3.67.1 with
GCS support is installed as an isolated uv tool; `dvc pull data.dvc` fetched
192 objects and restored 191 dataset files. Git, make, GCC, curl and gcloud
were already available. No GPU/model downloads or paid inference were needed.
`audit/vm-environment.json` records hardware and engine dependencies;
`audit/dvc-requirements.txt` records the auxiliary DVC environment.
The shared CSV also matches the archive in two fresh Python 3.13 processes.
The earlier Python 3.10 audit remains preserved as historical provenance.

To recreate the environments after installing uv:

```sh
uv python install 3.13.18
uv sync --locked --python 3.13.18 --project python/sherlock
uv sync --locked --python 3.13.18 --project harness
uv tool install --python 3.13.18 'dvc[gs]==3.67.1' --constraints docs/eval/prospective_extension/audit/dvc-requirements.txt
dvc pull data.dvc
make test
```

Executables are in `$HOME/.local/bin`; add that directory to PATH if needed.

VM verification outcome: 199 harness tests and 372 engine tests passed. The
24,576 GCJR specification checks passed. However, the final `make test`
`run_eval.py --check` step returned a mismatch against archived results.json.
The full log is preserved in `audit/vm-verification.log`. This check does not
save its generated result unless `--out` is also provided, so the field-level
cause remains unresolved. No archive was overwritten. Before new experiments,
repeat with both `--check ../../docs/eval/results.json` and
`--out ../../docs/eval/prospective_extension/reproduction` from python/sherlock,
and investigate the saved differences. Environment installation is complete;
the full experimental reproduction acceptance gate is not yet satisfied.

## Frozen execution-gold stage

See `design/protocol.md`, `design/manifest.jsonl`, and `design/freeze.json`.
The independent full-execution runner is `python/sherlock/eval/execution_gold.py`.
It imports no search policy. Both fresh-process runs are retained in `gold/`;
`gold/verification.json` records their deterministic agreement excluding timing.
All 12 enrolled cases are retained. Six qualify for shared-outcome pooling;
three sequential cases have observed operator mismatches; three missing-request
controls remain unidentifiable and cannot establish shared equivalence. Each run
executes 396 full workflows (including references). These are synthetic local
executions, not LangGraph checkpoint forks or sampled practical failures.

Smoke test: `python/sherlock/.venv/bin/python -m pytest python/sherlock/tests/test_execution_gold.py -q`.
Five tests cover partial-evidence bounds against all compatible completions,
operator mismatch, exact executable gold, missing requests and unsupported
completeness claims. The earlier final-evaluation mismatch is followed by a
successful full rerun documented in `reproduction/VERIFICATION.md`; its original
cause remains unknown. The freeze records this limitation.
