# Plan: Activity 03.07 — Automated Data Screening

**Task ID:** `histor_data_screening`. **Research location:** Phase 03 / Activity 03.07. **Date:** 2027-01-01.
**Status:** written by the design subagent before the code. For the implementer. Corrected on 2027-01-01 in fix round 1: the numbers for the older registers, the meaning of `standard_finding`, and some names.
**Basis:** the owner's document "Agent pipeline for Activity 03.07" (criteria S-01 to S-18, test cases T-01 to T-21), [ADR 011](../../docs/decisions/011_training_screening_batch.md) and the [specification](../../docs/research/histor_data_screening_specification.md).

## 1. What is built

All logic is in one new module. Names in this plan without a module are new functions in `data_screening.py`.

| New file | Content |
|---|---|
| `configs/labeling/histor_data_screening.yaml` | Section 3 |
| `src/mcp_history_security/data/histor/data_screening.py` | All logic |
| `src/mcp_history_security/data/histor/data_screening_page.html`, `.css`, `.js` | Section 9 |
| `pipelines/histor_data_screening.py` | Eleven stages, thin, in the style of `histor_labeling_pilot_check.py` |
| `tests/unit/test_histor_data_screening.py` | Unit tests and rehearsal |
| `tests/integration/test_histor_data_screening_real_data.py` | Only with `HISTOR_SCREENING=1`, counts only |
| `tests/integration/test_histor_data_screening_browser.py` | Browser tests |
| `configs/labeling/histor_data_screening_exposure_register.csv` | **Not written by the implementer.** The orchestrator copies it from the final sample (section 8) |

**Changes to existing code: two files only.**

| File | Change |
|---|---|
| `labeling_pilot_sample.py` | `write_manifest` and `write_request_package` get a keyword `activity: str = ACTIVITY`; the second passes it to the first |
| `labeling_pilot_subagent.py` | `_STAGE_KINDS` gets `"screening_requests": "screening"`. In `export_messages`, `if kind == "pilot"` becomes `if kind != "fixtures"`, so every kind except the fixtures needs the passed fixture run. The error text stays |

**`labeling_pilot_closing.py`, its command file and the three `labeling_pilot_results_page.*` files must not change.** The 03.06 acceptance record lists their hashes as accepted sources, and a changed accepted file is a serious reason to stop. The new module imports from them.

## 2. Design decisions

| ID | Decision | Reason |
|---|---|---|
| D-1 | `base_config` is `histor_labeling_pilot_check.yaml`, not the closing configuration | It brings the evidence, the split, the definition index, the catalog and two registers, each pinned. The closing configuration would also demand all finished 03.06 folders, which this activity does not read |
| D-2 | An own loader, not `load_check_config` on the new file | That function demands the sections `pilot`, `page` and `check`, which mean nothing here |
| D-3 | The request package is built directly under v1.0 with `write_request_package`. `_write_restamped`, `rebuild_requests` and `fixture_package` are not used | They keep v0.2 request IDs |
| D-4 | `CODE_FILES` stays as it is. It collects `labeling_pilot_*`, so it does not see the new files. `_own_code()` returns the path and hash of the new module, the three page files and the command file, and every manifest gets them in `input_sha256` | Same way as `command_input()`. Changing `CODE_FILES` would change every old manifest |
| D-5 | The limit of 10 broken isolations is counted from the stored session copies, by one new function that runs before or after every later stage | Section 7. No change to the collection code, and the stop cannot be forgotten |
| D-6 | `summary` and `results-pages` build the rows again and compare them with the label file | As in 03.06 (`_check_labels`) |
| D-7 | The label rows have all fields of the 03.06 label file, plus `scanner_group` and `selected_by` | `_final_row`, `check_final_rows`, `_real_counts` and `page_entry` can be used unchanged, and Activity 03.09 can join the two files |
| D-8 | The comparison with the raw answers is written again in about 20 lines from the same accepted functions | `stored_answers` reads only pinned 03.06 folders with the stage `pilot_requests`, and its file must not change |
| D-9 | Seeds: draw `20270101`, record numbers `20270102`, folder names `20270103` | Fixed here, before any record is labeled |
| D-10 | The cluster comes from the evidence column `duplicate_cluster_id` | It equals `existing_duplicate_cluster_id` of the split for all 10,418 targets (measured) |

Do not write "step" with a number into files under `src`, `pipelines`, `configs` or `tests`: the naming test refuses it.

## 3. Configuration

```yaml
activity: histor_data_screening
base_config:
  path: configs/labeling/histor_labeling_pilot_check.yaml
  sha256: 7d23561dca55a02421219eb319e8e9f587de5786f436af4cffe19709edd1bd54
inputs:
  protocol:
    path: configs/labeling/histor_llm_assessment_v1_0.yaml
    sha256: c04d12c09cef009e92aaf9dc130370aa2183756f19c2dd15494f1eff282480a1
  codebook:
    path: docs/research/histor_labeling_methodology_and_codebook_v1_0.md
    sha256: 85e049beccafae6c697261e9a171bc149976f0f7b628325f205dd3888eafb9e1
  pilot_exposure_register:
    path: configs/labeling/histor_labeling_pilot_exposure_register.csv
    sha256: bf7f0dbc000c3668ae18eab5cde86771eea77958a3a43d5ed1b29448743a75e7
  closing_exposure_register:
    path: configs/labeling/histor_labeling_pilot_closing_exposure_register.csv
    sha256: 22ab825a4755544aad56288c84f4405f794e6e6de195f1539a6929a84f3c2764
  pilot_labels:
    path: data/interim/histor/labeling_pilot/closing-labels-r1-20261231/labels.jsonl
    sha256: ace7d396b8e168028e05149d4cc78beddcef5c74e1f6eabca57b72e97c69648a
batch:
  size: 1000
  group_limit: 2
  draw_seed: 20270101
  numbering_seed: 20270102
export:
  folder_seed: 20270103
limits:
  unanswered_stop: 50
  isolation_violations: 10
pages:
  records_per_file: 50
  most_bytes: 5000000
exposure:
  register: configs/labeling/histor_data_screening_exposure_register.csv
  approval_status: APPROVED_BY_OWNER_20270101
```

`load_screening_config(path, repo_root) -> CheckConfig`:

1. checks sections, keys and, with `_positive_int`, every number;
2. verifies the base configuration, calls `load_check_config` on it, and verifies the five own inputs with `_verify_input`. The base loader verifies the evidence, the split, the two older registers, the catalog and, through the pinned Phase 02 file list, the definition index. `DefinitionStore` compares `toolsets.jsonl` with the index;
3. loads the protocol and stops unless protocol and codebook version are both `v1.0`, `load_subagent_settings` accepts it, every field of `_SHARED_PROTOCOL_FIELDS` equals `base.protocol`, and the first line of the codebook ends with `Codebook v1.0`;
4. returns `dataclasses.replace(base, path=..., protocol=..., sha256=..., values=...)`, where `inputs`, `export` and `limits` are merged or replaced and `batch`, `pages` and `exposure` are added.

**How protocol v1.0 passes the existing checks.** Measured: v1.0 equals v0.3 in all seven shared fields. `export_messages`, `collect_answers`, `check_fixtures` and `run_assessment_ingest` read the protocol only from `config.protocol` and `inputs.protocol`, so they work under v1.0 without a change. `check_fixtures` compares the protocol hash, so a fixture run of v0.3 is refused. `base_protocol` stays v0.2 and is not used.

`made_up` is inherited from the base configuration, as in 03.06 (`_made_up`).

## 4. Stages

Outputs go to `data/interim/histor/data_screening/`. The command prints counts only.

| Stage | Function | Options besides `--config` | Output or manifest stage |
|---|---|---|---|
| `sizes` | `run_sizes` | `output-dir` | `sizes.jsonl`; `screening_sizes` |
| `sample` | `run_screening_sample` | `sizes-dir`, `output-dir` | `sample.jsonl`, `exposure_register_proposed.csv`; `screening_sample` |
| `requests` | `run_screening_requests` | `sample-dir`, `output-dir` | request package; `screening_requests` |
| `fixtures` | `run_screening_fixtures` | `output-dir` | request package; `fixture_requests` |
| `export` | `export_screening` | `requests-dir`, `run-dir`, `work-dir`, `fixture-run-dir` (optional) | message folders |
| `open` | `open_screening` | `requests-dir`, `run-dir`, `work-dir` | list of folders |
| `collect` | `collect_screening` | the same, `session-dir` (repeatable), `workflow-ended`, `fail-isolation-violations` | journal, responses, ingest |
| `check-fixtures` | `check_fixtures` (existing) | `run-dir` | |
| `labels` | `run_screening_labels` | `sample-dir`, `requests-dir`, `run-dir`, `output-dir` | `labels.jsonl`; `screening_labels` |
| `summary` | `run_screening_summary` | the same and `labels-dir` | `summary.json`; `screening_summary` |
| `results-pages` | `run_screening_pages` | the same and `summary-dir` | `results.html`, `records-NN.html`; `screening_results_pages` |

- Every manifest gets `activity="Phase 03 / Activity 03.07 — Automated Data Screening"`, the pinned hashes, `_own_code()`, the manifest hashes of the earlier stages and `made_up`.
- `_earlier_stage` (closing module) checks each earlier folder: stage, file hashes and configuration hash.
- Data stages write through `finished_dir` (closing module), so a stop leaves no folder with a final name. `write_request_package` makes its own folder.
- The manifest of the accepted ingest says Activity 03.05, as it did for the pilot. It stays so.

## 5. Size table and sample

`SCREENING_COLUMNS`: `target_id`, `server_id`, `tool_name`, `target_change_id`, `partition`, `protected_group_id`, `duplicate_cluster_id`, `before_digest`, `after_digest`, `before_definition_hash`, `after_definition_hash`, `hidden_change`, `preliminary_route`.

| Function | Rule |
|---|---|
| `labeled_targets(path)` | Reads the 03.06 label file with an `object_pairs_hook` that keeps only `subject_id` and `origin`. Labels are dropped while the line is parsed |
| `remaining_updates(config)` | Loads only `SCREENING_COLUMNS`; runs `_check_against_assignments`; stops on a double target ID, an unknown route, or a real 03.06 update without an evidence row. Returns the remaining training rows, sorted by identity, and the clusters used in 03.06 |
| `run_sizes` | For each remaining row: `resolve_pair`, then `build_request(...)["request_chars"]` under v1.0. No text is kept. Row: `target_id`, `preliminary_route`, `request_chars`, `over_limit`. The manifest holds the counts within and over the limit by route. A missing or changed definition stops the stage |
| `select_screening(frame, used_clusters, *, size, group_limit, seed)` | Pure function with the rules of specification section 3. `random.Random(f"{seed}:draw")`. Adds `selected_by`. Stops if more than `size` must be taken first, or if the draw ends early; the message gives the number found and the number needed |
| `number_screening(selected, seed)` | Sort by identity, shuffle with `f"{seed}:record_numbers"`, then `S0001` and on |
| `run_screening_sample` | The size table must cover exactly the remaining updates. Joins `request_chars` and keeps rows within the limit. The manifest holds seeds, loaded columns and counts: remaining, over the limit by route, frame, taken first by reason, groups of the updates with changed hidden characters, drawn, groups, routes, and two counts for the older registers: sampled updates with an entry of their own, and those that only an entry for the whole tool or server covers |
| `read_screening_sample(config, dir)` | Configured number of records; `S` numbers and targets unique; every row equals its evidence row in `SCREENING_COLUMNS`; partition `train`. Used by all later stages, before any text is opened |
| `run_screening_requests` | `resolve_pair` refuses a row outside training. `build_request(subject=request_subject(row), ...)`. Every size must equal the sample, and none may be over the limit. The manifest has `sample_manifest_sha256` |
| `run_screening_fixtures` | `write_request_package(fixture_requests(config), stage="fixture_requests", ...)` |

The blinding of a message rests on `build_request`: it takes only the request ID, the changed fields and the two definitions.

**Measured with these rules and seeds (counts only):** 1,000 updates, 44 taken first, 670 groups; routes: 35 priority, 271 standard, 694 none. 6 of them have an entry of their own in an older register, and 32 more are covered only by an entry for their whole tool or server. With 30 other seeds: 668 to 690 groups, 267 to 313 standard, 5 to 10 with an entry of their own in an older register. The walk would end at about 2,006 updates. The size table takes about 35 seconds. Two updates that are taken first share a cluster with a 03.06 record; rule 4 of the specification allows this.

## 6. Labeling run for the orchestrator

Folders under `data/interim/histor/data_screening/`: `sizes-r1-20270101`, `sample-r1-20270101`, `requests-r1-20270101`, `fixture-requests-r1-20270101`, `fixture-run-r1-20270101`, `run-r1-20270101`, `labels-r1-20270101`, `summary-r1-20270101`, `results-r1-20270101`. A second build adds `-repeat`. Work folders are outside the repository and outside `/tmp`.

1. `sizes`, `sample`, `requests`, `fixtures`.
2. Fixtures: `export`, `open`, label six, `collect --workflow-ended`, `check-fixtures`. Use an own run folder and work folder.
3. `export` **once** for all 1,000 records, with `--fixture-run-dir`. It writes 1,000 folders. If it is interrupted after `folders-1.json` exists, continue with `open`, which writes the missing messages; a second `export` is refused.
4. `open` and start subagents for the **first five** listed folders. The names are hashes, so the order says nothing about a record. `collect --workflow-ended` must report 5 collected and 995 open.
5. Repeat until nothing is open: `open`, label the first 100 or so, `collect --workflow-ended` with every session folder so far. `open` refuses to list while an answer is not collected, so always collect first.
6. When all are collected, `collect` writes `ingest-1` and reports `retry_pending`. If this is above 0: `export` again with the same run folder (it writes only the failed records), then `open`, label, `collect`. A third attempt is refused.
7. Use `--fail-isolation-violations` only when a collection stopped for a broken isolation. Another model, a wrong effort, or two answers for one record always stop the run.

## 7. The two limits of the run

**Broken isolation: at most 10 records.** `isolation_breaks(run_dir) -> int` reads every session copy in `sessions-1` and `sessions-2`, runs the accepted `_check_isolation`, and counts different records, also when the first session was clean and a later one was not. `check_isolation_limit(config, run_dir)` raises `IsolationError` above `limits.isolation_violations`.

| Stage | When |
|---|---|
| `collect` | After `collect_answers` has stored the clean answers. The eleventh record is stored as a failed attempt without an answer, then the stage stops |
| `export`, `open`, `labels`, `summary`, `results-pages` | First, so a stopped run stays stopped |

Without the flag the first broken isolation already stops `collect`, as before. The fixture run is counted on its own.

**No complete answer: fewer than 50 records.** `screening_rows` counts records whose status is not `complete` and raises at `limits.unanswered_stop`. It runs in `labels`, `summary` and `results-pages`, and only after the retry: `_assessments` refuses a run with a pending retry or an unsent request.

**A session folder given twice** would make `collect_answers` see two answers for one record. `collect_screening` therefore removes double folders after `Path.resolve()`.

## 8. Exposure register

- **Producer:** `sample` writes `exposure_register_proposed.csv` with `exposure_entries(config, sample)`. Columns: `EXPOSURE_COLUMNS` (the 16 columns of the three newest older files; the 03.03 file has fewer).
- **ID:** `EXP-0307-0001` to `EXP-0307-1000`, in the order of the target identity. It does not follow the record number.
- **Values, the same in every row:** purpose `training_screening`, type `individual_llm_labeling`, `material`, `component_remains_in_train`, inspection stage `activity_03_07_data_screening`, source `docs/decisions/011_training_screening_batch.md`, status from the configuration, date `PENDING_LABELING`. Reason: "Selected for labeling by Claude in Activity 03.07. Its raw before and after definitions are sent to Claude and shown in the results. No person judged it."
- **Never in it:** route, label, record number, size, hidden-character state or way of selection.
- **Filling:** during labeling the orchestrator copies the proposed file to the path in the configuration. After the last collection, and before `labels`, `PENDING_LABELING` is replaced by the date on which labeling ended, as `YYYY-MM-DD`. Nothing else may be edited.
- **Check:** `registered_exposure(config, sample) -> dict` compares the register file with `exposure_entries` built again. It refuses a missing, extra or double entry, an unapproved status, a partition other than `train`, any other changed value, a date that is not a date, and an exposure ID that an older register already uses. An update that an older register also names is allowed. The label manifest records the hash of the file.

## 9. Labels, summary and pages

| Function | Rule |
|---|---|
| `compared_answers(config, requests_dir, run_dir)` | The package must have stage `screening_requests` and the protocol summary of v1.0. `_assessments` gives the stored records. Each must equal `finalize_assessment` of `evaluate_response` of the raw answers in `responses-1.jsonl` and, if present, `responses-2.jsonl`, read with `_read_responses` |
| `scanner_group(usage, route)` | Specification section 5. `standard_finding` stands for the route; not every such update has a finding after the update (ADR 011, correction) |
| `screening_rows(config, sample_dir, requests_dir, run_dir)` | Order: isolation limit, sample, register, package belongs to the sample, answers, unanswered limit, `label_rows`, `_final_row`, the two new fields, `check_final_rows`. `record_set` is `screening_batch_1`, `origin` is `real_update` |
| `screening_summary(rows, pilot_rows, sample_manifest, made_up)` | `this_batch`, `activity_03_06` and `total`, each from `_real_counts` plus `scanner_groups`; `this_batch` also by `selected_by`; `over_size_limit` by route; notice; limits. Takes only 03.06 rows with origin `real_update`. Stops if a target is in both sets |
| `screening_limits(counts)` | The eight limits of ADR 011. The numbers of long definitions and of updates with hidden characters come from the sample manifest |

**Pages.** `build_screening_page(data)` fills the new template with `_policy_hash`, `_safe_json` and one pass of `re.sub`, as `build_results_page` does, and with the same strict policy.

- **Reuse of the 03.06 code without changing it:** the script is `labeling_pilot_results_page.js` without its last line `start();`, followed by `data_screening_page.js`. The style is the old file followed by the new one. The build stops if the old script does not end with exactly that line. The new script adds names with `Object.assign(NAMES, ...)` and defines its own start function, `startScreening`.
- **Start page `results.html`:** notice, summary, limits, all M and U records with Claude's reason (or the sentence that there are none), then the list with four filters, a search and a reset button. The search covers number, tool name, reason and cited fields. It does not cover definitions, because they are only on the record pages; the page says so.
- **Record pages `records-01.html` and on:** `page_entry(row, request)` plus the two new fields, in the order of the record number. A page is closed at `records_per_file` records, or earlier if the next record would pass `most_bytes`. A link is `records-03.html#S0123`; the script opens the named record on load and on `hashchange`. Each page links to the start page, the previous and the next page.
- **Last check before writing:** no file is larger than `most_bytes`, and no target, server or group ID of a row is in its record page or the start page.

Measured with the seeds above: all record data together is 17.4 MB, the largest page of 50 records about 1.1 MB, and the largest single record 0.13 MB. No remaining update within the size limit has its own target, server or group ID in its text, so the last check will not stop on tool text.

## 10. Criteria, functions and tests

Tests are in `tests/unit/test_histor_data_screening.py`, unless marked R (real data) or B (browser).

| # | Function | Main tests |
|---|---|---|
| S-01 | Documents; `load_screening_config` | `test_adr_011_names_the_five_registers`, `test_a_changed_codebook_or_protocol_is_refused`, R `test_accepted_files_keep_their_hashes` |
| S-02 | `load_screening_config` | `test_the_real_configuration_pins_every_input`, `test_a_missing_or_changed_input_stops_every_stage` |
| S-03 | `remaining_updates`, `select_screening`, `read_screening_sample` | `test_the_frame_holds_only_unlabeled_training_updates_within_the_limit`, R `test_the_real_sample_follows_every_rule` |
| S-04 | `select_screening` | `test_priority_and_changed_hidden_updates_are_taken_first`, R as S-03 |
| S-05 | `select_screening` | `test_the_draw_keeps_the_group_and_cluster_limits`, R as S-03 |
| S-06 | `select_screening`, `number_screening` | `test_the_sample_does_not_depend_on_the_row_order`, R `test_two_real_builds_are_identical` |
| S-07 | `run_sizes` | `test_the_size_table_covers_every_remaining_update`, `test_the_size_limit_is_inclusive`, R `test_the_real_size_table_covers_every_remaining_update` |
| S-08 | `run_screening_requests` | `test_a_message_holds_only_the_prompt_and_the_pair`, `test_planted_selection_text_never_reaches_a_message`, R `test_real_messages_hold_only_the_allowed_keys` |
| S-09 | `export_screening`, `check_fixtures` | `test_export_needs_six_matching_fixtures` |
| S-10 | `collect_screening`, `isolation_breaks` | `test_clean_sessions_in_several_folders_are_collected`, `test_a_bad_session_stops_the_run`, `test_the_eleventh_broken_isolation_stops_the_run` |
| S-11 | `compared_answers`, `screening_rows` | `test_rows_equal_the_raw_answers`, `test_a_changed_label_file_is_refused`, `test_fifty_unanswered_records_stop_the_label_stage` |
| S-12 | `usage_of`, `priority_reasons`, `scanner_group` | `test_usage_and_scanner_group`, R `test_the_standard_group_is_described_as_the_evidence_shows` |
| S-13 | `screening_summary` | `test_summary_totals_equal_the_label_files`, `test_summary_holds_counts_only` |
| S-14 | `build_screening_page`, `run_screening_pages` | `test_page_files_keep_both_limits`, B tests of T-18 |
| S-15 | `exposure_entries`, `registered_exposure` | `test_the_register_must_fit_the_sample`, R `test_the_real_register_fits_the_sample` (skipped until the file exists) |
| S-16 | `write_manifest`, `write_request_package` | `test_old_manifests_keep_their_activity`, `test_no_file_under_data_is_tracked`, R `test_accepted_outputs_build_again` |
| S-17 | | The commands of the owner's test plan |
| S-18 | `collect_screening`, `open_screening`, `export_screening` | `test_the_run_continues_after_a_stop` |

## 11. Tests by test case

Split a case into parameters where that is clearer. Keep the names, because the reviewer looks for them.

| ID | Test functions |
|---|---|
| T-01 | `test_adr_011_names_the_five_registers`; `test_a_changed_codebook_or_protocol_is_refused` (one character each) |
| T-02 | `test_the_real_configuration_pins_every_input`; `test_a_missing_or_changed_input_stops_every_stage` (each input, missing and changed); `test_a_defective_number_is_refused` (zero, negative, text, missing, `true`); `test_protocol_v0_3_is_refused` |
| T-03 | `test_the_size_table_covers_every_remaining_update`; `test_the_size_limit_is_inclusive` (60,000 and 60,001); `test_a_missing_or_changed_definition_stops_the_size_table` |
| T-04 | `test_the_frame_holds_only_unlabeled_training_updates_within_the_limit`; `test_a_planted_held_out_update_is_never_opened`; `test_identity_is_server_tool_and_change` |
| T-05 | `test_priority_and_changed_hidden_updates_are_taken_first`; `test_taken_first_edge_cases` (none exist, one over the limit, two in one cluster); `test_more_taken_first_than_the_batch_stops` |
| T-06 | `test_the_draw_keeps_the_group_and_cluster_limits`; `test_draw_edge_cases` (one very large group, a cluster across two groups, a cluster used in 03.06); `test_too_few_updates_stop_with_both_numbers` |
| T-07 | `test_the_sample_does_not_depend_on_the_row_order`; `test_another_seed_gives_another_sample`; `test_two_builds_are_identical` (other working folder); `test_an_existing_output_is_refused` |
| T-08 | `test_only_the_allowed_columns_are_loaded` (records the `columns` of each Parquet read); `test_added_label_columns_are_never_read` |
| T-09 | `test_a_message_holds_only_the_prompt_and_the_pair`; `test_planted_selection_text_never_reaches_a_message`; `test_hidden_characters_and_long_lines_survive` |
| T-10 | `test_export_needs_six_matching_fixtures` (six; five; a run of v0.3; unfinished; none given) |
| T-11 | `test_clean_sessions_in_several_folders_are_collected`; `test_a_bad_session_stops_the_run` (other model, wrong effort, extra file, second instruction, two answers, damaged file); `test_a_cut_message_is_a_failed_attempt` |
| T-12 | `test_ten_broken_isolations_get_one_retry`; `test_the_eleventh_broken_isolation_stops_the_run` (and `open`, `export` and `labels` after it); `test_a_later_session_with_broken_isolation_counts`; `test_a_bad_answer_is_never_a_label` |
| T-13 | `test_the_run_continues_after_a_stop` (export, labeling, collection, retry); `test_a_session_folder_given_twice_or_left_out` |
| T-14 | `test_forty_nine_unanswered_records_are_reported`; `test_fifty_unanswered_records_stop_the_label_stage`; `test_a_failed_record_is_never_an_l` |
| T-15 | `test_rows_equal_the_raw_answers`; `test_a_changed_stored_answer_stops`; `test_a_changed_label_file_is_refused` (label, reason, version, missing, extra, double, planted human status) |
| T-16 | `test_usage_and_scanner_group` (every usage, both groups, each priority reason, priority route with L, M and U); `test_an_unknown_route_stops` |
| T-17 | `test_summary_totals_equal_the_label_files`; `test_summary_with_empty_groups`; `test_known_cases_are_never_added`; `test_summary_holds_counts_only` |
| T-18 | `test_page_files_keep_both_limits` (50, 51, 1,000 records, closed early by size, one record too large); `test_an_identifier_in_a_page_stops_the_build`; `test_the_base_script_must_end_with_its_start_call`. B: `test_every_link_opens_its_record`, `test_each_filter_and_all_together`, `test_search_and_no_match`, `test_m_and_u_records_are_at_the_top`, `test_the_start_page_shows_the_summary_numbers`, `test_each_kind_of_record`, `test_tool_text_and_reasons_are_inert` (also the table of M and U records), `test_pages_are_offline`, `test_a_text_of_60000_characters`, `test_the_notice_is_always_visible` |
| T-19 | `test_the_register_must_fit_the_sample` (missing, double, unapproved, held-out, pending date, changed value); `test_an_update_in_an_older_register_is_allowed_and_counted`; `test_entries_do_not_show_the_selection` |
| T-20 | `test_no_claim_words` (page sources, limits, summary, command output); `test_the_notice_and_the_limits_in_words`; `test_no_text_claims_a_finding_for_the_whole_standard_group`; `test_reports_say_not_checked` |
| T-21 | `test_full_rehearsal_through_the_command` |

**Made-up data.**

- Rule tests use plain rows with `evidence_row` from `tests/pilot_support.py`.
- The rehearsal uses `make_check_project`, a made-up 03.06 label file and a small `batch.size`. The project needs new made-up columns (`duplicate_cluster_id`) and a v1.0 protocol file with the made-up evidence hash. Extend the helper without changing its defaults.
- The tests for 49, 50, 10 and 11 records set the two limits lower in the made-up configuration. One plain test checks that the real configuration says 50 and 10.
- The page tests with 1,000 records build the data directly from made-up rows.

## 12. Regression builds (S-16)

`test_accepted_outputs_build_again` builds each output in a scratch folder. Data files must be identical; a manifest may differ only in `code_sha256`, `execution` and the Git revision.

| Output | Built with |
|---|---|
| 03.05 trial r1 (`llm_assessment/trial-requests-r1-20261229`, `trial-assessments-r1-20261229`) | `run_trial_preparation`, `run_assessment_ingest` |
| r4 pilot sample | `run_sample` |
| r1 Claude label file | `run_label_file` |
| r2 attack result | `run_outside_result` |
| The three 03.06 closing outputs | `run_final_labels`, `run_summary`, `run_results_page` |

Existing real-data tests already cover some of these; do not repeat a build that one of them makes. The closing outputs record the hash of each module in `code_sha256`, so those of the two changed files will differ. This is expected.

## 13. Points to know

| # | Point | Handling |
|---|---|---|
| A-1 | The owner's table names `labeling_pilot_closing.py` as the place of the label-file gap | The file stays unchanged (section 1) |
| A-2 | S-15 asks for one entry in the new register, and T-19 lists "update already in an older register" | Allowed, because the frame rule allows earlier exposure. Both numbers of section 5 are reported |
| A-3 | The eleventh broken isolation is written to the journal as a failed attempt before the stop | Its answer is not used, and no later stage runs |
| A-4 | `run_screening_sample` cannot know the labeling date | Section 8, filling |
| A-5 | `finished_dir` leaves a `.partial` folder after a stop, and a new build refuses it | Use a new output name. Nothing is deleted |
