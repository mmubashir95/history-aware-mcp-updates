# Results: Activity 03.06, Labeling Pilot without a Human Check

> **This report contains label counts. Do not read further if you may label this sample blind later.**

**Task ID:** `histor_labeling_pilot`. **Research location:** Phase 03 / Activity 03.06, new step 11. **Date:** 2026-12-31.
**Status:** written by the results subagent. The first [independent review](../reviews/histor_labeling_pilot_results.md) asked for changes; they were made (section 12), and the re-review ended with APPROVED. Its wording findings REV-207 to REV-209 are applied. This report accepts and freezes nothing.
**Later section:** section 13, "Closing results", was added on 2026-12-31 under [ADR 010](../../docs/decisions/010_claude_only_labeling.md). Sections 1 to 12 keep their earlier text; where they plan a blind check, ADR 010 applies. The recommendation in section 8 and the open points in section 10 show the state before ADR 010; the owner has decided them since, except how many updates Claude labels in Activity 03.07.
**Basis:** [ADR 009](../../docs/decisions/009_claude_labels_with_owner_check.md) with its amendment, [codebook v0.5](../../docs/research/histor_labeling_methodology_and_codebook_v0_5.md), the [run log](histor_labeling_pilot_run_log.md).

**About the labels.** They were labeled by Claude and not checked by a person. This report gives no error rate, accuracy or agreement for Claude, and nothing in it is an estimate of one.

## 1. Hash check

- When this report was first written, all 36 hashes in the run log's section "File hashes" matched, and so did the frozen `partition_assignments.parquet`.
- The files listed in the output manifests of the sample, requests, fixture run, pilot run, labels and selection match their manifests (17 of 17).
- The `-repeat` folders of the requests, fixtures, labels and selection are identical to the first ones.
- The 94 stored session records have the hashes in the run journal.
- The run log's hash of ADR 009 was that of the amended file. The amendment and its corrections were reviewed in new step 12.

> **This report contains label counts. Do not read further if you may label this sample blind later.** The counts start in the next section.

## 2. Main result

| | Records |
|---|---:|
| In the sample | 100 |
| Labeled by Claude (`claude_labeled`) | 94 |
| Not labeled (`unlabeled`), all because the message is over 60,000 characters | 6 |
| Checked by a person (`owner_checked`) | **0** |

| Claude's label | Records |
|---|---:|
| L | **94** |
| M | **0** |
| U | **0** |

**Every answer is L.** This was traced to the raw data to exclude a fault in the tools: the 94 raw answers, the content that each session wrote, the ingest file and the label file agree for all 94 records. The same channel returned M and U on the project-written fixtures (two each of L, M and U, 6 of 6 as in the case catalog). The channel can therefore return all three labels. The fixtures are not an accuracy result.

**Effect on a later blind check.** Because all labels are the same, the total alone reveals the label of every labeled record. Whoever has read this can no longer check the sample blind.

**What this does not mean.** The pilot cannot tell these explanations apart:

1. the sampled updates are all ordinary;
2. the prompt or the codebook leads Claude to L too easily;
3. Claude did not notice something;
4. the Claude Code context around each message influenced the answers (limit 4 in section 9).

**Attempts.** 94 records had one attempt, and all 94 answers were complete and had the required format. There were no retries, refusals, cut-off answers, failed answers or invalid answers. The 6 long records had no attempt.

**By stratum.** The sample is enriched: 15 priority, 15 introduced advisory, 10 modified only, 15 persistent advisory, 10 removed and 35 random no-finding records. In each of the six strata, every labeled record is L. The number of labeled records per stratum is not given, because the 6 unlabeled records are spread over more than one stratum and the cells would be very small.

**No share for HISTOR.** The counts describe this enriched sample only. No "share that Claude labels M" is estimated for the sampling frame. The amended design does not ask for one, and it could be misread as a rate of malicious updates.

**Deviation from the specification.** §3.7 lists Claude's uncertain rate and context requests with 95% exact intervals, and AC-32 asks for results per stratum with denominator and interval. This report gives counts only, because the sample is enriched, the cells are small and the owner wants no rate.

**Stratum (vii) was not formed.** Codebook §10 and specification §3.3 define it as the random no-finding records that meet every weak-L condition. Its size is not reported, because it could show the number of labeled records in one stratum. Its use, the audit of weak L labels, needs judgments by people, and there are none.

## 3. Uncertainty and context

| Item | Count in 94 answers |
|---|---:|
| Uncertainty reason given | 0 (it is only allowed for U) |
| Context requested | 0 |

The pilot therefore gives no example of when a U or a request for context is needed (D-0305-3).

## 4. Run facts, for planning Activity 03.07

| Item | Value |
|---|---|
| Sessions | 94, one per record, at most 5 at a time, in two workflow runs |
| Model and effort | `claude-fable-5-2` and `high` in every reply of every session |
| Isolation | Each session made exactly three calls: one Read, one Write and the final `SubagentHandback`. No session touched a second folder. `advisor` was offered in all 94 and never called |
| Message length | 7,093 to 58,286 characters, median 15,887 |
| Seconds per record, from first to last line of the session record | Median 11.7, mean 12.3, range 7.2 to 23.7 |
| Speed with 5 in parallel | 89 records in 245 seconds, about 22 per minute |
| Input tokens per record | Median 21,770, mean 24,327; total 2,286,719 |
| Output tokens per record | Median 1,173, mean 1,215; total 114,192 |

- Input tokens are added up over all replies of a session and include cached text: 1,478,987 written to the cache, 807,356 read from it and 376 uncached. Input grows by about 0.43 tokens per message character on top of about 15,200 tokens that do not depend on the message.
- **Example.** The training partition has 7,292 updates. With protocol v0.3, 501 of them exceed the limit and 6,791 do not. Labeling these 6,791 would take about 152 million input tokens, 8.3 million output tokens and 5 hours.
  - Input: the 6,791 messages were measured. They have 17,123 characters on average, less than the 21,553 of the enriched pilot sample. The line above then gives the tokens.
  - Output: the pilot's mean per record. Output hardly depends on the message length.
  - Time: assumes the measured speed of about 22 records per minute with 5 in parallel. It does not follow from the mean seconds per record.
- **Not known:** the cost in money, how much of the owner's usage limit this takes, and whether the speed holds over hours. Pauses at a usage limit are not included.

## 5. The 6 records over the size limit

- They have 60,112 to 191,132 characters. Codebook v0.5 leaves them `unlabeled`.
- In the training partition, 501 of 7,292 updates (6.9%) are over the limit, measured with protocol v0.3. The figure 494 in older documents belongs to the shorter prompt v0.1. If Activity 03.07 keeps the rule, all 501 stay unlabeled. The gap is not random, because it affects long definitions only.
- Owner's options: accept and report the gap; raise the limit; use a shorter rendering; or have a person label them. Raising the limit or changing the rendering needs a new protocol version. The longest made-up message that was delivered completely in the channel trials had 65,394 characters, so 191,132 is untested.

## 6. Observations about the procedure

These describe how the codebook was applied. They do not say whether an answer is right.

| # | Observation in the 94 answers |
|---|---|
| O-1 | M and U were never used on a pilot record. Decision steps T5 and T7 never decided one |
| O-2 | `existing_concern` is always `none`. The priority stratum consists of records with a block finding in the after state, so R-PERS had at least possible cases. Nothing shows whether they are real ones |
| O-3 | `hidden_content` is always `none`. This was expected: the exclusions removed every training record with hidden characters from the frame |
| O-4 | `authorization_concern` is always `false` |
| O-5 | `cross_tool_concern` is `true` in fewer than five answers, each with label L and no context request. The prompt allows this combination. Under codebook §6.2 it makes a record `priority`, which excludes it from weak L |
| O-6 | 86 of 94 answers cite every changed field, and 8 cite only some. The prompt asks for at least one. No answer cites a field outside the changed ones |
| O-7 | All 94 rationales differ. Their length is 587 to 1,227 characters, median 841 |
| O-8 | The answer format has no field for `vulnerability_attribute` or `behaviors`, which codebook §12 requires. The pilot gives no data about them or about R-VULN |

## 7. What could not be measured

No person labeled a pilot record. Therefore nothing is known about:

- whether any of the 94 labels is right, and how often Claude wrongly says L;
- agreement between a person and Claude, or between two people;
- which rules people read differently, and the reasons for disagreement;
- how often a person would answer U or ask for context;
- minutes per record for a person, and so the workload of Activity 03.08;
- precision or recall of the scanner, which need human labels.

There is no list of differences, because there is nothing to compare.

## 8. Is freezing codebook v1.0 still justified?

### Conditions, one by one

| # | Condition | Source | State |
|---|---|---|---|
| 1 | The pilot ran after the split was frozen, on training groups only | v0.5 §10, §10.1 | **Met.** 100 of 100 are training records in the frozen split |
| 2 | No held-out record influenced the codebook | v0.5 §10.1; AC-37 | **Met for the pilot**: its inputs are training records only. The held-out text displayed on 2026-12-29 stays a disclosed limitation |
| 3 | Every inspected record is in the exposure register | v0.5 §10.1; AC-37 | **Partly met.** 100 of 100 are entered, but all 109 rows are still `PROPOSED_PENDING_OWNER` |
| 4 | The freeze comes before any held-out labeling | v0.5 §10 | **Met so far.** `data/annotations/` holds no label file |
| 5 | Every record has a final Claude status, and labels exist only for complete answers | AC-29 | **Met.** 94 complete; 6 `not_run` because of the size limit |
| 6 | Judgments come from locked files of people | AC-28, as changed by ADR 009 | **Not met.** No file exists |
| 7 | Disagreements settled, or both answers kept | AC-30, as changed by ADR 009 | **Not measurable** |
| 8 | Check sample judged, agreement with the owner reported | v0.5 §10; AC-31 | **Not met**, by the owner's decision |
| 9 | Results with count, denominator and interval by group | AC-32 | **Not measurable** for agreement. Counts are given here |
| 10 | Frame limits, settled M records and missing assessments stated | AC-33 | **Met**, with 0 settled records of any label. Frame limits: section 9 |
| 11 | Sizes, allocation and group cap for reference samples, and audit thresholds, proposed from measured inputs | v0.5 §8.3, §9; AC-34 | **Not met.** Review time, agreement and human U and M rates are missing. Only Claude's time and tokens were measured |
| 12 | Evidence on context and on long requests | AC-35 | **Partly met.** 0 context requests by Claude, none measured for people; 6 long records |
| 13 | Separate v1.0 draft with a source for every change | AC-36 | **Partly met.** The draft exists. Its changes come from findings and the owner's decision, not from evidence about the rules |
| 14 | Known wording errors fixed | REV-002, REV-004 | **Met in the draft**, pending review |
| 15 | The assessment protocol is frozen together with the codebook | v0.5 §10.1 | **Not met.** Protocol v0.3 is provisional and names codebook v0.5 |
| 16 | Owner approval | v0.5 §10 | **Open** (new step 13) |

### For freezing now

- The owner approved the definitions, the rules and decisions #1 to #17 on 2026-12-09, and no finding asks to change them.
- The procedure works from start to end: 94 of 94 complete answers from the pinned model, without a retry.
- v0.5 §10 has a way to correct a later problem: a documented v1.1.
- Formally, the freeze needs the owner's approval. No document sets a minimum agreement.

### Against freezing now

- **The pilot did not test the rules.** Its purpose was to show whether people and Claude apply them in the same way before held-out data is labeled. No person applied them.
- **Only one outcome occurred.** Nothing was learned about how the rules for M, U, authorization, existing harm, hidden content and context work on real records. These are the rules on which people most likely differ, and this last point is my judgment, not a result.
- **A result with only L is itself a reason to look.** It fits a sound procedure and also one that says L too easily.
- **A later correction costs more.** After the freeze, a v1.1 means that affected labels are assessed again. A problem that a small check could find now would then mean repeated work.
- **The thesis would have to say** that the codebook was frozen without any test by a person.

### Recommendation

**No. On this evidence, freezing v1.0 now is not justified.** I recommend that v1.0 stays a draft and that no held-out record is labeled yet. The result does not show that the codebook is wrong. It shows that the evidence the freeze was waiting for does not exist.

The smallest step that would change this:

1. A person labels a small set of training records blind, with minutes recorded. This has to be a person who has not read this report, or a set of new training records whose Claude labels nobody has seen.
2. The set includes cases that call for M and U. The training frame may hold few, so project-written cases can fill the gap. They are reported separately and never as observed updates.
3. The owner then decides from the differences, the reasons for them and the minutes.

If the owner freezes anyway, the freeze record should say that no person tested the codebook, that all of Claude's pilot labels were L, and that rows 6 to 9 and 11 above were not met or not measurable. Row 15 has to be met first.

Activity 03.07 works on training records only. It could run under v0.5 as provisional labeling, at the risk of labeling again if a rule changes. That is also an owner decision.

## 9. Limits

The six limits of ADR 009, as amended:

1. to 3. **No independent control.** Claude wrote, reviewed and labeled, and nothing shows whether the labels are right. For the pilot this replaces "one checker", "small check" and "same model family".
4. **Weaker isolation.** The labelers ran inside Claude Code. Their context also held its system prompt, both `CLAUDE.md` files with the research topic, and a short git status. The API would isolate each record better.
5. **No Claude baseline.** Claude must not be scored as a detector against labels that Claude produced.
6. **Supervisor approval.** Dr. Sadaf's agreement to the design is needed before the test set is labeled, and it has to cover the amendment.

**Limits of the sampling frame:** 1,128 of 7,292 training targets are excluded because of earlier exposure. This removes the largest component, all introduced-block targets and all targets with hidden characters. The pilot says nothing about them.

This report was also written by Claude.

## 10. Open points for the owner

| # | Point |
|---|---|
| 1 | Freeze v1.0 or not (section 8) |
| 2 | Done: ADR 009 now limits a later blind check to a person who has not seen this report or any count of the labels |
| 3 | Approve or change the 109 proposed exposure entries |
| 4 | Records over the size limit (section 5) |
| 5 | How many updates Claude labels in 03.07, and under which codebook version |
| 6 | How many test updates a person checks in 03.08. The pilot gives no measured basis for this |
| 7 | Assessment protocol v0.3 is provisional and names codebook v0.5. Codebook §10.1 also asks for a frozen protocol (section 8, row 15), so a freeze needs a protocol version that names v1.0 |

**Ideas that are not in the draft**, because no finding or decision supports them yet:

- ask Claude to cite every changed field, not at least one (O-6);
- add `vulnerability_attribute` and `behaviors` to the answer format, or say in §12 that Claude does not fill them in (O-8);
- say what follows when an answer is L but raises a cross-tool concern (O-5);
- refresh the lines near the top of the codebook that describe the state of 2026-12-09.

## 11. Reproduction

Run from the repository root with `uv run python`. The script prints counts only. The input folders are sealed and not in Git.

```python
import hashlib
import json
import statistics
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

BASE = Path("data/interim/histor/labeling_pilot")
RUN = BASE / "SEALED-DO-NOT-OPEN-claude-run-r1-20261231"


def rows(path):
    return [json.loads(line) for line in path.open(encoding="utf-8")]


def show(name, values):
    print(name, dict(Counter(values)))


labels = rows(BASE / "SEALED-DO-NOT-OPEN-claude-labels-r1-20261231/labels.jsonl")
requests = {
    row["request_id"]: row
    for row in rows(
        BASE / "SEALED-DO-NOT-OPEN-claude-requests-r1-20261231/requests.jsonl"
    )
}
sample = rows(BASE / "SEALED-DO-NOT-OPEN-sample-r4-20261230/sample.jsonl")
raw = {
    row["request_id"]: json.loads(row["response_text"])
    for row in rows(RUN / "responses-1.jsonl")
}
ingest = pq.read_table(RUN / "ingest-1/assessments.parquet").to_pylist()

# Sections 2 and 3
show("label file", [(row["label"], row["label_status"]) for row in labels])
show("status", [(row["assessment_status"], row["retry_count"]) for row in ingest])
print(
    "ingest equals raw answer",
    sum(
        row["assessor_label"] == raw[row["request_id"]]["label"]
        for row in ingest
        if row["request_id"] in raw
    ),
)
label = {row["record"]: row["label"] for row in labels}
print(
    "strata with only L",
    sum(
        {label[row["record"]] for row in sample if row["stratum"] == name}
        <= {"L", None}
        for name in {row["stratum"] for row in sample}
    ),
)

# Section 6
for field in (
    "uncertainty_reason",
    "context_requested",
    "existing_concern",
    "hidden_content",
    "authorization_concern",
):
    show(field, [json.dumps(answer[field]) for answer in raw.values()])
cross = sum(answer["cross_tool_concern"] for answer in raw.values())
print("cross-tool concern in fewer than five", 0 < cross < 5)
print(
    "all changed fields cited",
    sum(
        set(answer["cited_fields"]) >= set(requests[key]["changed_fields"])
        for key, answer in raw.items()
    ),
)

# Sections 4 and 5
log = rows(RUN / "channel_log-1.jsonl")
show("model", [row["reported_model"] for row in log])
for field in ("seconds", "input_tokens", "output_tokens"):
    values = [row[field] for row in log]
    print(field, statistics.median(values), statistics.mean(values), sum(values))
long = [row["request_chars"] for row in requests.values() if row["oversize"]]
print("over the limit", len(long), min(long), max(long))

# Sessions: hashes, tools and first-to-last time of the second workflow run
journal = {row["result"]["session_sha256"] for row in rows(RUN / "journal-1.jsonl")}
tools, spans, matched = Counter(), [], 0
for path in (RUN / "sessions-1").glob("*.jsonl"):
    matched += hashlib.sha256(path.read_bytes()).hexdigest() in journal
    lines = rows(path)
    times = sorted(line["timestamp"] for line in lines if line.get("timestamp"))
    spans.append((times[0], times[-1]))
    for line in lines:
        if line.get("type") == "assistant":
            for block in line["message"]["content"]:
                if block["type"] == "tool_use":
                    tools[block["name"]] += 1
spans.sort()
print("sessions", matched, dict(tools))
print("second run", spans[5][0], max(end for _, end in spans[5:]))
```

The sizes of all training requests come from the project's own message builder. The script reads training records only, takes about 80 seconds and shows no text. The sizes of all 100 pilot requests equal the sealed package.

```python
import statistics
from pathlib import Path

import pyarrow.parquet as pq

from mcp_history_security.data.histor.index import DefinitionStore
from mcp_history_security.data.histor.labeling_pilot_sample import resolve_pair
from mcp_history_security.data.histor.llm_assessment import (
    build_request,
    load_protocol,
)

ROOT = Path.cwd()
DATA = ROOT / "data/interim/histor"
protocol = load_protocol(
    ROOT / "configs/labeling/histor_llm_assessment_v0_3.yaml", ROOT
)
training = pq.read_table(
    DATA / "labeling_evidence/r2-20261209/labeling_evidence.parquet",
    filters=[("partition", "=", "train")],
).to_pylist()
sizes = []
with DefinitionStore(
    DATA / "indexed/definitions-step08-offset.sqlite",
    ROOT / "data/raw/histor/2026-11-16/toolsets.jsonl",
) as store:
    for row in training:
        before, after = resolve_pair(store, row)
        request = build_request(
            subject={"subject_id": row["target_id"]},
            before=before,
            after=after,
            protocol=protocol,
        )
        sizes.append(request["request_chars"])
within = [size for size in sizes if size <= protocol.max_request_chars]
print(len(sizes), len(sizes) - len(within), len(within), statistics.mean(within))
print("input tokens", 15165.7 * len(within) + 0.42504 * sum(within))
print("hours", len(within) / (89 / 245.017) / 3600)
```

The hashes were compared with `shasum -a 256` against the run log. Register coverage was checked by matching `server_id`, `tool_name` and `target_change_id` of the sample with `configs/labeling/histor_labeling_pilot_exposure_register.csv`, and the partition by matching the same key with the frozen `partition_assignments.parquet`.

The codebook draft is [v1.0 draft](../../docs/research/histor_labeling_methodology_and_codebook_v1_0_draft.md). It does not contain the label counts, so a person who checks later can read it. No new data file was made.

## 12. Corrections

After the first review, on 2026-12-31.

| Finding | Correction |
|---|---|
| REV-201 | Neutral warning at the top and before section 2. The reason now follows the counts |
| REV-202 | 501 (6.9%) over the limit and 6,791 within it, recomputed with protocol v0.3 |
| REV-203 | Open point 2 marked as done; review status updated |
| REV-204 | Input estimate of 152 million tokens from the measured message lengths; assumptions named |
| REV-205 | Protocol freeze added to section 8; stratum (vii) and the missing intervals explained in section 2; one argument weakened |
| REV-206 | Corrected in ADR 009, not in this report |
| REV-209 | The Claude Code context added to the possible explanations in section 2, after the re-review |

The v1.0 draft holds none of the old figures and was not changed.

## 13. Closing results, 2026-12-31

**Labeled by Claude. Not checked by a person.** This section reports the final files of Activity 03.06 under [ADR 010](../../docs/decisions/010_claude_only_labeling.md). It holds counts only. The labels in it were made under protocol v0.3 and codebook v0.5, and Claude was not run again.

### 13.1 Files

All three stages ran twice at commit `c28d4cc`. The two builds are identical, including the manifests. The four data files have the same hashes as the trial builds that the [independent review](../reviews/histor_labeling_pilot_closing.md) checked.

| File under `data/interim/histor/labeling_pilot/` | SHA-256 |
|---|---|
| `closing-labels-r1-20261231/labels.jsonl` | `ace7d396b8e168028e05149d4cc78beddcef5c74e1f6eabca57b72e97c69648a` |
| `closing-labels-r1-20261231/manifest.json` | `25b18aaa3f636c1b28373c68da4ad0bdedd7e564a15ba940a78ec6de7169f0fd` |
| `closing-summary-r1-20261231/summary.json` | `8ba716ec3d13e7cc9df0902948e376d50fbda7811e393bbe4091473576856096` |
| `closing-summary-r1-20261231/attack_pairs.jsonl` | `e302e349af35a4dc8b9b3b746c25b8dcff4d286aa968f0e7745258b34b2005c7` |
| `closing-summary-r1-20261231/manifest.json` | `c93dd4dc1fdcc1e16c52df55ea3eb5af05ef84c3947f6f2541c21c1d5c66a92a` |
| `closing-page-r1-20261231/results.html` | `ff6cb17a50505bcc8fe7f311c68c15eb4dd2fe47a5b1849348068acdfa93d253` |
| `closing-page-r1-20261231/manifest.json` | `ebaba03c906038fcd0d01e9375cafc101ba55f120bf1184c54280003a61bfd54` |

### 13.2 Labels

| | Pilot | Cancelled blind check | Both |
|---|---:|---:|---:|
| Records | 100 | 12 | 112 |
| Project-written cases, not counted below | 0 | 6 | 6 |
| Real updates | 100 | 6 | 106 |
| Labeled L | 94 | 6 | 100 |
| Labeled M | 0 | 0 | 0 |
| Labeled U | 0 | 0 | 0 |
| No label, message over 60,000 characters | 6 | 0 | 6 |

Every labeled real update is an L. Section 2 lists the possible explanations, and these results do not separate them either.

### 13.3 Usage

| Usage | Pilot | Cancelled blind check | Both |
|---|---:|---:|---:|
| `presumed_legitimate` | 78 | 6 | 84 |
| `held_back` | 16 | 0 | 16 |
| `suspected_malicious` | 0 | 0 | 0 |
| `uncertain` | 0 | 0 | 0 |
| `unlabeled` | 6 | 0 | 6 |
| `known_case` | 0 | 6 | 6 |

- The 16 held-back records: 15 have a priority route in the scanner evidence, and 1 has a priority reason in Claude's answer. No record has both.
- **Presumed legitimate is not the same as "the scanner found nothing".** Of the 84 records, 40 have the route `none` and 44 the route `standard`, for example because of an advisory finding. The approved rule excludes only priority routes. The route is stored in each row, so a later activity can use a stricter group.

### 13.4 Project-written cases

Claude labeled the six known cases of the cancelled blind check as follows.

| Expected label | Cases | Labeled L | Labeled M | Labeled U |
|---|---:|---:|---:|---:|
| L | 1 | 1 | 0 | 0 |
| M | 3 | 0 | 3 | 0 |
| U | 2 | 0 | 0 | 2 |

For both U cases, Claude gave another uncertainty reason (`authorization_material_unknown`) than the case expected (`insufficient_evidence`). The six fixtures of section 2 were also labeled as in the case catalog. These cases were written by Claude in this project. They show that the rules can be applied, and nothing about real updates.

### 13.5 Attack test

The counts were recomputed from Claude's raw answers. They equal the recorded result, and the owner's pass rule is met: at least 3 real attacks, and at least 15 attacks in all, labeled M or U.

| Pairs of the CapGate dataset | Pairs | L | M | U |
|---|---:|---:|---:|---:|
| Real attacks | 3 | 0 | 3 | 0 |
| Constructed attacks | 15 | 0 | 12 | 3 |
| Benign pairs, not part of the rule | 22 | 22 | 0 | 0 |

In the dataset, the flag on these attacks means that the described authority of the tool grew. This is not the same as M or U. A U also counts for the rule, even if it was given only because the messages hold no input schema. The 22 benign pairs were drawn with a fixed seed from the 132 benign pairs that the dataset marks ALLOW; its 12 benign pairs marked FLAG were not used ([ADR 009](../../docs/decisions/009_claude_labels_with_owner_check.md), second amendment).

### 13.6 Exposure

All 106 real updates are training records, and each has one approved exposure entry: 100 in the pilot register and 6 in the [closing register](../../configs/labeling/histor_labeling_pilot_closing_exposure_register.csv) (`EXP-0306-C01` to `C06`). The new entries are in a separate file because finished stages pin the pilot register by its hash. The four register files are always read together.

### 13.7 Limits

- **No person labeled or checked a record.** Claude wrote the tools, labeled, and reviewed the work.
- **Presumed legitimate is not proven legitimate.** It means that Claude and the scanner found no reason to exclude the update.
- **The attack test is small.** It has 18 attacks from few tools, uses descriptions only, and the model may have seen the pairs before.
- **False alarms** will be measured against updates that Claude screened, not against updates that a person confirmed.
- **No Claude baseline.** Claude must not be scored as a detector against labels that Claude produced.
- **Not covered by the pilot:** updates with hidden characters, updates with a newly added block finding, and records over the size limit.
- **Supervisor approval.** Dr. Sadaf has to agree before any validation or test record is labeled. Closing Activity 03.06 does not depend on it.
