# Activity 03.04 — WARDEN and HISTOR Classifier Evidence Preparation

**Status:** Implemented and executed (r2, after correction of independent review findings REV-001 to REV-005). Independent re-review APPROVED at `0222e86`; researcher accepted 2026-12-09 ([acceptance record](phase03_activity_0304_acceptance_record.md)). Canonical evidence dataset: `data/interim/histor/labeling_evidence/r2-20261209/`.

This activity consumes only accepted Activity 03.01 r8 target evidence and
the frozen Activity 03.03 v1.0 assignments. It produces one target-level
Parquet record per eligible target, retaining mapping hashes, WARDEN transition
counts and coverage, classifier comparison state, hidden-character transition
state, frozen partition metadata, and codebook §6.2 preliminary routing.

No scanner, classifier, GPT, Claude, human review, semantic label, or weak
label is run or created. Missing classifier data remains explicitly
insufficient; it is never a negative result. The routing output is preliminary
and non-semantic: `priority`, `standard`, or `none`, with every applicable
observable reason retained. Future assessment-dependent conditions remain
`initial_pending`.

## Routing rules (codebook §6.2, observable conditions only)

- **Priority:** `warden_new_block > 0` (`introduced_block`), `warden_after_block > 0` (`after_block`). Priority records keep all concurrent standard reasons.
- **Standard:**
  - introduced advisory, modified, persistent advisory (after-state advisory) and removed WARDEN findings;
  - `classifier_state = finding` or `classifier_after_findings > 0` (`classifier_finding`);
  - `warden_coverage ≠ both_scanned` (`coverage_complete_false`);
  - any `hidden_change` other than `none` (`hidden_character_evidence_pending_semantic_assessment`).
- r8 records hidden-character *occurrence transitions* (`introduced`, `modified`, `persistent_unchanged`, `removed`, `indeterminate`), not a semantic Unicode determination. Every value other than `none` is therefore unexplained evidence under §6.2. It creates a review obligation and is never a malicious judgment.
- Input values outside this contract are rejected. `_route` also fails closed to standard for any non-`none` value.
- Classifier absence is not `coverage_complete = false`. That codebook attribute refers to WARDEN comparison coverage.

## Input integrity

The pipeline does the following before joining by `(server_id, tool_name, target_change_id)`:

- It verifies every r8 manifest output hash and the frozen assignment SHA-256 (`16772f55…47f9`). The CLI always uses this frozen value. Only tests may pass a fixture hash.
- It rejects duplicate identities, missing required columns, mapping/evidence set disagreement, assignment/evidence set disagreement, unverified mappings, invalid partition values and unknown hidden-character states.

It does not modify either authoritative input directory.

## Outputs and provenance

The output directory contains `labeling_evidence.parquet`, `evidence_statistics.csv`, `routing_reason_statistics.csv`, `validation.json` and `manifest.json`.

- **Validation:** `validation.json` values are computed from the inputs and generated records. They are not asserted constants.
- **Manifest contents:** input paths, input and output hashes, and, under `execution`, the command, git revision, working-tree status, code hashes, Python version, and PyArrow/PyYAML versions.
- **Determinism:** `execution` legitimately differs between runs. The deterministic data artifacts are exactly the files listed in `output_sha256`/`deterministic_data_artifacts`.

## Annotation evidence and retrieval contract (REV-004)

The following fields are copied verbatim into each record:

| Source | Fields carried |
|---|---|
| r8 `target_screening_evidence.parquet` | `warden_state`, `warden_before_findings`, `warden_after_findings`, `classifier_before_findings`, `hidden_added_code_points`, `hidden_modified_subtype` (plus the transition fields listed above) |
| r8 `target_mapping_verification.parquet` | `target_timestamp`, `before_definition_status`, `after_definition_status` (plus digests and definition hashes) |
| Frozen `partition_assignments.parquet` | `material_exposure_ids`, `primary_cohort`, `source_identity` (plus partition, group, cluster and cohort fields) |

Activity 03.05 and later activities retrieve any other field as follows:

1. Verify the file's SHA-256 against the r2 `manifest.json` `input_sha256`.
2. Join on `(server_id, tool_name, target_change_id)`.

Raw definitions are resolved through the carried `before_definition_hash`/`after_definition_hash` (or digests) in the Phase 02 definition store. Raw text is not duplicated here.

All evidence, routing, exposure and provenance fields are annotation-only. Under codebook §14 they must never be used as model-training features.
