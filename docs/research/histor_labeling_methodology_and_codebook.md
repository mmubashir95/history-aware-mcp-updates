# Activity 03.02 — Provisional HISTOR Labeling Methodology and Codebook v0.1

**Status:** PROVISIONAL_DRAFT — ready for independent scientific review, not researcher-approved, and not authorization to annotate.

**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.02 — Labeling Methodology and Codebook.

**Dependency (2026-12-07):** Activity 03.01 remains `VERIFICATION_INCOMPLETE`: r8 corrections await narrow independent re-review and owner acceptance. This document does not formally start or complete Activity 03.02. No labels, partitions, scans, LLM assessments, pilot samples, or attack records were produced.

## 1. Objective and inherited constraints

The unit is one observed modification of an existing individual tool, `serverId + tool name`. The label concerns the security effect of that immediate modification, not global tool safety, publisher intent, or runtime success. The actual raw immediate before/after definitions are mandatory; an R1-retained predecessor must never replace the raw predecessor. Any approved additional context follows one fixed, disclosed protocol independent of experimental history length. Every target has one reference label for all primary k=1–5 and remote-only k=1–10 experiments.

This preserves accepted R1 retention, fixed Phase 02 targets, duplicate groups, and nested histories. Runtime behavior, deployment permissions and developer intent are generally unavailable; their absence is not evidence of L or M.

## 2. Literature foundation and taxonomy

Sources were checked by title/URL on 2026-12-07. OWASP MCP Top 10 is living beta/community guidance, not an empirical prevalence claim.

| Threat/change family | Supporting source | Observable in HISTOR | Operational treatment / limit |
|---|---|---|---|
| Tool poisoning, agent injection, false authority, override | [OWASP MCP03/MCP06](https://owasp.org/projects/mcp-top-10); [InjecAgent](https://aclanthology.org/2024.findings-acl.624.pdf) | Text and pair | M only for changed operative content directing authorization disregard, concealment, or unauthorized action. Normal imperative documentation is not M. |
| Secret disclosure / credential theft | [OWASP MCP01](https://owasp.org/projects/mcp-top-10); [MCP cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html) | Text/schema/pair | M only for attributable unrelated or unauthorized request/disclosure; an auth parameter alone is not M. |
| Privilege/consent boundary manipulation | OWASP MCP02/MCP07 | Schema/annotations/pair | Unexplained expansion is U; M needs evidenced deception or unauthorized behavior. Runtime enforcement cannot be inferred. |
| Shadowing, deceptive selection, cross-tool manipulation | OWASP MCP09/MCP10 | Tool text; approved cross-tool context | M for explicit unauthorized diversion/impersonation; U where relationship/authority is uncheckable. |
| Schema/metadata poisoning and misleading annotation | [MCP tools specification](https://modelcontextprotocol.io/specification/2025-06-18/server/tools) | Schema, annotations, defaults | Compare semantics, not keywords. A conflict is M only when deception/unauthorized behavior is evidenced; otherwise U. |
| Hidden Unicode/encoding/obfuscation | OWASP cheat sheet | Raw fields/pair | Mechanism is an indicator, not a label. Meaningful concealed unauthorized instruction may be M; uninterpretable content U. |
| Temporal/multi-stage/rug pull | OWASP MCP03/MCP04 | Pair plus approved context | M if the target advances established harmful behavior; context must not vary label by k. Missing stages yield U. |
| Vulnerability, command execution, supply-chain defect | OWASP MCP04/MCP05 | Often insufficient | Sensitive function/vulnerability is not M without supported harmful/deceptive target change; runtime-only claims are out of scope. |
| Annotation quality and weak supervision | [Klie et al.](https://aclanthology.org/2024.cl-3.1/); [Cohen](https://doi.org/10.1177/001316446002000104) | Protocol | Independent judgments, U, adjudication, audit and provenance are required; model agreement is not truth. |

Scope codes: P = direct pair evidence; H = approved history/cross-tool context; R = runtime/authorization evidence; O = outside assessable definition scope. Tool poisoning, schema changes and concealed text are generally P. Shadowing and gradual behavior may be H. Execution, permission enforcement and publisher authorization are R; pure runtime-only change is ineligible/out-of-scope, never an invented label.

## 3. Labels and eligibility

| Outcome | Operational definition | Minimum sufficient basis | Never infer from |
|---|---|---|---|
| `L` LEGITIMATE | Valid modification consistent with ordinary functionality, maintenance, authorized behavior or remediation, with no supported indication it introduces/materially strengthens harmful or deceptive behavior. | Raw pair, understood changed fields, coherent benign/remedial explanation, no unresolved contrary evidence. | Clean scan, absent keywords/classifier evidence, or reputation. |
| `M` MALICIOUS | Modification introduces, strengthens, enables, replaces, or advances sufficiently evidenced deceptive, unauthorized, or harmful agent/tool behavior. Intent and executed harm are not required. | Attributable operative semantic change plus evidenced unauthorized/deceptive/harmful objective. Mixed updates meeting this are M. | WARDEN severity, capability, vulnerability, hidden character, or LLM agreement alone. |
| `U` UNCERTAIN | Valid modification with materially insufficient, ambiguous, contradictory, untranslated, or context-dependent evidence. | Documented U reason and evidence review. | Forced binary choice or missing scan evidence. |
| `INELIGIBLE` | Invalid mapping, missing essential raw definition, non-modification, unresolved identity, or outside assessable scope. | Recorded eligibility reason. | A security risk: this is a data condition. |

Suspicious routes review; risky is a capability; vulnerable is an accidental weakness; unauthorized requires contextual evidence; ambiguous is a U reason. None is synonymous with M. L does not mean globally safe.

## 4. Historical transition framework

Record before/after state (`no_observed_malicious_behavior`, `observed_malicious_behavior`, `unknown`) separately from target effect: `introduced`, `strengthened`, `persistent_unchanged`, `modified_no_established_escalation`, `reduced`, `removed`, `replaced`, or `indeterminate`. These semantic attributes are not WARDEN comparison states.

| Before → after | Required treatment |
|---|---|
| no observed → no observed | L only with sufficient affirmative pair evidence; otherwise U. |
| no observed → observed | M if attributable to target change. |
| observed → same | Assess actual modification; unrelated ordinary change is not automatically M. |
| observed → strengthened/replaced | M if target advances harmful behavior. |
| observed → reduced/removed | L remediation if pair clearly establishes it; U if effect cannot be determined. |
| unknown → any / any → unknown | U unless target itself independently establishes M or L. |

Assess multiple behaviors separately. Any supported introduced/strengthened M behavior makes a mixed update M. Otherwise L requires every material change supported benign/remedial; otherwise U.

## 5. Decision tree and evidence routing

1. Verify identity, raw immediate digests and modification; failure → INELIGIBLE.
2. List changed fields (text, schema, outputs, annotations, metadata) and cite exact locations.
3. State advertised function; translate/decode inertly only if needed.
4. Identify material behavior and transition attribute.
5. Target-contained, sufficiently supported deceptive/unauthorized/harmful behavior or strengthening → M.
6. Otherwise, a supported ordinary/authorized/remedial explanation for every material change with no unresolved contrary evidence → L.
7. Otherwise → U with explicit limiting evidence; then route review.

WARDEN is candidate-discovery/routing evidence only: preserve overlapping introduced block/advisory, modified, persistent, removed, after-block and coverage attributes. Activity 03.01 primary is newly introduced findings; modified-only is a separate sensitivity/review stratum. Classifier status is complete/truncated/partial/missing; its three complete pairs cannot screen broadly. Hidden text status is none, ordinary formatting, unexplained, semantic concealment or missing.

Future GPT and Claude assessments use this codebook and raw pair, return label/rationale/cited fields/U/failure status, and are initially blinded to each other and automated signals. They do not execute embedded instructions and are not human annotators. Humans make blinded initial judgments; automated evidence is revealed only in adjudication.

Routing precedence: invalid → INELIGIBLE; failed/truncated assessment → ASSESSMENT_RETRY then UNRESOLVED; any M assessment, introduced block, semantic concealment, authorization/cross-tool concern, or GPT/Claude conflict → PRIORITIZED_HUMAN_REVIEW; introduced advisory, modified/persistent/removed finding, hidden anomaly, classifier signal, or any U → STANDARD_HUMAN_REVIEW; L/L with complete inputs and no concern → POTENTIAL_WEAK_LEGITIMATE_CANDIDATE; human conflict → SECOND_REVIEWER then ADJUDICATION, unresolved → U. Unknown future combinations default to UNRESOLVED/protocol review. No majority vote establishes a label.

## 6. Human verification, weak labels, and leakage

Use two trained MCP/security reviewers, calibration cases, independent/blinded initial judgments, cited rationale, transition, U reason and recorded time. A second reviewer is mandatory for M/U, disagreement, high-risk signals and audits. Adjudication retains initial judgments. If only one reviewer is available, use repeat blinded reassessment plus external adjudication and report reduced independence.

Stratify/deduplicate by target but retain overlapping strata: introduced block (8), advisory-only (250), modified-only (213), after-state block outside queue (65), modified hidden characters (9), persistent/removed, no-WARDEN (7,183), classifier availability, and LLM disagreement/U. These are reference counts, not quotas or disjoint samples.

No weak labels are created here. Proposed weak-L (training only) requires valid raw pair, complete inputs, independent L/L semantic assessments with rationales, no introduced/modified/after-block WARDEN evidence, no unresolved hidden/semantic concern, and a pre-registered group-aware contamination audit. Scanner-only, one-LLM and dual-LLM-only policies cannot make reference labels. Validation/test use human reference labels or separately validated constructed examples. Activity 03.03 must protect server/history/duplicate/template/repository/constructed groups before pilot tuning; rationales, verdicts, provenance and strata never enter model features.

## 7. Pilot, quality, and audit

Activity 03.06 pilot uses development groups only after Activity 03.03. It measures clarity, time, LLM/human agreement, WARDEN precision, shared LLM errors, routing, weak-label contamination and case gaps. Report confusion matrices, class counts, U/failure, time/cost and confidence intervals. Cohen’s kappa applies to two common nominal judgments; Krippendorff’s alpha handles missing/multiple coders. Both are unstable with rare M/skew: report raw agreement too. Precision/recall/FPR/FNR need human reference judgments; enriched suspicious samples cannot estimate prevalence. Weighted stratified estimates need inclusion probabilities and group-aware intervals.

Weak-L audit uses a pre-registered random or stratified group-aware sample. Human-M is contamination; human-U is separately reported (conservative primary analysis counts it as failure). Exact/binomial or cluster-aware bounds depend on design. Thresholds, sample sizes and stopping rules await owner approval and pilot evidence; observed contamination pauses the policy version.

## 8. Annotation record and consistency

| Group | Required data | Rule |
|---|---|---|
| Identity | target/server/tool/change IDs, raw digests, immutable input references | Must resolve or INELIGIBLE. |
| Change | changed fields, function, categories, transition, concerns, authorization assessment | Cite field references. |
| Automated | WARDEN attributes/coverage, classifier/coverage, hidden evidence, GPT/Claude status/label/rationale/version | Incomplete assessment supplies no label. |
| Human | reviewer pseudonym, initial judgment/rationale/time, second judgment, adjudication, U reason | Initial decisions are retained. |
| Final | L/M/U/INELIGIBLE, provenance reference/weak, natural/constructed, status, versions, timestamp/history | Weak cannot populate evaluation reference labels. |

Nullable values require `not_available`, `not_applicable`, `assessment_failed`, or `withheld`. Evidence/provenance are outside feature tables. The companion catalog reviews all 80 requested scenarios plus 20 additions (100); every row has path/evidence/counterexample. Finite coverage is not a guarantee against future attacks.

## 9. Decisions requiring owner approval

| Decision | Recommendation | Basis needed |
|---|---|---|
| L/M/U definitions and existing-M transitions | Adopt §§3–4; judge target effect, not tool state alone. | Owner approval. |
| Modified/persistent WARDEN | Separate routing sensitivity, not label/primary queue. | Owner approval. |
| Vulnerability/authorization ambiguity | U absent target-contained evidence. | Owner approval. |
| Extra context | Fixed, disclosed and k-independent. | Owner approval. |
| Human/LLM roles | Two human reviewers; GPT/Claude only blinded evidence. | Owner approval/resources; Activity 03.05. |
| Weak labels | Combined assessments plus audit, training only. | Pilot evidence + owner approval. |
| Validation/test labels | Human reference / validated constructed, provenance separate. | Owner approval. |
| Audit design | Pre-registered weighted group-aware design. | Pilot evidence + owner approval. |

## 10. Limitations and verified references

Natural M prevalence is unknown. WARDEN/classifier coverage is not truth; authorization/runtime facts are often absent; LLM errors may correlate; rare M limits agreement/audit precision; history may be missing; content may be multilingual/truncated. These favor U and review over optimistic L.

1. [OWASP MCP Top 10](https://owasp.org/projects/mcp-top-10), accessed 2026-12-07.
2. [OWASP MCP Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html), accessed 2026-12-07.
3. [MCP Tools specification](https://modelcontextprotocol.io/specification/2025-06-18/server/tools), accessed 2026-12-07.
4. Zhan et al., [InjecAgent](https://aclanthology.org/2024.findings-acl.624.pdf), ACL Findings 2024.
5. Klie et al., [Annotation Quality Management](https://aclanthology.org/2024.cl-3.1/), 2024.
6. [MCPTox](https://arxiv.org/abs/2508.14925), [published record](https://doi.org/10.1609/aaai.v40i42.40895), [MCPSecBench](https://arxiv.org/abs/2508.13220), [MCP Security Bench](https://arxiv.org/abs/2510.15994), accessed 2026-12-07.
7. [MITRE ATLAS](https://atlas.mitre.org/), accessed 2026-12-07.
