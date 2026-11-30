# Step 08 remediation: implementation report

**Status: IMPLEMENTED, uncommitted, pending fresh independent review.** The
owner authorized the reviewer (Claude) to apply the review fixes. Under
CLAUDE.md these changes must not be self-approved and need a fresh
independent review.

- **Base revision:** `835908d`, with uncommitted working-tree changes.
- **Scope:** REV-001 to REV-008, REV-010 and REV-011 from
  `reports/reviews/step08-claude/`.
- **Out of scope** (owner decision 2026-11-27, "review only"): the
  specification-compliance findings REV-012 to REV-022 in
  `10_SPEC_COMPLIANCE_ADDENDUM.md`. These include the R1 version definition.
- **Unchanged:** eligibility rules, `revision_kind`, the launch blocking rule,
  labels and existing config values.

## Changes

| Finding | Change | Files |
| --- | --- | --- |
| REV-001 | Mutually exclusive change-form classes. `primary_windows` (k=2…5): all-mechanical, ≥1 non-mechanical, strict, distinct definitions | `revision_observations.py`, pipeline `--revision-pattern-summary --assessment-input` |
| REV-002 | `server_cluster_components` column in the distribution CSV. New `concentration_summary.json` (top prefixes and servers with shares, largest clusters). `server_grouped` scenario (`representative_unit`) | `statistics.py`, `--concentration-summary`, config (scenario added) |
| REV-003 | `target_launch_difference_class` and `_paths_json` columns; observer runtime (`observer`/`image`/`imageTag`) vs. configuration. Diagnostic only | `metadata.py`, `output.py` |
| REV-004 | `scanner_provenance` in the manifest (local rescan, ruleset, upstream pattern set, WARDEN version). Report labels the rescan and adds upstream scan and classification coverage | `scanner.py`, `manifest.py`, `report.py`, `--warden-dir` |
| REV-005 | `max_window_distinct_definitions` and `k4_window_distinct_definitions` columns. Report cites the upstream per-session alternation note | `output.py`, `report.py` |
| REV-006 | Manifest regenerated, `processing_version` `step08-remediation-v1`. **Fully resolved only after commit**, because `git_revision` still records `835908d` | `manifest.py` |
| REV-007 | `eligibility.py` re-exports `windows.assess_windows`; the duplicate logic and its test were removed | `eligibility.py`, `tests/unit/test_eligibility.py` (deleted) |
| REV-008 | 14 new unit tests, including the 6 brief sequences on reconstructed JSONL fixtures, plus an opt-in real-data golden test on 20 identities | `tests/unit/test_histor_remediation.py`, `tests/integration/test_histor_golden_sample.py` |
| REV-010 | Report examples drawn from distinct publisher prefixes | `report.py` |
| REV-011 | Owner's specification archived unchanged | `docs/research/step08_specification.md` |
| Docs | Reproduction commands and diagnostics section; ADR note | `docs/methodology/data_preparation.md`, `docs/decisions/002_histor_eligibility.md` |

## Verification (actually executed, 2026-11-27)

| Check | Result |
| --- | --- |
| `uv run --locked pytest -q` | 68 passed, 1 skipped (golden; opt-in) |
| `HISTOR_GOLDEN=1 … pytest tests/integration/test_histor_golden_sample.py` | 1 passed (20/20 real identities) |
| `ruff check .` / `ruff format --check .` / `git diff --check` | pass / 71 formatted / clean |
| Full rerun into `data/interim/histor/eligibility/remediation-20261127/` (existing index reused; raw hashes verified against the baseline) | Completed, after a report-stage bug was fixed (a shadowed `targets` variable) and that stage rerun |
| Histories, assessment and cluster Parquet vs. originals | row-identical (215,945 each) |
| Funnel and exclusion CSVs | byte-identical |
| Distribution CSV | identical apart from the new column |
| Existing scenarios | unchanged apart from the new `representative_unit` key |
| New diagnostics vs. the independent audit | digit-only 230,928; whitespace 467; k=4 windows 26,101 with 8,058 all-mechanical / 18,043 any non-mechanical / 15,680 strict; distinct split 24,372 / 1,213 / 516; components k=4 2,821; server_grouped k=4 2,821; pipeworx at k≥20 97.4%; largest k=4 cluster 1,857: **all match** |
| Launch classes on the 7,348 "different" targets | observer runtime only 7,320; configuration 5; both 23 |

Known difference from the audit: case/punctuation-only events number 1,912
here versus 1,911 in the audit. The cause is `casefold` here versus `lower` in
the audit script; one event moved from `description_text`.

Not verified: the scanner rescan was reused, not regenerated (REV-004
residual). Runtime was not measured end to end; the run took about 16 minutes,
14:56–15:13.

## Outputs

All in `data/interim/histor/eligibility/remediation-20261127/`, including
`manifest.json` and `histor_eligibility_report.md`. The original artifacts were
not modified.

## Open items

- REV-012 to REV-022 are for Codex (see the review handoff 08).
- The owner must declare N (`min_independent_clusters`) for R8.
- Commit the changes on owner request, then regenerate the manifest so
  `git_revision` matches.
- Independent re-review of this diff is required.
