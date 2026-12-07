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
modified. Modified WARDEN findings are therefore a subset of persistent
findings, not a mutually exclusive category. Classifier findings are compared
by sorted category set and severity; a category set that persists with a
changed severity is modified.

Each source has three target-level evidence states: `finding`, `no_finding`
(comparable, none) and `insufficient_coverage`. The `finding` definitions
differ by source:

- **WARDEN primary finding:** a newly introduced finding only. Modified
  findings do not enter the primary state, the primary overlap or the
  candidate queue. WARDEN `no_finding` means only "no newly introduced
  finding"; persistent, modified or removed findings may still exist, so it
  is never evidence that the tool has no security finding.
- **WARDEN modified finding:** a persistent rule/location identity whose
  message changed. It is reported in a separate
  `introduced_or_modified_sensitivity` overlap scope, a potential review scope
  for Activity 03.02, not an approved replacement for the primary queue.
- **Classifier finding:** an introduced or modified finding when both
  toolsets have complete assessments.

Missing or partial assessments are never clean. The screening overlap reports
all nine state combinations for the primary any-tier, block-only and
introduced-or-modified sensitivity WARDEN scopes, and each reconciles to the
cohort.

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
The candidate queue is `combined_all_candidate_evidence` (introduced WARDEN
finding, classifier finding, or introduced/modified hidden characters).
`outside_candidate_queue` (formerly `weak_negative_pool_no_detected_evidence`)
holds targets outside the selected candidate-review queue under its current
evidence-selection criteria, with comparable WARDEN coverage and determinate
hidden-character state; targets lacking either are in neither set and are
counted in the reconciliation. This complement is not clean, evidence-free,
presumed legitimate or an established weak-negative population; its residual
WARDEN, classifier and hidden-character evidence is reported in
`outside_queue_residual_evidence.csv`. No weak-legitimate population is
established here; its definition and acceptance criteria belong to Activity
03.02 and subsequent pilot validation.

Outputs: `target_mapping_verification.parquet`,
`target_screening_evidence.parquet`, `classifier_coverage.csv`,
`warden_target_analysis.csv`, `screening_overlap.csv`,
`hidden_character_analysis.csv`, `source_identity_distribution.csv`,
`identity_concentration.csv`, `grouping_comparison.csv`,
`review_workload_estimate.csv`, `outside_queue_residual_evidence.csv`,
`summary.json` and `manifest.json`.
Acceptance requires one target per tool, raw mappings verified, deterministic
outputs, and reconciled output counts (overlap scopes, queue complement
and the residual WARDEN partition). Limitations: identity is not ownership
proof; original classifier coverage is toolset-level and sparse; scanner and
classifier output remain candidate-discovery evidence, not ground truth.
