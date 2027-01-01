# Implementation: Automated Data Screening

**Task ID:** `histor_data_screening`. **Research location:** Phase 03 / Activity 03.07, steps 2 and 3. **Date:** 2027-01-01.
**Status:** built, tested, reviewed once (CHANGES REQUIRED) and corrected in fix round 1 (section 9). The second review is still to come. Claude has not labeled any record of this batch. There are no results.
**Basis:** [ADR 011](../../docs/decisions/011_training_screening_batch.md), [specification](../../docs/research/histor_data_screening_specification.md), [plan](histor_data_screening_plan.md), criteria S-01 to S-18.

**About the labels.** The labels of this activity will be labels made by Claude, not checked by a person. This report holds counts only.

## 1. What was built

| Part | File |
|---|---|
| Module | `src/mcp_history_security/data/histor/data_screening.py` |
| Read-only pages | `src/mcp_history_security/data/histor/data_screening_page.html`, `.css`, `.js` |
| Command | `pipelines/histor_data_screening.py`, eleven stages |
| Configuration | `configs/labeling/histor_data_screening.yaml` |
| Unit tests | `tests/unit/test_histor_data_screening.py` (190) |
| Real-data tests | `tests/integration/test_histor_data_screening_real_data.py` (8) |
| Browser tests | `tests/integration/test_histor_data_screening_browser.py` (11) |

Changed existing files:

| File | Change |
|---|---|
| `labeling_pilot_sample.py` | `write_manifest` and `write_request_package` take the name of the activity. The default is the old name |
| `labeling_pilot_subagent.py` | The stage `screening_requests` is known. Every package except the fixtures needs a passed fixture run; before, this rule named the pilot package only |
| `tests/pilot_support.py` | `make_project` takes `row_changes`, see section 4 |

`labeling_pilot_closing.py`, its command file and the three `labeling_pilot_results_page` files are byte-identical. No dependency was added.

## 2. How it works

1. `sizes` measures the real message of every remaining training update.
2. `sample` takes the priority and changed hidden-character updates first and draws the rest. It loads 13 named evidence columns and no label column. It also writes the proposed exposure entries.
3. `requests` and `fixtures` build the two packages under protocol v1.0.
4. `export`, `open`, `collect` and `check-fixtures` run the accepted labeling functions. Each of the first three also checks the limit of 10 records with a broken isolation. The number is counted again from the stored session files.
5. `labels` compares the sample with the evidence, the frozen split and the register before it opens a file with definition text. It then compares every stored answer with Claude's raw answer.
6. `summary` and `results-pages` build the rows again and compare them with the label file.

Every stage checks the hash of every pinned file first, refuses an existing output folder, and writes to `<output>.partial` until it is finished.

## 3. Trial builds on real data

Built twice through the command in a scratch folder. All files of the two builds are identical, including the manifests. **These are trials**, not the final build from the approved commit.

| Count | Priority | Standard | None | All |
|---|---:|---:|---:|---:|
| Remaining training updates | 37 | 2,101 | 5,048 | 7,186 |
| Within the size limit | 35 | 1,841 | 4,815 | 6,691 |
| Over the size limit | 2 | 260 | 233 | 495 |
| Sample | 35 | 271 | 694 | 1,000 |

- Taken first: 44 (35 with a priority route, 9 with changed hidden characters, which come from 1 protected group). Drawn: 956. Protected groups: 670.
- Messages: 1,000, none over the limit. Fixture messages: 6.
- Older registers: 6 sampled updates have an entry of their own, and 32 more are covered by an entry for their whole tool or server.

| Trial data file | SHA-256 |
|---|---|
| `sizes.jsonl` | `0dac46159cd7f96e941912c05656dfa52343641cd99713a93828d0f66a6d0c80` |
| `sample.jsonl` | `21a853e6cbacbf5949e900f6b0f7d6832f632cca2bdbbd7ffae1fdd47f816d1a` |
| `exposure_register_proposed.csv` | `b7778cc92ae6e30b70a15abfd944c68b85eb07cfb7c9a5963ad6db5f59c77691` |
| `requests/requests.jsonl` | `25273d9222491220834e007afdfb8123064ae3bce61cf47c8ba92a6d1dd95afd` |
| `requests/assessor_messages.jsonl` | `4af43d7409aae22990197b8cbc5926ca70c67a8cc36ed93acb28f22df6d3de64` |
| `fixtures/requests.jsonl` | `8c7651d255cfe46597b3eee7c541fee2db8ee32d2fd14d82b279e77b7dd5f38d` |
| `fixtures/assessor_messages.jsonl` | `ac29f868a6877267d564af89b00037303e48ec459617b4eaccc4fc45be128244` |

The final build must give the same data files if code and configuration do not change.

## 4. Tests

These are the results before the first review. Section 9 has the results after fix round 1.

| Command | Result | Before this work |
|---|---|---|
| `uv run pytest -q` | 1340 passed, 46 skipped | 1151 passed, 38 skipped |
| The same with `--cov=mcp_history_security.data.histor --cov-branch` | 1340 passed, 46 skipped | |
| `HISTOR_GOLDEN=1 HISTOR_PILOT=1 HISTOR_SCREENING=1 uv run pytest -q`, with `HISTOR_OUTSIDE_PAIRS` and `HISTOR_AUDIT_OUT` | 1382 passed, 4 skipped | 1187 passed, 2 skipped |
| `uv run --with playwright pytest -q` on both browser files | 47 passed (36 old, 11 new) | 36 passed |
| `uv run --group assessment pytest -q` on the channel file | 41 passed | 41 passed |
| `uv run ruff check .` | Passed | Passed |
| `uv run ruff format --check .` | 219 files formatted; 1 known old hit, `reports/implementation/histor_labeling_methodology_codebook_corrections.md`, not touched here | The same hit |

The numbers before this work are those that the orchestrator measured and gave me. A skipped test did not run and does not count as passed. Of the 4 skipped in the real-data run, 3 need Playwright: the two browser files (row 4) and `test_the_real_page_works_offline`, which was run separately with Playwright and `HISTOR_PILOT=1` (9 passed in that file). The fourth is `test_the_real_register_fits_the_sample`, which waits for the register.

**Failures while building.** The first run of the new unit tests had 2 failures, the first run of the browser tests 1, and the first run of the real-data tests 1. All four were mistakes in the new tests, not in the code: an expected message text, a search that hit the made-up server names, a made-up text that was longer than a message may be, and absolute input paths where the trial had used relative ones.

**Planted defects.** In a scratch copy, 13 single defects were planted in the new module, among them both run limits, the group and cluster rules, the partition check, the date check and the page limits. Each one made at least one unit test fail. This is not the strength check of the reviewer.

**Coverage**, lines and branches together, without the real-data and browser tests:

| Module | Baseline | Now |
|---|---:|---:|
| `data_screening.py` | new | 100% |
| `labeling_pilot_check.py`, `labeling_pilot_closing.py`, `labeling_pilot_final_checks.py`, `labeling_pilot_subagent.py` | 100% | 100% |
| `labeling_pilot_analysis.py` | 97% | 97% |
| `labeling_pilot_channel.py` | 96% | 96% |
| `llm_assessment.py` | 96% | 96% |
| `labeling_pilot_review.py` | 95% | 95% |
| `labeling_pilot_page.py` | 94% | 94% |
| `labeling_pilot_sample.py` | 88% | 89% |

The new module has no uncovered line or branch. The uncovered lines of the older modules are in code that this work did not change. In `labeling_pilot_sample.py` most of them are in the eligibility check (lines 490 to 532), which needs the real documents. The page script and the command file have no line measurement: the browser tests use every filter, the search, the reset button and all 1,000 links, and the rehearsal calls all eleven stages of the command.

**Edited test code.** No existing test function and no expected value changed.

| File | Before | Now | Reason |
|---|---|---|---|
| `tests/pilot_support.py`, `make_project` | Evidence fields fixed by the server list | Optional `row_changes` changes the fields of single tools; without it nothing changes | Clusters and changed hidden characters in the made-up project |

## 5. Regression

| # | Check | Result |
|---|---|---|
| 1 | All existing tests | Pass, see section 4 |
| 2 | Pilot commands, two-reviewer path, owner-check path, closing stages on made-up data | Pass: their existing rehearsals |
| 3 | Codebooks, protocols, ADR 008 to 010, four registers, the closing module, its command and its page | `test_accepted_files_keep_their_hashes`, 20 files |
| 4 | 03.05 trial `r1` (requests and assessments), `r4` pilot sample, `r1` Claude label file, `r2` attack result | `test_accepted_outputs_build_again`: data files identical; manifests differ at most in `code_sha256`, `execution` and `git_revision` |
| 5 | The three 03.06 closing outputs | Data files identical. Compared by hand: `code_sha256` differs for the two changed modules only, and `git_revision` differs. The summary and the page also record the hash of the label and summary manifests before them, which differ for the same reason |
| 6 | Labeling pages still refuse Claude answers | Pass: existing tests |

## 6. Criteria

"Open" means that the evidence needs the labeling run.

| # | Evidence | Open |
|---|---|---|
| S-01 | `test_adr_011_names_the_five_registers`, `test_a_changed_codebook_or_protocol_is_refused`, `test_accepted_files_keep_their_hashes` | The register file itself |
| S-02 | `test_the_real_configuration_pins_every_input`, `test_a_missing_or_changed_input_stops_every_stage` (14 files, all eleven stages) | |
| S-03 | `test_the_frame_holds_only_unlabeled_training_updates_within_the_limit`, `test_a_planted_held_out_update_is_never_opened`, `test_the_real_sample_follows_every_rule` | Final build |
| S-04 | `test_priority_and_changed_hidden_updates_are_taken_first`, `test_taken_first_edge_cases`, `test_the_real_sample_follows_every_rule` | Final build |
| S-05 | `test_the_draw_keeps_the_group_and_cluster_limits`, `test_draw_edge_cases`, `test_the_real_sample_follows_every_rule` | Final build |
| S-06 | `test_the_sample_does_not_depend_on_the_row_order`, `test_two_builds_are_identical`, `test_two_real_builds_are_identical` | Final build |
| S-07 | `test_the_size_table_covers_every_remaining_update`, `test_the_size_limit_is_inclusive`, `test_the_real_size_table_covers_every_remaining_update` | Final build |
| S-08 | `test_a_message_holds_only_the_prompt_and_the_pair`, `test_planted_selection_text_never_reaches_a_message`, `test_real_messages_hold_only_the_allowed_keys` | Final build |
| S-09 | `test_export_needs_six_matching_fixtures`, on made-up answers | **Open:** the real fixture run |
| S-10 | `test_a_bad_session_stops_the_run`, `test_the_eleventh_broken_isolation_stops_the_run`, on made-up sessions | **Open:** the real sessions |
| S-11 | `test_rows_equal_the_raw_answers`, `test_a_changed_label_file_is_refused` | **Open:** the real label file |
| S-12 | `test_usage_and_scanner_group`, `test_usage_of_the_made_up_records` | **Open:** the real records |
| S-13 | `test_summary_totals_equal_the_label_files`, `test_summary_holds_counts_only`, `test_no_claim_words` | **Open:** the real summary |
| S-14 | `test_page_files_keep_both_limits`, the 11 browser tests | **Open:** the real pages |
| S-15 | `test_the_register_must_fit_the_sample`, `test_one_approved_entry_per_record` | **Open:** the real register; `test_the_real_register_fits_the_sample` is skipped until it exists |
| S-16 | `test_old_manifests_keep_their_activity`, `test_no_file_under_data_is_tracked`, section 5 | |
| S-17 | Section 4 | |
| S-18 | `test_the_run_continues_after_a_stop` (export, labeling, collection, retry), on made-up sessions | **Open:** the run log |

## 7. Deviations from the plan

- **Older registers: two counts.** The plan first gave one number, 6; it is corrected now. The sample manifest gives 6 for entries that name exactly the update, and 32 for updates that only an entry for the whole tool or server covers.
- **Three more refusals** than planned: an unknown hidden-character state in the evidence, a request package of another configuration already at `export`, and a register with other columns.
- **The start function of the page script** is called `startScreening`, so that it does not hide the old `start`.
- **Limits in made-up runs.** As planned, the tests for 49 and 50 unanswered records and for 10 and 11 broken isolations use lower limits (2 and 3). Another test checks that the real configuration says 50 and 10.

## 8. Limits

- **No person labeled or checked a record.** Claude wrote the tools and will label and review the work.
- **Presumed legitimate is not proven legitimate.** It means that Claude and the scanner found no reason to exclude the update. Updates in the group `standard_finding` have a standard scanner route. Most have an advisory finding after the update. Some have only a finding that the update removed, or only hidden characters.
- **Not a representative sample.** The draw favors variety across groups, so its counts do not describe all HISTOR updates.
- **Long definitions are missing:** 495 of the 7,186 remaining training updates stay unlabeled.
- **Hidden characters:** the 9 updates come from one protected group.
- **The labeling functions were tested on made-up sessions only.** How many real answers are complete, or break the isolation, is not known.
- **Limits of the tools.** Loading the configuration reads the pinned files to compute their hashes, before the partition check; it does not parse them. The test that watches opened files sees files opened by Python, not Parquet files, which hold no definition text.
- The search on the start page does not cover the definitions, which are only on the record pages.

**Not run:** Claude on any record or fixture, the final build, any stage from `export` to `results-pages` on real data, the independent review. The register file was not created. Nothing was committed or pushed.

## 9. Fix round 1 (step 8)

**Date:** 2027-01-01. **Basis:** findings REV-701 and REV-702 of the [review](../reviews/histor_data_screening.md). Both are fixed; a new independent review is still to come. Sections 3 and 4 show the numbers before this round, and the numbers in this section replace those of section 4.

### REV-701: an untrue sentence about `standard_finding`

The pages, the limits and the documents said that every update of this group has a scanner finding of a lower level. A `standard` route can also come from a finding that the update removed, or from hidden characters without a finding. Counted again from the 03.04 evidence:

| Updates with a standard route | All | Advisory finding after the update | Only a removed finding | Only hidden characters |
|---|---:|---:|---:|---:|
| Trial sample | 271 | 251 | 9 | 11 |
| Remaining training updates | 2,101 | 1,786 | 287 | 28 |
| Activity 03.06 | 50 | 40 | 10 | 0 |

Corrected places: `data_screening_page.js` (`SCANNER_GROUP_TEXTS`), `screening_limits` and the comment at `SCANNER_GROUPS` in `data_screening.py`, ADR 011 limit 2, specification sections 5 and 8, and section 8 of this report. ADR 011 has a dated correction at its end, which says that the owner's document has the original sentence. The rule, the values and the name of the group did not change.

**Search for the same mistake.** The other new files, and the sentences about the other routes, were checked. All 35 sampled priority updates have a block-tier finding after the update, and none of the 694 updates with route `none` has a scanner or classifier finding after it, so those sentences are right. In the plan, section 5 and point A-2 now give both numbers for the older registers (6 with an entry of their own, 32 covered only by an entry for the tool or server), and three descriptions follow the code.

### REV-702: hostile text in the table of M and U records

The code was safe and did not change. In the browser tests, the M record of the fixture `special` now has the hostile tool name, reason and cited field. `test_tool_text_and_reasons_are_inert` also checks that the table shows both as plain text.

### Tests

| Test | New or changed | Fails without the fix |
|---|---|---|
| `test_no_text_claims_a_finding_for_the_whole_standard_group` (unit) | New | Yes, for the old sentence in the page, the limits, the specification, the ADR and this report, each alone |
| `test_the_standard_group_is_described_as_the_evidence_shows` (real data) | New | Yes, for the old sentence in the page and in the limits, each alone |
| `test_the_notice_and_the_limits_in_words` (unit) | `STATED_LIMITS` has the new sentence; the specification is compared too | Yes, for the limits, the specification and the ADR |
| `test_each_kind_of_record` (browser) | `GROUP_FACTS` has the new sentence | Yes, for the page |
| `test_tool_text_and_reasons_are_inert` (browser) | Hostile M record, and the check of the table | Yes, for the reason and for the tool name written as HTML, each alone |
| `test_search_and_no_match` (browser) | Two records match the hostile words, because two have them now | Yes, as above |

"Fails without the fix" was run in a scratch copy, one change at a time. The unchanged copy passed. Only tests of this activity changed.

### Results

| Command | Result |
|---|---|
| `uv run pytest -q` | 1341 passed, 47 skipped |
| The same with coverage of lines and branches | 1341 passed, 47 skipped |
| Real-data run with all variables of section 10 | 1384 passed, 4 skipped |
| Both browser files with Playwright | 47 passed (36 old, 11 new) |
| `test_histor_labeling_pilot_closing_real_data.py` with Playwright and `HISTOR_PILOT=1` | 9 passed |
| Channel file with the `assessment` group | 41 passed |
| `uv run ruff check .` | Passed |
| `uv run ruff format --check .` | 220 files formatted; the 1 known old hit |

The 4 skipped tests of the real-data run are the same as in section 4. Coverage of every module equals the table in section 4; `data_screening.py` has 100%.

**Trial builds.** `sizes`, `sample`, `requests` and `fixtures` were built before and after the fix in a scratch folder. All data files are identical and have the hashes of section 3. The manifests differ only in the hashes of the two changed code files and of the manifests before them. `labeling_pilot_closing.py`, its command file and the three `labeling_pilot_results_page` files are unchanged.

**Not run in this round:** Claude on any record or fixture, and any stage from `export` to `results-pages` on real data. The register was not created. Nothing was committed or pushed.

## 10. Commands

Run from the repository root, with a new output folder each time. The order of the labeling stages is in section 6 of the plan.

```bash
screening() { uv run python pipelines/histor_data_screening.py "$@"; }
screening sizes --output-dir $OUT/sizes
screening sample --sizes-dir $OUT/sizes --output-dir $OUT/sample
screening requests --sample-dir $OUT/sample --output-dir $OUT/requests
screening fixtures --output-dir $OUT/fixture-requests

uv run pytest -q
uv run --with pytest-cov pytest -q --cov=mcp_history_security.data.histor --cov-branch --cov-report=term-missing
HISTOR_OUTSIDE_PAIRS=<path to capgate_dataset.json> \
  HISTOR_AUDIT_OUT=data/interim/histor/audit-reproduction \
  HISTOR_GOLDEN=1 HISTOR_PILOT=1 HISTOR_SCREENING=1 uv run pytest -q
uv run --with playwright pytest -q tests/integration/test_histor_labeling_pilot_browser.py \
  tests/integration/test_histor_data_screening_browser.py
uv run --group assessment pytest -q tests/unit/test_histor_labeling_pilot_channel.py
uv run ruff check .
uv run ruff format --check .
```
