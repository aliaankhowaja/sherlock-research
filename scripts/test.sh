#!/usr/bin/env bash
# Verification for a reviewer: offline unit tests in both packages, then re-check that the
# committed evaluation results (docs/eval/results.json) are exactly what the pipeline produces.
# Usage: bash scripts/test.sh   (or: make test)
set -euo pipefail
cd "$(dirname "$0")/.."

section() { echo; echo "=== $1 ==="; }

section "harness (python)"
(cd harness && uv run pytest -q)

section "recorder (python/sherlock)"
(cd python/sherlock && uv run pytest -q)

section "evaluation check (saves fresh results separately and compares with the archive)"
eval_output_dir="$(mktemp -d /tmp/sherlock-verification-results.XXXXXX)"
echo "Fresh evaluation artifacts: $eval_output_dir"
(cd python/sherlock && uv run python eval/run_eval.py --check ../../docs/eval/results.json --out "$eval_output_dir")

echo
echo "All green."
