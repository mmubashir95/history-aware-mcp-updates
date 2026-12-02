# Step 09.0 implementation report

Status: completed execution with non-blocking evidence limitations.  This
report supersedes neither the historical partial-progress report nor Step 08.

The runner `pipelines/analyze_step09_0.py` reads the frozen R1 eligibility
table, raw changes, raw classifier records, Step 08 WARDEN linkage, and the
verified definition-offset index. It produced
`data/interim/histor/step09_0/r3-20261201/`. All 10,418 k>=5 targets mapped to
one raw modification and both raw definitions; no mappings mismatched.

Execution: `UV_CACHE_DIR=/tmp/codex-uv-cache uv run --no-sync python -I
pipelines/analyze_step09_0.py --eligibility-dir .../r1-review-fixes-20261127
--raw-dir data/raw/histor/2026-11-16 --index .../definitions-step08-offset.sqlite
--output-dir data/interim/histor/step09_0/r3-20261201`.

The output is deterministic under the fixed inputs. Scanner evidence was
available on both sides for all targets. Classifier coverage was complete on
only 3 comparable targets, so it is supplementary only. No labels, scans,
external calls, or Step 08 changes were made. Residual limitation: publisher
identity is conservative exact repository/package metadata, not proven legal
ownership.

## Verification

| Check | Actual result |
| --- | --- |
| Standalone direct raw-change join | 10,418 unique targets; 10,418 raw matches; 0 missing |
| Runner mapping plus indexed raw definitions | 10,418 verified; 0 mismatches |
| Unit and repository tests | 100 passed, 6 skipped (golden-data tests require `HISTOR_GOLDEN=1`) |
| Ruff lint | passed |
| Ruff format check | passed |
| Second full run | all ten deterministic analytical artifacts hash-identical |

No raw inputs, reviewed Step 08 outputs, ADRs, or the pre-existing partial
progress report were modified. The exact code change set is the new runner,
`step09.py`, Step 09 tests, and specification; generated artifacts are under
the ignored interim-data directory. Independent review and owner acceptance
remain required before treating this work as research-approved.

## Migration annotation — 2026-12-02

This descriptive filename was adopted by the active-naming migration. The
preceding content is preserved verbatim from pre-migration revision `af03df9`;
it records the names and paths that actually existed during execution. The
canonical relocated output path is documented in
`docs/research/research_phase_migration_mapping.csv`; it does not alter this
historical execution claim.
