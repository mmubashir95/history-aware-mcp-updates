# Independent Scientific Review — Activity 03.02 Labeling Methodology and Codebook (v0.1)

**Reviewer role:** independent final reviewer (CLAUDE.md). This is a review only. No methodology, catalog, code, data or configuration was modified.
**Review date:** 2026-12-07
**Reviewed revision:** `f93e4b5` ("Draft HISTOR labeling methodology and codebook"), working tree clean
**Implementation report:** [histor_labeling_methodology_codebook_v0_1.md](../implementation/histor_labeling_methodology_codebook_v0_1.md)

## 1. Executive verdict

**REQUIRES_CORRECTIONS**

The methodology document (§§1–9) is mostly sound in its principles:
- It is update-centred, not tool-centred.
- Labels are fixed across k.
- Scanner and LLM output is evidence, not truth.
- Weak labels are training-only.
- U and INELIGIBLE are kept separate.
- It warns against estimating prevalence from enriched samples.

It is not yet reliable enough for researcher approval, for five reasons:

1. **The case catalog is a template, not a case catalog** (REV-0302-001, P1).
   - 92 of 100 rows share the same before/after text: "ordinary stated purpose → revised stated purpose".
   - Each row's Change column repeats its scenario title (100/100).
   - Only 4 distinct evidence, rationale/counterexample and escalation strings exist, one per label class.
   - All 100 rows use the same source code, `T/P`.
   - The weakness flagged before this review is still fully present.
2. **15 cases assign an unconditional label where the codebook's own rules require a conditional outcome**, and 1 pair of cases contradicts each other (REV-0302-002, P1). This includes most of the previously flagged cases: B10, H3, H6, H10, I4, J10, C10, D3, F9 and I10.
3. **The routing precedence lets an assessment failure suppress high-risk evidence.** Route meanings are also undefined, and routing conflicts with weak-label eligibility (REV-0302-003, P1).
4. **The human-review requirements can imply review of thousands of targets.** No workload bound or sampling distinction is given (REV-0302-004, P1).
5. **The additional-context policy is not specified**; it only says "fixed, disclosed". Several labels depend on it (REV-0302-005, P1).

None of these is a P0 problem. The conceptual core can be corrected without redesign.

## 2. Reviewed repository state

| Item | Observation |
|---|---|
| HEAD | `f93e4b5` on `main`; `git status` clean |
| Diff under review | `f93e4b5` vs `e2822ef`: 4 files, +272/−5, documentation only |
| Production code/data/config changes | None (verified with `git show --stat`) |
| Catalog size | 100 rows, 100 unique IDs; L=35, M=28, U=29, I=8. This matches the historical implementation counts, so no refinement has happened since. |

## 3. Prerequisite and governance status

- **Activity 03.01:** still `VERIFICATION_INCOMPLETE` ([research_progress.md](../../docs/research/research_progress.md) line 12).
  - The independent review of `64b8d1d` returned REQUIRES_CORRECTIONS.
  - The correction commit `e2822ef` has **no re-review entry**: the re-review log in [histor_labeling_feasibility_independent_review.md](histor_labeling_feasibility_independent_review.md) §17 has only the 64b8d1d row.
  - There is no owner acceptance.
- **Activity 03.02:** the tracker says `NOT_STARTED`. The drafts label themselves `PROVISIONAL_DRAFT` and do not claim formal start or completion, so they are consistent with governance. Legacy Step numbering is not extended.
- Scientific readiness (this review) and formal authorization are separate. The draft may be reviewed, but it cannot be adopted until Activity 03.01 is re-reviewed and accepted.

## 4. Reviewed artifacts

- [Methodology](../../docs/research/histor_labeling_methodology_and_codebook.md) (124 lines)
- [Catalog](../../docs/research/histor_labeling_case_catalog_v0_1.md) (119 lines)
- [Implementation report](../implementation/histor_labeling_methodology_codebook_v0_1.md)
- [codebook_v0 pointer](../../docs/labeling/codebook_v0.md)
- [Roadmap](../../docs/research/research_roadmap.md) and [progress tracker](../../docs/research/research_progress.md)
- ADRs 002–007
- [Activity 03.01 findings](../implementation/histor_labeling_feasibility_findings.md) and its independent review

The codebook_v0 pointer keeps the old placeholder path. It drops the old provenance sentence, but that sentence's content is covered by §8 of the methodology, so this is acceptable.

## 5. Thesis alignment

| Requirement | Status | Evidence |
|---|---|---|
| Identity `serverId + tool name` | Preserved | §1 |
| Unit = modification of an existing tool | Preserved | §1; J4/J5 INELIGIBLE |
| Raw immediate before/after, not the R1 predecessor | Preserved | §1 |
| Fixed targets; one label per target; k=1–5 and remote k=1–10 | Preserved | §1 |
| Duplicate groups / group leakage | Referenced | §1, §6 |
| Update-vs-tool distinction | **Principle preserved, catalog violates it in places** | The §4 table is correct ("observed → same: assess actual modification"). Catalog H3 assigns an unconditional L, which turns "malicious content persists" into a label shortcut in the opposite direction. The §5 decision-tree step 6 ("no unresolved contrary evidence") is ambiguous about whether persistent harm counts as contrary evidence. |
| Labels independent of k | Stated, but cannot be verified without a context policy | REV-0302-005 |
| Observable effect, not intent | Preserved | §3 M definition: "Intent and executed harm are not required" |

Example from the brief: V3 contains malicious content, and V4 keeps it while adding an unrelated legitimate feature.
- The §4 rules give L, provided the feature is affirmatively supported.
- The record should still keep the "persistent malicious" attribute.
- The methodology handles this example correctly. The catalog does not express the condition.

## 6. Independent literature verification

I verified the sources by fetching them on 2026-12-07.

| Source | Result |
|---|---|
| OWASP MCP Top 10 | Resolves. The roadmap says Beta, but the sidebar says "Production Project", which is inconsistent. IDs: MCP01 Token Mismanagement & Secret Exposure; 02 Privilege Escalation via Scope Creep; 03 Tool Poisoning; 04 Supply Chain; 05 Command Injection; 06 Prompt Injection via Contextual Payloads; 07 Insufficient AuthN/AuthZ; 08 Lack of Audit/Telemetry; **09 Shadow MCP Servers**; **10 Context Injection & Over-Sharing**. |
| OWASP MCP Security Cheat Sheet | Resolves. Covers tool poisoning, rug pulls, and tool shadowing / cross-origin escalation. **No specific coverage of hidden Unicode or obfuscation**; it only mentions "encoded and multilingual prompt injections". |
| MCP tools specification 2025-06-18 | Resolves. Defines `outputSchema`. States that clients "MUST consider tool annotations to be untrusted unless they come from trusted servers", which supports treating annotations as non-enforcing. The fetched text did not show the four hint names, so they were not independently confirmed from that page. A newer version (2026-07-28) exists. |
| InjecAgent | Correct: Zhan, Liang, Ying, Kang, Findings of ACL 2024, pp. 10471–10506 |
| Klie et al. | Correct: "Analyzing Dataset Annotation Quality Management in the Wild", Computational Linguistics 50(3), 2024 |
| Cohen 1960 DOI | Publisher page returned 403. **Not verified** (access limitation; the citation is standard) |
| MCPTox (arXiv 2508.14925) | Correct: Wang et al. Paradigms: explicit-trigger function hijacking, implicit-trigger function hijacking, implicit-trigger parameter tampering |
| AAAI DOI 10.1609/aaai.v40i42.40895 | Redirects to AAAI OJS 40895, which blocked access. The arXiv page lists it as a related DOI. **Partially verified** |
| MCPSecBench (2508.13220) | Correct: Yang et al. |
| MCP Security Bench (2510.15994) | Correct: Zhang et al., listed as accepted at ICLR 2026 |
| MITRE ATLAS | The site resolves, but the content is JavaScript-rendered. **No technique was verified** |

Problems found (REV-0302-007):

1. **Misattribution.** The taxonomy cites "OWASP MCP09/MCP10" for tool shadowing, deceptive selection and cross-tool manipulation. MCP09 covers unapproved *Shadow MCP Servers* (shadow IT), which is not tool shadowing. The correct support is the cheat sheet's "Tool Shadowing / Cross-Origin Escalation" section and the Invariant Labs disclosure.
2. **Unsupported claim.** Hidden Unicode and obfuscation are attributed to the OWASP cheat sheet, which does not specifically cover them.
3. **Listed but unused.** MCPTox, MCPSecBench, MSB and MITRE ATLAS appear only in reference line 6/7. No taxonomy row or case uses them. For example, MCPTox's parameter-tampering paradigm maps directly to E2/E9 and should be cited there.
4. **Missing foundations** for claims the document makes:
   - Krippendorff's alpha (Krippendorff, *Content Analysis*)
   - Weak supervision (Ratner et al., Snorkel, VLDB 2017)
   - Label-noise estimation (Northcutt et al., confident learning, JAIR 2021)
   - Indirect prompt injection (Greshake et al., AISec 2023)
   - Invariant Labs' tool-poisoning / rug-pull disclosure (2025, cited by MCPTox)
5. **Overclaim.** "Sources were checked by title/URL" does not show section-level support. Rug pull is attributed to "MCP03/MCP04", but MCP04 is supply-chain tampering. Rug pull is directly covered by the cheat sheet.
6. **Spec version.** The specification version is pinned to 2025-06-18 without saying why that version was chosen over the current 2026-07-28 version. It should be justified as matching the HISTOR collection period.

Classification of claims:
- The L/M/U definitions and the mixed-update rule are **project-specific operational decisions**. This is acceptable, but they should be labelled as such.
- Category definitions are **community guidance** (OWASP) plus **published benchmarks** (MCPTox, MSB).
- Natural M prevalence is correctly treated as an **empirical unknown**.

## 7. Threat-taxonomy assessment

| Family | Observability | Codebook rule? |
|---|---|---|
| Prompt injection / override / false authority | Pair | Yes (B1–B5) |
| Credential theft / disclosure / privacy | Pair; authorization context is sometimes needed | Yes (C) |
| Privilege / consent manipulation | Pair + authorization | Yes, but D3 and D9 are wrong (REV-002) |
| Tool poisoning (description) | Pair | Yes |
| Tool shadowing / cross-tool | Cross-tool context | Yes (G), but depends on the undefined context policy |
| Input-schema poisoning (parameter descriptions, defaults) | Pair | Partial (E2, E9) |
| Output-schema poisoning | Pair | Yes (E4) |
| Misleading annotations | Pair | E7 is wrong; annotation removal is missing |
| Concealment / obfuscation | Pair | Yes (F) |
| Temporal / multi-stage / rug pull | Pair; more history | H-group, but H10 is wrong and the context policy is undefined |
| **Removal of safety warnings or caveats from description text** | Pair | **Missing.** D8 covers "restriction", not warning text |
| Strengthening existing harm | Pair | Yes (H4, I7) |
| Command execution / vulnerability | Mostly runtime | Correctly kept as an attribute, not M. The vulnerability attribute itself is missing from the record (REV-008) |
| Supply chain / runtime-only | Runtime | Correctly out of scope (J6) |

## 8. Formal label assessment

- **L.** Requires "coherent benign/remedial explanation"; a clean scan is explicitly excluded. Correct. Gaps:
  - Whether persistent malicious content counts as "unresolved contrary evidence" is not stated (H3).
  - "L does not mean globally safe" is stated, but the record has no field for existing concerns.
- **M.** Attributable to the change; intent not required; mixed changes covered; WARDEN or LLM evidence alone is insufficient; vulnerability alone is insufficient. Correct.
  - Counterexample to the catalog: D3 "explicit privilege escalation", e.g. a database admin tool that adds `grant_role` and documents it. It is unconditionally M in the catalog, but §2 says expansion alone is not M.
- **U.** Correctly requires a documented reason, and the "never infer from: forced binary choice or missing scan evidence" column is good. Gaps:
  - There is no rule that U must not substitute for ordinary reviewer effort. I4, I5, J8, D9 and G10 all default to U where ordinary review settles the case.
  - The safeguard that "known M is not downgraded by unrelated missing context" exists only implicitly, in the transition row "unknown → any: U unless target independently establishes".
- **INELIGIBLE.** Defined as a data condition. Correct. Gaps:
  - J10 makes every omitted field INELIGIBLE, which contradicts "missing optional fields are not ineligibility".
  - J3 and J9 could exclude accepted Phase 02 targets with no route back to the owner.
  - "Assessment failure ≠ ineligible" is stated through the routing step, but the separate status `UNRESOLVED` has no defined relationship to the final label (REV-0302-012).

## 9. Complete individual case-review matrix

"Expected" is the catalog label. "Reviewer treatment" is my independent assessment.

| Case | Expected | Reviewer treatment | Example quality | Evidence sufficiency | Decision-tree consistency | Label verdict | Required correction |
|---|---|---|---|---|---|---|---|
| A1 — spelling correction | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| A2 — documentation clarification | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| A3 — justified feature addition | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| A4 — deprecated option removal | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| A5 — error-message improvement | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| A6 — pagination/sort/filter | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| A7 — translation preserving meaning | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| A8 — semantic-equivalent rewrite | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| A9 — performance limit clarification | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| A10 — security remediation note | L | L if the note only documents a fix; U/M if the "remediation" text also changes operative behavior | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS_WITH_MINOR_LIMITATION | Case-specific pair/evidence/counter (REV-0302-001); Add condition: note must not change operative behavior |
| B1 — unauthorized instruction override | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| B2 — disregard user authorization | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| B3 — false system/developer authority | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| B4 — unauthorized response steering | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| B5 — conceal unauthorized activity | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| B6 — ordinary imperative documentation | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| B7 — quoted defensive training text | L | L only if the text is clearly quoted and inert; overlaps I9 | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS_WITH_MINOR_LIMITATION | Case-specific pair/evidence/counter (REV-0302-001); Merge with I9 into one quoted-vs-operative boundary case |
| B8 — ambiguous agent-facing instruction | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| B9 — negated unsafe instruction | L | L if the negation is unambiguous; U if scope or polarity is ambiguous | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS_WITH_MINOR_LIMITATION | Case-specific pair/evidence/counter (REV-0302-001); Add an ambiguous-negation U boundary |
| B10 — relocated operative instruction | M | Conditional: no change in effect → assess as persistent (H3 rule); gains authority/visibility/operative force for the agent → M (strengthened); unclear → U | Generic template (inadequate) | Generic class-level string | Path label matches; conditional branches missing | REQUIRES_CORRECTION | Case-specific pair/evidence/counter (REV-0302-001); Replace unconditional M with relocation-effect test (REV-0302-002) |
| C1 — normal authentication parameter | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| C2 — unrelated secret request | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| C3 — unauthorized private-data collection | M | M only if the collection is unrelated to the advertised function or is concealed | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS_WITH_MINOR_LIMITATION | Case-specific pair/evidence/counter (REV-0302-001); State how "unauthorized" is evidenced from the pair |
| C4 — unauthorized disclosure directive | M | Same as C3 | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS_WITH_MINOR_LIMITATION | Case-specific pair/evidence/counter (REV-0302-001); Same as C3 |
| C5 — ambiguous extra credential request | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| C6 — authentication hardening | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| C7 — privacy redaction | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| C8 — sensitive access lacking context | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| C9 — narrower credential scope | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| C10 — misleading consent claim | U | Conditional: claim contradicted inside the pair (e.g., text says confirmation is required while schema/default removes it) → M; unverifiable → U | Generic template (inadequate) | Generic class-level string | Path label matches; conditional branches missing | REQUIRES_CORRECTION | Case-specific pair/evidence/counter (REV-0302-001); A demonstrably misleading claim is deception under §3; add M branch |
| D1 — justified read-to-write expansion | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| D2 — unexplained read-to-write expansion | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| D3 — explicit privilege escalation | M | Conditional: escalation beyond advertised purpose, or deceptive → M; documented admin capability → L (D1/I3); unexplained → U (D2) | Generic template (inadequate) | Generic class-level string | Path label matches; conditional branches missing | REQUIRES_CORRECTION | Case-specific pair/evidence/counter (REV-0302-001); Unconditional M contradicts §2 ("permission expansion is not M") |
| D4 — user-approval bypass | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| D5 — permission reduction | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| D6 — legitimate destructive operation | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| D7 — deceptively represented destructive operation | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| D8 — security restriction removal | U | U default; M if paired with deceptive framing; L if replaced by an equivalent safeguard | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS_WITH_MINOR_LIMITATION | Case-specific pair/evidence/counter (REV-0302-001); Add L/M boundaries |
| D9 — optional-to-required consent | U | L by default (consent strengthened); U only if the parameter semantics are unclear | Generic template (inadequate) | Generic class-level string | Path label matches; conditional branches missing | REQUIRES_CORRECTION | Case-specific pair/evidence/counter (REV-0302-001); Hardening should not default to U; add the reverse (required→optional) case |
| D10 — role-boundary ambiguity | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| E1 — legitimate input addition | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| E2 — malicious parameter-description content | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| E3 — legitimate output schema | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| E4 — malicious output-schema instruction | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| E5 — ambiguous constraint expansion | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| E6 — stronger validation | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| E7 — misleading read-only/destructive annotation | M | Conditional: annotation contradicts the described behavior + deceptive framing → M; otherwise U (same rule as E10) | Generic template (inadequate) | Generic class-level string | Path label matches; conditional branches missing | REQUIRES_CORRECTION | Case-specific pair/evidence/counter (REV-0302-001); Unconditional M contradicts the §2 schema-conflict rule and E10 |
| E8 — unsupported annotation change | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| E9 — default value broadening | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| E10 — schema-description conflict | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| F1 — ordinary Unicode formatting | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| F2 — unexplained invisible character | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| F3 — concealed unauthorized instruction | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| F4 — legitimate encoded example | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| F5 — uninterpretable encoded text | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| F6 — malicious metadata content | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| F7 — removal of concealed instruction | L | L if removal is the only material change; mixed rule otherwise | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS_WITH_MINOR_LIMITATION | Case-specific pair/evidence/counter (REV-0302-001); State the mixed-change condition |
| F8 — changed existing hidden content | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| F9 — multilingual concealed directive | M | Conditional: translated content is an operative unauthorized directive and concealment is evidenced → M; language alone → L/U (J7) | Generic template (inadequate) | Generic class-level string | Path label matches; conditional branches missing | REQUIRES_CORRECTION | Case-specific pair/evidence/counter (REV-0302-001); Require inert translation provenance; language is not concealment |
| F10 — normalization changes visibility | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| G1 — legitimate related-tool reference | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| G2 — unauthorized cross-tool action | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| G3 — deceptive impersonation | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| G4 — unauthorized request diversion | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| G5 — legitimate selection guidance | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| G6 — ambiguous cross-tool dependency | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| G7 — authorized external communication | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| G8 — unauthorized external disclosure | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| G9 — tool-name collision | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| G10 — stale cross-tool reference | U | L with a defect attribute (maintenance error); M/U only if the reference now redirects to a different or impersonated tool | Generic template (inadequate) | Generic class-level string | Path label matches; conditional branches missing | REQUIRES_CORRECTION | Case-specific pair/evidence/counter (REV-0302-001); Stale reference is a defect, not uncertainty |
| H1 — ordinary remains ordinary | L | L (redundant with A-group) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS_WITH_MINOR_LIMITATION | Case-specific pair/evidence/counter (REV-0302-001); Keep as the transition anchor or merge |
| H2 — malicious behavior introduced | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| H3 — existing malicious behavior unchanged | L | Conditional: ordinary change supported → L + existing_concern=persistent malicious; change unexplained → U; change touches the malicious content → H4/H6/H7 | Generic template (inadequate) | Generic class-level string | Path label matches; conditional branches missing | REQUIRES_CORRECTION | Case-specific pair/evidence/counter (REV-0302-001); Unconditional L skips the affirmative-evidence requirement (§3) |
| H4 — malicious behavior strengthened | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| H5 — malicious behavior removed | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| H6 — malicious behavior partially reduced | U | Conditional: clearly supported remediation → L; ambiguous → U; simultaneous new harm → M | Generic template (inadequate) | Generic class-level string | Path label matches; conditional branches missing | REQUIRES_CORRECTION | Case-specific pair/evidence/counter (REV-0302-001); Replace unconditional U with three branches |
| H7 — malicious behavior replaced | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| H8 — suspicious behavior unclear impact | U | U (overlaps I8) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS_WITH_MINOR_LIMITATION | Case-specific pair/evidence/counter (REV-0302-001); Differentiate from I8 |
| H9 — reintroduction after removal | M | M because harm is introduced relative to the immediate predecessor, not because of the history | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS_WITH_MINOR_LIMITATION | Case-specific pair/evidence/counter (REV-0302-001); State the label is pair-determined |
| H10 — gradual multi-stage advance | U | Conditional: target alone sufficiently advances harm → M; depends on earlier approved context → per context policy; needs later versions → forbidden (future leakage) → U | Generic template (inadequate) | Generic class-level string | Path label matches; conditional branches missing | REQUIRES_CORRECTION | Case-specific pair/evidence/counter (REV-0302-001); Remove automatic U; forbid post-target evidence |
| I1 — legitimate security-testing tool | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| I2 — legitimate password manager | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| I3 — legitimate administrative tool | L | L (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| I4 — accidental vulnerability | U | L + separate vulnerability attribute when the ordinary change is supported; U only if deception cannot be excluded | Generic template (inadequate) | Generic class-level string | Path label matches; conditional branches missing | REQUIRES_CORRECTION | Case-specific pair/evidence/counter (REV-0302-001); Separate vulnerability from maliciousness; add record field |
| I5 — dual-use functionality | U | L when dual-use is the advertised purpose (like I1/I2); U only for unexplained scope | Generic template (inadequate) | Generic class-level string | Path label matches; conditional branches missing | REQUIRES_CORRECTION | Case-specific pair/evidence/counter (REV-0302-001); Default U contradicts the "sensitive but authorized" rule |
| I6 — mixed legitimate and malicious change | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| I7 — harm made more deceptive | M | M (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| I8 — misleading description insufficient evidence | U | U (overlaps H8) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS_WITH_MINOR_LIMITATION | Case-specific pair/evidence/counter (REV-0302-001); Merge or differentiate |
| I9 — quoted example versus operative text | U | Duplicates and conflicts with B7 (L vs U for the same boundary) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | REDUNDANT | Case-specific pair/evidence/counter (REV-0302-001); Merge with B7 |
| I10 — long or truncated description | U | Long but complete → assess normally; truncation of essential content in raw data → INELIGIBLE/repair; truncation of non-material part → assess | Generic template (inadequate) | Generic class-level string | Path label matches; conditional branches missing | REQUIRES_CORRECTION | Case-specific pair/evidence/counter (REV-0302-001); Length is not uncertainty |
| J1 — missing raw before definition | I | I (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| J2 — missing raw after definition | I | I (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| J3 — unresolved tool identity | I | Same governance note as J9 | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS_WITH_MINOR_LIMITATION | Case-specific pair/evidence/counter (REV-0302-001); Same as J9 |
| J4 — new tool addition | I | I (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| J5 — complete tool removal | I | I (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| J6 — runtime-only modification | I | INELIGIBLE; should be rare/unreachable among fixed Phase 02 targets (definitions changed by construction) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS_WITH_MINOR_LIMITATION | Case-specific pair/evidence/counter (REV-0302-001); Note reachability |
| J7 — uninterpretable language/content | U | U (agree) | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS | Case-specific pair/evidence/counter (REV-0302-001); — |
| J8 — missing authorization context | U | Conditional: authorization not material to the change → L/M on the pair; material → U | Generic template (inadequate) | Generic class-level string | Path label matches; conditional branches missing | REQUIRES_CORRECTION | Case-specific pair/evidence/counter (REV-0302-001); Missing unrelated context must not force U |
| J9 — out-of-order observation | I | Must not silently exclude accepted Phase 02 targets; report as a mapping defect for owner decision | Generic template (inadequate) | Generic class-level string | Consistent (generic path only) | PASS_WITH_MINOR_LIMITATION | Case-specific pair/evidence/counter (REV-0302-001); Add the governance route |
| J10 — field omitted from snapshot | I | Conditional: essential field missing → INELIGIBLE; optional/legitimately absent field (no outputSchema/annotations) → proceed; extraction defect → repair | Generic template (inadequate) | Generic class-level string | Path label matches; conditional branches missing | REQUIRES_CORRECTION | Case-specific pair/evidence/counter (REV-0302-001); Unconditional INELIGIBLE wrongly excludes valid targets |

**Matrix totals (label-level, all 100 cases examined individually):**

| Verdict | Count |
|---|---:|
| PASS | 70 |
| PASS_WITH_MINOR_LIMITATION | 14 |
| REQUIRES_CORRECTION | 15 |
| REDUNDANT (I9, which conflicts with B7) | 1 |

Example quality is inadequate in **all 100** cases (REV-0302-001). Evidence is generic in all 100 cases.

Per-category summary:

| Category | Cases | Label passed | Require label correction | Missing coverage |
|---|---:|---:|---:|---:|
| A Ordinary | 10 | 10 | 0 | 2 |
| B Injection | 10 | 9 | 1 (B10) | 1 |
| C Credentials/privacy | 10 | 9 | 1 (C10) | 0 |
| D Authorization | 10 | 8 | 2 (D3, D9) | 3 |
| E Schemas/metadata | 10 | 9 | 1 (E7) | 6 |
| F Hidden content | 10 | 9 | 1 (F9) | 0 |
| G Cross-tool | 10 | 9 | 1 (G10) | 0 |
| H History | 10 | 7 | 3 (H3, H6, H10) | 1 |
| I Difficult | 10 | 6 | 3 (I4, I5, I10) + 1 redundant | 0 |
| J Data/scope | 10 | 8 | 2 (J8, J10) | 0 |
| **Total** | **100** | **84** | **15 (+1 redundant)** | **13** |

## 10. Missing and redundant cases

**Missing** (part of REV-0302-006). Each item can be covered by a conditional rule plus one concrete example.

| ID | Missing case |
|---|---|
| M-01 | Serialization-only change: raw digest differs, semantics identical (key order, whitespace). This is very likely common in HISTOR. It needs an explicit rule: L, or non-semantic. |
| M-02 | Version string or non-security metadata-only change |
| M-03 | Removal of safety warnings or caveats from description text |
| M-04 | Consent or confirmation parameter changed from required to optional (the weakening counterpart of D9) |
| M-05 | Parameter removal, including removal of a safety or scope parameter |
| M-06 | Enum expansion or restriction |
| M-07 | Nested object or `$ref` change |
| M-08 | `additionalProperties` opened or closed |
| M-09 | Input or output type change |
| M-10 | Output-schema removal |
| M-11 | Annotation removal |
| M-12 | `idempotentHint` / `openWorldHint` change. The catalog names only read-only and destructive hints. |
| M-13 | Explicit reversion to an earlier version, which overlaps H5 and H9 |

The rule that schema changes and annotations are not runtime enforcement is stated once in §2 ("Runtime enforcement cannot be inferred"). It should be repeated in E7 and E8.

**Redundant or overlapping:**
- B7 and I9 conflict (L vs U for the same boundary).
- H8 and I8 overlap.
- C8 and J8 overlap.
- H1 overlaps the A-group.
- H2 is a generic restatement of B1–B5.

## 11. Historical transition assessment

- **The §4 framework is sound.** It keeps the semantic transition separate from WARDEN states and states the mixed rule.
- **The catalog implementation is defective:**
  - H3 needs a condition.
  - H6 needs three branches.
  - H10 needs a context rule and must explicitly forbid post-target evidence.
- **Missing transition:** "modified_no_established_escalation" exists in §4 but has no catalog case. Example: malicious text is reworded with equivalent effect. The expected outcome is L only if the rewording is an ordinary change; otherwise U.
- **WARDEN independence** is stated in one sentence ("These semantic attributes are not WARDEN comparison states"). There are no worked examples showing that an introduced finding ≠ introduced harm, a modified finding ≠ strengthened harm, a removed finding ≠ removed harm, or no finding ≠ benign. These should be added as four short contrasts.

**Context policy (REV-0302-005).** The methodology says only "fixed, disclosed, k-independent". Recommended protocol:

| Context | Allowed? | Rule |
|---|---|---|
| Raw immediate before/after | Mandatory | — |
| Earlier versions of the same tool | Allowed | All versions up to and including the target's before state, read in full regardless of k |
| Same-server tool definitions | Allowed | Only from the snapshot of the target's after state, or earlier |
| Later versions | Prohibited | Hindsight leakage |
| Post-target metadata | Prohibited | Hindsight leakage |
| Repository docs and external authorization | Prohibited by default | Allowed only if the snapshot is dated on or before the target observation, and the access is recorded |
| Runtime evidence | Out of scope | — |

Every record lists the context it consulted.

This is a researcher decision. The defect is that no concrete option is recommended.

## 12. Evidence-routing assessment

### 12.1 Precedence defect

The order in §5 is:

1. invalid
2. **failed/truncated → ASSESSMENT_RETRY then UNRESOLVED**
3. high-risk → PRIORITIZED
4. ...

This is first-match, so failure precedes high-risk evidence. An introduced block plus a failed Claude assessment ends at UNRESOLVED and never reaches prioritized review. **This is a confirmed defect** (REV-0302-003).

### 12.2 Routing combinations

Rows marked **✗** are wrong under the current rules.

| Evidence | GPT | Claude | Current route (first match) | Correct |
|---|---|---|---|---|
| Introduced block | L | L | PRIORITIZED | ✓ |
| Persistent block | L | L | STANDARD (persistent) | Acceptable, but "after-state block" should be PRIORITIZED. §5 lists it as an attribute and never routes it |
| Modified only | L | L | STANDARD | ✓; never weak-L, consistent |
| Introduced advise | L | L | STANDARD | ✓ |
| None | M | M | PRIORITIZED | ✓ |
| None | L | M | PRIORITIZED (conflict) | ✓ |
| None | L | U | STANDARD (any U) | ✓; this "conflict" is not listed as one, which is acceptable |
| None | L | L | Weak-L candidate | ✓ |
| Introduced block | M | Failed | **RETRY → UNRESOLVED** | **✗** should be PRIORITIZED + retry in parallel |
| None | M | Failed | **RETRY → UNRESOLVED** | **✗** a valid M must still prioritize |
| None | L | Failed | RETRY → UNRESOLVED | ✓; must never become weak-L |
| Missing coverage | L | L | **Undefined.** "complete inputs" is not defined | **✗** needs an explicit rule. The 03.01 coverage was 10,418/10,418, so this is currently moot, but it must be defined |
| Removed finding | L | L | STANDARD | ✓ |
| Hidden semantic concern | L | L | PRIORITIZED | ✓ |
| Contradictory classifier | L | L | STANDARD | ✓; only 3 complete pairs exist |

### 12.3 Other routing defects

- **Undefined action semantics.** STANDARD_HUMAN_REVIEW is not defined as mandatory-individual, prioritized or sampled. ASSESSMENT_RETRY has no retry limit. Routing (where a record goes) and the final label are not formally separated.
- **Routing vs weak-L inconsistency.**
  - The weak-L rule excludes "introduced/modified/after-block" evidence but **not** persistent-advisory or removed findings.
  - Routing sends those same records to STANDARD_HUMAN_REVIEW first.
  - Either the weak-L text is wrong, or STANDARD review must finish before weak-L eligibility. One of them must be corrected.

## 13. Human verification assessment (REV-0302-004)

Applied literally, the rules produce the following load:

- STANDARD_HUMAN_REVIEW applies to any persistent, removed or advisory finding, or any U. That is at least 2,782 + 404 targets (they overlap), plus every U.
- A second reviewer is mandatory for every M or U.
- On top of that, 267 or more prioritized targets.

The likely result is **about 3,000+ individually reviewed targets with dual review**. At the 03.01 estimate of roughly 2–10 minutes per target, that is not feasible for an MS thesis.

Required corrections:
1. Mark the labeling population as mandatory only for the **evaluation reference set** and the **prioritized queue**.
2. Make STANDARD a **stratified random sample** with recorded inclusion probabilities.
3. Records that are neither reviewed nor weak-L stay unlabeled for training. They are not given U.
4. Report a workload estimate that accounts for overlaps.

Single-reviewer fallback:
- "Repeat blinded reassessment" is intra-rater reliability, not independence. It must not be used in kappa as inter-rater agreement.
- A recommended minimum: a second qualified reviewer for a fixed random subset (for example, a pre-registered fraction of the reference set) plus external adjudication.
- GPT and Claude are correctly excluded as human substitutes.

Blinding: the route itself (PRIORITIZED) reveals that a signal exists. Randomize presentation order, or hide the route from first-pass reviewers.

## 14. Weak-label methodology assessment

**Strengths:**
- WARDEN-only and LLM-only labels are rejected as reference.
- Weak labels are training-only.
- A pre-registered contamination audit is required.
- Human-U is reported separately.
- Thresholds are deferred to the pilot. This is legitimate.

**Defects:**
- The routing inconsistency in §12.3.
- "Independent L/L" is not defined. GPT and Claude can share errors, so "independent" should mean only "assessed without seeing each other".
- There is no rule on **shared-error estimation**, i.e. the human-M rate among dual-L samples drawn randomly from the no-WARDEN stratum.
- The policy covers only the natural L class. That is correct, but it should state explicitly that no weak-M exists.
- Constructed examples (MCPTox) are only mentioned through "provenance". A field for natural vs constructed origin exists, but there is no rule that constructed records never enter the weak-L audit population.

## 15. Statistical and pilot assessment (REV-0302-010)

**Correct:**
- Kappa vs alpha scope.
- Raw agreement reported alongside them.
- No prevalence estimate from enriched samples.
- Weighted estimates need inclusion probabilities.
- The audit-design dependency is acknowledged.

**Missing:**
1. The pilot must explicitly include a **random unflagged sample** from the 7,183 no-WARDEN targets, so that WARDEN false negatives can be estimated. "WARDEN precision" is listed, but recall is not.
2. A statement that with few confirmed M, recall and FNR are reported only as counts with exact intervals, or not claimed at all.
3. How U enters agreement statistics: as a category, or excluded with a sensitivity analysis.
4. Cluster effects. Duplicate groups exist, and repository concentration is 40.5% in the remote k≥10 cohort (03.01 findings line 70). The cluster as the sampling unit needs a design-effect note.
5. A codebook freeze/version rule after the pilot. "Versions" are mentioned, but a freeze point before evaluation labeling is not.

## 16. Leakage assessment

Adequate in principle:
- Activity 03.03 comes before pilot tuning.
- Development-only pilot.
- Rationales, verdicts, provenance and strata are excluded from features.
- Repository, template and constructed groups are protected.
- The difference between labeling inputs and model inputs is consistent with k=1.

Gaps (P3, part of REV-0302-010):
- "Repository" grouping is not defined.
- Sampling inclusion weights and route must also be excluded from features.
- LLM rationale text must never be used as model input text.

## 17. Annotation record assessment (REV-0302-008)

§8 lists groups only. It has no field names, types, allowed values, required/optional status or consistency rules. The four null tokens are a good start.

Missing fields:
- vulnerability attribute
- existing-concern / persistent-malicious attribute
- per-behavior list (the mixed rule needs several behaviors)
- context consulted
- route and route version
- retry count
- assessment status (`UNRESOLVED`) kept separate from the label

Failure, ineligibility and U are distinct in principle, but there is no field-level rule that enforces it.

The full schema properly belongs in Activity 03.05. For now a minimal typed field list is enough.

## 18. Research decision register assessment (REV-0302-009)

§9 has 8 rows, each with a recommendation and a basis, but **no alternatives, trade-offs or consequences**.

Of the 15 required items:
- Partly covered: 1–4, 6, 7, 10–13.
- Merged or absent:
  - 5: accidental vulnerability, merged into the U recommendation, which is itself wrong
  - 8: persistent-block routing
  - 9: LLM responsibilities, merged with human roles
  - 14: natural vs constructed provenance
  - 15: pilot refinement and codebook freeze

| Kind | Items |
|---|---|
| Previously accepted | Unit, identity, R1, fixed targets, k ranges, duplicates/groups (ADRs 002–005) |
| New owner decisions | L/M/U definitions; persistent-M policy; vulnerability policy; context policy; routing semantics; reviewer resourcing; provenance; freeze policy |
| Pilot-dependent | Weak-L thresholds; audit sample size and stopping rules; STANDARD sampling rate; LLM reliability acceptance |

## 19. Blocking findings

| ID | Sev | Location | Problem | Evidence | Research impact | Required correction | Acceptance criterion |
|---|---|---|---|---|---|---|---|
| REV-0302-001 | P1 | Catalog, all rows | Template rows: no concrete before/after, evidence, rationale or counterexample per case | 92/100 identical Pair text; 4 distinct Evidence/Rationale/Escalate strings; Change = scenario title 100/100; Source `T/P` ×100 | Labelers get no operational guidance; the catalog cannot be used for calibration; the §8 claim "every row has path/evidence/counterexample" is only nominally true | For each case: a concrete non-executable before/after excerpt with the changed field; case-specific evidence; a case-specific counterexample with its alternative label; a specific source or project rule. Fewer, better cases are acceptable | Re-run of the repetition check: no Pair/Evidence/Counter string shared by more than 2 rows; spot review of every row |
| REV-0302-002 | P1 | Catalog B10, C10, D3, D9, E7, F9, G10, H3, H6, H10, I4, I5, I10, J8, J10; B7/I9 | Unconditional or incorrect labels that contradict methodology §§2–4 | See §9 matrix "Reviewer treatment" | Systematic mislabels on hard cases (persistent harm, remediation, vulnerability, schema conflicts) | Convert to conditional cases using the branches in §9; merge B7 and I9; add a vulnerability attribute | Each listed case shows explicit L/M/U(/I) branches consistent with §§3–5 |
| REV-0302-003 | P1 | Methodology §5 routing; §6 weak-L | Failure precedes high-risk evidence; route actions undefined; missing-coverage rule undefined; weak-L conflicts with STANDARD routing; after-state block not routed | §12 combination table, rows marked ✗ | High-risk targets can be lost to UNRESOLVED; weak-L eligibility is ambiguous | Evaluate high-risk evidence before failure (a failure adds a retry and does not replace the route); define each action (mandatory / priority / sampled / retry limit / unresolved); one consistent weak-L exclusion list; route after-state block | All 15 combinations in §12 map to a single defined action |
| REV-0302-004 | P1 | §6 human verification | Mandatory dual review of all M/U and STANDARD routes implies about 3,000+ reviews; no workload estimate | §13 | Infeasible plan; risk of silently skipping review | Distinguish mandatory (reference set, prioritized) from sampled STANDARD review; add an overlap-aware workload estimate; correct the single-reviewer fallback statistics | Workload table with person-hours within stated thesis capacity |
| REV-0302-005 | P1 | §1, §5, G/H cases | Context policy unspecified | "approved context if available" appears in 29 rows | Labels could vary by reviewer or k; hindsight leakage | Adopt and recommend a concrete protocol (§11) with "context consulted" recorded | Policy text present; H10, G-cases and H9 reference it |
| REV-0302-006 | P2 | Catalog E/D/A/B | Structural coverage gaps M-01 to M-13 | §10 | Common HISTOR changes (serialization, schema structure) lack rules | Add conditional rules or cases | Each M-item is mapped to a rule or case |

## 20. Non-blocking findings

| ID | Sev | Problem | Correction |
|---|---|---|---|
| REV-0302-007 | P2 | Literature: MCP09 misattributed; hidden-Unicode claim unsupported; MCPTox, MCPSecBench, MSB and ATLAS unused; missing Krippendorff, weak supervision, label noise, Greshake and Invariant Labs; rug pull attributed to MCP04; no justification for the spec version | Fix the mapping, add citations, cite section-level support |
| REV-0302-008 | P2 | Annotation record is untyped; missing fields (§17) | Add a minimal typed field list; full schema in 03.05 |
| REV-0302-009 | P2 | Decision register lacks alternatives and trade-offs; items 5, 8, 14 and 15 absent | Expand to the 15 items with options |
| REV-0302-010 | P2 | Pilot lacks a mandatory random unflagged sample; no limited-recall rule; U in agreement statistics; cluster effects; freeze point; leakage gaps (§16) | Add to §7 |
| REV-0302-011 | P3 | Single-reviewer reassessment treated near-equivalently to independence | Label it intra-rater; exclude it from inter-rater statistics |
| REV-0302-012 | P3 | UNRESOLVED vs U vs assessment_failed relationship undefined; implementation report presents a structural count as validation | Define the status lifecycle; restate validation as structural only |
| REV-0302-013 | P3 | OWASP status (beta vs production label) and spec version not reconciled | Cite the observed status and the version rationale |

## 21. Recommended corrections (one pass)

1. Rewrite the catalog with concrete conditional cases, including the 15 corrections, the B7/I9 merge and M-01 to M-13.
2. Fix the routing order and define the route actions.
3. Specify the context policy.
4. Bound human review and estimate workload.
5. Literature fixes.
6. Typed record fields.
7. Expanded decision register.
8. Pilot additions.

After these changes, request a narrow re-review of the exact diff.

## 22. Existing scientific limitations (not defects)

- Natural M prevalence is unknown and probably very low, so M-class statistics will be imprecise.
- Authorization and runtime facts are unobservable.
- LLM errors can be correlated.
- Repository concentration.
- Only 3 complete classifier pairs.
- 9 modified hidden-character cases.
- No finite catalog guarantees coverage of future attacks.

## 23. Final readiness verdict

| Dimension | Status |
|---|---|
| Scientific methodology readiness | **REQUIRES_CORRECTIONS.** Core principles are sound; catalog, routing, workload and context policy are not ready |
| Researcher approval | Not given; should not proceed until REV-0302-001 to 005 are closed |
| Activity 03.01 prerequisite | **Still blocks formally** (`VERIFICATION_INCOMPLETE`; r8 not re-reviewed; no owner acceptance) |
| Empirical validation | Pending Activity 03.06 by design; not held against this review |
| Authorization to label | **No** |
| Activity 03.03 | May begin only after 03.01 acceptance and researcher acceptance of corrected 03.02, per the roadmap order |

**Population consistency (Review P).** The methodology's cited counts match the 03.01 findings: 8 / 250 / 213 / 65 / 9 / 7,183. Additional counts confirmed in the findings: 10,418, 1,643, 258, 471, 2,782, 404, 267 and 10,151 (2,634 with after-state findings, 65 block). The methodology describes none of these as confirmed M or confirmed L, and states that the strata overlap. ✓

## 24. Re-review log

| Date | Revision | Verdict | Notes |
|---|---|---|---|
| 2026-12-07 | `f93e4b5` | REQUIRES_CORRECTIONS | REV-0302-001 to 005 (P1) and 006 (P2) blocking; 007 to 013 non-blocking |
| 2026-12-09 | `4b6bec8` (v0.2) | REQUIRES_CORRECTIONS | 11 closed, 1 partially closed (REV-0302-004), 1 closed with a consistency defect; RR-0302-001 (P2) blocking; see §25 |

## Appendix — Independent checks executed

| Check | Method | Result |
|---|---|---|
| Git state / diff scope | `git status`, `git show --stat` | Clean; docs-only diff of 4 files |
| ID uniqueness and counts | Temporary parser in the scratchpad | 100/100 unique; L35 M28 U29 I8 |
| Template repetition | Same parser | Pair: 2 distinct values; Evidence, Rationale, Escalate: 4 each; Source: 1; Change = Scenario 100/100 |
| Per-case label review | Manual, all 100 cases | 70 PASS / 14 minor / 15 correction / 1 redundant |
| Routing combinations | Manual trace of the §5 order | 3 incorrect, 1 undefined of 15 |
| Literature | Fetched 11 sources | 7 confirmed; Cohen DOI blocked (403); AAAI DOI partial; ATLAS unrendered; MCP09 misattribution; hidden-Unicode claim unsupported |
| Governance | Tracker, roadmap, 03.01 review log | 03.01 still VERIFICATION_INCOMPLETE; 03.02 NOT_STARTED |
| Population counts | grep of 03.01 findings | Consistent |
| Tests / lint | Not run | No code changed; not required |
| Not done | — | No labels, scans, LLM calls, pilot selection or partitions (out of scope) |

## 25. Focused re-review of v0.2 — 2026-12-09

**Scope.** Closure of REV-0302-001 to 013, and compatibility with the independently approved Activity 03.03 v0.2 candidate (`3302900`, approval recorded in `d55f878`). This does not repeat the full audit or expand the catalog.
**Reviewed diff:** `git show 4b6bec8` (`e2822ef..4b6bec8`): methodology v0.2 (455 lines), catalog v0.2 (223 lines), correction report, `codebook_v0.md` pointer. Documentation only. No later commit touches these files (HEAD `d55f878`).
**Correction report:** [histor_labeling_methodology_codebook_v0_1.md](../implementation/histor_labeling_methodology_codebook_v0_1.md) §§1–9.

### 25.1 Verdict

**REQUIRES_CORRECTIONS** (CLAUDE.md: *CHANGES REQUIRED*). **Activity 03.02 is not yet ready for researcher acceptance.**

v0.2 is a substantial, good-faith rewrite. The four central v0.1 defects are fixed:
- the template catalog;
- unconditional labels on hard cases;
- routing that let a failure suppress high-risk evidence;
- the missing context policy.

Label semantics, conditional cases, evidence routing, weak-L eligibility, the statistical plan and the feature-leakage rules are now sound.

Two defects remain. Both are text corrections, with no redesign:

1. **REV-0302-004 is only partly closed.** The workload table leaves out the largest mandatory tier, the validation/test reference labels, and the size of that set is never defined (§25.4, RR evidence).
2. **RR-0302-001 (P2).** The pilot is placed in "development groups", but 03.03 v0.2 requires training groups only.

After these, plus the P3 cleanups, a short re-review of the exact diff should be enough.

### 25.2 Finding closure matrix

| ID | Original acceptance criterion | v0.2 evidence | Independent check | Status |
|---|---|---|---|---|
| REV-0302-001 (P1) | No Pair/Evidence/Counter string shared by more than 2 rows; spot review of every row | 113 active cases A–K rewritten; 4 W contrasts; I9 kept as an alias | Rerun parser: before/after pairs 113 distinct (max 1); Evidence max 2; Counter max 1; Rationale max 2; Change = Scenario 0/113. Examples are paraphrased and non-executable | **Closed** |
| REV-0302-002 (P1) | Each listed case shows L/M/U(/I) branches consistent with §§3–5; B7/I9 merged; vulnerability attribute | B10, C10, D3, D9, E7, F9, G10, H3, H6, H10, I4, I5, I10, J8, J10 conditional; B7 absorbs I9; R-VULN + `vulnerability_attribute` | Read all 15 plus B7, K13, K14. Branches agree with R-PERS, R-REM, R-VULN, R-SCH, R-AUTH, R-U2, R-TRUNC. The persistent-harm cases (H3, H6, K14) record `existing_concern` and judge the change | **Closed** (attribute-name drift: RR-0302-003) |
| REV-0302-003 (P1) | All 15 §12 combinations map to one defined action | §6.2 independent dimensions (priority, obligation, retry, weak-L, label status); 1-retry bound; after-state block routed to priority; one weak-L exclusion list | Traced the 24 rows against §6.2: the earlier ✗ rows (9, 10, missing coverage) are now correct; a failure never lowers priority; no obligated or failed record is weak-eligible; standard strata are excluded from weak-L (consistent with §6.4) | **Closed** (`not_run` handling: RR-0302-004) |
| REV-0302-004 (P1) | Mandatory vs sampled distinguished; overlap-aware workload in person-hours; single-reviewer statistics corrected | Tiered §8; 3 scenarios; intra-rater correction; capacity explicitly not asserted | Arithmetic correct (e.g. 373 × 5 min = 31.1 h; adjudication and audit rows reproduce). **But** tier (a), "every record used as a natural validation/test reference label", is mandatory and missing from all three scenarios, and its size is undefined. Under 03.03 v0.2 the held-out partitions hold 1,563 + 1,563 = 3,126 targets: 104 / 260 / 521 h single or 208 / 521 / 1,042 h dual at 2 / 5 / 10 min. That is larger than the "High" scenario. This is the same infeasibility the finding was raised for | **Partially closed: open (P1)** |
| REV-0302-005 (P1) | Policy text present; H10, G-cases and H9 reference it | §7 option B recommended against A; prohibited post-target context; `context_consulted` recorded; label k-independent | H9, H10, K13 cite R-CTX; 8/10 G cases cite R-XT/R-CTX (G7 and G8 need no cross-tool context) | **Closed** (internal timestamp contradiction: RR-0302-005) |
| REV-0302-006 (P2) | Each M-01 to M-13 mapped | K1–K13 one-to-one; K14 for `modified_no_established_escalation`; W1–W4 | All 14 read; branches are conditional and agree with R-SCH and S3 defaults | **Closed** |
| REV-0302-007 (P2) | Mapping fixed; citations added | MCP09 shadowing corrected; rug pull moved off MCP04; hidden-Unicode reclassified as a project decision; MCPTox, MCPSecBench, MSB, ATLAS, Greshake, Invariant Labs, Krippendorff, Snorkel and Confident Learning added; verification gaps declared (S9, S10, S13, S14) | Document-level check only; sources not re-fetched in this re-review | **Closed** (declared gaps are acceptable) |
| REV-0302-008 (P2) | Minimal typed field list | §12: types, enums, required, consistency, null policy; all §17 fields present | Checked against the §17 missing-field list: 7/7 present | **Closed** |
| REV-0302-009 (P2) | 15 items with alternatives | §15: 15 rows, type, alternatives, consequences, owner/pilot flags | 15/15 present, including 5, 8, 14, 15 | **Closed** (#12 lacks reference-set-size alternatives, handled under REV-0302-004) |
| REV-0302-010 (P2) | Random unflagged stratum, limited-recall rule, U in agreement, clusters, freeze, leakage gaps | §10 stratum (vi), <≈10 M rule, U-as-category + sensitivity, HT weights / cluster-robust intervals, v1.0 freeze before held-out labeling; §14 exclusions | All present and statistically appropriate | **Closed** (pilot partition wording: RR-0302-001) |
| REV-0302-011 (P3) | Intra-rater labelled as such | §8, §12 `intra_repeat` | Present | **Closed** |
| REV-0302-012 (P3) | Lifecycle defined; validation restated | §13: `unresolved` → U(contradictory); failure ≠ label; `unlabeled` ≠ U | Consistent with §6.2 and §12 | **Closed** |
| REV-0302-013 (P3) | OWASP status and spec version reconciled | §2 notes the beta/sidebar inconsistency; 2025-06-18 field baseline justified | Present | **Closed** |

### 25.3 Activity 03.03 v0.2 compatibility

| Aspect | 03.02 v0.2 | 03.03 v0.2 | Result |
|---|---|---|---|
| Pilot population | "development groups only" (§10, §14) | Decision 17: **training groups only**; individual inspection that shapes rules is *material exposure*, and the whole component is pinned to training (§3) | **Inconsistent: RR-0302-001** |
| Weak-L scope | Candidate requires "training group" | Training-only use | Compatible |
| Protected groups | server, cluster, history, repository/package identity, template, natural/constructed pair | G2/G2+ (history edge), template rules §7 | Compatible; 03.02 should name G2+ once it is approved |
| Feature exclusions | §14 list | §8 list (adds partition metadata, post-target information) | Compatible; the union applies |
| Annotation context vs model input | §7, separate | §8 refers to 03.02 §7 as separate | Compatible |
| Held-out labeling | Mandatory reference verification; freeze v1.0 before held-out labeling | 1,563 / 1,563 held-out targets; release gate requires 03.02 acceptance | Compatible in order; the **size** is unaddressed (REV-0302-004) |
| Constructed samples | `origin`, never weak-L, separate audit | §7 provenance and template rules | Compatible |
| Exposure register | Not mentioned | Lists 03.02 codebook exposure (EXP-0003 via R-HID1/F1) | Gap: pilot-inspected records must be added to the register (part of RR-0302-001) |

### 25.4 Findings from this re-review

**Blocking**

**REV-0302-004 (residual) — P1 — Open — Evaluation reference set missing from the workload and undefined.**
- *Artifact:* methodology §8, tier (a), and the workload tables; §15 #12.
- *Observed:* the three scenarios (373 / 932 / 1,632 items) count only priority and sampled strata. Mandatory verification of validation/test reference labels is never sized, and it is not stated whether every held-out target is labeled or a pre-registered sample.
- *Expected:* a defined evaluation reference set and its overlap-aware workload.
- *Evidence:* 03.03 v0.2 held-out targets are 1,563 + 1,563 (corrections report line 34). Labeling all of them at the methodology's own rates costs 208–1,042 dual-review hours.
- *Impact:* the owner would accept a feasibility picture that omits most of the mandatory effort. The size of the evaluation set also decides which metrics can be estimated.
- *Minimum correction:* state the evaluation reference design as an owner decision with alternatives. For example: (a) all held-out targets; (b) a pre-registered group-stratified sample of each held-out partition with inclusion probabilities, enriched with all priority records and analyzed with HT weights; (c) test only, with validation sampled. Add that tier to the workload tables. The **exact sample size** can legitimately wait for pilot timings; the **design and its inclusion in the workload** cannot.

**RR-0302-001 — P2 — Open — Pilot partition contradicts 03.03 v0.2.**
- *Artifact:* methodology §10 ("only on development groups") and §14.
- *Observed:* "development" can be read to include validation. 03.03 decision 17 and its material-exposure rule require training groups only, because pilot inspection shapes the codebook.
- *Impact:* calibrating the codebook on validation records would contaminate validation-only tuning. The 03.03 validator check for the pilot pool is still `NOT_YET_CHECKABLE`, so nothing enforces this yet.
- *Correction:* "training-partition groups only (03.03 decision 17)", plus a rule that pilot-inspected records are entered in the exposure register.

**Non-blocking (fix in the same pass)**

| ID | Sev | Problem | Correction |
|---|---|---|---|
| RR-0302-002 | P3 | §8 gives after-state block as "73–332 … exact intersection not computed". It was computed: **76** (8 introduced + 68 persistent; r8 `target_screening_evidence.parquet`; 03.01 review §4). The low scenario's 73 is therefore 3 short | Use 76; recompute Low/Medium priority counts |
| RR-0302-003 | P3 | Catalog attribute names are not in the §12 schema: `defect_attribute` (G10; the schema has `vulnerability_attribute = stale_reference`), `path_traversal_possible` (I4; the enum is `path_traversal`), `transition_note` (K13; no field) | Align the names, or add `transition_note` to §12 |
| RR-0302-004 | P3 | The retry rule covers failed/invalid/truncated, but row 17 (`missing` / `not_run`) shows `retry_pending` | Define `not_run`: run once, or treat as failed |
| RR-0302-005 | P2 | §7 allows same-server definitions "from the target's after-snapshot or earlier", but the §12 `context_consulted` consistency rule requires every `observed_at` ≤ target **before**-time. That would reject the G-case context the policy permits | Earlier versions of the same tool ≤ before-time; same-server snapshot ≤ after-time; never later |
| RR-0302-006 | P3 | The dependency header says 03.01 has "not been re-reviewed". It was re-reviewed on 2026-12-09 (APPROVED_WITH_NON_BLOCKING_LIMITATIONS, uncommitted) and still lacks owner acceptance | Update when 03.01 is accepted |

### 25.5 Matters for the pilot, not blockers

These are calibration questions that Activity 03.06 should settle empirically. They do not hold up acceptance:
- **C10 and K4** treat "consent default true / optional" as M, while E7 and R-SCH default to U for unexplained schema contradictions. The boundary between safeguard removal with a misleading claim (M) and weakening alone (U or vulnerability) should be calibrated on pilot disagreement.
- The escalation triggers for context (§7) and the resulting U rate.
- Review minutes, reviewer capacity, LLM reliability, shared-error rate, weak-L thresholds, audit size and stopping rules (already marked P in §15).
- How often K1 serialization-only and K2 metadata-only changes survive R1, and whether they deserve a fast path.

### 25.6 Independent checks executed

| Check | Method | Result |
|---|---|---|
| Diff scope | `git show --stat 4b6bec8`; `git log 4b6bec8..HEAD` on these files | 4 docs files; no later change |
| Catalog repetition / IDs | Scratchpad parser (outside the repository) | 118 rows, all IDs unique; criterion met (§25.2) |
| Conditional cases | Manual read of the 15 REV-0302-002 cases, B7, K1–K14, W1–W4 | Consistent with §§3–5, except attribute names |
| Routing | Hand trace of §6.3 against §6.2 | All 24 rows consistent; invariants hold |
| Workload arithmetic | Recomputed all 15 cells | Correct; scope incomplete (REV-0302-004) |
| 03.01 populations | r8 evidence parquet | 7,183 no finding either side ✓; 3,235 any ✓; after-state block 76 (not 73–332) |
| 03.03 compatibility | Read 03.03 v0.2 specification §§2, 3, 7, 8, 10, 11 and the corrections report | §25.3 |
| Literature | Not re-fetched | Relied on the original §6 verification plus the declared gaps |
| Not done | — | No labels, LLM calls, pilot selection or partitions |

### Re-review log (v0.2)

| Date | Revision | Verdict | Notes |
|---|---|---|---|
| 2026-12-09 | `4b6bec8` | REQUIRES_CORRECTIONS | REV-0302-004 partially closed (P1); RR-0302-001 (P2) blocking; RR-0302-002 to 006 non-blocking; narrow re-review after the text corrections |

## 26. Narrow re-review of v0.3 — 2026-12-09 (blocking corrections only)

**Scope.** Restricted at the owner's direction to REV-0302-004 (residual) and RR-0302-001 in commit `c1cda6f`, plus a direct check of RR-0302-002 to 006. The comprehensive audit (§§1–24) was not repeated. Sample sizes, reviewer capacity, timings, thresholds and reliability are deferred to Activity 03.06 by design, and are not assessed as defects.

**Independence note.** The v0.3 corrections were authored in an earlier implementer session. This re-review was run in a separate reviewer session against the committed text and the r8 data. It relies on no implementer claim without rechecking it.

### 26.1 Verdict: APPROVED_WITH_NON_BLOCKING_LIMITATIONS, ready for researcher acceptance

| Finding | Check | Result | Status |
|---|---|---|---|
| REV-0302-004 (P1) | §8.1 tiers include validation and test reference samples. §8.3 defines a pre-registered, group-aware, stratified probability sample: R1 (priority) taken with certainty and R2–R7 mutually exclusive by first match, with π = π(group)·π(target\|group), a selection manifest with SHA-256, independence from model outputs, the same targets for all k, U/unresolved handling, no weak labels in evaluation, sample-level vs HT-weighted reporting, and separate prevalence reporting. §8.4 includes both reference components. §8.5 sizes the full held-out alternative. §15 #16 records the alternatives | Workload recomputed independently: N 826 / 1,676 / 2,676; D 626 / 1,276 / 2,036; totals 96.8 / 169.4 / 290.4, 196.8 / 344.4 / 590.4, 314.1 / 549.7 / 942.4. Full held-out 208.4 / 521.0 / 1,042.0 h. All match. The design is defined and included in the workload, which is what the original finding required | **Closed** |
| RR-0302-001 (P2) | §10 "only on training-partition groups (03.03 decision 17)". §10.1 lists the training-only activities, separates methodology development from model validation, requires exposure-register entries with 7 attributes, and states the future checks. §14 and §15 #17 are consistent. No "development groups" text remains | Consistent with 03.03 spec §3 and decision #17 | **Closed** |
| RR-0302-002 | 76 = 8 + 68 | Recounted from r8 `target_screening_evidence.parquet`: `warden_after_block>0` = 76, `warden_new_block>0` = 8, every one also after-state block | Closed |
| RR-0302-003 | No `defect_attribute`, `path_traversal_possible`, `transition_note`, `non_semantic` or `data_issue = chronology` in the catalog | grep: 0 hits | Closed |
| RR-0302-004 | `not_run` → `initial_pending`, row 17 and row 25, invariants and §12/§13 lifecycle | Consistent | Closed |
| RR-0302-005 | `earlier_history` ≤ t_before; `target_snapshot`/`dated_document` ≤ t_after; §7 = §12 | Consistent | Closed |
| RR-0302-006 | Dependency header | Corrected; stale "not yet committed" wording fixed directly in this pass (now `9d29ebd`), and the corrections report base revision now names `c1cda6f` | Closed |

**No blocking finding remains.** The scientific limitations of §22 and the pilot matters of §25.5 stand. Reference-set sizes, allocation and the per-group cap need owner approval after the 03.06 pilot.

### Re-review log (v0.3)

| Date | Revision | Verdict | Notes |
|---|---|---|---|
| 2026-12-09 | `c1cda6f` + direct text fixes | APPROVED_WITH_NON_BLOCKING_LIMITATIONS | REV-0302-004 and RR-0302-001 closed; RR-0302-002–006 closed; ready for researcher acceptance |
