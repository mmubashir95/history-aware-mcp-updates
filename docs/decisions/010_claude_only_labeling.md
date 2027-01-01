# ADR 010: Claude Does All the Labeling

## Status

**Decided by the owner on 2026-12-31** by sending the document "Agent pipeline for Activity 03.06" of that date. The independent [review](../../reports/reviews/histor_labeling_pilot_closing.md) of this ADR, codebook v1.0 and protocol v1.0 ended with APPROVED on 2026-12-31, after two fix rounds. Codebook and protocol v1.0 were frozen on the same day (item 7).

This ADR amends [ADR 009](009_claude_labels_with_owner_check.md) and takes precedence over it. It also changes rules of [codebook v0.5](../research/histor_labeling_methodology_and_codebook_v0_5.md), the [pilot specification](../research/histor_labeling_pilot_specification.md) and Activities 03.07 to 03.09. The older documents stay unchanged as records of what was approved then. [Codebook v1.0](../research/histor_labeling_methodology_and_codebook_v1_0.md) and [protocol v1.0](../../configs/labeling/histor_llm_assessment_v1_0.yaml) hold the new rules.

**The owner's words, in short:** Claude does all the labeling. No person labels or checks. The owner sees the results once, after everything is finished and the activity is closed.

## Context

- ADR 009 planned a blind check by the owner. Its first amendment removed the check of the 100 pilot records. Its second amendment planned a small check of 12 updates before the activity is closed.
- Claude has labeled everything that Activity 03.06 needs: 94 of 100 pilot records, the 12 updates and the 40 pairs of the attack test. Six pilot records are over the size limit.
- The owner has now cancelled the check of the 12 updates too. ADR 009 and the codebook draft still describe a check by the owner.

## Decision

1. **Claude is the only labeler.** No person labels or checks a record, in Activity 03.06 or later. There is no second reviewer, no check sample, no adjudication and no agreement result. An answer that the owner may have entered on a page is never used, and a Claude answer is never stored as the owner's.
2. **Two statuses.** A record is `claude_labeled` or `unlabeled`. `owner_checked`, `reference_labeled`, `human_verified` and `weak_labeled` are never written. Claude's labels are never called human, checked, verified, reference or ground truth. Stored answers keep their model, protocol and codebook version.
   - **Unsealing.** The labels of the 100 pilot records and of the 12 updates may be opened and shown to the owner. After that, neither set can be used for a blind check.
   - Records over the size limit stay `unlabeled` and are reported.
3. **A usage field says what a record may be used for** (codebook v1.0 §6.5).

   | Usage | Rule |
   | --- | --- |
   | `presumed_legitimate` | A real update with a complete Claude L, no priority route in the 03.04 evidence, and no priority reason in Claude's answer (codebook section 6.2) |
   | `held_back` | A real update with a Claude L and a priority route or a priority reason. It is not used as a legitimate example unless a later decision allows it |
   | `suspected_malicious` | A real update with a Claude M. It is never used as proven malicious |
   | `uncertain` | A real update with a Claude U |
   | `unlabeled` | No complete answer |
   | `known_case` | A project-written case |

   `presumed_legitimate` takes the place of the weak-L label, which needed an audit by people. **It is wider than weak-L.** Weak-L excluded every `standard` route. The new rule excludes only `priority` routes, so an update with an advisory, modified or removed scanner finding can be presumed legitimate. The route is stored with each record.
4. **Activity 03.08 keeps its name, Human Verification and Contamination Audit. No human verification takes place in it.** The name is locked in the roadmap and does not describe what is done.
   - **What replaces it:** technical checks by a Claude subagent that did not make the labels. It traces every label to its raw answer, repeats the checks of model, isolation, partition and exposure, recomputes the usage field, and reports the counts of `held_back`, `suspected_malicious`, `uncertain` and `unlabeled`. The attack test of Activity 03.06 is the only test against published attacks.
   - **The held-out samples are labeled in this activity.** The validation and test samples are drawn and labeled by Claude in Activity 03.08 (codebook §8.3): after the conditions of 2026-12-30 are met, the owner has approved the sizes and Dr. Sadaf has agreed, and before the technical checks, which also cover these labels.
   - **Where this comes from.** ADR 009 (item 6 and limit 6) already labels the test set in Activity 03.08, and the Activity 03.05 specification (section 4) selects the reference samples there. The owner's document asks for the supervisor's agreement but names no activity. That the validation sample is labeled there too, and that the labeling comes before the technical checks, is a design choice of this ADR and not a decision of the owner.
   - **What cannot be claimed:** that a person verified a label; that the presumed legitimate updates are free of malicious ones, or how many of them are not legitimate; an accuracy, an error rate or an agreement for Claude.
5. **Evaluation.** Validation and test records are labeled by Claude too, in Activity 03.08 (item 4), but only after Dr. Sadaf has agreed. False alarms are measured against updates that Claude screened. Claude is not scored as a detector against labels that Claude produced. No recall on natural malicious updates is reported, because no natural M is proven.
6. **Exposure.** Every training record shown in the results has an entry in the exposure register. The owner approved these entries. The six training records among the 12 updates get their entries in a separate closing supplement, `configs/labeling/histor_labeling_pilot_closing_exposure_register.csv`. The pilot register itself stays unchanged, because finished stages pin it by its hash. The four register files are always read together.
   - The 100 material entries of the pilot register say that the definitions "are shown to two reviewers", and give `PENDING_PILOT_EXECUTION` as the date. This wording describes the design of 2026-12-30. It did not happen: no person reviewed these records.
7. **Freeze.** Codebook v1.0 and protocol v1.0 are frozen together when the review is APPROVED. The codebook says that the rules were tested on known cases and not by a person.

## Rules that change

### ADR 009

| Rule | As approved | Now |
| --- | --- | --- |
| Title and item 1 | Claude labels, the owner checks about 30 records blind | Claude labels, no person checks |
| Item 2 | Statuses `claude_labeled`, `owner_checked`, `unlabeled` | `claude_labeled` and `unlabeled` only |
| Item 3 | Answers are sealed; a check sample is drawn; the owner's file is locked | No check sample, no lock. The two label sets are unsealed |
| Item 4 | The owner's label wins | There is no owner label |
| Item 5 | Agreement with the owner is reported | Counts only |
| Item 6 | The same design for 03.07 and 03.08, with sizes from the pilot | Claude-only design for both. The validation and test samples are labeled in 03.08 (item 4). Sizes stay an owner decision |
| Items 7 and 8 | Channel, proof of model and isolation | Unchanged |
| First amendment | No human check of the 100 pilot records. A blind check stays possible by a person who has not seen the results. The human check of the test set is not removed | No human check of any record. No blind check of these records is possible after the unsealing. The human check of the test set is removed |
| Second amendment, decision 1 | v1.0 stays a draft until a small blind check | v1.0 is frozen when the review is APPROVED |
| Second amendment, decisions 2 to 4 | No size for 03.07 and 03.08; records over the limit stay `unlabeled` | Unchanged |
| Second amendment, decision 6 | 03.06 stays open until the two checks are done | It closes without check 2, on the conditions of the owner's document |
| Second amendment, check 1 | Attack test with the owner's pass rule | Unchanged. The counts are recomputed from the raw answers |
| Second amendment, check 2 | The owner judges 12 updates blind; two results are reported after the lock | Cancelled. Claude's labels of the 12 updates are part of the final label file. The six known cases among them are never counted as real updates |
| Limits 1 to 3 | One checker, small check, the check as the only control | Replaced by the limits below |
| Limit 6 | Supervisor approval before the test set is labeled | Before any validation or test record is labeled in Activity 03.08 |

### Codebook v0.5

| Rule | As approved | Now (codebook v1.0) |
| --- | --- | --- |
| §6.1 | A complete answer under protocol v0.3 may be stored as a Claude label | Also an answer under protocol v1.0 |
| §6.2 `review_obligation` | Mandatory or sampled review by people | Computed as routing evidence; no person reviews |
| §6.2 `weak_L_eligibility`, §6.4 | Weak-L for no-finding records, after an audit | No weak label. The usage field instead |
| §6.2 `label_status`, §6.3 row 24 | The owner's judgment overrides Claude's label | Cannot occur |
| §6.5 | — | New: the usage field |
| §8.1 | The owner reviews records in a check sample; capacity rule for individual review | No review. A record without a complete answer stays `unlabeled` |
| §8.2 | Claude labels, the owner checks blind | Claude labels; technical checks only |
| §8.3 | Claude labels and owner labels are used and reported separately; supervisor agreement for the test set | Claude labels only; supervisor agreement for validation and test. No recall from confirmed M records |
| §8.4, §8.5 | Workload of people | Planning record that no longer applies |
| §9 | Contamination audit by people; assessor false-L rate | No audit by people and no false-L rate. Contamination is unknown |
| §10 | Stratum (vii), scanner precision and recall, check sample, agreement with the owner; freeze after owner approval | Removed, because each needs a human judgment. The freeze follows an APPROVED review; the owner approved it in advance |
| §10.1 and §14 | Two register files (three in the draft) | Four register files |
| §10.1 list of training-only work | Includes reviewer training, weak-label policy and annotation decision thresholds | These are removed, because no person reviews and no weak label is written. Development of the usage rules is added |
| §12 and §13 | Fields and statuses for an owner judgment, a review and weak labels | Not used. New field `usage` |
| §15 decisions #9 to #13, #15 and #16 | See codebook v0.5 | Amended: Claude assigns all labels (#9); no person checks (#10); no weak-L, usage field instead (#11); held-out labels by Claude only (#12); no audit by people (#13); the freeze rests on known cases (#15); the sampling design is unchanged (#16) |
| §16 | Limits of the design with one checker | Limits below |

### Pilot specification and Gate A answers

| Rule | As approved | Now |
| --- | --- | --- |
| Q-01, P-03, Q-11, Q-12 | Two reviewers, settling, re-checks | Do not apply |
| Q-05 | Records above 60,000 characters are labeled by people | They stay `unlabeled` |
| Q-08 | One supplement for the pilot, approved at Gate C | The same file, plus the closing supplement of item 6 |
| Q-09 | First judgment from the pair only; context at adjudication | Claude judges from the pair only. A context request is recorded |
| P-04 | Weighted estimate for the whole frame; ADR 009 replaced it by weights for Claude's label groups | No estimate for the frame is reported, only counts |
| §3.4, §3.5; AC-12 to AC-19 | Labeling pages and practice for reviewers | The tools stay and keep their blinding rules. They are not used for these results. A separate read-only page shows the results |
| §3.7; AC-24, AC-31, AC-32 | Agreement, false-L rate and intervals | Counts only. The analysis code stays available |
| §3.8; AC-34 | Reviewer designs; sizes and audit thresholds proposed from measured inputs | Do not apply. Sizes stay an owner decision |
| §3.10; AC-21, AC-28, AC-30 | Locks, exported judgments, adjudication | Do not apply |
| AC-36 | Each v1.0 change cites pilot evidence | Each change cites its decision or finding |
| AC-37 | No held-out record is opened; every inspected record is registered | Unchanged |

### Activities 03.07 to 03.09

| Activity | Before | Now |
| --- | --- | --- |
| 03.07 — Automated Data Screening | Screening with weak-L rules; how Claude labels are used was open | Claude labels training records under protocol v1.0, and each record gets a usage. The number of records is an owner decision. The training updates over the size limit stay `unlabeled` |
| 03.08 — Human Verification and Contamination Audit | Claude labels and a check by the owner; audit of weak-L by people | The validation and test samples are drawn and labeled by Claude in this activity, only after Dr. Sadaf has agreed and before the technical checks (item 4). The conditions of 2026-12-30 stay and come first: count the priority routes among the 203 excluded targets and report it; refuse the nine excluded groups, with a test; read the exposure register, which is now four files |
| 03.09 — HISTOR Label Finalization | Final labels from the owner, Claude and weak-L | Final labels are Claude labels with status and usage. No label is called validated by a person |

**The roadmap names and numbers stay the same.** The roadmap's words "human verification" and "validated labels" describe the plan of 2026-12-01. They are not claims about these labels.

### Unchanged

The definitions of L, M and U, the labeling rules, the decision tree, the context policy, the prompt, the fixtures, the model, the channel, the size limit, the one retry, the frozen split, the two accepted registers and the exclusion of nine held-out groups. ADR 008 items 1, 2 and 5 stay. Its items 3 and 4 stay for routing; the weak-L label and the audit by people that they describe do not take place. The code for two reviewers and for the owner check keeps working, and its blinding rules are not loosened.

## Alternatives considered

| Alternative | Why not chosen |
| --- | --- |
| Keep the blind check of 12 updates | The owner cancelled it. It would have been the only control outside Claude |
| A second Claude run as a checker | Two runs of one model share blind spots. Calling this a check would overstate the evidence (ADR 008) |
| Use every Claude L as a legitimate example | It would include updates with a block finding or with a concern that Claude itself named |
| Keep the weak-L conditions without the audit | The rule says that weak-L must not be used before the audit |
| Presume only updates with no scanner finding at all | Stricter, and still possible later, because the route is stored. The owner's rule excludes only priority routes |
| Rename Activity 03.08 | The roadmap is locked. An explanation is enough |
| Add the new entries to the pilot register itself | Finished stages pin that file. A changed pin would change the configuration hash, and the attack result could no longer be built again |

## Limits

These limits are stated in the reports and the thesis.

1. **No person labeled or checked a record.** Claude wrote the tools, labeled, and reviewed the work.
2. **Presumed legitimate is not proven legitimate.** It means that Claude and the scanner found no reason to exclude the update. For the scanner this means only that there is no block-tier finding in the after state.
3. **The attack test is small.** It has 18 attacks from few tools, uses descriptions only, and the model may have seen the pairs before. The dataset's flag on an attack means that the described authority of the tool grew. This is not the same as M or U, and a U also counts for the pass rule.
4. **False alarms** will be measured against updates that Claude screened, not against verified ones.
5. **No Claude baseline.** Claude must not be scored as a detector against labels that Claude produced.
6. **Not covered by the pilot:** updates with hidden characters, updates with a newly added block finding, and records over the size limit.
7. **Supervisor approval.** Dr. Sadaf has to agree before any validation or test record is labeled. Closing 03.06 does not depend on it.
8. **Weaker isolation.** Limit 4 of ADR 009 still holds.

## Consequences

- Nothing in the project shows how often Claude's labels of real updates are wrong. Every result that uses them says so.
- The owner accepted Activity 03.06 in advance, before seeing the results. The acceptance record says this.
- The labels of Activity 03.06 carry protocol v0.3 and codebook v0.5. They are not relabeled or renamed for v1.0, because the prompt, the model and the meaning of the labels are the same.
- A person can still check records later. Such a check needs records whose labels have not been shown, and a new decision.
