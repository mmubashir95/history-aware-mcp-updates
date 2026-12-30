# Phase 03 — Researcher Acceptance Record, Activity 03.05

**Research location:** Phase 03 — HISTOR Data Labeling, Activity 03.05 — GPT and Claude Assessment Preparation (Claude only, [ADR 008](../decisions/008_single_assessor_llm_assessment.md)).
**Researcher decision date:** 2026-12-30.
**Basis:** the [independent review](../../reports/reviews/histor_llm_assessment_preparation.md), including re-review 4 (section 12); the [implementation report](../../reports/implementation/histor_llm_assessment_preparation.md); the [corrections report](../../reports/implementation/histor_llm_assessment_preparation_corrections.md); and the [incident account](../../reports/implementation/histor_llm_assessment_incident_account.md).

## 1. Formal acceptance

| Item | Value |
|---|---|
| Reviewed revision | Uncommitted change set on `e8e5b25`, identified by the hashes in section 12.1 of the review |
| Independent verdict | APPROVED (re-review 4, 2026-12-30), after CHANGES REQUIRED in the first review and re-reviews 1 to 3 |
| Acceptance criteria | 1 to 18, approved by the owner on 2026-12-29; all met, criterion 14 with REV-006 open |
| Researcher decision | **Accepted** 2026-12-30 |

The owner confirmed the decision messages of 2026-12-29 and 2026-12-30, which are quoted in sections 13 and 14 of the implementation report.

After the verdict, the close-out changed documents only: this record, the status of ADR 008, the status and decision notes of the [specification](histor_llm_assessment_preparation_specification.md), the [tracker](research_progress.md), and the hash correction in section 6. These edits have not been independently reviewed. No code, test, configuration or data changed.

## 2. Accepted evidence

Trial r1 is under `data/interim/histor/llm_assessment/` (git-ignored; pinned by hash).

| Artifact | SHA-256 |
|---|---|
| `trial-requests-r1-20261229/requests.jsonl` | `d83c0529757d743616846e695221a17b7e94da3858ce04fcabbcd4861ef99175` |
| `trial-requests-r1-20261229/assessor_messages.jsonl` | `a2c03d0e490cc63c9f007e7ac809d339130cf342ec5a6b5f92dcf987842561d0` |
| `trial-requests-r1-20261229/trial_selection.csv` | `0edfd622285367d3e077fdac20ddb3003ed12952b092b90bfcfc0ea34e44b390` |
| `trial-requests-r1-20261229/exposure_entries.csv` | `fc1b67e122f1e4b3d80408ebc4465355a2f4fb7101ca10ce78f1865797ebf2cf` |
| `trial-requests-r1-20261229/request_statistics.csv` | `06f4cf8c3ca01e14be1ebd329cec363f9a20933246e15ff37bcdddb90aad9531` |
| `trial-requests-r1-20261229/validation.json` | `9bf33affd060ed92d34aca9063e9a501ce60a4d9c36a52f607a1ba62068f53c3` |
| `trial-assessments-r1-20261229/assessments.parquet` | `1f7c379ace803020bc8f1f36ed94beb19f123f7018b7a07c5a167679d867cc22` |
| `trial-assessments-r1-20261229/assessment_statistics.csv` | `ff1aeef124b4faecd4af830d21194fb0646e5ceb9573ae5fc9c0050332d0fed6` |
| `trial-assessments-r1-20261229/fixture_agreement.csv` | `d90f500768109898ddd5377722bdb0a728ef69757f5fb2698eafc1f3db320c8a` |
| `trial-assessments-r1-20261229/validation.json` | `2100f734ea2973d80808bd52da566fcece8ab808840240139d07320d5173f3bd` |

| Accepted source | SHA-256 |
|---|---|
| `src/mcp_history_security/data/histor/llm_assessment.py` | `267aa138eeceb4ba5d0a12cc772e3bdf99bd028d99887ae1bd2ea87c778a006e` |
| `pipelines/histor_llm_assessment.py` | `568f28264eae918b0ce44923830d69d62b1a37af9407b2206f6b1d241ae791be` |
| `tests/unit/test_histor_llm_assessment.py` | `146d5ac2b77b97c610f40a7d781a0019f40b701b3df7e0004f2d034ceb9d5808` |
| `configs/labeling/histor_llm_assessment.yaml` | `3d62603673583700125b1673757ee8460cddf4a3628a847ac90476e39547efbb` |
| `configs/labeling/histor_llm_assessment_prompt_v0_1.md` | `48cb56bfb384f7a4130701a1b76ad5a3ea1c4e458abfc39199c48f6f6c5f1b61` |
| `configs/labeling/histor_llm_assessment_protocol_fixtures.json` | `49f016821be76a1a59980847ef874da5aa27f03c15715639d528344379451e60` |
| `configs/labeling/histor_llm_assessment_exposure_register.csv` (supplement, version 1.0) | `e4401ec9bc5347b9be34e99f7755e951077d4ae12f48d17d311360e399177f05` |

The r1 manifests record the code hash of the module before the corrections. The accepted module reproduces all ten data files above byte for byte (review, section 12.3).

Inputs, all unchanged: Activity 03.04 r2 evidence (`b753c7cd…fb291b`), frozen Activity 03.03 v1.0 assignments (`16772f55…d547f9`), the Activity 03.03 exposure register (`fe18013a…c929`) and codebook v0.3.

Key figures: 12 training targets and 6 protocol fixtures; 18 of 18 assessments complete; no labels, weak labels or human verification. The trial shows that the protocol works. It is not evidence of accuracy.

## 3. Owner decisions

| ID | Decision |
|---|---|
| D-0305-1 | **Accepted:** ADR 008 items 3 to 5, including the amendments to approved codebook decisions #11 (weak-L needs a single-assessor L with no finding, plus audit) and #9 (assessor false-L rate replaces the shared-error metric). The thesis will state the single-model limitation |
| D-0305-2 | **Deferred to Activity 03.06:** execution channel. To be decided before the pilot runs |
| D-0305-3 | **Deferred to Activity 03.06:** second-pass context. To be decided after the pilot measures how often context is requested |
| D-0305-4 | **Decided for the pilot:** keep the 60,000-character limit. The rest is decided after the pilot |
| D-0305-5 | **Decided:** keep `claude-fable-5-2` pinned. In the pilot, take the model ID from the execution channel where it is available, not from the model's own statement. A model change needs a new protocol version and trial |
| D-0305-6 (a) | **Decided:** the exposure register is version 1.0 of a named supplement to the frozen Activity 03.03 register; the two files together are the project's exposure register. The supplement meets criterion 17 and also satisfies "approved versioned successor" in codebook §10.1 |
| D-0305-6 (b) | **Approved:** all 36 entries, including the class `material` of rows EXP-0305-0015 to -0036 |
| D-0305-6 (c) | **Decided:** the nine protected components of the displayed held-out targets (89 validation and 114 test targets) are excluded from reference sampling |
| Scanner summaries | **No register rows needed.** Scanner summaries of two targets were displayed in the takeover review. The incident account (section 3.4) identifies them as `get_buying_guide` and `broker_connections`, both training targets. This identification is likely, not certain, because the original query used `LIMIT` without an order |

## 4. Open findings and required later work

| When | Requirement |
|---|---|
| Activity 03.06, before the pilot sample is selected | Check whether examples in the accepted Step 08 documents are covered by the Activity 03.03 register. Make pilot selection read both register files |
| Activity 03.06, before the pilot runs | Fix REV-006 (P3) in protocol v0.2: the prompt claims more hidden-character rendering than the code does. Decide D-0305-2 |
| Activity 03.06, after the pilot | Decide D-0305-3 and the rest of D-0305-4 |
| Activity 03.08, before any reference sample is selected | First, count the priority routes among the 203 excluded targets and report the count to the owner. Reference selection must refuse the nine excluded groups, with a test, and read both register files |
| Codebook v0.4 | Name both register files. Address the §10.1 zero-overlap check for the nine excluded groups. Include the accepted ADR 008 wording, unless it is folded in at the v1.0 freeze instead |
| Before any weak-L label is used | Run the contamination audit (ADR 008, item 4) |

## 5. Accepted limitations and residual risks

- **Held-out exposure.** The session that wrote the prompt had earlier been shown text from 7 validation and 3 test targets. The replay supports the incident account, but it cannot prove that the display list is complete or that the text had no influence. The account names one prompt rule that may have been influenced by earlier wording statistics. The thesis must disclose this.
- **Smaller reference frame.** 203 of 3,126 held-out targets (6.5%) are outside reference sampling. Reports of reference samples must state this.
- **Exclusion not yet enforced.** It is recorded, but no reference-selection tooling exists.
- **One assessor.** Weak-L candidates rest on one model's judgment.
- **Trial conditions.** The 18 trial messages were read in one context, and the model identity is the model's own statement.
- **Same model family in every role.** The implementer, the reviewers and the assessor were all Claude. The human audit in codebook §9 is the independent control.
- **Register version not tested.** No test pins the supplement's hash or approval status.
- **First correction round.** Its exact diff could not be reconstructed; the review read the whole module instead.
- **Formatting.** One pre-existing `ruff format` hit in `histor_labeling_methodology_codebook_corrections.md`, not introduced by this activity.

## 6. Correction to the Activity 03.04 record (REV-008)

With the owner's authorization of 2026-12-30, a transcription error was corrected. The SHA-256 of the Activity 03.04 `labeling_evidence.parquet` had lost one character.

| Place | Before | After |
|---|---|---|
| [Activity 03.04 acceptance record](phase03_activity_0304_acceptance_record.md), section 2 | `b753c7dd6d2fa668979e6292404dc3d3eb1433ce212be31f71c7f4732fb291b` (63 characters) | `b753c7cdd6d2fa668979e6292404dc3d3eb1433ce212be31f71c7f4732fb291b` |
| [Tracker](research_progress.md), Activity 03.04 row | `b753c7dd…fb291b` | `b753c7cd…fb291b` |

The dataset did not change, and nothing else in those two places was edited. REV-008 is resolved by this correction.

## 7. Scope

This acceptance does not start Activity 03.06. Codebook v0.3, the frozen partitions and all predecessor datasets are unchanged.
