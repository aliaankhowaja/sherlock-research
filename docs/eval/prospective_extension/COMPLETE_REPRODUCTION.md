# Reproduce the completed evidence package

The current authoritative deliverable is `final-release/`. Earlier directories
remain as historical attempts and are not substituted for the final results.

From the repository root, with the locked Python 3.13 environment installed:

```sh
bash scripts/complete-evidence.sh /tmp/sherlock-independent-reproduction
```

Use a new absolute output path. The command refuses to overwrite an existing
run. It runs the fixed-census matrices twice, validates checkpoints, reruns the
pilot sample-size calculation, checks the frozen confirmatory manifest, runs
the sampled holdout twice, generates paired bootstrap intervals, executes all
five methods through production G3, repeats the runtime checks in fresh
processes, and writes the combined report and integrity manifest. No live model
or network calls are required. Actual G3 timing is serial and can take several
minutes per workflow family.

The release includes `SOURCE.tar.gz`, containing code, package lockfile and
frozen enrollment assets for the new experiments. After extraction into a new
working directory, provision it with:

```sh
uv python install 3.13.18
uv sync --locked --python 3.13.18 --project python/sherlock
bash scripts/complete-evidence.sh /tmp/sherlock-independent-reproduction
```

The source bundle is for the new comparison, not a replacement for the older
solver corpus or the entire historical repository.

A small verification command is:

```sh
python/sherlock/.venv/bin/python -m pytest python/sherlock/tests/test_execution_gold.py python/sherlock/tests/test_final_comparison.py python/sherlock/tests/test_transfer_evidence.py -q
```

Individual experiments:

```sh
# Fixed controlled suite, independent gold, checkpoint validation and timing
bash scripts/prospective-experiments.sh /tmp/sherlock-fixed
# Frozen confirmatory sample with all methods and budgets
python/sherlock/.venv/bin/python python/sherlock/eval/sampled_transfer.py confirm --out /tmp/sherlock-holdout
# Actual production G3 integration and three paired timing repetitions
python/sherlock/.venv/bin/python python/sherlock/eval/g3_transfer_validation.py --case pilot/parallel_join/0000 --out /tmp/sherlock-g3-parallel
```

Read `final-release/COMPLETE_REPORT.md` for findings and the acceptance audit;
`complete-evidence.json` has machine-readable combined results. The fixed and
sampled subdirectories contain full queries, gold tables, inclusion ledgers,
budget curves, independent certificate audits and per-source statistics.
`ACCEPTANCE.json` records the final verification gates and `SHA256SUMS` protects
the complete deliverable. Verify checksums from inside final-release using
`sha256sum -c SHA256SUMS`.

All failures are injected. The sampled inference concerns the frozen synthetic
generator and held-out sizes/mechanism, not deployment or natural failures.
Unsupported evidence, unequal operators, earlier failed/interrupted attempts,
and the historical unexplained archive mismatch are documented rather than
removed. There is no promise of publication acceptance or error-free software.
