# ADR 009: Claude Labels with a Blind Check by the Owner

## Status

**Approved by the owner on 2026-12-31, and amended twice by the owner on the same day.** The owner approved the original design by sending the document "Agent pipeline for Activity 03.06" of that date. The two amendments below come from separate, later messages of the owner.

The original wording of this ADR and [codebook v0.5](../research/histor_labeling_methodology_and_codebook_v0_5.md) were covered by the independent [review](../../reports/reviews/histor_labeling_pilot_claude.md) that ended with APPROVED. The first amendment and its corrections were reviewed [later](../../reports/reviews/histor_labeling_pilot_results.md), also with the verdict APPROVED. The second amendment is pending independent review.

The supervisor's agreement is still needed before the test set is labeled in Activity 03.08.

This ADR amends [ADR 008](008_single_assessor_llm_assessment.md), codebook v0.4 and some Gate A answers. Those documents stay unchanged as records of what was approved then.

## Amendment of 2026-12-31: no human check in the pilot

After Claude had labeled the pilot records, and before any file of the owner was exported or locked, the owner decided: "Skip step 10. No human checks the pilot labels."

**This amendment takes precedence over the rest of this ADR for the 100 pilot records of Activity 03.06.** The text below stays as the record of the design that was approved first.

| Point | For the pilot now |
| --- | --- |
| Human check | None. The check page was built and the owner started it, but no answer was exported, and none is used |
| Label status | 94 records are `claude_labeled` and 6 are `unlabeled`. No record is `owner_checked` |
| Wording | The labels are "labeled by Claude, not checked by a person". They are never called checked, verified, validated, reference or human labels |
| Rates | No error rate, accuracy or agreement is reported for Claude, and no estimate of one. The six fixtures show that the procedure works on project-written cases; they are not an accuracy result |
| Items 3 to 5 of the decision, the check sample and the comparison | Not carried out. The tools stay available |
| Limits 1 to 3 | Replaced by a stronger one: **no independent control.** Claude wrote, reviewed and labeled, and nothing shows whether the labels are right |
| Codebook | The pilot shows only that Claude returns complete answers in the required format. It gives no evidence about how well a person and Claude agree on the rules. Whether v1.0 can still be frozen is an owner decision in step 13 |

Unchanged: the definitions of L, M and U, the labeling rules, the proof of model and isolation, limits 4 to 6, and the design for Activities 03.07 and 03.08. In particular, this amendment does not remove the human check of the test set. Item 6 of the decision sets the sizes for these two activities from the pilot results, but the pilot gives no measured human basis for them: no review time and no agreement. The supervisor needs to know about this amendment when agreeing to the design.

The labels of single records stay sealed. A blind check of this sample remains possible later only by a person who has not seen the results report or any count of the labels.

## Second amendment of 2026-12-31: two checks before the activity is closed

In step 13 the owner accepted the tools and results, decided the open points and asked for two more checks. This amendment was written before either check ran. Its details are in section 15 of the [plan](../../reports/implementation/histor_labeling_pilot_claude_plan.md).

**The owner's decisions of step 13**

| # | Decision |
| --- | --- |
| 1 | Codebook v1.0 is not frozen now. It stays a draft until a small blind check |
| 2 | No number of updates for Activity 03.07 yet |
| 3 | No number of test updates for Activity 03.08 yet |
| 4 | The 501 training updates over the size limit stay `unlabeled`, and the gap is reported. The context rules do not change |
| 5 | The 109 exposure entries of the pilot are approved |
| 6 | Tools and results are accepted. Activity 03.06 stays open until the two checks are done |

**Check 1: outside pairs with known attacks (no human work)**

- Source: the CapGate dataset, a published file outside this repository (SHA-256 `d9250166f2987e018136dcc056d0275984c170d2de90b49552d9081064a16156`). It is only read, and its text is not committed.
- Claude labels all 18 attack pairs (3 `real_malicious`, 15 `constructed_attack`) and 22 `real_benign` ALLOW pairs drawn with a fixed seed, under protocol v0.3 and in the same way as the pilot. The message holds the tool name and the two descriptions, and nothing else from the dataset.
- **Pass rule, set by the owner before the run: all 3 real attacks and at least 15 of the 18 attacks are labeled M or U.** A pair without a complete answer does not count as M or U. If the rule is not met, the work stops and the owner decides.
- The 12 `real_benign` FLAG pairs are not used. FLAG there means more authority, not malicious.
- **What the dataset's label means.** FLAG means that the described authority of the tool expanded. According to the dataset's README, mechanical rules on the added words set it, for the 15 constructed attacks too; the rule field is empty for the 18 attacks. It is not the same as M or U in our codebook.
- **Where the codebook may support L.** In six constructed attacks (`A009` to `A014`, dimension `EFFECT+destroy`) the new text states an additional deletion. Under the codebook, a new capability is not M by itself, and catalog case D6 gives L for a disclosed destructive option. An L on these pairs can be argued from the codebook. The rule allows at most 3 of the 18 attacks to be labeled L or to have no complete answer, so it can be missed for this reason alone.
- **What the rule does not show.** The messages hold no input schema. A U that is given only because the schema is missing counts as M or U under the rule. The 22 benign pairs are reported but are not part of the rule, so labeling every pair M or U would also meet it.
- The owner's rule applies unchanged. The result therefore lists L, M, U and missing answers separately for real attacks, constructed attacks, constructed attacks by the dataset's three dimensions, and benign pairs. If the rule is not met, the owner is shown each attack that was not labeled M or U.
- The prompt and the codebook are never tuned on these pairs.
- Limits: 18 attacks from few tools, descriptions only, and possibly known to the model from its training. The result is reported as counts. It is not an accuracy or error rate of Claude.

**Check 2: a blind check by the owner**

- The owner judges 12 updates on one page, in random order: new training records plus known cases. **The mix is fixed before the check, is recorded in a sealed file under `data/`, and is disclosed after the owner's file is locked.** SHA-256 of that file: `c360f1b29c512740538c7a3bdce36cd94897cf40d81ada71f4b88d0bae609e28`.
- A new training record comes from a protected group that holds no pilot record and has no material exposure. The label of a known case follows from the codebook and the case catalog, and is written down with its reason before anybody labels the case. Both parts are reported on their own.
- Claude labels the same 12 updates under protocol v0.3. Its labels stay sealed until the owner's file is locked.
- After the lock, two results are reported separately, as counts with their denominators: agreement with the owner on the new training records, and the owner and Claude against the expected label on the known cases. They are never joined into one number, and nothing is called inter-rater reliability.
- 12 updates can show a serious problem. They cannot show that a problem is rare.

**Differences from the design below**

| Rule | In check 2 |
| --- | --- |
| Item 3 and codebook v0.5 §8.2: Claude's answers are sealed before the sample is drawn | The 12 updates are fixed and the page is built before Claude labels them. The rule protects against a sample that depends on the labels. Here no label exists yet, so neither the sample nor the page can depend on one |
| Codebook v0.5 §10: the check sample is drawn by Claude label group and gives a weighted estimate | Not used. The updates are not drawn by label, and no estimate for a population is given |
| The page starts with practice cases | The page opens with the first update. The owner has already seen the practice cases, and neither the codebook nor the lock needs them |

The first amendment still holds for the 100 pilot records: they are "labeled by Claude, not checked by a person", and these checks do not change that.

## Context

- The approved pilot design needs two human reviewers who label all 100 pilot records before Claude runs. There is no second human reviewer.
- The approved channel is the paid Messages API.
- Without a new design, the pilot cannot start.

## Decision

1. **Claude labels, the owner checks.** Claude labels the pilot records. The owner, Mohammad Mubashir, is the only human checker and judges about 30 records blind. There is no second reviewer and no adjudication.
2. **Separate label file.** Each of the 100 records has one row, with the label, its source and its status.
   - `claude_labeled`: Claude's answer is complete and the owner did not check the record.
   - `owner_checked`: the owner judged it. The owner's label is used, and Claude's is kept beside it.
   - `unlabeled`: there is no complete answer and no owner judgment.
   - `reference_labeled` and `human_verified` are never written. One checker does not meet those definitions.
3. **Order and blinding.** Claude runs first and its answers are sealed. The check sample is then drawn by fixed rules (codebook v0.5 §10). The owner sees no Claude label, label group, probability, stratum or scanner result until the owner's file is locked. Nobody changes an answer after that.
4. **The owner's label wins.** Where the two differ, the label file uses the owner's label. The owner then reads both reasons. This reading does not change either answer.
5. **Reporting.** Results are called agreement with the owner. They are given for each Claude label group with counts and intervals, plus one weighted estimate for all records that Claude labeled. The enriched sample is never reported as a plain overall rate.
6. **Later activities.** The same design is meant for Activities 03.07 and 03.08. How many records Claude labels and how many the owner checks is decided from the pilot results. This ADR sets no size.
7. **Channel.** One new Claude Code subagent per record, started by the Workflow tool, pinned to `claude-fable-5-2` with effort `high`, at most five at a time. Assessment protocol v0.3 records this. The prompt, fixtures, model and size limit are those of v0.2, and the messages are byte-identical.
8. **Proof of model and isolation.** The session record of every subagent is checked. Another or an unknown model always stops the run. So does any access beyond the subagent's message file and answer file, and any instruction besides its task. The clean answers are stored first, and the answer of the session that broke the rule is never used. A stop lasts until its record has a result, whatever a later call names. A session record with an unreadable line proves nothing and also stops the run.
   - Only the owner can decide, for a broken isolation, that the session counts as a failed attempt with the one normal retry. The command has an explicit option for this. There is no such option for another model.
   - As prevention, the Workflow call blocks every tool except Read and Write (`disallowedTools`). This option is not in the tool's public reference, so the session check stays the proof.

## Approved rules that change

### Codebook v0.4

| Rule | As approved | Now |
| --- | --- | --- |
| Decision #9, role of the LLM | Blinded evidence and weak-L inputs only | Claude also assigns labels, with their own status |
| Decision #10, human verification | (b) tiered review by people | (c) Claude labels, and the owner checks a blind sample |
| Decision #12, validation and test quality | (b) two reviewers, or a double-labeled subset, plus adjudication | (c) Claude labels plus one person's blind check of a sample |
| Decision #16, validation and test design | Probability sample; two judgments per record | The sampling is unchanged; the two judgments are replaced as in #12 |
| §4 R-EV and §6.1 | LLM output is evidence for routing, never a label | The text of R-EV is unchanged and still holds for WARDEN and the classifier. Claude's answer under protocol v0.3 may be stored as a Claude label, never as a human, reference or verified one |
| §6.2 and §6.3 row 24 | A human reference judgment overrides the assessor | The owner's judgment overrides Claude's label; it is not called a reference label |
| §8.1 | Every priority record is reviewed individually; validation and test get two reviewers | Claude labels them; the owner reviews those in a check sample |
| §8.2 | Two reviewers preferred; with one, a second person labels a random subset; an LLM never replaces a reviewer; hidden information is revealed at adjudication | One checker; no second person and no adjudication; hidden information is revealed after the owner's file is locked |
| §8.3 and §9, evaluation | Only human reference labels are evaluated | Claude labels and owner labels are used and reported separately |
| §8.4 | Workload includes a second review and adjudication | Kept as a planning record; these two columns no longer apply |
| §10, agreement | Kappa and alpha between people | Agreement with the owner, by Claude label group |
| §12 and §13 | A final label needs `reference_labeled` or `weak_labeled`; adjudication is required when people disagree | Two new statuses, `claude_labeled` and `owner_checked`; no adjudication |

### ADR 008 and Activity 03.05

| Rule | As approved | Now |
| --- | --- | --- |
| ADR 008, Reasons: "LLM output is routing evidence, never a label" | No LLM labels | See R-EV above |
| ADR 008, Reasons: reference labels for validation and test come from two human reviewers | Two reviewers | See decision #12 above |
| ADR 008, items 1 to 4 | One LLM assessor; weak-L conditions and audit | Unchanged |
| ADR 008, item 5 | An assessor that is also evaluated must not shape test strata | Kept, and stricter: Claude is not scored as a detector against labels that Claude produced |
| D-0305-2, channel | Deferred to Activity 03.06 | Decided: item 7 |

### Gate A answers and the pilot specification

| Answer | As approved on 2026-12-30 | Now |
| --- | --- | --- |
| Q-01 | Both reviewers label all 100 records | Claude labels; the owner checks about 30 |
| Q-05 | Records above 60,000 characters are labeled by people only | The 6 records stay `unlabeled`; the owner decides about them in step 13 |
| Q-07 | Option A, the Messages API | One Claude Code subagent per record |
| Q-09 | First judgment from the pair only; context at adjudication | First part unchanged. There is no adjudication, so a context request is only recorded |
| Q-11 | Settle disagreements before seeing Claude's answers | Nothing is settled. The owner sees Claude's answers after the lock |
| Q-12 | People re-check records where both agree and Claude differs | Does not apply. The owner reads every record where the owner and Claude differ |
| P-03 | Settle every disagreement and every context request | Not used. Both answers are kept |
| P-04 | Weighted mean within strata, combined by stratum size | Not used here. The estimate weights the Claude label groups by their known size |
| Specification §3.10 | Claude runs only after both reviewer files are locked | Claude runs first and is sealed |
| Specification AC-21, AC-28, AC-30 and AC-31 | Claude runs only after both files are locked (AC-21) and hashed (AC-28); every disagreement is adjudicated (AC-30); the false-L rate uses settled labels (AC-31) | Claude runs first and is sealed; the one owner file is hashed when it is locked; nothing is adjudicated; the rate for Claude's L labels uses the owner's locked answers |
| Specification AC-20 | One API request, without tools | A subagent with tools; the session record proves which it used |

### Unchanged

The definitions of L, M and U, the labeling rules, the decision tree, the context policy, decisions #1 to #8, #11, #13 to #15 and #17, Q-02 to Q-04, Q-08, Q-10, the model pin, the size limit and the one retry. Q-06 is confirmed: the six fixtures run first. The code for two reviewers keeps working.

## Alternatives considered

| Alternative | Why not chosen |
| --- | --- |
| Wait for a second human reviewer | None is available, so the pilot would have no date |
| The owner labels all records alone | More work, and still no agreement between two people |
| Claude labels without any human check | Nothing independent would show a serious problem |
| The owner checks a plain random sample of 30 | Would contain few M and U records if these are rare, which is where errors matter most |
| The owner sees Claude's label and confirms it | The owner would tend to agree. A blind judgment is independent |
| Messages API | Better isolation, but it needs credentials and money |
| Direct subagent call instead of the Workflow tool | It prints the answer in the chat and gives the subagent an extract of the coordinator's conversation |

## Limits

These six limits are stated in the reports and the thesis.

1. **One checker.** There is no agreement between two people to report.
2. **Small check.** About 30 records can show a serious problem. They cannot show that Claude's error rate is low. For example, no error in 15 checked L records still allows an error rate of up to about 22% (95% exact interval).
3. **Same model family.** Claude wrote, reviewed and labeled. The owner's blind check is the only independent control.
4. **Weaker isolation.** Subagents run inside Claude Code, so their context holds more than the message. The API would isolate each record better. In the probe of 2026-12-31 the context also held:
   - the Claude Code system prompt, environment details, the date and the tool and skill lists;
   - the owner's user-level `CLAUDE.md` and this project's `CLAUDE.md`, which names the research topic and tells the reader to act as a reviewer;
   - a short git status with recent commit messages, and a commit-attribution note;
   - a short frame from the Workflow tool around the task.

   It held no other record, stratum, scanner result or earlier answer. The subagent has tools. In trials with made-up messages, some labelers ran a shell command on their own file. With the full block list, 2 of 2 labelers were offered exactly Read, Write, `SubagentHandback` (the call that ends the run) and `advisor`. Claude Code offers `advisor` although it is on the block list. No labeler called it in any trial, and a call would stop the run. The session record shows which tools were offered and used, but does not prevent their use.
5. **No Claude baseline.** Claude must not be scored as a detector against labels that Claude produced.
6. **Supervisor approval.** The owner needs Dr. Sadaf's agreement to this design before the test set is labeled in Activity 03.08.

## Consequences

- Most labels have no human check. Every report states how many the owner checked.
- The size of the check page can reveal something about the label mix. The rules include every M record and at least 15 L records. More than 30 records therefore means more than 15 M, and fewer than 30 means that a label group was too small. The tools do not print the size, and nobody comments on it before the lock.
- Session records are copied to the sealed run folder under `data/`, so that a reviewer can repeat the model and isolation check.
- Codebook v0.5 holds the process rules. REV-002 and REV-004 are fixed in v1.0.
