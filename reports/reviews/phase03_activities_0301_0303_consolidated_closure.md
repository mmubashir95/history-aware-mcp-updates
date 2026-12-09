# Phase 03 — Consolidated Closure of Activities 03.01–03.03

**Research location:** Phase 03 — HISTOR Data Labeling / Activities 03.01, 03.02, 03.03.
**Date:** 2026-12-09. **Base revision:** `c1cda6f` plus the documentation-only working-tree changes listed in §2.
**Role:** independent reviewer (CLAUDE.md), with the owner's explicit authorization to correct minor documentation directly.
**This summary does not accept any activity, approve any decision, freeze partitions or start Activity 03.04.**

## 1. Final status

| Activity | Independent verdict | Open findings | Tracker status (unchanged) | Ready for owner acceptance |
|---|---|---|---|---|
| 03.01 Labeling Feasibility | APPROVED_WITH_NON_BLOCKING_LIMITATIONS (`e2822ef`, r8/r9) | None (RR-001 to 003 closed) | VERIFICATION_INCOMPLETE | **Yes** |
| 03.02 Methodology and Codebook v0.3 | APPROVED_WITH_NON_BLOCKING_LIMITATIONS (`c1cda6f`, narrow re-review §26) | None (REV-0302-004 and RR-0302-001 to 006 closed) | IN_PROGRESS | **Yes** |
| 03.03 Partitioning v0.2 / spec v0.2.1 | APPROVED_WITH_NON_BLOCKING_LIMITATIONS (`3302900`/`d55f878`) | None (REV-0303-011 to 014 closed by documentation) | IN_PROGRESS | **Yes**, then freeze |

**Remaining genuine blockers: none, scientific or implementation.** Progression is gated only by owner acceptance and decision approval.

## 2. Corrections completed in this pass (documentation only)

| Item | File | Change |
|---|---|---|
| 03.01 RR-001 | `reports/implementation/histor_labeling_feasibility_findings.md` | "3 comparable clean" → "without a newly introduced finding (2 of 3 carry persistent after-state findings)" (2 cells) |
| 03.01 RR-002 | same | "7 of 11" → "6 of 11 r6 files" |
| 03.01 RR-003 | same | Base revision committed as `e2822ef`; module hash = r8/r9 `code_sha256` (verified) |
| 03.02 residual stale text | methodology header; corrections report | "not yet committed" → `9d29ebd`; base revision → `c1cda6f` |
| 03.03 REV-0303-011 | `reports/implementation/histor_data_partitioning_corrections.md` | Servers 1,356/285/278; unknown identity 2,615/551/571; 8 objectives; 13 outputs; `3302900` commit state; rare-strata wording |
| 03.03 REV-0303-012/013/014 | `docs/research/histor_data_partitioning_specification.md` §4.1 | Enrichment and prevalence-aware evaluation; size-band composition and reporting; same-product pair disclosed |
| 03.03 register and freeze | spec §10, §12 | Decisions #19–#22 added (Pending); freeze procedure |
| Records | three review reports (§18.6, §26, R17); `research_progress.md` | Closure appended; evidence text updated; statuses unchanged |

No code, configuration, data, assignment, label or test was changed.

## 3. Independent verification executed

| Check | Result |
|---|---|
| 03.02 workload arithmetic (all scenarios, full held-out) | Matches §8.4/§8.5 exactly |
| After-state block from r8 parquet | 76 (8 introduced, all also after-state) |
| 03.02 stale-term sweep (73–332, development groups, before-time, old attribute names) | 0 hits |
| 03.01 module hash vs r8/r9 manifests | Equal (`c39fbd80…`) |
| 03.03 servers, unknown identity, outputs, tolerance objectives | 1,356/285/278; 2,615/551/571; 13; 8 |
| 03.03 manifest code/config/register hashes vs `3302900` | All equal; `src pipelines configs` unchanged to HEAD |
| `partition_assignments.parquet` SHA-256 | `16772f55fcf11ec2a11b94b4ea265fbf541d755a1aaa46a3648cf29624d547f9` (unchanged) |
| `uv run pytest -q` | 184 passed, 6 skipped (golden-gated) |
| `uv run ruff check .`; `git diff --check` | Pass |

Not rerun: the partitioning pipeline and the golden integration tests. Both are mandatory in the freeze procedure.

## 4. Researcher decisions requiring approval (recommended: approve)

**03.03** (spec §10): #2 G2+ grouping; #3 generic-definition rule; #4 70/15/15; #5 joint target and group allocation; #6 60/15/25 evidence allocation as a planning objective, not a class allocation; #7 the existing weights and tolerances; #8 materially exposed groups pinned to training; #9 structural exposure treated as non-material; #10 dominant repository kept in training, with group-weighted reporting and sensitivity; #11 accepted identities; #12 G3 sensitivity via the namespace-consistent subset (the spec recommends both methods, with the subset primary per the owner's preference); #13 duplicates inherit the group partition; #14 constructed samples inherit source-history partitions; #15 feature exclusions; #16 insufficient-malicious fallback; #17 training-only pilot; #18 no result-driven repartitioning; #19 group-weighted and size-band reporting; #20 prevalence-aware evaluation; #21 after-state block as a describe-only stratum; #22 seed-free deterministic allocation.

**03.02** (methodology §15): #1–#15 as recommended; #16 stratified reference sampling (option b) over labeling all 3,126 held-out targets; #17 training-only methodology development. Sizes, allocation, per-group cap, timings, capacity, thresholds and reliability are **deferred to 03.06**.

**03.01:** acceptance of the feasibility findings; no separate decisions.

## 5. Partition freeze readiness

**Ready, pending approvals.** Preconditions: the owner accepts 03.01 and 03.02, approves the 03.03 decisions, and these documentation changes are committed so the tree is clean. Then run spec §12: regenerate with the unchanged config, require the identical assignment hash and 13 output hashes, rerun the hard checks, the independent utility, pytest, the golden tests and ruff, and commit a freeze record. No further review cycle is required unless a hash differs.

## 6. Exact steps to begin Activity 03.04 (WARDEN and HISTOR Classifier Evidence Preparation)

1. Owner records acceptance of 03.01 and 03.02 and approval of the decisions in §4 (tracker → COMPLETED for 03.01/03.02).
2. Commit this documentation change set on `main`.
3. Run the spec §12 freeze; commit `histor_data_partitioning_freeze_record.md`; tracker → 03.03 COMPLETED.
4. Open 03.04 with a short scope note under the Phase 03 naming conventions, reusing the r8 evidence (`target_screening_evidence.parquet`) and frozen partition IDs as inputs. Evidence is prepared for all partitions as candidate evidence only, with no labels, no inspection of held-out records, and every material inspection registered in the exposure register.

## 7. Residual risks

- Natural M prevalence is unknown, and held-out M counts may fall under the limited-recall rule (03.02 §10; 03.03 §9).
- Over 99% of targets lack classifier evidence; block evidence reflects one incident.
- Identities are declared, not verified; one same-product pair is disclosed but not linked.
- The 03.02 v0.3 corrections and this re-review share a model family across sessions. Independence is procedural, not personal.

## 8. Outcome (2026-12-09)

The owner accepted 03.01 and 03.02 and approved decisions 03.02 #1–#17 and 03.03 #2–#22 ([acceptance record](../../docs/research/phase03_activities_0301_0303_acceptance_record.md)). The §12 freeze passed every mandatory check, the assignment hash is unchanged, and 03.03 is accepted and frozen ([freeze record](../../docs/research/histor_data_partitioning_freeze_record.md)).
