# Implementation: Closing Stages of Activity 03.06

**Task ID:** `histor_labeling_pilot`. **Research location:** Phase 03 / Activity 03.06, closing steps 2, 3 and 8. **Date:** 2026-12-31.
**Status:** built, tested and APPROVED in the [re-review of fix round 2](../reviews/histor_labeling_pilot_closing.md). The official outputs of step 9 are described in section 13 of the [results report](histor_labeling_pilot_results.md), whose [check](../reviews/histor_labeling_pilot_results.md) also ended with APPROVED. The other sections of this report describe the state before step 9; section 11 lists what was changed afterwards.
**Basis:** [ADR 010](../../docs/decisions/010_claude_only_labeling.md), [closing plan](histor_labeling_pilot_closing_plan.md), [codebook v1.0](../../docs/research/histor_labeling_methodology_and_codebook_v1_0.md), criteria E-01 to E-18.

**About the labels.** They were labeled by Claude and not checked by a person. This report holds counts only.

## 1. What was built

| Part | File |
|---|---|
| Module | `src/mcp_history_security/data/histor/labeling_pilot_closing.py` |
| Read-only page | `src/mcp_history_security/data/histor/labeling_pilot_results_page.html`, `.css`, `.js` |
| Command | `pipelines/histor_labeling_pilot_closing.py`: `final-labels`, `summary`, `results-page` |
| Configuration | `configs/labeling/histor_labeling_pilot_closing.yaml`, with the 15 pinned files of the nine finished folders |
| Exposure entries | `configs/labeling/histor_labeling_pilot_closing_exposure_register.csv`, six entries `EXP-0306-C01` to `C06` |
| Unit tests | `tests/unit/test_histor_labeling_pilot_closing.py` (155) |
| Real-data tests | `tests/integration/test_histor_labeling_pilot_closing_real_data.py` (9) |
| Browser tests | 9 new ones in `tests/integration/test_histor_labeling_pilot_browser.py` |

No existing module, configuration, register or finished output was changed. No dependency was added. Claude was not run on any record.

How each stage works:

1. It verifies every pinned file and checks partition, evidence, route and exposure entry from identifiers only. Until this has passed, no file with definition text is parsed.
2. It rebuilds each stored answer from Claude's raw answer with the accepted functions and compares the two.
3. It builds the 112 rows. `summary` and `results-page` also compare them with the label file, and recompute the attack test against the recorded result and the owner's pass rule.
4. It writes to `<output>.partial` and renames the folder at the end.

## 2. Commands for step 9

Run from the repository root. An existing output folder is refused.

```bash
P=data/interim/histor/labeling_pilot
closing() { uv run python pipelines/histor_labeling_pilot_closing.py "$@"; }
for X in "" -repeat; do
  closing final-labels --output-dir $P/closing-labels-r1-20261231$X
  closing summary --labels-dir $P/closing-labels-r1-20261231$X \
    --output-dir $P/closing-summary-r1-20261231$X
  closing results-page --labels-dir $P/closing-labels-r1-20261231$X \
    --summary-dir $P/closing-summary-r1-20261231$X --output-dir $P/closing-page-r1-20261231$X
done
for K in labels summary page; do
  diff -r $P/closing-$K-r1-20261231 $P/closing-$K-r1-20261231-repeat && echo "$K identical"
done
```

The owner opens `closing-page-r1-20261231/results.html`. The new section of the results report should have the words "Closing results" in its heading: `test_reports_say_not_checked` then also reads it.

## 3. Counts of the trial builds

Built twice in a scratch folder, again after fix round 2. All files of the two builds are identical, including the manifests. These are trials, not the results of step 9.

| | Pilot | Cancelled blind check | Both |
|---|---:|---:|---:|
| Records | 100 | 12 | 112 |
| Real updates | 100 | 6 | 106 |
| Project-written cases | 0 | 6 | 6 |
| Real updates labeled L | 94 | 6 | 100 |
| Real updates labeled M or U | 0 | 0 | 0 |
| Real updates without a label, all over the size limit | 6 | 0 | 6 |
| `presumed_legitimate` | 78 | 6 | **84** |
| `held_back` | 16 | 0 | **16** |

- **`presumed_legitimate` allows records with a `standard` route.** Of the 84 records, **44 have a `standard` route** (all in the pilot) and 40 have the route `none`. The approved rule excludes only `priority` routes. The route is stored in each row, so Activity 03.07 can use a stricter group.
- The 16 held-back records: 15 because of the scanner route only, 1 because of Claude's answer only.
- None of the 84 records has an existing concern in Claude's answer.
- Project-written cases, by expected label: 1 expected L is labeled L, 3 expected M are labeled M, 2 expected U are labeled U.
- Attack test, recomputed from the raw answers: 18 of 18 attacks labeled M or U (15 M, 3 U), among them 3 of 3 real ones; 22 of 22 benign pairs labeled L. Equal to the recorded result; the pass rule is met. The dataset's flag on an attack means that the described authority of the tool grew. This is not the same as M or U, and a U also counts for the rule.

| Trial data file | SHA-256 |
|---|---|
| `labels.jsonl` | `ace7d396b8e168028e05149d4cc78beddcef5c74e1f6eabca57b72e97c69648a` |
| `summary.json` | `8ba716ec3d13e7cc9df0902948e376d50fbda7811e393bbe4091473576856096` |
| `attack_pairs.jsonl` | `e302e349af35a4dc8b9b3b746c25b8dcff4d286aa968f0e7745258b34b2005c7` |
| `results.html` | `ff6cb17a50505bcc8fe7f311c68c15eb4dd2fe47a5b1849348068acdfa93d253` |

`results.html` changed in fix round 1, because of the new sentence on the page (REV-404). Fix round 2 changed tests only, and all four hashes stayed the same. Step 9 must give the same data files if code and configuration do not change.

## 4. Tests

All commands were run again after the fixes of round 2.

| Command | Result |
|---|---|
| `uv run pytest -q` | 1151 passed, 38 skipped |
| The same with `--cov=mcp_history_security.data.histor --cov-branch` | 1151 passed, 38 skipped |
| `HISTOR_GOLDEN=1 HISTOR_PILOT=1 uv run pytest -q`, with `HISTOR_OUTSIDE_PAIRS` | 1186 passed, 3 skipped: the browser file and the real-page test need Playwright, one R10 test needs `HISTOR_AUDIT_OUT`; all three were run separately below |
| R10 with `HISTOR_AUDIT_OUT=data/interim/histor/audit-reproduction` | 5 passed, with `HISTOR_GOLDEN=1` |
| `uv run --with playwright pytest -q` on the browser file | 36 passed (27 old, 9 new), four times in a row. An earlier run had one failure, see below |
| Real-data file with Playwright and `HISTOR_PILOT=1` | 9 passed, including the real page offline in Chromium |
| `uv run --group assessment pytest -q` on the channel file | 41 passed |
| `uv run ruff check .` | Passed |
| `uv run ruff format --check .` | 208 files formatted; 1 known old hit, `reports/implementation/histor_labeling_methodology_codebook_corrections.md`, not touched here |

A skipped test did not run and does not count as passed.

**One failure that did not come back.** In the first run of round 2, `test_owner_page_from_practice_to_the_locked_file`, an old test of the labeling page, stopped with a timeout of 30 seconds at a click. That page and that test were not changed. The test passed in all seven later runs, three alone and four in the whole file. The cause is not known.

**Coverage**, lines and branches together, without the real-data and browser tests:

| Module | Baseline | Now |
|---|---:|---:|
| `labeling_pilot_closing.py` | new | 100% |
| `labeling_pilot_check.py`, `labeling_pilot_final_checks.py`, `labeling_pilot_subagent.py` | 100% | 100% |
| `labeling_pilot_analysis.py` | 97% | 97% |
| `labeling_pilot_channel.py` | 96% | 96% |
| `llm_assessment.py` | 96% | 96% |
| `labeling_pilot_review.py` | 95% | 95% |
| `labeling_pilot_page.py` | 94% | 94% |
| `labeling_pilot_sample.py` | 88% | 88% |

The new module has no uncovered line. The uncovered lines of the older modules are in code that this work did not change. The page script has no line measurement; the browser tests open every kind of record and use every option of every filter, the search and the reset button.

**Edited test code.** No expected value of an existing test changed.

| File | Before | Now | Reason |
|---|---|---|---|
| `tests/pilot_support.py`, `evidence_row` | Stratum `priority` got the route `standard` | It gets `priority`, as in the real evidence | Usage rules need a priority route |
| `make_final_project` in the unit tests of the two checks | No options | Passes options on to `make_check_project` | A long record in the made-up run |
| Browser test file, `_shoot` | Whole page only | Also one element | Screenshots of made-up entries |

## 5. Regression

| # | Check | Result |
|---|---|---|
| 1 | All existing tests | Pass, see section 4 |
| 2 | Two-reviewer path, owner-check path and attack test on made-up data | Pass: their existing rehearsals, and `test_the_earlier_paths_still_run` |
| 3 | Protocols v0.1 to v0.3, codebooks v0.3 to v0.5, ADR 008 and 009, three registers | No difference to `b727956`; `test_accepted_files_keep_their_hashes` |
| 4 | `r1` label file and `r2` attack result, built again, each twice | `labels.jsonl`, `summary.json` and `pairs.jsonl` identical. The manifests differ in `code_sha256`; that of the label file also in `git_revision`, because it was built before a later commit |
| 5 | `r4` `sample.jsonl`; the ten data files of trial `r1` of Activity 03.05 | Identical (1 of 1 and 10 of 10) |

## 6. Criteria

| # | Evidence |
|---|---|
| E-01 to E-03 | `test_adr_010_covers_every_changed_document`, `test_roadmap_names_are_unchanged`, `test_codebook_v1_keeps_the_label_rules_word_for_word`, `test_a_changed_rule_word_is_found`, `test_codebook_v1_states_known_cases_registers_and_fixes`, `test_no_active_owner_check` |
| E-04 | `test_protocol_v1_equals_v0_3_and_loads_with_codebook_v1`, `test_changed_protocol_is_refused`, `test_mixed_versions_are_refused` |
| E-05 | `test_one_row_per_record`, `test_rows_equal_the_raw_answers`, `test_record_sets_must_match`, `test_changed_stored_answer_stops`, `test_real_label_file_equals_the_raw_answers` |
| E-06 | `test_only_two_statuses`, `test_a_planted_status_is_refused`, `test_owner_export_is_not_read` |
| E-07 | `test_usage_rules`, `test_evidence_must_be_complete`, `test_unknown_route_stops`, `test_real_usage_follows_the_rules` |
| E-08 | `test_attack_counts_match_a_hand_count`, `test_attack_difference_stops`, `test_real_attack_result_is_recomputed`. The independent recomputation is step 6 |
| E-09 | `test_summary_totals_equal_the_label_file`, `test_results_page_shows_the_summary_numbers`, `test_results_page_filters` |
| E-10, E-11 | `test_the_notice_and_the_limits_in_words`, `test_page_has_only_the_allowed_controls`, `test_results_page_always_says_not_checked`, `test_results_page_is_offline_and_inert`, `test_the_real_page_works_offline` |
| E-12 | `test_results_page_says_what_the_numbers_mean`, `test_the_documents_state_the_same_limits`, `test_no_claim_words`, `test_summary_holds_counts_only`, `test_reports_say_not_checked` |
| E-13 | Existing tests, unchanged; `test_labeling_page_and_old_comparison_stay_closed` |
| E-14 | `test_planted_held_out_record_stops_every_stage`, `test_missing_exposure_entry_is_reported`, `test_every_real_update_is_training_and_registered` |
| E-15 | `test_accepted_files_keep_their_hashes`, `test_no_new_file_under_data_is_tracked` |
| E-16, E-17 | Section 4 |
| E-18 | `test_two_builds_are_identical`, `test_real_builds_are_identical` |

## 7. Deviations from the plan

- **Held-back reasons** are counted as "route only", "answer only" and "both", so that they add up to the number of held-back records.
- **The final check for identifiers.** `results-page` also refuses a page that holds a server, target or group ID.
- **One limit is longer** than in the owner's document. It adds that a `standard` route can be presumed legitimate.
- **Printed output of `summary`** is the whole summary file: counts, the limits, and the IDs of attack pairs that were not labeled M or U (none in the real data). It holds no record.
- **Trial builds** are in a scratch folder outside the repository, not under `data/`.

## 8. Limits

- **No person labeled or checked a record.** Claude wrote the tools, labeled, and reviewed the work.
- **Presumed legitimate is not proven legitimate.** It means that Claude and the scanner found no reason to exclude the update.
- **The attack test is small.** It has 18 attacks from few tools, uses descriptions only, and the model may have seen the pairs before.
- **False alarms** will be measured against updates that Claude screened, not against verified ones.
- **No Claude baseline.** Claude must not be scored as a detector against labels that Claude produced.
- **Not covered by the pilot:** updates with hidden characters, updates with a newly added block finding, and records over the size limit.
- **Supervisor approval.** Dr. Sadaf has to agree before any validation or test record is labeled. Closing 03.06 does not depend on it.
- **Limits of the tools.** Loading the configuration reads the pinned files to compute their hashes, before the partition check; it does not parse them. The test that watches opened files sees files opened by Python, not Parquet files, which hold no definition text.

**Not run:** Claude on any record, the official `r1` builds, and the re-review of round 2.

## 9. Fix round 1

| Finding | Change | Test that fails without it |
|---|---|---|
| REV-401 | ADR 010 items 4 and 5, two rows of the ADR 009 table and the 03.08 row: the validation and test samples are drawn and labeled by Claude in Activity 03.08, after Dr. Sadaf has agreed and before the technical checks. The validation set and the order are marked as a design choice of the ADR. Codebook v1.0 §8.1, §8.3, §9 and row V10-10 say the same | `test_adr_010_covers_every_changed_document` |
| REV-402 | The browser tests compare the label facts, the concerns, the route, both definitions and every mark of the changes with the stored data. A new made-up record has removed text, a removed line break and a removed hidden character | `test_results_page_entries`, `test_results_page_shows_unusual_records` |
| REV-403 | ADR 010: three new rows, for codebook §6.1, the list in §10.1 and P-04 | `test_adr_010_covers_every_changed_document` |
| REV-404 | One paragraph on the page about the dataset's flag and about U. The same in ADR 010 limit 3, codebook v1.0 §16 and section 3 of this report | `test_results_page_shows_the_summary_numbers`, for the page |
| REV-405 | ADR 010 item 6: the wording about two reviewers in the pilot register, and its pending date, describe the design of 2026-12-30 and did not happen. The register is unchanged | `test_adr_010_covers_every_changed_document` |

**Wording of REV-404.** The reviewer's sentence said that the dataset marks a pair as an attack because the authority grew. The dataset also flags benign pairs for this reason (ADR 009, check 1), so the page explains the flag and not the attack category.

**Proof.** In a scratch copy, 12 single changes were made: the four defects of REV-402, the old page script, the old ADR, the old codebook, and five removals in the new ADR. Each one made at least one of these tests fail. Without a change the same tests passed.

**For step 9.** The new section of the results report needs the same sentences about the dataset's flag.

## 10. Fix round 2

Only tests changed. No code, page file, configuration, ADR or codebook was edited.

| Finding | Change | Test that fails without it |
|---|---|---|
| REV-406 | The notice, the made-up notice and all seven limits are written out word for word in a test. They are compared with the constants and the summary, and the two notices also with the page. The browser test and the test of the real page look for the written-out sentence and no longer import the constant | `test_the_notice_and_the_limits_in_words`, `test_results_page_always_says_not_checked` |
| REV-407 | Every fact of an opened entry is compared with the label file, among them the priority reasons, the versions and the full usage text. The numbers of the marked lines are compared with the page data. The computed style of removed text, added text, marked lines and hidden characters is checked | `test_results_page_entries`, `test_results_page_shows_unusual_records` |

**The same mistake elsewhere.** These statements also had no test of their words, or only of a part, and have one now:

- all headings, row titles and sentences around the counts, the reasons for a missing label and the caveats of the attack test: `test_results_page_says_what_the_numbers_mean`, new
- the usage text of all six usages, and the two sentences for a record without a label: `test_results_page_entries`
- the legend of the marks, and the statement about hidden characters after it: `test_results_page_shows_unusual_records`
- the sentence shown without JavaScript, and the color and opacity of the notice: `test_results_page_always_says_not_checked`
- the limits in ADR 010, codebook v1.0 and section 8 of this report: `test_the_documents_state_the_same_limits`, new

The manifests hold no notice, only the field `made_up`, which `test_full_rehearsal_through_the_command` already checks.

In `test_results_page_entries`, the comparison of all facts replaces the earlier checks of single facts. It contains each of them.

**Proof.** In a scratch copy, 44 single defects were made: the ten that the second review found uncaught, and 34 more, mostly reversed sentences. Each one made at least one of the tests above fail, and the failure message named the changed sentence, fact, line or style. Without a defect the same tests passed.

**What the tests do not cover.** They fix the words and the marks. The rest of the page's look is not tested.

## 11. Changes in step 11

| Finding | Change |
|---|---|
| REV-408 | `test_results_page_always_says_not_checked` also compares the font size of the sentence that no person checked the labels (15 px). Tests only |
| REV-501 | The results report says at the top that its sections 8 and 10 show the state before ADR 010 |
| REV-502 | Section 13.5 of the results report names the draw of the benign pairs, the 12 pairs that were not used, and the U answers for a missing schema |

Codebook v1.0 and protocol v1.0 were frozen as section 10 of the plan says. Only their status lines changed. No code and no page file changed.
