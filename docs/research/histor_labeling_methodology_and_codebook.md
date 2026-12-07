# Activity 03.02 — Provisional HISTOR Labeling Methodology and Codebook v0.2

**Status:** PROVISIONAL_DRAFT v0.2. This version corrects the [independent review](../../reports/reviews/histor_labeling_methodology_codebook_independent_review.md) of v0.1 (`f93e4b5`, REQUIRES_CORRECTIONS, REV-0302-001 to 013). It is not researcher-approved and does not authorize annotation. It needs a fresh independent re-review.

**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.02 — Labeling Methodology and Codebook.

**Dependency (2026-12-07):** Activity 03.01 is still `VERIFICATION_INCOMPLETE`. Its correction commit `e2822ef` has not been re-reviewed and has no owner acceptance. This document does not formally start or complete Activity 03.02.

**Scope of this draft:** no labels, partitions, scans, LLM assessments, pilot samples or attack records were produced.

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
- **GPT and Claude**, each separately: `assessment_status ∈ {complete, failed, invalid, truncated, not_run}`, plus label / rationale / cited fields when complete.
  - Both use this codebook and the R-CTX context.
  - Each is blinded to the other and to automated evidence.
  - They are not human annotators, and they never execute embedded text.

### 6.2 Independent routing dimensions

Rules are **evaluated independently, not first-match**. Each produces its own field.

| Dimension | Rule |
|---|---|
| `eligibility` | R-ID |
| `priority` | **priority** if any of: `introduced_block`; `after_block` (including persistent block); any *complete* LLM label = M; `decoded_semantic_concern`; an assessor-cited authorization or cross-tool concern; GPT/Claude L-vs-M conflict. Else **standard** if any of: introduced advisory; modified; persistent advisory; removed; `unexplained` hidden characters; classifier finding; any complete LLM U; L/U disagreement; `coverage_complete = false`. Else **none** |
| `review_obligation` | priority → `mandatory_individual` before the record is used as a reference label or excluded from the M candidate set. standard → `sampled_population` (stratified sample, §8). none → `none` |
| `retry_status` | Any failed, invalid or truncated LLM assessment → `retry_pending`. **Proposed bound: 1 retry**, then `retry_exhausted`. This is independent of priority, so **a failure never removes a priority route** |
| `weak_L_eligibility` | `candidate` only if: eligible; priority = none; review_obligation = none; both LLMs complete with label L and cited rationale; hidden = none or typographic; classifier not signalling; natural origin; training group. Otherwise `excluded:<reason>` |
| `label_status` | §13 lifecycle. A human reference judgment always overrides automated agreement as the reference label, and the disagreement is recorded for shared-error metrics |

Unknown evidence combinations go to protocol review: `priority = standard`, not weak-eligible.

### 6.3 Routing validation (traced by hand against §6.2)

| # | Evidence | GPT | Claude | priority | obligation | retry | weak-L |
|---|---|---|---|---|---|---|---|
| 1 | Introduced block | L | L | priority | mandatory | none | excluded |
| 2 | Persistent block | L | L | priority (`after_block`) | mandatory | none | excluded |
| 3 | Modified only | L | L | standard | sampled | none | excluded |
| 4 | Introduced advise | L | L | standard | sampled | none | excluded |
| 5 | No findings | M | M | priority | mandatory | none | excluded |
| 6 | No findings | L | M | priority (conflict) | mandatory | none | excluded |
| 7 | No findings | L | U | standard | sampled | none | excluded |
| 8 | No findings | L | L | none | none | none | **candidate** |
| 9 | Introduced block | M | failed | **priority** | mandatory | retry_pending | excluded |
| 10 | No findings | M | failed | **priority** (valid M) | mandatory | retry_pending | excluded |
| 11 | No findings | L | failed | none | none | retry_pending → exhausted | excluded (incomplete) → unlabeled |
| 12 | Missing WARDEN coverage | L | L | standard | sampled | none | excluded |
| 13 | Removed finding | L | L | standard | sampled | none | excluded |
| 14 | Hidden decoded semantic concern | L | L | priority | mandatory | none | excluded |
| 15 | Contradictory classifier | L | L | standard | sampled | none | excluded |
| 16 | Block, both LLMs fail | failed | failed | **priority** | mandatory | retry_pending | excluded |
| 17 | No findings | M | missing | priority | mandatory | retry_pending | excluded |
| 18 | Persistent block | L | L | priority | mandatory | none | excluded (= row 2) |
| 19 | Modified only | L | L | standard | sampled | none | excluded (= row 3) |
| 20 | Removed | L | L | standard | sampled | none | excluded (= row 13) |
| 21 | Persistent advisory | L | L | standard | sampled | none | excluded |
| 22 | Missing WARDEN coverage | L | L | standard | sampled | none | excluded (= row 12) |
| 23 | No finding | L | L | none | none | none | candidate (= row 8) |
| 24 | Human reference M vs automated L/L | — | — | (as computed) | — | — | Reference label = human M; record kept in the shared-error and contamination metrics |

**Invariants:**
- No row with `priority ≠ none`, `retry_status ≠ none` or incomplete assessments is weak-L eligible.
- Failure never lowers priority (rows 9, 10, 16, 17).

### 6.4 Weak-label policy for advisory and removed strata (proposed)

**Initial policy (conservative):** persistent-advisory, removed-finding, modified-only and introduced-advisory records are **excluded** from weak-L.
- They remain `unlabeled` unless sampled and human-reviewed.
- Unsampled records are never presumed L.

**Alternative (not recommended initially):** admit a stratum such as persistent-advisory under a stratum-specific, pilot-validated and audited policy. This is allowed only if the pilot shows its human-M rate is not above the no-finding stratum's rate within pre-registered bounds.

No weak-M labels exist.

## 7. Context policy (R-CTX, proposed)

| Context | Status | Condition |
|---|---|---|
| Raw immediate before and after; full changed-field diff | **Always supplied** | Mandatory |
| Earlier versions of the same tool, observed at or before the target's before state | **Supplied on escalation only**: H-transition cases, reversion (K13), relocation (B10), staged changes (H10) | Fixed retrieval: all such versions, independent of k |
| Same-server tool definitions from the target's after-snapshot or earlier | **Supplied on escalation only**: cross-tool (G-group), name or reference resolution | Same-snapshot retrieval rule |
| Historical documentation verifiably dated at or before the target observation | Allowed on escalation, only if already in the project's snapshot store | No live browsing |
| Versions or metadata observed after the target; current repo docs that cannot be dated; later attack reports; intent assumptions; runtime behavior | **Prohibited** | Hindsight, future-information leakage, or out of scope |

**Alternatives compared:**

| | (A) Raw-pair-only | (B) Raw-pair-first + bounded pre-target context (**recommended**) |
|---|---|---|
| Reliability | Highest consistency | Resolves G, H and K13 cases that A leaves U |
| U rate | More U | Lower U |
| Workload | Lowest | Moderate (escalated cases only) |
| Fit with research question | Under-labels exactly the multi-version cases the thesis is about | Fits the history-aware question |
| Leakage control | Simple | Enforced by the at-or-before timestamp rule and a fixed retrieval set |

**Recording.** Every assessment records each context item consulted (§12 `context_consulted`): source, snapshot ID, observation timestamp, retrieval reason, contribution, and an `unavailable` flag.

**Labels and model inputs.**
- Reference-label context is **not** the model input. A k=1 model sees only the target version, while the reference label may use the pair and pre-target versions.
- The label is identical for all k.
- If necessary context is unavailable, the outcome is U.

## 8. Human review strategy and workload

| Tier | Population | Requirement |
|---|---|---|
| Mandatory reference verification | (a) Every record used as a natural validation/test reference label. (b) Every `priority` record before it is used as reference or removed from the M-candidate set | Protocol below |
| Stratified sampled review | `standard` routes plus a random sample from the no-finding stratum | Pre-registered strata, population sizes, inclusion probabilities, group IDs, seed, selection provenance |
| Weak training labels | `weak_L_eligibility = candidate`, under the audited policy (§9) | Not reviewed individually |
| Unreviewed | Everything else | `label_status = unlabeled`. Distinct from failed, unresolved, U and INELIGIBLE (§13) |

**Reviewer protocol:**
- **Preferred:** two independent qualified reviewers make blinded initial judgments, then adjudicate.
- **If only one reviewer is available:**
  - A second qualified reviewer independently labels a **pre-registered random reference subset**, and only that subset supplies the inter-rater statistics.
  - External adjudication is used where feasible.
  - Repeated same-reviewer reassessment is reported as **intra-rater** reliability, never inter-rater.
  - The reduced independence is recorded as a limitation.
- GPT and Claude never substitute for human reviewers.
- **Blinding:**
  - Initial presentation order is randomized.
  - Route, sampling stratum and automated verdicts are hidden from first-pass reviewers. They are revealed at adjudication.

**Populations from 03.01** (overlapping; not summed):
- Any WARDEN finding on either side: 10,418 − 7,183 = **3,235**.
- Introduced block: 8.
- After-state block: at least 65 outside the queue plus at least 8 inside it, so **73–332** (upper bound 65 + 267; the exact intersection was not computed in 03.01).
- Candidate queue: 267, in 112 groups.
- No-finding stratum: 7,183.

**Workload scenarios.** Minutes per assessment are assumed, not measured. Item sets are deduplicated.

| Scenario | Items | Composition |
|---|---:|---|
| Low | 373 | Priority 73 + standard sample 150 + no-finding sample 150 |
| Medium | 932 | Priority 332 + standard sample 300 + no-finding sample 300 |
| High | 1,632 | Priority 332 + LLM-raised priority 300 (hypothetical) + standard 500 + no-finding 500 |

| Scenario | Single reviewer (h, 2 / 5 / 10 min) | Dual reviewer (h, 2 / 5 / 10 min) | Adjudication (20% at 10 min) | 10% random audit (5 min) |
|---|---|---|---|---|
| Low | 12.4 / 31.1 / 62.2 | 24.9 / 62.2 / 124.3 | 12.4 h | 3.1 h |
| Medium | 31.1 / 77.7 / 155.3 | 62.1 / 155.3 / 310.7 | 31.1 h | 7.8 h |
| High | 54.4 / 136.0 / 272.0 | 108.8 / 272.0 / 544.0 | 54.4 h | 13.6 h |

Reviewer capacity has not been established. This document does not claim that any scenario fits it.

If the priority population exceeds capacity:
- Review in stages, in priority order (introduced block, then valid LLM-M, then after-state block).
- Unreviewed candidates remain `unlabeled`.
- Standards are not weakened, and high-risk records are not downgraded.

## 9. Weak-label methodology (training only; proposed)

**Definitions:**
- `weak_L` follows §6.2 and §6.4.
- "Independent" GPT/Claude means *assessed without seeing each other*. It does not imply uncorrelated errors.

**Rejected as reference labels:** WARDEN-only, single-LLM and dual-LLM-only labels.

**Audit design:**
- A pre-registered, group-aware random sample of weak-L candidates (natural only; constructed records are excluded) is reviewed by humans. The weak-L candidate stratum must be sampled before weak labels are used.
- Outcomes are reported separately:
  - **confirmed-M contamination** (human M)
  - **uncertain** (human U)
  - a **conservative combined failure rate** (M + U)
  - **shared GPT/Claude error rate** (human M or U among dual-L, from the no-finding random pilot sample)

**Acceptance:**
- Thresholds, sample size and stopping rules are set after the pilot and need owner approval.
- Observed contamination above threshold pauses that policy version.

**Evaluation:** validation and test sets use only human reference labels, or separately validated constructed examples with provenance kept apart.

## 10. Pilot, statistics, audit and codebook freeze

**Pilot (Activity 03.06).** It runs only after Activity 03.03 has protected the evaluation groups, and only on development groups.

Strata:
- (i) priority candidates
- (ii) introduced-advisory
- (iii) modified-only
- (iv) persistent-advisory
- (v) removed
- (vi) a **simple random sample of no-finding targets**, which detects WARDEN false negatives and shared LLM errors
- (vii) dual-L weak candidates

**Detection metrics:**
- Each metric names its WARDEN screening rule: `introduced_any`, `introduced_or_modified`, or `after_state_any`. These are never mixed.
- Precision is estimated within the flagged stratum.
- Recall and FNR need the random no-finding stratum plus inclusion weights.
- If fewer than about 10 human-confirmed M records are found, recall is reported only as counts with exact intervals, and no general recall claim is made.

**Agreement:**
- Raw and class-specific agreement.
- Cohen's kappa for two raters on common items.
- Krippendorff's alpha for missing or multiple raters.
- U is treated as a category in the primary analysis, with a sensitivity analysis excluding U.
- Missing assessments are reported as a failure rate and never imputed.

**Estimation:**
- Population-level estimates use Horvitz–Thompson weights (inverse inclusion probability).
- Under simple random sampling of individual targets, exact (Clopper–Pearson) binomial intervals apply.
- Under stratified sampling, stratum-weighted variance is used.
- Under group (cluster) sampling, or when sampled records share duplicate groups, servers or repositories, cluster-robust or bootstrap-by-group intervals are used. Repository concentration (40.5% in the remote k≥10 cohort per 03.01) makes this essential.
- Enriched strata never estimate prevalence.

**Codebook versioning:**
- Pilot findings may revise the codebook as v0.x.
- **Freeze** happens at v1.0, after owner approval and before any held-out reference labeling.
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
| `context_consulted` | list[object] | {source, snapshot_id, observed_at, reason, contribution, unavailable} | R (may be empty) | Every `observed_at` ≤ target before-time |
| `warden` | object | The §6.1 booleans + `coverage_complete` | R | — |
| `classifier`, `hidden_chars` | enum | §6.1 | R | — |
| `llm_gpt`, `llm_claude` | object | {model_version, prompt_version, assessment_status, label?, rationale?, cited_fields?, retry_count int 0–1} | R | label present ⇔ status complete |
| `priority`, `review_obligation`, `retry_status`, `weak_L_eligibility` | enum | §6.2 | R | Weak candidate ⇒ priority none ∧ obligation none ∧ retry none |
| `route_version` | string | — | R | — |
| `sampling` | object | {stratum, population_n, inclusion_prob, seed, design: srs/stratified/cluster} | Optional | Required if sampled |
| `human_judgments` | list[object] | {reviewer_pseudonym, independent: bool, intra_repeat: bool, label, rationale, cited_fields, uncertainty_reason?, minutes} | Optional | Initial judgments retained |
| `adjudication` | object | {adjudicator, label, rationale} | Optional | Required if humans disagree |
| `uncertainty_reason` | enum | insufficient_evidence, contradictory, untranslatable, context_unavailable, authorization_material_unknown, equivalence_unclear | R if U | — |
| `final_label` | enum? | L, M, U, null | R | null unless `label_status ∈ {reference, weak}` |
| `label_status` | enum | §13 | R | — |
| `origin` | enum | natural, constructed | R | Constructed ⇒ never weak-L, never in the natural audit |
| `codebook_version`, `assessment_protocol_version` | string | — | R | — |
| `history` | list[object] | {timestamp, actor, field, old, new} | R | Append-only |

No field in this record may be used as a model feature (§14).

## 13. Status lifecycle

`assessment_status` and `label_status` are separate fields.

**Assessment:** `not_assessed` → `assessed_complete` | `assessment_failed` → `retry_pending` → `assessed_complete` | `retry_exhausted`

**Label:**
- `ineligible`: terminal; a data status.
- `review_pending` (sampled or mandatory) → `reference_labeled` (L/M/U) or `unresolved`.
  - `unresolved` means adjudication failed; it is stored as reference U with `uncertainty_reason = contradictory`.
- `weak_labeled`: L only, training only.
- `unlabeled`: the default end state for unreviewed, non-weak records.

**Separate concepts:**
- Semantic U is a *label*.
- `unresolved` is a review outcome that maps to U.
- An assessment failure is never a label.
- `unlabeled` is not U.

## 14. Leakage prevention

- Activity 03.03 assigns group-aware partitions before pilot tuning. Groups cover: server, duplicate cluster, history, exact repository or package identity (as defined in 03.01), attack template, and natural/constructed pair.
- The pilot uses development groups only.
- **Excluded from model features:** labels, rationales (human and LLM), WARDEN/classifier/LLM verdicts, route, priority, sampling stratum and weights, provenance, context-consulted lists, and target-selection artifacts.
- Model inputs are definitions only, limited by k. Reference-label inputs may differ (§7).

## 15. Researcher decision register

Type key: **I** = inherited (accepted); **N** = new, proposed; **P** = pilot-dependent.

| # | Decision | Type | Alternatives | Recommended | Justification / trade-off | Thesis consequence | Owner approval | Pilot |
|---|---|---|---|---|---|---|---|---|
| 1 | L definition | N | (a) absence of findings; (b) affirmative per-change explanation | b | Avoids false L; costs reviewer effort | Higher-precision L class | Yes | No |
| 2 | M definition | N | (a) intent-based; (b) observable-effect (R-M1/R-M2) | b | Intent unobservable | Labels are reproducible | Yes | No |
| 3 | U treatment | N | (a) force binary; (b) U kept and excluded from primary binary evaluation, reported separately | b | Honest uncertainty; reduces the evaluable count | U rate is reported | Yes | Rate is P |
| 4 | Persistent malicious | N | (a) inherit M; (b) judge the change (R-PERS) + attribute | b | Keeps the task update-level | Some L targets have harmful after-states; analyzed separately | Yes | No |
| 5 | Accidental vulnerability | N | (a) M; (b) U; (c) L + attribute (R-VULN) | c | Vulnerability ≠ malice | Attribute available for analysis | Yes | No |
| 6 | Additional context | N | (A) pair-only; (B) pair-first + bounded pre-target | B | §7 | Supports history-aware labels | Yes | Escalation rate is P |
| 7 | Modified-only WARDEN | N | (a) priority; (b) standard sampled; (c) ignore | b | 213 targets; weak evidence | Sensitivity stratum | Yes | P |
| 8 | Persistent/after-state block | N | (a) standard; (b) priority | b | High-severity evidence; 73–332 targets | Workload | Yes | No |
| 9 | GPT/Claude role | N | (a) annotators; (b) blinded evidence + weak-L inputs only | b | Not human; errors may correlate | Shared-error metric needed | Yes | Reliability is P |
| 10 | Human verification | N | (a) review all; (b) tiered (§8) | b | Feasibility | Stated limitations | Yes + resources | Workload is P |
| 11 | Weak-L acceptance | N/P | (a) none; (b) no-finding dual-L + audit; (c) include advisory strata | b | Conservative | Training-set size | Yes | Thresholds are P |
| 12 | Validation/test reference quality | N | (a) single human; (b) dual or subset-dual + adjudication | b | Credible evaluation | Reference-set size | Yes | No |
| 13 | Contamination audit | N/P | SRS vs stratified vs cluster (§10) | Stratified by group with cluster-robust intervals | Correlated records | — | Yes | Size and bounds are P |
| 14 | Natural vs constructed provenance | I+N | (a) mixed; (b) separate `origin`, separate audits, never weak-L | b | Constructed updates are not naturally observed | Separate reporting | Yes | No |
| 15 | Pilot refinement and freeze | N | (a) freeze now; (b) v0.x during pilot, v1.0 freeze before held-out labeling | b | §10 | Controlled versioning | Yes | Yes |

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
- Workload minutes are assumptions.
