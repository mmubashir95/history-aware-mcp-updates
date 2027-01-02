# Activity 03.07 — Automated Data Screening: Specification

**Status:** criteria and sampling rules approved by the owner on 2027-01-01, in the document "Agent pipeline for Activity 03.07". This text was written by the design subagent before the code. Sections 5 and 8 were corrected on 2027-01-01 (REV-701, see ADR 011), and the last limit in section 8 was added on 2027-01-02.

**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.07 — Automated Data Screening.

**Task ID:** `histor_data_screening`. **Base revision:** `441366b` on `main`.

**Basis:** [ADR 011](../decisions/011_training_screening_batch.md), [ADR 010](../decisions/010_claude_only_labeling.md), [codebook v1.0](histor_labeling_methodology_and_codebook_v1_0.md), [protocol v1.0](../../configs/labeling/histor_llm_assessment_v1_0.yaml), and the [acceptance record of Activity 03.06](phase03_activity_0306_acceptance_record.md). The [plan](../../reports/implementation/histor_data_screening_plan.md) says how it is built.

## 1. Purpose and scope

Claude labels 1,000 more training updates, so that later phases have more examples of presumed legitimate updates. No person labels or checks a record.

**In scope:** a size table of the remaining training updates, a sample of 1,000, the request package, the labeling run, the label file, a summary, read-only results pages, and one exposure entry per update.

**Out of scope:** any validation or test record; a second batch; a change of the codebook, the protocol, the prompt, the model or the size limit; a new label for a 03.06 record; constructed attacks; an accuracy, an error rate or a prevalence; Activity 03.08.

## 2. The training updates

Counts of 2027-01-01, measured with the message of protocol v1.0. The design subagent repeated the owner's measurement, and every number is the same.

| Training updates | Priority | Standard | None | Total |
|---|---:|---:|---:|---:|
| Not labeled in 03.06 | 37 | 2,101 | 5,048 | 7,186 |
| Of these, within the size limit (the frame) | 35 | 1,841 | 4,815 | 6,691 |
| Of these, over the size limit | 2 | 260 | 233 | 495 |

- **Taken first:** 44 updates. 35 have a priority route, and 9 have changed hidden characters. No update has both. The 9 are in one protected group and have a standard route.
- **Random draw:** 956 updates. The sampling rules leave room for about 2,000.
- These are numbers of this data version. The code computes them and never expects them.

## 3. Rules for the sample

1. **Frame.** Training updates of the frozen split that have no row in the 03.06 label file and whose message is at most 60,000 characters long. An earlier exposure does not exclude an update.
2. **Taken first.** Every update of the frame with `preliminary_route` = `priority`, and every one with `hidden_change` = `modified`.
3. **Random draw.** The rest is sorted by identity (server, tool name, change), shuffled with a fixed seed, and walked through once. An update is taken if its duplicate cluster is not used yet and its protected group has fewer than 2 drawn updates. Updates that were taken first do not count toward the 2.
4. **Used clusters.** Clusters with a record in the 03.06 label file and clusters of updates taken first are used from the start. This rule binds the random draw only. An update that must be taken first is taken even if its cluster is already used.
5. **Size.** Exactly 1,000 updates. If more must be taken first, or if too few are left for the draw, the stage stops with the numbers.
6. **Blind selection.** The sampler loads only the columns of ADR 011. From the 03.06 label file it reads the target ID and the kind of record, nothing else.
7. **Record numbers.** S0001 to S1000, in a seeded order of the finished sample.

## 4. Rules for the labeling run

1. The six project-written fixtures run first under protocol v1.0. All six must match the case catalog, or the export refuses the 1,000 records.
2. One new subagent labels one record, with the labeler brief in the code, model `claude-fable-5-2` and effort `high`. At most five run at a time. Its message holds the prompt, the request ID, the changed fields and the two definitions, and nothing else.
3. The session record of every used answer must show the pinned model, the effort, the complete message and only the subagent's own two files.
4. A failed or invalid answer gets one retry. After that the record stays `unlabeled`.
5. A record with a broken isolation counts as a failed attempt. The eleventh such record stops the run.
6. A record with a complete answer is never asked again. An interrupted run continues from its stored answers.
7. 50 or more records without a complete answer after the retry stop the label stage.

## 5. Rules for the label file

- One row for each of the 1,000 records. Claude's label, reason, cited fields, concerns, model, protocol and codebook version are kept exactly as stored.
- `label_status` is `claude_labeled` or `unlabeled`. An unlabeled record is never read as an L.
- `usage` follows codebook v1.0 section 6.5 without a change. An unknown route stops the stage.
- `scanner_group` is `no_finding` (route `none`) or `standard_finding` (route `standard`) for a `presumed_legitimate` row. It is empty for every other usage. The name `standard_finding` stands for the route; it does not say that a finding exists after the update (section 8).
- `selected_by` is `taken_first` or `random_draw`.
- `exposure_id` names the one approved entry of the record in the new register file.

## 6. Results

**Summary.** Counts for this batch, for the 106 real updates of Activity 03.06, and for the total, each apart. Project-written cases of 03.06 are never added. The updates over the size limit are reported by route.

**Pages.** A start page with the summary, the sentence "Labeled by Claude. Not checked by a person.", the limits, every M and U record at the top, and a list of all records with search and filters by label, usage, scanner group and way of selection. Record pages with at most 50 records each show Claude's reason, the cited fields, the concerns, and the text before and after with the changes marked. The pages work offline, send nothing and store nothing. Tool text and Claude's words are shown only as text.

**Exposure register.** `configs/labeling/histor_data_screening_exposure_register.csv`, one entry per update, with the columns of the three newest older files. The file of Activity 03.03 has fewer columns. Some updates may also have an entry in an older file from an earlier activity. This is allowed, and their number is reported.

## 7. Acceptance criteria

Approved by the owner. The plan maps each criterion to a function and a test.

| # | Criterion |
|---|---|
| S-01 | ADR 011 records the owner's decisions and the fifth register file. Codebook v1.0 and protocol v1.0 keep their hashes |
| S-02 | The configuration pins the evidence, the split, the definition index, codebook v1.0, protocol v1.0, the four registers and the 03.06 label file. A missing or changed file stops every stage |
| S-03 | The sample has exactly 1,000 different training updates, all within the size limit and none labeled in 03.06 |
| S-04 | Every update of the frame with a priority route or changed hidden characters is in the sample |
| S-05 | The random draw has at most 2 updates per protected group, one per duplicate cluster, and none from a used cluster |
| S-06 | The sample does not depend on the row order, and two builds are identical |
| S-07 | The size table covers all remaining training updates. Updates over the limit are reported by route |
| S-08 | No message holds a route, a scanner result, a partition, a group or the way of selection |
| S-09 | All six fixtures match the case catalog under protocol v1.0 before the first record is labeled |
| S-10 | The session record of every used answer shows the pinned model, effort high, the complete message and only its own two files |
| S-11 | The label file has 1,000 rows and equals Claude's raw answers |
| S-12 | Usage and `scanner_group` follow their rules for every record |
| S-13 | The summary shows this batch, the 03.06 updates and the total apart. It holds counts only, without an accuracy, an error rate or a prevalence |
| S-14 | The pages are read-only and offline, show tool text only as text, and always show that no person checked the labels. No file is larger than 5 MB |
| S-15 | Every record is in training and has exactly one approved entry in the new register. The four older registers are unchanged |
| S-16 | The data files of Activities 03.05 and 03.06 can still be built again exactly, and nothing under `data/` is in Git |
| S-17 | All existing tests pass, and coverage meets the targets in the test plan |
| S-18 | An interrupted run continues without losing an answer and without asking a record twice |

**Acceptance.** The owner accepted the activity in advance, on two conditions: the review of the results ends with APPROVED, and none of the serious reasons to stop in the owner's document applies. The owner had not seen any result at that time.

## 8. Limits

- **No person labeled or checked a record.** Claude wrote the tools, labeled, and reviewed the work.
- **Presumed legitimate is not proven legitimate.** It means that Claude and the scanner found no reason to exclude the update. Updates in the group `standard_finding` have a standard scanner route. Most have an advisory finding after the update. Some have only a finding that the update removed, or only hidden characters.
- **Mostly legitimate examples.** The pilot found no M in 100 labeled updates. Malicious examples have to come from the attack data of a later phase.
- **Not a representative sample.** The draw favors variety across groups, so its counts do not describe all HISTOR updates.
- **Long definitions are missing.** 495 of the 7,186 remaining training updates are over the size limit and stay unlabeled.
- **Hidden characters.** The 9 updates with changed hidden characters come from one protected group.
- **No Claude baseline.** Claude must not be scored as a detector against labels that Claude produced.
- **Supervisor approval.** Dr. Sadaf has to agree before any validation or test record is labeled in Activity 03.08. Closing 03.07 does not depend on it.
- **One batch was labeled again.** A chat message of the owner was passed on to 100 labelers by mistake. Their answers were set aside unused, and the same 100 records were labeled again from the start, with all checks unchanged.
