# Implementation Report: Claude Labels with a Blind Check by the Owner

**Task ID:** `histor_labeling_pilot`. **Research location:** Phase 03 / Activity 03.06. **Date:** 2026-12-31.
**Status:** built, reviewed twice (CHANGES REQUIRED) and corrected in rounds 1 and 2 (sections 10 and 11). The next re-review is pending. Claude has labeled no record.
**Base revision:** `1667624` on `main`. Nothing is committed; the review covers the working-tree changes in section 2.
**Implements:** the [plan](histor_labeling_pilot_claude_plan.md), under [ADR 009](../../docs/decisions/009_claude_labels_with_owner_check.md) and [codebook v0.5](../../docs/research/histor_labeling_methodology_and_codebook_v0_5.md).

## 1. Result

- All stages from the request package to the comparison exist and run on made-up data.
- On real data only the packages were built, twice, with identical files. All 100 rebuilt messages are byte-identical to r4. A test export of the 94 sendable messages was also made twice.
- All tests of the test plan pass. Both new modules have 100% coverage.
- `ruff format --check .` still exits with 1, for the one old file that the test plan names.

**Not run:** any labeling subagent, on the fixtures or on pilot records; every stage from `collect` onward on real data; the owner's check. All answers, session records and judgments used in tests are made up.

## 2. Changes

| Area | Files |
|---|---|
| New code | `src/mcp_history_security/data/histor/labeling_pilot_subagent.py`, `src/mcp_history_security/data/histor/labeling_pilot_check.py`, `pipelines/histor_labeling_pilot_check.py` |
| New settings | `configs/labeling/histor_llm_assessment_v0_3.yaml`, `configs/labeling/histor_labeling_pilot_check.yaml` |
| Changed code | `labeling_pilot_analysis.py` (REV-003), `labeling_pilot_page.py` and `labeling_pilot_page.js` (texts for one checker) |
| New tests | `tests/unit/test_histor_labeling_pilot_subagent.py` (205), `tests/unit/test_histor_labeling_pilot_check.py` (80), `tests/integration/test_histor_labeling_pilot_check_real_data.py` (6) |
| Extended tests | `tests/integration/test_histor_labeling_pilot_browser.py` (10 added), helpers in `tests/pilot_support.py` |

Codebook v0.5 and the run log are not part of this build. ADR 009 and the plan were written before it and corrected in rounds 1 and 2. No dependency was added.

**Edited existing tests: none.** No expected value changed. The browser file has new imports and new tests at its end. The shared helper `make_project` accepts longer text for single made-up tools; its default is unchanged.

**REV-003.** Rows about the whole enriched sample keep count, denominator and value, and have no interval. No existing test expected one.

## 3. Verification

Results after round 2.

| Command | Result |
|---|---|
| `uv run pytest -q` | 911 passed, 24 skipped |
| The same with `HISTOR_GOLDEN=1 HISTOR_PILOT=1`, in two parts | 4 passed, 1 skipped; and 927 passed, 3 skipped |
| Browser tests, with Playwright and Chromium | 26 passed |
| Channel tests, with the `assessment` group | 41 passed |
| Coverage run | 911 passed, 24 skipped |
| `uv run ruff check .` | Passed |
| `uv run ruff format --check .` | 1 file would be reformatted: `histor_labeling_methodology_codebook_corrections.md` (known, old) |

- The commands ran at the same time through a script, each in its own environment. The browser and R10 parts used four workers.
- Skips in the default run: 21 need `HISTOR_GOLDEN` or `HISTOR_PILOT`, or a path; 1 file needs Playwright and 2 tests need `anthropic`. All of these ran in the other commands, except one R10 test that needs `HISTOR_AUDIT_OUT`. That test was not run.
- The first full run had one failure: my new real-data test expected the wrong stage name for the fixture package. I corrected the test, not the code.

### Coverage

| Module | Coverage | Target | Uncovered lines |
|---|---:|---:|---|
| `labeling_pilot_subagent.py` | 100% | 95% | None |
| `labeling_pilot_check.py` | 100% | 95% | None |
| `labeling_pilot_analysis.py` | 97% | 97% | 686, 760, 787, 789, 861, 876 |
| `llm_assessment.py` | 96% | 96% | 148, 159, 168, 170, 194, 268, 282-283, 377, 502, 806-807, 879, 894, 1079, 1108, 1114 |
| `labeling_pilot_channel.py` | 96% | 95% | 71, 75, 92, 117-118, 339 |
| `labeling_pilot_review.py` | 95% | 95% | 321, 370, 391, 434, 541, 544-545, 567, 630, 634, 659, 690, 694, 724 |
| `labeling_pilot_page.py` | 94% | 94% | 164, 171, 195, 233, 277, 358, 365, 497, 503, 531 |
| `labeling_pilot_sample.py` | 88% | 87% | 192, 200, 207, 210, 213, 216, 247, 249, 292-293, 334, 351, 489-531, 570, 664, 682, 744, 800, 803, 967 |

The uncovered lines are in code that existed before. None is a line that this build changed. I added no test only to raise a number. The page script is JavaScript and is not in these figures; the browser tests run it.

### Temporary defects

Thirteen defects were made one at a time in a scratch copy. The two new unit test files caught each one: a changed page record, a wrong probability, a wrong number of U records, a wrong status, ignored weights, a third retry, an unchecked effort, an unchecked content block, an accepted foreign tool, two accepted answers, a record outside training, an accepted foreign export, and REV-003 undone. The reviewer later made 24 more in the first version; all were caught. Sections 10 and 11 list the defects of rounds 1 and 2.

### Regression on real data

| Check | Result |
|---|---|
| r4 sample built again with the unchanged command | `sample.jsonl`, `record_map.csv` and `exposure_register_proposed.csv` identical |
| r4 requests built again with protocol v0.2 | `requests.jsonl` and `assessor_messages.jsonl` identical |
| Trial r1 of Activity 03.05 | All ten data files identical |
| Codebook v0.3 and v0.4, protocols v0.1 and v0.2 | Hashes unchanged, checked by a test |

The trial needs the option `--profile-training-requests`. Without it `request_statistics.csv` is shorter; that was a mistake in my first call.

## 4. Data results

| Folder under `data/interim/histor/labeling_pilot/` | Requests | Over the limit | `-repeat` folder |
|---|---:|---:|---|
| `SEALED-DO-NOT-OPEN-claude-requests-r1-20261231` | 100 | 6 | All files identical, with the manifest |
| `SEALED-DO-NOT-OPEN-fixture-requests-r1-20261231` | 6 | 0 | All files identical, with the manifest |

**Test export.** 94 folders were written, twice, into scratch folders. The names and bytes were identical, and every file had the bytes of its message. A pilot export needs a passed fixture run, so a made-up one was used, in scratch only. These copies are deleted.

## 5. The session record check on real records

- **Probe run `wf_08111204-f18` (made-up messages).** Section 10 adds the later trials. Both sessions are read. Model, requested model and effort are confirmed, and only Read, Write and the final call occur. Both messages count as completely delivered. A message with one more line does not.
- **Read display, measured on made-up files.** The Read tool shows two things differently: it drops a byte order mark at the start, and the carriage return before a line feed. A page may also leave out the empty last line. The check allows for exactly these. Five files with such effects, very long lines and odd control characters count as delivered. Two files that were read only in part (193 and 9 lines never shown) do not.

## 6. Deviations from the plan

| # | Deviation | Reason |
|---|---|---|
| 1 | `open_folders` also takes the request package, `run_check_page` the run folder, and `check_fixtures` the configuration | Needed to write a lost message again, to search the page for Claude's rationales, and to check the protocol |
| 2 | The hash of the command file is in `input_sha256` | The shared list of code files names only the old command |
| 3 | The journal uses the request ID as its key, not the folder name | Same as the API channel |
| 4 | The ingest writes to a temporary folder that is then renamed | An interruption cannot leave half an ingest |
| 5 | The channel log also holds `seconds` and `session` | Shows which session gave an answer, and its time |
| 6 | Extra output `context_requests.jsonl` | The owner needs the list of these records in step 13 |
| 7 | `lock_owner_export` wraps `lock_export` and names every record that needs attention | The old error could stop at the first problem |
| 8 | `export` refuses a package of another protocol | Fails before Claude runs, not after |
| 9 | A session without the final call counts as failed when the workflow has ended | The plan covers only sessions that died |
| 10 | `open` refuses a folder with an answer that is not collected | Otherwise a second labeler could start for it |
| 11 | `rates.csv` also has the agreement for Claude's L labels | It is the complement of the "M or U" row, and is needed in the weighted estimate |

## 7. Limits and risks

- No labeler has yet run through the whole tool. The parser was checked on 20 real sessions with made-up messages, short and long.
- If two sessions **finish** for one record, the run stops and no tool can clear it. The orchestrator must start labelers only for the folders that `open` lists.
- The check proves which tools a labeler used. It cannot remove the project context that Claude Code itself adds to a subagent.
- The session format belongs to Claude Code and can change. The check then stops the run instead of accepting an answer.
- The page shows its number of records, which can hint at the label mix (plan, section 7).
- With 15 or more M labels no U record is checked, and there is no estimate for all records.
- The manifests hold code hashes. If a review fix changes the code, the packages keep the old ones. Data files can be compared again with the real-data test.

## 8. Criteria and evidence

| Criterion | Evidence |
|---|---|
| C-01 | `test_adr_names_every_changed_rule_and_limit`. ADR 009 was written before this build |
| C-02 | `test_label_rules_and_page_extract_equal_v0_4_word_for_word` |
| C-03 | `test_real_configuration_uses_v0_3_and_one_checker`, `test_a_changed_protocol_is_refused`, `test_messages_equal_the_accepted_ones_byte_for_byte` |
| C-04 | `test_export_writes_one_message_per_folder_and_withholds_the_long_one`, `test_any_other_access_stops_the_run`, `test_a_second_instruction_stops_the_run`, `test_a_call_to_the_advisor_stops_the_run`, delivery tests. Not yet shown with real labelers |
| C-05 | `test_another_or_unknown_model_stops_the_run`, `test_another_model_always_stops_but_loses_no_clean_answer` |
| C-06 | `test_defective_answers_get_a_status_and_never_a_label`, `test_refused_and_cut_off_answers_fail_with_the_reason`, `test_a_refusal_in_an_error_line_is_a_refused_attempt` |
| C-07 | `test_an_interrupted_run_repeats_and_loses_nothing`, `test_an_interruption_during_the_ingest_is_repaired`, `test_a_violation_stops_the_run_but_loses_no_clean_answer`, `test_a_restarted_labeler_uses_up_the_attempt` |
| C-08 | `test_label_file_has_one_row_with_source_and_status`, `test_forbidden_label_rows_are_refused` |
| C-09 | `test_check_sample_follows_the_rules`, `test_repeated_draws_match_the_stated_probability` |
| C-10 | The four `test_a_planted_*` page tests, `test_order_and_numbers_do_not_depend_on_the_label_group` |
| C-11 | `test_owner_page_*` in the browser |
| C-12 | `test_a_defective_export_is_refused`, `test_a_changed_locked_file_gives_no_results` |
| C-13 | `test_rehearsal_gives_the_known_result`, `test_differences_hold_both_reasons` |
| C-14 | `test_weighted_agreement_by_hand`, `test_rates_have_count_denominator_and_interval`, `test_whole_sample_rows_have_counts_but_no_interval` |
| C-15 | `test_generated_files_claim_no_more_than_agreement_with_the_owner` |
| C-16 | `test_a_held_out_record_stops_every_stage`, `test_every_record_is_a_training_record`, hash tests |
| C-17 | `test_outputs_stay_out_of_git` |
| C-18 | Section 3; no existing test was edited |
| C-19 | Coverage table; strength checks by the reviewer and in sections 10 and 11 |
| C-20 | `test_two_runs_in_different_folders_give_identical_files`, `test_repeated_runs_are_identical` |

## 9. Stage commands for steps 9 to 11

Run from the repository root. `WORK` is a folder outside the repository. `FIXTURE_SESSIONS` and `PILOT_SESSIONS` are the folders of the Workflow runs, `~/.claude/projects/<project>/<session>/subagents/workflows/<run>`. Each may hold only sessions of its own kind, because an unknown message folder stops the run. After a resume in a new workflow, repeat `--session-dir` for every folder.

```bash
P=data/interim/histor/labeling_pilot
S=$P/SEALED-DO-NOT-OPEN
SAMPLE=$S-sample-r4-20261230
check() { uv run python pipelines/histor_labeling_pilot_check.py "$@"; }

# Step 9a: the six fixtures. Both request packages already exist.
FIX=(--requests-dir $S-fixture-requests-r1-20261231 --run-dir $S-fixture-run-r1-20261231 --work-dir $WORK/fixtures)
check export "${FIX[@]}"
check open "${FIX[@]}"        # start one labeler for each listed folder, with the Workflow call of the pilot
check collect "${FIX[@]}" --session-dir $FIXTURE_SESSIONS --workflow-ended
# If retry_pending is above 0: export, open, label and collect once more.
check check-fixtures --run-dir $S-fixture-run-r1-20261231

# Step 9b: the pilot records.
RUN=(--requests-dir $S-claude-requests-r1-20261231 --run-dir $S-claude-run-r1-20261231 --work-dir $WORK/pilot)
check export "${RUN[@]}" --fixture-run-dir $S-fixture-run-r1-20261231
check open "${RUN[@]}"        # start labelers for the listed folders, five at a time
check collect "${RUN[@]}" --session-dir $PILOT_SESSIONS   # after the first sessions, while others still run
check collect "${RUN[@]}" --session-dir $PILOT_SESSIONS --workflow-ended
# After an interruption: collect --workflow-ended, open, label only what is listed, collect.
# If retry_pending is above 0: export (same options), open, label and collect once more.

# Step 9c: label file, check sample and page.
IN=(--sample-dir $SAMPLE --requests-dir $S-claude-requests-r1-20261231 --run-dir $S-claude-run-r1-20261231)
check labels "${IN[@]}" --output-dir $S-claude-labels-r1-20261231
check select --labels-dir $S-claude-labels-r1-20261231 --output-dir $S-check-selection-r1-20261231
check page "${IN[@]}" --selection-dir $S-check-selection-r1-20261231 --output-dir $P/check-page-r1-20261231

# Step 10: after the owner's export of labeling_owner.html.
check lock --export $EXPORT --page-dir $P/check-page-r1-20261231 --lock-dir $P/check-locks-r1-20261231

# Step 11: final label file and comparison.
LOCKED=(--page-dir $P/check-page-r1-20261231 --lock-dir $P/check-locks-r1-20261231)
check labels "${IN[@]}" "${LOCKED[@]}" --output-dir $P/check-labels-r1-20261231
check compare "${IN[@]}" --labels-dir $S-claude-labels-r1-20261231 --selection-dir $S-check-selection-r1-20261231 "${LOCKED[@]}" --output-dir $P/check-results-r1-20261231
```

If `collect` stops, the clean answers are stored and the error names the working folders. Report it to the owner. `open` still lists the folders that never ran. Only after the owner's decision, and only for a broken isolation, repeat `collect` with `--fail-isolation-violations`. For another model there is no option.

**Rules for step 9**, from the reviewer (section A5 of the review), adapted to round 2:

1. Repeat `--session-dir` for every workflow folder in every `collect` call. A stop now lasts without this, but the count of unknown errors and a second answer for a finished record still need all folders.
2. If `collect` finishes with all folders still open, start one labeler first. Start the rest only when it gets a reply.
3. Run the fixtures through exactly the same Workflow call as the pilot: every tool blocked except Read and Write (`disallowedTools`).
4. After about five pilot sessions, run `collect` without `--workflow-ended`. If Claude Code adds other text to the task, this shows it early.
5. If a stop says "a second instruction", look at the kind of the line before asking the owner.

**Unreadable session files**

- `empty_session_files` in the output of `collect`: a labeler died before its task was recorded. Nothing needs to be moved or deleted. When the workflow has ended, `open` offers its folder again.
- An empty file beside an answer: the run stops with "an answer without a session record", because nothing shows which model wrote it. Report it to the owner.
- A file with an unreadable line: the clean answers are stored and the run stops at that folder. There is no option, because the model cannot be shown. Report it to the owner. Do not remove the file.

Omit `--workflow-ended` while a labeler is still running. `labels` stops when 10 or more sent requests have no complete answer.

The two packages were built with `check requests --sample-dir $SAMPLE --source-requests-dir $S-requests-r4-20261230 --output-dir …` and `check fixtures --output-dir …`.

## 10. Corrections, round 1

Step 8 of the owner's document, on 2026-12-31. It answers REV-101 to REV-105 of the [review](../reviews/histor_labeling_pilot_claude.md). Claude was run on nothing, and no pilot text was opened.

| Finding | Correction | Tests in `test_histor_labeling_pilot_subagent.py` |
|---|---|---|
| REV-101 | `collect` stores all clean answers, then stops and names the working folders. Repeated calls behave the same. `open` lists the folders that never ran and names the stopped ones. `--fail-isolation-violations` records a violation as a failed attempt with one retry; its answer is never used. Another model or effort always stops | `test_a_violation_stops_the_run_but_loses_no_clean_answer`, `test_only_the_explicit_option_turns_a_violation_into_a_failure`, `test_a_violation_in_the_retry_leaves_the_record_unavailable`, `test_another_model_always_stops_but_loses_no_clean_answer`, `test_a_late_violation_needs_the_option_and_changes_no_answer` |
| REV-102 | A refusal or cut-off in an error line ends the attempt, with its reason and category. An account error leaves the folder open without limit. Any other error without a reply does so once; the second ends the attempt | `test_a_refusal_in_an_error_line_is_a_refused_attempt`, `test_a_usage_limit_leaves_the_folder_open`, `test_an_unknown_error_is_not_repeated_without_limit` |
| REV-103 | The earliest attempt counts, later sessions are kept as copies, and the normal retry follows. Two finished sessions still stop the run | `test_a_restarted_labeler_uses_up_the_attempt`, `test_two_finished_sessions_always_stop_the_run`, `test_a_second_answer_is_found_without_the_first_session_record` |
| REV-104 | After the task, only results of the session's own calls and seven fixed texts of Claude Code are allowed, word for word | `test_a_second_instruction_stops_the_run`, `test_a_message_queued_before_the_task_stops_the_run`, `test_the_fixed_texts_of_the_harness_are_allowed` |
| REV-105 | One new row in ADR 009 names AC-21, AC-28, AC-30 and AC-31 | `test_adr_names_every_changed_rule_and_limit` |

**Found beside the findings**

- A message to a running subagent is not recorded as a `user` line. Claude Code writes an attachment of type `queued_command`. The correction that the review proposed would have missed it. I saw this form in session records of the project's own subagents. It now stops the run.
- A call to `advisor` stops the run as `tool_use`, as `server_tool_use` and as its result block, also inside an error line. An error line with `server_tool_use` was accepted before. Test: `test_a_call_to_the_advisor_stops_the_run`.
- The channel log now has `offered_tools`, for information only.

**Proof that the tests work.** Seventeen temporary defects, each undoing one part of these corrections, were made one at a time in scratch copies. At least one test failed for every one. The unchanged copy passed all 172 tests.

**Changed expectations.** Two tests of this build described the old rule that nothing is stored before every session has passed:

| Test | Before | Now |
|---|---|---|
| `test_nothing_is_stored_when_one_session_fails_its_check` | No journal after a violation | Removed; replaced by the first test for REV-101 |
| `test_two_answers_for_one_record_stop_the_run` | 2 answers collected after the second session is removed | 1 collected, because the clean one is already stored; 2 stored in all |

**Real sessions with made-up messages** (untracked check, counts only)

| Run | Clean | Refused | Offered tools |
|---|---:|---:|---|
| `wf_08111204-f18` | 2 | 0 | 18 |
| `wf_2ca92cb3-1c5` | 9 | 0 | 18 |
| `wf_e207fb7a-1fc` | 1 | 2 (Bash) | 18 |
| `wf_335d047d-9e7`, shell blocked | 4 | 0 | 16 |
| `wf_aa3c0724-87e`, full block list | 2 | 0 | 4: Read, Write, `SubagentHandback`, `advisor` |

All 18 clean sessions give a returned answer with the whole message delivered. Three of them read the file twice. After the task they contain only tool results and one reminder about `SubagentHandback`, in two wordings.

**Data.** The request packages did not change and were not rebuilt. The real-data tests, which compare the data files, pass. The package manifests keep the old code hashes.

**Not verified**

- The line format of a real refusal, usage limit or other API error has not been observed. The form in the tests comes from the review and from texts in the installed program. If a usage limit is recorded without one of the known names (seven since round 2), it counts as an unknown error.
- Three kinds of fixed text are allowed: the `SubagentHandback` reminder, a second reminder to hand back, and four interruption notes. The first two were observed; the interruption notes come from the program. A new wording stops the run.
- Of the attachment types, only `queued_command` is refused. Others, such as the notice about a partly shown file, are context from Claude Code and are kept in the session copies.
- A session record with another task or an unknown folder still stops `collect` before anything is stored. Nothing is lost; name the right folder. (Round 2 changed this for damaged and empty files.)

**For the owner:** may a labeler that used another tool on its own file be retried once? Not needed unless it happens. Until then the strict rule holds.

## 11. Corrections, round 2

On 2026-12-31, for REV-106 to REV-110 of the re-review (Part A of the [review](../reviews/histor_labeling_pilot_claude.md)). Claude was run on nothing, no pilot text was opened and no package was rebuilt. The tests are in `test_histor_labeling_pilot_subagent.py` unless another file is named.

| Finding | Correction | Tests |
|---|---|---|
| REV-106 | The denied result now belongs to the tested call, and the message is matched. A new test checks the order of the reported problems | `test_any_other_access_stops_the_run`, `test_the_gravest_problem_is_reported_first` |
| REV-107 | The sessions of a stopped folder are copied to the run folder and judged again in every call until the record has a result | `test_a_stop_lasts_when_a_later_call_omits_its_session`, `test_the_option_ends_a_stop_also_when_its_session_is_omitted`, `test_a_stop_ends_when_its_cause_was_a_missing_session_record`, `test_a_newer_record_of_a_stopped_session_replaces_the_kept_one` |
| REV-108 | `user` lines after a refusal or cut-off are not judged. Tool calls, queued messages and the model still are. An answer of such a session is never used | `test_a_continued_refusal_or_cut_off_is_no_violation`, `test_a_refusal_hides_no_other_violation` |
| REV-109 | `server_error`, `overloaded`, `model_not_found` and `oauth_org_not_allowed` leave the folder open, like a usage limit. Any other kind keeps the limit of two | `test_a_usage_limit_or_an_outage_leaves_the_folder_open`, `test_an_unknown_error_is_not_repeated_without_limit` |
| REV-110 | An empty file is no attempt and is counted. A file with an unreadable line stops the run after the clean answers are stored | `test_an_empty_session_file_is_no_attempt`, `test_an_answer_beside_an_empty_session_file_is_not_accepted`, `test_a_damaged_session_stops_after_the_clean_ones_are_stored`, `test_a_damaged_file_without_a_folder_is_reported` |

**Check of every negative test in the two unit test files.**

- I listed the exception that each `pytest.raises` really received, with the line that raised it. I found no other test that passed because of a different check. Three cases of `test_a_defective_export_is_refused` matched a text that hides which check failed; they now name it.
- Tests that matched no message, or one that several checks share, now match the exact one.
- A script made 194 defects in the two new modules: it removed every `raise`, and every single part of each `and`/`or` condition, one at a time. No removed `raise` survived. At first 33 condition parts did. New cases cover the 14 that guard a check, for example another model behind the error flag, a second frame line, a foreign path for only one of the two files, and message lines shown by a Read of the answer file.
- 19 parts still survive. Five are in the notes and counts of `labeling_pilot_check.py`. The others are defaults for missing fields or are covered by a second check.

**Defects.** 69 named defects were made one at a time in scratch copies: my 17 of round 1, the reviewer's 37 and 15 new ones. 68 were caught, with both that the reviewer had found missed. The other one, relative paths, is the one for which the reviewer sees no way to matter.

**Changed expectation.** In `test_two_answers_for_one_record_stop_the_run`, `collect` worked again after the second session file was deleted. Now it still stops, because REV-107 asks for exactly that. The second part of the test uses the other record.

**Real sessions with made-up messages.** The same result as in round 1: 18 clean, 2 refused.

**Limits**

- A stop for another model, an unreadable session or two finished answers cannot be cleared by any command. This is intended.
- A second answer for a record that already has its result stops only the calls that name its session.
- An error that comes from the record but is reported as `server_error` would leave its folder open every time. `open` keeps showing it.
- The names of the error kinds come from the installed program. No real error line has been observed.
