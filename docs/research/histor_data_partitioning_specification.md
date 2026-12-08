# Activity 03.03 — Provisional HISTOR Data Partitioning Specification

**Artifact state:** `PROVISIONAL_CANDIDATE_NOT_FROZEN` (v0.2, 2026-12-08).
**Version history:** v0.1 (`a55bc45`) → independent review REQUIRES_CORRECTIONS
→ v0.2 consolidated corrections (REV-0303-001 to REV-0303-010).

This specification defines how candidate partitions are generated for the fixed
Phase 02 target population. It does not create labels, approve a methodology or
freeze a research dataset. Activities 03.01 and 03.02 are not accepted.
Every policy introduced in v0.2 is a **proposal awaiting owner approval**.

## 1. Inputs and unit

The unit is one fixed, eligible modification of an existing individual tool,
identified by `serverId + tool name`. The input is the accepted
`r1-review-fixes-20261127` eligibility population (k≥5) plus the Activity 03.01
r8 evidence and mapping artifacts. The definition index is not configured
separately. It is resolved from the r8 manifest, which records its path and
SHA-256, and its hash is verified before use.

The configured count of 10,418 is a snapshot verification value: a mismatch
aborts the run, and the count is used in no calculation. Eligibility, evidence
and mapping must have identical identity sets and target change IDs.

The primary k=1–5 experiment keeps one target and one assignment per tool. The
remote k=1–10 secondary cohort is a subset. It inherits that same row and is
never separately split.

The single authoritative configuration is `configs/data/histor_partitioning.yaml`
(inputs, ratios, grouping, objectives, weights, tolerances, pins and selection
criteria). The pipeline takes no other parameters.

## 2. Protected grouping

All grouping is transitive (connected components). Unknown identities never link
targets.

| Policy | Edges | Role |
| --- | --- | --- |
| G1 | Same server; accepted duplicate cluster | Reference |
| G2 | G1 + exact known identity under the accepted 03.01 rule (owner/repository GitHub/GitLab URL, otherwise lowercased package name) | Accepted v0.1 definition; unchanged |
| **G2+** | G2 + an exact complete historical definition shared within model-visible windows | **Proposed candidate policy (REV-0303-009)** |
| G3 / G3+ | G2 / G2+ + unverified registry namespace | Sensitivity only |
| G2-normalized | G1 + repository and ecosystem-qualified package edges, with `.git`, scheme, `www.` and slash normalized | Sensitivity for REV-0303-010 only |

### G2+ historical-overlap edge

The windows considered are k = min(max eligible k, 10). These are the longest
windows any approved experiment can show a model, and they cover the k=1–10
audit.

Two targets are linked when they share an identical complete definition hash.
That hash covers name, description and schemas.

A shared definition is **generic**, and adds no edge, only when its description
is under 20 characters **and** it has no input properties. On the accepted data:

- 35 shared hashes span G2 groups, affecting 24 targets.
- All 35 are meaningful: whole tool histories republished on a second server.
- 9 of the 35 are the target definition of some target.
- G2+ merges 7 pairs of G2 groups, giving 1,740 → 1,733 groups.
- The largest merged component has 46 targets, and no new large component appears.

G2 itself is preserved and reported. Owner approval is required before G2+
replaces G2.

### Identity normalization (REV-0303-010)

The accepted G2 identity semantics are kept: a present repository suppresses the
package edge, and `.git` is not stripped. The G2-normalized sensitivity gives
**identical** components on the accepted data (1,740 groups), and no package
ecosystem collisions exist. The latent differences are documented and tested,
not adopted.

## 3. Prior-exposure policy (REV-0303-002)

The register `configs/data/histor_partitioning_exposure_register.csv` records
every individually inspected record found in Phase 02 reviews, golden and
regression samples, Activity 03.01 and the Activity 03.02 codebook. Each entry
records its exposure type, materiality, rationale, treatment and approval
status.

| Classification | Meaning | Treatment |
| --- | --- | --- |
| Aggregate analysis | Population statistics | None. Aggregate analysis does not establish semantic blindness. |
| Structural eligibility | Mechanical window, revision or overlap checks | None. Not material. |
| Individual security / methodology | Individual security inspection that shaped labeling rules | **Material.** The whole protected component is pinned to training. |

Two entries are material:

| Exposure | Server | Activity | G2+ component |
| --- | --- | --- | --- |
| EXP-0002 | `io.github.valetdotdev/valet` | 03.01 Task B | 51 targets |
| EXP-0003 | `re.rundata/temps-reel` | 03.01 Task E; codebook R-HID1 and case F1 | 28 targets |

A pinned component cannot appear in validation or test. Conflicting pins abort
the run. The alternative of excluding these components from independent
evaluation remains an owner decision.

## 4. Allocation (REV-0303-001)

**Hard constraints:**

- accepted targets and fixed target identities are preserved;
- whole protected components are assigned together;
- material-exposure pins are honoured;
- every leakage check is zero;
- one row per target is shared by primary, secondary and all k.

**Objectives.** Each objective is normalized by its own population. "Overall"
objectives use the candidate ratio. Evidence objectives use the 60/15/25
planning objective, which is not a class allocation.

| Objective | Ratio | Weight | Tolerance (pp) | Priority |
| --- | --- | ---: | ---: | --- |
| Protected groups | overall | 4 | ±5 | high |
| Introduced-WARDEN / introduced-or-modified / candidate-queue groups (overlapping family, weight split 3 ways) | evidence | 4 total | ±5 each | high |
| Secondary (inherited) groups | overall | 3 | ±5 | high |
| Primary targets | overall | 2 | ±2 | other |
| Suspicious targets (introduced-or-modified ∪ queue) | evidence | 1 | ±10 | other |
| Secondary targets | overall | 1 | ±5 | other |
| npm, PyPI, representatives, group-size bands, history-length bands | overall | 0.1–0.5 | none | other |

The loss is the weighted absolute share deviation, plus 100 × any deviation
beyond tolerance, plus 3 × any excess of a held-out partition's largest group
over 10% of that partition's planned size.

Rare strata are reported but not optimized: an objective whose population is
below 10 cannot meet a percentage. On the accepted data these are the single
introduced-block group, the single hidden-character group and the 3 complete
classifier pairs.

**Algorithm.** The algorithm is deterministic and seed-free.

1. Pinned groups are placed first.
2. The remaining groups are placed greedily, largest first.
3. Improvement then alternates between two steps:
   - single-group moves in group-ID order;
   - once no move improves, the single best swap between two groups of at least 21 targets.
4. It stops when neither step improves the loss.

No seed exists, so none is searched or recorded.

**Dominant component.** `postoaklabs/ainumbers-mcp-apps` (686 targets, 666
secondary) is pinned to training. The placement sensitivity shows that in
validation or test it would be about 44% of the partition and about 94% of that
partition's secondary cohort.

The canonical population keeps it. A group-weighted report and a secondary
sensitivity view that excludes it remain proposed analyses.

**Ratio selection.** All three ratios are generated under the same policy, pins
and validator. The predefined label-free adequacy criteria are:

- hard validation passes;
- each held-out partition has at least 150 groups;
- at least 10 (validation) and 15 (test) introduced-evidence groups;
- at least 30 secondary groups per held-out partition.

The rule is to take the preferred ratio (70/15/15) if it is adequate; otherwise
the adequate candidate with the fewest high-priority breaches, then the lowest
loss. Target-count deviation alone never decides.

## 5. Leakage validation (REV-0303-003)

`partition_validation.py` is independent of the producer.

- It inspects raw rows before any mapping.
- It re-derives every relationship from source attributes: server, cluster,
  exact and normalized cluster, the repository regex, and package (checked even
  when a repository exists).
- It runs its own breadth-first components.
- It computes every value from data.

**Statuses:**

- `PASS`/`FAIL` for checks that were computed;
- `NOT_YET_CHECKABLE`, with a null value, for future checks: pilot pool, attack
  templates, loader enforcement and model-feature exclusion;
- non-blocking diagnostic checks are marked `blocking: false`.

**Rules:**

- A missing target is counted, never raised as an exception.
- Missing hashes are counted separately and never paired.
- Any blocking failure marks the manifest `INVALID_HARD_VALIDATION_FAILURE` and
  stops the run.

## 6. G3 sensitivity method (REV-0303-010)

The G2+ candidate is not namespace-disjoint: 24 G3 components, with 1,179
targets, span partitions. A G3 analysis therefore must not reuse it unchanged.
Two pre-registered options are produced before any model evaluation:

1. **Separate G3+ candidate** (`g3_sensitivity_assignments.parquet`), allocated
   by the same algorithm and pins (1,051/225/225 groups). It is a separate
   experiment, and is not a fixed-target paired comparison against G2+.
2. **Namespace-consistent subset** of the G2+ candidate (9,239 targets). It
   excludes targets whose G3 component spans partitions, and supports a
   paired-subset comparison.

Neither may be revised after model results. Material-exposure pins also apply
to the G3+ candidate.

## 7. Future constructed samples (REV-0303-007)

- Original and constructed counterparts stay together, and constructed samples
  inherit the source history's frozen partition.
- Natural and constructed provenance remain distinct fields; constructed
  updates are never reported as naturally observed.
- Exact attack templates cannot cross protected partitions. Closely related
  templates need a predefined similarity and grouping policy before
  construction.
- Template-disjoint and attack-family-disjoint evaluations are different
  designs.
- A source-train/template-test conflict is **prohibited** unless a separately
  approved design handles it. Frozen HISTOR targets are never moved to resolve
  template conflicts.

## 8. Model-feature exclusions (REV-0303-007)

Model inputs are limited to the permitted definition representation for the
chosen k. For k=1 that is the target version only. Models must never receive:

- WARDEN findings or verdicts;
- HISTOR classifier judgments;
- GPT or Claude assessments;
- human labels or rationales as inputs;
- review priority or annotation routing;
- sampling strata;
- weak-label or reference-label provenance;
- partition-generation metadata, including group IDs and exposure IDs;
- any post-target information.

Labels are supervised targets only. The annotation-context policy (03.02 §7) is
separate from this model-input policy.

## 9. Insufficient malicious data (REV-0303-007)

**Prohibited:**

- treating WARDEN findings as ground truth;
- presenting constructed attacks as natural;
- claiming natural malicious recall without verified natural positives;
- breaking protected groups;
- using test groups for model selection;
- repartitioning after observing test results.

**Permitted with approval:**

- additional validated attack examples;
- grouped development cross-validation;
- separate constructed benchmarks;
- explicit uncertainty reporting.

Exceptional revisions need owner approval, a new partition version, a manifest
and an independent review.

## 10. Research decision register

Types: **I** = inherited (accepted); **N** = new, proposed; **P** =
pilot-dependent; **E** = future empirical. No N, P or E decision is approved.

| # | Decision | Type | Alternatives | Recommended | Justification / trade-off | Evidence | Approval |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Unit, identity, fixed targets, k ranges, duplicate clusters | I | — | — | ADRs 002–005 | Phase 02 | Accepted |
| 2 | Protected grouping | N | G1; G2; G2+; G3 | G2+ | G2 plus 7 merges; prevents shared-history leakage at negligible diversity cost | `grouping_comparison.csv`, `historical_overlap_audit.csv` | Pending |
| 3 | Generic-definition rule for G2+ | N | none; any hash; description/schema rule | description <20 chars and no input properties | Avoids merging unrelated generic tools; 0 hashes generic on the data | audit CSV | Pending |
| 4 | Overall ratio | N | 60/20/20; 70/15/15; 80/10/10 | 70/15/15 | All adequate. 70/15/15 balances training size against 47 secondary groups per held-out partition (80/10/10: 31) | `ratio_comparison.csv` | Pending |
| 5 | Group allocation objective (70/15/15) | N | target-only; joint target+group | joint | Original allocation: 31 held-out groups per partition | §4 | Pending |
| 6 | Evidence-group objective 60/15/25 | N | proportional; 60/15/25 | 60/15/25 | Planning objective only; not a class allocation | `objective_deviations.csv` | Pending |
| 7 | Tolerances and weights | N | — | §4 table | Engineering choices declared before generation; not statistical thresholds | config | Pending |
| 8 | Material exposure | N | pin to train; exclude from evaluation; ignore | pin to train | Keeps held-out evaluation independent of methodology development | register | Pending |
| 9 | Structural exposure | N | material; non-material | non-material | No security judgement derived | register | Pending |
| 10 | Dominant component | N | train; validation; test; exclude | train + group-weighted reporting + sensitivity | ~44% of a held-out partition otherwise | `dominant_placement_sensitivity.csv` | Pending |
| 11 | Identity normalization | N | accepted; normalized | accepted | Identical components; no silent semantics change | `grouping_comparison.csv` | Pending |
| 12 | G3 sensitivity method | N | separate candidate; consistent subset; both | both, pre-registered | Independence preserved; neither reused unchanged | `g3_sensitivity.csv` | Pending |
| 13 | Duplicate representatives | I+N | representatives only; all members inherit | all members inherit group partition | Duplicates never cross partitions | validator | Pending |
| 14 | Constructed-sample inheritance and template rules | N/E | §7 | §7 | Template grouping is later-phase work | — | Pending |
| 15 | Model-feature exclusions | N | §8 | §8 | Prevents label and evidence leakage | — | Pending |
| 16 | Insufficient-malicious fallback | N/E | §9 | §9 | Depends on labeled counts | — | Pending |
| 17 | Pilot drawn from training groups only | N/P | train only; any | train only | Exposure control | — | Pending |
| 18 | Freeze and exceptional repartitioning | N | §9 | new version + review | Prevents post-hoc tuning | — | Pending |

## 11. Required release gate

A candidate can be frozen only after all of the following:

- Activities 03.01 and 03.02 are accepted;
- the decisions above are approved;
- a fresh independent re-review is complete;
- zero-tolerance hard checks pass on the final artifacts.

The v0.2 candidate is not available as a final evaluation split.
