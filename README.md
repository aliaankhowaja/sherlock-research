# Sherlock

Sherlock replays a failed workflow with selected node configurations restored from a passing reference. It searches for inclusion-minimal repairs relative to a fixed check and eligible patch universe; this does not identify a unique agent to blame. Unsupported replay requests remain unknown.

This repository is the research fork: the engine, evaluation harness and experiment results. The production search policy uses assumption-dependent pruning. Direct-evidence search implements the paper's observational certificate in the evaluation harness; it is not a selectable production CLI policy.

The current manuscript is in `docs/paper/sherlock.tex`. See [artifact access and reproduction](docs/paper/ARTIFACTS.md) for the frozen experiment revision and commands. The recorded solver corpus is gitignored; its public export is at [AliAanKhowaja/sherlock-replay-corpus](https://huggingface.co/datasets/AliAanKhowaja/sherlock-replay-corpus), revision `a8dc462a44ed320beaf0233f59a2d8b5e99a83a2`. Full recorded-corpus reproduction requires that dataset in addition to a source-only clone. The synthetic comparison has a separate source release and reproduction procedure in `docs/eval/prospective_extension/COMPLETE_REPRODUCTION.md`.

## What you can verify

Committed results live in `docs/eval/`; reproduction requirements differ by experiment. The table below indexes the earlier supporting evaluations:

| Result | Experiment | Script | Committed output |
|---|---|---|---|
| 3-gate diagnosis (planted cases) | full search with gates G0/G2/G3, no G1, over 86 planted fault cases | `python/sherlock/eval/run_eval.py` | `docs/eval/results.json` / `results.md` |
| G1 node ordering (planted cases) | the same cases, candidates ordered six ways (random / g0 / rule / hint / laya / laya_masked) | `python/sherlock/eval/g1_eval.py` | `docs/eval/g1/g1_results.json` / `.md` |
| G1 node ordering (generated cases) | harder generated multi-candidate cases, same methods | `python/sherlock/eval/g1_gen.py` | `docs/eval/g1_gen/g1_results.json` / `.md` |
| G1 ordering (public traces) | 5,032 public agent-run traces (AEGIS / Who&When), orders compared against the published labels | `python/sherlock/eval/public_g1.py` | `docs/eval/public_traces/public_g1.json` / `.md` |
| Scored tables (statistics) | Tables 1–5 of `docs/eval/metrics-spec.md` §2–§8 (Wilson/BCa CIs, exact McNemar, exact Wilcoxon + Hodges–Lehmann, Holm, TOST, MDEs, pass@t) re-derived from the committed artifacts | `python/sherlock/eval/score.py` | `docs/eval/score.json` / `score.md` |

Method, scoring and known limitations of the planted evaluation: `docs/eval/README.md`.
The earlier locally specified metrics and statistical decision rules are recorded in:
`docs/eval/metrics-spec.md` (commit it before running any 4-gate experiment; deviations go in its §14 log).
Headline numbers are generated from `results.json` by `python -I scripts/gen-facts.py` into `docs/eval/facts.md`.

## Layout

- `python/sherlock/` — the diagnosis engine (`sherlock-rec` console script): record, replay, gates
  (G0 clue weights, G2 pruning, G3 fork search), the G1 orderer (`g1.py`, Laya / LLM scoring), checks.
- `python/sherlock/eval/` — the experiment scripts listed above plus the trace converter.
- `python/sherlock/tests/` — offline unit tests; `test_eval_results.py` re-checks the committed results.
- `harness/` — seven demo LangGraph teams (four small, three 32-33 node), the planted fault catalogue,
  the echo stub, and the gold derivation.
- `scripts/` — `setup.sh`, `test.sh`, `g1-eval.sh`, `g1-public.sh`, `gen-facts.py`.
- `docs/eval/public_traces/cases.jsonl.gz` — the converted public trace corpus (uncompress to `cases.jsonl`,
  which is gitignored for size).

## Run it

```sh
make setup      # uv sync for python/sherlock and harness
make test       # unit tests + verify docs/eval/results.json matches a fresh pipeline run
```

Experiments:

```sh
make eval        # 3-gate planted evaluation, about 5 minutes, writes docs/eval/results.*
make g1-eval     # G1 ordering, planted + generated cases (local laya inference; GPU box recommended)
make g1-public   # G1 ordering on the public corpus (local laya; SHUTDOWN=0 keeps the machine on)
```

Hosted-LLM G1 experiments (E1 = small cards, E2 = big cards, E3 = uncut cards; see `docs/eval/metrics-spec.md` §14):

```sh
make g1-api-smoke    # the sample card through the configured provider (3 calls)
make g1-pipeline     # E1/E2/E3 on the 86 planted cases + 3 probes, paired vs no-G1 (about 1 hour)
make g1-api-public   # E1/E2/E3 on the public trace corpus (about 45k calls; run overnight)
```

The planted 3-gate evaluation needs `langgraph-cli` and no network: runs are recorded against a local echo
stub, then replayed inside a socket trap that forbids every non-loopback connection. G1 runs the open-weight
`laya` checkpoint **locally** in-process (GPU box recommended; a CPU run works and is only slower): no endpoint,
no key, and no card text leaves the machine. Answers are cached in `python/sherlock/eval/.g1/` so a re-run
after a failure only pays for what is missing.

### Run the hosted experiments with your own API key

The hosted G1 backend (`python/sherlock/src/sherlock/g1_api.py`) speaks to any of three provider
types, configured entirely through a `.env` file at the repository root (template: `.env-example`;
the file is git-ignored — never commit a key):

```sh
cp .env-example .env      # then edit; every key is documented there
make g1-api-smoke         # verify the provider answers before any experiment
```

- `SHERLOCK_G1_PROVIDER=vertex` — Google Vertex AI with Application Default Credentials
  (`gcloud auth application-default login`; no key in the file). The paper runs used
  `gemini-2.5-flash` this way.
- `SHERLOCK_G1_PROVIDER=gemini_api` — the Generative Language API with `SHERLOCK_G1_API_KEY`.
- `SHERLOCK_G1_PROVIDER=openai_compat` — any `/chat/completions` endpoint (OpenAI, ollama, Groq,
  Together, ...) via `SHERLOCK_G1_BASE_URL` (+ optional key).

The same system prompt and reply format are used for every provider and both card variants, so the
only thing that changes between E1 (small cards) and E2 (big cards) is the card text. Set
`SHERLOCK_G1_PRICE_IN/OUT/SOURCE` to your model's published per-million-token prices so the cost
tables are dated and reproducible; `SHERLOCK_G1_MAX_INPUT_TOKENS` is your model's context window
(a card over it gets no score — the truncation mechanism under test). Every call is cached under
`python/sherlock/eval/.g1/`, and the experiment scripts exit loudly rather than fall back if the
endpoint is dead.

## Datasets

- **Planted**: 86 fault cases over the seven harness teams (52 visible, 34 seeded hidden), faults planted in
  deterministic nodes with clean context flags. Defined in `harness/sherlock_harness/catalog.py`.
- **Generated**: 100 harder cases with many co-culprit candidates (`g1_gen.py`).
- **Public**: AEGIS and Who&When agent-run traces converted to checkpoint histories
  (`python/sherlock/eval/convert_public_traces.py`); labels are the published blamed agents.

The final paired ablations isolate gate contributions on the seven planted teams and compare search strategies on single-repair, multiple-repair, missing-evidence, and nonmonotone workflows. [Results and reproduction command](docs/eval/final_ablations/results.md)

### Replay corpus

Read the [manuscript](docs/paper/sherlock.pdf) or its [LaTeX source](docs/paper/sherlock.tex).

The CPU replay evaluation crosses three fault assignments with decoy on/off for every retained question. The LangGraph server report contains the paired comparisons, budget curves, independent repeat and machine specifications. The search-efficiency study uses the separate generated workflow test split. [LangGraph server results](docs/eval/replay_corpus/final/langgraph/results.md) · [Generated workflow efficiency results](docs/eval/search_efficiency/results.md)

The [local dataset card](data/sherlock-replay-corpus/README.md) describes 185 retained questions from 300 attempts and one separate abstention case. The directory is gitignored. For offline analysis, read `data/sherlock-replay-corpus/data/cases.jsonl` and resolve each row’s `recording` path relative to `data/sherlock-replay-corpus/`. The raw run histories and all 300 attempts are in the sibling workspace at `../sherlock-data/sherlock-replay-run-raw/replay_corpus_raw/`.

For the paper, “minimal” means **inclusion-minimal**. Restoring the set makes the exact-answer check pass, and every proper subset fails. The saved fork verdicts yield 65 cases requiring extract alone, 56 requiring format alone, and 64 requiring both. These are injected faults on a single seven-node team using recorded replies. Agreement between Sherlock and gold is a regression check because gold uses the same fork implementation. The separate abstention case illustrates the evidence needed for minimality. Restoring both request-changing nodes passes, but the recordings lack the replies needed to test either singleton.

The generation report, design plan, recorder, team and their tests were copied from product commit `0ebaf3fdb5f8367362957d649e88e2e9f9c751fc`. The report documents the pinned sources, eligibility rules, model settings, exclusions and changes from the plan. [Generation report](docs/eval/replay_corpus/README.md) · [Design plan](docs/notes/replay-corpus-plan.md) · [Public-trace conversion notes](docs/notes/public-trace-conversion.md)

A human reviewer read all 30 pilot transcripts. The authors confirmed completion. The dataset card preserves the status recorded at export time. [Corpus generation report](docs/eval/replay_corpus/README.md) · [Replay protocol](docs/eval/replay_corpus/final/protocol.md)
