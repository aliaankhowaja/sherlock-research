# Prospective extension protocol v1

Status: frozen by freeze.json before new execution gold or diagnosis. This is a
prospective extension of exploratory work, not project-wide preregistration.
Freeze validity requires SHA256 agreement for every listed asset. Amendments
must use a new version and explain deviations; never replace this freeze.

## Population and enrollment

The attached manifest is a fixed finite coverage census of 12 injected-failure
workflows, not a sample from deployment. Three new executable structures:
parallel arithmetic joins, sequential transformations, and structured invoice
processing with a deterministic local lookup tool. Within each structure,
enroll all four predeclared configurations: singleton, pair, triple, and a
missing-request control. All candidates, inputs, references and failure
mechanisms are fixed in the manifest before execution. Never exclude based on
diagnosis performance. Keep all cases in an enrollment ledger, including clean
reference failure, empty intervention passing, unsupported operators, unknown
replays, equivalence mismatches and execution errors. These structures were not
used by the existing two-graph comparator. They are authored executable
controls, not natural failures or independently sampled applications.

The primary numerical report for this census uses exact counts. Repeated
orders/conditions are not independent samples. This is an initial implementation
and coverage stage, not the final sampled transfer study. No practical or
population-level generalization claim is authorized. Natural-failure enrollment
is deferred; injected cases must never be relabeled natural.

## Operators and eligibility

Every event has distinct event, workflow-node and agent identifiers. All methods
receive identical clean reference outputs, candidate order, input and check.
Configuration restoration runs a selected event's clean configuration against
its current inputs. Message restoration overwrites that event's output with its
paired clean-reference output; downstream events consume the overwritten value.
Both execute the whole workflow from its beginning. Empty and full subsets are
executed, not inferred. The local lookup uses exact serialized request matching;
a missing recording yields unknown, never fail. This is a deterministic local
recorded-tool model, not model inference or LangGraph checkpoint execution.

Shared-track pooling requires observed equality of verdict AND final output for
every subset, passing reference and failing empty intervention under both
operators, and no execution errors/unknowns. Save internal traces as well; trace
equality is diagnostic, not required for task-outcome equivalence. Mismatched
cases remain in the actual-operator track with separate gold per operator.
Unknown cases cannot establish equivalence. No authored fault list is gold.

## Independent gold and certificates

Primary exhaustive universes have at most ten candidates (this census has four,
including one irrelevant event). Enumerate all 2^n subsets, including empty,
without importing any search policy, GCJR domain builder or pruning code.
Execute both operators independently per subset. Derive guaranteed and possible
minimal sets using all strict subsets. A set is guaranteed minimal iff it passes
and all strict subsets fail. It is possibly minimal iff it does not fail and no
strict subset passes. The exact family is identified only when these two
families agree. This can identify a family even with irrelevant unknowns.

Certificate auditing is relative to observations available to a policy, with
unqueried sets unknown; it must not borrow exhaustive answers to justify a raw
flag. Audit unrestricted and declared-domain flags separately. Gold validation
can use exhaustive output to score invalid or omitted repairs separately.
Checkpoint validation remains mandatory before later live checkpoint claims;
this stage supplies full-execution ground truth, not checkpoint validation.

## Later policy matrix and analysis (frozen now; not run by gold generation)

Compare GCJR reimplementation, Sherlock production, Sherlock direct-evidence,
exhaustive and singleton-only control at budgets 3, 10, 40 and all nonempty
subsets. Reuse observed empty verdict for all policies and count reference and
empty executions separately. Primary published GCJR comparisons use fully
observed cases; budgets and any abstention wrapper are adaptations. Preserve
candidate order in the manifest; order sensitivity uses all 24 permutations and
is summarized within case. Report common-domain and unrestricted results
separately. Common-domain requires verified shared semantics and every minimal
repair to lie in GCJR's domain; retain all other cases in boundary reports.

Primary contrasts: direct vs GCJR common-domain recovery and matched-recovery
queries; direct vs production certificate validity on non-monotone controls;
direct vs exhaustive query counts at matched certified recovery. This initial
manifest does not cover all non-monotone/alternative controls; that contrast is
pending a separately frozen controlled-suite extension, not silently omitted.
Record returned family, invalid/omitted sets, raw completeness, independently
audited certification, full query sequence and verdicts, distinct queries,
actual executions, end-to-end/search-only latency, abstention/error reasons,
and model calls/tokens (zero here). Oracle lookup and live execution costs are
separate. Never call an empty answer efficient unless recovery is matched.

For a later sampled transfer study: pilot 12 independent instances per workflow
family, excluded from confirmatory estimates; choose n per family as
max(30, ceil(1.96^2 * s_max^2 / 0.10^2)), capped at 400, using the largest pilot
variance of paired binary primary differences. Fix n before confirmatory runs;
if capped, report unmet precision. Hold out complete fault mechanisms from the
pilot. Freeze concrete sampled instances in a new manifest before diagnosis.
Use 10,000 paired bootstrap draws, seed 20261203, clustered by independent
instance, aggregate orders/conditions first; Holm correction if testing all
three primary claims. No bootstrap prevalence estimates for this fixed census.
Timing uses one worker on this VM, one warm-up, three paired repetitions,
alternating order, and separate cached-oracle/live measurements.

## Reproduction and limitations

Run `python/sherlock/.venv/bin/python python/sherlock/eval/execution_gold.py
--out /tmp/sherlock-gold-run1` from the repository root (on one line). Repeat
with a different fresh output directory; compare records excluding wall times.
The runner verifies the frozen design hashes and refuses an existing output
directory. Tests use independent fixtures, not selected successful study cases.
Original code/assets use the repository's license; no external data/model is
needed. Python environment and hardware are recorded in ../audit/vm-environment.json.
Shared workflow implementation and task checks remain a dependency of both
operators. Independent enumeration does not imply independently implemented
workflow semantics. Report this limitation, errors and prior reproduction
failures. The prior final evaluation passed on rerun without a code change;
the earlier mismatch remains unexplained because its output was not retained.
