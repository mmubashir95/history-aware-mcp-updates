# Implementation: the two checks that close Activity 03.06

**Task ID:** `histor_labeling_pilot`. **Research location:** Phase 03 / Activity 03.06, after new step 13. **Date:** 2026-12-31.
**Status:** built and tested; corrected after the first [review](../reviews/histor_labeling_pilot_two_checks.md) (section 9); approved in the round 1 re-review. Sections 1 to 8 describe the corrected state. No update of either check has been labeled, so this report holds no result.
**Basis:** second amendment of [ADR 009](../../docs/decisions/009_claude_labels_with_owner_check.md), section 15 of the [plan](histor_labeling_pilot_claude_plan.md).

**About check 2, this report says only:** the mix is fixed before the check, is recorded in a sealed file under `data/`, and is disclosed after the owner's file is locked. SHA-256 of that file: `c360f1b29c512740538c7a3bdce36cd94897cf40d81ada71f4b88d0bae609e28`.

## 1. What was built

| Part | Files |
|---|---|
| Decisions and plan | ADR 009 (second amendment), plan section 15 (D-01 to D-18) |
| Configuration | `configs/labeling/histor_labeling_pilot_final_checks.yaml` |
| Code | `src/mcp_history_security/data/histor/labeling_pilot_final_checks.py`, `pipelines/histor_labeling_pilot_final_checks.py` (six stages) |
| Changed approved code | `labeling_pilot_check.py`: the page-writing part of `run_check_page` is now `write_owner_page`. A page without practice cases leaves the practice file and the catalog out of its manifest inputs, and `assert_blind` requires exactly that |
| Tests | `tests/unit/test_histor_labeling_pilot_final_checks.py` (83), `tests/integration/test_histor_labeling_pilot_final_checks_real_data.py` (7), one new browser test |
| Exposure register | 109 entries changed from `PROPOSED_PENDING_OWNER` to `APPROVED_BY_OWNER_20261231`; nothing else in the file changed |

`export`, `open`, `collect` and `lock` are the approved commands, unchanged. After the change to approved code, the pilot's page was built again in a scratch folder: `labeling_owner.html` and `page_records.json` are byte-identical to the existing ones. The manifest differs only in `code_sha256` and `git_revision`.

## 2. Prepared outputs

All are under `data/interim/histor/labeling_pilot/` and ignored by Git. `S` stands for `SEALED-DO-NOT-OPEN`. Each was built twice; all files of a pair, including the manifests, have the same SHA-256.

| Folder | Content | SHA-256 of `manifest.json` |
|---|---|---|
| `S-outside-requests-r2-20261231` | 40 requests: 3 `real_malicious`, 15 `constructed_attack`, 22 `real_benign` ALLOW; none over the size limit | `9813e4ac30024d0d7469803d55ef8d6c4ed39acc2132e521174904952881aa97` |
| `S-blind-selection-r2-20261231` | The 12 updates and the proposed exposure entries | `0e930ed03718cf599ec75487815519b2ad0c848ea1cb5fefc43d1a55b9150a41` |
| `S-blind-requests-r2-20261231` | 12 requests, none over the size limit | `400cc5ed42e208f491ae68953cb9e9fa56cb7f945e59a43a029d6117d162342f` |
| `blind-page-r2-20261231` | The owner's page `labeling_owner.html` (`65a235949ea67e51e2528683cd6c1c0ad15d85db5d04e78c31a661a56ab48b49`) | `7e8d6b38add1429b0968718b19d3ba566b33d5a9d5497c9895f3223bf75edab9` |

The second copies end in `-repeat`; the second page is `S-blind-page-r2-20261231-repeat`. The dataset was only read and still has its pinned SHA-256.

**The `r1` folders are superseded.** They stay unchanged and must not be used. This includes the page, whose folder is now `SEALED-DO-NOT-OPEN-superseded-blind-page-r1-20261231`: the owner must open only the `r2` page.

`export` and `open` were tried on both `r1` packages in a scratch folder, which was then deleted: 40 and 12 folders, all with 16-character opaque names. No labeler was started.

## 3. Checks that were run

| Command | Result |
|---|---|
| Default `pytest` | 994 passed, 31 skipped |
| Real data (`HISTOR_GOLDEN=1 HISTOR_PILOT=1`, dataset path set) | 1017 passed, 3 skipped (no Playwright, no `anthropic` package in this environment) |
| R10 regression | 4 passed, 1 skipped |
| Browser tests | 27 passed |
| Channel tests with the `assessment` group | 41 passed |
| `ruff check` | Passed |
| `ruff format --check` | One finding, which existed before: `histor_labeling_methodology_codebook_corrections.md` |

| Module | Coverage (lines and branches) |
|---|---:|
| `labeling_pilot_final_checks` (new) | 100% |
| `labeling_pilot_check` (changed) | 100% |
| `labeling_pilot_subagent` | 100% |
| `labeling_pilot_analysis` | 97% |
| `labeling_pilot_channel`, `llm_assessment` | 96% |
| `labeling_pilot_review` | 95% |
| `labeling_pilot_page` | 94% |
| `labeling_pilot_sample` | 88% |

No module is below its earlier value. All 14 `raise` statements of the new module are executed by tests.

## 4. The approved exposure entries

| Place | Change |
|---|---|
| `test_exposure_register_matches_the_sample` | Old expectation: the register equals the proposed file byte for byte. New: it equals that file with the status replaced in exactly 109 places |
| `docs/research/histor_labeling_methodology_and_codebook_v1_0_draft.md`, line 496 | **Not changed**, because codebooks may not change in this task. It still says that the entries are proposed until the owner approves them |
| Dated reports, reviews, specification, earlier plan | Not changed; they describe the state on their date |

The 100 pilot entries still have `inspection_date = PENDING_PILOT_EXECUTION` and mention two reviewers. The owner approved them in this form, so only the status was changed.

## 5. Deviations and choices

1. `RP003` is a `real_benign` ALLOW pair with the same text before and after. It is no modification, and the message builder refuses it. The 22 pairs are drawn from the other 131.
2. The 12 `real_benign` FLAG pairs are not used.
3. The page of check 2 is built before Claude labels the updates. ADR 009 gives the reason.
4. The page has no practice cases and opens with the first update. The page script did not change.
5. The dataset path is given with `--dataset`. The tracked files hold only its SHA-256.
6. Proposed exposure entries for the new training records are in the sealed selection folder. They move to a tracked register after the lock.

## 6. Limits

- Check 1: the facts for reading the result are in ADR 009 and plan section 15.3, before the run. 18 attacks from few tools, descriptions only, possibly known to the model. The result will be counts, not an accuracy or error rate.
- Check 2: 12 updates and one person. It can show a serious problem; it cannot show that a problem is rare.
- A labeler runs inside Claude Code and may see project context such as the Git status and recent commit messages. This is the known limit of protocol v0.3. File names, commit messages, workflow names and labels should therefore stay neutral until both runs are finished.
- The independent reviewer should check the sealed file and report only whether it holds.
- The session transcript of the implementing agent contains the mix. The owner should not open it, or a sealed folder, before the lock.

## 7. Commands for the orchestrator

Run from the repository root with `bash` (not `zsh`). `WORK` has a neutral name and lies outside the repository. `A_SESSIONS` and `B_SESSIONS` are the folders of the two Workflow runs, `~/.claude/projects/<project>/<session>/subagents/workflows/<run>`; each may hold only sessions of its own check.

```bash
P=data/interim/histor/labeling_pilot; S=$P/SEALED-DO-NOT-OPEN; R=r2-20261231
FIXTURES=$S-fixture-run-r1-20261231   # the finished fixture run of step 9, reused
WORK=/private/tmp/claude-501/s/920477918279/scratchpad/labels
check() { uv run python pipelines/histor_labeling_pilot_check.py "$@"; }
final() { uv run python pipelines/histor_labeling_pilot_final_checks.py "$@"; }

# Check 1
A=(--requests-dir $S-outside-requests-$R --run-dir $S-outside-run-$R --work-dir $WORK/a1)
check export "${A[@]}" --fixture-run-dir $FIXTURES
check open "${A[@]}"              # start one labeler per listed folder
check collect "${A[@]}" --session-dir $A_SESSIONS --workflow-ended
# If retry_pending is true: export, open, label and collect once more.
final outside-result --requests-dir $S-outside-requests-$R --run-dir $S-outside-run-$R \
  --output-dir $P/outside-results-$R      # ends with an error if the rule is not met: stop

# Check 2: labels of Claude, sealed
B=(--requests-dir $S-blind-requests-$R --run-dir $S-blind-run-$R --work-dir $WORK/b1)
check export "${B[@]}" --fixture-run-dir $FIXTURES
check open "${B[@]}"
check collect "${B[@]}" --session-dir $B_SESSIONS --workflow-ended

# The owner opens $P/blind-page-r2-20261231/labeling_owner.html and exports a file.
check lock --export <owner's file> --page-dir $P/blind-page-$R --lock-dir $P/blind-locks-$R
final blind-compare --selection-dir $S-blind-selection-$R --requests-dir $S-blind-requests-$R \
  --run-dir $S-blind-run-$R --page-dir $P/blind-page-$R --lock-dir $P/blind-locks-$R \
  --output-dir $P/blind-results-$R
```

- Labelers: one `agent()` call per folder, `claude-fable-5-2`, effort high, every tool blocked except Read and Write, at most five at a time, as in the pilot.
- Do not change `histor_labeling_pilot_final_checks.yaml` after this point. `outside-result` refuses a package that was built with another configuration.
- If the review changes the code, the configuration or the sealed file, the packages must be built again in new folders (`r3`).

## 8. Criteria and evidence

Test names are from the new unit test file unless another file is given.

| # | Evidence | State |
|---|---|---|
| D-01 | `test_the_real_configuration_holds_the_owners_rule`, `test_documents_name_the_rule_and_the_sealed_file` | Met |
| D-02 | `test_a_missing_or_changed_dataset_stops_the_stage`, `test_another_number_of_pairs_stops_the_stage` | Met |
| D-03 | `test_every_attack_and_a_seeded_draw_are_used`; real data: `test_outside_package_holds_the_required_pairs` | Met |
| D-04 | `test_a_message_holds_only_name_and_descriptions`, `test_folder_names_are_neutral` | Met |
| D-05 | `test_pass_rule_at_its_boundaries`, `test_benign_pairs_never_help_the_rule`, `test_the_rule_cannot_change_after_the_package`, `test_a_rule_that_is_not_met_stops_the_command`, `test_a_missed_rule_can_be_read_from_the_counts` | Met |
| D-06 | `test_the_run_gives_the_known_counts` | Met in the rehearsal; real result open |
| D-07 | `test_new_records_are_training_records_of_different_free_groups`, `test_a_long_record_is_passed_over`, `test_the_selection_avoids_pilot_and_exposed_groups`; real data: `test_blind_updates_follow_the_rules` | Met |
| D-08 | `test_a_malformed_known_case_is_refused`, `test_the_mix_must_give_the_configured_updates`, `test_a_changed_or_missing_sealed_file_stops` | Met; the content needs the reviewer |
| D-09 | `test_nothing_printed_before_the_lock_tells_the_mix`, planted-leak tests | Met by tests for page, manifests and output; tracked files were read by hand |
| D-10 | `test_numbers_and_order_do_not_depend_on_the_kind`; browser: `test_page_without_practice_opens_with_the_first_update` | Met |
| D-11 | `test_a_defective_export_is_refused`, `test_nothing_sealed_is_read_before_a_valid_lock`, `test_files_of_different_runs_are_not_mixed` | Met |
| D-12 | `test_the_comparison_gives_the_known_result`, `test_the_two_parts_are_never_joined`, `test_missing_and_ineligible_answers_never_agree` | Met in the rehearsal; real result open |
| D-13 | Rehearsal with the approved commands | Real runs open |
| D-14 | `test_two_runs_give_identical_files`; real data: `test_repeated_builds_are_identical`, `test_the_outside_package_can_be_built_again` | Met |
| D-15 | `test_exposure_register_matches_the_sample` in `test_histor_labeling_pilot_real_data.py` | Met |
| D-16 | Section 3 | Met |
| D-17 | Real data: `test_no_simple_rule_on_form_shows_the_kind`. An independent review inside a sealed folder is still needed | Test met; review open |
| D-18 | `test_the_labeling_stages_print_no_label`, `test_nothing_sealed_is_read_before_a_valid_lock`; the run folder is sealed by name | Met in the rehearsal; real run open |

## 9. Corrections, round 1

Basis: the first review, verdict CHANGES REQUIRED. No update had been labeled. The pass rule, prompt, codebook and protocol are unchanged.

| Finding | Correction |
|---|---|
| REV-301 | ADR 009 and plan 15.3 now say what the dataset's FLAG means, and that the codebook may support L for `A009` to `A014`. The result lists L, M, U and missing answers for the constructed attacks by the dataset's three dimensions, and the ids of the attacks not labeled M or U |
| REV-302 | Both documents say that a U caused only by the missing input schema counts as M or U, and that the benign pairs are reported but are not part of the rule |
| REV-303, REV-304 | Findings about the sealed file. A new sealed file was written, and what changed and why is recorded inside it. The whole set was checked again |
| REV-305 | Wording in ADR 009, the code and this report |
| REV-306 | D-17 and D-18 in the plan, with tests |

| File | SHA-256 |
|---|---|
| Sealed file, old (`r1`, superseded) | `30b7381a3cac9876608a98e37befd8ff7ffdf453a953dbf4477a74bc8b86cea1` |
| Sealed file, new (`r2`) | `c360f1b29c512740538c7a3bdce36cd94897cf40d81ada71f4b88d0bae609e28` |
| `histor_labeling_pilot_final_checks.yaml`, new | `aef04057bdb7f90c4fe6776e263a15374265e6091fe9bbfc678668d82f25558c` |

- All packages and the page were built again as `r2`, twice, with identical files. The 40 messages of check 1 are the same as in `r1`; only private fields of the request package changed.
- All `r1` files still have their earlier hashes.
- Every part of `checks.sh` was run again, with the rebuild from the dataset (section 3). Coverage is as in section 3.
- Not run: Claude, and the stages `collect`, `outside-result`, `lock` and `blind-compare` on real data.
