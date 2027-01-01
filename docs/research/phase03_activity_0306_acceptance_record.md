# Phase 03 — Researcher Acceptance Record, Activity 03.06

**Research location:** Phase 03 — HISTOR Data Labeling, Activity 03.06 — Labeling Pilot and Validation (Claude only, [ADR 010](../decisions/010_claude_only_labeling.md)).
**Researcher decision date:** 2026-12-31, in advance.
**Basis:** the [review of the closing stages](../../reports/reviews/histor_labeling_pilot_closing.md); the [review of the results](../../reports/reviews/histor_labeling_pilot_results.md), Part C; the [implementation report](../../reports/implementation/histor_labeling_pilot_closing.md); the [results report](../../reports/implementation/histor_labeling_pilot_results.md), section 13; and the [run log](../../reports/implementation/histor_labeling_pilot_run_log.md).

## 1. Formal acceptance

**The owner accepted this activity in advance, by sending the document "Agent pipeline for Activity 03.06" of 2026-12-31. The owner had not yet seen the results.** Two conditions applied: the verdict on the results is APPROVED, and none of the document's serious reasons to stop applies. Both are met. No approval was asked for in between.

**No person labeled or checked a record.** Claude wrote the tools, labeled, and reviewed the work.

| Item | Value |
|---|---|
| Reviewed revisions | Closing stages: commit `c28d4cc`. Results: commit `5b89e23` |
| Verdict on the closing stages | APPROVED (re-review of fix round 2), after CHANGES REQUIRED in the first review and in the re-review of round 1 |
| Verdict on the results | APPROVED (step 10) |
| Acceptance criteria | E-01 to E-18, approved by the owner in the same document; all met |
| Researcher decision | **Accepted** in advance, 2026-12-31 |

After the verdicts, the close-out changed documents, one status value in protocol v1.0 and one browser test: this record, the status lines of ADR 010 and codebook v1.0, the [tracker](research_progress.md), and the corrections for REV-408, REV-501 and REV-502. These edits, including the freeze, were made on 2026-12-31. They were checked and committed on 2027-01-01. The [check](../../reports/reviews/histor_labeling_pilot_closing.md) of these edits first ended with CHANGES REQUIRED, for text only (REV-601 to REV-604). The texts were corrected on 2027-01-01, and the re-check on the same day ended with APPROVED.

## 2. Accepted evidence

Outputs under `data/interim/histor/labeling_pilot/` (git-ignored; pinned by hash).

| Artifact | SHA-256 |
|---|---|
| `closing-labels-r1-20261231/labels.jsonl` | `ace7d396b8e168028e05149d4cc78beddcef5c74e1f6eabca57b72e97c69648a` |
| `closing-labels-r1-20261231/manifest.json` | `25b18aaa3f636c1b28373c68da4ad0bdedd7e564a15ba940a78ec6de7169f0fd` |
| `closing-summary-r1-20261231/summary.json` | `8ba716ec3d13e7cc9df0902948e376d50fbda7811e393bbe4091473576856096` |
| `closing-summary-r1-20261231/attack_pairs.jsonl` | `e302e349af35a4dc8b9b3b746c25b8dcff4d286aa968f0e7745258b34b2005c7` |
| `closing-summary-r1-20261231/manifest.json` | `c93dd4dc1fdcc1e16c52df55ea3eb5af05ef84c3947f6f2541c21c1d5c66a92a` |
| `closing-page-r1-20261231/results.html` | `ff6cb17a50505bcc8fe7f311c68c15eb4dd2fe47a5b1849348068acdfa93d253` |
| `closing-page-r1-20261231/manifest.json` | `ebaba03c906038fcd0d01e9375cafc101ba55f120bf1184c54280003a61bfd54` |

| Accepted source | SHA-256 |
|---|---|
| `docs/research/histor_labeling_methodology_and_codebook_v1_0.md` | `85e049beccafae6c697261e9a171bc149976f0f7b628325f205dd3888eafb9e1` |
| `configs/labeling/histor_llm_assessment_v1_0.yaml` | `c04d12c09cef009e92aaf9dc130370aa2183756f19c2dd15494f1eff282480a1` |
| `configs/labeling/histor_labeling_pilot_closing.yaml` | `5320ded698c2cc1870e99a772ff59e7905d3eaa2cb61574859699fc20ce701c0` |
| `configs/labeling/histor_labeling_pilot_exposure_register.csv` | `bf7f0dbc000c3668ae18eab5cde86771eea77958a3a43d5ed1b29448743a75e7` |
| `configs/labeling/histor_labeling_pilot_closing_exposure_register.csv` | `22ab825a4755544aad56288c84f4405f794e6e6de195f1539a6929a84f3c2764` |
| `src/mcp_history_security/data/histor/labeling_pilot_closing.py` | `82ebb5460d6d9d741c21978ae02569a51677264ae769806d657d7b3b4a732d5c` |
| `src/mcp_history_security/data/histor/labeling_pilot_results_page.html` | `43dff20c8a5fd4c4141dd7d9d2ab989918115b476d0bacd17ef5708900d5033f` |
| `src/mcp_history_security/data/histor/labeling_pilot_results_page.css` | `460c6f728a8d2dc2c4e46efb6d09f7420a9cd845f99162047f013e4e9d76aba2` |
| `src/mcp_history_security/data/histor/labeling_pilot_results_page.js` | `f7ee6dde59f2bc7bc855a9613b9169fa71f55b3aab3c6820125e05d6e1cd8c53` |
| `pipelines/histor_labeling_pilot_closing.py` | `1701c8e689399af2d37da929a0596c7b0f6a8379821669bba709d36aed6d3e66` |

Inputs, all unchanged: Activity 03.04 r2 evidence, the frozen Activity 03.03 v1.0 assignments, codebooks v0.3 to v0.5, protocols v0.1 to v0.3 and the finished runs of the pilot, with the hashes in the run log; those of codebook v0.4 and protocol v0.2 are in `configs/labeling/histor_labeling_pilot.yaml`.

Key figures, labeled by Claude and not checked by a person:

| | Count |
|---|---:|
| Records in the label file | 112 |
| Real updates, all in the training partition | 106 |
| Real updates labeled L / M / U | 100 / 0 / 0 |
| Real updates without a label, over the size limit | 6 |
| Presumed legitimate / held back | 84 / 16 |
| Project-written cases, not counted as real updates | 6 |
| Attack test: attacks labeled M or U | 18 of 18 |
| Attack test: benign pairs labeled L | 22 of 22 |

These are counts. They are not evidence of how often Claude's labels of real updates are right.

## 3. Owner decisions

| Subject | Decision |
|---|---|
| Human labeling | **None.** The blind check is cancelled. No answer of the owner is used |
| Unsealing | The labels of the 100 pilot records and of the 12 updates may be opened. Neither set can be used for a blind check any more |
| Codebook v1.0 and protocol v1.0 | **Frozen** on 2026-12-31 by the owner's advance decision. The rules were tested on known cases and not by a person |
| Records over the size limit | They stay unlabeled and are reported |
| Exposure entries | **Approved** for every training record shown in the results: 100 real updates in the pilot register and 6 in the closing register |
| Usage field | The rules in ADR 010 item 3 are approved |
| D-0305-2, execution channel | Decided earlier in this activity: Claude Code subagents (ADR 009) |
| D-0305-3, second-pass context | Claude judges from the pair only. A context request is recorded |
| D-0305-4, size limit | 60,000 characters stays the limit |

## 4. Open findings and required later work

No finding of the closing reviews is open. Three P3 findings of earlier reviews are still open and do not block: REV-001 of the [Part A review](../../reports/reviews/histor_labeling_pilot.md) (historical paths are in a CSV file that the naming test does not scan; the owner has to accept this or approve exceptions), and REV-111 and REV-112 of the [review of the labeling tools](../../reports/reviews/histor_labeling_pilot_claude.md) (a session file with an unreadable task line, and three small test gaps).

| When | Requirement |
|---|---|
| Before Activity 03.07 | Separate authorization by the owner, including the number of records |
| Activity 03.07 | Pin the frozen codebook v1.0 and protocol v1.0 by the hashes above. Decide whether presumed legitimate records with a `standard` route are used |
| Before any validation or test record is labeled | Dr. Sadaf's agreement, and the owner's approval of the sample sizes (ADR 010 item 4) |
| Activity 03.08, before any reference sample is selected | Count the priority routes among the 203 excluded targets and report the count to the owner. Selection must refuse the nine excluded groups, with a test, and read all four register files |

## 5. Accepted limitations and residual risks

- **No person labeled or checked a record.** Claude wrote the tools, labeled, and reviewed the work.
- **Presumed legitimate is not proven legitimate.** It means that Claude and the scanner found no reason to exclude the update. 44 of the 84 records have a `standard` route, for example because of an advisory finding.
- **Every labeled real update is an L.** The pilot cannot tell whether the updates are all ordinary or whether Claude missed something.
- **The attack test is small.** It has 18 attacks from few tools, uses descriptions only, and the model may have seen the pairs before.
- **False alarms** will be measured against updates that Claude screened, not against updates that a person confirmed.
- **No Claude baseline.** Claude must not be scored as a detector against labels that Claude produced.
- **Not covered by the pilot:** updates with hidden characters, updates with a newly added block finding, and records over the size limit.
- **One test timeout without a known cause.** An older browser test of the labeling page timed out once and passed in every later run.

## 6. Scope

This acceptance does not start Activity 03.07. If the owner later disagrees with a result, a dated correction is added; the closed records are not rewritten.
