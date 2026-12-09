# Activity 03.02 — Targeted Corrections v0.3 (after the 2026-12-09 re-review)

**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.02 — Labeling Methodology and Codebook.
**Status:** PROVISIONAL_DRAFT v0.3. Not researcher-approved, not accepted, not complete. Awaiting a narrow independent re-review.
**Responds to:** [independent review §25](../reviews/histor_labeling_methodology_codebook_independent_review.md) (re-review of `4b6bec8`, REQUIRES_CORRECTIONS).
**Base revision:** `d55f878` (HEAD), plus uncommitted working-tree changes. Nothing is committed.
**Scope:** documentation only. No labels, LLM assessments, scans, pilot or reference samples, exposure entries, partitions or model runs were produced. Phase 02, Activity 03.01 and Activity 03.03 artifacts are unchanged. The verdicts of the independent reviews are unchanged.

## 1. Correction matrix

| Finding | Original issue | Correction applied | Verification evidence | Status |
|---|---|---|---|---|
| REV-0302-004 (P1, residual) | Validation/test reference labeling was mandatory but unsized and absent from the workload | New methodology §8.3: pre-registered, stratified, group-aware probability sample per held-out partition. Priority records are a certainty stratum; strata R1–R7 are mutually exclusive by first match; π = π(group) × π(target \| group); there is a selection manifest; the same targets serve every k; U and unresolved handling is defined; weak labels are kept out of evaluation; validation vs test use is defined; sample-level and weighted population reporting are separate. §8.1 capacity rule: an undone priority review stays `review_pending` with `final_label = null`. §8.4: 10-component workload with formulas. §8.5: full held-out comparison. Decision register #16 added and #12 cross-referenced. Sizes are deferred to 03.06 | Workload recomputed by script (§3); check "full held-out table" PASS; §15 #16 present | Addressed; awaiting re-review |
| RR-0302-001 (P2) | Pilot in "development groups", which conflicts with 03.03 decision 17 | §10 pilot: "only on training-partition groups". New §10.1 lists the seven activities that are training-only, separates methodology development from model validation, requires exposure-register entries (7 listed attributes), and defines the future validation checks. §14 updated. Register #17 added | Checks: no "development groups"; training-only and register text present | Addressed |
| RR-0302-002 (P3) | After-state block given as "73–332; not computed" | 76 = 8 introduced + 68 persistent, from r8 `target_screening_evidence.parquet`; 65 of the 76 are outside the queue. Introduced and after-state block are distinguished, and neither is a confirmed M. Updated in §8.4 and register #8; workload priority uses 76 | Independent recount: 76 / 8 / 68; every introduced block is also after-state block. Checks: no 73/332 | Addressed |
| RR-0302-003 (P3) | Catalog attribute names not in the §12 schema | G10 `defect_attribute` → `vulnerability_attribute = stale_reference`. I4 `path_traversal_possible` → `path_traversal`. K13 and H9 `transition_note` → a `context_consulted` item with contribution "reversion" / "reintroduction". The full-catalog sweep also found J9 `data_issue = chronology` → `data_issue_escalated = true`, and K1 `non_semantic` → behavior `effect = benign`. No new attribute | Every `` `field = value` `` in the catalog uses a §12 field; vulnerability values are in the enum; 118 IDs preserved; only these 6 rows changed, and only their Treatment cell | Addressed |
| RR-0302-004 (P3) | `not_run` / missing assessment shown as `retry_pending` | §6.1: six statuses defined (not_run, complete, failed, invalid, truncated, unavailable). §6.2: `not_run` → `initial_pending` (initial run, not a retry); failed/invalid/truncated → 1 retry → `unavailable` + `retry_exhausted`. §6.3 rows 11, 16, 17 corrected; rows 25 and 26 added; invariants extended (missing ≠ L; any non-complete status excludes weak-L). §12 enums and consistency rules; §13 assessment lifecycle | §6.3 has 26 rows; retry values ⊆ enum; row 17 = initial_pending; status set identical in §6.1 and §12 | Addressed |
| RR-0302-005 (P2) | §7 allowed same-server context from the after snapshot; §12 required every `observed_at` ≤ before-time | §7 defines `t_before` and `t_after`; the pair is not "context"; classes `earlier_history` (≤ t_before), `target_snapshot` and `dated_document` (≤ t_after); nothing after t_after; a missing or ambiguous timestamp → unavailable, not consulted. §12 `context_consulted` gains `context_class` and class-specific bounds. Annotation context remains separate from model input (§7 unchanged on that point) | Check: no "before-time" blanket rule; §7 and §12 boundaries match | Addressed |
| RR-0302-006 (P3) | Stale dependency header | The header now states that 03.01 was re-reviewed 2026-12-09 (APPROVED_WITH_NON_BLOCKING_LIMITATIONS, review file uncommitted) and lacks owner acceptance (tracker `VERIFICATION_INCOMPLETE`), and that 03.03 v0.2 has technical approval (`d55f878`), is not frozen, and lacks owner acceptance | Compared with `research_progress.md` lines 12–14 and the 03.03 review lines 486–490 | Addressed |

## 2. Modified files

| File | Sections |
|---|---|
| [docs/research/histor_labeling_methodology_and_codebook.md](../../docs/research/histor_labeling_methodology_and_codebook.md) | Title/status/dependencies; §6.1; §6.2 `retry_status`; §6.3 rows 11, 16, 17, new 25–26, invariants; §7 boundary rows, observation boundaries, recording; **§8 rewritten (8.1–8.5)**; §10 pilot + new §10.1; §12 `context_consulted`, `llm_*`, routing enums, `sampling`; §13; §14; §15 #8, #12, new #16–17; §16 |
| [docs/research/histor_labeling_case_catalog_v0_1.md](../../docs/research/histor_labeling_case_catalog_v0_1.md) | Status and version history; Treatment cell of G10, H9, I4, J9, K1, K13 |
| This report | New |

Unchanged: methodology §§1–5, 9, 11 (verified as byte-identical sections). Every other catalog row and the counts of 113 active cases + 4 W + 1 alias are also unchanged. `docs/research/research_progress.md` is unchanged: the 03.02 status stays `IN_PROGRESS`. The two uncommitted independent-review files from 2026-12-09 are preserved untouched.

## 3. Updated workload (methodology §8.4)

Components are disjoint by precedence (priority > validation reference > test reference > pilot > standard > audit). All sizes and rates are **assumptions**. Only the 76 is measured.

| Component | Low | Medium | High |
|---|---:|---:|---:|
| Mandatory priority (76 + hypothetical LLM-raised 0 / 100 / 300) | 76 | 176 | 376 |
| Validation reference | 200 | 400 | 600 |
| Test reference | 200 | 400 | 600 |
| Training pilot | 100 | 200 | 300 |
| Standard-route sample | 150 | 300 | 500 |
| Weak-L audit | 100 | 200 | 300 |
| **N unique** | 826 | 1,676 | 2,676 |
| **D second-reviewed** (100% priority/reference/pilot, 20% standard/audit) | 626 | 1,276 | 2,036 |

Formulas: first = N·m/60; second = D·m/60; adjudication = D·0.2·10/60; context = N·0.15·10/60; QC = N·0.1·5/60.

| Total person-hours | m = 2 | m = 5 | m = 10 |
|---|---:|---:|---:|
| Low | 96.8 | 169.4 | 290.4 |
| Medium | 196.8 | 344.4 | 590.4 |
| High | 314.1 | 549.7 | 942.4 |
| *Full held-out, dual only (3,126)* | *208.4* | *521.0* | *1,042.0* |

Reproduction (Python, standard library only):

```python
S = {"Low": dict(pilot=100, prio=76, std=150, audit=100, val=200, test=200),
     "Medium": dict(pilot=200, prio=176, std=300, audit=200, val=400, test=400),
     "High": dict(pilot=300, prio=376, std=500, audit=300, val=600, test=600)}
DUAL = dict(pilot=1, prio=1, val=1, test=1, std=.2, audit=.2)
for name, c in S.items():
    n = sum(c.values()); d = sum(c[k] * DUAL[k] for k in c)
    for m in (2, 5, 10):
        print(name, m, round(n*m/60 + d*m/60 + d*.2*10/60 + n*.15*10/60 + n*.1*5/60, 1))
```

Reviewer capacity, annotation speed and confirmed-M counts are not claimed.

## 4. Remaining decisions

**Researcher decisions (owner approval required):** all register items #1–#17, in particular the new #16 (reference design: stratified sample recommended over full held-out labeling) and #17 (training-only methodology development), and the per-group cap principle.

**Pilot-dependent (Activity 03.06):** reference sample size, per-stratum allocation and per-group cap; review minutes and capacity; disagreement, escalation and QC rates; LLM-raised priority volume; weak-L thresholds and audit size; U rate. Calibration items noted in review §25.5 (C10/K4 consent boundary; context-escalation rate) are also pilot matters.

## 5. Verification performed

| Check | Method | Result |
|---|---|---|
| Document consistency | Scratchpad script (outside the repository) with 26 assertions over methodology and catalog | 25 PASS. 1 initial FAIL was a defect in the check script itself (K rows have an extra column); a direct column diff confirms K1/K13 changed only in Treatment |
| Catalog preservation | Row-level diff against `HEAD` v0.2 | 118 IDs preserved; 6 rows changed (G10, H9, I4, J9, K1, K13), Treatment cell only |
| Unchanged sections | Section-level equality against `HEAD` | §§1–5, 9, 11 identical |
| After-state block | r8 `target_screening_evidence.parquet` | 76 = 8 + 68; introduced block ⊂ after-state block |
| Workload | Script in §3 | Matches the §8.4 tables; full held-out 208.4 / 521 / 1,042 |
| Dependency status | `research_progress.md`, 03.01 review §18, 03.03 review | Statements match the repository |
| Tests | Not applicable | Documentation-only change |

**Not implemented and not empirically verified:** reference selection, the exposure-register checks, the pilot, assessment execution and any validator enforcement. They are specified only.

## 6. Readiness

Ready for a **narrow independent re-review** of the seven affected areas only: §8, §10/§10.1/§14 and §15 #16–17 for the two blocking findings; then §8.4 / #8, the six catalog rows, §§6.1–6.3/§12/§13 retry, §7/§12 context, and the header. Previously closed findings (REV-0302-001 to 003, 005 to 013) were not reopened. This report does not self-approve, and owner acceptance remains required.
