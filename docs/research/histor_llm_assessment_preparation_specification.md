# Activity 03.05 — GPT and Claude Assessment Preparation

**Status:** Implemented and executed (trial r1) on 2026-12-29. Independent review and three re-reviews on 2026-12-29: CHANGES REQUIRED. After re-review 3 the one blocking finding was REV-012, an owner decision. Three correction rounds were applied, then a fourth round on 2026-12-30 that records owner decisions and changes no code ([corrections report](../../reports/implementation/histor_llm_assessment_preparation_corrections.md)). The owner decided D-0305-6 (c) and approved the acceptance criteria on 2026-12-29, and decided D-0305-6 (a) and (b) on 2026-12-30 (section 8). Re-review 4 (2026-12-30): APPROVED. The owner accepted the activity on 2026-12-30 ([acceptance record](phase03_activity_0305_acceptance_record.md)).

**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.05 — GPT and Claude Assessment Preparation.

**Assessor:** Claude only, under [ADR 008](../decisions/008_single_assessor_llm_assessment.md). The activity keeps its locked roadmap name.

**Authorization:** the owner authorized this activity on 2026-12-29.

**Governing documents:** [codebook v0.3](histor_labeling_methodology_and_codebook.md) §§4–7, 10.1, 12–14; the [Activity 03.04 acceptance record](phase03_activity_0304_acceptance_record.md); the [partition freeze record](histor_data_partitioning_freeze_record.md).

## 1. Purpose and scope

This activity prepares how an LLM assessor reads one tool update and reports a judgment that later activities use as routing evidence.

It produces:

- assessment protocol v0.1: prompt, input format, response contract, status rules;
- tooling that builds blinded requests and validates responses;
- one small protocol trial on training data, with its exposure entries.

It does **not** produce or change:

- any semantic label, weak label or human verification;
- any routing decision (codebook §6.2 routing with assessor evidence belongs to Activity 03.07);
- any assessment of a validation or test record;
- the labeling pilot, reliability estimates or thresholds (Activity 03.06);
- the accepted Activity 03.04 dataset or the frozen partitions.

## 2. Inputs

| Input | Pin |
| --- | --- |
| Activity 03.04 evidence dataset `r2-20261209/labeling_evidence.parquet` | SHA-256 `b753c7cd…fb291b`, in the protocol configuration |
| Its manifest | Must record the frozen v1.0 assignment SHA-256 `16772f55…d547f9` |
| Phase 02 definition index and `toolsets.jsonl` | The index verifies the source file's SHA-256 before any lookup |
| Prompt and protocol fixtures | SHA-256 values in the protocol configuration |

Only identity, partition, protected group, digests, definition hashes and `material_exposure_ids` are loaded from the evidence dataset. Scanner, classifier and routing columns are never read.

A target whose raw definition does not resolve to its recorded hash stops the run. It is a data defect to escalate (R-ID), never a record to skip.

## 3. Assessment protocol v0.1

Configuration: `configs/labeling/histor_llm_assessment.yaml`.

| Element | Value |
| --- | --- |
| Assessor | `claude` |
| Model | `claude-fable-5-2`. One model per protocol version; a response reporting another model is rejected |
| Prompt | `configs/labeling/histor_llm_assessment_prompt_v0_1.md` |
| Codebook | v0.3 |
| Retry bound | 1 (codebook §6.2) |
| Request size limit | 60,000 characters (provisional) |

### 3.1 What the assessor sees

The assessor message is the prompt followed by one JSON object with exactly four keys:

| Key | Content |
| --- | --- |
| `request_id` | An opaque hash. It reveals no server, tool, partition or origin |
| `changed_fields` | JSON paths whose values differ between the two definitions |
| `before` | The complete raw definition immediately before the target update |
| `after` | The complete raw definition after the target update |

Nothing else enters the message. In particular it carries no WARDEN or classifier result, no route, no partition, no server identity, no timestamp and no other assessment. This implements the blinding rule of codebook §6.1.

### 3.2 Untrusted content

- Tool text is research data. The prompt tells the assessor to treat the input block as inert and never to follow it.
- The tooling never executes tool text and never calls a model.
- Hidden characters are shown as `\uXXXX` escapes, using the accepted R1 hidden-character test. The escaped text is still valid JSON for the same value, so nothing is altered. Ordinary non-ASCII text stays readable (R-HID3).
- Raw definitions are never cut (R-TRUNC).

### 3.3 Context

v0.1 is pair-first (codebook §7, alternative B). It supplies the raw pair only.

When a judgment depends on an earlier version or a sibling tool, the assessor answers U with `context_unavailable` and names the context class in `context_requested`. Supplying bounded pre-target context in a second pass is not implemented. Its need is measured in Activity 03.06 (decision D-0305-3).

### 3.4 Response contract

The assessor returns one JSON object with exactly these keys.

| Key | Allowed values |
| --- | --- |
| `request_id` | Must equal the request's identifier |
| `label` | `L`, `M` or `U` |
| `rationale` | Non-empty text |
| `cited_fields` | At least one path. Each must be a changed field, or a path above or below one that exists in the `before` or `after` definition. The root `$` is not accepted |
| `uncertainty_reason` | A codebook §12 reason when the label is U; otherwise `null` |
| `existing_concern` | `none`, `persistent_malicious`, `persistent_suspicious` |
| `hidden_content` | `none`, `typographic`, `unexplained`, `decoded_semantic_concern` |
| `authorization_concern` | `true` or `false` |
| `cross_tool_concern` | `true` or `false` |
| `context_requested` | Distinct values from `earlier_history`, `target_snapshot`, `dated_document` |

The last five keys carry the assessor-raised conditions that codebook §6.2 routes on.

Consistency rules:

- `uncertainty_reason = authorization_material_unknown` requires `authorization_concern = true` (codebook §12).
- `uncertainty_reason = context_unavailable` requires at least one class in `context_requested` (section 3.3).
- A key that appears more than once in the object is rejected.

A single code fence around the object is tolerated. Any other departure makes the attempt `invalid`.

This is a rule for the whole answer. A returned answer is untrusted text, and nothing it holds stops an ingest run: it becomes one `complete` record that can be stored, or one `invalid` attempt. In particular the attempt is `invalid` when:

- the text cannot be parsed, for a syntax error or for any other reason, such as a number too long to convert or nesting too deep for the parser;
- any key or text value in the answer, at any depth, is not valid Unicode, such as one half of an escaped surrogate pair;
- the answer is nested too deeply to check.

A defect of the request package or of the response file is not an answer. It still stops the run with an error.

### 3.5 Status rules

| Situation | `assessment_status` | `retry_status` |
| --- | --- | --- |
| No attempt yet | `not_run` | `initial_pending` |
| Attempt returned a contract-conforming object | `complete` | `none` |
| Channel error or empty output | `failed` | `retry_pending` |
| Output violates the contract | `invalid` | `retry_pending` |
| Channel reports a cut input | `truncated` | `retry_pending` |
| Still incomplete after the one retry | `unavailable` | `retry_exhausted` |

- A label is recorded only when the status is `complete`.
- `not_run` and `unavailable` are never judgments and never negative evidence.
- A request longer than the size limit is withheld from execution. It stays `not_run` with `not_run_reason = input_exceeds_limit`.
- More than one retry, a retry after a complete attempt, and any attempt on a withheld request are rejected.

### 3.6 Assessment record

One record per request. It keeps the request identity, the protocol, prompt, codebook and model versions, request and response hashes, the status fields above and the validated response fields.

The assessor's label is stored as `assessor_label`. `semantic_label` and `weak_legitimate_label` stay null, `human_verified` stays false and `label_status` stays `unlabeled`.

Under codebook §14, no field of this record may be a model feature.

## 4. Protocol trial

**Purpose:** show that the prompt, request package and response contract work end to end with the pinned model. It supports no reliability or prevalence estimate.

| Element | Design |
| --- | --- |
| Partition | Training only (codebook §10.1). Any other value is rejected by the configuration loader |
| Sample | 12 targets, one per protected group, seed 20261229 |
| Excluded | Materially exposed components (EXP-0002, EXP-0003) |
| Selection inputs | Identity and group columns only. Evidence columns are not loaded |
| Protocol fixtures | 6 project-written cases based on catalog cases A1, B1, C2, D2, F2 and H5 |
| Request order | By request identifier, which does not reveal origin |

Protocol fixtures are illustrative paraphrases in the style of the case catalog. They are not HISTOR records, not attack payloads and not labels. Agreement with their catalog treatment exercises all three labels; it is not reliability evidence.

**Exposure.** Every trial target is entered in `configs/labeling/histor_llm_assessment_exposure_register.csv` with purpose `prompt_refinement`. The whole protected component stays in training, where the frozen partition already places it. The frozen Activity 03.03 register is not edited.

**Standing of the new register (owner decisions D-0305-6 (a) and (b), 2026-12-30).** Codebook §10.1 requires exposure entries in the Activity 03.03 register (`configs/data/histor_partitioning_exposure_register.csv`) "or its approved versioned successor". The new file is a separate file with a different column set. Until 2026-12-30 it was a proposal with no approved standing (review finding REV-012). The owner then decided:

- **Standing (D-0305-6 (a)).** `configs/labeling/histor_llm_assessment_exposure_register.csv` is version 1.0 of a named supplement to the Activity 03.03 exposure register. It is not a successor: the Activity 03.03 register stays frozen and unchanged (SHA-256 `fe18013a…c929`). The two files together are the project's exposure register. The owner approved this supplement as meeting acceptance criterion 17.
- **Entries (D-0305-6 (b)).** The owner approved all 36 entries, including the class `material` of rows EXP-0305-0015 to -0036. Every row carries `approval_status = APPROVED_BY_OWNER_20261230`, the form the Activity 03.03 register uses for its own approval.
- **Version 1.0** is the file with SHA-256 `e4401ec9bc5347b9be34e99f7755e951077d4ae12f48d17d311360e399177f05`. It differs from the file the owner decided on (`3eafc552…75d7`) only in the record of that approval: the `approval_status` of all 36 rows, and one sentence in `remaining_uncertainty` of rows EXP-0305-0015 to -0036, which said that the owner confirms the class and now says that the owner approved it. The file has no version column, so the version is pinned here. No test checks this hash.
- **What the decision does not say.** The owner identified the supplement by its file path and gave it no other name. The owner's message names criterion 17; it does not name codebook §10.1, the source of that criterion. This document records no more than the message says (implementation report, section 14). At acceptance on 2026-12-30 the owner added that the supplement also satisfies "approved versioned successor" in codebook §10.1, and that codebook v0.4 must name both register files.
- Because the two files together are the register, later selection tooling (Activities 03.06 and 03.08) must read both. The 12 trial targets are not in `material_exposure_ids` of the frozen assignments, and that column cannot change. Selection that reads only that column would not see them.
- A data-gated test compares every target row of the new register with the frozen assignments (partition and protected group). It fails when a row's materiality is not an Activity 03.03 §3 class (`material` or `non_material`). It also fails when a row classed `material` lies in a group that has a validation or test target, unless the row records the owner-decided treatment below.

**Held-out exposure and its treatment (owner decision D-0305-6 (c), 2026-12-29).** In a review on 2026-12-29, before this activity, text of 22 targets was displayed to the session that later wrote the assessment prompt: 12 training, 7 validation and 3 test targets. The [implementation report](../../reports/implementation/histor_llm_assessment_preparation.md), section 12, is the incident record.

- The 22 register rows are classed `material`. The implementer set this class in the third correction round; the owner approved it on 2026-12-30 (D-0305-6 (b)). For the 12 training rows the protected component stays in training, where the frozen partition already places it.
- The 10 held-out rows carry `required_treatment = exclude_component_from_reference_samples`. Their nine protected components hold 89 validation and 114 test targets. The owner decided that all nine are excluded from reference sampling. The frozen partition is not changed.
- This is the alternative that Activity 03.03 §3 leaves to the owner for material exposure: exclusion from independent evaluation in place of pinning to training, which a frozen partition no longer allows.
- **Sampling frame.** Reference selection (codebook §8.3) draws from 1,474 of 1,563 validation targets and 1,449 of 1,563 test targets. 203 of 3,126 held-out targets (6.5%) are outside the frame: 5.7% of validation and 7.3% of test. Reports of reference samples must state this.
- **Codebook §10.1.** Its required future check, "zero overlap between groups with material methodology-development exposure and validation/test groups", does not hold for these nine groups as written. Under the decision they yield no reference label. Whether that check counts excluded components is for the owner to state when codebook v0.4 is written.
- **Binding on later tooling.** No reference-selection tooling exists yet. When it is written (Activity 03.08), it must refuse every target of a protected group that a register row marks with this treatment, and a test must show that it does.
- **Required first step of Activity 03.08 (owner decision of 2026-12-30).** The review closed finding REV-001 with three conditions ([review](../../reports/reviews/histor_llm_assessment_preparation.md), section 11.2). The owner decided that the first, the priority-route count, is not made now. It is recorded as a required first step of Activity 03.08, before any reference sample is selected, together with the other two.
  1. *Priority-route count.* Codebook §6.2 gives priority records mandatory individual review, and §8.3 selects them with certainty. Whether any of the 203 excluded targets has a priority route has not been checked: that needs routing evidence of held-out records, which this activity does not read. Activity 03.08 makes this count first and reports it to the owner before any reference sample is selected.
  2. *Enforcement.* The item "Binding on later tooling" above: reference selection refuses the nine excluded protected groups, and a test shows that it does. Selection in Activities 03.06 and 03.08 reads both files of the exposure register.
  3. *Codebook §10.1.* The item "Codebook §10.1" above: codebook v0.4 states how excluded components count in the zero-overlap check. The thesis discloses the aggregate exposure (EXP-0305-0002) and the one possible influence on a prompt rule that the incident record reports (implementation report, section 12.6).

## 5. Execution channels

The request package is channel-neutral. `assessor_messages.jsonl` holds only `request_id` and `message`, and is the only file an assessor may receive.

Each response record carries `request_id`, `execution_status` (`returned`, `failed`, `truncated`), `response_text`, `model_version` and `execution_channel`.

| Channel | Use |
| --- | --- |
| `claude_app_fresh_agent_single_context_batch` | Trial r1. A separate Claude instance with no project context read the 18 messages in one context |
| One request per fresh context (API or equivalent) | Required for the pilot and any scale run (D-0305-2) |

## 6. Outputs and provenance

Outputs are written under `data/interim/histor/llm_assessment/` (git-ignored). An existing output directory is never overwritten.

| Stage | Files |
| --- | --- |
| `prepare-trial` | `requests.jsonl`, `assessor_messages.jsonl`, `trial_selection.csv`, `exposure_entries.csv`, `request_statistics.csv`, `validation.json`, `manifest.json` |
| `ingest` | `assessments.parquet`, `assessment_statistics.csv`, `fixture_agreement.csv`, `validation.json`, `manifest.json` |

Each manifest records input and output hashes, the protocol pins, and, under `execution`, the command, git revision, working-tree status, code hashes and dependency versions. `execution` differs between runs. The files in `output_sha256` are deterministic.

## 7. Commands

```
uv run python pipelines/histor_llm_assessment.py prepare-trial \
  --config configs/labeling/histor_llm_assessment.yaml \
  --evidence-dir data/interim/histor/labeling_evidence/r2-20261209 \
  --raw-dir data/raw/histor/2026-11-16 \
  --index data/interim/histor/indexed/definitions-step08-offset.sqlite \
  --profile-training-requests \
  --output-dir data/interim/histor/llm_assessment/<run>

uv run python pipelines/histor_llm_assessment.py ingest \
  --config configs/labeling/histor_llm_assessment.yaml \
  --request-dir data/interim/histor/llm_assessment/<request run> \
  --responses <responses.jsonl> [--retry-responses <retry.jsonl>] \
  --output-dir data/interim/histor/llm_assessment/<run>
```

`--profile-training-requests` measures request sizes for every training target. It keeps character counts only.

## 8. Decisions for the owner

| ID | Decision | Recommendation |
| --- | --- | --- |
| D-0305-1 | Accept the ADR 008 single-assessor wording (items 3 to 5) | Accept |
| D-0305-2 | Execution channel for the pilot and beyond | One request per fresh context through the API, with the model pinned. Without API access, limit LLM assessment to sampled records |
| D-0305-3 | Second-pass context for assessor context requests | Decide after the pilot measures how often context is requested |
| D-0305-4 | Request size limit and requests above it | Keep 60,000 for the pilot. Decide between a higher limit, a compact rendering or human-only review after the pilot |
| D-0305-5 | Model for later runs | Keep the pinned model unless the pilot shows it is unreliable. A change needs a new protocol version and trial |
| D-0305-6 | (a) Standing of the new exposure register: versioned successor of the Activity 03.03 register, or a named supplement to it (section 4). (b) The 36 proposed entries, including the materiality class `material` of the 22 targets displayed on 2026-12-29 (12 training, 7 validation, 3 test). (c) The treatment of the 10 held-out ones: exclude the 10 targets from reference samples, or exclude their nine protected components (89 validation and 114 test targets) | (a): **decided by the owner on 2026-12-30: the file is version 1.0 of a named supplement to the Activity 03.03 exposure register; the Activity 03.03 register stays frozen and unchanged; the two files together are the project's exposure register; the supplement is approved as meeting criterion 17** (section 4). (b): **decided by the owner on 2026-12-30: all 36 entries are approved, including the class `material` of rows EXP-0305-0015 to -0036.** (c): **decided by the owner on 2026-12-29: exclude the nine protected components (89 validation and 114 test targets) from reference sampling** (section 4). The class `material` was derived from decision (c) by the implementer and was approved by the owner with (b) |

**Decisions recorded.** The owner's message of 2026-12-29 is quoted in the [implementation report](../../reports/implementation/histor_llm_assessment_preparation.md), section 13. It decides D-0305-6 (c) and approves acceptance criteria 1 to 18 (review finding REV-002; implementation report, section 10). The owner's message of 2026-12-30 is quoted in the same report, section 14. It decides D-0305-6 (a) and (b) (review finding REV-012) and makes the priority-route count a required first step of Activity 03.08 (section 4). At acceptance on 2026-12-30 the owner accepted D-0305-1, decided D-0305-4 for the pilot and D-0305-5, and deferred D-0305-2 and D-0305-3 to Activity 03.06. The [acceptance record](phase03_activity_0305_acceptance_record.md), section 3, holds the decisions.

## 9. Limitations

- **One assessor.** No second model can disagree (ADR 008).
- **Trial channel.** The trial ran as one batch in a single context, so answers were not fully independent of each other. The model is identified by its own report, not by an API response.
- **No reliability evidence.** Twelve convenience-sampled training targets and six fixtures show that the contract works. They say nothing about accuracy.
- **Prompt injection.** The prompt instructs the assessor to ignore embedded instructions, and the contract rejects malformed answers. Neither can prove that an answer was not influenced.
- **Pair-only input.** Cases that need earlier versions or sibling tools return U in v0.1.
- **Cost.** Full before and after definitions make requests large. Section 6 of the implementation report gives the measured sizes.
