#!/usr/bin/env bash
# Run from the repository root. Compare recomputations to the delivered raw files.
set -euo pipefail
D=docs/eval/gcjr_solver
P=python/sherlock/.venv/bin/python
sha256sum -c "$D/inputs.sha256" "$D/protocol.sha256"
"$P" -m pytest -q "$D/test_solver.py" python/sherlock/tests/test_search.py
"$P" python/sherlock/eval/validate_gcjr_graph.py
PYTHONPATH=python/sherlock/eval "$P" -c 'from evidence_search import validate; validate()'
out=$(mktemp -d)
for name in run repeat; do
    "$P" "$D/run.py" | gzip -n > "$out/$name.jsonl.gz"
    cmp "$D/$name.jsonl.gz" "$out/$name.jsonl.gz"
done
"$P" "$D/analyze.py"
"$P" "$D/audit.py"
echo "Verified fresh primary runs in $out"
# Optional independent balanced timing run. Keep variable wall times separately.
if [[ ${1:-} == --timing ]]; then
    "$P" "$D/timing.py" > "$out/timing.csv" 2> "$out/timing.log"
    echo "Timing repeat in $out/timing.csv"
fi
