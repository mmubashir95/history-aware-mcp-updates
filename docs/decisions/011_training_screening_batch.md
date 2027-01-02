# ADR 011: First Screening Batch of 1,000 Training Updates

## Status

**Decided by the owner on 2027-01-01** by sending the document "Agent pipeline for Activity 03.07" of that date. The independent review of this ADR, the [specification](../research/histor_data_screening_specification.md) and the code ended with APPROVED on 2027-01-01 ([review](../../reports/reviews/histor_data_screening.md)). Limit 9 and the last section were added on 2027-01-02, after that review.

This ADR applies [ADR 010](010_claude_only_labeling.md) to Activity 03.07, Automated Data Screening. It does not change the meaning of L, M or U. [Codebook v1.0](../research/histor_labeling_methodology_and_codebook_v1_0.md) and [protocol v1.0](../../configs/labeling/histor_llm_assessment_v1_0.yaml) are used unchanged.

## Context

- Activity 03.06 covered 106 of the 7,292 training updates: Claude labeled 100, and 6 are over the size limit. 7,186 training updates have no row in the 03.06 label file.
- ADR 010 left two points to the owner: how many updates Claude labels in Activity 03.07, and whether updates with a `standard` scanner route are used as legitimate examples.
- The pilot sampler draws 100 records from six fixed strata. It does not fit a larger batch that should cover many different tools.

## Decision of the owner

1. **Size.** Claude labels exactly 1,000 training updates whose message is within the size limit of 60,000 characters. This is the first batch. Another batch needs a new decision.
2. **Standard route.** An update with a `standard` route may be used as a legitimate example. A new field marks these updates as a separate group, so that training can run with them and without them. Updates with a `priority` route stay held back.

   | `scanner_group` | Rule |
   | --- | --- |
   | `no_finding` | Usage `presumed_legitimate`, route `none` |
   | `standard_finding` | Usage `presumed_legitimate`, route `standard` |
   | empty | Every other usage |

   The usage field itself follows codebook v1.0 section 6.5 without a change.
3. **Sampling rules.**
   1. **Frame.** Training updates of the frozen split that have no row in the 03.06 label file and whose message fits the size limit. An update with an earlier exposure may be used, because it stays in training.
   2. **Taken first.** All updates of the frame with a priority route, and all with changed hidden characters.
   3. **Random draw.** The rest is sorted by identity, shuffled with a fixed seed and walked through once. An update is taken if its duplicate cluster is not used yet and its protected group has fewer than 2 drawn updates. The draw stops at 1,000 updates in total.
   4. **Used clusters.** A cluster counts as used if it has a record in the 03.06 label file or an update that was taken first.
   5. **Blind selection.** The sampler loads identifiers, partition, group, cluster, route, hidden-character state, hashes and message size. It never loads a label, an assessment or classifier output.
   6. **Record numbers.** S0001 to S1000, in a seeded order that says nothing about how a record was chosen.
   7. **No estimate.** The draw favors variety. Its counts are never used to estimate how common a label is in HISTOR.
4. **Broken isolation.** If a labeling subagent uses anything except its own two files, its answer is never used and the record gets its one normal retry. This is allowed for up to 10 records. The eleventh stops the run.
5. **Missing answers.** The run stops if 50 or more of the 1,000 records have no complete answer after the retry.
6. **No person labels or checks a record** (ADR 010). The owner sees the results after the activity is closed, and accepted it in advance on the two conditions in the [specification](../research/histor_data_screening_specification.md), section 7.

## The fifth exposure register

Codebook v1.0 section 10.1 names four register files and says that they are always read together. ADR 010 item 6 says the same. **A fifth file now exists.** The codebook is frozen and is not edited; this ADR records the addition.

1. `configs/data/histor_partitioning_exposure_register.csv`
2. `configs/labeling/histor_llm_assessment_exposure_register.csv`
3. `configs/labeling/histor_labeling_pilot_exposure_register.csv`
4. `configs/labeling/histor_labeling_pilot_closing_exposure_register.csv`
5. `configs/labeling/histor_data_screening_exposure_register.csv` (new)

- The new file has one entry for each of the 1,000 updates. The owner approved these entries in advance on 2027-01-01.
- The four older files stay unchanged, because finished stages pin them by hash.
- **Activity 03.08 must read all five files** before it selects any validation or test record.
- An entry holds no route, no label, no record number and no way of selection.
- The file is written during the labeling, after the sample is final. A configuration therefore cannot pin it. The label stage compares it with the sample and records its hash.

## Alternatives considered

| Alternative | Why not chosen |
| --- | --- |
| Label all 6,691 updates that fit the limit | Almost seven times the cost, before one batch has shown whether more examples of this kind help |
| A simple random sample | The largest protected group holds 9% of all training updates. Many records would come from near-identical tools |
| Use the pilot sampler with larger strata | It takes one target per group and stratum, and leaves out groups with an earlier exposure. All updates with changed hidden characters are in such a group |
| Leave out the `standard` route | It would remove about a quarter of the batch. The separate group keeps both choices open |
| Use `priority` updates as legitimate examples | They have a block-tier scanner finding in the after state. They stay held back |
| Add the new entries to an older register file | Finished stages pin these files. Older outputs could no longer be built again |
| Cut long definitions so that they fit | Codebook rule R-TRUNC: a raw definition is never cut |

## Limits

These limits are stated in the reports and the thesis.

1. **No person labeled or checked a record.** Claude wrote the tools, labeled, and reviewed the work.
2. **Presumed legitimate is not proven legitimate.** It means that Claude and the scanner found no reason to exclude the update. Updates in the group `standard_finding` have a standard scanner route. Most have an advisory finding after the update. Some have only a finding that the update removed, or only hidden characters. (Corrected, see the last section.)
3. **Mostly legitimate examples.** The pilot found no M in 100 labeled updates. Malicious examples have to come from the attack data of a later phase.
4. **Not a representative sample.** The draw favors variety across groups, so its counts do not describe all HISTOR updates.
5. **Long definitions are missing.** 495 of the 7,186 remaining training updates are over the size limit and stay unlabeled.
6. **Hidden characters.** The 9 updates with changed hidden characters come from one protected group.
7. **No Claude baseline.** Claude must not be scored as a detector against labels that Claude produced.
8. **Supervisor approval.** Dr. Sadaf has to agree before any validation or test record is labeled in Activity 03.08. Closing 03.07 does not depend on it.
9. **One batch was labeled again.** A chat message of the owner was passed on to 100 labelers by mistake. Their answers were set aside unused, and the same 100 records were labeled again from the start, with all checks unchanged. (Added, see the last section.)

## Consequences

- Later phases get up to 1,000 more training updates with a label, a usage and a scanner group. They decide, and report, whether `standard_finding` is used.
- The protected groups of all 1,000 updates stay in training. They are already there under the frozen split.
- Labels of this batch carry protocol v1.0 and codebook v1.0. The 03.06 labels carry protocol v0.3 and codebook v0.5. The prompt, the model and the meaning of the labels are the same, and the summary shows the two sets apart.
- A wrong Claude label would not be noticed by a person. Every result that uses these labels says so.

## Correction of 2027-01-01

The independent review found an untrue sentence in limit 2 (finding REV-701). The owner's document and the first text of this ADR say: "Updates in the group standard_finding have a lower-level scanner finding." A `standard` route has other causes too (codebook v1.0 section 6.2): a finding that the update removed, or hidden characters without any finding.

| Updates with a `standard` route | All | Advisory finding after the update | Only a removed finding | Only hidden characters |
| --- | ---: | ---: | ---: | ---: |
| Trial sample of this batch | 271 | 251 | 9 | 11 |
| Remaining training updates | 2,101 | 1,786 | 287 | 28 |
| Activity 03.06 | 50 | 40 | 10 | 0 |

The 11 include all 9 updates that are taken first for changed hidden characters.

Only the description is corrected, here, in the specification, in the code and in the reports. The owner's rule for `scanner_group`, the name `standard_finding` and the sample stay as they are. The owner's document is not edited.

## Incident and owner decision of 2027-01-02

On 2027-01-01 the orchestrator started the seventh batch of 100 records in the same turn in which it answered a chat message of the owner ("how mcuh is left?"). Claude Code passed this message on to all 100 labelers, as a request that wins over their task. The collection check refused the sessions, so none of these answers entered the run. The pipeline stopped, because more than 10 records had a broken isolation.

The owner decided on 2027-01-02:

1. The 100 answers and their session records are set aside as evidence. They are never used for labels and never compared with the new answers.
2. The same 100 records are labeled again from the start, with all checks unchanged. This is a one-time exception. It does not count towards the limit of 10 broken isolations.
3. Labelers start only in turns that do not answer a message of the owner, after a test with a made-up message.
4. The reviewer of the results confirms that no used session contains a passed-on message.
