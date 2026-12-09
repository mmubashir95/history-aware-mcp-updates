# Phase 03 — Owner Acceptance Record, Activities 03.01–03.03

**Research location:** Phase 03 — HISTOR Data Labeling.
**Owner decision date:** 2026-12-09.
**Basis:** the [consolidated closure](../../reports/reviews/phase03_activities_0301_0303_consolidated_closure.md) and the three independent review reports.

## 1. Formal acceptance

| Activity | Accepted revision | Independent verdict | Owner decision |
|---|---|---|---|
| 03.01 Labeling Feasibility Analysis | `e2822ef` (runs r8/r9) + documentation corrections RR-001 to 003 | APPROVED_WITH_NON_BLOCKING_LIMITATIONS | **Accepted** 2026-12-09 |
| 03.02 Labeling Methodology and Codebook | v0.3 (`c1cda6f`) + documentation corrections | APPROVED_WITH_NON_BLOCKING_LIMITATIONS (§26) | **Accepted** 2026-12-09 |
| 03.03 Data Partitioning and Leakage Prevention | Candidate `provisional-v0.2-20261208-a`, spec v0.2.1 | APPROVED_WITH_NON_BLOCKING_LIMITATIONS (R16, R17) | Accepted **conditional on** every mandatory check of the spec §12 freeze passing; the result is recorded in [the freeze record](histor_data_partitioning_freeze_record.md) |

## 2. Approved researcher decisions

- **03.02 #1–#17** ([methodology §15](histor_labeling_methodology_and_codebook.md)), as recommended. #16: stratified, group-aware reference sampling of validation and test, with the priority stratum taken with certainty. #17: training-only methodology development.
- **03.03 #2–#22** ([specification §10](histor_data_partitioning_specification.md)), as recommended: G2+; 70/15/15 target and group allocation; 60/15/25 suspicious-evidence allocation as a planning objective (not a class allocation); the existing weights and tolerances; material exposure pinned to training; dominant repository in training; group-weighted and size-band-stratified reporting; prevalence-aware evaluation; after-state block describe-only; seed-free deterministic allocation; training-only pilot; constructed samples inherit source-history partitions; no result-driven repartitioning.
- **03.03 #12:** the namespace-consistent subset is the **primary** G3 sensitivity method. A separate G3+ experiment is optional, not mandatory.
- **Exposure register** (`configs/data/histor_partitioning_exposure_register.csv`): all 61 entries approved (`APPROVED_BY_OWNER_20261209`); material entries EXP-0002 and EXP-0003 are pinned to training.

## 3. Pending empirical determination (not approved)

These are pilot-dependent (P) and future-empirical (E) elements, settled in Activity 03.06 or later with a further owner approval: reference sample sizes, per-stratum allocation and per-group cap; review minutes and reviewer capacity; disagreement, escalation, QC and U rates; LLM reliability and the volume of LLM-raised priority; weak-L thresholds, audit size and stopping rules; constructed-template grouping; the insufficient-malicious fallback.

## 4. Acknowledged limitations

The owner acknowledges the disclosed limitations:
- reviewer independence is procedural, since one model family worked across sessions;
- the test partition is evidence-enriched (REV-0303-012);
- group sizes are distributed unevenly across partitions (REV-0303-013);
- one same-product pair is related but not linked (REV-0303-014);
- natural M prevalence is unknown;
- more than 99% of targets lack classifier evidence;
- block evidence comes from a single incident;
- identities are declared, not verified.
