# Research Naming Conventions

This locked convention implements the governance in the
[master research roadmap](research_roadmap.md). It applies prospectively and
preserves legacy artifacts.

## Research hierarchy

- Major phases use `Phase XX — Descriptive Research Phase Name`, with a
  two-digit identifier: `Phase 03 — HISTOR Data Labeling`.
- Activities use `Activity XX.YY — Descriptive Activity Name`, where `XX` is
  the parent phase and `YY` is the activity: `Activity 03.01 — Labeling
  Feasibility Analysis`.
- Use the hierarchy precisely: Activity 03.01 is not “Phase 03.01.”
- Routine implementation subtasks are subordinate to their approved activity.
  They need no extra research numbering and cannot create a new phase or
  activity.

Correct: `Activity 03.01 — Labeling Feasibility Analysis (formerly Step 09.0)`.

Incorrect: `Phase 03.01`, `Step 09.2` for a new activity, or a new “Phase 11”
without researcher approval.

## Files and artifacts

Use descriptive `snake_case` names for new scripts, reports, specifications,
and generated-data metadata. Prefer a meaningful suffix such as
`_specification`, `_report`, `_review`, `_manifest`, `_codebook`, `_analysis`,
or `_validation`.

Examples: `histor_labeling_feasibility.py`,
`histor_labeling_feasibility_specification.md`,
`histor_labeling_feasibility_report.md`, `histor_labeling_codebook.md`,
`histor_labeling_pilot_report.md`, and `histor_label_validation_report.md`.

Use the phase/activity identifier in a document title and metadata where it
helps discovery. Do not make a filename intelligible only by an unrelated
legacy step number. Existing historical names, including `step08_*` and
`step09_0_*`, are preserved for traceability and are not renamed merely to
conform.

## Versions and dates

- Use `v0`, `v1`, `v2`, and so on for actual artifact or dataset revisions.
- Use `YYYY-MM-DD` for snapshot and execution dates.
- Retain established reproducibility conventions where they already exist.
- Never use artifact revision numbers as phase or activity identifiers.

## Status and references

Use the status vocabulary in [research progress](research_progress.md):
`NOT_STARTED`, `IN_PROGRESS`, `VERIFICATION_INCOMPLETE`, `COMPLETED`,
`BLOCKED`, and `ONGOING`. A status must be supported by execution and
verification evidence. Links should use the authoritative phase/activity name,
with a parenthetical legacy name only when traceability requires it.
