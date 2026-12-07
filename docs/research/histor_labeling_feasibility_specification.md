# Activity 03.01 — Labeling Feasibility Analysis

This phase measures available recorded evidence for the fixed, last-substantive
Phase 02 eligibility target of every tool with `max_eligible_k >= 5`; it assigns no labels.
Inputs are the immutable HISTOR snapshot, the reviewed R1 eligibility table and
its scanner linkage table, plus the checked definition-offset index.

For every target, the runner verifies the explicit modification record and
resolves both target definitions from their raw toolset digests.  All security
evidence compares the raw before/after pair of the target change, never two
retained R1 versions.  WARDEN is comparable only if both raw states were
scanned; classifier evidence is comparable only when both toolsets have
complete classifier assessments (every tool checked, none truncated).
WARDEN findings use the frozen Stage 2 linkage (rule code and parsed location,
with multiplicity); a persistent identity whose message changed is reported as
modified. Classifier findings are compared by sorted category set and
severity; a category set that persists with a changed severity is modified.

Each source has three target-level evidence states: `finding` (comparable,
with an introduced or modified finding), `no_finding` (comparable, none), and
`insufficient_coverage`. Missing or partial assessments are never clean. The
screening overlap reports all nine state combinations, for any-tier and
block-only WARDEN evidence, and reconciles to the cohort.

Hidden characters use the established R1 detector applied per character.
Per string path, the ordered hidden characters of the raw before and after
definitions are compared: `none`, `introduced`, `removed`,
`persistent_unchanged` (identical per-path sequences), `modified` (subtypes
`occurrences_added`, `relocated`, `occurrences_removed_only`), or
`indeterminate` when a definition is unavailable.

Source identities are exact GitHub/GitLab repository URLs or package names
from registry metadata. They are self-declared or package-level identifiers,
not verified publisher ownership; the dataset records no ownership field.
Registry name prefixes are reported separately as an unverified namespace.
Identity extension is a sensitivity analysis only. It unions existing
server/duplicate-cluster components with exact identities, while leaving
unknown identities unlinked, and cannot modify the official Phase 02 groups.
Review-workload scenarios count unique targets, representatives and groups;
person-hours use assumed 2/5/10-minute review times, not measurements.

Outputs: `target_mapping_verification.parquet`,
`target_screening_evidence.parquet`, `classifier_coverage.csv`,
`warden_target_analysis.csv`, `screening_overlap.csv`,
`hidden_character_analysis.csv`, `source_identity_distribution.csv`,
`identity_concentration.csv`, `grouping_comparison.csv`,
`review_workload_estimate.csv`, `summary.json` and `manifest.json`.
Acceptance requires one target per tool, raw mappings verified, deterministic
outputs, and reconciled output counts. Limitations: identity is not ownership
proof; original classifier coverage is toolset-level and sparse; scanner and
classifier output remain candidate-discovery evidence, not ground truth.
