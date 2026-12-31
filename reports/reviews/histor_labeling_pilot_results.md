# Independent Review: Activity 03.06, Results of the Labeling Pilot without a Human Check

**Task ID:** `histor_labeling_pilot`. **Location:** Phase 03 / Activity 03.06, new step 12. **Date:** 2026-12-31.

> **Do not read this review if you may later label the pilot sample blind.** Only the current verdict below is safe to read. Everything after it contains label counts.

## Verdicts by part of the report

| Part of the results report | Verdict | Where |
|---|---|---|
| Section 13, "Closing results" (closing step 10, 2026-12-31) | **APPROVED** | Part C, at the end |
| Sections 1 to 12 (new step 12) | **APPROVED** in the round 1 re-review | Next section and Parts A and B |

The text from here to the end of Part B is the earlier review and is unchanged, except that the next heading now names its sections.

## Earlier verdict, sections 1 to 12 only (round 1 re-review): APPROVED

- REV-201 to REV-206 are closed. No blocking finding is open.
- Three new findings, REV-207 to REV-209, are P3 and do not block. They are wording changes.
- The verdict covers the results report, the documents and the codebook draft **as a draft**. It does not freeze v1.0. My own view is that a freeze is **not justified now** (section R4).
- Owner acceptance is still required.

**Reviewed:** the uncommitted changes against `0d56703`, with the hashes in section R6. I wrote neither the results nor the first review. I ran no labeler and edited no reviewed file.

> **Stop here if you may label this sample blind later.** Label counts follow.

---

# Part A. Round 1 re-review

## R1. First-review findings

| ID | State | Evidence |
|---|---|---|
| REV-201 | **Closed** | The warning is neutral, stands at the top and again before section 2, and gives its reason only after the counts. Nothing before section 2 shows the mix. The tracker, the ADR and the draft do not show it either. One hint remains in the run log (REV-207) |
| REV-202 | **Closed** | My own size calculation gives 501 of 7,292 (6.87%) over the limit and 6,791 within it under protocol v0.3. Under prompt v0.1 it gives 494. All 100 pilot sizes equal the sealed package |
| REV-203 | **Closed** | Open point 2 is marked as done, and the ADR has the restriction. The review status is updated |
| REV-204 | **Closed** | Mean length 17,123 characters; 152.4 million input tokens, 8.25 million output tokens and 5.2 hours. The assumptions are named. Output length hardly follows message length in the pilot (correlation 0.16) |
| REV-205 | **Closed** | Protocol freeze is row 15, not met. Stratum (vii) and the deviation from §3.7 and AC-32 are explained in section 2. The argument about held-out labels is gone. The report cites specification §3.3 for stratum (vii), which is right; the first review said §3.4 |
| REV-206 | **Closed** | The ADR separates the approval of the design from the later message, names the finished review of the original text, and says that the pilot gives no measured human basis for item 6. The ADR hash in the run log matches |

## R2. New findings

### REV-207 (P3, confirmed, not blocking): the run log hints that the results are unusual

- **Place:** run log, row "New step 12: results review".
- **Observed:** the reviewer "found no technical cause behind them", meaning the results. A cause is only looked for when a result is striking.
- **Expected:** the run log gives no hint about the results. A later blind checker may read it.
- **Impact:** small. It names no label and no count, so it does not reveal the mix.
- **Smallest fix:** "The reviewer recomputed all results with separate code; model, isolation and full delivery hold for 94 of 94 sessions." Best done before the commit.
- **Regression check:** read the run log rows for steps 9 to 14 for remarks about the results.

### REV-208 (P3, confirmed, not blocking): the ADR says slightly more than the pilot shows

- **Place:** ADR 009, amendment, row "Codebook".
- **Observed:** "The pilot shows only that Claude can apply the codebook and give valid answers." "Can apply" and "valid" can be read as a statement about quality.
- **Evidence:** the pilot shows complete answers in the required format. The rules for M and U never decided a pilot record, and no person judged an answer.
- **Smallest fix:** "The pilot shows only that Claude returns complete answers in the required format." The ADR hash in the run log then changes.
- **Regression check:** compare the hash with the run log again.

### REV-209 (P3, confirmed, not blocking): the list of explanations is not complete

- **Place:** results report, section 2, "What this does not mean".
- **Observed:** three explanations for an outcome with only L. The Claude Code context around each message is missing, although section 9 says that it held the research topic.
- **Smallest fix:** add it to explanation 2, or say that the list is not complete.
- **Regression check:** none needed beyond reading.

**At closure** (routine, not findings): the status lines in the results report, the ADR and the run log still say that a re-review is awaited.

## R3. Claims, wording and links to single records

- **Wording:** no error rate, accuracy or agreement is given or implied. The words "checked", "agreement" and "accuracy" appear only in negations, conditions or descriptions of the design. The fixture result is followed by "not an accuracy result".
- **Single records:** no record is named or described together with a label, stratum or scanner result. As every labeled record has the same label, the total alone reveals it. The report says so after the warning.
- **Small cells:** the report withholds the number of labeled records per stratum and the exact cross-tool count. This is right.
- **Draft:** §3, §4, §5 and §7 are byte-identical to v0.5 and v0.4. §1, §2, §9, §11, §12 and §13 also equal v0.5. Every other changed line belongs to V10-01 to V10-10. Title, status and §10 say draft, not frozen, not accepted.

## R4. Is freezing v1.0 justified? My own view

**No, not now.** I agree with the report, for these reasons:

1. **The deciding evidence is missing.** The pilot was to show whether a person and Claude read the rules in the same way. No person applied them.
2. **The difficult rules were not used.** With 94 L and no M, U or context request, the pilot says nothing about the borders between the labels. Fixtures written by the project cannot replace this.
3. **Conditions are open.** AC-28, AC-31 and AC-34 are not met. The protocol is not frozen, and the 109 exposure entries are pending.
4. **Waiting costs little.** No held-out record is labeled yet. A v1.1 after held-out labeling would mean assessing the affected labels again.

This is no evidence that the rules are wrong. No document sets a minimum agreement, so the owner may still decide to freeze. The record should then name the missing evidence, and the protocol must be frozen too. A small blind check on training records by a person who does not know these results, with borderline cases and minutes recorded, would supply most of what is missing.

## R5. Independent verification

I used my own scripts for the counts and sizes. The size script reads the index and raw file directly and has its own difference and length code. It takes the path formatting from the project, opened training records only and printed counts only.

| Check | Result |
|---|---|
| Labels | 94 L, 0 M, 0 U, 6 `unlabeled`, 0 `owner_checked`. Raw answers, ingest and label file agree for 94 of 94 |
| Unlabeled records | Exactly the 6 oversize ones, 60,112 to 191,132 characters |
| Attempts | 94 complete with 0 retries; 6 `not_run` for `input_exceeds_limit` |
| Strata | 15, 15, 10, 15, 10 and 35; only L among the labeled records of each |
| Section 3 and 6 counts | All reproduced: 0 uncertainty reasons, 0 context requests, 86 answers cite every changed field, 0 cite a field outside; 94 different rationales of 587 to 1,227 characters, median 841 |
| Sessions | 94 of 94 hashes match the journal; Read, Write, `SubagentHandback` once each; one folder each; `claude-fable-5-2` and `high` in every reply; at most 5 in parallel |
| Tokens and time | Input 2,286,719 (376 uncached, 1,478,987 written, 807,356 read), output 114,192; median 11.7 s, mean 12.3 s; 89 records in 245 s |
| Token line | 15,166 plus 0.425 per character |
| Training partition | 7,292 in the frozen split; 501 over the limit, 6,791 within |
| Sampling frame | 1,128 targets in 20 exposed groups excluded, with the largest component (686), all 8 introduced-block and all 28 hidden-character targets |
| Register | 100 of 100 pilot records entered; 109 rows, all `PROPOSED_PENDING_OWNER` |
| Run log hashes | 36 of 36 match, and so does the frozen split |
| Output manifests and `-repeat` folders | 17 of 17 files match; requests, fixtures, labels and selection are identical in the repeats |
| Scripts in section 11 of the report | Both run and print the reported numbers |
| Accepted files | Only the ADR, tracker and run log differ from `0d56703`; three files are new |
| Git | Nothing staged; nothing under `data/interim`, `data/raw` or `data/annotations` is tracked. `data/annotations/` holds only `.gitkeep` files |

| Tests (`checks.sh`, all parts) | Result |
|---|---|
| `pytest -q` | 911 passed, 24 skipped |
| With the data checks, R10 part | 4 passed, 1 skipped |
| With the data checks, rest | 927 passed, 3 skipped |
| Browser; channel | 26 passed; 41 passed |
| Coverage run | 911 passed, 24 skipped |
| `ruff check .` | Passed |
| `ruff format --check .` | Exit 1: 1 file would be reformatted, the known old hit |

**Residual risks.** Claude wrote, labeled and reviewed, so there is no independent control. The session records come from Claude Code; I cannot confirm the serving model by another route. Cost in money and speed over hours are unknown. No code, configuration or test changed in this step, and I found no leakage.

## R6. Reviewed files (SHA-256)

| File | SHA-256 |
|---|---|
| `reports/implementation/histor_labeling_pilot_results.md` | `0f64e8bd260d54616a5609e696a161ef5447884dab1851bf0dd454156d285b53` |
| `docs/research/histor_labeling_methodology_and_codebook_v1_0_draft.md` | `4b36df01f91950c92fd46ecfaced30918d286da6379307e10c2b84f991d97b2b` |
| `docs/decisions/009_claude_labels_with_owner_check.md` | `0e0b46dab435ab75274f328ac461d9607634298e8b85f22f3240bea2fab0747f` |
| `reports/implementation/histor_labeling_pilot_run_log.md` | `59f9ca4d46ea8ebc5c517a97eabff70c0c667d0f9b191b34ee5bd8f026262245` |
| `docs/research/research_progress.md` | `d559836cb64e736078581c3b68c6eee7cb5c946d5effece29a5488346125b980` |

## R7. Re-review log

| Round | Date | Verdict |
|---|---|---|
| First review | 2026-12-31 | CHANGES REQUIRED: REV-201 and REV-202 block; REV-203 to REV-206 do not |
| Round 1 re-review | 2026-12-31 | **APPROVED**: REV-201 to REV-206 closed; REV-207 to REV-209 (P3) open, not blocking |

---

# Part B. First review (record, superseded by Part A)

The text below is unchanged. Only its title, warning and log moved to the top of this file. The original file had SHA-256 `6551b793b39d0ec2175204b8b1a703bd11d3c38834e8154d79a7d024cbe7e9d6`.

## 1. Verdict: CHANGES REQUIRED

The verdict covers the results and documents, not the freeze. Two P2 findings block. Both need only text changes: REV-201 (the blind-check warning gives away what it protects) and REV-202 (the number of oversize updates belongs to an older prompt). Owner acceptance is still required.

**Reviewed:** the uncommitted changes against `0d56703`, with the hashes in section 9. I wrote none of these texts or their scripts. I ran no labeler and edited no reviewed file.

## 2. Summary

- **The numbers from the sealed files are right.** My own code reproduces every count, token, time and length in sections 2 to 6 of the report, except the partition figures in REV-202.
- **All 94 raw answers are L. I found no technical cause** in the message, delivery, parsing or ingest (section 4). This says nothing about whether a label is right.
- **Model, isolation and full delivery hold for all 94 sessions.**
- **Freezing v1.0 is not justified on this evidence.** I reach this independently, and it agrees with the report (section 5).
- **The draft keeps the rules word for word.** It is clearly marked as not frozen and not accepted.
- No text gives an error rate, accuracy or agreement, or calls these labels checked, validated or reference labels.

## 3. Findings

| ID | Severity | Finding | Blocks | Who can close it |
|---|---|---|---|---|
| REV-201 | P2 | The warning before the counts reveals that all labels are the same | **Yes** | Author, then review |
| REV-202 | P2 | 494 oversize updates is the figure for prompt v0.1; for the prompt in use it is 501 | **Yes** | Author, then review |
| REV-203 | P3 | Open point 2 asks for a correction that is already made | No | Author |
| REV-204 | P3 | The token example uses the enriched sample's mean although the partition can be measured | No | Author |
| REV-205 | P3 | Four gaps in the freeze and method sections | No | Author |
| REV-206 | P3 | Two unclear points in the ADR 009 amendment | No | Orchestrator |

No finding needs the owner to close it.

### REV-201 (P2, confirmed): the warning reveals the label mix

- **Place:** results report, box "Read this before section 2", first sentence.
- **Observed:** "The label counts in this report make the label of every labeled pilot record known, although no record is named." Counts can do that only if every label is the same.
- **Expected:** a person who stops at the warning has learned nothing about the mix.
- **Impact:** a later blind checker who obeys the warning is already influenced. This cannot be undone for that person. The place of the warning is right; only its wording fails.
- **Smallest fix:** "This report contains label counts. Do not read further if you may label this sample blind later." Give the reason only after the counts.
- **Regression check:** read everything before section 2, the ADR amendment, the run log and the draft for any statement about the mix. The last three have none that is this direct.

### REV-202 (P2, confirmed): wrong number of oversize updates

- **Place:** results report, section 4 "Example" and section 5, second point.
- **Observed:** "494 of 7,292 (6.8%)" over the limit and "the other 6,798".
- **Evidence:** I rebuilt the size of all 7,292 training requests with the project's own message builder. No text was shown.

| Protocol | Prompt template, characters | Over 60,000 |
|---|---:|---:|
| v0.1 (source of the 494) | 5,852 | 494 |
| v0.2 and v0.3 (used in the pilot) | 6,224 | **501** |

  With v0.3, the sizes of all 100 pilot requests equal the sealed package, so the method is right.
- **Expected:** 501 of 7,292 (6.9%) over the limit, and 6,791 within it.
- **Impact:** small in size, but the owner decides about 03.07 and the unlabeled gap from this number, and seven more updates would stay unlabeled than stated.
- **Smallest fix:** use 501, 6.9% and 6,791, and say that they were measured with protocol v0.3. The pilot specification (F5) quotes the 03.05 profile and stays as a record.
- **Regression check:** recompute the count with protocol v0.3 before 03.07 is sized.

### REV-203 (P3, confirmed): outdated open point

- **Place:** results report, section 10, point 2.
- **Observed:** it says that ADR 009 should be corrected. The ADR already limits a later blind check to "a person who has not seen the results report or any count of the labels".
- **Smallest fix:** mark the point as done or remove it. After this review, also update "not yet reviewed" in the status line and "has not been independently reviewed" in section 1.

### REV-204 (P3, confirmed): token estimate

- **Place:** results report, section 4 "Example".
- **Observed:** 165 million input tokens, from the pilot mean of 21,553 characters. The text says that the partition's lengths "can differ".
- **Evidence:** the 6,791 updates within the limit average 17,123 characters. With the report's own line (about 15,200 tokens plus 0.43 per character), this gives about **152 million**. Output tokens (8.3 million) and time (about 5 hours) hardly change if they scale by record.
- **Smallest fix:** replace the estimate, or give both and name the assumption. Also say that the time assumes the measured speed with 5 in parallel; it does not follow from the mean seconds per record.

### REV-205 (P3, confirmed): gaps in the report

1. **Protocol freeze missing from the table.** Codebook §10.1 ends method development only when the codebook *and* the assessment protocol are frozen. The report has this only as open point 7. Add it to section 8 as **not met**.
2. **Stratum (vii) not mentioned.** Codebook §10 and specification §3.4 define it as the subgroup of random no-finding records that meet every weak-L condition, and call its size a result. Say that it was not formed or reported, and why.
3. **Intervals.** Specification §3.7 lists Claude's uncertain rate and context requests with 95% exact intervals, and AC-32 asks for results per stratum. The report gives counts only and says that the amended design asks for no share. Counts are the better choice here, because the sample is enriched and the owner wants no rate. State it as a deviation from §3.7 and AC-32.
4. **One argument is too strong.** "After it, held-out labels must not tune the codebook" is not a cost of freezing: §10.1 forbids it before the freeze too. The cost of a v1.1 (labels assessed again) is a valid argument and is enough.

### REV-206 (P3, confirmed): ADR 009 amendment

1. **Status line.** It now reads as if the amendment was also approved "by sending the document". The amendment came from a later message. It also says that the wording is still pending review, although the round 2 review approved the original text.
2. **Item 6 of the decision** sets the sizes for 03.07 and 03.08 "from the pilot results". The amendment says that this design is unchanged, but the pilot gives no human review time or agreement. Add one sentence that this basis is missing.

- **Smallest fix:** one sentence each. The ADR hash in the run log then changes as well.

## 4. Why every answer is L: search for a technical cause

Counts only. This describes the procedure and does not judge any label.

| Question | Result |
|---|---|
| Raw answers, ingest and label file | L in 94, 94 and 94; 6 rows without a label, all over the size limit |
| Prompt complete, with the rules for L, M and U and steps T5 to T7 | 94 of 94, identical to the pinned prompt |
| Both definitions present and different | 94 of 94 |
| Differences between the definitions covered by `changed_fields` | 94 of 94 at top level |
| Message equals the r4 package | 100 of 100 |
| Message text that the Read call returned equals the whole message | 94 of 94, character by character |
| Content written by the session equals the stored raw answer | 94 of 94 |
| Answer names its own request | 94 of 94 |
| Cited fields are among the record's changed fields | 94 of 94; all changed fields cited in 86 |
| Different rationales | 94 of 94; the closest pair shares 39% of its longer words |
| Rationale fits its own record best, by rare words | 87 of 94 |
| Rationale quotes a fragment found in its own input | 91 of 94 |
| Same channel on the fixtures | Returned L, M and U, two each |

**Conclusion.** The answers are specific to their records, and no step after the model turns an answer into L. This does not exclude an influence of the prompt wording or of the surrounding Claude Code context. The report names the first in section 2 and the second only as a limit in section 9.

## 5. Is freezing v1.0 justified?

**No.** My own reading of codebook v0.5 §10 and the pilot specification:

| Condition | State |
|---|---|
| Pilot after the split freeze, training groups only | Met: 100 of 100 |
| No held-out record used in the pilot; no held-out label exists | Met: `data/annotations/` holds only `.gitkeep` files |
| Every inspected record in the approved register (AC-37) | Partly met: 100 of 100 entered, but all 109 rows are pending the owner |
| Final Claude status for every record (AC-29) | Met |
| Locked human judgments (AC-28); check sample and agreement (§10, AC-31) | Not met |
| Disagreements kept or settled (AC-30) | Not measurable |
| Results with denominator and interval per stratum (AC-32) | Not measurable for agreement; counts only for Claude |
| Frame limits and missing assessments stated (AC-33) | Met |
| Sizes and thresholds from measured inputs (AC-34) | Not met |
| Evidence on context and long requests (AC-35) | Partly met |
| v1.0 draft with a source for every change (AC-36) | Partly met: sources exist, but none is pilot evidence about the rules |
| Assessment protocol frozen as well (§10.1) | Not met; missing from the report's table (REV-205) |
| Owner approval | Open |

The pilot was meant to show whether the rules are applied in the same way before held-out data is labeled. Nobody but Claude applied them, and only one outcome occurred. The report's recommendation is neither too soft nor too harsh, apart from the one argument in REV-205. Its smallest next step, a small blind check with minutes recorded, follows from the gaps.

## 6. Acceptance of the reviewed points

| Point | Result |
|---|---|
| Numbers recomputed | Met, except REV-202 |
| Model, isolation and full delivery | Met: 94 of 94 |
| Freeze conclusion | Met, with REV-205 |
| Wording | Met. "6 of 6 as in the case catalog" is followed by the statement that it is not an accuracy result |
| No single record linked with its label, stratum or scanner result | Met, apart from what the total necessarily reveals |
| Warning about later blind checks | **Not met** (REV-201). Its place is right |
| Planning numbers and assumptions | **Not met** (REV-202, REV-204) |
| Draft: rules unchanged | Met. §3, §4, §5 and §7 are byte-identical to v0.4 and v0.5 |
| Draft: every change listed with a source | Met. Every changed line maps to V10-01 to V10-10. Rows 9 and 16 (REV-004) are right |
| Draft: not frozen, not accepted | Met: title, status line and §10 |
| Accepted files and pins | Met: 36 of 36 hashes in the run log, and the frozen split |
| Data protection | Met: nothing under `data/` staged; the pilot folder is ignored by Git |

## 7. Independent verification

| Check | Result |
|---|---|
| `pytest -q` | 911 passed, 24 skipped |
| With `HISTOR_GOLDEN=1 HISTOR_PILOT=1` | R10 part: 4 passed, 1 skipped. Rest: 927 passed, 3 skipped |
| Browser tests; channel tests | 26 passed; 41 passed |
| Coverage run | 911 passed, 24 skipped |
| `ruff check .` | Passed |
| `ruff format --check .` | Exit 1: 1 file, the known old hit |
| Sessions | 94 of 94: `claude-fable-5-2` and effort `high` in every request and reply; exactly Read, Write, `SubagentHandback`; both paths in the session's own folder; no other folder or request ID in the record; hash equals the journal; at most 5 at the same time |
| Tools offered | Read, Write, `SubagentHandback` and `advisor` in all 94 |
| Seconds per record | Median 11.7, mean 12.3, range 7.2 to 23.7. Second run: 89 records in 245 seconds |
| Tokens | Input 2,286,719 (376 uncached, 1,478,987 cache write, 807,356 cache read); output 114,192 |
| Message length | 7,093 to 58,286, median 15,887. Oversize: 6, from 60,112 to 191,132 |
| Strata | 15, 15, 10, 15, 10 and 35. Only L among the labeled records of each |
| Output manifests and `-repeat` folders | All listed files match; the repeats of sample, requests, fixtures, labels and selection are identical |
| Script in section 11 of the report | Runs and prints the reported numbers |

I used my own scripts, except for the project's message builder in REV-202 and the report's script in the last row. I did not read the author's working scripts.

## 8. Code quality, integrity, residual risks

- No code, configuration or test changed in this step.
- **Leakage:** the size measurement for REV-202 built messages for training records only and printed counts. I opened no validation or test definition.
- **No independent control** remains the main limit: Claude wrote, reviewed and labeled, and this review is by Claude too.
- **Blind check:** the owner and everyone who reads sections 2 and later of the report, or this review, can no longer check this sample blind.
- **Not verified:** the cost in money, and speed over hours. The session records are written by Claude Code; I cannot confirm the serving model by another route.
- **Outside this review:** the 03.06 row in `research_progress.md` still says that the owner checks about 30 records. The orchestrator should update it at closure.

## 9. Reviewed files (SHA-256)

| File | SHA-256 |
|---|---|
| `reports/implementation/histor_labeling_pilot_results.md` | `aea790cab84413114db93e24fc246a959e6cb4882e27e8b2522b3d797ed7c976` |
| `docs/research/histor_labeling_methodology_and_codebook_v1_0_draft.md` | `4b36df01f91950c92fd46ecfaced30918d286da6379307e10c2b84f991d97b2b` |
| `docs/decisions/009_claude_labels_with_owner_check.md` | `2a38c028b267da60188185f2d00d27e7f3f1e8e99d987c0c942284fb0bee94f8` |
| `reports/implementation/histor_labeling_pilot_run_log.md` | `9ce850426c85a7164db66802a38f4dfda6e40776b64f7c8ce3c00821da8268a7` |

---

# Part C. Closing results (step 10), 2026-12-31

## C1. Verdict: APPROVED

This verdict covers section 13 of the results report, the "Later section" line at its top, and the official closing outputs `closing-labels-r1-20261231`, `closing-summary-r1-20261231` and `closing-page-r1-20261231` with their `-repeat` folders. No blocking finding is open. Two new P3 findings do not block.

**Reviewed:** the uncommitted changes against `c28d4cc`. I did not produce the results. I ran no labeler, changed no stored answer and edited no file except this review. This review is by Claude too, so it is not an independent control of the labels. It shows that the files report Claude's answers correctly, not that the answers are right.

## C2. Findings

### REV-501 (P3, confirmed, not blocking): the header does not cover all superseded statements

- **Place:** results report, "Later section" line; sections 8 and 10.
- **Observed:** the line says that ADR 010 applies where sections 1 to 12 "plan a blind check". Section 8 also recommends not to freeze v1.0 and says that the 109 exposure rows are still proposed. Section 10 still lists the freeze and the exposure entries as open.
- **Expected:** a reader sees that these points were decided later, and that the earlier recommendation was not followed.
- **Impact:** small. ADR 010 and the run log give the current state.
- **Smallest fix:** add to the line: "The recommendation in section 8 and the open points in section 10 show the state before ADR 010; the owner has decided them since."
- **Regression check:** read the line against sections 8 and 10.

### REV-502 (P3, confirmed, not blocking): two facts about the attack test are missing in section 13.5

- **Place:** section 13.5.
- **Observed:** it does not say that the 22 benign pairs are a draw from the dataset's benign pairs with the flag ALLOW, or that its 12 benign pairs with the flag FLAG were not used. It also omits that a U given only because the input schema is missing counts for the rule.
- **Evidence:** the dataset has 132 benign ALLOW and 12 benign FLAG pairs. ADR 009, second amendment, states all three points.
- **Impact:** small. "22 of 22" can be read as covering all benign pairs. The section claims no rate.
- **Smallest fix:** one sentence with these points and a link to ADR 009.
- **Regression check:** compare section 13.5 with the second amendment of ADR 009.

REV-408 (P3, font size of the sentence has no test) stays open from the [code review](histor_labeling_pilot_closing.md). In the official page the sentence has 15 px at both widths that I tested.

## C3. Recomputed counts

My own script imports nothing from the project and starts from the raw answers.

| | Pilot | Cancelled blind check | Both |
|---|---:|---:|---:|
| Records; real updates; project-written cases | 100; 100; 0 | 12; 6; 6 | 112; 106; 6 |
| Real updates labeled L / M / U / no label | 94 / 0 / 0 / 6 | 6 / 0 / 0 / 0 | 100 / 0 / 0 / 6 |
| `presumed_legitimate` (route none / standard) | 78 (34 / 44) | 6 (6 / 0) | 84 (40 / 44) |
| `held_back` (route only / answer only / both) | 16 (15 / 1 / 0) | 0 | 16 (15 / 1 / 0) |
| `unlabeled`; `known_case` | 6; 0 | 0; 6 | 6; 6 |

- **Project-written cases:** expected L 1, M 3, U 2; labeled the same. Both U cases have `authorization_material_unknown` where `insufficient_evidence` was expected. The six older fixtures: 2 L, 2 M, 2 U, as in the catalog.
- **Attack test:** real attacks 3 M; constructed attacks 12 M and 3 U; benign pairs 22 L. 18 of 18 attacks are M or U, and the rule is met.

All numbers in section 13, in `summary.json` and on the page equal these.

## C4. Independent verification

| Check | Result |
|---|---|
| Raw answer = text that the session wrote; session hash = journal | 94, 12, 40 and 6 of the pilot, blind-check, attack and fixture runs; no difference. All replies from `claude-fable-5-2`; only Read, Write and `SubagentHandback` were called |
| Label file against raw answers, requests and selection | 112 rows, no difference in any label, reason, cited field, concern, status, version or identifier |
| Usage | Derived again for all 112 records, no difference. The priority route also equals a block finding in the scanner counts for all 106 real updates |
| Training and exposure, by identifiers | 106 of 106 are `train` in the frozen split; each has exactly one approved entry, 100 in the pilot register and 6 in the closing register |
| Attack pairs | Categories, dimensions and both descriptions equal the dataset file for 40 of 40 |
| Builds | The two official builds are identical, manifests included. My own build in scratch is identical too |
| Hashes | 7 of 7 in section 13.1. Run log: 55 of 56 match; the other is `labeling_pilot_check.py`, whose listed hash is that of commit `93abce0`, as the log's later entries explain by the change in `b727956` |
| Same data files as the reviewed trial builds | Yes. The hashes are listed in the [implementation report](../implementation/histor_labeling_pilot_closing.md), and the last code reviewer's trial label file, attack table and page have them |
| Finished outputs | All 138 files named in the output manifests of the pilot folders match |
| Git | Nothing staged, nothing new under `data/`, the same 4 tracked files as at `b727956` |
| Page data | Summary equal to `summary.json`. 112 entries equal the label file. Before and after definitions of all 112 occur in the message sent to Claude |
| Page in Chromium, offline, other requests blocked | All 112 entries opened and compared with the raw answers, no difference. 15 filter values, two filters together, no match and reset give the right counts. No request except the file itself, no error, no link, image or form; the controls are three filters, a search field and Reset |
| Page by eye | Summary at 1280 and 390 pixels is readable. "Labeled by Claude. Not checked by a person." stays visible when scrolling. On the narrow page the table of project-written cases scrolls sideways |
| `uv run pytest -q` | 1,151 passed, 38 skipped |
| Closing real-data tests with Playwright, `HISTOR_PILOT=1`, `HISTOR_GOLDEN=1` | 9 passed |
| Full suite with the same variables, without Playwright | 1,186 passed, 3 skipped |
| `ruff check .`; `ruff format --check .` | Passed; 1 file, the known old hit |

## C5. Claims and criteria

- Section 13 gives counts only. It claims no accuracy, error rate or agreement and calls no label checked or verified. All seven limits of the owner's document are stated.
- It says that "presumed legitimate" is not "the scanner found nothing", and that 44 of the 84 records have a `standard` route.

| Criteria | State for the official results |
|---|---|
| E-05 to E-12, E-14, E-15, E-18 | Met, by the checks in C4 |
| E-13, E-16 | Tests pass in my runs; the code itself was reviewed in the code review |
| E-01 to E-04, E-17 | Outside this step; see the code review |

## C6. Residual risks and what I did not run

- **Nothing shows whether Claude's labels of real updates are right.** All 100 are L, and the explanations in section 2 stay open.
- I opened no text of a validation or test record. For the split and evidence files I read identifiers, routes and scanner counts only.
- Not run: the full browser and channel test files, coverage, the R10 test that needs the old audit folder, and browsers other than Chromium.

## C7. Reviewed files (SHA-256)

| File | SHA-256 |
|---|---|
| `reports/implementation/histor_labeling_pilot_results.md` | `83044e64de41f7e569a3565244d869df886bb43a606cc9536bf3f8ea752e0021` |
| `reports/implementation/histor_labeling_pilot_run_log.md` | `988b01995026b4a5c58e2fe58ee6de7ceca80451962042dcbb8fe27e2492b4c4` |
| This review before Part C | `e6cb4fb35e100ef037ba768884c92b614a2dc5ca5a8f1f9cf554eef0f26ff41d` |

The output hashes are those of section 13.1. Any later change to these files needs a new look. Owner acceptance stays with the owner.
