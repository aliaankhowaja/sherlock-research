# Artifact access and reproduction

The public research repository is [aliaankhowaja/sherlock-research](https://github.com/aliaankhowaja/sherlock-research). Anonymous Git access to its HEAD was verified on 2026-12-19. The recorded-policy experiment is pinned to commit `0b84bd79e3185149979cbc1706edb75613870fbc`; its baseline input revision is `92e5eb291f5d41916bcc5fd59cd860d5751308c5`. Manuscript revisions in the current working tree are newer than that experiment commit.

## Available in the experiment revision

- Code, lockfiles, protocol, input hashes, compressed policy traces and repeats, aggregate tables, validation logs, and timing records in `docs/eval/gcjr_solver/`.
- The synthetic comparison's release and reproduction instructions in `docs/eval/prospective_extension/final-release/` and `docs/eval/prospective_extension/COMPLETE_REPRODUCTION.md`.
- The root MIT license applies to project software and associated documentation. It does not relicense third-party data.

## Published replay dataset

`data/sherlock-replay-corpus/` is gitignored in Git. The complete export is published at [AliAanKhowaja/sherlock-replay-corpus](https://huggingface.co/datasets/AliAanKhowaja/sherlock-replay-corpus), revision `dddeee826062d329e921f4b9a2664cefb217ddee`. It contains 185 retained recordings and one separate missing-request control. Public download of the README, case index and a replay database was verified with the Hugging Face CLI. The dataset repository was recreated on 2027-01-01 so withdrawn revisions are no longer retrievable by hash; the current commit is its only revision.

The local card asserts no dataset-wide license; it uses `other` license metadata and component-scoped terms. It records MIT for the Sherlock-authored team code and source-specific terms for copied questions and answers: AEGIS, GSM8K, MATH and SimpleQA Verified are listed as MIT; Who&When Pro as CC-BY-4.0. It states that no license is granted for SciBench-derived rows or for generated model replies and recordings. The card includes full attribution, CC-BY-4.0 modification details and MIT notice text for the listed MIT components, and records the completed pilot transcript review. It notes the current SciBench dataset card and GitHub repository contain MIT declarations while the original paper states academic use for its textbook data; neither is treated as clearing underlying textbook rights. A prior card revision declared CC-BY-4.0 for the compilation; that dataset-wide declaration was withdrawn because it could be read as granting redistribution and commercial rights in third-party content and generated replies that the authors cannot license, and the withdrawn revision is no longer retrievable. These are the card's declarations, not a completed legal audit. A model's Apache-2.0 license alone does not establish redistribution rights for every generated response.

Publishing the recordings did not resolve the source-data terms for SciBench-derived content or generated replies. The corrected card records those unresolved terms without asserting a dataset-wide license; establishing permission or gating/removing the affected components would be needed for a fully cleared release. The retained release keeps the data with this disclosure. If components are later removed, do not silently drop SciBench rows and retain the old 1,110-condition claims: a restricted release must disclose missing inputs and its reproducibility limits. The dataset publication does not change upstream licenses or grant rights beyond the source terms.

A pattern-based privacy and credentials scan on 2027-01-01 covered all exported text files and every table field in all 186 SQLite recordings (`docs/eval/replay_corpus/privacy_scan.py`). It found no credentials, API keys, tokens or password/secret assignments. It found three public PyPI package-maintainer email addresses in cached metadata from `GET https://pypi.org/pypi/langgraph-api/json` in 137 recordings. The scan is a pattern-based check, not a guarantee that every sensitive value is absent; the card records its scope and finding.

## Intended use and source compatibility (B3)

Intended use of the project code, synthetic cases and result traces is research on replay fidelity, minimal repair recovery and certification. Benchmark-derived recordings are intended for offline academic evaluation and reproduction. They are not validated for decisions about people, deployment across arbitrary workflows or commercial reuse of source benchmark content. This statement describes intended use; it is not a license restriction, does not add restrictions to the existing MIT software license, and does not create permissions for third-party data. The dataset card asserts no dataset-wide license and records component-scoped terms separately.

Source assessment, checked 2026-12-19:

| Artifact | Source statement | Use here and assessment |
|---|---|---|
| [AEGIS, pinned card](https://huggingface.co/datasets/Fancylalala/AEGIS/blob/b936269a5143e4450242d8628bff026bdc5bae18/README.md) | Research benchmark for agent error detection; MIT declaration. | Published traces support ranking; selected questions/keys support a distinct injected replay task. Aligned with broad agent-evaluation research, but not the original benchmark endpoint. No separate deployment purpose was found in the inspected card. |
| [Who&When Pro, pinned card](https://huggingface.co/datasets/Leoxx/whowhen_pro/blob/0bd196c8a040841c4ae167ab33cc8151de246f1f/README.md) | Agent failure-attribution benchmark; CC-BY-4.0 declaration. | Same distinction between ranking and the new replay task. Attribution labels are not treated as repair-family gold. No separate deployment purpose was found in the inspected card. |
| [SciBench paper](https://proceedings.mlr.press/v235/wang24z.html), Ethical Statement, p. 9 | Textbook data are intended for academic use. | Offline academic evaluation is aligned with that stated purpose. This does not establish unrestricted redistribution or commercial-use permission. |
| [SciBench current card](https://huggingface.co/datasets/xw27/scibench/blob/main/README.md) and [GitHub repository](https://github.com/mandyyyyii/scibench) | Card contains an MIT declaration; GitHub repository has an MIT license. | This updates the earlier local card's “unspecified” observation. Preserve the distinction between the cards/repository and the paper's academic-use statement; do not assume they clear all underlying textbook rights. The released card gives full attribution and grants no CC-BY license for SciBench-derived rows. |
| Qwen3.8-27B model and generated replies | Apache-2.0 model license. | No separate license is granted for generated replies or recordings; the model license alone does not establish redistribution rights for outputs. |
| Sherlock-created synthetic cases and verdict/query records | Research on the specified repair/replay task. | Used for that purpose. Results do not validate arbitrary deployed systems or decisions about people. |

This assessment addresses the B3 disclosure question. It is not an exhaustive rights audit of every upstream asset, access agreement or generated response. Retain attribution and original conditions. Where redistribution is unresolved, source-directed acquisition is the proposed reproduction route; no new downloader or permission grant is claimed here. The corrected dataset card revision `dddeee826062d329e921f4b9a2664cefb217ddee` withdraws the earlier dataset-wide CC-BY-4.0 declaration, includes full upstream notices, and grants no license for unresolved components. The experiment inputs were not changed or filtered.

The selected benchmark corpus is not representative of users or demographic groups. Its findings must not be used to assign responsibility to people or make unsupported comparisons between populations. Source text is not necessarily anonymous merely because it is publicly accessible. A pattern-based privacy and credentials scan was completed for the exported files, but it does not replace context-specific review before reuse or future collection.

## Commands

From the repository root, numerical manuscript verification requires Python 3 and the committed result archive:

```sh
python3 docs/paper/check_results.py
```

Full recorded-policy reproduction additionally requires the published replay dataset and the locked Sherlock environment:

```sh
bash docs/eval/gcjr_solver/reproduce.sh
python3 docs/eval/replay_corpus/privacy_scan.py
```

For the synthetic release, follow `docs/eval/prospective_extension/COMPLETE_REPRODUCTION.md`; its source archive is distinct from the historical recorded solver data.

## Manuscript builds

The named preprint is `sherlock.tex`. `build_acl.py` generates the named ACL-format preprint source from it plus `acl-introduction.tex`, relocating implementation and supporting detail into appendices. It does not alter results. The official `acl.sty` was obtained from [acl-org/acl-style-files](https://github.com/acl-org/acl-style-files/blob/master/acl.sty) on 2026-12-19 and is retained unmodified.

```sh
python3 docs/paper/build_acl.py
cd docs/paper
pdflatex -interaction=nonstopmode -halt-on-error sherlock.tex
pdflatex -interaction=nonstopmode -halt-on-error sherlock.tex
pdflatex -interaction=nonstopmode -halt-on-error sherlock-acl.tex
pdflatex -interaction=nonstopmode -halt-on-error sherlock-acl.tex
```

The ACL-format PDF uses the original authors and affiliation from the named preprint.
