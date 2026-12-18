The primary protocol, population and endpoints were unchanged. The first checkpoint-timing setup omitted the cassette cursor reset between the clean run and failed observation. The exact-match runtime reported a miss and stopped before any timed diagnosis. The first log and header-only CSV are preserved. The corrected setup starts a new trial before each observation, consistent with the existing timing harness. No new response was supplied.

The server session then interrupted the timing run. The resumed pass retained only whole, position-balanced condition blocks from the interrupted file and reran the entire incomplete block and subsequent conditions from a newly warmed application on the same recording and server. Selection of blocks depended only on completeness. The first setup time in each process includes application startup. Individual timing rows carry their whole block's setup time; count that value once per block.

Recovery commands, from the repository root after preserving the interrupted CSV and log:

```bash
D=docs/eval/gcjr_solver
P=python/sherlock/.venv/bin/python
"$P" "$D/timing.py" format.prefix+bias.flag extract.drop_last+format.prefix extract.drop_last+format.prefix+bias.flag > "$D/timing-resumed.csv" 2> "$D/timing-resumed.log"
"$P" "$D/timing_report.py" --recover
```

The primary runner subsequently received explicit error-row handling and additional input-identity assertions. Two fresh-process regressions with the final runner matched the original compressed primary files. No scoring, search-policy or protocol change followed inspection of the outcomes.
