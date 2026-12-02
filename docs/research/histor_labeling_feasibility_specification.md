# Activity 03.01 — Labeling Feasibility Analysis

This phase measures available recorded evidence for the fixed, last-substantive
Phase 02 eligibility target of every tool with `max_eligible_k >= 5`; it assigns no labels.
Inputs are the immutable HISTOR snapshot, the reviewed R1 eligibility table and
its scanner linkage table, plus the checked definition-offset index.

For every target, the runner verifies the explicit modification record and
resolves both target definitions from their raw toolset digests.  WARDEN is
comparable only if both raw states were scanned; classifier evidence is
comparable only when both toolsets have complete classifier assessments.
Missing or partial assessments are unknown, never clean.  WARDEN findings use
the frozen Stage 2 linkage; classifier findings are compared by sorted category
set and severity. Hidden-character status uses the established R1 detector.

Publisher extension is a sensitivity analysis only. It unions existing
server/duplicate-cluster components with exact GitHub/GitLab repository URLs
or package endpoints, while leaving unknown publishers unlinked. It cannot
modify the official Phase 02 groups. Acceptance requires one target per tool,
raw mappings verified, deterministic outputs, and reconciled output counts.
Limitations: repository/package identity is not ownership proof; original
classifier coverage is toolset-level and sparse; scanner and classifier output
remain candidate-discovery evidence, not ground truth.
