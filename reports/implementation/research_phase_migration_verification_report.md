# Research phase migration verification report

## Scope and status

Status: **VERIFICATION_INCOMPLETE**. This is a repository naming migration,
not approval of research work. The current research work remains **Phase 03 —
HISTOR Data Labeling, Activity 03.01 — Labeling Feasibility Analysis**.

Baseline revision: `af03df96f4cd6a101b0246dc8122b75e501f012f` on `main`, with a
clean working tree. The migration renames six active Activity 03.01 files,
updates the one active progress link, and adds two migration regression tests.
The exact mapping is in
`docs/research/research_phase_migration_mapping.csv`.

## Verification

| Check | Baseline | Post-migration |
| --- | --- | --- |
| Repository tests | 100 passed, 6 skipped | 102 passed, 6 skipped |
| Ruff lint | passed | passed |
| Ruff format check | passed | passed |
| Legacy Phase 03 CLI help | passed | canonical CLI help passed |
| Full-data feasibility workflow | not captured before rename | canonical run completed twice; 11 artifacts per run and all SHA-256 values matched |
| Golden tests | 6 skipped; `HISTOR_GOLDEN=1` required | 5 passed, 1 skipped (missing `HISTOR_AUDIT_OUT`) |
| Coverage | not configured (`pytest-cov` absent) | not configured |

The canonical workflow used the local immutable snapshot
`data/raw/histor/2026-11-16`, reviewed eligibility directory
`data/interim/histor/eligibility/r1-review-fixes-20261127`, and existing
definition index. It wrote only to two separate `/private/tmp` directories.
No scanner, model, external API, labeling, or dataset-construction action was
performed.

## Integrity and exceptions

The existing tracked artifact-inventory report
`research_phase_migration_artifact_integrity.csv` records matching pre/post
hashes for the protected raw snapshot, reviewed outputs, manifests, ADRs, and
historical review evidence. Those artifacts were not moved or modified.

Retained legacy terms are limited to historical evidence, the roadmap's legacy
mapping, the migration mapping and its assertions, and frozen output-schema
fields such as `step08_source`. Renaming those fields or reviewed artifact
paths would change a stored research schema or invalidate a historical hash.
They are not executable aliases or compatibility wrappers.

## Limitations

The baseline did not include an output capture from the retired CLI, so direct
old-versus-new byte comparison is unavailable. Equivalence is supported by the
same calculation body, preserved unit assertions, and two hash-identical
full-data canonical runs. Full golden-test execution remains opt-in under
`HISTOR_GOLDEN=1`; the final test run records its actual outcome.
