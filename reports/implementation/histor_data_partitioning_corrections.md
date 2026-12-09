# Activity 03.03 — Consolidated Corrections (v0.2 candidate)

**Phase / activity:** Phase 03 — HISTOR Data Labeling / Activity 03.03 — Data
Partitioning and Leakage Prevention.

**Scope:** all ten findings (REV-0303-001 to REV-0303-010) of the
[independent review](../reviews/histor_data_partitioning_independent_review.md)
of `a55bc45`.

**Base revision:** `b77552f`, with the changes listed in §19, since committed as `3302900` (REV-0303-011). The candidate manifest records `b77552f` plus a dirty tree; its code, configuration and exposure-register SHA-256 values equal the files at `3302900` (verified 2026-12-09).

**Status:**

- Implementation-side corrections are complete.
- The candidate artifact state is `PROVISIONAL_CANDIDATE_NOT_FROZEN`.
- The tracker status is `IN_PROGRESS`.
- Nothing here is approved, accepted or frozen.
- A fresh independent re-review and owner decisions are required.

> **Role note.** The project assigns the implementer role to AGENTS.md and the
> reviewer role to CLAUDE.md. The owner explicitly authorized this session to
> implement the corrections, so it is the implementer for this diff. CLAUDE.md
> therefore requires a **fresh, independent** reviewer session. This report and
> the implementation-side verification in §13 do not substitute for it.

## 1. Executive result

The corrected 70/15/15 candidate keeps the near-exact target split. It
redistributes protected groups, suspicious-evidence groups and secondary groups
almost exactly to the declared objectives:

| | Original (v0.1) | Corrected (v0.2) |
| --- | --- | --- |
| Targets train/val/test | 7,293 / 1,562 / 1,563 | 7,292 / 1,563 / 1,563 |
| Protected groups | 1,678 / 31 / 31 (G2) | **1,213 / 260 / 260** (G2+; 1,220/260/260 counted in G2) |
| Introduced-WARDEN groups | 93 / 7 / 10 | **66 / 17 / 27** |
| Introduced-or-modified groups | 180 / 13 / 12 | **123 / 31 / 51** |
| Candidate-queue groups | 93 / 8 / 10 | **67 / 17 / 27** |
| Secondary inherited groups | 281 / 17 / 14 | **217 / 47 / 47** |
| Materially exposed groups in held-out | 2 (valet in test, rundata in validation) | **0** (both pinned to train) |
| Shared historical definitions across partitions (k ≤ 10) | 11 hashes | **0** |
| Hard leakage checks | Partly hardcoded | All computed, all PASS |

Every high-priority objective is within its pre-declared tolerance, with 0
breaches. Two same-code runs are byte-identical in all 15 artifacts. Lint,
format, the 53 Activity 03.03 tests and the full suite pass (§12).

## 2. Original audit scope

Findings addressed:

- **Blocking:** REV-0303-001 (allocation), REV-0303-002 (exposure),
  REV-0303-003 (validator), REV-0303-004 (tests) and REV-0303-005
  (configuration and manifest).
- **Non-blocking:** REV-0303-006 to REV-0303-010.

The original audit report and the v0.1 artifacts
`provisional-20261208-a`/`-b` were not modified.

## 3. Allocation redesign (REV-0303-001)

The v0.1 allocator was dominated by largest-first target counting, so smaller
groups only ever reduced deviation in training. The evidence term was also
divided by 10,418. It has been replaced by a deterministic, seed-free,
multi-objective whole-group optimizer in
[partitioning.py](../../src/mcp_history_security/data/histor/partitioning.py)
(`allocate`, `_State`):

1. Pinned groups are placed first: material exposure, then the dominant
   identity.
2. The remaining groups are placed greedily, largest first, choosing the
   partition with the lowest loss.
3. Improvement alternates two steps until neither lowers the loss:
   - single-group moves in group-ID order;
   - once moves converge, the single best swap between two groups of at least
     21 targets.

The loss normalizes each objective by **its own population**. The three
overlapping suspicious-group populations share one weight of 4, split three
ways, so overlap is not triple-counted. Tolerance breaches carry a ×100 penalty.

**Disclosure.** The swap phase and the concentration denominator changed during
development. Neither change touched an objective, tolerance or weight.

- **Swap phase.** The first trial run used moves only. It met every tolerance,
  but left the validation's largest group at 15% of the partition.
- **Concentration denominator.** A unit test then exposed that measuring the
  largest group against the *current* partition size stopped empty partitions
  from ever being seeded (all-train on singleton fixtures). It now measures
  against the *planned* size (ratio × population).

Both changes are algorithm corrections. Same-code determinism was established
after the final code (§13), and artifacts from superseded code were moved out of
the repository.

## 4. Declared objectives and tolerances

The objectives, tolerances and weights were declared in
[histor_partitioning.yaml](../../configs/data/histor_partitioning.yaml) before
generation and were never widened. They appear in full in the
[specification §4](../../docs/research/histor_data_partitioning_specification.md).
They are engineering proposals, not statistical thresholds.

**Feasibility:**

- All 8 objectives with tolerances (24 partition rows) are within tolerance for the selected
  candidate (`objective_deviations.csv`).
- Three rare populations are not configured allocation objectives and are
  reported as describe-only strata. The `minimum_objective_population`
  mechanism was not triggered, because every configured objective has a
  population of at least 109:
  - introduced block (1 group);
  - hidden-character change (1 group);
  - complete classifier pairs (3).

Selected 70/15/15 deviations (share minus target):

| Objective | Train | Val | Test | Tolerance |
| --- | ---: | ---: | ---: | ---: |
| Protected groups (1,733) | −0.006 pp | +0.003 pp | +0.003 pp | ±5 |
| Introduced-WARDEN groups (110) | 0.0 | +0.45 pp | −0.45 pp | ±5 |
| Introduced-or-modified groups (205) | 0.0 | +0.12 pp | −0.12 pp | ±5 |
| Queue groups (111) | +0.36 pp | +0.32 pp | −0.68 pp | ±5 |
| Secondary groups (311) | −0.23 pp | +0.11 pp | +0.11 pp | ±5 |
| Primary targets | −0.006 pp | +0.003 pp | +0.003 pp | ±2 |
| Suspicious targets (480) | 0.0 | 0.0 | 0.0 | ±10 |
| Secondary targets (1,643) | +3.89 pp | −2.77 pp | −1.12 pp | ±5 |

**Unmet soft objectives (no tolerance; reported):**

- **Size bands.** Held-out group counts are reached partly through singletons:
  48% of singleton groups are in training, against 90% of 2–5-target groups.
- **History k10–19 targets.** 74.9 / 11.9 / 13.2%.
- **History k20+ targets.** 64.2 / 14.7 / 21.1%.

## 5. Ratio and grouping comparisons

All three ratios were generated under the same G2+ grouping, pins, objectives
and validator (`ratio_comparison.csv`). All three are adequate under the
predefined criteria and have 0 high-priority breaches.

| Metric (train / val / test) | 60/20/20 | **70/15/15 (selected)** | 80/10/10 |
| --- | --- | --- | --- |
| Targets | 6,251 / 2,084 / 2,083 | 7,292 / 1,563 / 1,563 | 8,335 / 1,041 / 1,042 |
| Groups | 1,040 / 347 / 346 | 1,213 / 260 / 260 | 1,387 / 173 / 173 |
| Representatives | 6,017 / 1,925 / 1,864 | 6,815 / 1,526 / 1,465 | 7,837 / 948 / 1,021 |
| Introduced-WARDEN targets / groups | 171/25/62 · 66/16/28 | 161/31/66 · 66/17/27 | 123/36/99 · 66/16/28 |
| Introduced-or-modified targets / groups | 277/74/120 · 123/31/51 | 279/72/120 · 123/31/51 | 278/63/130 · 123/31/51 |
| Queue targets / groups | 180/25/62 · 67/16/28 | 170/31/66 · 67/17/27 | 132/36/99 · 67/16/28 |
| Secondary targets / groups | 1,045/310/288 · 187/62/62 | 1,214/201/228 · 217/47/47 | 1,391/96/156 · 249/31/31 |
| Remote / npm / PyPI (val) | 1,790 / 269 / 25 | 1,326 / 218 / 19 | 891 / 137 / 13 |
| Size bands 1 / 2–5 / 6–20 / 21+ (test) | 203 / 61 / 67 / 15 | 168 / 29 / 51 / 12 | 86 / 50 / 30 / 7 |
| Largest-group share train/val/test | 0.110 / 0.093 / 0.075 | 0.094 / 0.081 / 0.071 | 0.082 / 0.084 / 0.093 |
| Loss | 0.299 | 0.289 | 0.260 |

**Why 70/15/15.** Per the predefined rule, the preferred ratio is adequate, so it
is selected. Scientifically:

- 80/10/10 thins each held-out secondary cohort to 31 groups and about 100–150
  targets.
- 60/20/20 cuts training to 6,251 targets without adding introduced-evidence
  groups to training (66 in all three).
- 70/15/15 keeps 260 held-out groups and 47 secondary groups per held-out
  partition.

Losses are not comparable across ratios and were not used to decide.

**Grouping** (`grouping_comparison.csv`; secondary groups shown as inherited /
recomputed):

| Policy | Groups | Singletons | Largest | Secondary groups |
| --- | ---: | ---: | ---: | --- |
| G1 | 1,805 | 669 | 686 | 314 / 316 |
| G2 | 1,740 | 634 | 686 | 312 / 313 |
| **G2+** | **1,733** | 631 | 686 | 311 / 313 |
| G3 | 1,503 | 528 | 686 | 305 / 306 |
| G3+ | 1,501 | 528 | 686 | 305 / 306 |
| G2-normalized | 1,740 | 634 | 686 | 312 / 313 |

## 6. Prior-exposure register (REV-0303-002)

[histor_partitioning_exposure_register.csv](../../configs/data/histor_partitioning_exposure_register.csv)
has 61 entries and SHA-256
`896814a3c1f63295e278639d35b93eeeae9cf7bf7a3e5282fd72bf796816872f`. The entries are:

| Entries | Type | Materiality | Notes |
| --- | --- | --- | --- |
| 1 | Aggregate analysis | Non-material | — |
| 2 | Individual security / methodology | **Material** | See below |
| 58 | Structural eligibility | Non-material | 24 resolve into the k≥5 population; the others are outside it |

The structural entries cover:

- Phase 02 final-review samples and eligibility-review samples;
- golden and regression samples;
- the cluster-size check;
- spec-compliance examples;
- the four `contact` servers the v0.1 review inspected.

The two material entries:

| Exposure | Server | Inspection | G2+ component | v0.1 partition | v0.2 partition |
| --- | --- | --- | --- | --- | --- |
| EXP-0002 | `io.github.valetdotdev/valet` | 03.01 Task B: rule codes, fields, change events, priority; also a Phase 02 sample | 51 targets (all 8 introduced-block) | test | **train** |
| EXP-0003 | `re.rundata/temps-reel` | 03.01 Task E: code points and typography; shaped codebook R-HID1 and case F1 | 28 targets (all 28 hidden-character) | validation | **train** |

Component sizes were verified as 51 and 28.

The structural examples remain unrestricted: of the 24 in the population, 19 are in training, 4 in validation and 1 in test.
The resolved register (`exposure_register_resolved.csv`) records each entry's
component, its required treatment and its actual partition. The manifest
records the register hash and the material treatment.

All entries are `PROPOSED_PENDING_OWNER`. Aggregate analysis does not establish
semantic blindness. As a consequence of pinning, the introduced-block and
hidden-character evidence types no longer occur in held-out data (§16).

## 7. Corrected candidate statistics (REV-0303-006)

Per-partition outputs:

- **`partition_statistics.csv`** (per partition):
  - targets, groups and their shares;
  - secondary targets and inherited groups;
  - representatives and servers;
  - repository, package and unknown identities;
  - remote, npm and PyPI counts;
  - history-k and definition-length median and p90;
  - observation first, median and last;
  - largest, top-3 and top-10 group shares;
  - size bands;
  - every evidence stratum at target and group level.
- **`evidence_distribution.csv`**: 16 overlapping strata × partition. Each row
  gives target and group counts and shares, the largest contributing group and
  the stratum's top group with its partition.
- **`distribution_breakdown.csv`**: source type, history band, observation
  month, definition-length band, modification type, group-size band and identity
  status.

**Definition lengths and modification types** are computed from authoritative
definitions resolved through the checksum-verified `DefinitionStore`. All
10,418 resolved.

- Median after-definition length is 2,881 / 3,267 / 2,801 characters.
- Modification type is the set of changed top-level fields.

Selected highlights. Strata overlap, so these must not be summed.

| Stratum | Train / Val / Test targets | Groups | Top group (share, partition) |
| --- | --- | --- | --- |
| Removed findings (404) | 340 / 18 / 46 | 54 / 6 / 17 | 56.4%, **train** (v0.1: 60.4% of targets in test) |
| Persistent (2,782) | 1,818 / 414 / 550 | 574 / 120 / 129 | 4.0%, test |
| Modified-only (213) | 118 / 41 / 54 | 67 / 19 / 32 | 6.6%, validation |
| After-state block (76) | 52 / 21 / 3 | 29 / 5 / 3 | 19.7%, train |

**Removed-finding concentration.** The 56%-of-stratum removed-finding group now
lies in training, and test holds 11.4% of removed-finding targets across 17
groups (v0.1: 60.4% across 8 groups).

**After-state block in test fell from 18 targets in 2 groups to 3 targets in 3
groups.** After-state block is a describe-only stratum (persistent evidence) and
was not an allocation objective. Whether to add it is an owner question (§17).

Unique servers are 1,356 / 285 / 278. Unknown-identity targets are
2,615 / 551 / 571 (corrected under REV-0303-011; recomputed from
`partition_assignments.parquet`).

## 8. Original versus corrected comparison

Percentages are within each metric's total.

| Metric | Original train | Original val | Original test | Corrected train | Corrected val | Corrected test |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Primary targets | 7,293 (70.0%) | 1,562 (15.0%) | 1,563 (15.0%) | 7,292 (70.0%) | 1,563 (15.0%) | 1,563 (15.0%) |
| Protected groups (orig G2 / corrected G2+) | 1,678 (96.4%) | 31 (1.8%) | 31 (1.8%) | 1,213 (70.0%) | 260 (15.0%) | 260 (15.0%) |
| Duplicate representatives | 7,083 (72.2%) | 1,401 (14.3%) | 1,322 (13.5%) | 6,815 (69.5%) | 1,526 (15.6%) | 1,465 (14.9%) |
| Introduced WARDEN targets | 203 (78.7%) | 20 (7.8%) | 35 (13.6%) | 161 (62.4%) | 31 (12.0%) | 66 (25.6%) |
| Introduced WARDEN groups | 93 (84.5%) | 7 (6.4%) | 10 (9.1%) | 66 (60.0%) | 17 (15.5%) | 27 (24.5%) |
| Introduced-or-modified targets | 364 (77.3%) | 55 (11.7%) | 52 (11.0%) | 279 (59.2%) | 72 (15.3%) | 120 (25.5%) |
| Introduced-or-modified groups | 180 (87.8%) | 13 (6.3%) | 12 (5.9%) | 123 (60.0%) | 31 (15.1%) | 51 (24.9%) |
| Candidate queue targets | 203 (76.0%) | 29 (10.9%) | 35 (13.1%) | 170 (63.7%) | 31 (11.6%) | 66 (24.7%) |
| Candidate queue groups | 93 (83.8%) | 8 (7.2%) | 10 (9.0%) | 67 (60.4%) | 17 (15.3%) | 27 (24.3%) |
| After-state block groups | 32 (86.5%) | 3 (8.1%) | 2 (5.4%) | 29 (78.4%) | 5 (13.5%) | 3 (8.1%) |
| Secondary targets | 1,343 (81.7%) | 192 (11.7%) | 108 (6.6%) | 1,214 (73.9%) | 201 (12.2%) | 228 (13.9%) |
| Secondary inherited groups | 281 (90.1%) | 17 (5.4%) | 14 (4.5%) | 217 (69.8%) | 47 (15.1%) | 47 (15.1%) |
| No-finding targets | 5,031 (70.0%) | 1,168 (16.3%) | 984 (13.7%) | 5,117 (71.2%) | 1,114 (15.5%) | 952 (13.3%) |
| Materially exposed groups | 0 | 1 | 1 | 2 | 0 | 0 |

**Deviations from the declared objectives** are in §4.

Held-out group diversity improves materially: from 31 to 260 groups per held-out
partition (×8.4). Introduced-evidence groups in test rise from 10 to 27, and
secondary groups in test from 14 to 47. These values come from the
implementation-side independent utility (§13), which matches the pipeline's
CSVs.

## 9. Dominant repository handling

`postoaklabs/ainumbers-mcp-apps` remains one indivisible component of 686
targets, 666 of them secondary. It is pinned to training, where it is 9.4% of
training targets and 54.9% of training secondary targets.

Placement sensitivity (`dominant_placement_sensitivity.csv`, same algorithm):

| Placement | Share of that partition | Share of that partition's secondary | Loss |
| --- | ---: | ---: | ---: |
| train | 9.4% | 54.9% | 0.29 |
| validation | 43.9% | 94.1% | 43.5 |
| test | 43.9% | 94.2% | 43.3 |

The component stays in the canonical population. Two analyses remain proposed:
group-weighted secondary reporting, and a sensitivity view that excludes this
component. Neither has been run, because no models exist.

## 10. Historical overlap treatment (REV-0303-009)

Historical windows were audited with k = min(max k, 10)
(`historical_overlap_audit.csv`):

- **35** exact complete definition hashes span G2 groups.
- They affect 24 targets and 14 G2 groups.
- They involve the tools `calculate_tax`, `compute_return`, `getmattered_*`,
  `list_categories`, `run_plugin`, `contact`, `reservation_book` and
  `area_rents`.
- Definitions range from 257 to 340,795 characters, and descriptions from 158
  to 2,682 characters.
- **0** are generic under the declared rule, so all are meaningful.
- 9 of the hashes are the target definition of a participating target.

This is more than the 2 shared hashes the review found at k=5. The original
candidate had **11** such hashes crossing partitions (4 validation and 3 test
targets involved).

The **G2+** extended policy adds these edges:

- G2 groups 1,740 → 1,733, from 7 merges (sizes 27, 46, 4, 35, 6, 3, 4);
- no new large component; G2 groups touching the secondary cohort 312 → 311;
- feasibility unchanged, with all objectives within tolerance;
- the review's `contact` case (G2 524 + 1272) is now one 35-target component.

Cross-partition historical overlap on the corrected candidate is 0. The
validator recomputes this as a blocking check under G2+, and the independent
utility recomputes it again. G2 is preserved and reported. Approval of G2+ is an
owner decision.

## 11. Leakage validation (REV-0303-003)

[partition_validation.py](../../src/mcp_history_security/data/histor/partition_validation.py)
is a separate module that imports nothing from the producer.

**v0.1 defects, all corrected:**

- the three hardcoded zeros are now computed;
- a missing target is now counted, where v0.1 raised `KeyError`;
- invalid and missing partition values are checked;
- relationships are re-derived from source columns with an independent BFS;
- null hashes are never paired, so no `"None:None"` key can arise.

**Results on the selected candidate (`leakage_audit.json`).** Every check below
is `PASS` with value 0:

- **Assignment integrity:**
  - missing or unexpected targets;
  - duplicate rows;
  - multiple assignments;
  - missing, invalid or malformed partitions.
- **Overlap:** individual tool, server, cluster, exact and normalized cluster,
  repository, package, protected component, transitive component, before/after
  pair, target definition, historical definition, and missing required hashes.
- **Consistency:**
  - fixed target, history length, primary/secondary;
  - representative flag;
  - cluster-representative count;
  - material exposure.

Pilot pool, attack templates, loader enforcement and model features are
`NOT_YET_CHECKABLE`, with null values. All three ratio candidates and the G3+
sensitivity candidate also pass. Any blocking failure would mark the manifest
`INVALID_HARD_VALIDATION_FAILURE` and stop the run.

## 12. Regression tests (REV-0303-004)

There are 53 Activity 03.03 tests in two files. Every validator test uses the
production validator.

**[test_histor_partition_validation.py](../../tests/unit/test_histor_partition_validation.py)**
(17 test cases). Each injects a defect and expects a failure:

- moving a member of a linked group: server, cluster, repository, package;
- a package overlap alongside a repository;
- split exact and normalized clusters;
- a missing target, counted without crashing;
- unexpected, duplicate and conflicting rows;
- invalid, missing and malformed partitions;
- missing hashes (no artificial links);
- identical pair and target definition;
- blocking and non-blocking historical overlap;
- an exposed component, including a cluster-linked member;
- secondary, fixed-target, representative and history-length conflicts;
- a cluster without a representative;
- `NOT_YET_CHECKABLE` checks have null values.

**[test_histor_data_partitioning.py](../../tests/unit/test_histor_data_partitioning.py)**
(36 test cases):

- **Grouping:**
  - same server and transitive grouping, repository and package;
  - unknown identities and repository normalization (`.git`, case, non-root);
  - ecosystem collision and repository-plus-package, under both accepted and
    normalized semantics;
  - namespace and history edges by policy;
  - G2+ meaningful versus generic definitions, and unresolvable definitions;
  - definition profiles.
- **Allocation:**
  - many small groups, one large indivisible group;
  - conflicting objectives are reported;
  - empty and single-group strata are rare;
  - rare-evidence and secondary coverage;
  - overlapping evidence weights;
  - exposure pinning of whole components;
  - conflicting and unmatched pins abort;
  - repeated and shuffled-input determinism.
- **Scientific consistency:** one row per target, with secondary,
  representative and fixed-target inheritance, validated.
- **Configuration and register:**
  - the repository config is valid;
  - 6 invalid-config cases, unknown objectives and missing keys are rejected;
  - 4 invalid-register cases are rejected.
- **End-to-end synthetic run** (real `run_partitioning` with a real definition
  index):
  - manifest outputs, inputs, configuration and external checksum recompute;
  - pins, the k filter and G2+ edges hold;
  - two same-code runs are byte-identical;
  - existing output is never overwritten;
  - an index hash mismatch is rejected.

## 13. Determinism and implementation-side verification

**Same-code determinism.** The final code was run twice in succession into
`provisional-v0.2-20261208-a` and `-b`, with the same tree, configuration and
inputs. There is no seed.

- All **15 of 15** files are byte-identical, including the manifest.
- `partition_assignments.parquet` SHA-256:
  `16772f55fcf11ec2a11b94b4ea265fbf541d755a1aaa46a3648cf29624d547f9`.
- `manifest.json` SHA-256:
  `d85f0843c05cbffbdc4459eabdc8e963177704f46fd8c973f68de07a4f3064b2`.
- The only volatile field is `working_tree_status`, if the tree changes between
  runs.
- An extra check against the immediately preceding code revision: that revision
  differed only in how the definition index path is resolved. Its outputs match
  these in all 13 data artifacts; only the manifest differs.

**Independent utility.**
[histor_data_partitioning_independent_validation.py](../../notebooks/histor/histor_data_partitioning_independent_validation.py)
imports nothing from `mcp_history_security`. It re-reads the source parquet,
builds its own BFS components and recomputes strata and hashes for all 10,418
targets. Its results on the corrected candidate:

- identity sets are equal;
- 1,740 G2 and 1,733 G2+ independent components;
- declared groups exactly equal the independent G2+ components;
- 0 missing, unexpected, duplicate or invalid assignments;
- 0 spans of G2, G2+, package (any), exact or normalized cluster, before/after
  pair or historical hash;
- 0 of 79 material-component targets outside training;
- manifest outputs, inputs and external checksum all match.

**Secondary group counts** (inherited / subset-recomputed), re-verified for
REV-0303-008: G1 314/316, G2 312/313, G3 305/306.

The same utility, applied to v0.1, found 79 material targets held out, 2 G2+
components spanning partitions and 11 spanning historical hashes.

This is implementation-side evidence, not the fresh independent review.

## 14. Manifest verification (REV-0303-005)

**Configuration and inputs:**

- The pipeline reads only `configs/data/histor_partitioning.yaml`. It is
  validated on load, and a non-null seed, invalid ratios, unknown
  objectives/policies, invalid pins and missing keys are all rejected.
- Duplicated constants were removed, and `10418` is now a configured snapshot
  verification value.
- The definition index is resolved from the r8 manifest and its hash verified.
  The config therefore carries no second copy of that path. This also avoids a
  legacy-named literal, which the naming-governance test flagged when it was
  first configured.

**The manifest records:**

- version, status and freeze state;
- selected ratio and rule;
- git revision and working-tree status;
- code SHA-256 for three files;
- full configuration content and its hash;
- 8 input SHA-256 values, plus the index-verified toolsets hash;
- eligibility and 03.01 versions;
- grouping policy and edge count;
- algorithm text, null seed and seed statement;
- objectives and settings;
- primary, secondary, representative and group counts, by partition;
- register hash, material treatment and pins;
- validation summary;
- 13 output SHA-256 values;
- volatile fields and limitations.

The manifest does not hash itself. `manifest.json.sha256` is the external
checksum. Hash integrity is tested (§12) and recomputed independently (§13).

## 15. Finding closure matrix

"Implementation-side" status only. Independent closure belongs to the
re-reviewer.

| Finding | Original problem | Correction | Files | Validation evidence | Acceptance criterion | Impl.-side status | Owner decision | Independent verification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REV-0303-001 | 31 held-out groups per partition; evidence 93/7/10 | Multi-objective optimizer; declared tolerances; 3-ratio comparison | `partitioning.py`, config | §§3–5, §8; 0 breaches | Group and evidence deviations reported within tolerance; single deterministic run; hard checks zero | Addressed | Objectives, tolerances, ratio (#4–7) | Re-review allocation and objectives |
| REV-0303-002 | Exposed groups held out; no register | 61-entry register; material components pinned to train | register CSV, `partitioning.py`, validator | §6; validator + independent: 0 violations | Register committed; manifest field; test | Addressed (register not yet committed) | Policy (#8–9) | Re-review register completeness |
| REV-0303-003 | Hardcoded zeros, crash, no partition check, self-referential checks | Separate independent validator | `partition_validation.py` | §11; 17 negative test cases | Negative tests fail as expected | Addressed | — | Re-run negative tests |
| REV-0303-004 | 4 tests | 53 tests | two test files | §12 | Tests exist and pass | Addressed | — | Assess adequacy |
| REV-0303-005 | Config unused; seed misleading; hashes missing | Authoritative config; seed-free; full manifest + external checksum | config, `partitioning.py`, pipeline | §14; e2e hash tests; independent recompute | Manifest validates against recomputed hashes | Addressed | — | Recompute hashes |
| REV-0303-006 | Incomplete reporting | 3 new reporting CSVs + per-partition strata | `partitioning.py` | §7 | Tables regenerable from artifacts | Addressed | After-state block objective? | Spot-check |
| REV-0303-007 | Policy gaps; one-line register | Spec §§7–10; 18-row I/N/P/E register | spec | spec | Text review | Addressed | All N/P/E items | Text review |
| REV-0303-008 | Doc errors; invalid statuses | Errata; tracker `IN_PROGRESS` for 03.02 and 03.03 | v0.1 report, tracker | §13 counts re-verified | Report and tracker match evidence | Addressed | — | Text review |
| REV-0303-009 | Shared historical versions | Audited k≤10; G2+ proposed and used | `partitioning.py`, config, spec | §10; 0 cross-partition hashes | Disclosed; owner decides | Addressed (proposal) | G2+ adoption (#2–3) | Re-review audit |
| REV-0303-010 | Normalization gaps; G3 reuse | Accepted rule restored as regex; normalized sensitivity (identical); G3 method | `partitioning.py`, spec | §5, §16; tests | Documented, tested, G3 method stated | Addressed | G3 method (#11–12) | Re-review |

## 16. Remaining limitations

- **No labels exist.** All evidence strata are candidate-discovery evidence;
  60/15/25 is a planning objective, and actual malicious counts are unknown.
- **Introduced-block and hidden-character evidence** each come from one
  materially exposed server. After pinning, neither type occurs in held-out data,
  so held-out evaluation cannot measure them. That is the price of independence;
  the owner may prefer exclusion instead.
- **Size balance.** Held-out group diversity relies partly on singletons, and
  2–5-target groups are concentrated in training (§4).
- **After-state block** test coverage fell from 18 targets in 2 groups to 3
  targets in 3 groups; it was not optimized (§7).
- **G3 sensitivity.** The G2+ candidate is not namespace-disjoint (24 G3
  components, 1,179 targets). A G3 analysis uses either the separate G3+
  candidate or the 9,239-target consistent subset.
- **Identities** are declared metadata, not verified ownership.
- **Future enforcement.** Loader, attack-template, pilot and model-feature
  enforcement remain `NOT_YET_CHECKABLE`.
- **Swap search** is a local search over groups of at least 21 targets and does
  not guarantee a global optimum.
- **Predecessors.** Activities 03.01 and 03.02 remain unaccepted.

## 17. Researcher decisions requiring approval

The register in [specification §10](../../docs/research/histor_data_partitioning_specification.md)
lists items #2–18. The key ones:

- G2+ adoption and its generic rule;
- 70/15/15;
- the joint group objective and 60/15/25 evidence objective;
- tolerances and weights;
- the material-exposure treatment (pin, or exclude);
- structural non-materiality;
- dominant-component placement and its sensitivity;
- identity semantics;
- the G3 method;
- constructed-sample rules, feature exclusions and the fallback;
- training-only pilot;
- freeze rules.

**New open question:** should after-state block become an allocation objective?
It would require a new declared candidate version.

## 18. Independent re-review handoff

**Verify:**

1. Regenerate both runs, then compare hashes.
2. Recompute the components independently.
3. Recompute every leakage check.
4. Run the negative tests.
5. Check the register's completeness.
6. Review the objective declarations, and the honesty of the §3 disclosure.
7. Check the G2+ audit.
8. Check the tracker and errata.

**Reproduce from the repository root:**

```text
uv sync --group dev
uv run python pipelines/histor_data_partitioning.py --output-dir <new dir>
uv run --no-sync python -I notebooks/histor/histor_data_partitioning_independent_validation.py \
  --candidate <new dir> --original data/interim/histor/partitioning/provisional-20261208-a
uv run pytest -q
uv run ruff check . && uv run ruff format --check .
```

## 19. Exact change set (on `b77552f`; committed as `3302900`)

| File | Change |
| --- | --- |
| `src/mcp_history_security/data/histor/partitioning.py` | Rewritten |
| `src/mcp_history_security/data/histor/partition_validation.py` | New |
| `pipelines/histor_data_partitioning.py` | Config-only CLI |
| `configs/data/histor_partitioning.yaml` | Authoritative v0.2 configuration |
| `configs/data/histor_partitioning_exposure_register.csv` | New |
| `tests/unit/test_histor_data_partitioning.py` | Rewritten (36 test cases) |
| `tests/unit/test_histor_partition_validation.py` | New (17 test cases) |
| `notebooks/histor/histor_data_partitioning_independent_validation.py` | New |
| `docs/research/histor_data_partitioning_specification.md` | v0.2 |
| `docs/research/research_progress.md` | 03.02 and 03.03 rows |
| `reports/implementation/histor_data_partitioning_implementation.md` | Errata appended |
| `reports/implementation/histor_data_partitioning_corrections.md` | This report |

The independent review file
`reports/reviews/histor_data_partitioning_independent_review.md` was already
committed at `b77552f`.

Generated artifacts under `data/interim/` are git-ignored and stay local:

- `provisional-v0.2-20261208-a` and `-b`;
- the v0.1 runs `provisional-20261208-a` and `-b`, preserved unchanged.

At the time of writing nothing was committed; the change set was later committed as `3302900` (REV-0303-011).

### Verification table (actual commands, 2026-12-08)

| Command | Result |
| --- | --- |
| `uv run pytest -q tests/unit/test_histor_data_partitioning.py tests/unit/test_histor_partition_validation.py` | 53 passed |
| `uv run pytest -q` | 184 passed, 6 skipped (all `HISTOR_GOLDEN=1` gated) |
| `HISTOR_GOLDEN=1 uv run pytest -q tests/integration` | 6 passed, 1 skipped (needs `HISTOR_AUDIT_OUT`, a Phase 02 audit directory) |
| `uv run ruff check .` | All checks passed |
| `uv run ruff format --check .` | All files formatted |
| Pipeline runs a, b | Exit 0; hard checks passed; 15/15 files identical |
| Independent utility | All checks as in §13 |
