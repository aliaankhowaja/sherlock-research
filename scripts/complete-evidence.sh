#!/usr/bin/env bash
# Reproduce every new evidence suite serially; immutable existing outputs.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $# == 1 && "$1" = /* && ! -e "$1" ]] || { echo 'Usage: bash scripts/complete-evidence.sh /absolute/new/output' >&2; exit 2; }
out="$1"
py="$PWD/python/sherlock/.venv/bin/python"
eval_dir="$PWD/python/sherlock/eval"
mkdir -p "$out"
bash scripts/prospective-experiments.sh "$out/fixed"
"$py" -m pytest python/sherlock/tests/test_transfer_evidence.py -q > "$out/transfer-tests.log"
"$py" -c 'import sys; sys.path.insert(0,"python/sherlock/eval"); from evidence_search import validate; validate(); print("2187 partial tables validated")' >> "$out/transfer-tests.log"
for repeat in run1 run2; do
  "$py" "$eval_dir/additional_controls.py" run --out "$out/additional-controls/$repeat"
done
"$py" - "$out/sampled" <<'PY'
import json,shutil,sys
from pathlib import Path
sys.path.insert(0,'python/sherlock/eval')
import sampled_transfer as s
original=s.BASE
s.verify(original);s.verify(original/'confirmatory-design')
s.BASE=Path(sys.argv[1]);s.BASE.mkdir()
for name in ('protocol.md','pilot-manifest.jsonl','freeze.json'):
    shutil.copyfile(original/name,s.BASE/name)
s.run(s.BASE/'pilot-manifest.jsonl',s.BASE/'pilot')
s.select_size()
assert (s.BASE/'confirmatory-design/manifest.jsonl').read_bytes()==(original/'confirmatory-design/manifest.jsonl').read_bytes()
for name in ('confirmatory-run1','confirmatory-run2'):
    s.run(s.BASE/'confirmatory-design/manifest.jsonl',s.BASE/name)
PY
"$py" "$eval_dir/report_sampled_transfer.py" --base "$out/sampled"
# Real G3 timings are deliberately serial and begin after other compute ends.
for family in parallel_join sequential_transform structured_invoice; do
  mkdir -p "$out/sampled/g3-serial"
  "$py" "$eval_dir/g3_transfer_validation.py" --case "pilot/$family/0000" --out "$out/sampled/g3-serial/$family" > "$out/sampled/g3-serial/$family.log" 2>&1
done
for family in parallel_join sequential_transform structured_invoice; do
  mkdir -p "$out/sampled/g3-repeat"
  "$py" "$eval_dir/g3_transfer_recheck.py" --original "$out/sampled/g3-serial/$family" --out "$out/sampled/g3-repeat/$family" > "$out/sampled/g3-repeat/$family.log" 2>&1
done
"$py" "$eval_dir/report_complete_evidence.py" --base "$out"

"$py" "$eval_dir/seal_complete_evidence.py" --base "$out"
