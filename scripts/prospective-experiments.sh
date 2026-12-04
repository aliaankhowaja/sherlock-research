#!/usr/bin/env bash
# All output goes to a new directory. Existing archives are never overwritten.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# != 1 ]]; then
  echo 'Usage: bash scripts/prospective-experiments.sh /absolute/new/output-directory' >&2
  exit 2
fi
out="$1"
[[ "$out" = /* ]] || { echo 'Output must be an absolute path' >&2; exit 2; }
[[ ! -e "$out" ]] || { echo 'Output already exists' >&2; exit 2; }
py="$PWD/python/sherlock/.venv/bin/python"
eval_dir="$PWD/python/sherlock/eval"
mkdir -p "$out"
"$py" -m pytest python/sherlock/tests/test_execution_gold.py python/sherlock/tests/test_final_comparison.py -q > "$out/tests.log"
"$py" "$eval_dir/validate_gcjr_graph.py" >> "$out/tests.log"
for repeat in run1 run2; do
  "$py" "$eval_dir/execution_gold.py" --out "$out/gold/$repeat"
  "$py" "$eval_dir/final_comparison.py" --gold "$out/gold/$repeat" --out "$out/comparison/$repeat"
  "$py" "$eval_dir/checkpoint_validation.py" --gold "$out/gold/$repeat" --out "$out/checkpoints/$repeat"
done
# Timing starts only after all other experiment processes have completed.
"$py" "$eval_dir/final_comparison.py" --gold "$out/gold/run1" --timing --out "$out/timing-serial"
"$py" "$eval_dir/verify_experiment_release.py" --base "$out"
"$py" "$eval_dir/report_final_comparison.py" --base "$out"
