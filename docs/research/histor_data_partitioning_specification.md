# Activity 03.03 — Provisional HISTOR Data Partitioning Specification

**Status:** `PROVISIONAL_CANDIDATE_NOT_FROZEN` (v0.1, 2026-12-08).

This specification creates candidate assignments for the fixed Phase 02 target
population. It does not create labels, approve a methodology, or freeze a
research dataset. Activity 03.01 remains verification-incomplete and Activity
03.02 remains a provisional draft; both must be accepted before freezing.

## Inputs and unit

The unit is one fixed, eligible modification of an existing individual tool,
identified by `serverId + tool name`. The input is the accepted
`r1-review-fixes-20261127` eligibility population (10,418 k>=5 targets) plus
the Activity 03.01 r8 evidence and mapping artifacts. The primary k=1--5
experiment retains one target and one assignment per tool. The remote k=1--10
cohort is a subset and inherits that assignment; it is never separately split.

WARDEN and classifier fields are descriptive stratification evidence only.
They are neither labels nor predictive features. Unknown repository/package
identities have no linking edge.

## Grouping and allocation

G1 joins tools by server and accepted duplicate-cluster connected components.
G2 additionally joins exact known GitHub/GitLab repository URLs or package
identities. G3 additionally joins unverified registry namespaces and is used
only as a sensitivity analysis. Components are transitive.

The candidate uses G2. Hard constraints are target uniqueness, component
integrity, inherited historical assignment, and primary/secondary consistency.
Soft objectives, in descending priority after the hard constraints, are target
ratio, source-type coverage, provisional evidence-group coverage, and
secondary-cohort coverage. The deterministic largest-component-first allocator
uses seed 42 and stable group IDs; it compares each prospective placement
against the global ratio deficit. It does not search seeds.

The proposed allocation is 70/15/15. The proposed future malicious allocation
(60/15/25) is planning-only because no malicious labels exist. A dominant group
is never split to improve ratios. Pilot selection, codebook refinement, and
assessment-prompt refinement may use training groups only. Any previously
inspected individual group must be treated as development-exposed or excluded
from independent evaluation after owner decision.

## Future construction and exceptional changes

Future constructed variants inherit their source target's frozen partition;
source and constructed provenance remain distinct. Identical templates cannot
cross protected partitions. Template-disjoint and attack-family-disjoint
evaluation are different future designs and require an approved policy.

If confirmed malicious data are insufficient, later work may use approved
additional attack data, weighting, or grouped development cross-validation;
test groups are never used for tuning. No repartitioning follows model results.
Exceptional revisions require owner approval, a new partition version, a
manifest, and an independent review.

## Required release gate

Before a candidate can become frozen: accept Activities 03.01 and 03.02,
approve the G2 and overlap-treatment decisions, complete independent review,
and rerun zero-tolerance leakage checks. The generated v0.1 candidate is
therefore explicitly not available as a final evaluation split.
