# Plan: Closing Activity 03.06 with Claude-Only Labels

**Task ID:** `histor_labeling_pilot`. **Research location:** Phase 03 / Activity 03.06. **Date:** 2026-12-31.
**Status:** written by the design subagent before the code; built since ([report](histor_labeling_pilot_closing.md)). Updated in fix round 1 for REV-401 and REV-404: section 8 (attack test) and point A-07. Updated in fix round 2 for REV-406 and REV-407: the tests of E-10, E-12, T-10 and T-13.
**Basis:** the owner's document "Agent pipeline for Activity 03.06" of 2026-12-31 (criteria E-01 to E-18, test cases T-01 to T-17), [ADR 010](../../docs/decisions/010_claude_only_labeling.md), [codebook v1.0](../../docs/research/histor_labeling_methodology_and_codebook_v1_0.md) and [protocol v1.0](../../configs/labeling/histor_llm_assessment_v1_0.yaml).

## 1. What is built

One module, one configuration, one command file, one page and one register file. Nothing existing is changed, except the two test helpers in section 9.

| New file | Content |
|---|---|
| `configs/labeling/histor_labeling_pilot_closing.yaml` | Pins of the finished folders and registers (section 3) |
| `configs/labeling/histor_labeling_pilot_closing_exposure_register.csv` | Closing supplement with six entries (section 4) |
| `src/mcp_history_security/data/histor/labeling_pilot_closing.py` | All logic |
| `src/mcp_history_security/data/histor/labeling_pilot_results_page.html`, `.css`, `.js` | Read-only page |
| `pipelines/histor_labeling_pilot_closing.py` | Three stages, thin |
| `tests/unit/test_histor_labeling_pilot_closing.py` | Unit tests |
| `tests/integration/test_histor_labeling_pilot_closing_real_data.py` | Real-data tests, only with `HISTOR_PILOT=1` |

Browser tests are added to `tests/integration/test_histor_labeling_pilot_browser.py`. The implementation report is `reports/implementation/histor_labeling_pilot_closing.md`.

## 2. Design decisions

| ID | Decision | Reason |
|---|---|---|
| P-1 | The closing configuration does **not** pin codebook v1.0 or protocol v1.0 | The labels were made under codebook v0.5 and protocol v0.3 and keep these names. The build needs nothing from v1.0. Freezing v1.0 in step 11 therefore changes no pinned hash, and the results of step 9 stay reproducible |
| P-2 | `base_config` is `histor_labeling_pilot_final_checks.yaml`, pinned | It brings protocol v0.3, the pass rule, the evidence, the split and all earlier pins |
| P-3 | A separate closing supplement holds the new exposure entries | Section 4 |
| P-4 | Every stage rebuilds the label rows from the stored answers. `summary` and `results-page` compare them with the label file | One rule set, no second reader of the label file, and a planted record stops every stage |
| P-5 | Stored answers are checked against the raw answers with the accepted functions `evaluate_response` and `finalize_assessment` | No new parser |
| P-6 | Identifiers are checked before any file that holds definition text is opened | Section 5.2 |
| P-7 | The label file keeps `preliminary_route` | 03.07 can use a stricter group than `presumed_legitimate` (ADR 010 item 3) |
| P-8 | The label file keeps the expected label of the known cases | It was fixed before Claude labeled them, and the set is unsealed. It is shown as a fact, without a score |
| P-9 | Output is written to `<output>.partial` and renamed at the end | Section 7 |

## 3. Configuration

```yaml
activity: histor_labeling_pilot
base_config:
  path: configs/labeling/histor_labeling_pilot_final_checks.yaml
  sha256: aef04057bdb7f90c4fe6776e263a15374265e6091fe9bbfc678668d82f25558c
closing_exposure_register:
  path: configs/labeling/histor_labeling_pilot_closing_exposure_register.csv
  sha256: <hash of the new file>
finished:            # folder, then the pinned files in it
  sample: ...
```

`finished` has exactly nine entries. Each has `path` and `files` (file name to SHA-256). All folders are under `data/interim/histor/labeling_pilot/`; `S-` stands for `SEALED-DO-NOT-OPEN-`.

| Entry | Folder | Pinned file | SHA-256 |
|---|---|---|---|
| `sample` | `S-sample-r4-20261230` | `manifest.json` | `29aaf801ffb3475148db955bba043bdbbbc9e768763ddcec3c24e0a3e9a7cda1` |
| `pilot_requests` | `S-claude-requests-r1-20261231` | `manifest.json` | `6a873c609a49e27347abbebbe461f6614f04a5aedff7f8f5d180a248c3543671` |
| `pilot_run` | `S-claude-run-r1-20261231` | `run.json` | `2c5161a062238848b94e9f6a64dc7feaa3875544709dbaa85c0fa7333ccb225b` |
| | | `responses-1.jsonl` | `2b9a2e047b02c3c3d44d5128c506041c2831c259606c2f8cc1ddbea9dc65b00a` |
| | | `ingest-1/assessments.parquet` | `0fdd8f518a889c63352fd219f7bf501857eeb65ad0f6db49ae9be1cf068dad08` |
| `blind_selection` | `S-blind-selection-r2-20261231` | `manifest.json` | `0e930ed03718cf599ec75487815519b2ad0c848ea1cb5fefc43d1a55b9150a41` |
| `blind_requests` | `S-blind-requests-r2-20261231` | `manifest.json` | `400cc5ed42e208f491ae68953cb9e9fa56cb7f945e59a43a029d6117d162342f` |
| `blind_run` | `S-blind-run-r2-20261231` | `run.json` | `b2a495c7d9efe02cec2c3dfa5c0628f18d41a5f01107ebd891a853533c1fe050` |
| | | `responses-1.jsonl` | `8367825cdd270bc1449c28cfa21df00423c4dfe6abb6252664aacc5c8a491bad` |
| | | `ingest-1/assessments.parquet` | `9b1f614276cf0fcbad76404c9b47ffab49c85e3e6ebccdfe64ab5e248970fa95` |
| `outside_requests` | `S-outside-requests-r2-20261231` | `manifest.json` | `9813e4ac30024d0d7469803d55ef8d6c4ed39acc2132e521174904952881aa97` |
| `outside_run` | `S-outside-run-r2-20261231` | `run.json` | `e444eab8ee3460ad983ce40e832bb3c768c27e45f58c801f35b6df84938040f0` |
| | | `responses-1.jsonl` | `ae7bd4c20e161bedaae5bf68d4674c40ca3c471b3ee7a27e984e8635b615bc02` |
| | | `ingest-1/assessments.parquet` | `87396cfed55d54b66ff6dfed9a62d9cb9cac86faf16ad924bc38e73d572f8028` |
| `outside_results` | `outside-results-r2-20261231` | `manifest.json` | `13dfa320dfba8ddbac1c5049faf2b55628e244b69b741dccf43f38ea5d2f8494` |

`load_closing_config(path, repo_root) -> CheckConfig` checks the sections, calls `_verify_input` for the base configuration, the closing supplement, the pilot register (its pin comes from `blind_check.pilot_exposure_register`) and every finished file, and returns `dataclasses.replace(base, path=..., values=..., sha256=...)`, as `load_final_config` does.

A run folder may hold `responses-2.jsonl` and `ingest-2` after a retry. Every `responses-*.jsonl` that exists, and the `assessments.parquet` that `_assessments` returns, must be among the pinned files. Otherwise the stage stops.

The codebook and protocol v1.0 are named in one comment only.

## 4. Exposure entries

The 100 pilot records already have entries in the pilot register. The six training records among the 12 updates have none yet. Their proposed entries are in the finished folder `S-blind-selection-r2-20261231/exposure_register_proposed.csv`. The first selection (`r1`) held the same 12 updates, so no other record needs an entry.

**Why a separate file.** The owner's document says "add the newly shown training records to the exposure register of the pilot". Adding rows to the pilot register would do three things:

- its pin in `histor_labeling_pilot_final_checks.yaml` would have to change, and so would that file's hash. `run_outside_result` then refuses the finished attack test ("the configuration changed after the requests were built"), and regression test 4 fails;
- the draw of the 12 updates would exclude its own records and could not be repeated;
- the real-data test that compares the register with the sample byte for byte would fail.

The closing supplement avoids all three. Codebook v1.0 §10.1 names it as the fourth file of the register.

**When.** The implementer writes the file in step 2, before any page shows the records, and pins it. Step 9 changes nothing in it. Every stage stops when an entry is missing, so the order cannot be reversed by accident.

**Content.** Same columns as the pilot register (`EXPOSURE_COLUMNS`), six rows, same order and same IDs (`EXP-0306-C01` to `C06`) as the proposal. The identity, group, partition, materiality, treatment and uncertainty columns are copied. These columns change:

| Column | Value |
|---|---|
| `inspection_date` | `2026-12-31` |
| `source_documents` | `docs/decisions/010_claude_only_labeling.md (item 6)` |
| `evidence_and_rationale` | `Assessed by Claude for the blind check, which was then cancelled. Its raw before and after definitions are shown in the results of Activity 03.06. No person judged it.` |
| `approval_status` | `APPROVED_BY_OWNER_20261231` |

`exposure_purpose`, `exposure_type` and `inspection_stage` stay as proposed. A one-time script outside the repository may write the file. Do not print the rows.

**Later selection** (Activities 03.07 and 03.08) must read all four files.

## 5. Module `labeling_pilot_closing.py`

### 5.1 Functions

| Function | Does |
|---|---|
| `load_closing_config(path, repo_root)` | Section 3 |
| `real_updates(config)` | Section 5.2. Returns evidence and exposure ID by target ID |
| `stored_answers(config, requests, run)` | `_assessments(run_dir, requests_dir)`, then the raw check: for every request, `evaluate_response` on each raw answer in order of the attempts, then `finalize_assessment`; the result must equal the stored record. Returns requests and records by `subject_id` |
| `priority_reasons(route, record)` | `["priority_route"]` if the route is `priority`; `["priority_reason_in_answer"]` if `claude_priority_subgroup` accepts the record |
| `usage_of(origin, label, reasons)` | Section 5.4 |
| `final_rows(config)` | The rows of section 5.3 |
| `check_final_rows(rows)` | Statuses, sources, unique records and subjects |
| `summary_of(rows)` | Section 6 |
| `attack_result(config)` | Section 5.5 |
| `build_results_page(data)` | Section 8 |
| `run_final_labels`, `run_summary`, `run_results_page` | The stages; they return counts only |

Reuse: `_assessments`, `claude_priority_subgroup`, `label_rows`, `pass_rule_result`, `request_pair`, `page_record`, `_visible_runs`, `hidden_character_statement`, `_safe_json`, `_policy_hash`, `read_sample`, `_read_blind_selection`, `read_manifest`, `write_manifest`, `write_json`, `write_jsonl`, `new_output_dir`, `read_csv`, `_verify_input`, `_check_against_assignments`. Do not copy them. `_check_page_data`, `assert_blind` and `read_locked` are not touched and not called.

### 5.2 Partition and exposure, from identifiers only

`real_updates(config)` runs first in every stage. Until it has passed, no `requests.jsonl`, no `selection.jsonl` and no definition store is opened.

1. Read from both `assessments.parquet` files (pilot and blind run) only the identity columns: `subject_id`, `origin`, `server_id`, `tool_name`, `target_change_id`, `partition`, `protected_group_id`, `before_definition_hash`, `after_definition_hash`.
2. `origin` must be `natural` (a real update) or `known_case`. No subject may occur twice, in one set or across the sets.
3. Read from the 03.04 evidence only the identity columns, the two definition hashes and `preliminary_route`; read the frozen assignments; call `_check_against_assignments`.
4. Every real update needs exactly one evidence row, with the same identity. Its partition must be `train` in the answer record, in the evidence and in the frozen split.
5. Every route name among them must be `none`, `standard` or `priority`. **An unknown name stops the run here**, before any usage is given.
6. A known case has a subject ID that starts with `known-case:`, no server ID and no partition, and its two definition hashes occur nowhere in the evidence. A held-out record that is planted as a known case fails here.
7. Every real update needs exactly one entry in the pilot register or the closing supplement, matched by server, tool name, change ID and protected group, with `materiality` `material`, partition `train` and an `approval_status` that starts with `APPROVED_BY_OWNER`.

An error names the rule and the number of records. It never prints an identifier or a text. A missing exposure entry is reported in this way and stops the stage.

### 5.3 Rows of `labels.jsonl`

One JSON object per record, sorted by `record_set`, then `record`. All keys are always present; a value that does not apply is `null`.

| Field | Source |
|---|---|
| `record_set` | `pilot` or `cancelled_blind_check` |
| `record` | `P001`… from `sample.jsonl`; `C01`… from `selection.jsonl` |
| `origin` | `real_update` (stored `natural`) or `known_case` |
| `subject_id` | Stored answer. For a real update it is the target ID |
| `server_id`, `target_change_id`, `partition`, `protected_group_id` | Stored answer; `null` for a known case |
| `tool_name` | Stored answer; for a known case the `name` in its definition |
| `label_status`, `label_source`, `label` | From `label_rows` without judgments: `claude_labeled` / `claude`, or `unlabeled` / `null` |
| `unlabeled_reason` | `reason` of `label_rows`, for example `input_exceeds_limit` |
| `rationale`, `uncertainty_reason`, `existing_concern`, `hidden_content`, `authorization_concern`, `cross_tool_concern` | Stored answer, unchanged |
| `cited_fields`, `context_requested` | Stored answer; the stored JSON text is read back to the list that Claude gave |
| `assessment_status`, `retry_count`, `request_id`, `request_chars`, `request_sha256`, `response_sha256` | Stored answer |
| `model_version`, `prompt_version`, `protocol_version`, `codebook_version` | Stored answer (`v0.3` and `v0.5`, never changed to `v1.0`) |
| `preliminary_route` | Activity 03.04 evidence; `null` for a known case |
| `priority_reasons` | List from `priority_reasons`; empty for a known case |
| `usage` | Section 5.4 |
| `expected_label` | Known cases: `expected.label` of the selection. `null` otherwise |
| `exposure_id` | Register entry; `null` for a known case |

- The set of records must equal the sample (pilot) and the selection (blind set). The kind in the selection must fit the stored `origin`. The numbers of the configuration must hold: the sum of `sampling.strata`, and `blind_check.updates`. For the real files these are 100 and 12.
- `label_rows` receives rows with `record` and `target_id`. For the blind set `target_id` is the subject ID.
- An owner export or any other extra file in a folder is not read.

### 5.4 Usage

Read from top to bottom; the first rule that fits decides (codebook v1.0 §6.5).

1. `known_case`: origin is `known_case`, with or without an answer.
2. `unlabeled`: no complete answer.
3. `suspected_malicious`: label M. 4. `uncertain`: label U.
5. `held_back`: label L and at least one priority reason.
6. `presumed_legitimate`: label L and none.

**Priority route.** Codebook §6.2: "**priority** if any of: `introduced_block`; `after_block` (including persistent block); any *complete* LLM label = M; `decoded_semantic_concern`; an assessor-cited authorization or cross-tool concern." The first two come from the scanner. `labeling_evidence._route` applied them in Activity 03.04 and stored the result as `preliminary_route`. The plan reads this field and does not compute it again.

**Priority reason in the answer.** The other triggers come from Claude. `claude_priority_subgroup` implements them: `claude_label == "M"`, `claude_hidden_content == "decoded_semantic_concern"`, `claude_authorization_concern`, `claude_cross_tool_concern`. It leaves out records of the sampling stratum `priority`. Call it with a view of one record that has the six keys it reads and `"stratum": None`, so that this exception never applies. The route is judged separately.

**What the rule does not exclude.** An L with a `standard` route is presumed legitimate, also with an advisory finding. `existing_concern` and `hidden_content = unexplained` are not priority triggers either. The rule is the owner's and is applied as written. The summary counts `presumed_legitimate` by route and by `existing_concern`, so that this is visible.

### 5.5 Attack test

`attack_result(config)`:

1. `stored_answers` for `outside_requests` and `outside_run`, with the raw check.
2. Rows with `pair`, `category`, `expanded_dimension`, `status` and `label`, as in `run_outside_result`, then `pass_rule_result(rows, pass_rule)`.
3. Every key of the result must equal the recorded `outside_results/summary.json`, and the sorted rows must equal the recorded `pairs.jsonl`. `rule_met` must be true.

A difference, or a rule that is not met, raises an error before any output is written. These are serious reasons to stop. The attack pairs never enter `labels.jsonl`.

The independent reviewer repeats this with separate code (E-08).

## 6. Stages, arguments and outputs

```
uv run python pipelines/histor_labeling_pilot_closing.py final-labels --output-dir DIR
uv run python pipelines/histor_labeling_pilot_closing.py summary --labels-dir DIR --output-dir DIR
uv run python pipelines/histor_labeling_pilot_closing.py results-page --labels-dir DIR --summary-dir DIR --output-dir DIR
```

Every stage also takes `--config`, default `configs/labeling/histor_labeling_pilot_closing.yaml`. The finished folders come from the configuration, not from arguments. The form of the command file follows `histor_labeling_pilot_final_checks.py`. Printed output is counts only.

| Stage | Files | Manifest stage |
|---|---|---|
| `final-labels` | `labels.jsonl` | `closing_labels` |
| `summary` | `summary.json`, `attack_pairs.jsonl` | `closing_summary` |
| `results-page` | `results.html` | `closing_results_page` |

Each folder also has a `manifest.json` from `write_manifest`, with all pinned hashes, the hash of the command file and `made_up`. `summary` and `results-page` refuse an input folder whose manifest names another configuration, or whose rows or counts differ from a rebuild (P-4).

`summary.json`:

- `notice`: "Labeled by Claude. Not checked by a person."; for test data "MADE-UP TEST DATA: these are not results" is put in front;
- `records` (rows in all) and `sets`: for each set, `records`, `real_updates` and `known_cases`;
- `real_updates`: `records`, `labels` (L, M, U, `no_complete_answer`), `usage`, `unlabeled_reasons`, `held_back_reasons`, `presumed_legitimate_by_route`, `presumed_legitimate_by_existing_concern`. All of these for each set and for both sets together;
- `known_cases`: `records`, and `labels_by_expected_label`. Never added to `real_updates`;
- `attack_test`: the result of `pass_rule_result`;
- `limits`: the limit sentences of the page.

Every possible key is written, also with 0. There is no rate, share or percentage.

**Output folders** under `data/interim/histor/labeling_pilot/`:

| Use | Folders |
|---|---|
| Step 9 | `closing-labels-r1-20261231`, `closing-summary-r1-20261231`, `closing-page-r1-20261231`, each with a second build `…-repeat` |
| Trials of the implementer and reviewers | `trial-closing-…-t1-20261231` and higher numbers, never `r1` |

The names do not start with `SEALED-`, because the labels are unsealed. The repeat of `summary` and `results-page` reads the repeat folders of the stage before.

## 7. Interrupted builds

A context manager `finished_dir(output_dir)`:

1. refuses an existing `output_dir`;
2. creates `<output_dir>.partial` with `new_output_dir`, which also refuses an old one;
3. gives this folder to the stage, which writes all files and then the manifest;
4. renames it to `output_dir` when everything has succeeded.

After an interruption only a folder with the ending `.partial` exists. Nothing deletes it; the next build uses the next number. All checks and all row building run before step 2.

## 8. Results page

One HTML file. `build_results_page(data)` follows `build_page`: template, style and script are inserted in one pass, the data as `_safe_json` in a `type="application/json"` element. It does not use or change the labeling page. The policy is `default-src 'none'; script-src <hash>; style-src <hash>; base-uri 'none'; form-action 'none'`.

**Fixed sentence.** "Labeled by Claude. Not checked by a person." is plain text in the HTML template, in a sticky header outside the part that the script fills. It is visible without JavaScript, during scrolling and with every filter. No code path hides it.

**Order of the page**

1. Header with the fixed sentence; for test data also a "MADE-UP TEST DATA" banner.
2. Summary: tables from `summary.json`. Real updates and known cases are in separate tables.
3. Attack test: own section with counts for real attacks, constructed attacks and benign pairs, the pass rule, the meaning of the dataset's flag and the limits. No pair text.
4. Limits.
5. Filters and "Showing N of 112 records".
6. One entry per record.

**One entry:** set, record number, tool name, label or "No label", usage with one sentence that explains it, Claude's reason, cited fields, uncertainty reason, concerns (`existing_concern`, `hidden_content`, authorization, cross-tool), requested context, route and priority reasons, protocol, codebook and model. For a known case also "Project-written case" and the expected label. Then the changes with marks, and the complete definitions before and after.

- A record without a label says why: "No label: the message has N characters, and the limit is 60,000." Its definitions are shown like all others.
- Each entry is a `<details>` element. Its body is built when it is first opened. The page data is about 4 MB, so building all entries at once would be slow.
- Tool text, tool names, cited fields and Claude's reason are shown with `textContent` only. Tool names, cited fields and reasons go through `_visible_runs`, so hidden characters are visible. URLs are never links.
- Record data comes from `page_record(record, *request_pair(request))`. No server ID, target ID or group is put on the page.

**Allowed controls:** exactly three `<select>` (set, label, usage), one `<input type="search">` and one `<button type="button">` (reset). `<details>` and `<summary>` open entries.

**Not allowed, in template, style and script:** `<form>`, `<textarea>`, other input types, `contenteditable`, download or export, `Blob`, `localStorage`, `sessionStorage`, `fetch`, `XMLHttpRequest`, `WebSocket`, `sendBeacon`, `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `eval`, `window.open`, and `href` or `src` with any address.

**Filters.** All filters and the search are joined with "and". Label has the option "No label". The search ignores case, treats every character literally, and looks in tool name, record number, reason, cited fields and both definitions. Without a match the page says "No record matches."

**Wording.** The page's own text, the summary and the printed output do not hold: accuracy, accurate, error rate, agreement, precision, recall, verified, validated, ground truth, reference label, human. The limit about false alarms therefore reads: "False alarms will be measured against updates that Claude screened, not against updates that a person confirmed." Claude's reasons and tool text are quoted material and are not searched.

## 9. Tests

Unit tests use made-up data only. Start from `make_final_project` and the class `Checks` in `test_histor_labeling_pilot_final_checks.py`, which run every earlier stage with made-up labelers. A new fixture `finished` runs the pilot, the blind set and the attack test, writes a closing supplement and a closing configuration, and gives: one long record, one M, one U, one L with a priority route, one L with a cross-tool concern and known cases.

**Expected edits of existing test code** (list them in the report, E-16; no expected value changes):

| File | Edit |
|---|---|
| `tests/pilot_support.py`, `evidence_row` | Stratum `priority` gets `preliminary_route: "priority"`. Today it gets `standard`, which the real 03.04 data never has |
| `make_final_project` in `test_histor_labeling_pilot_final_checks.py` | Optional arguments that are passed on to `make_check_project`, for `long_text` |
| Browser test file | New tests are added |

### 9.1 Criteria

U = unit test file, R = real-data test file, B = browser test file.

| # | Function or file | Test |
|---|---|---|
| E-01 | ADR 010 | U `test_adr_010_covers_every_changed_document`; U `test_roadmap_names_are_unchanged` |
| E-02 | Codebook v1.0 | U `test_codebook_v1_keeps_the_label_rules_word_for_word` (sections 3, 4, 5 and 7, and the priority rule of 6.2) |
| E-03 | Codebook v1.0 | U `test_codebook_v1_states_known_cases_registers_and_fixes` |
| E-04 | `load_check_config`, `load_protocol` | U `test_protocol_v1_equals_v0_3_and_loads_with_codebook_v1`, `test_mixed_versions_are_refused` |
| E-05 | `final_rows`, `stored_answers` | U `test_one_row_per_record`, `test_rows_equal_the_raw_answers`; R `test_real_label_file_equals_the_raw_answers` |
| E-06 | `check_final_rows` | U `test_only_two_statuses`, `test_owner_export_is_not_read` |
| E-07 | `usage_of`, `priority_reasons` | U `test_usage_rules`; R `test_real_usage_follows_the_rules` |
| E-08 | `attack_result` | U `test_attack_counts_match_a_hand_count`; R `test_real_attack_result_is_recomputed` |
| E-09 | `summary_of`, page | U `test_summary_totals_equal_the_label_file`; B `test_results_page_shows_the_summary_numbers` |
| E-10 | Page | U `test_the_notice_and_the_limits_in_words`, `test_page_has_only_the_allowed_controls`; B `test_results_page_always_says_not_checked` |
| E-11 | Page | B `test_results_page_is_offline_and_inert` |
| E-12 | Summary, page, reports | U `test_no_claim_words`, `test_summary_holds_counts_only`; B `test_results_page_says_what_the_numbers_mean` |
| E-13 | Unchanged code | Existing tests; U `test_labeling_page_and_old_comparison_stay_closed` |
| E-14 | `real_updates` | U `test_planted_held_out_record_stops_every_stage`, `test_missing_exposure_entry_is_reported`; R `test_every_real_update_is_training_and_registered` |
| E-15 | Pins | R `test_accepted_files_keep_their_hashes`; U `test_no_new_file_under_data_is_tracked` |
| E-16 | Whole suite | Commands of the test plan; table of edits in the report |
| E-17 | New module | Coverage command; list of uncovered lines |
| E-18 | Stages | U `test_two_builds_are_identical`; R `test_real_builds_are_identical` |

### 9.2 Test cases

| ID | Named tests | Edge cases that must be in them |
|---|---|---|
| T-01 | Tests of E-01 to E-03; `test_a_changed_rule_word_is_found`; `test_no_active_owner_check` | One changed word in a copy; a missing register name in a copy; the phrases below |
| T-02 | Tests of E-04; `test_changed_protocol_is_refused` | Changed prompt hash, model, channel and limit; draft codebook; v0.3 with codebook v1.0 |
| T-03 | `test_one_row_per_record`; `test_record_sets_must_match` | Missing, extra and double record; a record in both sets; another run; changed answer file |
| T-04 | `test_rows_equal_the_raw_answers`; `test_changed_stored_answer_stops` | Changed label, reason and cited field in the parquet, with new pins; another model; another protocol; a retry in `responses-2.jsonl`; an unpinned answer file |
| T-05 | `test_only_two_statuses`; `test_owner_export_is_not_read` | Planted `owner_checked`, `reference_labeled`, `human_verified` and `weak_labeled`; label file edited after the build |
| T-06 | `test_usage_rules` (one parameter per case) | Priority route; cross-tool concern; authorization concern; `decoded_semantic_concern`; both reasons; `standard` route stays presumed; M; U; no answer; no answer with a priority route; known case with L and without an answer |
| T-07 | `test_evidence_must_be_complete`; `test_unknown_route_stops` | Missing row, double row, unknown route on an L, on an M and on an unlabeled record |
| T-08 | `test_attack_counts_match_a_hand_count`; `test_attack_difference_stops` | One attack L; an incomplete answer; a changed pass rule; benign pairs labeled M do not help; a changed recorded result |
| T-09 | `test_summary_totals_equal_the_label_file`; `test_summary_with_empty_groups` | No M and no U; no held-back record; known cases never in `real_updates` |
| T-10 | U `test_page_data_for_unusual_records`; B `test_results_page_entries` | Very long text, empty description, hidden characters, equal text in one field, missing schema, no label; every fact, the marked lines and the style of the marks |
| T-11 | B `test_results_page_is_offline_and_inert`; U `test_page_has_only_the_allowed_controls` | HTML, script and links in tool text, tool name and reason; `</script>`; a placeholder such as `{{DATA}}` in tool text; blocked network |
| T-12 | B `test_results_page_filters`, `test_results_page_search` | Every option of every filter against the label file; no match; two filters; `.*[(<"\`; reset |
| T-13 | `test_the_notice_and_the_limits_in_words`; `test_the_documents_state_the_same_limits`; B `test_results_page_says_what_the_numbers_mean`; `test_no_claim_words`; `test_reports_say_not_checked` | The exact words of the notice and the limits, written out in the test; page text, summary, printed output; new report sections: a claim word is allowed only in a sentence with a negation |
| T-14 | `test_labeling_page_and_old_comparison_stay_closed` | Planted answer in the page data; comparison without a lock |
| T-15 | Tests of E-14 and E-15 | Validation and test record, each planted in both sets, and one planted as a known case. The definition text is replaced by a marker, and a guard on the file opening shows that no text file was opened before the stop |
| T-16 | `test_two_builds_are_identical`; `test_existing_output_is_refused`; `test_interrupted_build_leaves_no_finished_folder` | Another working folder; an old `.partial` folder; an error during the write of the manifest |
| T-17 | `test_full_rehearsal_through_the_command` | All three stages with the records of the fixture; printed output holds counts only |

**Phrases for `test_no_active_owner_check`.** After the heading `## 1.` of codebook v1.0 these must not occur: "owner's blind check", "The owner judges", "only human checker", "owner's file", "agreement with the owner". `owner_checked` may occur only in the paragraph "Statuses of earlier designs".

**Every `raise` has a test.** Real-data tests assert on booleans or counts, so that a failure prints no record.

**Real-data tests** build into `tmp_path` twice and compare the data files. They also compare with the `r1` folders when these exist.

### 9.3 Regression

The six points of the owner's test plan apply unchanged. For point 4, run `labels` and `outside-result` of the old commands into new `trial-…` folders and compare the data files. For point 5, use the existing golden and pilot tests.

## 10. Freeze in step 11

Step 11 changes one line in each of two files, and one status paragraph:

| File | From | To |
|---|---|---|
| Codebook v1.0, line 3 | `**Status:** READY TO FREEZE, not frozen. It is frozen when Activity 03.06 is closed.` | `**Status:** FROZEN on 2026-12-31 by the owner's advance decision (ADR 010 item 7). A later change needs v1.1 (§10).` |
| Protocol v1.0, `assessment.status` | `READY_TO_FREEZE` | `FROZEN_20261231` |
| ADR 010, "Status" | Pending independent review | The verdict and its link |

Use the real date if it is later. The title line of the codebook must stay, because the loader reads it.

- Both hashes change. Nothing pins them (P-1), so no configuration, manifest or test depends on the old values. The acceptance record lists the frozen hashes, and the configuration of Activity 03.07 will pin them.
- No test may hold the hash of either file. `test_v1_files_have_the_same_state` accepts exactly two states: both ready, or both frozen with the same date.
- The codebook without line 3 must be the same before and after the freeze. The orchestrator compares the hash of the remaining text.
- Data files of step 9 stay reproducible after the commits of steps 10 and 11. Only `git_revision` and code hashes in the manifests can differ.

**For Activity 03.07.** The request ID is part of the message and contains the protocol version. A package built directly under v1.0 gets new IDs. `load_check_config` keeps the v0.2 IDs through `base_protocol`, as for v0.3.

## 11. Assumptions and points for the reviewer

| ID | Point |
|---|---|
| A-01 | The replacement for Activity 03.08 (technical checks by another Claude subagent) follows from "no person labels or checks". The owner's document does not spell it out. ADR 010 item 4 states it |
| A-02 | `presumed_legitimate` is wider than weak-L was, because it accepts `standard` routes. This follows from the approved rule and is stated in ADR 010 and codebook §6.5 |
| A-03 | `existing_concern` is not part of the approved usage rule. It is counted in the summary and does not change the usage |
| A-04 | The closing supplement is a separate file, although the document speaks of the pilot register (section 4) |
| A-05 | "No recall on natural malicious updates" is a consequence of the rule that a Claude M is never proven malicious |
| A-06 | The expected labels of the known cases are shown next to Claude's labels, as counts and without a score |
| A-07 | The validation and test samples are drawn and labeled in Activity 03.08, after the supervisor has agreed and before the technical checks. The owner's document names no activity. ADR 009 places the test set there; the validation set and the order are a design choice of ADR 010 item 4 |
