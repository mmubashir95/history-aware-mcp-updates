# Provisional methodology/codebook handoff

**Status:** PROVISIONAL_DRAFT; no approval claimed.

## Scope and governance

Prepared documentation only for Activity 03.02. The tracker records Activity 03.01 as `VERIFICATION_INCOMPLETE`, so this is a review draft—not formal Activity 03.02 execution/completion or authorization to annotate.

## Change set

- Added `docs/research/histor_labeling_methodology_and_codebook.md`.
- Replaced the old `docs/labeling/codebook_v0.md` placeholder with a compatibility pointer to the canonical document and catalog.
- Added the 100-case companion catalog and coverage check.

## Evidence and residual risk

Primary/official source URLs in methodology §10 were checked on 2026-12-07. No data, scans, LLM calls, labels, partitions, or production code changed. The codebook is unpiloted/unapproved; weak-label thresholds and reviewer resources require owner approval and pilot evidence.

## Validation

The catalog has 100 unique stable IDs: the original 80 requested cases
(A1–A8 through J1–J8) plus 20 additions. A local structural check found
100 rows, 100 unique IDs, and treatments L=35, M=28, U=29, INELIGIBLE=8.
Repository tests/lint were not run because no Python/configuration changed.
