# Completed experimental evidence package

The package contains 14,060 fixed-census policy trials and 9,720 confirmatory policy trials, each repeated in a fresh process. The sampled holdout has 243 independent synthetic workflow instances; 36 pilot instances are excluded from confirmatory estimates.

Production G3 passes all 90 exhaustive nonempty-subset checks across the three prospectively selected integration cases and both intervention operators. Clean references, failed empty runs, original-thread immutability, applied context and downstream reruns are verified. There are no network/model calls.

## Main findings

- GCJR and direct search tie in common-domain exact recovery. GCJR uses fewer queries there; no Sherlock query-superiority claim is supported.
- Direct search covers repairs outside GCJR’s domain and provides stronger observed-evidence completeness guarantees than production search on the non-monotone controls.
- The sampled holdout extends the test to new graph sizes and a held-out corruption mechanism. It remains a synthetic-generator study, not evidence of natural-failure or deployment accuracy.

## Confirmatory paired effects

| Direct minus comparator | Source clusters | Effect | 95% paired CI |
|---|---:|---:|---|
| direct_vs_gcjr_exact | 128 | 0 | [0, 0] |
| direct_vs_gcjr_matched_queries | 128 | 35.3006 | [29.785527544351073, 40.86946778711485] |
| direct_vs_production_unsupported_complete | 243 | -0.361288 | [-0.4225607285036592, -0.299015130617791] |
| direct_vs_exhaustive_matched_certified_queries | 243 | -31.5042 | [-34.28916950174191, -28.791305428700838] |

Intervals use 10,000 paired, stratified bootstrap draws with source-instance clustering. Multiple operators are aggregated within source. Intervals are marginal; no significance tests are performed. A zero-width bootstrap interval does not prove zero population error.

## Actual production G3 timing

One worker, serial runs, one warm-up per policy/operator and three measured repetitions. Server startup is excluded; reference/failed-run setup is shared and reported separately. These three prospectively selected cases are fixed integration checks, not a timing-population sample.

| Method | Runs | Mean search including replay (s) | Mean policy-only (s) | Mean including shared setup (s) | Actual forks |
|---|---:|---:|---:|---:|---:|
| gcjr_reimplementation | 18 | 4.3892 | 0.000066 | 6.4131 | 78 |
| sherlock_production | 18 | 10.4698 | 0.000572 | 12.4936 | 186 |
| sherlock_direct | 18 | 9.4534 | 0.000168 | 11.4772 | 168 |
| exhaustive | 18 | 15.1974 | 0.000191 | 17.2213 | 270 |
| singleton_only | 18 | 4.0542 | 0.000065 | 6.0781 | 72 |

Paired matched-recovery timing differences, aggregated within source, are retained in complete-evidence.json. Repeated timings are not independent failures.

## Additional boundary and missing-response controls

| Case | Method | Exact family (null = unidentified) | Raw complete | Unsupported completeness | Status |
|---|---|---|---|---|---|
| disjoint_pairs | gcjr_reimplementation | True | True | False | ok |
| disjoint_pairs | sherlock_production | True | True | False | ok |
| disjoint_pairs | sherlock_direct | True | True | False | ok |
| disjoint_pairs | exhaustive | True | True | False | ok |
| disjoint_pairs | singleton_only | False | False | False | ok |
| shared_pairs | gcjr_reimplementation | True | True | False | ok |
| shared_pairs | sherlock_production | True | True | False | ok |
| shared_pairs | sherlock_direct | True | True | False | ok |
| shared_pairs | exhaustive | True | True | False | ok |
| shared_pairs | singleton_only | False | False | False | ok |
| mixed_alternatives | gcjr_reimplementation | True | True | False | ok |
| mixed_alternatives | sherlock_production | True | True | False | ok |
| mixed_alternatives | sherlock_direct | True | True | False | ok |
| mixed_alternatives | exhaustive | True | True | False | ok |
| mixed_alternatives | singleton_only | False | False | False | ok |
| same_agent_pair | gcjr_reimplementation | False | True | False | ok |
| same_agent_pair | sherlock_production | True | True | False | ok |
| same_agent_pair | sherlock_direct | True | True | False | ok |
| same_agent_pair | exhaustive | True | True | False | ok |
| same_agent_pair | singleton_only | False | False | False | ok |
| sequential_pair | gcjr_reimplementation | False | True | False | ok |
| sequential_pair | sherlock_production | True | True | False | ok |
| sequential_pair | sherlock_direct | True | True | False | ok |
| sequential_pair | exhaustive | True | True | False | ok |
| sequential_pair | singleton_only | False | False | False | ok |
| necessary_triple | gcjr_reimplementation | False | True | False | ok |
| necessary_triple | sherlock_production | True | True | False | ok |
| necessary_triple | sherlock_direct | True | True | False | ok |
| necessary_triple | exhaustive | True | True | False | ok |
| necessary_triple | singleton_only | False | False | False | ok |
| nonmonotone_alternative | gcjr_reimplementation | True | True | False | ok |
| nonmonotone_alternative | sherlock_production | True | True | False | ok |
| nonmonotone_alternative | sherlock_direct | True | True | False | ok |
| nonmonotone_alternative | exhaustive | True | True | False | ok |
| nonmonotone_alternative | singleton_only | False | False | False | ok |
| missing_singleton | gcjr_reimplementation | None | False | None | unsupported |
| missing_singleton | sherlock_production | None | False | False | ok |
| missing_singleton | sherlock_direct | None | False | False | ok |
| missing_singleton | exhaustive | None | False | False | ok |
| missing_singleton | singleton_only | None | False | False | ok |
| dominated_unknown | gcjr_reimplementation | None | False | None | unsupported |
| dominated_unknown | sherlock_production | True | True | False | ok |
| dominated_unknown | sherlock_direct | True | True | False | ok |
| dominated_unknown | exhaustive | True | True | False | ok |
| dominated_unknown | singleton_only | True | False | False | ok |

## Acceptance audit

| Requirement | Evidence/status |
|---|---|
| Existing reproduction | Shared CSV matches twice; final 86-case evaluation matches archive. Earlier unexplained mismatch retained. |
| General GCJR fidelity | Graph slicing, owner/reachability/join domain; independent 24,576-case specification and explicit multiple-join tests. |
| Intervention fairness | All-subset output/verdict checks; mismatches retained under separate gold. |
| Controlled correctness | Complete Boolean census, partial-table completion specification, larger alternative and boundary controls. |
| Fresh executable coverage | Three families; frozen pilot and 243-case holdout across new sizes and fault mechanism. |
| Independent gold | Exhaustive full executions and independently calculated task answers; no search pruning. |
| Actual runtime | Production run_g3, real LangGraph API forks, context and unchanged-origin verification. |
| Five-method matrix | All methods, budgets 3/10/40/full; scope-relative scoring and separate policy variants. |
| Accuracy/evidence/cost | Per-query verdicts, raw and audited certificates, invalid/omitted repairs, executions, timings, zero inference tokens. |
| Uncertainty | Paired 10,000-draw source-cluster bootstrap for sampled effects; exact counts for fixed censuses. |
| Reproducibility | Frozen manifests, source/environment hashes, fresh-process repeats, generated reports, one-command runner. |
| Natural failures | Not conducted; natural-failure/deployment claims explicitly excluded, as permitted by the original scope condition. |

## Limitations and retained failures

- All failures are injected. Randomized generation does not turn authored mechanisms into natural failures. No practical prevalence, LLM repair effectiveness, or conference acceptance claim is made.
- The pilot variance rule selected 79 parallel, 105 sequential, and 59 structured instances before confirmation. Mechanism shift may change variance; achieved intervals and their widths are reported.
- The first G3 timing run overlapped other computation; retained as an integration attempt but excluded from reported timings. Only g3-serial logs are reported.
- The initial sampled implementation treated clean-reference success as given. Independent task-answer checks were added; verified reruns are retained separately and checked against earlier results. No cases or policies were changed.
- An older archive mismatch cannot be explained retrospectively because that attempt discarded its computed output. The failure log is retained; subsequent full reproduction succeeded without a code/dependency change.
- Completeness unsupported by observations is different from completeness contradicted by gold. Both counts are retained separately in complete-evidence.json.
- GCJR is a reimplementation, not original author code. Graphs encode declared data influence, not every runtime scheduler barrier. Its completeness is conditional on that graph being faithful. Search/gold share workflow specifications and dependencies; independent implementations cannot eliminate common specification errors.
- The initial exhaustive control reused a gold-family helper. Final runs use enumeration_policy.py, an independent unpruned implementation validated on all 2,187 partial three-candidate tables. Earlier sources and outputs are retained in implementation-audit/.

See the fixed and sampled generated reports for every budget, scope and retained case. This concludes the requested injected-failure comparison; natural-failure conclusions remain deliberately outside its claims.
