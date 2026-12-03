# Research phase migration corrections closure report

## Scope and status

Implementation-side correction of the independent review dated 2026-12-02.
Status: **ready for independent re-review, not self-approved**. This work is
repository maintenance under Phase 03 / Activity 03.01 and does not change
eligibility methodology, labels, fixed targets, clustering, or research status.

## Finding closure matrix

| Finding | Status | Implementation evidence |
| --- | --- | --- |
| REV-001 | RESOLVED_AND_VERIFIED | Historical reports restore baseline/`0f76ec6` wording; tests assert original commands and paths. |
| REV-002 | RESOLVED_AND_VERIFIED | Verification report now records actual commands, results, limitations, and no tracked-CSV claim. |
| REV-003 | CORRECTED 2026-12-03 (was incorrectly claimed resolved at `232e904`) | `report.py` is now byte-identical to `af03df9`; pinned by SHA-256 against the accepted manifest. |
| REV-004 | RESOLVED_AND_VERIFIED | ADR 007 narrowly supersedes ADR 006 active-naming provision; roadmap and activity IDs unchanged. |
| REV-005 | RESOLVED_AND_VERIFIED | Canonical output directory/report name and `eligibility_source` are active; legacy directory absent. |
| REV-006 | RESOLVED_AND_VERIFIED | Expanded mapping covers renames, restores, relocation, schema key, docs, reports, and additions. |
| REV-007 | RESOLVED_AND_VERIFIED | Regression suite covers entry points, CLI contract, provenance, mapping, governance, frozen text, and metadata. |
| REV-008 | RESOLVED_AND_VERIFIED | `05_revision_substance.py` source-provenance comment restored and pinned. |
| REV-009 | RESOLVED_AND_VERIFIED | Neutral preparation-pipeline message replaces inaccurate status assertion. |
| VG-1 | RESOLVED_AND_VERIFIED | Detached baseline plus two corrected full-data runs: 10/10 scientific artifacts byte-identical. |
| VG-2 | BLOCKED | Coverage tooling is absent from the declared environment; no percentage is claimed. |
| VG-3 | RESOLVED_AND_VERIFIED | Full opt-in golden/R10 suite passed; Phase 02 source calculations were not changed. |

## Full-data hashes (recorded Activity 03.01 outputs, not accepted)

```text
classifier_coverage.csv                 5f7b9c4ddeb91268cacbb09ee03ecb8f86560dfa87d7d2eff5ff7325b697b803
grouping_comparison.csv                 ced3a5f35d5ffb6373b0a60c670c78cc623c43c81a6ea51a562ee79c755e971e
hidden_character_analysis.csv           5256bfc4eda18d1793978844909e7757f65eb65076b8cd4787de9cad22fb99a0
publisher_distribution.csv              422aee044694e3c3f1a0be2583ed7f99974147f4c8879759114f57b4a778f03d
review_workload_estimate.csv            ada7b24a0183a90bfa2974df33b865c3688dd060d430ac009988752c2f833a72
screening_overlap.csv                   df235d9674e7b88f979e9069f7f9557114f6c429f648fc1d2aec7d8a6e7f1b35
summary.json                            73e79c49456951d2852221f63046870e66e7f16efaaa382fe6b5a9c1fe33ba6b
target_mapping_verification.parquet     a0c2aae52a73cb99538515ba27fca851d074644bbaedf516a1b94b590d762642
target_screening_evidence.parquet       644a13742d76593b567ddf9f40d2a53a0709cd81c2e9165b4ba2fa0ebb3980e8
warden_target_analysis.csv              e71f12a57b3f383093f1f1286c55d8158daee769e815764362ba36d81b6b843a
```

## Residual limitations

The closure does not independently approve Activity 03.01. Coverage is not
measured because the environment has neither `coverage` nor pytest coverage
support, and no unrecorded dependency was installed. Scratch-run outputs remain
outside the repository; their commands, normalization scope, and hashes are in
the verification report. No raw data, accepted manifests, labels, external
scans, or scientific calculation logic was changed.

## Review change set

The first correction set was committed as `232e904` (relative to `1b85671`).
The complete artifact-by-artifact accounting is in the migration mapping.

## Re-review corrections — 2026-12-03

The final independent re-review of `232e904`
(`reports/reviews/research_phase_migration_final_review.md`) returned
REQUIRES_CORRECTIONS. At the researcher's request the reviewer applied these
corrections, which therefore require a fresh independent review:

| Finding | Correction |
| --- | --- |
| REV-003 | `report.py:1129` restored to the `af03df9` literal; file byte-identical to baseline. |
| REV-010 | Substring pin replaced by SHA-256 equality of `report.py` and `revisions.py` with the accepted manifest's `working_code_sha256`; mapping, exception inventory and both reports corrected. |
| REV-011 | Relocation test skips when the ignored output directory is absent; blob-prefix test skips when historical commits are unavailable (shallow clone). |
| REV-007 | Added an active-surface legacy-naming scan that consumes the exception inventory, and execution-time `outputs_sha256` checks for the relocated r4/r5 outputs. |
| REV-006 | Mapping adds the migration specification and cites only checks that exist; exception inventory lists `processing_version`, the definition index, Phase 02 intermediates and historical review files. |
| REV-002 | Verification report counts, status and "accepted" wording corrected; durable relocation hash table referenced. |

The working tree with these corrections is uncommitted. Verification results
are listed in the final review's re-review log.
