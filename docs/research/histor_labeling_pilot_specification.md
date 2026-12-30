# Activity 03.06 — Labeling Pilot and Validation: Specification

**Status:** DRAFT for Gate A (2026-12-30). The owner has not yet approved the acceptance criteria in section 5 or answered the questions in section 6.

**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.06 — Labeling Pilot and Validation.

**Task ID:** `histor_labeling_pilot`. **Base revision:** `374f604638b265721105db00decf8e3d4e6eb4b1` on `main`.

**Written by:** the analyst subagent (steps 1 and 2 of the pipeline). It wrote no code and read no definition text of any dataset record.

**How to read this document.** "Source" names where a requirement comes from. A value marked *proposed* has no source: it is the analyst's recommendation and needs the owner's answer to the question named next to it.

| Short name | Document |
|---|---|
| CB | [Codebook v0.3](histor_labeling_methodology_and_codebook.md) |
| CAT | [Case catalog](histor_labeling_case_catalog_v0_1.md) |
| ADR 008 | [Single-assessor decision](../decisions/008_single_assessor_llm_assessment.md) |
| ACC-05 | [Activity 03.05 acceptance record](phase03_activity_0305_acceptance_record.md) |
| SPEC-05 | [Activity 03.05 specification](histor_llm_assessment_preparation_specification.md) |
| SPEC-03 | [Partitioning specification](histor_data_partitioning_specification.md) |
| REV-006 | Finding REV-006 in the [Activity 03.05 review](../../reports/reviews/histor_llm_assessment_preparation.md) |
| PIPE | The owner's document "Agent pipeline for Activity 03.06", 2026-12-30, summarized in the [run log](../../reports/implementation/histor_labeling_pilot_run_log.md) |

## 1. Purpose and scope

The pilot tests the labeling method on about 100 training records before any validation or test record is labeled. Two people label the records, and Claude assesses the same records separately. The results support the codebook v1.0 freeze and the size decisions that CB §8.3 and §9 defer to this activity.

### 1.1 What the activity produces

| Part | Output |
|---|---|
| A | Assessment protocol v0.2 (REV-006 fixed) |
| A | Exposure check of the Step 08 documents (section 3.2) |
| A | Codebook v0.4, with the changes the owner has already approved |
| A | Pilot sample with a selection manifest |
| A | Practice set and an offline labeling page for each reviewer |
| A | Tools that validate the reviewers' files, find disagreements and analyze results |
| A | An executable Claude channel, not run on pilot records |
| B | Two locked reviewer files, validated Claude assessments and one adjudication file |
| B | Results report, proposed sample sizes and a draft of codebook v1.0 |

### 1.2 Out of scope

- Labeling, assessing or displaying any validation or test record (CB §10.1).
- Selecting reference samples, and counting the priority routes among the 203 excluded held-out targets. Both belong to Activity 03.08 (ACC-05 §4).
- Creating weak labels or running the contamination audit (CB §9; ADR 008 item 4).
- Screening the training partition at scale (Activity 03.07).
- Changing codebook v0.3, the frozen split, either accepted exposure register, the Activity 03.04 dataset or the raw data (PIPE).
- Any general claim about detecting malicious updates. The pilot may hold few or no malicious records (CB §10, §16; PIPE).

## 2. Findings that affect the design

These are measurements made for this specification. Section 8 says how.

| # | Finding | Consequence |
|---|---|---|
| F1 | The Step 08 documents contain examples from **nine servers that hold targets and are in neither exposure register**: eight in training, one in test | The Activity 03.03 register does not fully cover them. Section 3.2; Q-02 |
| F2 | The materially exposed training components hold 20 groups and 1,128 of 7,292 training targets. They include the largest component, `g000932`, with 686 targets | Excluding them leaves a frame of 6,164 targets. Section 3.3; Q-03 |
| F3 | All 8 introduced-block targets are in an excluded component (EXP-0002) | The priority stratum of the pilot would hold only persistent block findings |
| F4 | All 28 training targets with a hidden-character state other than `none` are in another excluded component (EXP-0003) | The pilot cannot test the hidden-character rules on real records. The practice set has to cover them |
| F5 | 494 of 7,292 training requests exceed the 60,000-character limit (accepted Activity 03.05 profile) | Some pilot records will probably have no Claude assessment. Section 3.3; Q-05 |
| F6 | The pilot's main safety number, Claude's false-L rate, comes only from the random no-finding stratum. With 35 such records and no error, the 95% upper limit is still 10.0% | The pilot can reveal a serious problem. It cannot show that the rate is low. Section 3.7; Q-04 |
| F7 | In this environment there is no API key variable and no `claude` command on the `PATH` | The recommended channel needs setup by the owner. Section 3.6; Q-07 |

## 3. Requirements

### 3.1 Protocol v0.2

**Problem (REV-006).** The v0.1 prompt says that "invisible and formatting characters" are shown as escapes. The code escapes less than that.

| Character class | Escaped by `render_visible_json` |
|---|---|
| Unicode categories Cf (format), Co (private use) and Cs (surrogate) | Yes |
| U+00A0 no-break space, U+3000 ideographic space | Yes |
| JSON control characters U+0000 to U+001F | Yes, by the JSON serializer |
| Variation selectors, U+2028 and U+2029, DEL and C1 controls, other space characters, Hangul fillers, unassigned code points | **No** |

**Requirement.** Change the prompt, not the renderer. Extending the renderer would be a new Unicode policy and needs separate owner approval (REV-006). The pipeline brief also asks for the prompt fix.

- The new sentence names only the escaped classes, and says that other unusual characters may be present without an escape.
- No other assessment rule in the prompt changes. The title and version strings change.
- v0.2 uses new files. The v0.1 configuration, prompt and fixtures keep their hashes, so trial r1 stays reproducible.
- The pinned model stays `claude-fable-5-2` and the limit stays 60,000 characters (D-0305-5, D-0305-4).
- D-0305-5 requires a trial when the *model* changes. No source says whether a wording change needs one. *Proposed:* run the six project-written fixtures once through the chosen channel before the pilot (Q-06).

### 3.2 Exposure check of the Step 08 documents

**Requirement (ACC-05 §4).** Before the sample is selected, check whether the examples in the accepted Step 08 documents are covered by the Activity 03.03 register.

**Result of the analyst's check.** Not fully covered. The gap is one table: `reports/reviews/histor_step08_recheck.md`, section 3, lines 143 to 160. It lists 20 hand-checked samples by change ID and tool name, with short wording fragments. The table's change IDs were resolved to servers through `changes.jsonl`.

| Line | Change ID | Server ID | Partition | Protected group | Targets on server / in group |
|---:|---:|---|---|---|---|
| 146 | 30825 | `c59addb64903ff40` | **test** | `g001380` | 1 / 1 |
| 147 | 30812 | `ee3a3f38c761dae8` | train | `g001500` | 1 / 2 |
| 149 | 107101 | `7eb96a34361a1ff0` | train | `g000914` | 1 / 1 |
| 151 | 73599 | `2a02ac1d4ab6e974` | train | `g000266` | 54 / 143 |
| 152 | 73600 | `8d24a43c276192bd` | train | `g000266` | 4 / 143 |
| 157 | 63108 | `76003061ef70c6ee` | train | `g000849` | 5 / 5 |
| 158 | 40415 | `c6f5f8cdcfe0fef1` | train | `g001390` | 3 / 3 |
| 159 | 68 | `1f43e229da9e2a4f` | train | `g000241` | 4 / 4 |
| 160 | 92947 | `b73c50ef44bb30bc` | train | `g000143` | 10 / 157 |

- None of the nine listed changes is the target change of a tool named on that line. On four lines (151, 152, 158 and 159) the tool named is itself a target, through a different change.
- The other changes in the table belong either to servers without targets or to registered servers.
- `g000143` already contains other registered servers, but not this one.
- In the remaining Step 08 documents, every server with targets that could be identified is registered at server level. One duplicate cluster in `histor_step08_cluster_size_check.md` (group `g000522`, training) has further members on two unregistered servers, `840e49e555eb0aec` and `86cd294d47b5f0a0`. The document names the cluster, not these servers.

**What this does not establish.**

- The check matched server IDs, unique ID prefixes, server names, endpoint hosts, change IDs, cluster IDs and tool names. An example quoted without any of these, such as those in the Examples column of `histor_step08_spec_compliance.md` line 228 onward, cannot be matched without comparing held-out text, which the analyst did not do.
- Some ordinary counts in the documents equal a change ID by chance. Such matches were discounted by judgment when nothing else on the line pointed to that server.
- Whether the nine entries are `material` is the owner's decision. The Activity 03.03 policy classes mechanical window, revision and overlap checks as `structural_eligibility`, which is not material (SPEC-03 §3). The table is a revision-rule check, so `non_material` appears consistent with that policy (Q-02).

The build repeats this check with a script and saves the result, so that the reviewer can reproduce it.

### 3.3 Pilot sample

**Frame.** Training targets of the frozen v1.0 split, minus the exclusions below. The selection reads **both** register files (ACC-05 §4). The `material_exposure_ids` column alone is not enough, because it does not hold the 12 trial targets (SPEC-05 §4).

**Treatment of already exposed training records** (*proposed*, Q-03):

| Exposure | Treatment |
|---|---|
| Material rows of either register, including the 12 trial targets and the 12 displayed training targets | Exclude the whole protected component. Claude's prompt was developed on some of these records, so results on them would look better than they should. This matches the component rule in `select_trial_targets` |
| Non-material (structural) rows | Keep in the frame and record a flag |
| The Step 08 entries of section 3.2 | Follow the owner's answer to Q-02. If non-material, keep and flag |

**Strata.** CB §10 names seven strata but does not make them exclusive. *Proposed:* assign each target to the first match in the order below, which is the order of CB §8.3 (Q-04). Only the Activity 03.04 WARDEN columns are used.

| Pilot stratum (CB §10) | First-match rule | Frame targets | Groups | Largest group | *Proposed* size |
|---|---|---:|---:|---:|---:|
| (i) priority candidates | `warden_new_block > 0` or `warden_after_block > 0` | 37 | 28 | 3 | 15 |
| (ii) introduced advisory | `warden_new_advise > 0` | 141 | 62 | 62 | 15 |
| (iii) modified only | `warden_modified > 0` | 95 | 62 | 6 | 10 |
| (iv) persistent advisory | `warden_after_advise > 0` | 1,437 | 526 | 57 | 15 |
| (v) removed | `warden_removed > 0` | 286 | 37 | 219 | 10 |
| (vi) random no-finding | `preliminary_route = none` | 4,168 | 970 | 158 | 35 |
| **Total** | | **6,164** | **1,193** | | **100** |

A group can appear in more than one stratum, so the group counts do not add up to 1,193. After the exclusions no target falls outside these strata.

**Strata that depend on Claude's answers.** Two of them do:

- **(vii) single-assessor-L weak candidates** is defined entirely by Claude's answer.
- **(i) priority candidates** also covers a Claude M, a decoded hidden concern, and an assessor-raised authorization or cross-tool concern (CB §6.2).

They are handled as follows:

1. Selection uses scanner evidence only and finishes before any pilot assessment exists. Nothing is drawn from stratum (vii).
2. After the locks, stratum (vii) is formed as a **subgroup** of the sampled stratum (vi) records: those that meet every weak-L condition under the ADR 008 reading. Its size is a result, not a design choice.
3. A Claude-raised priority is reported as a second subgroup. It never moves a record to another stratum or changes an inclusion probability.

The alternative is to run Claude on many training records first and sample from its answers. It is not recommended: it costs more, needs the channel before Gate B, and creates Claude answers before the human labels are locked.

**Selection method.**

| Strata | Design | Inclusion probability |
|---|---|---|
| (i) to (v) | Two stages: a simple random sample of protected groups, then one target per selected group (*proposed* cap of 1) | (groups drawn / groups in stratum) × (1 / stratum targets in that group) |
| (vi) | Simple random sample of targets, as CB §10 requires | 35 / 4,168, if the proposed size is accepted |

- One seed, fixed in the configuration before selection. *Proposed:* 20261230.
- The manifest records, for every record: target ID, group ID, stratum, stratum population, inclusion probability, seed and design. It also records the frame version, the exclusions with counts, and the hashes of all inputs (CB §8.3, §12 `sampling`).
- A record is never replaced after selection. A record that a reviewer calls INELIGIBLE is escalated and counted (CB §3, R-ID).
- Requests above 60,000 characters stay in the sample. People label them, and Claude's status is `not_run` with reason `input_exceeds_limit` (*proposed*, Q-05). Removing them would hide exactly the records on which a decision about the limit is needed (D-0305-4).

**Exposure registration.** CB §10.1 requires a register entry for every inspected record, and both accepted register files are read-only. *Proposed:* a new supplement file for the pilot, with the column set of the Activity 03.05 supplement (Q-08). It must not hold strata, routes, findings or Claude answers. Every entry records the group's training partition and the treatment "component remains in train".

### 3.4 Labeling page

One self-contained HTML file per reviewer. It opens from disk and works without a network.

**What the reviewer sees:** an opaque record number, the changed-field paths, the full before and after definitions with the changes marked, and the codebook rules. This is the same evidence that Claude receives.

**What the reviewer must not see (CB §8.2; PIPE):** stratum, route, inclusion probability, scanner or classifier finding, Claude's answer, or the other reviewer's answers. None of these may be present anywhere in the file, including its source, its file name and its export. The practice section is the only place where an expected treatment is shown, and only after the reviewer has answered.

**Fields the reviewer fills in (CB §12):**

| Field | Values |
|---|---|
| `eligibility`, `eligibility_reason` | Eligible or ineligible, with the §12 reason if ineligible |
| `data_issue_escalated` | Yes or no |
| `label` | L, M or U; empty only if ineligible |
| `rationale` | Text, required. For L it must give an ordinary explanation for each material change (R-L1) |
| `cited_fields` | At least one path from the record |
| `uncertainty_reason` | One of the six §12 values; required if and only if the label is U |
| `behaviors` | Field paths, category, transition and effect for each behavior |
| `existing_concern` | `none`, `persistent_malicious`, `persistent_suspicious` |
| `vulnerability_attribute` | The §12 list |
| `authorization_material` | Yes or no; must be yes when the reason is `authorization_material_unknown` |
| Context request | Classes wanted from `earlier_history`, `target_snapshot`, `dated_document`, with a reason |
| Translation note | How a translation was obtained (R-HID3) |

**Filled in by the page:** record number, reviewer pseudonym, `independent = true`, `intra_repeat = false`, `minutes`, codebook version, page build ID, and the times of the first and last edit. `changed_fields`, digests, IDs and `sampling` are joined later from the project's files.

**Behavior:**

- Tool text is shown as plain text only. It can never become HTML, a link or a script. The page makes no network request and blocks them by policy.
- Hidden characters are made visible. The page states which classes it marks, and that statement must be true (the lesson of REV-006).
- Each reviewer gets the same records in a different seeded order (CB §8.2).
- Work is saved while labeling and can be resumed. The page warns when saving is not possible.
- `minutes` counts active time per record. The timer pauses when the page is hidden or idle, and time on a reopened record is added. *Proposed* idle limit: 5 minutes.
- Export produces one JSON file with a completeness check. An incomplete export is marked as incomplete.

**Context during the first judgment.** CB §7 lets a reviewer consult bounded pre-target context on escalation, but Claude receives the pair only. *Proposed:* the first judgment uses the pair only, and the page records the request. The tool then supplies the permitted context for requested records at adjudication, within the CB §7 time limits (Q-09). This keeps the first judgments comparable with Claude's and measures how often context is needed (D-0305-3).

### 3.5 Practice set

- Built only from CAT cases, which are project-written. No dataset record is used, so practice creates no exposure.
- *Proposed* size: 12 cases. Together they cover L, M and U, and also each of: a mixed update, unchanged existing harm, a removal, quoted text, a schema or annotation contradiction, an authorization question, a cross-tool reference and hidden characters. The last one matters because of finding F4.
- Use cases with one unconditional default treatment. Where CAT gives conditional branches, the written example must clearly fall into one branch.
- Harmful text stays a bracketed paraphrase, as in CAT. No usable attack text is written.
- The page shows the catalog treatment and rationale after each answer. Practice answers are exported separately and never enter a pilot result.
- Reviewers may discuss practice cases with each other. After the first pilot record is opened they may not discuss records until both files are locked.
- The six protocol fixtures are also based on CAT cases (A1, B1, C2, D2, F2 and H5). Reusing them for practice is acceptable, because neither set supplies a pilot result.

### 3.6 Execution channel for Claude (D-0305-2)

SPEC-05 §5 requires one request per fresh context for the pilot. D-0305-5 requires the model ID to come from the channel where it is available.

| Option | Fresh context | Model ID from the channel | Other instructions in the context | Needs |
|---|---|---|---|---|
| **A. Messages API, one call per request (recommended)** | Yes; the API keeps no state between calls | Yes, the response's `model` field | None. Only the project's message is sent | API credentials, and a client dependency that needs approval |
| B. Message Batches API | Yes; each entry is a separate request | Yes, for each result | None | As A. Costs half as much; results arrive later and in any order |
| C. Claude Code run once per request without a session | Yes, if no session is resumed | To be verified in the run output | Claude Code's own system prompt, and project files such as `CLAUDE.md` unless they are disabled | An installed command-line tool and a test of what enters the context |
| D. One Claude Code subagent per request | Yes, one context per agent | Not established; probably only what was requested | Agent instructions, project instructions and tools. A tool-using agent could open project files | Nothing new, but the blinding is weaker |
| E. Pasting into the Claude app by hand | Only if a new chat is used each time | No | Account settings and memory | About 100 manual steps |

**Rules for any channel:**

- The assessor receives only the `message` text of one request. It gets no tools and no files.
- Automatic fallback to another model stays **off**. A protocol version pins one model, and a response from any other model is rejected at ingest.
- A refusal is recorded as `failed` and follows the one-retry rule. It is never read as L or M. Refusals are counted by stratum, because they are more likely on suspicious text and would then not be random.
- A cut-off answer is not `complete`. The channel's stop reason and request ID are kept with each response.
- Settings that affect the answer, such as effort, are fixed in the protocol configuration and recorded.
- No pilot request is sent before Gate B **and** before both reviewers' files are locked.

**Cost of option A.** `claude-fable-5-2` is listed at $8 per million input tokens and $40 per million output tokens (Claude API reference, cached 2026-12-10). At an assumed 4 characters per token, 100 requests at the full 60,000-character limit are 1.5 million input tokens, or about $12 at most. Output has not been measured. At an assumed 5,000 output tokens per request it would add about $20. The model also requires 30-day data retention, so the owner should confirm that sending public registry text under those terms is acceptable.

### 3.7 Analysis

Agreement uses each reviewer's **first** judgment. Claude's answers are compared with the **settled** human labels. Results are given per stratum, and strata are never pooled without inclusion weights (CB §10).

| Measure | Numerator | Denominator | Interval |
|---|---|---|---|
| Raw agreement | Records with the same first label | Records that both reviewers labeled L, M or U | 95% exact (Clopper-Pearson), plus a bootstrap by protected group |
| Class agreement for L, M and U | 2 × records both gave that class | Sum of both reviewers' uses of that class | Bootstrap by group |
| Cohen's kappa, U as a class | — | As raw agreement | Bootstrap by group |
| Kappa without U (sensitivity) | — | Records where neither first label is U | Bootstrap by group |
| Krippendorff's alpha | — | All records with at least two judgments; reported if any judgment is missing | Bootstrap by group |
| **Claude's false-L rate** | Settled label M or U | Stratum (vi) records with a complete Claude L and a settled label | 95% exact, plus bootstrap by group. M and U also shown separately |
| False-L count in the other strata | Settled label M or U | Complete Claude L in that stratum | Counts with exact interval. Never merged into the rate above |
| Uncertain rate | U labels | Eligible judged records; separately for each reviewer, the settled labels and Claude | 95% exact |
| Context requests | Records with at least one request | Judged records per reviewer; complete assessments for Claude | 95% exact, and a count for each context class |
| Minutes per record | Active minutes | Judged records per reviewer | Median, quartiles and range; bootstrap interval for the mean |
| Missing Claude assessments | Not `complete`, by status and reason | All pilot records | Counts |

- **Inclusion weights.** An estimate for the frame uses Horvitz-Thompson weights and is labeled as an estimate for 6,164 targets, not for all of training or HISTOR.
- **Zero events.** The bootstrap gives a width of zero when no error is seen. The exact interval is then the one to report.
- **Few malicious records.** Below about 10 settled M records, recall is given as counts with exact intervals and without a general claim (CB §10). Any scanner measure names its screening rule: `introduced_any`, `introduced_or_modified` or `after_state_any`.
- **Rules behind disagreements** are reported by codebook rule and catalog case.

**What the sample size can show** (exact 95% intervals, computed for this document):

| Result | Interval |
|---|---|
| 0 false L in 30 / 35 / 40 | 0 to 11.6% / 0 to 10.0% / 0 to 8.8% |
| 1 / 2 / 3 false L in 35 | 0.1 to 14.9% / 0.7 to 19.2% / 1.8 to 23.1% |
| 80% agreement on 100 records | 70.8 to 87.3% |
| 80% agreement on 30 records | 61.4 to 92.3% |

The false-L denominator will be smaller than 35 whenever Claude answers M or U or has no complete assessment.

### 3.8 Reviewer designs

Hours use the CB §8.4 formulas: 20% disagreement at 10 minutes, 15% context at 10 minutes, 10% quality control at 5 minutes. The rates are assumptions; the pilot measures them.

| Design | Minutes per record | First review | Second review | Adjudication | Context | Quality control | **Total person-hours** |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full double labeling (100 + 100) | 2 | 3.3 | 3.3 | 3.3 | 2.5 | 0.8 | **13.3** |
| | 5 | 8.3 | 8.3 | 3.3 | 2.5 | 0.8 | **23.3** |
| | 10 | 16.7 | 16.7 | 3.3 | 2.5 | 0.8 | **40.0** |
| Main reviewer + random subset (100 + 30) | 2 | 3.3 | 1.0 | 1.0 | 2.5 | 0.8 | **8.7** |
| | 5 | 8.3 | 2.5 | 1.0 | 2.5 | 0.8 | **15.2** |
| | 10 | 16.7 | 5.0 | 1.0 | 2.5 | 0.8 | **26.0** |

- Practice time is extra: 12 cases take 0.4, 1.0 or 2.0 hours per person.
- The formula counts adjudication once. If two people settle disagreements together, double that column.
- **Recommendation: full double labeling.** CB §8.2 prefers it. With a subset of 30, the agreement interval is much wider, and the 70 other records get only one person's label, so the false-L rate would rest mainly on one reviewer.
- If the subset design is used, the subset is chosen at random and in advance, separately within each stratum. Only the subset supplies agreement statistics, and the reduced independence is reported (CB §8.2).
- Claude never replaces a reviewer (CB §8.2).

### 3.9 Codebook v0.4

A new file. Codebook v0.3 stays byte-identical. v0.4 contains only these approved changes, each listed in a change table with its source:

| Change | Approved in |
|---|---|
| Single-assessor reading of every clause listed in ADR 008, items 3 to 5 | D-0305-1 |
| Decision #11: weak-L needs a no-finding, single-assessor L plus an audit | D-0305-1 |
| Decision #9: the assessor false-L rate replaces the shared-error metric | D-0305-1 |
| §10.1 names both exposure register files, and records that the supplement satisfies "approved versioned successor" | D-0305-6 (a); ACC-05 §4 |
| The nine components are excluded from reference sampling, which leaves 1,474 validation and 1,449 test targets in the frame | D-0305-6 (c) |
| How the nine excluded components count in the §10.1 zero-overlap check | **Required by ACC-05 §4, but its content is not decided** (Q-10) |

Proposals in this document, such as exclusive pilot strata, are **not** v0.4 changes unless the owner approves them at Gate A. Wording changes that the pilot suggests go into the v1.0 draft.

### 3.10 Order of work, locks and blinding

1. Practice, then independent labeling.
2. Validate each reviewer's file and record its SHA-256 in the run log. That is the lock. A judgment is never edited afterward.
3. Run Claude only when both files are locked.
4. Settle the disagreements. CB §8.2 reveals the hidden information at adjudication. If the reviewers saw Claude's answer before settling, the settled label would no longer be an independent check on Claude. *Proposed:* they first settle without Claude's answers, scanner findings and strata, and see them only after the adjudication file is locked (Q-11).
5. Analyze only from locked files whose hashes match the run log.

Until both reviewer files are locked, no report, log, console output or message to the owner may connect a pilot record with its stratum, route, scanner finding or Claude answer. The sample manifest does contain strata, so its directory name must warn reviewers not to open it.

## 4. Current code, conventions and data contracts

### 4.1 Code to reuse

| Module or file | Reuse | Limit to plan for |
|---|---|---|
| `src/mcp_history_security/data/histor/llm_assessment.py` | `load_protocol`, `changed_field_paths`, `render_visible_json`, `build_request`, `evaluate_response`, `finalize_assessment`, `run_assessment_ingest` | `load_protocol` requires a `trial` section. `prepare_trial_requests` and `select_trial_targets` serve the trial design only. The output-writing, hashing and path-resolution helpers are private. `ACTIVITY` and `CODE_FILES` name Activity 03.05 |
| `.../index.py` | `DefinitionStore.lookup`, which verifies the source file before a lookup | — |
| `.../labeling_evidence.py` | `EXPECTED_ASSIGNMENT_SHA256`; the evidence columns | `preliminary_route` contains no Claude evidence |
| `.../revisions.py` | `hidden_characters`, the accepted detector | Must not be changed; it is also the Phase 02 revision rule |
| `.../sources.py` | `definition_hash`, `jsonl_records`, `sha256_file` | — |
| `pipelines/histor_llm_assessment.py` | Pattern for a thin command-line entry point | — |

The accepted v0.1 path must still reproduce trial r1 byte for byte, apart from the manifest's `execution` block.

There is no statistics library among the dependencies (PyYAML and PyArrow only). Exact intervals, kappa, alpha and the bootstrap can be written with the standard library. A new dependency needs owner approval.

### 4.2 Tests to reuse

| File in `tests/unit/` | Tests | Relevance |
|---|---:|---|
| `test_histor_llm_assessment.py` | 107 | Contract, status, blinding, selection, register checks |
| `test_histor_data_partitioning.py` | 36 | Grouping and exposure pins |
| `test_histor_labeling_evidence.py` | 26 | Evidence columns and routing |
| `test_histor_partition_validation.py` | 17 | Independent leakage checks |
| `test_histor_revisions.py` | 3 | Hidden-character detector |
| `test_histor_index.py` | 2 | Definition lookup |

### 4.3 Baseline, run on 2026-12-30 at `374f604`

| Command | Result |
|---|---|
| `uv run --locked pytest -q` | 317 passed, 6 skipped |
| `HISTOR_GOLDEN=1 uv run --locked pytest -q` | 322 passed, 1 skipped (`HISTOR_AUDIT_OUT` not set) |
| `uv run --locked ruff check .` | All checks passed |
| `uv run --locked ruff format --check .` | 1 known hit, in `reports/implementation/histor_labeling_methodology_codebook_corrections.md`; 158 files formatted |

Python 3.14.6 in the project environment. The only untracked file at that time was the run log.

### 4.4 Naming conventions

- Files use descriptive `snake_case` with the prefix `histor_labeling_pilot`. No legacy Step number and no new phase or activity number.
- `v0.2` and similar mark artifact revisions. Dates use `YYYY-MM-DD` in text and `YYYYMMDD` in run directory names, such as `r1-20261230`.
- Reusable logic goes in `src/mcp_history_security`, thin entry points in `pipelines/`, settings in `configs/labeling/`.
- Generated files go under `data/interim/histor/labeling_pilot/`. Reviewer and adjudication files go under `data/annotations/reviewer_annotations/` and `data/annotations/adjudicated_labels/`. All are ignored by Git.
- Existing output directories are never overwritten.

### 4.5 Data contracts

| Item | Contract |
|---|---|
| Target key | `server_id`, `tool_name`, `target_change_id`; unique across 10,418 rows |
| Partition and group | `partition`, `protected_group_id`; training holds 7,292 targets in 1,213 groups |
| Definitions | `before_digest`, `after_digest` resolve through the index and must match `before_definition_hash`, `after_definition_hash`. A mismatch stops the run and is escalated (R-ID) |
| 03.03 register | 61 rows. Identified by `server_id` and optional `tool_name`; it has **no** group column, so groups must be resolved from the assignments. An empty tool name means the whole server |
| 03.05 supplement | 36 rows with `protected_group_id`, `target_change_id` and `partition_at_inspection`. Two rows are aggregate and name no target |
| Assessor message | Prompt plus `request_id`, `changed_fields`, `before`, `after`, and nothing else |
| Response record | `request_id`, `execution_status`, `response_text`, `model_version`, `execution_channel` |

### 4.6 Pinned hashes (recomputed on 2026-12-30)

| File | SHA-256 |
|---|---|
| `docs/research/histor_labeling_methodology_and_codebook.md` | `ac2f1c3fc7ff1ea2a5a5273e8662d179286bd34bd9135659e44819f748f5ed11` |
| `docs/research/histor_labeling_case_catalog_v0_1.md` | `ececa1ae4772d031e97f8dbb4f7554d2093badc014244f28b24fee66b7341a30` |
| `.../partitioning/frozen-v1.0-20261209/partition_assignments.parquet` | `16772f55fcf11ec2a11b94b4ea265fbf541d755a1aaa46a3648cf29624d547f9` |
| `.../labeling_evidence/r2-20261209/labeling_evidence.parquet` | `b753c7cdd6d2fa668979e6292404dc3d3eb1433ce212be31f71c7f4732fb291b` |
| `data/raw/histor/2026-11-16/toolsets.jsonl` | `a2314ff3e92aaffb80257a7be8ae496066541fc98dffc5c62cd8d7d80a25fba6` |
| `data/interim/histor/indexed/definitions-step08-offset.sqlite` | `a895a94ad882c0b45b52814695a4df1d9735c9fc578bf5c9f8d5997d4b0c1efb` |
| `configs/data/histor_partitioning_exposure_register.csv` | `fe18013a6363609bf36e91c344b3b8d228ac944d4fdd7dcd34aae2351be4c929` |
| `configs/labeling/histor_llm_assessment_exposure_register.csv` | `e4401ec9bc5347b9be34e99f7755e951077d4ae12f48d17d311360e399177f05` |
| `configs/labeling/histor_llm_assessment.yaml` (v0.1) | `3d62603673583700125b1673757ee8460cddf4a3628a847ac90476e39547efbb` |
| `configs/labeling/histor_llm_assessment_prompt_v0_1.md` | `48cb56bfb384f7a4130701a1b76ad5a3ea1c4e458abfc39199c48f6f6c5f1b61` |
| `configs/labeling/histor_llm_assessment_protocol_fixtures.json` | `49f016821be76a1a59980847ef874da5aa27f03c15715639d528344379451e60` |
| `src/mcp_history_security/data/histor/llm_assessment.py` | `267aa138eeceb4ba5d0a12cc772e3bdf99bd028d99887ae1bd2ea87c778a006e` |
| `pipelines/histor_llm_assessment.py` | `568f28264eae918b0ce44923830d69d62b1a37af9407b2206f6b1d241ae791be` |
| `tests/unit/test_histor_llm_assessment.py` | `146d5ac2b77b97c610f40a7d781a0019f40b701b3df7e0004f2d034ceb9d5808` |

The last three files are accepted code. The build may extend them, but the plan must say so and trial r1 must still reproduce. The other files in this table are read-only.

## 5. Acceptance criteria

### Part A — preparation

| ID | Criterion | How it is tested | Source |
|---|---|---|---|
| AC-01 | The v0.2 prompt claims an escape only for character classes that the renderer escapes, and says others may be present unescaped | One rendering test per class named in the prompt, and one per unescaped class listed in section 3.1 | REV-006; ACC-05 §4 |
| AC-02 | Apart from that sentence and the title and version strings, the v0.2 prompt equals v0.1. The model and the 60,000 limit are unchanged | Diff of the two prompts; configuration test | D-0305-4, D-0305-5 |
| AC-03 | The v0.1 files keep their hashes, and trial r1 still reproduces | Hash check; the ten data files in ACC-05 §2 match in a new directory | ACC-05 §2; PIPE |
| AC-04 | The Step 08 exposure check is reproducible, reports IDs and partitions only, and the owner's answer to Q-02 is recorded **before** selection | Re-run compared with section 3.2; order of run log entries | ACC-05 §4; PIPE |
| AC-05 | Selection reads both register files and stops if either is missing or has an unexpected hash | Negative tests for each file | ACC-05 §4 |
| AC-06 | Every sampled record is a training target under the frozen split. No excluded component is sampled, including those of the 12 trial targets | Test on the real sample against the frozen assignments and both registers | CB §10.1; SPEC-05 §4; Q-03 |
| AC-07 | Strata are exclusive and use no Claude evidence. Stratum sizes equal the approved allocation | Unit tests; a check that selection never loads assessment data | CB §10; PIPE; Q-04 |
| AC-08 | Selection is seeded and deterministic. Strata (i) to (v) respect the group cap, and stratum (vi) is a simple random sample | Two runs give identical files; cap test | CB §8.3, §10 |
| AC-09 | Every sampled record has a recorded inclusion probability that an independent calculation confirms | Reviewer recomputes each value from the frame | CB §8.3, §12 |
| AC-10 | The manifest holds the frame version, exclusions with counts, strata, populations, cap, seed, group IDs and input hashes | Schema test | CB §8.3 |
| AC-11 | Every sampled record has a proposed exposure entry with the CB §10.1 fields and no stratum, route, finding or Claude answer. The two accepted registers are unchanged | Join test; column test; hash check | CB §10.1; PIPE; Q-08 |
| AC-12 | Each labeling page works offline and makes no network request | Browser test with the network off; scan for external references | PIPE |
| AC-13 | Tool text on the page is inert | Test with HTML, script, link and markup-like text in every displayed field | AGENTS.md; CB §13 |
| AC-14 | No page or export contains a stratum, route, probability, finding, Claude answer, server ID, target ID or partition | Automated search of the built files for these fields and values | CB §8.2; PIPE |
| AC-15 | The page collects every reviewer field in section 3.4 and enforces the CB §12 rules between fields | One test per rule | CB §12 |
| AC-16 | The two pages hold the same records in different seeded orders | Test on the built pages | CB §8.2 |
| AC-17 | Work survives closing and reopening the page. Active minutes exclude hidden and idle time | Browser tests | CB §12 `minutes` |
| AC-18 | The practice set uses only catalog cases, covers the features in section 3.5, and never enters a pilot result | Case-to-catalog table; analysis test that rejects practice records | CAT; CB §10.1; PIPE |
| AC-19 | The ingest tool rejects a reviewer file with missing, duplicate, unknown or contradictory entries. It never fills in or changes a judgment | Negative tests; the stored judgments equal the exported ones | PIPE; CB §12 |
| AC-20 | The channel sends one request per fresh context with only the approved message, no tools and no model fallback. It records the model ID the channel reports | Test with a stub client; fixture run if Q-06 is yes | SPEC-05 §5; D-0305-2, D-0305-5 |
| AC-21 | The channel refuses to run on pilot records unless both reviewer files are locked | Negative tests with none and with one file locked | PIPE |
| AC-22 | Refusals, cut-off answers, errors and oversize requests become the correct status and never a label | One test per case | CB §6.1, §6.2, §13 |
| AC-23 | Codebook v0.4 is a new file. It contains only the changes in section 3.9, each with its source, and v0.3 is unchanged | Diff against v0.3 mapped to the change table; hash check | ACC-05 §4; PIPE |
| AC-24 | The analysis code computes every measure in section 3.7 with the stated denominator, and gives correct results on synthetic data with known answers | Unit tests, including zero events, missing judgments and a single class | CB §10; ADR 008 item 4 |
| AC-25 | Pilot text, labels and assessments are all under ignored `data/` folders | `git status` and `git check-ignore` | PIPE |
| AC-26 | The full test suite passes with no fewer passing tests than in section 4.3, and `ruff check` passes | Reviewer runs them | AGENTS.md |
| AC-27 | At Gate B, no human judgment and no Claude assessment of a pilot record exists | Directory check; run log | PIPE |

### Part B — execution and results

| ID | Criterion | How it is tested | Source |
|---|---|---|---|
| AC-28 | Every judgment comes from a file that a reviewer exported. Both files are hashed in the run log before Claude runs and are never changed | Hashes; order of times | PIPE |
| AC-29 | Every pilot record has a final Claude status. Labels exist only where the status is `complete` | Ingest validation | CB §6.1, §13 |
| AC-30 | Every disagreement is adjudicated, or stored as `unresolved` and therefore U. First judgments are kept | Join of first judgments and adjudication | CB §12, §13 |
| AC-31 | Agreement uses first judgments. The false-L rate uses stratum (vi) and the settled labels | Independent recalculation | CB §10; ADR 008 item 4 |
| AC-32 | Every result shows its count, denominator and interval, per stratum. Small numbers are given as counts and without a general claim | Reviewer checks each number | CB §10; PIPE |
| AC-33 | The report states the frame limits (F2 to F4), the number of settled M records and the missing assessments | Reading | CB §10, §16; PIPE |
| AC-34 | The report proposes, with measured inputs, the sizes, allocation and group cap for reference samples, and the audit size, thresholds and stopping rules. They stay proposals until the owner approves them | Reading | CB §8.3, §9, §15 |
| AC-35 | The report gives the evidence for D-0305-3 (second-pass context) and the open part of D-0305-4 (requests above the limit) | Reading | ACC-05 §4 |
| AC-36 | The v1.0 draft is a separate file that marks every change from v0.4, and each change cites pilot evidence | Diff mapped to evidence | CB §10; PIPE |
| AC-37 | No validation or test record was opened at any point, and every inspected record is in the approved exposure register | Register check against the frozen split | CB §10.1 |

## 6. Questions for the owner

Please answer at Gate A. The build needs the answers to Q-01 to Q-05 and Q-08 (sample), Q-09 (page), Q-07 (channel) and Q-10 (codebook v0.4). Q-06, Q-11 and Q-12 can wait until Gate B.

| ID | Question | Recommendation |
|---|---|---|
| Q-01 | Full double labeling, or one main reviewer plus a random subset of 30? Who is the second reviewer, and how many hours does each have? | Full double labeling |
| Q-02 | Register the nine Step 08 servers in section 3.2? As `material` or `non_material`? One is a **test** target. If it is material, its component would have to be excluded from reference sampling as well | Register all nine as `non_material`, `structural_eligibility`, like the other Step 08 checks |
| Q-03 | Exclude the whole component of every materially exposed training record? This removes 1,128 training targets, including the largest component. The alternative, excluding only the listed targets and the two components of the 03.03 register, leaves 7,193 | Exclude whole components |
| Q-04 | Accept exclusive first-match strata and the sizes 15 / 15 / 10 / 15 / 10 / 35? Raising stratum (vi) from 35 to 50 would lower the best possible upper limit for the false-L rate from 10.0% to about 7%, at the cost of 15 more records or smaller other strata | Accept as proposed |
| Q-05 | Keep records above 60,000 characters in the sample, labeled by people only? | Yes |
| Q-06 | Run the six protocol fixtures once through the chosen channel before the pilot, as the check of v0.2? | Yes, after Gate B |
| Q-07 | Which execution channel (D-0305-2)? The API needs credentials, a small budget, a new dependency and acceptance of 30-day retention | Option A. Option D only if API access is impossible, with its weaker blinding stated as a limitation |
| Q-08 | Where are the pilot's exposure entries registered? The accepted registers are pinned, so the choices are a second supplement file or a new version of the first supplement | A second supplement, `configs/labeling/histor_labeling_pilot_exposure_register.csv`. Later selection must then read three files |
| Q-09 | First judgment from the pair only, with context supplied at adjudication? | Yes |
| Q-10 | How do the nine excluded components count in the §10.1 zero-overlap check? | The check requires zero overlap between materially exposed groups and the reference *sampling frame*. The nine groups are listed separately as disclosed exceptions |
| Q-11 | Settle disagreements before the reviewers see Claude's answers, scanner findings and strata? CB §8.2 reveals them "at adjudication" and does not say whether before or after settling | Before |
| Q-12 | Should people also re-check records on which both agree but Claude differs? No source requires it. Without it, errors shared by both reviewers stay unseen | Yes, as a separately reported step that does not change the settled labels |

## 7. Limitations and risks

- **The frame is not all of training.** It leaves out the largest component, every introduced-block target and every hidden-character target.
- **Small strata.** With 10 to 15 records, a stratum result is a count, not a rate.
- **Unequal weights.** One group holds 219 of the 286 frame targets in stratum (v). If it is selected with a cap of 1, that record carries a very large weight.
- **The same model family** wrote this specification and will build, review and assess. The gates and the two people are the independent checks (PIPE; ACC-05 §5).
- **The owner may be a reviewer.** Repository files would let the owner look up strata. The blinding depends on not opening them.
- **Server names** can appear inside definition text and may be recognized. The page cannot remove them without changing the evidence.
- **Held-out exposure** from 2026-12-29 remains a disclosed limitation of the prompt (ACC-05 §5). Version 0.2 inherits it.

## 8. How the measurements were made

- **Exposure check.** Temporary scripts outside the repository compared identifiers in 28 Step 08 documents (ADRs 002 to 005, the data-preparation methodology, the Step 08 specification, the current eligibility report, and the implementation and review reports) with the frozen assignments, `servers.jsonl`, `changes.jsonl` and both registers. They printed IDs, partitions, table headings and counts. For 20 table lines, a masked view was printed that showed only numbers and known tool names. Older ignored drafts of the eligibility report were searched for server IDs only.
- **Frame and strata.** Computed from the training rows of the Activity 03.04 dataset, using identity, group and WARDEN columns. No definition text was loaded.
- **Hours and intervals.** Computed from the CB §8.4 formulas and the exact binomial distribution.
- **Not checked:** how many frame records exceed the request limit per stratum, and what options C and D actually place in the assessor's context.
