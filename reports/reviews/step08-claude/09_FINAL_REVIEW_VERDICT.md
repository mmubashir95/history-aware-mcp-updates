# 09 — Final Independent Review Verdict

**Reviewed:** commit `835908d` (branch `feat/histor-step-08-eligibility`, clean
tree) and the artifacts in `data/interim/histor/eligibility/`
(manifest 2026-11-26T15:06:42Z).
**Reviewer:** Claude (independent final reviewer). Owner acceptance is still
required.

## Overall verdict: **FAIL — REMEDIATION REQUIRED** (CLAUDE.md: CHANGES REQUIRED)

This verdict is about the **research deliverable**, not the software.
- The software is correct against its specification: every structural count
  reproduces exactly.
- Step 08 has **not yet reliably established how many meaningful, independent
  histories exist.** The report omits the analyses that show:
  - about 31% of the primary k=4 windows are pure mechanical churn (REV-001);
  - the independent grouping unit is about 2.8k, not 17k (REV-002).
- Remediation is limited to diagnostics, reporting and provenance, plus
  researcher decisions. No core data rerun is needed.

| Dimension | Verdict | Basis |
| --- | --- | --- |
| Software implementation correctness | **PASS** (P2 hygiene items) | 215,945/215,945 exact target, k and state agreement; adversarial sequences pass; REV-007 and REV-008 are hygiene |
| Research data quality | **CONDITIONAL**: structurally clean, semantically unassessed | 0 unresolved targets; 42.4% digit-only modifications |
| Eligibility count reliability | **PASS as structural counts. Not valid as "meaningful version" counts** | Exact reproduction; REV-001 |
| Duplicate and leakage assessment | **PARTIAL** | Clusters reproduced (17,121 vs. 17,118), but finer than servers (2,821 components); REV-002 |
| Research methodology validity | **CONDITIONAL** | Fair same-target design; interpretation and grouping decisions are open (07) |
| Reproducibility | **PASS (core) / PARTIAL (scanner)** | Index rebuilt from raw. Histories, assessment and clusters are row-identical; funnel, exclusion and scenario files are byte-identical. The external rescan was not regenerated |
| Readiness for researcher review | **READY** with this audit | Evidence and decision register complete |
| Readiness to begin labeling | **NOT READY** | Requires D-03, D-06 and D-13, the semantic sample, and REV-001/002/004 reporting |

## Central question

*Has Step 08 reliably established how many usable, meaningful, continuous and
sufficiently diverse individual MCP tool histories HISTOR provides?*

**Partially.**
- **Usable and continuous: yes.** 208,597 / 49,870 / 26,101 / 17,618 tools at
  k ≥ 2 / 3 / 4 / 5 have verified continuous, same-target windows.
- **Meaningful: no.** Every change is uncertain. Up to 15,680 k=4 windows have
  four distinct definitions and three non-mechanical changes, which is an
  upper bound pending manual review.
- **Diverse and independent: not as reported.** The figure is about 2,800
  server-level groups at k=4. k≥20 is 97% one publisher.

The four-version experiment remains plausible but is materially smaller and
more concentrated than the headline 26,101 / 17,118 suggest.

## Residual risks

- Semantic meaning of the changes is unassessed.
- Upstream authenticity of the JSONL files is unverifiable.
- Publisher and source-type values are proxies.
- Annotation-only attacks are out of view.
- The original Step 08 specification is not archived.

## Re-review log

| Date | Revision | Result |
| --- | --- | --- |
| 2026-11-26 | `835908d` | Initial review: FAIL — REMEDIATION REQUIRED. Awaiting the Codex remediation diff (08) and owner decisions (07) |
| 2026-11-27 | `835908d` vs. the archived specification | Spec-compliance re-review (10): FAIL confirmed. New P1 findings: REV-012 (R1 definition), REV-013 (window flapping), REV-014 (seeded representatives), REV-016 (R7 fields), REV-017 (Max-K), REV-021 (R12 tests). Owner decision D-03: report both definitions, with R1 primary. Reviewer diagnostic fixes are uncommitted and pending fresh review |
