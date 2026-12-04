# Final evaluation verification

The final full execution completed successfully on the provisioned VM:

- Cases: 86.
- Exact recoveries: 84.
- Abstentions: 2, both `unrecorded_call`.
- Wrong answers: 0.
- Expectation failures: 0.
- Differences from the archived result after removing only `elapsed_s`: 0.

`results.json` contains the complete fresh output, `results.md` its generated
report, and `differences.json` the independent recursive comparison (empty).
The runner also independently reports archive equality in
`../audit/final-eval.log`. The original archive was not modified.

Run from python/sherlock:

```sh
.venv/bin/python eval/run_eval.py --check ../../docs/eval/results.json --out ../../docs/eval/prospective_extension/reproduction
```

The prior failed attempt is retained in `../audit/vm-verification.log`. Its
precise discrepancy cannot be recovered: the original check did not save the
computed result, and the runner cleaned its temporary replay files. The new
successful execution demonstrates reproduction; it does not prove the cause
of that earlier mismatch. Nondeterminism remains a possibility, not an
established explanation. No code, dependencies, or archive were changed
between the failed attempt and this successful execution.

`scripts/test.sh` now saves every evaluation output to a unique /tmp directory
and prints that location before running, preserving future failure evidence.
This shell change passed `bash -n`; it uses the same --out/--check combination
validated by this full execution. The previous full unit suites passed 199
harness and 372 engine tests. No new workflow-transfer claim follows from this
regression verification.
