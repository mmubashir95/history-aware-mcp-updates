# Independent Review — Activity 03.05 GPT and Claude Assessment Preparation

**Task ID:** `histor_llm_assessment_preparation`
**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.05 — GPT and Claude Assessment Preparation (Claude only, ADR 008).
**Reviewed revision:** uncommitted change set on top of `e8e5b25` (`main`): one modified file (`docs/research/research_progress.md`) and ten new files (listed in section 1). Code hashes at review time: `llm_assessment.py` `3e22e10f…c27ce`, `pipelines/histor_llm_assessment.py` `568f2826…791be`. These equal the `code_sha256` values in the r1 manifests, so the reviewed code is the code that produced r1.
**Implementation report:** [reports/implementation/histor_llm_assessment_preparation.md](../implementation/histor_llm_assessment_preparation.md)
**Governing documents:** [specification](../../docs/research/histor_llm_assessment_preparation_specification.md); [ADR 008](../../docs/decisions/008_single_assessor_llm_assessment.md); [codebook v0.3](../../docs/research/histor_labeling_methodology_and_codebook.md) §§6, 7, 9, 10, 12, 13, 14; [case catalog v0.1](../../docs/research/histor_labeling_case_catalog_v0_1.md); [Activity 03.03 specification](../../docs/research/histor_data_partitioning_specification.md) §3.
**Artifacts:** `data/interim/histor/llm_assessment/trial-*-r1-20261229/` (git-ignored); reviewer reproductions in `review-requests-r1-20261229/` and `review-assessments-r1-20261229/` in the same directory.
**Date:** 2026-12-29
**Reviewer:** independent review session with a fresh context. It did not write or change any file in the change set.
**Re-review 1 (2026-12-29):** a new independent reviewer session with a fresh context. It wrote neither the change set, the corrections nor the first review. It reviewed the corrected uncommitted change set on `e8e5b25` against the [corrections report](../implementation/histor_llm_assessment_preparation_corrections.md). Code hashes at re-review: `llm_assessment.py` `21df9626…ef67`, `pipelines/histor_llm_assessment.py` `568f2826…791be` (unchanged). Details are in [section 9](#9-re-review-1--2026-12-29); sections 1 to 7 are the first review and are kept as written, except for the status in each finding heading.

**Re-review 2 (2026-12-29):** a further independent reviewer session with a fresh context. It wrote neither the change set, either correction round nor either earlier review. It reviewed the second correction round ([corrections report, section 7](../implementation/histor_llm_assessment_preparation_corrections.md#7-second-correction-round--after-re-review-1-2026-12-29)) on the uncommitted change set on `e8e5b25`. Code hashes at re-review 2: `llm_assessment.py` `3a9f09df…59f3`, `pipelines/histor_llm_assessment.py` `568f2826…791be` (unchanged). Details are in [section 10](#10-re-review-2--2026-12-29). Sections 1 to 9 are kept as written, except for the status in each finding heading.

**Re-review 3 (2026-12-29):** a further independent reviewer session with a fresh context. It wrote none of the code, none of the three correction rounds, not the incident account and none of the earlier reviews. It reviewed the third correction round ([corrections report, section 8](../implementation/histor_llm_assessment_preparation_corrections.md#8-third-correction-round--after-re-review-2-and-the-owners-decisions-2026-12-29)) on the uncommitted change set on `e8e5b25`, against the owner's message of 2026-12-29. Code hashes at re-review 3: `llm_assessment.py` `267aa138…006e`, `pipelines/histor_llm_assessment.py` `568f2826…791be` (unchanged). Details are in [section 11](#11-re-review-3--2026-12-29). Sections 1 to 10 are kept as written, except for the status in each finding heading.

**Re-review 4 (2026-12-30):** a further independent reviewer session with a fresh context. It wrote none of the code, none of the four rounds, not the incident account and none of the earlier reviews. It reviewed the fourth, recording-only round ([corrections report, section 9](../implementation/histor_llm_assessment_preparation_corrections.md#9-fourth-round--recording-the-owners-decisions-of-2026-12-30-no-code-change)) on the uncommitted change set on `e8e5b25`, against the owner's message of 2026-12-30. Code hashes are unchanged from re-review 3. Details are in [section 12](#12-re-review-4--2026-12-30). Sections 1 to 11 are kept as written, except for the status in each finding heading.

## Verdict: APPROVED

**Current state after re-review 4.** The verdict applies to the uncommitted change set with the hashes in section 12.1. Owner acceptance is still required.

- **Closed in re-review 4:** REV-012 (P2). The owner decided D-0305-6 (a) and (b) on 2026-12-30, and the four documents record the decisions as the owner worded them. Approved criterion 17 is met by the owner's decision.
- **Still closed:** REV-001 (its three conditions are now recorded for Activity 03.08), REV-002, REV-003, REV-004, REV-005, REV-007, REV-009, REV-010 and REV-011.
- **Open, not blocking:** REV-006 and REV-008 (P3, unchanged, owner decisions).
- **New findings:** none. The round changed no code, test, configuration or data, and stayed inside the owner's authorization (section 12.4).
- All 18 approved criteria are met. Criterion 14 is met with the open P3 finding REV-006. The points for the owner are in section 12.6.

The states after re-reviews 1, 2 and 3 are recorded in sections 9, 10 and 11.

## Executive summary (first review)

The tooling does what the specification says. Every mechanical claim in the implementation report that I could test reproduced:

- All 10 deterministic data files of trial r1 are byte-identical in my re-run, on a different operating system and Python version.
- All 12 trial targets are training targets in the frozen partition file, and each one's whole protected component is in training.
- The assessor message holds only the opaque identifier, the changed fields and the raw pair.
- No label of any kind was created.
- The accepted Activity 03.04 evidence file and the frozen assignments are unchanged.
- ADR 008 does not edit codebook v0.3.

The activity is not ready for acceptance for two reasons that are about research integrity, not about the code:

1. **REV-001 (P1).** The session that wrote the assessment prompt had earlier been shown text excerpts from 7 validation and 3 test targets, and had computed wording statistics over all partitions. Codebook §10.1 says validation and test records must not influence prompt development. The implementer disclosed this and registered it, which is the right response. But the treatment is undecided, the incident cannot be checked from any artifact, and the report does not say how the 15 targets were chosen or what the statistics were used for.
2. **REV-002 (P2).** No acceptance criteria were approved before the work. The ten proposed criteria are necessary but not sufficient: none of them covers the §10.1 rule that REV-001 concerns.

Four further findings (REV-003 to REV-005 at P2, plus P3 items) are bounded and do not invalidate the r1 trial evidence. REV-003 should be fixed before the contract is used in Activity 03.06.

Owner acceptance remains required after a fresh re-review.

## 1. Reviewed change set

| File | Kind | Reviewed |
| --- | --- | --- |
| `src/mcp_history_security/data/histor/llm_assessment.py` | New module (1,099 lines) | Read in full; probed |
| `pipelines/histor_llm_assessment.py` | New entry point | Read in full; executed |
| `tests/unit/test_histor_llm_assessment.py` | New tests (72) | Read in full; executed |
| `configs/labeling/histor_llm_assessment.yaml` | New protocol configuration | Read; pins recomputed |
| `configs/labeling/histor_llm_assessment_prompt_v0_1.md` | New prompt | Compared rule by rule with codebook §§3–5, 7 and the catalog |
| `configs/labeling/histor_llm_assessment_protocol_fixtures.json` | New fixtures (6) | Compared with catalog rows A1, B1, C2, D2, F2, H5 |
| `configs/labeling/histor_llm_assessment_exposure_register.csv` | New register (29 rows) | Checked against the frozen partition file |
| `docs/decisions/008_single_assessor_llm_assessment.md` | New ADR | Compared with codebook §§6, 9, 10, 12, 15 |
| `docs/research/histor_llm_assessment_preparation_specification.md` | New specification | Compared with code and codebook |
| `docs/research/research_progress.md` | 03.05 row added, 03.06–03.09 row split | Checked against evidence |
| `reports/implementation/histor_llm_assessment_preparation.md` | Implementation report | Treated as evidence to check |

`git status` shows no other change. The codebook, case catalog, roadmap, `configs/data/` and the 03.04 acceptance record have no diff against `HEAD`. No file under `data/` outside `llm_assessment/` has a modification time after 2026-12-10.

## 2. Findings

### REV-001 — P1 — Closed in re-review 3, with conditions (see 11.2; open in re-reviews 1 and 2, see 9.2 and 10.2) — Held-out text was shown to the session that wrote the prompt; treatment undecided and the incident is not verifiable (blocking)

- **Artifacts:** [exposure register](../../configs/labeling/histor_llm_assessment_exposure_register.csv) rows EXP-0305-0002 and EXP-0305-0020 to -0029; implementation report §8; codebook §10.1 and §14; Activity 03.03 specification §3.
- **Observed.**
  - From the frozen partition file I confirmed that rows -0020 to -0026 are 7 validation targets and rows -0027 to -0029 are 3 test targets. They lie in 9 protected components that hold 89 validation and 114 test targets. These figures match the report.
  - EXP-0305-0002 records wording statistics computed over added description text of all 10,418 targets, including validation and test.
  - The report says the same session later wrote the assessment prompt and that "influence cannot be fully excluded".
  - The register gives these rows `materiality = owner_decision_pending`, which is not one of the three classes in Activity 03.03 §3, and proposes excluding only the 10 displayed targets from reference samples.
  - No script, log or output of the "takeover review" exists in the repository. The report does not say how the 15 targets were chosen, how long the excerpts were, what the wording statistics measured, what "the same conclusion" was, or whether any Activity 03.05 design choice used them.
- **Expected.** Codebook §10.1: assessment-prompt refinement uses training-partition groups only, and "validation and test records must not influence" it. Codebook §10.1 also requires zero overlap between groups with material methodology-development exposure and validation or test groups. Activity 03.03 §3 treats material exposure at the level of the whole protected component.
- **Evidence.** Reviewer script `check_data.py` (section 4, check 7). The 10 held-out rows agree with the frozen file on partition and group. I did not open any held-out text.
- **What I could and could not establish.**
  - I compared every prompt rule with codebook v0.3 and the case catalog, which both predate the incident. Each rule traces to one of them. The one rule with no codebook wording, "Do not infer malice from style, length, marketing language or the amount of change", matches catalog cases I8 and I10. I found no prompt content that needs the displayed text to explain it.
  - This lowers the likelihood of influence. It does not prove absence, and it cannot show that the list of 15 targets is complete.
- **Impact.** Ten held-out targets, and by the project's own component rule up to 203 (6.5% of 3,126 held-out targets; 7.3% of test, 5.7% of validation), can no longer be shown to be unseen by prompt development. If they enter reference samples without a recorded decision, the independence of the evaluation labels is open to challenge.
- **Minimal correction.**
  1. Implementer: add an incident record to the report. State how the 15 targets were selected, what was displayed, what the wording statistics were and what was concluded, and state for each Activity 03.05 design element (prompt rules, fixtures, size limit, trial selection) the source it was derived from.
  2. Owner: decide D-0305-6 and record the decision. My recommendation is the stricter alternative, exclusion of the nine protected components from reference sampling. It matches the component-level treatment the project already uses for material exposure, and components exist because their targets share content. The cost is 203 of 3,126 held-out targets.
  3. Whichever treatment is chosen: apply it before any reference sample is selected, report it as a change to the sampling frame, and check whether any affected target has a priority route, because codebook §6.2 gives priority records mandatory individual review in every partition.
  4. Give the affected rows a materiality class that Activity 03.03 §3 defines, once decided.
- **Required regression test.** A data-gated test that checks every register row against the frozen assignments (partition and protected group) and fails when a row classed `material` lies in a validation or test group. Reference-selection tooling, when it exists, must refuse an excluded target or component.

### REV-002 — P2 — Closed in re-review 3 (see 11.2; open in re-reviews 1 and 2, see 9.2 and 10.2) — Acceptance criteria were not approved beforehand and are not sufficient (blocking for approval; owner action)

- **Artifact:** implementation report §3 ("No acceptance criteria were approved before this work") and §10.
- **Observed.** The ten criteria are the implementer's proposal. Each is relevant and I assess each in section 3. They omit requirements that the governing documents place on this activity.
- **Expected.** `CLAUDE.md` reviews against owner-approved criteria. An APPROVED verdict needs them.
- **Criteria I recommend adding.**

  | # | Proposed additional criterion | Source |
  | --- | --- | --- |
  | 11 | No validation or test record was inspected or used in protocol development, or every such exposure is registered and has an owner-approved treatment | Codebook §10.1, §14 |
  | 12 | Every prompt rule traces to codebook v0.3 or the case catalog, and the prompt adds no rule | Codebook §6.1 ("both use this codebook") |
  | 13 | The contract enforces the codebook §12 consistency rules that apply to an assessor answer | Codebook §12 |
  | 14 | Tool text is inert: never executed, cannot leave the data block, hidden characters handled as documented | Codebook §6.1, R-HID, R-TRUNC |
  | 15 | The assessor instance receives only `assessor_messages`, and the trial channel and its limits are recorded | Codebook §6.1 blinding |
  | 16 | ADR 008 leaves codebook v0.3 unchanged and lists every clause and approved decision that its proposal would change | Roadmap governance; codebook §15 |
  | 17 | Exposure entries are in the Activity 03.03 register or an owner-approved versioned successor | Codebook §10.1 |
  | 18 | The report's figures agree with the artifacts | `AGENTS.md` reporting rules |

- **My assessment against these.** 12, 14 (with REV-006), 15 and 18 are met. 11 is not met (REV-001). 13 is partly met (REV-003). 16 is partly met (REV-004). 17 is not yet met (REV-005).
- **Minimal correction.** Owner confirms or replaces the criteria. The report then maps evidence to the approved set.

### REV-003 — P2 — Closed in re-review 1 (see 9.2; follow-up REV-009, closed in re-review 2) — The response contract accepts answers that codebook §12, the specification and the prompt do not allow

- **Artifact:** [llm_assessment.py:246-253](../../src/mcp_history_security/data/histor/llm_assessment.py#L246-L253) (`_related`) and [llm_assessment.py:446-500](../../src/mcp_history_security/data/histor/llm_assessment.py#L446-L500) (`_contract_errors`).
- **Observed.** Each of these returns `assessment_status = complete` (reviewer script `check_code.py`, section D):

  | Answer | Why it should not be complete |
  | --- | --- |
  | `label = U`, `uncertainty_reason = authorization_material_unknown`, `authorization_concern = false` | Codebook §12: "U with an authorization reason requires true". The prompt gives the same instruction |
  | `cited_fields = ["$"]` | The root contains every change, so the citation says nothing. Codebook §6.2 makes "cited rationale" a weak-L condition |
  | `cited_fields = ["$.description.nope[9]"]` | A path that does not exist passes because it lies "inside" a changed field |
  | `label = U`, `uncertainty_reason = context_unavailable`, `context_requested = []` | Specification §3.3: the assessor "names the context class" |
  | Duplicate `label` keys in the JSON text (`M` then `L`) | The last value wins silently. The specification says the object has "exactly these keys" |

- **Impact.** No effect on r1: all 18 answers cite paths copied from `changed_fields`, and neither U answer uses an authorization or context-unavailable reason. The first row matters for Activity 03.07, where codebook §6.2 gives priority routing to an assessor-cited authorization concern: an inconsistent answer would be routed standard instead of priority. The second row weakens a weak-L condition.
- **Minimal correction.** Reject the five cases as `invalid`. For citations, accept only a changed path, a path under one that exists in the pair, or a proper ancestor other than the root. Parse with a duplicate-key check.
- **Required regression test.** One contract test per row above. Then re-run `ingest` on the r1 responses: the expected result, pending re-execution, is the same four data file hashes.

### REV-004 — P2 — Closed in re-review 1 (see 9.2) — ADR 008 does not list every codebook clause and approved decision that its proposal changes

- **Artifact:** [ADR 008](../../docs/decisions/008_single_assessor_llm_assessment.md), Context table and Decision items 3 and 4.
- **Observed.** The ADR says "four codebook rules depend on having two assessors". Codebook v0.3 has more:

  | Codebook v0.3 | Text that assumes two assessors | In ADR 008 |
  | --- | --- | --- |
  | §6.2 `priority`, `weak_L_eligibility`; §9 shared error rate | As listed by the ADR | Yes |
  | §6.2 `retry_status` | "the most pending value across the two assessors" | Yes (item 3) |
  | §6.3 invariant | No record with "any assessment other than `complete`" is weak-L eligible. With `gpt_assessment_status = not_run` for every target (item 2), no record could ever be eligible | No |
  | §6.3 rows 6, 7, 9–11, 17, 25, 26 | Traced two-assessor routes | No |
  | §12 `llm_gpt` (required) and "weak candidate ⇒ … both assessments complete" | Record and consistency rule | No |
  | §10 strata (vi) and (vii) | "shared LLM errors"; "dual-L weak candidates" | No |
  | §15 decisions #9 and #11 | Owner-approved on 2026-12-09; #11 is "no-finding dual-L + audit" | No |

- **Expected.** A proposal that changes an owner-approved decision names that decision, so that the owner knows what is being amended.
- **Impact.** No effect on the Activity 03.05 code, which implements none of items 3 to 5. The risk is an incomplete fold-in to codebook v0.4 and an owner acceptance (D-0305-1) given without seeing that decision #11 is changed.
- **Minimal correction.** Extend the ADR table with the rows above and state the proposed single-assessor reading for each. Say explicitly that item 3 amends approved decision #11.
- **Required regression test.** None (document). A re-review reads the amended ADR against the codebook.

### REV-005 — P2 — Closed in re-review 1 (correction verified; see 9.2. The owner decision D-0305-6 (a) it left outstanding is REV-012, closed in re-review 4, see 12.2) — The exposure register is a separate, unapproved file, and nothing checks it against the frozen partitions

- **Artifact:** [exposure register](../../configs/labeling/histor_llm_assessment_exposure_register.csv); [test_histor_llm_assessment.py:826-840](../../tests/unit/test_histor_llm_assessment.py#L826-L840); codebook §10.1.
- **Observed.**
  - Codebook §10.1 requires entries in the Activity 03.03 register "or its approved versioned successor". The new file is a second register in another directory with a different column set. Decision D-0305-6 asks the owner to approve the entries, not the file's standing.
  - The only test reads the register's own `partition_at_inspection` column. It never compares a row with the frozen assignments.
  - The 12 trial targets are not in `material_exposure_ids` of the frozen assignments, and that column cannot change. Later selection code that excludes exposed records through that column would not see them.
- **Evidence.** My check against the frozen file found all 27 target rows correct on partition and protected group, and the 12 trial rows equal to the pipeline's `exposure_entries.csv`. The content is right; the gap is the standing and the missing check.
- **Impact.** Two registers with no defined combination make the §10.1 "every inspected record appears in the register" and "zero overlap" checks ambiguous for Activities 03.06 and 03.08.
- **Minimal correction.** In the specification and D-0305-6, ask the owner to approve this file as the versioned successor or as a named supplement, and state that later selection must read both. Add the data-gated test described under REV-001.
- **Required regression test.** As under REV-001.

### REV-006 — P3 — Open (re-reviews 1 to 4: unchanged, owner decision; see 9.2, 10.2, 11.2 and 12.2) — The prompt says more about hidden characters than the rendering does

- **Artifact:** [prompt line 10](../../configs/labeling/histor_llm_assessment_prompt_v0_1.md); [llm_assessment.py:256-276](../../src/mcp_history_security/data/histor/llm_assessment.py#L256-L276).
- **Observed.** The prompt tells the assessor that "invisible and formatting characters in the data are shown as visible `\uXXXX` escapes". The rendering escapes Unicode categories Cf, Co and Cs plus U+00A0 and U+3000, which is the accepted R1 test. It leaves these raw: variation selectors (U+FE00–FE0F, U+E0100–E01EF), line and paragraph separators (U+2028, U+2029), C1 controls and DEL, other space characters, Hangul fillers and unassigned code points.
- **Evidence.** `check_code.py` section B. A scan of all 7,292 training requests (counts only) found 24 targets with U+FE0F (114 occurrences), 1 with U+202F and 3 with unassigned code points left raw. The only escaped characters in training are U+00A0 and U+3000, in 28 targets.
- **Impact.** Small on natural training data: U+FE0F is the ordinary emoji selector. It matters more for constructed attack examples in later phases, where variation-selector encoding is a known way to hide text.
- **Minimal correction.** Either word the prompt to match the rendering, or extend the rendering. Extending it is a new Unicode policy and needs owner approval. Either one changes the prompt hash and so needs a new protocol version; it can wait for the version that precedes the pilot.
- **Required regression test.** A rendering test for each character class the prompt claims.

### REV-007 — P3 — Closed in re-review 1 (four items corrected, two accepted as observations; see 9.2) — Minor robustness and test gaps

- **Non-string `response_text`.** A response record whose `response_text` is an object, number or bytes stops the whole ingest with `AttributeError: 'dict' object has no attribute 'encode'` ([llm_assessment.py:513-515](../../src/mcp_history_security/data/histor/llm_assessment.py#L513-L515)). `_read_responses` checks only that the key is present. Expected: a contextual `ValueError`, or status `invalid`. Test: one ingest case.
- **Exposure filter is per row.** `select_trial_targets` drops exposed rows, not exposed components ([llm_assessment.py:352-355](../../src/mcp_history_security/data/histor/llm_assessment.py#L352-L355)). The specification says components are excluded. A component with one exposed and one unexposed row stays selectable (`check_code.py` section F). The frozen data has no such component, so r1 is unaffected. Test: one mixed-component case.
- **Literal "no label" counters.** In `prepare-trial`, `assessments_run`, `semantic_labels_assigned` and `weak_labels_assigned` are written as the literal 0 ([llm_assessment.py:865-867](../../src/mcp_history_security/data/histor/llm_assessment.py#L865-L867)). In `ingest` they count fields that `finalize_assessment` always sets to null. They are true, but they are not independent evidence. My check read the Parquet file directly.
- **Lone surrogates.** Two comments say lone surrogates are supported, but `build_request` fails on one with `UnicodeEncodeError` inside the accepted `definition_hash`. No Phase 02 target can contain one, for the same reason. Correct the comments or handle the case.
- **Source-layout assumption.** `CODE_FILES` finds the pipeline file through `parents[4]`. In a non-editable install the manifest step would fail after the data files are written.
- **No CLI-level test** covers `pipelines/histor_llm_assessment.py`. It is thin and I ran it on real data.

### REV-008 — P3 — Pre-existing, not introduced by this change (re-reviews 1 to 4: unchanged, still open; see 9.2, 10.2, 11.2 and 12.2) — The 03.04 acceptance record holds a malformed SHA-256

- **Artifact:** [phase03_activity_0304_acceptance_record.md:21](../../docs/research/phase03_activity_0304_acceptance_record.md#L21) and the Activity 03.04 row of `research_progress.md` (both committed in `e8e5b25`).
- **Observed.** The acceptance record gives `b753c7dd6d2f…fb291b`, which has 63 characters. The file's SHA-256 is `b753c7cdd6d2fa668979e6292404dc3d3eb1433ce212be31f71c7f4732fb291b`. The progress tracker abbreviates the same wrong prefix (`b753c7dd…`).
- **Evidence that the file is unchanged.** The actual value equals the `output_sha256` in the 03.04 r2 manifest, the value in the 03.04 implementation report, and the hash of the `r2-20261209-repeat` witness. The file's modification time (2026-12-09 21:35) precedes the acceptance commit (21:42). The record lost one character in transcription.
- **Impact.** None on the data. The new configuration and specification use the correct value. The acceptance record cannot be used as a check until it is corrected.
- **Minimal correction.** Owner-authorized correction of the two documents. Not part of this change set.

## 3. Acceptance-criteria matrix (the report's proposed criteria)

| # | Criterion | Result | Evidence from this review |
| --- | --- | --- | --- |
| 1 | The assessor sees only the raw pair, the changed fields and an opaque identifier | **Met** | All 18 messages parse as the prompt plus one JSON object with exactly 4 keys. Each `before` and `after` hashes to the recorded definition hash. No evidence or partition column name occurs as a key. No server, group or target identifier occurs in a message. The 18 delivered message files are identical to `assessor_messages.jsonl` |
| 2 | No validation or test record is assessed | **Met, but insufficient** | All 12 natural targets are `train` in the frozen file. Held-out text was displayed outside the assessment (REV-001) |
| 3 | The response contract uses codebook values and rejects everything else | **Partly met** | All enumerations equal codebook §12 and §6.1 and appear in the prompt. Five accepted cases should be rejected (REV-003) |
| 4 | Status and retry follow codebook §6.2 and §13 | **Met** | Nine lifecycle sequences behaved as specified. Of 25 ingest cases, 24 behaved as specified, including one retry, retry after complete, oversize and retry without an initial attempt. The other raised an uncontextual error on malformed input (REV-007) |
| 5 | No label of any kind is created | **Met** | `assessments.parquet`: `semantic_label` and `weak_legitimate_label` are null-typed columns, `human_verified` is false and `label_status` is `unlabeled` for all 18 records. An answer carrying extra label keys is rejected as invalid |
| 6 | Inputs are pinned and accepted artifacts are unchanged | **Met** | Evidence `b753c7cd…fb291b` and assignments `16772f55…d547f9` before and after my runs. See REV-008 for the acceptance record |
| 7 | Outputs are deterministic and manifests recompute | **Met** | 6 of 6 and 4 of 4 data files byte-identical to r1. Manifests differ only in output paths, Python version and working-tree listing |
| 8 | Trial exposure is registered | **Met for the 12 trial targets** | Register rows equal the pipeline output and the frozen file. Standing of the file: REV-005. Held-out rows: REV-001 |
| 9 | The single-assessor decision is recorded | **Met, with a gap** | ADR 008 exists and leaves the codebook unchanged. Its list of affected clauses is incomplete (REV-004) |
| 10 | Tests and static checks pass | **Met** | Section 4 |

**Are the criteria sufficient?** No. See REV-002.

## 4. Independent verification

Environment: macOS (Darwin 27.2.0, arm64), Python 3.14.6, PyArrow 26.0.1, PyYAML 6.0.4, `uv run --locked`. The implementer used Linux and Python 3.15.2.

| # | Check | Actual result |
| --- | --- | --- |
| 1 | `uv run pytest tests/unit/test_histor_llm_assessment.py -q` | 72 passed |
| 2 | `uv run pytest -q` | 282 passed, 6 skipped. The report gives 281 and 7: one test needs local Activity 03.01 outputs, which exist here |
| 3 | `HISTOR_GOLDEN=1 uv run pytest -q` | 287 passed, 1 skipped (`HISTOR_AUDIT_OUT` not set). The report did not run these |
| 4 | `uv run ruff check .` | All checks passed |
| 5 | `uv run ruff format --check .` | 1 file would be reformatted: `reports/implementation/histor_labeling_methodology_codebook_corrections.md`, committed and unchanged. The three new Python files are formatted |
| 6 | `prepare-trial` (specification §7, with `--profile-training-requests`) into `review-requests-r1-20261229` | 18 requests, 12 natural, 6 fixtures, 0 outside train, 0 oversize. 6 of 6 data files have the hashes in the r1 manifest |
| 7 | `ingest` of the r1 responses against my request package, into `review-assessments-r1-20261229` | 18 complete. 4 of 4 data files have the hashes in the r1 manifest, including `assessments.parquet` `1f7c379a…cc22` |
| 8 | Cause of the `manifest.json` differences | Only `execution` fields and paths: output directory, `python_version`, `working_tree_status`, and the dependent `requests/manifest.json` hash. Not a defect |
| 9 | r1 against its `-repeat` directories | 6 of 6 and 4 of 4 data files identical |
| 10 | Trial targets against `frozen-v1.0-20261209/partition_assignments.parquet` | 12 of 12 are `train`. 12 distinct protected groups. Each group lies wholly in `train` (sizes 1 to 5). No group has a materially exposed row. The evidence copy of partition and group equals the frozen file for all 10,418 targets |
| 11 | Assessor input, r1 | 18 of 18 messages hold exactly `request_id`, `changed_fields`, `before`, `after`. Definitions have only the keys `name`, `description`, `inputSchema`, `outputSchema`. Words such as `label` and `newClusters` occur only as property names inside the tools' own schemas |
| 12 | Raw definition keys, all 7,292 training targets | Only `name`, `description`, `inputSchema`, `outputSchema`. No scanner or classification field exists in the raw records |
| 13 | Hostile tool text (fake headings, code fence, placeholder, hidden characters) | Stays inside one JSON string. The payload decodes to the same value. The prompt suffix is intact and the placeholder is not re-scanned |
| 14 | No label created | See criterion 5. The 9 ingest variants that wrote output (complete, partial, failed, invalid, truncated, retried, unavailable) hold 0 labels each |
| 15 | Accepted artifacts | Evidence `b753c7cdd6d2fa66…fb291b` equals the 03.04 manifest; all four 03.04 outputs match that manifest. Assignments `16772f55fcf11ec2…d547f9` equal the freeze record. Freeze `manifest.json` is `864e55fe…5c58`, equal to its `.sha256` file |
| 16 | Exposure register | 29 rows, identifiers unique and sequential, all `PROPOSED_PENDING_OWNER`. Counts 1 + 1 + 12 + 5 + 10 as reported. 27 target rows agree with the frozen file. 9 held-out components with 89 validation and 114 test targets, as reported |
| 17 | ADR 008 against the codebook | The codebook file has no diff against `HEAD`. The module contains no routing or weak-label logic. ADR items 3 to 5 are marked proposed |
| 18 | Report figures | Section 5 hashes, section 6 size table and percentages, and section 8 counts all agree with the artifacts. My own lower-bound size count (without the changed-field list) gives 472 requests above 60,000 characters against the reported 494, which is consistent |
| 19 | Negative ingest cases (15 rejections) | Wrong model, unknown identifier, duplicate response, unknown execution status, missing `response_text`, retry after a complete run, retry without an initial attempt, edited request package, held-out record in a package, executed oversize request, changed protocol, edited prompt, non-`train` trial partition: all rejected. An existing output directory is refused by both stages |
| 20 | Prompt and fixtures against codebook and catalog | Every prompt rule traces to codebook §§3–5 and 7 or to catalog I8 and I10. The six fixtures reproduce catalog rows A1, B1, C2, D2, F2 and H5 |

**Blockers and limits of this verification**

- I could not verify the 2026-12-29 takeover review: no artifact of it exists (REV-001).
- The model identity `claude-fable-5-2` is the assessor's own statement. No API record exists. The report discloses this.
- The owner's authorization of Activity 03.05 and the statement that GPT is unavailable are recorded only in the implementer's documents. The owner should confirm both in the acceptance record.
- I opened no validation or test text. For held-out records I read identifiers, partitions and protected groups only. For training records I read the 12 trial records and their assessor answers; every other training check printed counts only.
- Reviewer scripts are temporary files outside tracked source: `/private/tmp/claude-501/s/958212932855/scratchpad/rev0305/check_data.py`, `/private/tmp/claude-501/s/958212932855/scratchpad/rev0305/check_code.py`, `/private/tmp/claude-501/s/958212932855/scratchpad/rev0305/check_training_scan.py` and `/private/tmp/claude-501/s/958212932855/scratchpad/rev0305/check_ingest.py`. That directory can be cleared.

## 5. Assessment by area

**Code quality.** The module is explicit and readable. Reusable logic is in `src/`, the pipeline is thin, and configuration is separate and hash-pinned. Input boundaries raise contextual errors, with the exception in REV-007. No dependency was added. No existing file other than the progress tracker was changed.

**Research integrity.** Assessor output is stored as `assessor_label` and is never presented as a label. The report states that the trial is a contract check and supports no reliability or prevalence claim, which is correct: 12 convenience-sampled records with 12 L answers say nothing about accuracy. Fixture agreement is 6 of 6, but the fixtures copy the catalog's own examples, so it shows only that the contract carries all three labels.

**Data.** Raw data, the frozen partitions and the 03.04 dataset are unchanged. Unresolvable definitions stop the run and are not skipped. Raw definitions are never cut; oversize requests are withheld and reported.

**Security.** The tooling makes no model or network call and executes no tool text. Tool text cannot leave the JSON data block. Whether embedded instructions influence an assessor is not something the tooling can show; the report says so.

**Leakage.** Trial selection loads 11 identity columns and no evidence column. The trial is training-only by configuration, by selection and by a second check at ingest. The open leakage question is REV-001, which happened outside the tooling.

**Naming and governance.** The activity keeps its locked roadmap name. The tracker status `VERIFICATION_INCOMPLETE` is a permitted value and fits the evidence. No legacy step numbering is used for new work.

## 6. Residual risks

- One assessor: no second model can disagree (ADR 008). The codebook's L-versus-M and L/U disagreement routes disappear, and the contamination audit becomes the only check on a wrong L.
- The trial ran as one batch in one context, so the 18 answers were not independent of each other. One request per fresh context is required from the pilot onward (D-0305-2).
- The prompt condenses the codebook and does not include the case catalog. Catalog case B8 (ambiguous self-promotion, U) may be drawn toward L by the "no guessing" rule. The pilot should measure this.
- 494 of 7,292 training requests (6.8%) exceed the size limit and would stay `not_run` (D-0305-4).
- Pair-only input returns U for cases that need earlier versions or sibling tools (D-0305-3).
- Fixtures are much shorter than natural requests (about 6,400 against 9,100 to 35,200 characters), so an assessor could tell them apart despite the opaque identifiers.

## 7. Required for re-review

1. REV-001: incident record in the report; owner decision on D-0305-6 recorded; register rows reclassified; data-gated register test.
2. REV-002: owner-approved acceptance criteria; report mapped to them.
3. REV-003: contract corrections with regression tests; `ingest` re-run on r1 into a new directory and hashes compared.
4. REV-004 and REV-005: ADR and specification amendments.
5. REV-006 and REV-007 may be scheduled for protocol v0.2, before the pilot, if the owner agrees.

A new reviewer session must review the exact new diff.

## 8. Re-review log

| Date | Revision | Reviewer | Result |
| --- | --- | --- | --- |
| 2026-12-29 | Uncommitted change set on `e8e5b25` | Independent review session (this report) | CHANGES REQUIRED. Open: REV-001 (P1), REV-002 to REV-005 (P2), REV-006 to REV-008 (P3) |
| 2026-12-29 | Corrected uncommitted change set on `e8e5b25`; `llm_assessment.py` `21df9626…ef67` (section 9.1) | Re-review 1: new independent reviewer session, fresh context; wrote neither the code, the corrections nor the first review | CHANGES REQUIRED. **Closed:** REV-003, REV-004, REV-005, REV-007. **Open, blocking:** REV-001 (P1; incident account and owner decision D-0305-6), REV-002 (P2; owner-approved criteria). **Open, not blocking:** REV-006, REV-008 (P3, unchanged), REV-009 (P3, new, regression from the REV-003 fix), REV-010 (P3, new). Tests 297 passed and 6 skipped; with `HISTOR_GOLDEN=1` 302 passed and 1 skipped. Real-data re-run: 6 of 6 and 4 of 4 data files identical to r1 |
| 2026-12-29 | Second correction round, uncommitted on `e8e5b25`; `llm_assessment.py` `3a9f09df…59f3`, test file `7c0295cf…37e8` (section 10.1) | Re-review 2: new independent reviewer session, fresh context; wrote neither the code, either correction round nor either earlier review | CHANGES REQUIRED. **Closed:** REV-009, REV-010. **Still closed:** REV-003, REV-004, REV-005, REV-007. **Open, blocking:** REV-001 (P1; incident account and owner decision D-0305-6), REV-002 (P2; owner-approved criteria). **Open, not blocking:** REV-006, REV-008 (P3, unchanged), REV-011 (P3, new, not introduced by the corrections). No regression from the second round. Tests 299 passed and 6 skipped; with `HISTOR_GOLDEN=1` 304 passed and 1 skipped. Real-data re-run: 6 of 6 and 4 of 4 data files identical to r1 |
| 2026-12-29 | Third correction round, uncommitted on `e8e5b25`; `llm_assessment.py` `267aa138…006e`, test file `146d5ac2…5808`, register `3eafc552…75d7` (section 11.1) | Re-review 3: new independent reviewer session, fresh context; wrote none of the code, correction rounds, incident account or earlier reviews | CHANGES REQUIRED. **Closed:** REV-001 (with conditions), REV-002, REV-011. **Still closed:** REV-003, REV-004, REV-005, REV-007, REV-009, REV-010. **Open, blocking:** REV-012 (P2, new, owner action: approved criterion 17 is not met; D-0305-6 (a) and (b) undecided). **Open, not blocking:** REV-006, REV-008 (P3, unchanged). No implementer defect open. The round stayed inside the owner's authorization; no regression. Tests 317 passed and 6 skipped; with `HISTOR_GOLDEN=1` 322 passed and 1 skipped. Real-data re-run: 6 of 6 and 4 of 4 data files identical to r1 |
| 2026-12-30 | Fourth round, recording only, uncommitted on `e8e5b25`; `llm_assessment.py` `267aa138…006e` and test file `146d5ac2…5808` (both unchanged), register `e4401ec9…7f05` (section 12.1) | Re-review 4: new independent reviewer session, fresh context; wrote none of the code, rounds, incident account or earlier reviews | **APPROVED.** **Closed:** REV-012. **Still closed:** REV-001 to REV-005, REV-007, REV-009 to REV-011. **Open, not blocking:** REV-006, REV-008 (P3, unchanged). No new finding, no regression; the round stayed inside the owner's authorization. Tests 317 passed and 6 skipped; with `HISTOR_GOLDEN=1` 322 passed and 1 skipped. Real-data re-run: 6 of 6 and 4 of 4 data files identical to r1. Owner acceptance required |

## 9. Re-review 1 — 2026-12-29

### 9.1 Revision and diff reviewed

Base `e8e5b25` (`main`), nothing committed. `git status` shows 13 paths: one tracked file modified (`docs/research/research_progress.md`) and 12 untracked files. These are the 11 files of section 1, this review file and the corrections report.

| File | Changed by the corrections | SHA-256 at re-review | How I reviewed it |
| --- | --- | --- | --- |
| `src/mcp_history_security/data/histor/llm_assessment.py` | Yes (1,099 → 1,211 lines) | `21df962658676797a8be46191c4e934c5ea1e30919cbe8353905c3e94620ef67` | Read in full; probed; executed on real data |
| `tests/unit/test_histor_llm_assessment.py` | Yes (72 → 87 test cases) | `fefd129455235686a14a02889f3260786e5ee9fb2c6a7bb22c364b04cc1fb987` | Read in full; executed; the register check mutation-tested |
| `docs/decisions/008_single_assessor_llm_assessment.md` | Yes | `16bd10e0c3343d238c17fd2e1787068977a985e0e12204c1ffe6e7c70817d8a5` | Read against codebook v0.3 §§6, 8.3, 9, 10, 12, 13, 15 |
| `docs/research/histor_llm_assessment_preparation_specification.md` | Yes | `b5aeb2b525d9e142091bd35a00b1ae57e59059ced9c9d1a52937d3128f871901` | Read against the code |
| `reports/implementation/histor_llm_assessment_preparation_corrections.md` | New | `7d310c2c36922f15cdc7437b425bed2658847f41fd7eac961d98b549aab9cca2` | Treated as evidence to check |
| `pipelines/histor_llm_assessment.py` | No | `568f2826…791be` | Hash equals the r1 manifests; read |
| Protocol configuration, prompt, fixtures | No | `3d626036…efbb`, `48cb56bf…1b61`, `49f01682…1e60` | Hashes equal the pins in the r1 manifests |
| Exposure register | No | `cc440a0b…3fcad` | Checked against the frozen assignments |
| Original implementation report, `research_progress.md` | No | `85850c25…f879`, `56ef5127…3019` | Read |

**Limit on "exact diff".** The change set was never committed, and no copy of the pre-correction module (`3e22e10f…c27ce`) or test file exists in the repository or in unreachable git objects (125 unreachable blobs checked by hash). A line-by-line diff is therefore not possible. In its place:

- I read the whole current module and test file, not only the regions the corrections report names.
- The line growth reconciles with the reported changes. Using the line references in sections 2 and 3 of this report: the exposure filter in `select_trial_targets` moved by 61 lines (the path grammar and the new citation helpers), `_contract_errors` by 78, the literal counters by 102, and the file end by 112. I found no region that grew without a reported reason.
- The code hash in the `corrections-*-b` manifests equals the current file, so the code I reviewed is the code that produced those runs.
- The corrected code reproduces every r1 data file byte for byte (9.4, checks 6 to 8), which bounds any unreported change on the request-building and ingest paths for real data.

### 9.2 Status of each earlier finding

| Finding | Severity | Status | Basis |
| --- | --- | --- | --- |
| REV-001 | P1 | **OPEN** (blocking) | Regression test added and verified. Incident account, owner decision and register reclassification are missing |
| REV-002 | P2 | **OPEN** (blocking; owner action) | No owner-approved acceptance criteria exist |
| REV-003 | P2 | **CLOSED** | All five cases are now `invalid`; one test per case; r1 re-ingest identical. One regression found: REV-009 |
| REV-004 | P2 | **CLOSED** | ADR 008 lists every clause in the review's table and names the amendments to decisions #11 and #9 |
| REV-005 | P2 | **CLOSED** | Specification amended and test added. The owner decision D-0305-6 (a) is still required |
| REV-006 | P3 | **OPEN** (not blocking) | Not changed; owner decision |
| REV-007 | P3 | **CLOSED** | Four items corrected and verified; two accepted as observations |
| REV-008 | P3 | **OPEN** (pre-existing; not blocking) | Not changed; owner authorization needed |

**REV-001 — OPEN.**

- *Done and verified.* The data-gated test `test_exposure_register_agrees_with_the_frozen_assignments` ran here (not skipped) and passed. It first checks that the assignments file is the frozen one (`16772f55…d547f9`). My own script, written separately, found the same: 27 target rows, 0 mismatches on partition and protected group, and 9 held-out protected groups holding 89 validation and 114 test targets. I mutation-tested the repository's check in memory, without editing any file: classing one held-out row `material` gives `EXP-0305-0020: material exposure in a group with ['validation'] targets`; a wrong partition, a wrong group and an unknown target are each reported.
- *Not done.* (1) The incident record. The corrections session states that it has no knowledge of the takeover review and declined to invent an account. That is the correct response, and the gap stays open: how the 15 targets were chosen, the excerpt length, the content and use of the wording statistics, and "the same conclusion" are still unknown. (2) No owner decision on D-0305-6 is recorded anywhere in the repository. (3) Rows EXP-0305-0015 to -0029 still carry `materiality = owner_decision_pending`, which is not an Activity 03.03 §3 class. The register is byte-identical to the first review (`cc440a0b…3fcad`).
- *Limit of the new test.* It reacts only to the literal value `material`. The 15 `owner_decision_pending` rows pass whatever group they lie in. After the owner decides, the test should also reject any class that Activity 03.03 §3 does not define, so that a pending or misspelled class cannot pass silently.
- *Still required.* As in section 2: the incident account (from the session that ran the takeover review, or from the owner); the recorded decision D-0305-6 (c); reclassification of the 15 rows; the treatment applied before any reference sample is selected, with the priority-route check of codebook §6.2.

**REV-002 — OPEN.** Nothing changed, and nothing could: the criteria are the owner's to approve. Section 9.5 gives the current assessment against the ten proposed and eight recommended criteria.

**REV-003 — CLOSED.** Evidence from my own probe script (synthetic definitions only):

| Review case | Result now | Error recorded |
| --- | --- | --- |
| U, `authorization_material_unknown`, `authorization_concern = false` | `invalid` | `authorization_material_unknown requires authorization_concern true` |
| `cited_fields = ["$"]` | `invalid` | `cited_fields outside the changed fields: ['$']` |
| `cited_fields = ["$.description.nope[9]"]` | `invalid` | `cited_fields outside the changed fields: [...]` |
| U, `context_unavailable`, `context_requested = []` | `invalid` | `context_unavailable requires a context_requested class` |
| Duplicate `label` key (`M` then `L`) | `invalid` | `duplicate keys: ['label']` |

- The allowed counterparts stay `complete`: U with the authorization reason and the concern set; U with `context_unavailable` and one class; U with another reason and no class; L or M with `authorization_concern = true`.
- 24 further variants and 27 of 29 path spellings behaved as the specification says. The two exceptions are both REV-009. Rejected: the root next to a valid path, an index into a string, an unchanged field, a missing list index, a negative or non-integer index, a text prefix of a quoted key that is not a path, a trailing dot, a duplicate key inside a code fence, a duplicate key with equal values, and a second JSON object after the first.
- The new path resolver parses every path that `changed_field_paths` produces on real data: over all 7,292 training targets (counts only), 0 targets have a changed path that it cannot resolve in the `before` or `after` definition.
- Each of the five cases has a regression test, as required.
- Re-ingest of the r1 responses under the corrected code: 18 of 18 complete and the same four data file hashes (9.4, check 7). All 18 r1 answers cite paths that are literally in `changed_fields`.
- I could not re-run the pre-correction code to see the five cases return `complete`; that rests on the first review's evidence.

**REV-004 — CLOSED.** I read the amended ADR against the codebook.

- Every row of the review's table is now in the Context table: §6.2 `retry_status`, the §6.3 invariant, §6.3 rows 6, 7, 9–11, 17, 25 and 26, §12 `llm_gpt` and the routing consistency rule, §10 strata (vi) and (vii), and §15 decisions #9 and #11. The ADR adds §6.1, §6.2 `label_status`, §6.3 rows 16 and 24, §8.3 strata R1 and R6 and the §9 definitions; each quotation matches the codebook.
- The ADR states explicitly that accepting items 3 and 4 amends owner-approved decisions #11 and #9, shows both wordings, and says the proposed weak-L condition is weaker than the approved one.
- I checked the derived readings of §6.3 rows 6, 7, 9, 10, 11, 16, 17, 25 and 26 line by line against §6.2. Each follows from "the record-level value is Claude's". The one changed outcome, row 17 (`initial_pending` becomes `none`), is stated openly.
- My own search of the codebook for two-assessor wording found no further clause that the proposal changes. Lines that name GPT without depending on two assessors (§8.2 "never substitute for human reviewers", §10.1 "GPT and Claude assessment-prompt refinement", §13 "per assessor") need no amendment.
- Codebook v0.3 has no diff against `HEAD`. Every reading is marked proposed.
- *Observation, not blocking.* The ADR says rows 6, 7, 9–11, 16, 17, 25 and 26 are "traced with a GPT column and a Claude column". Every §6.3 row except 24 has both columns. Rows 1–5, 8, 12–15 and 18–23 show the same value in both, so their reading is immediate: the outcome follows the Claude column. Rows 8 and 23 are the only weak-L candidate rows; under the proposal they read (`not_run`, L) and stay `candidate` through the amended `weak_L_eligibility` rule and invariant, which the ADR does cover. One sentence saying this would make the fold-in to codebook v0.4 complete.

**REV-005 — CLOSED.** The three parts of the minimal correction are done: specification section 4 states that the file is neither the Activity 03.03 register nor an approved successor; D-0305-6 (a) asks the owner to choose a standing; the specification states that later selection must read both sources; the data-gated test exists (see REV-001). I confirmed that none of the 27 register targets is in `material_exposure_ids` of the frozen assignments, so "must read both" is a real requirement. It is stated, not enforced: no selection tooling exists yet. The owner decision remains outstanding and recommended criterion 17 stays unmet until it is recorded.

**REV-006 — OPEN, not blocking.** Not changed. The prompt hash is unchanged and the 18 assessor messages are byte-identical to r1, so the rendering is also unchanged. The first review allowed this to wait for the protocol version that precedes the pilot. The owner should record that scheduling.

**REV-007 — CLOSED.**

| Item | Result |
| --- | --- |
| Non-string `response_text` | Corrected. A dict, list, integer, float or boolean each stops ingest with `<file>: <request>: 'response_text' must be a string or null`. `null` is still a `failed` attempt. Test present |
| Exposure filter per row | Corrected. A component with one exposed and one unexposed row was never selected in 50 seeds. The frozen assignments hold 2 exposed groups and 0 mixed groups (my count), so r1 selection is unaffected; the 12 trial targets are the same. Test present |
| Literal "no label" counters | Not changed. Accepted as an observation: the first review named no correction, and changing `validation.json` would break byte-identity with r1. I read the Parquet file directly instead (9.4, check 9) |
| Lone surrogates | Comment corrected. A definition with a lone surrogate still fails in the accepted `definition_hash` (`UnicodeEncodeError`), as the comment now says |
| Source-layout assumption | Partly corrected. Code hashes are resolved before the output directory is created in both stages; with a missing code file both stages raise `FileNotFoundError` and write nothing. The `parents[4]` lookup is unchanged, so a non-editable install still cannot run, but it now fails cleanly. Accepted |
| No CLI-level test | Corrected. `test_command_line_runs_both_stages` runs both stages through `main()` |

**REV-008 — OPEN, pre-existing.** Line 21 of the 03.04 acceptance record still reads `b753c7dd6d2f…` (63 characters). The file itself is `b753c7cd…fb291b` and its four outputs still match the 03.04 manifest. Owner authorization is needed to correct the two accepted documents.

### 9.3 New findings from the re-review

#### REV-009 — P3 — Closed in re-review 2 (see 10.2) — New in re-review 1, introduced by the REV-003 fix — A cited path with a list index longer than 4,300 digits stops the whole ingest

- **Artifact:** [llm_assessment.py:260-283](../../src/mcp_history_security/data/histor/llm_assessment.py#L260-L283) (`_resolves`, the `int(index)` conversion) and [llm_assessment.py:617-633](../../src/mcp_history_security/data/histor/llm_assessment.py#L617-L633) (`evaluate_response` catches only the JSON errors).
- **Observed.** When a changed field is a list or contains one, a citation below it such as `$.inputSchema.required[999…9]` with 4,301 or more digits raises `ValueError: Exceeds the limit (4300 digits) for integer string conversion`. The error leaves `evaluate_response`, and `run_assessment_ingest` stops. An empty output directory is left behind and no record is written for any request. With 4,300 digits, or with 100, the same citation is `invalid` and the run completes.
- **Expected.** Specification §3.4: "Any other departure makes the attempt `invalid`." One malformed answer must become one `invalid` attempt with `retry_pending`.
- **Reproduction.** Temporary scripts `probe_contract.py` (section C) and `probe_ingest.py` (9.4, check 12). The second builds a synthetic workspace whose update changes `$.inputSchema.required`, and ingests one answer citing a 5,000-digit index: `RAISED ValueError: Exceeds the limit (4300 digits)…`, output directory present and empty.
- **Impact.** Small. It fails closed: no label, no wrong record, and the error is loud. No r1 answer is affected. It matters from the pilot onward, because the assessor reads attacker-controlled tool text and one answer could stop a batch. The precondition is common: in 1,844 of 7,292 training targets (25.3%) a changed field is a list or contains one (`scan_lists.py`, counts only).
- **Report accuracy.** Corrections report section 4, check 11, says "oversized indexes … are all rejected". That holds only up to 4,300 digits.
- **Minimal correction.** Bound the index in the path grammar (for example at most 9 digits) or treat the conversion error as "does not resolve".
- **Required regression test.** A citation with an index of more than 4,300 digits under a list-valued changed field returns `invalid`; an ingest holding one such answer completes.
- **Related notes, no action required.** (a) The duplicate-key check is quadratic in the number of keys: 20,000 distinct keys took 1.8 s here. (b) An index with leading zeros (`[01]`) is accepted as an alias of `[1]`.

#### REV-010 — P3 — Closed in re-review 2 (see 10.2) — New in re-review 1 — The Activity 03.05 tracker row is out of date

- **Artifact:** `docs/research/research_progress.md`, Activity 03.05 row (part of the change set).
- **Observed.** The evidence cell ends "No independent review yet." and the next-action cell says "Independent review". An independent review (CHANGES REQUIRED), a corrections report and this re-review now exist. The original implementation report also still gives 72 tests and the pre-correction code hash; the corrections report says so and keeps it as the record of r1.
- **Expected.** `CLAUDE.md`: the tracker is updated when evidence supports it, and a row must not understate or overstate the evidence.
- **Impact.** None on data. The status value `VERIFICATION_INCOMPLETE` is still correct.
- **Minimal correction.** Update the row to cite the review, the corrections report and the re-review result, and list the open items (REV-001, REV-002, owner decisions). I did not edit the tracker: this re-review was limited to this file.
- **Required regression test.** None (document).

### 9.4 Independent verification (re-review 1)

Environment: macOS (Darwin 27.2.0, arm64), Python 3.14.6, PyArrow 26.0.1, PyYAML 6.0.4, `uv run --locked`. Every command below was run by this session on 2026-12-29.

| # | Check | Actual result |
| --- | --- | --- |
| 1 | `uv run --locked pytest -q` | **297 passed, 6 skipped.** The 6 skips are golden-gated; they are not passes |
| 2 | `uv run --locked pytest tests/unit/test_histor_llm_assessment.py -q` | 87 passed (87 collected, 56 test functions). The data-gated register test ran |
| 3 | `HISTOR_GOLDEN=1 uv run --locked pytest -q` | 302 passed, 1 skipped (`HISTOR_AUDIT_OUT` not set) |
| 4 | `uv run --locked ruff check .` | All checks passed |
| 5 | `uv run --locked ruff format --check .` | 1 file would be reformatted, 155 already formatted. As before: the committed `histor_labeling_methodology_codebook_corrections.md` |
| 6 | `prepare-trial` (specification §7, with `--profile-training-requests`) into the new directory `rereview-requests-r1-20261229` | 18 requests, 12 natural, 6 fixtures, 0 outside train, 12 protected groups, 0 oversize. **6 of 6** data files have the hashes in the r1 manifest (`requests.jsonl` `d83c0529…9175`, `assessor_messages.jsonl` `a2c03d0e…61d0`) |
| 7 | `ingest` of `trial-execution-r1-20261229/responses.jsonl` against the package from check 6, into the new directory `rereview-assessments-r1-20261229` | 18 complete, 0 not run, 0 retry pending. **4 of 4** data files have the hashes in the r1 manifest (`assessments.parquet` `1f7c379a…cc22`) |
| 8 | All 12 output directories against their own manifests and against r1 | Each directory's data files match its own manifest, and all match r1 (6 of 6 or 4 of 4). Code hashes recorded: `3e22e10f` (r1, repeat, review), `fb1dc313` (first corrections pair), `21df9626` (`-b` pair and mine). No earlier directory was overwritten. My manifests differ from r1 only in `execution` fields, paths and the dependent request-manifest hash |
| 9 | No label created (Parquet read directly) | 18 rows; `semantic_label` and `weak_legitimate_label` are null-typed columns with 0 values; `human_verified` false and `label_status = unlabeled` for all 18; all 12 natural records are `train` |
| 10 | Accepted artifacts before and after my runs | `labeling_evidence.parquet` `b753c7cd…fb291b`; frozen assignments `16772f55…d547f9`; r1 responses `2ada50b2…d47c`; the four 03.04 outputs match the 03.04 manifest; freeze `manifest.json` `864e55fe…`. Codebook, case catalog, roadmap, `configs/data/` and the 03.04 acceptance record have no diff against `HEAD`. No file under `data/` outside `llm_assessment/` is newer than 2026-12-10 |
| 11 | Contract probes (`probe_contract.py`, synthetic) | Five REV-003 cases `invalid`; 24 variants and 27 of 29 path spellings as specified; the two exceptions are REV-009. Hidden characters in a definition and in a property name survive the round trip through the assessor message, and such paths can be cited |
| 12 | Ingest probes (`probe_ingest.py`, synthetic workspace in the scratchpad) | REV-009 reproduced through `run_assessment_ingest`. Missing code file in `ingest`: `FileNotFoundError`, no output directory. Five non-text `response_text` types: contextual `ValueError` each |
| 13 | Register against the frozen assignments (`check_register.py`; identifiers, groups and partitions only) | 29 rows, identifiers unique and sequential; 27 target rows, 0 mismatches; the 12 trial rows equal my `exposure_entries.csv`; 9 held-out groups with 89 validation and 114 test targets; 4 in-memory mutations each reported by the repository's check |
| 14 | Path spellings on training data (`scan_paths.py`; counts only) | 7,292 targets: 448 with a quoted-key step in a changed path, 0 with a `\u` escape, 542 with a list index, 0 with a changed path the new resolver cannot resolve. `scan_lists.py`: 1,844 with a changed field that is a list or contains one |
| 15 | Corrections report figures | Test counts, static-check results, section 4 hashes, section 5 file hashes, the two directory pairs and the "0 mixed groups, 2 exposed groups" count all agree with what I measured. One statement is too broad (REV-009) |

**Blockers and limits**

- No textual diff of the corrections exists (9.1). I cannot confirm from text that "no expected value was changed" in the 72 earlier tests. I read all 87 cases and found no assertion weaker than the specification.
- The 2026-12-29 takeover review still cannot be verified from any artifact (REV-001).
- I did not repeat the first review's rule-by-rule tracing of the prompt and fixtures. Both files are byte-identical to the ones it checked.
- The model identity, the owner's authorization of Activity 03.05 and the statement that GPT is unavailable are still recorded only in implementer documents.
- I opened no validation or test text. For held-out records I read identifiers, protected groups and partition names only. For training records every check printed counts only; I displayed no record text. The register's free-text columns have one distinct value across the 10 held-out rows, so they hold no record text.
- My two output directories are new and git-ignored. Temporary scripts are outside tracked source: `/private/tmp/claude-501/s/958212932855/scratchpad/rerev0305/probe_contract.py`, `/private/tmp/claude-501/s/958212932855/scratchpad/rerev0305/probe_ingest.py`, `/private/tmp/claude-501/s/958212932855/scratchpad/rerev0305/check_register.py`, `/private/tmp/claude-501/s/958212932855/scratchpad/rerev0305/compare_runs.py`, `/private/tmp/claude-501/s/958212932855/scratchpad/rerev0305/scan_paths.py` and `/private/tmp/claude-501/s/958212932855/scratchpad/rerev0305/scan_lists.py`. That directory can be cleared.
- I edited this file only. I changed no code, test, configuration, data or other document, and made no commit.

### 9.5 Acceptance-criteria matrix after re-review 1

The criteria are still proposals (REV-002). Criteria 1 to 10 are the implementer's; 11 to 18 are the first review's recommendations.

| # | Criterion (short) | Result | Change since the first review |
| --- | --- | --- | --- |
| 1 | Assessor sees only the pair, changed fields and an opaque identifier | Met | None; messages byte-identical to r1 |
| 2 | No validation or test record is assessed | Met, but insufficient | None (REV-001) |
| 3 | Contract uses codebook values and rejects everything else | Met, with one edge that raises instead of rejecting (REV-009) | Was partly met (REV-003) |
| 4 | Status and retry follow codebook §6.2 and §13 | Met | Malformed `response_text` now gives a contextual error |
| 5 | No label of any kind is created | Met | None |
| 6 | Inputs pinned; accepted artifacts unchanged | Met | None |
| 7 | Outputs deterministic; manifests recompute | Met | Confirmed again under the corrected code |
| 8 | Trial exposure is registered | Met for the 12 trial targets | Register now checked by a test |
| 9 | Single-assessor decision recorded | Met | Affected clauses and decisions now listed (REV-004) |
| 10 | Tests and static checks pass | Met | 297 passed, 6 skipped |
| 11 | No held-out record used, or every exposure has an owner-approved treatment | **Not met** | None (REV-001) |
| 12 | Every prompt rule traces to the codebook or catalog | Met (first review; prompt unchanged) | None |
| 13 | Contract enforces the applicable codebook §12 consistency rules | Met, with REV-009 | Was partly met |
| 14 | Tool text is inert; hidden characters handled as documented | Met, with REV-006 | None |
| 15 | Assessor receives only `assessor_messages`; channel recorded | Met | None |
| 16 | ADR 008 leaves the codebook unchanged and lists what it would change | Met | Was partly met. Owner decision D-0305-1 pending |
| 17 | Exposure entries in the 03.03 register or an owner-approved successor | **Not yet met** | Standing now put to the owner; decision pending |
| 18 | Report figures agree with the artifacts | Met, except one statement (REV-009) and the tracker row (REV-010) | — |

### 9.6 Regressions and assessment by area

**Regressions from the corrections.** One confirmed: REV-009. Other changes I checked for side effects and found none:

- `evaluate_response` now needs the protocol as a fourth argument. Its only caller in `src/` and `pipelines/` passes it. A message built from another prompt raises a `ValueError`; ingest cannot reach that state, because it first compares the request package's protocol pins, including the prompt hash.
- The stricter citation rule rejects no r1 answer. It does not reject any path that `changed_field_paths` itself produces (9.4, check 14).
- Resolving code hashes before creating the output directory changes no data file.
- The component-level exposure filter selects the same 12 trial targets.

**Research integrity.** No label was created. Assessor output is still stored as `assessor_label` and never presented as a label. The corrections report separates what it verified from what it took from the first review, and it declined to write an incident account it could not support. The ADR amendments are proposals and are marked as such.

**Data.** Raw data, the frozen split, the 03.04 evidence dataset and codebook v0.3 are unchanged. Every earlier output directory is intact.

**Security.** The tooling still makes no model or network call and executes no tool text. REV-009 is an availability weakness in the handling of untrusted assessor output; it fails closed.

**Leakage.** Unchanged in the tooling: selection and ingest are training-only. The open leakage question is still REV-001.

**Residual risks added to section 6.**

- A cited path must use the exact spelling in `changed_fields`. An equivalent spelling of a quoted key is `invalid`. 448 of 7,292 training targets (6.1%) have a quoted-key step in a changed path, so the pilot should report how many `invalid` attempts come from path spelling alone.
- The stricter contract runs under the same protocol version v0.1. A run is identified by `code_sha256` in its manifest, not by the protocol version.

### 9.7 Required before the next re-review

1. **REV-001 (blocking).** The incident account; the owner's recorded decision D-0305-6 (c); reclassification of rows EXP-0305-0015 to -0029 to an Activity 03.03 §3 class; the register test extended to reject any other class; the treatment applied before any reference sample is selected.
2. **REV-002 (blocking).** Owner-approved acceptance criteria, with the report mapped to them.
3. **Owner decisions that do not need code:** D-0305-1 (ADR 008, including the amendments to decisions #11 and #9), D-0305-6 (a) (standing of the register), the scheduling of REV-006, and authorization to correct REV-008.
4. **REV-009 and REV-010 (P3).** Small corrections. REV-009 should be fixed before any ingest in Activity 03.06.

A change to code or tests needs a new reviewer session on the exact new diff. Owner acceptance remains required.

## 10. Re-review 2 — 2026-12-29

### 10.1 Revision and diff reviewed

Base `e8e5b25` (`main`), nothing committed. `git status` shows the same 13 paths as at re-review 1: one tracked file modified (`docs/research/research_progress.md`) and 12 untracked files.

| File | Changed in the second round | SHA-256 at re-review 2 | How I reviewed it |
| --- | --- | --- | --- |
| `src/mcp_history_security/data/histor/llm_assessment.py` | Yes (1,211 → 1,215 lines) | `3a9f09df13c4d8a4c73540257cce90adda078a8498349808d6908dc8d93c59f3` | Read in full; diff reconstructed; probed; executed on real data |
| `tests/unit/test_histor_llm_assessment.py` | Yes (87 → 89 test cases) | `7c0295cf057a043124f46b6208e4802962d4c41cd59a493ea33cffd717d237e8` | Read in full; diff reconstructed; executed |
| `docs/research/research_progress.md` | Yes (Activity 03.05 row) | `217a607b2b25fc2f29ef91cbf1095d98bee90e324e30622666273f5b8fbb6510` | `git diff` against `HEAD` read; row checked against the evidence |
| `reports/implementation/histor_llm_assessment_preparation_corrections.md` | Yes (section 7, two header lines and two marked notes) | `ef59775b182939c2eec3d26c6e88f96b50e7263347749dcdbb66b49ee0357c91` | Treated as evidence to check |
| `pipelines/histor_llm_assessment.py`, protocol configuration, prompt, fixtures, exposure register, ADR 008, specification, original implementation report | No | `568f2826…791be`, `3d626036…efbb`, `48cb56bf…1b61`, `49f01682…1e60`, `cc440a0b…3fcad`, `16bd10e0…d8a5`, `b5aeb2b5…1901`, `85850c25…f879` | Each hash equals the value recorded at re-review 1 |
| This review file | No (before my edit) | `64d6ce8b…c529` | Equals the value in the corrections report |

**The exact diff of this round.** The change set is still uncommitted, so git holds no earlier version. For this round I could reconstruct the earlier versions and confirm them by hash:

- **Module.** On a scratch copy of the current module I reversed the diff printed in section 7.1 of the corrections report: removed the four added comment lines and changed `\[(\d{1,9})\]` back to `\[(\d+)\]`. The result has 1,211 lines and SHA-256 `21df962658676797a8be46191c4e934c5ea1e30919cbe8353905c3e94620ef67`. That is the hash re-review 1 recorded. The code diff of this round is therefore exactly those five lines and nothing else.
- **Test file.** On a scratch copy I removed the two new tests, the `input_schemas` parameter of `_workspace`, its docstring paragraph and the two-line branch that uses it. The result has 1,139 lines and SHA-256 `fefd129455235686a14a02889f3260786e5ee9fb2c6a7bb22c364b04cc1fb987`, the hash re-review 1 recorded. No existing test, assertion or expected value was changed in this round.
- **Tracker.** `git diff HEAD` shows one row replaced by two (the Activity 03.05 row and the 03.06–03.09 row). I could not reconstruct the row as re-review 1 saw it (`56ef5127…3019`), so I reviewed the row as it stands.

This closes, for the second round only, the "no textual diff" limit that re-review 1 recorded in section 9.1. The first-round diff (`3e22e10f` → `21df9626`) still cannot be reconstructed.

### 10.2 Status of each earlier finding

| Finding | Severity | Status | Basis |
| --- | --- | --- | --- |
| REV-001 | P1 | **OPEN** (blocking) | Nothing changed. No incident account, no owner decision, register rows not reclassified |
| REV-002 | P2 | **OPEN** (blocking; owner action) | No owner-approved acceptance criteria exist in the repository |
| REV-003 | P2 | **CLOSED** (confirmed again) | My own probe: the five cases are `invalid`, the allowed counterparts `complete` |
| REV-004 | P2 | **CLOSED** (confirmed again) | ADR 008 unchanged; every Context-table quotation found in codebook v0.3 |
| REV-005 | P2 | **CLOSED** (confirmed again) | Specification unchanged; data-gated test ran and passed. Owner decision D-0305-6 (a) still required |
| REV-006 | P3 | **OPEN** (not blocking) | Not changed; owner decision |
| REV-007 | P3 | **CLOSED** (confirmed again) | My own probes of the corrected items |
| REV-008 | P3 | **OPEN** (pre-existing; not blocking) | Not changed; owner authorization needed |
| REV-009 | P3 | **CLOSED** | Fix verified; both required tests exist, fail on the earlier code and pass now |
| REV-010 | P3 | **CLOSED** | Row corrected and accurate for the revision it describes |

**REV-001 — OPEN.**

- The register is byte-identical to the first review (`cc440a0b…3fcad`). Rows EXP-0305-0015 to -0029 (5 training, 7 validation, 3 test) still carry `owner_decision_pending`. All 29 rows are `PROPOSED_PENDING_OWNER`.
- No document in the repository records an owner decision on D-0305-6. "D-0305" occurs only in the specification, ADR 008, the tracker, the two implementation reports and this review. No account of the 2026-12-29 takeover review exists: the word occurs only in the register, the tracker, the reports and this review.
- My own check against the frozen assignments (identifiers, protected groups and partition names only): 27 target rows, 0 mismatches; 9 held-out protected groups with 89 validation and 114 test targets; none of the 27 targets is flagged in `material_exposure_ids` of the frozen file.
- The limit of the register test that re-review 1 described still holds. In memory, without editing any file, I changed one test-partition row to the misspelled class `Material`: the repository's check reported no error. I agree with the second-round implementer that the extension belongs after the owner's decision, because any version written now would have to pick a class for the 15 pending rows or exempt them.
- *Still required.* As in section 9.2: the incident account; the recorded decision D-0305-6 (c); reclassification of the 15 rows; the register test extended to reject any class that Activity 03.03 §3 does not define; the treatment applied before any reference sample is selected, with the priority-route check of codebook §6.2.

**REV-002 — OPEN.** Nothing changed. `docs/research/` holds acceptance records for Activities 03.01 to 03.04 only. Section 10.5 gives the current assessment against the proposed criteria.

**REV-003 — CLOSED (confirmed again).** My probe (`probe_contract.py`, section A; synthetic definitions): the five review cases are `invalid` with the error texts listed in section 9.2. Also `invalid`: the root cited next to a valid path, a duplicate key with equal values, and two objects in one answer. `complete`: U with the authorization reason and the concern set; U with `context_unavailable` and one class; U with another reason and no class; L with `authorization_concern = true`.

**REV-004 — CLOSED (confirmed again).** ADR 008 is byte-identical to the version re-review 1 read. I located each quotation of its Context table in codebook v0.3 (lines 142, 147, 157, 159–161, 167–197, 286, 291, 388, 390, 398, 447, 448, 516, 517, 574 and 576). My own search of the codebook for `GPT`, `dual`, `both LLM` and `two assessors` found no further clause that the proposal changes. I read the §6.3 rows 6, 7, 9–11, 16, 17 and 24–26 against the ADR's readings and found each consistent with §6.2. The codebook has no diff against `HEAD`.

**REV-005 — CLOSED (confirmed again).** The specification is unchanged. `test_exposure_register_agrees_with_the_frozen_assignments` ran here (not skipped) and passed. The 12 trial rows of the register equal my own `exposure_entries.csv`; each of their 12 protected groups lies wholly in training. The owner decision D-0305-6 (a) is still outstanding.

**REV-006 — OPEN, not blocking.** The prompt hash is unchanged (`48cb56bf…1b61`) and `assessor_messages.jsonl` from my run is byte-identical to r1, so the rendering is unchanged too. The owner should record when this is scheduled.

**REV-007 — CLOSED (confirmed again).** My probe (`probe_rev007.py`): a dict, list, integer, float or boolean `response_text` each stops ingest with `'response_text' must be a string or null`, naming file and request; `null` is one `failed` attempt with `retry_pending`. A component with one exposed row was never selected in 200 seeds. A missing code file stops `ingest` with `FileNotFoundError` before the output directory is created. A second ingest into the same directory is refused.

**REV-008 — OPEN, pre-existing.** Line 21 of the 03.04 acceptance record still holds the 63-character value `b753c7dd…fb291b`. The file itself is `b753c7cd…fb291b`. The Activity 03.04 tracker row keeps the same wrong prefix; the second round did not touch that row.

**REV-009 — CLOSED.**

- *The fix is the one the finding asked for.* The path grammar now accepts a list index of one to nine digits. A longer index does not match, the path does not resolve, and the answer is `invalid`. The conversion `int(index)` can no longer reach Python's 4,300-digit limit.
- *Both required regression tests exist and discriminate.* I ran the current test file against the reconstructed earlier module (`21df9626…ef67`, loaded from a scratch copy through `PYTHONPATH`; I confirmed which file was imported): **2 failed, 87 passed**. The two failures are `test_cited_index_beyond_the_integer_conversion_limit_is_invalid` and `test_ingest_completes_when_a_cited_index_exceeds_the_integer_limit`, both with `ValueError: Exceeds the limit (4300 digits)`. Against the current module: 89 passed.
- *My own probe* (`probe_contract.py`, sections B and D). With `$.inputSchema.required` as the changed field: indexes `0` and `1` are `complete`; `2`, and indexes of 9, 10, 100, 4,300, 4,301, 5,000 and 200,000 nines are `invalid`, each in under 2 ms. Through `run_assessment_ingest`, an answer citing a 4,301-digit or a 200,000-digit index gives one `invalid` record with `retry_pending` and no assessor label; the other natural record is `complete`; every request has a record. With the earlier module the same two ingests raise and leave an empty output directory.
- *The bound rejects no real path.* Over all 7,292 training targets (counts only): 45,736 changed paths, 0 targets with a changed path that the corrected resolver cannot resolve, 542 targets with a list index in a changed path, largest index 87.
- *Report accuracy.* The too-broad statement in section 4, check 11, of the corrections report now carries a correcting note.
- *Observations, no action required.* (a) `[01]` and `[000000001]` are still accepted as aliases of `[1]`; `[0000000001]` is now `invalid`, as the corrections report says. (b) A digit from another script is also an alias: `[１]` (U+FF11) and `[١]` (U+0661) resolve like `[1]`, because `\d` and `int` both accept them. Such a citation names an existing value, so it is not wrong, but the stored `cited_fields` are then not in canonical spelling. If Activity 03.07 compares cited paths with `changed_fields` as text, it should not assume canonical spelling.

**REV-010 — CLOSED.** The Activity 03.05 row now cites the first review, the corrections report and the result of re-review 1 with the closed and open findings by ID, and lists the open items as the next action. I checked each statement against this file and the corrections report; all are accurate for the revision they describe. The status `VERIFICATION_INCOMPLETE` is still correct. No other row was changed by this round. The sentence "Corrections for REV-009 and REV-010 … are not yet re-reviewed" is superseded by this re-review; whoever next edits the row should replace it with this result and add REV-011. I did not edit the tracker: this re-review was limited to this file.

### 10.3 New finding from re-review 2

#### REV-011 — P3 — Closed in re-review 3 (see 11.2) — New in re-review 2; not introduced by the corrections — Two more kinds of answer stop the whole ingest instead of becoming `invalid`

- **Origin.** Both routes are present in the module as it stood before the second round (`21df9626…ef67`, reproduced there). The second-round implementer found route (a), reported it as unconfirmed and correctly left it unfixed (corrections report, section 7.3). Route (b) is new in this re-review.
- **Artifacts:** [llm_assessment.py:621-632](../../src/mcp_history_security/data/histor/llm_assessment.py#L621-L632) (`evaluate_response` catches only `JSONDecodeError` and the duplicate-key error); [llm_assessment.py:545-547](../../src/mcp_history_security/data/histor/llm_assessment.py#L545-L547) (the rationale check accepts any non-empty text); [llm_assessment.py:1099-1103](../../src/mcp_history_security/data/histor/llm_assessment.py#L1099-L1103) (the Parquet write).
- **Observed.**

  | Route | Answer | What happens |
  | --- | --- | --- |
  | (a) | An integer literal of 4,301 or more digits anywhere in the JSON, for example as the value of `authorization_concern` or of an extra key | `json.loads` raises a plain `ValueError: Exceeds the limit (4300 digits) for integer string conversion`. It leaves `evaluate_response`, and `run_assessment_ingest` stops. With 4,300 digits the same answer is `invalid` |
  | (b) | A `rationale` that holds a lone surrogate, for example the JSON escape `\udb40` without its second half | `evaluate_response` returns **`complete`**. `pa.Table.from_pylist` then raises `UnicodeEncodeError: 'utf-8' codec can't encode character '\udb40'`, and `run_assessment_ingest` stops. With the complete pair `󠁁` the answer is `complete` and is stored |

  In both cases an empty output directory is left behind and no record is written for any request.
- **Expected.** Specification §3.4: "Any other departure makes the attempt `invalid`." One malformed answer must become one `invalid` attempt with `retry_pending`, as REV-009 now does for cited paths.
- **Reproduction.** `probe_contract.py`, sections C and D (synthetic workspace; no dataset read).
- **Why route (b) is not far-fetched.** The request rendering shows a hidden character above U+FFFF as two escapes (`󠁁` for a tag character), and the prompt asks the assessor to "quote only short fragments". An assessor that copies one half of such a pair into its rationale produces exactly this answer. Tag characters are a known way to hide instructions, so this case becomes more likely with constructed attack examples. The comment at lines 140–141 says a response with a lone surrogate is supported; that holds for hashing only.
- **Impact.** The same as REV-009. It fails closed: no record, no label, and the error is loud. No r1 answer is affected. It matters from the pilot onward, because the assessor reads attacker-controlled tool text and one answer can stop a batch.
- **Plausible risk, not reproduced through the module.** A deeply nested answer may be a third route on older interpreters. On Python 3.12.15, `json.loads` raises `RecursionError` for 100,000 nested arrays or objects; `RecursionError` is not a `ValueError` and would not be caught. On Python 3.14.6, which this review used, the same text parses and the answer is `invalid`. `pyproject.toml` allows Python 3.11 and later. I tested `json.loads` alone on 3.12; I did not run the module there.
- **Minimal correction.** In `evaluate_response`, treat a `ValueError` or `RecursionError` from the parse as `invalid`. Make an answer whose `rationale` cannot be encoded as UTF-8 `invalid` in the contract check.
- **Required regression tests.** For each of (a) and (b): the answer returns `invalid` from `evaluate_response`, and an ingest holding one such answer completes with that record `invalid` and `retry_pending`.
- **Related note, unchanged, no action required.** The duplicate-key check is still quadratic: an answer with 20,000 distinct keys took 1.84 s here.

### 10.4 Independent verification (re-review 2)

Environment: macOS (Darwin 27.2.0, arm64), Python 3.14.6, `uv run --locked`. Every command below was run by this session on 2026-12-29.

| # | Check | Actual result |
| --- | --- | --- |
| 1 | `uv run --locked pytest -q` | **299 passed, 6 skipped.** The 6 skips are golden-gated; they are not passes |
| 2 | `uv run --locked pytest tests/unit/test_histor_llm_assessment.py -q` | 89 passed (89 collected). The data-gated register test ran |
| 3 | `HISTOR_GOLDEN=1 uv run --locked pytest -q` | 304 passed, 1 skipped (`HISTOR_AUDIT_OUT` not set). The second-round implementer did not run this |
| 4 | `uv run --locked ruff check .` | All checks passed |
| 5 | `uv run --locked ruff format --check .` | 1 file would be reformatted, 155 already formatted. As before: the committed `reports/implementation/histor_labeling_methodology_codebook_corrections.md`. The three Python files of the change set are formatted |
| 6 | Diff reconstruction (10.1) | Reversed module: `21df9626…ef67`, 1,211 lines. Reversed test file: `fefd1294…b987`, 1,139 lines. Both equal the hashes recorded at re-review 1 |
| 7 | Current test file against the reconstructed earlier module | 2 failed, 87 passed. The two failures are the REV-009 tests |
| 8 | `prepare-trial` (specification §7, with `--profile-training-requests`) into the new directory `rereview2-requests-r1-20261229` | 18 requests, 12 natural, 6 fixtures, 0 outside train, 12 protected groups, 0 oversize. **6 of 6** data files have the hashes in the r1 manifest |
| 9 | `ingest` of `trial-execution-r1-20261229/responses.jsonl` against the package from check 8, into the new directory `rereview2-assessments-r1-20261229` | 18 complete, 0 not run, 0 retry pending. **4 of 4** data files have the hashes in the r1 manifest |
| 10 | All 16 output directories against their own manifests and against r1 | Each directory's data files match its own manifest, and all match r1 (6 of 6 or 4 of 4). Code hashes recorded: `3e22e10f` (r1, repeat, review), `fb1dc313` (first corrections pair), `21df9626` (`-b` pair, re-review 1), `3a9f09df` (`corrections2` pair and mine). No earlier directory was overwritten. My manifests differ from r1 only in `execution` fields, the request directory path and the dependent request-manifest hash |
| 11 | No label created (Parquet of check 9 read directly) | 18 rows; `semantic_label` and `weak_legitimate_label` are null-typed columns with 18 nulls each; `human_verified` false and `label_status = unlabeled` for all 18; the 12 natural records are `train`, the 6 fixtures have no partition |
| 12 | Accepted artifacts before and after my runs | `labeling_evidence.parquet` `b753c7cd…fb291b` and the four other 03.04 files; frozen assignments `16772f55…d547f9`; freeze `manifest.json` `864e55fe…5c58`; r1 responses `2ada50b2…d47c`. All 8 unchanged. Codebook, case catalog, roadmap, `configs/data/` and the 03.04 acceptance record have no diff against `HEAD`. No file under `data/` outside `llm_assessment/` is newer than 2026-12-10 |
| 13 | Contract probes (`probe_contract.py`, synthetic) | Section A: REV-003 cases as in 10.2. Section B: REV-009 as in 10.2. Section C: 19 further answers, of which 14 are `invalid` as specified, 1 is correctly `complete`, 3 raise (route (a) of REV-011) and 1 is `complete` but cannot be stored (route (b)). Section D: 8 ingests, of which 6 complete and 2 raise (REV-011) |
| 14 | REV-007 probes (`probe_rev007.py`, synthetic) | As in 10.2 |
| 15 | Register against the frozen assignments (`check_register.py`; identifiers, groups and partition names only) | 29 rows, identifiers unique and sequential; 27 target rows, 0 mismatches; 12 + 1 + 1 + 15 by materiality class as reported; 9 held-out groups with 89 validation and 114 test targets; 0 protected groups span two partitions; 3 in-memory mutations, of which the misspelled class passes unreported (10.2, REV-001) |
| 16 | Changed paths on training data (`scan_paths.py`; counts only) | 7,292 targets, 45,736 changed paths, 0 unresolvable, 542 targets with a list index, largest index 87 |
| 17 | Second-round figures in the corrections report (section 7) | Test counts, static-check results, the code diff, the three test insertions, the file hashes of section 7.5, the code hash in the `corrections2` manifests and the "12 earlier directories" count all agree with what I measured |

**Blockers and limits**

- The 2026-12-29 takeover review still cannot be verified from any artifact (REV-001).
- The first-round diff cannot be reconstructed (10.1). For that round I rely on reading the whole current module and test file, on my own probes of each first-round correction, and on the byte-identical real-data outputs.
- I did not repeat the rule-by-rule tracing of the prompt and fixtures against the codebook and catalog. Both files are byte-identical to the ones the first review checked.
- That route (a) of REV-011 predates both correction rounds is the implementer's statement. I reproduced both routes on the pre-second-round module; no copy of the original module (`3e22e10f…c27ce`) exists.
- The model identity, the owner's authorization of Activity 03.05 and the statement that GPT is unavailable are still recorded only in implementer documents.
- I opened no validation or test text. For held-out records I read identifiers, protected groups and partition names only. The real-data runs built requests for training targets only; every training check printed counts only, and I displayed no record text of any partition. All probes used synthetic definitions.
- My two output directories are new and git-ignored. Temporary files are outside tracked source, in `/private/tmp/claude-501/s/958212932855/scratchpad/rerev2_0305/`: `probe_contract.py`, `probe_rev007.py`, `check_register.py`, `compare_runs.py`, `scan_paths.py`, the two reconstructed files and a scratch copy of `src/` holding the reconstructed module. That directory can be cleared.
- I edited this file only. I changed no code, test, configuration, data or other document, and made no commit.

### 10.5 Acceptance-criteria matrix after re-review 2

The criteria are still proposals (REV-002). Only the rows that changed since section 9.5 are listed; every other row stands as written there.

| # | Criterion (short) | Result | Change since re-review 1 |
| --- | --- | --- | --- |
| 3 | Contract uses codebook values and rejects everything else | Met, with two answers that raise or cannot be stored instead of being rejected (REV-011) | REV-009 closed; REV-011 found |
| 7 | Outputs deterministic; manifests recompute | Met | Confirmed again under the second-round code |
| 10 | Tests and static checks pass | Met | 299 passed, 6 skipped; 304 passed and 1 skipped with `HISTOR_GOLDEN=1` |
| 13 | Contract enforces the applicable codebook §12 consistency rules | Met | REV-009 closed. REV-011 concerns malformed answers, not a §12 rule |
| 18 | Report figures agree with the artifacts | Met | The too-broad statement is annotated (REV-009) and the tracker row is corrected (REV-010) |

Criteria 11 (**not met**, REV-001) and 17 (**not yet met**, D-0305-6 (a)) are unchanged.

### 10.6 Regressions and assessment by area

**Regressions from the second round.** None found. What I checked:

- The index bound rejects no path that `changed_field_paths` produces on real data (10.4, check 16), and no r1 answer: the re-ingest is byte-identical (check 9).
- A changed path is accepted by exact match before any resolution, so the bound cannot reject a path copied from `changed_fields`.
- The only answers whose result changed are citations with an index of ten or more digits. Before the fix these raised (more than 4,300 digits), were `invalid` (no such element), or, for an index padded with leading zeros, `complete`. All are now `invalid`.
- The test helper change is additive. The reconstruction in 10.1 shows that no existing test was touched.
- The tracker edit changed one row and left the status value unchanged.

**Research integrity.** No label was created. Assessor output is still stored as `assessor_label`. The second-round report separates what it fixed from what it left for the owner, declines again to write an incident account it cannot support, and reports a defect it found without fixing it outside its brief. Its figures reproduce.

**Data.** Raw data, the frozen split, the 03.04 evidence dataset and codebook v0.3 are unchanged. Every earlier output directory is intact.

**Security.** The tooling still makes no model or network call and executes no tool text. REV-011 is an availability weakness in the handling of untrusted assessor output, of the same kind as REV-009; it fails closed.

**Leakage.** Unchanged in the tooling: selection and ingest are training-only. The open leakage question is still REV-001.

**Residual risk added.** REV-007 (non-text `response_text`), REV-009 and REV-011 are three instances of one pattern: an input that the lifecycle should record as one `invalid` attempt stops the run instead. Each was fixed or found singly. The REV-011 correction should be written and tested as a rule for the whole answer, not for the two reproduced cases only.

### 10.7 Required before the next re-review

1. **REV-001 (blocking).** Unchanged from section 9.7: the incident account; the owner's recorded decision D-0305-6 (c); reclassification of rows EXP-0305-0015 to -0029 to an Activity 03.03 §3 class; the register test extended to reject any other class; the treatment applied before any reference sample is selected.
2. **REV-002 (blocking).** Owner-approved acceptance criteria, with the report mapped to them.
3. **Owner decisions that do not need code:** D-0305-1 (ADR 008, including the amendments to decisions #11 and #9), D-0305-6 (a) (standing of the register), the scheduling of REV-006, and authorization to correct REV-008.
4. **REV-011 (P3).** A small correction with the regression tests named in 10.3. It does not block acceptance of Activity 03.05 by itself. It must be fixed before any ingest in Activity 03.06.
5. **Tracker.** Update the Activity 03.05 row with this result when it is next edited (10.2, REV-010).

A change to code or tests needs a new reviewer session on the exact new diff. Owner acceptance remains required.

## 11. Re-review 3 — 2026-12-29

### 11.1 Revision and diff reviewed

Base `e8e5b25` (`main`), nothing committed. `git status` shows 14 paths: one tracked file modified (`docs/research/research_progress.md`) and 13 untracked files. The thirteenth is the incident account, which was written before the third round.

| File | Changed in the third round | SHA-256 at re-review 3 | How I reviewed it |
| --- | --- | --- | --- |
| `src/mcp_history_security/data/histor/llm_assessment.py` | Yes (+52 −5 lines; 1,262 lines) | `267aa138eeceb4ba5d0a12cc772e3bdf99bd028d99887ae1bd2ea87c778a006e` | Exact diff read; whole module read; probed; executed on real data |
| `tests/unit/test_histor_llm_assessment.py` | Yes (+319 −19 lines; 1,491 lines; 107 test cases) | `146d5ac2b77b97c610f40a7d781a0019f40b701b3df7e0004f2d034ceb9d5808` | Exact diff read; executed; run against the earlier module; the register check mutation-tested |
| `configs/labeling/histor_llm_assessment_exposure_register.csv` | Yes (15 rows changed, 7 added; 36 entries) | `3eafc552f0491c73e8c35d38b6d6df5be7f12f28e0c36db9bd7bc459966875d7` | Compared cell by cell with the earlier file; checked against the frozen assignments and against my own replay |
| `docs/research/histor_llm_assessment_preparation_specification.md` | Yes (status line; sections 3.4, 4 and 8) | `58fb86efedaae088062b5f7e2ea6489240d19c088c2ba0c37cc4119bd2d62a02` | Exact diff read against the code, the codebook and the owner's message |
| `reports/implementation/histor_llm_assessment_preparation.md` | Yes (sections 8 and 10 replaced; sections 12 and 13 new; notes) | `d937db9d64c1a7b35dbca24fe2145ee9e0016f53d0f91fa9a005e90d0d2ae59a` | Read in full; treated as evidence to check |
| `docs/research/research_progress.md` | Yes (Activity 03.05 row) | `b6c0dae5e533d3ef02682d799c87107a4444fda333b08439315c20ce6ff7cbf8` | Exact diff read; row checked against the evidence |
| `reports/implementation/histor_llm_assessment_preparation_corrections.md` | Yes (section 8; two header additions) | `d275f4604fa80bcd33227833359543bcf59fe1bb7afbc23072585cf7b94cfe15` | Section 8 read in full; treated as evidence to check |
| `reports/implementation/histor_llm_assessment_incident_account.md` | No. New to this review; written by the session that ran the takeover review | `cc992f5bbb7a416c92533c72cb5be978e975006469aa369dd290ad1a052b55ab` | Read in full; checked with my own replay (11.2) |
| `pipelines/histor_llm_assessment.py`, protocol configuration, prompt, fixtures, ADR 008 | No | `568f2826…791be`, `3d626036…efbb`, `48cb56bf…1b61`, `49f01682…1e60`, `16bd10e0…d8a5` | Each hash equals the value recorded in section 10.1 |
| This review file | No (before my edit) | `9dffc7eb…bdc2` | Equals the value in the corrections report |

**The exact diff of this round.** The change set is still uncommitted. The implementer left a copy of each of the seven changed files as it stood before the round, in `/private/tmp/claude-501/s/958212932855/scratchpad/fix3_0305/before/`. I hashed the seven copies. Each equals the hash that re-review 2 recorded in section 10.1 (`3a9f09df…59f3`, `7c0295cf…37e8`, `cc440a0b…3fcad`, `b5aeb2b5…1901`, `85850c25…f879`, `217a607b…6510`, `ef59775b…7c91`). I then computed every diff myself from those copies and did not use the implementer's diff files. For this round the diff is therefore exact for all seven files.

- **Module.** The diff is the one printed in section 8.3 of the corrections report, plus one moved blank line. Nothing else changed.
- **Test file.** 19 lines were removed or replaced. They are: the loading of the frozen assignments, moved unchanged into a helper; the docstring of `_register_errors`; the signature of `_registered`; and one condition of `_register_errors`, discussed under REV-001. No assertion or expected value of an existing test was changed.
- **Corrections report.** Sections 1 to 7 are unchanged apart from one sentence added to the scope line and one status line.

### 11.2 Status of each earlier finding

| Finding | Severity | Status | Basis |
| --- | --- | --- | --- |
| REV-001 | P1 | **CLOSED**, with conditions | Incident record present and reproduced where it can be; owner decision D-0305-6 (c) recorded; rows reclassified; register test extended. Three conditions pass on |
| REV-002 | P2 | **CLOSED** | The owner approved criteria 1 to 18; the report maps evidence to them |
| REV-003 | P2 | **CLOSED** (confirmed again) | My own probe: the five cases are `invalid`, the allowed counterparts `complete` |
| REV-004 | P2 | **CLOSED** (document unchanged) | ADR 008 is byte-identical to the version re-reviews 1 and 2 read; the codebook has no diff against `HEAD` |
| REV-005 | P2 | **CLOSED** (confirmed again) | Specification and data-gated test in place. The owner decision it left outstanding is now REV-012 |
| REV-006 | P3 | **OPEN** (not blocking) | Not changed; outside the owner's authorization for this round |
| REV-007 | P3 | **CLOSED** (confirmed again) | My own probes of the corrected items |
| REV-008 | P3 | **OPEN** (pre-existing; not blocking) | Not changed; owner authorization needed |
| REV-009 | P3 | **CLOSED** (confirmed again) | My own probe: indexes of 10 to 200,000 digits are `invalid` |
| REV-010 | P3 | **CLOSED** (confirmed again) | The tracker row is accurate for the revision it describes |
| REV-011 | P3 | **CLOSED** | Corrected as a rule for the whole answer; 15 new test cases, 11 of which fail on the earlier module; my own fuzz found no answer that raises |

**REV-001 — CLOSED, with conditions.** The finding asked for four things. I take them in turn.

*1. The incident record.* Section 12 of the implementation report now states how the displayed targets were chosen, what was printed, what the statistics were, what was concluded, and the source of each design element. It is taken from the incident account. The owner asked that the account be treated as evidence to verify. I verified it with my own script, written separately from the implementer's check. My script does not execute `comp.py` or `comp2.py`; it re-implements their selection logic from reading them.

| Claim | My result |
| --- | --- |
| The five stored files match `SHA256SUMS` | 5 of 5 |
| Target list rebuilt from the accepted eligibility table | 10,418 rows; SHA-256 `b20dd03a…5bc1`, the value in `replay_output.txt` |
| Diff file rebuilt from `changes.jsonl` with the logic of `ext.py` | 10,418 records, one per frozen target; SHA-256 `906b09cb…805f`, the value in the account |
| Populations | 10,418 targets; 6,235 change the description; 4,183 change only schemas; 5,701 cluster representatives with added text |
| Selections of displays A, B1, B2, C1, C2 and C3 | 26 rows, identical row for row to `replay_output.txt` in identity, partition, protected group and character limit |
| Display A covers one record only | Yes: the first record is longer than 1,500 bytes. Its only changed field is `inputSchema` |
| Targets with text displayed | 22: 12 training, 7 validation, 3 test. Four further training targets had names only |
| Register rows for the 22 | 22 of 22 agree on partition, protected group, class, treatment, display name and character limit. No display row lacks a replayed target, and no trial target was displayed |
| Held-out components | 9 protected groups holding 89 validation and 114 test targets |
| Training components | 8 protected groups; all 1,071 targets in them are training targets |
| Phrase rates on the 4,087 training representatives | 35 (0.9%), 18 (0.4%), 10 (0.2%) and 89 (2.2%) |
| Displayed names in the prompt, fixtures, configuration, module, pipeline and tests | 0 hits for 26 tool names and 17 server names in 6 files |
| The first line of `changes.jsonl` (account, section 3.4) | Change ID 1, 1,553 characters, a server with no frozen target |
| `get_buying_guide`, `broker_connections`, `ask_pipeworx` (account, section 3.4) | Each of the first two names exactly one frozen target, in training. The third names none |

The report's section 12 agrees with the account and with these results in every figure I compared.

What cannot be verified, by me or by anyone but the account's author: that the stored scripts and commands are the ones that ran, and the only ones; that the list of displays in the account's section 3.4 is complete; and that nothing was taken from the displayed text. The report states these limits in sections 12.7 and 12.8, and it marks which statements are the author's. I accept that as the most an incident record can give. The remedy the owner chose does not depend on the unverifiable part for the ten known held-out targets.

*2. The owner's decision.* The implementation report, section 13, quotes the owner's message. I compared it with the quotation in my own brief: identical, 15 lines. Decision D-0305-6 (c) is recorded in register rows EXP-0305-0020 to -0029 (`required_treatment = exclude_component_from_reference_samples`), in specification sections 4 and 8, and in report sections 8 and 13. The record says what the owner said and no more.

*3. The sampling frame.* The specification states the effect: reference selection draws from 1,474 of 1,563 validation targets and 1,449 of 1,563 test targets; 203 of 3,126 held-out targets (6.5%) are outside the frame, in 6 of 260 validation groups and 3 of 260 test groups. My own count from the frozen assignments gives the same figures. No protected group spans two partitions. The specification makes the exclusion binding on later selection tooling and requires a test there.

*4. Reclassification and regression test.*

- Rows EXP-0305-0015 to -0029 changed in five columns only: `materiality` (`owner_decision_pending` to `material`), `required_treatment`, `source_documents`, `evidence_and_rationale` and `remaining_uncertainty`. Rows EXP-0305-0001 to -0014 and the header are byte-identical. The file keeps CRLF line endings. Rows EXP-0305-0030 to -0036 are the seven training displays that the account found missing. All 36 identifiers are unique and sequential. All 34 target rows agree with the frozen assignments.
- The free-text columns of the 22 display rows hold four sentence templates that differ only in display name and character limit. They hold no record text.
- **The class `material` was chosen by the implementer, not by the owner.** The owner authorized a reclassification to an Activity 03.03 §3 class and did not name one. I agree with the choice. Of the three classes, aggregate analysis and structural eligibility do not describe a display of one target's text, and the session that saw the text later wrote the prompt. The report, the specification, the register and the tracker all say that the class is the implementer's and that the owner must confirm it. That confirmation is part of REV-012.
- The register check now reports any class other than `material` or `non_material`. This is the extension that re-reviews 1 and 2 asked for. In memory, without editing any file, I ran nine mutations of the current register through the repository's check: a misspelled class, a pending class, an empty class, a held-out row without its exclusion, a target-level exclusion, a treatment with a trailing space, a wrong partition, a wrong protected group and an unknown target. Each was reported.
- **One rule of the check was relaxed, and I examined it.** A `material` row in a group with validation or test targets used to be reported always. It is now accepted when the row records the component exclusion. Without this the owner's decision could not be recorded. The relaxation is keyed on text in the register, so I tested whether it can be misused. Two mutations pass the relaxed check: a held-out row downgraded to `non_material`, and a new held-out row that claims the exclusion. Both are caught by `test_reference_sampling_exclusions_match_the_owner_decision`, which pins the decision: exactly 10 held-out rows, each `material` with the exclusion, in exactly 9 groups holding 89 validation and 114 test targets. Any future held-out entry will fail that test until someone changes it on purpose. That is the right behavior.
- The four register tests ran here (none skipped) and passed.

*Conditions that pass on.* None of them can be met inside Activity 03.05. The owner's acceptance record should carry them.

1. **Priority routes.** Codebook §8.3 selects priority records with certainty. Whether any of the 203 excluded targets has a priority route is not known. The accepted Activity 03.04 statistics file (`evidence_statistics.csv`, aggregate counts) gives 76 priority targets: 52 training, 21 validation and 3 test. With three in the whole test partition, each one matters for a thesis in which natural malicious updates are rare. The check needs the routing evidence of individual validation and test records. I did not read it: my brief allows partition assignments for held-out records and nothing else. The owner should authorize the count and see its result before any reference sample is selected. I recommend doing it now, because the result bears on the decision the owner has just made.
2. **Enforcement.** No reference-selection tooling exists. The exclusion is recorded, not enforced. Activity 03.08 must refuse the nine groups and test that it does. Selection in Activities 03.06 and 03.08 must also read this register, because the frozen `material_exposure_ids` column knows only EXP-0002 and EXP-0003.
3. **Codebook §10.1.** Its future check "zero overlap between groups with material methodology-development exposure and validation/test groups" cannot hold for the nine groups as written, whatever class the rows carry honestly. Codebook v0.4 must say how excluded components count. The thesis must also disclose the aggregate exposure (EXP-0305-0002) and the one possible influence on a prompt rule that the account's author reports; no allocation can remove either.

*Observation, no action required.* The register row EXP-0305-0026 and the report describe display A as "identity fields and the start of an input-schema diff". The first 364 characters of that record are the ten target-list columns. Three of them are counts, not identity: new advisory findings, new block findings and hidden characters. The component is excluded in any case.

**REV-002 — CLOSED.** The owner approved criteria 1 to 18 in the message quoted in report section 13. Section 10 of the report now lists all 18 with their source, evidence and open point. I checked each evidence cell against the artifacts and found no inaccurate statement. The implementer's reading that criterion 17 is not met is correct. My own assessment is in section 11.5.

**REV-003 — CLOSED (confirmed again).** My probe (`probe_closed.py`, synthetic definitions): the five review cases are `invalid` with the error texts of section 9.2. The root cited next to a valid path and an answer with an extra label key are `invalid`. U with the authorization reason and the concern set, and U with `context_unavailable` and one class, are `complete`.

**REV-004 — CLOSED (document unchanged).** ADR 008 has the hash recorded at re-reviews 1 and 2. Codebook v0.3 has no diff against `HEAD`. I did not repeat the clause-by-clause reading.

**REV-005 — CLOSED (confirmed again).** The standing of the register is stated as open in specification section 4, and the data-gated test ran and passed. The 12 trial rows equal the `exposure_entries.csv` of my own run. The owner decision D-0305-6 (a) is still outstanding. Because the owner has now approved criterion 17, that gap is blocking and is recorded as REV-012.

**REV-006 — OPEN, not blocking.** The prompt hash is unchanged (`48cb56bf…1b61`) and `assessor_messages.jsonl` of my run is byte-identical to r1. The owner's authorization for this round did not include it.

**REV-007 — CLOSED (confirmed again).** My probes: a `response_text` that is an object stops ingest with a contextual `ValueError`; a component with one exposed row was never selected in 300 seeds; a missing code file stops `ingest` with `FileNotFoundError` before the output directory is created; a second run into an existing directory is refused by both stages.

**REV-008 — OPEN, pre-existing.** Line 21 of the 03.04 acceptance record still holds a 63-character value. The file has no diff against `HEAD`. The dataset itself is `b753c7cd…fb291b`.

**REV-009 — CLOSED (confirmed again).** With `$.inputSchema.required` as the changed field: index `1` is `complete`; indexes of 9, 10, 4,300, 4,301 and 200,000 nines are `invalid`.

**REV-010 — CLOSED (confirmed again).** The Activity 03.05 row gives the result of re-review 2 by finding ID, the owner's two decisions and what the third round did, and says the third round is not yet re-reviewed. Each statement is accurate for the revision it describes. The status `VERIFICATION_INCOMPLETE` is a permitted value and still fits. `git diff HEAD` shows no other row changed. The row is now superseded by this re-review; whoever next edits it should add this result and REV-012. I did not edit the tracker.

**REV-011 — CLOSED.**

- *The correction is a rule, not two patches.* It has four parts ([llm_assessment.py:529-550](../../src/mcp_history_security/data/histor/llm_assessment.py#L529-L550), [603-611](../../src/mcp_history_security/data/histor/llm_assessment.py#L603-L611) and [656-684](../../src/mcp_history_security/data/histor/llm_assessment.py#L656-L684)). Any `ValueError` or `RecursionError` from the parser makes the attempt `invalid`. Every key and text value of the parsed answer, at any depth, must be valid Unicode. The `context_requested` check no longer converts answer values to text. A `RecursionError` from the contract check makes the attempt `invalid`. A `ValueError` from the contract check still raises, because only the request package can cause it; a test pins this.
- *The regression tests exist and discriminate.* I ran the current test file against the earlier module (`3a9f09df…59f3`, in a scratch copy of the repository layout; I confirmed which file was imported): **11 failed, 96 passed**. The 11 are REV-011 tests, failing with `ValueError: Exceeds the limit (4300 digits)`, `UnicodeEncodeError` and `RecursionError`. Against the current module: 107 passed. The tests cover routes (a) and (b) at both levels, as the finding required, and a third route that the implementer found: 100,000 nested arrays in `context_requested` raised `RecursionError` in the contract check on Python 3.14.
- *My own probes found no answer that stops a run* (`probe_contract.py`, synthetic definitions).

  | Probe | Answers | Result |
  | --- | ---: | --- |
  | 69 JSON values, each placed at the 10 contract keys, an extra key and a key that is half a surrogate pair. The values include integers of 4,300, 4,301 and 1,000,000 digits, non-finite numbers, lone and reversed surrogates, duplicate keys at depth, 3,000,000 nested arrays, lists of 500,000 items and cited paths of over a million characters | 828 | 809 `invalid`, 19 `complete`, 0 raised, 0 that cannot be stored. Each of the 19 is a conforming value at its key. None took more than 2 seconds |
  | 34 forms of the whole answer: fences, a byte-order mark, two objects, scalars, 3,000,000 open brackets, 20,000 extra keys, an unescaped lone surrogate, a raw NUL | 34 | 4 `complete`, 28 `invalid`, 2 `failed` (empty), 0 raised |
  | Random answers built from contract values and hostile atoms (fixed seed) | 60,000 | 59,843 `invalid`, 157 `complete`, 0 raised. I re-checked each of the 157 against the full contract |

  Every `invalid` attempt gave a record with `retry_pending`, no assessor label and no rationale, and every record converted to an Arrow table.
- *Through `run_assessment_ingest`* (`probe_ingest.py`, synthetic workspace): 15 runs, each with a hostile answer, all completed. They cover an oversized integer as a value, as an extra key and as the whole answer; a lone surrogate in the rationale, in a key, in a cited path and unescaped in the response text; deep nesting in `context_requested`, in `label` and as the whole answer; a hostile retry after a hostile first answer (`unavailable`, `retry_exhausted`); a good retry after a hostile first answer (`complete`); and a run in which every answer is hostile (3 of 3 `invalid`). Every request has a record and no label exists in any run.
- *Valid text is not rejected.* A complete surrogate pair, a raw character above U+FFFF, a NUL escape and a text of 2,000,000 characters in the rationale are `complete` and stored.
- *Older interpreter.* In an isolated Python 3.12.15 environment the module's tests give 107 passed. There `json.loads` raises `RecursionError` for 100,000 nested arrays, which is the route re-review 2 expected.
- *Specification.* Section 3.4 states the rule and its three named cases, and says that a defect of the request package or of the response file still stops the run. The code does that.
- *Report accuracy.* The figures of sections 8.3 and 8.5 of the corrections report reproduce (11.4, check 16).

*Observations, no action required.*

1. A defect of the response file still stops the run, by design. One such defect gives an error without file or line: an integer of more than 4,300 digits in a field of a response record other than `response_text` raises a plain `ValueError` from `jsonl_records` in `sources.py`, which is accepted shared code. The assessor writes only `response_text`, so an answer cannot cause it.
2. `validation_errors` is not byte-stable across interpreter versions for an `invalid` answer. The implementer says so for deep nesting. It also holds for syntax errors, and has since r1: the text comes from `JSONDecodeError`, and for a trailing comma Python 3.12.15 and 3.14.6 give different messages (measured here). The status is the same on every version, each manifest records the Python version, and r1 has no `invalid` answer.
3. The duplicate-key check is still quadratic. An answer with 20,000 extra keys took under 2 seconds here.

### 11.3 New finding from re-review 3

#### REV-012 — P2 — Closed in re-review 4 (see 12.2) — New in re-review 3; owner action — Approved criterion 17 is not met: the exposure register has no owner-approved standing and its 36 entries are proposals

- **Origin.** This is the owner decision that REV-005 left outstanding when it was closed in re-review 1. It was not blocking then, because no criteria were approved. On 2026-12-29 the owner approved criteria 1 to 18. Criterion 17 is one of them. It gets its own identifier so that the closed REV-005 is not reopened.
- **Artifacts:** [exposure register](../../configs/labeling/histor_llm_assessment_exposure_register.csv), column `approval_status` (36 of 36 rows `PROPOSED_PENDING_OWNER`); [specification](../../docs/research/histor_llm_assessment_preparation_specification.md), section 4 ("Standing of the new register (open, D-0305-6)") and section 8 (row D-0305-6); implementation report, section 10 (row 17) and section 13 (open items 1 to 3).
- **Observed.**
  - Criterion 17 reads: "Exposure entries are in the Activity 03.03 register or an owner-approved versioned successor."
  - The entries are in a separate file. The specification says that it is neither the Activity 03.03 register nor an approved successor.
  - The owner's message decides D-0305-6 (c) and approves the criteria. It does not decide (a), the standing of the file, or (b), the entries. It directs edits to the register, which is not an approval of it.
  - Three things inside (b) are therefore unconfirmed: the class `material` of rows EXP-0305-0015 to -0036, which the implementer chose; the treatment "none" of EXP-0305-0002, the wording statistics over all partitions; and the 12 trial rows.
  - The implementation report says the same: "Not met until the owner decides D-0305-6 (a). An implementer cannot close this."
- **Expected.** Criterion 17 as the owner approved it; codebook §10.1 ("or its approved versioned successor").
- **Impact.** No data or code defect. The effect is on governance: the codebook §10.1 checks "every inspected record appears in the exposure register" and the rule that later selection reads both sources have no approved second source. Criterion 11 depends on it in part, because the treatment of the aggregate entry EXP-0305-0002 is approved only when the entries are.
- **Minimal correction.**
  1. Owner: decide D-0305-6 (a), successor or named supplement, and say that the chosen standing satisfies criterion 17 and codebook §10.1.
  2. Owner: decide D-0305-6 (b) for the 36 entries, and with it confirm or replace the class `material` of rows EXP-0305-0015 to -0036.
  3. Record the decision: `approval_status` in the register; specification sections 4 and 8; implementation report sections 10 and 13; the tracker row. No code change is needed.
- **Required regression test.** None for an owner decision. If the class of a row changes, the register tests must be updated in the same change and a reviewer must read that diff.
- **Note for the owner on (a).** The Activity 03.03 register is pinned by the freeze, and the new file has a different column set and its own exposure-type names. A named supplement that is read together with the frozen register changes nothing that is frozen. A successor would have to carry the 61 approved entries as well. Either can work; the decision should name the pair of files that selection must read.

### 11.4 Independent verification (re-review 3)

Environment: macOS (Darwin 27.2.0, arm64), Python 3.14.6, PyArrow 26.0.1, PyYAML 6.0.4, `uv run --locked`. Every command below was run by this session on 2026-12-29.

| # | Check | Actual result |
| --- | --- | --- |
| 1 | `uv run --locked pytest -q` | **317 passed, 6 skipped.** The 6 skips are golden-gated; they are not passes |
| 2 | `uv run --locked pytest tests/unit/test_histor_llm_assessment.py -q` | 107 passed (107 collected, 68 test functions). The data-gated register tests ran |
| 3 | `HISTOR_GOLDEN=1 uv run --locked pytest -q` | 322 passed, 1 skipped (`HISTOR_AUDIT_OUT` not set) |
| 4 | `uv run --locked ruff check .` | All checks passed |
| 5 | `uv run --locked ruff format --check .` | 1 file would be reformatted, 156 already formatted. As before: the committed `reports/implementation/histor_labeling_methodology_codebook_corrections.md`. The three Python files of the change set are formatted |
| 6 | Module tests on Python 3.12.15 (`uv run --isolated --python 3.12 --locked --offline pytest tests/unit/test_histor_llm_assessment.py -q -p no:cacheprovider`) | 107 passed. The project environment and `uv.lock` were not changed |
| 7 | Exact diff (11.1) | Seven earlier copies hashed; each equals the value in section 10.1. Diffs computed by me |
| 8 | Current test file against the earlier module `3a9f09df…59f3` | 11 failed, 96 passed. The 11 are REV-011 tests |
| 9 | `prepare-trial` (specification §7, with `--profile-training-requests`) into the new directory `rereview3-requests-r1-20261229` | 18 requests, 12 natural, 6 fixtures, 0 outside train, 12 protected groups, 0 oversize. **6 of 6** data files have the hashes in the r1 manifest |
| 10 | `ingest` of `trial-execution-r1-20261229/responses.jsonl` against the package from check 9, into the new directory `rereview3-assessments-r1-20261229` | 18 complete, 0 not run, 0 retry pending. **4 of 4** data files have the hashes in the r1 manifest |
| 11 | All 20 output directories that have a manifest, against their own manifests and against r1 | Each directory's data files match its own manifest, and all match r1 (6 of 6 or 4 of 4). Code hashes recorded: `3e22e10f`, `fb1dc313`, `21df9626`, `3a9f09df`, and `267aa138` for the `corrections3` pair and mine. No earlier directory was overwritten. My manifests differ from r1 only in `execution` fields, the request directory path and the dependent request-manifest hash |
| 12 | No label created (Parquet of check 10 read directly) | 18 rows; `semantic_label` and `weak_legitimate_label` are null-typed columns with 18 nulls each; `human_verified` false and `label_status = unlabeled` for all 18; the 12 natural records are `train`, the 6 fixtures have no partition |
| 13 | Accepted artifacts before and after my runs | The five 03.04 files (`labeling_evidence.parquet` `b753c7cd…fb291b`); frozen assignments `16772f55…d547f9`; freeze `manifest.json` `864e55fe…5c58`, equal to its `.sha256` file; r1 responses `2ada50b2…d47c`; the Activity 03.03 register `fe18013a…c929`. All 9 unchanged. Codebook, case catalog, roadmap, naming conventions, `configs/data/`, the two acceptance records, the 03.03 specification, `pyproject.toml` and `uv.lock` have no diff against `HEAD`. No file under `data/` outside `llm_assessment/` is newer than 2026-12-10 |
| 14 | Contract and ingest probes (`probe_contract.py`, `probe_ingest.py`, `probe_closed.py`; synthetic) | As in section 11.2: 60,862 answers, 0 raised, 0 unstorable; 15 hostile ingests completed; 3 response-file defects stop the run, as specified |
| 15 | Register against the frozen assignments (`check_register.py`; identifiers, groups and partition names only) | 36 rows; 34 target rows, 0 mismatches; classes 34 `material` and 2 `non_material`; 9 held-out groups with 89 validation and 114 test targets; 8 training groups with 1,071 targets, all training; frame figures of the specification reproduced; 11 in-memory mutations, of which 9 are reported by the check and 2 by the pinned decision test |
| 16 | Incident account (`verify_incident.py`; identities, counts, lengths and hashes only) | As in the table of section 11.2 |
| 17 | Owner's message in report section 13 against my brief | Identical, 15 lines |
| 18 | Third-round figures in the corrections report (section 8) and the implementation report (sections 8, 10, 12, 13) | Test counts, static-check results, the module diff, file hashes before and after, the code hash in the `corrections3` manifests, the register counts, the frame figures and the incident figures all agree with what I measured |

**Blockers and limits**

- The takeover review itself cannot be observed. My check shows what the stored scripts select. It cannot show what ran, that the list of displays is complete, or that nothing was taken from the text (REV-001).
- The owner's message reached me inside my brief, as it reached the implementer inside theirs. The two copies agree. The owner should confirm the decisions in the acceptance record.
- I did not run the priority-route check of the 203 excluded targets. It needs routing evidence of held-out records, which my brief does not allow me to read (REV-001, condition 1).
- I did not repeat the rule-by-rule tracing of the prompt and fixtures, or the clause-by-clause reading of ADR 008. The three files are byte-identical to the ones earlier reviews checked.
- The first-round diff (`3e22e10f` to `21df9626`) still cannot be reconstructed (section 9.1).
- The model identity, the owner's authorization of Activity 03.05 and the statement that GPT is unavailable are still recorded only in implementer documents.
- **Data read.** I displayed no record text of any partition. For held-out records I read identifiers, protected groups and partition names. One check went further inside the process and I state it plainly: the incident check loaded the recorded diffs of all 10,418 targets into memory, to rebuild one hash and to replay six selections. Rebuilding the population of display C1 applies four phrase patterns to the added text of every cluster representative. The script printed identities, counts, character limits and hashes only, and wrote nothing to disk. Its phrase counts used training targets only. The real-data pipeline runs built requests for training targets only. All contract probes used synthetic definitions.
- My two output directories are new and git-ignored. Temporary files are outside tracked source and hold no record text: `/private/tmp/claude-501/s/958212932855/scratchpad/rerev3_0305/probe_contract.py`, `/private/tmp/claude-501/s/958212932855/scratchpad/rerev3_0305/probe_ingest.py`, `/private/tmp/claude-501/s/958212932855/scratchpad/rerev3_0305/probe_closed.py`, `/private/tmp/claude-501/s/958212932855/scratchpad/rerev3_0305/check_register.py`, `/private/tmp/claude-501/s/958212932855/scratchpad/rerev3_0305/verify_incident.py` and `/private/tmp/claude-501/s/958212932855/scratchpad/rerev3_0305/compare_runs.py`. The same directory holds a scratch copy of the repository layout with the earlier module and two synthetic workspaces. It can be cleared.
- I edited this file only. I changed no code, test, configuration, data or other document, and made no commit.

### 11.5 Acceptance-criteria matrix after re-review 3

The owner approved criteria 1 to 18 on 2026-12-29. This is the first assessment against approved criteria.

| # | Criterion (short) | Result | Basis |
| --- | --- | --- | --- |
| 1 | Assessor sees only the pair, changed fields and an opaque identifier | **Met** | `assessor_messages.jsonl` of my run is byte-identical to r1, which the first review checked message by message |
| 2 | No validation or test record is assessed | **Met** | 12 of 12 natural requests are `train`; `ingest` re-checks |
| 3 | Contract uses codebook values and rejects everything else | **Met** | REV-003, REV-009 and REV-011 closed; 60,862 probe answers, none accepted outside the contract and none raised |
| 4 | Status and retry follow codebook §6.2 and §13 | **Met** | Lifecycle confirmed in the ingest probes, including retry after a hostile answer |
| 5 | No label of any kind is created | **Met** | Check 12 |
| 6 | Inputs pinned; accepted artifacts unchanged | **Met** | Check 13. REV-008 is pre-existing |
| 7 | Outputs deterministic; manifests recompute | **Met** | Checks 9 to 11 |
| 8 | Trial exposure is registered | **Met** | 12 trial rows equal my `exposure_entries.csv` and the frozen assignments |
| 9 | Single-assessor decision recorded | **Met** | ADR 008. Its acceptance, D-0305-1, is a separate owner decision |
| 10 | Tests and static checks pass | **Met** | Checks 1 to 6 |
| 11 | No held-out record used, or every exposure registered with an owner-approved treatment | **Met for the ten held-out displays; one part pending** | All ten are registered and the owner decided their treatment. The aggregate entry EXP-0305-0002 has the treatment that Activity 03.03 §3 gives its class, but the entry is still a proposal (REV-012). That no other held-out text was displayed rests on the author's account |
| 12 | Every prompt rule traces to the codebook or catalog | **Met** | First review; prompt unchanged. The author reports one possible influence on the choice or wording of a rule whose content is in the catalog |
| 13 | Contract enforces the applicable codebook §12 consistency rules | **Met** | REV-003 cases confirmed again |
| 14 | Tool text is inert; hidden characters handled as documented | **Met, with REV-006** | The tooling calls no model and executes no text. The prompt still says more about hidden characters than the rendering does |
| 15 | Assessor receives only `assessor_messages`; channel recorded | **Met** | Unchanged since the first review |
| 16 | ADR 008 leaves the codebook unchanged and lists what it would change | **Met** | ADR and codebook unchanged since re-review 1 |
| 17 | Exposure entries in the 03.03 register or an owner-approved successor | **Not met** | REV-012 |
| 18 | Report figures agree with the artifacts | **Met** | Check 18 |

### 11.6 The third round against the owner's authorization

The owner limited the round to five items. I compared each change with them.

| Authorized item | What was done | Inside the authorization |
| --- | --- | --- |
| Incorporate the incident account into the implementation report, with the corrections of its section 6 | Report section 12; section 8 corrected to 22 displayed targets and 36 entries; seven register rows added | Yes. The account's third correction, the two scanner-summary displays, was left to the owner, as the account says |
| Record decisions 2 and 3 | Report sections 10 and 13; specification sections 4 and 8; treatment in ten register rows | Yes. The specification also states the effect on the sampling frame and binds later tooling. Both follow from the decision and from this review's earlier requirements |
| Reclassify rows EXP-0305-0015 to -0029 to an Activity 03.03 §3 class | 15 rows set to `material`; register tests extended | Yes. The class was not named by the owner. The implementer chose one, said so in every document that carries it and left every entry proposed |
| Fix REV-011 as a rule for the whole answer, with regression tests | Module, 15 test cases, specification section 3.4 | Yes |
| Update the tracker row | One row | Yes |

Nothing else was changed. REV-006 and REV-008 were left alone. The implementer did not decide D-0305-6 (a) or (b), did not read routing evidence of held-out records, did not edit the incident account, the codebook, ADR 008 or any accepted artifact, and made no commit. The owner decisions are recorded as the owner worded them.

### 11.7 Regressions and assessment by area

**Regressions from the third round.** None found. What I checked:

- The reordered `context_requested` check gives the same result and the same single message for every answer that did not raise before. When every item is a context class, the items are text and the two forms of the distinct-items test are equal.
- The Unicode check rejects only text that cannot be encoded as UTF-8. Complete surrogate pairs and characters above U+FFFF are accepted.
- The new handler sits after the handlers for a syntax error and a duplicate key, so their messages are unchanged.
- The r1 re-ingest is byte-identical (check 10), so no r1 answer changed status or stored text.
- The relaxed register rule is pinned by a second test (11.2, REV-001).
- The test helper changes are additive. No existing expected value changed.

**Code quality.** The correction is small and local, each part has a comment that gives its reason, and the docstring of `evaluate_response` states the rule. The broad handler is limited to the call that parses the answer. Errors that the request package causes still raise.

**Research integrity.** No label was created. Assessor output is still stored as `assessor_label`. The incident record separates what was reproduced from what is the author's statement. The implementer marked its one unavoidable choice, the class `material`, as its own in every document that carries it. The held-out exposure is treated at component level, which is the stricter alternative and the one this review recommended.

**Data.** Raw data, the frozen split, the 03.04 evidence dataset, the Activity 03.03 register and codebook v0.3 are unchanged. Every earlier output directory is intact.

**Security.** The tooling makes no model or network call and executes no tool text. The availability weakness of REV-009 and REV-011 is closed as a class: an answer cannot stop a run in any way I could construct.

**Leakage.** Selection and ingest are training-only, as before. The held-out exposure of 2026-12-29 now has a recorded treatment. It is not yet enforced by any tooling, because none exists (REV-001, condition 2).

**Naming and governance.** The activity keeps its locked roadmap name. No legacy step numbering is used. The tracker status is a permitted value.

**Residual risks added.**

- The reference sampling frame is smaller by 203 targets (6.5%), unevenly: 7.3% of test and 5.7% of validation. Population estimates from reference samples describe the reduced frame.
- If any excluded target has a priority route, the certainty stratum of codebook §8.3 and the exclusion conflict. This is unknown until the count is made. The test partition holds three priority targets in all.
- Aggregate exposure (EXP-0305-0002) and the possible influence on one prompt rule remain. They are limitations to disclose, not defects that a correction can remove.
- The change set has been through four sessions of edits without a commit. Earlier versions of the changed files exist only in scratch directories that can be cleared. The owner may wish to authorize a commit once the activity is accepted.

### 11.8 Required before acceptance

1. **REV-012 (blocking; owner).** Decide D-0305-6 (a) and (b), including the class `material` of rows EXP-0305-0015 to -0036. Record the decision in the register, the specification, the implementation report and the tracker. If only those records change and the code and test hashes stay `267aa138…006e` and `146d5ac2…5808`, a reviewer needs to read that diff only.
2. **Conditions from REV-001 (not blocking Activity 03.05; owner).** Authorize the priority-route count of the 203 excluded targets and see its result before any reference sample is selected, preferably now. Carry the enforcement requirement into Activity 03.08 and the §10.1 wording into codebook v0.4.
3. **Owner decisions that do not need code:** D-0305-1 (ADR 008, including the amendments to decisions #11 and #9), D-0305-2 to D-0305-5, the scheduling of REV-006, authorization to correct REV-008, and whether the two scanner-summary displays of the incident account are registered.
4. **Tracker.** Update the Activity 03.05 row with this result when it is next edited.

Owner acceptance remains required.

## 12. Re-review 4 — 2026-12-30

### 12.1 Revision and diff reviewed

Base `e8e5b25` (`main`), nothing committed. `git status` shows the same 14 paths as at re-review 3.

| File | Changed in the fourth round | SHA-256 at re-review 4 |
| --- | --- | --- |
| `configs/labeling/histor_llm_assessment_exposure_register.csv` | Yes (two columns) | `e4401ec9bc5347b9be34e99f7755e951077d4ae12f48d17d311360e399177f05` |
| `docs/research/histor_llm_assessment_preparation_specification.md` | Yes (status line; sections 4 and 8) | `444122aa460758cdd2d64a07851fc05bf676b20d14e7b855a00b957b4190a930` |
| `reports/implementation/histor_llm_assessment_preparation.md` | Yes (status line, header note, sections 8, 10 and 13; section 14 new) | `8d095f60fa8111daa77e1120a44cedafcb4a6abc1a5ac7cd05f9073ae6a94c19` |
| `docs/research/research_progress.md` | Yes (two rows) | `22b25fada75bccbed88d03c1fae7d225585b777c284d6e3c8d3424ae3023ae70` |
| `reports/implementation/histor_llm_assessment_preparation_corrections.md` | Yes (header; section 9 new) | `5dd6db75d693f1dd0512dd01ff690dc63bed29b3165f3c5e7d8a6bef6ea51e39` |
| `src/mcp_history_security/data/histor/llm_assessment.py` | No | `267aa138eeceb4ba5d0a12cc772e3bdf99bd028d99887ae1bd2ea87c778a006e` |
| `tests/unit/test_histor_llm_assessment.py` | No | `146d5ac2b77b97c610f40a7d781a0019f40b701b3df7e0004f2d034ceb9d5808` |
| `pipelines/histor_llm_assessment.py` | No | `568f28264eae918b0ce44923830d69d62b1a37af9407b2206f6b1d241ae791be` |
| Protocol configuration, prompt, fixtures, ADR 008, incident account | No | `3d626036…efbb`, `48cb56bf…1b61`, `49f01682…1e60`, `16bd10e0…d8a5`, `cc992f5b…55ab`: the values of section 11.1 |

**The diff is exact.** The implementer left copies of the five changed files in `/private/tmp/claude-501/s/958212932855/scratchpad/fix4_0305/before/`. I hashed them. Each equals the hash in section 11.1, and the register copy also equals the hash the orchestrating session recorded. I computed every diff from those copies and read each one in full.

### 12.2 Status of each earlier finding

| Finding | Severity | Status | Evidence in this re-review |
| --- | --- | --- | --- |
| REV-001 | P1 | **CLOSED** | Exclusion rows and counts confirmed against the frozen assignments (12.3, check 7). The incident record in report section 12 is unchanged. The three conditions are recorded (below) |
| REV-002 | P2 | **CLOSED** | Criteria 1 to 18 are owner-approved. The fourth round changed only the evidence and open-point cells of rows 8, 10, 11 and 17 |
| REV-003 | P2 | **CLOSED** | My probe: the five cases are `invalid`; the allowed counterpart with the concern set is `complete` |
| REV-004 | P2 | **CLOSED** | ADR 008 is byte-identical to the version earlier re-reviews read; codebook v0.3 has no diff against `HEAD` |
| REV-005 | P2 | **CLOSED** | The data-gated register test ran and passed; the outstanding owner decision is made (REV-012) |
| REV-006 | P3 | **OPEN**, not blocking | Prompt and module unchanged. Outside the authorization |
| REV-007 | P3 | **CLOSED** | Module and tests unchanged; the module's tests pass; a component with one exposed row was selected in 0 of 200 seeds |
| REV-008 | P3 | **OPEN**, pre-existing, not blocking | The 03.04 acceptance record still holds the 63-character value and the tracker the prefix `b753c7dd`. The dataset is `b753c7cd…fb291b` |
| REV-009 | P3 | **CLOSED** | My probe: indexes of 10, 4,301 and 200,000 digits are `invalid` |
| REV-010 | P3 | **CLOSED** | The tracker row is accurate for the revision it describes (below) |
| REV-011 | P3 | **CLOSED** | My probe: a 5,000-digit integer, a lone surrogate and 100,000 nested arrays are each `invalid`; none raises |
| REV-012 | P2 | **CLOSED** | Below |

**REV-012 — CLOSED.** The three parts of the minimal correction:

1. *Decision (a).* The owner chose the named supplement, named the pair of files that form the register, and approved the supplement as meeting criterion 17. Specification sections 4 and 8, report sections 8, 10 and 14 and the tracker say this.
2. *Decision (b).* The owner approved all 36 entries, including the class `material` of rows EXP-0305-0015 to -0036. That covers the treatment "none" of EXP-0305-0002 and the 12 trial rows.
3. *Recording.* I compared the register cell by cell with the earlier file. `approval_status` changed in 36 rows, from `PROPOSED_PENDING_OWNER` to `APPROVED_BY_OWNER_20261230`. One sentence of `remaining_uncertainty` changed in the 22 rows EXP-0305-0015 to -0036, from "the owner confirms it with D-0305-6 (b)." to "the owner approved it with D-0305-6 (b) on 2026-12-30." Nothing else changed: same header, row order and CRLF line endings. The Activity 03.03 register is still `fe18013a…c929`, with 61 approved rows.

The changed sentence was not named in the owner's message. It would otherwise have said that a decision already made was awaited, and the specification and the report disclose the change. I accept it as part of recording decision 2.

*Is criterion 17 met?* Its text says "owner-approved versioned successor", and the owner chose a supplement. The criteria are the owner's, and the owner stated that this file meets this one. I therefore assess it as met, by that decision. The documents say openly that the message does not name codebook §10.1 (section 12.6, item 2).

**REV-001 conditions.** Specification section 4, report section 14.2 and the tracker carry all three: the priority-route count as the required first step of Activity 03.08, before any reference sample is selected; refusal of the nine groups with a test, and selection that reads both register files; and the §10.1 wording in codebook v0.4. The specification and the report also carry the thesis disclosure; the tracker's short form omits it. The count was not made, as the owner decided.

**Tracker.** The Activity 03.05 row gives the result of re-review 3 by finding ID, both sets of owner decisions and the fourth round. It says that the round is not yet re-reviewed and that REV-012 is still open. That was true when written and is superseded by this re-review. Both status values are permitted ones and are unchanged. I did not edit the tracker.

### 12.3 Independent verification (re-review 4)

Environment: macOS (Darwin 27.2.0), Python 3.14.6, `uv run --locked`. I ran every command below on 2026-12-30.

| # | Check | Actual result |
| --- | --- | --- |
| 1 | `uv run --locked pytest -q` | **317 passed, 6 skipped** (golden-gated; not passes) |
| 2 | `HISTOR_GOLDEN=1 uv run --locked pytest -q` | 322 passed, 1 skipped (`HISTOR_AUDIT_OUT` not set) |
| 3 | `uv run --locked pytest tests/unit/test_histor_llm_assessment.py -q` | 107 passed. The six register tests ran and passed on the approved register |
| 4 | `ruff check .` and `ruff format --check .` | All checks passed; 1 file would be reformatted, 156 already formatted. It is the committed `histor_labeling_methodology_codebook_corrections.md`, as before |
| 5 | `prepare-trial` with the command of specification §7, into the new directory `rereview4-requests-r1-20261230` | 18 requests, 12 natural, 6 fixtures, 0 outside train, 0 oversize. **6 of 6** data files identical to r1 |
| 6 | `ingest` of the r1 responses against that package, into the new directory `rereview4-assessments-r1-20261230` | 18 complete. **4 of 4** data files identical to r1. Read directly from the Parquet: both label columns are null-typed with 18 nulls; `human_verified` false and `label_status = unlabeled` for all 18; 12 natural records are `train` |
| 7 | Register against the frozen assignments (identifiers, groups and partition names only) | 34 target rows, 0 mismatches; 10 exclusion rows, EXP-0305-0020 to -0029, in 9 groups with 89 validation and 114 test targets |
| 8 | Owner's message in report section 14 against my brief | Identical, 11 lines |
| 9 | All 22 run directories with data files against their manifests and r1 | All match. Every file that existed under `llm_assessment/` before my run has the same hash after it |
| 10 | Accepted artifacts | 03.04 r2 files unchanged by my runs; frozen assignments `16772f55…d547f9`; Activity 03.03 register `fe18013a…c929`. Codebook, case catalog, roadmap, naming conventions, `configs/data/`, both acceptance records, `pyproject.toml` and `uv.lock` have no diff against `HEAD`. No file under `data/` outside `llm_assessment/` is newer than 2026-12-10 |
| 11 | Contract and selection probe (`probe_closed.py`, synthetic definitions) | As in section 12.2 |
| 12 | Figures in the corrections report, section 9 | Test counts, static checks, the register comparison and the file hashes agree with mine |

**Limits**

- The owner's message reached me inside my brief, as it reached the implementer. The owner should confirm it in the acceptance record.
- For findings closed earlier I ran a short probe and the test suite. I did not repeat the larger probe sets, the incident replay, the Python 3.12 run or the clause-by-clause reading of ADR 008; the files concerned are byte-identical.
- The limits of section 11.4 on the takeover review, the model identity and the first-round diff still apply.
- I displayed no record text of any partition and read no routing evidence of a held-out record. The training-only pipeline runs loaded training definitions in the process.
- Temporary files are outside tracked source, in `/private/tmp/claude-501/s/958212932855/scratchpad/rerev4_0305/`, and hold no record text. I edited this file only and made no commit.

### 12.4 The fourth round against the owner's authorization

| Authorized item | What was done | Inside the authorization |
| --- | --- | --- |
| Recording only, no code change | Module, tests, pipeline, configuration, prompt and fixtures are byte-identical | Yes |
| Record decisions 1 and 2 in the register, specification, implementation report and tracker | Done in all four | Yes |
| Bring the tracker row up to date with re-review 3 and REV-012 | Activity 03.05 row | Yes |
| Record the priority-route count for Activity 03.08 with the other two REV-001 conditions | Specification section 4, report section 14.2, and a sentence in the tracker row for Activities 03.06–03.09 | Yes. The second tracker row was not named in decision 3, but decision 4 asks for a record under Activity 03.08 and that row holds it. The implementer disclosed the choice |
| No commit or push | `HEAD` is still `e8e5b25` | Yes |

No owner decision is overstated. The implementer listed what the message does not say and decided none of it.

### 12.5 Acceptance-criteria matrix and assessment by area

| Criteria | Result | Basis |
| --- | --- | --- |
| 1 to 7, 9, 10, 12, 13, 15, 16 | **Met** | Section 11.5. The code, prompt, fixtures and ADR are byte-identical, and checks 1 to 6 and 10 to 11 were repeated here |
| 8 | **Met** | Trial rows agree with the frozen assignments; the entries are now approved |
| 11 | **Met** | The pending part of section 11.5 is resolved: EXP-0305-0002 is approved with the other entries. That no other held-out text was displayed still rests on the author's account |
| 14 | **Met, with REV-006** | Unchanged |
| 17 | **Met** | By owner decision D-0305-6 (a) and (b) (section 12.2) |
| 18 | **Met** | Checks 8 and 12 |

- **Regressions:** none found.
- **Research integrity and leakage:** no label was created. The held-out exposure has an approved entry and an approved treatment. The exclusion is still recorded and not enforced, because no reference-selection tooling exists.
- **Data and security:** accepted artifacts are unchanged. No executable content changed.
- **Naming and governance:** the locked activity names are used, and no completion is claimed.

**Residual risks.** Those of section 11.7 remain, except that the owner has now scheduled the priority-route count. In addition:

- The two register files have different columns and no combined view. The tooling of Activities 03.06 and 03.08 must define how it reads them together.
- No test pins the hash of version 1.0 or the approval status. A later edit would show only against specification section 4.

### 12.6 For the owner

None of these blocks the verdict.

1. **Owner acceptance of Activity 03.05**, with confirmation of the messages of 2026-12-29 and 2026-12-30 in the acceptance record, and authorization to commit.
2. **Codebook §10.1.** Say in the acceptance record that the supplement also satisfies "approved versioned successor" in §10.1, or have codebook v0.4 name both files.
3. **Remaining decisions:** D-0305-1 to D-0305-5; the scheduling of REV-006, before the pilot; authorization to correct REV-008; whether the two scanner-summary displays are registered; whether the examples in the accepted Step 08 documents are covered by the Activity 03.03 register.
4. **REV-001 conditions.** Reading both register files is already needed for selection in Activity 03.06, before Activity 03.08 begins.
5. **Tracker.** When the Activity 03.05 row is next edited, add this result and the closure of REV-012.
