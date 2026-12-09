# Activity 03.04 — WARDEN and HISTOR Classifier Evidence Preparation

**Status:** Implemented and execution-verified; pending focused independent review and owner acceptance.

## Scope and change set

The implementation adds `labeling_evidence.py`,
`pipelines/histor_labeling_evidence.py`, focused routing tests, and the
Activity 03.04 specification. It reuses Activity 03.01 r8 target mapping and
screening evidence plus Activity 03.03 frozen v1.0 assignments. No scanner,
classifier, GPT, Claude, human review, semantic label, weak label, or
partition generation was run.

The pipeline validates every r8 manifest-output hash and the frozen assignment
SHA-256, then joins on `(server_id, tool_name, target_change_id)`. It rejects
duplicate identities, unequal identity sets, unverified mappings, and invalid
partitions. It writes git-ignored local artifacts to
`data/interim/histor/labeling_evidence/r1-20261209/`: canonical
`labeling_evidence.parquet`, evidence and routing statistics, validation, and
a provenance manifest.

## Evidence and routing

The canonical records retain mapping hashes, WARDEN transition counts and
coverage, classifier availability/comparability, hidden-character transitions,
candidate-queue membership, and frozen partition/group/cohort metadata.
Missing classifier data stays explicitly insufficient; it is not negative.

Only observable Activity 03.02 §6.2 conditions are routed. Blocks are
`priority`; advisory/modified/persistent-advisory/removed evidence, classifier
findings, incomplete WARDEN coverage, and hidden-character transition evidence
are `standard`. Priority retains concurrent standard reasons. R8 does not
provide a semantic Unicode determination, so its hidden-character records are
explicitly pending semantic assessment. Both assessor fields are `not_run`,
assessment is `initial_pending`, and every record is `unlabeled`.

## Execution reconciliation

The run produced 10,418 records: train 7,292, validation 1,563, test 1,563.
All mappings were verified; duplicates, missing assignments, and unexpected
targets were zero. The frozen assignment SHA-256 matched
`16772f55fcf11ec2a11b94b4ea265fbf541d755a1aaa46a3648cf29624d547f9`.

Overlapping overall evidence indicators reconcile to r8: 258 introduced
WARDEN targets, 8 introduced-block, 213 modified-only, 471
introduced-or-modified, 2,782 persistent, 404 removed, 76 after-state block,
9 hidden-character changed, 267 existing candidate-queue, and 3 complete
classifier pairs. Preliminary routing is 76 priority, 3,168 standard, and
7,174 no-current-route; the last value is not a legitimacy judgment.

## Verification

| Check | Result |
| --- | --- |
| `uv run pytest tests/unit/test_histor_labeling_evidence.py -q` | 7 passed |
| Full preparation pipeline | 10,418 records; validation passed |
| Repeat pipeline + `diff -rq` | byte-identical |
| `uv run pytest -q` | 189 passed, 6 golden-gated skipped |
| `uv run ruff check .` | passed after one line-wrap correction |
| `uv run ruff format --check .` | one pre-existing Markdown code-block hit in `histor_labeling_methodology_codebook_corrections.md`; all 144 other files formatted |

## Limitations and handoff

Raw scanner/classifier detail remains traceable through accepted r8 source
artifacts rather than being duplicated. Future assessments, human labels, and
model-feature exclusion are intentionally outside this activity. Activity
03.04 is ready for focused independent review; it is not accepted or complete.
