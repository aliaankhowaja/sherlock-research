# Sampled synthetic holdout results

243 independent generated instances; 36 pilot instances excluded. Two fresh-process runs agree on all 9720 policy trials and all exhaustive execution records.

Shared equivalence: 145 instances. Operator mismatches: 98; retained with separate gold.

The confirmatory sample holds out active graph sizes 4–6 and zero-output corruption. Pilot graphs have three active events and additive corruption. All cases are injected; inference applies only to this synthetic generator.

## Paired effects

Direct minus comparator. 95% marginal percentile intervals use 10,000 paired, family-stratified source-instance bootstrap draws; repeated operators are aggregated within source. No significance tests. Query contrasts require matched recovery/certification.

| Contrast | Independent clusters | Effect | 95% CI |
|---|---:|---:|---|
| direct_vs_gcjr_exact | 128 | 0 | [0, 0] |
| direct_vs_gcjr_matched_queries | 128 | 35.30056022408964 | [29.785527544351073, 40.86946778711485] |
| direct_vs_production_unsupported_complete | 243 | -0.36128768606777617 | [-0.4225607285036592, -0.299015130617791] |
| direct_vs_exhaustive_matched_certified_queries | 243 | -31.504174797287863 | [-34.28916950174191, -28.791305428700838] |

## Full-budget configuration results

| Family | Method | N | Exact | Domain exact | Unsupported completeness | Mean queries |
|---|---|---:|---:|---:|---:|---:|
| parallel_join | gcjr_reimplementation | 79 | 70 | 79 | 0 | 13.722 |
| parallel_join | sherlock_production | 79 | 79 | 79 | 30 | 23.671 |
| parallel_join | sherlock_direct | 79 | 79 | 79 | 0 | 50.329 |
| parallel_join | exhaustive | 79 | 79 | 79 | 0 | 78.392 |
| parallel_join | singleton_only | 79 | 42 | 51 | 0 | 6.101 |
| sequential_transform | gcjr_reimplementation | 105 | 50 | 105 | 0 | 4.990 |
| sequential_transform | sherlock_production | 105 | 105 | 105 | 35 | 23.962 |
| sequential_transform | sherlock_direct | 105 | 105 | 105 | 0 | 47.695 |
| sequential_transform | exhaustive | 105 | 105 | 105 | 0 | 73.362 |
| sequential_transform | singleton_only | 105 | 50 | 105 | 0 | 5.990 |
| structured_invoice | gcjr_reimplementation | 59 | 51 | 59 | 0 | 14.254 |
| structured_invoice | sherlock_production | 59 | 59 | 59 | 23 | 24.695 |
| structured_invoice | sherlock_direct | 59 | 59 | 59 | 0 | 52.746 |
| structured_invoice | exhaustive | 59 | 59 | 59 | 0 | 79.271 |
| structured_invoice | singleton_only | 59 | 24 | 32 | 0 | 6.119 |

## Interpretation limits

- Sample sizes were determined from pilot paired variance before confirmatory diagnosis. The binary precision target is 0.10 half-width; achieved interval widths are recorded in report.json. It is not a promise of precision under changed mechanisms.
- Zero-width bootstrap intervals for tied outcomes reflect no observed paired variation, not proof that the true error rate is zero.
- The sample is randomly generated but the generator and corruption mechanisms are authored. This study extends structural/mechanism coverage; it does not demonstrate natural-failure prevalence or practical deployment accuracy.
- The non-monotone certificate contrast is established separately by the exact fixed Boolean census, not by pretending those predicates are sampled natural applications.
- Budget, actual-operator, domain-relative and source-level contrast values are all retained in report.json. No case was removed for poor method performance.
