# Sampled synthetic holdout v3

Prospective supplement; preserves fixed-census results and all prior limitations.
Population is this declared synthetic workflow generator, NOT real deployments.
Independent units are generated workflow instances. Three structurally distinct
families: parallel sums, sequential affine pipelines, structured invoice lookups.
Pilot enrolls 12 instances per family with three active events and +1 corruptions.
Confirmation holds out entire graph sizes (4/5/6 active events) AND uses zero-output
corruptions never used in the pilot. Every instance also has an irrelevant event.
Fault count probabilities: 0.5 singleton, 0.4 pair, 0.1 triple; no filtering by
outcome or performance. Inputs, per-event parameters, candidates, agents, graph,
faults and seeds are serialized before diagnosis. Candidate universe <=7.

Pilot-derived n per family = max(30, ceil(1.96^2 * max observed pilot variance /
0.10^2)), capped at 400. Variances use paired binary exact-recovery and unsupported
completeness differences for direct/GCJR, direct/production, direct/exhaustive
across all budgets, actual operators. No significance stopping. Fixed pilot
minimum cannot guarantee realized precision; report achieved interval width.
12 pilot units per family are excluded from confirmatory inference. Pilot
variance under one mechanism may underestimate holdout variance; report this.
Manifest for confirmation is frozen after size calculation, before diagnosis.

All five policies at budgets 3,10,40,full, canonical order. Both intervention
operators exhaustively executed from the beginning; exact-output equivalence
checked over every subset. Common-domain headline pools only verified equivalent
instances and repair families wholly within GCJR domain. Unequal operators get
separate truth. Raw flags audited from policy observations, no gold leakage.

Primary confirmatory contrasts at full budget: direct vs GCJR common-domain
exact recovery and queries at matched recovery; direct vs production unsupported
completeness (synthetic holdout only, fixed nonmonotone census stays separate);
direct vs exhaustive queries at matched certified recovery. Report paired mean
differences with percentile 95% intervals, 10,000 paired bootstrap draws, seed
20261203, stratified by family and resampled by source instance. One verified
operator per case in common-domain rows; aggregate both operators within source
for actual-scope contrasts. No significance tests, hence no multiplicity-adjusted
p-values. Intervals are marginal, not simultaneous. Never treat conditions as
independent samples. No natural-failure claim; no LLM calls or token cost.

G3 integration cases are pilot instance 0 from each family, selected before any
outcome. Validate all intervention subsets for both operators through production
run_g3 against full execution gold, retain errors and original-thread checks.
Measure all five policies with actual G3 calls on those cases: one warmup then
three paired serial repetitions at full budget with rotated/reversed order.
Reference and failed-run preparation logged separately from search latency.
This is a representative integration validation, not the entire holdout runtime.

Every failed attempt is retained. Rerun deterministic confirmatory experiments
in a fresh process and compare non-timing fields. Generate all tables from logs.
Use repository MIT license and locked Python environment. No new compute needed.
