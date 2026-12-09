# Activity 03.04 — WARDEN and HISTOR Classifier Evidence Preparation

**Status:** Implemented and execution-verified. r2 corrects independent-review findings REV-001 to REV-005. Focused re-review APPROVED at `0222e86`; researcher accepted 2026-12-09. r2 (`data/interim/histor/labeling_evidence/r2-20261209/`) is the accepted canonical evidence dataset.

## Scope and change set

The original implementation was committed as `d7915fe`. The corrections are uncommitted working-tree changes on top of it:

- `src/mcp_history_security/data/histor/labeling_evidence.py`
- `pipelines/histor_labeling_evidence.py`
- `tests/unit/test_histor_labeling_evidence.py`
- [specification](../../docs/research/histor_labeling_evidence_preparation_specification.md)
- this report
- [research progress](../../docs/research/research_progress.md)

The independent review ([reports/reviews/histor_labeling_evidence_preparation.md](../reviews/histor_labeling_evidence_preparation.md)) is preserved unchanged with its historical verdict.

No scanner, classifier, GPT, Claude, human review, semantic label, weak label, sample selection or partition generation was run. Activity 03.05 was not started.

## Correction closure matrix

| Finding | Correction | Verification | Result | Remaining limitation |
|---|---|---|---|---|
| REV-001 (P1) | Every `hidden_change ≠ none` routes standard with `hidden_character_evidence_pending_semantic_assessment`. Unknown values are rejected at input and fail closed in `_route`. Priority is never lowered. | 7 parametrised/combination unit tests; real-data r1 vs r2 diff | Exactly 19 targets change, all `persistent_unchanged`, all train, all `none → standard` with `sampled_population`; no other change | The hidden-character reason is an occurrence signal; semantic assessment is 03.05+ |
| REV-002 (P2) | Fixture-based end-to-end tests. The assignment hash is a keyword parameter for tests only; the CLI keeps the frozen gate, and a test asserts the default rejects fixtures. | 11 integration-style tests | Success, determinism, invariants, r8/assignment hash mismatch, duplicate, set mismatch, unverified mapping, invalid partition, unknown hidden state and missing column all covered | — |
| REV-003 (P2) | Manifest `execution` block: command, git revision, porcelain status, code SHA-256, Python, PyArrow and PyYAML versions. Also `input_paths` and a `deterministic_data_artifacts` list. | Two real runs; manifests compared with `execution` removed | Identical; all output hashes verify | The git revision records `d7915fe` plus a dirty tree, because the corrections are uncommitted; the code hashes identify the exact code |
| REV-004 (P2) | All 12 listed fields carried verbatim; retrieval contract documented in the specification | Field-by-field comparison to sources | 0 discrepancies; 79 exposed targets keep `material_exposure_ids`, all in train | Raw definition text stays in Phase 02 stores (resolved by hash) |
| REV-005 (P3) | `warden_state` and the carried fields added to the required columns. `validation.json` is computed from inputs and output. `classifier_after_findings > 0` routes standard. Report and specification updated. | Unit tests; real-data validation | All computed values as expected; the classifier change affects 0 r8 targets | — |

## Real-data execution (r2)

**Commands:**

```
uv run python pipelines/histor_labeling_evidence.py \
  --evidence-dir data/interim/histor/labeling_feasibility/r8-20261207 \
  --partition-dir data/interim/histor/partitioning/frozen-v1.0-20261209 \
  --output-dir data/interim/histor/labeling_evidence/r2-20261209
```

The same command was run again with `--output-dir …/r2-20261209-repeat`. Both directories are git-ignored.

**Routing before and after:**

| Route | r1 | r2 |
|---|---|---|
| priority | 76 | 76 |
| standard | 3,168 | 3,187 |
| none | 7,174 | 7,155 |
| total | 10,418 | 10,418 |

**Routing reasons (r2):** after_block 76; introduced_block 8; introduced_advisory 258; modified 233; persistent_advisory 2,876; removed 404; hidden-character pending assessment 28 (r1: 9).

**Partition and identity:**

- Partitions are 7,292 / 1,563 / 1,563.
- The assignment SHA-256 is `16772f55fcf11ec2a11b94b4ea265fbf541d755a1aaa46a3648cf29624d547f9`.
- Identity sets are equal, all 10,418 mappings are verified, and there are 0 duplicate, missing or unexpected targets.
- r1 and r2 differ in no column other than route, reasons and obligation.

**Invariants:** 0 semantic labels, 0 weak labels, 0 human-verified records, 0 assessments run, and 0 records that are not `unlabeled`. All 79 materially exposed targets are in train.

**Output hashes (r2, identical in the repeat):**

| File | SHA-256 |
|---|---|
| `labeling_evidence.parquet` | `b753c7cdd6d2fa668979e6292404dc3d3eb1433ce212be31f71c7f4732fb291b` |
| `evidence_statistics.csv` | `a2290db3d149ba0c3bc6e4ffbc27c2514d5e286077892206d2829f7901103733` |
| `routing_reason_statistics.csv` | `032b0fdbdd4b75d7f87ab0cc2e98bf4992a3fbca0117f3035c5beb92b31aaab8` |
| `validation.json` | `a60d73a70f22bfc5fdd9deb29136eff4ed01c21f21c1ff4ddbd36acde3198eca` |

## Verification

| Check | Result |
|---|---|
| `uv run pytest tests/unit/test_histor_labeling_evidence.py -q` | 26 passed |
| `uv run pytest -q` | 210 passed, 6 skipped (golden-gated) |
| `HISTOR_GOLDEN=1 HISTOR_AUDIT_OUT=data/interim/histor/audit-reproduction uv run pytest tests/integration -q` | 7 passed |
| r2 vs r2-repeat data artifacts (`cmp`) | 4/4 byte-identical; manifests identical except `execution` |
| SHA-256 inventory of r8, frozen v1.0, r1 and r1-repeat (38 files) before and after both runs | Unchanged |
| `uv run ruff check .` | Passed |
| `uv run ruff format --check .` | 145 files formatted. One pre-existing, unrelated Markdown hit in `reports/implementation/histor_labeling_methodology_codebook_corrections.md`, left unchanged. |

The original r1 report stated 189 passed tests. The independent review observed 191 at `d7915fe`; 191 is the correct pre-correction count.

## Limitations and handoff

- Only 3 HISTOR classifier pairs are comparable. This is an inherited dataset limitation.
- Routing is preliminary and non-semantic. `none` is not a legitimacy judgment.
- The r1 artifacts are preserved but superseded by r2.
- Activity 03.04 accepted 2026-12-09 ([acceptance record](../../docs/research/phase03_activity_0304_acceptance_record.md)). Activity 03.05 has not started.
