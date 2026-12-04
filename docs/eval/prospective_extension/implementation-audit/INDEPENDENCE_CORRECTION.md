# Exhaustive-control independence correction

The initial exhaustive policy reused family_bounds from the independent gold
module to extract its answer. Although the direct/production/GCJR policies were
independent, this made the exhaustive control share a completeness implementation
with its comparator. Preserve those initial sources and outputs as exploratory.

The final release uses enumeration_policy.py: it enumerates without pruning,
checks proper subsets independently and certifies closure only when every
unobserved set contains a known passing strict subset. It imports no gold,
certificate or search-policy implementation. Validation compares all 2,187
three-candidate partial tables against independently computed compatible-family
bounds. The final complete-evidence runner reruns all matrices and actual G3
timings with the independent implementation. Candidate manifests, enrollment,
budgets and analysis rules remain unchanged. Report any outcome disagreement;
do not replace failed outputs.
