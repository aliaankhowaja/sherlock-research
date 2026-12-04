# Final fixed-census experiment report

Scope: authored injected workflows and a finite Boolean census. No sampled deployment or natural-failure accuracy claim.

Two fresh processes agree on all 14,060 trial records after excluding measured timing.
LangGraph full/checkpoint validation: 384 subset checks, 0 mismatches.

## Full-budget results (canonical order)

Counts use case/operator units in actual-operator rows. Shared rows use one verified operator per case. Unknown/unsupported records are retained, not counted as successes.

| Suite | Scope | Method | Scored | Unsupported | Exact | Domain exact | Unsupported completeness |
|---|---|---|---:|---:|---:|---:|---:|
| executable_injected_coverage | shared_common | gcjr_reimplementation | 4 | 0 | 4 | 4 | 0 |
| executable_injected_coverage | shared_common | sherlock_production | 4 | 0 | 4 | 4 | 0 |
| executable_injected_coverage | shared_common | sherlock_direct | 4 | 0 | 4 | 4 | 0 |
| executable_injected_coverage | shared_common | exhaustive | 4 | 0 | 4 | 4 | 0 |
| executable_injected_coverage | shared_common | singleton_only | 4 | 0 | 2 | 2 | 0 |
| executable_injected_coverage | unrestricted_actual | gcjr_reimplementation | 18 | 6 | 12 | 18 | 0 |
| executable_injected_coverage | unrestricted_actual | sherlock_production | 18 | 6 | 18 | 18 | 0 |
| executable_injected_coverage | unrestricted_actual | sherlock_direct | 18 | 6 | 18 | 18 | 0 |
| executable_injected_coverage | unrestricted_actual | exhaustive | 18 | 6 | 18 | 18 | 0 |
| executable_injected_coverage | unrestricted_actual | singleton_only | 18 | 6 | 8 | 14 | 0 |
| fixed_algorithm_census | shared_common | gcjr_reimplementation | 126 | 0 | 126 | 126 | 0 |
| fixed_algorithm_census | shared_common | sherlock_production | 126 | 0 | 42 | 42 | 63 |
| fixed_algorithm_census | shared_common | sherlock_direct | 126 | 0 | 126 | 126 | 0 |
| fixed_algorithm_census | shared_common | exhaustive | 126 | 0 | 126 | 126 | 0 |
| fixed_algorithm_census | shared_common | singleton_only | 126 | 0 | 88 | 88 | 0 |
| fixed_algorithm_census | unrestricted_actual | gcjr_reimplementation | 127 | 0 | 126 | 127 | 0 |
| fixed_algorithm_census | unrestricted_actual | sherlock_production | 127 | 0 | 43 | 43 | 64 |
| fixed_algorithm_census | unrestricted_actual | sherlock_direct | 127 | 0 | 127 | 127 | 0 |
| fixed_algorithm_census | unrestricted_actual | exhaustive | 127 | 0 | 127 | 127 | 0 |
| fixed_algorithm_census | unrestricted_actual | singleton_only | 127 | 0 | 88 | 89 | 0 |

## Paired full-budget contrasts

Differences are direct minus comparator. Query differences are reported only when both recover exactly. These are finite-census effects, not population estimates.

| Suite | Comparator | Pairs | Exact-rate difference | Matched pairs | Mean query difference |
|---|---|---:|---:|---:|---:|
| executable_injected_coverage | gcjr_reimplementation | 4 | 0 | 4 | 5 |
| executable_injected_coverage | sherlock_production | 6 | 0 | 6 | -1 |
| executable_injected_coverage | exhaustive | 6 | 0 | 6 | -3.6666666666666665 |
| fixed_algorithm_census | gcjr_reimplementation | 126 | 0 | 126 | 26.238095238095237 |
| fixed_algorithm_census | sherlock_production | 127 | 0.6614173228346457 | 43 | 43.04651162790697 |
| fixed_algorithm_census | exhaustive | 127 | 0 | 127 | -80.62204724409449 |

## Timing

One worker; one warm-up and three repetitions; alternating/rotating order. Tiny synthetic workflows: wall-clock results do not predict model-backed runtime. Live means full Python workflow execution; checkpoint validation is separate.

| Backend | Method | Runs | Mean elapsed ns | Mean search-only ns | Executions |
|---|---|---:|---:|---:|---:|
| cached | gcjr_reimplementation | 54 | 27744 | 26375 | 0 |
| cached | sherlock_production | 54 | 201004 | 197140 | 0 |
| cached | sherlock_direct | 54 | 50209 | 46752 | 0 |
| cached | exhaustive | 54 | 71398 | 66470 | 0 |
| cached | singleton_only | 54 | 54989 | 53872 | 0 |
| live | gcjr_reimplementation | 54 | 84873 | 30599 | 246 |
| live | sherlock_production | 54 | 357821 | 222929 | 615 |
| live | sherlock_direct | 54 | 160798 | 54816 | 561 |
| live | exhaustive | 54 | 216496 | 73237 | 810 |
| live | singleton_only | 54 | 104068 | 60458 | 216 |

All budgets, order sensitivity, certification and paired effects are in `final-report.json`; complete queries and verdicts are in `comparison/run1/trials.jsonl`.

## Limitations and failed attempts

- Twelve authored workflows across three structures do not establish sampled transfer. All failures are injected. No natural-failure study was conducted.
- The 127 Boolean controls are a finite algorithm census, not 127 independent applications. No bootstrap confidence intervals or significance tests are appropriate for deployment prevalence.
- Three sequential cases have unequal intervention outcomes; they are not pooled. Three missing-request cases cannot establish shared equivalence and are retained as unsupported for policies requiring failed-empty evidence.
- Checkpoint tests use a separately implemented LangGraph fixture backend, not production G3 integration. The existing solver corpus remains regression evidence only.
- Gold enumeration and certificate audit share no search pruning, but both rely on the specified workflow semantics. The new graph comparator is a reimplementation, not original author software.
- Initial timing in `timing/` overlapped a repeat process and is retained only as a failed timing attempt; reported timings come from the later isolated `timing-serial/` run.
- An earlier archive check failed without saving the computed output. Its cause is unknown. The retained final full evaluation subsequently matched the archive exactly without a code/dependency change.
- No superiority claim may be based solely on GCJR-out-of-domain repairs. Raw completeness is distinguished from independently supported certification.

The full unrestricted sampled-transfer program proposed originally is not established by this bounded release. Claims are restricted accordingly.
