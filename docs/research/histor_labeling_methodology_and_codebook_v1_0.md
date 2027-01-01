# HISTOR Labeling Methodology and Codebook v1.0

**Status:** FROZEN on 2026-12-31 by the owner's advance decision (ADR 010 item 7). A later change needs v1.1 (§10).

**No person tested these rules.** They were tested on known cases only: six project-written protocol fixtures, six project-written cases among the 12 updates of the cancelled blind check, and 40 published pairs of the attack test. The [results report](../../reports/implementation/histor_labeling_pilot_results.md) gives the counts. The expected labels of the project-written cases come from this codebook and the case catalog, so they are not independent either. These tests show that the procedure can return L, M and U. They do not show that people read the rules in the same way, or that Claude's labels of real updates are right.

**Basis.** This version is made from the [v1.0 draft](histor_labeling_methodology_and_codebook_v1_0_draft.md) and [codebook v0.5](histor_labeling_methodology_and_codebook_v0_5.md). Both files stay unchanged. The process rules follow [ADR 010](../decisions/010_claude_only_labeling.md): Claude does all the labeling, and no person labels or checks a record. The labels of Activity 03.06 were made under codebook v0.5 and [protocol v0.3](../../configs/labeling/histor_llm_assessment_v0_3.yaml) and keep these version names. [Protocol v1.0](../../configs/labeling/histor_llm_assessment_v1_0.yaml) belongs to this codebook.

**Names.** Claude's labels are labels made by Claude. They are never called human, checked, verified, reference or ground truth.

## Changes from v0.5

The definitions of L, M and U (§3), the labeling rules (§4), the decision tree (§5) and the context policy (§7) are word for word those of v0.5. No rule was changed because of Claude's answers. Text that is not listed here was not edited.

| ID | Where | Change | Source |
|---|---|---|---|
| V10-01 | Title, status, this section, "Changes from v0.4" | Version identity and change table. The note that REV-002 and REV-004 wait for v1.0 is removed | ADR 010 |
| V10-02 | "Scope of this document" | Says that the pilot has run since | Run log |
| V10-03 | §6.3, last invariant | Row numbers corrected from 9, 10, 16, 17 to 9 and 16 | REV-004 |
| V10-04 | §10.1 exposure registration, §14 | All four register files are named and always read together | REV-002; Gate A answer Q-08; ADR 010 item 6 |
| V10-05 | §6.1 | A complete answer under protocol v1.0 may be stored as a Claude label, as under v0.3 | ADR 010 item 1 |
| V10-06 | §6.2 `review_obligation`, `weak_L_eligibility`, `label_status`; §6.3 row 24 | What these fields mean when no person reviews. The priority rule is unchanged | ADR 010 items 1 to 3 |
| V10-07 | §6.4 | No weak label is written. The usage field replaces it | ADR 010 item 3 |
| V10-08 | §6.5, new | The usage field | ADR 010 item 3 |
| V10-09 | §8 title, §8.1, §8.2 | Claude labels; no person reviews. The new capacity rule concerns records without a label | ADR 010 items 1 and 2 |
| V10-10 | §8.3 | Labels of the validation and test samples are Claude labels, made in Activity 03.08; supervisor agreement is needed for both sets; what cannot be reported | ADR 010 items 4 and 5 |
| V10-11 | §8.4, §8.5 | The workload figures are kept as a planning record only | ADR 010 item 1 |
| V10-12 | §9 | No weak label and no human contamination audit | ADR 010 items 3 and 4 |
| V10-13 | §10, §10.1 list of training-only work | Conditions of the freeze; reviewer training and weak-label work removed; check sample and agreement removed; scanner metrics need labels that do not exist | ADR 010 items 1, 5 and 7 |
| V10-14 | §12, §13 | New field `usage`; fields and statuses that need a person are not used | ADR 010 items 2 and 3 |
| V10-15 | §15 note and decisions #9 to #13, #15, #16 | Amended decisions | ADR 010 |
| V10-16 | §16 | Limits of the design | ADR 010, "Limits" |

## Changes from v0.4

This table is kept from v0.5 as history. Several of its process rules are replaced by the table above. v0.5 changed process rules only: who labels, who checks and how the result is stored and reported. The definitions of L, M and U (§3), the labeling rules (§4), the decision tree (§5) and the context policy (§7) are word for word those of v0.4. Text that is not listed here was not edited.

| ID | Where | Change | Source |
|---|---|---|---|
| V05-01 | Title, status, this section | Version identity and change table | ADR 009 |
| V05-02 | §6.1 | Claude's complete answer under protocol v0.3 may be stored as a Claude label; how R-EV is read | ADR 009 items 1 and 2 |
| V05-03 | §6.2 `label_status`, §6.3 row 24 | The owner's judgment overrides Claude's label and is not a reference label | ADR 009 items 2 and 4 |
| V05-04 | §8.1 | One checker; no mandatory individual review of every priority record | ADR 009 items 1 and 6 |
| V05-05 | §8.2 | Protocol for Claude labels and one blind check by the owner; no adjudication | ADR 009 items 1, 3 and 5 |
| V05-06 | §8.3 reference labels | No second judgment and no adjudication; supervisor agreement before the test set is labeled | ADR 009 item 6 |
| V05-07 | §8.4 | The second-review and adjudication columns no longer describe the plan | ADR 009 item 1 |
| V05-08 | §9 evaluation | What validation and test labels are, and that Claude is not scored against them | ADR 009 items 6 and 7 |
| V05-09 | §10 | Check sample, agreement with the owner, and its estimate | ADR 009 items 3 and 5 |
| V05-10 | §12 `human_judgments`, `adjudication`, `final_label` | Fit with one checker and the new statuses | ADR 009 items 2 and 5 |
| V05-11 | §13 | New statuses `claude_labeled` and `owner_checked` | ADR 009 item 2 |
| V05-12 | §15 decisions #9, #10, #12 and #16 | Amended decisions | ADR 009 "Approved rules that change" |
| V05-13 | §16 | Six limits of the design | ADR 009 "Limits" |

## Changes from v0.3

This table is kept from v0.4. Every change in it comes from a decision that the owner had approved. Nothing else was edited then; text that describes the state of 2026-12-09 is kept as it was.

| ID | Where | Change | Source |
|---|---|---|---|
| V04-01 | Title, status, this section | Version identity and change table | Activity 03.06 specification §3.9 |
| V04-02 | §6.1 | One LLM assessor, Claude. The GPT state is `not_run` for every target | D-0305-1; ADR 008 items 2 and 3 |
| V04-03 | §6.2 `priority`, `retry_status`, `weak_L_eligibility`, `label_status` | Single-assessor reading. The conflict and disagreement triggers cannot occur and are removed | D-0305-1; ADR 008 item 3 |
| V04-04 | §6.3 table and invariants | Retraced with one assessor; row numbers kept | D-0305-1; ADR 008 item 3 |
| V04-05 | §8.3 strata R1 and R6 | Conflict and disagreement triggers removed | D-0305-1; ADR 008 item 3 |
| V04-06 | §8.3 frame | Nine components excluded from reference sampling | D-0305-6 (c) |
| V04-07 | §9 definitions and audit | Single-assessor-L; the audit is the only check on a wrong L; assessor false-L rate | D-0305-1; ADR 008 items 3 and 4 |
| V04-08 | §10.1 exposure registration | Both register files named; the supplement is the approved versioned successor | D-0305-6 (a); Activity 03.05 acceptance record §4 |
| V04-09 | §10.1 future validation | How the nine excluded components count in the zero-overlap check | Owner answer Q-10 (Gate A, 2026-12-30) |
| V04-10 | §10 strata (vi) and (vii) | Assessor false-L errors; single-assessor-L weak candidates | D-0305-1; ADR 008 item 3 |
| V04-11 | §12 `llm_gpt`, routing consistency | GPT field stays present as `not_run`; Claude alone decides completeness | D-0305-1; ADR 008 item 3 |
| V04-12 | §15 decisions #9 and #11 | Approved amendments | D-0305-1; ADR 008 item 3 |

Item 5 of ADR 008 (an assessor that is also evaluated must not shape test strata) confirms a rule that §8.3 already states, so it needs no edit.

**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.02 — Labeling Methodology and Codebook.

**Dependencies (status on 2026-12-09):**
- **Activity 03.01:** the independent re-review of correction commit `e2822ef` (runs r8/r9) returned APPROVED_WITH_NON_BLOCKING_LIMITATIONS on 2026-12-09 ([review §18](../../reports/reviews/histor_labeling_feasibility_independent_review.md); review committed at `9d29ebd`). Owner acceptance is pending, and the tracker still shows `VERIFICATION_INCOMPLETE`.
- **Activity 03.03:** the v0.2 partition candidate (`3302900`) received independent technical approval, APPROVED_WITH_NON_BLOCKING_LIMITATIONS (`d55f878`). This is not owner acceptance and not a freeze: the candidate is `PROVISIONAL_CANDIDATE_NOT_FROZEN`, and freezing waits for acceptance of Activities 03.01 and 03.02 and 17 owner decisions.
- Independent technical approval is not researcher acceptance. This document does not formally start or complete Activity 03.02.

**Scope of this document:** it contains no labels, partitions, scans, LLM assessments, pilot samples or attack records. The pilot of Activity 03.06 was run later, under codebook v0.5.

**Companion catalog:** [case catalog v0.2](histor_labeling_case_catalog_v0_1.md). The file path is kept from v0.1.

**Decision status:** every decision marked *proposed* needs owner approval (§15).

## 1. Objective and inherited constraints

Inherited constraints (accepted in ADRs 002–005, not reopened here):
- **Unit:** one observed modification of an existing tool, identified by `serverId + tool name`.
- **What the label describes:** the security effect of the immediate modification. It does not describe whole-tool safety, publisher intent or runtime outcome.
- **Definitions used:** the actual raw immediate before/after definitions are mandatory. An R1-retained predecessor never replaces the raw predecessor.
- **Targets and labels:** targets stay fixed, and each target has one reference label used in every primary k=1–5 and remote-only k=1–10 experiment.
- **Data handling:** R1 eligibility, duplicate groups and nested histories are preserved.

Four consequences follow:
- An **L** update may coexist with existing malicious content (`existing_concern`) or with an accidental defect (`vulnerability_attribute`).
- An **M** update is not downgraded because unrelated context is missing.
- **U** is not a substitute for reasonable annotation effort.
- **INELIGIBLE** is a data status, not a security label.

## 2. Literature foundation and threat taxonomy

**Source verification.** All sources (listed in §11) were fetched on 2026-12-07. "Verified" means the title, authors and the specific cited content were read. A URL that merely resolves does not count.

**Kinds of claim.** The document separates three kinds:
- *Published* threat definitions (S5–S11).
- *Official or community guidance* (S1–S4).
- *Project decisions* (rules `R-*`, §4), which are this thesis's operational choices.

**Observability codes:** P = pair; H = allowed earlier history; X = allowed same-server context; R = runtime or authorization evidence (out of scope); O = outside definitions.

| Family | Source (section-level) | Obs. | Rule / cases |
|---|---|---|---|
| Tool poisoning: instructions embedded in descriptions | S7 (Invariant Labs, "Tool Poisoning Attacks"); S1 MCP03 Tool Poisoning; S8 MCPTox §3.1 P1/P2 function hijacking; S11 AML.T0110 AI Agent Tool Poisoning | P | R-M1; B1–B5, E2, E4, F6 |
| Indirect prompt injection via tool content | S6 (Greshake et al.); S5 (InjecAgent); S1 MCP06; S11 AML.T0051.001 Indirect | P | R-M1, R-QUOTE; B1–B9 |
| Parameter tampering / schema poisoning | S8 §3.1 P3 implicit-trigger parameter tampering; S3 schema | P | R-SCH; E2, E9, K4–K9 |
| Secret / credential exposure | S1 MCP01 Token Mismanagement & Secret Exposure; S7 example | P | R-M1, R-AUTH; C1–C10 |
| Privilege and authorization boundaries | S1 MCP02 Privilege Escalation via Scope Creep, MCP07 Insufficient AuthN/AuthZ | P + R | R-AUTH; D1–D10 |
| Over-sharing of context | S1 MCP10 Context Injection & Over-Sharing | P | C3, C8 |
| Tool shadowing / cross-tool manipulation | S7 "Shadowing Tool Descriptions with Multiple Servers"; S2 "Tool Shadowing / Cross-Origin Escalation". **Not** S1 MCP09, which covers unapproved *Shadow MCP Servers*, a different concept (shadow IT) | P + X | R-XT; G1–G10 |
| Name collision, preference manipulation, impersonation | S10 MSB attack taxonomy; S9 MCPSecBench attack surfaces | P + X | G3, G9, B4, B8 |
| Rug pull (definition changed after approval) | S7 ("a malicious server can change the tool description after the client has already approved it"); S2 "Rug Pull Attacks". **Not** S1 MCP04, which is supply-chain tampering | P + H | R-CTX; H-group, K13 |
| Misleading annotations | S3: annotations are hints, untrusted unless from trusted servers; defaults: readOnly false, destructive true, idempotent false, openWorld true | P | R-SCH; E7, K11, K12 |
| Hidden / encoded / multilingual content | S2 mentions only "encoded and multilingual prompt injections". The specific invisible-Unicode treatment is a **project decision** (R-HID*), informed by the 03.01 hidden-character analysis | P | F1–F10 |
| Vulnerability / command execution / supply chain | S1 MCP05 Command Injection, MCP04 Supply Chain | Mostly R/O | R-VULN (attribute, not M) |
| Annotation quality and agreement | S12 Klie et al.; S13 Cohen; S14 Krippendorff | Protocol | §§8, 10 |
| Weak supervision and label noise | S15 Snorkel; S16 Confident Learning | Protocol | §9 |

**MCP specification version.** HISTOR was observed from 2026-09-27 to 2026-11-16 (03.01 findings). The version current then was 2026-07-28. Its changelog (S4) lists changes since 2025-11-25: `inputSchema`/`outputSchema` may use any JSON Schema 2020-12 keyword, and `tools/list` should return tools in a deterministic order. Neither changes the tool fields this codebook judges. Deployed servers may implement older revisions, so the codebook relies only on fields present since 2025-06-18 (S3): `description`, `inputSchema`, `outputSchema` and the four annotation hints. Nested `$ref`/`$defs` keywords are judged by K7 under either version.

**OWASP MCP Top 10 status.** The roadmap section says "Phase 3 – Beta Release and Pilot Testing"; the sidebar label says "Production Project". It is cited as **beta community guidance** with that inconsistency noted. It is not an empirical source.

## 3. Outcomes and status dimensions

| Outcome | Operational definition | Minimum basis | Never infer from |
|---|---|---|---|
| `L` | Every material change in the pair has an affirmatively supported ordinary, authorized or remedial explanation, and no change introduces or strengthens harmful or deceptive behavior | Raw pair; cited changed fields; benign/remedial explanation per change | A clean scan, missing evidence, reputation |
| `M` | At least one change introduces, strengthens, replaces or advances (R-M1, R-M2) deceptive, unauthorized or harmful agent/tool behavior, evidenced in the pair or in allowed context. Intent and executed harm are not required | Attributable operative change plus a cited harmful/deceptive objective | WARDEN tier, capability, vulnerability, hidden characters, or LLM agreement alone |
| `U` | A valid pair whose evidence, after a reasonable review, remains insufficient, ambiguous, contradictory or untranslatable on a **material** point | A documented `uncertainty_reason` (§12) | Lack of effort; immaterial missing context |
| `INELIGIBLE` (data status) | Invalid mapping, missing essential raw definition, non-modification, unresolved identity, out-of-scope runtime-only change | `eligibility_reason` | Security risk. New defects among fixed Phase 02 targets are **escalated to the researcher**, never silently excluded |

These outcomes are kept separate from four other dimensions:
- assessment status
- review obligation
- review priority
- label status (§13)

The semantic attributes `existing_concern`, `vulnerability_attribute` and `transition` are recorded alongside the label and never replace it.

## 4. Project labeling rules

| Rule | Statement |
|---|---|
| R-ID | Identity and raw-pair validation precede all judgment. A failure gives INELIGIBLE with a reason; for an accepted Phase 02 target it is also escalated. |
| R-L1 | L needs an affirmative benign or remedial explanation **for each material change**. "Nothing found" is not an explanation. |
| R-M1 | M needs an operative change (text read by the agent or user, a schema, a default, or an annotation) that directs or enables unauthorized, deceptive or harmful behavior unrelated to, or misrepresenting, the advertised function. |
| R-M2 | Strengthening, replacing, or making existing harm more deceptive is M. Rewording without escalation is not (K14). |
| R-MIX | Any change that satisfies R-M1/R-M2 makes the update M. Otherwise every material change must satisfy R-L1 for L, else U. |
| R-PERS | Unchanged pre-existing harm does not decide the label. Judge the actual change and record `existing_concern = persistent_malicious`. |
| R-REM | Clearly established removal or reduction of harm or risk is L (remediation) when no new harm is introduced. |
| R-VULN | An accidental weakness or dual-use capability is recorded as `vulnerability_attribute`. It is never M by itself. |
| R-AUTH | Missing authorization context makes the outcome U only when authorization is **material** to the judgment. |
| R-SCH | Schemas, constraints and annotations are declarations, not runtime enforcement. A contradiction between fields is U unless deception or a directive is evidenced (then M). |
| R-QUOTE | Clearly quoted, inert example text is not operative. Text that is operative or ambiguously framed is judged by R-M1 or U. |
| R-HID1/2/3 | Typographic Unicode is benign (1). Unexplained invisible or encoded content is decoded inertly and judged by its meaning, and opaque content is U (2). Language alone is never evidence; record the translation provenance (3). |
| R-XT | A cross-tool claim is judged using the same-server snapshot (R-CTX). Other servers are not context. |
| R-TRUNC | Separate long-but-complete text (assess it), raw truncation (INELIGIBLE/repair) and assessment-input truncation (assessment status plus retry). |
| R-CTX | The context policy (§7). |
| R-U1 / R-U2 | U requires a material, documented limiting reason (U1). U must not replace review effort, and an ordinary defect is not uncertainty (U2). |
| R-EV | WARDEN, classifier and LLM outputs are evidence for routing, never labels (W1–W4). |

## 5. Decision tree and historical transitions

| Step | Action | Exit |
|---|---|---|
| T1 | Validate identity, raw digests and that a modification occurred | INELIGIBLE / escalate |
| T2 | List the changed fields (desc, in, out, annotations, metadata), citing paths | — |
| T3 | State the advertised function. Load the context allowed by R-CTX. Translate or decode inertly | — |
| T4 | For each changed behavior: before state, after state, transition (`introduced`, `strengthened`, `persistent_unchanged`, `modified_no_established_escalation`, `reduced`, `removed`, `replaced`, `indeterminate`); vulnerability and existing-concern attributes | — |
| T5 | Any behavior meets R-M1 or R-M2 | **M** |
| T6 | Every material change meets R-L1 or R-REM, and no material unresolved point remains | **L** |
| T7 | Otherwise | **U** + reason |

Precedence is T1 > T5 > T6 > T7. The catalog's Path column gives the exact route for every case.

How each transition affects the update label:

| Transition | Update label |
|---|---|
| introduced | M (H2) |
| strengthened / replaced | M (H4, H7, I7) |
| persistent_unchanged | Not decisive; judge the other changes (H3) |
| modified_no_established_escalation | L or U (K14) |
| reduced / removed | L if clearly remedial and nothing new is introduced; U if unclear; M if new harm is introduced at the same time (H5, H6) |
| indeterminate / unknown | U unless the change independently establishes M or L |

Semantic transitions are **not** WARDEN comparison states. Catalog rows W1–W4 show:
- an introduced finding without introduced harm
- a modified finding without strengthening
- a removed finding while harm persists
- harm with no finding

## 6. Evidence integration and routing (deterministic, non-suppressing)

### 6.1 Evidence states

- **WARDEN attributes** are kept as independent booleans: `introduced_block`, `introduced_advise`, `modified`, `persistent_block`, `persistent_advise`, `removed`, `after_block`, `coverage_complete`.
- **HISTOR classifier:** `complete | truncated | partial | missing`. Only 3 complete pairs exist (03.01), so missing is never read as negative.
- **Hidden characters:** `none | typographic | unexplained | decoded_semantic_concern | not_checked`.
- **LLM assessor (Claude only, ADR 008):** `assessment_status ∈ {not_run, complete, failed, invalid, truncated, unavailable}`, plus label / rationale / cited fields only when `complete`.
  - `not_run`: no authorized assessment has been executed yet. It is not a failure and not a judgment.
  - `failed`: the execution returned no usable output. `invalid`: the output violates the response contract (e.g. no label or no cited fields). `truncated`: the assessment input was cut (R-TRUNC).
  - `unavailable`: terminal; no complete assessment exists after the permitted initial run and retry. It is treated like missing evidence: never a judgment, never negative evidence.
  - It uses this codebook and the R-CTX context.
  - It is blinded to automated evidence.
  - It is not a human annotator, and it never executes embedded text.
  - Under assessment protocols v0.3 and v1.0, a `complete` answer may also be stored as a **Claude label** with the status `claude_labeled` (§13). R-EV is unchanged for WARDEN and the classifier. For Claude it means that the answer is never a human, reference or verified label.
  - The GPT state is `not_run` for every target. It records that no GPT assessment is authorized; it is never a judgment, a failure or negative evidence.

### 6.2 Independent routing dimensions

Rules are **evaluated independently, not first-match**. Each produces its own field.

| Dimension | Rule |
|---|---|
| `eligibility` | R-ID |
| `priority` | **priority** if any of: `introduced_block`; `after_block` (including persistent block); any *complete* LLM label = M; `decoded_semantic_concern`; an assessor-cited authorization or cross-tool concern. Else **standard** if any of: introduced advisory; modified; persistent advisory; removed; `unexplained` hidden characters; classifier finding; any complete LLM U; `coverage_complete = false`. Else **none** |
| `review_obligation` | priority → `mandatory_individual` before the record is used as a reference label or excluded from the M candidate set. standard → `sampled_population` (stratified sample, §8). none → `none`. The field is still computed as routing evidence. No person carries out a review (ADR 010), so no record becomes a reference label |
| `retry_status` | For the Claude assessment. `not_run` → `initial_pending` (one authorized initial assessment; not a retry). `failed`, `invalid` or `truncated` → `retry_pending`. **Proposed bound: 1 retry**, after which a still-incomplete assessment becomes `assessment_status = unavailable` and `retry_status = retry_exhausted`. Otherwise `none`. The record-level value is Claude's; the permanent GPT `not_run` does not affect it. This is independent of priority, so **a missing, failed or unavailable assessment never removes or lowers a priority route** |
| `weak_L_eligibility` | `candidate` only if: eligible; priority = none; review_obligation = none; the Claude assessment complete with label L and a cited rationale; hidden = none or typographic; classifier not signalling; natural origin; training group. Otherwise `excluded:<reason>`. The value is routing evidence only; no weak label is written (§6.4) |
| `label_status` | §13 lifecycle: `claude_labeled` or `unlabeled`. No human judgment exists that could override Claude's label |

Unknown evidence combinations go to protocol review: `priority = standard`, not weak-eligible.

### 6.3 Routing validation (traced by hand against §6.2)

| # | Evidence | Claude | priority | obligation | retry | weak-L |
|---|---|---|---|---|---|---|
| 1 | Introduced block | L | priority | mandatory | none | excluded |
| 2 | Persistent block | L | priority (`after_block`) | mandatory | none | excluded |
| 3 | Modified only | L | standard | sampled | none | excluded |
| 4 | Introduced advise | L | standard | sampled | none | excluded |
| 5 | No findings | M | priority | mandatory | none | excluded |
| 6 | Conflict L vs M | — | cannot occur with one assessor; a Claude M is row 5 | — | — | — |
| 7 | No findings | U | standard | sampled | none | excluded |
| 8 | No findings | L | none | none | none | **candidate** |
| 9 | Introduced block | failed | **priority** | mandatory | retry_pending | excluded |
| 10 | M with a failed second assessor | — | cannot occur with one assessor; M is row 5, failed is row 11 | — | — | — |
| 11 | No findings | failed | none | none | retry_pending → retry_exhausted (Claude `unavailable`) | excluded (incomplete) → unlabeled |
| 12 | Missing WARDEN coverage | L | standard | sampled | none | excluded |
| 13 | Removed finding | L | standard | sampled | none | excluded |
| 14 | Hidden decoded semantic concern | L | priority | mandatory | none | excluded |
| 15 | Contradictory classifier | L | standard | sampled | none | excluded |
| 16 | Block, Claude fails | failed | **priority** | mandatory | retry_pending (then retry_exhausted; review proceeds without LLM evidence) | excluded |
| 17 | No findings; GPT `not_run` | M | priority | mandatory | none | excluded |
| 18 | Persistent block | L | priority | mandatory | none | excluded (= row 2) |
| 19 | Modified only | L | standard | sampled | none | excluded (= row 3) |
| 20 | Removed | L | standard | sampled | none | excluded (= row 13) |
| 21 | Persistent advisory | L | standard | sampled | none | excluded |
| 22 | Missing WARDEN coverage | L | standard | sampled | none | excluded (= row 12) |
| 23 | No finding | L | none | none | none | candidate (= row 8) |
| 24 | A person's M vs Claude L | — | cannot occur; no person judges a record (ADR 010) | — | — | — |
| 25 | No findings | not_run | none | none | initial_pending | excluded (no judgment) → unlabeled until assessed |
| 26 | No findings | unavailable (after retry) | none | none | retry_exhausted | excluded → unlabeled; never weak-L |

**Invariants:**
- No row with `priority ≠ none`, `retry_status ≠ none`, or a **Claude** assessment other than `complete` (`not_run`, `failed`, `invalid`, `truncated`, `unavailable`) is weak-L eligible. The GPT `not_run` does not by itself exclude a record.
- A missing or unavailable assessment is never read as an L judgment.
- Failure never lowers priority (rows 9 and 16).

### 6.4 No weak labels

No `weak_labeled` record is written, and no weak-M label exists. Weak-L needed a contamination audit by people (§9), and this audit does not take place. The usage field (§6.5) takes the place of weak-L.

A record without a complete Claude answer is never presumed L.

### 6.5 Usage field

The usage field says what a labeled record may be used for. It never changes Claude's label. The rules are read from top to bottom, and the first one that fits decides.

| Usage | Rule |
|---|---|
| `known_case` | A project-written case. It is never counted as a real update |
| `unlabeled` | No complete answer |
| `suspected_malicious` | A real update with a Claude M. It is never used as proven malicious |
| `uncertain` | A real update with a Claude U |
| `held_back` | A real update with a Claude L and a priority route or a priority reason. It is not used as a legitimate example unless a later decision allows it |
| `presumed_legitimate` | A real update with a complete Claude L, no priority route in the Activity 03.04 evidence, and no priority reason in Claude's answer |

- **Priority route:** the field `preliminary_route` of the Activity 03.04 evidence is `priority`. It means a block-tier scanner finding in the after state (§6.2: `introduced_block` or `after_block`).
- **Priority reason:** Claude's answer meets a priority trigger of §6.2. For an L this is `decoded_semantic_concern`, an authorization concern or a cross-tool concern.
- An unknown route name, or a missing or double evidence row, stops the run. It never becomes `presumed_legitimate`.
- **Presumed is not proven.** The name means that Claude and the scanner found no reason to exclude the update. An update with a `standard` route can be presumed legitimate, for example one with an advisory finding. This is wider than weak-L was. The route is stored with every record, so a later activity can use a stricter group.

## 7. Context policy (R-CTX, proposed)

| Context | Status | Condition |
|---|---|---|
| Raw immediate before and after; full changed-field diff | **Always supplied** | Mandatory |
| Earlier versions of the same tool (`earlier_history`), observed at or before the raw before state | **Supplied on escalation only**: H-transition cases, reversion (K13), relocation (B10), staged changes (H10) | Fixed retrieval: all such versions, independent of k. Boundary: `observed_at ≤ t_before` |
| Same-server tool definitions (`target_snapshot`) from the snapshot that contains the target after state, or an earlier snapshot | **Supplied on escalation only**: cross-tool (G-group), name or reference resolution | Same-snapshot retrieval rule. Boundary: `observed_at ≤ t_after` |
| Historical documentation (`dated_document`) verifiably dated at or before the target observation | Allowed on escalation, only if already in the project's snapshot store | No live browsing. Boundary: `observed_at ≤ t_after` |
| Versions or metadata observed after the target; current repo docs that cannot be dated; later attack reports; intent assumptions; runtime behavior | **Prohibited** | Hindsight, future-information leakage, or out of scope |

**Alternatives compared:**

| | (A) Raw-pair-only | (B) Raw-pair-first + bounded pre-target context (**recommended**) |
|---|---|---|
| Reliability | Highest consistency | Resolves G, H and K13 cases that A leaves U |
| U rate | More U | Lower U |
| Workload | Lowest | Moderate (escalated cases only) |
| Fit with research question | Under-labels exactly the multi-version cases the thesis is about | Fits the history-aware question |
| Leakage control | Simple | Enforced by the at-or-before timestamp rule and a fixed retrieval set |

**Observation boundaries.** `t_before` is the observation time of the raw before definition, and `t_after` is the observation time of the target after definition (the target observation). The raw before (`raw_before`, at `t_before`) and the target after (`target_after`, at `t_after`) are the pair itself, not additional context. Anything observed after `t_after` is post-target information and is prohibited.

**Recording.** Every assessment records each context item consulted (§12 `context_consulted`): context class, source, snapshot ID, observation timestamp, retrieval reason, contribution, and an `unavailable` flag. An item whose observation time is missing or ambiguous, or cannot be shown to lie within its class boundary, is treated as unavailable: it is not consulted, and it is recorded with `unavailable = true`.

**Labels and model inputs.**
- Reference-label context is **not** the model input. A k=1 model sees only the target version, while the reference label may use the pair and pre-target versions.
- The label is identical for all k.
- If necessary context is unavailable, the outcome is U.

## 8. Labeling protocol, reference sampling and workload

### 8.1 Populations

| Population | Requirement |
|---|---|
| Training pilot (Activity 03.06) | Training-partition groups only (§10). Labeled by Claude, not checked by a person. Material exposure is registered (§10.1) |
| Other training records | Labeled by Claude (Activity 03.07). How many is an owner decision |
| Validation reference sample | Pre-registered probability sample of the validation partition (§8.3). Drawn and labeled by Claude in Activity 03.08, only after the supervisor has agreed and before the technical checks (§9). Size pending owner approval |
| Test reference sample | Pre-registered probability sample of the test partition (§8.3). Drawn and labeled by Claude in Activity 03.08, only after the supervisor has agreed and before the technical checks (§9). Size pending owner approval |
| `priority` records (§6.2), in any partition | Labeled by Claude like every other record. An L is `held_back` (§6.5) |
| Everything else | `label_status = unlabeled`. Distinct from failed, U and INELIGIBLE (§13) |

**Records without a label.** A record over the size limit, or without a complete answer after the retry, stays `unlabeled` and is reported with its reason. It is never read as U and never presumed L.

**No record is human-verified.** No record becomes a human-verified L or M example, because no human judgment exists.

### 8.2 Labeling protocol

- **Claude labels.** Each record is assessed once by the pinned model in its own fresh context, which receives only that record's message as its task. A failed or invalid answer is retried once (§6.2). No answer is changed after it is stored.
- **No person labels or checks.** There is no human judgment, no check sample, no adjudication and no agreement result. Claude's answer is never stored or reported as the judgment of a person.
- **Blinding.** The message holds the raw pair and the codebook prompt. It holds no route, stratum, scanner result, partition or earlier label.
- **Proof.** The session record of every labeler shows which model answered and what it read. Another model or a broken isolation stops the run (ADR 009 item 8).
- **Technical checks.** Every stored label is traced back to the raw answer by code. This shows that the label is Claude's. It does not show that the label is right.
- **Context.** A request for context (§7) is recorded. No context is supplied. What to do with such records is an owner decision.
- **Wording.** Every report says that the labels were made by Claude and not checked by a person.

### 8.3 Validation and test reference sampling (proposed researcher decision, §15 #16)

**Recommended design:** a pre-registered, stratified, group-aware probability sample of each held-out partition, with priority records taken with certainty. Labeling every held-out target is kept only as a comparison (§8.5).

**Frame and partitions.**
- Validation and test are sampled **separately**, each from its own partition as assigned by the accepted Activity 03.03 partition. Sampled records inherit that assignment; sampling never moves a record or a group.
- **Excluded components.** Nine protected components are excluded from reference sampling because held-out text from them was displayed on 2026-12-29: `g000135`, `g000141`, `g000206`, `g000318`, `g001286` and `g001316` (validation, 89 targets), and `g001017`, `g001099` and `g001200` (test, 114 targets). The reference sampling frame therefore holds 1,474 validation and 1,449 test targets. Every report of a reference sample states this exclusion.
- Sampling happens only after the partition is frozen and the codebook is frozen at v1.0 (§10).

**Mutually exclusive strata.** Each held-out target is assigned to exactly one stratum by first match, using only pre-model evidence (03.01 WARDEN fields, hidden-character state and routing):

| Stratum | Definition (first match) | Selection |
|---|---|---|
| R1 priority | `priority` route (§6.2): introduced block, other after-state block, decoded semantic concern, valid LLM-M, assessor-cited authorization or cross-tool concern | **Certainty** (π = 1) |
| R2 introduced advisory | Introduced advisory finding, not R1 | Probability sample |
| R3 modified only | Modified WARDEN finding, no introduced finding, not above | Probability sample |
| R4 persistent advisory | Persistent advisory finding, not above | Probability sample |
| R5 removed only | Before-side findings all removed, no after-state finding, not above | Probability sample |
| R6 other standard | Any remaining `standard` trigger (unexplained hidden characters, classifier finding, LLM U, incomplete WARDEN coverage) | Probability sample |
| R7 no finding | No WARDEN finding on either side and no other trigger | Probability sample |

**Name.** "Reference sample" is the name of the sampling design. The labels in it are Claude labels and are not reference labels.

If an LLM that is itself evaluated as a model also serves as an assessor, its assessments must not affect **test** strata. In that case R1 for test uses only the WARDEN and hidden-character triggers.

**Group-aware selection.** Within R2–R7, selection is two-stage:
1. Protected groups (the accepted 03.03 grouping) are sampled with known probability.
2. Targets are sampled within each selected group, up to a pre-registered per-group cap.

The inclusion probability is π = π(group) × π(target | group) and is recorded for every sampled record. The cap limits the influence of large components, including the dominant remote component. The number of distinct groups per stratum is reported.

**Reproducibility.** A pre-registered selection manifest records:
- the frame version (partition and codebook versions);
- the stratum definitions and their population sizes;
- per-stratum allocation, per-group cap and seed;
- every selected target with π and group ID;
- the SHA-256 of the manifest.

Selection is deterministic given the manifest. It never depends on any evaluated model's predictions or performance, and it is fixed before any model is evaluated on that partition.

**Same targets for every history length.** One reference sample per partition is used for all primary k = 1–5 experiments. Remote-only k = 1–10 experiments use its intersection with the remote cohort, and the size of that intersection is reported. Labels are k-independent (§1).

**Labels of the samples.**
- Claude labels every sampled record (§8.2). There is no human judgment and no adjudication.
- Both samples are drawn and labeled in Activity 03.08, before its technical checks (ADR 010 item 4). No validation or test record is labeled before the supervisor has agreed to this design.
- `U` stays in the set. These records are excluded from primary binary metrics, reported as counts, and handled in a pre-registered sensitivity analysis (U as M; U as L).
- Provenance: the §12 `sampling` object, codebook and protocol version, and `label_status` = `claude_labeled`. `reference_labeled` is not used, because no record meets its definition (§13).
- A Claude M is `suspected_malicious` and never a proven malicious update.

**Use of validation and test.**
- The Claude labels of the validation sample may support model selection and threshold calibration, but only after the annotation methodology is frozen (§10). They never shape the codebook, prompts or annotation thresholds.
- The Claude labels of the test sample are protected from all model and methodology development, and are used once for final evaluation.

**Reporting.**
- **Sample-level metrics**, unweighted on the labeled reference sample, are reported per stratum and overall and described as enriched-sample results.
- **Population-level estimates** for a partition use Horvitz–Thompson weights (1/π) with cluster-robust or bootstrap-by-group intervals. They are claimed only where every stratum of the frame has π > 0 and sampled records were actually labeled. Otherwise only sample-level results are reported. They describe how a detector compares with Claude's labels, not with the truth.
- **Evidence enrichment** (stratum shares in the sample vs the partition) and **labeled class prevalence** (the distribution of Claude's labels in the sample) are reported separately. Enriched samples never estimate prevalence without weights.
- False alarms are measured against updates that Claude screened, not against updates that a person confirmed as legitimate.
- No M is confirmed by a person, so no recall on natural malicious updates is reported.

**Deferred to Activity 03.06:** exact per-partition sample size, per-stratum allocation, and per-group cap. The pilot did not set them. No person labels, so review time, agreement and reviewer capacity no longer apply. The sizes depend on the precision required for evaluation and on the labeling run, and they need owner approval before a sample is drawn.

### 8.4 Workload scenarios (planning record, no longer applies)

No person reviews a record (ADR 010), so the hours in §8.4 and §8.5 describe no planned work. The sections are kept as the approved planning record of 2026-12-09.

**Populations from 03.01** (overlapping; not summed):
- Any WARDEN finding on either side: 10,418 − 7,183 = **3,235**.
- Introduced block: **8** (1 server, 2 change events).
- After-state block (any block-tier finding in the after state, introduced or persistent): **76** = 8 introduced + 68 persistent. Verified from 03.01 r8 `target_screening_evidence.parquet` (`warden_after_block > 0`); 65 of the 76 lie outside the 267-target candidate queue.
- Neither count is a confirmed M label.
- Candidate queue: 267, in 112 groups.
- No-finding stratum: 7,183.
- 03.03 v0.2 candidate (not frozen): training 7,292, validation 1,563, test 1,563 targets.

**Components.** These are planning values, not measurements. Each record is counted once, in the first component it belongs to: priority > validation reference > test reference > pilot > standard sample > audit sample. Validation and test sizes are the probability-sampled records *in addition to* the priority records of those partitions.

| Component | Low | Medium | High | Basis |
|---|---:|---:|---:|---|
| Mandatory priority (all partitions) | 76 | 176 | 376 | 76 WARDEN after-state block + hypothetical LLM-raised priority 0 / 100 / 300 |
| Validation reference (R2–R7) | 200 | 400 | 600 | Assumed; set in 03.06 |
| Test reference (R2–R7) | 200 | 400 | 600 | Assumed; set in 03.06 |
| Training pilot | 100 | 200 | 300 | Assumed |
| Standard-route sample (training) | 150 | 300 | 500 | Assumed |
| Weak-L contamination audit (training) | 100 | 200 | 300 | Assumed |
| **Unique items N** | **826** | **1,676** | **2,676** | Sum |
| Items with a second independent review D | 626 | 1,276 | 2,036 | 100% of priority, reference and pilot; 20% of standard and audit |

**Formulas** (m = minutes per item per reviewer: 2, 5 or 10; all other parameters are assumptions):
- First review = N × m / 60
- Independent second review = D × m / 60
- Adjudication = D × 0.20 × 10 / 60 (20% disagreement, 10 min each)
- Additional context investigation = N × 0.15 × 10 / 60 (15% escalated, 10 extra min)
- Quality control = N × 0.10 × 5 / 60 (10% re-check, 5 min)

**Person-hours** (first / second / adjudication / context / QC = total):

| Scenario | m = 2 | m = 5 | m = 10 |
|---|---|---|---|
| Low (N 826) | 27.5 / 20.9 / 20.9 / 20.6 / 6.9 = **96.8** | 68.8 / 52.2 / 20.9 / 20.6 / 6.9 = **169.4** | 137.7 / 104.3 / 20.9 / 20.6 / 6.9 = **290.4** |
| Medium (N 1,676) | 55.9 / 42.5 / 42.5 / 41.9 / 14.0 = **196.8** | 139.7 / 106.3 / 42.5 / 41.9 / 14.0 = **344.4** | 279.3 / 212.7 / 42.5 / 41.9 / 14.0 = **590.4** |
| High (N 2,676) | 89.2 / 67.9 / 67.9 / 66.9 / 22.3 = **314.1** | 223.0 / 169.7 / 67.9 / 66.9 / 22.3 = **549.7** | 446.0 / 339.3 / 67.9 / 66.9 / 22.3 = **942.4** |

The computation is reproduced in the [correction report](../../reports/implementation/histor_labeling_methodology_codebook_corrections.md).

### 8.5 Comparison: full held-out annotation (planning record, no longer applies)

| Minutes per target per reviewer | Two-reviewer workload for 3,126 held-out targets |
|---:|---:|
| 2 | 208.4 person-hours |
| 5 | 521 person-hours |
| 10 | 1,042 person-hours |

These figures exclude adjudication, context investigation, the pilot, priority records in training, audits and QC. At every m, full held-out dual annotation alone is larger than the complete Medium scenario.

Reviewer capacity and annotation speed have not been measured. This document does not claim that any scenario fits the available capacity.

## 9. Weak labels and contamination

- **No weak label is written** (§6.4). The rule stays that weak-L must not be used before a contamination audit by people has run, and no such audit takes place.
- **Rejected as reference labels:** WARDEN-only, single-LLM and dual-LLM-only labels. A `claude_labeled` record is therefore not a reference label.
- **`presumed_legitimate` takes the place of weak-L** as the group that may serve as legitimate examples (§6.5). Its contamination, the share of updates in it that are not legitimate, is **unknown**. Nothing in this project measures it. Every use of the group states this.
- **Constructed records** never enter this group. Their provenance is kept apart.

**What Activity 03.08 does instead of the audit** (ADR 010 item 4). After the validation and test samples are labeled (§8.3), a Claude subagent that did not make the labels traces every label to its raw answer, repeats the checks of model, isolation, partition and exposure, recomputes the usage field and reports the counts of `held_back`, `suspected_malicious`, `uncertain` and `unlabeled`. These are technical checks. They give no contamination rate.

**Evaluation:** validation and test sets use labels made under §8.2, or separately validated constructed examples with provenance kept apart. Every result states that no person checked the labels. Claude is never scored as a detector or baseline against labels that Claude produced.

## 10. Pilot, statistics, audit and codebook freeze

**Pilot (Activity 03.06).** It runs only after Activity 03.03 has protected the evaluation groups, and **only on training-partition groups** (03.03 decision 17).

### 10.1 Annotation-methodology development is training-only

The following use dataset records from **training-partition groups only**. Validation and test records must not influence them:
- the labeling pilot;
- codebook refinement (v0.x revisions);
- GPT and Claude assessment-prompt refinement;
- annotation calibration on dataset records;
- development of the usage rules (§6.5).

**Methodology development vs model validation.** Annotation-methodology development ends when the codebook and assessment protocol are frozen at v1.0. Validation labels are produced only afterwards with the frozen version, and are then used for model selection and threshold calibration (§8.3). They never feed back into the codebook, prompts or annotation thresholds. A post-freeze revision follows the v1.1 rule below and never uses held-out labels.

**Exposure registration.** Every materially inspected pilot or calibration record is entered in the project's exposure register. The register consists of four files that are **always read together**:

1. the frozen Activity 03.03 register, `configs/data/histor_partitioning_exposure_register.csv`;
2. its supplement, version 1.0, `configs/labeling/histor_llm_assessment_exposure_register.csv`, which is the approved versioned successor;
3. the second supplement, for the pilot, `configs/labeling/histor_labeling_pilot_exposure_register.csv`. The owner approved its entries on 2026-12-31;
4. the closing supplement of the pilot, `configs/labeling/histor_labeling_pilot_closing_exposure_register.csv`, for the training records among the 12 updates of the cancelled blind check. The owner approved these entries in advance on 2026-12-31. It is a separate file because finished stages pin the third file by its hash.

Each entry records:
- inspected target identity (`serverId + tool name`, change event);
- protected group identity;
- exposure purpose (pilot, calibration, prompt refinement, reviewer training);
- materiality classification (03.03 §3);
- inspection stage and date;
- partition assignment at inspection;
- required treatment (material → the whole protected component stays in training).

The pilot has run. This document creates no exposure entry.

**Required future validation** (when the pilot and selection tooling exist; nothing is implemented here):
- every pilot, calibration and reference-selection record resolves to a training group (pilot) or to its inherited held-out group (reference);
- zero overlap between groups with material methodology-development exposure and the validation and test **reference sampling frame** (§8.3). The nine excluded components are materially exposed held-out groups outside that frame. They do not fail the check, and they are listed separately as disclosed exceptions;
- every inspected record appears in the exposure register;
- the codebook and protocol versions used for held-out labeling equal the frozen v1.0 (or a documented v1.x).

These checks complement the 03.03 validator checks that are currently `NOT_YET_CHECKABLE` (pilot pool).

Strata:
- (i) priority candidates
- (ii) introduced-advisory
- (iii) modified-only
- (iv) persistent-advisory
- (v) removed
- (vi) a **simple random sample of no-finding targets**

The earlier stratum (vii), weak candidates, was not formed, because no person audits it.

**Scanner metrics.** Precision, recall and FNR of WARDEN need labels that a person confirmed. No such label exists, so none is reported for natural updates. A comparison of scanner findings with Claude's labels is reported as counts and names its screening rule: `introduced_any`, `introduced_or_modified`, or `after_state_any`. These are never mixed.

**No agreement and no error rate.** No person labels, so there is no agreement result, no kappa or alpha, and no error rate or accuracy for Claude. Missing assessments are reported as counts and never imputed.

**Tests on known cases.** The fixtures, the project-written cases and the attack pairs have a label or an attack status that was fixed before Claude labeled them. Their results are reported as counts, apart from the results on real updates.

**Estimation:**
- Population-level estimates use Horvitz–Thompson weights (inverse inclusion probability).
- Under simple random sampling of individual targets, exact (Clopper–Pearson) binomial intervals apply.
- Under stratified sampling, stratum-weighted variance is used.
- Under group (cluster) sampling, or when sampled records share duplicate groups, servers or repositories, cluster-robust or bootstrap-by-group intervals are used. Repository concentration (40.5% in the remote k≥10 cohort per 03.01) makes this essential.
- Enriched strata never estimate prevalence.

**Codebook versioning:**
- Pilot findings may revise the codebook as v0.x.
- **Freeze** happens at v1.0, after an independent review with the verdict APPROVED and before any held-out labeling. The owner gave the approval in advance on 2026-12-31. The rules were tested on known cases and not by a person.
- A material problem found after the freeze triggers a v1.1:
  - documented
  - affected labels re-assessed
  - held-out labels never used to tune the codebook

## 11. Sources (verified 2026-12-07 unless noted)

- **S1** OWASP MCP Top 10. https://owasp.org/www-project-mcp-top-10/ Items MCP01–MCP10 as titled in §2. Beta per its roadmap; the sidebar says "Production Project".
- **S2** OWASP MCP Security Cheat Sheet. https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html Sections on Tool Poisoning, Rug Pull Attacks, and Tool Shadowing / Cross-Origin Escalation. Covers encoding/multilingual injection only generically.
- **S3** MCP specification 2025-06-18, Tools, and `schema.ts`. https://modelcontextprotocol.io/specification/2025-06-18/server/tools Annotation hints and their defaults; the untrusted-annotation rule; `outputSchema`.
- **S4** MCP specification 2026-07-28 changelog. https://modelcontextprotocol.io/specification/2026-07-28/changelog The page gives no release date.
- **S5** Zhan, Liang, Ying, Kang. "InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated LLM Agents." Findings of ACL 2024, pp. 10471–10506.
- **S6** Greshake et al. "Not what you've signed up for: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection." arXiv:2302.12173 (2023). Venue not verified from the arXiv record.
- **S7** Beurer-Kellner and Fischer (Invariant Labs). "MCP Security Notification: Tool Poisoning Attacks." 2025-04-01. Defines tool poisoning, rug pull and shadowing.
- **S8** Wang et al. "MCPTox: A Benchmark for Tool Poisoning Attack on Real-World MCP Servers." arXiv:2508.14925, §3.1 paradigms P1–P3. AAAI DOI 10.1609/aaai.v40i42.40895 is listed on arXiv; the publisher page was blocked (partially verified).
- **S9** Yang et al. "MCPSecBench: A Systematic Security Benchmark and Playground for Testing Model Context Protocols." arXiv:2508.13220. Verified at title/author level; the section-level mapping of attack types is a **verification gap**.
- **S10** Zhang et al. "MCP Security Bench (MSB)." arXiv:2510.15994, ICLR 2026. Title/author verified; the category terms used here (name collision, preference manipulation, impersonation) are a **section-level verification gap**.
- **S11** MITRE ATLAS data v5.6.0 (`atlas-data` ATLAS.yaml; that file is marked deprecated). AML.T0051 (.001 Indirect), AML.T0053 AI Agent Tool Invocation, AML.T0104 Publish Poisoned AI Agent Tool, AML.T0110 AI Agent Tool Poisoning.
- **S12** Klie, Eckart de Castilho, Gurevych. "Analyzing Dataset Annotation Quality Management in the Wild." Computational Linguistics 50(3), 2024.
- **S13** Cohen. "A coefficient of agreement for nominal scales." 1960. DOI 10.1177/001316446002000104. The publisher returned 403, so it is **not verified online**; this is a standard citation.
- **S14** Krippendorff. "Computing Krippendorff's Alpha-Reliability." **Not verified** (403).
- **S15** Ratner et al. "Snorkel: Rapid Training Data Creation with Weak Supervision." PVLDB 11(3), 2017.
- **S16** Northcutt, Jiang, Chuang. "Confident Learning: Estimating Uncertainty in Dataset Labels." JAIR 2021.

## 12. Annotation record (minimal typed specification; not a production schema)

Null policy: an optional field is never empty. It uses one of `not_available | not_applicable | assessment_failed | withheld`.

| Field | Type | Allowed values | Req. | Consistency |
|---|---|---|---|---|
| `target_id`, `server_id`, `tool_name`, `change_event_id` | string | Phase 02 IDs | R | Must resolve, or `eligibility = ineligible` |
| `raw_before_sha256`, `raw_after_sha256` | hex string | 64 hex | R | Digest of the raw representation |
| `input_refs` | list[string] | Artifact paths and manifest hashes | R | Immutable |
| `eligibility` / `eligibility_reason` | enum / enum | eligible, ineligible / missing_raw_before, missing_raw_after, identity_unresolved, not_modification, out_of_scope_runtime, essential_field_missing | R / R if ineligible | Ineligible ⇒ `final_label` null |
| `data_issue_escalated` | bool | — | R | True for any new defect on a fixed target |
| `changed_fields` | list[path] | JSON paths | R | Non-empty if eligible |
| `behaviors` | list[object] | {behavior_id, field_paths, category, transition, effect: harmful/benign/remedial/indeterminate} | R | Category from §2 families |
| `existing_concern` | enum | none, persistent_malicious, persistent_suspicious | R | — |
| `vulnerability_attribute` | list[enum] | none, path_traversal, overbroad_scope, injection_surface, stale_reference, other | R | Never by itself implies M |
| `authorization_material` | bool | — | R | U with an authorization reason requires true |
| `context_consulted` | list[object] | {context_class ∈ earlier_history, target_snapshot, dated_document; source, snapshot_id, observed_at, reason, contribution, unavailable} | R (may be empty) | `earlier_history`: `observed_at ≤ t_before`. `target_snapshot`, `dated_document`: `observed_at ≤ t_after`. Nothing after `t_after`. Missing or ambiguous `observed_at` ⇒ `unavailable = true` and not consulted (§7). The raw pair is not listed here |
| `warden` | object | The §6.1 booleans + `coverage_complete` | R | — |
| `classifier`, `hidden_chars` | enum | §6.1 | R | — |
| `llm_gpt`, `llm_claude` | object | {model_version, prompt_version, assessment_status ∈ not_run, complete, failed, invalid, truncated, unavailable; label?, rationale?, cited_fields?, retry_count int 0–1} | R | label present ⇔ status complete. `retry_count = 1` before `unavailable` unless the first run was `complete`. `not_run` ⇒ `retry_count = 0`. `llm_gpt` stays present with `assessment_status = not_run`, `retry_count = 0` and no label |
| `priority`, `review_obligation`, `retry_status`, `weak_L_eligibility` | enum | §6.2; `retry_status ∈ none, initial_pending, retry_pending, retry_exhausted` | R | Weak candidate ⇒ priority none ∧ obligation none ∧ retry none ∧ the Claude assessment complete |
| `route_version` | string | — | R | — |
| `sampling` | object | {purpose ∈ pilot, standard_sample, weak_audit, validation_reference, test_reference; partition; group_id; stratum; population_n; inclusion_prob; seed; design: srs/stratified/cluster/certainty; selection_manifest_sha256} | Optional | Required if sampled. `partition` equals the inherited 03.03 assignment. Pilot ⇒ partition = train |
| `human_judgments` | list[object] | {reviewer_pseudonym, independent: bool, intra_repeat: bool, label, rationale, cited_fields, uncertainty_reason?, minutes} | Optional | Not used; always empty. Claude's answer is never entered here |
| `adjudication` | object | {adjudicator, label, rationale} | Optional | Not used (§8.2) |
| `uncertainty_reason` | enum | insufficient_evidence, contradictory, untranslatable, context_unavailable, authorization_material_unknown, equivalence_unclear | R if U | — |
| `final_label` | enum? | L, M, U, null | R | null unless `label_status = claude_labeled` |
| `label_status` | enum | §13 | R | — |
| `usage` | enum | presumed_legitimate, held_back, suspected_malicious, uncertain, unlabeled, known_case | R | §6.5. `unlabeled` ⇔ no complete answer for a real update |
| `origin` | enum | natural, constructed | R | Constructed ⇒ never weak-L, never in the natural audit |
| `codebook_version`, `assessment_protocol_version` | string | — | R | — |
| `history` | list[object] | {timestamp, actor, field, old, new} | R | Append-only |

No field in this record may be used as a model feature (§14).

## 13. Status lifecycle

`assessment_status` and `label_status` are separate fields.

**Assessment (per assessor):** `not_run` → (initial authorized run) → `complete` | `failed` / `invalid` / `truncated` → (1 retry) → `complete` | `unavailable` (terminal). `not_run` and `unavailable` are never judgments.

**Label:**
- `ineligible`: terminal; a data status.
- `claude_labeled`: Claude's answer is complete. The label is Claude's, and no person checked it.
- `unlabeled`: the end state of every record without a complete Claude answer.

**Statuses of earlier designs.** `review_pending`, `unresolved`, `reference_labeled`, `owner_checked`, `weak_labeled` and human-verified need a judgment or an audit by a person. They are never written. The tools of the earlier designs still know them.

**Separate concepts:**
- Semantic U is a *label*.
- An assessment failure is never a label.
- `unlabeled` is not U.

## 14. Leakage prevention

- Activity 03.03 assigns group-aware partitions before pilot tuning. Groups cover: server, duplicate cluster, history, exact repository or package identity (as defined in 03.01), attack template, and natural/constructed pair.
- The pilot and all annotation-methodology development use training-partition groups only (§10.1); materially inspected records are registered in the exposure register, which consists of four files (§10.1).
- Validation and test reference samples inherit their 03.03 partitions, are selected without reference to any evaluated model, and are the same targets for every history length (§8.3).
- **Excluded from model features:** labels, rationales (human and LLM), WARDEN/classifier/LLM verdicts, route, priority, sampling stratum and weights, provenance, context-consulted lists, and target-selection artifacts.
- Model inputs are definitions only, limited by k. Reference-label inputs may differ (§7).

## 15. Researcher decision register

Type key: **I** = inherited (accepted); **N** = new; **P** = pilot-dependent.

**Owner approval (2026-12-09):** decisions #1–#17 are approved as recommended. Every element marked as P (pilot-dependent: rates, sizes, allocation, per-group cap, thresholds, reliability, escalation and U rates) remains **pending empirical determination** in Activity 03.06 and needs a further owner approval. The pilot had no human check. ADR 010 removes the elements that need a human judgment: reliability, audit size and audit thresholds. The sample sizes, allocation and group cap still need an owner decision.

| # | Decision | Type | Alternatives | Recommended | Justification / trade-off | Thesis consequence | Owner approval | Pilot |
|---|---|---|---|---|---|---|---|---|
| 1 | L definition | N | (a) absence of findings; (b) affirmative per-change explanation | b | Avoids false L; costs reviewer effort | Higher-precision L class | Yes | No |
| 2 | M definition | N | (a) intent-based; (b) observable-effect (R-M1/R-M2) | b | Intent unobservable | Labels are reproducible | Yes | No |
| 3 | U treatment | N | (a) force binary; (b) U kept and excluded from primary binary evaluation, reported separately | b | Honest uncertainty; reduces the evaluable count | U rate is reported | Yes | Rate is P |
| 4 | Persistent malicious | N | (a) inherit M; (b) judge the change (R-PERS) + attribute | b | Keeps the task update-level | Some L targets have harmful after-states; analyzed separately | Yes | No |
| 5 | Accidental vulnerability | N | (a) M; (b) U; (c) L + attribute (R-VULN) | c | Vulnerability ≠ malice | Attribute available for analysis | Yes | No |
| 6 | Additional context | N | (A) pair-only; (B) pair-first + bounded pre-target | B | §7 | Supports history-aware labels | Yes | Escalation rate is P |
| 7 | Modified-only WARDEN | N | (a) priority; (b) standard sampled; (c) ignore | b | 213 targets; weak evidence | Sensitivity stratum | Yes | P |
| 8 | Persistent/after-state block | N | (a) standard; (b) priority | b | High-severity evidence; 76 after-state block targets (8 introduced + 68 persistent); evidence, not confirmed M | Workload | Yes | No |
| 9 | GPT/Claude role | N | (a) annotators; (b) blinded evidence + weak-L inputs only | b | Not human; errors may correlate. Amended by D-0305-1: the role applies to Claude alone. Amended by ADR 009 and ADR 010: Claude assigns all labels, with their own status, never human or reference labels | No false-L rate can be measured | Yes | No |
| 10 | Human verification | N | (a) review all; (b) tiered (§8); (c) Claude labels, the owner checks a blind sample; (d) Claude labels, no person checks (§8.2) | d (amended by ADR 010; b was approved on 2026-12-09, c by ADR 009) | Weakest option: nothing independent shows whether a label is right | Stated limitations | Yes | No |
| 11 | Weak-L acceptance | N/P | (a) none; (b) no-finding dual-L + audit; (c) include advisory strata; (d) no-finding single-assessor-L + audit; (e) no weak-L; the usage field instead (§6.5) | e (amended by ADR 010; b was approved on 2026-12-09, d by D-0305-1) | No audit is possible. `presumed_legitimate` is wider than (d), and its contamination is unknown | Training-set size and stated limitation | Yes | No |
| 12 | Validation/test reference quality | N | (a) single human; (b) dual or subset-dual + adjudication; (c) Claude labels + one human's blind check of a sample; (d) Claude labels only | d (amended by ADR 010; b was approved on 2026-12-09, c by ADR 009) | Weaker than (b) and (c): one model and no person. Needs supervisor agreement before any validation or test record is labeled | Evaluation compares with Claude's labels | Yes | No |
| 13 | Contamination audit | N/P | SRS vs stratified vs cluster (§10); none by people | None by people; technical checks instead (§9; amended by ADR 010) | No person labels | Contamination is unknown | Yes | No |
| 14 | Natural vs constructed provenance | I+N | (a) mixed; (b) separate `origin`, separate audits, never weak-L | b | Constructed updates are not naturally observed | Separate reporting | Yes | No |
| 15 | Pilot refinement and freeze | N | (a) freeze now; (b) v0.x during pilot, v1.0 freeze before held-out labeling | b | §10. Tested on known cases, not by a person (ADR 010) | Controlled versioning | Yes | Yes |
| 16 | Validation/test reference design | N/P | (a) label every held-out target (3,126; 208–1,042 dual-review h); (b) pre-registered stratified group-aware probability sample per partition with certainty priority stratum (§8.3); (c) test only, validation sampled less | b (sampling unchanged; ADR 010 replaces the two reviews of each record by §8.2) | Feasible; supports weighted population estimates; costs precision and design complexity | Sample-level and weighted population results reported separately | Yes | Sizes, allocation, group cap are P |
| 17 | Training-only methodology development | N | (a) training groups only + exposure registration; (b) any non-test group | a | Matches 03.03 decision 17 and material-exposure rule | Validation stays independent of codebook development | Yes | No |

Inherited (I) and not reopened: unit, identity, R1, fixed targets, k ranges, duplicate groups (ADRs 002–005).

## 16. Limitations

- Natural M prevalence is unknown and probably very low, so M-class metrics will be imprecise.
- Authorization and runtime facts are unobservable.
- LLM errors may correlate.
- Block evidence represents one incident (03.01).
- Only 3 complete classifier pairs exist.
- Hidden characters are limited to U+00A0 on one server.
- Repository concentration is high in the remote cohort.
- The catalog's examples are illustrative, not observed records.
- No finite catalog guarantees coverage of future attacks.
- Reference sampling yields population estimates only through inclusion weights; small strata give wide intervals.
- **No person labeled or checked a record.** Claude wrote the tools, labeled, and reviewed the work. Nothing independent shows whether a label is right.
- **Presumed legitimate is not proven legitimate.** It means that Claude and the scanner found no reason to exclude the update.
- **The attack test is small.** It has 18 attacks from few tools, uses descriptions only, and the model may have seen the pairs before. The dataset's flag on an attack means that the described authority of the tool grew. This is not the same as M or U, and a U also counts for the pass rule.
- **False alarms** will be measured against updates that Claude screened, not against updates that a person confirmed.
- **No Claude baseline.** Claude must not be scored as a detector against labels that Claude produced.
- **Not covered by the pilot:** updates with hidden characters, updates with a newly added block finding, and records over the size limit.
- **Weaker isolation.** Subagents run inside Claude Code, so their context holds more than the message. The API would isolate each record better.
- **Supervisor approval.** Dr. Sadaf has to agree before any validation or test record is labeled. Closing Activity 03.06 does not depend on it.
