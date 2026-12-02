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
| REV-003 | RESOLVED_AND_VERIFIED | Frozen `Step 08 acceptance items` report text restored and pinned. |
| REV-004 | RESOLVED_AND_VERIFIED | ADR 007 narrowly supersedes ADR 006 active-naming provision; roadmap and activity IDs unchanged. |
| REV-005 | RESOLVED_AND_VERIFIED | Canonical output directory/report name and `eligibility_source` are active; legacy directory absent. |
| REV-006 | RESOLVED_AND_VERIFIED | Expanded mapping covers renames, restores, relocation, schema key, docs, reports, and additions. |
| REV-007 | RESOLVED_AND_VERIFIED | Regression suite covers entry points, CLI contract, provenance, mapping, governance, frozen text, and metadata. |
| REV-008 | RESOLVED_AND_VERIFIED | `05_revision_substance.py` source-provenance comment restored and pinned. |
| REV-009 | RESOLVED_AND_VERIFIED | Neutral preparation-pipeline message replaces inaccurate status assertion. |
| VG-1 | RESOLVED_AND_VERIFIED | Detached baseline plus two corrected full-data runs: 10/10 scientific artifacts byte-identical. |
| VG-2 | BLOCKED | Coverage tooling is absent from the declared environment; no percentage is claimed. |
| VG-3 | RESOLVED_AND_VERIFIED | Full opt-in golden/R10 suite passed; Phase 02 source calculations were not changed. |

## Full-data hashes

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

Review the uncommitted correction set relative to `1b85671` with
`git diff -- docs src pipelines tests reports/implementation`. The complete
artifact-by-artifact accounting is in the migration mapping; no commit, push,
or merge was made.
