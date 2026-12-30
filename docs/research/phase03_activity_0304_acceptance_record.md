# Phase 03 — Researcher Acceptance Record, Activity 03.04

**Research location:** Phase 03 — HISTOR Data Labeling, Activity 03.04 — WARDEN and HISTOR Classifier Evidence Preparation.
**Researcher decision date:** 2026-12-09.
**Basis:** the [independent review](../../reports/reviews/histor_labeling_evidence_preparation.md), including its focused re-review (§ "Focused re-review at `0222e86`"), and the [implementation report](../../reports/implementation/histor_labeling_evidence_preparation.md).

## 1. Formal acceptance

| Item | Value |
|---|---|
| Accepted code revision | `0222e86` (corrections of REV-001 to REV-005 on top of `d7915fe`) |
| Independent verdict | APPROVED (focused re-review, 2026-12-09) |
| Researcher decision | **Accepted** 2026-12-09 |

## 2. Canonical evidence dataset

`data/interim/histor/labeling_evidence/r2-20261209/` is the accepted canonical Activity 03.04 evidence dataset (git-ignored; pinned by hash).

| Artifact | SHA-256 |
|---|---|
| `labeling_evidence.parquet` | `b753c7cdd6d2fa668979e6292404dc3d3eb1433ce212be31f71c7f4732fb291b` |
| `evidence_statistics.csv` | `a2290db3d149ba0c3bc6e4ffbc27c2514d5e286077892206d2829f7901103733` |
| `routing_reason_statistics.csv` | `032b0fdbdd4b75d7f87ab0cc2e98bf4992a3fbca0117f3035c5beb92b31aaab8` |
| `validation.json` | `a60d73a70f22bfc5fdd9deb29136eff4ed01c21f21c1ff4ddbd36acde3198eca` |

Inputs: Activity 03.01 r8 (`r8-20261207`) and frozen Activity 03.03 v1.0 assignments (SHA-256 `16772f55…d547f9`), both unchanged. `r2-20261209-repeat/` is a determinism witness with identical data artifacts. `r1-20261209/` and its repeat are preserved and superseded.

Key figures: 10,418 targets; preliminary routing priority 76, standard 3,187, none 7,155; 79 materially exposed targets, all in train; no labels, weak labels, human verification or assessments.

## 3. Accepted non-blocking limitations

- Only 3 HISTOR classifier pairs are comparable (inherited from 03.01); missing classifier evidence is never read as negative.
- Routing is preliminary and non-semantic. `none` is not a legitimacy judgment, and the hidden-character reason is an occurrence signal only, to be resolved by later assessment.
- The r2 manifest records git revision `d7915fe` with a dirty tree because r2 was executed before the corrections were committed; its code SHA-256 values match the committed `0222e86` sources exactly.
- Routing and evidence fields are annotation-only and must not be model features (codebook §14).
- One pre-existing `ruff format` hit in `histor_labeling_methodology_codebook_corrections.md`, not introduced by this activity.

## 4. Scope

This acceptance does not start Activity 03.05. Predecessor artifacts and partitions are unchanged.
