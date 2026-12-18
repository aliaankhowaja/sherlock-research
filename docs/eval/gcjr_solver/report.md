# GCJR and Sherlock on the final solver corpus

At full budget, all four policies recovered the same unrestricted family on the 740 single-fault conditions, including those with the bias decoy. On the remaining 370 conditions, both extraction and formatting had to be restored. Both Sherlock policies and independent enumeration returned that pair. GCJR returned the empty family in each case, the correct result within its declared domain. Across all budgets and methods there were zero incorrect nonempty outputs, zero unknown queried verdicts, and zero unsupported or failed primary diagnoses.

| Full budget | Unrestricted exact / 1,110 | Exact on common cases / 740 | Queries on common cases | Queries on all cases | Audited complete in own domain |
|---|---:|---:|---:|---:|---:|
| GCJR graph rule | 740 (66.7%) | 740 | 740 | 1,480 | 1,110 |
| Sherlock production | 1,110 (100%) | 740 | 1,480 | 3,330 | 1,110 |
| Sherlock direct evidence | 1,110 (100%) | 740 | 1,110 | 2,775 | 1,110 |
| Exhaustive | 1,110 (100%) | 740 | 1,480 | 3,330 | 1,110 |

The common-case paired mean costs were 1, 2, 1.5 and 2 queries per condition respectively. GCJR certified a smaller domain even on some common cases. Relative to production, direct evidence saved 555 queries at identical full-budget unrestricted recovery and certification. Production tied exhaustive enumeration in total cost.

## Budget and fault structure

Each entry gives unrestricted exact recoveries / asserted complete diagnoses; the denominator for both is 1,110. For GCJR the second number refers only to its graph domain.

| Cap | GCJR | Production | Direct evidence | Exhaustive |
|---:|---:|---:|---:|---:|
| 1 | 740 / 740 | 370 / 370 | 391 / 370 | 391 / 370 |
| 2 | 740 / 1,110 | 391 / 370 | 740 / 740 | 740 / 370 |
| 3 | 740 / 1,110 | 925 / 925 | 925 / 925 | 925 / 925 |
| 4 | 740 / 1,110 | 925 / 925 | 925 / 925 | 925 / 925 |
| 5 | 740 / 1,110 | 925 / 925 | 946 / 925 | 946 / 925 |
| 6 | 740 / 1,110 | 946 / 925 | 1,110 / 1,110 | 1,110 / 925 |
| 7 or 40 | 740 / 1,110 | 1,110 / 1,110 | 1,110 / 1,110 | 1,110 / 1,110 |

With one query the graph rule reached every single-fault repair, including all 370 decoy conditions with a single active fault. Production recovered only 370/740 common cases at that cap. Domain-relative exactness for GCJR was 1,110/1,110 even at cap 1: on joint faults an empty return already matched domain gold, though its remaining singleton was untested. Exact output and certified completion therefore measure different properties.

Each condition below has 185 questions. Each entry gives full-budget unrestricted exact recoveries / total queries.

| Faults | GCJR | Production | Direct evidence | Exhaustive |
|---|---:|---:|---:|---:|
| Extract | 185 / 185 | 185 / 185 | 185 / 185 | 185 / 185 |
| Extract + bias | 185 / 185 | 185 / 555 | 185 / 370 | 185 / 555 |
| Format | 185 / 185 | 185 / 185 | 185 / 185 | 185 / 185 |
| Format + bias | 185 / 185 | 185 / 555 | 185 / 370 | 185 / 555 |
| Extract + format | 0 / 370 | 185 / 555 | 185 / 555 | 185 / 555 |
| Extract + format + bias | 0 / 370 | 185 / 1,295 | 185 / 1,110 | 185 / 1,295 |

## What the oracle establishes

The source defines a linear scheduler with one model call. The graph rule uses event data dependencies from the stage reads and writes. The bias stage's output is unread. The only data join occurs at solve, upstream of extract and format. The latter are ordered transformations of the same reply in one solver. Mapping each eligible patched stage occurrence to an event preserves that order without assigning separate agents to deterministic functions. The source-level edge audit checks the mapping. Results apply to this configuration-restoration adaptation only. Original clean-message replacement would require a validated intervention on outgoing messages and downstream consumption; the solver tapes record model responses and the solver fork tables record configuration changes. The equivalence check in the repository's symbolic task does not establish equivalence on these recordings.

Independent enumeration visited all nonempty subsets of the eligible patches. We checked adapter and LangGraph verdicts against the exported answer, both archives against one another, recomputed minima against archived gold, and compared production query order, family and completeness against every archived budget run. Enumeration supplies independent search logic; both archives share the solver, cassette data, restoration semantics and Sherlock G3 components. A shared intervention or corpus error could affect every policy. An audit independent of each policy's stopping logic enumerated every Boolean completion consistent with its observed queries. Every asserted certificate held. On 555 budget rows exhaustive enumeration already had sufficient evidence before it finished visiting its list. The complete flag preserves the enumeration stopping rule.

## Inference and limits

At cap 40 each unrestricted comparator gained 2/6 recoveries over GCJR on every question. The paired difference was +33.3 percentage points, with a 95% question-cluster percentile interval of [+33.3, +33.3]. Resampling 185 equally weighted questions, retaining all six equally weighted cells, cannot change an identical contrast (10,000 draws with replacement, seed 185). For each of the three primary all-six contrasts there were 185 wins and zero losses. Two-sided exact McNemar p was 4.08 × 10⁻⁵⁶ and Holm-adjusted p was 1.22 × 10⁻⁵⁵. These figures describe a fixed, deliberately crossed design. The structural exclusion of a sequential pair explains the difference. The retained recordings had to pass the earlier success and search-agreement checks. The intervals offer no estimate of variation across unseen workflows, natural failures, or different fault mechanisms.

The primary runners used one CPU worker, archived lookups and no model inference. Each run produced 35,520 unique question/condition/method/budget rows. The compressed repeat matched byte for byte. The separately designated abstention control was outside the 185-question matrix. The focused and production tests, the independent GCJR specification census and the direct-evidence ternary census passed. See validation.log, audit.log and reproducibility.txt. Secondary checkpoint timing uses a single fixed recording and is reported separately in timing-summary.md.

## Reproduction and artifact guide

From the repository root, run `bash docs/eval/gcjr_solver/reproduce.sh`. Add `--timing` to repeat the secondary measurement in a fresh temporary directory. The script checks the frozen protocol and input hashes, reruns the tests, launches two serial policy processes, compares their compressed output to both archived result files, and rebuilds the summaries. The tested interpreter was the repository virtual environment, Python 3.13.5. The baseline revision is in revision.txt. The initial status captured only the newly created output directory. environment.txt records the host and installed distribution versions.

The primary data are run.jsonl.gz and repeat.jsonl.gz. A row is keyed by question, condition (ordered fault IDs), method, and cap. The candidates list preserves input order. Each event has identity (question, condition, stage), with the shared graph and ownership documented in protocol.md. The domain field lists GCJR's admissible interventions for that row. The trace field lists additional queries in execution order. The unrestricted candidate universe is the power set of eligible patches, with the failed empty observation supplied. The complete flag reports the policy's stopping claim; audit records whether the trace determines the whole family in that method's domain. A null prediction denotes unavailability, while an empty list is a returned family. summary.csv contains counts for each method, budget, condition and coverage stratum. contrasts.csv contains the paired tests and intervals. budget.svg plots exactness and the completeness flag. proposed.tex contains the separate manuscript addition.
