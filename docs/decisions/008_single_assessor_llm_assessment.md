# ADR 008: Single-Assessor (Claude-Only) LLM Assessment

## Status

Owner-directed on 2026-12-29: LLM assessment in Phase 03 uses Claude only.

**Accepted by the owner on 2026-12-30** (decision D-0305-1), after independent
review: the rule wording in Decision items 3 to 5, including the amendments to
approved codebook decisions #11 and #9
([acceptance record](../research/phase03_activity_0305_acceptance_record.md)).
Where the text below says "proposed", it is the wording that was accepted.
This ADR does not edit codebook v0.3.

## Context

- The locked roadmap names Activity 03.05 "GPT and Claude Assessment
  Preparation".
- [Codebook v0.3](../research/histor_labeling_methodology_and_codebook.md)
  §6 assumes two LLM assessors, GPT and Claude, each blinded to the other.
- On 2026-12-29 the owner stated that GPT access is not available and that the
  project must rely on Claude.

The following codebook v0.3 clauses assume two assessors. The list was
extended after independent review finding REV-004; Decision item 3 gives the
proposed reading of each.

| Codebook v0.3 | Text that assumes two assessors |
| --- | --- |
| §6.1 evidence states | "GPT and Claude, each separately"; "Each is blinded to the other" |
| §6.2 `priority` | GPT/Claude L-versus-M conflict |
| §6.2 `priority` (standard branch) | L/U disagreement |
| §6.2 `retry_status` | "the most pending value across the two assessors" |
| §6.2 `weak_L_eligibility` | both LLMs complete with label L |
| §6.2 `label_status` | disagreement "recorded for shared-error metrics" |
| §6.3 rows 6, 7, 9–11, 16, 17, 25, 26 | Routes traced with a GPT column and a Claude column |
| §6.3 row 24 | "Human reference M vs automated L/L"; "shared-error" metrics |
| §6.3 invariant | No record with "any assessment other than `complete`" is weak-L eligible |
| §8.3 strata R1 and R6 | "LLM L/M conflict"; "L/U disagreement" |
| §9 definitions and audit outcomes | "Independent" GPT/Claude; "shared GPT/Claude error rate (human M or U among dual-L)" |
| §10 pilot strata (vi) and (vii) | "shared LLM errors"; "dual-L weak candidates" |
| §12 `llm_gpt` | Required field of the annotation record |
| §12 routing consistency | "Weak candidate ⇒ … both assessments complete" |
| §15 decision #9 (owner-approved 2026-12-09) | GPT/Claude role; "Shared-error metric needed" |
| §15 decision #11 (owner-approved 2026-12-09) | Weak-L acceptance: "(b) no-finding dual-L + audit" |

## Decision

1. **Roadmap unchanged.** Activity 03.05 keeps its locked name and number
   (roadmap governance rule 1). Its documents state that it runs with Claude
   only.
2. **One assessor.** Claude is the only LLM assessor. Records stay
   assessor-generic, so a second assessor can be added later.
   `gpt_assessment_status` remains `not_run` for every target. It is never a
   judgment, a failure or negative evidence.
3. **Proposed reading of §6.2 with one assessor.**

   | Rule | With one assessor |
   | --- | --- |
   | `priority`: any complete LLM label M | Unchanged |
   | `priority`: decoded hidden concern; assessor-cited authorization or cross-tool concern | Unchanged |
   | `priority`: L-versus-M conflict | Cannot occur |
   | `standard`: any complete LLM U | Unchanged |
   | `standard`: L/U disagreement | Cannot occur |
   | `weak_L_eligibility`: both LLMs complete with L and a cited rationale | The single assessor is complete with L and a cited rationale. Every other condition is unchanged |
   | `retry_status` | Unchanged; the record-level value is Claude's |

   The same reading applied to the other clauses in the Context table:

   | Codebook v0.3 | Proposed reading with one assessor |
   | --- | --- |
   | §6.1 evidence states | The Claude states are unchanged. The GPT state is `not_run` for every target (item 2). Blinding to automated evidence is unchanged; blinding to the other assessor has nothing to apply to |
   | §6.2 `label_status` | A human reference judgment still overrides the assessor. The disagreement is recorded for the assessor false-L rate (item 4) in place of the shared-error metrics |
   | §6.3 row 6 (L, M: conflict) | The conflict route cannot occur. A complete Claude M is priority through the "any complete LLM label M" rule (row 5) |
   | §6.3 row 7 (L, U) | The disagreement route cannot occur. A complete Claude U is standard through the "any complete LLM U" rule |
   | §6.3 rows 9 and 16 (block; one or both assessors failed) | Priority and mandatory review are unchanged, because they come from the block finding. `retry_status` is Claude's |
   | §6.3 row 10 (M, failed) | The combination cannot occur. Claude M: priority (row 5). Claude failed: as row 11 |
   | §6.3 rows 11 and 26 (L with a failed or unavailable second assessor) | The combination cannot occur. A failed Claude assessment is `retry_pending`, then `unavailable` and `retry_exhausted`; the record is excluded from weak-L and stays unlabeled |
   | §6.3 row 17 (M, `not_run`) | Claude M: priority, mandatory, `retry_status = none`. The permanent GPT `not_run` does not make the record `initial_pending` |
   | §6.3 row 25 (`not_run`, `not_run`) | Claude `not_run`: none, none, `initial_pending`, excluded and unlabeled until assessed. Unchanged in effect |
   | §6.3 row 24 | "Automated L/L" reads "assessor L". The record is kept in the assessor false-L and contamination metrics |
   | §6.3 invariant | Read for the single assessor: no record whose **Claude** assessment is other than `complete` is weak-L eligible. The GPT `not_run` of item 2 records that no GPT assessment is authorized; by itself it does not exclude a record. Without this reading no record could ever be weak-L eligible |
   | §8.3 strata R1 and R6 | "LLM L/M conflict" and "L/U disagreement" cannot occur. Every other trigger of both strata is unchanged |
   | §9 definitions | The "independent GPT/Claude" definition has nothing to apply to. "Rejected as reference labels: WARDEN-only, single-LLM and dual-LLM-only labels" is unchanged: a single-assessor L is a weak-label input and never a reference label |
   | §9 audit outcomes | See item 4 |
   | §10 stratum (vi) | The random no-finding sample detects WARDEN false negatives and assessor false-L errors |
   | §10 stratum (vii) | "Dual-L weak candidates" reads "single-assessor-L weak candidates" |
   | §12 `llm_gpt` | The field stays required and present, with `assessment_status = not_run`, `retry_count = 0` and no label |
   | §12 routing consistency | "Both assessments complete" reads "the Claude assessment complete" |

   **Approved decisions that this proposal amends.** Codebook §15 records
   owner approval of decisions #1–#17 on 2026-12-09. Accepting items 3 and 4
   (decision D-0305-1) amends two of them, and the owner is asked to approve
   these amendments explicitly:

   | Approved decision | As approved | Proposed amendment |
   | --- | --- | --- |
   | #11 Weak-L acceptance | Alternative (b): "no-finding dual-L + audit" | No-finding **single-assessor-L** + audit. This is a weaker acceptance condition than the one approved: one model's L, not two models' agreement |
   | #9 GPT/Claude role | Alternative (b): blinded evidence and weak-L inputs only; "Shared-error metric needed" | The role is unchanged and applies to Claude alone. The shared-error metric is replaced by the assessor false-L rate (item 4) |

   No other approved decision is changed. Decision #16 refers to the §8.3
   strata, whose two-assessor triggers are listed above; its design is
   unchanged. "Dual" in decision #12 means two human reviewers.

4. **Proposed compensating control.** No second assessor can disagree, so the
   §9 contamination audit is the only check on an assessor that wrongly says L.
   - Weak-L labels must not be used before that audit has run.
   - Audit size, thresholds and stopping rules stay pilot-dependent and
     owner-approved (Activity 03.06).
   - The "shared GPT/Claude error rate" is replaced by the **assessor false-L
     rate**: human M or U among assessor-L records in the random no-finding
     pilot stratum.
5. **Evaluation safeguard kept.** Codebook §8.3 still applies. If Claude is
   also evaluated as a detection model or baseline, its assessments must not
   shape test strata.

## Reasons

- The owner's constraint is access, not preference. Waiting for GPT would
  block Phase 03.
- LLM output is routing evidence, never a label (R-EV). Reference labels in
  validation and test still come from two human reviewers.
- Keeping the record assessor-generic avoids regenerating the accepted
  Activity 03.04 dataset.

## Alternatives considered

| Alternative | Why not chosen |
| --- | --- |
| Wait for GPT access | Blocks Phase 03 with no date |
| Run Claude twice and treat the runs as two assessors | Rejected. Two runs of one model share blind spots; calling them independent would overstate the evidence |
| Add an open-weight second assessor now | Possible later. It needs compute and its own protocol trial |
| No LLM assessment | Weak-L would then rest on a pattern scanner alone |

## Consequences

- Weak-L candidates rest on one model's judgment. The contamination audit
  carries more weight, and the thesis must state this limitation.
- GPT fields in the Activity 03.04 dataset stay `not_run`. No accepted data is
  regenerated.
- After acceptance, the wording in items 3 to 5 is folded into the next
  codebook revision (v0.4, or the v1.0 freeze after the pilot).
- A second assessor, if one becomes available, enters as a new protocol
  version with its own trial.
